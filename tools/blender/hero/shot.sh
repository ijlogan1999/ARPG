#!/bin/bash
# shot.sh <fig> <out> <mode> <res> views...
A=C:/Users/ijlog/Documents/ARPG/hero/work; cd "$(dirname "$0")"; f=$1; o=$2; m=$3; r=$4; shift 4; s=$A/fig/$f.npz; [ -f "$s" ] || s=$A/fig/$f.blend
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P shot.py -- $A/t/look_$o.png $s $m $r "$@" 2>&1 | grep -E "Error|Trace|error:" | grep -v HIP
python -c "
from PIL import Image
p='$A/t/look_$o.png'; i=Image.open(p).convert('RGB'); m=1900/i.width
if m<1: i=i.resize((1900,int(i.height*m)),Image.LANCZOS)
i.save(p); print(i.size)"
