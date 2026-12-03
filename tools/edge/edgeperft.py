#!/usr/bin/env python3
"""Zor pozisyonlarda perft: programın kendi üreticisi (gerçek makine kodu) python-chess'in
perft'iyle; her düğümde çocuk konumların listesi de (taşlar, rok hakları, e.p. karesi) karşılaştırılır.
usage: edgeperft.py VERSION boot|dos DEPTH"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chess, perft, positions
from e2e import VERSIONS, ROOT


def ref_perft(b, d):
    if d == 0:
        return 1
    n = 0
    for m in b.legal_moves:
        if d == 1:
            n += 1; continue
        b.push(m); n += ref_perft(b, d - 1); b.pop()
    return n


def main():
    name, kind, depth = sys.argv[1], sys.argv[2], int(sys.argv[3])
    ver = int(sys.argv[4]) if len(sys.argv) > 4 else depth
    src, flags = VERSIONS[name]
    flags = flags + (['-Dboot'] if kind == 'boot' else [])
    eng = perft.Engine(f'{ROOT}/src/{src}', flags)
    fails, t, nodes = [], time.time(), 0
    for pname, fen in positions.EDGE + positions.FIFTY:
        b = chess.Board(fen)
        snap, side = eng.encode(b)
        for d in range(1, depth + 1):
            p = perft.Perft(eng, min(d, ver))            # ver seviyesine kadar çocuk listesi doğrulanır
            try:
                n = p.node(snap, side, b.copy(), d, 0)
            except RuntimeError as ex:
                fails.append(f'{pname} d{d}: {ex}'); break
            ref = ref_perft(b.copy(), d)
            if n != ref or p.errors:
                fails.append(f'{pname} d{d}: program {n}, python-chess {ref}; {p.errors[:2]}'); break
            nodes += n
    print(f'{name}.{"bin" if kind == "boot" else "com"} perft d{depth} (her düğüm doğrulandı): '
          f'{len(positions.EDGE) + len(positions.FIFTY)} pozisyon, {nodes} yaprak; HATA={len(fails)}  [{time.time() - t:.0f} s]')
    for f in fails:
        print('  ', f)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
