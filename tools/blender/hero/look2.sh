#!/bin/bash
# look2.sh <figure> <out>: two rows (body views, close-ups) rendered at the same time
A=C:/Users/ijlog/Documents/ARPG/hero/work; cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$B" -b --factory-startup -noaudio -P fig_render.py -- $A/t/$2.png color 1000 $A/fig/$1.npz 0,40,140,180,-60 4 2>&1 | grep -E "error:|Trace|Error" | grep -v HIP &
"$B" -b --factory-startup -noaudio -P fig_close.py -- $A/t/$2_c.png $A/fig/$1.npz 2>&1 | grep -E "error:|Trace|Error" | grep -v HIP &
wait
python -c "
from PIL import Image
a=Image.open('$A/t/$2.png').convert('RGB'); b=Image.open('$A/t/$2_c.png').convert('RGB'); w=1900; a=a.resize((w,int(a.height*w/a.width)),Image.LANCZOS); b=b.resize((w,int(b.height*w/b.width)),Image.LANCZOS); S=Image.new('RGB',(w,a.height+b.height)); S.paste(a,(0,0)); S.paste(b,(0,a.height)); S.save('$A/t/look_$2.png'); print(S.size)"
