#!/bin/bash
# mix.sh <out> <mode> <res> <width> <z>: four mixes of clothes nobody modelled together, each from the front, the left, the back and the right
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; W=C:/Users/ijlog/Documents/ARPG/hero/work; H=Body_Head,Body_ArmR; M=${2:-color}; R=${3:-520}; X=${4:-2.02}; Z=${5:-.94}
Q=($H,Body_HandL,Plain_Shirt,Plain_Waist,Plain_Hips_B,Bound_Boots,Bound_Belt_P,Bound_Folio_P $H,Tweed_Jacket,Tweed_Under,Plain_Hips_B,Bound_Glove,Bound_Boots,Bound_Belt_T,Bound_Folio_T $H,Body_HandL,Bound_Coat,Bound_Covers,Bound_Under,Plain_Trousers,Tweed_Oxfords,Tweed_Satchel_C,Bound_Folio,Bound_Hipstrap $H,Body_HandL,Plain_Shirt,Plain_Waist,Plain_Hips,Plain_Trousers,Plain_Shoes,Tweed_Satchel_P,Bound_Folio_P,Bound_Hipstrap_P)
for i in 0 1 2 3; do ("$B" -b --factory-startup -noaudio -P assemble.py -- a out=$W/fig/low_mix$i.blend zones=${Q[$i]} 2>&1 | grep -aE "Error|Trace|ASSEM" | grep -v HIP; bash shot.sh low_mix$i mix$1_$i $M $R "0,0,$Z,$X,30,6" "0,0,$Z,$X,100,6" "0,0,$Z,$X,190,6" "0,0,$Z,$X,-60,6" > /dev/null 2>&1) & done; wait
python - $1 <<'P'
import sys
from PIL import Image
I=[Image.open("../../../hero/work/t/look_mix%s_%d.png"%(sys.argv[1],i)).convert("RGB") for i in range(4)]; w,h=I[0].size; S=Image.new("RGB",(w,4*h))
for i,q in enumerate(I): S.paste(q,(0,i*h))
S.save("../../../hero/work/t/mix_%s.png"%sys.argv[1]); print(S.size)
P
