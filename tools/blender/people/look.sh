#!/bin/bash
# bash look.sh <id> <name> [colour|clay]: four views of a dressed person -> hero/work/t/<name>.jpg
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; A=C:/Users/ijlog/Documents/ARPG/hero/work
for y in 0 40 140 -90; do "$B" -b --factory-startup -noaudio -P ../hero/fig_render.py -- $A/t/$2_$y.png ${3:-color} 1000 $A/people/$1.npz $y 4 2>&1 | grep -E "Error|Trace" | grep -v HIP & done; wait
python -I - "$A/t/$2" <<'PY'
import sys; from PIL import Image
I=[Image.open("%s_%s.png"%(sys.argv[1],y)).convert("RGB") for y in ("0","40","140","-90")]; s=Image.new("RGB",(sum(i.width for i in I),I[0].height)); x=0
for i in I: s.paste(i,(x,0)); x+=i.width
s.thumbnail((2000,2000)); s.save(sys.argv[1]+".jpg",quality=90)
PY
