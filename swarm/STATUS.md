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

## The other assets: how to continue (since 2026-12-25)

Ian approved the hero on 2026-12-25 and asked for the rest of the game's assets to be brought up to date. Order and reasons: D703, D706.

1. Done: the hero is the scholar's body in the game (`HeroPrefabBuilder.Build` puts her in, `HeroInGameTests` check her).
2. Done: 19 tiling surfaces are CC0 scans (`python tools/blender/env/scans.py fetch|write`), all areas photographed, 9 to 15 ms per frame in the busiest fights.
3. In progress (D708, D709): `bash tools/blender/people/make.sh <id>` makes a person (recipes in `person.py`), `PeopleBuilder.Build` puts all of them into the game, `PeopleTests` shows them beside the hero. Done: npc_townsfolk_male, enemy_tidebound_dockhand (recipe in `drowned.py`). Open: a standing clip for people (the shared one stands with bent knees), then the others.. Three reviews (reviews/people_round1 to 3) are worked in; the townswoman (`woman.py`), five named women and four named men (`man.py`) are in the game (D718 to D720). Ada Thessaly has her own child's body (D721). Known faults for the group review: hair of the women still a little like a cap in the game's light, ragged armholes on the women, Ruth's hat like a helmet, creased crotch on the men's trousers. Four more enemies done with `tools/blender/people/foes.py`: grey_husk, congregation_gunman, hearer, gill_gutter (D722, D723). Also done: nell_greeley, unseen_usher, lantern_deacon, wreck_captain, drowned_diver (D724 to D727; fight and town tests 23 of 23). The Tide-Bishop has three new bodies and changes into them during the fight (D728 to D730; 24 of 24 tests). If the greybox builder rewrites the catalog, run `PeopleBuilder.Build` again, it adds the _p2 and _p3 entries. Everyone is rebuilt with D734. Orchard-Father, spitter and scarecrow are done (`tools/blender/people/farm.py`, D731 to D735; 23 fight and town tests and both boss tests pass). The Gunfighter and the Zealot are in the game (`tools/blender/people/players.py`, D736 to D738; all class, fight, town and hero tests pass). In progress: trouser legs that follow their own leg only (`person.own_leg`) and better hair (`woman.py`: `dome`, `root`, `wisps`), which need one more rebuild of everyone with `make.sh`; then one review of the group Dec 26: all 31 people built with D739 to D741, all tests pass (56 fights and towns, 12 classes, EditMode, data check). Next: one outside review of the whole group (reviews/people_group1), then trees. Trees: `apple_tree` in `tools/blender/env/fam_props.py` makes PR_AppleTree_A, B, C and PR_AppleTree_HueOvergrown (lumps as leaves); replace the FBX files under the same names, then all 255 places in z00, z01, z03, z04 change without touching a scene.
   People and human-shaped enemies (one way of making them from the hero's body, face and cloth tools), then trees, nets, waystone, buildings and props, then the other creatures, then weapons.
4. State 2026-12-26, evening: people rebuilt after the second outside review (D751, D752); 20 museum and church pieces (D753, D754); the seven other creatures (D755 to D760); six weapons (D761); carpets, wallpaper, marble and parquet of the museum (D762). All in the game. Tests: classes 12/12, fights and areas 56/56, EditMode 3/3, data 0 errors.
   Fourth outside review (reviews/assets_group4/FINDINGS.md): 19 of 46 good enough. Worked in: people 1 to 4, 9 to 11 and 13, most of the things (D772 to D778). Open: people 5 to 8, 12 and 14 to 20, small things from number 13 on. Tests: people 1/1, classes 12/12, fights and areas 56/56, EditMode 3/3, data 0 errors.
   How: `python tools/blender/env/museum_surfaces.py`, creatures `tools/blender/creatures/enemies/<id>.py`, weapons `blender -b -P tools/blender/weapons/build.py -- [ids]` (then enter size and material in `character_manifest.json`), import with `ArtPipeline.BuildPieces`, areas with `ZONES=id,id` and `ZoneBuilder.BuildAll`.
   Known faults: jacket fronts ride up in the walk, puffy upper arms on some enemies, ledger graves chipped very evenly, salt in the barrels plain white, display cases, bookcases and the great stair still simple. Do not render in Blender while the frame rate tests run: it costs them half their speed.
   Third outside review (reviews/assets_group3/FINDINGS.md): 10 of 48 good enough. Worked in since: hair from locks, weave, trousers, waists, usher, bishop's later shapes, spitter, gutter, hound, pole attacks, museum glass, skeletons, litter and light (D765 to D771).
   Next: import, full tests, fourth outside review.
   Sixth outside review of the people (reviews/assets_group6/FINDINGS.md): 14 of 31 good enough. Worked in: 1, 2, 5, 6, 8, 10, 11, 12 and the eyes of 3 (D794 to D799). Open: skin of 3, 4, 13, 14, 15 and the minor ones; then a fresh review.
   Seventh outside review of the people (reviews/assets_group7/FINDINGS.md): 14 of 28 good enough, no blockers. Worked in: 1, 2, 7 to 14, half of 15 (D800 to D808). Tests of run 109: people 1/1, classes 12/12, fights and areas 56/56, EditMode 3/3. Open: traces of 1 (Gunfighter's left elbow), coat edge in 15, and the minor ones. Eighth review (reviews/assets_group8/FINDINGS.md): no blockers, 22 of 29 good enough; worked in 1 to 3, 5 (sleeves only), 7 to 13, 18 and half of 4 and 14 (D809 to D814), all tests of run 111 passed, the bishop's strike corrected after it (people test 112 passed). Open: 4 (cut of the upper garments), 5 (armhole edge), 6, 15, 16, 17, 19, 20. Ninth review (reviews/assets_group9/FINDINGS.md): no blockers, 21 of 31; worked in 3, 9, 11, 12, 13, 15, 16, most of 2 (D815 to D819), all tests of run 113 passed, the bishop's throw added after it (people test 114 passed). Open: 1 (fronts hardly show in the game), 4, 5, 6, 7, 8 (partly), 10, 14, 17 to 20, and the single slow frame in the Hollow Fields. Tenth review (reviews/assets_group10/FINDINGS.md): no blockers, 20 of 31; worked in 1 to 4, 6 to 14, 17 to 20 (D820 to D826). All 72 tests of run 116 passed; after the profiler names 24 of the fight tests passed five times, class and EditMode tests not run again yet. The slow frame came back twice (72 and 107 ms), it is in BehaviourUpdate; the normal slow frames are mostly `Game.Ui`, so look at the UI first (new glyphs in the font atlas?). Next: eleventh outside review (reviews/assets_group11).
   Open, in this order: second outside review of the people, museum pieces (armour, busts, wall ruins), pulpit and organ, other creatures (`Assets/Art/Creatures`), weapons.

Tools: `ArtCompare.Render` photographs every prefab beside the hero into `Logs/compare`; `DROWNED_STAR_CLASS=occult_scholar` lets the zone tests play as her; their pictures go to `Logs/previews`.

## Hero model: how to continue

Type "continue" in the art thread, or give this section to a new one.

**State on 2026-12-24, 11:00 PM New York. If the work stops, exactly here it goes on:**

1. Steps 3 to 7 have passed their reviews (table below). What is left of the last animation review (four small points) stands in D594.
   After a change of shape: `bash tools/blender/hero/run/part.sh a,under,tweed a,under,tweed Coat Kit Book Plain Tweed Skin Arm` (looks with commas, sheets with spaces), then `python lods.py`.
   After a change of paint, zones, weights or shapes: `bash run/chain.sh "<sheets to paint>|-"` (paints, zones, hair, weights, fit, correcting shapes, assembles the looks, lighter versions; about four minutes without painting). Both go on when a step fails:
   look for "Error" in the output, in `hero/work/game/log_<look>.txt`, in `hero/work/tex/log_<Sheet>.txt` and in `hero/work/t/shapes.log`.
2. Step 8, the Unity scene and the final pictures, passed in round 33 (no blocker, no major, ten minor). How a round was made: `python run/round8.py write`, then `HeroCapture.Run` with `review8.json`, then `python run/round8.py sheets step8_round<n>`; the order for the reviewer is `ORDER.md` in that folder. At least three rounds, each with a fresh reviewer who sees only the pictures, the art bible, `reviews/REVIEW_BRIEF.md` and the order. Round 1 is worked in (D595 to D614), round 2 as well (D615 to D625), round 3 too (D626 to D641), rounds 4 to 32 as well (D642 to D700), round 33 passed on Dec 25 (D701); trousers corrected after Ian's look (D702); Ian approved her and wants all other assets brought up to her level (D703); renders, hero folder and morning report in the branch are from that version. New helpers: `stage/masks.py` (mask maps with a rest of light in the shade, part of the delivery), `stage/shed_textures.py` (boards, shingles, tar paper, painted letters, nets), `stage/look_set.py` (pictures of the set without Unity).
3. After a change of a clip: `python motion/clips.py <clip>`, pictures with `run/round7.sh <folder>`, then a delivery (point 4).
4. Unity: `bash tools/blender/hero/stage/deliver.sh C:/Users/ijlog/Documents/ARPG/hero/work/zones C:/Users/ijlog/Documents/ARPG/hero/work/rig/chains.json` brings model, clips and textures into the scene and rebuilds it (about 90 seconds, Unity must be closed).
   After the last round: `python run/final.py write`, `HeroCapture.Run` with `final.json`, `python run/final.py collect` (fills `/renders`), `python run/hero.py` (fills `/hero`, must run again after the last delivery).
5. In git since Dec 25 (large files by LFS): `Assets/Scenes/HeroStage.unity`, `Assets/Art/HeroStage` (150 MB), `Assets/Art/Characters/occult_scholar_hero` (550 MB), `/hero`, `/renders`.
   The task text is `ARPG_ART_PROMPT.md` (Ian's desktop folder).
**Ian's rule since 2026-12-23: classes differ in body and movement, items change the look** (D336 to D341, art bible section 9).

| Step | State |
|---|---|
| 1 Art bible | done: `ART_BIBLE.md` |
| 2 Concepts | done: `concepts/00` to `10` (10 = three class bodies in the same clothes) |
| 3 Blockout and review | passed in round 10 (`reviews/step3_round10/REVIEW.md`, nothing above minor) |
| 4 High poly, game mesh, bakes | game mesh, UVs, bakes and lighter versions work for all pieces; passed in round 7 (`reviews/step4_round7/REVIEW.md`, nothing above minor) |
| 5 Textures and materials | seven sheets, hair and eyes; passed in round 5 (`reviews/step5_round5/REVIEW.md`, nothing above minor) |
| 6 Rig, weights, deformation tests | rig, weights, moving cloth, correcting shapes; passed in round 3 (`reviews/step6_round3/REVIEW.md`, nothing above minor) |
| 7 Seven clips | idle, restless idle, walk, run, dodge roll, spell, blow; passed in round 3 (`reviews/step7_round3/REVIEW.md`, nothing above minor) |
| 8 Unity scene and final renders | scene `Assets/Scenes/HeroStage.unity` runs with the finished model, moving cloth and item swapping; round 1 (`reviews/step8_round1/REVIEW.md`: 7 major, 8 minor) and round 2 (`reviews/step8_round2/REVIEW.md`: 4 major, 8 minor) and round 3 (`reviews/step8_round3/REVIEW.md`: 3 major, 11 minor) and round 4 (`reviews/step8_round4/REVIEW.md`: 5 major, 9 minor) are worked in, round 5 runs since 11:00 PM, final renders open |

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
