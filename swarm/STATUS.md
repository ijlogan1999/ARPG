# Status board

| # | Task | Owner | State | Notes |
|---|---|---|---|---|
| 0 | Phase 0 | Lead | done | ENVIRONMENT.md, HUMAN_TODO.md |
| 1–10 | Design wave | agents | done | design/* |
| R | GDD, DATA_SCHEMA, Assets/Data, validator | Lead + Data agent | done | 0 errors |
| 11a | Core foundation | Tech Lead | done | Assets/Scripts/Core |
| 12 | Gameplay core (damage, ailments, sanity, actors) | agent | done | |
| 13 | Skills core (Rites, Glyphs, class mechanics) | agent | done | |
| 14 | Items core (gen, inventory, crafting, loot, vendor) | agent | done | |
| 15 | AI core (20 enemies, elites, boss) | agent | done | Unity must implement IAiWorld |
| P | Progression core (tree, quests, dialogue, world, Act I bot) | agent | done | |
| 18 | Character art (rig, 3 heroes, NPCs, weapons) | agent | done (placeholder-plus quality) | Assets/Art/Characters |
| 18b | Creature art (20 enemies, boss phases) | agent | done | Assets/Art/Creatures |
| 19 | Environment kit (160 pieces, 18 textures) | agent | done | Assets/Art/Environment |
| G | Push art to GitHub | Lead | done on `claude/project-thread-uonrbv` | 490 LFS objects; `main` not pushed yet (needs Ian) |
| 11b | Unity project, HDRP, packages, importers | Tech Lead | done | 215 materials, 207 models, 0 import problems; EditMode 2/2 |
| A | Milestone A grey-box playable | Tech Lead | done | `Assets/Scenes/Greybox.unity`; PlayMode loop test 1/1; gaps in D186 |
| A2 | Playtest fix: move window between shots; HDRP lightmap encoding | Tech Lead | done | PlayMode 9/9, Core 596/596; D187, D188 |
| B1 | Combat complete for all 3 classes | Tech Lead | done | 27 Rites, tonics, class action, zoom, look-ahead, click-to-loot, hit stop, shake, telegraphs; Core 690/690, PlayMode 15/15; visuals are placeholders |
| 20 | Animator | Tech Lead | done | 73 humanoid and 36 creature clips made in Blender; every class with its own idle, run, dodge and hit; Playables instead of controllers (D198); PlayMode tests check strike timing and enemy clips |
| 16 | UI | Tech Lead | done | HUD, inventory, stash, shop, Rites, Constellation, character, journal, papers, dialogue, menu, creation, load, settings, pause, death, save files; minimap and area map added with the zones (D204–D210, D239) |
| 17 | Level Builder | Tech Lead | in progress | z01 and z00 playable: first quest runs from the train to Mrs. Rook's reward (tested); about 6 to 7 ms per frame in z01 at 1080p on an RTX 4070 Ti SUPER without monsters; z02 and z02b playable with the Wreck-Captain fight, Nell, stairs, ways back and waypoint travel; z03 playable with Jonas, drums and grey patches; ground hazards work everywhere; z04 playable with the locked tide-door, the undercroft and the Lantern-Deacon (Lights Out, braziers, salt barrels, niche Hearers); goal arrow, tracker with place and distance, exit signs, minimap and area map in every zone, and three routes walked by keyboard in tests (D236–D240); z05 playable to the end of the act: phonograph, the Tide-Bishop's talk, rising and falling water, braziers, locked door, escape and last scene (D241-D245); bosses are beaten by a playing bot (D274), not yet by hand; areas filled and travel faster after Ian's playtest (D246-D252): longest quiet walk on the main routes 4.5 to 6.8 s, was 7.2 to 18.9 s; busiest fights 8 to 11 ms per frame on average at 1080p in the editor, single frames up to 23 ms; to do in the balance step: how hard the extra small packs are at levels 1-2 for each class, and new lore for the side branches; not wired yet: elite fixed mods; Core 756/756, PlayMode 72/72 |
| 21,22 | VFX, Audio | Tech Lead | done (code-made placeholders) | 395 sound events with 1,026 synthesized clips, layered music; particles, marks, beams, Hue, puddles, rain, low-Sanity picture (D253–D260). Unique loot, crates, waystones and the dodge reload have sounds; magic, rare and unique monsters have a coloured edge (D270, D271). Open: recorded voices, a listening pass by a person |
| 23–26 | QA, Balance, Perf, Release | Tech Lead | in progress | Balance: rats (D263), z02–z05 measured with a playing bot and evened out (D264–D266). Bosses measured: 35 of 36 fights won over 3 classes (D274-D276). Rat nests can be closed (D269). Combat log, screenshot and hide-display keys work (D272). FINAL_REPORT.md written. Windows version made and toured: menu and 7 areas, 0 errors, 224-369 fps standing still at 1920x1080 on an RTX 4070 Ti SUPER; busy fights 9-12 ms in the editor. README.md and KNOWN_ISSUES.md written. Open: a play-through of the Windows version from start to end, a mid-range PC. |
| 27 | Museum opening (Ian's idea) | Tech Lead | done | `z00a_museum_ruin` and `z00m_museum`: start without a weapon, dying watchman, broken stair, great skeleton, stone, flip, home base with shop, stash and train. Bot with weapon only: 9 of 9 rounds, 0 deaths, 2.3 to 3.2 min. Level 2.5 after the museum, 14.0 before the last boss. Copies of old characters load and can travel there (D277-D291). Pictures in docs/museum |
| 28 | Skeletons that come to life (Ian's idea) | Tech Lead | done | Crawlers of the ruin stand as exhibits until 3 m; The Unclassified, a 7.6 m skeleton, is the first boss, alone behind gates before the research room. Bot with weapon only: 18 of 18 boss fights won in 41 to 80 s; whole ruin 9 of 9 rounds, 0 deaths, 3.4 to 4.1 min (D292-D300) |
| 29 | Art bible and the hero model (`ARPG_ART_PROMPT.md`) | Art thread | in progress | Branch `claude/project-thread-6jb06u`. See "Hero model: how to continue" below |

## Hero model: how to continue

Type "continue" in the art thread, or give this section to a new one.

**State on 2026-12-24, 9:53 AM New York. If the work stops, exactly here it goes on:**

1. Step 4, the fine model, has passed: review round 7 (`reviews/step4_round7/REVIEW.md`) found nothing above minor. Its ten minor faults are corrected (D486).
   Coat set 99,796 triangles, limit 100,000. The whole chain after a change of shape: `bash tools/blender/hero/run/part.sh a,under,tweed a,under,tweed Coat Kit Book Plain Tweed Skin Arm`
   (looks with commas, sheets with spaces, exactly like this), then `python lods.py`. The script goes on when a step fails: look for "Error" in its output, in `hero/work/game/log_<look>.txt` and in
   `hero/work/tex/log_<Sheet>.txt`. After a change of `reduce.py`, `seat.py`, `bake.py` or `tex.py` only: copy `hero/work/game/full/sheet_*.npz` to `hero/work/game/`, `python reduce.py <sheets>`, then
   `bash run/after.sh "Coat Kit Book Plain Tweed" <review folder>` (bakes, paints, rebuilds the looks, renders the review pictures, about 6 minutes).
2. Now: step 5, textures. Round 1 was given to a fresh reviewer at 9:52 AM (`reviews/step5_round1/ORDER.md`, answer in `REVIEW.md` beside it). At least three rounds. After corrections:
   `bash tools/blender/hero/run/again.sh "<looks,comma>|-" "<sheets to convert>|-" "<sheets only to paint>|-"`, then `bash run/round4.sh step5_round2 color`, look at every picture, new reviewer.
   The cloth rules (`posed.py` for the previews, `HeroSprings.cs` for the game) are the same in both since D482 to D485.
3. The mouth has teeth, gums and a tongue (`hair/mouth.py`), and its corners part slowly (`headw.py`); look at the test pose `jaw` again.
4. Unity: scripts are committed, among them the new rule that covers and coat hem fold over on the ground. It compiles but has not run in the scene yet: `stage/deliver.sh` is next.
   Prepared for later steps: `run/round4.sh <folder> color` (step 5), `run/round6.sh` (test poses), `run/round7.sh` (frames of every clip), `run/round8.py` (scene),
   `run/final.py` (beauty shots, turntables, film), `run/hero.py` (fills `/hero`).
5. Not in git yet, only on Ian's PC: `Assets/Scenes/HeroStage.unity`, `Assets/Art/HeroStage` (87 MB), `Assets/Art/Characters/occult_scholar_hero` (compress the colour maps first).
   Not made yet: `/hero`, `/renders`. `MORNING_REPORT.md` is an interim version. The task text is `ARPG_ART_PROMPT.md` (Ian's desktop folder).
**Ian's rule since 2026-12-23: classes differ in body and movement, items change the look** (D336 to D341, art bible section 9).

| Step | State |
|---|---|
| 1 Art bible | done: `ART_BIBLE.md` |
| 2 Concepts | done: `concepts/00` to `10` (10 = three class bodies in the same clothes) |
| 3 Blockout and review | passed in round 10 (`reviews/step3_round10/REVIEW.md`, nothing above minor) |
| 4 High poly, game mesh, bakes | game mesh, UVs, bakes and lighter versions work for all pieces; passed in round 7 (`reviews/step4_round7/REVIEW.md`, nothing above minor) |
| 5 Textures and materials | first complete set painted, review rounds open |
| 6 Rig, weights, deformation tests | rig, weights, moving cloth and test poses work, review rounds open |
| 7 Seven clips | all seven made (`tools/blender/hero/stage/README.md`), review rounds open |
| 8 Unity scene and final renders | scene `Assets/Scenes/HeroStage.unity` runs with the finished model and item swapping; light, materials, review rounds, final renders open |

How it is built: `tools/blender/hero/`, results in `hero/work/fig/*.npz` (temporary, not in git).

* `python extract_base.py`, `body.py`, `head.py` make her body from the free base meshes.
* `python hero.py a` dresses her in her own set (rest pose, about 55 s; 10 s when the cloth is cached), `python gear.py under` makes the plain
  layer, `python gear.py tweed` the starting gear.
* `bash review.sh ../../../hero/work/fig/hero_a.npz <folder>` renders the full review set, `bash rev2.sh hero_tweed <folder> set2 angles,sil game,close`
  chosen sets of another outfit, `bash shot.sh hero_a <name> color 620 "x,y,z,width,yaw,pitch"` single looks.
* From the dressed figures to the game model, in this order: `game.py a|under|tweed` (parts with high and low mesh), `pack.py <Sheet>`, copy
  `game/sheet_*.npz` to `game/full/`, `reduce.py <Sheets>` (slims), `tang.py`, `bake.py <Sheet>`, `tex.py <Sheet>`, `zones.py` (one mesh per item),
  `hair/build.py`, `weights.py`, `fit.py` (belts and bags over other clothes), `lods.py`. Sheets: Skin, Arm, Coat, Kit, Book, Plain, Tweed.
* `assemble.py -- a|under|tweed` puts a look together for pictures, `pose_shot.py` shows it in test poses and clips, `stage/deliver.sh` brings
  everything into Unity and rebuilds the scene (`stage/README.md`). `skin.py` paints skin and arm, `hair/README.md` explains hair and eyes.
* `classes.py`, `plain.py`, `bodies.sh`, `trio.sh`, `stages.py`, `variants.py`, `concept.py` made the concept sheets.
