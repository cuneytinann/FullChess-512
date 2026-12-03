# FullChess

**Chess with the full rules of movement, in a single 512-byte x86 boot sector.**
Every move FIDE allows, no move it forbids.

**All four versions have the full rules of movement:** castling with all its conditions, en passant,
promotion to any piece, and no move that leaves or puts your own king in check; the game ends on
checkmate or stalemate. The versions differ only in what the table shows.

| Version | Opponent | 50-move rule | Result shown, board flips | Boot sector | DOS `.com` (in `bin/`) |
|---|---|---|---|---|---|
| **`fullchess-light.bin`** | a second player | – | – | **434 B** | 425 B `fclite.com` |
| **`fullchess.bin`** | a second player | ✓ | ✓ | **481 B** | 465 B `fchess.com` |
| **`fullchess-cpu.bin`** | the computer, 1 ply | – | – | **456 B** | 439 B `fcvscpu.com` |
| **`fullchess-cpu3.bin`** | the computer, 3 plies | – | – | **502 B** | 487 B `fcvscpu3.com` |

What the columns mean:
- **Opponent:** two players at one keyboard, or you (White) against the computer. The computer counts
  material only: 1 ply with values 1/2/3/4/5, or 3 plies with the standard values 1/3/3/5/9.
- **50-move rule:** the game is drawn automatically after 50 moves without a capture or pawn move.
- **Result shown, board flips:** `#` (checkmate) or `=` (stalemate or 50-move draw) ends the game,
  and the board turns around when Black is to move. Without this, the game simply stops at its end.
- **Sizes:** bytes of code in the boot sector (at most 510, then the `55 AA` signature) and the size
  of the DOS program.

The rule set is [FideLite](https://fidelite.art) L1.

**Quick start:** open https://copy.sh/v86/, choose `fullchess.bin` as *Floppy disk image*, press
*Start*, then type `e2e4` and press Enter.

---

## Why "full"

Most famous tiny chess programs play a simplified game. They leave out castling, en passant or
promotion, or let you make moves that are not legal in chess. Their authors say so openly; it is how
they get so small. FullChess asks a different question: **how small can a program be if it drops none
of the rules of movement?** The yardstick is FIDE's *Laws of Chess*, Articles 3.1–3.9 (moves,
including castling, en passant, promotion and moving into check) and Article 5 (checkmate,
stalemate).

| Program | Size | Platform | Castling | En passant | Promotion choice | Rejects illegal moves¹ | Ends on mate / stalemate |
|---|---|---|---|---|---|---|---|
| **FullChess** | **434–502 B** | boot sector | ✓ | ✓ | ✓² | ✓ | ✓³ |
| AttoChess (2026) | 272 B | DOS | ✗ | ✗ | ✗ no promotion | ✗ | ✗ |
| LeanChess | 288 B | DOS / BIOS | ✗ | ✗ | ✗ no promotion | ✗ | ✗ |
| Toledo Atomchess | 326–392 B | boot sector | ✗ | ✗ | ✗ no promotion | ✗ | ? |
| Super Micro Chess "mini" | 455 B | DOS | ✗ | ✗ | ✗ queen only | ? | ? |
| BootChess (2015) | 487 B | boot sector | ✗ | ✗ | ✗ queen only | ✗ king may move into check | ? |
| Super Micro Chess "full FIDE" | 583 B | DOS | ✓ | ✓ | ✓ | ? | ? |
| Toledo Atomchess Reloaded | 779 B | 2 boot sectors | ✓ | ✓ | ✗ queen only | ✓ | ? |

¹ Every move that breaks FIDE Article 3 is refused, including moves that leave your own king in check.
² The computer promotes to the piece you chose last (normally the queen).
³ `fullchess` shows `#` / `=`; the other versions just stop (see [Limitations](#limitations)).
? = not documented by the author. Features as documented by each author, checked on 19 November 2026.

Outside x86, ChesSkelet (ZX Spectrum) holds the Guinness record for the smallest chess program
(354 bytes, 2022; later 269 bytes); it does not implement all the rules. 1K ZX Chess (ZX81, 672 bytes,
1982–83) has no castling, promotion or en passant.

**As far as we know, FullChess is the smallest x86 chess program that implements FIDE's rules of
movement in full and fits in one 512-byte boot sector.** Every chess program under 512 bytes we know
of plays a simplified game.

---

## How to play

- Type a move as *from* and *to* squares, then Enter: `e2e4⏎`. Castle by moving the king: `e1g1`.
- Promote by pressing a piece letter instead of Enter: `e7e8` then `n` gives a knight. **N**, **R**,
  **B** (either case) give knight, rook, bishop; every other key gives a queen. The boot sector reads
  the physical key (scan code), the DOS versions read the letter.
- The board is 8 text rows: `.` empty, `PNBRQK` White, `pnbrqk` Black, rank 8 on top (in `fullchess`
  it turns around for Black; the coordinates you type are always the same).
- An illegal move is silently ignored; type it again.
- Against the computer you play White, and it answers at once.

**No line editing: Backspace does not work.** Every attempt is exactly **5 keys** (four coordinate
keys, then Enter or a promotion key), and the keys are not checked.
- **Made a typo?** Do not press Backspace. Fill the attempt up to 5 keys with Enter (it will be
  rejected), then type the move again. A Backspace already pressed counts as one of the 5 keys.
- **Lost count?** Type the move. If the board is not redrawn, press Enter once more and try again;
  at most 4 extra tries line the count up. Rarely, a shifted input happens to be a legal move and is
  played.
- The rank must be a digit key of the main keyboard (in the boot sector, keypad digits do not work).

---

## Running

- **Browser, nothing to install:** https://copy.sh/v86/ → *Floppy disk image* → pick any `.bin`
  → *Start*.
- **QEMU:** `qemu-system-i386 -fda bin/fullchess.img`
- **DOSBox / DOS:** run any `.com` in `bin/`, e.g. `fchess.com`.
- **Real hardware:** write the `.bin` to the first sector of a floppy or USB stick (`dd`, RaWrite).
  Not tried yet.

Files: `.bin` is the 512-byte boot sector itself; `.img` is the same sector padded to a 1.44 MB
floppy image; `.com` is the DOS program built from the same source.

## Building

```
bash build.sh      # needs nasm; rebuilds the four .bin files and bin/, prints sizes
nasm -f bin [-Dboot] <flags> src/fullchess.asm -o x.bin     # one version by hand (no -Dboot: .COM)
```

```
fullchess-light   src/fullchess.asm       -DLIGHT
fullchess         src/fullchess.asm       -DFIFTY -DFLIP
fullchess-cpu     src/fullchess-cpu.asm   -DPLY=1 -DSPIN
fullchess-cpu3    src/fullchess-cpu.asm   -DPLY=3 -DSTDVAL -DSPIN
```

Other combinations build too but are not prebuilt (boot / DOS bytes):
- **Two players:** result and flip without the 50-move rule `-DFLIP` 466/450; 50-move rule only
  `-DLIGHT -DFIFTY` 449/434; flip only `-DLIGHT -DFLIP` 445/430; result only (no flags) 455/439;
  75-move rule `-DPLIES=150` (same size); board redrawn after every attempt `-DLIGHT -DREDRAW` 434/425.
- **Computer:** 1 ply with values 1/3/3/5/9 `-DPLY=1 -DSTDVAL -DSPIN` 465/450; 2 plies `-DPLY=2
  -DSTDVAL -DSPIN` 479/464; 4 plies `-DPLY=4 -DSTDVAL -DSPIN` exactly 510 in the boot sector (not tested). `-DOR2` makes the deepest
  level take the bitwise OR of the threatened values instead of their maximum: 4 bytes shorter,
  and it overrates forks (2 plies 475/460, 3 plies 498/483).

## Testing

```
pip install unicorn chess
python3 tools/check.py          # quick: every version, about 1 minute on 2 cores
python3 tools/check.py full     # everything, perft to depth 4: about 25 minutes on 2 cores
```

`tools/check.py` rebuilds every version, compares the sizes with `tools/sizes.txt`, warns when NASM
quietly turns a short jump into a 5-byte pair, and runs every test on the boot sectors and the DOS
programs, with [python-chess](https://python-chess.readthedocs.io/) as referee. The programs run in
`tools/run16.py`, a 16-bit PC emulator on [Unicorn](https://www.unicorn-engine.org/) with BIOS and
DOS services; boot sectors start with random register values.

- `perft.py` — counts the legal-move tree of the program's own move generator on the standard perft
  positions and compares it with the published numbers; every child position is checked down to
  depth 2.
- `targeted.py` — hand-made cases: castling under every condition, en passant, every promotion, mate,
  stalemate, moving into check.
- `fuzz.py`, `botfuzz.py` — random games with illegal attempts mixed in; every computer move must be
  legal.
- `inputfuzz.py`, `promokeys.py`, `botpromo.py` — wrong keys, Backspace, missing keys, every promotion
  key, the computer's promotion.
- `edge/` — 61 tricky positions played end to end, the whole state compared with python-chess after
  every attempt; perft on them; 100 quiet plies from the start position.
- `qboot.py` — boots an image in QEMU and takes screenshots.

**Last full run (3 December 2026): 0 failures**, and the same behaviour as before the latest size
round, test by test. Outputs are kept in `TEST_RESULTS.txt`; `test.sh` is the older long regression
with fixed seeds.

### Making it smaller

Edit `src/`, run `python3 tools/check.py`, read the size column.
- All versions come from two sources with `%ifdef` options, so a byte saved in one version can break
  another; `check.py` builds and tests them all.
- The direction lists must stay in one 256-byte page with their descriptor table.
- `perft.py` needs the labels `try.ok` and `pkey`.
- `tools/search/` has the brute-force searches behind several instruction sequences;
  `tools/overlap.py` measures identical machine code against another program.
- Tricks from other programs are left out on purpose: see
  [Shorter tricks we leave out](#shorter-tricks-we-leave-out).

## How it works

- **Board:** a 16-wide board in one 256-byte page at `0x7F00`. Columns and rows 8–15 are a frame, so
  a step off the board needs no bounds check; loops stop when the address reaches `0x8000` (the sign
  bit). This page layout comes from Óscar Toledo's Atomchess.
- **Piece selection:** one descriptor byte per piece type, `28 × directions + offset of its direction
  list`; `aam 28` splits it into both in one instruction.
- **Stepping:** the target square is in DX (DH = board page, DL = square), so `add dl,[bx]` wraps
  inside the page (the 3-ply computer adds the step as a 16-bit number). Pawn moves are told apart by the direction byte: odd = diagonal, ±32 = double
  step.
- **Capture test:** a few `and`/`add`/`cmp` instructions, with constants found by exhaustive search,
  sort the target into own piece or frame, enemy king or enemy piece. In the two-player versions and
  `fullchess-cpu` a captured piece comes out with bit 6 set, which no piece byte has, so one
  `or al,[si]` then asks "empty target and sliding piece?" at once.
- **Legality by trying:** each candidate move is played on a copy of the position and all replies
  are scanned; if one can capture the king, the move is illegal. The same scan answers "in check?".
- **Castling** has no generator of its own: when the king's first step is legal and the king has
  never moved, the squares up to its unmoved rook must be empty and the king not in check; then the
  rook is put on the crossed square and the second step is tried as an ordinary move.
- **En passant square and 50-move counter** are saved and restored with the position, so a rejected
  attempt undoes them automatically.
- **Mate/stalemate:** legal moves are counted while matching your input; with none, the program checks
  whether the king is attacked (`#`) or not (`=`).
- **Squares from keys:** `aad 0xF0` computes file − 16 × rank in one instruction.
- **Display:** `aam 0x20` splits a square into colour and piece type, `aad 0x20` puts the colour back
  as the lower-case bit. The board flip XORs square addresses with `0x77`.
- **Computer:** the reply scan that checks legality also finds the opponent's most valuable capture.
  Score = value captured − that, over 1 or 3 plies. The first scan records the best move, a second
  identical scan plays it. In `fullchess-cpu3` the values 1/3/3/5/9 come from 8 bytes of arithmetic
  (`add`, `xor`, `aam 9`, `or`) instead of a table.
- **Promotion table in the start-up code:** in the two-player boot sectors the first bytes
  (`mov cx,0x3013` / `cld` / `xor ax,ax`) double as the table of the scan codes of R, B and N; the
  match position is the piece code itself. The computer versions do the same with their own codes.
- **Typed move on the stack:** the legal move that matches the input falls straight into the main
  loop; nothing is unwound.

Inline comments in `src/` are in Turkish. The full development record (every byte gained or lost,
dead ends, bugs, test numbers) is in Turkish in [`docs/DEVLOG.tr.md`](docs/DEVLOG.tr.md).

## Shorter tricks we leave out

We checked the other x86 chess programs under 1 KB for tricks that would make FullChess shorter. We do
not use them, so that the code stays our own; this is what they would save.

| Program | Trick | Effect on FullChess |
|---|---|---|
| Toledo Atomchess (326–392 B) | Pawn moves told apart by their place in the direction list (`inc`/`cmp`/`dec` flag trick) | **2 bytes** shorter; **3 bytes** in the computer versions (measured) |
| Toledo Atomchess | Stepping with the square in AX: `xchg ax,di` / `add al,[bx]` / `xchg ax,di` | **1 byte** shorter in the computer versions (measured) |
| Toledo Atomchess | Letter table holding "letter − piece code" | about 1 byte with the old piece codes; does not fit the black-pawn mark |
| Toledo Atomchess | Piece selection with `cmp`/`sbb`; square input with `imul`/`lea` | not shorter |
| LeanChess (288 B), AttoChess (272 B) | Letters computed with an `add`, if the bishop is shown as `O` | a few bytes, with a non-standard letter; not measured |
| LeanChess, AttoChess | Only half of the directions stored, the rest negated | a few bytes; not measured |
| ChessLin (2016) | Direction lists that share bytes (bishop −15, −17 = white pawn's first two) | **2 bytes** shorter in each version (measured; found independently twice, left out) |
| ChessLin (2016) | Back rank packed into a 32-bit constant, FPU stores to clear memory | needs a 386 and an FPU; FullChess targets a 286 |
| BootChess (487 B), Atomchess Reloaded (779 B) | Different designs | nothing we found would help |
| Super Micro Chess (455 / 583 B) | Only executables and a C version are published | no assembly source to compare |

## Limitations

- **No repetition or dead-position draws.** FullChess covers the rules of movement and
  checkmate/stalemate, not every draw rule.
- **The 50-move draw is automatic** (FIDE makes it a claim; `-DPLIES=150` gives the automatic
  75-move rule). Only `fullchess` has it.
- **No result shown against the computer:** at mate or stalemate the game just stops.
- **The computer is weak by design:** material only, and it promotes to the piece you chose last. The
  3-ply version counts "no legal reply" as a big gain, so it may steer into stalemate.
- **No line editing** (see [How to play](#how-to-play)). Not yet tried on real hardware.

## Credits

- **Óscar Toledo G., [Toledo Atomchess](https://nanochess.org/chess6.html)** (© 2015–2019). FullChess
  started from Atomchess's design and keeps these ideas from it: the board page at `0x7F00` with
  loops that end at `0x8000`, frame squares that start a new row in the printout, the shape of the
  set-up loop and the order of the pawn directions. The code is our own: a check on 3 December 2026
  (`tools/overlap.py`) against every Atomchess build finds no run of four or more identical
  instructions in any version; the longest identical byte run is the 5-byte BIOS keyboard call.
- **ChessLin** (Olivier Poudade, 2016) already turned typed coordinates into a 0x88 square with `aad`;
  our `aad 0xF0` was found independently.
- Rule set: [FideLite](https://github.com/cuneytinann/FideLite) L1.
- Testing: [python-chess](https://python-chess.readthedocs.io/), [Unicorn](https://www.unicorn-engine.org/);
  in-browser running: [v86](https://copy.sh/v86/).

Comparison sources: [BootChess](https://www.chessprogramming.org/BootChess) ·
[Atomchess](https://nanochess.org/chess6.html) · [toledo-atomchess](https://github.com/nanochess/toledo-atomchess) ·
[Super Micro Chess](https://smmax.sourceforge.net/) · [LeanChess](https://leanchess.github.io/) ·
[AttoChess](https://nicholas-afk.github.io/AttoChess/) ·
[ChessLin and BootChess source](https://github.com/Alex-PaulinePoudade/Chess) ·
[1K ZX Chess](https://en.wikipedia.org/wiki/1K_ZX_Chess) ·
[ChesSkelet](https://hackaday.com/2019/03/28/writing-a-very-tiny-chess-program) ·
[Guinness record](https://www.guinnessworldrecords.com/world-records/598436-smallest-chess-computer-programme) ·
[FIDE Laws of Chess](https://rcc.fide.com/?p=842)

## License

[MIT](LICENSE)
