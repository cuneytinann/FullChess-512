#!/bin/bash
# Builds the four versions: boot sector (.bin + 1.44 MB floppy image .img) and DOS .COM.
# Usage: bash build.sh        (requires nasm)
# The boot sectors go to the top folder; their floppy images and DOS versions to bin/.
# DOS names are kept to 8.3 so they run in plain DOS / DOSBox.
set -e
cd "$(dirname "$0")"
mkdir -p bin
lst=$(mktemp); trap 'rm -f "$lst"' EXIT
b() { # bin-path img/dos-dir dos-name source flags...  (bin-path without extension)
  local bin=$1 dir=$2 dos=$3 src=$4; shift 4
  local img=$dir/$(basename $bin)
  nasm -f bin "$@" src/$src -o $dir/$dos.com
  if nasm -f bin -Dboot "$@" src/$src -o $bin.bin 2>/dev/null; then
    cp $bin.bin $img.img; truncate -s 1440k $img.img
    # boot code bytes = address where the padding starts (no padding line when code is exactly 510)
    nasm -f bin -Dboot "$@" src/$src -o /dev/null -l "$lst"; n=$(awk '/times 510/{print $2}' "$lst")
    [[ "$n" =~ ^[0-9A-F]{8}$ ]] && n=$((16#$n)) || n=510
  else n="does-not-fit"; rm -f $bin.bin $img.img; fi
  printf '%-34s boot %-13s %-34s %s\n' "$bin.bin" "$n" "$dir/$dos.com" "$(stat -c%s $dir/$dos.com)"
}
echo "== two players: smallest (rules only) and largest (50-move rule, board flip, result) =="
b fullchess-light                bin                    fclite    fullchess.asm      -DLIGHT
b fullchess                      bin                    fchess    fullchess.asm      -DFIFTY -DFLIP
echo "== vs computer: smallest (1 ply, values 1-5) and largest (3 plies, values 1/3/3/5/9) =="
b fullchess-cpu                  bin                    fcvscpu   fullchess-cpu.asm  -DPLY=1 -DSPIN
b fullchess-cpu3                 bin                    fcvscpu3  fullchess-cpu.asm  -DPLY=3 -DSTDVAL -DSPIN
