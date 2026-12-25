# The Occult Scholar, model files

| File | What |
|---|---|
| `occult_scholar.blend` | Blender 5.3 source: rig, every piece in four levels, painted materials, hair, eyes, all seven clips as actions. Her own set is shown; the starting gear, the pieces fitted over other clothes and the lighter levels are in hidden collections |
| `occult_scholar_high.blend` | the fine model the relief was baked from, one object per texture sheet |
| `occult_scholar_hero.fbx` | the game file: rig with {BONES} bones, all pieces, LOD0 to LOD3. The same file as in `Assets/Art/Characters/occult_scholar_hero/` |
| `clips/` | idle, restless idle, walk, run, dodge roll, cast, strike |
| `textures/` | the seven painted sheets at 4096 px (BaseColor, Normal, MaskMap: R metallic, G ambient occlusion, B strength of the weave, A smoothness), the small repeating weaves (`T_Detail_*`), hair and eyes |

**Everything worn is an item.** Body and plain clothes are always there; an item brings its own pieces and hides what is under it (`hero.json` next to the game file says
which). All pieces hang on the same skeleton, so any mix works.

{TABLE}

Fitted copies for wearing belt, folio and satchel over other clothes: {FIT}.

**Bones.** The body bones have the names of Unity's humanoid. On top: twist bones in arms, eyes, jaw, fingers; chains for the coat's hem (`Coat_*`), the
book covers (`Cover_*`), the folio, its chain (`Swag_*`), the satchel and the lock over the forehead (`Hair_*`). The clips for the game have no keys on them, because the game
moves them (`Assets/Scripts/Game/HeroStage/HeroSprings.cs`). In `occult_scholar.blend` the same rules have written the movement into the clips, for the set she wears there.

**How it is made.** Everything comes out of the scripts in `tools/blender/hero/` (start with `swarm/STATUS.md`, it lists the order). Changes to shape belong there: this folder is
written by `run/hero.py` and overwritten each time. Outside material and licences: `ASSET_LICENSES.md`.
