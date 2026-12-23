#!/bin/bash
# every render the concept sheets need, from the figures in hero/work/fig
cd "$(dirname "$0")"; A=C:/Users/ijlog/Documents/ARPG/hero/work; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
run() { "$B" -b --factory-startup -noaudio -P ink_passes.py -- "$@" 2>&1 | grep -E "Error|Trace" | grep -v HIP; }
sil() { "$B" -b --factory-startup -noaudio -P fig_render.py -- "$@" 2>&1 | grep -E "Error|Trace" | grep -v HIP; }
( run $A/fig/hero_lucid.npz $A/t/ink_bound 1400 25,205,0,90,180,270 4 14.6 ) &
( run $A/fig/hero_lucid.npz $A/t/ink_luc 1400 -28,152 4 14.6 8 0 0 .96 1.0; run $A/fig/hero_lucid.npz $A/t/inkg_lucid 800 -45 50 17 8 0 0 1.0 1.15; for p in "25 4 a" "225 50 b" "205 4 c"; do set -- $p; sil $A/t/sil_hero_lucid_$3.png sil 700 $A/fig/hero_lucid.npz $1 $2; done ) &
( run $A/fig/hero_lucid.npz $A/t/inkc_face 900 14 2 14.6 1.75 .0 -.06 1.70 .9; run $A/fig/hero_lucid.npz $A/t/inkc_arm 900 -28 4 14.6 2.6 -.36 -.02 1.17 .9; run $A/fig/hero_lucid.npz $A/t/inkc_book 900 42 4 14.6 3.0 .24 .0 .95 .9; run $A/fig/hero_lucid.npz $A/t/inkc_back 900 172 6 14.6 3.6 .0 .05 1.52 .9 ) &
wait
( "$B" -b --factory-startup -noaudio -P sil_sheet.py -- sil $A/t/s 25 4 720 hero_lucid 2>&1 | grep -E "error:|Trace"; for q in s sg sb; do cp $A/t/${q}_hero_lucid.png $A/t/${q}_bound.png; done ) &
( run $A/fig/c_gun.npz $A/t/ink_gun 1400 -28,200 4 14.6 8 0 0 .96 .86; run $A/fig/c_gun.npz $A/t/inkc_gun 900 -30 6 14.6 3.4 -.06 -.05 1.10 .95; for p in "0 4 a" "45 50 b" "180 4 c" "90 4 d"; do set -- $p; sil $A/t/sil_c_gun_$3.png sil 900 $A/fig/c_gun.npz $1 $2; done ) &
( run $A/fig/c_zealot.npz $A/t/ink_zea 1400 28,205 4 14.6 8 0 0 .96 .86; run $A/fig/c_zealot.npz $A/t/inkc_zea 900 62 8 14.6 2.7 .02 -.08 1.49 .95; for p in "0 4 a" "45 50 b" "180 4 c" "90 4 d"; do set -- $p; sil $A/t/sil_c_zealot_$3.png sil 900 $A/fig/c_zealot.npz $1 $2; done ) &
wait
