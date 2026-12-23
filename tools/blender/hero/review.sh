#!/bin/bash
# review.sh <source .npz|.blend> <name>: every review picture as jpg in /reviews/<name>/
cd "$(dirname "$0")"; R=C:/Users/ijlog/Documents/ARPG; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; T=$R/hero/work/t/rv_$2; mkdir -p $R/reviews/$2
run() { "$B" -b --factory-startup -noaudio -P review.py -- $T $1 $2 2>&1 | grep -E "Error|Trace|error:" | grep -v HIP; }
run $1 angles,clay & run $1 sil,wire,game & run $1 close,light & wait
python - "$T" "$R/reviews/$2" <<'P'
import sys,glob,os
from PIL import Image
for p in sorted(glob.glob(sys.argv[1]+"_*.png")):
    i=Image.open(p).convert("RGB"); n=os.path.basename(p)[len(os.path.basename(sys.argv[1]))+1:-4]
    if n=="game": i=i.resize((i.width*2,i.height*2),Image.LANCZOS)
    m=2000/max(i.size)
    if m<1: i=i.resize((int(i.width*m),int(i.height*m)),Image.LANCZOS)
    i.save(sys.argv[2]+"/"+n+".jpg",quality=90); print(n,i.size)
P
