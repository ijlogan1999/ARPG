#!/bin/bash
# fine.sh <looks to convert|-> <steps, any of: pack slim seat tang bake tex zones> <sheets...>
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; H=/c/Users/ijlog/Documents/ARPG/hero/work; L=$H/game; X=$H/tex; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; W=$1; ST=",$2,"; shift 2; S="$*"
has() { [[ "$ST" == *",$1,"* ]]; }
each() { local i=0; for s in $S; do ("$@" $s) & i=$((i+1)); [ $((i%3)) = 0 ] && wait; done; wait; }
one_pack() { python pack.py $1 > $L/log_pack_$1.txt 2>&1; tail -n 1 $L/log_pack_$1.txt | cut -c1-160; }
one_bake() { python bake.py $1 > $L/log_bake_$1.txt 2>&1; tail -n 1 $L/log_bake_$1.txt | cut -c1-200; }
one_tex() { [ $1 = Skin -o $1 = Arm ] && [ -z "$SKINTEX" ] && return; python tex.py $1 q=1 > $X/log_$1.txt 2>&1; tail -n 1 $X/log_$1.txt | cut -c1-200; }
[ "$W" != "-" ] && { for w in ${W//,/ }; do python game.py $w > $L/log_$w.txt 2>&1 & done; wait; grep -h "^parts_" $L/log_*.txt; }
has pack && each one_pack
has slim && python reduce.py $S | cut -c1-60
has seat && python seat.py $S | cut -c1-140
has tang && "$B" -b --factory-startup -noaudio -P tang.py -- $S 2>&1 | grep -E "TANG|Error|Trace" | cut -c1-200
has bake && each one_bake
has tex && each one_tex
has zones && python zones.py | tail -n 10
date
