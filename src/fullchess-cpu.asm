; fullchess-cpu.asm -- FullChess, human (White) vs computer (Black), x86 16-bit (boot or DOS .COM).
;   Same rules as fullchess.asm: legality, castling (all conditions), en passant, promotion choice.
;   The human's moves are fully checked; the computer uses the same generator, so it always
;   plays legal moves. No game-end indicator: if the computer has no move (mate/stalemate) the
;   program spins in an idle loop; if the human has no move, no input is accepted.
;   The computer only counts material: P1 N2 B3 R4 Q5, or with -DSTDVAL the standard values
;   P1 N3 B3 R5 Q9 (computed by four instructions; at 1 ply an 8-byte table). Rules and evaluation are
;   interleaved: the opponent-reply scan done for legality also collects the opponent's most
;   valuable capture. Promotion: the human's 5th key picks the piece (N knight, R rook, B bishop
;   in either case, any other key a queen; boot: BIOS scan code, DOS: letter); the computer
;   promotes to the piece of the human's last 5th key (normally a queen).
;
;   nasm -f bin [-Dboot] -DPLY=n [-DOR2] [-DSTDVAL] [-DSPIN] fullchess-cpu.asm -o x.bin  (no -Dboot: .COM)
;     -DPLY=1 : value of the piece captured
;     -DPLY=2 : captured - opponent's best capture (default)
;     -DPLY=3 : captured - max over replies (their capture - my best capture)
;     -DPLY=4 : 4 plies (kept in the source, not built or tested; boot code with the standard
;               values 510, with -DOR2 506; with values 1-5: 508 / 504)
;     -DOR2   : at the deepest level, OR of the capturable values instead of their maximum:
;               4 bytes shorter, but a rough estimate (two threatened pieces count as more than
;               the bigger one; 1|2 = 3, 5|9 = 13)
;     -DSTDVAL: standard values P1 N3 B3 R5 Q9 (uses the two-player piece codes)
;     -DSPIN  : single main loop (shorter; every shipped version uses it)
;     -Dboot / -Dbios : as in fullchess.asm
;   Sizes, boot code / .COM (build.sh): fullchess-cpu (-DPLY=1) 456/439, fullchess-cpu3
;     (-DPLY=3 -DSTDVAL) 502/487; not built: -DPLY=1 -DSTDVAL 465/450, -DPLY=2 -DSTDVAL 479/464,
;     -DOR2 at 2 plies 475/460, at 3 plies 498/483.
;   Piece codes: without -DSTDVAL P1 N2 B3 R4 Q5 K6 (in value order; at 2+ plies code = value, at
;   1 ply the capture test gives 0x7A..0x7E in the same order); with -DSTDVAL the two-player
;   codes P1 R2 B3 K4 N5 Q6. Colour 0x20, UNMOVED 0x80, black pawn mark 0x08, frame 0xD7
;   (negative: sentinel). The generator follows the two-player techniques: descriptor byte +
;   aam 28 for piece selection, pawn moves told apart by the direction byte, aam/aad 0x20 for the
;   display, aad 0xF0 for squares; with -DSTDVAL also the capture transform and the one-bit
;   sliding test. A step is added to the square as a 16-bit number: a step off the board lands
;   on a frame square of the board page or on the frame-filled bytes in front of it.
;   The comments below are in Turkish; docs/DEVLOG.tr.md has the full development record.
;   Labels try.ok and pkey are used by tools/perft.py (they cost no bytes).
%ifndef PLY
%define PLY 2
%endif
        cpu 286
%ifdef boot
%define bios
ORIGIN  equ 0x7c00              ; BIOS, açılış sektörünü 0000:7C00 adresine yükler
%else
ORIGIN  equ 0x100               ; DOS .COM programları 0x100'den başlar
%endif
        org ORIGIN

; --- Taş kodları ------------------------------------------------------------------------------
%ifdef STDVAL
; Standart değerler (piyon 1, at 3, fil 3, kale 5, vezir 9) cap'te dört komutla hesaplanır (1 derinlikte
; try.ok'ta küçük bir tablodan okunur); kodlar serbest kaldığı için iki kişilik sürümün alfabesi
; kullanılır: kayan taşların (kale 2, fil 3, vezir 6) 1. biti 1, ötekilerin 0 (cont'ta tek test),
; terfi tablosu açılış kodunda kod sırasıyla.
PAWN    equ 1
ROOK    equ 2
BISHOP  equ 3
KING    equ 4
KNIGHT  equ 5
QUEEN   equ 6
PKOFF   equ 4                   ; terfi tablosu 4 girişli (R, B, boş, N): bekçi ptab+4'te
%else
; Tür kodu değer sırasında (piyon 1, at 2, fil 3, kale 4, vezir 5): değer için tablo yok. 2+ derinlikte
; değer = tür kodu; 1 derinlikte cap'in dönüşümü aynı sırayı 0x7A..0x7E olarak verir.
PAWN    equ 1
KNIGHT  equ 2
BISHOP  equ 3
ROOK    equ 4
QUEEN   equ 5
KING    equ 6                   ; en büyük kod: alma testinde "şah mı" tek karşılaştırma
PKOFF   equ 3                   ; terfi tablosu 3 girişli (N, B, R): bekçi ptab+3'te
%endif
; Çerçeve (FRONT): alt 3 biti 7 (ekranda satır sonu, bkz. main); 4. ya da 6. biti 1 olmalı ki iki
; renk için de "kendi taşı değil" sayılsın; negatif: yedekleme best'i bu değerle başlatır.
%if PLY == 1
FRONT   equ 0xff                ; 1 derinlik: puanlar negatif olmaz, best -1'den başlayabilir; 0xFF ile
                                ; doldurma iki kişilik sürümdeki gibi dalsız (neg/salc)
%else
FRONT   equ 0xd7                ; 2+ derinlik: best 16 bit 0xD7D7 = -10281'den başlar (puanlar negatif olabilir)
%endif
BLACK   equ 0x20
BPAWN   equ 0x08                ; siyah piyonlara ek işaret: kendi yön listelerini alsınlar diye
                                ; (iki kişilik sürümdeki gibi; tür bitleri yine PAWN)
UNMOVED equ 0x80                ; hiç oynamamış şah ve kaleler (yalnız rokta sorulur, ilk hamlede silinir)

; --- Bellek haritası -----------------------------------------------------------------------------
; Tahta 0x7F00 sayfasında, 16 sütun genişliğinde (bkz. fullchess.asm): taşan adım çerçeveye düşer.
board   equ 0x7f00
ledger  equ board-0x80          ; tahtanın önündeki 128 bayt
enp     equ ledger+0x08         ; geçerken alma için atlanan kare (yedeklenen bölgede)
%if PLY >= 3
; 3 ve 4 hamle derinlikte her arama seviyesinin kendi yedek tamponu var. Tamponun başında
; [inp: varış, çıkış][best: 16 bit] durur; geri yükleme +6'dan başlar (ledger+6..+255).
; Tampon adresi pozitif ve alt 4 biti 1111: yaprak dışı seviyelerde BP = tampon iken
; koşulsuz max/or işlemleri onu bozmaz (değerler en çok 9 = 1001b).
save    equ 0x600f              ; kök seviyesinin tamponu
inp     equ save                ; girilen ya da seçilen hamle (insan girişi buraya push edilir)
best    equ save+4
save2   equ 0x610f              ; 2. seviyenin tamponu
%else
save    equ 0x8000              ; konum yedeği: yedek 256 bayt, geri yükleme 250 bayt
inp     equ save+0xfb           ; girilen ya da seçilen hamle: [varış][çıkış] (yedekleme FRONT yapar)
best    equ save+0xff           ; en iyi puan (2 derinlikte 16 bit: +0xff..+0x100); yedekleme onu
                                ; her konumda FRONT (-41) / FRONT FRONT (0xD7D7) yapar
%endif
pkey    equ ptab+PKOFF          ; son terfi tuşunun saklandığı bayt (test araçları için ad; bayt tutmaz)
%define LO(x) (((x)-start) & 255)
%if PLY == 1 && %isdef(STDVAL)
TBLEN   equ 41                  ; disp..wtab: yön listeleri (24) + tanımlar (9) + değer tablosu (8)
%else
TBLEN   equ 33                  ; disp..desc: yön listeleri (24) + tanımlar (9)
%endif
%define TP   ((((desc)-start)+ORIGIN)>>8)        ; taş tanımları ve yön listelerinin sayfası

%macro putc 0                   ; AL'deki karakteri ekrana yaz
%ifdef bios
        call display
%else
        int 0x29
%endif
%endmacro

%macro PTABBLK 0
%ifdef boot
ptab    equ start+1             ; terfi tablosu açılış kodunda (start'a bakın)
%else
%ifdef STDVAL
%ifdef bios
ptab:   db 0x13,0x30,0xff,0x31  ; terfi, tarama kodları kod sırasıyla: R kale, B fil, (şahın yeri), N at
%else
ptab:   db 'r','b',0,'n'        ; terfi (DOS, harf): kale, fil, (şahın yeri), at
%endif
%else
%ifdef bios
ptab:   db 0x31,0x30,0x13       ; terfi, tarama kodları kod sırasıyla: N at, B fil, R kale
%else
ptab:   db 'n','b','r'          ; terfi (DOS, harf): at, fil, kale
%endif
%endif
%endif
initial:                        ; DOS: initial[0] = ptab+PKOFF, bekçinin yeri (kurulumdan sonra okunmaz)
        db ROOK|UNMOVED,KNIGHT,BISHOP,QUEEN,KING|UNMOVED,BISHOP,KNIGHT,ROOK|UNMOVED
%endmacro
start:
%ifdef boot
        ; Terfi tablosu açılış kodunun kendi baytlarında (bu kod yalnız bir kez çalışır). ptab =
        ; start+1 (LO = 1): eşleşmeden sonra DI'nin alt baytı doğrudan taşın kodu. Bekçi C0,
        ; açılıştan sonra insanın tuşlarıyla ezilir.
%ifdef STDVAL
        ; B9 [13 30 FC 31] C0: R, B tarama kodları, FC (şahın yeri), N; 2 kale, 3 fil, 5 at, 6 vezir
        mov cx,0x3013           ; aynı zamanda doldurma sayısı: 0x7E80..0xAE92
        cld                     ; FC: tablonun dolgu baytı (dize komutları ileri yönde)
%else
        ; B9 [31 30 13] C0: N, B, R tarama kodları; 2 at, 3 fil, 4 kale, bekçide 5 vezir
        mov cx,0x3031           ; aynı zamanda doldurma sayısı: 0x7E80..0xAEB0
        db 0x13,0xc0            ; adc ax,ax: 13 = R'nin tarama kodu, C0 = bekçi (AX aşağıda sıfırlanır)
%endif
        xor ax,ax               ; BIOS, DS/ES/SS/SP için bir şey garanti etmez: hepsini kur
        mov ds,ax
        mov es,ax
        mov ss,ax
        mov sp,ax               ; yığın 0000:FFFE'den aşağı büyür
        mov di,ledger
%else
        mov di,ledger
        mov cx,di
%endif
        ; Doldurma: adresin 3. ya da 7. biti 1 ise çerçeve (FRONT), değilse boş kare (0).
%if FRONT == 0xff
fill:   mov ax,di
        and al,0x88
        neg al                  ; AL 0 değilse CF = 1
        salc                    ; AL = CF ? 0xFF : 0
        stosb
        loop fill
%else
fill:   mov ax,di
        and al,0x88
        jz .z
        mov al,FRONT
.z:     stosb
        loop fill
%endif
        ; Taşları diz: arka sıralar initial tablosundan, piyonlar ikinci sıralara.
        mov di,board
        mov si,initial
        mov cl,8
setup:  lodsb
        mov [di+0x70],al        ; beyaz taş, 1. yatay
        or al,BLACK
        stosb                   ; siyah taş, 8. yatay
        mov byte [di+0x0f],PAWN+BLACK+BPAWN     ; siyah piyon, 7. yatay
        inc byte [di+0x5f]      ; beyaz piyon (0 -> 1), 2. yatay
        loop setup
%if PLY == 3
        inc cx                  ; seviyeler: kök 1, ikinci 2, yaprak 3
%endif
        jmp short main          ; try'ın başı arada duruyor, onun üstünden atla

        ; try: bir hamleyi bütün etkileriyle oynar, sonra rakibin cevaplarını tarar
        ; (rply). Rakip şahı alabiliyorsa hamle geçersizdir. Aynı tarama rakibin en değerli
        ; almasını da toplar: puan = aldığımız taşın değeri - rakibin en iyi cevabı.
        ; Daha iyi puan kaydedilir (best/inp); kayıtlı ya da girilen hamle (inp) ise hamle
        ; tahtada kalır ve doğrudan aşağıdaki main'e düşülür.
        ; Girdi: SI = çıkış, DI = varış, AL = alınan taşın değeri (1 derinlik: 0x7A..0x7E, STDVAL ile türü),
        ; yön sayacı (1 derinlik AH; 2+ derinlik DL, AH = 0), BX = yön işaretçisi, CH = oynayan taraf,
        ; CL = seviye. Çıkış: CF = 1 geçersiz;
        ; ZF = 1 ise rok hazırlandı.
try:    pusha
        salc                    ; AL = 0: çağrıdan hemen önceki test cl,cl CF'yi 0 yaptı
        xchg al,[si]            ; taşı al, çıkış karesini boşalt
        mov si,enp              ; SI artık serbest: enp = [si]
        and al,0x7f             ; taş artık oynamış sayılır: UNMOVED silinir
        test al,6               ; piyon mu?
        jnz .np                 ; değil: BX yön tablosunu gösteriyor, kare değil (enp'ye zararsız)
        mov bx,di
        xor bl,0x10             ; varışın bir satır gerisi/ilerisi
        cmp di,[si]             ; geçerken alma mı?
        jne .ne
%if PLY == 1
        mov [bx],cl             ; alınan piyonu kaldır (kök katmanında CL = 0)
.ne:    dec ah                  ; AH 1 idiyse bu yön çift adımdı (piyon listesinin son yönü)
%else
        mov [bx],ah             ; alınan piyonu kaldır (AH = 0: move'daki cbw sıfırladı)
.ne:    dec dl                  ; DL 1 idiyse bu yön çift adımdı; DX bundan sonra serbest
%endif
        jz .pp                  ; çift adım: BX atlanan kare, enp'ye yazılır
        lea dx,[di+0x10]
        test dl,0x60            ; varış satırı 0 ya da 7 ise (satır+1)'in 1. ve 2. bitleri 0
        jnz .nq
        ; Terfi: insanın son 5. tuşu ptab'da aranır; bulunamazsa sondaki bekçiye (kendisine) çarpar.
        push di
        mov di,ptab
        mov al,[di+PKOFF]       ; bekçi = insanın son 5. tuşu
.p:     scasb
        jne .p
        xchg ax,di              ; AL = eşleşmenin bir sonrasının alt baytı
%ifndef boot
        sub al,LO(ptab)-1       ; DOS: tablo başka yerde -> doğrudan taşın kodu
%endif
        pop di
        or al,ch                ; rengi ekle
.nq:    mov bh,0                ; BX artık bir kare değil: "geçerken alma yok"
.pp:
.np:    mov [si],bx
        mov [di],al             ; taşı varışa koy
        call rply               ; rakip şahımızı alabiliyor mu? (CF = 1: geçersiz); BP = rakibin en iyisi
        jc .u
.ok:    mov si,sp               ; SI = pusha çerçevesi
%if PLY >= 2
        ; 2 ve daha derin aramada puan ve best 16 bittir. İnsanın girişi best'e bir kare kelimesi
        ; (0x7Fxx) yazar; hiçbir puan onu geçemez, bu yüzden insanın eşleşme taramasında hiçbir hamle
        ; "daha iyi" diye kaydedilip girilen hamlenin (inp) üstüne yazılamaz. Eskiden best 8 bitti
        ; ve 1. geçiş insanın bir önceki 5. tuşuyla (terfi taşıyla) puanlıyordu: yeni tuş bir
        ; terfiyi daha iyi puanlatınca yasal hamle ilk denemede reddediliyordu.
        mov ax,[si+14]          ; puan = aldığımız taşın değeri (çerçevedeki AX; move'daki cbw: AH = 0)
        sub ax,bp               ; eksi alt katmanın sonucu (16 bit)
%else
        mov al,[si+14]          ; puan = aldığımız taşın değeri (çerçevedeki AL): büyük olan iyi
%ifdef STDVAL
        mov bl,LO(wtab)         ; 1 hamle derinlikte değer yalnız burada gerekir: türü değere çevir
        xlatb                   ; (BH = TP: rply'nin taraması bıraktı; BX'i popa geri getirir)
%endif
%endif
%if PLY >= 3
        mov di,[si+4]           ; kendi seviyemizin tamponu = inp (çerçevedeki BP)
%else
        mov di,inp
%endif
%if PLY >= 2
        cmp ax,[di+best-inp]
%else
        cmp al,[di+best-inp]    ; 1 derinlikte puan terfi taşına bağlı değil: 1. geçişin best'i yeter
%endif
        jg .rec                 ; daha iyi: kaydet (insanın sırasında olmaz), oynama
        cmpsw                   ; girilen ya da seçilen hamle bu mu?
        jne .m
        cmpsw
        jne .m
%if PLY == 3
        dec cx                  ; CL kök seviyesine geri (rply artırmıştı); CH zaten rakip
%endif
        ; Eşleşti: hamle tahtada kalır ve main'e düşülür (yığını main temizler).
main:
        xor sp,sp
        mov di,board-8          ; çizim DI ile (key ve display DI'ye dokunmaz); tahtadan önceki bir
.l:                             ; çerçeve karesiyle (yeni satır) başlar
        ; Harf: renk ile türü ayır, türün büyük harfini al, rengi küçük harf biti olarak geri ekle
        ; (iki kişilik sürümdeki yöntem).
        mov al,[di]
        and al,0x67             ; UNMOVED ile 3-4. bitler gider: taş = renk|tür, çerçeve = 0x47
        aam 0x20                ; AH = renk (0/1; çerçevede 2), AL = tür (çerçevede 7)
        mov bx,chars
        xlatb                   ; büyük harf
        aad 0x20                ; AL += 0x20 * AH: siyah küçük harf olur; çerçevede işaret biti 1
        jns .c
        add di,byte 7           ; çerçeve: satırın kalan 7 çerçeve karesini atla, satır sonu bas
        mov al,0x0d
        putc
        mov al,0x0a
.c:     putc
        inc di
        jns .l                  ; DI 0x8000'e ulaşınca dur
%if PLY >= 3
%if PLY >= 4
        ; 4 hamle derinlikte seviyeler 0x100'e doğru sayar, yaprak CL = 0 (sarma).
%ifdef SLOWHUMAN
        mov cl,0xfd             ; insan da bilgisayar da tam derinlik
%else
        mov cl,ch               ; bilgisayar (CH = 0x20): kök 0xFD, tam derinlik; insan (CH = 0):
        shr cl,4                ; kök 0xFF, kökün çocukları doğrudan yaprak (yalnız yasallık, hızlı)
        not cl
%endif
%endif
        mov bp,save             ; kök seviyesinin tamponu (yaprak dışı seviyelerde BP = tampon)
        call node               ; yedek (best = FRONT) + 1. geçiş
%else
        ; Konum yedeği: DI çizimden 0x8000 = save ile çıkar.
        mov si,ledger
.bk:    movsw                   ; 255 ya da 256 kelime (save'in ötesi boş bellek, zararsız)
        inc cl                  ; CL 0 ya da 1'den (eşleşme çıkışı) yine 0'a; CH korunur
        jnz .bk
%endif
%ifdef SPIN                     ; tek döngü: 1. geçiş, bilgisayarın 2. geçişi ve insan girişi aynı yerden
%if PLY < 3
        ; 1. geçiş her yasal hamleyi puanlar ve en iyisini best/inp'e yazar. Sıra bilgisayardaysa
        ; 2. geçiş aynı taramayı yapar ve inp'teki hamleyi oynar. Bilgisayarın hamlesi yoksa
        ; bu döngü sonsuza dek döner (oyun biter). Sıra insandaysa insanın hamlesi yalnız inp ile
        ; eşleşerek oynanır, hiçbir hamle kaydedilmez: 1 derinlikte 1. geçiş best'i en büyük değere
        ; getirir (puan terfi taşına bağlı değil), 2 derinlikte giriş best'e 0x7Fxx yazar.
chk:    call root
        test ch,ch
        jnz chk                 ; bilgisayar: 2. geçiş
%else
chk:    test ch,ch              ; (1. geçiş main'deki node'da yapıldı)
        jnz .b
%endif
%else
%if PLY < 3
        call root               ; 1. geçiş: en iyi hamle best/inp'e (insanda da: best en büyük olsun)
%endif
        test ch,ch
        jz inpt
        call root               ; bilgisayar: 2. geçiş inp'teki hamleyi oynar (eşitlik kaydedilmez)
        jc main
inpt:                           ; bilgisayar hamle bulamadıysa buraya düşer: oyun donar
%endif
        ; İnsanın girişi: tam 5 tuş; iki kare inp'e, 5. tuş terfi bekçisine. 2 ve daha derin
        ; aramada çıkış karesinin kelimesi (0x7Fxx) best'e de yazılır: insanın eşleşme taraması
        ; hiçbir hamleyi kaydetmez (bkz. try.ok), girilen hamle silinmez.
%if PLY >= 3
        ; Yığın best'in hemen üstüne alınır (BP = kök tamponu = inp): kareler oraya push edilir.
        ; key'in dönüş adresleri de oraya düşer ama push'larla ezilir; 5. tuşun dönüş adresi
        ; tamponun altındaki boş belleğe düşer.
        lea sp,[bp+best-inp+2]
        call key2
        push ax                 ; çıkış -> best (0x7Fxx: hiçbir puan geçemez)
        push ax                 ; çıkış -> inp+2
        call key2
        push ax                 ; varış -> inp
%elif PLY == 2
        call key2
        push ax                 ; çıkış
        call key2               ; AX = varış
        mov di,inp
        stosw                   ; varış -> inp
        pop ax
        stosw                   ; çıkış -> inp+2
        stosw                   ; çıkış -> best (0x7Fxx: hiçbir puan geçemez)
%else
        call key2
        mov [inp+2],ax          ; çıkış
        call key2
        mov [inp],ax            ; varış
%endif
        call key                ; 5. tuş (ekrana yazılır): kodu terfi bekçisine kaydedilir
%ifdef SPIN
%if PLY >= 3
.b:     call root               ; dönerse hamle oynanmadı (oynanırsa try main'e düşer)
%endif
        jmp chk
%else
        call root
        jc main
        jmp inpt                ; geçersiz giriş: best zaten en büyük, 1. geçiş gerekmez
%endif

        ; try'ın devamı.
try.rec: movsw                  ; yeni en iyi: varış, çıkış, puan -> inp, best
        movsw
%if PLY >= 2
        stosw                   ; puan 16 bit
%else
        stosb
%endif
try.m:  clc                     ; geçerli ama oynanmayacak hamle
%if PLY >= 3
try.u:  popa                    ; BP = kendi seviyemizin tamponu (bayraklar korunur)
        pusha
        lea si,[bp+6]           ; geri yükleme tamponun +6'sından
        mov di,ledger+6
%else
try.u:  mov si,save
        mov di,ledger
%endif
        mov cx,125
        rep movsw               ; konumu geri yükle (best ve inp hariç)
        popa
        jc try.r                ; geçersiz hamle: rok da olamaz
        ; Rok (ayrıntılı açıklama fullchess.asm'de): hiç oynamamış şah yasal bir ilk adım
        ; attıysa, aynı yönde kaleye kadar kareler boş mu, uçta hiç oynamamış kendi kalemiz
        ; mi, şah şu an tehdit altında değil mi? Öyleyse kale şahın geçtiği kareye konur ve
        ; ZF = 1 ile dönülür: üretici şahın ikinci adımını sıradan bir hamle gibi dener.
        pusha                   ; üretecin yazmaçları (AL değer, BX yön, sayaç) try.no'da geri gelir
        mov al,KING|UNMOVED
        or al,ch
        cmp al,[si]             ; hiç oynamamış kendi şahımız mı? (AL = ŞAH|U|renk kalır)
        jne try.no
%if PLY == 1
        mov ah,[bx]             ; AH = bu yönün adımı (yön sayacı popa ile geri gelir)
        mov bx,di               ; BX = varış - adım: yürüyüş ilk adımın karesinden başlar,
        sub bl,ah               ; o kare de boş olmalı (rakip taş varsa rok yok)
        cmp bx,si               ; bu gerçekten şahın ilk adımı mı?
        jne try.no
try.w:  add bl,ah               ; aynı yönde yürü (sayfa içinde, üreteçteki gibi sarar)
        cmp [bx],cl             ; boş mu? (kök katmanında CL = 0)
        je try.w
%else
        mov dl,[bx]             ; DL = bu yönün adımı (AH = 0 kalır: move'daki cbw)
        mov bx,di               ; BX = varış - adım: yürüyüş ilk adımın karesinden başlar,
        sub bl,dl               ; o kare de boş olmalı (rakip taş varsa rok yok)
        cmp bx,si               ; bu gerçekten şahın ilk adımı mı?
        jne try.no
try.w:  add bl,dl               ; aynı yönde yürü (sayfa içinde, üreteçteki gibi sarar)
        cmp [bx],ah             ; boş mu? (AH = 0)
        je try.w
%endif
        xor al,KING^ROOK        ; AL = KALE|U|renk
        cmp al,[bx]             ; yürüyüşün sonunda hiç oynamamış kendi kalemiz mi?
        jne try.no
        pusha
        call rply               ; şah şu an tehdit altında mı?
        popa
        jc try.no
        sub [bx],al             ; kaleyi kaldır (sonuç 0: ZF = 1, CF = 0)
        mov [di],al             ; kaleyi şahın geçtiği kareye koy
try.no: popa
try.r:  ret

        PTABBLK                 ; boot: yalnız initial (tablo açılış kodunda); DOS: hizalı tablo + initial
%ifndef boot
        times ((((($-$$)&255)+TBLEN-1)>>8))*((256-(($-$$)&255))&255) db 0 ; DOS: disp..tablo sonu tek sayfada
%endif
        ; Yön listeleri ve taş tanımları (iki kişilik sürümdeki yöntem). Listeler desc'ten önce:
        ; tanım baytı = 28 * yön sayısı + listenin desc'e uzaklığı (< 28); sq'da aam 28 ikisini
        ; tek komutta ayırır.
disp:   db -33,-31,-18,-14,14,18,31,33
rookd:  db 1,-1,16,-16          ; şah ve vezir: rookd + bishd, 8 yön art arda
bishd:  db 15,17,-15,-17
pawnw:  db -15,-17,-16,-32      ; piyon yönleri: iki çapraz, tek adım, çift adım (bu sırayla)
pawnb:  db 15,17,16,32
%ifdef STDVAL                   ; kod sırasıyla: piyon, kale, fil, şah, at, vezir
desc:   db 28*4+desc-pawnw, 28*4+desc-rookd, 28*4+desc-bishd, 28*8+desc-rookd, 28*8+desc-disp, 28*8+desc-rookd
%else                           ; kod sırasıyla: piyon, at, fil, kale, vezir, şah
desc:   db 28*4+desc-pawnw, 28*8+desc-disp, 28*4+desc-bishd, 28*4+desc-rookd, 28*8+desc-rookd, 28*8+desc-rookd
%endif
        db 0,0                  ; 6, 7: bu kodlar tahtada yok
        db 28*4+desc-pawnb      ; 8: siyah piyon (PAWN|BPAWN)
%if PLY == 1 && %isdef(STDVAL)
        ; Değer tablosu (yalnız 1 derinlik), alma dönüşümünden sonraki koda göre (tür ^ 4): 0 boş,
        ; 1 at, 2 vezir, 5 piyon, 6 kale, 7 fil; 3 ve 4 hiç gelmez. 2+ derinlikte tablo yok: değer
        ; cap'te hesaplanır.
wtab:   db 0,3,9,0,0,1,5,3
%endif
        times -((((disp)-start)^(($-1)-start))>>8) db 0 ; disp..tablo sonu aynı sayfada olmalı (xlatb, adım)
%ifdef STDVAL
chars:  db '.PRBKNQ'            ; türden harf; [7] bir sonraki bayttır: rply'nin ilk baytı 0x80,
%else
chars:  db '.PNBRQK'            ; türden harf; [7] bir sonraki bayttır: rply'nin ilk baytı 0x80,
%endif
                                ; çerçevede +0x40 ile işaret biti 1 olur (bkz. main)

        ; rply: bir alt katman (rakip). Tarafı çevirir, BP'yi sıfırlar (yaprakta rakibin en
        ; değerli alması burada toplanır), CL'yi artırır. 1 derinlikte BP hiç kullanılmaz.
rply:   xor ch,BLACK
%if PLY >= 4
        lea ax,[bp+0x100]       ; bir sonraki seviyenin tamponu (BP = çağıranın tamponu)
        xor bp,bp
        inc cl
        jz root                 ; yaprak (CL 0x100'e sardı)
        xchg bp,ax
        call node               ; yedek + bu seviyenin her hamlesi
%else
%if PLY >= 2
        xor bp,bp
%endif
        inc cx
%endif
%if PLY == 3
        jpe root                ; CL = 3 (iki bit 1: PF = 1): yaprak
        mov bp,save2            ; 2. seviyenin tamponu
        call node               ; yedek + rakibin her cevabı: max(aldığı - bizim en iyi almamız)
%endif
%if PLY >= 3
        mov bp,[bp+best-inp]    ; sonuç = seviyenin best'i (BP seviye boyunca korunur; CF korunur);
        ret                     ; alt bayt yeter: puanlar 8 bit karşılaştırılır
node:   pusha                   ; konumu BP tamponuna yedekle (best ve inp = FRONT), sonra tara
        mov di,bp
        mov si,ledger
        mov ch,1                ; CX = 0x100 + seviye: 257-259 kelime; fazlası bir sonraki seviyenin
        rep movsw               ; tamponuna taşar (o seviye henüz kullanılmıyor, zararsız)
        popa
%endif
        ; root/play: CH tarafının bütün taşlarının bütün hamlelerini üretir.
root:
play:   mov si,board
        mov bh,TP
sq:     mov al,[si]
        and al,0x7f             ; UNMOVED'u at
        xor al,ch               ; kendi taşımızda renk biti 0 olur
        dec ax
        cmp al,BPAWN+1
        jnc nsq                 ; kendi taşımız değil (kendi taşları: 0-5 P F K V A Ş, 8 siyah piyon;
                                ; çerçeve: 0xD7 -> 0x56 ya da 0x76)
        mov bl,LO(desc)
        xlatb                   ; AL = taşın tanımı
        aam 28                  ; AH = yön sayısı (4 ya da 8), AL = listenin desc'e uzaklığı
        sub bl,al               ; BX = yön listesi
%if PLY == 1
        ; 1 derinlikte iki kişilik sürümün adımı: AH = yön sayısı, DX = imleç (DH = tahta sayfası,
        ; DL = kare); taşan adım sayfa içinde bir çerçeve karesine sarar. Değer AL'de yeter (cbw yok).
dir:    mov dx,si
step:   add dl,[bx]
        mov di,dx
%else
        mov dl,ah               ; DL = yön sayısı (AH move'daki aam ile yine serbest)
dir:    mov di,si
step:   mov al,[bx]             ; sonraki kare: adım 16 bit eklenir. Tahtadan taşan adım ya
        cbw                     ; sayfadaki çerçeveye ya da tahtanın önündeki, çerçeve değeriyle
        add di,ax               ; dolu bölgeye (ledger+0x5F..0x7F) düşer: sınır kontrolü gerekmez
%endif
        mov al,[di]
        test byte [si],6        ; piyon mu? (yalnız piyonda 1. ve 2. bitler 0)
        jnz pawn.np
        ; Piyon: hamle türü yön baytından (iki kişilik sürümdeki yöntem): tek sayı çapraz,
        ; +-16 tek adım, +-32 çift adım.
pawn:   test byte [bx],1
        jnz .d                  ; çapraz
        test al,al              ; ileri: hedef boş olmalı; doluysa kalan yönler de ileri, bitir
        jnz nsq
        test byte [bx],0x1f
        jnz move                ; tek adım
        test si,0x60            ; çift adım: çıkış satırının 5. ve 6. bitleri eşit mi (satır 1 ya da 6)?
        jpe move                ; (piyon kendi rengine göre yanlış satırdaysa hedef çerçeveye düşer)
.d:     test al,al              ; çapraz dolu: alma denetimi (izinsiz çift adım buraya AL = 0 ile düşer)
        jnz cap
.ep:    cmp di,[enp]            ; çapraz boş: yalnız geçerken alma olabilir
        jne next                ; (geçerken almada AL = 0: aşağıda move'a gider)
.np:    test al,al
        jz move                 ; boş kareye hamle
        ; Hedefte bir şey var: rakip taşı mı, kendi taşımız mı, çerçeve mi, rakip şahı mı?
cap:    xor al,ch
%ifdef STDVAL
        and al,0x77             ; UNMOVED'u ve siyah piyon işaretini at
        ; İki kişilik sürümdeki dönüşüm: rakip taşı tür^4 (1..7), rakip şahı 0, kendi taşı ve
        ; çerçeve 8 ya da daha büyük (değer tablosu bu koda göre).
        xor al,BLACK|KING
        cmp al,8
        jnc next                ; kendi taşı ya da çerçeve: bu yön bitti
        cmp al,1
        jc nsq.r                ; rakip şahı alınabiliyor: CF = 1, ZF = 0 (önceki hamle geçersiz)
%if PLY >= 2
        ; Alınan taşın değeri, tablosuz: x = 1 at, 2 vezir, 5 piyon, 6 kale, 7 fil ->
        ; (x + 14) ^ 0xD5 = 218, 197, 198, 193, 192 -> mod 9 = 2, 8, 0, 4, 3 -> | 1 = 3, 9, 1, 5, 3.
        ; (Boş kare buraya gelmez: move'a AL = 0 ile gider.) AH'yi aam bozar, move'daki cbw düzeltir.
        add al,14
        xor al,0xd5
        aam 9
        or al,1
%endif
%elif PLY == 1
        ; 1 derinlikte puan yalnız sıralama için: değer = tür + 0x79 (P 7A, N 7B, B 7C, R 7D, Q 7E)
        ; aynı sırayı verir. and 0x27: rakip 0x21..0x26, kendi 1..6, çerçeve 0x27 ya da 0x07.
        and al,0x27
        add al,0x59             ; rakip 0x7A..0x7F (şah 0x7F), kendi 0x5A..0x5F, çerçeve 0x80 ya da 0x60
        cmp al,0x60
        jle next                ; kendi taşı ya da çerçeve (işaretli <= 0x60): bu yön bitti
        cmp al,0xff             ; AL + 1: yalnız şahta 0x80 (SF = 1; CF = 1, ZF = 0)
        js nsq.r                ; rakip şahı alınabiliyor: önceki hamle geçersiz
%else
        and al,0x77             ; UNMOVED'u ve siyah piyon işaretini at
        sub al,BLACK            ; AL = rakip taşının türü (şah en büyük); kendi taşı, çerçeve: > 6
        cmp al,KING
        ja next                 ; kendi taşı ya da çerçeve: bu yön bitti
        jne move                ; rakip taşını alma hamlesi
        cmp al,KING+1
        ret                     ; rakip şahı alınabiliyor: CF = 1, ZF = 0 (önceki hamle geçersiz)
%endif
move:
%if PLY >= 2
        cbw                     ; AH = 0 (değer küçük ve pozitif); STDVAL yoksa değer = tür kodu
%endif                          ; (1 derinlik: AH yön sayacı, değer AL'de; STDVAL ile try.ok'ta tablodan)
%if PLY >= 2
%ifdef OR2
        or bp,ax
%else
        cmp ax,bp               ; her katmanda en büyük alma (yalnız yaprakta kullanılır;
        jle .k                  ; üst katmanlarda BP try'da korunur, önemsiz)
        mov bp,ax
.k:
%endif
%endif
%if PLY == 3
        test cl,cl
        jpe cont                ; CL = 3 (kök 1, ikinci 2): yaprak
%elif PLY >= 4
        test cl,cl
        jz cont                 ; yaprak
%else
        test cl,cl
        jnz cont                ; yaprak: yalnız şah alma ve en iyi alma
%endif
        call try
        je step                 ; rok hazırlandı: şahın ikinci adımı (geçersizde ZF = 0)
cont:                           ; AL = alınan taşın değeri: 0 yalnız boş hedefte
%if PLY == 1 && !%isdef(STDVAL)
        ; Tek denetim: boş hedef ve kayan taş (fil 3, kale 4, vezir 5) ise aynı yönde devam. Almada
        ; AL = 0x7A..0x7E (6. bit 1): OR'dan sonra da 6. bit 1 kalır, karşılaştırma tutmaz. Taş
        ; baytında 6. bit hiç yok (renk 0x20, UNMOVED 0x80, siyah piyon 0x08).
        or al,[si]
        and al,0x47             ; tür (1..6) + 6. bit
        sub al,BISHOP
        cmp al,3
        jc step                 ; 0, 1, 2: fil, kale, vezir ve boş hedef
%else
        test al,al
        jnz next                ; bir taş alındı: bu yön bitti
%ifdef STDVAL
        test byte [si],2        ; kayan taş mı (kale 2, fil 3, vezir 6)? öyleyse aynı yönde devam
        jnz step
%else
        mov al,[si]             ; kayan taş mı (fil 3, kale 4, vezir 5)? t = AL & 7 (renk, UNMOVED ve
        add al,6                ; siyah piyon bitleri 3. bitten yukarıda kalır): t + 6 = 9, 10, 11
        shl al,6                ; kayanlarda 2. bit 0, alt iki bit 0 değil; piyon 7, at 8, şah 12 değil.
        ja step                 ; CF = (t+6)'nın 2. biti, ZF = alt iki bit 0: CF = ZF = 0 ise kayan taş
%endif
%endif
next:   inc bx                  ; sıradaki yön
%if PLY == 1
        dec ah
%else
        dec dl
%endif
        jnz dir
nsq:    inc si                  ; sıradaki kare
        jns sq
.r:     ret                     ; son hücre çerçeve: CF = 0

        ; key2: iki tuş okur ve kareye çevirir (AX). key: bir tuş okur, ekrana yazar.
        ; key2 önce key'i çağırır (dosya harfi), sonra aşağı düşerek ikinci tuşu (yatay) okur.
        ; Kare hesabı iki kişilik sürümdekiyle aynı (aad 0xf0).
key2:   call key
key:
%ifdef bios
        mov ah,0
        int 0x16                ; AL = karakter, AH = tarama kodu
        mov [pkey],ah           ; terfi için tarama kodu (R/B/N, başkası vezir); son 5. tuş kalır
display:                        ; (tahta çizimi de buradan girer: karakteri yazar)
        pusha
        mov bh,0
        mov ah,0x0e
        int 0x10
        popa
        and al,0x0f             ; harf -> 1..8 (büyük ve küçük harf aynı)
        xchg al,bl              ; AL = bir önceki tuş (dosya), BL = bu tuş
        aad 0xf0                ; AL = dosya - 16 * AH; AH rakamın tarama kodu = yatay + 1 (1: 02 .. 8: 09)
        add ax,0x7e8f           ; a1: 1 - 16*2 + 0x8f = 0x170 -> AX = 0x7f70 (satır 7, sütun 0).
                                ; Geçerli her tuşta toplama taşar (AH = tahta sayfası 0x7f);
                                ; taşmayan çöp tuş 0x7e sayfasına düşer, hiçbir hamleyle eşleşmez
%else
        mov ah,1
        int 0x21                ; oku ve ekrana yaz
        or al,0x20              ; DOS: küçük harf (rakamlar değişmez)
        mov ah,al
        xchg al,[pkey]          ; AL = bir önceki tuş; bekçi = bu tuş (terfi için; son 5. tuş kalır)
        aad 0xf0                ; AL = harf - 16 * rakam
        add al,0x1f             ; 'a' - 16*'1' + 0x1f = 0x70 = a1
        mov ah,board>>8
%endif
        ret                     ; AX = kare (DI ve BP'ye dokunulmaz: 3 hamle derinlikte seviye tamponu)
%ifdef boot
        times 510-($-$$) db 0   ; kod 510 baytı aşarsa nasm burada hata verir
        dw 0xaa55               ; açılış imzası
%endif
