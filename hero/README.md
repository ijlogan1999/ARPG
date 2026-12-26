# The Occult Scholar, model files

| File | What |
|---|---|
| `occult_scholar.blend` | Blender 5.3 source: rig, every piece in four levels, painted materials, hair, eyes, all seven clips as actions. Her own set is shown; the starting gear, the pieces fitted over other clothes and the lighter levels are in hidden collections |
| `occult_scholar_high.blend` | the fine model the relief was baked from, one object per texture sheet |
| `occult_scholar_hero.fbx` | the game file: rig with 134 bones, all pieces, LOD0 to LOD3. The same file as in `Assets/Art/Characters/occult_scholar_hero/` |
| `clips/` | idle, restless idle, walk, run, dodge roll, cast, strike |
| `textures/` | the seven painted sheets at 4096 px (BaseColor, Normal, MaskMap: R metallic, G ambient occlusion, B strength of the weave, A smoothness), the small repeating weaves (`T_Detail_*`), hair and eyes |

**Everything worn is an item.** Body and plain clothes are always there; an item brings its own pieces and hides what is under it (`hero.json` next to the game file says
which). All pieces hang on the same skeleton, so any mix works.

| Piece | What | LOD0 | LOD1 | LOD2 | LOD3 |
|---|---|---|---|---|---|
| `Body_Head` | head and neck, with mouth and lids | 10519 | 4082 | 1633 | 726 |
| `Body_ArmR` | the changed right arm | 11570 | 4150 | 1584 | 778 |
| `Body_HandL` | left hand | 5264 | 1578 | 472 | 134 |
| `Body_Hair` | hair, brows, lashes (cards) | 18474 | 4816 | 2176 | 480 |
| `Body_Eyes` | eyeballs with a separate cornea and a tear line | 4468 | 0 | 0 | 0 |
| `Plain_Shirt` | shirt, always underneath | 15706 | 5080 | 1552 | 773 |
| `Plain_Waist` | waistband and braces | 1145 | 419 | 171 | 55 |
| `Plain_Hips` | seat of the trousers | 1224 | 413 | 119 | 38 |
| `Plain_Hips_B` | seat of the trousers over the laced boots | 962 | 288 | 86 | 26 |
| `Plain_Trousers` | long trousers | 7990 | 2829 | 820 | 225 |
| `Plain_Shoes` | low plain shoes | 3380 | 2051 | 841 | 386 |
| `Bound_Coat` | greatcoat | 23581 | 10275 | 2853 | 1196 |
| `Bound_Covers` | book covers as a collar | 3926 | 1230 | 552 | 291 |
| `Bound_Under` | waistcoat and what of the shirt shows | 6785 | 2961 | 1187 | 739 |
| `Bound_Glove` | grey glove | 4477 | 1731 | 482 | 146 |
| `Bound_Boots` | tall boots with tucked trousers | 10379 | 6432 | 2847 | 786 |
| `Bound_Belt` | officer's belt and cross strap | 2664 | 1067 | 535 | 215 |
| `Bound_Folio` | the chained folio | 12085 | 6337 | 3304 | 495 |
| `Bound_Hipstrap` | thin strap that carries the folio when the belt is not worn | 1132 | 456 | 245 | 70 |
| `Tweed_Jacket` | tweed jacket | 17828 | 6457 | 2181 | 828 |
| `Tweed_Under` | tie, and what of the shirt shows | 4357 | 1710 | 635 | 331 |
| `Tweed_Oxfords` | oxfords | 7127 | 3331 | 1514 | 597 |
| `Tweed_Satchel` | satchel | 3136 | 1344 | 652 | 374 |

Fitted copies for wearing belt, folio and satchel over other clothes: `Bound_Belt_P`, `Bound_Belt_T`, `Bound_Folio_P`, `Bound_Folio_T`, `Bound_Hipstrap_P`, `Bound_Hipstrap_T`, `Tweed_Satchel_C`, `Tweed_Satchel_P`.

**Bones.** The body bones have the names of Unity's humanoid. On top: twist bones in arms, eyes, jaw, fingers; chains for the coat's hem (`Coat_*`), the
book covers (`Cover_*`), the folio, its chain (`Swag_*`), the satchel and the lock over the forehead (`Hair_*`). The clips for the game have no keys on them, because the game
moves them (`Assets/Scripts/Game/HeroStage/HeroSprings.cs`). In `occult_scholar.blend` the same rules have written the movement into the clips, for the set she wears there.

**How it is made.** Everything comes out of the scripts in `tools/blender/hero/` (start with `swarm/STATUS.md`, it lists the order). Changes to shape belong there: this folder is
written by `run/hero.py` and overwritten each time. Outside material and licences: `ASSET_LICENSES.md`.
