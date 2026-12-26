#!/bin/bash
# bash make.sh <id> [...]: dress, light model, sheet, for every person named; logs in hero/work/t/person_<id>.log
cd "$(dirname "$0")"; W=../../../hero/work
for i in "$@"; do L=$W/t/person_$i.log; python person.py $i > $L 2>&1 && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P game.py -- $i 2048 < /dev/null >> $L 2>&1; grep -E "^GAME|Error:|line [0-9]+, in" $L | grep -v HIP | tail -n 4; done
