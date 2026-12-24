#!/bin/bash
# round7.sh <review folder> [only=name]: frames through every clip for the reviews of step 7, colour: from her front right and from the side, small from the game's camera, and the two fast moments frame by frame
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; R=$1; mkdir -p ../../../reviews/$R; T=C:/Users/ijlog/Documents/ARPG/hero/work/t; O=${2#only=}; date
bl() { "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P pose_shot.py -- "$@" 2>&1 | grep -E "Error:|Trace"; }
jpg() { python -c "import sys; from PIL import Image; i=Image.open(sys.argv[1]).convert('RGB'); k=min(1,2000/i.width); i.resize((int(i.width*k),int(i.height*k)),3).save(sys.argv[2],quality=90); print(sys.argv[2][-24:],i.size)" $T/r7_$1.png C:/Users/ijlog/Documents/ARPG/reviews/$R/$1.jpg; }
shot() { n=$1; shift; [ -n "$O" ] && [ "$O" != "$n" ] && return; bl $T/r7_$n.png look=a mode=color spp=12 floor=1.1 cols=6 res=330 "$@"; jpg $n; }
V="views=0,0,.98,2.5,-40,12;0,0,.98,2.5,90,4"; W="views=0,0,.98,2.5,-40,12"; G="views=0,0,.95,2.36,45,50;0,0,.95,2.36,225,50"
seq() { python -c "import sys; a, b = float(sys.argv[1]), float(sys.argv[2]); print(','.join('%.4f' % (i / 30) for i in range(round(a * 30), round(b * 30) + 1)))" $1 $2; }
shot idle "clip=idle t=0,1.2,2.4,3.6,4.8,6.0" "$V" & shot restless "clip=idle_restless t=0,.65,1.2,1.7,2.0,2.4,3.0,3.6,4.2,4.9,5.5,6.0" "$V" & shot walk "clip=walk t=0,.17,.34,.52,.69,.86" "$V" & wait
shot run "clip=run t=0,.11,.22,.33,.44,.55" "$V" & shot roll "clip=roll t=0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.0,1.16" "$V" & shot cast "clip=cast t=0,.15,.3,.45,.6,.75,.87,.95,1.07,1.2,1.4,1.6" "$V" & wait
shot strike "clip=strike t=0,.11,.22,.33,.42,.48,.55,.65,.8,1.0,1.25,1.5" "$V" & shot cast_fine "clip=cast t=$(seq .75 1.10)" "$W" & shot strike_fine "clip=strike t=$(seq .97 1.54)" "$W" & wait
g="cols=10 res=190"  # one pixel is 12.4 mm, as in the game with the camera 16 m away
shot game_walk_run $g "clip=walk t=0,.2,.4,.6,.8" "clip=run t=0,.13,.27,.4,.53" "$G" & shot game_roll $g "clip=roll t=0,.12,.24,.36,.48,.6,.72,.84,.96,1.16" "$G" & shot game_cast $g "clip=cast t=0,.2,.4,.6,.75,.88,.95,1.07,1.25,1.5" "$G" & wait
shot game_strike $g "clip=strike t=0,.15,.3,.42,.48,.55,.7,.9,1.2,1.5" "$G" & shot game_restless $g "clip=idle_restless t=0,.9,1.7,2.3,3.0,3.6,4.2,4.9,5.5,6.1" "$G" & shot game_idle $g "clip=idle t=0,.72,1.44,2.16,2.88,3.6,4.32,5.04,5.76,6.48" "$G" & wait
if [ -z "$O" ] || [ "$O" = idle_lines ]; then bl $T/r7_lines.png look=a mode=color spp=6 res=420 film=1 "clip=idle t=0,1,2,3,4,5,6" "views=0,0,.95,2.2,45,50" ; bl $T/r7_linef.png look=a mode=color spp=6 res=420 film=1 "clip=idle t=0,1,2,3,4,5,6" "views=0,0,.98,2.2,0,5"; python run/outlines.py $T/r7_lines $T/r7_linef C:/Users/ijlog/Documents/ARPG/reviews/$R/idle_lines.jpg; fi
date
