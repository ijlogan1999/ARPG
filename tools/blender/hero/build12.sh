#!/bin/bash
# builds the twelve figures in five parallel runs, then renders clay, black, game camera and back views
cd "$(dirname "$0")"; L=../../../hero/work/t; A=C:/Users/ijlog/Documents/ARPG/hero/work/t; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
i=0; for q in "bound column" "slung gown" "frame apron shawl" "veil inverness" "halved tails duster"; do i=$((i+1)); python designs.py $q > $L/d$i.log 2>&1 & done; wait
for q in "bound column slung gown" "halved frame apron inverness" "veil tails duster shawl"; do
  ( "$BL" -b --factory-startup -noaudio -P sil_sheet.py -- sil $A/s 25 4 720 $q; "$BL" -b --factory-startup -noaudio -P sil_sheet.py -- clay $A/k 25 4 560 $q ) 2>&1 | grep -E "error:|Trace" & done; wait
grep -il traceback $L/d?.log; tail -qn 1 $L/d?.log
