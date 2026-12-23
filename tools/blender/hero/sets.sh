#!/bin/bash
# sets.sh <fig name> <set[,set]>: single review sets into hero/work/t/q_<set>.png, for a quick look
cd "$(dirname "$0")"; R=C:/Users/ijlog/Documents/ARPG; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
S=$1; [ -f "$S" ] || S=$R/hero/work/fig/$1.npz
for k in ${2//,/ }; do "$B" -b --factory-startup -noaudio -P review.py -- $R/hero/work/t/q $S $k 2>&1 | grep -E "Error|Trace|error:" | grep -v HIP & done; wait
python - $R/hero/work/t ${2//,/ } <<'P'
import sys
from PIL import Image
for k in sys.argv[2:]:
    import glob
    for p in glob.glob(sys.argv[1]+"/q_%s*.png"%k):
        i=Image.open(p).convert("RGB"); m=1900/max(i.size); i=i.resize((int(i.width*m),int(i.height*m)),Image.LANCZOS) if m<1 else i; i.save(p); print(p,i.size)
P
