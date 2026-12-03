# L1 Boot Satranç — 512 baytlık x86 boot sektöründe FideLite L1 kurallarıyla satranç

> **Geliştirme kaydı (Türkçe).** Proje 19.11.2026'da **FullChess** adıyla yeniden düzenlendi; güncel
> kullanım bilgisi İngilizce `README.md`'de. Bu kayıt eski adları kullanır. Eşleme:
>
> | Bu kayıtta | FullChess reposunda |
> |---|---|
> | `src/l1yeni.asm`, `src/l1bot.asm` | `src/fullchess.asm`, `src/fullchess-cpu.asm` |
> | `derle.sh`, `regresyon.sh`, `TEST_SONUCLARI.txt` | `build.sh`, `test.sh`, `TEST_RESULTS.txt` |
> | `arac/`, `notlar/` | `tools/`, `docs/notes-tr/` |
> | `ii_sonuc_50_donme` (ana) | `bin/fullchess.bin/.img`, `bin/fchess.com` |
> | `bot_light_ply1` (ana) | `bin/fullchess-cpu.bin/.img`, `bin/fcvscpu.com` |
> | `ii_sonuc`, `ii_sonuc_50`, `ii_sonuc_donme` | `bin/extras/2p`, `2p50`, `2pflip` |
> | `ii_light`, `ii_light_redraw` | `bin/extras/2plight`, `2plightr` |
> | `bot_light_ply2`, `_ply2or`, `_ply3`, `_ply3or`, `_ply4`, `_ply4or` | `bin/extras/cpu2`, `cpu2or`, `cpu3`, `cpu3or`, `cpu4`, `cpu4or` |
> | `botfuzz.py` çıktısı `bot-spin-sonu` | `bot-spun` |
>
> **Atomchess makine kodu karşılaştırması; 1 derinlikli botta iki kişilik alfabe denemesi (03.12.2026,
> gece).** Yöntem (`tools/overlap.py`): iki NASM listesinden komutlar alınır (veri satırları atılır),
> baytlar ikiliden okunur, her komut ndisasm ile çözülür; dallanma hedefleri `REL`, programın kendi
> imajını gösteren sayılar `ADR` olur (adresler yok sayılır). Ölçü: en az 4 aynı komutluk diziler
> (bizim baytlarımız) ve en uzun ham ortak bayt dizisi. Atomchess deposundaki (nanochess/toledo-atomchess,
> son commit 15.12.2019) bütün derlemelerle: boot (356 B), HACK boot (330), COM (352), HACK COM (326),
> Reloaded (779). İki kişilik ana sürümde GitHub'daki hâl için 35 B çıktı; 25.11'deki ölçümle aynı.
>
> | Sürüm (boot / COM, en az 4 komutluk ortak dizi) | GitHub'daki hâl | Birinci tur sonu | İkinci tur | Şimdi |
> |---|---|---|---|---|
> | `fullchess-light` | 35 / 12 B | 24 / 12 B | 24 / 12 B | **0 / 0** |
> | `fullchess` | 35 / 12 B | 24 / 12 B | 24 / 12 B | **0 / 0** |
> | `fullchess-cpu` | 38 / 19 B | 20 / 18 B | 20 / 18 B | **0 / 0** |
> | `fullchess-cpu3` | 38 / 19 B | 27 / 19 B | 27 / 19 B | **0 / 0** |
>
> Kalan ortak diziler şunlardı: kurulumun başı `stosb; loop; mov si,initial; mov di,board; mov cl,8;
> lodsb` (12 B, hepsinde); BIOS tuş okuma ve yankı `mov ah,0; int 16h; pusha; mov ah,0Eh; mov bh,0;
> int 10h; popa` (8–12 B); 3 derinlikte üreteç döngüsünün sonu `dec dh; jnz; inc si; jns` (7 B); 1
> derinlikli botun DOS başlangıcı `mov cx,di; push di; pop ax; and al,0x88` (6 B). Sonuncusu birinci
> turda benim getirdiğim bir gerilemeydi: 02.12'de botların doldurması tam bu yüzden `mov ax,di`'ye
> çevrilmişti; 1 derinlikte dalsız doldurmayı iki kişilik sürümden alırken `push di; pop ax` geri geldi.
> GitHub'daki hâlde ayrıca satır sonu basımı + döngü sonu (`call; mov al,0x0a; call; inc si; jns`, 11 B)
> vardı; birinci turda çizim DI'ye geçince kalkmıştı.
>
> Düzeltme (hepsi 0 bayt, davranış aynı): doldurmada `push di; pop ax` yerine `mov ax,di` (dört sürüm);
> kurulumda önce `mov di,board`, sonra `mov si,initial`; BIOS yankısında önce `mov bh,0`, sonra
> `mov ah,0x0e`; 2+ derinlikte yön sayacı DH yerine DL. Sonuç: dört sürümde, boot ve COM, Atomchess'in
> beş derlemesiyle en az 4 komutluk ortak dizi yok. En uzun ham ortak bayt dizisi 4–5 B: `mov ah,0;
> int 16h; pusha` (BIOS tuş okuma), `xor ch,0x20; inc cx` (taraf değiştir, derinliği artır),
> cpu3'te doldurmanın `and al,0x88; jz; mov al,` kısmı. README'nin Credits bölümünde Atomchess'e yazılı
> fikirler (0x7F00 sayfası ve işaret bitiyle biten döngüler, yeni satır başlatan çerçeve, kurulum
> döngüsünün biçimi, piyon yönlerinin sırası) fikir olarak duruyor; makine kodunda ortak dizi kalmadı.
> Öbür programlar (BootChess, LeanChess, AttoChess, ChessLin) bu kez yeniden ölçülmedi (02.12'de 0).
> Doğrulama: boyutlar aynı; `test.sh` 24/24 satır aynı, `check.py full` 38/38 ve her satır aynı sayılar,
> kenar durum testlerinin her sonuç satırı ikinci turdakiyle aynı (`TEST_RESULTS.txt`, Part 10).
>
> İki kişilik alfabe denemesi (1 derinlikli bot, P1 R2 B3 K4 N5 Q6): kazançlar birleşik `cont` testi
> (`or al,[si]; and al,0x42; cmp al,2; je`, 10 yerine 8 bayt) ve boot terfi tablosunda `adc ax,ax`
> dolgusu yerine `cld` (−1). Bedel: alma testi değer sırasını da vermeli (P < N < B < R < Q; kodlar
> 1, 5, 3, 2, 6). Arama (`tools/search/ordcap.c`, `remap3.c`): [and][op][cmp] jA [op] jB ailesinde 2 ek
> komuta kadar yok; en kısası 18 bayt: iki kişilik alma testi (12) + `xor al,2; add al,2; xor al,0x4d`
> (P 0x44, N 0x48, B 0x4A, R 0x4B, Q 0x4F; 6. bit 1, birleşik test çalışıyor). Denendi: bu derleme aynı
> oyunları oynuyor (test.sh'nin 30 oyunluk satırı aynı) ama **459/444** bayt (şimdiki 456/439): boot +3,
> DOS +5 (DOS'ta terfi tablosu 4 girişli). Uygulanmadı.
>
> **İkinci küçültme turu (03.12.2026, akşam).** "Kesin en küçük" denen yerlere dokunmadan, kısalabilecek
> yerler yeniden tarandı; birkaç parçada kısa komut dizileri kaba kuvvetle arandı (`tools/search/*.c`).
> Kazançlar (boot / .COM):
>
> | Teknik | Kazanç | Nerede |
> |---|---|---|
> | Boot `key`'in sonu: `add al,0x8f` + `mov ah,0x7f` yerine `add ax,0x7e8f` (aad'den sonra AH = 0; geçerli her tuşta toplama taşar, AH = 0x7F; taşmayan çöp tuş 0x7E sayfasına düşer ve eskiden de çerçeveye düşüyordu: hiçbir hamleyle eşleşmez) | −1 / 0 | dört sürüm |
> | Piyon bloğu `cap`'in önünde: `cap` doğrudan `move`'a düşer, şah alma mevcut bir `ret`'e `jc nsq.r` ile gider (CF = 1, ZF = 0 aynen; birinci turda `jz` + `jc ret` denemesi yerleşim yüzünden +1 çıkmıştı, piyon bloğunu öne almak bunu çözdü) | −1 / −1 | iki kişilik, cpu3 |
> | 1 derinlikte `rply`'deki `xor bp,bp` ölü koddu (BP 1 derinlikte hiç okunmuyor) | −2 / −2 | cpu |
> | 2+ derinlikte değer tablosu yok: `cap`'te `add al,14; xor al,0xd5; aam 9; or al,1` (x = 1, 2, 5, 6, 7 → 3, 9, 1, 5, 3; 8 bayt, kaba kuvvetle bulundu, 6 bayt ya da daha kısası yok). 8 baytlık tabloyla 5 baytlık `push bx/mov bl/xlatb/pop bx` gitti; boş kare formülden geçmez (AL = 0 kalır) | −5 / −5 | cpu3 (1 derinlik + STDVAL tabloyu tutar) |
> | 1 derinlikte alma testi: `and al,0x27; add al,0x59; cmp al,0x60; jle next; cmp al,0xff; js nsq.r` (12 bayt, eskisi 13). Alınan taşın değeri 0x7A..0x7E: sıra (P < N < B < R < Q) aynı, 1 derinlikte yalnız sıra önemli | −1 / −1 | cpu |
> | 1 derinlikte `cont` tek test: `or al,[si]; and al,0x47; sub al,3; cmp al,3; jc step` (10 bayt). Almada AL'nin 6. biti 1, taş baytında 6. bit hiç yok: "boş hedef ve kayan taş" tek karşılaştırma. Önce kayma testi `add al,6; shl al,6; ja` ile 10'dan 9 bayta inmişti; birleşik test ikisinin yerini aldı (14 → 10) | −4 / −4 | cpu |
> | İki kişilik alma testi yeni sabitlerle: `and al,0x2b; add al,0x55; cmp al,0x60; jle next; cmp al,0x76; jc nsq.r` (yine 12 bayt; şah 0x75, alınan taş 0x76..0x7E: 6. bit 1). `cont`: `or al,[si]; and al,0x42; cmp al,2; je step` (8 bayt, eskisi 9) | −1 / −1 | iki kişilik |
>
> Boyutlar (boot/.COM): `fullchess-light` 437/427 → **434**/425, `fullchess` 484/467 → **481**/465,
> `fullchess-cpu` 464/446 → **456**/439, `fullchess-cpu3` 509/493 → **502**/487 (sektörde 8 bayt boş).
> Derlenmeyenler de küçüldü; 4 derinlik standart değerlerle artık sığıyor: 510 (OR 506), 1–5
> değerleriyle 508 (OR 504), SLOWHUMAN 505 (OR 501). Bunlar bu turda sınanmadı.
>
> **Kural:** Bu turda yön listelerinin bayt paylaşması da yeniden bulundu (filin −15, −17'si beyaz
> piyon listesinin ilk iki baytı: her sürümde −2). Bu, README'deki "Shorter tricks we leave out"
> tablosunda ChessLin'e yazılı hile; ölçüldükten sonra geri alındı, kodda yok. Öbür kazançların hiçbiri
> o tablodaki hilelerden değil: değer formülü harf değil taş değeri hesaplıyor ve aramayla bulundu;
> alma testi sabitleri ve birleşik `cont` testi de öyle.
>
> Denenip bırakılanlar: değer formülünün 7 baytlık hâli (6 bayta kadar tam arama + son komutla 8: yalnız
> 8 baytlık 4 çözüm); şah testini formülün ilk komutuna katmak (`sub al,1` ya da `sub al,129` şahı
> ayırıyor ama kalan formül yine 8 bayt); iki kişilik alma testi 11 bayt (aranan ailede yok); cpu3'te
> tek `cmp` + iki sıçramalı 10 baytlık alma testi (var ama piyon/at ve kale/vezir aynı değeri alıyor:
> formül ayıramaz); cpu3'te birleşik `cont` (hiçbir k için k·{1,3,5,9} ortak boş bit taşımıyor); 1
> derinlikli botu iki kişilik alfabeye geçirmek (kayma testi 5 bayt, terfi tablosunda `adc ax,ax`
> dolgusu gider, −6; ama değer sırasını da veren alma testi aranan ailede 14 bayta kadar yok, net kazanç
> en çok 2 bayt kalırdı: yapılmadı); tanım
> tablosu yerine formül (6 bayta kadar yok) ve `desc[8]`'i `initial[0]` ile örtüştürmek (liste
> uzaklıkları tutmuyor); `sq` süzgeci + 7 girişli tablo (bulunamadı, arama tam değil);
> `jmp short main`'i kaldırmak (try'dan `je main` 130 bayt: menzil dışı); geri yüklemeyi yedek
> döngüsüyle yapmak (aynı boy); FLIP maskesi (yine kısalmadı).
>
> **Doğrulama (eşdeğerlik):** `test.sh` 24 satırın 24'ü turdan önceki çıktıyla aynı (aynı oyunlar, aynı
> hamleler); `check.py full` 38/38 ve her satırın sayıları turdan öncekiyle aynı (perft d4 / d3, klavye,
> rastgele ve bilgisayar oyunları, terfi tuşları); kenar durum testleri (`tools/edge/`) dosya dosya aynı
> sayılar: 95.015 deneme, 10.760 bilgisayar hamlesi, 61 konumda d3 perft (her çocuk konum), gerçek
> oyunla 50 hamle, terfi tuşu değişince reddedilen yasal hamle yok: hepsi 0 hata (`TEST_RESULTS.txt`,
> Part 9). Ara adımlarda her değişiklikten sonra hızlı kontrol (`check.py` + kenar alt kümesi) ve ilgili
> `test.sh` satırları yeniden koşuldu.
>
> **Dört sürüm ve küçültme turu (03.12.2026, öğleden sonra).** Sürüm seti 4'e indi: iki kişilikte en küçük
> (`fullchess-light`, `-DLIGHT`) ve en büyük (`fullchess`, `-DFIFTY -DFLIP`), botta en küçük (`fullchess-cpu`,
> 1 derinlik, değerler 1–5) ve en büyük (`fullchess-cpu3`, 3 derinlik, 1/3/3/5/9). Öbür birleşimler yalnız
> bayrak olarak kaynakta duruyor; `build.sh`, `test.sh` ve `tools/sizes.txt` dört sürüme göre. Kazançlar:
>
> | Teknik | Kazanç | Nerede |
> |---|---|---|
> | `key` kareyi AX'te döndürür (`xchg di,ax` yok) ve DI'ye dokunmaz; girişte `push ax`, 1 derinlikli botta `mov [inp],ax` (A3, 3 bayt) | −1 (1 derinlikli botta −3) | hepsi |
> | Tahta DI ile çizilir: çizim bitince DI = 0x8000 = save, yedeklemeden önceki `mov di,si` gitti | −2 | iki kişilik, 1 derinlikli bot (3 derinlikte yedeği `node` alır) |
> | 1 derinlikli bot iki kişilik sürümün adımını kullanır: AH = yön sayacı, DX = imleç (`add dl,[bx]; mov di,dx`); `mov dh,ah` ve `cbw` gitti, e.p. ve rokta sıfır için CL (kökte 0) | −4 | `fullchess-cpu` |
> | 1 derinlikli botta FRONT = 0xFF: puanlar negatif olmadığından best −1'den başlayabilir; doldurma iki kişilik sürümdeki gibi dalsız (`neg al; salc`) | −1 | `fullchess-cpu` |
>
> Boyutlar (boot/.COM): `fullchess-light` 440/428 → **437**/427 (DOS'ta tablo hizalama dolgusu farkı yuttu),
> `fullchess` 487/470 → **484**/467, `fullchess-cpu` 474/456 → **464**/446, `fullchess-cpu3` 510/494 → **509**/493
> (sektörde yine 1 bayt boş). Derlenmeyen birleşimler de küçüldü; 4 derinlik + 1–5 değerleri yeniden tam 510.
> **Doğrulama:** `check.py full` 38/38 (dört sürümde perft d4, 3 derinlikte d3); `test.sh` 24 satırın 24'ü
> turdan önceki çıktıyla aynı (aynı oyunlar, aynı hamleler); yeni kenar durum testleri (`tools/edge/`): 95.015
> deneme ve 10.760 bilgisayar hamlesi, 61 konumda d3 perft (her çocuk konum karşılaştırıldı), gerçek oyunla
> 50 hamle (100. yarım hamlede mat `#`), terfi tuşu değişince reddedilen yasal hamle yok: hepsi 0 hata.
> Denenip bırakılanlar (kazandırmadı): `cap`'te şah için `jz` + `jc ret` (yerleşim gerektiriyor, net +1); girişte
> kareleri `pusha` ile yazmak (`key2`'ye `xchg si,di` gerekiyor, net +1); terfi aramasında DI yerine BX ya da SI;
> piyonlara UNMOVED bitiyle çift adım testi (kurulum +1, test −1); yedek ve geri yüklemeyi `inc cl` döngüsüyle
> ortak alt programa almak (+2); FLIP maskesini başka yoldan hesaplamak; 3 derinlikte DX'li adım (yön sayacına
> boş yazmaç yok).
>
> **Yayından sonra düzeltilen hata: bilgisayar sürümlerinde terfi tuşu (03.12.2026).** 2 ve 3 derinlikli
> bilgisayar sürümlerinde (`fullchess-cpu2`, `fullchess-cpu3`; derlenmeyen 4 derinlik de) insanın yasal bir
> hamlesi ilk denemede reddedilebiliyordu; aynı deneme ikinci kez girilince kabul ediliyordu (FIDE 3'e göre
> yasal hamle reddedilmemeli). Neden: insanın sırasında 1. geçiş her hamleyi insanın **bir önceki** 5. tuşunun
> taşıyla puanlayıp `best`'i en büyük puana getiriyordu; eşleşme taraması ise **yeni** 5. tuşla puanlıyordu.
> Terfi taşı puanı değiştirir: 2 derinlikte rakibin alabileceği terfi taşının değeri, 3 derinlikte ayrıca
> rakibin arama içindeki terfileri de (bilgisayar insanın son 5. tuşunun taşına terfi eder). Yeni taşla bir
> hamle 1. geçişin en iyisini geçince `jg .rec` onu kaydedip girilen hamlenin (`inp`) üstüne yazıyordu.
> Örnekler: cpu2'de `3bkr2/4P3/8/8/8/8/8/K3R3 w` konumunda `e7d8n` (ya da `e1e4` + `r`) reddedildi, tekrarı
> oynandı; cpu3'te bir önceki 5. tuş N iken `r3k2r/8/8/8/8/K7/6p1/3R3R w` konumunda `a3b3⏎` reddedildi
> (beyazın terfisi bile yok: siyahın g1 terfileri). Sıklık (terfisi olan rastgele konum, 5. tuş N/R/B): cpu2
> %10, cpu3 %7. 1 derinlikte puan terfi taşına bağlı değil: `fullchess-cpu` ve `fullchess-cpu1`'de hata yoktu.
> Bulan: konumu ana döngüye yükleyip her denemeden sonra bütün durumu python-chess ile karşılaştıran yeni
> uçtan uca test (eski testler insanın 5. tuşunu bir hamleden ötekine değiştirmiyordu).
>
> **Düzeltme (+1 bayt, yalnız 2+ derinlik):** puan ve `best` 16 bit (`mov ax,[si+14]`, `cmp ax,[di+best-inp]`,
> `try.rec`'te `stosw`: hepsi eskisiyle aynı boy). İnsanın girişi çıkış karesinin kelimesini (0x7Fxx) `best`'e
> de yazar: 3 derinlikte bir `push di` daha (yığın `best`'in üstünden başlar: `lea sp,[bp+best-inp+2]`),
> 2 derinlikte `inp`, `inp+2`, `best` üç `stosw` ile. Hiçbir puan 0x7F00'ü geçmediği için insanın eşleşme
> taramasında hiçbir hamle kaydedilmez. Bilgisayarın puanları değişmez: 8 bitte de taşma yoktu; "rakibin yasal
> cevabı yok" bonusu −41 yerine 0xD7D7 (−10281) ile ölçülür ve aynı sırayı verir. `tools/perft.py` 3+
> derinlikte `best`'i 16 bit 0x7F7F yazar. Boyutlar (boot/.COM): cpu2 490/474, cpu3 **510**/494 (sektör tam
> dolu); derlenmeyenler: OR'lu 2 derinlik 486/470, OR'lu 3 derinlik 506/490, 4 derinlik 518 (OR 514), 1–5
> değerli 4 derinlik 511 (artık sığmıyor; OR 507), SLOWHUMAN + OR 509. cpu, cpu1 ve iki kişilik sürümler bayt
> bayt aynı.
>
> **Doğrulama:** `test.sh` eski ve yeni derlemede 52 satırın 52'si aynı (aynı oyunlar, aynı hamleler);
> `check.py` hızlı 66/66; `check.py full --only fullchess-cpu2,fullchess-cpu3` 16/16 (cpu2'de perft d4).
> Yeni uçtan uca test: düzeltmeden önce cpu2'de 44, cpu3'te 4 hata (hepsi bu tür), sonra 0 (cpu2 22.353
> deneme / 7.570 bilgisayar hamlesi, cpu3 5.398 / 2.031). Terfili rastgele konumlarda ilk denemede reddedilen
> yasal hamle: cpu2 %10 → %0, cpu3 %7,3 → %0, 4 derinlik (derlenmiyor) da → %0. Eski ve yeni derlemeye aynı beyaz
> ve her hamlede aynı 5. tuş: bilgisayar 92 oyunun 92'sinde aynı oynadı (7.027 yarım hamle).
> **Ders:** "her girdi" testi terfi tuşunun yalnız terfi hamlesine değil, aynı taramadaki **başka** hamlelere
> etkisini de denemeli. Bilgisayar sürümlerinde değişmez: insanın hamlesini doğrulayan tarama hiçbir hamleyi
> kaydetmez.
>
> **Yayından sonra düzeltilen hata (19.11.2026).** İki kişilik sürümlerde terfi tuşu yalnız Enter ve 1–4
> için tanımlıydı. Diğer tuşlar piyonu piyon bırakıyor, siliyor ya da geçersiz bir koda çeviriyordu
> (ör. `Q` → kale, boşluk → piyon yok olur); bu, FIDE 3.7'ye aykırı bir hamleydi. Düzeltme: 5. tuş artık
> `key` ile okunuyor (AL = tuş & 15, yankılı) ve `imul ax,ax,0x4b; or al,0x9f; aam 7` ile eşleniyor.
> `or al,0x9f` her baytı 9F/BF/DF/FF'den birine çevirir, `aam 7` bunları at/kale/vezir/file → **her tuş
> geçerli bir taş** (`q`/`Q` vezir, `n`/`N` at). Bu değişiklik +1 bayt; `FRONT=0xFF` ve doldurmada
> `jz/mov` yerine `neg al; salc` ile −1 bayt kazanıldı → hiçbir sürümün boyutu değişmedi (ana sürüm yine
> 510). 6 bayta kadar toplam eşleme yok (16 değer üzerinde, bayrak komutları dahil kapsamlı arama; ham tuş
> kodunda 5 bayta kadar yok). Bot sürümleri etkilenmedi: oradaki `inc ax; and al,3; add al,2` zaten her
> tuşu geçerli bir taşa çeviriyor. Yeni test: `tools/promokeys.py` (129 tuş kodu × her iki kişilik sürüm).
> Ders: hedefli testler yalnız belgelenen girişleri denedi; "her olası girdi" testi ayrıca gerekir.
>
> **Harfli terfi ve küçültme turu (25.11.2026).** Terfi arayüzü değişti: 5. tuş **N at, R kale, B fil**
> (büyük/küçük fark etmez), **başka her tuş vezir**. Boot sürümleri BIOS tarama kodunu okur (fiziksel
> tuş; Shift/Ctrl ile de, ör. Ctrl+B fil), DOS sürümleri harfi (`or al,0x20` ile). Bot, insanın son
> 5. tuşunun taşına terfi eder (eski kural). İlk hâli (5. tuş `key` ile ham, `or 0x20`, tablo + bekçi
> taraması) ana sürümü 524 B'a çıkardı; aşağıdaki küçültmelerle **492 B** (18 B boş). Alfabe ve 0x88
> tahta değişmedi; kazanç algoritma ve yerleşimden:
>
> | Teknik | Ana sürümde | Uygulandığı yer |
> |---|---|---|
> | Terfi tablosu açılış kodunun baytlarında: `mov cx,0x3013; cld; xor ax,ax` = `B9 [13 30 FC 31] C0`; ptab = start+1 (LO = 1: eşleşmede DI'nin alt baytı doğrudan taş kodu), bekçi = C0 (her tuşla ezilir), CX = dolgu sayısı | −4 | tüm boot sürümleri; bot: `B9 [13 30 31] C0`, `xor al,1` (Q4 ortada olduğu için 3 girişli tablo + xor dönüşümü) |
> | Terfi araması `try` içinde; `key` 5. tuşun kodunu bekçiye yazar (`promo` değişkeni yok) | −1 | iki kişilik; bot (bekçiyi ana döngü yazar) |
> | Girilen hamle yığının dibinde: `xor sp,sp; call key2; push di; call key2; push di` (`inp` = 0xFFFC) | −5 | iki kişilik |
> | `key2`'den `xchg si,di` çıktı (kareler hemen saklanıyor) | −2 | hepsi (bot: `mov [inp+2],di` / `mov [inp],di`) |
> | Tutma çıkışı: `try`'ın başı `main`'in hemen önünde, eşleşme `main`'e düşer; `sub sp,-18; dec cx; ret` ve `jc main` yok (açılış `jmp short main` ile atlar) | −4 | iki kişilik; bot: `jmp main` + `main`'de `xor sp,sp` |
> | Yedek döngüsü `movsw; inc cl; jnz` (pusha/popa yok; 255-256 word, CL'yi kendisi 0'lar → tutma çıkışında `dec cx` yok); kaynak işaretçisi çizim sonundaki SI = 0x8000 | −4 | iki kişilik; bot ply1–2 |
> | Ekran: çerçeve hücresi `cmp al,0x0d` yerine `add al,[di]`'nin taşmasından (0x0E+0xFF) | −2 | hepsi |
> | 50 hamle: `adc al,0xff; salc; inc [hm]; or [hm],al` (sıfırlama dalı yok); sayaç ledger+0 → ana döngüde `cmp byte [si],X` | −3 | FIFTY sürümleri |
> | `try` içinde SI serbest: `mov si,tbase` → enp/hm `[si]`, `[si+8]` | −3 | hepsi |
> | Geçerken almada `mov [bx],cl` (try'da CL = 0) | −1 | iki kişilik; bot ply1–2 |
> | Üreteçte yön işaretçisi doğrudan BX (adımda `mov bl,dl` yok; rok BX'i push/pop ile korur) | −2 | hepsi |
> | Şah alınınca `cmp al,8` (CF=1, ZF=0) → üreteçte `try` sonrası `jc cont` yok | −1 | hepsi |
>
> Boyutlar (boot / .COM): fullchess 492/476, 2p 466/450, 2p50 481/465, 2pflip 477/461, 2plight 444/436,
> 2plightr 444/436; fullchess-cpu 480/463, cpu2 488/471, cpu2or 484/467, cpu3or **510**/496 (harfli terfiyle
> yeniden sığdı), cpu3 (514)/500, cpu4or –/513, cpu4 –/517.
>
> Bu turda bulunan hatalar: (1) yerleşim değişince LIGHT sürümlerinde yön tabloları 256 baytlık sayfa
> sınırını aştı (TP `chars`'ın sayfasıydı; ayrıca `mov bl,LO(offsets-4)` + `xlatb` sayfa başında taşar).
> Düzeltme: TP = `offsets`'in sayfası; boot'ta `offsets-4..pawnb` tek sayfada değilse derleme hata verir,
> DOS'ta gerekirse dolgu eklenir. (2) Test kancası: Unicorn'da çalışma sırasında eklenen kod kancaları
> önceden çevrilmiş bloklarda tetiklenmez; teşhis kancaları `emu_start`'tan önce kurulmalı.
> Kazandırmayanlar: alfabe (kısıtlar 4 dizilime kilitliyor; iki kişilik alfabede 3 girişli tablo dönüşümü
> yok), ekran tablosunu açılış koduna gömmek (baytlar boş komut olarak kalıyor, kazanç 0), tabloyu 0x101'e
> hizalamak (yerleşim tutmadı; açılış kodu çözümü daha iyi). Testler: `run16.py` int 16h'de AH = ABD düzeni
> tarama kodu; `promokeys.py` boot için tarama kodu, DOS için harf kuralı; yeni `botpromo.py` (botun tek
> hamlesi terfi olan konum, 10 tuş). Gerçek BIOS: QEMU + SeaBIOS'ta Shift+N, r, Shift+B, Enter doğrulandı.
>
> **Özgünleştirme turu (25.11.2026, akşam).** Atomchess, BootChess, LeanChess, AttoChess ve ChessLin
> kaynakları derlenip makine kodu karşılaştırıldı (adresler yok sayılarak). İlgisiz programlarla en uzun
> ortak bayt dizisi 3–4 bayt; Atomchess'le 16 bayttı ve iki kişilik ana sürümde en az 4 komutluk aynı
> diziler 78 bayt tutuyordu (tuş → kare, taş seçimi, piyon sınıflama, ekran tablosu). Bunlar kendi
> tekniklerimizle yeniden yazıldı:
>
> | Parça | Yeni yazım | Ana sürümde |
> |---|---|---|
> | Tuş → kare | `aad 0xF0`: AL = dosya − 16 × yatak; önceki tuş BL'de (boot) / terfi bekçisinde (DOS); `key2` = `call key` + düşerek ikinci tuş. Boot'ta yatak rakam tuşunun tarama kodundan (1 = 02 … 8 = 09) | boot 0, DOS −1 |
> | Ekran | `and al,0x67; aam 0x20` (AH renk, AL tür) → düz harf tablosu `.PRBKNQ` → `aad 0x20` (renk küçük harf biti olarak geri); çerçeve işaret bitiyle (`jns`), CR/LF açıkça; tablonun 8. baytı arkasındaki bayttan (boot: initial[0] 0x82, DOS: 'r') | +1 |
> | Piyon sınıflama | Yön baytından: tek = çapraz, ±32 = çift adım; piyonluk `test byte [si],6` | +3 |
> | Taş seçimi | Taş başına tanım baytı `28 × yön sayısı + liste yeri`; `xlatb` + `aam 28` → AH sayaç, AL yer; siyah piyon tahtada `0x29` (işaret biti 0x08), kendi tanımı (indeks 8; 6–7 boş) | −3 |
> | Adım | Hedef DX'te (DH tahta sayfası, DL kare): `add dl,[bx]; mov di,dx`; sayaç AH'de (`dec ah`), `try` çift adımı `dec ah` ile tanır; rok kaleyi ararken `pusha`/`popa` (AH korunur) | 0 |
> | DOS dolgu sayısı | `mov cx,di` (adres = sayaç) yerine `mov ch,2` | 0 |
>
> Sonuç (boot / .COM): fullchess **493**/476, 2p 467/450, 2p50 482/465, 2pflip 478/461, 2plight 445/431,
> 2plightr 445/431 (ilk hâl 492/476 …; arada +4 sürümü 496/479 idi, taş seçimi onu 3 bayt geri aldı).
> Atomchess'le en az 4 komutluk aynı diziler 78 → **35 bayt**; kalan üçü genel kod (BIOS tuş okuma +
> yankı, kurulumun başı `mov si / mov di / mov cl,8 / lodsb`, satır sonu basma). En uzun birebir dizi
> 12 bayt (BIOS çağrısı).
>
> Hâlâ Atomchess'ten gelen fikir/iskelet (README Credits'te anılıyor): tahta sayfası 0x7F00 ve döngülerin
> 0x8000'de işaret bitiyle bitmesi, çerçeve karesinin yeni satır başlatması (`add si,7`), kurulum
> döngüsünün biçimi (renkler ters), piyon yönlerinin sırası (yakalama, yakalama, ileri, çift). Bot
> sürümü (`fullchess-cpu.asm`) henüz eski çekirdekte: taş seçimi, adım, piyon, tuş → kare, harf tablosu
> Atomchess türevi; sıradaki iş. Önceki teknik: ChessLin (Poudade, 2016) koordinatı `sub ax,3161h; aad 16`
> ile çeviriyor; bizim `aad 0xF0` ondan bağımsız bulundu ve README'de anılıyor.
>
> Davranış farkı: boot'ta yatak tuşu ana klavyedeki 1–8 (sayısal tuş takımı çalışmaz; AZERTY'de üst sıra
> Shift'siz çalışır); DOS'ta dosya tuşu harf olmalı (eskiden `5254` = `e2e4` idi). Bot değişmedi.
>
> Taş seçiminde denenip bırakılanlar: siyah piyona ayrı tür kodu 7 (kayan taş bit testiyle çakışıyor:
> 1–7'de her bit 4 kodda); iki tanım tablosu 32 bayt arayla ve `or al,ch` (+7); sonlandırıcılı ya da
> 8'e hizalı biten listeler (+6–9 ya da dolgu); renk bitini 0x80'e taşıyıp yönün işaretiyle denetim
> (8 yönlü dört taşa üç boş kod); tanım tablosunun 2 boş baytını yön tablosuyla örtüştürmek (kazanç 0).
>
> "Alınırsa kısaltır" ölçümleri (README'deki tablo): Atomchess'in piyon sınıflaması (liste yeri +
> `inc`/`cmp`/`dec`, sayaç AH'de olduğu için `inc al`) **−2 B** (491, testler geçti); Atomchess'in
> harf−kod tablosu eski alfabede −1, siyah piyon işaretiyle ek kod ister; taş seçimi ve `imul`/`lea`
> kısaltmıyor (+3, 0/+1). LeanChess/AttoChess'in tablosuz harf (`add`, fil `O`) ve yarım yön tablosu
> (`neg`) ölçülmedi. ChessLin'in 32 bit sıra sabiti 386 ister. BootChess ve Reloaded'da kısaltan bir şey
> bulunmadı; Super Micro Chess'in assembly kaynağı yayımlanmamış.
>
> Testler: `test.sh` tam tur 59 satır, **0 hata** (iki kişilik rastgele oyunların hamle sayıları öncekiyle
> birebir aynı: davranış değişmedi); QEMU + SeaBIOS'ta rok ve geçerken alma oynandı, siyah piyon `p`.

> **Rok hatası, test aracı ve küçültme turu (02.12.2026).**
> **Hata:** Şahın ilk adım karesinde (f1/d1, f8/d8) rakip taş varken rok kabul ediliyordu. İlk adım bir
> alma olarak yasal sayılıyor, rok yürüyüşü o kareyi atlıyor, kale oraya yazılıp rakip taşı siliniyordu
> (ör. `e4 b6 Nf3 Ba6 g3 e6 Bg2 Bf1` sonrasında `e1g1`). Hata iki kaynakta da vardı. Düzeltme 0 bayt:
> `mov bx,si; add bl,ah; cmp bx,di` yerine `mov bx,di; sub bl,ah; cmp bx,si`; yürüyüş artık ilk adımın
> karesinden başlıyor, o kare de boş olmalı. Yeni perft aracı hatayı kendi başına da buldu: eski ikili
> Kiwipete'de d3 97 864 (doğrusu 97 862), d4 4 085 814 (4 085 603), 4. konumda d4 422 337 (422 333) veriyordu.
> **Yeni araçlar:** `tools/check.py` (tek komut: bütün sürümleri derler, boyutu bir önceki kayıtla
> karşılaştırır, uzayan atlamaları uyarır, hızlı ya da tam test yapar); `tools/perft.py` (programın kendi
> hamle üretecinin perft'i: 6 standart konum ve 4. konumun aynalısı, d4'e kadar; d2'ye kadar her çocuk
> konum python-chess ile karşılaştırılır, yanlış düğüm FEN'iyle bildirilir); `tools/inputfuzz.py`
> (yanlış, eksik ve fazla tuşlar, Backspace, sayısal tuş takımı, ok tuşları; README'deki Enter ile
> hizalama kuralı). Hedefli vakalara rakip taşın üstünden rok (3 vaka) eklendi. Yeni hakemler bilerek
> bozulmuş iki sürümle de denendi (yasallık kontrolü kaldırılmış; DOS'ta büyük harf dosya okuması
> bozulmuş): ikisini de yakaladılar. `botpromo.py` artık hata bulunca sıfırdan farklı çıkış kodu
> veriyor; `run16.py` bir tuşu (ASCII, tarama kodu) çifti olarak da alabiliyor.
>
> | Teknik | Kazanç | Uygulandığı yer |
> |---|---|---|
> | Alma dönüşümü `xor al,BLACK\|KING`: rakip şah 0, rakip taşlar 1..7, kendi taş ve çerçeve ≥ 8. Hamleden sonra AL = 0 tam olarak "hedef boştu" demek: `cont`'ta `cmp byte [di],0` yerine `test al,al` | −1 | iki kişilik |
> | Rok kontrolünde `pusha` kontrolün önüne alındı: başarısız dalda AL de geri gelir (`cont` buna güveniyor) | 0 | hepsi |
> | Yön listeleri tanım tablosuna göreli: `add al,LO(dirs); mov bl,al` yerine `add bl,al` | −2 | iki kişilik |
> | ~~Fil listesinin son iki baytı (−15, −17) beyaz piyon listesinin ilk iki baytı (ortak baytlar)~~ geri alındı: ChessLin'in (2016) "displacement overlap" tablosu aynı şeyi yapıyor (makine kodu karşılaştırmasında 9 baytlık ortak dizi olarak çıktı). Bağımsız bulundu ama kural gereği kullanılmıyor; README'deki tabloya eklendi | (−2) 0 | — |
> | `or bp,bp; jz over` yerine `dec bp; js over` | −1 | iki kişilik (LIGHT dışı) |
> | Botta `cont`: AL alınan taşın değeri, 0 yalnız boş hedefte; `test al,al` | −1 | bot |
> | Bot `try`'ı da `main`'e düşüyor (`jmp main` yok, açılışta `jmp short main`) | −1 | bot |
> | Botta 5. tuş `key` ile okunuyor, kodu `key` içinde bekçiye yazılıyor (5. tuş artık ekrana da yazılıyor) | −1 | bot |
> | Botta geçerken almada `mov [bx],ah` (AH = 0: `move`'daki `aad`); 3-4 derinlikte `mov byte [bx],0` gitti | −1 | bot, PLY ≥ 3 |
> | 3-4 derinlikte girişte `mov [bp+...],di` (BP = kök tamponu = save) | −2 | bot, PLY ≥ 3 (boot) |
>
> Sonuç (boot / .COM): fullchess **489**/472, 2p 463/446, 2p50 478/461, 2pflip 474/457, 2plight 442/428,
> 2plightr 442/428; fullchess-cpu **477**/462, cpu2 485/468, cpu2or 481/464, **cpu3 508/493: 3 derinlikli
> bot ilk kez boot sektörüne sığıyor**, cpu3or 504/489, cpu4 (525)/510, cpu4or (521)/506. DOS'ta botun
> son 2 baytı terfi tablosunun 8'e hizalama dolgusuna gitti.
>
> Dersler: (1) NASM, 386'dan düşük işlemci kipinde menzil dışındaki koşullu atlamayı uyarmadan
> `jcc +3 / jmp near` (5 bayt) çiftine çeviriyor. Bot `try`'ının geri kalanı `main`'den uzakta kalınca
> boyut +47 bayt oldu; `check.py` artık bunu uyarıyor. (2) Bir alt programın dönüşte hangi yazmacı
> bozduğu, ona yeni bir bağımlılık eklenince önem kazanıyor: `cont` AL'ye güvenince, rok kontrolünün
> AL'yi bozması bütün kayan taşları bir adımda durdurdu; perft ve hedefli testler hemen yakaladı.
> (3) Testler sürerken `build.sh` çalıştırmak ikilileri değiştirip sahte hatalar üretiyor; tam test
> donmuş bir kopyada çalıştırılmalı. (4) 4 derinlikli botların terfi testi emülatörde komut sınırına
> takılıyor; `test.sh` onları zaten sınamıyordu, `check.py` de sınamıyor (3 derinliğe kadar sınanıyor).
>
> Testler: `check.py full` 110/110 (perft d4: 18 derleme, her birinde 7 konumda 11.168.869 yaprak, hepsi doğru; 3-4 derinlikli botlarda d3; tuş testi 312 oyun, 5.820 hamle, 3.404 reddedilen deneme, 18.220 yanlış tuş). `test.sh`'nin 59 satırı 25.11'deki çıktıyla birebir aynı: küçülen kod bütün oyunlarda aynı hamleleri oynuyor. Yeni satır: cpu3.bin. Ortak bayt geri alındıktan sonra iki kişilik sürümler yeniden sınandı: hızlı tur 60/60, ana sürümde perft d4 (boot ve .COM) doğru, sabit tohumlu rastgele oyunlar 25.11 ile aynı. Özgünlük ölçümü (makine kodu, adresler yok sayılarak; Atomchess, Atomchess Reloaded, BootChess, ChessLin, AttoChess): Atomchess'le en az 4 komutluk ortak diziler ana iki kişilik sürümde 35 B (değişmedi), bot boot sektöründe 107 → 102 B; en uzun ham ortak dizi 12 B (BIOS çağrısı); BootChess ve AttoChess ile 0, ChessLin ile 0 (en uzun ham dizi 7 B, yön verisi). LeanChess'in kaynağı ya da ikilisi bulunamadı. QEMU + SeaBIOS'ta açıldı: kısa rok, f1'deki rakip filin üstünden rokun reddi (ardından Şxf1), çoban matında `#`, 1 derinlikli ve boot sektöründeki 3 derinlikli bota karşı oyun.

> **Son sürüm seti: 8 sürüm, hepsi ana dizinde (02.12.2026, gece).** İki kişilikte tahta dönmesi ile
> sonuç göstergesi tek bir "arayüz" seçeneği sayıldı. Böylece iki seçenek kaldı (50 hamle, arayüz) ve
> iki kişilik sürüm sayısı 8'den 4'e indi. Botlarda 4 sürüm kaldı. Ara klasörler (`bin/extras/...`)
> kalktı; bütün `.bin`'ler ana dizinde, `.img` ve `.com`'lar `bin/` altında.
>
> | Sürüm | Bayraklar | Boot | .COM | Eski adı |
> |---|---|---|---|---|
> | `fullchess` | `-DFIFTY -DFLIP` | 487 | 470 (`fchess`) | fullchess (111) |
> | `fullchess-no50` | `-DFLIP` | 472 | 455 (`fcno50`) | 2p011 |
> | `fullchess-light50` | `-DLIGHT -DFIFTY` | 455 | 439 (`fclite50`) | 2p100 |
> | `fullchess-light` | `-DLIGHT` | 440 | 428 (`fclite`) | fullchess-light (000) |
> | `fullchess-cpu` | `-DPLY=1` | 474 | 456 (`fcvscpu`) | fullchess-cpu (1 ply, 1-5) |
> | `fullchess-cpu1` | `-DPLY=1 -DSTDVAL` | 479 | 463 (`fcvscpu1`) | cpu1 |
> | `fullchess-cpu2` | `-DPLY=2 -DSTDVAL` | 489 | 473 (`fcvscpu2`) | cpu2 |
> | `fullchess-cpu3` | `-DPLY=3 -DSTDVAL` | 509 | 493 (`fcvscpu3`) | cpu3 (OR'suz) |
>
> Bot tarafında 4 sürüm için 3 derinlikte OR'suz (tam) sürüm seçildi. Gerekçe: bu turun amacı OR'suz
> sürümü sığdırmaktı ve sığdı. OR yalnız sığmak için alınmış bir kısaltmaydı. Aynı beyaza karşı
> denemede ikisinden biri açıkça üstün çıkmadı. OR'lu sürüm `-DOR2` ile derleniyor (3 derinlik 505/489,
> 2 derinlik 485/469). Derlenmeyen ama kaynakta duran seçenekler: `-DOR2`, `-DPLY=4`, `-DREDRAW`, `-DPLIES`.
>
> 4 derinlik (sorulduğu için ölçüldü, alınmadı): seviyeler 0x100'e doğru sayınca en derin seviye testi
> `jz`'ye iniyor. Bir sonraki seviyenin tamponu `lea ax,[bp+0x100]` ile bulunuyor; try'da `salc`
> burada da çalışıyor; insanın hamlesini hızlı kontrol eden kısayol 7 bayta iniyor. Toplam −10 bayt.
> Standart değerlerle OR'suz 517, OR'lu 513 bayt: sığmıyor. 1-5 değerleriyle 510 ve 506. İnsan hamlesi
> kısayolu kaldırılırsa standart değerli OR'lu sürüm 508'e iniyor. Kaynakta bu hâliyle duruyor; derlenen
> sürümlerin baytları değişmedi. `perft.py`, 3 ve 4 derinliğin tampon yerleşimine (`[inp][best]`) ve
> 4 derinliğin seviye sayımına göre güncellendi.
>
> Testler: `check.py quick` 66/66. 3 derinlikli sürüm ayrıca boot olarak 4 oyun oynadı (174 hamle, hepsi
> yasal) ve terfi testinden geçti. Ayrıntı `TEST_RESULTS.txt` Part 6'da.

> **3 derinlikli tam bot sığdı; Atomchess'ten kalanlar çıktı (02.12.2026, gece).** Hedef OR'suz 3
> derinlikli botu (514 B) boot sektörüne sığdırmaktı. Önce 3 derinliğe özgü kod, sonra bütün bot,
> sonra iki kişilikle ortak kök kod tarandı. Bulunan her kazanç uygulanabildiği her sürüme uygulandı.
>
> | Teknik | Kazanç | Uygulandığı yer |
> |---|---|---|
> | Standart değerli botlarda (STDVAL) iki kişilik alfabe: değer zaten tablodan geldiği için kodlar serbest. Kayan taş testi `test byte [si],2` (−5), terfi tablosunun dolgusu `adc ax,ax` yerine `cld` (−1), alma dönüşümü `xor al,0x24`. Değer tablosu bu koda göre 8 bayt (+2) | −4 | cpu1, cpu2, cpu3, fullchess-cpu3 |
> | try'da `mov al,0` yerine `salc`: çağrıdan hemen önceki `test cl,cl` CF'yi 0 yapıyor | −1 | hepsi (iki kişilik de) |
> | Rok yürüyüşünde boş kare testi sıfır yazmaçla: iki kişilikte `cmp [bx],cl` (try'da CL = 0), botta adım DL'ye alınıp `cmp [bx],ah` (AH = 0: move'daki cbw) | −1 | hepsi (botta 2 derinlikte zaten CL vardı, 3 derinlikte yeni) |
> | 3 derinlikte seviye sonucu `mov al,[best2]; xchg bp,ax` yerine `mov bp,[bp+best-inp]` (puanlar 8 bit karşılaştırılıyor) | −1 | 3 derinlik |
> | Tamponda yerleşim `[inp][best]`: insanın kareleri `lea sp,[bp+4]` ile tampona push ediliyor (`mov [bp+..],di` yerine) | −1 | 3 derinlik |
> | Yedeklemede sayaç `mov ch,1`: 257-258 kelime; fazlası henüz kullanılmayan bir sonraki seviyenin tamponuna taşıyor | −1 | 3 derinlik |
> | 1 derinlikli STDVAL'de değer okuması `mov bl,LO(wtab)` (BH = TP, rply'nin taraması bıraktı) | −1 | cpu1 |
> | Atomchess'in adım hilesi (`xchg ax,di; add al,[bx]; xchg ax,di`) yerine 16 bit adım: `mov al,[bx]; cbw; add di,ax`. Tahtadan yukarı taşan adım, tahtanın önündeki çerçeve değeriyle dolu bölgeye (ledger+0x5F..0x7F) düşüyor | +1 | bütün botlar |
> | Atomchess'in piyon bayrak hilesi (`inc/cmp/dec`) yerine iki kişilik sürümün piyon sınıflaması (yön baytından) | +3 | bütün botlar |
> | Doldurmada `push di; pop ax` yerine `mov ax,di` (Atomchess'le ortak diziyi bozuyor) | 0 | bütün botlar |
>
> Son iki satır bilerek bayt kaybettiriyor: kural gereği başka programların kimliği olan hileler
> kullanılmıyor. README'deki "Shorter tricks we leave out" tablosuna eklendi (bot sürümlerinde
> bayrak hilesi 3, adım hilesi 1 bayt). Botlarda artık Atomchess kodu yok; Atomchess'le en az 4
> komutluk ortak diziler 72 → 64 B (BIOS çağrıları, kurulum döngüsünün kalıbı, satır sonu basımı,
> döngü sonları: genel kod ya da README'de anılan fikirler). BootChess, ChessLin ve AttoChess ile 0.
>
> Sonuç (boot / .COM): iki kişilik hepsi −2 (fullchess **487**/470, fullchess-light **440**/428, 2p110
> 466/450, 2p101 476/459, 2p100 455/439, 2p011 472/455, 2p010 451/435, 2p001 461/444). Botlar:
> fullchess-cpu 474/456 (+2, iki Atomchess hilesi çıkınca), fullchess-cpu3 (3 derinlik, OR) 505/489,
> cpu1 479/463, cpu2 489/473, **cpu3 (3 derinlik, tam) 509/493: boot sektörüne sığıyor**.
>
> Kararlar: OR'suz 3 derinlik sığdığı için 2 derinlikli OR sürümü (cpu2or) çıkarıldı (`-DPLY=2 -DOR2`
> derleniyor: 485/469). Sergide OR'lu 3 derinlik kalıyor: aynı beyaza karşı (2 derinlikli malzeme
> araması, ilk 4 yarım hamle rastgele, 10 oyun, 80 yarım hamle) tam sürüm daha iyi oynamadı. Ortalama
> malzeme üstünlüğü 10,4'e karşı 13,1 oldu; ikisi de birer oyun kaybetti, OR'lu bir oyun kazandı.
>
> Bulunan hata: STDVAL sürümlerinde tuş rutini 5. tuşu hâlâ `ptab+3`'e yazıyordu (iki kişilik
> alfabede bekçi `ptab+4`'te). Perft bunu göremedi, çünkü terfi tuşunu `pkey` etiketinden yazıyor.
> `botpromo.py` yakaladı ve artık taş kodlarını başlangıç konumundan okuyor.
>
> Testler: `check.py quick` 116/116 (cpu2or dahil, çıkarılmadan önce). Aynı tohumlu oyunlar önceki paketin
> ikilileriyle (1, 2 ve 3 derinlik; boot ve .COM; 40 oyun, 4.596 yarım hamle): her bot hamlesi aynı. Perft d4
> (7 konum, d2'ye kadar çocuk konumlar python-chess'le) fullchess.bin ve fullchess-cpu.bin'de doğru.
> Ayrıntı `TEST_RESULTS.txt` Part 5'te.

> **Sürüm seti yeniden düzenlendi (02.12.2026, akşam).** Kararlar ve yapılanlar:
>
> *İki kişilik.* Üç bağımsız seçenek var: 50 hamle, tahta dönmesi, sonuç göstergesi (`#`/`=`). Bunlar
> 8 sürüm veriyor; sürüm adı bu sırayla bitleri gösteriyor. Sergide iki uç duruyor: **111 `fullchess`**
> (489/472) ve **000 `fullchess-light`** (eski `2plight`, 442/428). Aradaki altısı `bin/extras/two-player/`
> altında: 2p110 468/452, 2p101 478/461 (eski 2p50), 2p100 457/441, 2p011 474/457 (eski 2pflip),
> 2p010 453/437, 2p001 463/446 (eski 2p). Yeni olanlar 2p110, 2p100 ve 2p010.
> Sonuç göstergesi yokken 50 hamle kuralı da çalışıyor: sayaç dolunca hiçbir hamle oynanmıyor, oyun mat
> ya da pattaki gibi donuyor. Bunu try'daki `cmp byte [si],sınır; je .u` sağlıyor (+5 bayt). Kontrol
> sayaç artırılmadan hemen önce duruyor; try'ın başına konunca `.u`'ya kısa atlama menzil dışına çıkıp
> 3 bayt fazla tutuyordu. Konum `try.u`'da yedekten geri geliyor; CF = 0 olduğu için rok denemesi
> başlasa da ikinci adımda yine aynı kontrole takılıyor. Birleşimlere özgü bir kazanç bulunmadı:
> boyutlar toplamsal. Dönme her durumda +11, 50 hamle +15 (sayaç 10 + sonuçlu sürümde `=` kontrolü,
> sonuçsuzda durdurma 5). `2plightr` (her girişten sonra yeniden çizim) artık derlenmiyor; `-DREDRAW`
> seçeneği kaynakta duruyor.
>
> *Botlar.* 1/2/2/3/4 değerleri ve 4 derinlikli sürümler bırakıldı (`-DPLY=4` kaynakta, derlenmiyor).
> Kalanlar (boot / .COM):
>
> | Sürüm | Derinlik | Değerler | Boot | .COM | Yer |
> |---|---|---|---|---|---|
> | `fullchess-cpu` | 1 | 1/2/3/4/5 | **472** | 454 | sergi (en küçük) |
> | `fullchess-cpu3` | 3, OR yaprak | 1/3/3/5/9 | **510** | 492 | sergi (sığan en güçlü) |
> | `cpu1` | 1 | 1/3/3/5/9 | 482 | 464 | `bin/extras/computer/` |
> | `cpu2` | 2 | 1/3/3/5/9 | 491 | 473 | 〃 |
> | `cpu2or` | 2, OR yaprak | 1/3/3/5/9 | 487 | 469 | 〃 |
> | `cpu3` | 3 | 1/3/3/5/9 | (514, sığmıyor) | 496 | 〃 |
>
> Yeni taş kodları P1 A2 F3 K4 V5 Ş6: kod doğrudan değer, `move`'da yalnız `cbw` kalıyor (eskiden
> `aam 5; aad 2`). Kayan taş testi aynı uzunlukta (`sub al,3`). Terfi tablosu boot'ta yine açılış kodunda:
> `mov cx,0x3031; adc ax,ax` = `B9 [31 30 13] C0`. N, B, R tarama kodları kod sırasıyla, bekçi C0 = vezir,
> eşleşmeden sonra DI'nin alt baytı doğrudan kod. NASM `adc ax,ax`'ı 11 C0 diye kodladığı için baytlar
> `db` ile yazıldı. DOS'ta tablo kod sırasında olduğu için `sub` yetiyor, 8'e hizalama dolgusu kalktı.
> Standart değerler (`-DSTDVAL`) 6 baytlık tablodan geliyor. 1 derinlikte değer yalnız try.ok'ta gerekiyor:
> `mov bx,wtab; xlatb`, toplam +7. 2-3 derinlikte `move`'da `push bx; mov bl,LO(wtab); xlatb; pop bx`
> çalışıyor (+8; tablo yön listeleriyle aynı sayfada). 1/3/3/5/9 için formül aramasının sonucu: 720 kodlamanın
> hiçbirinde 5 bayta kadar formül yok; ucuz terfi ve kayan taş testine izin veren 12 kodlamada 6 bayta
> kadar da yok. 1/2/3/4/5 için eski kodlamada 6 bayta kadar formül yoktu; kod = değer yapınca 1 bayt.
> 9'un 3. biti, OR sürümlerinde 3+ derinlikteki tampon adresini bozabilirdi; tamponlar 0x600F, 0x610F'e
> taşındı (alt 4 bit 1111). Bunun bayt maliyeti yok.
>
> *OR'lu ve OR'suz.* OR sürümleri en derin seviyede rakibin alabileceği taşların değerlerinin en
> büyüğü yerine bit düzeyinde OR'unu alıyor (`or bp,ax`; `cmp/jle/mov` yerine 4 bayt kısa). Tek taş
> tehdit altındaysa sonuç aynı, birden çoksa büyük çıkıyor: 3|5 = 7, 5|9 = 13. Yani "birden çok taşım
> tehdit altında" durumunu abartıyor; bu her zaman kötü değil (çatal gerçekten tehlikeli) ama kaba
> bir kestirim. Eski 1/2/2/3/4 değerleriyle rastgele oyunlarda tam 2 derinlikli bot, 2 derinlikte
> malzemece en iyi hamlelerden birini %97,5 oranında seçti, OR'lusu %94,9. Sergideki 3 derinlikli
> sürüm yalnız sığdığı için OR'lu. OR'suz `cpu3` 4 bayt küçültülüp sığarsa ve daha iyi oynadığı
> gösterilirse sergide onun yerini alacak.
>
> Araçlar: `build.sh` ve `test.sh` yeni sürüm setine göre yazıldı. `botpromo.py` yeni kodları ve tampon
> adresini kullanıyor. `targeted.py`, `fuzz.py` ve `inputfuzz.py` sonuçsuz 50 hamle sürümlerini
> zaten "oyun bitti, her deneme reddedilmeli" diye sınıyordu; değişmeleri gerekmedi.
>
> Testler: `check.py quick` bütün sürümlerde 115/115 (yeni üç iki kişilik sürümde 50 hamle ve sonuçsuz
> donma hedefli testlerle sınandı). Sergideki 3 derinlikli bot ayrıca boot'ta 4 oyun oynadı (162 hamle, hepsi
> yasal) ve terfi testinden geçti. Ayrıntı `TEST_RESULTS.txt` Part 4'te.

> **Bota iki kişilik teknikler (02.12.2026, öğleden sonra).** İki kişilik sürümlerdeki tekniklerden bota
> uygulanabilenler taşındı. Botun oyunu değişmedi: ağırlıklar (P1 A2 F2 K3 V4) ve hamle sırası aynı.
> Eski ve yeni ikililer aynı tohumlu oyunlarda karşılaştırıldı, her bot hamlesi aynı (aşağıda).
>
> | Teknik | Kazanç (boot) | Not |
> |---|---|---|
> | Taş seçimi: tanım baytı + `aam 28` (`cmp/sbb` + `offsets` + `and 0x0c` yerine). Siyah piyon işareti BPAWN = 0x08 kurulumda veriliyor. Listeler `desc`'ten önce duruyor ve `sub bl,al` kullanılıyor; böylece piyon listeleri yine en sonda ve bayrak hilesi (`BL < pawnd`) aynen çalışıyor | −3 | kod −5, tablo +2 (6. ve 7. girişler boş) |
> | Ekran: `aam 0x20` / `aad 0x20` ve düz harf tablosu `.PBRQNK` | +1 | eski "harf − kod" tablosu siyah piyon işaretini kaldıramıyor |
> | Tuştan kare: `aad 0xf0` (`imul`/`lea` yerine); boot'ta yatay, rakam tuşunun tarama kodundan | 0 | DOS −1 |
> | Çerçeve 0x87 → 0xD7 | 0 | `cmp al,9` filtresi 0x87'yi kendi taşı sanıyordu; 4. ya da 6. bit gerekli. 6. bit ekranda çerçeveyi işaret bitiyle yakalatıyor (`chars[7]` = `rply`'nin ilk baytı 0x80) |
>
> Sonuç (boot / .COM): fullchess-cpu **475**/457 (477/462 idi), cpu2 483/471, cpu2or 479/467, cpu3 506/488,
> cpu3or 502/484, cpu4 (523)/505, cpu4or (519)/501. DOS'ta cpu2 ve cpu2or 3 bayt büyüdü: terfi tablosunun
> 8'e hizalama dolgusu 0'dan 6 bayta çıktı. Tablonun üç yeri denendi; toplamda en küçüğü şimdiki yer.
>
> Taşınmayanlar (hepsi ölçüldü):
> - **İki kişilik alfabe** (kayan taş testi `test byte [si],2`: −5; terfi tablosu `cld` dolgusuyla: −1).
>   Ağırlıklar bu kodlardan ayrı bir formülle çıkmalı. Kapsamlı aramada (AL/AH komutları, bayrak
>   komutları dahil) 7 bayta kadar formül yok, yani kazanç en iyi ihtimalle 0. Kayan taş testini tek
>   bite indiren 36 alfabenin yalnız birinde (P1 K6 F4 V5 A3 Ş2) 5 baytlık formül var
>   (`shl al,1; aam 5; cbw`), ama orada terfi tablosu kısa bir dönüşümle eşlenemiyor. Bot kendi kodlarında
>   kalıyor; `aam 5; aad 2` tam bu kodlar için.
> - **İki kişilik piyon sınıflaması** (yön baytından): +3. Atomchess'in bayrak hilesi kaldı.
> - **İki kişilik adım** (kare DX'te): botta DH yön sayacı ve AH formülde sıfırlanıyor; kazanç 0, düzen değişir.
> - **`neg al; salc` ile doldurma** (FRONT = 0xFF): best'in başlangıcı −1 olur; 2+ derinlikte puan −4'e
>   kadar iniyor, böyle hamleler kaydedilemez.
> - **Girilen hamleyi yığının dibine itmek:** botta best ve inp yedekleme sırasında kendiliğinden
>   başlıyor; yığında ayrı başlatma gerekir, kazanç yok.
>
> **Standart ağırlıklar (P1 A3 F3 K5 V9), karar bekliyor.** Ölçüm: 6 bayta kadar formül yok (bütün 720
> alfabede 5 bayta kadar da yok; 7 baytlık arama kısmen tarandı, bulunamadı). Tabloyla
> (`push bx; mov bl,LO(wtab); xlatb; pop bx; cbw` + 6 baytlık tablo) **+8 bayt**: fullchess-cpu 483,
> cpu2 491, cpu2or 487, cpu3or tam 510, cpu3 boot sektörüne sığmaz (514). 3+ derinlikli OR sürümlerinde
> 9'un 3. biti tampon adresini bozar; tampon adresinin alt 4 biti 1111 olmalı (bayt tutmaz).
>
> Özgünlük ölçümü: Atomchess'le en az 4 komutluk ortak diziler bot boot sektöründe 102 → **72 B**, en uzun
> ham ortak dizi 12 → 8 B. Botta Atomchess'ten kalanlar: adım (`xchg ax,di`), piyon bayrak hilesi, kayan
> taş testi.
>
> Araç değişiklikleri: `perft.py` bot kaynağını artık `best` etiketinden tanıyor (eskiden BPAWN'ın
> yokluğundan); `botpromo.py` siyah piyonu işaretiyle kuruyor.
>
> Testler: aynı tohumlu oyunlar eski ve yeni ikililerde (1–4 derinlik, boot ve .COM; 68 oyun, 8.032 yarım
> hamle): bot her hamlede aynı cevabı verdi. `test.sh`'nin bot satırları Part 1 ile birebir aynı. `check.py full`
> (yalnız bot sürümleri) 46/46; perft d4 dört derlemede doğru. Değişen tek satırlar klavye testinin
> istatistikleri: kare artık tuşun tamamından hesaplanıyor (`aad 0xf0`), yanlış tuşlar başka karelere düşüyor;
> her deneme yine doğru işlendi. Ayrıntı `TEST_RESULTS.txt` Part 3'te.

> Deneysel bir eğlence projesi. Hedef: FideLite L1 kurallarının **hiçbirini atmadan** (yasallık,
> rok, geçerken alma, seçmeli terfi, mat/pat) insan-insan ve insan-bilgisayar satrancını tek bir
> 512 baytlık x86 boot sektörüne sığdırmak; aynı kodun DOS .COM sürümlerini de üretmek.
> Bu dosya projenin tek başına yeten kaydıdır: sürümler, nasıl üretildikleri, mimari, ölçümler,
> kazandıran/kazandırmayan her deneme, hatalar, test yöntemi ve açık işler.
>
> Kayıt tarihi: 16 Kasım 2026; yayın hazırlığı güncellemesi: 19 Kasım 2026.
> Kaynak kurallar: FideLite (https://fidelite.art, https://github.com/cuneytinann/FideLite).

---

## 0. Durum ve karar bekleyenler

Kararlaştırılanlar (19.11.2026):
- **Ana sürümler:** insan-insan **`ii_sonuc_50_donme`** (510 B: tüm L1 kuralları + mat/pat gösterimi
  + 50 hamle + tahta dönme), insan-bot **`bot_light_ply1`** (484 B). Diğerleri "ekstra" sürüm olarak yayımlanır.
  (25.11: harfli terfiyle 492 B ve 480 B; bkz. en üstteki not.)
- **Sonuçlu bot sürümleri yayımlanmaz** (`bot_sonuc_ply1` 504 B, `bot_sonuc_ply2or` 508 B). Kodları
  `l1yeni.asm`'den de çıkarıldı (bkz. 2.2 ve 5).
- Girişin 5 tuşluk yapısı ve Backspace'in çalışmadığı kullanım notuna eklendi (bölüm 1.2).
- Yayından önce düzeltilenler: kaynak başlıkları, araçlardaki sabit yollar, iddia taslağındaki tutarsızlık,
  karşılaştırma tablosu kaynaklardan yeniden doğrulandı (bölüm 12).

Sonradan karara bağlananlar (bu bölüm 19.11 tarihli; güncel durum en üstteki notlarda):
1. **Repo adı:** `FullChess-512` (GitHub'da ayrı repo).
2. **Rekor iddiası metni:** README'de ("Why full" bölümü), karşılaştırma tablosuyla.
3. **Lisans** MIT; **README** İngilizce. Gerçek donanım (disket/USB) testi hâlâ yapılmadı.
4. Ana/ekstra ayrımı kalktı: 03.12.2026'dan beri yalnız 4 sürüm derleniyor (bkz. en üstteki not).

Kapanan defterler (tekrar açılmayacak):
- **Bot için "kural ve hesaplama iç içe, baştan yazım"**: ply1/ply2'de bayt kazandırmadı
  (bkz. 9.3). ply3 boot denemesi de bırakıldı (max hâli 513 B; OR hâli 509 B ile sığıyor ama ana
  hedef değil).
- **Eksen 1 (tahta geometrisi), Eksen 2 (alfabe), Eksen 3 (sıfırdan yazım)**: tamamlandı.

---

## 1. Kurallar ve arayüz

### 1.1 Kural kümesi (FideLite L1)
Her sürümde **tamamı** var:
- Tüm taşların temel hareketleri, piyonun çift adımı.
- **Yasallık**: kendi şahını tehdit altında bırakan / şaha giren hamle reddedilir (insan için de, bot için de).
- **Rok** (kısa ve uzun), tüm koşullarıyla: şah ve kale hiç oynamamış, arası boş, şah şu an şahta değil,
  geçtiği kare ve vardığı kare tehdit altında değil. Kale yenip başka kale aynı kareye gelirse rok yok.
- **Geçerken alma** (yalnız hemen sonraki hamlede).
- **Terfi, seçmeli**: vezir / at / fil / kale.
- **Mat ve pat**: sonuçlu sürümlerde gösterilir; "light" sürümlerde oyun kendiliğinden donar
  (hiçbir hamle kabul edilmez) — FideLite'ın L1_light'ı gibi.

Ek seçenekler (FideLite L1'in ötesi): 50 hamle kuralı (otomatik), tahtanın sıradaki tarafa göre dönmesi.
Yok: üç tekrar, yetersiz materyal, beraberlik teklifi, terk.

### 1.2 Arayüz (tüm sürümlerde aynı, "donduruldu")
- Giriş: `dosya sıra dosya sıra` + **Enter**, ör. `e2e4⏎`. Rok şahın hamlesiyle girilir: `e1g1`, `e1c1`.
- Terfi (25.11'den beri): Enter yerine terfi harfi: **N at, R kale, B fil** (büyük/küçük fark etmez), başka her
  tuş vezir. Ör. `e7e8` + `n` = ata terfi. Boot: tarama kodu (fiziksel tuş), DOS: harf. (Eskiden 1 vezir,
  2 at, 3 fil, 4 kale.)
- Çıktı: 8 satır tahta. `.` boş, `PNBRQK` beyaz, `pnbrqk` siyah. Üst satır 8. sıra (dönen sürümde
  sıra siyahtaysa tahta 180° döner; giriş koordinatları yine mutlaktır).
- Oyun sonu (sonuçlu sürümler): `#` mat, `=` pat (50 hamle sürümünde 50 hamle beraberliği de `=`).
- Yasa dışı giriş sessizce reddedilir; tekrar yazılır. Tahtanın altındaki boş satırlar serbest.
- Bot sürümlerinde insan beyaz, bot siyah; bot cevabını hemen oynar. Bot terfi ederse, insanın
  **son girişindeki 5. tuşun** taşını alır: normalde Enter → vezir; insan son hamlesinde `n` bastıysa
  bot da ata terfi eder.

**Girişte satır düzenleme yok — Backspace çalışmaz.**
- Her hamle denemesi tam **5 tuş**tur: 4 koordinat tuşu + Enter (ya da terfi tuşu). Program "yazıldı /
  silindi" tutmaz, yalnız tuşları sayar.
- Tuşlar denetlenmez; yanlış bir tuş başka bir kare verir ve deneme çoğunlukla reddedilir. Dosya `a`–`h`
  harfidir (büyük/küçük), yatay ana klavyenin `1`–`8` rakam tuşudur. Boot sürümü yatayı tuşun tarama
  kodundan okur (sayısal tuş takımı çalışmaz, AZERTY'de üst sıra Shift'siz çalışır); DOS sürümü harften.
  (19.11'de her tuşun yalnız alt 4 biti okunuyordu; o zaman `5254⏎` ve `ebe4⏎` de e2e4'tü. Artık değil.)
- Ekranda: her tuş yazılır, 5. tuş da. BIOS'ta Backspace imleci bir sola alır ama karakteri
  silmez. Sayım kaymışken Enter bir koordinat yerine denk gelirse imleç satır başına döner.
  Reddedilen denemeden sonra yeni satıra geçilmez (`ii_light_redraw` hariç), yeni yazılanlar aynı satıra düşer.
- **Hata yaparsanız:** Backspace'e basmayın. Denemeyi Enter'larla 5 tuşa tamamlayın (reddedilir), sonra
  hamleyi baştan yazın. Backspace'e bastıysanız, o da 5 tuştan biri sayılır.
- **Sayım kaydıysa:** hamleyi yazın; tahta yeniden çizilmezse bir Enter fazladan basıp tekrar deneyin.
  Her fazladan Enter sayımı bir tuş kaydırır; en çok 4 ek denemede hizalanır. Nadiren, kaymış bir
  giriş tesadüfen yasal bir hamle oluşturup oynanabilir.
- `ii_light_redraw` her 5 tuştan sonra tahtayı yeniden çizer; denemenin bittiği yer orada görünür.
- Bu, bayt kazanmak için bilinçli bir seçimdir; satır düzenleme birkaç bayta mal olur (ölçülmedi).
  Emülatörde doğrulandı (19.11): `e2x⌫e4⏎` oynanmaz; `e2x⌫⏎` + `e2e4⏎` oynanır.

---

## 2. Sürüm envanteri (her özellik kümesinin en küçüğü)

> 02.12.2026 akşamından beri geçerli sürüm seti en üstteki "Sürüm seti yeniden düzenlendi" notunda.
> Aşağıdaki tablolar o güne kadarki kaydı tutuyor.

Boyutlar **kod baytı**dır (boot: dolgu ve 0x55AA imzası hariç; sektörde kullanılabilir alan 510 B).
.COM boyutu dosya boyutudur. Hepsi `derle.sh` ile yeniden üretilir.

### 2.1 İnsan vs insan — kaynak `src/l1yeni.asm`

| Dosya adı | Bayraklar | boot | .COM | 19.11 (boot/.COM) | Özellik |
|---|---|---|---|---|---|
| **`ii_sonuc_50_donme`** (ana sürüm) | `-DFIFTY -DFLIP` | **489** | 472 | 510/488 | Tüm L1 + `#`/`=` + 50 hamle + tahta dönme |
| `ii_sonuc` | — | **463** | 446 | 479/457 | Tüm L1 kuralları + `#`/`=` |
| `ii_sonuc_50` | `-DFIFTY` | 478 | 461 | 499/477 | + 50 hamle (100 yarım hamle) otomatik beraberlik |
| `ii_sonuc_donme` | `-DFLIP` | 474 | 457 | 490/468 | + sıra siyahtaysa tahta 180° döner |
| `ii_light` | `-DLIGHT` | **442** | 428 | 457/437 | Tüm L1 kuralları, oyun sonu göstergesi yok (oyun donar) |
| `ii_light_redraw` | `-DLIGHT -DREDRAW` | 442 | 428 | 455/435 | Aynı; her girişten sonra tahta yeniden çizilir (arayüz farkı) |

Boyutlar 02.12 itibarıyla (rok düzeltmesi + küçültme turu); son sütun 19.11'deki (1–4 tuşlu) hâli.

`-DPLIES=150`: 50 yerine FideLite L2'deki gibi otomatik **75 hamle** (aynı bayt; hazır derlenmiş sürümü yok).
Sektörde boş kalan (02.12): ana sürüm 21 B, `ii_sonuc` 47 B, `ii_light` 68 B.

### 2.2 İnsan (beyaz) vs bot (siyah) — kaynak `src/l1bot.asm`, yalnız materyal, hepsi "light"

| Dosya adı | Bayraklar | boot | .COM | 19.11 (boot/.COM) | Arama |
|---|---|---|---|---|---|
| **`bot_light_ply1`** (ana sürüm) | `-DPLY=1 -DSPIN` | **475** | 457 | 484/464 | aldığı taşın değeri |
| `bot_light_ply2or` | `-DPLY=2 -DOR2 -DSPIN` | 479 | 467 | 488/468 | aldığı − rakibin tehditlerinin OR'u (yaklaşık) |
| `bot_light_ply2` | `-DPLY=2 -DSPIN` | 483 | 471 | 492/472 | aldığı − rakibin en iyi alması (gerçek max) |
| `bot_light_ply3or` | `-DPLY=3 -DOR2 -DSPIN` | 502 | 484 | 509/489 | 3 yarım hamle (OR yaprak) |
| `bot_light_ply3` | `-DPLY=3 -DSPIN` | **506** | 488 | (513)/493 | 3 yarım hamle |
| `bot_light_ply4or` | `-DPLY=4 -DOR2 -DSPIN` | (519, sığmaz) | 501 | –/506 | 4 yarım hamle (OR yaprak) |
| `bot_light_ply4` | `-DPLY=4 -DSPIN` | (523, sığmaz) | 505 | –/513 | 4 yarım hamle |

Bot .COM'ları biraz büyüdü: DOS'ta terfi tablosu ayrı durur ve `xor` dönüşümü için 8'e göre hizalanır.

Notlar:
- "Light": oyun sonu gösterilmez. Bot hamle bulamazsa (mat/pat) program boş döngüde döner (eski `jmp $` gibi);
  insan hamle bulamazsa giriş bekler, hiçbir giriş kabul edilmez.
- Bot terfisi: insanın son girişindeki 5. tuş (bkz. 1.2). 25.11'den beri `tools/botpromo.py` ile otomatik
  sınanıyor (botun tek hamlesinin terfi olduğu konum; n/N/r/R/b/B/Enter/q/x/2 → at/at/kale/kale/fil/fil/vezir...).
- ply3/ply4: insan hamlesinin yasallığı ply3'te tam derinlikte (yavaş ama doğru), ply4'te yalnız
  yasallık derinliğinde (hızlı) kontrol edilir.
- ply ≥ 3 zayıflığı: rakibin hiç yasal cevabı yoksa (mat ya da pat) büyük kazanç sayılır → bot
  patı da kovalayabilir (ayırt etmek için şah kontrolü gerekir; "yalnız materyal" kapsamı dışında).
- Bot ağırlıkları: piyon 1, at 2, fil 2, kale 3, vezir 4 (tablosuz `aam 5; aad 2`).
- **Yayından çıkarılanlar (19.11):** sonuçlu botlar `bot_sonuc_ply1` (boot 504 / .COM 482) ve
  `bot_sonuc_ply2or` (508 / 486), eskiden `l1yeni.asm -DBOT [-DGREEDY]` ile üretiliyordu. Kodları ve
  ikili dosyaları 16.11 arşivinde duruyor.

### 2.3 Dosya biçimleri
- `*.bin`: 512 baytlık boot sektörü (sonu `55 AA`).
- `*.img`: aynı sektörün 1.44 MB disket görüntüsü (emülatörde doğrudan açılır).
- `*.com`: DOS .COM (org 0x100). Boot sürümünün BIOS/segment kısımları çıkarılmış hâli:
  ekran `int 29h`, klavye `int 21h/08h`, oyun sonunda `ret` (sonuçlu sürümlerde).

---

## 3. Derleme ve çalıştırma

```
nasm -f bin [-Dboot] <bayraklar> src/l1yeni.asm -o x.bin    # -Dboot yoksa .COM üretir
bash derle.sh                                             # tüm envanter (.bin/.img/.com) + boyut tablosu
bash regresyon.sh                                         # tüm sürümlerin son test turu
KIND=bin bash regresyon.sh                                # yalnız boot (KIND=com: yalnız .COM)
```
Gereksinimler: derleme için `nasm`; test için `python3` ve `pip install unicorn chess`;
isteğe bağlı `qemu-system-i386` + `pillow` (`arac/qboot.py`).

Çalıştırma:
- **Tarayıcı (kurulum yok):** v86 — https://copy.sh/v86/ → "Floppy disk image" alanına `.img` seç → Start.
- **QEMU:** `qemu-system-i386 -fda ii_sonuc_50_donme.img` (ya da `-drive format=raw,file=x.img`).
- **DOSBox:** `.com` dosyasını doğrudan çalıştır; ya da DOSBox içinde `boot x.img`.
- **Gerçek donanım:** `.bin`'i disket/USB'nin ilk sektörüne yaz (dd / Rawrite). (Henüz denenmedi.)
- Hamle girerken Backspace kullanmayın (bkz. 1.2).

---

## 4. Mimari (tüm sürümlerin ortak çekirdeği)

Atomchess (Óscar Toledo) tarzı üreteç temel alındı, kural tarafı baştan tasarlandı.

### 4.1 Bellek ve tahta
- **Tahta**: 0x7F00 sayfası, 16 sütun genişlik. Satır 0–7 × sütun 0–7 kareler (üst satır = 8. sıra),
  sütun 8–15 ve satır 8–15 "çerçeve". Adım ekleme yalnız düşük baytta yapılır (`xchg ax,di; add al,[bx];
  xchg ax,di`): dikey taşma sayfa içinde sarar, çerçeve kendiliğinden dolgu olur.
- **ledger** = tahtanın önündeki 128 bayt (0x7E80): geçerken alma karesi `enp` (+8), 50 hamle sayacı `hm` (+10).
  Yedeklenen/geri konan bölgede olduğu için yasa dışı denemelerde kendiliğinden geri alınır.
- **save** = 0x8000: 256 baytlık konum yedeği. Yedek alındığında ledger'daki çerçeve baytları
  botta `best` (bot bekçisi = FRONT = −121) gibi alanları kendiliğinden başlatır; geri koyma 250 bayt
  (125 word) olduğu için +0xFA ve sonrası (best/inp/promo) korunur.
- Başlangıçta `fill` 0x7E80'den itibaren 0x7E80 bayt doldurur: `(adres & 0x88) == 0` → 0, değilse FRONT.

### 4.2 Taş kodlaması
- Tür alt 3 bitte, renk biti `BLACK = 0x20` (ekranda küçük harf = +0x20), `UNMOVED = 0x80` yalnız
  hiç oynamamış şah/kalelerde (oynayınca `and al,0x7f` ile silinir; ekranda `& 0x7f` ile görünmez).
- Boş = 0. Çerçeve = FRONT (alt 3 biti 7 → ekranda satır sonu).
- **İnsan alfabesi A2:** P1 K(kale)2 F3 Ş4 A5 V6, FRONT 0x8F. Kayan taşlar (kale, fil, vezir) bit1'de
  → "kayar mı" testi `test byte [si],2`. Alma testi `xor al,0x23` (şah → 7).
  Terfi tuşu eşlemesi `inc ax; xor al,0x83; aam 9` (kaba kuvvetle bulundu; 19.11'de `imul/or/aam`,
  25.11'den beri harf tablosu: en üstteki nota bakın).
- **Bot alfabesi:** P1 F2 K3 V4 A5 Ş6, FRONT 0x87 (negatif: bot bekçisi). Ağırlık `aam 5; aad 2`.
  Alma testi `sub al,BLACK; cmp al,KING` (şah en büyük kod). Terfi (19.11) `inc ax; and al,3; add al,2`;
  25.11'den beri tarama kodu tablosu `[13 30 31]` + `xor al,1` (Q4 ortada, sırası 3 kale, 2 fil, 5 at, 4 vezir).

### 4.3 Hamle üretimi (`play`)
- `si` 0x7F00'den taranır, `inc si; jns sq` 0x8000'de durur.
- Kendi taşı mı: `and al,0x7f; xor al,ch; dec ax; cmp al,6; jnc`.
- Beyaz piyon tespiti `cmp byte [si],PAWN+1; sbb al,0xfb`; yön sayısı hilesi `mov ah,0x0c; and ah,al`;
  yön tablosu `xlatb` ile (tablolar: rookd, bishd, disp(at), pawnw, pawnb; şah = rookd+bishd, tek adım).
- Hedef sınıflandırma: boş / rakip taş / kendi taşı ya da çerçeve / **rakip şah** (→ `stc; ret`:
  bir önceki hamle yasa dışı).
- Piyon: çift adım satır paritesiyle (`test si,0x60; jpe`), geçerken alma `di == [enp]`,
  atlanan kare `xor bl,0x10`, terfi satırı `lea dx,[di+0x10]; test dl,0x60`.

### 4.4 Yasallık, oynama, mat/pat
- **Kopyala-oyna:** her taramadan önce konum `save`'e yedeklenir; `try` hamleyi uygular, rakibin
  cevaplarını tarar (`rply`: tarafı çevir, `cl=1` yanıt katmanı), şah alınabiliyorsa yasa dışı;
  sonra konumu yedekten geri koyar.
- **Girilen hamle**: yasal adaylar arasında `inp` ile karşılaştırılır; eşleşen tutulur
  (19.11: `sub sp,byte -18; dec cx; ret` ile ana döngüye dönülür, CF=1. 25.11'den beri iki kişilikte `inp`
  yığının dibinde (0xFFFC, girdi `push` eder) ve `try`'ın başı `main`'in hemen önünde: eşleşme doğrudan
  `main`'e düşer, yığın bir sonraki girdide `xor sp,sp` ile sıfırlanır; botta `jmp main`.)
- **Mat/pat (sonuçlu):** yasal hamle sayacı (pusha çerçevesindeki BP: `inc word [si+4]`); sıfırsa
  `over`: mevcut konumda rakip şahımızı alabiliyor mu → `#`, değilse `=`
  (`salc; and al,'#'-'='; add al,'='`).
- **Rok:** ayrı üretici yok. Şahın ilk adımı (e1→f1) yasal bulunursa ve şah UNMOVED ise devam kodu:
  aynı yönde kendi UNMOVED kalesine kadar boş kareler, "şu an şahta mı" yoklaması (`pusha; call rply; popa`),
  kale geçilen kareye konur ve şahın ikinci adımı (e1→g1) normal `try` ile yasallık için denenir.
- **50 hamle:** sayaç ledger'da, piyon hamlesinde/almada sıfırlanır (`stc` + `xchg [di],al; adc al,0`),
  mat/pat kontrolünden sonra eşik eşitliğiyle `=` (eşitlikte CF=0 → `salc` '='). 25.11'den beri
  `adc al,0xff; salc; inc [hm]; or [hm],al` (dalsız) ve sayaç ledger+0'da: ana döngüde `cmp byte [si],X`.
- **Tahta dönme:** okuma adresine `XOR 0x77` (kare (r,c)→(7−r,7−c); çerçeve çerçevede kalır);
  maske `mov al,ch; aam 0x20; aad 0x77; xchg dx,ax`.

### 4.5 Ekran ve giriş
- Ekran: karakter = `chars[c & 7] + c`, sonra `& 0x7f`. Çerçeve hücresi CR üretir → 7 hücre atla, LF.
  25.11'den beri çerçeve `add`'in taşmasından tanınır (0x0E+0xFF taşar, hiçbir taş taşmaz): `cmp al,0x0d` yok.
- Giriş (`key2/key`): tuş & 0x0F, `imul bp/bx,ax,-16; lea di,[bx+di+board+127]` ile kareye çevrilir.
  Doğrulama ya da düzenleme yok: her deneme sabit 5 tuş (bkz. 1.2). İlk 4 tuş BIOS teletype ile yankılanır.
- Boot: `org 0x7C00`, `xor ax,ax; mov ds/es/ss,ax; mov sp,ax` (hasım başlangıç yazmaçlarına dayanıklı),
  ekran `int 10h/0Eh`, klavye `int 16h`, oyun sonu `jmp $`, `times 510-($-$$) db 0; dw 0xAA55`.

### 4.6 Bot (l1bot.asm)
- Yalnız "light" sürüm üretir (sonuç kodu yok).
- **İki geçiş:** 1. geçiş tüm yasal hamleleri puanlar, en iyisini `best/inp`'e kaydeder (puan > best);
  bot sırasıysa 2. geçiş aynı taramayı yapar, eşitlik kaydedilmez, `inp` ile eşleşen hamle oynanır.
  İnsan sırasında da 1. geçiş yapılır (best max olsun ki insanın hamlesi "kayıt" dalına düşmesin).
  Ana döngü (`SPIN`): `chk: call root; jc main; test ch,ch; jnz chk; giriş; jmp chk`.
- **Kural ve değerlendirme iç içe:** yasallık için zaten yapılan rakip cevap taraması aynı geçişte
  rakibin en değerli almasını da toplar (`cmp ax,bp; jle; mov bp,ax` ya da `or bp,ax`).
  Puan = `aldığım − bp`.
- **Terfi:** `try` terfi taşını tablo bekçisindeki koddan arar; bekçiyi yalnız insanın 5. tuşu yazar → bot da
  insanın son girişindeki terfi tuşunu kullanır (bkz. 1.2).
- **ply ≥ 3:** her "yapma" seviyesinin kendi yedek tamponu var: 0x6007 + (L−1)·0x100. Tampon başında
  `[best][inp]`, geri koyma +6'dan. Yaprak dışı seviyelerde BP = tampon adresi; adres pozitif ve alt 3
  biti 111 olduğu için koşulsuz max/or BP'yi bozmaz. `node:` = yedekle ve doğrudan `root`'a düş
  (ana döngü ve iç seviyeler ortak). ply3'te seviye ayrımı parite bayrağıyla (`inc cx; jpe` /
  `test cl,cl; jpe`), ply4'te `cmp cl,PLY`.

---

## 5. Tarihçe (özet)

1. **.COM ile başlangıç:** insan-insan, bot greedy (ply1) ve "2-ply" (OR) sürümleri; `l1.asm` tek kaynak.
   Boyutlar (A2'den önce): insan .COM 469.
2. **Boot'a taşıma** (BootChess/Atomchess gibi doğrudan açılsın): insan boot 491; bot boot 510 sınırına
   kural atmadan sığdırıldı.
3. **Eksen 1 — tahta geometrisi:** 16 genişlik en iyi çıktı (aşağıda).
4. **Eksen 2 — alfabe:** A2 alfabesi −5 → insan boot 486 / .COM 464.
5. **Eksen 3 — sıfırdan yazım (insan):** mimariler tartıldı, üretici mimarisi kaldı; yapı-içi −5 → 481.
6. **Light** (L1_light gibi): −22 → 459 (redraw ile 457).
7. **Rok yeniden yazımı:** −2 tüm sürümlerde → sonuçlu 479, light 457 (redraw 455).
8. **50 hamle (+20) / tahta dönme (+11):** ikisi birden 510 (tam dolu).
9. **Bot, kural ve hesap iç içe, sıfırdan (`l1bot.asm`):** ply1/ply2 kazanç yok (sonuç kodu
   çıkarmanın −20'si hariç); `SPIN` eski tek döngü daha küçük çıktı; ply3 550→509 (OR), ply4 .COM 513.
10. **Yayın hazırlığı (19.11):** ana sürümler seçildi; sonuçlu botlar yayından çıkarıldı. `l1yeni.asm`'den
    bot dalları, `l1bot.asm`'den hiç derlenmeyen dallar (insan alfabesi, sonuç kodu, FLIP/FIFTY/REDRAW)
    silindi; kaynak başlıkları yeniden yazıldı. Teslimdeki 33 dosya ve tüm bayrak kombinasyonları
    (l1bot 49, l1yeni 27) eskisiyle bayt bayt aynı. Araçlardaki sabit yollar kaldırıldı.

---

## 6. Ölçülen kazanımlar (neler kazandırdı)

| Değişiklik | Kazanç | Not |
|---|---|---|
| A2 alfabesi (kayan taşlar bit1'de, şah alma `xor 0x23`) | −5 | cont `test byte [si],2` |
| `rply`: `mov cl,1` → `inc cx` | −1 | cl her çağrıda 0 |
| `try`: `cmp dh,1; je` → `dec dh; jz` | −1 | dh sonra eziliyor |
| Terfi/giriş: `promo` hemen `inp`'in önünde, tek `stosb+stosw+stosw` | −1 | yalnız insan sürümü |
| Tutma çıkışı: `popa; pop ax; xor ch; stc; ret` → `sub sp,byte -18; dec cx; ret` | −2 | rply tarafı zaten çevirdi; SP<0xFFEE → CF=1 |
| Rok: AL'de `ŞAH\|U\|renk`, adım AH'de, kale `xor al,ŞAH^KALE` | −2 | ilk denemede bug (bkz. 10) |
| Light: sayaç + mat/pat + `over` kaldırıldı | −22 (boot) | L1_light ile aynı davranış |
| Light+REDRAW: girişten önceki boş tarama kalktı | −2 | arayüz farkı: reddedilende yeniden çizim |
| Bot `SPIN` tek döngü (yeni iki-dallı döngü yerine) | −8 | bot hamlesizse döner |
| ply3: BP = seviye tamponu + tampon başında best | −12, −20 | 550 → 538 → 518 (OR 514) |
| ply3: `node` yedekle-ve-tara ortak girişi, parite ile seviye ayrımı, `jc/cbw` silme | dahil | |
| ply3 `SPIN` | −5 | 509 (OR) sığdı |
| 25.11 harfli terfi turu (13 teknik, en üstteki nota bakın) | 524 → 492 | ana iki kişilik; bot 480 |
| 25.11 özgünleştirme turu (Atomchess türevi parçalar yeniden yazıldı; en üstteki nota bakın) | 492 → 493 | iki kişilik; bot henüz değil |

## 7. Ölçülen maliyetler (özellik ekleri)

| Özellik | Maliyet |
|---|---|
| Sonuç gösterimi (mat/pat) | +22 boot (+20 .COM) |
| 50 hamle | +20 |
| Tahta dönme | +11 |
| Bot ply1 (light, insan light'a göre) | +27 |
| ply1 → ply2 (OR) | +4 |
| ply1 → ply2 (gerçek max) | +8 |
| ply2 → ply3 (OR, SPIN) | +21 |
| ply3 → ply4 (.COM) | +20 |
| .COM → boot farkı | ≈ +20 (segment kurulumu 11 B, BIOS G/Ç) |

---

## 8. Eksenler: geometri ve alfabe sonuçları

**Geometri (A2 ile, insan boot):**
- 16 genişlik: 486 (taban, en iyi).
- 10×8 (tahta sayfa sonunda): 495 (+9) — dolgu `aam 10` (+6), geçerken alma/atlanan kare (+4),
  çift adım (+1), ekran (−2). Kuruldu ve doğrulandı (90 oyun).
- 11/12 genişlik: ~+9 (hesap). 10×12: ≥ 10×8. 8×8: +15…25 (hesap; yatay taşma her adımda kontrol,
  ekranda satır sayacı).

**Alfabe:**
- A2 = P1 K2 F3 Ş4 A5 V6: −5 (seçildi).
- A1 (ayrı "kayan" biti): terfi eşlemesi ≤6 B bulunamadı → en iyi −3, elendi.
- A2'nin diğer 3 dizilimi: terfi eşlemesi 6 B ya da yok.
- Tümleyen renk (siyah = ~beyaz): −2 (`not ch`) +4 (ekran) = +2, elendi.
- Bot için A2 kullanılamaz: alma dönüşümünde fil → 0 (boş kareyle karışır), bot ayrı alfabe kullanır.

---

## 9. Kazandırmayanlar / elenenler

### 9.1 Mimari (Eksen 3, hesap)
1. Doğrulayıcı V(i,f) (h·v / kareler): net ≈ +30 (tüm çiftler döngüsü, saldırı testi, şah bulma).
2. Tahtayı her hamlede çevirmek (hep beyaz oynar): net ≈ +30.
3. Hamle listesi + seçim: daha büyük. 4. Kopya tahta / segment: daha büyük.
5. Doğrudan VRAM'e yazmak: ES, öznitelik, imleç → daha büyük.
Sonuç: sıfırdan yazım aynı üretici mimarisine varıyor; kazanç yalnız yapı içinde.

### 9.2 Mikro denemeler
- Ekran çift/tek çerçeve hücreleriyle CR/LF (−5 iddiası): 16 genişlikte dolgu parite mantığı (+7–8) kazancı yiyor.
- `aam 16` ile tuş çevirme (−1): büyük harf dosya girişini bozar, arayüz değişir → alınmadı.
- FRONT=0xFF + dolguda `neg al; salc` (−1): insan sürümünde denenmedi; botta bekçi negatif büyük olmalı → olmaz.
- Terfi eşlemesinin 4 baytlık hâli (tarama kodu AH dahil kaba kuvvet): yok.
- ply3'te farklı tampon düzenleri (best sonda, geri koyma tamponun tamamı): ya kazanç yok ya da
  bayat best başlangıcı (geri koyma best'i ledger'a yazıp bir sonraki yedeğe taşır) → yanlış.

### 9.3 Bot: "kural ve hesap iç içe, baştan yazım"
- ply1/ply2: **kazandırmadı.** 504/508 → 492/496 düşüşün tamamı sonuç kodunu atmaktan (−20)
  (504/508 = eski sonuçlu botlar; artık yayımlanmıyor).
  Yeni iki-dallı döngü (bot donunca girişte beklesin), eski tek döngünün sonuç kodsuz hâlinden 8 B büyüktü
  → eski döngüye dönüldü (`SPIN`). "Yanıt taraması = yasallık + tehdit" fikri eski 2-ply botta zaten vardı (OR).
- Yeni olanlar: gerçek max (+4) ve ply3/ply4 (eski tasarımda yoktu).

---

## 10. Hatalar ve dersler

- **Yerleşim değişince sayfa sınırı (25.11).** Kod blokları yer değiştirince LIGHT sürümlerinde yön tabloları
  256 baytlık sayfa sınırını aştı; testler yakaladı (hedefli vakaların hepsi düştü). İki ayrı neden: TP `chars`'ın
  sayfasıydı (tablolar öbür sayfadaydı) ve `offsets` sayfa başına denk gelince `mov bl,LO(offsets-4)` + `xlatb`
  bir sonraki sayfaya taşıyor. Ders: üreteç tabloları için derleme zamanı denetimi (`offsets-4..pawnb` tek
  sayfa; boot'ta aşılırsa derleme hata verir, DOS'ta dolgu eklenir). Yalnız ana sürümü sınayan hızlı test
  yetmedi: her yerleşim değişikliğinden sonra bütün bayrak birleşimleri derlenip sınanmalı.
- **Teşhis kancası (25.11).** Unicorn'da çalışma sırasında eklenen kod kancaları önceden çevrilmiş bloklarda
  tetiklenmez (sanki kod hiç çalışmıyormuş gibi görünür). Kancalar `emu_start`'tan önce kurulmalı.
- **Testsiz kazanç yoktur.** Rok yeniden yazımı ilk hâliyle 22/22 hedefli testten 3'ünü düşürdü: ilk adım
  kontrolü `bx`'i kareye çevirdikten sonra `.r`'ye atlıyor, `bh=TP` (tablo sayfası) geri yüklenmiyordu;
  üreteç sonraki yönleri tahta sayfasından okudu (Rg1 reddedildi). Emülatörde kanca ile bulundu, `jne .no` ile düzeldi.
- **Bot, rokten sonra yasa dışı oynuyordu:** değer tablosu `xlatb`'si `bl`'i bozuyordu → `mov bl,dl`
  (sonra ağırlık `aam/aad`'a geçince gerek kalmadı).
- **TOUCH biti çakışması:** FRONT 0x87 ile TOUCH 0x80 → ledger hücreleri "oynamış" görünüyordu → 0x40;
  sonra tamamen UNMOVED (oynamamış) bitine geçildi (daha küçük).
- **Hakem hatası da olur:** bellek modu hakeminin `CODE` tablosu A2 ile tutarsızdı (şah/vezir 4↔6) → tüm vakalar
  "başarısız" göründü. Çözüm: alfabeden bağımsız **ekran hakemi** (`BOARDSRC=screen`). Her yeni hakem kipi için
  **ters kontrol** yapıldı (eski sürüme uygulayınca başarısız olmalı).
- **SP'ye dayalı hileler** çağrı derinliğinin sabitliğine dayanır (tutma çıkışında CF'yi SP üretir); boot'ta SP=0,
  .COM'da 0xFFFE başlangıcıyla ikisi de doğrulandı.
- **"Baştan yazım" her zaman küçültmez:** mimari zaten iyi tasarlandıysa kazanç ancak yapı içinde; botta tamamen sıfır.
- **Ölçüm betiği de yanılabilir:** boot kodu tam 510 olunca listede dolgu adresi yok → betik bunu ayrıca ele alıyor.
- Not'lardaki eski tahminler (ör. "ekran −5") farklı bir tabana göre hesaplanmış olabilir; her iddia yeniden ölçülmeli.
- **Kaynak temizliğinde ölçüt bayt eşitliğidir:** yayın hazırlığında ölü dallar elle değil, bilinen sembolleri
  çözen bir betikle silindi; doğrulama tüm bayrak kombinasyonlarında eski/yeni ikili dosyaların aynı olmasıydı.
- **Test konumu da yanılabilir:** bot terfisini denerken kurulan ilk konumda b8'e çıkan vezir/kale siyah şaha
  şah çekiyordu, bot almayı (doğru olarak) yapmadı. Konumun kendisi de denetlenmeli.

---

## 11. Test yöntemi ve araçlar (`arac/`)

Gereksinimler: `python3`, `pip install unicorn chess`, `nasm`; isteğe bağlı `qemu-system-i386` + `pillow`.
Araçlar birbirini kendi klasörlerinden bulur; herhangi bir klasörden çalıştırılabilir.

- `run16.py` — Unicorn tabanlı 16 bit emülatör: .COM (DOS int 21h/29h) ve boot (BIOS int 10h/16h) kipleri,
  `BOOTREGS=hostile` (rastgele başlangıç yazmaçları), `jmp $` (EB FE) yakalama, `MAXINSN` komut sınırı.
- `targeted.py` — hedefli vakalar (22; `FIFTY` ile 27): rok her koşulu, geçerken alma, tüm terfiler, mat/pat,
  şaha girme, kale yenip yerine gelen kale vb. Her adımdan sonra tahta python-chess ile karşılaştırılır,
  yasal/yasa dışı her deneme ayrıca sınanır.
- `fuzz.py` — rastgele insan-insan oyunları (`--bias` almaya/özel hamlelere yanlı), her girişte tahta karşılaştırması,
  yasa dışı denemeler, oyun sonu kodu. Ortam: `BOARDSRC=screen PROMOMAP=qnbr`, `LIGHT=1`, `FLIP=1`,
  `FIFTY=100`, `QUIET=0.98` (sessiz hamle yanlılığı: 50 hamle beraberliğini zorlar).
- `botfuzz.py` — insan-bot: beyaz rastgele/yanlı oynar ve yasa dışı denemeler yapar; botun her hamlesi yasal
  hamleler arasında aranır; gerçek değerlerle (1/3/3/5/9) en iyi 2-ply hamlesini seçme oranı ölçülür.
  `ALPHA=br`, `LIGHT=1`, `SPIN=1`, `MATEPREF=1` (beyaz mat/pat arar → botun hamlesiz kaldığı son test edilir).
  Çıktıdaki `bot-spin-sonu`: botun hamle bulamayıp boş döngüde döndüğü oyun sonu sayısı.
- `qboot.py` — QEMU + SeaBIOS: tuş gönderip ekran görüntüsü alır (gerçek BIOS dumanı testi).
- `search/` — kaba kuvvet süperoptimizer (ağırlık ve terfi eşlemeleri için). 03.12.2026 ikinci turda C
  ile yazılanlar: `valform.c` (3 derinlikli botun değer formülü), `cap1.c` ve `cap2p.c` (1 derinlikli bot
  ve iki kişilik sürümün alma testi), `slide1.c` (1 derinlikli botun kayma testi). Her dosyanın başında
  derleme, çalıştırma ve sonuç yazılı. Aynı gece: `ordcap.c` ve `remap3.c` (1 derinlikli botta iki kişilik
  alfabe denemesi).
- `overlap.py` (03.12.2026) — makine kodu örtüşmesi: iki NASM listesinden komutlar, adresler yok sayılarak
  (dallanma hedefi `REL`, imaj içi sayı `ADR`); en az N aynı komutluk diziler ve en uzun ham ortak bayt
  dizisi. Atomchess'in bütün derlemelerine karşı kullanıldı (en üstteki nota bakın).
- `promokeys.py` (25.11'den beri): boot'ta tarama kodu (B/N/R tuşu), DOS'ta harf kuralı; `botpromo.py`: botun
  tek hamlesinin terfi olduğu bellekte kurulmuş konum, insanın son 5. tuşuna göre taş. `run16.py` int 16h'de
  AH'ye ABD düzeni tarama kodu yazar; `fuzz.py`'da `PROMOMAP=letters`.
- `regresyon.sh` — tüm teslim sürümlerinin son test turu; sonucu `TEST_SONUCLARI.txt`.

**Son test turu (19.11.2026, `TEST_SONUCLARI.txt`):** teslimdeki 13 sürüm boot ve .COM olarak yeniden
test edildi — 43 test satırı (hedefli vakalar + rastgele oyunlar + mat arayan beyaza karşı bot), **hepsi 0 hata**.
Ana insan-insan sürümünde (`ii_sonuc_50_donme`) bu turda her biçimde 2 mat, 1 pat ve 6 kez 50 hamle beraberliği
oluştu; ana bot sürümünde (`bot_light_ply1`) botun mat olup boş döngüde döndüğü son 5 kez oluştu, hepsi doğru.
Süre: boot turu ≈5 dk, .COM turu ≈13 dk (ply3/ply4 dahil).

**Son test turu (25.11.2026, `TEST_RESULTS.txt`, harfli terfi sürümleri):** `test.sh` 59 test satırı,
**hepsi 0 hata**: 640 rastgele iki kişilik oyun (53.010 hamle, 28.426 geçersiz deneme), bota karşı 326 oyun
(17.447 bot hamlesi), her tuş koduyla 1.548 terfi ve 40 bot terfisi. Süre: boot ≈3 dk, .COM ≈7 dk.
QEMU + SeaBIOS'ta 492 B ana sürümde Shift+N → at, r → kale; bot sürümü açılıp hamle verdi.

Toplam (proje boyunca): insan sürümlerinde binlerce rastgele oyun (her türev için yüzlerce), bot sürümlerinde
yüzlerce oyun; hepsi 0 hata ile kapandı. Gerçek SeaBIOS'ta (QEMU) insan, light, 50 hamle + dönme ve bot
sürümleri açılıp oynandı (16.11 öncesi).

---

## 12. Karşılaştırma ve rekor iddiası

Bilinen küçük satranç programları (kaynaklar 19.11.2026'da yeniden kontrol edildi):

| Program | Boyut | Platform | Kurallar (kaynağa göre) |
|---|---|---|---|
| 1K ZX Chess (David Horne, 1982–83) | 672 B | ZX81 (Z80) | rok, terfi, geçerken alma yok; bilgisayar rakip var |
| BootChess (Olivier Poudade, 2015) | 487 B (koordinatsız 468) | x86 boot | rok, küçük terfiler, geçerken alma yok; şah tehdide girebilir |
| Toledo Atomchess (Óscar Toledo, 2015→2019) | 481 → 456 → 446 → 392 → 326 B; güncel depo: boot 356, COM 352, "hack" COM 326 / boot 330 | x86 boot / COM | terfi, rok, geçerken alma yok; insan hamlesi denetlenmiyor; bilgisayar yasal temel hamleler oynar |
| Toledo Atomchess Reloaded | 779 B (2 sektör, yükleyicili) | x86 boot | oyuncu hamlesi denetimi, rok, geçerken alma; terfi yalnız vezire |
| Super Micro Chess (Stefano Maragò) | 583 B "full FIDE", 455 B "mini" | x86 DOS | full FIDE sürümü geçerken alma, rok ve küçük terfiyi yönetir; 583 B sürümün insan hamlesini tam denetleyip denetlemediği ve mat/pat gösterip göstermediği kaynakta yazmıyor. Mini: rok, küçük terfi, geçerken alma yok |
| Super Micro FIDE ZX81 1K (aynı yazar) | belirtilmemiş | ZX81 (Z80) | küçük terfi seçilebilir; kullanıcıdan yasal oynaması isteniyor, otomatik denetim "hataların %99'unu" önlüyor |
| ChesSkelet (Alex / Alejandro García, 2019→) | 377 → 363 → 352 B, sonra 269 B; **Guinness kaydı 354 B (23.09.2022)** | ZX Spectrum (Z80) | kuralların hepsi yok; tam sürümde "temel rok" |
| LeanChess (Dmitry Shechtman, 2019–20) | 288 B (ilk sürüm 328) | x86 DOS / BIOS | rok, geçerken alma, terfi yok; giriş denetlenmiyor; mat/pat tespiti yok |
| AttoChess (2026) | 272 B (önceki 276/278) | x86 DOS | rok, geçerken alma, terfi, mat tespiti yok; giriş denetlenmiyor |

Kaynaklar: https://en.wikipedia.org/wiki/1K_ZX_Chess · https://www.chessprogramming.org/BootChess ·
https://nanochess.org/chess6.html · https://github.com/nanochess/toledo-atomchess ·
https://smmax.sourceforge.net/ · https://sourceforge.net/p/smmax/blog/2015/10/the-mini-release/ ·
https://spectrumcomputing.co.uk/zxdb/sinclair/entries/0042948/smfide1k.txt ·
https://hackaday.com/2019/03/28/writing-a-very-tiny-chess-program ·
https://spectrumcomputing.co.uk/forums/viewtopic.php?p=22058 · https://talkchess.com/viewtopic.php?p=965646 ·
https://www.guinnessworldrecords.com/world-records/598436-smallest-chess-computer-programme ·
https://leanchess.github.io/ · https://nicholas-afk.github.io/AttoChess/

Gözlemler:
- Listedeki programların hepsi bilgisayar rakipli. İnsan-insan sürümlerimizin doğrudan karşılaştırılacağı
  bir sınıf yok (onlar oyuncu değil, kural hakemi). Rekor iddiası esas olarak insan-bot sürümüne dayanmalı.
- Kural kümesinde en yakın boot çözümü Atomchess Reloaded: 779 B, 2 sektör, yalnız vezire terfi.
  En yakın "full FIDE" iddiası Super Micro 583 B (DOS .COM); bizim insan-bot .COM'umuz 464 B.
- 300 B altındaki programların (LeanChess, AttoChess) hiçbiri insan girişini denetlemiyor ve
  rok / geçerken alma / terfi yapmıyor. ChesSkelet (Guinness kaydı) Z80'de ve kuralların hepsini uygulamıyor.

**İddia taslağı** (karşılaştırma doğrulandı; metin kararı bekliyor):
Bildiğimiz kadarıyla, insanın hamlesini tam denetleyen (kendi şahını tehdit altında bırakan hamle kabul
edilmez), roku tüm koşullarıyla, geçerken almayı ve seçmeli terfiyi (vezir/at/fil/kale) uygulayan,
**tek bir 512 baytlık boot sektöründe** çalışan en küçük x86 satranç programı:
- **insan-bilgisayar: 484 bayt** (`bot_light_ply1`; DOS .COM 464 B). Bot yalnız materyale bakar
  (1 yarım hamle). Oyun sonu gösterilmez: mat ya da patta oyun donar (FideLite L1_light gibi).
- **insan-insan: 510 bayt** ana sürüm (`ii_sonuc_50_donme`): mat/pat gösterimi + 50 hamle kuralı +
  tahta dönme. Aynı kurallar mat/pat gösterimiyle 479 B (`ii_sonuc`), göstergesiz 457 B (`ii_light`).

Dikkat edilecekler:
- Ölçü tanımı: boot kod baytı (dolgu ve 0x55AA imzası hariç). .COM boyutları da verilmeli.
- Kural kümesi açıkça yazılmalı: FideLite L1 + seçmeli terfi; üç tekrar yok; 50 hamle yalnız ana insan-insan sürümünde.
- İnsan-bot sürümünde oyun sonu göstergesi yok ve bot terfide insanın son terfi tuşunu kullanıyor;
  iddia metninde açıkça yazılmalı.
- Doğrulanamayanlar: Super Micro 583 B'nin insan hamlesini tam denetleyip denetlemediği ve mat tespiti;
  Atomchess Reloaded'in mat tespiti ve rok koşulları. Bu yüzden iddia "bildiğimiz kadarıyla" kalmalı.
- Test yöntemini (python-chess hakemi, oyun sayıları) README'de yayımlamak iddiayı güçlendirir.

---

## 13. Açık işler ve öneriler

- (Yapıldı: repo adı `FullChess-512`, iddia metni README'de, MIT lisansı, İngilizce README, İngilizce dizin
  adları `src/`, `bin/`, `tools/`, `docs/`, `build.sh`, `test.sh`; 03.12'den beri 4 sürüm.)
- Gerçek donanımda (disket/USB) deneme.
- İsteğe bağlı: Backspace/satır düzenleme desteğinin bayt maliyetini ölçmek. (FRONT=0xFF 03.12'de 1 derinlikli
  botta yapıldı: −1.)
- ply ≥ 3'te mat/pat ayrımı (bot patı kovalamasın) — "yalnız materyal" kapsamı dışında.

---

## 14. Arşiv içeriği

- `README.md` — bu dosya (rapor + README).
- `src/l1yeni.asm` — insan-insan sürümleri; seçenekler: `boot`, `bios`, `LIGHT`, `REDRAW`, `FIFTY` (`PLIES`), `FLIP`.
- `src/l1bot.asm` — insan-bot (light) sürümleri: `PLY=1..4`, `OR2`, `SPIN`, `boot`, `bios`.
- `bin/` — bölüm 2'deki 13 sürüm: boot'a sığan 10'unun `.bin` + `.img` + `.com`'u, sığmayan 3'ünün
  yalnız `.com`'u (33 dosya).
- `derle.sh`, `regresyon.sh`, `TEST_SONUCLARI.txt`.
- `arac/` — `run16.py`, `targeted.py`, `fuzz.py`, `botfuzz.py`, `qboot.py`, `search/`.
- `notlar/` — çalışma notları (`alfabe.md`, `eksen3.md`); tarihî kayıt: eski boyutlar ve eski dosya adları içerir.
