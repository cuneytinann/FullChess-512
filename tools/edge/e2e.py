#!/usr/bin/env python3
"""Uçtan uca kenar durum testi: pozisyonu programın ana döngüsüne (main) yükler, hamleleri
klavyeden 5 tuş olarak girer ve her denemeden sonra programın TÜM durumunu python-chess ile
karşılaştırır: taşlar, rok hakları (UNMOVED bitleri), geçerken alma karesi, 50 hamle sayacı,
sıra, ekrandaki tahta, oyun sonu işareti ve çerçeve/defter baytlarının bozulmadığı.

Beklenen sonuç tuşlardan programın kendi kare formülüyle hesaplanır (boot: dosya = ASCII&15,
yatay = tarama kodu; DOS: harf|0x20), bu yüzden çöp tuşlar da tam beklentiyle denenebilir.

usage: e2e.py VERSION boot|dos [--walk N] [--seed S] [--max-legal K] [--after K] [--only a,b]
VERSION: fullchess-light, fullchess, fullchess-cpu, fullchess-cpu3 (and the unbuilt flag sets below)
"""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))      # tools/: perft.py, run16.py
import chess
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, UC_HOOK_INTR, UcError
from unicorn.x86_const import *
import perft, run16
import positions

ROOT = os.environ.get('FCROOT', os.path.dirname(os.path.dirname(HERE)))   # repo kökü
VERSIONS = {  # ad: (kaynak, bayraklar)
    'fullchess':         ('fullchess.asm', ['-DFIFTY', '-DFLIP']),
    'fullchess-no50':    ('fullchess.asm', ['-DFLIP']),
    'fullchess-light50': ('fullchess.asm', ['-DLIGHT', '-DFIFTY']),
    'fullchess-light':   ('fullchess.asm', ['-DLIGHT']),
    'fullchess-cpu':     ('fullchess-cpu.asm', ['-DPLY=1', '-DSPIN']),
    'fullchess-cpu1':    ('fullchess-cpu.asm', ['-DPLY=1', '-DSTDVAL', '-DSPIN']),
    'fullchess-cpu2':    ('fullchess-cpu.asm', ['-DPLY=2', '-DSTDVAL', '-DSPIN']),
    'fullchess-cpu3':    ('fullchess-cpu.asm', ['-DPLY=3', '-DSTDVAL', '-DSPIN']),
    'fullchess-cpu4':    ('fullchess-cpu.asm', ['-DPLY=4', '-DSTDVAL', '-DSPIN']),   # gönderilmiyor
    # gönderilmeyen ama kaynakta olan: 75 hamle kuralı
    'fullchess-75':      ('fullchess.asm', ['-DFIFTY', '-DFLIP', '-DPLIES=150']),
}


class Prog:
    def __init__(self, name, kind):
        src, flags = VERSIONS[name]
        self.name, self.kind = name, kind
        self.flags = flags + (['-Dboot'] if kind == 'boot' else [])
        self.eng = perft.Engine(os.path.join(ROOT, 'src', src), self.flags)
        self.code, self.s = self.eng.code, self.eng.s
        self.boot = kind == 'boot'
        self.base = 0x7C00 if self.boot else 0x100
        self.cpu = self.eng.cpu
        self.ply = self.eng.ply
        self.light = '-DLIGHT' in flags
        self.fifty = '-DFIFTY' in flags
        self.plies = next((int(f.split('=')[1]) for f in flags if f.startswith('-DPLIES=')), 100)
        self.flip = '-DFLIP' in flags
        self.stdval = '-DSTDVAL' in flags
        s = self.s
        self.main = s['main']
        self.chk = s.get('chk')
        self.halt = self.code.rfind(b'\xeb\xfe') if self.boot else -1
        # yayımlanan ikiliyle aynı mı?
        binp = (f'{ROOT}/{name}.bin' if self.boot else None)
        if name in ('fullchess-75',):
            binp = None
        if binp and os.path.exists(binp):
            assert open(binp, 'rb').read()[:len(self.code)] == self.code, 'build differs from shipped .bin'

    # --- tuş -> kare (programın formülü) -------------------------------------------------
    def sqbyte(self, kf, kr):
        if self.boot:
            f = kf[0] & 15
            return (f - 16 * kr[1] + 0x8F) & 0xFF
        return ((kf[0] | 0x20) - 16 * (kr[0] | 0x20) + 0x1F) & 0xFF

    def promo_piece(self, k5):
        if self.boot:
            sc = k5[1]
            m = {0x31: chess.KNIGHT, 0x13: chess.ROOK, 0x30: chess.BISHOP}
            return m.get(sc, chess.QUEEN)
        c = k5[0] | 0x20
        return {ord('n'): chess.KNIGHT, ord('r'): chess.ROOK, ord('b'): chess.BISHOP}.get(c, chess.QUEEN)


def K(c):
    """karakter ya da (ascii, tarama) -> (ascii, tarama)"""
    if isinstance(c, tuple):
        return c
    return (ord(c), run16.scan_code(ord(c)))


def sq_of_byte(b):
    if b & 0x88:
        return None
    return chess.square(b & 7, 7 - (b >> 4))


def expected_move(prog, board, keys, frozen):
    """5 tuşun programda oynatması gereken hamle (ya da None)."""
    if frozen:
        return None
    ks = [K(k) for k in keys]
    f = sq_of_byte(prog.sqbyte(ks[0], ks[1]))
    t = sq_of_byte(prog.sqbyte(ks[2], ks[3]))
    if f is None or t is None:
        return None
    if prog.cpu and board.turn == chess.BLACK:
        return None
    p = board.piece_at(f)
    promo = None
    if p and p.piece_type == chess.PAWN and chess.square_rank(t) in (0, 7):
        promo = prog.promo_piece(ks[4])
    m = chess.Move(f, t, promotion=promo)
    return m if m in set(board.generate_legal_moves()) else None   # e1h1 gibi 960 yazımı sayılmaz


def move_keys(m, rng=None, k5='\r'):
    u = m.uci()
    ks = [u[0], u[1], u[2], u[3]]
    if rng and rng.random() < 0.15:
        ks[0] = ks[0].upper()
    if rng and rng.random() < 0.10:
        ks[2] = str(ord(ks[2]) - ord('a') + 1)        # dosya yerine rakam: '5' = e
    return ks + [k5]


def expected_screen(prog, board):
    rows = []
    for r in range(7, -1, -1):
        row = ''
        for f in range(8):
            p = board.piece_at(chess.square(f, r))
            row += p.symbol() if p else '.'
        rows.append(row)
    if prog.flip and board.turn == chess.BLACK:
        rows = [row[::-1] for row in rows[::-1]]
    return rows


def parse_screen(txt):
    lines = [l.strip('\r') for l in txt.split('\n')]
    rows = [l for l in lines if len(l) == 8 and all(c in '.PNBRQKpnbrqk' for c in l)]
    rest = ''.join(c for c in txt if c in '#=')
    return rows[:8], rest


class Fail(Exception):
    pass


class Session:
    """Bir emülatör çalışması: FEN'den başlar, plan(board) her girişte sıradaki 5 tuşu verir."""

    def __init__(self, prog, fen, plan, max_insn=3_000_000_000, last_k5=None):
        self.p, self.plan = prog, plan
        self.board = chess.Board(fen)
        self.events = []            # ('main', snap, ch, outlen) / ('key', outlen)
        self.out = []
        self.chk_since_main = 0
        self.spin = False
        self.injected = False
        self.max_insn = max_insn
        self.pending = None         # (keys, expected move, pre-state, events index)
        self.queue = []
        self.log = []
        self.last_k5 = last_k5      # insanın son 5. tuşu (bilgisayarın terfisi için)
        self.stats = dict(attempts=0, played=0, refused=0, cpu_moves=0, ends=0)

    # --- durum ---------------------------------------------------------------------------
    def snap(self, uc):
        return bytes(uc.mem_read(self.p.eng.ledger, perft.SPAN))

    def decode(self, snap, side_black):
        e = self.p.eng
        key = e.key(snap, 'b' if side_black else 'w')
        hm = None
        if self.p.fifty:
            hm = (snap[0] + 1) & 0xFF
        return key, hm

    def ref_key(self, b):
        return (b.board_fen(), b.castling_xfen(), b.ep_square, 'b' if b.turn == chess.BLACK else 'w')

    def check_integrity(self, snap, where):
        e, p = self.p.eng, self.p
        base = e.base
        for i in range(256):
            v = snap[base + i]
            r, c = i >> 4, i & 15
            if r >= 8 or c >= 8:
                if v != e.FRONT:
                    raise Fail(f'{where}: çerçeve bozuldu: tahta+{i:#04x} = {v:#04x}')
                continue
            if v == 0:
                continue
            t = v & 7
            if t not in e.type_of:
                raise Fail(f'{where}: geçersiz taş kodu {v:#04x} kare {chess.square_name(chess.square(c, 7 - r))}')
            black = bool(v & e.BLACK)
            extra = v & ~(7 | e.BLACK | e.UNMOVED | e.BPAWN) & 0xFF
            if extra:
                raise Fail(f'{where}: taşta fazladan bit {v:#04x}')
            if (v & e.BPAWN) and not (black and e.type_of[t] == chess.PAWN):
                raise Fail(f'{where}: siyah piyon işareti yanlış taşta {v:#04x}')
            if black and e.type_of[t] == chess.PAWN and e.BPAWN and not (v & e.BPAWN):
                raise Fail(f'{where}: siyah piyonda işaret yok {v:#04x}')
            if (v & e.UNMOVED) and e.type_of[t] not in (chess.KING, chess.ROOK):
                raise Fail(f'{where}: UNMOVED yanlış taşta {v:#04x}')
            if v & e.UNMOVED:
                home = 0 if black else 7
                okc = (4,) if e.type_of[t] == chess.KING else (0, 7, 3, 5)   # 3/5: rokta konan kale işareti korur
                if r != home or c not in okc:
                    raise Fail(f'{where}: oynamış taşta UNMOVED kalmış: {v:#04x} kare {chess.square_name(chess.square(c, 7 - r))}')
        # defter: enp (2 bayt) ve hm dışında hepsi FRONT
        enp_o = e.enp - e.ledger
        for i in range(0x80):
            if i in (enp_o, enp_o + 1) or (p.fifty and i == 0):
                continue
            if snap[i] != e.FRONT:
                raise Fail(f'{where}: defter bozuldu: ledger+{i:#04x} = {snap[i]:#04x}')

    def compare(self, snap, ch, board, where):
        key, hm = self.decode(snap, bool(ch & self.p.eng.BLACK))
        ref = self.ref_key(board)
        if key != ref:
            raise Fail(f'{where}: durum farklı\n   program: {key}\n   beklenen: {ref}')
        if self.p.fifty and board.halfmove_clock <= self.p.plies and hm != board.halfmove_clock:
            raise Fail(f'{where}: 50 hamle sayacı {hm}, beklenen {board.halfmove_clock}')
        self.check_integrity(snap, where)

    def screen_check(self, i, board, where):
        """events[i] bir main; ekranda o konum çizilmeli."""
        start = self.events[i][3]
        end = self.events[i + 1][-1] if i + 1 < len(self.events) else len(self.out)
        txt = ''.join(self.out[start:end])
        rows, rest = parse_screen(txt)
        exp = expected_screen(self.p, board)
        if rows != exp:
            raise Fail(f'{where}: ekran farklı\n   ekran: {rows}\n   beklenen: {exp}')
        return rest

    def frozen(self, board):
        p = self.p
        if p.fifty and p.light and board.halfmove_clock >= p.plies:
            return True
        return False

    def game_over_char(self, board):
        """non-LIGHT iki kişilik: bu konumda basılması gereken işaret (yoksa None)."""
        p = self.p
        if p.cpu or p.light:
            return None
        if not any(True for _ in board.legal_moves):
            return '#' if board.is_check() else '='
        if p.fifty and board.halfmove_clock >= p.plies:
            return '='
        return None

    # --- ana akış ----------------------------------------------------------------------------
    def on_main(self, uc):
        if not self.injected:
            snap, side = self.p.eng.encode(self.board)
            snap = bytearray(snap)
            if self.p.fifty:
                snap[0] = (0xFF + self.board.halfmove_clock) & 0xFF
            uc.mem_write(self.p.eng.ledger, bytes(snap))
            cx = uc.reg_read(UC_X86_REG_CX)
            uc.reg_write(UC_X86_REG_CX, (side << 8) | (cx & 0xFF))
            self.injected = True
        cx = uc.reg_read(UC_X86_REG_CX)
        self.events.append(('main', self.snap(uc), cx >> 8, len(self.out)))
        self.chk_since_main = 0

    def on_chk(self, uc):
        self.chk_since_main += 1
        if self.chk_since_main > 6:
            self.spin = True
            uc.emu_stop()

    def settle(self, final=False):
        """Bekleyen denemenin sonucunu doğrula. events: deneme başından beri olanlar."""
        b = self.board
        if self.pending is None:
            # ilk giriş: yalnız yükleme main'i olmalı (ve bilgisayar sırasıysa onun hamlesi)
            evs = self.events
            mains = [i for i, e in enumerate(evs) if e[0] == 'main']
            if not mains:
                raise Fail('yükleme sonrası main görülmedi')
            i0 = mains[0]
            self.compare(evs[i0][1], evs[i0][2], b, 'yükleme')
            rest = self.screen_check(i0, b, 'yükleme')
            self._end_and_cpu(mains[1:], rest, final, 'yükleme')
            return
        keys, mv, pre, idx = self.pending
        evs = self.events[idx:]
        mains = [idx + i for i, e in enumerate(evs) if e[0] == 'main']
        where = f'{b.fen()} | tuşlar {keys!r}'
        if mv is None:
            if mains:
                e = self.events[mains[0]]
                k, _ = self.decode(e[1], e[2] & self.p.eng.BLACK)
                raise Fail(f'{where}: geçersiz deneme OYNANDI -> {k}')
            if self.spin or final and self.reason not in ('input exhausted',):
                raise Fail(f'{where}: geçersiz denemeden sonra program durdu ({self.reason})')
            cur = self.cur_snap
            if cur != pre:
                diff = [i for i in range(len(pre)) if pre[i] != cur[i]]
                raise Fail(f'{where}: reddedilen deneme belleği değiştirdi: farklı baytlar {[hex(self.p.eng.ledger + i) for i in diff[:8]]}')
            self.stats['refused'] += 1
            return
        if not mains:
            raise Fail(f'{where}: yasal hamle {mv.uci()} REDDEDİLDİ')
        b.push(mv)
        self.stats['played'] += 1
        e = self.events[mains[0]]
        self.compare(e[1], e[2], b, f'{where} -> {mv.uci()}')
        rest = self.screen_check(mains[0], b, f'{where} -> {mv.uci()}')
        self._end_and_cpu(mains[1:], rest, final, f'{where} -> {mv.uci()}')

    def _end_and_cpu(self, more_mains, rest, final, where):
        b, p = self.board, self.p
        g = self.game_over_char(b)
        if not p.cpu:
            if more_mains:
                raise Fail(f'{where}: fazladan main')
            if g:
                if not final or self.reason != 'exit':
                    raise Fail(f'{where}: oyun bitmeliydi ({g}) ama program devam ediyor')
                if rest != g:
                    raise Fail(f"{where}: oyun sonu işareti '{rest}', beklenen '{g}'")
                self.stats['ends'] += 1
                self.ended = True
            else:
                if rest:
                    raise Fail(f"{where}: beklenmeyen işaret '{rest}'")
                if final and self.reason == 'exit':
                    raise Fail(f'{where}: oyun bitmemişken program çıktı')
            return
        # bilgisayar sürümü
        if rest:
            raise Fail(f"{where}: bilgisayar sürümünde işaret '{rest}'")
        if b.turn == chess.BLACK:
            legal = list(b.legal_moves)
            if not legal:
                if more_mains:
                    raise Fail(f'{where}: hamlesi yokken bilgisayar oynadı')
                if not self.spin:
                    raise Fail(f'{where}: bilgisayarın hamlesi yok; boş döngü beklendi ({self.reason})')
                self.stats['ends'] += 1
                self.ended = True
                return
            if not more_mains:
                raise Fail(f'{where}: bilgisayar oynamadı ({"döngü" if self.spin else self.reason})')
            e = self.events[more_mains[0]]
            want = p.promo_piece(K(self.last_k5)) if self.last_k5 is not None else chess.QUEEN
            key, _ = self.decode(e[1], e[2] & p.eng.BLACK)
            hit = None
            for m in legal:
                if m.promotion and m.promotion != want:
                    continue
                b.push(m)
                if self.ref_key(b) == key:
                    hit = m
                b.pop()
                if hit:
                    break
            if not hit:
                raise Fail(f'{where}: bilgisayarın hamlesi yasal değil ya da tahta bozuk -> {key} (terfi beklenen {chess.piece_name(want)})')
            b.push(hit)
            self.stats['cpu_moves'] += 1
            self.compare(e[1], e[2], b, f'{where} bilgisayar {hit.uci()}')
            self.screen_check(more_mains[0], b, f'{where} bilgisayar {hit.uci()}')
            if len(more_mains) > 1:
                raise Fail(f'{where}: fazladan main')
            if not any(True for _ in b.legal_moves):
                self.ended = True      # insan hamlesiz: girişler reddedilir
        elif more_mains:
            raise Fail(f'{where}: fazladan main')

    def key_cb(self, uc):
        self.chk_since_main = 0
        if not self.queue:
            # yeni bir deneme sınırı: öncekini doğrula
            self.cur_snap = self.snap(uc)
            self.events.append(('key', len(self.out)))
            self.settle()
            nxt = self.plan(self)
            if nxt is None:
                return None
            keys = list(nxt)
            mv = expected_move(self.p, self.board, keys, self.frozen(self.board) or self.ended_human())
            self.pending = (keys, mv, self.cur_snap, len(self.events))
            self.queue = [K(k) for k in keys]
            self.stats['attempts'] += 1
            if mv is not None:
                self.last_k5 = keys[4]
            elif self.p.cpu:
                self.last_k5 = keys[4]       # reddedilen denemenin 5. tuşu da son tuş olur
        return self.queue.pop(0)

    def ended_human(self):
        return not any(True for _ in self.board.legal_moves)

    def run(self):
        p = self.p
        self.ended = False
        mu = Uc(UC_ARCH_X86, UC_MODE_16)
        mu.mem_map(0, 0x110000)
        mu.mem_write(p.base, p.code)
        if not p.boot:
            mu.mem_write(0, b'\xcd\x20')
        for r in (UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS):
            mu.reg_write(r, 0)
        mu.reg_write(UC_X86_REG_SP, 0xFFFE)
        if not p.boot:
            mu.reg_write(UC_X86_REG_CX, 0xFF); mu.reg_write(UC_X86_REG_SI, 0x100)
            mu.reg_write(UC_X86_REG_DI, 0xFFFE); mu.reg_write(UC_X86_REG_BP, 0x91C)
        out = self.out
        st = {'done': False, 'reason': ''}

        def give(uc, write):
            try:
                k = self.key_cb(uc)
            except Fail as ex:
                st['fail'] = str(ex); uc.emu_stop(); return
            if k is None:
                st['reason'] = 'input exhausted'; uc.emu_stop(); return
            write(k)

        def hook_intr(uc, intno, user):
            ah = (uc.reg_read(UC_X86_REG_AX) >> 8) & 0xFF
            if intno == 0x10 and ah == 0x0E:
                out.append(chr(uc.reg_read(UC_X86_REG_AX) & 0xFF))
            elif intno == 0x16 and ah in (0, 0x10):
                give(uc, lambda k: uc.reg_write(UC_X86_REG_AX, (k[1] << 8) | k[0]))
            elif intno == 0x21 and ah == 0x01:
                def w(k):
                    uc.reg_write(UC_X86_REG_AX, (uc.reg_read(UC_X86_REG_AX) & 0xFF00) | k[0]); out.append(chr(k[0]))
                give(uc, w)
            elif intno == 0x29:
                out.append(chr(uc.reg_read(UC_X86_REG_AX) & 0xFF))
            elif intno == 0x20:
                st['reason'] = 'exit'; uc.emu_stop()
            else:
                st['reason'] = f'unhandled int {intno:#x}'; uc.emu_stop()
        mu.hook_add(UC_HOOK_INTR, hook_intr)
        mu.hook_add(UC_HOOK_CODE, lambda uc, a, s, u: self.on_main(uc), begin=p.main, end=p.main)
        if p.cpu and p.chk is not None:
            mu.hook_add(UC_HOOK_CODE, lambda uc, a, s, u: self.on_chk(uc), begin=p.chk, end=p.chk)
        if p.halt >= 0:
            def hh(uc, a, s, u):
                st['reason'] = 'exit'; uc.emu_stop()
            mu.hook_add(UC_HOOK_CODE, hh, begin=p.base + p.halt, end=p.base + p.halt)
        try:
            mu.emu_start(p.base, 0xFFFFF, count=self.max_insn)
            if not st['reason'] and not self.spin and 'fail' not in st:
                st['reason'] = 'instruction limit'
        except UcError as e:
            st['reason'] = f'UcError {e} at {mu.reg_read(UC_X86_REG_IP):#x}'
        if 'fail' in st:
            raise Fail(st['fail'])
        self.reason = 'spin' if self.spin else st['reason']
        if self.reason == 'input exhausted':
            return
        # program kendisi durdu (çıkış, döngü ya da hata): son denemeyi doğrula
        self.cur_snap = self.snap(mu)
        self.events.append(('key', len(self.out)))
        if self.reason not in ('exit', 'spin'):
            raise Fail(f'beklenmeyen durma: {self.reason}')
        self.settle(final=True)


# --- planlar ------------------------------------------------------------------------------------
PROMO_KEYS = ['\r', 'q', 'Q', 'n', 'N', 'r', 'R', 'b', 'B', 'k', 'K', 'p', ' ', '1', '8', 'x',
              '\x1b', '\x08', '\x0e', '\x12', '\x02', '\t', (0, 0x31), (0x6E, 0x00), (0x72, 0x31)]
GARBAGE = list('abcdefghijklmnopqrstuvwxyzABCDEFGH0123456789 \r\x08\x1b-=.,;') + [(0, 0x48), (0, 0x50), (0, 0x3B)]


def illegal_attempts(prog, board, rng, n_random=25):
    """Bu konumda reddedilmesi gereken 5'li denemeler (beklenti modelle yine de hesaplanır)."""
    out = []
    legal = set(board.legal_moves)
    for m in board.generate_pseudo_legal_moves():
        if m not in legal:
            out.append(move_keys(m, rng, rng.choice(PROMO_KEYS)))
    for c in ('e1g1', 'e1c1', 'e8g8', 'e8c8', 'e1h1', 'e1a1', 'e8h8', 'e1f1'):
        m = chess.Move.from_uci(c)
        if m not in legal:
            out.append(list(c) + ['\r'])
    tmp = board.copy(stack=False)
    tmp.turn = not tmp.turn
    tmp.ep_square = None
    for m in list(tmp.pseudo_legal_moves)[:30]:          # rakibin taşlarıyla oynamak
        out.append(move_keys(m, rng))
    if board.ep_square is None:                           # olmayan geçerken alma
        for f in range(8):
            for r, dr in ((4, 1), (3, -1)):
                sq = chess.square(f, r)
                p = board.piece_at(sq)
                if p and p.piece_type == chess.PAWN and p.color == board.turn:
                    for df in (-1, 1):
                        if 0 <= f + df < 8:
                            out.append(list(chess.square_name(sq) + chess.square_name(chess.square(f + df, r + dr))) + ['\r'])
    for _ in range(n_random):
        a, z = rng.randrange(64), rng.randrange(64)
        out.append(list(chess.square_name(a) + chess.square_name(z)) + [rng.choice(PROMO_KEYS)])
    for _ in range(n_random):
        out.append([rng.choice(GARBAGE) for _ in range(5)])
    rng.shuffle(out)
    return out


def legal_variants(prog, board, rng):
    """Her yasal hamle (terfide her taş için çeşitli 5. tuşlar)."""
    out = []
    seen = set()
    for m in board.legal_moves:
        if m.promotion:
            key = (m.from_square, m.to_square)
            if key in seen:
                continue
            seen.add(key)
            ks = rng.sample(PROMO_KEYS, 8) + ['\r', 'n', 'r', 'b']
            for k5 in ks:
                out.append(move_keys(m, None, k5))
        else:
            out.append(move_keys(m, rng, rng.choice(['\r', '\r', 'n', 'b', 'r', 'q', ' '])))
    return out


def walk_plan(rng, plies, n_illegal=3, bias=True):
    state = {'left': plies, 'ill': 0}

    def plan(sess):
        b = sess.board
        if sess.ended or sess.frozen(b) or not any(True for _ in b.legal_moves):
            # oyun bitti: yine de birkaç deneme reddedilmeli
            if state['ill'] < 2:
                state['ill'] += 1
                return [rng.choice(GARBAGE) for _ in range(5)] if rng.random() < .5 else move_keys(rng.choice(list(b.pseudo_legal_moves) or [chess.Move.from_uci('e2e4')]), rng)
            return None
        if sess.p.cpu and b.turn == chess.BLACK:
            return None
        if state['ill'] < n_illegal and rng.random() < 0.6:
            state['ill'] += 1
            cand = illegal_attempts(sess.p, b, rng, 4)
            return rng.choice(cand)
        if state['left'] <= 0:
            return None
        legal = list(b.legal_moves)
        if not legal:
            state['ill'] += 1
            return [rng.choice(GARBAGE) for _ in range(5)] if state['ill'] < n_illegal + 3 else None
        state['ill'] = 0
        state['left'] -= 1
        special = [m for m in legal if m.promotion or b.is_castling(m) or b.is_en_passant(m)
                   or b.is_capture(m) or b.gives_check(m)
                   or (b.piece_type_at(m.from_square) == chess.PAWN and abs(m.to_square - m.from_square) == 16)]
        m = rng.choice(special) if (bias and special and rng.random() < 0.7) else rng.choice(legal)
        k5 = rng.choice(PROMO_KEYS) if m.promotion else rng.choice(['\r', '\r', 'n'])
        return move_keys(m, rng, k5)
    return plan


def list_plan(attempts, then=None):
    it = iter(attempts)

    def plan(sess):
        for a in it:
            return a
        return then(sess) if then else None
    return plan


def run_position(prog, name, fen, rng, max_legal, walk_after, fails, stats):
    board = chess.Board(fen)
    cpu_turn = prog.cpu and board.turn == chess.BLACK
    if cpu_turn:
        # bilgisayar önce oynar; sonra insan için kısa yürüyüş
        jobs = [('cpu-first', walk_plan(rng, walk_after))]
    else:
        ill = illegal_attempts(prog, board, rng)
        leg = legal_variants(prog, board, rng)
        if max_legal and len(leg) > max_legal:
            leg = rng.sample(leg, max_legal)
        if prog.cpu and prog.ply >= 3:
            ill = ill[:12]
        jobs = []
        first = leg[0] if leg else None
        jobs.append(('geçersizler', list_plan(ill + ([first] if first else []), walk_plan(rng, walk_after))))
        for a in leg[1:]:
            jobs.append(('yasal', list_plan([a], walk_plan(rng, walk_after))))
    for kind, plan in jobs:
        sess = Session(prog, fen, plan)
        try:
            sess.run()
        except Fail as ex:
            fails.append(f'[{prog.name}.{prog.kind}] {name} ({kind}): {ex}')
        except Exception as ex:
            fails.append(f'[{prog.name}.{prog.kind}] {name} ({kind}): İSTİSNA {type(ex).__name__}: {ex}')
        for k, v in sess.stats.items():
            stats[k] = stats.get(k, 0) + v


def main():
    args = sys.argv[1:]
    name, kind = args[0], args[1]
    seed = int(args[args.index('--seed') + 1]) if '--seed' in args else 1
    walk = int(args[args.index('--walk') + 1]) if '--walk' in args else 0
    max_legal = int(args[args.index('--max-legal') + 1]) if '--max-legal' in args else 0
    walk_after = int(args[args.index('--after') + 1]) if '--after' in args else 2
    only = args[args.index('--only') + 1].split(',') if '--only' in args else None
    rng = random.Random(seed)
    prog = Prog(name, kind)
    fails, stats = [], {}
    t = time.time()
    poss = list(positions.EDGE)
    if prog.fifty:
        poss += positions.FIFTY
        if prog.plies != 100:
            poss = [(n, f.replace(' 99 120', f' {prog.plies - 1} 200').replace(' 98 120', f' {prog.plies - 2} 200')
                     .replace(' 90 120', f' {prog.plies - 10} 200')) for n, f in poss]
    walk_pool = list(poss)
    scripts = list(positions.SCRIPTS)
    if only:
        poss = [p for p in poss if p[0] in only]
        scripts = [p for p in scripts if p[0] in only]
    for sname, fen, seq in scripts:
        if prog.cpu and any(i % 2 for i in range(len(seq))):
            seq = [a for i, a in enumerate(seq) if i % 2 == 0] if False else seq
        attempts = [list(a[:4]) + [a[4] if len(a) > 4 else '\r'] for a in seq]
        if prog.cpu:
            # bilgisayar sürümünde yalnız beyazın hamleleri girilir; siyahınkini bilgisayar seçer
            attempts = [a for i, a in enumerate(attempts) if i % 2 == 0][:1] + [list('e1g1') + ['\r'], list('e1c1') + ['\r']]
        sess = Session(prog, fen, list_plan(attempts, walk_plan(rng, 4)))
        try:
            sess.run()
        except Fail as ex:
            fails.append(f'[{prog.name}.{prog.kind}] senaryo {sname}: {ex}')
        except Exception as ex:
            fails.append(f'[{prog.name}.{prog.kind}] senaryo {sname}: İSTİSNA {type(ex).__name__}: {ex}')
        for k, v in sess.stats.items():
            stats[k] = stats.get(k, 0) + v
    for pname, fen in poss:
        run_position(prog, pname, fen, rng, max_legal, walk_after, fails, stats)
    # rastgele uzun yürüyüşler (zor pozisyonlardan başlayarak)
    for i in range(walk):
        pname, fen = rng.choice(walk_pool)
        sess = Session(prog, fen, walk_plan(rng, rng.randrange(10, 60)))
        try:
            sess.run()
        except Fail as ex:
            fails.append(f'[{prog.name}.{prog.kind}] yürüyüş#{i} {pname}: {ex}')
        except Exception as ex:
            fails.append(f'[{prog.name}.{prog.kind}] yürüyüş#{i} {pname}: İSTİSNA {type(ex).__name__}: {ex}')
        for k, v in sess.stats.items():
            stats[k] = stats.get(k, 0) + v
    print(f'{prog.name}.{"bin" if prog.boot else "com"}: {len(poss)} pozisyon, {walk} yürüyüş; '
          f'deneme={stats.get("attempts",0)} oynanan={stats.get("played",0)} reddedilen={stats.get("refused",0)} '
          f'bilgisayar={stats.get("cpu_moves",0)} oyun-sonu={stats.get("ends",0)}; HATA={len(fails)}  [{time.time()-t:.0f} s]')
    for f in fails[:40]:
        print('  ', f)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
