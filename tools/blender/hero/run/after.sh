#!/bin/bash
# after.sh <sheets to bake and paint again|-> [review folder]: everything after slimming (seat, tangents, bake, paint, zones, hair, weights, fit, looks, lighter versions), then the clay pictures of step 4
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; H=/c/Users/ijlog/Documents/ARPG/hero/work; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; ALL="Coat Kit Book Plain Tweed Skin Arm"; S="$1"; R=$2; date
bash run/fine.sh - seat,tang $ALL
[ "$S" != "-" ] && SKINTEX=1 bash run/fine.sh - bake,tex $S
bash run/fine.sh - zones $ALL | tail -n 2
python hair/build.py --no-textures | tail -n 1; python weights.py > $H/t/weights.log 2>&1; grep -i "error\|Trace" $H/t/weights.log; python fit.py 2>&1 | tail -n 3; OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python shapes.py > $H/t/shapes.log 2>&1; grep -i "error\|Trace" $H/t/shapes.log; tail -n 1 $H/t/shapes.log
for l in a under tweed; do "$B" -b --factory-startup -noaudio -P assemble.py -- $l 2>&1 | grep -E "ASSEMBLED|Error:|Trace" & done; wait; python lods.py > $H/t/lods.log 2>&1; tail -n 3 $H/t/lods.log; date
[ -n "$R" ] && bash run/round4.sh $R clay | tail -n 3
