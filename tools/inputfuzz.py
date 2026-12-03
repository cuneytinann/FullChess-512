#!/usr/bin/env python3
"""Keyboard robustness test: what happens when the player types wrong, too few or too many keys.

The program reads every move attempt as exactly 5 keys and does not check them. This test feeds
random key streams that mix
  - well-formed attempts (file letter a-h in either case, main-row digit 1-8, twice, then a 5th
    key: Enter, a promotion letter or any other key), legal and illegal;
  - stray keys: other letters and digits, punctuation, Space, Backspace, Esc, Tab, Enter in the
    middle of a move, numeric-keypad digits, arrow and function keys (AL = 0 / E0), Ctrl+letter;
  - short attempts (one key missing), so that the 5-key count slips.
Checked at every 5-key boundary against python-chess:
  1. the board on screen is unchanged, or changed by exactly ONE legal move
     (vs computer: one legal move of the human followed by one legal reply of the computer);
  2. a well-formed attempt that starts on a boundary is played exactly when it is legal, with
     the promotion piece of its 5th key (N/n knight, R/r rook, B/b bishop, any other key queen);
  3. the program does not crash, and keeps asking for keys until the game is over.
Plus the recovery rule from the README: after 1-4 stray keys, typing the move and, while it is
not played, one extra Enter before typing it again lines the count up within 4 extra Enters.

usage: inputfuzz.py PROG [games] [seed] [--boot]
environment, as for fuzz.py: BOARDSRC=screen, FLIP=1, FIFTY=n, LIGHT=1, ALPHA=br; BOT=1 for the
vs-computer program"""
import os, random, sys
import chess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run16 import run, scan_code
import fuzz
from fuzz import engine_board, expected

BOT = os.environ.get('BOT') == '1'
PIECE_OF = {'n': chess.KNIGHT, 'r': chess.ROOK, 'b': chess.BISHOP}
KEYPAD = {'0': 0x52, '1': 0x4F, '2': 0x50, '3': 0x51, '4': 0x4B, '5': 0x4C, '6': 0x4D, '7': 0x47, '8': 0x48, '9': 0x49}
STRAY = ([(ord(c), scan_code(ord(c))) for c in 'ijklmopqstuvwxyzIJKLMOPQSTUVWXYZ90-=[];\',./`\\ ']
         + [(8, 0x0E), (0x1B, 0x01), (9, 0x0F), (0x0D, 0x1C)]                 # Backspace Esc Tab Enter
         + [(ord(c), s) for c, s in KEYPAD.items()]                          # numeric keypad digits
         + [(0, 0x48), (0xE0, 0x50), (0, 0x4B), (0xE0, 0x4D), (0, 0x3B)]     # arrows, F1
         + [(i, scan_code(0x60 + i)) for i in (1, 3, 5, 14, 18, 26)])        # Ctrl+letter


def square_keys(sq, rng):
    f, r = chess.square_name(sq)
    return [f.upper() if rng.random() < 0.3 else f, r]


def fifth_key(move, rng):
    if move.promotion:
        return rng.choice({chess.KNIGHT: 'nN', chess.ROOK: 'rR', chess.BISHOP: 'bB'}.get(move.promotion, '\rqQ 5'))
    return '\r' if rng.random() < 0.8 else rng.choice('qx 7N')


def replies(b):
    """Positions the screen may show after b's side moved: python-chess boards to compare."""
    if not BOT or b.is_game_over():
        yield b
        return
    for r in list(b.legal_moves):
        b.push(r)
        yield b
        b.pop()


def find_moves(b, eb):
    """The legal move (plus computer reply) that turns b into the screen board eb, or None."""
    for m in list(b.legal_moves):
        b.push(m)
        if not BOT or b.is_game_over():
            if expected(b) == eb:
                b.pop()
                return [m]
        else:
            for r in list(b.legal_moves):
                b.push(r)
                hit = expected(b) == eb
                b.pop()
                if hit:
                    b.pop()
                    return [m, r]
        b.pop()
    return None


def game(path, boot, rng, groups):
    b = chess.Board()
    st = {'keys': 0, 'q': [], 'exp': None, 'err': None, 'played': 0, 'rejected': 0,
          'stray': 0, 'accidental': 0, 'promo': 0, 'over': False}

    def check_boundary(eb):
        exp, st['exp'] = st['exp'], None
        if eb == expected(b):
            if isinstance(exp, chess.Move):
                st['err'] = f'legal attempt {exp.uci()} was not played (fen {b.fen()})'
            st['rejected'] += exp == 'reject'
            return
        seq = find_moves(b, eb)
        if seq is None:
            st['err'] = f'board changed, but not by one legal move (fen before: {b.fen()})'
        elif exp == 'reject':
            st['err'] = f'illegal attempt was played as {seq[0].uci()} (fen {b.fen()})'
        elif exp is not None and seq[0] != exp:
            st['err'] = f'attempt {exp.uci()} was played as {seq[0].uci()} (fen {b.fen()})'
        else:
            st['accidental'] += exp is None       # slipped keys that happened to spell a legal move
            st['played'] += 1
            for m in seq: b.push(m)

    def new_chunk(aligned):
        """Queue the next keys. Returns the expectation if this is a well-formed attempt on a boundary."""
        x = rng.random()
        if x < 0.55 and aligned:
            legal = list(b.legal_moves)
            if rng.random() < 0.6:
                m = fuzz.biased_choice(b, rng)        # prefers castling, e.p., promotion, captures
                st['promo'] += bool(m.promotion)
                k5 = fifth_key(m, rng)
                exp = chess.Move(m.from_square, m.to_square, PIECE_OF.get(k5.lower(), chess.QUEEN)) if m.promotion else m
            else:
                near = [x for x in b.pseudo_legal_moves if not b.is_legal(x)]   # into check, pinned, ...
                if near and rng.random() < 0.6:
                    m = rng.choice(near)
                else:
                    f, t = rng.randrange(64), rng.randrange(64)
                    m = chess.Move(f, t)
                    if b.is_legal(m) or b.is_legal(chess.Move(f, t, chess.QUEEN)):
                        return new_chunk(aligned)
                k5, exp = fifth_key(m, rng), 'reject'
            st['q'] = square_keys(m.from_square, rng) + square_keys(m.to_square, rng) + [k5]
            return exp
        if x < 0.8:                               # one key missing
            m = rng.choice(list(b.legal_moves))
            ks = square_keys(m.from_square, rng) + square_keys(m.to_square, rng) + ['\r']
            del ks[rng.randrange(5)]
            st['q'] = ks
        else:                                     # 1-4 stray keys
            st['q'] = [rng.choice(STRAY) for _ in range(rng.randint(1, 4))]
            st['stray'] += len(st['q'])
        return None

    def provider(uc):
        if st['err']:
            return None
        if st['keys'] % 5 == 0:
            if st['keys']:
                check_boundary(engine_board(uc))
                if st['err']: return None
            if fuzz.game_over(b) or st['keys'] >= groups * 5:
                st['over'] = True
                return None
            if not st['q']:
                st['exp'] = new_chunk(True)
        elif not st['q']:
            new_chunk(False)
        st['keys'] += 1
        return st['q'].pop(0)

    out, reason, mu = run(path, provider, boot, max_insn=int(os.environ.get('MAXINSN', 1_500_000_000)))
    if not st['err'] and not st['over']:
        # The game ended inside the program (result shown, or the computer has no move and spins):
        # the last group must have been the move that ended it.
        if st['keys'] % 5 == 0 and (reason == 'exit' or 'limit' in reason):
            check_boundary(engine_board(mu))
            if not st['err'] and not fuzz.game_over(b):
                st['err'] = f'program stopped ({reason}) although the game is not over (fen {b.fen()})'
        else:
            st['err'] = f'program stopped asking for keys: {reason}'
    return st


def recovery(path, boot):
    """README: after 1-4 stray keys, retype the move with one extra Enter before each retry."""
    errs = []
    start = chess.Board()
    after = start.copy(); after.push_uci('e2e4')
    good = {expected(x) for x in replies(after)} if BOT else {expected(after)}
    for k in range(1, 5):
        for stray in ('\r', '\b', 'x', ' ', '9'):
            plan = [stray] * k + list('e2e4\r')
            st = {'extra': 0, 'result': None}

            def provider(uc):
                if plan:
                    return plan.pop(0)
                eb = engine_board(uc)               # what the player sees after typing the move
                if eb in good:
                    st['result'] = 'ok'; return None
                if eb != expected(start):
                    st['result'] = 'another move was played'; return None
                if st['extra'] >= 4:
                    st['result'] = 'e2e4 not played after 4 extra Enters'; return None
                st['extra'] += 1
                plan.extend('\re2e4\r')
                return plan.pop(0)
            run(path, provider, boot)
            if st['result'] != 'ok':
                errs.append(f'{k} x {stray!r}: {st["result"]}')
    return errs


def main(path, games, seed, boot):
    rng = random.Random(seed)
    fails, tot = 0, {'played': 0, 'rejected': 0, 'stray': 0, 'accidental': 0, 'promo': 0}
    for g in range(games):
        st = game(path, boot, rng, rng.choice([40, 80, 150]))
        for k in tot: tot[k] += st[k]
        if st['err']:
            fails += 1
            print(f'game {g}: {st["err"]}')
            if fails >= 3: break
    rec = recovery(path, boot)
    for e in rec: print('recovery', e)
    print(f'{games} games, {fails} failing; recovery {20 - len(rec)}/20 ok; '
          + ', '.join(f'{k}={v}' for k, v in tot.items()))
    return fails + len(rec)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    sys.exit(1 if main(a[0], int(a[1]) if len(a) > 1 else 10, int(a[2]) if len(a) > 2 else 1,
                       '--boot' in sys.argv) else 0)
