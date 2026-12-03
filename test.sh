#!/bin/bash
# Full regression of every shipped version, boot sector and DOS .COM, with fixed seeds.
# Usage: bash build.sh && bash test.sh     (requires python3, pip install unicorn chess)
#   KIND=bin or KIND=com runs only one of the two. The 3-ply tests are slow.
# Referees: tools/targeted.py (targeted cases), tools/fuzz.py (random two-player games),
#           tools/botfuzz.py (human vs computer), tools/promokeys.py (promotion with every key),
#           tools/botpromo.py (the computer promotes to the human's last choice).
#           targeted/fuzz/botfuzz compare against python-chess.
# For everyday work use tools/check.py (about 2 minutes); "check.py full" adds perft to depth 4
# and the keyboard test (tools/perft.py, tools/inputfuzz.py).
R=$(cd "$(dirname "$0")" && pwd); M=$R/bin
cd "$R/tools"
C="BOARDSRC=screen PROMOMAP=letters"   # terfi: n/N at, r/R kale, b/B fil, gerisi vezir
r() { local name=$1; shift; local out; out=$(env $C "$@" 2>&1 | tail -n 1); printf '%-30s %s\n' "$name" "$out"; }
for k in ${KIND:-bin com}; do
  B=""; H=""; [ $k = bin ] && B="--boot" && H="BOOTREGS=hostile"
  # file for this kind: boot sector in the top folder, DOS program in bin/
  f() { if [ $k = bin ]; then echo "$R/$1.bin"; else echo "$M/$2.com"; fi; }
  echo "## $k"
  # Two players: file | options for the referees (50-move rule; board flip; no result indicator).
  for v in "$(f fullchess fchess)|FIFTY=100 FLIP=1" "$(f fullchess-light fclite)|LIGHT=1"; do
    p=${v%%|*}; e=${v#*|}; n=$(basename "$p")
    r "$n targeted"          $e $H python3 targeted.py "$p" $B
    r "$n random"            $e $H python3 fuzz.py "$p" 40 213 --bias $B
    case "$e" in *FIFTY*) r "$n random(quiet)" $e QUIET=0.98 $H python3 fuzz.py "$p" 40 207 $B;; esac
    r "$n promotion keys"    $H python3 promokeys.py "$p" $B
  done
  # Vs computer.
  for p in "$(f fullchess-cpu fcvscpu)"; do
    n=$(basename "$p")
    r "$n"                   SPIN=1 LIGHT=1 $H python3 botfuzz.py "$p" 30 217 $B
    r "$n (mate-seeking)"    MATEPREF=1 SPIN=1 LIGHT=1 $H python3 botfuzz.py "$p" 20 219 $B
    r "$n bot promotion"     $H python3 botpromo.py "$p" $B
  done
  p=$(f fullchess-cpu3 fcvscpu3); n=$(basename "$p")
  r "$n"                     MAXINSN=6000000000 SPIN=1 LIGHT=1 $H python3 botfuzz.py "$p" 6 223 $B
  r "$n bot promotion"       MAXINSN=6000000000 $H python3 botpromo.py "$p" $B
done
