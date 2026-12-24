#!/bin/bash
# round6.sh <review folder> [only=name]: the pose tests for the reviews of step 6, all in clay with the baked relief
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; D=/c/Users/ijlog/Documents/ARPG/reviews/$1; mkdir -p $D; T=C:/Users/ijlog/Documents/ARPG/hero/work/t; O=${2#only=}; date
shot() { n=$1; shift; [ -n "$O" ] && [ "$O" != "$n" ] && return; "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P pose_shot.py -- $T/r6_$n.png mode=clay spp=16 "$@" 2>&1 | grep -E "Error|Trace"
  python -c "import sys; from PIL import Image; i=Image.open(sys.argv[1]).convert('RGB'); k=min(1,2000/i.width); i.resize((int(i.width*k),int(i.height*k)),3).save(sys.argv[2],quality=90); print(sys.argv[2][-24:],i.size)" $T/r6_$n.png C:/Users/ijlog/Documents/ARPG/reviews/$R/$n.jpg; }
R=$1
shot a_poses look=a res=400 cols=5 "test=overhead,crouch,twist,stride,front" "views=0,0,1.05,2.5,-35,8;0,0,1.05,2.5,145,8" &
shot a_poses2 look=a res=400 cols=5 "test=sides,down,elbows,knee,roll" "views=0,0,1.05,2.5,-35,8;0,0,1.05,2.5,145,8" &
shot a_hands look=a res=400 cols=5 "test=rest,fists,wrists" "views=-.47,-.07,.95,.30,-75,-5;-.47,-.07,.95,.30,15,-15;.45,-.06,.97,.30,75,-5" & wait
shot a_face look=a res=400 cols=5 "test=rest,jaw,nod,up,side" "views=0,-.06,1.68,.46,-30,0;0,-.06,1.66,.46,70,0" &
shot set2_poses look=tweed res=400 cols=5 "test=overhead,crouch,twist,stride,elbows" "views=0,0,1.05,2.5,-35,8;0,0,1.05,2.5,145,8" &
shot plain_poses look=under res=400 cols=5 "test=overhead,crouch,twist,stride,elbows" "views=0,0,1.05,2.5,-35,8;0,0,1.05,2.5,145,8" & wait
date
