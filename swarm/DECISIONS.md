# Decisions log

One line per non-obvious choice, with the reason. Newest at the bottom.

## Process
- D01 Merged roles for the design wave into 7 agents (Lore; Mechanics; Classes+Constellation; Skills; Items; Enemies+Levels; Art+UI+Audio). Fewer hand-offs, same coverage.
- D02 Wrote design/CANON.md before the design wave to fix zone ids, boss, class ids and terms so parallel agents agree.
- D03 Cloud container has no Unity and download.blender.org is blocked. Engine-free systems are built as a plain C# library (`Core/`, netstandard2.1, C# 9) with xUnit tests runnable in the cloud; Unity work moves to Ian's Windows PC. Unity consumes the same source via an asmdef.
- D04 Git repo: github.com/ijlogan1999/arpg, branch main.

## Controls
- D10 WASD moves, so skill keys are LMB, RMB, Q, E, R, F (6 Rite slots). Class signature action moves to T. All rebindable. (Prompt said Q/W/E/R; W conflicts with WASD.)
- D11 Gamepad support deferred (nice-to-have per prompt).

## Mechanics
- D20 No player accuracy; player hits always land. Enemy attacks roll against player Evasion with an anti-streak counter.
- D21 Ward (energy-shield layer) kept for INT gear; Items has Ward bases.
- D22 No stamina; dodge uses a 0.5 s cooldown.
- D23 Act I death costs 0% XP (tutorial act); table 0/5/10% per act for later.
- D24 Block exists (shields and passives), cap 50%.
- D25 Sanity tonic is "Laudanum" (period-accurate; Items' Laudanum base).
- D26 Breakdown kept at 3 s with no control, but enemies deal 50% less damage to the player during it, so it is a scare rather than a death sentence.
- D27 Unseen enemies don't fade while in combat with the player; they fade only after 5 s out of combat with sanity above their threshold. Prevents losing loot mid-kill.
- D28 Attribute growth per level is +3 primary / +1 others (Classes owns it), overriding Mechanics' 2/0.5 suggestion.
- D29 Sanity-state loot rarity bonus accepted: Unsettled +5%, Fractured +15%, Mad +30% item rarity.
- D30 Freeze and shock are player-inflicted only in Act I; enemy-side variants come with later acts. Keeps Act I enemy kit readable.

## Skills
- D40 Rite level equals character level (cap 20), plus gear bonuses; Rites gain no XP. Simpler saves and UI.
- D41 Rites are class-locked; Glyphs are shared. No gear sockets: 6 Rite slots, 3 Glyph sockets each, all open from level 1.
- D42 The hub vendor sells every Rite the player's level allows, so no Rite depends on luck.
- D43 Gun Rites draw from the equipped firearm; the Rite chooses which gun model is shown. No weapon-swap system.

## Items
- D50 82 base types; one ground mesh per item class (~22) to save art time.
- D51 Identification kept in light form: only rares and uniques drop unidentified.
- D52 Currency is dollars ($).
- D53 Rifles accepted (5 chambers, 1.4 s reload). Walking canes one-handed only.
- D54 Unique names: Lore's names and flavor merged onto Items' stat blocks (see Assets/Data/uniques.json).

## Classes
- D60 Weapons limited by attribute requirements, not class. Gun reload/chambers apply to everyone; Inscribed Rounds and dodge-reload are Gunfighter-only.
- D61 Respec free in town for this slice.
- D62 Other classes' start nodes can't be taken or passed through.

## Enemies and levels
- D70 Wreck-Captain elite named Skipper Amos Teague.
- D71 Elites tuned for 45–80 s fights (scripted phases), longer than the generic 20–30 s target.
- D72 Main quests grant 15% of a level's XP, side quests 10%.

## UI
- D80 UI Toolkit (text-based UXML/USS) over uGUI.
- D81 Pause on Pause, Settings, Constellation, Rites, Character, Journal, Lore reader, hub dialogue; not on inventory, stash, vendor or map.

## Engine
- D90 Target Unity 6.3 LTS (supported to Dec 2027; 6.0 LTS support ended Oct 2026) with HDRP. Unity's 2026 render-pipeline strategy puts HDRP in maintenance (no new features) and prioritises URP; HDRP still gives the realistic look the vision requires and is supported through 6.x, so we keep it. Gameplay code stays render-pipeline-agnostic so a URP port stays possible.
- D91 .NET 8 SDK (apt) used in the cloud to compile/test `Core/` as netstandard2.1 / C# 9, matching Unity's language level.

## Data normalisation (from design/DATA_NOTES.md, DN01–DN30)
- D100 See design/DATA_NOTES.md for 30 data-level decisions (unique name mapping, loot-table ownership, tonic slots = 2, Tab = map, etc.). Assets/Data/*.json is the source of truth; tools/data_build/ is the one-time builder kept for reference only.

## Core architecture
- D110 Data model classes are generated from Assets/Data/_schemas by tools/codegen/gen_data_models.py; the C# loader enforces shape, enums, ids and references; validate_data.py stays the full check.
- D111 Core uses double for all numbers; RNG is PCG32 with a forked stream per system.
- D112 Sanity threshold bonuses are conditional modifiers switched by sanity_is_<state> conditions.
- D113 Override modifiers: highest priority wins, tie → smaller value (MECHANICS 1.1), not "last wins".
- D114 Enemy physical resistance maps to physical_damage_reduction_pct. Enemy armour and ailment-threshold multipliers default to 1 until the data gains those fields.
- D115 Player base Life comes from classes.json (per class), not constants.player_base.
- D116 Windows build output goes to Builds/Windows/ (not Build/, which collides with build/ on Windows).

## Integration fixes
- D120 Enemy `horror_rating` range is 0–6 (regulars 0–3, elites/mini-bosses/bosses up to 6); cap in `constants.sanity.drains.horror_sight.rating_max`, schema max 6, SanitySystem clamps to it.
- D121 Every enemy attack has data `tags` (exactly one of attack/spell + melee/projectile/area); `Monster.BuildAttackSpec` and `CombatSimulator` use them unless overridden, so spells and ground effects are not evadable.
- D122 Flat-chance ailments (bleed) must carry `ailment_chance_pct` (validator); the five untagged elite/boss bleed attacks use 25 %. Threshold ailments (burn/dread) and chill keep their chance from damage.
- D123 Tuning numbers moved out of code: hallucination magic chance and ref_player_dps (constants), Wrong Angles/Brace numbers (`constants.movement.dodge.blink/.brace`), pricing/identify/reagent stock (vendors.json), gold formula (loot_tables `rules.gold`), Rite drop slack/unowned weight (rites `acquisition`), Hue reforge 4–6 (`outcomes[].affix_count`), Phosphor light pool (`inscriptions[].light_pool`).
- D124 New stat `rite_level_add` (character scope); `RitePanel.RiteLevel` reads it from the owner's stats (bound by SkillRuntime), replacing the `GearRiteLevelBonus` property.
- D125 Quest objectives are data-driven (`type`, `target`, `count`, optional `zone`, `flags_on_complete`, `alternative`); haven fact flags come from `havens[].flags_on_lit`; the hard-coded `ObjectiveBindings.Act1` table is gone. Exit `unlock` is structured `{flag}` or `{quest, state}`.
- D126 Class action key is T everywhere (CLASSES.md, SKILLS.md), confirming D10; classes.json already binds `class_action`.
- D127 Lore slots may be marked `spare` (intentionally empty): validator reports them as info. `lore_rumrunner_manifest` is placed in new slot `lore_z02b_02` (causeway wreck).
- D128 Base Rite and Glyph drop chances halved (act boss stays 100 %): Act I sim now averages ~6.8 Rites and ~8.0 Glyphs per run (was ~12 each) against a 9-Rite class pool.
- D129 New skill tag `firearm` on hits of Rites with `requires_weapon: firearm`; `rolled_mod.tags_required` lets item mods apply only to tagged hits; bandolier "to Firearm Attacks" implicits use it.
- D130 Boss-death dialogue is a sequence: the class line plays, then `line_crane_030` (end) always sets `flag_crane_dead` / `flag_fragment_silenced`.
- D131 Nell Greeley (unique_named) has a fixed monster_level 5 (z02 range 3–6).
- D132 MECHANICS 5.6 updated to D27 (Unseen fade 5 s out of combat, never mid-fight); MECHANICS 8 defers Tonic numbers to tonics.json.
- D133 `affix_all_attributes` grants str, dex and int (same roll); validator checks same_roll tiers share one range.
- D134 Ownership: Constellation allocation, Quests, Dialogue and World belong to the Progression Programmer (docs/ARCHITECTURE.md).

## GDD rulings (design/GDD.md §5)
- D140 (GDD-R2) A Rite/action whose sanity cost >= current sanity can't be used; skills never cause Breakdown on their own. constants.json text aligned.
- D141 (GDD-R1) Left-click on an interactable (NPC, item, door, chest) interacts; otherwise it fires Rite slot 1.
- D142 (GDD-R3) Boss phase names shown to players: The Sermon / The Mouth Opens / Low Tide.
- D143 (GDD-R4) Boss TTK 150–240 s is damage time; 180–270 s is clock time including transitions.
- D144 (GDD-R5) Assets/Data/dialogue is authoritative; design/dialogue is the original draft. VO export reads Assets/Data/dialogue.
- D145 (GDD-R6) Tom Greeley stands on the hotel front steps.
- D146 (GDD-R7) Hub lighting: dusk that darkens after each main quest (LEVELS), not permanent night.
- D147 (GDD-R8) No +1 max tonic charge from quest_m03 in the slice.
- D150 3D assets are generated in the cloud with Blender 5.3.1 as a Python module (bpy from PyPI); Ian's Blender 5 on the PC can open and re-run the same scripts. Asset scripts live in tools/blender/ and are the source of truth; exported FBX go to Assets/Art/.
- D160 (AI) Core/AI (`DrownedStar.Core.AI`) is engine-free. `AiDirector.Tick(dt)` returns intents, telegraphs, attack requests and events. The Unity layer moves NavMeshAgents, draws decals and resolves hits through the DamagePipeline. Every damaging hit has a telegraph with the same `Sequence`, emitted exactly one fill earlier; continuous effects (lamp beam, moth engulf) reuse the sequence of their warning telegraph.
- D161 (AI) enemies.json gains Core/AI fields: `ai` (required), `attacks[].telegraphs`/`use`/`follow_up`/`leaves_hazard`/`hit_interval_s`/`min_range_m`/`weight`/`sanity_loss_on_hit`, phase `water_level`/`attack_speed_pct`/`ambient_sanity_per_s`/`rooted`/`transition_s`, `add_waves`, `encounter_params`, and new `unseen_rules` fields. They are documented in DATA_SCHEMA.md and checked by the validator. Free-text `telegraph` stays as the designer description.
- D162 (AI) `Monster.Invulnerable` (settable, drives `IsInvulnerable`) and `Monster.ResetStaggerBuildup()` were added for boss transitions. During a transition, life is held at the phase threshold, so phases cannot be skipped.
- D163 (AI) Values not given in ENEMIES.md: Orchard-Father P1 leash is 6 m from the well. The lamp beam does not hurt the captain within 2 m of the lens. The P1 tide rise to w1 takes 2 s. While the Star Notices is active, Crane has +30% damage taken for its wind-up + 1 s.

## Unity foundation and grey-box
- D180 Unity 6000.3.29f1, HDRP 17.3.0, Input System only (old input off), Cinemachine 3.1.5, AI Navigation 2.0.16. Everything Unity generates for the project can be rebuilt by batch commands (swarm/ENVIRONMENT.md).
- D181 Characters and shared clips copy the avatar of `humanoid_base.fbx`. Creatures share the bone names but not the proportions, so each gets its own avatar; `ArtPipeline` writes their bone map explicitly, because Unity's guess fails on boss phases with extra limbs.
- D182 All art uses HDRP/Lit or HDRP/Unlit for now. Fabric, skin (SSS) and Hue shaders from ART_DIRECTION come with the VFX/shader task.
- D183 Camera numbers come from `constants.camera` (22 m), as GDD 4.2 says, not the 16 m in ART_DIRECTION.
- D184 `Assets/Scripts/Game`: rules stay in Core. `GameSession` (plain class) wires the systems, `GameBootstrap` ticks them in the ARCHITECTURE 3.6 order, views only report positions and show state.
- D185 Actors use the built-in "Ignore Raycast" layer so bodies never block sight lines or projectiles.
- D186 Grey-box gaps, each logged or visibly a placeholder: only projectile, area and melee-arc Rites have views; no attack, hit or death animations (dead enemies tip over); D141 click-to-interact, Tonics, class action, zoom and look-ahead are not wired yet.
- D187 From Ian's first playtest: the last 40 % of every Rite's use time (minimum 0.12 s, at most the recovery) is a move window, so holding move and fire steps between shots. The rate of fire is unchanged. It replaces "movement can cancel recovery after 50 %" in MECHANICS 6.1; cancelling recovery with a different Rite is still not wired.
- D188 `ProjectSetup` runs the non-ray-tracing checks of HDRP's own wizard by reflection and fails if one stays red, so settings such as Lightmap Encoding = High survive a rebuild.
- D189 `SkillHitBuilder` hands the pipeline finished base damage (`HitSpec.BasePrepared`). Before, weapon effectiveness and Hymn from Below's conversion were applied twice, so 35 % pellets hit for about 12 % and 180 % slams for 324 %. Tests: `SkillPipelineIntegrationTests`.
- D190 Rites are played by Core (`Core/Session/RiteExecutor`), not by Unity: Unity only answers wall and walkable-ground questions (`ISkillWorld`) and draws `RiteObject`s. Every Rite therefore runs in `dotnet test`. `GameSession` and `EnemyAttackScheduler` moved to Core for the same reason.
- D191 Enemies turn on a servitor that is within 4 m and nearer than the player, checked every second; bosses never do. Taunts do not work on bosses. Tolling Bell's `affects: normal_magic` limits its taunt only, not its other effects.
- D192 Ground damage scales with `damage_over_time_pct` and the damage stats of its tags, never crits and adds no flat damage. Overlapping zones of one Rite do not stack (strongest counts). Chilling ground slows by 15 %.
- D193 Threshold Ward adds its amount to maximum Ward while it lasts. Its nova fires only when damage empties the Ward, not when time runs out.
- D194 D141 in practice: clicking a drop walks to it and picks it up; any movement key, dodge or Rite cancels. The click does not fire slot 1.
- D195 Test aids in the grey-box HUD until the real UI exists: start again as any class at level 2 or 14, and click a Rite to swap it for the next known one. D186 is closed except for attack, hit and death animations and the occluder fade.
- D196 From Ian's playtest ("they all feel about the same"): every class has its own rhythm in `classes.json` `feel` (wind-up, move window, acceleration, dodge, hit stop, shake) and its own basic Rite timing. Scholar slow and floaty, Gunfighter quick and mobile, Zealot heavy and close. Damage per second of the basic attack stays within 3 % of before (`ClassRhythmTests`). Shoot, step, shoot, step stays for all three. Table in MECHANICS 6.1.
- D197 `move_speed_mps` of the classes was ignored and everyone ran at 5.0; it is used now (4.8 / 5.5 / 4.6).
- D198 No Animator Controllers. `ActorAnimator` plays clips from one `ClipLibrary` asset (built by the art pipeline) with Playables. Every action clip is 1 s long with the strike at 0.5; the rules own the time, so clip and damage always agree at any attack speed. A clip named after a class replaces the shared one.
- D199 Enemies: `anim_set` (human, drowned, own) and `anim` per attack in `enemies.json`; the validator checks that every named clip exists.
- D200 Class widget in the HUD: ink pips, cylinder (Inscribed rounds in the Hue, arc while reloading), ring of ten candles with the Testify mark at 60. Pages circling the Scholar grow as Sanity falls; flames circle the Zealot per 20 Fervour. Shapes are placeholders until the VFX step.
- D201 No hand model yet for: bottle, dynamite, flask, handbell, spectral anchor. The Rite plays with an empty hand or the equipped weapon.
- D202 `GameSession` owns quests, world state, dialogue, the passive tree, the shop and `Save()`/`Load()`. `SaveStore` keeps one file per character, one stash shared by all characters and the settings; the version before stays as `.bak` and is used when the newest file cannot be read.
- D203 The shop rolls its stock when the character's level changed since the last visit. Vendor items are identified. Buyback holds the last 12 sales at the price paid and is not saved.
- D204 All screens are built in C# with USS classes (`Assets/UI/Theme/Theme.uss`), no UXML. Frames, orbs, icons and stars are drawn with Painter2D, so no picture files are needed. UI holds no rules: item moves go through `GameSession.Items`.
- D205 The world stops for Pause, Settings, Constellation, Journal, papers and talks in a safe place. It keeps running for the inventory, stash, shop, Rites and character sheet. UI_SPEC wanted Rites and Character to pause too; they sit beside the fight like the inventory, and Rites are locked in combat anyway.
- D206 The Constellation plans first: a click marks the way in amber, Apply spends the points. Points can be taken back by right click in town (D61) and anywhere in the test level, which belongs to no zone.
- D207 `classes.json` has `backstory` and `playstyle` for the creation screen (short forms of CLASSES.md); `name_lists.json` has `hero_first` and `hero_last` for random names.
- D208 A new key that another action uses swaps the two actions' keys. Key chords (Ctrl+X) cannot be changed yet.
- D209 `GameLaunch` says who enters a scene (menu, test level, tests). The character is saved every 120 s and on save-and-quit; the test level writes a file only when the player asks for it. Tests write to `Logs/test_saves`, never to the player's folder.
- D210 Default Unity font until Ian agrees to download the fonts UI_SPEC names (free, OFL licence). Not built yet: minimap, map and waypoint pages (they need zones, step 4), graphics quality presets, credits, combat log.
- D211 A zone scene holds only land, props, light, NavMesh, camera and UI. Packs, chests, people, exits, waypoints and havens are placed at run time from `zones.json` (`ZoneRuntime`), so a position has one source. `ZoneBuilder.BuildAll` rebuilds the scenes.
- D212 Submaps of a zone share one scene, 400 m apart along z.
- D213 z01 light: exposure 7.1 instead of EV 9 and the sun at 24 degrees instead of 4. With the ART_DIRECTION values the whole cutting was black.
- D214 Land in front of the player (as the camera sees it) stays low, and tall set pieces are not drawn while they cover the player.
- D215 People without a model of their own (Marsh, Greeley, Lowe, both Coffins, Ada) borrow a townsfolk body. The gibbet is a telegraph pole for now.
- D216 A new character starts in z01 with the opening letter; the grey-box scene stays for tests.
- D217 Quest rewards: items roll at the player's level and come identified; a full bag drops them at the player's feet. "Pick one" rewards wait in the save until chosen and offer different kinds of item. Permanent bonuses are not saved, they follow from the finished quests.
- D218 Buildings have no roofs. A wall between the camera and a place to walk is cut at waist height, all others are 4 m (LEVELS 7).
- D219 z00 light: moon 22 lux instead of 0.6 and lamps about seven times stronger than first set from the recipe, exposure fixed at 3.5 instead of automatic. The recipe's values left the town black.
- D220 Furniture (counters, tables, shelves, rugs) is made of boxes with kit materials; the kit has none.
- D221 Arms "go crazy" while moving (Ian's playtest). Cause: the pose solver bent the elbows with the wrong sign, so every humanoid clip had both arm bones rolled by 180 degrees. Unity cannot tell +180 from -180, so blending clips threw the arms round. Fixed in `bodyik.py`, all 73 clips baked again. In tucks and deep bows hands are now placed relative to the chest. Starting and stopping blend over 0.16 s instead of two frames. Held things ignore the extra turn of their model file (the revolver lay across the hand). `HumanoidClipTests` checks the arm curves of every clip, `LocomotionTests` measures the arms of each class in the running game.
- D222 Travel: the way one came in is always open. Touching a waystone makes it the place to wake and opens the chart; a click on another known stone travels there. Stairs link the parts of a zone.
- D223 Bosses stand in their arena on every visit and heal when the player dies, but introduce themselves only once per visit. First kills are remembered per character. A quest item drops as long as a quest still needs it.
- D224 Passing remarks and boss barks are subtitles at the bottom; remarks keep 25 s apart, boss barks 18 s. Nell and Eben can be met peacefully while their quest is active; naming them hands over their item.
- D225 The zone scenes can be played on their own from the editor; the town then starts at level 1.
- D226 z02 and z02b light again set brighter than the recipe (D219). The gallery stands beside the tower on the map and is reached by the stairs. Rooms are filled with strewn gear by a fixed seed.
- D227 Ground hazards (`GameSession.Hazards.cs`): burning ground deals 25% of the hit that left it per second as a burn and lingers 0.5 s (`constants.hazards`; the design gives no number). Water, brine and grey patches slow; overlapping slows do not add up. The invulnerable part of a dodge does not protect. The chill of the rare "death puddle" modifier is not applied yet, only its slow.
- D228 Kerosene drums react to any Rite that hits, only while Jonas fights. The explosion does not hurt the player. Three drums stand for one.
- D229 z03 light: "bright, wrong daylight" at EV 7.2 with a greenish sun of 1900 lux. Colour drains within 14 m of the well completely and fades back over 42 m. 'o' cells are fenced plots, low enough to see over.
- D230 Trees vanish while they hide the player, like other tall pieces. HUD text on the world has a soft dark backing. Notices move below a boss's life bar.
- D231 The tide-door to the undercroft needs the Sexton's Key (`stairs[].needs_flag` and `locked_text` in zones.json).
- D232 Braziers: stand still 1.5 s next to one to light it (`brazier_relight_s`); they burn before a fight and only react while a boss has put them out. The Tide-Bishop will use the same code.
- D233 Salt barrels break once per fight, by any Rite that hits; the salt lies across the line from the barrel to the Deacon, blocks him for 4 s and slows his helpers by 50%. They stand again when he comes back.
- D234 A boss's helpers have fixed places in the arena (`ArenaPoint` "add:<tag or enemy id>"), so the chanting Hearers kneel in the niches.
- D235 Underground submaps get half the moon, one stop less sky and a warm light around the player (15 m); Lights Out shrinks it to the Deacon's 4 m circle. The grass texture has small bare spots instead of one big one, which showed the tiling.
- D236 From Ian's playtest ("cant figure out where to go after i get to the waystone"): `ObjectiveGuide` in Core finds the place of every objective from the data and the way to it across zones and stairs, closed ways last. HUD arrow, tracker, minimap and map all use it. The arrow hides during boss fights, within 2.5 m, and by the setting "Arrow to the current goal".
- D237 Between two main quests the tracker and the arrow lead to whoever has the next one.
- D238 Every exit and stair has a lantern with a light and shows its name within 24 m, with the reason when it is closed ("Closed until you finish ..."). The same words appear when it is tried.
- D239 Minimap (210 px, top right, = and - zoom) and area map (Tab or M, wheel zooms) are drawn from the zone grid, turned like the camera. Ground is revealed within 20 m and saved; the town is known from the start. Enemies are not shown (UI_SPEC 4.10).
- D240 Professor Voss had no place in zones.json, so the farm quest could not be finished. She stands in the Merrimack camp in the barn, as LEVELS.md says.
- D241 Star-Cistern: the effects of the water levels are numbers in enemies.json (`speed_pct`, `lightning_taken_pct`, `drift_mps`, `life_loss_pct_per_s`, `no_iframes`) and work once the water has reached the level, off the dais, inside `arena_radius_m`. New stat `lightning_damage_taken_pct`.
- D242 The dais is drawn 0.28 m high instead of 1.2 m so bodies can walk onto it, and the water is drawn at 0.4 of its depth so it stays below the top. The rules use the real depths.
- D243 The Tide-Bishop speaks when the player comes within `talk_radius_m`; the fight starts after it. After a death he fights at once. The door shuts once the player is inside and opens when either of them dies.
- D244 The sea after the kill spreads from the dais at 3 m/s for the 20 s of the data and then stops: the stair is about 230 m of walking away, so 20 s cannot be a limit for the whole way. It never kills. The last scene plays at the stair, and the character then stands in Marrow Harbor.
- D245 Random packs stay 20 m away from every part of a boss's arena.
- D246 Ian's playtest ("the map either felt too empty or too big"): the layouts stay, the walks are filled. `tools/pacing/pacing.py` walks the main route and the side branches of every zone over the map at 5 m/s and measures the seconds between two moments (pack within 12 m; chest, paper, person, lamp, crates, way out within 7 m). Goal: about 6 s at most on the main route, about 8 s on side branches.
- D247 `tools/pacing/fill.py` closes the gaps in zones.json and can be run again: small packs of 1-4 monsters (`small`, ids with `_f`), crates (`breakables`) and a few footlockers. No wall rats among them in z01. Random packs keep 20 m from big packs and 12 m from small ones.
- D248 Quiet on purpose: the stair before the Wreck-Captain, the last rows before the Orchard-Father, the Lady Chapel, the old chapel before the Deacon, the door of the Tide-Bishop (QUIET in pacing.py). No room was found for: z03 main route at (159, 35) and (220, 86), 6.8 s; z01 culvert 8.8 s; z04 graveyard 10.7 s.
- D249 Some small packs walk about (`roam_m`): the whole pack gets a new home within that distance every 9-14 s until it sees the player.
- D250 Travel speed: +25 % when no fight is on and +45 % in town (constants `movement.travel`), on top of the class speed. A fight is on for 5 s after the last hit, or while an enemy that is after the player is within `combat_state.enemy_radius_m` (20 m, as the rule always said; before, one anywhere in the zone counted).
- D251 XP: ordinary kills give a share per zone (`kill_xp_pct`: z01 60, z02 92, z03 88, z04 76, z05 97, others 100; bosses always 100), so the level curve is the one from before: about 14.0 to 14.3 before the last boss for all three classes. Drop chances are unchanged: the loot simulation now counts monsters, crates and chests from zones.json and gives about 251 items per act, below the 294 of the design.
- D252 Crates break on any hit of the player and drop `chest_crate` loot. They are not saved: they stand again when the zone is loaded again.
- D253 Sound: all 395 events of AUDIO.md live in `sounds.json` (group, volume, distance, takes, limits). The 1,026 clips are made by `tools/audio/synth.py`, not recorded and not downloaded, so there is no licence question. They are placeholders: they were measured (`tools/audio/check.py`: silence, clicks, loop seams), but nobody has judged them by ear.
- D254 Volume rules (sliders, ducking, what a low mind hears, music layers by threat) are Core code with tests; Unity only plays. Automated tests run with the volume at zero.
- D255 Effects are particle systems from one pool plus hand-written HDRP shaders (`Assets/Shaders`), not VFX Graph and Shader Graph: they can be written, reviewed and rebuilt as text. All pictures come from `tools/vfx/atlas.py`.
- D256 Marks on the ground: enemy marks fill from the edge (circles) or from the attacker (cones, strips) and are full when they strike. Eldritch marks have the Hue and hatching. The player's own areas are bone white at 60 % strength and never use the eldritch pattern, so that a hatched area always means danger.
- D257 The Hue (ART 1.2): the cycle runs in OKLab in `Hue.hlsl`; Hue things ignore fog and their light is violet. The local colour split at Hue surfaces (ART 1.2, point 3) is not made; colours only split when Sanity is low.
- D258 Wetness is done with puddle decals per zone (`ZoneLook.Puddles`), rain at the lighthouse and the smoothness of the materials. There is no wetness input in every material (ART 4.2), and no drip streaks.
- D259 Low Sanity picture (vignette, colour split, grain, swell, a flash of the Hue every 20-40 s when Mad) follows `sanity.distortion_levels`. The middle of the screen stays clear. The distortion slider scales it down to nothing, and "reduce flashing" removes the flashes. The game registers it with HDRP at run time, because HDRP drops it from its settings file when the editor starts.
- D260 Loot lies as the weapon itself or as a wrapped parcel with a string in the colour of its rarity; magic and better have a beam of light that is taller the rarer the item is.
- D261 The filling of a ground mark gets fainter the wider the mark is (full up to 4 m), its rim does not: several 15 m marks of the Tide-Bishop lie over each other and hid the arena. Impact rings are drawn up to 6 m.
- D262 Poses blend between standing and running in 0.2 s instead of 0.16 s: the Gunfighter's left arm jerked on the first step in one of the test runs. Movement speed is unchanged.
- D263 Rats at levels 1-2 (Ian's playtest: harder than they should be). `BotRunTests` plays a zone with real input and logs every fight. In z01, three rounds per class, a fight with a rat nest cost the Scholar 49 % of life on average, the Gunfighter 3 % and the Zealot 4 %: the Scholar has no area attack yet. z01 now uses `pk_rat_crack_small` (6-9 rats instead of 12-18): Scholar 9 %, Gunfighter 7 %, Zealot 4 %. Later zones keep the full nest.
- D264 The later zones were measured with `BotRunTests` (real input, magic gear of the zone's level, points spent only from the later runs on). z02 and z03: no deaths with any class. In z04 and z05 the Hearer's Drowning Word was by far the largest source of damage: range 18 to 15 m, cooldown 2.5 to 4 s. z05 also has 6 random packs instead of 10, and its kneeling Hearers come in twos and threes instead of threes to fives; `kill_xp_pct` there went from 97 to 110 so that the boss is still met at about level 14.
- D265 Fervour gives +4 % melee damage (was +2 %) and 2 % less damage taken per 10. From z03 on the Zealot needed about twice as long per kill as the others. z04: 2 deaths in three runs before, none after. z05, six runs each: 20 deaths before, 11 after; single runs overlap (1-5 against 1-4), so the gain there is likely, not proven. Basic attack damage per second rises by about 15 %, on purpose (the rule of D196 that it stays the same no longer holds for the Zealot).
- D266 Limits of these numbers: the bot is not a person. It wears only generated magic gear, does not aim to dodge projectiles, and does not play combos well. Bosses were not measured by it. The Zealot in z05 is still the hardest pairing (about 2 deaths per run; Gunfighter and Scholar about 1).
- D267 Windows version: `WindowsBuild.Build` (Mono, no code stripping) copies `Assets/Data` without the schemas next to the program, because the game reads its JSON at run time, and always includes the low-Sanity shader, which is only found by name. `-tour <folder>` lets a finished build visit every area, write errors and frame rates and end; it uses its own save folder. Builds are not in git.
- D268 Hearers' hymn: several singers no longer add up (one hymn counts), and bosses get neither its healing nor the Tide Ward. Before, six Hearers healed the Tide-Bishop by up to 6 % of his life per second and nobody could win.
- D269 Rat nests: a hole takes 2 hits (at most one per 0.2 s) and closes; the rats still inside are gone, and closing gives the XP of 2 rats. The hole is placed at run time at the nearest wall within 8 m of the pack.
- D270 "Perfect reload" has no mechanic of its own in the rules. Its sound plays when the Gunfighter's dodge puts rounds into the cylinder, which is the one skilful reload there is.
- D271 Monster rarity is shown by a coloured edge (magic pale blue, rare dirty yellow, unique green) and by size (+5 %, +12 %), not by new models.
- D272 Combat log on L (14 lines, no ticks of damage over time), F12 saves a picture to the `Screenshots` folder beside the saves, Ctrl+H hides the display. Two-key combinations cannot be changed in Settings.
- D273 A new phase of any boss now refills tonics by 20 charges (`tonics.boss_phase_change_charges`, was 10). The rule was in the data and in MECHANICS section 8 from the start, but nothing called it.
- D274 Bosses measured with `BossRunTests` (real input, level 7 / 9 / 11 / 14, generated magic gear, three rounds per class). First run: Wreck-Captain 9/9, Orchard-Father 9/9, Lantern-Deacon 7/9 (Zealot 1/3), Tide-Bishop 0/9. Last run: 35 of 36 won, only one Gunfighter lost to the Tide-Bishop, who had 1 % left. Fight lengths in the last run: Wreck-Captain 17-39 s, Orchard-Father 43-137 s, Lantern-Deacon 70-159 s, Tide-Bishop 113-187 s.
- D275 What changed for the Lantern-Deacon: life 2.0 to 1.6, Lantern Swing 1.1 to 0.8. For the Tide-Bishop: life 1.0 to 0.35, damage 0.9 to 0.45, Benediction of Salt 1.1 to 0.9 and every 12 s instead of 9, Grasp of the Deep 1.0 to 0.7, "Call to Mass" 3 Hearers every 8 s instead of 6 every 4 s, 2 Dockhands instead of 3. Hearers blink every 12 s instead of 8. A tougher Zealot (Fervour) was tried and taken back.
- D276 Part of the Tide-Bishop's losses was the bot, not the game: it did not step aside from bolts, chased far Hearers and never used the Zealot's leap. With the same numbers the Zealot went from 0/3 to 3/3 once it did. The numbers above were set before that was known, so the Tide-Bishop may now be too easy for a person. His fights are shorter than his target (180-270 s), most of the Deacon's are longer than theirs (45-75 s).

## The museum opening (22 December 2026)

- D277 **Ian's idea, their words:** the game starts at the Miskatonic Museum; inside everything is decrepit (breaking stairs, peeling paint, black ooze); the player fights up to a back research room; touching a glowing artifact flips everything back to normal and the people are visible again; that becomes the home base; the artifact gives the magic powers; before it there is only a basic weapon, dropped by someone dying near the entrance.
- D278 **Chosen by the coordinator or by me, not by Ian:** Gallows Cut stays as the second level and is reached by train; Marrow Harbor stays the town of the story's quest givers; one stash for both; museum people are a curator, a shopkeeper and an archivist, and the watchman is alive again after the flip; before the artifact there are no Glyphs, class action, Sanity or passive tree either.
- D279 The ruin and the whole museum are two zones (`z00a_museum_ruin`, `z00m_museum`) with one floor plan. The second scene loads behind the light of the artifact and the player stands on the same spot, so it looks like one place changing. Chosen over two versions in one scene: saves, maps, sound and monsters then work as in every other zone.
- D280 With "reduce flashing" the picture sinks into the dark instead of into white, and the light is a quarter as strong.
- D281 Basic attacks (`rite_basic_shot`, `rite_basic_stab`, `rite_basic_punch`) are used while the first Rite slot is empty, so every class can always attack.
- D282 Until the artifact the display hides Will, Sanity, the class action and Rite slots 2 to 6, and the keys for Rites and the Constellation do nothing.
- D283 The first weapon drops beside the watchman again after loading until it is picked up, so quitting there cannot lose it.
- D284 Characters made before the museum existed count as past the opening and have the museum's waypoint. Nothing else in them changes.
- D285 Penhallow in the museum sells the same stock as Pell (`also_at` in vendors.json), so money and offers do not differ between the two places.
- D286 Polish pass after the coordinator's look at the first pictures (its notes, not Ian's): museum walls are 0.4 m thin; where a wall must stay low for the camera, its cell becomes an alcove with low exhibits behind a rope. This takes the dark wall tops out of the picture and fills the edges of the rooms.
- D287 Ooze that hurts has a thin glowing edge. Ooze without the edge (stains, curtains on the walls) is only for the eye.
- D288 Going up to the broken great stair is a step of the opening quest. Reaching the upper floor completes it too, so nobody can get stuck, also in saves from before the step existed.
- D289 Hints for the first keys show one at a time and only in the opening quest: walk, attack, dodge, tonic, ooze, first Rite, menus. Each goes away when the player has done it.
- D290 The ruin has 14 small groups, 22 groups of crates, 3 chests and 2 papers; the longest stretch with nothing near the main route is 5.8 s (tools/pacing). The last steps to the stone are quiet on purpose.
- D291 Visitors of the whole museum stand and look; they cannot be talked to.
## Skeletons that come to life (22 December 2026)

- D292 **Ian's idea, their words:** "Maybe that last enemy that's an elite, instead of being an elite, it's in a room by itself, and it's like a bigger skeleton come to life. Because I really like the centipede skeleton things. I think it'd be cooler if they looked like exhibits until you got really close to them, and then they started attacking you." The "centipede skeleton things" are taken to be the Lath-Crawlers.
- D293 **Chosen by the coordinator or by me, not by Ian:** waking at 3 m, or when hit from afar; six skeletons that never move among the five that do; the gates; a name and life bar; the same skeletons standing dead in the restored museum; crawlers in other areas still burst from the walls.
- D294 An exhibit shows no life bar, coloured edge, map mark or idle sound, and aim help ignores it. The one tell is bone dust under the living ones.
- D295 The elite of the last room (`z00a_e01`, `rk_museum_guard`) is gone. The Unclassified has its own model, eight clips, twelve sounds and a music layer on dry wood, all made by scripts.
- D296 Blows reach the great skeleton along its whole length (`BodyHalfLength`). Every other monster is still measured from its middle.
- D297 No display cases stand in its room: in the first bot run a Gunfighter stood behind one for ten minutes and neither side could hit the other. The gates also bar the skeleton's own way, so it cannot lunge out.
- D298 Numbers after the bot runs: life 1.0, then 1.3, now 1.5, damage 0.8 to 1.0, sweep every 2.5 s instead of 3.5 and 1.0 s of warning instead of 1.2. Last run, weapon only, three fights per class: 9 of 9 won in 41 to 69 s. As the end of nine full runs through the ruin: 9 of 9 won in 53 to 80 s, 27 to 58 % of the player's life lost.
- D299 The whole ruin takes the bot 3.4 to 4.1 min (2.3 to 3.2 before). The longest quiet stretch on the main route is now 6.7 s, on the way into the great skeleton's room, on purpose.
- D300 After reaching the upper floor, a player who dies in the ruin starts again upstairs instead of at the front door.
## Art direction and the hero model (23 December 2026)

Source: `ARPG_ART_PROMPT.md` (Ian). Numbers D301 to D319 are left free for the Tide Marsh branch.

- D320 `ART_BIBLE.md` decides how things look, `ART_DIRECTION.md` stays for technical rules. One voice needs one file.
- D321 The three classes share one idea, *the exchange*: where Outside gave a person something, something of theirs is missing and the hole shows. It gives every design choice a reason to be there.
- D322 The Occult Scholar is a woman of 52, a dismissed lecturer. A face with a history is rarer in this genre than a handsome one. The game's other models are untouched.
- D323 She wears the covers of the folio as a collar and the folio wears the sleeve she cut off. The outline alone tells what happened, which none of the other eleven did.
- D324 The folio hangs as a girdle book, wrapped and chained, not strapped flat. That is how books were really carried on a belt, and it swings.
- D325 The right coat front is cut off at the hip. The long side stays one uninterrupted blade and the casting side stays free.
- D326 No hat on her. The wide brim is the Gunfighter's outline.
- D327 The Hue runs only from sick green to magenta. The older cyan stop is dropped, because Ian's text names these two.
- D328 Three designs were built fully before one was chosen: Bound, Slung, Gown. The two that lost are kept in `concepts/` with the reason.
- D329 The body starts from Blender Studio's Human Base Meshes, not from MPFB: better hands and feet, and free for commercial use.
- D330 Clothes are drafted as flat pattern pieces by own scripts and draped with Blender's cloth simulation. The flat pieces are also the texture layout, so weave and stitches never stretch.
- D331 No image generator was used. Codex is not installed, so the prompt's fallback applies: free scans plus own procedural textures.
- D332 Concept sheets are ink-and-wash drawings made from the real 3D parts, so what was approved on paper is what gets built.
- D333 Gunfighter and Zealot follow the canon backstories (Montfaucon 1918; Father Crane and the South Boston rings). Sheets only, no models, as asked.
- D334 Result folders are in the project root under the names Ian gave them. The logs stay in `swarm/`, where this project already keeps them.
- D335 The two book covers open in a V and the spine is torn off at half height. Reason: from the game camera head and closed covers melted into one lump.
- D336 **Ian, 2026-12-23: items change how a character looks; classes differ in body and movement (gait, height, build).** This replaces the "signature element" rule in ART_DIRECTION section 6 and the outfit-based class table in the art bible.
- D337 Every worn piece is its own model for the canon slots head, body, hands, feet, belt, main hand, off hand. Under it is a complete body in a plain shirt and trousers. Reason: D336, and taking an item off must never leave a hole.
- D338 One skeleton layout for all classes, each with its own bone lengths; items are cut once and fitted to each body. Coat tails, chain and book bring their own bones. Reason: any class can wear any item (items are limited by stats, not by class).
- D339 The Scholar's changed right arm counts as body: every right sleeve on her ends above the elbow. Reason: it is the first read of the class and where her Hue lives. Open to Ian's veto.
- D340 The hero gets a second set, her starting gear from `classes.json` (tweed jacket, worn oxfords, satchel strap), to prove the swapping in the test scene.
- D341 Heights as they stand: Gunfighter 1.88 m, Scholar 1.83 m, Zealot 1.64 m. Reason: height is what still shows under any coat, so no two classes share one.
- D342 The covers of the folio are sawn off at the foot and end at ear height. Reason: at full height they hid her head from the front of the game camera.
- D343 The greatcoat is cut level at the hip on the right, with one long blade behind the leg. Reason: closed all round it read as a gown.
- D344 The satchel hangs at the right hip, the folio at the left. Reason: both can be worn together, and she hides the changed arm behind the bag.
- D345 With no boots equipped she wears plain low shoes instead of bare feet. Reason: all shoes share one heel height, so the legs never change length.
- D346 **Ian, 2026-12-23, 9:55 PM: the player chooses the body, the class no longer decides it.** Height, build and gait stay the same for the whole game; what the game does to a person may mark the body, on the same bones. Replaces the class half of D336; items still change the look. Changed in the art bible sections 2, 3, 9, 10, 11, 12.
- D347 D338 and D341 stay valid for bodies instead of classes: one skeleton layout, own bone lengths, own heights. Reason: any body can wear any item in any class.
- D348 The hero is finished as planned, as one of the bodies a player can choose. Her changed right arm is built as its own piece. Reason: Ian has not decided yet whether such a mark is there from the start or comes later, and both must stay possible.
- D349 Movement, Unity stage, skin, hair, texture tools and bone weights are prepared while the shapes are still in review. None of it counts as done before the step in front of it has passed. Reason: the order of the task stays, but the night is used.
- D350 Every item is made of separate skinned pieces ("zones") that it shows or hides by name. Reason: an item can bring its own visible bit of shirt, trousers or strap, and taking it off can never leave a hole.
- D351 Belts and hanging things get one mesh for each surface they can lie on (coat, jacket, shirt). Reason: a belt that fits over a greatcoat would float over a shirt.
- D352 No second, finer cloth simulation. The approved drape is refined smoothly; small folds are sculpted, the weave is a tiling detail map. Reason: a new simulation would change shapes that have already been reviewed.
- D353 Seven texture sheets of 4096 pixels: head, arm and hand, coat, belt and boots, book, plain layer, starting gear. Reason: the task asks for 4K, and items that are worn separately must load separately.
- D354 Own triangle reducer that keeps the borders of the texture layout. Reason: Blender's reducer tears the layout open at the seams.
- D355 Folds are baked point to point through the shared layout instead of by rays; eyelets and stitch holes are decals; the baked shadow comes from the same item only. Reason: rays hit the wrong layer where cloth lies on cloth, and an item must look right when its neighbour is taken off.
- D356 The covers stand behind the nape and lean outwards like an open book, the left one nearly whole, the right one broken at the spine. Reason: five reviewers in a row did not see a book in them from the game camera.
- D357 The coat's back is closed to the seat and opens below it; the right half is one blade that turns and curves back, the left half hangs in pipes. Reason: shut to the knee it clung to the seat and hid the free leg.
- D358 The covers are lined with combed paper (oxblood, slate, bone) and the paper is torn back from the break. Reason: veined paper looked like stone or mould in every picture.
- D359 A second button row with one button lost, and one sleeve of the shirt with a real buttoned cuff in all looks. Reason: the coat is an army pattern, and the same shirt must be the same shirt under everything.
- D360 The pen nib is the fingernail itself, grown long and split, not a metal tip. Reason: the arm is body, not equipment, and a black claw is what every monster has.
- D361 The changed arm is 3 cm longer than the other and has a real elbow with bone, hollow and tendon. Reason: longer reads as wrong only when the joint in it reads as right.
- D362 The glove is a size too big, its fingertips empty and blunt, and it goes over the shirt cuff. Reason: a tight grey glove looked like a dead hand.
- D363 The jaw corner sits a finger's width further forward and higher than in the base mesh, brows plucked thin in the fashion of 1912. Reason: both take her away from the ready-made face.
- D364 Trousers narrow at the hip with two pleats a side, sewn down under the belt. In the coat set they are the same trousers tucked into the boots. Reason: she is the narrowest body, and one pair of trousers has to serve all looks.
- D365 The starting jacket: taken in by hand with one tuck at the back, left sleeve turned back once so that its lining shows, right sleeve unpicked at the seam with the needle holes left, fronts cut away, hem slanting. Reason: it was bought for a taller man, and it must not share a shape with the coat.
- D366 No jacket and braces together: the braces are hidden while a jacket is worn. Reason: nobody sees them, and they would push through the cloth.
- D367 The book hangs from a broad gathered neck and is turned by 20 degrees; bands, slips and stubs are uneven. Reason: everything on her was made by hand, by one tired person.
- D368 Walk, run and roll start from Carnegie Mellon motion captures, idle, cast and strike are made by hand on the same skeleton. Reason: that library may be used in games, and nobody has captured a woman hitting someone with a chained book.
- D369 The stage: a wet corner behind a cannery with one gas lamp, night sky and puddles of our own, scans from Poly Haven for stone, brick, wood and iron, fixed exposure, cobbles without a grid. Reason: it is the game's dark wet mood, small enough to be dressed properly.
- D370 Skin: hair side of the vellum outside, flesh side inside; ruled lines run along the forearm; prick rows round wrist and elbow; scraped text only as strokes, never as letters. The Hue shows only between the strands of tendon behind the holes. Reason: this is how a prepared skin is made, and restraint first.
- D371 Hair: the parting and the long lock of the approved figure are kept, one grey streak from above the right eye to the temple, about 9,000 triangles, brows and lashes as cards of their own. Reason: the outline had passed review, so only the substance changes.
- D372 The bone of the chain in the strike: the chain is longer than it looks at rest, the rest lies behind the belt ring and runs out. Reason: the book flies a metre away from her, and a chain cannot stretch.
- D373 Review round 9 of the shapes: body, face, hands, book and starting gear are good enough to go on, the black coat below the belt was not (it read as trousers from behind, the strip behind the right leg was a slat). Reason for going back to the pattern instead of pushing points: cloth that is meant to be wide has to be cut wide, or its weave gets stretched.
- D374 Skirt of the coat: cut and hung from one formula that is used for the paper pattern and for the final shape. Straight line from the seat outwards, two folds of ten centimetres on her left, left half lapped over the right from mid-thigh, hem as wide as the shoulders. Reason: it is the outline of the approved drawing, and it gives the belt a narrow waist to stand against.
- D375 Right half of the back: swings out past the leg and ends in one point; its lining is visible from the front. Reason: this was the strongest shape of the hem in the drawing.
- D376 The missing coat button holds the turned-back corner of the hem. Reason: a corner that stays open needs something that keeps it open.
- D377 Endpaper of the covers darkened to brown, oxblood and slate; outside leather lighter, with worn tan edges. Reason: the vellum arm has to stay the only large pale shape, and from behind the covers must stand out from the black coat.
- D378 Pen nib on the index finger: straight, two shoulders, breather hole, slit, horn colour up to the ink. Reason: a hooked black point reads as a claw.
- D379 Step 3 (big shapes) passed in review round 10: nothing above minor. Its small faults (tweed shoulders, pleats and hem of the coat's back, covers near her head, torn spine beside the jaw, sheared corner, shoulder straps, trousers over the boots, jaw corners) are corrected on the way into the fine model, because base shapes are cheapest to change there.
- D380 The coat is one of the pieces that never lets a leg through: in crouch, run and roll its cloth stays on its own side of the thigh, in Blender's test pictures and in the game alike. Reason: a leg that cuts through a coat is on the list of automatic fails.
- D381 Trousers come in two halves (seat, legs) that overlap by a finger. Coat and jacket hide the seat, boots hide the legs. Reason: every mix of items has to work without a gap and without hidden triangles.
- D382 Belts, straps, book and satchel are fitted to each set of clothes (plain shirt, tweed jacket, greatcoat) by moving every point as far as the cloth under it is thicker or thinner; buckles, rings and the book stay stiff. Without a belt the book brings its own narrow strap. Reason: items change the look, so all of them have to sit well over all others.
- D383 No clips for starting and stopping. A foot that bears weight stays on its spot, a foot held back too far takes a quick step, and she gathers her feet once she stands. Reason: it works for every speed and direction, two clips would only work for two cases.
- D384 Own tool for the lighter versions (LOD1 to LOD3), because it has to keep the borders between pieces, the seams of the texture and the weights.
- D385 Wool of the coat blacker, trousers slate grey: black and slate must stay two colours at 150 pixels.
- D386 The torn spine of the book bends up and back from the right cover. Reason: standing straight it touched the jaw in every view from the front and hid the outline of her face.
- D387 The pleats at the back of the coat are sewn down by hand under the belt. Reason: the coat was cut for a man; she took in the waist and not the skirt, so all width springs open below the stitches.
- D388 The tweed jacket keeps its old shoulder pads and has no waist. Reason: it was bought for a taller man; the square outline over the thin arm tells it even in black, and it can no longer be mistaken for the coat.
- D389 Cloth that is turned back on itself (cuff of the wrapped book) is two sheets in the game mesh. Reason: one folded sheet shows its back, and backs are not drawn in the game, so there was a hole.
- D390 Grey hair is neutral grey, not beige. Reason: beside dark brown hair beige reads as blond streaks and not as age.
- D391 Wear follows the folds: edges and ridges are rubbed light, valleys keep dirt, and flat cloth stays calm. Reason: clouds of random dirt read as camouflage and take the eye away from hand and face.
- D392 Only the leather of the book is red. Belts, boots, satchel and patches are brown without red. Reason: under the gas lamps every brown turned red and the covers lost their place as the second accent.
- D393 The left sleeve of the coat is set in by a tailor's rule after the drape: a rounded head, an even seam, one long fold at the armpit, three at the elbow. Reason: the draped sleeve had a dozen equal dents and no shoulder.
- D394 Straps are seated in the light mesh by pushing the cloth under them in, never by lifting the strap. Reason: a loaded strap presses into cloth; lifted, it floats.
- D395 The rolled right sleeve is the same crumpled roll in every look. Reason: it is her own shirt, and she rolls it the same way every morning.
- D396 Boots get a sewn cap over the toes, waxed stitches along the welt and dry cracks only where leather bends (ankle, ball of the foot). Reason: without a trace of work they read as rubber.
- D397 The tweed jacket's shoulders are padded, but the sleeve hangs from the edge of the pad. No dents in the body except where a button, the strap or a full pocket pulls. Reason: dents without a cause read as a mistake.
- D398 Skin of head, jaw and neck is shared out along the surface, not by heat. Reason: heat jumps over the slit of the mouth, so the jaw bone moved nothing and the lids moved with the neck.
- D399 Lighter versions keep their open edges longer than their inner faces, and straps are seated again in each of them. Reason: from afar a gap at wrist or ankle is seen before a missing fold.
- D400 What hangs folds over when it meets the ground: the open book covers and the coat's hem know their corners and turn until no corner is below the floor. Reason: in the dodge roll the covers went 16 cm into the ground, and stiff boards that sink look like a mistake while boards that fold look like a book.
- D401 The dodge roll leaves 2 to 3 cm of room for the thick coat. Reason: the body rolls on cloth, not on skin.
- D402 Relief steeper than the light mesh can carry is softened, and thin triangles that lie against their neighbours are turned. Reason: they were the black slots at the torn armhole and the fine black ticks on the face, and they grew in the lighter versions.
- D403 The loop that holds the folio moves exactly as the belt does, over any clothes. Reason: it goes round the belt; one millimetre of difference shows as leather going through leather.
- D404 The two sides of a seam are one edge before anything is made lighter, and no step may turn a triangle against the directions of its own corners. Reason: each side was slimmed for itself and fine see-through slits opened on cheek, forearm and glove.
- D405 The folded rims of collars and cuffs are never cut for the sake of a cleaner triangle. Reason: the first repair of the slits took the corners off the shirt collar and left black notches there.
- D406 The folds of the coat's front are placed by hand after the simulation: four on the right, two on the left, each starting at the top button or standing on the belt, and the cloth swells a little over the belt. Reason: the simulation gave a fan of thin even ridges, and wool as thick as a blanket does not crease like a shirt.
- D407 The grey glove is built from panels: raised overcast seams along both sides of every finger, a set-in thumb, three points on the back, a turned hem and a buttoned slit; hollows between the knuckles are bridged. Reason: with tendons and knuckles showing it read as a swollen bare hand.
- D408 Wool has a fine nap and nothing else, the paper inside the covers is flat with a few long shallow cockles, the calf outside has a fine grain. Reason: all three had lumps of the same size, so relief could not tell the materials apart.
- D409 No line runs right round a finger joint on the inside of the hand; there are short broken creases instead. Reason: the sculpted base had one sharp ring at every joint that looked like tied thread.
- D410 The cloth round the folio is a soft parcel: rounder corners, folds that come down from the tied neck, dents under the chain, one cut lower edge. Reason: it looked like cardboard.
- D411 The shears bit unevenly: bites of 1 to 5 cm, some run into the next. Reason: even teeth looked like a saw.
- D412 The corners of the mouth belong half to the jaw and half to the skull, and the lips part within 17 mm of them. Reason: the skin tore within 2 mm when the mouth opened.
- D413 She has teeth, gums and a tongue: uneven, stained, one upper front tooth chipped on the side her nose is broken to. Reason: the jaw opens in the game, and the same blow did both.
- D414 The tweed jacket is taken in with a pointed dart, sewn by hand in nine uneven stitches, one of them torn out. Reason: the long tuck looked like a strip glued on; a dart is what a person without a tailor sews.
- D415 The left sleeves of both coats are flat on top and carry two diagonal folds that sag underneath. Reason: rolls all round a sleeve make it look inflated.
- D416 Creases in linen are long and smooth, with no fine detail in the line itself. Reason: with detail they looked like peeling plaster.
- D417 The row of even lines above the upper lip is gone, seven soft uneven ones remain in the texture. Reason: evenly spaced they read as a shaved moustache.
- D418 The trouser leg has one real fold behind each knee, breaks once over the left shoe and hardly over the right, and two loose folds under the seat. Reason: many small dents looked like tubes that had been knocked about, and the trousers were bought eleven kilos ago.
- D419 Trouser side seam, slanted pocket mouth and one back pocket exist only in the texture. Reason: they lie flat, and triangles are worth more in the hands and the collar.
- D420 The waistband closes with a buttoned tongue. Reason: a band that simply met itself in front had no closure at all.
- D421 The tweed jacket hangs from its causes: pull folds to the book in the left pocket and from the top button, crossing folds at both sides, slow waves in the hem. Reason: without them it read as a moulded shell.
- D422 Tweed is woven half as coarse (ribs 1.3 mm) and half as deep, and flat where straps rub. Reason: the first weave read as corduroy and hid the folds.
- D423 The torn wood of the book cover ends in short blunt bundles. Reason: long splinters read as thorns.
- D424 The cross strap goes round the bar of its ring and is held by two studs. Reason: every strap must show what holds it.
- D425 The crease across the root of the nose is two short uneven lines, the lines of the face are softer and the pores deeper. Reason: one straight line read as a seam, and only skin shows pores.
- D426 Lead type in the left hem is soft lumps in uneven groups, not one per centimetre. Reason: an even row read as a bar code.
- D427 Every inner side that can be seen has its own surface: the gauze and glue inside the torn spine, the old collar, the jacket's tweed hem and alpaca lining, cuff ends, satchel flap. Reason: the game draws only one side of a sheet, so these places were holes.
- D428 The elbow patch is sewn on by hand with light thread in uneven stitches. Reason: it is her own repair and may be seen.
- D429 The water line on the coat runs level round the hem, and brass is browner. Reason: water stands level, and new brass drew the eye away from the arm.
- D430 The glow in the forearm is about three times stronger in pictures from Blender. Reason: the arm must be the first thing seen, also in the dark mood light.
- D431 The coat's back hangs from the yoke and does not follow the arms fully; the lining follows only the panel it is sewn to; the jacket's skirt gives way to the legs. Reason: the shoulder came through the book cover, the lining through the vent, the thigh through the jacket.
- D432 The trousers leave the waistband at its inner side and only swell out a finger's width below it. Reason: gathered cloth is caught in the seam, and the coarser game mesh no longer cuts through the band.
- D433 Cloth and leather are drawn from both sides in Unity. Reason: where a strap or a hem lifts in motion its back is seen, and that costs less than a second layer of triangles everywhere.
- D434 The threads of the coat's buttons are simpler tubes. Reason: 600 triangles nobody can see put the coat set over its limit of 100,000.
- D435 Under the book covers the coat, waistcoat and shirt do not ride up with the arms at all, and the test pose with raised arms keeps them a little in front of the covers. Reason: boards stand behind her shoulders, nobody could swing the arms through them.
- D436 Skin that lies deep under every shirt is left out of the game mesh (700 triangles). Reason: nobody ever sees it, and with raised arms it came through the cloth.
- D437 The fore edge of the book shows sewn gatherings, a damp line and a thumbed middle. Reason: before it read as a piece of wood.
- D438 The tweed is tobacco brown, no longer ochre, and the ears let less light through. Reason: palette, and amber ears drew the eye from behind.
- D439 In the test scene she turns first and then walks off. Reason: with a quarter turn her legs crossed.
- D440 The wool sleeve round the book shows the sewing bands of the book's back, the chain runs slanted over it, its cut hem hangs unevenly. Reason: seen from behind it read as a flask.
- D441 Three of the hand-sewn pleats at the back have sprung open and run out into the deep folds of the coat. Reason: pleats that all end in a thin line look drawn, not sewn.
- D442 Each knee of the trousers has its own folds, and the right leg breaks on the shoe. Reason: two equal knees give away a copy.
- D443 The shirt collar is as thin as linen with one limp point and creases along the fold, the braces lie flat on shirt and waistband. Reason: before, all edges were as thick as the coat's.
- D444 The tweed is a coarse herringbone with columns of 8 mm. Reason: the fine one read as felt.
- D445 Beside the mouth there is one soft fold on each side and hardly any fine lines. Reason: many thin lines read as cracks, not as age.
- D446 The coat's moving joints start right below the belt (1.11 m instead of 1.00 m). Reason: in a deep crouch the thighs came through the cloth above the old joints.
- D447 Every sheet is drawn from its front only, except paper (takes back the "cloth from both sides" part of D433). Reason: the cloth has an inner side of its own; in tight folds the two showed through each other as black patches.
- D448 The finger angles of the fist are measured on the finished hands, a table for each hand. Reason: with equal angles the bare right hand stayed open while the glove's fingers went into the palm.
- D449 The cross strap ends a centimetre higher. Reason: the brass ring that holds it was hidden, and the strap seemed to end on nothing.
- D450 Cloth gets an inner side wherever twelve test directions could look into it: standing collar, cuffs, cross strap, epaulettes, turned coat corner, lower end of the book parcel, shirt collar, trouser hems, satchel tabs. Paid for with one segment less in the links of the two chains. Reason: since D447 these places were holes.
- D451 The light edge of thin cloth looks sideways, no longer backward. Reason: braces, collars and cuffs had a dark hairline along every edge.
- D452 The pleats step softer into the cloth and their line is read from points half a millimetre apart; the layers of the heels are level. Reason: the pleats were slits with a wavy edge, the heels looked like brickwork.
- D453 The herringbone's relief is half again as strong, and the turned tweed cuff is pressed a millimetre flatter. Reason: under plain light the jacket still read as felt with fat edges.
- D454 In my test pictures only faces that turn to the lamp throw a shadow, like in the game. Reason: inner sides threw black patches on the lighter versions that the game does not show.
- D455 Triangles are saved where nobody looks: the part of the chain that lies behind the belt ring is made of the lighter links of the book's chain, eyeballs have 24 sides instead of 32, soles are one step coarser, and inner sides of cloth only reach as deep as one can look in. Reason: the coat set with hair and eyes has to stay below 100,000 triangles, and none of this shows.
- D456 In the preview renders a surface closer than 3 mm does not colour or darken its neighbour by reflected light. Reason: the game does not compute that either, and in the previews the inner side of thin cloth showed through as pale patches.
- D457 The leather between thumb and index finger of the glove follows the hand more than the two fingers. Reason: it turned inside out in a fist.
- D458 The inner side of thin cloth is cut along the same diagonals as the outer side and lies 2 mm below it away from the edges; the rolled shirt sleeve has no second side, its own roll already is one. Reason: both sides lay in one plane, and the sleeve showed a checkered patch.
- D459 Hair lies in an order: grey locks on top, then thin locks, then clumps, the dense layer at the bottom. Reason: cards that ran through each other cut the white lock into dark squares.
- D460 The paper slips in the folio are narrower, and the long ones curl sideways. Reason: seen from the front they were small diamonds stuck to the page edges.
- D461 Cloth that lies under lapels, pocket flaps, straps' ends and turned corners is not drawn, only kept in the source. Reason: nobody sees it, it cost triangles and poked through when she moved.
- D462 The bones of the coat's skirt also turn about their own length, following the cloth between their neighbours. Reason: in a deep crouch the cloth between two bones folded over and showed dark streaks.
- D463 The coat may bend further where it swings away from the body (40 degrees more at the first joint, up to 105 at the ones below). Reason: with a raised knee it hung in a loop under the thigh instead of lying over it.
- D464 The tweed jacket hangs from the waist, like the coat, not from the hip. Reason: the thigh came through its front in every long stride.
- D465 The pleats of the plain trousers are real folds: two a side, a sharp edge caught in the waistband, open a hand lower, and mesh columns three times as close where they lie. The fly stays flat, the crotch gets two short folds. Reason: review round 5 saw lumps.
- D466 The waistband hangs from its braces: up to 7 mm higher where leather holds it, lower in between; turn-ups are pressed thinner and carry the outer seam. Reason: both looked like rings pushed over a leg.
- D467 The edges of the braces go down into the linen, in the game mesh too, with a wider rib and a raised edge in the weave. Reason: a black hairline ran along one side.
- D468 The tweed jacket has one long slanting fold in front, from the breast pocket to the pocket with the book, and calm cloth beside it. Reason: several soft folds blurred into smears at the size she has in the game.
- D469 The pleats on the back of the coat are folds a finger wide with a sharp edge, a running stitch beside it and three stitches across the end; the seat between them lies smooth. Reason: they read as cords laid on the cloth.
- D470 The left book cover is split straight along the grain, parallel to its outer edge; only the right one keeps the ragged sweep. Reason: torn in the same curve the two read as the stand-up collar of a film vampire.
- D471 What is left of the old coat collar is pressed to two layers of wool, runs out to both shoulders, and its stitches pull the lower edge down. Reason: it was as thick as foam and stood off at the ends.
- D472 The lead type in the left hem are bars of one size, lengthwise, a stitch at both ends of each, uneven gaps. Reason: as small lumps they read as flaking plaster.
- D473 Smaller ones from the same review: both buttons of the empty cuff sit on its turned band, the joints in the heels are hair-thin and uneven, no line on the throat runs all the way round, trouser legs have an inner side up to the calf. In my previews the inner side of cloth no longer darkens cloth closer than 17 mm, because the game does not compute that either.
- D474 Edges in the baked relief may not turn their back to the viewer: where the fine mesh goes on round a corner that the light mesh still shows from the front, the direction stops at a slant. Reason: every strap, cover and cuff had a black hairline.
- D475 Inner sides of cloth take 2.6 times the error of outer sides. Reason: the sewn pleats brought the coat over the limit of 100,000 triangles, and nobody looks at a lining from close up.
- D476 The first joint of both little fingers sits a centimetre further out, at the knuckle, and the finger roots bend within 2.3 cm instead of 5. Reason: it sat inside the palm, so the little finger stood off as an open loop in every fist.
- D477 Coat and jacket keep 4.6 cm of room round the leg instead of 2. Reason: in a wide stride the thigh came up to 2.5 cm through the tweed jacket, now 3 mm at most.
- D478 No fold runs right across a trouser leg behind the knee, each one starts and ends within the cloth. Reason: review round 6 saw "a doll's joint" there.
- D479 The other eleven corrections of that round: boot and shoe tips are domes, the twill has raised diagonal ribs, the bands on the back pull soft folds into the coat, the sleeve head sits lower, the book's chain lies in the groove it has worn, turn-ups were folded by hand and gape in one place, shear cuts are uneven, the upper lip is rounder, the glove is a little too big with folds between the joints, the shirt fills the space under the crossed braces, and whatever is pressed down by a strap takes the cloth round it along.
- D480 The neutral test light gets a weak light from below. Reason: chin, crotch and soles were so black that nobody could judge them.
- D481 Step 4 passed in review round 7: nothing above minor. Its ten minor faults are corrected together with the textures, they do not hold up step 5.
- D482 A leg is a capsule in the middle of its outline, 6.7 cm at the thigh, and each foot has one too. Before, it sat too far in front and too thin, so heels and thighs came through the back of the coat.
- D483 The free edge of the coat's vent has its own chain of bones. Reason: it followed the leg on the other side. In the walk 6 of 3,031 measured points lie inside a leg now, 22 before.
- D484 What hangs beside her body never moves faster than 5 m/s and never changes its way faster than 260 m/s2. Cloth that a leg only brushes slips off sideways instead of being carried in front of it. Reason: the front edge of the coat jumped 19 cm within one frame of the run.
- D485 Skirts keep 40 percent of their hang when the hips tip, instead of 90. Reason: with 90 the thighs came through the jacket in a deep crouch.
