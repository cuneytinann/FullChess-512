#!/usr/bin/env python3
"""Perft for FullChess: counts the tree of legal moves produced by the program's OWN move
generator (the real machine code, run under Unicorn) and compares it with the published perft
numbers of the six standard test positions (plus Position 4 mirrored, Black to move).

How it works
  The source is assembled with NASM (same flags as build.sh) together with a symbol map.
  For every node of the tree the position is written into the program's memory (board page,
  en passant square, castling = UNMOVED bits) and the program's `root` scan is called with the
  side to move in CH. The scan tries every candidate move; each time a move passes the legality
  test, execution reaches the label `try.ok`, where the board holds the position after that
  move. The tool copies that position and uses it as a child node: so the program itself
  computes en passant captures, castling rook moves and promotions.
  Promotions: legality does not depend on the piece chosen, so leaf counts multiply by 4; where
  child positions are needed, the scan is repeated with the N, R and B keys in the promotion
  key slot (`pkey`), so all four pieces come from the program's own promotion code.
  --verify D additionally compares, at every node above depth D, the full list of child
  positions (pieces, castling rights, e.p. square) with python-chess.

What the source must provide (labels cost no bytes)
  root     entry of the move scan (CH = side to move: 0 White, BLACK Black; CL = 0)
  try.ok   reached when a tried move is legal, with the stack as right after try's pusha
  pkey     byte holding the code of the last promotion key (scan code in boot builds,
           lower-case letter in DOS builds)
  board, ledger, enp, save, inp (and best for the vs-computer source); piece constants
  PAWN ROOK BISHOP KING KNIGHT QUEEN BLACK UNMOVED FRONT, and BPAWN if black pawns carry a mark.
  The 16-wide board page (row 0 = rank 8, 8 frame columns) is assumed.

usage: perft.py SOURCE.asm [NASM -D flags] [--depth N] [--verify D] [--pos 1,2,3,4,4m,5,6]
                [--same-as FILE]   (also check that FILE is byte-identical to this build)
exit status 0 = every count (and every verified child list) correct."""
import os, re, subprocess, sys, tempfile, time

import chess
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, UcError
from unicorn.x86_const import (UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS,
                               UC_X86_REG_SP, UC_X86_REG_CX, UC_X86_REG_BP, UC_X86_REG_IP,
                               UC_X86_REG_EFLAGS)

POSITIONS = {   # name: (FEN, [perft d1, d2, d3, d4])
    '1':  ('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', [20, 400, 8902, 197281]),
    '2':  ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1', [48, 2039, 97862, 4085603]),
    '3':  ('8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', [14, 191, 2812, 43238]),
    '4':  ('r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', [6, 264, 9467, 422333]),
    '4m': ('r2q1rk1/pP1p2pp/Q4n2/bbp1p3/Np6/1B3NBn/pPPP1PPP/R3K2R b KQ - 0 1', [6, 264, 9467, 422333]),
    '5':  ('rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8', [44, 1486, 62379, 2103487]),
    '6':  ('r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10', [46, 2079, 89890, 3894594]),
}
STOP = 0x0600                    # return address of the scan: emulation stops here
STACK = 0xF000                   # below the typed-move slot at 0xFFFC (two-player source)
SPAN = 0x180                     # ledger (0x80 bytes) + board page (0x100 bytes)
PROMO_KEYS = {  # piece -> code in the promotion key slot; boot: BIOS scan code, DOS: letter
    'boot': {chess.QUEEN: 0x1C, chess.KNIGHT: 0x31, chess.ROOK: 0x13, chess.BISHOP: 0x30},
    'dos':  {chess.QUEEN: 0x2D, chess.KNIGHT: ord('n'), chess.ROOK: ord('r'), chess.BISHOP: ord('b')},
}


def assemble(src, flags, workdir):
    """Assemble SOURCE with FLAGS; return (code bytes, symbol table)."""
    wrap = os.path.join(workdir, 'wrap.asm')
    mapf = os.path.join(workdir, 'out.map')
    out = os.path.join(workdir, 'out.bin')
    with open(wrap, 'w') as f:
        f.write(f'[map symbols {mapf}]\n%include "{os.path.abspath(src)}"\n')
    subprocess.run(['nasm', '-f', 'bin', *flags, wrap, '-o', out], check=True)
    syms = {}
    for line in open(mapf):
        m = re.match(r'^([0-9A-F]+)\s+([0-9A-F]+\s+)?([A-Za-z_.][\w.]*)\s*$', line.strip())
        if m:
            syms[m.group(3)] = int(m.group(2) or m.group(1), 16)
    return open(out, 'rb').read(), syms


class Engine:
    """The program's move generator, driven one position at a time."""

    def __init__(self, src, flags):
        self.flags = flags
        with tempfile.TemporaryDirectory() as d:
            self.code, s = assemble(src, flags, d)
        self.s = s
        self.mode = 'boot' if ('-Dboot' in flags or '-Dbios' in flags) else 'dos'
        self.cpu = 'best' in s                           # vs-computer source (keeps a best score)
        ply = [f for f in flags if f.startswith('-DPLY=')]
        self.ply = int(ply[0].split('=')[1]) if ply else (2 if self.cpu else 0)
        self.code_of = {chess.PAWN: s['PAWN'], chess.KNIGHT: s['KNIGHT'], chess.BISHOP: s['BISHOP'],
                        chess.ROOK: s['ROOK'], chess.QUEEN: s['QUEEN'], chess.KING: s['KING']}
        self.type_of = {v: k for k, v in self.code_of.items()}
        self.BLACK, self.UNMOVED, self.FRONT = s['BLACK'], s['UNMOVED'], s['FRONT']
        self.BPAWN = s.get('BPAWN', 0)
        self.board, self.ledger, self.enp = s['board'], s['ledger'], s['enp']
        self.base = self.board - self.ledger             # offset of the board inside a snapshot
        mu = self.mu = Uc(UC_ARCH_X86, UC_MODE_16)
        mu.mem_map(0, 0x110000)
        mu.mem_write(s['ORIGIN'], self.code)
        for r in (UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS):
            mu.reg_write(r, 0)
        self.found = []
        self.top_sp = STACK - 2 - 2 - 16                 # return slot, call try, pusha
        mu.hook_add(UC_HOOK_CODE, self._legal, begin=s['try.ok'], end=s['try.ok'])
        if not self.cpu:
            mu.mem_write(s['inp'], b'\0\0\0\0')          # typed move: never equal to a square

    def _legal(self, uc, addr, size, user):
        sp = uc.reg_read(UC_X86_REG_SP)
        if sp != self.top_sp:                            # a deeper search level (vs-computer, PLY >= 3)
            return
        frame = uc.mem_read(sp, 4)
        to, frm = frame[0], frame[2]                     # low bytes of the saved DI / SI
        self.found.append((bytes(uc.mem_read(self.ledger, SPAN)), frm, to))

    # --- positions -------------------------------------------------------------------------
    def encode(self, board):
        """python-chess Board -> (snapshot bytes, side code)."""
        mem = bytearray(SPAN)
        for i in range(SPAN):
            a = (self.ledger + i) & 0xFF
            mem[i] = self.FRONT if (a & 0x88) else 0
        for sq, p in board.piece_map().items():
            v = self.code_of[p.piece_type]
            if p.color == chess.BLACK:
                v |= self.BLACK | (self.BPAWN if p.piece_type == chess.PAWN else 0)
            mem[self.base + (7 - chess.square_rank(sq)) * 16 + chess.square_file(sq)] = v
        def unmoved(sq):
            mem[self.base + (7 - chess.square_rank(sq)) * 16 + chess.square_file(sq)] |= self.UNMOVED
        cr = board.castling_rights
        for color, ksq, rooks in ((chess.WHITE, chess.E1, (chess.H1, chess.A1)),
                                  (chess.BLACK, chess.E8, (chess.H8, chess.A8))):
            for r in rooks:
                if cr & chess.BB_SQUARES[r]:
                    unmoved(ksq); unmoved(r)
        if board.ep_square is not None:
            sq = self.board + (7 - chess.square_rank(board.ep_square)) * 16 + chess.square_file(board.ep_square)
            o = self.enp - self.ledger
            mem[o], mem[o + 1] = sq & 0xFF, sq >> 8
        return bytes(mem), (self.BLACK if board.turn == chess.BLACK else 0)

    def key(self, snap, side):
        """Snapshot -> comparable key: (placement FEN, castling, e.p. square, side to move)."""
        rows = []
        b = self.base
        for r in range(8):
            row, empty = '', 0
            for c in range(8):
                v = snap[b + r * 16 + c]
                if v == 0:
                    empty += 1; continue
                if empty: row += str(empty); empty = 0
                t = self.type_of.get(v & 7)
                ch = chess.piece_symbol(t) if t else '?'
                row += ch if v & self.BLACK else ch.upper()
            rows.append(row + (str(empty) if empty else ''))
        def um(r, c, code):
            v = snap[b + r * 16 + c]
            return (v & ~self.BLACK & 0xFF) in (code | self.UNMOVED,) and ((v & self.BLACK) != 0) == (r == 0)
        K, R = self.code_of[chess.KING], self.code_of[chess.ROOK]
        cast = ''
        if um(7, 4, K):
            cast += 'K' if um(7, 7, R) else ''
            cast += 'Q' if um(7, 0, R) else ''
        if um(0, 4, K):
            cast += 'k' if um(0, 7, R) else ''
            cast += 'q' if um(0, 0, R) else ''
        o = self.enp - self.ledger
        e = snap[o] | snap[o + 1] << 8
        ep = None
        if (e >> 8) == (self.board >> 8) and (e & 0x88) == 0:
            ep = chess.square(e & 7, 7 - ((e >> 4) & 7))
        return ('/'.join(rows), cast or '-', ep, side)

    # --- the scan ----------------------------------------------------------------------------
    def scan(self, snap, side, promo=chess.QUEEN):
        """Run the program's scan on a position; return [(child snapshot, from, to)]."""
        mu, s = self.mu, self.s
        mu.mem_write(self.ledger, snap)
        mu.mem_write(s['pkey'], bytes([PROMO_KEYS[self.mode][promo]]))
        cl, bp = 0, 0
        if self.cpu and self.ply >= 3:                   # human mode: children of this level are leaves
            # 3 plies: levels count 1, 2, 3 (leaf); 4 plies: levels count up to 0x100 (leaf CL = 0)
            cl = self.ply - 1 if self.ply == 3 else 0xFF
            bp = s['save'] + (cl - 1) * 0x100 if self.ply == 3 else s['save']   # this level's buffer
            mu.mem_write(bp, snap[:256])
            mu.mem_write(s['inp'] - s['save'] + bp, b'\0\0\0\0')            # inp: never a real move
            mu.mem_write(s['best'] - s['save'] + bp, b'\x7f\x7f')            # best = +0x7F7F (16 bit): nothing recorded
        else:
            mu.mem_write(s['save'], snap)
            if self.cpu:
                mu.mem_write(s['best'], b'\x7f\x7f\0\0\0')               # best (16 bit from 2 plies) = +0x7F7F
        mu.mem_write(STACK - 2, STOP.to_bytes(2, 'little'))
        mu.reg_write(UC_X86_REG_SP, STACK - 2)
        mu.reg_write(UC_X86_REG_CX, side << 8 | cl)
        mu.reg_write(UC_X86_REG_BP, bp)
        mu.reg_write(UC_X86_REG_EFLAGS, 0x0002)          # DF = 0
        self.found = []
        try:
            mu.emu_start(s['root'], STOP, timeout=5_000_000)
        except UcError as e:
            raise RuntimeError(f'emulation error {e} at {mu.reg_read(UC_X86_REG_IP):#06x}')
        if mu.reg_read(UC_X86_REG_IP) != STOP:
            raise RuntimeError(f'scan did not return (hang?) at {mu.reg_read(UC_X86_REG_IP):#06x}')
        return self.found

    def is_promo(self, snap, frm, to):
        return (snap[self.base + frm] & 7) == self.code_of[chess.PAWN] and (to >> 4) in (0, 7)

    def children(self, snap, side):
        """All legal children, promotions expanded to the four pieces by the program itself."""
        out = self.scan(snap, side)
        if any(self.is_promo(snap, f, t) for _, f, t in out):
            for piece in (chess.KNIGHT, chess.ROOK, chess.BISHOP):
                out += [c for c in self.scan(snap, side, piece) if self.is_promo(snap, c[1], c[2])]
        return out

    def count(self, snap, side):
        out = self.scan(snap, side)
        return len(out) + 3 * sum(self.is_promo(snap, f, t) for _, f, t in out)


def chess_children(board):
    out = []
    for m in board.legal_moves:
        board.push(m)
        out.append(((board.board_fen(), board.castling_xfen(), board.ep_square,
                     'b' if board.turn == chess.BLACK else 'w'), m))
        board.pop()
    return out


class Perft:
    def __init__(self, eng, verify):
        self.e, self.verify, self.errors = eng, verify, []

    def node(self, snap, side, board, depth, level):
        e = self.e
        if depth == 1 and level >= self.verify:
            return e.count(snap, side)
        kids = e.children(snap, side)
        nside = side ^ e.BLACK
        if level < self.verify:
            mine = sorted((e.key(k, 'b' if nside else 'w'), k) for k, _, _ in kids)
            ref = sorted(chess_children(board), key=lambda x: x[0])
            if [k for k, _ in mine] != [k for k, _ in ref]:
                mk, rk = [k for k, _ in mine], [k for k, _ in ref]
                extra = [k for k in mk if k not in rk]
                missing = [m.uci() for k, m in ref if k not in mk]
                self.errors.append(f'{board.fen()}: extra children {extra[:3]}, missing moves {missing[:6]}')
                return -1
            if depth == 1:
                return len(kids)
            total = 0
            for (k, snapk), (_, m) in zip(mine, ref):
                board.push(m)
                total += self.node(snapk, nside, board, depth - 1, level + 1)
                board.pop()
                if self.errors: return -1
            return total
        if depth == 1:
            return len(kids)
        return sum(self.node(k, nside, None, depth - 1, level + 1) for k, _, _ in kids)


def run(src, flags, depth, verify, names, same_as=None, quiet=False):
    eng = Engine(src, flags)
    fails = 0
    if same_as and open(same_as, 'rb').read()[:len(eng.code)] != eng.code:
        print(f'{same_as}: differs from a fresh build of {src} {" ".join(flags)}')
        fails += 1
    for name in names:
        fen, ref = POSITIONS[name]
        board = chess.Board(fen)
        snap, side = eng.encode(board)
        for d in range(1, depth + 1):
            p = Perft(eng, verify)
            t = time.time()
            try:
                n = p.node(snap, side, board.copy(), d, 0)
            except RuntimeError as ex:
                print(f'pos {name:2} d{d}: {ex}'); fails += 1; break
            ok = n == ref[d - 1] and not p.errors
            if not quiet or not ok:
                print(f'pos {name:2} d{d}: {n:>8} {"ok" if ok else "WRONG, expected " + str(ref[d - 1])}'
                      f'  ({time.time() - t:.1f} s)')
            for err in p.errors[:3]:
                print('   ', err)
            if not ok:
                fails += 1
                if not p.errors and verify < d:
                    print('    (finding the first wrong node: run again with --verify', d, ')')
                break
    return fails


def main(argv):
    depth, verify, names, same_as, quiet = 4, 2, list(POSITIONS), None, False
    args, flags, src = list(argv), [], None
    while args:
        a = args.pop(0)
        if a == '--depth': depth = int(args.pop(0))
        elif a == '--verify': verify = int(args.pop(0))
        elif a == '--pos': names = args.pop(0).split(',')
        elif a == '--same-as': same_as = args.pop(0)
        elif a == '--quiet': quiet = True
        elif a.startswith('-'): flags.append(a)
        else: src = a
    if not src:
        print(__doc__); return 2
    t = time.time()
    fails = run(src, flags, depth, verify, names, same_as, quiet)
    print(f'perft d{depth} (verified to d{min(verify, depth)}), {len(names)} positions: '
          f'{fails} failing  [{time.time() - t:.0f} s]')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
