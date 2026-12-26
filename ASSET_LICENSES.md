# Outside material and its licences

Everything in `hero/`, `concepts/`, `renders/`, `Assets/Art/Characters/occult_scholar_hero/` and `Assets/Art/HeroStage/` that was not made by the scripts in
`tools/blender/hero/` is listed here. Only material that allows commercial use is used. Raw downloads are not in the repository.

| Material | Used for | Source | Licence | Checked |
|---|---|---|---|---|
| Human Base Meshes 1.4.1, Blender Studio: "Body Female - Realistic" and "Body Male - Realistic" by Dan Ulrich | anatomy under everything: the two bodies are blended, given new proportions, a new face and new hands | download.blender.org/demo/asset-bundles/human-base-meshes | CC0 | the licence field inside the file says CC0 for every mesh, read on 23 December 2026 |
| 100STYLE motion capture, Ian Mason, Sebastian Starke, Taku Komura | the small sway of the idle (`Neutral_ID`) | [zenodo.org/records/8127870](https://zenodo.org/records/8127870), DOI 10.1145/3522618 | **CC BY 4.0: the credit below must be in the game's credits** | licence field of the record, 23 December 2026 |
| CMU Graphics Lab Motion Capture Database: 07_08 (walk), 16_45 (run), 128_11 (roll) | source for walk, run and dodge roll, retargeted and reworked | mocap.cs.cmu.edu; the BVH conversion from github.com/una-dinosauria/cmu-mocap | own terms: "free for all uses", may be part of products that are sold; **the captures themselves may not be resold, also not converted**. They ask for the line below | the site did not answer on 24 December 2026, so the terms were read in the Internet Archive's copies of its home page (7 January 2025) and FAQ (2024) |
| Scanned cloth and leather from Poly Haven: rough_linen, terlenka, brown_leather, leather_white, hessian_380, leather_red_02 | the small repeating weave and grain on top of the painted sheets | polyhaven.com/a/<name> | CC0 | polyhaven.com/license, 23 December 2026 |
| Scanned surfaces from Poly Haven for the test scene: cobblestone_floor_08 (cobbles), red_bricks_04 (brick walls), brick_wall_001 (bricked-up arch), rough_plaster_brick_04 (single bricks, stone, lime), brown_mud_03 (silt), metal_plate_02 (iron), rust_coarse_01 (rust), weathered_planks (crates), dark_planks (boards) | walls, ground and props of `Assets/Scenes/HeroStage.unity`; the shapes themselves are own work | polyhaven.com/a/<name> | CC0 | polyhaven.com/license |
| Scanned surfaces from Poly Haven for all areas of the game: brick_wall_02, cobblestone_floor_07, damp_beach_sand, dark_wooden_planks, gravel_stones, green_rough_planks, herringbone_parquet, marble_tiles, muddy_tracks, old_wood_floor, precast_stone_paving, roof_slates_02, rusty_metal_04, rusty_metal_sheet, seaside_rock, stone_brick_wall_001, weathered_plank_siding, withered_grass, worn_plaster_wall | the tiling textures `T_<id>_*` in `Assets/Art/Textures/Environment`, colour moved to the palette by `tools/blender/env/scans.py` | polyhaven.com/a/<name> | CC0 | polyhaven.com/license, 25 December 2026 |
| Scanned wood from Poly Haven for the sheds of the test scene: wood_planks_grey (the grain of all boards), wood_peeling_paint_weathered (where paint and tar have come off) | the textures `T_Stage_Grey`, `T_Stage_Paint` and `T_Stage_Tar` in `Assets/Art/HeroStage/Textures`. Shingles, tar paper, window panes, the painted names, rust runs and nets are own procedural work (`shed_textures.py`) | polyhaven.com/a/<name> | CC0 | polyhaven.com/license, 24 December 2026 |

## Credit lines for the game (the first one must be shown)

> Contains motion capture from the 100STYLE dataset by Ian Mason, Sebastian Starke and Taku Komura, used under CC BY 4.0
> (https://creativecommons.org/licenses/by/4.0/). The motion was retargeted and changed.

> The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## Looked at, not used

| Material | Why not |
|---|---|
| MPFB / MakeHuman base mesh and skins | the Blender Studio bodies have better hands and feet. The files were only read as data, nothing from them is in the model |
| Mixamo | needs an account; see `swarm/HUMAN_TODO.md` |
| Image generators | Codex is not installed on this PC, so the prompt's fallback applies: free scans and own procedural textures |
