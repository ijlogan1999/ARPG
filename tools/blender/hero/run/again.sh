#!/bin/bash
# again.sh "<looks to convert, comma separated|->" "<sheets to convert|->" "<sheets only to paint|->": convert, paint, dress, weigh and assemble what a round of corrections touched
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; H=../../../hero/work; date
if [ "$2" != "-" ]; then NOTEX=1 bash run/part.sh - $1 $2; fi
P="$( [ "$2" = "-" ] || echo $2 ) $( [ "$3" = "-" ] || echo $3 )"; n=0; for s in $P; do python tex.py $s > $H/tex/log_$s.txt 2>&1 & n=$((n+1)); [ $((n%4)) = 0 ] && wait; done; wait
for s in $P; do grep -E "^TEX|Error" $H/tex/log_$s.txt; done
if [ "$2" != "-" ]; then python lods.py > $H/t/lods.log 2>&1; tail -n 3 $H/t/lods.log; fi; date
