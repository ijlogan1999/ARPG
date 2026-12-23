#!/bin/bash
# look.sh <figure> <out> <mode> <res> <yaws> <pitch> [scale]: render and shrink for a quick look
A=C:/Users/ijlog/Documents/ARPG/hero/work; cd "$(dirname "$0")"
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P fig_render.py -- $A/t/$2.png $3 $4 $A/fig/$1.npz $5 $6 2>&1 | grep -E "error:|Trace|Error" | grep -v HIP
python -c "
from PIL import Image
im=Image.open('$A/t/$2.png'); k=${7:-.55}; im.resize((int(im.width*k),int(im.height*k)),Image.LANCZOS).save('$A/t/look_$2.png'); print(im.size)"
