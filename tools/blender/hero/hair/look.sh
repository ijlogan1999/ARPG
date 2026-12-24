#!/bin/bash
# look.sh TAG VIEWS [look.py options]: pictures and one sheet of them in hero/work/hair/look
cd "$(dirname "$0")"; t=$1; v=$2; shift 2
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -noaudio -P look.py -- "$v" --tag "$t" "$@" 2>&1 | grep -E "Error|Trace|error|File|LOOK|line " | grep -v HIP
