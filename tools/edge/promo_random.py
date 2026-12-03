#!/usr/bin/env python3
"""Rastgele terfili pozisyonlar: insanın yasal hamlesi 5. tuş n/r/b ile ilk denemede reddediliyor mu?"""
import sys, random, chess, time
from e2e import Prog, Session, list_plan, Fail, move_keys
prog = Prog(sys.argv[1], sys.argv[2]); N = int(sys.argv[3]); rng = random.Random(int(sys.argv[4]))
def randpos():
    while True:
        b = chess.Board(None)
        sqs = rng.sample(range(64), 64)
        b.set_piece_at(chess.square(rng.randrange(8), rng.choice([0, 1, 2])), chess.Piece(chess.KING, chess.WHITE))
        wk = b.king(chess.WHITE)
        k = rng.choice([s for s in range(48, 64) if chess.square_distance(s, wk) > 1])
        b.set_piece_at(k, chess.Piece(chess.KING, chess.BLACK))
        f = rng.randrange(8); ps = chess.square(f, 6)
        if b.piece_at(ps): continue
        b.set_piece_at(ps, chess.Piece(chess.PAWN, chess.WHITE))
        for pt in rng.sample([chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.QUEEN, chess.ROOK], rng.randrange(1, 4)):
            for _ in range(10):
                s = chess.square(rng.randrange(8), rng.choice([7, 7, 6, 5]))
                if not b.piece_at(s): b.set_piece_at(s, chess.Piece(pt, chess.BLACK)); break
        for pt in rng.sample([chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN], rng.randrange(0, 3)):
            s = rng.randrange(8, 40)
            if not b.piece_at(s): b.set_piece_at(s, chess.Piece(pt, chess.WHITE))
        b.turn = chess.WHITE
        if b.is_valid() and any(m.promotion for m in b.legal_moves) and not b.is_check():
            return b
t = time.time(); att = ref = 0; ex = []
while att < N:
    b = randpos(); legal = list(b.legal_moves)
    for _ in range(3):
        m = rng.choice(legal); k5 = rng.choice('nrb')
        if m.promotion: m = chess.Move(m.from_square, m.to_square, promotion={'n': chess.KNIGHT, 'r': chess.ROOK, 'b': chess.BISHOP}[k5])
        s = Session(prog, b.fen(), list_plan([move_keys(m, None, k5)])); att += 1
        try: s.run()
        except Fail as e:
            if 'REDDEDİLDİ' in str(e):
                ref += 1
                if len(ex) < 4: ex.append(f'{b.fen()}  {m.uci()} + {k5}')
            else:
                print('BAŞKA HATA', b.fen(), m.uci(), k5, str(e)[:300])
print(f'{prog.name}.{prog.kind}: {att} rastgele deneme (5. tuş n/r/b, terfisi olan pozisyon), ilk denemede reddedilen yasal hamle: {ref} (%{100*ref/att:.1f})  [{time.time()-t:.0f} s]')
for e in ex: print('   örnek:', e)
