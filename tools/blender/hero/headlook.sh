#!/bin/bash
# headlook.sh: sculpt, then two light setups at the same time, one contact sheet
cd "$(dirname "$0")"; A=C:/Users/ijlog/Documents/ARPG/hero/work/t; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; Y=${1:-"0,0;40,0;90,0;-40,8"}
python head.py || exit 1
for k in side neutral; do "$B" -b --factory-startup -noaudio -P t_head.py -- $A/head1.npz $A/head1_$k.png 640 "$Y" 0 -.045 1.725 13 $k 2>&1 | grep -E "Error|Trace" | grep -v HIP & done; wait
python -c "
from PIL import Image
a,b=[Image.open('$A/head1_%s.png'%k).convert('RGB') for k in ('side','neutral')]; S=Image.new('RGB',(a.width,a.height*2)); S.paste(a,(0,0)); S.paste(b,(0,a.height)); S.resize((int(S.width*.66),int(S.height*.66)),Image.LANCZOS).save('$A/look.png')"
