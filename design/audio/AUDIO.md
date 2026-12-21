# AUDIO DIRECTION — Project Drowned Star

Owner: Art Director / Audio Director (merged role). Binding: `design/CANON.md`. UI hooks: `design/ui/UI_SPEC.md`. Visual cross-refs: `design/art/ART_DIRECTION.md`.
Consumers: Audio programmer (build #22), Gameplay/Skills/AI/UI programmers (who fire the ids), Lore (VO script), QA.

Companion: `design/audio/export_vo_list.py` — builds the VO recording list CSV from `design/dialogue/*.json`.

---

## 0. Sound pillars

1. **Close and dry, far and wet.** Human sounds (boots, guns, breath) are close, dry, physical. The world is wet: drips, lapping water, foghorns muffled by fog. Outside sounds have **no room** — they are dry and too close even when far away (the audio version of "ignores fog").
2. **Silence is an instrument.** Ambience drops out before horrors appear. Music is sparse; it never plays wall-to-wall in combat zones.
3. **Lamps sound safe.** Every safe haven lamp has a soft gas hiss + warm room tone; entering one filters out the sanity layers within 2 s.
4. **Readable combat.** Every dangerous enemy attack has an audio tell that starts with its wind-up (≥ 0.4 s before impact). Boss tells are unique and loud enough to cut through any mix.
5. **The Hue has a sound**: an inharmonic, slowly beating chord (synth recipe `syn_hue_tone`, §7) that plays wherever the Hue is visible, spatialised. Players learn to fear it.

Technical baseline: Unity built-in audio + AudioMixer (no FMOD/Wwise — keeps everything text-based and licence-free). 48 kHz, Vorbis (quality 0.6) for SFX/ambience, Vorbis 0.5 streaming for music, PCM for very short UI clicks. Max real voices 64, virtual 512. 3D sounds: logarithmic rolloff tuned for an isometric camera (listener on the **player**, not the camera — attach `AudioListener` to a child of the player at head height; camera-only listeners make isometric panning feel wrong).

---

## 1. Naming and id conventions

- SFX: `sfx_<domain>_<subject>_<action>[_<variant>]`, e.g. `sfx_player_dodge_roll`, `sfx_enemy_drowned_attack_swipe`. Variants are numbered files of one id: `sfx_player_footstep_cobble_01.ogg … _06.ogg`; the id selects randomly without immediate repeat, ±4 % pitch, ±1.5 dB volume.
- Ambience: `amb_<zone_id>_<layer>` (zone ids from CANON), one-shots `amb_<zone_id>_os_<thing>`.
- Music: `mus_<context>[_<layer>]`.
- Synth-generated assets: `syn_<recipe>` (recipe ids in §7); a synth asset may back an sfx id.
- VO: `VO/<speaker>/<line_id>.ogg` (§8).
- Data: `Assets/Data/Audio/sound_events.json` maps id → clips, mixer group, 2D/3D, volume, pitch range, max instances, cooldown, priority. Programmers call `Audio.Play("sfx_…", position)` only by id. Missing id → logs a warning once, plays `sfx_placeholder_beep` in dev builds, silence in release.
- Column **Src**: `S` = synthesizable in code (recipe in §7), `C` = needs CC0 sample (sources §9), `S/C` = synth placeholder now, replace with sample later (tag `placeholder: true` in data).

---

## 2. SFX list

### 2.1 Player — movement, resources, general

| id | Description | Src | Var |
|---|---|---|---|
| `sfx_player_footstep_cobble` | Boot on wet cobbles | C | 6 |
| `sfx_player_footstep_wood` | Boot on dock planks (hollow) | C | 6 |
| `sfx_player_footstep_dirt` | Mud/dirt, farm | C | 6 |
| `sfx_player_footstep_water` | Ankle-deep water splash | S/C | 6 |
| `sfx_player_footstep_stone_interior` | Church flagstone, reverby | C | 6 |
| `sfx_player_footstep_grass` | Dry ash grass (z03) | C | 6 |
| `sfx_player_cloth_move` | Coat rustle layer on run start/stop | C | 4 |
| `sfx_player_dodge_roll` | Whoosh + body thud + cloth | S/C | 3 |
| `sfx_player_dodge_iframe_perfect` | Subtle "tick" when an attack passes through i-frames | S | 1 |
| `sfx_player_dodge_cooldown_ready` | Very soft tick (option, off by default) | S | 1 |
| `sfx_player_hit_light` | Grunt-less flesh impact (no VO yet) | C | 4 |
| `sfx_player_hit_heavy` | Heavy impact + stagger breath | C | 3 |
| `sfx_player_hit_eldritch` | Impact with inverted reverb + `syn_hue_tone` sting | S | 3 |
| `sfx_player_block` | Parry/block (if Mechanics adds block) | C | 3 |
| `sfx_player_death_physical` | Body fall, gear clatter | C | 2 |
| `sfx_player_death_eldritch` | Body fall into water, underwater muffle sweep | S/C | 1 |
| `sfx_player_levelup` | Brass bell + rising choir pad (in-world 3D) | S | 1 |
| `sfx_player_respawn` | Gas lamp ignition + breath | S/C | 1 |
| `sfx_player_interact` | Generic hand/use | C | 3 |
| `sfx_player_pickup_generic` | Item lifted (cloth/leather) | C | 3 |
| `sfx_player_lantern_on` | Belt lantern lights in z05 | S | 1 |
| `sfx_player_breath_low_life` | Laboured breathing loop at < 30 % life | C | 1 loop |
| `sfx_tonic_drink_life` | Cork pop, swallow, glass clink | C | 3 |
| `sfx_tonic_drink_will` | Cork pop, swallow, faint shimmer | C+S | 3 |
| `sfx_tonic_drink_sanity` | Laudanum dropper + low exhale | C | 3 |
| `sfx_tonic_empty` | Empty vial rattle | C | 1 |
| `sfx_tonic_charge_full` | Glass ping when a tonic refills | S | 1 |
| `sfx_safehaven_enter` | Gas lamp hiss swells, warm room tone | S | 1 |
| `sfx_safehaven_exit` | Hiss fades | S | 1 |
| `sfx_waypoint_activate` | Call-box bell rings, relay clunk | S/C | 1 |
| `sfx_waypoint_travel` | Telephone line hum → static → cut | S | 1 |
| `sfx_zone_transition` | Door / gate / descent per type | C | 4 |
| `sfx_door_wood_open`, `sfx_door_iron_open`, `sfx_gate_open` | Doors | C | 2 each |
| `sfx_chest_open_wood`, `sfx_chest_open_iron` | Chests | C | 2 each |
| `sfx_lore_pickup` | Paper rustle + faint whisper | C+S | 3 |
| `sfx_lore_forbidden_read` | Page turn + reversed whisper swell | S | 1 |

### 2.2 Sanity

| id | Description | Src |
|---|---|---|
| `sfx_sanity_drain_tick` | Soft wet click + high whisper, rate-limited 4/s | S |
| `sfx_sanity_threshold_down_unsettled` | Low string scrape, single | S |
| `sfx_sanity_threshold_down_fractured` | Glass crack + reversed piano note | S/C |
| `sfx_sanity_threshold_down_mad` | Choir gasp, heartbeat skip | S |
| `sfx_sanity_threshold_up` | Gentle warm chime | S |
| `sfx_sanity_breakdown_onset` | Sub drop + tinnitus spike + rushing water | S |
| `sfx_sanity_breakdown_loop` | Distorted heartbeat + whisper chorus (loop) | S |
| `sfx_sanity_breakdown_recover` | Gasp-like noise inhale, room returns | S |
| `sfx_sanity_unseen_appear` | Very quiet dry click right beside the listener (no reverb) | S |
| `sfx_sanity_hallucination_vanish` | Phantom dies: sound reversed, no impact | S |
| `sfx_sanity_insight_gain` | Hue tone + paper flip | S |
| Continuous layers (`syn_whispers`, `syn_tinnitus`, `syn_heartbeat`, `syn_drone_sanity`) | See §5.2 | S |

### 2.3 Rites by category

The Skills agent assigns each Rite a `sfx_category` + `damage_type`. Each category has a standard event set; the type layer is added on top. Per-Rite overrides use `sfx_rite_<rite_id>_<event>` if present (looked up first).

Standard events per category: `_cast` (or `_fire`), `_loop` (channel/sustain), `_travel` (projectile loop, 3D), `_impact`, `_expire`.

| Category id | Used by | Events | Character | Src |
|---|---|---|---|---|
| `tome_bolt` | Scholar projectile spells | cast, travel, impact | Page flutter + whispered syllable + projectile hum | S (+C paper) |
| `tome_aoe` | Scholar area spells | cast, impact, loop | Book slam shut + bloom | S/C |
| `curse` | Scholar debuffs | cast, apply, expire | Inhaled whisper, dry, no reverb | S |
| `summon` | Minor horrors | cast, spawn, minion_attack, minion_death | Wet tearing + chitter | S/C |
| `ward` | Defensive spells | cast, loop, break | Glass hum, salt pour | S/C |
| `firearm_revolver` | Gunfighter | fire, reload, empty_click, shell | .38/.45 crack + room tail | S/C |
| `firearm_shotgun` | Gunfighter | fire, pump, reload, shell | Big boom, pump-action rack | S/C |
| `firearm_smg` | Tommy gun | fire_loop (start/loop/tail), reload_drum | Rapid .45 chatter, drum rattle | S/C |
| `ammo_warded` | Inscribed ammo modifiers | fire_layer, impact_layer | Bell ping layered on shots | S |
| `trap` | Traps / throwables | throw, arm, trigger, explode | Metal clank, fuse hiss, blast | S/C |
| `gun_mobility` | Gunfighter dashes | cast | Coat whoosh, spur jingle | C |
| `melee_strike` | Zealot fast hits | swing, impact_flesh, impact_armour | Fist/knuckle thud, cloth swish | C |
| `melee_slam` | Zealot heavy slams | windup, impact, debris | Ground crack, rocks | S/C |
| `relic_holy` | Zealot relics (light) | cast, impact, loop | Church bell partials, censer chain | S/C |
| `relic_abyssal` | Zealot relics (below) | cast, impact, loop | Deep whale-like groan, water surge | S |
| `warcry` | Shouts/auras (no VO: use instrument) | cast, loop | Brass foghorn blast + chest thump | S |
| `movement_leap` | Leaps/charges | cast, land | Whoosh, heavy land | S/C |

Damage-type layers (added to impact/cast by type): `sfx_layer_physical` (meaty thud), `sfx_layer_fire` (whoomph + crackle tail), `sfx_layer_cold` (ice crackle + water hiss), `sfx_layer_lightning` (snap + arc buzz), `sfx_layer_eldritch` (`syn_hue_tone` sting + reverse swell, **always dry**).

Ailment events (apply / tick-loop / expire): `sfx_ailment_bleed_apply`, `sfx_ailment_burn_apply`, `sfx_ailment_burn_loop`, `sfx_ailment_chill_apply`, `sfx_ailment_freeze_apply`, `sfx_ailment_freeze_shatter`, `sfx_ailment_shock_apply`, `sfx_ailment_dread_apply`, `sfx_ailment_dread_loop`, `sfx_ailment_expire`. Player-side apply sounds are louder than enemy-side.

Combat feel: `sfx_hit_crit` (sharp transient + 40 ms pitch-down), `sfx_hit_stagger` (poise break: heavy metal ring), `sfx_kill_overkill` (gore splash, rate-limited), `sfx_hitstop_whoosh` (sub-audible air on hitstop frames).

### 2.4 Enemies (generic families; AI/Enemies agent maps enemy ids → family)

Each family has: `_idle` (3D, loop or random barks, 25 m), `_alert` (aggro), `_move` (footstep/slither layer), `_attack_<name>_windup` (**telegraph tell**), `_attack_<name>_impact`, `_hurt`, `_death`.

| Family prefix | Wind-up tells (examples) | Character | Src |
|---|---|---|---|
| `sfx_enemy_drowned_*` | `attack_swipe_windup` wet gurgle inhale; `attack_lunge_windup` gill flutter | Waterlogged gurgles, dripping, bubbling breath, squelching steps | S/C |
| `sfx_enemy_tidebrute_*` | `attack_slam_windup` shell-crust grinding 0.8 s; `attack_charge_windup` foot-stomp ×2 | Huge, slow, creaking barnacles, whale groan | S/C |
| `sfx_enemy_cultist_gun_*` | `attack_aim_windup` hammer-cock click + muttered prayer (instrument, not voice) 0.5 s | Revolver/rifle fire (shares `firearm_*` with enemy reverb), hymn hum idle | S/C |
| `sfx_enemy_cultist_caster_*` | `attack_cast_windup` lantern flare whoosh + Hue tone 0.6 s | Chanting texture (synth formant drone, no words) | S |
| `sfx_enemy_cultist_melee_*` | `attack_hook_windup` chain rattle | Gaff hooks, knives | C |
| `sfx_enemy_colour_beast_*` | `attack_bite_windup` crystalline chatter | Livestock gone wrong: lowing played slowed & pitch-shifted, crumbling crystals | S/C |
| `sfx_enemy_colour_plant_*` | `attack_burst_windup` creaking wood + rising Hue tone | Orchard trees, spore bursts | S/C |
| `sfx_enemy_rats_*` | swarm `attack_swarm_windup` squeal crescendo | Swarm loop scales with count (one emitter per swarm, not per rat) | C |
| `sfx_enemy_below_*` (Things from Below / elites) | `attack_tendril_windup` wet crack + sub pulse | Clicks, sub-bass, inverted reverb | S |
| `sfx_enemy_unseen_*` | `attack_windup` silence-gap: ambience ducks −12 dB for 0.4 s then a dry click | Barely audible, too close, no reverb | S |
| `sfx_enemy_phantom_*` | Same as the real enemy it copies, but **no footsteps** and slightly detuned (−30 cents) — fairness tell | — | S (DSP on copies) |

Elite/mini-boss (generic, final names from Enemies agent):
- `sfx_miniboss_z03_*` (Hollow Fields mini-boss): intro roar = stretched cow + crystal chime; tells `windup_<attack>`.
- `sfx_elite_z04_*` (St. Brendan's elite): candle-snuff sounds as arena candelabra die (`sfx_elite_z04_candle_snuff`), bell toll tell.

Act boss — **Father Josiah Crane, the Tide-Bishop** (`sfx_boss_crane_*`):
| id | Description | Src |
|---|---|---|
| `sfx_boss_crane_intro` | Organ cluster swells from under water, a single bell | S/C |
| `sfx_boss_crane_sermon_loop` | P1 wordless "sermon": formant-synth vowels, close and dry | S |
| `sfx_boss_crane_censer_swing_windup` / `_impact` | Chain + censer whoosh / metal bash | C |
| `sfx_boss_crane_tide_call_windup` | P2 water rising roar, 1.2 s | S |
| `sfx_boss_crane_tide_wave_impact` | Wave crash | S/C |
| `sfx_boss_crane_phase_transition_1to2`, `_2to3` | Body unfolding: cracking bone, membrane stretch, sub drop | S/C |
| `sfx_boss_crane_starmouth_beam_windup` | P3: `syn_hue_tone` rising Shepard glissando, 1.5 s — the loudest tell in the game | S |
| `sfx_boss_crane_starmouth_beam_loop` | Beam sustain | S |
| `sfx_boss_crane_summon_congregation` | Many wet footsteps converge | C |
| `sfx_boss_crane_hurt`, `_stagger`, `_death` | Death: everything stops; one bell; water drains; Hue tone resolves to a consonant chord for the first time | S/C |

### 2.5 Environment / props
`sfx_env_barrel_break`, `sfx_env_crate_break`, `sfx_env_glass_break`, `sfx_env_lamp_shatter` (lamp destroyed: gas hiss stops), `sfx_env_bell_toll`, `sfx_env_foghorn` (distant), `sfx_env_train_hiss` (z01 locomotive steam), `sfx_env_radio_static` (period radio, 3D, occasionally a whisper), `sfx_env_gramophone` (hub speakeasy, plays a CC0/public-domain 1920s record), `sfx_env_water_drip`, `sfx_env_chain_creak`, `sfx_env_door_slam_distant`, `sfx_env_rat_scurry`. All C except drip/static/foghorn (S/C).

### 2.6 UI events (2D, UI mixer group)

| id | Event | Src |
|---|---|---|
| `sfx_ui_hover` | Button/cell hover (very soft brass tick) | S |
| `sfx_ui_click` | Button press | S |
| `sfx_ui_back` | Close/back | S |
| `sfx_ui_open_panel` / `sfx_ui_close_panel` | Panel open (book/leather) / close | C |
| `sfx_ui_tab` | Tab switch (paper) | C |
| `sfx_ui_error` | Generic invalid (muted clunk) | S |
| `sfx_ui_error_nowill` | Not enough Will | S |
| `sfx_ui_error_nomoney` | Not enough money (coin purse empty) | C |
| `sfx_ui_error_cooldown` | Skill on cooldown (rate-limited) | S |
| `sfx_ui_item_pickup_<category>` | Inventory pickup: `weapon_firearm`, `weapon_melee`, `armour_cloth`, `armour_leather`, `armour_metal`, `jewellery`, `charm`, `tonic`, `reagent`, `rite`, `glyph`, `paper` | C |
| `sfx_ui_item_place_<category>` | Put down (same categories) | C |
| `sfx_ui_equip_<category>` | Equip (same categories; firearms get a cylinder spin) | C |
| `sfx_ui_unequip` | Unequip | C |
| `sfx_ui_item_destroy` | Destroy confirm (paper burn) | S/C |
| `sfx_ui_vendor_buy` / `sfx_ui_vendor_sell` | Coins | C |
| `sfx_ui_identify` | Wax seal crack | C |
| `sfx_ui_reagent_apply` | Reagent used on item (alchemical fizz; type layers per reagent) | S |
| `sfx_ui_reagent_apply_unique_result` | Crafting yields a great result | S |
| `sfx_ui_rite_socket` / `sfx_ui_glyph_socket` / `sfx_ui_glyph_unsocket` | Rite panel | S/C |
| `sfx_ui_rite_levelup` | Rite level up | S |
| `sfx_ui_passive_hover_allocatable` | Twinkle | S |
| `sfx_ui_passive_allocate` | Star ignites + line draws (glass harmonica) | S |
| `sfx_ui_passive_apply` | Commit pending (constellation chord) | S |
| `sfx_ui_passive_refund` | Star gutters out | S |
| `sfx_ui_levelup` | Level-up banner (HUD) | S |
| `sfx_ui_quest_update` | Pen scratch | C |
| `sfx_ui_quest_complete` | Typewriter carriage return + bell | C |
| `sfx_ui_dialogue_advance` | Page tick | S |
| `sfx_ui_dialogue_type` | Typewriter reveal tick (very quiet, optional) | S |
| `sfx_ui_map_open` | Map unfold | C |
| `sfx_ui_toast` | Notification | S |
| `sfx_ui_toast_false` | False toast at Mad (identical to real — that's the point) | S |
| `sfx_ui_lowlife_heartbeat` | Low-life warning | S |
| `sfx_ui_class_occult_scholar` / `_gunfighter` / `_zealot` | Character creation hover stings | S/C |
| `sfx_ui_save` | Autosave indicator | S |
| **Loot drop by rarity** (3D at item, but on UI group so it's never masked) | | |
| `sfx_loot_drop_common` | Soft thud by material (`_metal`, `_cloth`, `_glass`, `_paper` variants) | C |
| `sfx_loot_drop_magic` | Thud + light glass shimmer | C+S |
| `sfx_loot_drop_rare` | Thud + brass bell partial + low swell (1.2 s) | S/C |
| `sfx_loot_drop_unique` | Thud + `syn_hue_tone` chord + distant choir breath (2.5 s); ducks music −4 dB, SFX −3 dB | S |
| `sfx_loot_drop_reagent` | Glass vial clink (distinct pitch per reagent tier) | C+S |
| `sfx_loot_drop_rite` | Paper flutter + teal-coloured chime | S |
| `sfx_loot_drop_quest` | Amber chime | S |
| `sfx_loot_drop_currency` | Coins scatter | C |
| `sfx_loot_beam_loop_unique` | Quiet 3D hum loop near unique beams (radius 12 m) | S |

---

## 3. Ambience per zone

Each zone: a stereo **bed** (2D, looping 2–4 min, crossfaded), **3D emitters** placed by Level Builder (looping, small radius), and **random one-shots** (scheduler picks a sound every N–M seconds at a random position 15–40 m from listener). Beds are ducked −6 dB in combat by the Combat snapshot; one-shots pause in combat.

| Zone (CANON id) | Bed `amb_<zone>_bed` | Emitters | One-shots (`amb_<zone>_os_*`) |
|---|---|---|---|
| `z01_rail_cut` | Dusk wind through a rock cutting (S: band-passed pink noise), distant crows | `amb_z01_rail_cut_loco_steam` (hissing engine), `_telegraph_wires` (wind hum), `_lantern` | crow call, distant train whistle (doppler), rock trickle, carriage creak, one far-off scream at the tutorial's end |
| `z00_marrow_harbor` | Night harbour: lapping water, rigging creaks, distant surf (S/C) | `_gas_lamp` hiss (every lamp, 4 m), `_hotel_interior` (piano room tone, murmurs — 1920s walla, C), `_speakeasy_gramophone`, `_dock_water`, `_foghorn` | bell buoy, gull (rare — wrong time of night, so rare and unsettling), door slam, dog bark that stops mid-bark, radio song snippet from a window |
| `z02_saltworks` | Heavy fog: muffled surf, constant drip, cannery machinery idling with no one working it (S/C) | `_cannery_machine` (rhythmic clank), `_conveyor`, `_fish_house_flies`, `_flooded_street_water`, `_safe_haven_lamp` | foghorn, chain dragged, wet footsteps that aren't yours (3D, behind listener), splash, metal groan |
| `z02b_lighthouse` | Storm: wind, rain on rock, big surf (S: noise) | `_lighthouse_mechanism` (clockwork rotation tick), `_lamp_room_hum`, `_rain_on_glass` | thunder (respect flashing setting for paired visuals), gull swept past, lens chime, Hue tone from the lens |
| `z03_hollow_fields` | **Wrong quiet**: no insects, no birds; a faint high tone (S: sine 9.8 kHz at −42 dBFS) + dry wind through grey grass | `_well` (Hue tone + echo from far too deep), `_windmill_creak`, `_barn_interior`, `_orchard_crystal_tinkle` | apple falling that doesn't land, livestock lowing slowed, wind chime that plays a wrong interval, crystals cracking |
| `z04_st_brine` | Exterior: graveyard wind, sea behind; Nave: huge reverb room tone, candle flutter, drips; Undercroft: water to ankles, pipes | `_organ_drone` (a stuck organ pipe, S), `_candles`, `_bell_tower` (wind in bells), `_undercroft_water`, `_safe_haven_lamp` | distant bell toll (13 times), choir breath, pew creak, water gush, whispered hymn (synth) |
| `z05_cistern` | Deep cavern: sub-bass water movement, huge dripping space (S) — and the **Star**: `syn_hue_tone` bed at the arena, distance-attenuated | `_star_fragment` (Hue tone, 40 m), `_waterfall`, `_congregation_murmur` (formant synth drone) | huge drip, stone shift, something large moving in water, your own footsteps echoing back late (delay 1.4 s) |

Reverb zones (AudioReverbZone / mixer reverb sends): `hub_street` (short slap), `wharf_fog` (damped, dark), `church_nave` (decay 4.5 s), `undercroft` (3 s, wet), `cistern` (6 s, dark), `interior_small` (0.6 s). Outside sounds bypass reverb (`Sanity/Outside` group has no reverb send).

---

## 4. Music

Style: sparse modern-chamber + period colour. Instruments: bowed piano, cello & double bass (sul ponticello, col legno), detuned upright piano, pump organ / church organ, glass harmonica, brass (muted cornet for period 1920s colour in the hub — a dance-band record playing in the speakeasy, diegetic), field drums, plus synth drones derived from `syn_hue_tone`. Keys: avoid resolved major/minor; drones on D with a lowered 2nd and a raised 4th. Tempo 52–72 BPM explore, 96–112 combat. Music is **layered stems** (same length & tempo per cue, sample-accurate start via `AudioSource.PlayScheduled`).

| Cue id | Context | Layers / stems | Notes |
|---|---|---|---|
| `mus_menu` | Main menu | piano, strings pad, sea foley | 2:30 loop |
| `mus_charcreate` | Character creation | menu cue variant with class stings | |
| `mus_hub_marrow_harbor` | Hub | `_base` (sparse piano + bowed bass), `_hotel` (warm strings, only inside the Lamplight Hotel) | Never combat |
| `mus_safehaven` | Any safe haven (z02–z04) | warm pump organ + soft strings | Crossfades in over 2 s on entering a lamp-lit area |
| `mus_explore_<zone_id>` | Per combat zone | `_l0` drone (always), `_l1` texture (pulses, plucks), `_l2` melody fragment (rare) | Explore layer plays only 40 % of the time: 90–150 s on, 60–120 s silence (drone fades to ambience) |
| `mus_combat_<zone_id>` | Combat | `_l1` percussion low, `_l2` strings ostinato, `_l3` brass/organ stabs | Intensity-driven (§5.1) |
| `mus_miniboss_z03` | Mini-boss | single cue, 2 intensity layers | |
| `mus_elite_z04` | Elite | organ-led cue | |
| `mus_boss_crane_p1` | "The Sermon" | organ, choir pads (synth formants), slow drums | 72 BPM |
| `mus_boss_crane_p2` | "The Tide" | P1 stems + low brass + water percussion, 96 BPM | Transition: `mus_boss_crane_trans_1to2` (6 s bridge) |
| `mus_boss_crane_p3` | "The Star-Mouth" | everything + Hue-tone choir, 112 BPM; all stems pitched toward the Hue cluster | Transition `_trans_2to3` (8 s) |
| `mus_boss_victory` | Crane defeated | Solo cello, resolves to a single consonant chord, then silence | |
| `mus_death_sting` | Player death | 4 s descending bowed piano | |
| `mus_breakdown_layer` | Breakdown | Replaces all music: distorted reversed stems of the current cue | |
| `mus_act_complete` | Act end | 60 s | |
| `mus_stinger_discovery` | New zone / waypoint discovered | 3 s | |
| `mus_stinger_unique` | (alternative to `sfx_loot_drop_unique` musical tail) | 2.5 s | |

Placeholder plan: until composed or sourced, every music cue is generated from `syn_drone` + `syn_hue_tone` + sparse `syn_piano_pluck` (§7) so the hooks exist and the mood is right.

---

## 5. Adaptive rules

`MusicDirector` and `SanityAudio` are code systems (Audio programmer). Parameters update at 10 Hz; all gain changes ramp (no clicks).

### 5.1 Combat intensity
```
threat = Σ over enemies aggroed on the player within 25 m of weight(rarity)
   weight: normal 1, magic 2, rare 5, unique/elite 10, phantom 0.5, unseen 3
intensity_raw = clamp01(threat / 20) * 0.7 + clamp01(recentDamageTaken / maxLife over 5 s) * 0.3
intensity = smooth(intensity_raw, attack 0.5 s, release 6 s)
```
- `intensity < 0.05` for 8 s → **Explore** state (combat stems fade out over 4 s, explore schedule resumes after 10 s of silence).
- `≥ 0.05` → **Combat**: `_l1` on (fade-in 1.5 s, bar-quantised); `≥ 0.35` → `_l2`; `≥ 0.7` → `_l3`. Layers never drop more than one level per bar.
- Ambience bed −6 dB in Combat; one-shot scheduler paused.
- Boss fights override with the boss state machine: phase n → `mus_boss_crane_p<n>`; transitions wait for the next bar (max 2 s) then play the `_trans` bridge.
- Safe haven entry forces Explore and switches to `mus_safehaven` unless enemies are aggroed.
- Mixer snapshots: `Explore`, `Combat`, `Boss`, `SafeHaven`, `Interior`, `Pause`, `Breakdown`, `Underwater` (z05 P2 when player is in water deeper than 0.5 m: low-pass 1.2 kHz on SFX/Ambience). `AudioMixer.TransitionToSnapshots` with weights.

### 5.2 Sanity layers
Sanity layers live in the `Sanity` mixer group (own slider "Sanity audio effects", min 25 % so the mechanic stays audible). Inside a safe haven, all sanity layers fade to 0 over 2 s regardless of value.

| Threshold | Whispers (`syn_whispers`) | Tinnitus (`syn_tinnitus`) | Heartbeat (`syn_heartbeat`) | Drone (`syn_drone_sanity`) | Other |
|---|---|---|---|---|---|
| Lucid 100–75 | off | off | off | off | — |
| Unsettled 74–50 | −36 dB, 1 whisper voice, random pan, bursts every 20–40 s | off | off | −40 dB low drone | Music explore layers detune −10 cents |
| Fractured 49–25 | −28 dB, 3 voices, bursts every 8–15 s, occasionally **behind** the listener (rear 3D position) | −38 dB, 7.2 kHz, swells for 3–6 s on eldritch hits | −34 dB, 62 bpm | −32 dB, beating | Reverb tails +20 %; world SFX low-pass 12 kHz |
| Mad 24–1 | −22 dB, 5 voices continuous murmur + intelligible-sounding bursts (they are not words) | −30 dB, constant faint, swells to −18 dB on eldritch hits | −26 dB, 84 bpm, skips a beat 1 in 12 | −26 dB, Shepard descending | Music stems pitch-wobble ±15 cents (0.2 Hz); 1 in 6 enemy sounds replaced by its phantom variant (detuned) |
| Breakdown 0 | full chorus −14 dB | −16 dB spike then decays | 120 bpm, loud (−18 dB) | −18 dB | `Breakdown` snapshot: music replaced by `mus_breakdown_layer`, SFX low-pass 800 Hz, everything but sanity layers −12 dB |

- Values interpolate continuously **within** each band by distance to the next threshold (e.g. at sanity 30 the Fractured values are 80 % of the way toward Mad's), so drops feel gradual; threshold crossings add the one-shot stingers (§2.2).
- Eldritch damage taken briefly (+0.5 s) pushes the layers one band lower ("sanity spike").
- Hallucinated enemies' sounds: same as real but no footsteps, −30 cents (fairness rule, mirrors the visual "no shadow" rule).
- Accessibility "Distortion intensity" also scales the pitch-wobble/low-pass; "Sanity audio effects" scales layer volumes.

---

## 6. Mixer layout and ducking

```
Master
├── Music                    (slider: Music)
│   ├── Music_Stems          (explore/combat/boss stems)
│   └── Music_Stingers
├── SFX                      (slider: SFX)
│   ├── SFX_Player           (player actions, footsteps; priority high)
│   ├── SFX_Skills           (Rite casts/impacts)
│   ├── SFX_Enemies          (send → Reverb)
│   ├── SFX_Telegraphs       (enemy wind-up tells — never ducked by anything except Pause)
│   ├── SFX_Impacts
│   ├── SFX_Loot             (drops; UI-like priority, routed here so SFX slider affects it)
│   └── SFX_Env              (props, doors)
├── Ambience                 (slider: Ambience)
│   ├── Amb_Bed
│   └── Amb_Emitters         (send → Reverb)
├── UI                       (slider: UI)
├── Voice                    (slider: Voice)  — Dialogue, Barks (future VO)
├── Sanity                   (slider: Sanity audio effects; no reverb send — "Outside" sounds are dry)
│   ├── Sanity_Whispers
│   ├── Sanity_Tinnitus
│   ├── Sanity_Heartbeat
│   └── Sanity_Drone
└── FX_Returns
    └── Reverb               (SFX Reverb effect; zone presets switched by snapshot / exposed params)
```
Exposed parameters: `vol_master`, `vol_music`, `vol_sfx`, `vol_ambience`, `vol_ui`, `vol_voice`, `vol_sanity`, `lp_sfx_cutoff`, `lp_amb_cutoff`, `reverb_room`, `reverb_decay`, `music_pitch` (wobble).

Ducking (Unity "Duck Volume" effect on receiver, "Send" on trigger group):
| Trigger | Ducks | Amount | Attack / Release |
|---|---|---|---|
| Voice (any dialogue VO) | Music, Ambience, SFX_Env | −8 dB, −5 dB, −3 dB | 80 ms / 400 ms |
| SFX_Telegraphs (boss tells) | Music, SFX_Enemies (other), Amb | −5, −3, −4 dB | 20 ms / 300 ms |
| `sfx_loot_drop_unique` | Music, SFX | −4, −3 dB | 20 ms / 1 s |
| Player low life (< 30 %) | Music | −4 dB + lp 4 kHz | 500 ms / 1 s |
| Pause menu | Music −6 dB, all game groups low-pass 800 Hz | snapshot `Pause` | 200 ms |
| Breakdown | see §5.2 | snapshot | 50 ms / 1.5 s |

Voice limits: footsteps max 6 voices, enemy idle 8, impacts 12 (steal oldest), SMG fire uses a dedicated loop not one-shots. Per-id cooldowns: `sfx_sanity_drain_tick` 0.25 s, `sfx_ui_error*` 0.5 s, `sfx_kill_overkill` 0.1 s.

---

## 7. Procedural synthesis (what can be made in code)

Two modes:
- **Offline** (preferred): `Tools/Audio/synth.py` (numpy + soundfile/wave, owned by the Audio programmer) renders `syn_*` recipes to 48 kHz WAV with N variations (seeded) into `Assets/Audio/Synth/`, which the importer treats like any sample. Deterministic, cheap at runtime.
- **Runtime** (continuous layers only): `OnAudioFilterRead` generators for `syn_tinnitus`, `syn_heartbeat` (tempo-variable), `syn_drone_sanity`, `syn_whispers` (granular from pre-rendered whisper grains). Keep DSP < 0.3 ms/frame.

Notation: `noise_w` white, `noise_p` pink, `noise_b` brown; `env(a, d)` attack/exp-decay; `bp(f, Q)` band-pass; `lp`, `hp`; `sin(f)`.

| Recipe | Backs ids | Recipe |
|---|---|---|
| `syn_gunshot` | `firearm_*` placeholders, cultist gunfire | Layer A "crack": noise_w → hp 1.5 kHz, env(0.5 ms, 25 ms), soft-clip ×3. Layer B "body": sin 70→45 Hz pitch drop over 60 ms, env(1 ms, 120 ms). Layer C "tail": noise_p → lp 2 kHz → env(5 ms, 600 ms) → convolve with exponential decaying noise IR (zone reverb). Revolver: A+B+C. Shotgun: A wider (hp 800 Hz, 40 ms), B 55→35 Hz 200 ms, C 1.2 s. SMG: A short (12 ms) + B 90 Hz 50 ms, loop at 10–12 Hz with ±5 % jitter; tail separate. Mechanical: add a 2 ms metallic click (bp 3.5 kHz Q 8) 30 ms after for revolver hammer. |
| `syn_whispers` | sanity whispers, curse, cultist chanting, lore forbidden | Grain source: noise_w → 2–3 parallel bp formants for vowels (e.g. /a/ 700 & 1220 Hz, /i/ 300 & 2300 Hz, /u/ 300 & 870 Hz, Q 6–10) plus a sibilant layer (noise_w hp 4 kHz) for /s/ /sh/. "Syllables" = 80–220 ms grains with env(15 ms, 60 ms) choosing random vowel/consonant patterns (C-V-C); 4–12 syllables per phrase, phrase gaps 0.3–1.2 s; amplitude LFO 3–5 Hz; random 50 % of phrases reversed; pan random; 1–5 voices detuned (formant shift ±15 %). Never forms real words. |
| `syn_drone` / `syn_drone_sanity` | music placeholder beds, sanity drone, cistern | 3–5 saw oscillators at D1/D2 + a lowered 2nd (Eb) + raised 4th (G#), each detuned ±3–7 cents, → lp 300–900 Hz with LFO 0.03–0.1 Hz → subtle chorus. Sanity variant: add a **Shepard** descending glide (8 octave-spaced sines under a Gaussian spectral envelope, glide 1 octave / 40 s). |
| `syn_hue_tone` | the Hue: loot unique, eldritch layer, Star, beam | FM bell: carrier ratios 1 : √2 : π/2 (inharmonic), modulation index decays 4 → 0.5 over 2 s; three such bells at 220, 311 (≈ √2·220), 345.6 (π/2·220) Hz create a slow beating cluster; add 0.3 % random pitch jitter at 23 Hz (matches the visual micro-jitter); render dry (no reverb); for sustains loop with crossfade. |
| `syn_tinnitus` | sanity tinnitus | sin 7.2 kHz (± random 50 Hz drift), AM at 0.3 Hz depth 20 %, plus very low noise_w hp 6 kHz at −20 dB relative. Swell envelope on events. |
| `syn_heartbeat` | sanity heartbeat, low life | "lub": sin 55 Hz → 42 Hz pitch drop over 80 ms, env(3 ms, 120 ms), + noise_b lp 150 Hz click; "dub" 180 ms later at 60 % amplitude, 48 → 38 Hz. Tempo param in bpm; skip-beat param. |
| `syn_ui_tick` / `syn_ui_click` | hover, click, back, error | Tick: sin 2.4 kHz env(0.5 ms, 15 ms) + noise_w bp 5 kHz 4 ms (brass-ish); click: two of those 12 ms apart, lower (1.6 kHz); error: sin 180 Hz square-ish (soft-clipped) env(2, 90 ms) + 140 Hz. |
| `syn_chime` | level-up, quest bells, passive allocate, rare drop partial | Additive bell: partials 1, 2.76, 5.40, 8.93 × f0 with amplitudes 1, 0.6, 0.35, 0.2 and decays 3 s, 1.6 s, 0.9 s, 0.5 s; glass harmonica variant: partials 1, 2, 3 with slow 4 ms attack and vibrato 5 Hz. |
| `syn_water_drip` | drips, cistern | sin with exponential pitch rise 600 → 1400 Hz over 15 ms, env(0.5 ms, 40 ms), plus tiny noise splash; random f0 ±30 %. Render into a reverb tail for caverns. |
| `syn_wind` | z01/z02b beds, telegraph wire hum | noise_p → bp (center 300–800 Hz LFO 0.05 Hz, Q 1–3) + gust envelope (random 4–10 s swells); wire hum: add sin 120/180 Hz with slow AM. |
| `syn_surf` | harbour, lighthouse surf | noise_b + noise_p mix → lp 800 Hz, wave envelope: slow attack 2–3 s, decay 3–5 s, random period 6–11 s; lapping: short 0.4 s bursts bp 400 Hz. |
| `syn_rain` | lighthouse storm, drizzle | Dense random impulses (2–5 k/s) each a 1 ms bp-filtered click (2–6 kHz) over noise_p lp 3 kHz bed. |
| `syn_fire` | burn loop, braziers, fire layer | noise_b lp 500 Hz roar + Poisson crackles (5–25/s): 1–4 ms noise_w bursts hp 2 kHz with random amplitude. |
| `syn_whoosh` | dodge, swings, projectiles | noise_p → bp sweep 300 → 1800 → 500 Hz over 0.25–0.5 s, Q 2, env symmetrical; doppler-like pitch by sweep speed. |
| `syn_impact` | generic impacts, slam | sin 60→35 Hz 150 ms + noise_b lp 400 Hz env(1, 80 ms) + noise_w hp 3 kHz 5 ms transient; heavy: double the low layer length, add debris (5–15 random clicks over 300 ms). |
| `syn_static` | radio, waypoint travel | noise_w → bp 1–3 kHz with random crackle gating (Poisson 30/s) and a 50 Hz hum. |
| `syn_formant_choir` | Crane sermon, congregation, choir pads | Sawtooth chord (4–8 voices) → parallel formant filters for "ah/oh" (Q 8) → slow vibrato 5 Hz ±15 cents, random per voice → lp 4 kHz. |
| `syn_piano_pluck` | music placeholder melodies | Karplus–Strong string (delay = 1/f0, averaging filter 0.996) + soft hammer noise; detune a second string +2 cents. |
| `syn_foghorn` | foghorn, warcry | Two saws 82 Hz & 123 Hz (fifth slightly flat) → lp 600 Hz, env(250 ms, sustain 1.5 s, release 1 s), slight pitch droop at the end. |

**Needs CC0 samples** (synthesis would sound fake): footsteps on all surfaces, cloth/leather foley, paper/books/pages, glass bottles/vials, coins, doors/chests/wood creaks, metal chains/hooks, gun mechanics (reload, cylinder, pump, drum), real animal sounds (crows, gulls, cattle, dogs, rats), crowd walla, fire crackle detail (synth acceptable as placeholder), water splashes/bodies falling into water, bone cracks, gore, organ (or a soundfont rendering: GeneralUser GS is free but check licence; prefer CC0 sample sets), piano (Salamander Grand Piano is CC-BY 3.0 — attribution required; acceptable only if Lead logs it — else use `syn_piano_pluck`).

---

## 8. Voice-over pipeline (future recording; text-only now)

### 8.1 Keys and files
- Every dialogue line has a stable `id` starting with `line_` (CANON). The line id **is** the VO key. Never re-use or renumber ids; if a line's text changes after recording, the Lore agent bumps `vo_version` (optional field) and the export flags it for re-recording.
- File path: `Assets/Audio/VO/<speaker>/<line_id>.ogg` → referenced in code as `VO/<speaker>/<line_id>.ogg`. `<speaker>` is the speaker id from the JSON, lower snake_case (as written by Lore, e.g. `npc_delphine_rook`, `npc_josiah_crane`, `enemy_hearer`, `narrator`, `whisper`, `player` → `player_<class_id>`). Mono, 48 kHz, Vorbis q0.7, peak −1 dBFS, loudness −20 LUFS integrated (dialogue), −18 LUFS for barks; 150 ms head/tail silence trimmed to 50 ms.
- Player character lines (if ever voiced) are per class: speaker `player` in the JSON resolves to `player_<class_id>` folder at runtime.
- Addressables group `VO` with address = `VO/<speaker>/<line_id>`; label `vo`. A build step generates `Assets/Data/Audio/vo_manifest.json` (`{line_id: address}`) by scanning the folder, so runtime does a dictionary lookup, never a file probe.

### 8.2 Runtime behaviour and text-only fallback
1. `DialogueService` shows the line (always — text is the source of truth) and raises `OnLineShown(lineId, speakerId)`.
2. `VoicePlayer` looks up `vo_manifest[lineId]`.
   - **Found:** load async (preloaded one line ahead), play on `Voice` group (2D for conversations, 3D at speaker for barks); duck per §6. If auto-advance is on, advance at clip end + 0.4 s; else wait for input. Skipping the line stops the clip (50 ms fade).
   - **Not found** (current state of the project): do nothing; the line stays text-only with the normal typewriter reveal. No warning in release; in dev builds, a one-time per-session log "VO missing for N lines (expected)".
   - **Voice volume = 0** or setting "Voice-over: Off": skip lookup entirely.
3. Subtitles are on by default and always on in dialogue boxes; the setting only affects barks.
4. Emotion/direction fields do not affect runtime (for actors), except optional `emotion` → portrait expression.
5. No code changes are needed when VO lands: drop files in the folders, run the manifest step (also runs automatically pre-build).

### 8.3 Recording list export
`design/audio/export_vo_list.py`:
```
python3 design/audio/export_vo_list.py                        # reads design/dialogue/*.json → design/audio/vo_recording_list.csv
python3 design/audio/export_vo_list.py -i design/dialogue -o /tmp/vo.csv --by-speaker /tmp/vo_by_speaker/
python3 design/audio/export_vo_list.py --vo-root Assets/Audio/VO   # marks which lines are already recorded
python3 design/audio/export_vo_list.py --strict                    # non-zero exit on duplicate ids / missing fields
```
CSV columns: `line_id, scene_id, order, speaker, vo_path, text, emotion, direction, word_count, est_seconds, recorded, notes, source_file` (plus any extra per-line fields such as `vo_version`, `quest_id`, `condition`, appended as extra columns). Sorted by speaker, then scene, then order — the way actors record. Also prints a per-speaker summary (lines, words, estimated minutes at 150 wpm + 0.6 s per line). Accepts each JSON file as one scene object `{"scene_id", "lines":[…]}`, a list of scenes, or `{"scenes":[…]}`. Choice text (if `choices` are nested in lines with their own `line_` ids) is exported too, flagged `notes=player_choice`. Rich-text tags are stripped and `{placeholders}` become `[placeholders]` so actors see where a name is inserted. Tested against the Lore agent's current `design/dialogue/` (16 files, 288 lines, ~28 min estimated, no problems reported).

---

## 9. CC0 / free sound sources

Network may be unavailable to agents; if so, everything ships with synth placeholders (§7) and the human gets a TODO with exact search terms. Record every downloaded file's source URL + licence in `Assets/Audio/CREDITS.csv` (`file, source_url, author, licence`).

| Source | Licence | Use for | Notes |
|---|---|---|---|
| **Freesound.org** with filter *License: Creative Commons 0* | CC0 | Foley, footsteps, doors, guns, animals, water, paper | Search terms: "footsteps cobblestone wet", "wooden dock footsteps", "revolver shot", "shotgun pump", "thompson", "cork pop", "pages turning", "chain rattle", "gas lamp hiss", "foghorn", "bell buoy", "seagull", "crow", "cow moo", "rat squeak", "church bell", "pipe organ note", "underwater", "splash". Requires a free account to download (human TODO if needed). Verify each file's licence badge says CC0 — Freesound mixes CC-BY and CC-BY-NC. |
| **Kenney.nl audio packs** ("Impact Sounds", "Interface Sounds", "RPG Audio", "UI Audio", "Casino Audio" for coins) | CC0 | UI clicks, impacts, coins, cloth/leather | No account needed; zip downloads |
| **OpenGameArt.org** (filter licence CC0) | CC0 | Ambience loops, some music | Check each submission's licence |
| **Sonniss GDC Game Audio Bundles** (yearly free bundles) | Royalty-free, no attribution, commercial OK — **not CC0** (no redistribution of raw files) | High-quality guns, foley, ambiences | Acceptable for the game if the Lead logs it in DECISIONS; do not commit raw bundle to a public repo |
| **FreePD.com** | Public domain (CC0) | Placeholder music, 1920s-ish tracks | Period jazz/ragtime for the speakeasy gramophone |
| **Internet Archive — US 78 rpm records** | US public domain only if old enough: under the Music Modernization Act, pre-1923 recordings became PD in 2022 and 1923–1946 recordings become PD 100 years after publication (as of 2026: published 1926 or earlier). 1928 records are **not** PD yet — verify each date | Diegetic gramophone/radio music in the hub | Use only recordings old enough to be PD; log each |
| **BBC Sound Effects (RemArc)** | Non-commercial only | **Do not use** | Listed so nobody does |
| **Pixabay audio** | Pixabay licence (not CC0) | Avoid unless Lead approves | |

---

## 10. Implementation checklist for the Audio programmer
1. `AudioMixer` asset per §6 with exposed params + snapshots.
2. `sound_events.json` + importer → `SoundEvent` ScriptableObjects; `AudioService.Play(id, pos)`, pooling (64 sources), variant randomisation, voice limiting, cooldowns.
3. Animation events `sfx_<id>` and `footstep_l/r` (surface detection by physics material → footstep id).
4. `MusicDirector` (stems, scheduling, intensity, boss phases), `AmbienceZone` (bed, emitters, one-shot scheduler), `SanityAudio` (runtime generators), `VoicePlayer` (+ manifest build step).
5. `Tools/Audio/synth.py` renders every `syn_*` recipe; all ids in §2 exist from day one (synth placeholder or sample), tagged `placeholder`.
6. Settings → mixer binding (UI_SPEC §4.18).

---

## 11. Objections to canon
None.
