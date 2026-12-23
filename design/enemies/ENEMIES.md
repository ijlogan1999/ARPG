# ENEMIES & BOSSES — Act I, Project Drowned Star

Owner: Enemies & Bosses agent. Status: draft for the Lead's reconciliation.
Machine form: `design/data_drafts/enemies.json`. Placement: `design/levels/LEVELS.md` and `design/data_drafts/zones.json`.
Binding canon: `design/CANON.md`. Lore names (factions, the Orchard-Father, the Lantern-Deacon, Tidebound, Hearers, the Gnawing Mother) are from `design/lore/WORLD_BIBLE.md` and `design/lore/ACT1_STORY.md`.

## 1. Design rules

**Who the enemies are.** Every human-shaped enemy was a person from Marrow Harbor or a visitor who touched the Star. They are **victims of contact**, never a race or a bloodline. Their clothes are real, named work clothes (stencilled names on oilskins, cannery number tags, wedding rings), so the player reads *neighbours*, not monsters. Four enemy families:

| Faction id | Who | Visual language |
|---|---|---|
| `tidebound` | Townsfolk who walked into the sea and came back (Lore: "The Walk") | Pearly blue-grey skin, water pouring from mouths and sleeves, gill slits, oilskins and cannery rubber |
| `congregation` | The Congregation of the Morning Below: Hearers (singers) and Hurd's armed cannery men | Seaweed-green stoles, salt-stiff surplices, fish-scale masks, sewn mouths |
| `hue` | Things drained or lit by the Hue at Thessaly Farm (Colour Out of Space thread) | Grey ash bodies, cracked-paint hides, Hue light leaking from inside |
| `under_hunger` | The Gnawing Mother's creatures in walls and foundations (Rats in the Walls thread). Not allied with the Star | Gnawed, pink-grey, bone and lath; avoid Hue light |

**Telegraphs.** Every dangerous attack has a ground decal or a clear body tell, a listed wind-up, and a counterplay. The decal is drawn at wind-up start and fills to its edge in exactly the wind-up time; damage lands when the fill completes.

| Damage type | Telegraph colour |
|---|---|
| `physical` | amber (warm bone-gold) |
| `fire` | ember orange |
| `cold` | brine cyan |
| `lightning` | white-violet arc |
| `eldritch` | the Hue (Art owns the shader: shifting violet / sick green) |

- **White pulsing rim**: can't be blocked by cover; you must leave the area or roll through it.
- **Double outline**: a grab.
- No decal wind-up is ever shorter than 0.35 s. Rare monsters have ×0.9 wind-ups.
- Accessibility: high-contrast telegraphs (solid white fill, coloured rim) and +10% telegraph size.

**Numbers.** Final stats = the Mechanics level formulas (`mechanics.json → monster_scaling`) × the Mechanics **rarity tier** (normal, magic, rare, unique, boss) × this doc's **archetype** multipliers (`life_mult`, `damage_mult`, `xp_mult`). A normal monster with archetype ×1.0 is the reference. An attack's `×hit` multiplies the monster's own hit. **Stagger** follows Mechanics: threshold = max life × the tier's stagger mult × this doc's `poise_mult` (0 = staggers on nearly any hit, 1.0 = reference, 2.0 = heavy). Staggered enemies take 20% more damage.

**Ailments used:** `bleed`, `burn`, `chill`, `freeze` (none of these monsters freeze the player; freeze is left for player skills), `shock` (none; lightning is the player's tool against wet enemies, see the negative lightning resistances), `dread`.

## 2. Roster

12 regular types, 1 named quest unique, 3 Unseen, 4 elites/mini-bosses, 1 Act boss.

| Id | Name | Tier | Role | Zones | Life × | Dmg × | Poise × |
|---|---|---|---|---|---|---|---|
| `enemy_tidebound_dockhand` | Tidebound Dockhand | regular | Melee fodder / shambler | z01, z02, z02b, z05 | 1.0 | 1.0 | 1.0 |
| `enemy_gill_gutter` | Gill-Touched Gutter | regular | Fast melee flanker | z02, z02b, z04 | 0.7 | 0.9 | 0.6 |
| `enemy_brine_spitter` | Brine Spitter | regular | Ranged artillery | z01, z02, z02b, z05 | 0.6 | 1.1 | 0.5 |
| `enemy_wall_rats` | Wall-Rats | regular | Swarm | z01, z02, z04, z05 | 0.12 | 0.25 | 0.0 |
| `enemy_lath_crawler` | Lath-Crawler | regular | Ambusher from the walls | z02, z04, z05 | 0.9 | 1.2 | 0.8 |
| `enemy_congregation_gunman` | Congregation Gunman | regular | Ranged suppressor with a Thompson gun; stands its ground | z02, z04, z05 | 0.9 | 1.0 | 0.8 |
| `enemy_hearer` | Hearer of the Congregation | regular | Caster and support ('choir acolyte') | z02, z03, z04, z05 | 0.8 | 1.1 | 0.5 |
| `enemy_hue_scarecrow` | Hue-Touched Scarecrow | regular | Disguised ambusher; wide melee arcs; tests spatial awareness in the fields | z03 | 1.2 | 1.1 | 1.2 |
| `enemy_blighted_heifer` | Blighted Heifer | regular | Charger | z03 | 2.0 | 1.4 | 1.5 |
| `enemy_grey_husk` | Grey Husk | regular | Weak horde fodder that bursts into Dread ash on death; rewards ranged kills and spacing | z03, z04 | 0.5 | 0.8 | 0.5 |
| `enemy_hue_moth_swarm` | Hue-Moth Swarm | regular | Flying swarm entity | z03, z04 | 0.8 | 0.6 | 0.0 |
| `enemy_drowned_diver` | Drowned Diver | regular | Heavy | z02b, z05 | 2.6 | 1.5 | 2.0 |
| `enemy_named_nell_greeley` | Nell Greeley, Who Sings to the Cradle | unique_named | Quest encounter for quest_s02_what_the_water_kept | z02 | 0.35 | 0.75 | — |
| `enemy_unseen_usher` | The Pale Usher | unseen | Stalker that teleports behind the player; the first Unseen most players meet | z02, z02b, z04 | 1.6 | 1.3 | 1.0 |
| `enemy_unseen_angle_whelp` | Angle-Whelp | unseen | Fast hunter that emerges from sharp corners (an offspring of the Angle-Walker) | z03, z04, z05 | 1.4 | 1.6 | 0.8 |
| `enemy_unseen_colour_that_walks` | The Colour That Walks | unseen | Rare, dangerous Unseen; a walking piece of the Hue | z03, z05 | 3.0 | 1.8 | 2.0 |
| `enemy_elite_unclassified` | The Unclassified | elite | Great skeleton of the ruined museum; an exhibit until somebody is close | z00a | 1.5 | 1.0 | 1.0 |
| `enemy_elite_wreck_captain` | The Wreck-Captain (Skipper Amos Teague) | elite | Optional elite of Grey Rock Light; beam-dodging duel | z02b | 1.4 | 0.9 | 1.0 |
| `enemy_mini_orchard_father` | Jonas Thessaly, the Orchard-Father | mini_boss | Mini-boss of the Hollow Fields; ring and row patterns, arena hazard management | z03 | 2.2 | 0.9 | 1.2 |
| `enemy_elite_lantern_deacon` | Deacon Absalom Hurd, the Lantern-Deacon | elite | Elite of the St | z04 | 1.6 | 0.95 | 1.0 |
| `enemy_boss_tide_bishop` | Father Josiah Crane, the Tide-Bishop | boss | Act I boss; three phases driven by the tide | z05 | 0.35 | 0.45 | 1.0 |

Roster by zone (regulars):

| Zone | Regulars | Unseen | Elite / boss |
|---|---|---|---|
| `z00a_museum_ruin` | husk, lath-crawler (as exhibits), others in small groups | — | The Unclassified |
| `z01_rail_cut` | dockhand, wall rats, spitter | — | (first rare dockhand) |
| `z02_saltworks` | dockhand, gutter, spitter, wall rats, lath-crawler, gunman, hearer | Usher | (Nell, named) |
| `z02b_lighthouse` | gutter, spitter, diver, dockhand | Usher | Wreck-Captain (optional) |
| `z03_hollow_fields` | scarecrow, heifer, husk, moth swarm, hearer | Angle-Whelp, Colour That Walks | Orchard-Father |
| `z04_st_brine` | gunman, hearer, gutter, husk, moth swarm, wall rats, lath-crawler | Usher, Angle-Whelp | Lantern-Deacon |
| `z05_cistern` | dockhand, spitter, diver, hearer, lath-crawler, gunman, wall rats | Angle-Whelp, Colour That Walks | Tide-Bishop |

## 3. Rarity, packs and monster modifiers

Life, damage, XP, stagger and Tonic charges per tier come from Mechanics (`monster_scaling.rarity`). This doc adds mods, drops and looks:

| Tier | Mechanics life / damage / XP | Mods | Item quantity / rarity | Look | Used by |
|---|---|---|---|---|---|
| normal | ×1 / ×1 / ×1 | 0 | — | — | all regulars |
| magic | ×2.5 / ×1.15 / ×2 | 1 | +60% / +30% | 1.05 scale, pale blue rim light | random magic packs |
| rare | ×6 / ×1.4 / ×5 | 2–3 | +250% / +100% | 1.12 scale, dirty yellow rim light, generated name, wind-ups ×0.9 | `E` packs, random rares |
| unique | ×18 / ×1.6 / ×15 | fixed | +300% / +150% | sickly green/violet rim light | Nell, the 3 elites |
| boss | ×120 / ×1.8 / ×60 | fixed | boss table | — | the Tide-Bishop |

- A magic pack is all magic (one mod rolled for the whole pack), max 4 magic members.
- A rare leads an escort of normals that stays within 12 m of it.
- Random-pack magic chance by zone: z01 0%, z02 8%, z02b 10%, z03 12%, z04 15%, z05 18%. Random rare chance: 0 / 3 / 4 / 5 / 6 / 7%. `E` markers on maps are always rare-led.
- Rare names: one prefix + one suffix, e.g. *Saltgrave Hookmaw*, *Lantern Psalm*, *Gallows Wick*. Prefixes: Saltgrave, Fathom, Tallow, Brack, Gallows, Hollow, Marrow, Weeping, Lantern, Dredge, Silt, Moth, Rust, Gaff, Pale. Suffixes: Hookmaw, Throat, Psalm, Keel, Lamp-Eater, Tide, Cradle, Gill, Whisper, Wick, Bell, Net, Hymn, Fathom, Shroud.

**Monster modifiers (11)**

| Id | Name | Rarity | Effect | Visual | Weight | Limits |
|---|---|---|---|---|---|---|
| `mod_brine_soaked` | Brine-Soaked | magic/rare | +40% maximum life; +30% cold resistance; leaves a 3 m brine puddle on death for 4 s (chills, -15% move speed). | constantly dripping, wet specular sheen, puddle trail | 100 | any |
| `mod_hue_touched` | Hue-Touched | magic/rare | Gains 30% of physical damage as extra eldritch damage; hits have +20% chance to inflict dread. | Hue light leaking from eyes and mouth | 90 | from z02 |
| `mod_whispering` | Whispering | magic/rare | Aura 8 m: player loses 0.6 Sanity/s while inside. Whisper text appears in the combat log while in range. | faint lip-movement, distortion halo; audio: layered whispers | 70 | from z02 |
| `mod_barnacled` | Barnacled | magic/rare | +60% armour, poise_mult x2, immune to bleed. | barnacle and shell crust on shoulders and back | 90 | any |
| `mod_gaunt` | Gaunt | magic/rare | +25% movement speed, +20% attack speed, -15% life. | stretched, too-thin limbs (scale Y 1.06, X 0.9) | 90 | any |
| `mod_hollow` | Hollow | magic/rare | On death bursts after 1.0 s: 2.5 m circle, eldritch 100% of a hit, dread. Telegraph: Hue circle on the corpse. | body caved in, light through cracks | 70 | any |
| `mod_kindred` | Kindred | rare | Allies within 10 m deal +20% damage and gain +15% movement speed. Stops if the bearer is staggered. | thin Hue threads linking the bearer to nearby allies | 60 | any |
| `mod_lamp_eater` | Lamp-Eater | magic/rare | Aura 10 m: player light radius -40%; extinguishes player-lit lamps and braziers it walks past (not safe havens). | lamps nearby gutter; the monster casts an oversized black shadow | 60 | any |
| `mod_tidebound_step` | Tidewalking | magic/rare | Every 6 s, if standing in water or a puddle, blinks up to 8 m to another water cell near the player (0.5 s ripple tell at the destination). | water ripples follow its feet even on dry ground | 60 | z02_saltworks, z02b_lighthouse, z04_st_brine, z05_cistern |
| `mod_many_mouthed` | Many-Mouthed | rare | 5% of damage dealt leeched as life; regenerates 2% life/s if not hit for 4 s. | extra mouths opening along the arms when it hits | 50 | any |
| `mod_star_marked` | Star-Marked | rare | Each hit has 20% chance to spawn a phantom copy of itself (hallucination rules) near the player, regardless of sanity. | a five-point mark burning on the forehead | 40 | from z03 |

## 4. Regular enemies

**No enemy runs away (Ian, 2026-12-23).** Nothing flees, backs off, side-steps, runs for cover or hides again once it has engaged. Ranged enemies walk up to their range, stand there and shoot, and switch to melee when the player comes within `melee_within_m`. Every ranged enemy therefore has a melee attack. Going home after the player has left the leash distance is not running away.

### Tidebound Dockhand — `enemy_tidebound_dockhand`

*Melee fodder / shambler. The tutorial enemy; teaches attacks, dodge and the first grab.*

| Stat | Value |
|---|---|
| Zones | `z01_rail_cut`, `z02_saltworks`, `z02b_lighthouse`, `z05_cistern` |
| Size | 1.85 m |
| Archetype life / damage / XP mult | ×1.0 / ×1.0 / ×1.0 |
| Move speed (m/s) | walk 1.6, chase 3.2 |
| Aggro radius | 14 m; leash 40 m |
| Preferred range | melee |
| Poise mult (stagger) | 1.0 |
| Resistances | physical 0, fire 0, cold +25%, lightning -25%, eldritch +10% |
| Sanity on first sight | -1 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Gaff Swing** `atk_dockhand_gaff_swing` | 2.2 | 0.7 | cone 90 deg, 2.5 m | physical | physical | 1.0 | bleed 15% | Step back out of the cone or roll through behind it. |
| **Lunge Grab** `atk_dockhand_lunge_grab` | 4.5 | 1.0 | line 4.5 m x 1.2 m, double outline (grab) | physical | physical | 1.4 | none | On hit holds the player 1.0 s (mash/any input shortens to 0.6 s); deals damage on release. Tutorial dodge prompt. Roll sideways; the lunge cannot turn. |

**Behaviour** — states: dormant → idle → wander → alert → chase → attack → stagger → dead. Dormant: lying face-down in water or slumped on train seats; rises in 1.4 s when player enters 6 m (or pack alerted). Idle: stands swaying, facing the sea. Alert: head snaps toward the player (0.4 s), gurgling call alerts packmates within 10 m. Chase: lurch, path straight. Attack: gaff swing at <=2.2 m, lunge grab if 3-4.5 m and cooldown ready. Never flees. Stagger interrupts any wind-up.

**Packs:** 3–6; typical: 4 dockhands, often + 1 brine spitter.

**Look.** *Silhouette:* Broad dockworker in oilskin coat and sou'wester, gaff hook in right hand, head tilted too far back. *What is wrong:* It never breathes in; water pours steadily from its mouth and sleeves even on dry land. Its reflection in puddles stands upright while it stoops. Pale blue-grey skin with a pearly sheen in the Hue; clothes are real work clothes, patched and named (stencilled names on coats: the Tidebound were neighbours).

**Animations:** `idle_sway`, `dormant_facedown`, `dormant_rise`, `walk_shamble`, `chase_lurch`, `attack_gaff_swing`, `attack_lunge`, `grab_hold_loop`, `grab_release`, `hit_react_light`, `stagger`, `death_collapse_splash`, `alert_headsnap`

**SFX:** `sfx_dockhand_idle_gurgle`, `sfx_dockhand_footstep_wet`, `sfx_dockhand_alert_call`, `sfx_dockhand_gaff_whoosh`, `sfx_dockhand_gaff_impact`, `sfx_dockhand_lunge`, `sfx_dockhand_grab`, `sfx_dockhand_hit`, `sfx_dockhand_death_splash`


### Gill-Touched Gutter — `enemy_gill_gutter`

*Fast melee flanker. Punishes standing still; teaches watching your back.*

| Stat | Value |
|---|---|
| Zones | `z02_saltworks`, `z02b_lighthouse`, `z04_st_brine` |
| Size | 1.6 m |
| Archetype life / damage / XP mult | ×0.7 / ×0.9 / ×0.9 |
| Move speed (m/s) | walk 2.2, chase 4.8 |
| Aggro radius | 16 m; leash 45 m |
| Preferred range | melee |
| Poise mult (stagger) | 0.6 |
| Resistances | physical 0, fire -10%, cold +30%, lightning -20%, eldritch 0 |
| Sanity on first sight | -1 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Fillet Flurry** `atk_gutter_fillet_flurry` | 2.0 | 0.45 | tell only: knives flash amber; 3 quick slashes, small cone 70 deg 2 m decal on final slash | physical | physical | 0.45 ×3 hits | bleed 25% | Roll away after the first flash; each hit is weak alone. |
| **Leap Slash** `atk_gutter_leap_slash` | 9 | 0.8 | circle 1.5 m at landing point | physical | physical | 1.2 | bleed 40% | Move off the landing circle; it lands helpless for 0.9 s. |

**Behaviour** — states: idle → alert → circle_flank → attack → stagger → dead. Idle: hunched over a gutting table, working at nothing. Alert: hiss. Circle_flank: circles toward the player's back 120 deg arc while closing in from 4-6 m (AI gets a 'behind' bonus score). Inside 4 m it stays on the player and attacks. Never flees.

**Packs:** 4–8; typical: 5 gutters, or 3 gutters + 2 spitters.

**Look.** *Silhouette:* Thin, hunched cannery worker in a rubber apron and long gloves, two fillet knives, moves low. *What is wrong:* Ruffled gill slits run from jaw to collarbone and open and close out of rhythm with each other. When it runs it drops to all fours for a few strides, then rises without slowing. Eyes wide-set and unblinking. Apron stained with old scales. Cannery number tag still pinned to the chest.

**Animations:** `idle_gutting`, `alert_hiss`, `run_low`, `run_allfours_transition`, `circle_strafe_l`, `circle_strafe_r`, `attack_flurry_3hit`, `attack_leap_windup`, `attack_leap_air`, `attack_leap_land`, `hit_react_light`, `stagger`, `death_twitch`

**SFX:** `sfx_gutter_idle_scrape`, `sfx_gutter_hiss`, `sfx_gutter_footstep_slap`, `sfx_gutter_knife_flash`, `sfx_gutter_slash`, `sfx_gutter_leap`, `sfx_gutter_land`, `sfx_gutter_gill_flutter`, `sfx_gutter_hit`, `sfx_gutter_death`


### Brine Spitter — `enemy_brine_spitter`

*Ranged artillery. Lobbed area attacks behind melee lines; teaches reading ground decals.*

| Stat | Value |
|---|---|
| Zones | `z01_rail_cut`, `z02_saltworks`, `z02b_lighthouse`, `z05_cistern` |
| Size | 1.7 m |
| Archetype life / damage / XP mult | ×0.6 / ×1.1 / ×1.0 |
| Move speed (m/s) | walk 1.4, chase 2.6 |
| Aggro radius | 22 m; leash 45 m |
| Preferred range | [9, 14] |
| Poise mult (stagger) | 0.5 |
| Resistances | physical -10%, fire 0, cold +50%, lightning -25%, eldritch 0 |
| Sanity on first sight | -1 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Brine Glob** `atk_spitter_brine_glob` | 16 | 1.1 | circle 2 m at the target point, drawn at wind-up start; throat sac glows cyan; projectile flight 0.9 s (decal stays until impact) | cold | cold | 1.1 | chill 60% | Leaves a 2 m brine puddle for 3 s (chill ground, -15% move speed). Aims at the player's position at wind-up start, so moving always dodges it. Keep moving; close in and it has to fight hand to hand. |
| **Bile Spray** `atk_spitter_bile_spray` | 4 | 0.6 | cone 60 deg, 4 m | cold | cold | 0.9 | chill 100% | Approach from the side or wait for the spray before closing. |
| **Webbed Claw** `atk_spitter_webbed_claw` | 2.2 | 0.6 | cone 80 deg, 2.4 m | physical | physical | 0.8 | bleed 15% | Step out of the cone; it is slow to turn. |

**Behaviour** — states: idle → alert → chase → hold → attack → melee → stagger → dead. Chase: walks up until it is within range and sees the player. Hold: stands still and lobs globs. Melee: when the player is within 5 m it comes at them with Webbed Claw and Bile Spray; it lobs again once they are more than 7 m away or it cannot reach them for 2.5 s. It never backs away.

**Packs:** 1–3; typical: support: 1-2 per melee pack; spitter nest of 3 on rooftops/ledges.

**Look.** *Silhouette:* Bloated, waddling figure with a huge pouched throat like a pelican's, slung low to the chest. *What is wrong:* The throat sac is translucent and lit faint cyan from inside; small things swim in it. When it spits, the sac empties and refills from nowhere. Fishwife's shawl or sailor's jersey stretched over a swollen body. Cheeks split back toward the ears.

**Animations:** `idle_breathe_sac`, `alert`, `walk_waddle`, `attack_glob_windup`, `attack_glob_spit`, `attack_claw`, `attack_spray`, `hit_react_light`, `stagger`, `death_sac_burst`

**SFX:** `sfx_spitter_slosh_idle`, `sfx_spitter_alert`, `sfx_spitter_sac_fill`, `sfx_spitter_spit`, `sfx_spitter_glob_impact`, `sfx_spitter_puddle_hiss`, `sfx_spitter_spray`, `sfx_spitter_hit`, `sfx_spitter_death_burst`


### Wall-Rats — `enemy_wall_rats`

*Swarm. Streams of weak fast units from a destroyable wall crack; rewards area damage. The Rats in the Walls nod (Gnawing Mother thread).*

| Stat | Value |
|---|---|
| Zones | `z01_rail_cut`, `z02_saltworks`, `z04_st_brine`, `z05_cistern` |
| Size | 0.3 m |
| Archetype life / damage / XP mult | ×0.12 / ×0.25 / ×0.15 |
| Move speed (m/s) | walk 3.0, chase 6.0 |
| Aggro radius | 12 m; leash 25 m |
| Preferred range | melee |
| Poise mult (stagger) | 0.0 |
| Resistances | physical 0, fire -30%, cold 0, lightning 0, eldritch +20% |
| Sanity on first sight | -0 |

**Spawner `enemy_wall_rats_crack` (Gnawed Crack):** life ×0.5, holds 12–18 rats; emits 4 rats every 1.2 s while the player is within 14 m until empty; destroying the crack (it is targetable, poise n/a) stops the stream and grants 2x rat XP.

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Nip** `atk_rats_nip` | 0.8 | 0.25 | none (tell: squeal) | physical | physical | 1.0 | bleed 10% | Area damage; destroy the crack. |
| **Swarm Climb** `atk_rats_swarm_climb` | 0.5 | 1.5 | rats visibly climbing the player's legs; HUD buff icon | physical | physical | 0.5 | none | If 6+ rats touch the player for 1.5 s: -20% movement speed until shaken. A dodge roll shakes all of them off and kills 2. Dodge roll. |

**Behaviour** — states: emerge → swarm → attack → dead. Boids flocking. They keep coming until all are dead. In z04 undercroft they belong to the Gnawing Mother, not the Star: they shy away from the Hue (avoid eldritch ground) and swarm toward Tidebound too (they will bite enemies at 25% rate).

**Packs:** 12–18; typical: 1 Gnawed Crack, sometimes with a Lath-Crawler.

**Look.** *Silhouette:* Rats, many, moving as a carpet. *What is wrong:* They move in synchronised waves like one animal; tails have too many joints, some feet are like tiny human hands. When they turn, they turn in a perfect geometric spiral. Brown-grey, gnawed ears. In the undercroft their eyes reflect no light at all.

**Animations:** `emerge_from_crack`, `run_loop`, `attack_nip`, `climb_player`, `death_flip`

**SFX:** `sfx_rats_crack_scratch_loop`, `sfx_rats_emerge_pour`, `sfx_rats_squeal`, `sfx_rats_swarm_loop`, `sfx_rats_nip`, `sfx_rats_shake_off`, `sfx_rats_death_squeak`, `sfx_rats_crack_destroyed`


### Lath-Crawler — `enemy_lath_crawler`

*Ambusher from the walls. Bursts out of plaster with a knockback, then stays out and fights.*

| Stat | Value |
|---|---|
| Zones | `z02_saltworks`, `z04_st_brine`, `z05_cistern` |
| Size | 2.4 m — 2.4 m long, 0.6 m high when crawling; 1.9 m when it rears |
| Archetype life / damage / XP mult | ×0.9 / ×1.2 / ×1.2 |
| Move speed (m/s) | walk 2.4, chase 4.2 |
| Aggro radius | 10 m (ambush trigger 6 m); leash 30 m |
| Preferred range | melee |
| Poise mult (stagger) | 0.8 |
| Resistances | physical +10%, fire -25%, cold 0, lightning 0, eldritch +30% |
| Sanity on first sight | -2 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Wall Burst** `atk_crawler_wall_burst` | 5 | 0.9 | line 5 m x 1.5 m from the wall; plaster cracks visibly along the decal | physical | physical | 1.3 | none | Knockback 3 m. Opening move from hiding. Cracking plaster and a scratching sound give the warning; roll along the wall. |
| **Rake** `atk_crawler_rake` | 2.5 | 0.55 | cone 100 deg, 2.5 m | physical | physical | 1.0 | bleed 20% | Back off; it has short reach. |
| **Pin** `atk_crawler_pin` | 1.5 | 1.0 | circle 1.2 m on the player; only used on a knocked-down or rooted target | physical | physical | 1.8 | bleed 50% | Roll as soon as you stand up. |

**Behaviour** — states: hidden_in_wall → burst → chase → attack → stagger → dead. Placed at wall anchor sockets (Level Builder: 'crawler_wall' markers on interior walls). Hidden: invisible, scratching sound within 10 m. Burst when the player passes within 6 m. Once out it stays out and fights; it never goes back into the wall.

**Packs:** 1–3; typical: 2 crawlers + 1 Gnawed Crack of Wall-Rats.

**Look.** *Silhouette:* Long, flat, ladder-like body, limbs with extra elbows, scuttles on walls and ceilings. *What is wrong:* Its face is on its underside; when it rears up to attack, the face looks up at you from its belly. Plaster and horsehair are stuck in its joints, as if it grew inside the wall. Grey-white, bony, lath strips fused into its ribs. In the undercroft it is pinker and gnawed: Gnawing Mother, not the Star.

**Animations:** `hidden_idle (none)`, `burst_from_wall`, `crawl_floor`, `crawl_wall`, `crawl_ceiling`, `rear_up`, `attack_rake`, `attack_pin`, `hit_react`, `stagger_flip`, `death_curl`, `awaken (off a museum stand)`

**SFX:** `sfx_crawler_scratch_loop`, `sfx_crawler_plaster_crack`, `sfx_crawler_burst`, `sfx_crawler_skitter`, `sfx_crawler_rake`, `sfx_crawler_pin`, `sfx_crawler_retreat`, `sfx_crawler_hit`, `sfx_crawler_death`


### Congregation Gunman — `enemy_congregation_gunman`

*Ranged suppressor with a Thompson gun; stands its ground. Human Hearer recruited from Hurd's cannery men. Teaches breaking line of sight.*

| Stat | Value |
|---|---|
| Zones | `z02_saltworks`, `z04_st_brine`, `z05_cistern` |
| Size | 1.8 m |
| Archetype life / damage / XP mult | ×0.9 / ×1.0 / ×1.1 |
| Move speed (m/s) | walk 1.8, chase 3.6 |
| Aggro radius | 24 m; leash 50 m |
| Preferred range | [8, 16] |
| Poise mult (stagger) | 0.8 |
| Resistances | physical 0, fire 0, cold 0, lightning 0, eldritch +15% |
| Sanity on first sight | -0 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Tommy Burst** `atk_gunman_tommy_burst` | 16 | 0.9 | cone 30 deg x 16 m; muzzle glow; the cone then sweeps 30 deg toward the player's movement during the 1.2 s burst | physical | physical | 0.18 ×12 hits | bleed 5% | Bullets are blocked by cover props (o) and walls. Break line of sight behind cover; close in during the 1.0 s reload. |
| **Pistol Whip** `atk_gunman_pistol_whip` | 2.0 | 0.5 | tell only | physical | physical | 0.7 | none | Weak; punishable. |
| **Bottle Bomb** `atk_gunman_bottle_bomb` | 12 | 1.0 | circle 2.5 m at target point | fire | fire | 0.8 | burn 80% | Only z04+ (or rare gunmen anywhere). Leaves burning ground 4 s. Leave the circle; don't fight in the fire. |

**Behaviour** — states: guard → alert → chase → hold → attack → reload → melee → stagger → dead. Guard: stands at post, smoking. Alert: shouts, alerts all packmates within 20 m. Chase: walks up until it is within 16 m and sees the player. Hold: stands and fires Tommy Burst, or throws a Bottle Bomb. Reload 1.0 s (exposed). Melee: when the player is within 4 m it goes at them with Pistol Whip; it fires again once they are more than 6 m away or it cannot reach them for 2.5 s. It never backs away.

**Packs:** 2–4; typical: 2-3 gunmen; or 2 gunmen + 1 Hearer + 2 gutters (a Congregation cell).

**Look.** *Silhouette:* Man in a three-piece suit under an oilskin coat, fedora, Thompson with drum magazine. Normal human proportions. *What is wrong:* Wears a pale fish-scale mask made in the cannery. The mask breathes: its gill-slits flutter when he's still. Up close his own breathing is perfectly in time with all the other gunmen's. Seaweed-green stole of the Congregation over the suit. Ordinary men from town; some wear wedding rings.

**Animations:** `idle_smoke`, `alert_shout`, `run_rifle`, `fire_burst_loop`, `reload`, `throw_bottle`, `pistol_whip`, `strafe_l`, `strafe_r`, `hit_react`, `stagger`, `death_fall_back`

**SFX:** `sfx_gunman_alert_shout`, `sfx_gunman_footstep`, `sfx_gunman_tommy_spinup`, `sfx_gunman_tommy_loop`, `sfx_gunman_tommy_tail`, `sfx_gunman_reload`, `sfx_gunman_bullet_impact_wood`, `sfx_gunman_bullet_impact_stone`, `sfx_gunman_bottle_throw`, `sfx_gunman_bottle_shatter_fire`, `sfx_gunman_whip`, `sfx_gunman_mask_breathe`, `sfx_gunman_hit`, `sfx_gunman_death`


### Hearer of the Congregation — `enemy_hearer`

*Caster and support ('choir acolyte'). Eldritch bolts, buffs and wards allies; interruptible.*

| Stat | Value |
|---|---|
| Zones | `z02_saltworks`, `z03_hollow_fields`, `z04_st_brine`, `z05_cistern` |
| Size | 1.7 m |
| Archetype life / damage / XP mult | ×0.8 / ×1.1 / ×1.2 |
| Move speed (m/s) | walk 1.5, chase 3.0 |
| Aggro radius | 20 m; leash 45 m |
| Preferred range | [10, 14] |
| Poise mult (stagger) | 0.5 |
| Resistances | physical 0, fire 0, cold +20%, lightning 0, eldritch +40% |
| Sanity on first sight | -1 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Drowning Word** `atk_hearer_drowning_word` | 18 | 0.8 | glowing Hue orb in the mouth; slow projectile (9 m/s), slight homing (25 deg/s) | eldritch | eldritch | 1.0 | dread 30% | Sidestep late; it turns slowly. |
| **Hymn of the Deep** `atk_hearer_hymn_of_the_deep` | 12 | 0.5; channel 3.0 s | Hue ring 12 m around the Hearer, notes of light rising | eldritch | none | 0 | none | Allies in range gain +25% attack speed and 1% life regen/s for 8 s. Cancelled if the Hearer is staggered during the channel (its low poise_mult makes this easy). Hit it hard while it sings, or kill it first. |
| **Tide Ward** `atk_hearer_tide_ward` | 14 | 1.2 | a thin water thread to the ally | cold | none | 0 | none | Ally gains a ward equal to 30% of its max life for 6 s (visible water bubble). Kill the Hearer; the ward pops on its death. |
| **Cold Hands** `atk_hearer_cold_hands` | 2.2 | 0.7 | cone 80 deg, 2.4 m; the hands glow the Hue | eldritch | eldritch | 0.8 | dread 15% | Step out of the cone and hit back; it is easily staggered. |

**Behaviour** — states: kneel_passive → idle_pray → alert → chase → hold → buff → attack → melee → stagger → dead. Idle: kneels, singing. Alert: stands and sings louder (alerts within 15 m). Buff when 3+ allies are engaged. Melee: when the player is within 4 m it goes at them with Cold Hands; it casts again once they are more than 6 m away or it cannot reach them for 2.5 s. It never backs away. In z05 the 'kneel_passive' state is used: kneeling Hearers do NOT aggro unless hit or a packmate is hit within 8 m; killing a passive Hearer costs the player 2 Sanity (story choice from Lore).

**Packs:** 1–3; typical: 1-2 Hearers supporting dockhands, gutters or gunmen.

**Look.** *Silhouette:* Townsperson in a salt-stiffened surplice over everyday clothes, wet hair, hands open. *What is wrong:* Their mouths are sewn shut with fishing line, yet they sing; the voice comes from their chests. When they die, the singing goes on for three seconds. Pearly, cold skin; some still carry hymnals; a few wear the green stole. Victims, not villains: men and women of all ages.

**Animations:** `kneel_sing_loop`, `kneel_to_stand`, `idle_pray`, `walk`, `cast_word`, `channel_hymn_loop`, `cast_ward`, `attack_hands`, `hit_react`, `stagger`, `death_kneel_forward`

**SFX:** `sfx_hearer_hum_loop`, `sfx_hearer_alert_chord`, `sfx_hearer_word_cast`, `sfx_hearer_word_travel`, `sfx_hearer_word_impact`, `sfx_hearer_hymn_channel`, `sfx_hearer_ward_cast`, `sfx_hearer_ward_pop`, `sfx_hearer_blink`, `sfx_hearer_hit`, `sfx_hearer_death_song_tail`


### Hue-Touched Scarecrow — `enemy_hue_scarecrow`

*Disguised ambusher; wide melee arcs; tests spatial awareness in the fields.*

| Stat | Value |
|---|---|
| Zones | `z03_hollow_fields` |
| Size | 2.3 m |
| Archetype life / damage / XP mult | ×1.2 / ×1.1 / ×1.2 |
| Move speed (m/s) | walk 1.8, chase 3.4 |
| Aggro radius | 7 m; leash 35 m |
| Preferred range | melee |
| Poise mult (stagger) | 1.2 |
| Resistances | physical +15%, fire -40%, cold +10%, lightning 0, eldritch +40% |
| Sanity on first sight | -2 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Sickle Reap** `atk_scarecrow_sickle_reap` | 3.0 | 0.8 | half-circle 180 deg, 3 m | physical | physical | 1.1 | bleed 30% | Get behind it; the reap only covers the front. |
| **Seed Blast** `atk_scarecrow_seed_blast` | 8 | 0.9 | cone 45 deg, 8 m | eldritch | eldritch | 0.9 | dread 25% | Step out of the narrow cone. |
| **Pole Vault** `atk_scarecrow_pole_vault` | 10 | 0.7 | circle 2 m at landing point | physical | physical | 1.0 | none | Gap closer; knockdown 0.6 s. Move off the circle. |

**Behaviour** — states: disguised → awaken → chase → attack → stagger → dead. Disguised: stands on its post as set dressing. Its head slowly turns to follow the player (the tell). Awaken when the player enters 7 m or it is hit: tears free over 1.2 s; first-time awaken costs the player 2 Sanity. Several 'real' scarecrow props in the fields never wake (dread). Never flees.

**Packs:** 2–3; typical: 2-3 scarecrows in a field row, sometimes with Grey Husks.

**Look.** *Silhouette:* Too-tall scarecrow (2.3 m), burlap head, coat on a crossbar, a sickle, a long pole on its back. *What is wrong:* Its stuffing is grey crop that glows the Hue. The painted face has a different expression every time it comes back on screen (swap face texture while off-camera). Old farm coat of Jonas Thessaly's hired men; straw hands with real human fingernails pushed through.

**Animations:** `disguised_idle_headturn`, `awaken_tear_free`, `walk_stilt`, `run_lope`, `attack_reap`, `attack_seed_blast`, `attack_vault`, `hit_react`, `stagger`, `death_collapse_straw`

**SFX:** `sfx_scarecrow_creak_idle`, `sfx_scarecrow_awaken_rip`, `sfx_scarecrow_footstep_straw`, `sfx_scarecrow_reap`, `sfx_scarecrow_seed_blast`, `sfx_scarecrow_vault`, `sfx_scarecrow_hit_burlap`, `sfx_scarecrow_death`


### Blighted Heifer — `enemy_blighted_heifer`

*Charger. Big, telegraphed line charge that stuns itself on walls; teaches using terrain.*

| Stat | Value |
|---|---|
| Zones | `z03_hollow_fields` |
| Size | 1.5 m — 1.5 m at shoulder, 2.6 m long |
| Archetype life / damage / XP mult | ×2.0 / ×1.4 / ×2.0 |
| Move speed (m/s) | walk 2.0, chase 3.5, charge 9.0 |
| Aggro radius | 18 m; leash 50 m |
| Preferred range | melee |
| Poise mult (stagger) | 1.5 |
| Resistances | physical +20%, fire -20%, cold 0, lightning 0, eldritch +25% |
| Sanity on first sight | -2 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Stampede** `atk_heifer_stampede` | 18 | 1.4 | line 18 m x 2.5 m, fills from the heifer; pawing ground | physical | physical | 1.5 | none | Knockdown 0.8 s. If the charge hits a wall, fence or cover prop it stuns itself for 2.0 s and takes +30% damage. Stand in front of a fence or wall and sidestep at the last moment. |
| **Horn Toss** `atk_heifer_horn_toss` | 2.5 | 0.8 | cone 90 deg, 2.5 m | physical | physical | 1.0 | none | Knock-up 0.5 s. Fight it from the side. |
| **Wrong Bellow** `atk_heifer_bellow` | 8 | 1.0 | circle 8 m around itself, Hue edge | eldritch | eldritch | 0.4 | dread 50% | -3 Sanity on hit. Leave the 8 m circle. |

**Behaviour** — states: graze → alert → charge_windup → charge → recover → stunned → melee → stagger → dead. Graze: head down, chewing grey grass. Alert: head up, does not blink. Charge if player 6-18 m with clear path; else melee or bellow. Stunned if charge collides. Herd behaviour: if two heifers, the second charges 1.0 s after the first on a parallel line.

**Packs:** 1–2; typical: 1-2 heifers + 3 Grey Husks.

**Look.** *Silhouette:* Dairy cow, emaciated and too long, head low. *What is wrong:* Grey-white hide cracks like dried paint, flank peels open to Hue light. Too many teeth, and they are human molars. Its legs bend slightly the wrong way at the hock. Thessaly's herd. Brass bell on a rotting collar that never rings.

**Animations:** `graze_loop`, `alert_headup`, `walk`, `trot`, `charge_windup_paw`, `charge_loop`, `charge_hit_wall_stun`, `stun_loop`, `attack_horn_toss`, `bellow`, `hit_react`, `stagger`, `death_fall_side`

**SFX:** `sfx_heifer_chew`, `sfx_heifer_alert_snort`, `sfx_heifer_paw`, `sfx_heifer_charge_hooves_loop`, `sfx_heifer_wall_impact`, `sfx_heifer_horn`, `sfx_heifer_bellow_wrong`, `sfx_heifer_hit`, `sfx_heifer_death`


### Grey Husk — `enemy_grey_husk`

*Weak horde fodder that bursts into Dread ash on death; rewards ranged kills and spacing.*

| Stat | Value |
|---|---|
| Zones | `z03_hollow_fields`, `z04_st_brine` |
| Size | 1.7 m |
| Archetype life / damage / XP mult | ×0.5 / ×0.8 / ×0.6 |
| Move speed (m/s) | walk 1.2, chase 2.6 |
| Aggro radius | 12 m; leash 35 m |
| Preferred range | melee |
| Poise mult (stagger) | 0.5 |
| Resistances | physical -10%, fire 0, cold 0, lightning 0, eldritch +50% |
| Sanity on first sight | -2 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Grasp** `atk_husk_grasp` | 1.6 | 0.6 | tell only (arms raise) | physical | physical | 1.0 | dread 15% | Kill it before it reaches you. |
| **Ash Burst (on death)** `atk_husk_ash_burst` | 0 | 1.0 | circle 2.5 m on the corpse, grey-Hue swirl | eldritch | eldritch | 0.8 | dread 60% | -2 Sanity on hit. Bursts do not chain. Kill from range or step away after the kill. |

**Behaviour** — states: wander_skyward → alert → shamble → attack → dead_burst. Wander: aimless, always staring up at the sky. Even while attacking, the head stays tilted up. Grouped husks move in a loose crowd.

**Packs:** 5–10; typical: 6-8 husks, or 3 escorting a heifer.

**Look.** *Silhouette:* Farmhand in overalls or a farm wife in a print dress, slack, head tilted back. *What is wrong:* Completely grey, like ash or old newsprint; they crumble as they walk and leave dust trails. Their eyes are just holes with faint Hue light deep inside. People drained by the Colour: the Thessaly hands and neighbours. Some hold tools they have forgotten how to use.

**Animations:** `wander_skyward`, `alert`, `shamble`, `attack_grasp`, `hit_react_crumble`, `death_ash_collapse`

**SFX:** `sfx_husk_crumble_loop`, `sfx_husk_alert_breath`, `sfx_husk_footstep_dust`, `sfx_husk_grasp`, `sfx_husk_hit_crumble`, `sfx_husk_ash_burst`


### Hue-Moth Swarm — `enemy_hue_moth_swarm`

*Flying swarm entity. Hard to hit with single-target physical; weak to fire; drawn to light (counterplay).*

| Stat | Value |
|---|---|
| Zones | `z03_hollow_fields`, `z04_st_brine` |
| Size | 2.5 m — cloud 2-3 m diameter |
| Archetype life / damage / XP mult | ×0.8 / ×0.6 / ×1.0 |
| Move speed (m/s) | walk 2.0, chase 3.8 |
| Aggro radius | 15 m; leash 40 m |
| Preferred range | melee |
| Poise mult (stagger) | 0.0 (stagger-immune) |
| Resistances | physical +40%, fire -50%, cold 0, lightning 0, eldritch +60% |
| Sanity on first sight | -1 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Engulf** `atk_moth_engulf` | 1.5 | 0.0 | the cloud itself (glows brighter when within 1.5 m) | eldritch | eldritch | 0.5 | dread 10% | Ticks every 0.5 s while overlapping. Keep moving; it is slower than you. |
| **Dust Veil** `atk_moth_dust_veil` | 4 | 1.0 | circle 4 m around the swarm | eldritch | eldritch | 0.3 | none | Player light radius -50% and 10% chance to miss for 4 s. Leave the circle. |

**Behaviour** — states: drift → alert → pursue → engulf → lure_to_light → split → dead. Drawn to light: if the player is within 6 m of a lit lamp, brazier or a fire-skill effect, the swarm diverts to that light for 3 s (vulnerable, +25% damage taken). At 50% life it splits into two half-size swarms with half the remaining life each (no further splits). Flies over water and low walls.

**Packs:** 1–3; typical: 1-2 swarms mixed into husk or scarecrow packs.

**Look.** *Silhouette:* A churning cloud of thumb-sized moths, lit from within. *What is wrong:* When it hovers still, the moths briefly arrange into a face, someone's face, that the player has never met. Wings dusted with the Hue; the dust falls and sticks to the ground in faint glowing streaks.

**Animations:** `drift_loop (VFX-driven)`, `pursue_stream`, `engulf_wrap`, `veil_burst`, `face_form`, `split`, `death_scatter_fall`

**SFX:** `sfx_moth_flutter_loop`, `sfx_moth_alert_rush`, `sfx_moth_engulf_loop`, `sfx_moth_veil_burst`, `sfx_moth_face_whisper`, `sfx_moth_split`, `sfx_moth_burn_crackle`, `sfx_moth_death_fall`


### Drowned Diver — `enemy_drowned_diver`

*Heavy. Slow, armoured, high poise; teaches stagger-building and spacing. Weak to lightning.*

| Stat | Value |
|---|---|
| Zones | `z02b_lighthouse`, `z05_cistern` |
| Size | 2.1 m |
| Archetype life / damage / XP mult | ×2.6 / ×1.5 / ×2.5 |
| Move speed (m/s) | walk 1.6, chase 2.2 |
| Aggro radius | 14 m; leash 40 m |
| Preferred range | melee |
| Poise mult (stagger) | 2.0 |
| Resistances | physical +30%, fire +10%, cold +50%, lightning -40%, eldritch +10% |
| Sanity on first sight | -2 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Lead-Boot Stomp** `atk_diver_boot_stomp` | 3.5 | 1.3 | circle 3.5 m around itself | physical | physical | 1.2 | none | Stun 0.5 s. Leave the circle or roll out. |
| **Wrench Swing** `atk_diver_wrench_swing` | 2.8 | 0.9 | cone 120 deg, 2.8 m | physical | physical | 1.3 | none | Stay out of the front arc. |
| **Air-Hose Lash** `atk_diver_hose_lash` | 10 | 1.0 | line 10 m x 1.5 m | physical | physical | 0.8 | none | Pulls the player 3 m toward the diver. Sidestep the line. |
| **Helmet Flood** `atk_diver_helmet_flood` | 5 | 1.5 | circle 5 m, white pulsing rim (must leave) | cold | cold | 1.4 | chill 100% | Once, at <50% life: the faceplate cracks and floods the area; leaves water 5 s (-15% move speed). Run out of the circle when the faceplate cracks. |

**Behaviour** — states: idle_dormant → alert → advance → attack → enraged → stagger → dead. Idle: standing still, faceplate dark. Alert: faceplate lights the Hue. Advance: slow; does not flinch on light hits (heavy armour), but filling its stagger bar staggers it for 1.5 s (override of the normal 0.5 s). Enraged at <30%: +20% attack speed. Never flees.

**Packs:** 1–2; typical: 1 diver + 3 dockhands, or 2 divers + 2 spitters.

**Look.** *Silhouette:* Hard-hat diver in a brass helmet and swollen canvas suit, lead boots, a giant wrench, a hose trailing behind. *What is wrong:* The hose isn't attached to the helmet; it goes into the back of the neck under the suit and pulses. The porthole shows only dark water, and sometimes one eye, too close to the glass. Salvage divers sent to find what fell; they found it. Barnacles on the boots, dented brass.

**Animations:** `idle_dormant`, `alert_faceplate_light`, `walk_heavy`, `attack_stomp`, `attack_wrench`, `attack_hose_lash`, `helmet_flood`, `enraged_roar`, `hit_react_heavy`, `stagger_heavy`, `death_kneel_fall`

**SFX:** `sfx_diver_helmet_breath_loop`, `sfx_diver_footstep_lead`, `sfx_diver_alert_valve`, `sfx_diver_stomp`, `sfx_diver_wrench_swing`, `sfx_diver_wrench_impact`, `sfx_diver_hose_crack`, `sfx_diver_glass_crack`, `sfx_diver_flood_burst`, `sfx_diver_hit_brass`, `sfx_diver_death`


### Named quest unique

### Nell Greeley, Who Sings to the Cradle — `enemy_named_nell_greeley`

- **Base:** `enemy_hearer`. Quest encounter for quest_s02_what_the_water_kept. Non-hostile if the player says her name (flag_nell_named); otherwise a short unique-monster fight.
- **Zone:** z02_saltworks. Mechanics tier `unique`; archetype life ×0.35, damage ×0.75, XP ×0.7 (about 6× a normal Hearer's life).
- Uses the Hearer attacks; Drowning Word fires 3 projectiles in a 30 deg fan. Once, at 50% life, she sings 3 Gill-Touched Gutters up through the net-loft floor.
- **Look:** Woman in a net-mender's smock rocking an empty cradle. *Wrong:* The cradle rocks on its own after she stands up.
- **Drop:** Nell's ring (quest item) always.


## 5. Sanity-driven enemies: phantoms and the Unseen

### 5.1 Hallucinations (phantoms)

**Mechanics owns the rules** (MECHANICS doc §5.5, `mechanics.json → sanity.hallucinations` and `sanity.thresholds`): roll interval, chance and group size per threshold; pack-add chance; 8–14 m spawn distance; max 6 alive; 20 s lifetime; 1 life; Sanity damage of 3 / 4 / 6 per hit for normal / magic / rare looks; no XP, loot or Tonic charges. This doc adds:

- **Which models.** A phantom uses the model, animations and attacks of a **regular enemy from the current zone's roster** (`zones.json → enemy_pool`), weighted by that pool. Pack adds copy the pack's own archetype. No elite or boss model while that fight is alive, except the boss's scripted phantoms. *Proposal:* at Mad, 10% of phantoms may borrow the zone's Unseen model.
- **Extra tells for Art/VFX:** besides Mechanics' tells (no shadow, no footstep audio, a 0.08 s flicker every 3–5 s, a faint Hue rim scaled by `hallucination_tell_strength`), phantoms have no reflection in water or puddles and leave no footprint decals.
- **Scripted phantoms:** 3 phantom Hearers per add wave in boss P2 (regardless of Sanity); 2 phantom Cranes at 20% and 10% in boss P3 (the real Crane casts a shadow from the fragment's light); and the `mod_star_marked` monster mod.
- ***Proposal:* real monsters in disguise.** At Mad, 10% of real normal monsters get the phantom flicker and rim but keep their shadow and footsteps (the honest tell) and deal real damage. This delivers the vision's "some real, some hallucinated". Cut it if Mechanics disagrees.

### 5.2 Unseen rules

**Mechanics owns the core** (MECHANICS doc §5.6): `unseen_spawner` markers with a `min_threshold`. A spawner activates while the player is inside its radius and Sanity is at or below that threshold. If Sanity recovers, the Unseen fights on for 3 s, then fades over 1 s. Loot is +50% quantity and +100% rarity with a minimum of magic; XP is +25%. This doc adds:

- **Thresholds per type:** the Pale Usher and the Angle-Whelp are `fractured` (≤ 49); the Colour That Walks is `mad` (≤ 24). The `U` markers in `zones.json` are their spawners (radius 30 m). Max 1 Unseen alive per zone (2 in z05). Safe havens force a despawn.
- *Proposal:* each Unseen kill also drops 1 guaranteed Reagent, and the Colour That Walks guarantees a rare.
- Unseen always know where the player is (no aggro radius), don't leash and don't alert packs.

### The Pale Usher — `enemy_unseen_usher`

*Stalker that teleports behind the player; the first Unseen most players meet.*

| Stat | Value |
|---|---|
| Exists at Sanity | ≤ 49 (`fractured` and below) |
| Zones | `z02_saltworks`, `z02b_lighthouse`, `z04_st_brine` |
| Size | 2.6 m |
| Archetype life / damage / XP mult | ×1.6 / ×1.3 / ×1.6 |
| Move speed (m/s) | walk 2.0, chase 3.0 |
| Aggro radius | always aware; leash — |
| Preferred range | melee |
| Poise mult (stagger) | 1.0 |
| Resistances | physical +20%, fire 0, cold +20%, lightning 0, eldritch +75% |
| Sanity on first sight | -3 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Usher's Step** `atk_usher_step` | 20 | 0.6 | ink-black ripple circle 1.2 m behind the player (destination) | eldritch | none | 0 | none | Teleport to behind the player. When the ripple appears behind you, roll forward. |
| **A Hand on the Shoulder** `atk_usher_hand_on_shoulder` | 1.5 | 0.7 | double outline circle 1.5 m (grab) | eldritch | eldritch | 1.6 | dread 100% | -6 Sanity on hit. Roll out after the step. |
| **Hush** `atk_usher_hymnal_hush` | 10 | 1.2 | circle 5 m at the player's position | eldritch | eldritch | 1.0 | dread 50% | Silences: the player's Rites cost +50% Will for 3 s; all sound ducks. Move out. |

**Behaviour** — states: manifest → stalk → step → attack → fade → dead. Stalk: walks toward the player without hurry. Step when the player is 6-20 m away. Never runs. Fades on despawn rule.

**Look.** *Silhouette:* Very tall, thin funeral usher in a morning coat, holding a closed hymnal. *What is wrong:* It has no face, just smooth skin. It is more visible at the edges of the screen than in the centre (shader: alpha by screen-space distance from centre; accessibility setting disables this). Black gloves, white carnation gone grey. Moves without bobbing, as if on a track.

**Animations:** `manifest`, `walk_glide`, `step_out`, `step_in`, `attack_hand`, `cast_hush`, `hit_react`, `death_fold`

**SFX:** `sfx_usher_presence_drone`, `sfx_usher_step_out`, `sfx_usher_step_in`, `sfx_usher_hand`, `sfx_usher_hush`, `sfx_usher_hit`, `sfx_usher_death`


### Angle-Whelp — `enemy_unseen_angle_whelp`

*Fast hunter that emerges from sharp corners (an offspring of the Angle-Walker). Punishes fighting near buildings at low sanity.*

| Stat | Value |
|---|---|
| Exists at Sanity | ≤ 49 (`fractured` and below) |
| Zones | `z03_hollow_fields`, `z04_st_brine`, `z05_cistern` |
| Size | 1.2 m — 1.2 m at the shoulder, 2.2 m long |
| Archetype life / damage / XP mult | ×1.4 / ×1.6 / ×1.6 |
| Move speed (m/s) | walk 4.0, chase 7.0 |
| Aggro radius | always aware; leash — |
| Preferred range | melee |
| Poise mult (stagger) | 0.8 |
| Resistances | physical +10%, fire 0, cold 0, lightning +20%, eldritch +75% |
| Sanity on first sight | -4 |

**Spawning:** Spawns only at U points placed at sharp (<=90 deg) wall corners.

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Corner Lunge** `atk_whelp_corner_lunge` | 12 | 0.8 | line 12 m x 1.5 m from the corner; corner geometry smokes blue-grey | eldritch | eldritch | 1.3 | bleed 40% | Also applies dread. Watch corners; step out of the line. |
| **Bite** `atk_whelp_bite` | 2.0 | 0.4 | tell only | eldritch | eldritch | 0.9 | dread 20% | Kite in curves; it can only turn in 90 deg steps. |

**Behaviour** — states: emerge → hunt → attack → dead. Moves only in straight lines with instant 90-degree turns (no curves). Circling the player in a curve makes it overshoot. Stays out once it has emerged.

**Look.** *Silhouette:* Lean hound made of folded planes, like a paper dog with knife edges. *What is wrong:* It is never seen in a curve: it moves in straight segments and snaps 90 degrees. A blue-grey fluid drips upward from it. Surfaces are matte and seem to have no thickness when seen edge-on.

**Animations:** `emerge_from_corner`, `run_straight`, `snap_turn_90`, `attack_lunge`, `attack_bite`, `hit_react`, `death_unfold`

**SFX:** `sfx_whelp_corner_hiss`, `sfx_whelp_emerge`, `sfx_whelp_run_tick`, `sfx_whelp_snap_turn`, `sfx_whelp_lunge`, `sfx_whelp_bite`, `sfx_whelp_recede`, `sfx_whelp_hit`, `sfx_whelp_death`


### The Colour That Walks — `enemy_unseen_colour_that_walks`

*Rare, dangerous Unseen; a walking piece of the Hue. High risk, best loot in the act outside the boss.*

| Stat | Value |
|---|---|
| Exists at Sanity | ≤ 24 (`mad` and below) |
| Zones | `z03_hollow_fields`, `z05_cistern` |
| Size | 3.0 m |
| Archetype life / damage / XP mult | ×3.0 / ×1.8 / ×2.5 |
| Move speed (m/s) | walk 1.8, chase 2.4 |
| Aggro radius | always aware; leash — |
| Preferred range | melee |
| Poise mult (stagger) | 2.0 |
| Resistances | physical +50%, fire 0, cold 0, lightning 0, eldritch +90% |
| Sanity on first sight | -6 |

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Prismatic Lance** `atk_colour_prismatic_lance` | 20 | 1.5 | line 20 m x 1 m, white pulsing rim | eldritch | eldritch | 1.5 | dread 100% | Sidestep; the lance is thin. |
| **Bloom** `atk_colour_bloom` | 6 | 1.8 | circle 6 m around itself | eldritch | eldritch | 1.2 | dread 100% | -8 Sanity on hit. Leave the circle; don't melee during the 1.8 s bloom. |
| **Drain the Light** `atk_colour_drain_light` | 12 | 1.0 | Hue threads to every light source within 12 m | eldritch | none | 0 | none | Extinguishes player-lit lamps; heals 5% life per lamp drained. Kill it away from your lamps. |

**Behaviour** — states: manifest → drift → attack → fade → dead. Drifts straight at the player through walls. Shown only while sanity <= 24; at 25+ it fades with the standard despawn.

**Look.** *Silhouette:* A 3 m column of coloured light with a suggestion of a figure inside, too many arms. *What is wrong:* Its light falls on the wrong things: it lights surfaces behind walls and leaves nearby ones dark. Grass under it greys permanently (decal). Pure Hue. Accessibility: 'Reduce flashing' lowers its pulse rate and brightness.

**Guaranteed drop:** 1 rare item + 1 Reagent

**Animations:** `manifest_bloom`, `drift_loop (shader)`, `cast_lance`, `cast_bloom`, `drain_light`, `hit_flicker`, `death_collapse_to_point`

**SFX:** `sfx_colour_presence_hum`, `sfx_colour_manifest`, `sfx_colour_lance_charge`, `sfx_colour_lance_fire`, `sfx_colour_bloom`, `sfx_colour_drain`, `sfx_colour_hit`, `sfx_colour_death_implode`


## 6. Elites and mini-bosses

| Id | Zone | Level | Mandatory | Signature mechanic |
|---|---|---|---|---|
| `enemy_elite_unclassified` | z00a ruined museum | 2 | yes (quest_m00) | Looks like an exhibit; made for a player with one plain weapon and no magic |
| `enemy_elite_wreck_captain` | z02b Grey Rock Light | 7 | optional (quest_s01) | A rotating lamp beam that hurts both of you: hide behind pillars and lure him into it |
| `enemy_mini_orchard_father` | z03 Hollow Fields | 9 | yes (quest_m03) | Root rows and Colour Bloom rings; explode kerosene drums to burn away Sanity-draining grey patches |
| `enemy_elite_lantern_deacon` | z04 St. Brendan (undercroft) | 12 | yes (quest_m04) | Lights Out darkness phases with chanting healers; salt barrels make lines he can't cross |

### The Unclassified — `enemy_elite_unclassified`

A mounted skeleton, 7.6 m long, eight legs, a long skull with human teeth. It wakes when the player is within 6 m, walks up to the research room's door, or hits it. For 1.8 s it tears itself loose and nothing hurts it; its name and life bar show and the gates fall. Blows count anywhere along its body.

| Attack | Mark | Wind-up | Answer |
|---|---|---|---|
| Headlong | line 8 × 2.4 m | 1.1 s | step out of the line |
| Tail and Ribs | circle 4.2 m around it | 1.0 s | leave the circle or roll out |
| Rain of Bones (below half life) | four circles 1.7 m on the player, 0.5 s apart | 1.0 s | keep walking |

Below half life it is also 15 % faster. It drops one rare for certain, never Rites or Glyphs. If the player dies, it is back on its stand with full life and the player starts again upstairs. Once dead it stays dead (`flag_specimen_broken`).

### The Wreck-Captain (Skipper Amos Teague) — `enemy_elite_wreck_captain`

| Stat | Value |
|---|---|
| Tier | elite (optional) |
| Zone | `z02b_lighthouse` |
| Monster level | 7 |
| Mechanics tier | `unique` (life ×18, damage ×1.6, XP ×15) |
| Archetype life / damage / XP mult | ×1.4 / ×0.9 / ×1.5 (total life ≈ 25.2× a normal monster) |
| Move speed (m/s) | walk 1.8, chase 3.0 |
| Poise mult | 1.0 |
| Resistances | physical +25%, fire 0, cold +40%, lightning -20%, eldritch +20% |
| Target fight time | 45–75 s |
| Sanity on sight | -4 |

*Narrative name suggestion for Lore: the skipper of one of Dutch Calloway's three rum boats that ran onto Grey Rock singing.*

**Arena.** The lamp gallery at the top of Grey Rock Light: round room 18 m across, the great lens in the centre (impassable, 4 m), 4 iron pillars (o) at 5 m from centre. Abijah Lowe (non-hostile, quest NPC) is chained to the lens rail and turns the lamp.

**Phases.** **Boarding Party** (100–50%). **All Hands** (50–0%): Calls 2 Gill-Touched Gutters up the stair every 20 s (max 4 alive). Attack speed +15%. The lamp beam now sweeps in both directions (Abijah loses his grip)..

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Gaff Combo** `atk_wreck_gaff_combo` | 3.0 | 0.8 / 0.5 | cone 120 deg 3 m, then cone 60 deg 4 m | physical | physical | 1.0 / 1.3 | bleed | Roll back after the first swing; the second reaches further. |
| **Kedge Throw** `atk_wreck_anchor_throw` | 14 | 1.2 | circle 3 m at target, chain line from captain | physical | physical | 1.6 | none | Then reels the chain in: line 14 m x 1.5 m, 0.6 s later, pulls the player 4 m. Move off the circle, then out of the chain line. |
| **Foghorn** `atk_wreck_foghorn` | 18 | 1.6 | ring expanding from 0 to 18 m, 1.5 m thick, white pulsing rim | eldritch | eldritch | 1.0 | dread | Knockback 2 m; -5 Sanity on hit. Roll through the ring as it passes. |
| **Bilge Belch** `atk_wreck_brine_belch` | 6 | 0.9 | cone 70 deg 6 m | cold | cold | 1.0 | chill | Get out of the front. |

**Arena hazard.** The Lamp Beam: Abijah turns the Hue lamp so the beam sweeps the gallery: line 20 m x 3 m from the lens, rotating 60 deg/s (P2: 90 deg/s, reverses every 4 s). Telegraph: lens shutters clank 1.5 s before the beam starts, the beam path glows faintly ahead of it. Damage: eldritch, 0.5x captain hit per 0.25 s tick, -1 Sanity per tick. Blocked by the 4 iron pillars. The beam ALSO hits the Wreck-Captain: 3% of his max life per tick and a 1.0 s stagger. Counterplay: hide behind pillars and lure him into the beam.

**Adds.** P2: 2 enemy_gill_gutter per 20 s, max 4 alive.

**Sanity pressure.** Ambient -0.2/s in the gallery (Hue lamp). Foghorn and beam ticks as above.

**Loot.** Guaranteed 1 rare; 20% unique chance from the lighthouse table (Items agent). Quest: unlocks Abijah's dialogue and uniq_keepers_prism via quest_s01_the_dark_lamp (given, not dropped).

**Look.** *Silhouette:* Huge drowned skipper (2.5 m) in an oilskin and cork life-vest, a boat gaff, a kedge anchor on a chain over his shoulder. *What is wrong:* His crew is inside him: when he opens his mouth to foghorn, you see several faces in his throat singing in harmony. Seaweed in his beard, a whisky crate lid still nailed to his back as armour.

**Animations:** `intro_climb_rail`, `idle`, `walk`, `run`, `gaff_combo_1`, `gaff_combo_2`, `anchor_throw`, `chain_reel`, `foghorn`, `belch`, `beam_hit_stagger`, `summon_call`, `phase_transition_roar`, `hit_react`, `stagger`, `death_fall_over_rail`

**SFX:** `sfx_wreck_intro_creak`, `sfx_wreck_footstep_heavy_wet`, `sfx_wreck_gaff_swing`, `sfx_wreck_anchor_throw`, `sfx_wreck_chain_rattle`, `sfx_wreck_foghorn_choir`, `sfx_wreck_belch`, `sfx_wreck_beam_burn`, `sfx_wreck_summon_call`, `sfx_wreck_hit`, `sfx_wreck_death`


### Jonas Thessaly, the Orchard-Father — `enemy_mini_orchard_father`

| Stat | Value |
|---|---|
| Tier | mini_boss |
| Zone | `z03_hollow_fields` |
| Monster level | 9 |
| Mechanics tier | `unique` (life ×18, damage ×1.6, XP ×15) |
| Archetype life / damage / XP mult | ×2.2 / ×0.9 / ×2.0 (total life ≈ 39.6× a normal monster) |
| Move speed (m/s) | walk 1.6, chase 3.2 |
| Poise mult | 1.2 |
| Resistances | physical +20%, fire -20%, cold +10%, lightning 0, eldritch +50% |
| Target fight time | 55–80 s |
| Sanity on sight | -5 |

**Arena.** The well-pit clearing at the heart of the orchard: open circle 24 m across, the old stone well in the centre (2.5 m, impassable) with the burning flake inside. Four kerosene drums (o) at the cardinal points. Trees ring the clearing (block projectiles).

**Phases.** **The Farmer** (100–60%): Jonas fights as a bloated man with a well bucket and a pitchfork, staying near the well.. **The Orchard** (60–0%): Transition 3 s (invulnerable): Jonas climbs onto the well and roots grow from him into the flake. He becomes rooted to the well (no movement), gains Colour Bloom and Root Rows, and the ground starts greying (Grey Patch hazard)..

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Bucket Slosh [p1]** `atk_orchard_bucket_slosh` | 6 | 0.9 | cone 90 deg 6 m | eldritch | eldritch | 1.0 | dread | Step to his side. |
| **Pitchfork Thrust [p1]** `atk_orchard_pitchfork_thrust` | 4 | 0.7 | line 4 m x 1 m (x2 thrusts, 0.5 s apart) | physical | physical | 1.1 | bleed | Sidestep; the thrusts are straight. |
| **Well-Water Geyser [both]** `atk_orchard_well_geyser` | 20 | 1.2 | 3 circles 2.5 m that follow the player's trail, 0.6 s apart | eldritch | eldritch | 1.0 | chill | 50% eldritch / 50% cold. Keep moving in one direction, don't double back. |
| **Grey Call [both]** `atk_orchard_grey_call` | 0 | 1.5 | Jonas kneels and calls; husks rise from the soil at 4 marked points (grey circles 1.5 m) | eldritch | none | 0 | none | At 80% and 40%: summons 4 enemy_grey_husk. Kill husks at range or away from Jonas; their ash bursts hurt. |
| **Colour Bloom [p2]** `atk_orchard_colour_bloom` | 14 | 2.0 | ring expanding 0 to 14 m from the well, 1.5 m thick, white pulsing rim | eldritch | eldritch | 1.3 | dread | -4 Sanity on hit. Roll through the ring, or be beyond 14 m at the clearing edge. |
| **Root Rows [p2]** `atk_orchard_root_rows` | 22 | 1.6 | 4 parallel lines 22 m x 2 m across the clearing, 2 m gaps between them, aligned with the old crop rows | eldritch | physical | 1.4 | none | Roots erupt; root 1.0 s on hit. Stand in the gaps between rows. |
| **Bright Apples [p2]** `atk_orchard_apple_fall` | 22 | 1.0 | 6 small circles 1.5 m around the player | eldritch | fire | 0.7 | burn | Glowing apples drop and burst. Find the gaps. |

**Arena hazard.** Grey Patches (P2): every 8 s a 4 m patch of grass greys out at a random point; standing on it drains 2 Sanity/s and slows 20%. Patches persist (max 6). Counterplay: shoot or hit a kerosene drum (o) to explode it (circle 5 m fire, damages Jonas 4% max life if in range, and burns away all patches inside). Drums respawn after 30 s.

**Adds.** 4 Grey Husks at 80% and 40%.

**Sanity pressure.** P1: ambient -0.2/s. P2: ambient -0.5/s, plus Grey Patches and Colour Bloom.

**Loot.** Guaranteed 2 rares; 25% unique chance (Items agent, Thessaly table). Quest item: Thessaly Shard (always).

**Look.** *Silhouette:* Big farmer in overalls, bloated like a drowned man, carrying a well bucket and pitchfork; in P2 rooted to the well with branches growing from his back like an apple tree. *What is wrong:* He is glowing from inside like a lamp with a body around it; you can see his bones through his skin when he faces the flake. Apples grow from his shoulders and ripen in seconds. Kind face, tired; he talks to his trees. Ties to Ada's quest: he wears a child's ribbon on his wrist.

**Animations:** `intro_turn_from_well`, `idle`, `walk`, `slosh`, `thrust_x2`, `geyser_cast`, `grey_call_kneel`, `transition_climb_root`, `p2_idle_rooted`, `p2_bloom`, `p2_root_rows`, `p2_apple_fall`, `hit_react`, `stagger`, `p2_stagger`, `death_crack_flake`

**SFX:** `sfx_orchard_idle_hum`, `sfx_orchard_bucket_slosh`, `sfx_orchard_pitchfork`, `sfx_orchard_geyser`, `sfx_orchard_grey_call`, `sfx_orchard_root_creak`, `sfx_orchard_roots_erupt`, `sfx_orchard_bloom`, `sfx_orchard_apple_burst`, `sfx_orchard_drum_explode`, `sfx_orchard_hit`, `sfx_orchard_death_flake_crack`


### Deacon Absalom Hurd, the Lantern-Deacon — `enemy_elite_lantern_deacon`

| Stat | Value |
|---|---|
| Tier | elite |
| Zone | `z04_st_brine` |
| Monster level | 12 |
| Mechanics tier | `unique` (life ×18, damage ×1.6, XP ×15) |
| Archetype life / damage / XP mult | ×2.0 / ×0.95 / ×2.5 (total life ≈ 36.0× a normal monster) |
| Move speed (m/s) | walk 1.8, chase 3.6 |
| Poise mult | 1.0 |
| Resistances | physical +15%, fire +40%, cold 0, lightning 0, eldritch +40% |
| Target fight time | 45–75 s |
| Sanity on sight | -5 |

**Arena.** The old chapel beneath the undercroft, before the cistern stair (undercroft map columns 47-62, rows 2-9): a hall about 56 x 30 m with a sunken flooded centre of about 28 x 16 m (impassable deep water), 6 salt barrels along the walls, 3 iron braziers, 4 crypt niches in the walls where Hearers kneel. 4 crypt niches in the walls where Hearers kneel.

**Phases.** **Low Mass** (100–66%). **Lights Out** (66–33%): At 66%: Lights Out event, then normal attacks resume +10% speed.. **Hue-Flame** (33–0%): At 33%: second Lights Out; his lantern breaks open, all fire attacks become 50% fire / 50% eldritch, and Flame Spill leaves trails twice as long..

**Attacks**

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Lantern Swing** `atk_deacon_lantern_swing` | 4 | 0.8 | cone 140 deg 4 m | fire | fire | 0.8 | burn | Back off out of the arc. |
| **Cannery Hook** `atk_deacon_cannery_hook` | 14 | 1.1 | line 14 m x 1.5 m, chain glint | physical | physical | 0.9 | bleed | Pulls the player to 2 m, followed by Lantern Swing (0.6 s wind-up). Sidestep the line; if hooked, roll immediately on landing. |
| **Flame Spill** `atk_deacon_flame_spill` | 12 | 1.0 | line 12 m x 2 m | fire | fire | 1.0 | burn | Leaves burning ground for 5 s (P3: 10 s). Don't fight in the trails; pull him to clean floor. |
| **Censer Slam** `atk_deacon_censer_slam` | 3 | 1.3 | circle 3 m at his feet, then 3 more circles 2 m in a line ahead, 0.3 s apart | fire | fire | 1.4 | burn | Move sideways, not backwards. |
| **Lights Out** `atk_deacon_lights_out` | 0 | 2.0 | he raises the lantern; all braziers gutter; screen vignette closes | eldritch | none | 0 | none | At 66% and 33%: all light in the arena goes out for 10 s except his lantern. Player light radius 4 m. The 4 niche Hearers chant: each living one heals Hurd 1% max life/s. During darkness Hurd's attacks are telegraphed only by lantern glow (accessibility: high-contrast decals still show). Hearers are enemy_hearer at monster level 12 and can be killed in 2-3 hits. Kill the chanting Hearers in the niches, or relight braziers (interact 1.0 s) to cut the darkness short (each lit brazier makes a 6 m lit circle). |

**Arena hazard.** Salt barrels (6): breaking one (any hit) spills a salt line 6 m long; Hurd cannot cross a salt line for 4 s (he paths around) and Tidebound adds are slowed 50% on it. Lore rule: salt is a ward. Barrels do not respawn.

**Adds.** 4 kneeling Hearers in niches (activate during Lights Out). At 50%: 3 enemy_gill_gutter from the flooded centre.

**Sanity pressure.** Ambient -0.3/s. During Lights Out: -1.5/s unless standing in a relit brazier circle.

**Loot.** Guaranteed unique (Lore suggestion: uniq_lantern_of_the_low_mass or uniq_st_brendans_drowned_medal; Items agent decides) + 2 rares.

**Look.** *Silhouette:* Heavy-set man (2.0 m) in a cannery owner's good suit under a deacon's dalmatic, a great ship's lantern on a chain in one hand, a cannery hook in the other. *What is wrong:* The lantern flame is the Hue and lights everything except his face, which stays in darkness even under direct light. Gold watch chain, salt stains to the knee. He was the richest man in town.

**Animations:** `intro_lantern_raise`, `idle`, `walk`, `run`, `lantern_swing`, `hook_throw`, `hook_pull`, `flame_spill`, `censer_slam`, `lights_out_raise`, `salt_blocked_recoil`, `hit_react`, `stagger`, `phase_lantern_break`, `death_lantern_fall`

**SFX:** `sfx_deacon_lantern_hiss_loop`, `sfx_deacon_footstep`, `sfx_deacon_swing_whoosh_fire`, `sfx_deacon_hook_throw`, `sfx_deacon_chain_pull`, `sfx_deacon_flame_spill`, `sfx_deacon_censer_slam`, `sfx_deacon_lights_out`, `sfx_deacon_salt_recoil`, `sfx_deacon_lantern_break`, `sfx_deacon_hit`, `sfx_deacon_death`


## 7. Act boss: Father Josiah Crane, the Tide-Bishop

The phases follow Lore's story beats (`ACT1_STORY.md` §2): **The Sermon** (faith), **The Mouth Opens** (possession), **Low Tide** (repentance and cost). The water is the clock: it **rises** through phase 1, stands **high** in phase 2, **drains** in one breath for phase 3, and **comes back** in waves, then for good at enrage.

**Fight at a glance**

| | P1 The Sermon | P2 The Mouth Opens | P3 Low Tide |
|---|---|---|---|
| HP | 100–65% | 65–30% | 30–0% |
| Water | ankle, rising to knee | knee (outer floor) | drained and tilted; Return of the Tide waves every 25 s |
| Crane | 1.9 m priest on the dais | 3.2 m, mobile, tendrils | rooted to the fragment on the dais |
| Key threat | hook and sweep combo, salt circles | Tidal Surge (use pillar lanes), Drowning Hymn (get close) | Starfall Gaze sweep, pulse rings, closing tide ring |
| Adds | 6 Hearers (85%), 3 dockhands (75%) | 2 spitters + 2 gutters (55%, 40%) + phantom Hearers | 2 phantom Cranes (20%, 10%) |
| Sanity drain | -0.2/s | -0.5/s | -1.0/s (none in a lit brazier circle) |
| Big Sanity hit | Sermon of the Deep -6 | Drowning Hymn -10 | The Star Notices -15 (once, 15%) |

| Stat | Value |
|---|---|
| Id | `enemy_boss_tide_bishop` |
| Zone | `z05_cistern` (arena = `B` on the map) |
| Monster level | 15 (player expected 14) |
| Mechanics tier | `boss` (life ×120, damage ×1.8, XP ×60) |
| Archetype life / damage / XP mult | ×1.0 / ×0.9 / ×2.5 (total life ≈ 120× a normal monster) |
| Life bar | One life bar with phase notches at 65% and 30% (Lore's phase thresholds; Lore doc 'ACT1_STORY.md' section 2). |
| Stagger | poise mult 1.0. Stagger bar per Mechanics (boss threshold grows 25% per stagger). A stagger lasts 2.0 s; staggered: +20% damage taken. The bar resets at each phase change. |
| Move speed (m/s) | walk 1.8, chase 3.4 |
| Resistances | physical +20%, fire +20%, cold +30%, lightning +10%, eldritch +60% |
| Target fight time | 180–270 s |

#### Arena

Oval flooded cavern 52 m x 40 m (map z05 'B' room). Centre: the pulpit-stone, a raised dais 10 m across, 1.2 m high, with steps on 4 sides. Ring of drowned pews (o, cover, block projectiles) at 12-16 m radius. 4 stone pillars at 14 m radius (block beams and waves). The fragment of the Star hangs above the north end, chained and rooted, out of reach. Two iron lamp braziers on the east and west edges (interactable).

| Water level | Depth | Effect |
|---|---|---|
| `w0` Ankle | 0.2 m | none |
| `w1` Knee | 0.6 m | outside the dais: -15% move speed; lightning damage taken +15% (player and adds) while standing in water |
| `w2` Drained | 0.0 m | floor exposed and tilted 4 deg toward the north (fragment): player drifts 0.5 m/s north when not moving; stranded fish and bodies; dry |
| `w3` Flood | 1.4 m | outside the dais: -40% move speed, 3% max life/s drowning damage (physical), cannot dodge-roll (swim-kick instead, no i-frames) |

**Braziers.** 2 braziers (east, west). Interact 1.5 s to light. Lit brazier: 6 m circle of lamp light: Sanity +2/s inside and no ambient Sanity drain inside. Extinguished by Tidal Surge or Return of the Tide. Relightable at any time.

#### Phase 1: The Sermon (100–65%)

- **Form:** A man in soaked vestments with a boathook crozier, preaching from the pulpit-stone. Warm, sorrowful voice. Fights mostly from the dais.
- **Water:** starts w0 ankle; the tide rises on his gestures: each Baptism raises it a step, reaching w1 knee by 75% HP or 60 s into the fight, whichever comes first
- **Sanity pressure:** ambient -0.2/s; Sermon of the Deep -6 on hit
- **Adds:** At 85%: 'Call to Mass': 3 Hearers rise from the water at the pew ring and kneel; they stand and fight one by one every 8 s, or all at once if the player attacks one. At 75%: 2 Tidebound Dockhands from the south edge.

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Crozier Sweep** `atk_crane_crozier_sweep` | 5 | 0.9 | cone 150 deg 5 m | physical | physical | 1.0 | none | Knockback 2 m. Roll back or through to his back. |
| **Fisher of Men** `atk_crane_boathook_cast` | 16 | 1.1 | line 16 m x 1.5 m, double outline (grab) | physical | physical | 0.8 | bleed | Hooks and drags the player to 3 m, then an immediate Crozier Sweep (0.7 s wind-up). Sidestep the narrow line; if caught, roll the moment you land. |
| **Benediction of Salt** `atk_crane_salt_benediction` | 20 | 1.4 | 3 circles 3 m: on the player now, +1.0 s, +2.0 s (each with its own 1.4 s fill) | cold | cold | 0.9 | chill | Chill 100%. A fan of falling Hue-salt. Keep moving; don't stop inside a circle. |
| **Baptism** `atk_crane_baptism_wave` | 12 | 1.6 | cone 60 deg 12 m, wave crest visual, white pulsing rim | cold | cold | 1.3 | chill | Knockdown 0.8 s. Leave the cone or roll through the crest. |
| **Sermon of the Deep** `atk_crane_sermon_of_the_deep` | 40 | 0.5; channel 3.0 s | Hue column over Crane; ring of glyphs at the arena edge; channel bar over his head | eldritch | eldritch | 0.4 | dread | Arena-wide at channel end: -6 Sanity and dread, unless inside a lit brazier circle (immune). Interrupted if he is staggered during the channel (his stagger bar is shown; heavy skills fill it fast). Light a brazier and stand in it, or stagger him. |

#### Transition: The Fragment Descends (at 65%, 5 s)

Crane invulnerable. The fragment lowers on its chains, its light floods the cavern; water rises to w1 if not already, braziers extinguish. Crane's jaw unhinges and the Star speaks through him (two voices). Remaining P1 adds stay.

#### Phase 2: The Mouth Opens (65–30%)

- **Form:** Body lengthens to 3.2 m, vestments split, light pours from his throat and eyes; right arm opens into four tendrils. Faster and more mobile; leaves the dais.
- **Water:** w1 knee (outer floor), dais dry
- **Sanity pressure:** ambient -0.5/s; Drowning Hymn -10; brief Sanity visions (screen: a beach facing the wrong way, a woman and child in the surf) at 55% and 40% (cosmetic, 2 s, skippable with accessibility setting)
- **Adds:** At 55% and 40%: 2 Brine Spitters on the north ledges (unreachable for melee: they die to 3 ranged hits or when the phase ends) and 2 Gill-Touched Gutters from the water. Hallucinated Hearers: 3 phantom Hearers spawn with each wave regardless of Sanity (phantom rules).

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Brine Lash** `atk_crane_brine_lash` | 6 | 0.8 / 0.5 / 0.9 | cone 120 deg 6 m, cone 120 deg 6 m, then cone 180 deg 7 m | physical | physical | 0.9 / 0.9 / 1.6 | chill | 50% physical / 50% cold. Third hit is the big one. Roll out after the second lash; the third reaches 7 m. |
| **Tidal Surge** `atk_crane_tidal_surge` | 52 | 2.0 | a full-width band 4 m thick across the arena from the north or south edge, moving at 8 m/s; water draws back and roars during wind-up; white pulsing rim | cold | cold | 1.5 | chill | Knockback 4 m. Extinguishes both braziers. Each pillar casts a 3 m-wide safe 'shadow lane' behind it (shown as a dry stripe). Stand in a pillar's shadow lane, or roll through the crest with i-frames (crest takes 0.5 s to pass). |
| **Grasp of the Deep** `atk_crane_grasp_of_the_deep` | 25 | 1.0 | 4 circles 2 m that chase the player, 0.4 s apart | physical | physical | 0.7 | none | Root 1.0 s on hit (tendrils from below). Run in a straight line, then cut sideways. |
| **Drowning Hymn** `atk_crane_drowning_hymn` | 24 | 0.5; channel 3.0 s | danger everywhere except a safe ring 3-8 m from Crane (the safe ring is shown clear and outlined in white; the rest fills with Hue) | eldritch | eldritch | 2.0 | dread | -10 Sanity on hit. Used every 30 s. Get close (3-8 m) but not under him; ranged players must commit. |
| **The Word Made Water** `atk_crane_word_volley` | 20 | 0.8 | 5 Hue orbs in a 60 deg fan, slow (8 m/s) | eldritch | eldritch | 0.7 | dread | Move between the orbs. |

#### Transition: Low Tide (at 30%, 6 s)

Crane invulnerable. The cistern drains in one breath (sea draws back outside): water to w2 over 3 s. The floor tilts toward the fragment. Crane is dragged back to the dais and half-fused to the fragment by roots of Hue-glass: he becomes stationary on the dais for P3. All adds die (washed out). Braziers can be lit again.

#### Phase 3: Low Tide (30–0%)

- **Form:** Fused to the fragment by roots, rooted on the dais, afraid. Between attacks the human Crane surfaces and begs (bark lines). Melee can reach him on the dais.
- **Water:** w2 drained, tilted; 'Return of the Tide' waves every 25 s
- **Sanity pressure:** ambient -1.0/s (none inside a lit brazier circle); Starfall Gaze -8 on first tick; The Star Notices -15 unless in a brazier circle
- **Adds:** No regular adds. At 20% and 10%: 'Reflections': 2 phantom Cranes (2.4 m, hallucination rules, Sanity damage only) appear on the floor and cast Grasp of the Deep. Tell: the real Crane casts a shadow from the fragment's light; phantoms do not.

| Attack | Range m | Wind-up s | Telegraph | Colour | Damage | ×hit | Ailment | Counterplay / notes |
|---|---|---|---|---|---|---|---|---|
| **Starfall Gaze** `atk_crane_starfall_gaze` | 30 | 1.5 | line 30 m x 2 m from Crane, sweeping 180 deg over 3 s; his eye opens first (1.5 s) | eldritch | eldritch | 0.6 | dread | Ticks every 0.5 s. Blocked by the 4 pillars. Get behind a pillar, or roll through the beam (it is thin). |
| **Fall of Lights** `atk_crane_fall_of_lights` | 12 | 1.2 | 8 circles 2.5 m around the player within 10 m, staggered 0.15 s | eldritch | eldritch | 0.9 | burn | 70% eldritch / 30% fire. Read the gaps; a roll gets you out of the cluster. |
| **Reliquary Pulse** `atk_crane_reliquary_pulse` | 20 | 1.6 | 3 rings expanding from Crane 0 to 20 m, 1.5 m thick, 1.0 s apart, white pulsing rim | eldritch | eldritch | 1.0 | dread | Roll through each ring in rhythm. |
| **Root Spears** `atk_crane_root_spear` | 6 | 0.8 | 4 lines 6 m x 1 m radiating from the dais in an X, rotating 45 deg between casts | physical | physical | 1.2 | bleed | His melee answer to players on the dais. Stand between the lines. |
| **Return of the Tide** `atk_crane_return_of_the_tide` | 52 | 2.5 | ring closing from the arena edge to the dais over 4 s, 6 m thick; roar of returning sea | cold | cold | 1.2 | chill | Every 25 s. Knockback toward the fragment (north) 3 m. Extinguishes braziers. The dais is safe. Get onto the dais (5 m from Crane) or roll through the ring. |
| **The Star Notices** `atk_crane_the_star_notices` | 52 | 4.0 | once at 15%: the fragment's eye opens; the whole arena tints Hue; both braziers flare (lit automatically) | eldritch | eldritch | 1.0 | dread | -15 Sanity and the hit unless standing inside a brazier circle. Crane is vulnerable (+30% damage taken) during it: he is afraid, begging. Get to a brazier; or burst him down if your Sanity can take it. |

#### Enrage

- **Soft (7:00):** At 7:00 fight time (or 3:00 into P3, whichever first): 'The Patient Tide': water rises to w3 Flood outside the dais over 10 s and stays; Crane +25% attack speed; Return of the Tide every 12 s.
- **Hard (9:00):** At 9:00: 'The Star Opens': ambient Sanity -5/s everywhere (braziers no longer protect). The player reaches Breakdown in ~20 s and will likely die. Signals the fight is lost; respawn at the cistern stair waypoint.

#### Death and escape

Final class-specific line (Lore). The fragment cracks and goes dark. Water rushes back in: 20 s timed escape to the cistern stair (the path lights up with lamps; water rises behind the player at 3 m/s; deep water deals 5% life/s but cannot kill; it leaves the player at 1 life). Level Builder may replace with a cutscene.

**Loot.** Guaranteed 1 unique (boss table, Lore suggests uniq_the_tide_bishops_thurible) + 3 rares + 3 Reagents; first-kill bonus: 1 extra unique roll.

**Look.** *Silhouette:* P1: 1.9 m priest in soaked vestments and mitre, boathook crozier. P2: 3.2 m, elongated, vestments split, four tendrils from the right arm. P3: torso rooted into a mass of Hue-glass roots rising to the fragment, 4 m tall total. *What is wrong:* P1: his vestments are dry where water should soak them, and wet where it shouldn't. P2: his voice and his mouth are out of sync by half a second. P3: his reflection in the drained floor puddles shows a man kneeling and weeping while he attacks. A beloved parish priest for nine years. He lost his wife and son to the sea; the Star used that grief as a door. Must read as tragic, not monstrous, in P1 and P3.

**Music hooks.** P1 Hymn in four-part harmony; P2 atonal Hymn + whispers; P3 near silence, sub-bass tide breath; death: Hymn returns at full and stops (Audio owns).

**Animations:** `intro_sermon`, `idle_p1_preach`, `walk_p1`, `crozier_sweep`, `boathook_cast`, `boathook_drag`, `salt_benediction_cast`, `baptism_wave`, `sermon_channel`, `call_to_mass`, `transition_1_jaw_unhinge`, `idle_p2`, `run_p2`, `brine_lash_1`, `brine_lash_2`, `brine_lash_3`, `tidal_surge_summon`, `grasp_cast`, `drowning_hymn_channel`, `word_volley`, `transition_2_dragged_fuse`, `idle_p3_rooted`, `beg_loop`, `starfall_gaze`, `fall_of_lights_cast`, `reliquary_pulse`, `root_spears`, `return_tide_call`, `star_notices`, `hit_react_p1`, `hit_react_p2`, `hit_react_p3`, `stagger_p1`, `stagger_p2`, `stagger_p3`, `death`

**SFX:** `sfx_crane_voice_layer_human (no VO`, `breaths and effort only)`, `sfx_crane_voice_layer_chord`, `sfx_crane_crozier_swing`, `sfx_crane_boathook_throw`, `sfx_crane_drag`, `sfx_crane_salt_fall`, `sfx_crane_baptism_wave`, `sfx_crane_sermon_channel`, `sfx_crane_call_to_mass`, `sfx_crane_jaw_unhinge`, `sfx_crane_lash`, `sfx_crane_tidal_draw_back`, `sfx_crane_tidal_surge`, `sfx_crane_tendrils_erupt`, `sfx_crane_drowning_hymn`, `sfx_crane_word_volley`, `sfx_crane_drain_breath`, `sfx_crane_glass_roots`, `sfx_crane_gaze_charge`, `sfx_crane_gaze_beam_loop`, `sfx_crane_lights_fall`, `sfx_crane_pulse`, `sfx_crane_root_spears`, `sfx_crane_tide_return_roar`, `sfx_crane_star_notices`, `sfx_crane_stagger`, `sfx_crane_death_fragment_crack`, `sfx_arena_water_rise_loop`, `sfx_arena_brazier_light`, `sfx_arena_brazier_douse`


## 8. Production summary

- **Character Artist (Blender):** 12 regular meshes (two non-humanoid rigs: heifer quadruped and rat; one VFX-driven: moth swarm; one multi-limb crawler rig), 1 named variant (Nell: Hearer kit plus a smock and cradle prop), 3 Unseen (Usher on the humanoid rig; Angle-Whelp custom; the Colour mostly shader), 3 elites (Wreck-Captain and Lantern-Deacon on the humanoid rig at 1.3 and 1.1 scale; Orchard-Father humanoid plus a rooted P2 mesh), boss (3 forms: humanoid P1; P2 elongated humanoid with tendril bones; P3 torso plus root mass).
- **Animator:** the clip lists above. The humanoid rig covers dockhand, gutter, spitter, gunman, hearer, scarecrow (stilt-scaled), husk, diver, Usher, the Wreck-Captain, Orchard-Father P1, the Lantern-Deacon and Crane P1/P2.
- **Audio:** the SFX ids above follow `sfx_<enemy>_<event>`. Bosses and elites have no voice-over in this build (breaths and effort sounds only); barks are on-screen text from Lore's dialogue files.
- **VFX/Shaders:** the phantom material, the Unseen screen-edge visibility, the Colour's wrong-lighting, the Hue telegraph decal, water-level rise and drain in the arena, the lamp and gaze beams.

## 9. Open questions and hand-offs

- **Mechanics:** this doc was aligned to `mechanics.json` (rarity tiers, stagger, hallucinations, Unseen, XP). Still to confirm: grab/hold rules (mash to escape), drowning damage in the boss flood, and the Tidal Surge crest (0.5 s to pass) against the dodge i-frames (0.05–0.35 s = 0.30 s). Rolling through the crest needs a well-timed roll, and that is intended; the pillar lanes are the safe answer. TTK: the elites target 45–80 s, longer than Mechanics' `unique_elite` 20–30 s, because they have scripted phases; they sit in Mechanics' `mini_boss` band (40–60 s). The boss targets 180–270 s, close to Mechanics' 150–240 s plus 11 s of invulnerable transitions.
- **Items:** unique ids for the elite and boss tables (Lore suggests `uniq_keepers_prism` (quest reward), `uniq_lantern_of_the_low_mass` / `uniq_st_brendans_drowned_medal`, `uniq_the_tide_bishops_thurible`).
- **Lore:** the narrative name for the Wreck-Captain (suggested Skipper Amos Teague of Dutch's boats), and bark lines for the Orchard-Father and Lantern-Deacon phase changes. Nell's encounter follows quest_s02 exactly.
- **AI programmer:** behaviour states are listed per enemy. Needed shared systems: wall anchors (crawlers), corner anchors (Angle-Whelp U points), a water-cell query (Tidewalking mod), light-source registry (moths, Lamp-Eater, Colour), and the boss water-level controller.

## Objections to canon

None. Canon ailments `freeze` and `shock` are deliberately not applied by any Act I monster: freeze is a hard lockout that reads as unfair from many sources, and wet enemies being weak to lightning makes lightning the player's tool. The Lead may add a shock-applying monster mod later if the ailment needs to be shown before Act II.
