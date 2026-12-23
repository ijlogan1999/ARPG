#!/bin/bash
# trio.sh <suffix> <clay|sil> "x,y,z,width,yaw,pitch" ...: the three class bodies side by side, one row each, into hero/work/t/look_trio.png
cd "$(dirname "$0")"; S=$1; M=$2; shift 2
for k in scholar gun zealot; do bash shot.sh ${PRE:-p}_${k}_$S trio_$k $M 900 "$@" > /dev/null & done; wait
python - <<'P'
from PIL import Image
L=[Image.open(f"../../../hero/work/t/look_trio_{k}.png").convert("RGB") for k in ("scholar","gun","zealot")]
w=max(i.width for i in L); h=sum(i.height for i in L); o=Image.new("RGB",(w,h)); y=0
for i in L: o.paste(i,(0,y)); y+=i.height
o.save("../../../hero/work/t/look_trio.png"); print(o.size)
P
