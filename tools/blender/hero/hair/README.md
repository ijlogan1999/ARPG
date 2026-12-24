# Hair, brows, lashes and eyes of the hero

Everything is made by code from the head in `hero/work/fig/hero_a.npz` (part `body`) and the approved locks in `locks.npz`. If the head changes, run the build again: hair, brows, lashes and eyes follow it. If a ball of the eye moves more than 15 mm the build stops and says so.

## Commands

Run them in `tools/blender/hero`.

| Command | What it does |
|---|---|
| `python hair/build.py` | Sheets and meshes, about 15 seconds. `--no-textures` keeps the sheets, about 8 seconds. |
| `python hair/atlas.py` | Only the hair sheet. Prints how much of every card is left at 1, 1/2, 1/4, 1/8 and 1/16 size. |
| `python hair/groom.py --freeze` | Takes the approved locks out of `hero_a.npz` (part `hair`, 900 tubes) into `locks.npz`. Only needed if the sculpted hair changes. |
| `hair/look.sh TAG VIEWS [options]` | Pictures in `hero/work/hair/look/TAG_view.png`. Views and options are listed at the top of `look.py`. |
| `python hair/sheet.py TAG [columns] [size]` | Puts the pictures of one tag on one sheet. |

There is no `__init__.py` here on purpose: `import hair` in the folder above must stay `hair.py`.

## Output in `hero/work/hair`

* `hair.npz`: all meshes (below).
* `hair_bones.json`: the two swinging bones `Hair_F_1`, `Hair_F_2`, in the format of `skeleton.json`.
* `tex/`: the sheets.

### Fields of `hair.npz`

`names` lists the parts. Every field is called `part|field`. Blender axes, metres, rest pose, her right is minus x.

| Field | Shape | Meaning |
|---|---|---|
| `V` | n, 3 | Points |
| `F` | m, 3 | Triangles, counter-clockwise from outside |
| `UV` | n, 2 | v = 1 at the root of a hair, v = 0 at the tip |
| `N` | n, 3 | Normals. Hair: bent to the outside of the head's volume, do not recalculate them |
| `T` | n, 4 | Tangents along u, w is the sign. `w * cross(N, T)` points to the root |
| `S` | n, 3 | Direction of the strands, root to tip (hair, brows and lashes only) |
| `W` | n, bones | Weights, every row adds up to 1 |
| `B` | bones | Names of the bones for the columns of `W` |
| `M` | | Material slot |
| `C` | n, 4 | Vertex colour; `Shade` parts carry their strength in alpha |
| `shape_Blink_L`, `shape_Blink_R` | n, 3 | Offsets for the closed lids (`Lashes`, `Tear`, `Shade`), taken from `stage/face.py` |
| `centre`, `radius`, `gaze` | | Middle, size and direction of the eyeball (`Eye`, `Cornea`). Turn the eye round `centre`; do not fit a ball to the points, the iris is a dish |

### Parts

| Part | Slot | Triangles | Remarks |
|---|---|---|---|
| `Hair_LOD0` | `Hair_Hair` | 8,874 | The first cards of every layer are the ones that must stay |
| `Hair_LOD1` | `Hair_Hair` | 4,236 | Same order, fewer and wider cards |
| `Hair_LOD2` | `Hair_Hair` | 1,716 | |
| `Hair_LOD3` | `Hair_Hair` | 480 | One hood with ragged ends, the streak and two forehead locks |
| `Brows`, `Lashes` | `Hair_Hair` | 172, 270 | Same sheet as the hair |
| `EyeL`, `EyeR` | `Eyes_Eye` | 736 each | White and iris; the iris is a dish 2.4 mm behind the top of the cornea |
| `CorneaL`, `CorneaR` | `Eyes_Cornea` | 480 each | Clear shell over the iris only |
| `TearL`, `TearR` | `Eyes_Tear` | 174 each | Wet line on the lower lid |
| `ShadeL`, `ShadeR` | `Eyes_Shadow` | 290 each | Soft dark strip under the upper lid: black, alpha from the vertex colour |
| `CornerL`, `CornerR` | `Eyes_Eye` | 60 each | Pink flesh in the inner corner, belongs to the head |

### Sheets in `tex`

| File | Size | Channels |
|---|---|---|
| `T_Hair_BaseColor.png` | 2048 | Colour, alpha |
| `T_Hair_Normal.png` | 2048 | OpenGL |
| `T_Hair_Data.png` | 2048 | R root to tip, G random per strand, B depth, A alpha |
| `T_Hair_AO.png` | 2048 | Dark at the root and between the strands |
| `T_Eye_BaseColor.png` | 2048 x 1024 | Her left eye in the left half, her right eye in the right half |
| `T_Eye_Normal.png` | 2048 x 1024 | OpenGL |
| `T_Eye_MaskMap.png` | 2048 x 1024 | R metal, G occlusion, B detail, A smoothness |
| `T_Eye_Shadow.png` | 64 | The dark strip as a picture, if vertex colours are not at hand |

## Where to change what

| What | Where |
|---|---|
| How many cards, steps and how wide | `LOD` in `cards.py` |
| Where it is grey, which lock is the streak | `greyness`, `STREAK`, `streak` in `cards.py`; five fixed grey locks (`white` in `plan`) carry the streak at every level |
| Hair line, parting, combing direction | `line`, `part`, `field` in `groom.py` |
| How high the hair stands | `Mass` in `groom.py`: `lift` the dense layer, `settle` and `press` the locks |
| Locks that fall over the forehead | `loose` in `plan`, `cards.py` |
| Colours of the hair, kinds of cards | top of `atlas.py` |
| Middle of the eyes, pupils, gaze | top of `eyes.py` |
| Line of the brows | `BROW` in `eyes.py` |
