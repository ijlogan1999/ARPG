#!/bin/bash
# deliver.sh ZONES chains.json [more bones.json ...]   everything the other steps wrote goes into the stage, then the scene is built anew
#   ZONES       folder with <Zone>_LOD0.npz, with weights (W, bones); hair and eyes are added to it from hero/work/hair
#   chains.json bones of the hanging things; hero/work/hair/hair_bones.json is added by itself
# Reads hero/work/{tex,hair,anim,rig}. Stops at the first step that fails. No editor may be open. About 90 s.
set -e -o pipefail
S=$(cd "$(dirname "$0")" && pwd -W); P=$(cd "$S/../../../.." && pwd -W); W=$P/hero/work; H=$P/Assets/Art/Characters/occult_scholar_hero; T=$H/Textures
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; UN="/c/Program Files/Unity/Hub/Editor/6000.3.29f1/Editor/Unity.exe"
Z=$1; shift; BONES=(); for b in "$@" "$W/hair/hair_bones.json"; do [ -f "$b" ] || { echo "no $b"; exit 1; }; BONES+=(--bones "$b"); done
if [ -e "$P/Temp/UnityLockfile" ]; then echo "this project is open in Unity, nothing done"; exit 9; fi  # another project may be open
python - "$Z" <<'PY'
import sys, glob, os, numpy as np
bad = [os.path.basename(f) for f in glob.glob(sys.argv[1] + "/*_LOD0.npz") if not {"W", "bones"} <= set(np.load(f).files)]
sys.exit("no weights in: " + " ".join(bad) if bad else 0)
PY
mkdir -p "$T" "$W/stage/logs"
for s in Skin Arm Coat Kit Book Plain Tweed; do for k in C:BaseColor N:Normal; do cp "$W/tex/${s}_${k%%:*}.png" "$T/T_Hero_${s}_${k##*:}.png"; done; done
python "$S/masks.py" "$W/tex" "$T"
python - "$W/tex/Arm_E.png" "$T/T_Hero_Arm_Emissive.png" <<'PY'
# where the arm shines, as a picture of its own: the importer keeps only the green of the extra map. Green: how strongly the floor of the holes shines (HeroHue.shader). The rest: the violet it throws on walls and tendons, in its own colour. Written the way a colour is, so that faint light keeps its steps
# The light lies deep in the middle of a hole and dies away towards its rim: evenly bright from edge to edge it looked like an enamel pin
import sys, numpy as np; from PIL import Image; from scipy import ndimage
h, _, v = (np.asarray(q.resize((2048, 2048), Image.BOX), np.float32) / 255 for q in Image.open(sys.argv[1]).convert("RGB").split()); on = h > .3; l, n = ndimage.label(on); d = ndimage.distance_transform_edt(on); t = np.clip((d / np.r_[1, ndimage.maximum(d, l, range(1, n + 1))][l] - .20) / .72, 0, 1); h = np.where(on, h * (.10 + .90 * t * t * (3 - 2 * t)), h); e = np.stack([.198 * v, np.maximum(h, .051 * v), v], -1)
e = np.where(e < .0031308, e * 12.92, 1.055 * np.maximum(e, 1e-6) ** (1 / 2.4) - .055); Image.fromarray((np.clip(e, 0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[2])
PY
for f in "$W"/tex/D_*.png; do n=$(basename "$f"); cp "$f" "$T/T_Detail_${n#D_}"; done
cp "$W"/hair/tex/T_*.png "$T/"
python "$S/hair_zones.py" --hair "$W/hair/hair.npz" --out "$Z"
"$BL" -b --factory-startup -noaudio -P "$S/export_model.py" -- --zones "$Z" --skeleton "$W/rig/skeleton.json" "${BONES[@]}" --blink --out "$H/occult_scholar_hero.fbx" --check 2>&1 | grep -a "MODEL\|CHECK\|Error\|lid shapes"
"$BL" -b --factory-startup -noaudio -P "$S/export_clips.py" -- --clips "$W/anim" --skeleton "$W/rig/skeleton.json" "${BONES[@]}" --prop folio:Folio_2:.226,0,.868 --out "$H" 2>&1 | grep -a "wrote\|Error"
python "$S/hero_json.py" --force --zones "$Z" "${BONES[@]}" | head -1
R=0; "$UN" -batchmode -projectPath "$P" -logFile "$W/stage/logs/build.log" -executeMethod DrownedStar.Editor.HeroStage.HeroStageBuild.All -quit || R=$?
grep -aE "error CS|\[HeroStage\].*(fail|missing|no material)|Exception" "$W/stage/logs/build.log" | sort -u | head -20 || true
echo "Unity ended with $R (0 is good), log in hero/work/stage/logs/build.log"; exit $R
