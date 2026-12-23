# LEVELS — Act I zone design, Project Drowned Star

Owner: Level Design agent (combined with Enemies & Bosses). Status: draft for the Lead's reconciliation.
Machine form: `design/data_drafts/zones.json`. It holds every map as `layout_ascii`, every marker with cell and metre coordinates, pack ids, monster levels, the XP assumption and the pacing results.
Canon: `design/CANON.md`. Story beats per zone follow `design/lore/ACT1_STORY.md` §5. Enemy stats: `design/enemies/ENEMIES.md`.

## 1. Act flow

```
 z00a Miskatonic Museum, ruined (1, weapon only) ==the stone==> z00m Miskatonic Museum (home base)
        | evening train (after quest_m00)
 z01 Gallows Cut (1-2)
        |
 z00 MARROW HARBOR (hub) ---------------------------------------------.
   |  wharf stair (after quest_m01)                                   |
   |                                                                  |
 z02 Saltworks Wharf (3-6) --causeway--> z02b Grey Rock Light (5-7, optional, quest_s01)
   |  (return by waypoint)
 z00 --ridge road (after quest_m02)--> z03 Thessaly Farm & Hollow Fields (6-9)  [Orchard-Father]
   |  (return by waypoint)
 z00 --bluff road (after quest_m03)--> z04 St. Brendan-by-the-Sea (9-12)  [Lantern-Deacon]
                                              | cistern stair
                                        z05 The Star-Cistern (12-15)  [Tide-Bishop]
```

- Every zone has at least one waypoint. z02, z03 and z04 have one mid-zone safe haven the player relights. The town's haven is the Lamplight Hotel, the museum's stands in the great hall. z00a, z01, z02b and z05 have no haven (canon).
- The boss respawn point is `wp_cistern_stair` (Lore: Ingersoll holds the stair).
- Gating: hub gates open on quest completion flags (see the hub's exit table). Lore's quest givers are all in or beside the hotel.

## 2. Conventions

- **Grid:** 1 map character = **4 m × 4 m**. North is up. Unity: x = east, z = north, 1 unit = 1 m. `pos_m` = metres from the map's south-west corner (cell centre).
- Walkable space is shown at its real width: a corridor of one `.` is 4 m wide. Minimum player path width is 4 m; combat spaces are at least 12 × 12 m.
- `zones.json` numbers markers by **x (west to east), then y**. Pack ids (`z02_p05`, `z02_e01`), lore slots (`lore_z02_01`) and chest ids follow that order, so they are stable as long as the maps don't move.
- Fixed packs (P/E) are hand-placed set pieces. **Random packs** are added on top at build time (count and pool per zone) so each run differs. This mirrors PoE: authored layout, randomised population.
- **Small packs, crates and footlockers** (ids with `_f` in zones.json, not in the tables below) fill the stretches between them, so that about 6 s at most pass on the main route without something to do (`tools/pacing`, DECISIONS D246 to D248).
- **Monster level** for each fixed pack is interpolated from the zone's range by walking distance from the entrance to the zone's end (boss or exit). z05 trash caps at 14; the boss is 15.

**Legend**

| Char | Meaning |
|---|---|
| ` ` (space) | void: not built (fog, sea horizon) |
| `#` | impassable: cliff, embankment, rock, building wall |
| `.` | walkable ground: dirt, grass, mud, stone floor |
| `:` | walkable road, cobbles, boardwalk, pier deck, stair |
| `=` | rail track (walkable) |
| `,` | shallow water: walkable, -15% move speed, +15% lightning damage taken while standing in it |
| `~` | deep water: impassable |
| `T` | trees / heavy foliage: block movement and line of sight |
| `o` | cover prop (crates, barrels, hay bales, pews, gravestones, drums): blocks movement and projectiles |
| `R` | rail car: blocks movement |
| `+` | door or gate |
| `<` / `>` | zone entrance / zone exit |
| `^` / `v` | stair up / stair down (links submaps or floors) |
| `W` | waypoint |
| `H` | safe haven (lamp) |
| `P` / `E` | fixed pack / rare-led pack |
| `C` | chest |
| `L` | lore pickup (Lore writes the text, by slot id) |
| `Q` | quest objective |
| `B` | boss / mini-boss / elite arena |
| `S` | secret |
| `U` | Unseen spawn point (only active at low Sanity) |
| `1`–`9` | hub NPCs and stash |

## 3. Pacing check

**Target:** Act I in 60–90 min, reaching about level 15 at the boss (cap 15).
**Result:** about **85 min** with the optional Grey Rock Light, **76 min** without. The player reaches the boss at **level 14.0** (13.7 if they skip Grey Rock) and the boss kill takes them to **15**.

**XP model:** the Mechanics curve (`mechanics.json → leveling`, `monster_scaling`):
- `xp_to_next = round_to_5(52 · L² · 1.04^(L−1))`, 78k in total to reach 15.
- Monster XP `= round(5 · L^1.15 · 1.035^(L−1))` × rarity (normal 1, magic 2, rare 5, unique 15, boss 60) × this design's archetype `xp_mult` (for example heifer ×2, rats ×0.15, elites ×1.5–2.5, boss ×2.5).
- The safe level band is ±3, and the critical path stays inside it.
- **Assumption** (not yet specified by Mechanics or Lore): main quests grant 15% of the current level's requirement, side quests 10%.
- Kill counts are averages of pack template sizes. Random packs use the zone's middle level. Magic and rare chances are included.

| Zone | Kills (avg) | XP fixed | XP random | XP boss/elite | Level before boss | Level at exit | Minutes |
|---|---|---|---|---|---|---|---|
| `z01_rail_cut` | 74 | 262 | 100 | 0 | 3.19 | 3.34 | 7 |
| `z02_saltworks` | 156 | 1903 | 1768 | 0 | 6.39 | 6.64 | 16 |
| `z02b_lighthouse` | 42 | 1864 | 1125 | 1305 | 7.67 | 8.16 | 9 |
| `z03_hollow_fields` | 129 | 5122 | 3909 | 2460 | 9.92 | 10.52 | 16 |
| `z04_st_brine` | 202 | 7013 | 6423 | 4762 | 12.05 | 12.72 | 17 |
| `z05_cistern` | 105 | 9650 | 8343 | 27300 | 14.04 | 15 | 14 |

Skipping the optional Grey Rock Light:

| Zone | Level before boss | Level at exit |
|---|---|---|
| `z01_rail_cut` | 3.19 | 3.34 |
| `z02_saltworks` | 6.39 | 6.64 |
| `z03_hollow_fields` | 9.1 | 9.78 |
| `z04_st_brine` | 11.51 | 12.27 |
| `z05_cistern` | 13.68 | 15 |

XP table used (Mechanics `xp_to_next`):

| L | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| to next | 50 | 215 | 505 | 935 | 1520 | 2280 | 3225 | 4380 | 5765 | 7400 | 9315 | 11525 | 14070 | 16970 |

**Reading the check.** About 710 kills in about 75 minutes of combat is roughly 9.5 kills per minute. That is a deliberate PoE2-style pace, below PoE1 speed-clearing. The player leaves every zone 0.2–1.5 levels above its top monster level, so they are never under-levelled on the critical path. The boss's ×150 XP is the "level-up on the kill" moment. If playtests run long, cut random packs first (z04 and z05 have the most).

**Since the museum opening (D277):** the player reaches Gallows Cut at about level 2.4 and leaves it at about 3.5. The Act I simulation ends at about 13.95 before the final boss for all three classes.

## 4. Zones

### 4.0 Miskatonic Museum — `z00a_museum_ruin` and `z00m_museum`

Two zones with one floor plan, 34 × 24 cells and an upper floor of 31 × 19. The maps are in `zones.json`. Front door in the south; great hall with the broken grand stair; antiquities and burial room in the west; corridor and natural history in the north and east; service stair up; landing, long gallery, reading room, the room of the great skeleton (32 × 28 m) and, at the far end, the research room with the stone. In the ruin rubble closes the short way between the great hall and the service stair, so the player walks the whole ring. In the restored museum it is open.

**Skeletons.** Eleven small skeletons stand on round stands in both states of the house. In the ruin five of them are Lath-Crawlers (`exhibit_yaw_deg` in `zones.json`) and six are only bones. Bone dust lies under the living ones: the one thing that tells them apart. The great skeleton stands alone in the last room. Folding gates shut off its two doorways during the fight. No case stands in that room, because a player could stand behind one and be safe.

### 4.1 Gallows Cut — `z01_rail_cut`

- **Id:** `z01_rail_cut`  **Type:** combat  **Monster levels:** 1–2  **Est. time:** 7 min
- **Size:** `z01_rail_cut` 264 m × 80 m (66 × 20 cells of 4 m)

**Purpose.** Second level: the first fights with a Rite. Teaches the dodge against a lunge grab, Tonics, ground telegraphs (spitter), the first rare, and Sanity (the gibbet). Linear with a two-route split (north ridge vs. south marsh) to teach that maps branch.

**Critical path.** Wake in the first carriage (<) -> fight along the stalled train (P1, rats in the brakeman's van P2) -> the derailed coal hopper blocks the track: take the north ridge path (P4, gibbet Q1) or the south marsh culvert (P3) -> signal box: Hollis Marsh dies, surgery key (Q2) -> track resumes east -> rare Tidebound guards the level crossing (E1) -> Gallows Cut waypoint (W) -> road into town (>).

**Map `z01_rail_cut`** (north up, 1 char = 4 m):

```
    0         1         2         3         4         5         6     
    012345678901234567890123456789012345678901234567890123456789012345
 0  ##################################################################
 1  ##################TTTTTT###########TTTTTT#########################
 2  ################.......TT#######....Q.....TT######################
 3  ##############.....S.....#####.....:::.......####.......TT########
 4  #######......TT.........###......:::.....P.....###..........######
 5  #####....C.....P........##.....:::...........####.....L......#####
 6  ####<.RRRRRRRRRRRRRRR.........:::.....######.................E.###
 7  ###...================================RRRRRR===============:::..##
 8  ###...================================RRRRRR===============::W..>#
 9  ####..RRRRRRRRRRRRR.....P....######....Q..###....P.........:::.###
10  #####......L............######..######...##..........######...####
11  ######.........#####...######.....####....######.....#######.#####
12  #######......#######......####.....####.....#####....######..#####
13  #########.....#####...,,,,,,,....P....###.....######.......C.#####
14  ###########..........,,,,,,,,,,,.......####..........####...######
15  #############....S....,,,,,,,,,,,......#####.....######.....######
16  ################.........,,,,,,,..##########.....#######...#######
17  ###################.......,,,,..######################.....#######
18  #####################################################.....########
19  ##################################################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 4,6 | 18.0, 54.0 | from new_game: First carriage of the stalled train |
| > | `exit` | main | 64,8 | 258.0, 46.0 | to z00_marrow_harbor: Road into town |
| W | `wp_gallows_cut` | main | 61,8 | 246.0, 46.0 | wp_gallows_cut (at the level crossing) |
| Q | `z01_q01` | main | 36,2 | 146.0, 70.0 | obj_m01_find_marsh: the ridge gibbet (sanity tutorial, first whisper; optional by route but the objective marker routes north) |
| Q | `z01_q02` | main | 39,9 | 158.0, 42.0 | obj_m01_find_marsh: Hollis Marsh at the signal box (gives Whitcombe's Surgery Key) |
| C | `z01_chest_01` | main | 9,5 | 38.0, 58.0 | chest_common: first carriage luggage rack (tutorial loot, guaranteed weapon for class) |
| C | `z01_chest_02` | main | 59,13 | 238.0, 26.0 | chest_common: crossing keeper's lockbox |
| L | `lore_z01_01` | main | 11,10 | 46.0, 38.0 | Lore agent writes text |
| L | `lore_z01_02` | main | 54,5 | 218.0, 58.0 | Lore agent writes text |
| S | `z01_secret_01` | main | 17,15 | 70.0, 18.0 | Drowned culvert in the south marsh: chest_secret behind collapsed fencing (break 3 boards) |
| S | `z01_secret_02` | main | 19,3 | 78.0, 66.0 | Brakeman's lookout on the north ridge: chest_secret with a Tonic and 2 Reagents |

**Encounters.** Fixed packs (monster level from path distance to the zone's end):

| Pack id | Cell | Template | Members | Mlvl | Notes |
|---|---|---|---|---|---|
| `z01_p01` | 15,5 | `pk_dockhand_shamble` | 3-5 tidebound_dockhand | 1 | Tutorial: 3 dockhands, dormant on the carriage seats; scripted: exactly 3, never magic. |
| `z01_p02` | 24,9 | `pk_rat_crack` | 12-18 wall_rats | 1 | Brakeman's van wall crack: first swarm, teaches area damage. |
| `z01_p03` | 33,13 | `pk_dockhand_spitter` | 3-4 tidebound_dockhand + 1 brine_spitter | 2 | South marsh route. |
| `z01_p04` | 41,4 | `pk_dockhand_shamble` | 3-5 tidebound_dockhand | 2 | North ridge route, near the gibbet. |
| `z01_p05` | 49,9 | `pk_dockhand_spitter` | 3-4 tidebound_dockhand + 1 brine_spitter | 2 |  |
| `z01_e01` | 61,6 | `rk_rare_dockhand` | 1 RARE tidebound_dockhand + 3 tidebound_dockhand | 2 | First rare (fixed mod: Brine-Soaked) at the level crossing; drops a guaranteed magic item. |

Random packs: **4** drawn from `pk_dockhand_shamble`, `pk_rat_crack`, placed by the Level Builder on walkable cells at least 20 m from fixed packs, havens and waypoints, at the monster level of the nearest fixed pack. Magic pack chance 0%, random rare chance 0%. Unseen: none.

**Lighting.** Pre-dawn blue-grey; thick Hue-fog in the cutting that thins to the east; the train's lamps flicker and fail one by one; the signal box has one oil lamp (first 'flame is protection' read). Volumetric fog density high in the west, medium in the east.

**Ambience.** Dripping embankments, ticking cooling engine, wind over the ridge, a distant bell buoy, far-off Hymn on the wind that only becomes audible near the gibbet. Rats in the walls of the brakeman's van.


**Tutorial beats in order:** (1) the carriage fight with 3 dormant dockhands; the first Rite ignites (class bark). (2) A lunge grab across the rails, with a dodge prompt. (3) The Tonic prompt after the rats in the brakeman's van. (4) The route split at the derailed hopper. (5) North: the ridge gibbet, the first whisper and the Sanity tutorial (-8 Sanity, then a prompt pointing to the safe haven in town). South: spitter decals over the marsh. (6) Hollis Marsh at the signal box. (7) The first rare at the crossing. (8) The waypoint.

### 4.1b The Tide Marsh — `z01b_tide_marsh`

Added after Ian approved it on 2026-12-23. Positions of packs, chests and markers are in zones.json.

- **Size:** 312 m × 100 m (78 × 25 cells of 4 m). **Monster levels:** 2–4. **Est. time:** 6 min
- **Critical path:** End of the town road (<) -> boardwalk east, first sleepwalker -> over the first creek -> north around the mud -> ferryman's hut (Q1, waypoint W, the shoes) -> two walkers at once -> over the third creek, two walkers far apart -> the last lantern-bearer (Q2) turns round and leads the way -> last bridge, rare Tidebound (E1) -> into town (>).
- **Tide:** dry for 38 s, 7 s to rise, 24 s high, 7 s to fall. At high water everything but the boards (`: < > W H Q`) slows the player by 30 % and conducts (15 % more lightning damage for all who stand in it).
- **Sleepwalkers:** they set off when the player comes near and are woken by coming within 2.5 m. Who reaches the sea is lost until the next visit and costs 4 Sanity. Those woken live in the Lamplight Hotel afterwards.

- `npc_orrin_tuck`: cell [7, 9] to [7, 19] at 1.5 m/s
- `npc_lettie_vane`: cell [25, 9] to [25, 20] at 1.5 m/s
- `npc_caleb_stroud`: cell [34, 14] to [34, 19] at 1.3 m/s
- `npc_nan_purdy`: cell [43, 14] to [43, 19] at 1.3 m/s, sets off with `npc_caleb_stroud`
- `npc_amory_finch`: cell [51, 9] to [51, 19] at 1.7 m/s
- `npc_edith_sayle`: cell [69, 12] to [69, 19] at 1.5 m/s, sets off with `npc_amory_finch`
- `npc_enoch_gage`: cell [56, 12] to [74, 8] at 3.6 m/s, leads the player once awake

Caleb Stroud and Nan Purdy can both be reached at a run. Of Amory Finch and Edith Sayle only one can, on foot and without speed bonuses (`MarshTests`).

```
##############################################################################
##############################################################################
#TT#T####T#T##T#T##T##T###T####T####T####TT###T#######T##T####T#T#T##T##T#T#T#
#..#.#..#.#..#.#~~#.#..#.#..#,~~,#.#..#.#..#.#,~~,#..#.#..#.#.,~~~,.#.#..#.#.#
#..............,~~,.T......C.,~~,.............,~~,S........T..,~~~,..........#
#....T........T.,~~,......T...,~~,..........T..,~~,T...........,~~~,.T..o....#
#...............,~~,..........,~~,.............,~~,............,~~~,.........#
#...............,~~,...:::::::::::::...........,~~,............,~~~,.........#
#<::::::::::....,~~,...:......,~~,.:.........P.,~~,.....:::::::::::::::::::>.#
#..........:....,~~,.P.:......,~~,::::####:....,~~,.....:...P..,~~~,.E.......#
#..........:...,~~,....:....o,~~,.::::#:Q#:...,~~,......:.....,~~~,..........#
#.....o....:...,~~,....:.....,~~,.::::::::::::,~~,..T...:.....,~~~,..........#
#.......P..:...,~~,....:.....,~~,.::W::::::..:,~~,......Q...T.,~~~,......T...#
#..........:::::::::::::..P..,~~,.:::::::::..:,~~,......:.....,~~~,..........#
#..............,~~,..........,~~,............:,~~,..P...:.....,~~~,..........#
#...............,~~,..........,~~,...........::::::::::::......,~~~,.........#
#.......T.......,~~,.o.....T..,~~T....T........,~~,............,~~~,..T......#
#...............,~~,..........,~~,........T....,~~,........o...,~~~,.........#
#...........S...,~~,..L.......,~~,.............,~~,.o..........,~~~,.C.......#
#...,,,,,,,,....,~~,,,,,....,,,~~,,,....,,,,,,,,~~,.,,,,,,,,...,~~~,,,,,....,#
#,,,~~~~~~~~,,,,~~~~~~~~,,,,~~~~~~~~,,,,~~~~~~~~~,,,~~~~~~~~,,,~~~~~~~~~,,,,~#
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~#
```

### 4.2 Marrow Harbor (hub) — `z00_marrow_harbor`

- **Id:** `z00_marrow_harbor`  **Type:** hub  **Monster levels:** —  **Est. time:** 6 min (4 min first visit + ~0.5 min per return (4 returns))
- **Size:** `z00_marrow_harbor` 196 m × 96 m (49 × 24 cells of 4 m)

**Purpose.** Hub town: waypoint obelisk, vendor (Pell's Chandlery), stash (hotel strongbox), safe haven (the Lamplight Hotel), quest givers. Compact: every service within 25 m of the waypoint. Gates to the three combat routes.

**Critical path.** Arrive from Gallows Cut (<, west road past the station) -> Water Street -> Lamplight Hotel (Rook, quest_m01 turn-in, Ingersoll) -> waypoint obelisk in the square -> gates: wharf stair (SE) to z02, ridge road (N) to z03 after quest_m02, bluff road (E) to z04 after quest_m03.

**Map `z00_marrow_harbor`** (north up, 1 char = 4 m):

```
    0         1         2         3         4        
    0123456789012345678901234567890123456789012345678
 0  #################################################
 1  ###################TT:>:TT#######################
 2  ##TTTT############T..:::..T####TTTTTT############
 3  #.....############...:::........######.........##
 4  #.RRR.#######.....oo.:::.oo.....................>
 5  #.RRR.#.L...#..........:.........######.........#
 6  #.RRR.#.....+:::::::::::::::::::::::::::::......#
 7  <.....:::::::::::::::::::::W::::::::::::::......#
 8  #.RRR.#.....+::::::::::::::::::::::::::::::.....#
 9  #.RRR.#######..........:.........#######::......#
10  #.RRR.#.................:.......##.....#::#######
11  #.....#.######+#########:#####+###..7..#::......#
12  #.....#.#..........H...#:#...........2.#::......#
13  #.....#.#.1.8......3...#:#....######...#::......#
14  #######.#..........4...#:#....#....#...#::......#
15  #.......#.....5........#:###+##....##+##::......#
16  #.......#####+###6######:::::::::::::::::::.....#
17  #.......#....:::::::::::::::::::::::::::::::....#
18  ###TT####.,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,::....#
19  ###TTT##,,,,,~~~~~~~~~~~~~~~~~~~~~~~~~~~~,::....#
20  ##TTTT#,,,~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~,::::>.#
21  ########~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~,,::::##
22  #######~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~######
23  #################################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 0,7 | 2.0, 66.0 | from z01_rail_cut: West road from Gallows Cut |
| > | `exit` | main | 22,1 | 90.0, 90.0 | to z03_hollow_fields: Ridge road north to Thessaly Farm (unlock: quest_m02_complete) |
| > | `exit` | main | 46,20 | 186.0, 14.0 | to z02_saltworks: Wharf stair down to the Saltworks (unlock: quest_m01_complete) |
| > | `exit` | main | 48,4 | 194.0, 78.0 | to z04_st_brine: Bluff road east to St. Brendan-by-the-Sea (unlock: quest_m03_complete) |
| W | `wp_marrow_harbor` | main | 27,7 | 110.0, 66.0 | wp_marrow_harbor |
| H | `haven_lamplight_hotel` | main | 19,12 | 78.0, 46.0 | safe haven lamp (relight on first visit except the hub) |
| L | `lore_z00_01` | main | 8,5 | 34.0, 74.0 | Lore agent writes text |
| 1 | `npc_delphine_rook` | main | 10,13 | 42.0, 42.0 | Hotel proprietor; safe haven host; quest_m01 turn-in; reads names in the ending; Lamplight Hotel front desk |
| 2 | `npc_pell` | main | 37,12 | 150.0, 46.0 | Vendor: buys, sells, identifies (Pell's Chandlery); Chandlery counter |
| 3 | `npc_ruth_ingersoll` | main | 19,13 | 78.0, 42.0 | Main quest giver (quest_m02, quest_m04, quest_m05); Hotel parlour, at the map table |
| 4 | `npc_miriam_coffin` | main | 19,14 | 78.0, 38.0 | quest_m04 co-giver, quest_s04 giver; Hotel parlour, by the fire |
| 5 | `npc_ada_thessaly` | main | 14,15 | 58.0, 34.0 | quest_s03 giver; Hotel stair landing |
| 6 | `npc_tom_greeley` | main | 17,16 | 70.0, 30.0 | quest_s02 giver; Hotel front steps (outside; won't come in) |
| 7 | `npc_dutch_calloway` | main | 36,11 | 146.0, 50.0 | quest_s01 giver; Pell's back room |
| 8 | `obj_stash` | main | 12,13 | 50.0, 42.0 | Stash strongbox (12 x 12 tab); Hotel lobby, beside the desk |

**Lighting.** Overcast late afternoon through the act, getting darker each return (time-of-day step per main quest). Every window has a lamp in it; the hotel is the warmest light in the game. Harbour water faintly Hue-lit at night.

**Ambience.** Gulls (fewer than there should be), rigging creak, the hotel's phonograph, low town murmur, distant Hymn from the sea that fades inside the hotel. No combat music.


**Hub layout notes**
- **Lamplight Hotel** (cells 8–23, rows 11–16; about 64 × 24 m footprint, 3 storeys, only the ground floor is playable): lobby with Rook's desk (1) and the stash strongbox (8); parlour with Ingersoll's map table (3) and Miriam by the fire (4); the stair landing with Ada (5). The haven lamp (H) is in the front window, visible from the square. Tom Greeley (6) sits on the back steps facing the quay: he won't come in.
- **Pell's Chandlery** (cells 33–39, rows 9–15): the counter with Pell (2) is the vendor (buy, sell, identify). The back room with Dutch Calloway (7) is reached through the same shop.
- **Waypoint obelisk** (W) in the square at the junction of Water Street and the north lane. Hotel north door about 54 m and chandlery door about 51 m from it (an 11 s walk at 5 m/s); the obelisk sits where Water Street meets the north lane so every gate is in view.
- **Train station** (west, R = the idle train on the siding, L = the ticket-office notice board). It is the arrival point from the Gallows Cut road (<). The line is cut, so there's no travel in the slice (Act II hook).
- **Exits:** the north ridge road gate (opens on `quest_m02_complete`), the wharf stair down the south-east quay (opens on `quest_m01_complete`) and the east bluff road (opens on `quest_m03_complete`). Locked gates show a Lore line on interact.
- **Time of day** steps darker after each main quest. Windows have lamps. Off-limits buildings are shells with lit windows.

### 4.3 The Saltworks Wharf — `z02_saltworks`

- **Id:** `z02_saltworks`  **Type:** combat  **Monster levels:** 3–6  **Est. time:** 16 min
- **Size:** `z02_saltworks` 288 m × 108 m (72 × 27 cells of 4 m)

**Purpose.** First real zone. Dense mixed packs, cover for gunmen, flooded streets, wall ambushes. Mid-zone haven (Harbourmaster's Office) that the player relights. Main objective: the cold-house surgery. Side quest: Nell's net-loft. Side exit: the causeway to Grey Rock Light.

**Critical path.** Wharf stair (<) and waypoint -> Water Street flooded west (P01) or the fish-house row (P04, P05) -> cannery yard (P06, E01 cannery floor) -> Harbourmaster's Office: relight the lamp (H) and waypoint -> east pier -> Coffin & Sons cold-house: rare pack by the salt bins (E02), Whitcombe's surgery and casebook (Q2). Optional: Nell's net-loft (Q1, west flooded lane), causeway south (>) to Grey Rock Light.

**Map `z02_saltworks`** (north up, 1 char = 4 m):

```
    0         1         2         3         4         5         6         7 
    012345678901234567890123456789012345678901234567890123456789012345678901
 0  ########################################################################
 1  #####::<::#############TTT###########################################~~~
 2  ####::::::::.......####...L.####.......#########################~~~~~~~~
 3  ####:::W::::..P....####......####.....S#######.....P..######~~~~~~~~~~~~
 4  ####::::::::.....C.+..........+....P...+.......o......+.....,,~~~~~~~~~~
 5  ######::::###########....oo...##########.......o......####..,,,,~~~~~~~~
 6  ########::####.....####......####......####::::::::::::::..,,,,,,~~~~~~~
 7  #####.,,::,,,......####..P...####..E...####::::::::::::::..,,P,,,~~~~~~~
 8  ####.,,,::,,,,.....+....................U...::::::H:::::::...,,,,,~~~~~~
 9  ####.,P,::,,,,,....####......####......####::::::::::W:::::..,,,,,~~~~~~
10  ####.,,,::,,,,,....#######+######......####..::::::::::::::...,,,,~~~~~~
11  ######,,::,,,######..........####......######+#########::::.....,,~~~~~~
12  #####,,,::,,,####...L.....P...###+######..........,,,,.::::......,,~~~~~
13  ####,,,,::,,,,+...............+.....###...P.....,,,,,,.::::....E...~~~~~
14  ####,,Q,::,,,,####.....C......###...###....,,,,,,,,,,,,::::........~~~~~
15  #####,,,::,,,,#######+#########.....###...,,,,,~~~~,,,,::::....Q.C.~~~~~
16  ######,,::,,,,,,......U...,,,,,,....,,,..,,,,~~~~~~,,,,::::......L.~~~~~
17  #######,::,,,,,,,,,..P..,,,,,,,,,,,,,,,,,,,~~~~~~~~,,,,::::........#~~~~
18  #########::,,,~~~~,,,,,,,,,,,~~~~~,,,,,,,,~~~~~~~~~~,,,::::,,,....##~~~~
19  ########:::,,~~~~~~,,,,,,,,~~~~~~~~~,,P,,~~~~~~~~~~~~,,::::,,,,,,###~~~~
20  #######::::,~~~~~~~~,,,,,,~~~~~~~~~~~~,,,~~~~~~~~~~~~~,::::,,,,,,###~~~~
21  ######::::::~~~~~~~~~~,,,~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~::::~~~~~~~~~~~~~
22  #####::S:::~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~::::~~~~~~~~~~~~~
23  ####::::::~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~,::,~~~~~~~~~~~~~
24  #####~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~,::,~~~~~~~~~~~~
25  #####~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~,:>,~~~~~~~~~~~~
26  ########################################################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 7,1 | 30.0, 102.0 | from z00_marrow_harbor: Wharf stair |
| > | `exit` | main | 58,25 | 234.0, 6.0 | to z02b_lighthouse: Tidal causeway to Grey Rock Light (unlock: quest_s01 active) |
| W | `wp_saltworks_stair` | main | 7,3 | 30.0, 94.0 | wp_saltworks_stair (entrance) |
| W | `wp_harbourmaster` | main | 53,9 | 214.0, 70.0 | wp_harbourmaster (by the haven) |
| H | `haven_harbourmaster_office` | main | 50,8 | 202.0, 74.0 | safe haven lamp (relight on first visit except the hub) |
| Q | `z02_q01` | main | 6,14 | 26.0, 50.0 | obj_s02_find_nell: Nell's net-loft (quest_s02; enemy_named_nell_greeley or non-hostile) |
| Q | `z02_q02` | main | 63,15 | 254.0, 46.0 | obj_m02_cold_house + obj_m02_casebook: Whitcombe's surgery in the Coffin & Sons cold-house |
| C | `z02_chest_01` | main | 17,4 | 70.0, 90.0 | chest_common: chandlery storeroom |
| C | `z02_chest_02` | main | 23,14 | 94.0, 50.0 | chest_common: net-loft |
| C | `z02_chest_03` | main | 65,15 | 262.0, 46.0 | chest_ornate: cold-house office safe (guaranteed magic+) |
| L | `lore_z02_01` | main | 20,12 | 82.0, 58.0 | Lore agent writes text |
| L | `lore_z02_02` | main | 26,2 | 106.0, 98.0 | Lore agent writes text |
| L | `lore_z02_03` | main | 65,16 | 262.0, 42.0 | Lore agent writes text |
| S | `z02_secret_01` | main | 7,22 | 30.0, 18.0 | Tide pool under the south seawall, reached along the slipway: chest_secret, 3 Reagents |
| S | `z02_secret_02` | main | 38,3 | 154.0, 94.0 | Sealed smugglers' cellar under the cannery office (breakable boards): chest_secret |
| U | `z02_unseen_01` | main | 22,16 | 90.0, 42.0 | enemy_unseen_usher |
| U | `z02_unseen_02` | main | 40,8 | 162.0, 74.0 | enemy_unseen_usher |

**Encounters.** Fixed packs (monster level from path distance to the zone's end):

| Pack id | Cell | Template | Members | Mlvl | Notes |
|---|---|---|---|---|---|
| `z02_p01` | 6,9 | `pk_dockhand_spitter` | 3-4 tidebound_dockhand + 1 brine_spitter | 3 |  |
| `z02_p02` | 14,3 | `pk_dockhand_shamble` | 3-5 tidebound_dockhand | 3 |  |
| `z02_p03` | 21,17 | `pk_gutter_gang` | 4-6 gill_gutter | 4 |  |
| `z02_p04` | 25,7 | `pk_crawler_ambush` | 2 lath_crawler + 8-12 wall_rats | 4 | Fish-house interior; crawlers use the walls. |
| `z02_p05` | 26,12 | `pk_rat_crack` | 12-18 wall_rats | 4 |  |
| `z02_p06` | 35,4 | `pk_gunman_post` | 2-3 congregation_gunman | 4 | Gunmen among crates (o) in the cannery yard: the player learns to use cover; the gunmen do not. |
| `z02_p07` | 38,19 | `pk_spitter_nest` | 2-3 brine_spitter | 5 | Spitters on the shore flats across shallow water. |
| `z02_p08` | 42,13 | `pk_gutter_spitter` | 3 gill_gutter + 2 brine_spitter | 5 |  |
| `z02_p09` | 51,3 | `pk_congregation_cell` | 2 congregation_gunman + 1 hearer + 2 gill_gutter | 5 |  |
| `z02_p10` | 61,7 | `pk_dockhand_spitter` | 3-4 tidebound_dockhand + 1 brine_spitter | 5 |  |
| `z02_e01` | 35,7 | `rk_rare_gutter` | 1 RARE gill_gutter + 4 gill_gutter | 4 | Cannery floor rare; the line keeps running. |
| `z02_e02` | 63,13 | `rk_rare_gunman` | 1 RARE congregation_gunman + 2 congregation_gunman + 1 hearer | 6 | Lore: 'a rare pack waits by the salt bins' at the cold-house. |

Random packs: **14** drawn from `pk_dockhand_shamble`, `pk_dockhand_spitter`, `pk_gutter_gang`, `pk_rat_crack`, `pk_gunman_post`, placed by the Level Builder on walkable cells at least 20 m from fixed packs, havens and waypoints, at the monster level of the nearest fixed pack. Magic pack chance 8%, random rare chance 3%. Unseen: `enemy_unseen_usher`.

**Lighting.** Overcast dusk; wet everything; sodium-free (1928: gas and oil lamps). Cannery windows lit Hue from inside. Fog off the water rolls in on a 90 s cycle and thins again. Haven lamp is a beacon you can see from the entrance.

**Ambience.** Cannery line machinery still running by itself (rhythmic clank), water slap under piers, gulls, foghorn from Grey Rock every 40 s, gutting knives on tables, the Hymn louder near the water.


### 4.4 Grey Rock Light (optional) — `z02b_lighthouse`

- **Id:** `z02b_lighthouse`  **Type:** combat  **Monster levels:** 5–7  **Est. time:** 9 min  **Optional**
- **Size:** `z02b_lighthouse` 176 m × 88 m (44 × 22 cells of 4 m)

**Purpose.** Optional side area for quest_s01_the_dark_lamp (+1 passive point). Short, vertical (cottage, tower, lamp gallery), ends with the Wreck-Captain elite and Abijah Lowe's lamp choice.

**Critical path.** Causeway landing (<) and waypoint -> tidal causeway (P01) -> keeper's cottage yard (P02; cottage interior chest) -> tower door (P03) -> tower base (E01) -> stair up (^ to v) -> lamp gallery: the Wreck-Captain (B) -> Abijah Lowe at the lens (Q).

**Map `z02b_lighthouse`** (north up, 1 char = 4 m):

```
    0         1         2         3         4   
    01234567890123456789012345678901234567890123
 0  ############################################
 1  #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~#
 2  #~~~~~~~~~~~~~~~~~~~~~~~~#########~~~~~~~~~#
 3  #~~~~~~~~~~~~~~~~~~~~~~~##...B...##~~~~~~~~#
 4  #~~~~~~~~~~~~~~~~~~~~~~##.o.....o.##~~~~~~~#
 5  #~~~~~~~~~~~~~~~~~~~~~~#.....Q.....#~~~~~~~#
 6  #~~~~~~~~~~~~~~~~~~~~~~##.o.....o.##~~~~~~~#
 7  #~~~~~~~~~~~~~~~~~~~~~~~##...v...##~~~~~~~~#
 8  #~~~~~~~~~~~~~~~~~~~~~~~~#########~~~~~~~~~#
 9  #~~~~~~~~~~~~~~~~~~~~~~~~~##.^.##~~~~~~~~~~#
10  #~~~~~~~~~~~~~~~~~~~~~~~##.E..C.##~~~~~~~~~#
11  #~~~~~~~~~~~~~~~~~~~~~,,#.........#,,~~~~~~#
12  #~~~~~~~~~~~~~~~~~~~,,,,###+###+###,,,,~~~~#
13  #~~~~~~~~~~~~~~~~,,,,,U....P.....,,,,,,~~~~#
14  #~~~~~~~~~~~~~~,,,,....######......L.,,,~~~#
15  #~~~~~~~~~~~~,,,,..P...#.C..+....P...,,,~~~#
16  #~~~~~~~~~~,,,,,.......######......S.,,~~~~#
17  #~~~~~~~~,,,,,,,,,,,,,,,,,,,,,,,,,,,,,~~~~~#
18  #~~~~~~,,,,,,,,P,,,,,,,,,,~~~~~~~~~~~~~~~~~#
19  #~~~~,,,,,W,,,,,,,,,,,~~~~~~~~~~~~~~~~~~~~~#
20  #~~~,,,,<,,,,,,,,~~~~~~~~~~~~~~~~~~~~~~~~~~#
21  ############################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 8,20 | 34.0, 6.0 | from z02_saltworks: Causeway landing |
| ^ | `stair_up` | main | 29,9 | 118.0, 50.0 | tower stair (ground floor <-> lamp gallery) |
| v | `stair_down` | main | 29,7 | 118.0, 58.0 | tower stair (ground floor <-> lamp gallery) |
| W | `wp_grey_rock_landing` | main | 10,19 | 42.0, 10.0 | wp_grey_rock_landing |
| Q | `z02b_q01` | main | 29,5 | 118.0, 66.0 | obj_s01_find_keeper + obj_s01_decide_lamp: Abijah Lowe at the lens |
| B | `enemy_elite_wreck_captain` | main | 29,3 | 118.0, 74.0 | arena centre |
| C | `z02b_chest_01` | main | 25,15 | 102.0, 26.0 | chest_common: cottage pantry |
| C | `z02b_chest_02` | main | 30,10 | 122.0, 46.0 | chest_ornate: tower base keeper's locker |
| L | `lore_z02b_01` | main | 35,14 | 142.0, 30.0 | Lore agent writes text |
| S | `z02b_secret_01` | main | 35,16 | 142.0, 22.0 | Rum cache in a rock cleft east of the cottage (Dutch's contraband): chest_secret with a guaranteed magic belt |
| U | `z02b_unseen_01` | main | 22,13 | 90.0, 34.0 | enemy_unseen_usher |

**Encounters.** Fixed packs (monster level from path distance to the zone's end):

| Pack id | Cell | Template | Members | Mlvl | Notes |
|---|---|---|---|---|---|
| `z02b_p01` | 15,18 | `pk_gutter_gang` | 4-6 gill_gutter | 5 |  |
| `z02b_p02` | 19,15 | `pk_diver_dredge` | 1 drowned_diver + 3 tidebound_dockhand | 6 |  |
| `z02b_p03` | 27,13 | `pk_gutter_spitter` | 3 gill_gutter + 2 brine_spitter | 6 |  |
| `z02b_p04` | 33,15 | `pk_spitter_nest` | 2-3 brine_spitter | 7 |  |
| `z02b_e01` | 27,10 | `rk_rare_diver` | 1 RARE drowned_diver + 2 brine_spitter + 2 tidebound_dockhand | 7 |  |
| `enemy_elite_wreck_captain` | 29,3 | — | The Wreck-Captain (Skipper Amos Teague) (elite) | 7 | see ENEMIES.md |

Random packs: **5** drawn from `pk_gutter_gang`, `pk_spitter_nest`, `pk_diver_dredge`, placed by the Level Builder on walkable cells at least 20 m from fixed packs, havens and waypoints, at the monster level of the nearest fixed pack. Magic pack chance 10%, random rare chance 4%. Unseen: `enemy_unseen_usher`.

**Lighting.** Night. The lamp's Hue beam sweeps the whole islet every 12 s (lights the scene, no damage outside the gallery), lighting rain sheets. Cottage lit by a dying hearth. Gallery: blinding Hue lens, deep shadows behind pillars.

**Ambience.** Surf on rocks, wind, rain on brass, the lamp's clockwork turning, the foghorn (it is the Wreck-Captain), Abijah muttering a count.


The map shows the islet at ground level. Rows 2–8 are the **lamp gallery inset**, drawn over the sea north of the tower at **double scale** (1 char = 2 m there): the real gallery is 18 m across, with 4 iron pillars (`o`) around the lens. Its markers' `pos_m` are map positions; the Level Builder places the gallery on top of the tower. The tower base `^` links to the gallery `v` (a spiral stair, about 30 m of climb, run as a short stair corridor). The causeway is open only at low water in fiction; in game it is always open while `quest_s01` is active or complete.

### 4.5 Thessaly Farm & The Hollow Fields — `z03_hollow_fields`

- **Id:** `z03_hollow_fields`  **Type:** combat  **Monster levels:** 6–9  **Est. time:** 16 min
- **Size:** `z03_hollow_fields` 292 m × 116 m (73 × 29 cells of 4 m)

**Purpose.** Open, wide zone in contrast to the wharf: long sightlines, chargers and ambushing scarecrows, horde husks. Mid-zone haven (Merrimack camp in the barn). Mini-boss Orchard-Father at the well-pit.

**Critical path.** Ridge road (<) and waypoint -> down the farm lane (P02, P01) -> barn: Merrimack camp haven, Voss (H, W) -> south lane to the survey tent (P08, P09, E01): spectroscope plates (Q1) -> back north-east along the field road (P10) -> farmhouse (Q2, side quest music box, Jonas's letter) -> orchard edge (E02) -> orchard rows (P12) -> the well-pit: Orchard-Father (B).

**Map `z03_hollow_fields`** (north up, 1 char = 4 m):

```
    0         1         2         3         4         5         6         7  
    0123456789012345678901234567890123456789012345678901234567890123456789012
 0  #########################################################################
 1  #######TT:<:TTTTT####TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT###################
 2  #####TT..:W:..TTT..TTT.......TTTT............TTTTTTTTTTTT################
 3  ####T....:::.........C...P....TT.....TTTTTT..........TTTTTT##############
 4  ###T.....:::....oooo..........TT..P..T....T....S......TTTTTTT############
 5  ###T..P..::::::::::::::::::::::::::::::::..........oooo..TTTTTTTT########
 6  ###......::.....oooo...........:::.....::.....P.....oooo.....TTTTT#######
 7  ##...L...::.......................+....::....................E....TTTT###
 8  ##.......::....######+######......:....::....######+######...........TT##
 9  ##.......::....#..........#....P..:....::....#..........#.T.T.T.T.T.T..##
10  ##...oo..::....#....H.....#.......:....::....#...C..Q...#.............T##
11  ##...oo..::....#....W.....+:::::::::::::::::::+..........#.T.T.T.T.T.T.##
12  ##.......::....#..........#.......:....::....#.....L....#.......P......##
13  ##..P....::....######+######......:....::....######+######T.T.T.T.T.T.T##
14  ##.......::........:..............:....::...........:..................##
15  ###......::::::::::::::::::::::::::....:::::::::::::::::::.T.T.....T.T.##
16  ###...........oooo..........P.....:..........oooo........:....o...o....##
17  ####..........oooo................:.....E.....oooo.....P.:.T.....B...T.##
18  ####..........oooo...........oooo.:..........oooo........:....o...o....##
19  #####....C.........L.........oooo.:.....P................:.T.T.....T.T.##
20  ######..............P........oooo.:.........S.....oooo...:..........U..##
21  #######......oooo.................:...............oooo....T.T.T.T.T.T.T##
22  ########.....oooo....##...........:.....P.........oooo........L........##
23  ##########...........##...........:......................CTTTTTTTTTTTTT##
24  ############.........##.......U...:.......................TTTTTTTTTTTTT##
25  ###############...................Q......................TTTTTTTTTTTTTT##
26  ####################################################TTTTTTTTT############
27  #########################################################################
28  #########################################################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 10,1 | 42.0, 110.0 | from z00_marrow_harbor: Ridge road |
| W | `wp_ridge_road` | main | 10,2 | 42.0, 106.0 | wp_ridge_road (entrance) |
| W | `wp_merrimack_camp` | main | 20,11 | 82.0, 70.0 | wp_merrimack_camp (barn) |
| H | `haven_merrimack_camp` | main | 20,10 | 82.0, 74.0 | safe haven lamp (relight on first visit except the hub) |
| Q | `z03_q01` | main | 34,25 | 138.0, 14.0 | obj_m03_plates: spectroscope plates in the abandoned survey tent (south end of the field road) |
| Q | `z03_q02` | main | 52,10 | 210.0, 74.0 | obj_s03_music_box: the nursery in the farmhouse |
| B | `enemy_mini_orchard_father` | main | 65,17 | 262.0, 46.0 | arena centre |
| C | `z03_chest_01` | main | 9,19 | 38.0, 38.0 | chest_common: root cellar by the south-west field |
| C | `z03_chest_02` | main | 21,3 | 86.0, 102.0 | chest_common: hay wagon north of the barn |
| C | `z03_chest_03` | main | 49,10 | 198.0, 74.0 | chest_ornate: farmhouse parlour |
| C | `z03_chest_04` | main | 57,23 | 230.0, 22.0 | chest_common: orchard shed |
| L | `lore_z03_01` | main | 5,7 | 22.0, 86.0 | Lore agent writes text |
| L | `lore_z03_02` | main | 19,19 | 78.0, 38.0 | Lore agent writes text |
| L | `lore_z03_03` | main | 51,12 | 206.0, 66.0 | alias lore_jonas_to_ada |
| L | `lore_z03_04` | main | 62,22 | 250.0, 26.0 | Lore agent writes text |
| S | `z03_secret_01` | main | 44,20 | 178.0, 34.0 | Drainage ditch under the field road bridge: 2 Reagents |
| S | `z03_secret_02` | main | 47,4 | 190.0, 98.0 | Collapsed silo north of the farmhouse: chest_secret |
| U | `z03_unseen_01` | main | 30,24 | 122.0, 18.0 | enemy_unseen_angle_whelp, enemy_unseen_colour_that_walks |
| U | `z03_unseen_02` | main | 68,20 | 274.0, 34.0 | enemy_unseen_angle_whelp, enemy_unseen_colour_that_walks |

**Encounters.** Fixed packs (monster level from path distance to the zone's end):

| Pack id | Cell | Template | Members | Mlvl | Notes |
|---|---|---|---|---|---|
| `z03_p01` | 4,13 | `pk_husk_crowd` | 6-9 grey_husk | 7 |  |
| `z03_p02` | 6,5 | `pk_scarecrow_row` | 2-3 hue_scarecrow | 6 | First scarecrows, disguised among 4 prop scarecrows that never wake. |
| `z03_p03` | 20,20 | `pk_heifer_herd` | 1-2 blighted_heifer + 3 grey_husk | 7 | Heifers in the south pasture with fences (o) to bait charges into. |
| `z03_p04` | 25,3 | `pk_husk_moths` | 5 grey_husk + 1 hue_moth_swarm | 7 |  |
| `z03_p05` | 28,16 | `pk_scarecrow_row` | 2-3 hue_scarecrow | 7 |  |
| `z03_p06` | 31,9 | `pk_hearer_vigil` | 1 hearer + 4-6 grey_husk | 7 | A Hearer preaching to husks: first Congregation caster. |
| `z03_p07` | 34,4 | `pk_moth_cloud` | 2-3 hue_moth_swarm | 7 |  |
| `z03_p08` | 40,19 | `pk_heifer_herd` | 1-2 blighted_heifer + 3 grey_husk | 8 |  |
| `z03_p09` | 40,22 | `pk_husk_crowd` | 6-9 grey_husk | 8 |  |
| `z03_p10` | 46,6 | `pk_scarecrow_husks` | 2 hue_scarecrow + 3-4 grey_husk | 8 |  |
| `z03_p11` | 55,17 | `pk_heifer_herd` | 1-2 blighted_heifer + 3 grey_husk | 9 |  |
| `z03_p12` | 64,12 | `pk_moth_cloud` | 2-3 hue_moth_swarm | 9 |  |
| `z03_e01` | 40,17 | `rk_rare_heifer` | 1 RARE blighted_heifer + 2 blighted_heifer | 8 |  |
| `z03_e02` | 61,7 | `rk_rare_scarecrow` | 1 RARE hue_scarecrow + 4 grey_husk | 8 | Orchard gate rare scarecrow (fixed mod Hue-Touched). |
| `enemy_mini_orchard_father` | 65,17 | — | Jonas Thessaly, the Orchard-Father (mini_boss) | 9 | see ENEMIES.md |

Random packs: **14** drawn from `pk_husk_crowd`, `pk_scarecrow_row`, `pk_heifer_herd`, `pk_husk_moths`, `pk_moth_cloud`, placed by the Level Builder on walkable cells at least 20 m from fixed packs, havens and waypoints, at the monster level of the nearest fixed pack. Magic pack chance 12%, random rare chance 5%. Unseen: `enemy_unseen_angle_whelp`, `enemy_unseen_colour_that_walks`.

**Lighting.** Bright, wrong daylight: overcast but the grass and apples glow faintly. Colours drain toward grey the closer you get to the orchard (post-process saturation by distance to the well). The barn is warm lamp light. The orchard is darker, lit from below by the Hue.

**Ambience.** Insect drone that is too regular, wind through dry grey crop, a creaking windmill, cows lowing wrong, the music box tune faint in the farmhouse, a hum from the well that rises in pitch as you approach.


**Orchard (east, columns 58–71).** The apple trees stand in rows (`T.T.T`) that funnel the player through 4 m gaps: line of sight is short and scarecrows hide in the rows. The well-pit clearing (B) is 24 m across with 4 kerosene drums (`o`) for the Orchard-Father fight. Saturation drains toward grey as you get closer to the well (a post-process volume).

### 4.6 St. Brendan-by-the-Sea — `z04_st_brine`

- **Id:** `z04_st_brine`  **Type:** combat  **Monster levels:** 9–12  **Est. time:** 17 min
- **Size:** `z04_st_brine` 260 m × 96 m (65 × 24 cells of 4 m). Surface: bluff road, graveyard, the split nave, Lady Chapel, vestry, sacristy. Ground level 0 m.
- **Size:** `z04u_undercroft` 264 m × 68 m (66 × 17 cells of 4 m). Undercroft: crypts, flooded old chapel, Lantern-Deacon arena, cistern stair. Floor at -8 m. Suggested world offset: (0, -8, -100) from the surface origin so both can be in one scene. The surface 'v' (sacristy tide-door) links to the undercroft '^'.

**Purpose.** Interior-heavy zone: tight church spaces with Congregation gunlines and casters, then the claustrophobic undercroft with Gnawing Mother crawlers and rats. Mid-zone haven in the Lady Chapel. Elite: the Lantern-Deacon guards the cistern stair.

**Critical path.** Bluff road (<) and waypoint -> churchyard (P01, P04) -> nave doors -> the split nave: front pew, the Sexton's Key from Eben Coffin (Q1) -> Lady Chapel: relight the votive rack (H) -> south cloister (P03, P05) -> sacristy tide-door (v) -> undercroft (^): crypt corridors (P09, P08, P10) -> rare crawler nest (E02) -> flooded crypt hall (P11) -> old chapel: Lantern-Deacon (B) -> Crane's Sermon Book (Q) -> cistern stair waypoint and exit (>). Optional: vestry (E01, register Q2) for quest_s04.

**Map `z04_st_brine`** (north up, 1 char = 4 m):

```
    0         1         2         3         4         5         6    
    01234567890123456789012345678901234567890123456789012345678901234
 0  #################################################################
 1  ##########TTTT####TTTTT##########################################
 2  #######.........#.......P....######..........####################
 3  #####<.........S.......:::.......##...o..o..o..##################
 4  #####::W::::::::::::::::::::.......+...o.P.o..o..################
 5  ######::........::.......:::........o..o....o..L..###############
 6  #######:...P.....::...L....:::.......o...o..U..o..###############
 7  ########.........::.........:::.......o......o....###############
 8  #########......#########+###########+#########....###############
 9  #########......#....#.......,,.......#.......#....###############
10  ##########.....#.H..+..o.o..,,.o.o...+...E...#..P.###############
11  ##########..C..#....#..o.o.,,,.o.o...#.......#....###############
12  ###########....###+##..o.o.,,,.o.o...####+####....###############
13  ###########.......#.....Q..,,,.......#.......#....###############
14  ############..P...#..o.o..,,,..o.o...#...C...#.....##############
15  #############.....#..o.o..,,,..o.o...#...Q...#......#############
16  ##############....#.......,,,........#########.......############
17  ###############...####+####,,,,###+###...............############
18  ################.....:::...,,,,,..:....P.....L........###########
19  #################....:::....,,,,,.:.......................S######
20  ##################..P.:::....,,,,,:..............##...v...#######
21  ###################....:::.....,,,,......U.......##.......#######
22  ####################......................#######################
23  #################################################################
```

**Map `z04u_undercroft`** (north up, 1 char = 4 m):

```
    0         1         2         3         4         5         6     
    012345678901234567890123456789012345678901234567890123456789012345
 0  ##################################################################
 1  #############^####################################################
 2  #############.###########.....#######.....##########...........###
 3  ##########.........P......U......E............###...........B..###
 4  #########...###......###......###.....###.....+.....~~~~~....#####
 5  ########...##.##..C..##..L..###.###...##.##...###..~~~~~~~...Q.###
 6  #########..#...#.....#...........#....#...#...###..~~~~~~~.....###
 7  ##########.##+##.....##+##...P...##+###.###...###...~~~~~......###
 8  ##########.....,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,###.............W###
 9  ###########...,,,,P,,,,,,,,,,,,,,,,,,,,,,,,,,,###...........::>###
10  ###########...,,,,,,,,,,,,,,,,,,,,,,,P,,,,,,,,####################
11  ############.,,,,,~~~~~~~,,,,,,,,,,,,,,,,,,,,,####################
12  ############.,,,,~~~~~~~~~,,,,,,,,,U,,,,,,,,,,####################
13  #############.,,,,,~~~~~,,,,,,,,,,,,,,,,,S,,,,####################
14  ##############...,,,,,,,,,,,,,,,,,,,,,,,,,,,,,####################
15  ###############...............C.......L.....######################
16  ##################################################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 5,3 | 22.0, 82.0 | from z00_marrow_harbor: Bluff road |
| > | `exit` | z04u_undercroft | 62,9 | 250.0, 30.0 | to z05_cistern: The cistern stair |
| v | `stair_down` | main | 54,20 | 218.0, 14.0 | linked stair between submaps |
| ^ | `stair_up` | z04u_undercroft | 13,1 | 54.0, 62.0 | linked stair between submaps |
| W | `wp_bluff_road` | main | 7,4 | 30.0, 78.0 | wp_bluff_road (entrance) |
| W | `wp_cistern_stair` | z04u_undercroft | 62,8 | 250.0, 34.0 | wp_cistern_stair (undercroft exit) |
| H | `haven_lady_chapel` | main | 17,10 | 70.0, 54.0 | safe haven lamp (relight on first visit except the hub) |
| Q | `z04_q01` | main | 24,13 | 98.0, 42.0 | obj_m04_sexton_key: the front pew (Eben Coffin, Tidebound, sitting; non-hostile if named) |
| Q | `z04_q02` | main | 41,15 | 166.0, 34.0 | obj_s04_register: the parish register in the vestry |
| Q | `z04_q03` | z04u_undercroft | 61,5 | 246.0, 46.0 | obj_m04_sermon_book: Crane's Sermon Book on the old chapel altar |
| B | `enemy_elite_lantern_deacon` | z04u_undercroft | 60,3 | 242.0, 54.0 | arena centre |
| C | `z04_chest_01` | main | 12,11 | 50.0, 50.0 | chest_common: lychgate |
| C | `z04_chest_02` | main | 41,14 | 166.0, 38.0 | chest_ornate: vestry |
| C | `z04_chest_03` | z04u_undercroft | 18,5 | 74.0, 46.0 | chest_common: crypt ossuary |
| C | `z04_chest_04` | z04u_undercroft | 30,15 | 122.0, 6.0 | chest_ornate: flooded crypt hall reliquary |
| L | `lore_z04_01` | main | 22,6 | 90.0, 70.0 | Lore agent writes text |
| L | `lore_z04_02` | main | 45,18 | 182.0, 22.0 | Lore agent writes text |
| L | `lore_z04_03` | main | 47,5 | 190.0, 74.0 | Lore agent writes text |
| L | `lore_z04_04` | z04u_undercroft | 25,5 | 102.0, 46.0 | Lore agent writes text |
| L | `lore_z04_05` | z04u_undercroft | 38,15 | 154.0, 6.0 | Lore agent writes text |
| S | `z04_secret_01` | main | 15,3 | 62.0, 82.0 | Bell-ringer's loft over the lychgate (surface, x=15) |
| S | `z04_secret_02` | main | 58,19 | 234.0, 18.0 | Grave of the founding Marrow family, a loose slab (surface, x=58) |
| S | `z04_secret_03` | z04u_undercroft | 41,13 | 166.0, 14.0 | Bricked-up niche in the flooded crypt (undercroft, x=41): Gnawing Mother lore + chest_secret |
| U | `z04_unseen_01` | main | 41,21 | 166.0, 10.0 | enemy_unseen_usher, enemy_unseen_angle_whelp |
| U | `z04_unseen_02` | main | 44,6 | 178.0, 70.0 | enemy_unseen_usher, enemy_unseen_angle_whelp |
| U | `z04_unseen_03` | z04u_undercroft | 26,3 | 106.0, 54.0 | enemy_unseen_usher, enemy_unseen_angle_whelp |
| U | `z04_unseen_04` | z04u_undercroft | 35,12 | 142.0, 18.0 | enemy_unseen_usher, enemy_unseen_angle_whelp |

**Encounters.** Fixed packs (monster level from path distance to the zone's end):

| Pack id | Cell | Template | Members | Mlvl | Notes |
|---|---|---|---|---|---|
| `z04_p01` | 11,6 | `pk_gunman_post` | 2-3 congregation_gunman | 9 | Bluff road gunmen behind gravestones. |
| `z04_p02` | 14,14 | `pk_husk_crowd` | 6-9 grey_husk | 9 |  |
| `z04_p03` | 20,20 | `pk_gutter_gang` | 4-6 gill_gutter | 10 |  |
| `z04_p04` | 24,2 | `pk_moth_cloud` | 2-3 hue_moth_swarm | 9 |  |
| `z04_p05` | 39,18 | `pk_congregation_cell` | 2 congregation_gunman + 1 hearer + 2 gill_gutter | 10 |  |
| `z04_p06` | 41,4 | `pk_husk_moths` | 5 grey_husk + 1 hue_moth_swarm | 10 |  |
| `z04_p07` | 48,10 | `pk_gunline` | 3 congregation_gunman + 1 hearer | 10 |  |
| `z04_p08` | 18,9 | `pk_crawler_ambush` | 2 lath_crawler + 8-12 wall_rats | 11 | Undercroft starts here. |
| `z04_p09` | 19,3 | `pk_rat_crack` | 12-18 wall_rats | 11 |  |
| `z04_p10` | 29,7 | `pk_crawler_ambush` | 2 lath_crawler + 8-12 wall_rats | 11 |  |
| `z04_p11` | 37,10 | `pk_gutter_gang` | 4-6 gill_gutter | 11 |  |
| `z04_e01` | 41,10 | `rk_rare_hearer` | 1 RARE hearer + 2 congregation_gunman + 2 hearer | 10 | Vestry: the rare Congregation pack of quest_s04. |
| `z04_e02` | 33,3 | `rk_rare_crawler` | 1 RARE lath_crawler + 2 lath_crawler + 10 wall_rats | 11 | Undercroft crawler nest: Gnawing Mother versions (pinker, gnawed), not Hue. |
| `enemy_elite_lantern_deacon` | 60,3 | — | Deacon Absalom Hurd, the Lantern-Deacon (elite) | 12 | see ENEMIES.md |

Random packs: **14** drawn from `pk_gunman_post`, `pk_congregation_cell`, `pk_gutter_gang`, `pk_husk_moths`, `pk_rat_crack`, `pk_crawler_ambush`, placed by the Level Builder on walkable cells at least 20 m from fixed packs, havens and waypoints, at the monster level of the nearest fixed pack. Magic pack chance 15%, random rare chance 6%. Unseen: `enemy_unseen_usher`, `enemy_unseen_angle_whelp`.

**Lighting.** Surface: storm light through broken stained glass (one window still shows a saint; it now has the Hue in its halo); candle racks; lightning every 20-40 s that lights the nave. Undercroft: near-total darkness, the player's light radius matters; Hue glow from the cistern stair; oil lamps on crypt walls that can be lit (cosmetic, +light).

**Ambience.** The Congregation singing inside the nave (stops when the player enters, then resumes from all directions), organ pipes moaning in the wind, rain, surf below the bluff; undercroft: scratching in the walls, dripping, distant gnawing, the bell of a drowned buoy through the rock.


**Church notes.** The nave (columns 19–36) is split down the middle by the slump into the tide-caves (the `,` crack, with knee-deep seawater pouring through). Pews (`o`) give gunmen cover on both sides of the crack. The front pew Q is Eben Coffin, sitting (non-hostile; Lore's rule of names). The Lady Chapel (H) is the west room off the nave. The vestry (E01, Q2) is east. The sacristy tide-door (v, south-east) leads down. **Undercroft:** the crypt corridors (rows 2–7) open onto the flooded crypt hall (rows 8–15); the old chapel (columns 46–63, rows 2–9) is the Lantern-Deacon arena, with the cistern stair `>` behind it.

### 4.7 The Star-Cistern — `z05_cistern`

- **Id:** `z05_cistern`  **Type:** boss  **Monster levels:** 12–15  **Est. time:** 14 min (7 min descent + 5 min boss + 1 min escape + phonograph/loot)
- **Size:** `z05_cistern` 240 m × 88 m (60 × 22 cells of 4 m)

**Purpose.** Short, dense final descent with the hardest trash (divers, rare packs), the moral beat of the kneeling Hearers (passable without fighting), Whitcombe's phonograph, then the Tide-Bishop arena.

**Critical path.** Cistern stair (<) and waypoint (respawn point for the boss) -> smugglers' tunnel (P02 kneeling Hearers) -> coral-ribbed gallery (P05 kneeling, P03) -> descend into the flooded caverns (P01 diver) -> phonograph ledge (Q, optional) -> south cavern (P04 crawlers, P06 diver pair) -> rare diver (E01) -> arena approach (E02 rare Hearer) -> arena door (+) -> the Tide-Bishop (B).

**Map `z05_cistern`** (north up, 1 char = 4 m):

```
    0         1         2         3         4         5         
    012345678901234567890123456789012345678901234567890123456789
 0  ############################################################
 1  ######<::W::###############################~~~~~~~~~~~~~~~~#
 2  ######:::::::######....L...################~~~~~~~~~~~~~~~~#
 3  #######::::::::::......P.....##############~~~~~~~~~~~~~~~~#
 4  ##########:::::::::.............~~~~~~~####~~###########~~~#
 5  ###############,,,,,,,,,.....P...~~~~~~~##~~###.......###~~#
 6  ################,,,,,,,,,,,,......~~~~~~~~~###.........###~#
 7  #################,,,,,,P,,,,,,,,,....~~~~~~#...o.....o...#~#
 8  #####...S........,,,,,,,,,,,,,,,,,,,,...~~~#.............#~#
 9  ####.....##########,,,,,,,,,,,,,,,,,,,,,.~~#.....B.......#~#
10  ####.U...#########,,,,,,,,,,,,,,E,,,,,,,,~~#.............#~#
11  #####...##########,,,,,,,,,,,,,,,,,,,,,,,~~#...o.....o...#~#
12  #######.#########,,,,,,~~~~~~~~,,,,,,,,,,~~###.........###~#
13  #######.#######,,,,,,~~~~~~~~~~~~,,,,,,,,~~~###.......###~~#
14  ######...#####,,,,P,,,~~~~~~~~~~,,,,,,,,,,~~~####+####~~~~~#
15  #####..C...,,,,,,,,,,,,,~~~~~~,,,,,,,,P,,,,,,,,,::,,~~~~~~~#
16  ######......,,,,,Q,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,::,,,~~~~~~#
17  ########..,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,E,,,,,::,,,,~~~~~#
18  ##########,,,,L,,,,,,,,,,P,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,~~~#
19  ############,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,~~#
20  ################,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#
21  ############################################################
```

**Markers** (cell = col,row; pos = metres from the south-west corner, x east, z north):

| Sym | Id | Submap | Cell | Pos (m) | Notes |
|---|---|---|---|---|---|
| < | `entrance` | main | 6,1 | 26.0, 82.0 | from z04_st_brine: Cistern stair |
| W | `wp_cistern_stair` | main | 9,1 | 38.0, 82.0 | wp_cistern_stair (entrance, boss respawn) |
| Q | `z05_q01` | main | 17,16 | 70.0, 22.0 | obj_m05_cylinder: Whitcombe's phonograph on the ledge (optional) |
| B | `enemy_boss_tide_bishop` | main | 49,9 | 198.0, 50.0 | arena centre |
| C | `z05_chest_01` | main | 7,15 | 30.0, 26.0 | chest_ornate: smugglers' strongbox in the west cave |
| L | `lore_z05_01` | main | 14,18 | 58.0, 14.0 | Lore agent writes text |
| L | `lore_z05_02` | main | 23,2 | 94.0, 78.0 | Lore agent writes text |
| S | `z05_secret_01` | main | 8,8 | 34.0, 54.0 | Dry smugglers' cave west of the descent (S): chest_secret, a Tonic upgrade suggestion for Items/Mechanics |
| U | `z05_unseen_01` | main | 5,10 | 22.0, 46.0 | enemy_unseen_angle_whelp, enemy_unseen_colour_that_walks |

**Encounters.** Fixed packs (monster level from path distance to the zone's end):

| Pack id | Cell | Template | Members | Mlvl | Notes |
|---|---|---|---|---|---|
| `z05_p01` | 18,14 | `pk_diver_dredge` | 1 drowned_diver + 3 tidebound_dockhand | 13 |  |
| `z05_p02` | 23,3 | `pk_hearers_kneeling` | 3-5 hearer | 13 | Kneeling Hearers: passive; the path squeezes past them (2 m from them). Attacking is allowed but costs Sanity. |
| `z05_p03` | 23,7 | `pk_dockhand_spitter` | 3-4 tidebound_dockhand + 1 brine_spitter | 13 |  |
| `z05_p04` | 25,18 | `pk_crawler_ambush` | 2 lath_crawler + 8-12 wall_rats | 13 |  |
| `z05_p05` | 29,5 | `pk_hearers_kneeling` | 3-5 hearer | 13 | Kneeling Hearers on the gallery; same rule. |
| `z05_p06` | 38,15 | `pk_diver_pair` | 2 drowned_diver + 2 brine_spitter | 13 |  |
| `z05_e01` | 32,10 | `rk_rare_diver` | 1 RARE drowned_diver + 2 brine_spitter + 2 tidebound_dockhand | 13 |  |
| `z05_e02` | 42,17 | `rk_rare_hearer` | 1 RARE hearer + 2 congregation_gunman + 2 hearer | 14 | Rare Hearer with 'Kindred' guarding the arena approach. |
| `enemy_boss_tide_bishop` | 49,9 | — | Father Josiah Crane, the Tide-Bishop (boss) | 15 | see ENEMIES.md |

Random packs: **10** drawn from `pk_dockhand_spitter`, `pk_diver_dredge`, `pk_gunline`, `pk_crawler_ambush`, placed by the Level Builder on walkable cells at least 20 m from fixed packs, havens and waypoints, at the monster level of the nearest fixed pack. Magic pack chance 18%, random rare chance 7%. Unseen: `enemy_unseen_angle_whelp`, `enemy_unseen_colour_that_walks`.

**Lighting.** Dark, wet, coral-ribbed rock lit only by the Hue glow seeping from the fragment ahead (gets brighter as you approach) and the player's light. Kneeling Hearers hold candles (warm pools). The arena: the fragment overhead lights everything Hue; braziers are the only warm light.

**Ambience.** The Hymn sung by the kneeling Hearers in the tunnels, deep sea pressure rumble, dripping, tide breathing through the rock (a slow 8 s in/out cycle), the phonograph crackle.


**Arena inset** (schematic, not to the map grid: 1 char ≈ 1.3 m across, 2 m down; oval 52 × 40 m):

```
                          N  (the fragment hangs here, 12 m up, out of reach)
                ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~
        ss . . . . . . . . . . . . . . . . . . . . . . . . ss      s = spitter ledges (P2 adds)
     . . . . . . . o  o  o  o  o  o  o  o  o  o . . . . . . . .   o = drowned pews (12-16 m ring)
   . . . . . I . . . . . . . . . . . . . . . . . . . . I . . . .   I = stone pillars (14 m radius)
  b . . . . . . o . . . . . . . . . . . . . . . . o . . . . . . b  b = braziers (west / east)
  . . . . . . . o . . . . . # # # # # # . . . . . o . . . . . . .
  . . . . . . o . . . . . # # # # # # # # . . . . . o . . . . . .  # = pulpit-stone dais, 10 m, 1.2 m high
  . . . . . . o . . . . . # # # C # # # # . . . . . o . . . . . .  C = Crane (P1 start; P3 rooted)
  . . . . . . . o . . . . . # # # # # # . . . . . o . . . . . . .
   . . . . . I . . . . . . . . . . . . . . . . . . . . I . . . .
     . . . . . . . o  o  o  o  o  o  o  o  o  o . . . . . . . .
        . . . . . . . . . . . . . + . . . . . . . . . . . . .      + = arena door (south), locks on entry
```

- Tidal Surge starts at the north or south edge. Each pillar casts a 3 m dry "shadow lane" behind it (the safe spots).
- Return of the Tide (P3) closes from the rim to the dais: the dais is the refuge.
- Braziers are 22 m from the dais, so a lit brazier forces a choice between Sanity safety and damage uptime.
- The door locks when the fight starts and reopens on death or a wipe. The escape route after the kill is the south door → the cavern path (`:`) → the cistern stair, lit by lamps the Level Builder adds along the path.

## 5. Pack templates

| Template | Members |
|---|---|
| `pk_dockhand_shamble` | 3-5 tidebound_dockhand |
| `pk_dockhand_spitter` | 3-4 tidebound_dockhand + 1 brine_spitter |
| `pk_spitter_nest` | 2-3 brine_spitter |
| `pk_rat_crack` | 12-18 wall_rats (one Gnawed Crack spawner) |
| `pk_gutter_gang` | 4-6 gill_gutter |
| `pk_gutter_spitter` | 3 gill_gutter + 2 brine_spitter |
| `pk_crawler_ambush` | 2 lath_crawler + 8-12 wall_rats |
| `pk_gunman_post` | 2-3 congregation_gunman |
| `pk_congregation_cell` | 2 congregation_gunman + 1 hearer + 2 gill_gutter |
| `pk_gunline` | 3 congregation_gunman + 1 hearer |
| `pk_hearer_vigil` | 1 hearer + 4-6 grey_husk |
| `pk_hearers_kneeling` | 3-5 hearer (kneel_passive state: will not aggro unless provoked; killing one costs 2 Sanity) |
| `pk_scarecrow_row` | 2-3 hue_scarecrow |
| `pk_scarecrow_husks` | 2 hue_scarecrow + 3-4 grey_husk |
| `pk_husk_crowd` | 6-9 grey_husk |
| `pk_husk_moths` | 5 grey_husk + 1 hue_moth_swarm |
| `pk_moth_cloud` | 2-3 hue_moth_swarm |
| `pk_heifer_herd` | 1-2 blighted_heifer + 3 grey_husk |
| `pk_diver_dredge` | 1 drowned_diver + 3 tidebound_dockhand |
| `pk_diver_pair` | 2 drowned_diver + 2 brine_spitter |
| `rk_rare_dockhand` | 1 RARE tidebound_dockhand + 3 tidebound_dockhand |
| `rk_rare_gutter` | 1 RARE gill_gutter + 4 gill_gutter |
| `rk_rare_gunman` | 1 RARE congregation_gunman + 2 congregation_gunman + 1 hearer |
| `rk_rare_scarecrow` | 1 RARE hue_scarecrow + 4 grey_husk |
| `rk_rare_heifer` | 1 RARE blighted_heifer + 2 blighted_heifer |
| `rk_rare_hearer` | 1 RARE hearer + 2 congregation_gunman + 2 hearer |
| `rk_rare_diver` | 1 RARE drowned_diver + 2 brine_spitter + 2 tidebound_dockhand |
| `rk_rare_crawler` | 1 RARE lath_crawler + 2 lath_crawler + 10 wall_rats |

## 6. Modular kit for the Environment Artist

All modules snap to a **4 m grid** (walls 4 m wide, floors 4 × 4 m). Props and interior pieces snap to **2 m** (subgrid 1 m). Heights: one storey = 4 m; walls 4 m tall unless noted. Pivot at bottom-centre of the wall's outer face; walls 0.3 m thick (granite 0.8 m). Every wall module needs a "damaged" variant. Collision uses simple boxes. NavMesh: doors 2 m clear, corridors 4 m.

| Kit | Module | Size (m) | Variants / notes | Used in |
|---|---|---|---|---|
| **Terrain** | cliff_wall_4m | 4 × 6 h | straight, outer corner, inner corner, cap; wet & dry | all |
| | embankment_slope_4m | 4 × 4 × 3 h | 35° ballast/grass slope; end pieces | z01 |
| | rock_cluster | 2 / 4 / 8 | small, medium, large; barnacled sea variant | z01, z02, z02b, z05 |
| | ground_tile_4x4 | 4 × 4 | mud, grass, grey-grass (Hue), cobbles, flagstone, ballast; terrain blend decals | all |
| | shallow_water_4x4 | 4 × 4 | 0.3 m deep surface with shoreline edge pieces; flowing variant | z01, z02, z04, z05 |
| | deep_water_plane | tiling | sea, harbour, cistern (Hue tint) | z02, z02b, z05 |
| **Rail** | rail_track_4m | 4 long, 1.435 gauge | straight, 7.5° curve, buffer stop, switch | z01, z00 |
| | passenger_carriage | 20 × 3 × 4 h | walk-through interior (seats, luggage racks), doors at both ends | z01 |
| | brakemans_van | 10 × 3 × 4 h | interior with stove; wall crack socket for rats | z01 |
| | coal_hopper_derailed | 12 × 4 × 4 h | tipped over the track, spilled coal | z01 |
| | locomotive_4_4_0 | 18 × 3 × 4.5 h | cold, lamps flicker | z01, z00 |
| | signal_box | 8 × 4 × 8 h | 2 floors, lever frame (quest), stair | z01 |
| | level_crossing | 8 × 4 | gates, keeper's hut 4 × 4 | z01 |
| | gibbet | 2 × 2 × 5 h | ridge prop with hanging shape (hero) | z01 |
| | telegraph_pole | 0.4 × 8 h | wires spline | z01, z03 |
| | station_platform_4m | 4 × 4 × 1 h | edge, ramp, canopy 4 m bay | z00 |
| **Waterfront** | pier_deck_4x4 / 4x2 | 4 × 4, 4 × 2 | planks, broken, gap; pilings 0.4 m every 2 m | z02, z00 |
| | pier_stairs_4m | 4 × 4, 4 m rise | wooden | z02, z00 |
| | seawall_4m | 4 × 1 × 3 h | straight, corner, steps, slipway 4 × 8 | z02, z00 |
| | causeway_4m | 4 × 4 | wet stone, seaweed; tidal edge | z02, z02b |
| | dock_props | 1–2 | bollard, crate 1 m, barrel, lobster pots, net rack 4 m, fish boxes, rope coils | z02, z02b, z00 |
| | boats | 4 / 20 | rowboat 4 m, wrecked schooner 20 m (hero) | z02, z02b |
| | derrick_crane | 4 × 4 × 10 h | wooden cargo crane | z02 |
| **Town buildings** (New England 1920s) | clapboard_wall_4m | 4 × 4 h | plain, window, door, shopfront, damaged, burnt | z00, z02, z03 |
| | brick_wall_4m | 4 × 4 h | plain, window, loading door, damaged | z00, z02 |
| | interior_plaster_wall_4m | 4 × 4 h | plain, doorway, **crawler variant** (breakable plaster section and anchor socket), **rat crack** variant | z02, z04 |
| | floor_wood_4x4 | 4 × 4 | intact, rotten hole, flooded | z00, z02, z03 |
| | roof_shingle | 4 × 4 slope 40° | ridge, gable end, hip, dormer; corrugated iron variant | z00, z02, z03 |
| | stair_interior_4m | 2 × 4, 4 m rise | wooden | z00, z02 |
| | cannery_line | 4 m segment | conveyor (animated), gutting table 2 m, salt bin 2 × 2, ice-house door | z02 |
| | hub hero buildings | composed | Lamplight Hotel (3 storeys, porch), Pell's Chandlery, Harbourmaster's Office, Coffin & Sons cold-house | z00, z02 |
| | street_props | 1–4 | gas lamp post, Model T Ford, horse cart, barrels, newspaper stand, fire hydrant, hand-pump | z00, z02 |
| **Farm** | fence_rail_4m | 4 × 1.2 h | wood, broken; **charge-stop** collision tagged for heifers | z03 |
| | drystone_wall_4m | 4 × 1 h | straight, corner, gap | z03 |
| | barn_bay_8m | 8 × 8 × 8 h | wall, door bay, hayloft floor, roof | z03 |
| | farmhouse_kit | clapboard set | porch 4 m, nursery interior dressing | z03 |
| | silo / windmill | 4 dia × 12 h / 3 × 14 h | collapsed silo variant | z03 |
| | crop_row_4m | 4 × 4 | grey corn tile, trampled variant | z03 |
| | apple_tree | 4 × 6 h | 3 gnarled variants + Hue-overgrown; glowing apple emissive | z03 |
| | stone_well | 2.5 dia | hero: well-pit with flake light | z03 |
| | farm_props | 1–2 | hay bale (cover), kerosene drum (explodable), scarecrow post (prop and spawn), survey tent 4 × 4, cart | z03 |
| **Church** | granite_wall_4m | 4 × 6 h, 0.8 thick | plain, buttress, lancet window, split/slumped | z04 |
| | nave_floor_4x4 | 4 × 4 | flagstone, cracked, slumped-tilted with water | z04 |
| | pew_4m | 4 × 1 | intact, broken, overturned (cover) | z04, z05 |
| | church_set | various | altar 4 × 2, pulpit 2 × 2, rood screen 4 m, column 1 dia × 8 h, gothic arch 4 m, stained window 2 × 6 (one Hue saint), organ pipes, votive rack (haven), bell | z04 |
| | churchyard | 1–4 | gravestones ×5, mausoleum 4 × 4, iron fence 4 m, lychgate 4 × 4 | z04 |
| **Undercroft & caves** | crypt_corridor_4m | 4 w × 3.5 h vault | straight, T, corner, end, stair 4 m | z04 |
| | crypt_niche_wall_4m | 4 × 3.5 h | loculi, ossuary shelving, bricked-up (secret) | z04 |
| | cave_wall_4m | 4 × 6 h | rock, wet, corner in/out; **coral-ribbed** cistern variant | z05, z04 |
| | cave_floor_4x4 | 4 × 4 | wet rock, flooded, ledge edge 1 m drop | z05 |
| | smugglers_tunnel_4m | 4 w × 3 h | timber props, lanterns | z05 |
| | arena_set | hero | pulpit-stone dais 10 m dia × 1.2 h with 4 stairs; stone pillar 2 dia × 10 h ×4; drowned pew ring arcs; braziers ×2; the Star fragment (6 m, chains and Hue-glass roots) | z05 |
| **Lighthouse** | tower_ring_segment | 8 dia, 4 h segments | base, mid, gallery; spiral stair core | z02b |
| | lamp_gallery | 18 dia floor | rail, 4 iron pillars 0.6 dia, Fresnel lens 4 m (hero, emissive Hue/clean flame states) | z02b |
| | keepers_cottage | stone + clapboard kit | 4 m modules | z02b |
| **Gameplay props** | waypoint_obelisk | 2 × 2 × 4 h | granite with brass star chart; inactive/active states | all |
| | haven_lamps | hero | hotel window lamp, harbourmaster's lamp, barn lantern, votive rack (unlit/lit states) | z00, z02, z03, z04 |
| | chests | 1–2 | common crate-chest, ornate strongbox, secret loose-board cache | all |
| | lore_pickups | <1 | letter, journal, newspaper, photograph, phonograph cylinder | all |
| | quest_props | <2 | signal lever, casebook desk, cradle, music box, spectroscope plates, sermon book lectern, salt barrel (breakable) | per zone |
| | spawner_sockets | — | rat crack (wall decal + mesh), crawler wall anchor, corner anchor for Unseen | z01, z02, z04, z05 |

**Kit counts by zone (rough):** z01 about 60 modules, z00 about 120 (hero buildings), z02 about 180, z02b about 50, z03 about 150 (mostly trees and fences), z04 about 200 (two submaps), z05 about 110.

## 7. Notes for the Level Builder

- Build each zone with an editor script from `zones.json → map_submaps[].layout_ascii`. Map each character to a kit category, then dress by hand. Place markers at `pos_m`.
- **Spawners:** `fixed_packs` and `elite_packs` become pack spawners with `template` and `monster_level`. Random packs are spawned at load from `random_packs` (min 20 m from fixed packs, havens and waypoints; never inside a haven's light radius of 12 m).
- **Safe havens:** a 12 m lit radius. No spawns inside it. Unseen despawn inside it. Unlit on first visit (except the hub); interact to relight (story beat).
- **Anchors:** crawler wall anchors on interior walls of z02 fish-houses and z04 crypts (3–4 per crawler pack); Unseen `U` points at sharp corners (needed for the Angle-Whelp); cover nodes on every `o` adjacent to walkable cells.
- **Water volumes:** `,` cells get a shallow-water trigger (movement and lightning modifiers). The z05 arena gets the 4-level water controller.
- **Transitions:** `<` and `>` are 8 m trigger volumes at the map edge. `^`/`v` are linked stair transitions; z04 surface and undercroft can share a scene with the undercroft at -8 m.
- **Camera:** isometric at about 50°; keep walls on the south side of rooms low or cut away (fade on occlusion).

## Objections to canon

None. One note: canon lists `z00_marrow_harbor` second in play order with id `z00`. I kept the ids exactly. The map order and `zones.json` list z01 first because the game starts there.
