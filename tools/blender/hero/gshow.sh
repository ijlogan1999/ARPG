#!/bin/bash
# gshow.sh <out> <parts_a.npz[+...]> <L|H> <clay|uv|wire> <res> views...
A=C:/Users/ijlog/Documents/ARPG/hero/work; cd "$(dirname "$0")"; o=$1; shift
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P gshow.py -- $A/t/g_$o.png "$@" 2>&1 | grep -E "Error|Trace|error:|line" | grep -v HIP
python -c "
from PIL import Image
p='$A/t/g_$o.png'; i=Image.open(p).convert('RGB'); m=1900/i.width
if m<1: i=i.resize((1900,int(i.height*m)),Image.LANCZOS)
i.save(p); print(i.size)"
