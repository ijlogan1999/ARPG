#!/bin/bash
# round7.sh <review folder> [only=name]: frames through every clip for the reviews of step 7, colour, from her front left and from the side
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; R=$1; mkdir -p ../../../reviews/$R; T=C:/Users/ijlog/Documents/ARPG/hero/work/t; O=${2#only=}; date
shot() { n=$1; shift; [ -n "$O" ] && [ "$O" != "$n" ] && return; "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P pose_shot.py -- $T/r7_$n.png look=a mode=color spp=12 res=330 floor=1.1 "$@" 2>&1 | grep -E "Error|Trace"
  python -c "import sys; from PIL import Image; i=Image.open(sys.argv[1]).convert('RGB'); k=min(1,2000/i.width); i.resize((int(i.width*k),int(i.height*k)),3).save(sys.argv[2],quality=90); print(sys.argv[2][-24:],i.size)" $T/r7_$n.png C:/Users/ijlog/Documents/ARPG/reviews/$R/$n.jpg; }
V="views=0,0,.98,2.5,-40,12;0,0,.98,2.5,90,4"
shot idle cols=6 "clip=idle t=0,1.2,2.4,3.6,4.8,6.0" "$V" & shot restless cols=6 "clip=idle_restless t=0,.8,1.6,2.3,3.0,3.6,4.2,4.8,5.4,5.8,6.1,6.4" "$V" & shot walk cols=6 "clip=walk t=0,.17,.34,.52,.69,.86" "$V" & wait
shot run cols=6 "clip=run t=0,.11,.22,.33,.44,.55" "$V" & shot roll cols=6 "clip=roll t=0,.09,.18,.27,.36,.45,.54,.63,.72,.81,.92,1.03" "$V" & shot cast cols=6 "clip=cast t=0,.15,.3,.45,.6,.75,.88,.95,1.05,1.18,1.32,1.46" "$V" & wait
shot strike cols=6 "clip=strike t=0,.11,.22,.33,.42,.5,.55,.62,.72,.85,1.03,1.22" "$V"
date
