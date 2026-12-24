#!/bin/bash
# round4.sh <review folder> [clay|color|lods]: pictures of the game mesh for the reviews of step 4 (clay: relief only, with the lighter versions) and step 5 (color); lods: only the lighter versions
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; M=${2:-clay}; [ $M != color ] && export RV_CLAY=1; date; W=C:/Users/ijlog/Documents/ARPG/hero/work; mkdir -p ../../../reviews/$1
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
lods() {
  rm -f $W/t/look_L[0-3].png $W/fig/low_a_l[1-3].blend  # its own leftovers, or a failed step would show old pictures
  for l in 1 2 3; do "$B" -b --factory-startup -noaudio -P assemble.py -- a out=$W/fig/low_a_l$l.blend lod=$l 2>&1 | grep -E "Error|Trace" & done; wait
  for l in 0 1 2 3; do n=low_a_l$l; [ $l = 0 ] && n=low_a; bash shot.sh $n L$l clay 520 "0,.02,.95,2.05,-35,8" "0,.02,.95,2.05,150,8" "0,0,1.55,.62,-35,8" "0,0,1.0,4.6,-45,50" > /dev/null & done; wait
  python - $1 <<'P'
import sys
from PIL import Image
I=[Image.open("C:/Users/ijlog/Documents/ARPG/hero/work/t/look_L%d.png"%k).convert("RGB") for k in range(4)]
o=Image.new("RGB",(I[0].width,sum(i.height for i in I))); y=0
for i in I: o.paste(i,(0,y)); y+=i.height
o.save("C:/Users/ijlog/Documents/ARPG/reviews/%s/lods.jpg"%sys.argv[1],quality=90); print("lods",o.size)
P
}
[ $M = lods ] && { lods $1; date; exit; }
bash rev2.sh low_a $1 a angles close $([ $M = clay ] && echo "net,grid" || echo light) $([ $M = clay ] && echo sil || echo sil,macro),game & wait
X=; [ $M = color ] && X=macro; bash rev2.sh low_tweed $1 set2 angles close game $X & bash rev2.sh low_under $1 plain angles wear $X & wait
[ $M = clay ] && lods $1
date
