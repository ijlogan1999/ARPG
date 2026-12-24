#!/bin/bash
# Paints sheets again and puts everything together again, without converting or baking.  bash run/repaint.sh "Coat Kit Book Plain Tweed Skin Arm" [a under tweed]
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; LOG=../../../hero/work; S=($1); LOOKS=${2:-a under tweed}
( python zones.py > $LOG/t/zones.log 2>&1 && python hair/build.py ${HAIR:---no-textures} > $LOG/t/hair.log 2>&1 && python weights.py > $LOG/t/weights.log 2>&1 && python fit.py > $LOG/t/fit.log 2>&1 && OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python shapes.py > $LOG/t/shapes.log 2>&1 || echo "the chain stopped" ) & C=$!
for ((i = 0; i < ${#S[@]}; i += 4)); do P=(); for s in "${S[@]:i:4}"; do python tex.py $s > $LOG/tex/log_$s.txt 2>&1 & P+=($!); done; wait "${P[@]}"; done
wait $C; grep -l "Error\|Traceback" $LOG/t/{zones,hair,weights,fit}.log $(for s in "${S[@]}"; do echo $LOG/tex/log_$s.txt; done)
P=(); for l in $LOOKS; do "$B" -b --factory-startup -noaudio -P assemble.py -- $l > $LOG/t/asm_$l.log 2>&1 & P+=($!); done; wait "${P[@]}"; python lods.py > $LOG/t/lods.log 2>&1; grep -l "Error\|Traceback" $LOG/t/asm_*.log $LOG/t/lods.log
grep -h "triangles without\|limit\|TOTAL" $LOG/t/zones.log | head -5; echo "done $(date +%H:%M:%S)"
