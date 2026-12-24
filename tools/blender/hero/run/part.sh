#!/bin/bash
# part.sh <looks to build|-> <looks to convert|-> <sheets...> [NOTEX=1]: rebuild some looks, repack some sheets, then zones, hair, weights and the assembled looks
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; H=/c/Users/ijlog/Documents/ARPG/hero/work; T=/c/Users/ijlog/Documents/ARPG/tools/blender/hero/run; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; W=$1; C=$2; shift 2; S="$*"; date
[ "$W" != "-" ] && { for w in ${W//,/ }; do if [ $w = a ]; then python hero.py a > $H/t/b_a.txt 2>&1 & else python gear.py $w > $H/t/b_$w.txt 2>&1 & fi; done; wait; echo built; }
bash $T/fine.sh $C pack $S; for s in $S; do cp $H/game/sheet_$s.npz $H/game/full/; done
SKINTEX=1 bash $T/fine.sh - slim,seat,tang,bake${NOTEX:+,none}$([ -z "$NOTEX" ] && echo ,tex) $S; bash $T/fine.sh - zones $S
python hair/build.py --no-textures | tail -n 1; python weights.py > $H/t/weights.log 2>&1; grep -i "chain:\|error\|Trace" $H/t/weights.log; tail -n 2 $H/t/weights.log; python fit.py 2>&1 | tail -n 8
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python shapes.py > $H/t/shapes.log 2>&1; grep -i "error\|Trace" $H/t/shapes.log; tail -n 1 $H/t/shapes.log
for l in a under tweed; do "$B" -b --factory-startup -noaudio -P assemble.py -- $l 2>&1 | grep -E "ASSEMBLED|Error|Trace"; done; date
