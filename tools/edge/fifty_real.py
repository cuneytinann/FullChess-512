#!/usr/bin/env python3
"""50 hamle kuralı, yükleme olmadan: başlangıç pozisyonundan gerçek oyun.
1.f3 Nc6 2.g4 e6 (son piyon hamlesi: sayaç 0, sıra beyazda), sonra atlar gidip gelir.
Varyantlar: 100. yarım hamle sessiz (=), 100. yarım hamle ...Qh4# (#), 99. yarım hamlede mat (#).
FIFTY'siz sürümlerde aynı oyun devam etmeli (bitiş yok), LIGHT50'de 100'den sonra her deneme reddedilmeli."""
import sys, chess
from e2e import Prog, Session, list_plan, Fail

START = chess.STARTING_FEN


def game(opening, quiet, mate):
    """opening: son piyon hamlesiyle biten açılış; quiet: sessiz yarım hamle sayısı; mate: sonra ...Qh4#."""
    b = chess.Board()
    seq = list(opening)
    for u in seq:
        b.push_uci(u)
    W, B = ['b1c3', 'c3b1'], ['c6b8', 'b8c6']
    for _ in range(quiet):
        if b.turn == chess.WHITE:
            u = W[0] if b.piece_at(chess.B1) else W[1]
        else:
            u = B[0] if b.piece_at(chess.C6) else B[1]
        seq.append(u); b.push_uci(u)
    if mate:
        assert b.turn == chess.BLACK
        seq.append('d8h4'); b.push_uci('d8h4')
        assert b.is_checkmate()
    return seq, b


def main():
    prog = Prog(sys.argv[1], sys.argv[2])
    L = prog.plies if prog.fifty else 100
    A = ['f2f3', 'b8c6', 'g2g4', 'e7e6']        # son piyon hamlesi siyahın: 1. sessiz yarım hamle beyazın
    Bo = ['f2f3', 'e7e6', 'g2g4']               # son piyon hamlesi beyazın: 1. sessiz yarım hamle siyahın
    cases = [(f'{L}. yarım hamle sessiz', A, L, False),
             (f'{L}. yarım hamle mat (...Qh4#)', A, L - 1, True),
             (f'{L - 1}. yarım hamle mat', Bo, L - 2, True),
             (f'{L - 1}. yarım hamle sessiz, oyun sürmeli', A, L - 1, False)]
    fails = 0
    for name, op, q, mate in cases:
        seq, bb = game(op, q, mate)
        attempts = [list(u) + ['\r'] for u in seq]
        extra = [list('c3b1') + ['\r'], list('b1c3') + ['\r'], list('a2a3') + ['\r'], list('e1f2') + ['\r']]
        s = Session(prog, START, list_plan(attempts + extra))
        try:
            s.run()
            print(f'  {name}: ok  (son sayaç {bb.halfmove_clock}, {"mat" if bb.is_checkmate() else "mat değil"}; '
                  f'oynanan={s.stats["played"]} reddedilen={s.stats["refused"]} oyun-sonu={s.stats["ends"]})')
        except Fail as ex:
            fails += 1
            print(f'  {name}: HATA {ex}')
    print(f'{prog.name}.{prog.kind}: 50 hamle gerçek oyun testi, HATA={fails}')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
