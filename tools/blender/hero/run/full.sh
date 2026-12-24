#!/bin/bash
# full.sh [head]: everything from the shapes to the assembled looks, after a change of the shapes
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; H=/c/Users/ijlog/Documents/ARPG/hero/work; T=/c/Users/ijlog/Documents/ARPG/tools/blender/hero/run; L=$H/t; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
[ "$1" = head ] && python head.py | tail -n 1
if [ "$1" != nobuild ]; then (python hero.py a > $L/b_a.txt 2>&1 & python gear.py under > $L/b_u.txt 2>&1; wait); python gear.py tweed > $L/b_t.txt 2>&1; grep -n "Error" $L/b_?.txt; date; fi
bash $T/fine.sh a,under,tweed pack Skin Arm Coat Kit Book Plain Tweed
mkdir -p $H/game/full; cp $H/game/sheet_*.npz $H/game/full/
SKINTEX=1 bash $T/fine.sh - slim,seat,tang,bake,tex,zones Skin Arm Coat Kit Book Plain Tweed
python hair/build.py 2>&1 | tail -n 3
python weights.py 2>&1 | tail -n 4; python fit.py 2>&1 | tail -n 8; OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python shapes.py 2>&1 | grep -v "chain:" | tail -n 3
for l in a under tweed; do "$B" -b --factory-startup -noaudio -P assemble.py -- $l 2>&1 | grep -E "Error|Trace|triangles|tris" ; done; date
