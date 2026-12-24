#!/bin/bash
# rev2.sh <fig name> <review folder> <prefix> <set[,set]> ...: chosen review sets of a further outfit, next to the main ones. Each argument after the prefix runs at the same time.
cd "$(dirname "$0")"; R=C:/Users/ijlog/Documents/ARPG; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; F=$1; N=$2; P=$3; shift 3; T=$R/hero/work/t/rw_$P; mkdir -p $R/reviews/$N; rm -f $T*.png; X=npz; [ -f $R/hero/work/fig/$F.npz ] || X=blend
for k in "$@"; do "$B" -b --factory-startup -noaudio -P review.py -- $T $R/hero/work/fig/$F.$X $k 2>&1 | grep -E "Error|Trace|error:" | grep -v HIP & done; wait
python - "$T" "$R/reviews/$N" "$P" <<'P'
import sys,glob,os
from PIL import Image
for p in sorted(glob.glob(sys.argv[1]+"_*.png")):
    i=Image.open(p).convert("RGB"); n=os.path.basename(p)[len(os.path.basename(sys.argv[1]))+1:-4]
    if n=="game": i=i.resize((i.width*2,i.height*2),Image.LANCZOS)
    m=2000/max(i.size)
    if m<1: i=i.resize((int(i.width*m),int(i.height*m)),Image.LANCZOS)
    i.save(sys.argv[2]+"/"+sys.argv[3]+"_"+n+".jpg",quality=90); print(sys.argv[3],n,i.size)
P
