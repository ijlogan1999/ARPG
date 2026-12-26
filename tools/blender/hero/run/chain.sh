#!/bin/bash
# chain.sh "<sheets to paint first>|-": everything after a change of zones, weights, hair or painted sheets: paint, zones, hair with its cards, weights, fitted pieces, three assembled looks, lighter versions. Logs in hero/work/t.
cd "$(dirname "$0")/.."; W=../../../hero/work; T=$W/t; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
[ "$1" = "-" ] || { for s in $1; do (python tex.py $s > $W/tex/log_$s.txt 2>&1) & done; wait; }
python zones.py > $T/zones.log 2>&1 && python hair/build.py $HAIR > $T/hair.log 2>&1 && python weights.py > $T/weights.log 2>&1 && python fit.py > $T/fit.log 2>&1 && OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python shapes.py > $T/shapes.log 2>&1 && python hipfit.py > $T/hipfit.log 2>&1
for l in a under tweed; do ("$B" -b --factory-startup -noaudio -P assemble.py -- $l > $T/asm_$l.log 2>&1) & done; wait
python lods.py > $T/lods.log 2>&1; grep -l "Error\|Traceback" $T/{zones,hair,weights,fit,shapes,hipfit,asm_a,asm_under,asm_tweed,lods}.log $W/tex/log_*.txt | while read f; do echo "ERROR in $f"; grep -A 12 "Traceback" $f | tail -n 3 | cut -c1-240; done; echo "chain done $(date +%H:%M:%S)"
