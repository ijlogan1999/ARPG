# The hero's test stage in Unity

`Assets/Scenes/HeroStage.unity`: the hero in a wet corner behind a cannery, under the camera of the game. Nothing in the scene is placed by hand.
Exchange files, run one command, and the scene is there again. The stage has no link to the rules, stats or saves of the game and is not in the build list.

Shell: Git Bash. No editor may be open on the project; if `Temp/UnityLockfile` is there and no `Unity.exe` runs, it is left over from an aborted run: do not delete it, the next run takes it over.

```
P=C:/Users/ijlog/Documents/ARPG
U="/c/Program Files/Unity/Hub/Editor/6000.3.29f1/Editor/Unity.exe"
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
S=$P/tools/blender/hero/stage ; H=$P/Assets/Art/Characters/occult_scholar_hero
```

## Rebuild
```
"$U" -batchmode -projectPath $P -logFile $P/hero/work/stage/logs/build.log -executeMethod DrownedStar.Editor.HeroStage.HeroStageBuild.All -quit
```
About 30 s. `HeroStageBuild.Import` does only the hero (textures, materials, model, clips), `HeroStageBuild.Scene` only materials, set and scene. The same three are in the menu *Drowned Star / Hero Stage*.
Exit code 0 is good, 3 means a step failed; every line of the stage in the log begins with `[HeroStage]`.

## Exchange the hero
All at once, about a minute: textures from `hero/work/tex` and `hero/work/hair/tex`, hair and eyes, model, clips, `hero.json`, then *Rebuild*:
```
bash $S/deliver.sh $P/hero/work/zones chains.json
```
The zones need weights (`W`, `bones`); `deliver.sh` stops if they are missing. The same in single steps:
```
"$B" -b --factory-startup -noaudio -P $S/export_model.py -- --zones DIR --skeleton $P/hero/work/rig/skeleton.json --bones chains.json --blink --out $H/occult_scholar_hero.fbx --check
"$B" -b --factory-startup -noaudio -P $S/export_clips.py -- --clips $P/hero/work/anim --skeleton $P/hero/work/rig/skeleton.json --bones chains.json --prop folio:Folio_2:.226,0,.868 --out $H
python $S/hero_json.py --force --zones DIR --bones chains.json          # only if zones, chains or the head changed
python $S/hair_zones.py --hair $P/hero/work/hair/hair.npz --out DIR            # hair, brows, lashes and eyes as zones Body_Hair and Body_Eyes
```
Then the textures into `$H/Textures`, then *Rebuild*. The three can be exchanged one by one.

**Zones**: `DIR/<Zone>_LOD0.npz`, optionally `_LOD1..3`; missing levels are made from LOD0 (`--lods .5,.2,.07`, `none` makes nothing). Blender axes, metres, rest pose.

| array | what |
|---|---|
| `V` (n,3), `N` (n,3), `F` (m,3) | points, normals, triangles; points are split at seams beforehand |
| `UV0`, `UV1` (n,2) | sheet, and metres for the detail maps |
| `W` (n,k), `bones` (k) | weights and the bone of every column; at most four stay |
| `mat` (m), `mats` | material number of a face, and the names of the slots `<Sheet>_<Kind>` |
| `shape_<name>` (n,3) | optional: offsets of a blend shape. `Blink_L`, `Blink_R` close the eyes |

`--blink` makes the two lid shapes from the head if there are none (`face.py`; needs `Body_Eyes_LOD0.npz` with a material `*_Eye`). Unity takes the normals of shapes from the file.
If the weights do not use the twist bones, the skin near the shoulder goes to `UpperArm_Twist` and near the wrist to `LowerArm_Twist` (`--no-twist` stops that).
`chains.json` has the fields of `skeleton.json` (`name, parent, head, tail, frame`), parents first.

**Clips**: `<clip>.npz` with `fps, bones, R (frames,bones,3,3), hips (frames,3), root (frames,2), loop, contact, events`, as the scripts in `tools/blender/hero/motion/` write them. A thing a clip moves itself is `<name>_R`, `<name>_P`.
Names the stage knows: `idle, idle_restless, walk, run, roll, cast, strike`. It writes `Anim_<clip>.fbx` and `clips.json`:

| field | what |
|---|---|
| `id, file, fps, frames, seconds, loop` | |
| `speed` | m/s of a loop; the controller takes walking and running speed from here |
| `forward[], side[]` | travel per frame in metres for clips that do not loop |
| `left[], right[]` | 1 while that foot stands; both gaits are laid over each other by the left heel |
| `events[]` | `name, time` in seconds (`release`, `hit`) |
| `props[]` | `bone, track[]`: 7 numbers per frame, place and rotation (x y z w) of the bone relative to the hero, Unity axes |

**Textures**: `T_Hero_<Sheet>_{BaseColor,MaskMap,Normal}.png`, mask R metal, G openness, B detail, A smoothness, normals Y+. `T_Detail_<Kind>.png` in HDRP's detail format (R colour, G normal y, B smoothness, A normal x): the tiles `hero/work/tex/D_<Kind>.png` as they are; their size in metres stands in `HeroMaterials.cs` (`Stuff`) and has to agree with `detail.json`. `T_Hero_<Sheet>_Extra.png` (optional, the `_E` sheet of the painter): green says how much light passes through skin and vellum.
Hair and eyes bring maps named after their slot: `Hair_Hair` reads `T_Hair_{BaseColor,Normal,AO,Data}.png` (Data: red from root to tip makes the ends dry), `Eyes_Eye` and `Eyes_Shadow` read `T_Eye_{BaseColor,Normal,MaskMap,Shadow}.png`. In general `T_<Sheet>_<Map>` counts before `T_Hero_<Sheet>_<Map>`. The painter's sheets fit as they are: `_C` BaseColor, `_N` Normal, `_M` MaskMap, `_E` Extra.
Kinds: `Wool, Twill, Canvas, Lining, Linen, Tweed, Knit, Suede` HDRP's fabric graph; `Leather, Calf, Metal, Paper, Horn` Lit; `Skin, Vellum, Eye` with light under the surface; `Hair`, `Cornea`, `Tear`, `Shadow` (dark strip under the lid), `Hue` (own shader). An unknown kind becomes Lit.

**`materials.json`** beside the model (optional) changes numbers without code: `{"looks":[{"slot":"Wool","sheen":0.2}, {"slot":"Coat_Wool","smoothMax":0.6}]}`. `slot` is a kind or a whole slot; the slot wins.
`tile` metres of one tile of the detail map, `normal, detailNormal, detailColor, detailSmooth` strengths, `smoothMin, smoothMax` range of the mask's smoothness, `sheen` and `fuzz` of cloth, `tint[3]` factor on the colour.

## hero.json

| field | what |
|---|---|
| `slots[]` | names of the slots for the keys 1 to 5, in this order |
| `base[]` | zones that are there when nothing is worn |
| `full[]` | items of the whole set (key 9, and at the start) |
| `items[]` | `id, slot, name`; `show[]` zones the item brings, `hide[]` zones it covers. An item may hide what another one shows |
| `variants[]` | `zone, with, use`: while item `with` is worn, `use` is shown instead of `zone` |
| `springs[]` | `zone`: runs only while that zone is seen. `chain[]` bones from the body to the end, `stiffness` swings per second, `damping` 1 = no swing back, `gravity` how much of its weight pulls it off its shape, `radius` of the cloth against the capsules, `tip` length of the last bone |
| `links[]` | `a, b` first bones of two chains sewn to one cloth, `strength` 0..1: joints of equal number keep their distance |
| `colliders[]` | capsules `bone, a[3], b[3], r` in the space of the bone as Blender sees it (y along the bone) |
| `lamps[]` | small lights: `zone` (on while it is seen), `bone, at[3], color, lumen, range` |
| `eyes[]` | `bone, centre[3]`: middle of the eyeball in the space of its bone, the eye turns about it; `gaze[3]` (optional): where the eye of the model looks at rest, Blender axes |
| `lods[]` | share of the picture's height at which the levels change |

## Look at it
```
"$U" -batchmode -projectPath $P -logFile $P/hero/work/stage/logs/shots.log -executeMethod DrownedStar.Editor.HeroStage.HeroCapture.Run -shots $P/hero/work/stage/shots/d.json      # no -quit
```
The file: `{"output":"C:/...","width":1600,"height":900,"format":"jpg","shots":[...]}`. Every shot:

| field | what |
|---|---|
| `name, kind` | `still`, `turn` (turntable, pictures in a folder), `play` (played by hand), `time` (played and measured: whole frames in the editor, processor and graphics card one after the other, `time.txt`) |
| `gear` | `full`, `none`, or item ids with commas |
| `clip, time, settle` | moment of a clip that is held; frames before the picture |
| `x, z, heroYaw` | where she stands; without them where she is |
| `camera` | `game` or `orbit`; for `orbit`: `yaw` 0 looks into her face, plus is her left side, `pitch, distance, fov, side, up`, `target` a bone or a height |
| `look, lids` | 0..1 how far she looks into the camera; 0..1 holds the lids |
| `list` | lays the key list over the picture |
| `lod, frames, width, height` | level that is forced; pictures of a turntable |
| `tweak[]` | `"M_Coat_Wool _SmoothnessMax 0.9"` for this shot only; colours as shown in the inspector |
| `seconds, step, every, keys[]` | play: length, seconds per frame (1/60), every n-th frame is saved, `key, at, until, x, y`. Keys as in the Input System (`w, leftShift, space, 1, c, h, escape`), or `mouse, right, wheel, aim` (0..1 in the picture), `drag` |

A played scene also writes `<name>.csv`: place, speed, clip, gear, list and mouse, feet and chain ends for every frame, and the events of the clips.
Turntable to film: `ffmpeg -framerate 24 -i <output>/<name>/%04d.jpg -c:v libx264 -pix_fmt yuv420p -crf 18 turn.mp4`

`HeroCheck.Clips` (with `-quit`) compares every joint of every clip in Unity with the arrays and prints millimetres.

## The set
```
python -I $S/set_textures.py FOLDER...        # scans as fetched: <id>/{diff,nor,rough,ao,disp}
"$B" -b --factory-startup -noaudio -P $S/set.py                      # shapes, cover of the puddles, night sky
```
`set.py` also writes `Stage_Solids.json`: upright blocks she cannot walk through, one for each thing that stands about. The shapes themselves have no colliders.
Light, air, exposure and film are in `HeroSceneBuilder.cs`, lamp, night, water, mirrors and rain in `HeroSet.cs`. All light is in physical units, the exposure is fixed.

## Stand-ins
`python $S/standin.py chains zones clips textures` makes model, chains, clips and flat textures with the names of the real ones, to test the stage without them. It writes into the hero's `Textures` folder: do not run it once the real textures are there.
`hero_json.py`, `export_model.py` and `export_clips.py` take `--bones` several times: `--bones chains.json --bones hero/work/hair/hair_bones.json`. All three need the same list, or the lock over the forehead does not swing.
What stands in the hero's folder now (00:20): the real sheets, tiles, hair, eyes and clips as they were at that time; made up are only the weights of everything that hangs and its chains, and the levels LOD1 to LOD3 are cut down by the exporter.
