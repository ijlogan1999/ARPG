#!/bin/bash
# round.sh <review folder> [low]: all pictures of the three looks, one look after the other. "low" takes what goes into the game instead of the figures
cd /c/Users/ijlog/Documents/ARPG/tools/blender/hero; F=C:/Users/ijlog/Documents/ARPG/hero/work/fig; P=hero; X=npz; [ "$2" = low ] && { P=low; X=blend; }
bash review.sh $F/${P}_a.$X $1; bash rev2.sh ${P}_tweed $1 set2 angles sil,game close; bash rev2.sh ${P}_under $1 plain angles,sil; date
