#!/bin/bash
# bodies.sh: render passes for the class body sheet (concepts/10_class_bodies.png), needs p_* and pc_* from plain.py
cd "$(dirname "$0")"; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; A=C:/Users/ijlog/Documents/ARPG/hero/work
one() { "$BL" -b --factory-startup -noaudio -P ink_passes.py -- $A/fig/$1.npz $A/t/$2 $3 $4 $5 $6 $7 $8 $9 ${10} ${11} 2>&1 | grep -E "Error|Trace" | grep -v HIP; }
cls() {
  one p_$1_stand  inkb_$1_s 1400 -20 3 14.6 8 0 0 .96 .86
  one p_$1_stand  inkb_$1_sg 700 45 50 14.6 8 0 0 .90 .86
  one p_$1_walk1  inkb_$1_w1 900 -90 3 14.6 8 0 0 .96 1.0
  one p_$1_walk2  inkb_$1_w2 900 -90 3 14.6 8 0 0 .96 1.0
  one p_$1_walk1  inkb_$1_wg 700 45 50 14.6 8 0 0 .90 .86
  one pc_$1_stand inkb_$1_c 1000 -20 3 14.6 8 0 0 .96 .86
  one pc_$1_stand inkb_$1_cg 700 45 50 14.6 8 0 0 .90 .86
}
for k in ${*:-scholar gun zealot}; do cls $k & done; wait; ls $A/t/inkb_*_c.png | wc -l
