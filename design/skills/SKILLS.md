# SKILLS — Rites and Glyphs (Project Drowned Star, Act I slice)

Owner: Skills designer (design wave, role 4). Binding inputs: `design/CANON.md`, `swarm/ARPG_SWARM_PROMPT.md` §1, 4, 5, 8, 12. Also read for flavour and colours: `design/lore/WORLD_BIBLE.md`, `design/art/ART_DIRECTION.md`.
Machine form: `design/data_drafts/skills.json` (same content plus precomputed `level_table` per Rite for levels 1–20). §8–9 of this doc are generated from the same source, so the two match.

---

## 1. Summary

27 Rites (9 per class) and 10 shared Glyphs. Every class gets the same kit in its own voice: a primary attack/spell, an AoE, a movement skill, a defensive/buff, a curse/debuff, a minion/trap/totem, a channel or heavy skill, and one **Insight** Rite paid for with Sanity. Each class can use **4 Rites by level 5** (levels 1, 2, 4, 5), and 6 by level 7.

| Lvl | Occult Scholar (INT) | Gunfighter (DEX) | Zealot (STR) |
|---|---|---|---|
| 1 (LMB) | `rite_torn_page` Torn Page — eldritch bolt | `rite_snap_shot` Snap Shot — revolver shot | `rite_knuckle_sermon` Knuckle Sermon — 3-hit combo |
| 2 (RMB) | `rite_brine_sigil` Brine Sigil — delayed cold AoE | `rite_coach_gun_blast` Coach Gun Blast — shotgun cone | `rite_relic_hurl` Relic Hurl — returning thrown relic |
| 4 | `rite_unwritten_name` The Unwritten Name — curse (Q) | `rite_back_alley_vault` Back-Alley Vault — movement (E) | `rite_breakwater_slam` Breakwater Slam — AoE slam (Q) |
| 5 | `rite_impossible_angle` Impossible Angle — blink (E) | `rite_bathtub_firebomb` Bathtub Firebomb — fire AoE (Q) | `rite_leap_of_faith` Leap of Faith — leap (E) |
| 6 | `rite_inkborn_servitors` Inkborn Servitors — minions (R) | `rite_typewriter_burst` Typewriter Burst — tommy gun channel (R) | `rite_iron_vow` Iron Vow — defensive buff + taunt (R) |
| 7 (F) | `rite_open_the_eye` Open the Eye — **Insight**, 12 Sanity | `rite_wrong_coloured_round` The Wrong-Coloured Round — **Insight**, 10 Sanity | `rite_call_the_undertow` Call the Undertow — **Insight**, 8 Sanity |
| 9 | `rite_threshold_ward` Threshold Ward — absorb ward | `rite_tripwire_charge` Tripwire Charge — trap | `rite_tolling_bell` Tolling Bell — curse/taunt |
| 11 | `rite_unheard_threnody` The Unheard Threnody — channel cone | `rite_dead_mans_mark` Dead Man's Mark — mark (debuff) | `rite_driftwood_saint` Driftwood Saint — totem |
| 13 | `rite_colour_blight` Colour Blight — ground DoT | `rite_hip_flask` Hip Flask — buff | `rite_anchor_sweep` Anchor Sweep — heavy melee arc |

Glyphs: `glyph_of_the_many`, `glyph_of_passage`, `glyph_of_the_wide_circle`, `glyph_of_the_narrow_way`, `glyph_of_the_heavy_hand`, `glyph_of_quick_hands`, `glyph_of_lingering`, `glyph_of_the_hue`, `glyph_of_obedience`, `glyph_of_the_unquiet_mind`.

Sanity cost scales with how much the class "listens": Scholar's Insight Rite costs 12, Gunfighter's 10, Zealot's 8 (matches the Zealot being the most sanity-resistant). Scholar Rites carry the strongest Insight bonuses (the class that gains most from low sanity).

---

## 2. Rite items and progression

**Rite level = character level** (plus any gear `rite_level_add`), capped at 20. Rites do not gain XP.
*Why:* the slice is 15 levels and 60–90 minutes long. Per-Rite XP needs per-item save data, an XP bar in tooltips, a level-up interaction and a reason to keep an old Rite socketed — all cost with no payoff at this length. Tying the level to the character means every Rite you find works at full strength the moment you can socket it, which makes a Rite drop exciting rather than homework. The data still holds 20 levels so a later XP system (or level-past-cap gear) slots in without re-tuning. Logged for `swarm/DECISIONS.md`.

- **Unlock:** a Rite can be socketed when character level ≥ `unlock_level` and the Rite's class matches.
- **Class-locked Rites, shared Glyphs.** Each Rite is an awakened gift of one discipline (lore: every power is a symptom of contact, and contact came to each class differently — text, intent, the sea). Glyphs are generic sigils any class can inscribe.
- **Rite panel:** 6 slots bound by default to **LMB, RMB, Q, E, R, F** (see Objections — W is movement). Each Rite has **3 Glyph sockets, all open from level 1** (Glyph supply is the real limiter; no socket-unlock UI needed).
- **Default keys:** the first six Rites a class unlocks auto-fill LMB → F in unlock order; Rites unlocked at 9/11/13 go to the first empty slot, or into the Rite inventory if the panel is full. Players re-bind freely.
- **Swapping:** free and instant out of combat (no enemy within 15 m) and always in safe havens.
- **Glyphs** have no level and no attribute requirement. One Glyph item fills one socket. The same Glyph id cannot be socketed twice in one Rite. A Glyph only fits a Rite that has at least one of its allowed tags and none of its excluded tags.

### 2.1 Where Rites and Glyphs come from

| Source | Rites | Glyphs |
|---|---|---|
| Character creation | level-1 Rite, socketed in LMB | — |
| `z01_rail_cut` | **guaranteed** level-2 Rite (first elite kill or tutorial quest reward; Level/Lore pick the beat) | **guaranteed** `glyph_of_quick_hands` in the end chest (fits every primary) |
| `z02_saltworks` first quest | choice of the level-4 or level-5 Rite | — |
| Hub vendor (Marrow Harbor) | sells **every** class Rite with unlock ≤ character level (nothing is luck-gated) | 2 random Glyphs, restocked on each zone entry |
| Mini-boss (z03) / elite (z04) | — | 1 guaranteed random Glyph each |
| Act boss (Tide-Bishop) | 1 guaranteed Rite | 1 guaranteed Glyph |
| Random drops (chance per kill) | normal 0.4%, magic 1.5%, rare 6%, unique monster 25%, chest 2% | normal 0.3%, magic 1%, rare 4%, unique monster 20%, chest 3% |
| **Unseen** enemies (below sanity thresholds) | ×2 drop chance | ×2 drop chance |

- **Smart loot:** Rite drops always come from the current class's pool, restricted to `unlock_level ≤ area_level + 2`, with ×4 weight on Rites the player does not own yet. Glyph drops are uniform among Glyphs with `min_drop_level ≤ area_level`.
- Rite and Glyph items are **1×1** in the 12×5 grid. Duplicates can be sold. Prices and drop-table integration are owned by Items & Loot; these numbers are the Skills proposal.

---

## 3. Sanity and Insight

Every Rite has an **Insight** block with one or two tiers:

- Mechanics defines `insight_level` per threshold (lucid 0, unsettled 1, fractured 2, mad 3, breakdown 0; also 0 while Shattered). Each tier stores `insight_level_min`.
- **Fractured tier** (`insight_level_min` 2) — active when sanity is `fractured` (49–25) or lower.
- **Mad tier** (`insight_level_min` 3) — active when sanity is `mad` (24–1). Tiers stack: at Mad, both apply.
- At `breakdown` the player has lost control (Mechanics) so no Rite is cast; on recovery sanity resets low and Insight applies per the new value.
- Insight is evaluated **at cast time**; channels, ground effects, minions and totems re-check every tick, so the effects flip visibly as sanity moves.
- `glyph_of_the_unquiet_mind` gives that Rite +1 `insight_level` (Fractured bonus at Unsettled, Mad bonus at Fractured) for 1 sanity per use. It does nothing at `insight_level` 0.
- These Insight bonuses are **in addition to** the global per-threshold damage/crit bonuses that Mechanics defines.

**Sanity-costing Rites** (`insight` tag): Open the Eye (12), The Wrong-Coloured Round (10), Call the Undertow (8). They cost no Will, have 8–10 s cooldowns and are the biggest bursts in each kit. A sanity-costing Rite **cannot be used if current sanity ≤ its cost** — the player can push themselves to the edge but a skill never triggers Breakdown by itself (fairness; the dangerous part is that Mad is where it's strongest).

Player eldritch damage dealt never drains the player's sanity; only eldritch damage *taken* does (Mechanics). Threshold Ward and Iron Vow (Fractured tier) reduce that drain — the defensive answers to living low.

**Presentation of Insight:** when a Rite's Insight tier becomes active, its slot icon gains a thin Hue rim (fractured) or a slowly turning Hue eye (mad) — UI/UX to confirm. VFX switch to their Insight variants (described per Rite).

---

## 4. Numbers

All formulas are also in `skills.json → formulas`.

- **Spell / base damage:** `min/max(L) = round(base × 1.14^(L−1))` for almost every Rite (growth 14%/level compounding: ×2.2 at L7, ×3.7 at L11, ×6.3 at L15, ×12 at L20). Threshold Ward grows 10%. Mechanics' reference player DPS is `14 × 1.17^(L−1)`; the missing ~3%/level is meant to come from gear, passives and sanity bonuses. Buffs/curses without damage don't scale except where stated.
- **Attack damage (Gunfighter firearms, Zealot melee):** `weapon roll × weapon_damage_pct(L)/100 + added damage(L)`, where `weapon_damage_pct(L) = base + per_level × (L−1)` and added damage grows 14%/level. Weapon damage is from the `main_hand` item (Items). Zealot unarmed counts as a 3–7 physical weapon.
- **"Base" payloads** (thrown bottle, relic, dynamite, totem, Insight hit): fixed damage by level like spells but tagged `attack`/`trap`/`totem` for global scaling; they ignore the weapon. This keeps throwables usable with any loadout.
- **Will cost:** `round(base × 1.05^(L−1)) × Π(glyph cost_mult_pct/100)`. Channels cost per second, drained per tick.
- **Sanity cost:** flat, never scaled by level or Glyph cost multipliers.
- **Area:** `radius × sqrt(1 + area_pct/100)` (Glyph of the Wide Circle +30% area ≈ +14% radius).
- **Use time:** `base_use_time / ((1 + increased speed) × Π(more speed))`; anim clips are time-scaled and their events with them.
- **Stagger:** `stagger_pct` is the payload's poise damage relative to its hit damage (100 = normal). Poise rules belong to Mechanics.

**Primary-skill check (single target, level 1, no gear; assumed starter weapons: revolver 5–9 physical, Zealot unarmed 3–7):**

| Rite | Calculation | DPS |
|---|---|---|
| Torn Page | avg 10.5 / 0.85 s | 12.4 |
| Snap Shot | (7 × 76% + 2) / 0.42 s, before reloads | 17.4 |
| Knuckle Sermon | (5×1.0+4) + (5×1.1+4) + (5×2.1+4) = 33 per 2.15 s chain | 15.3 |

Torn Page (2 Will per cast, about sustainable against base 4%/s Will regen for ~40 s of spam at L1) reaches ~21 dps at L5 and ~77 dps at L15 (50–81 per page) before gear; Mechanics' reference is 14 at L1, 26 at L5, 126 at L15 for a geared player. Primaries Snap Shot and Knuckle Sermon cost no Will (Snap Shot is limited by revolver chambers/reload from the Gunfighter class mechanic). Intent: Gunfighter primary slightly higher sustained single-target, Scholar the most range and the best AoE kit, Zealot the most stagger and burst on the 3rd hit. **Balance Analyst** should keep the three primaries within ±25% of each other at equal level with level-appropriate weapons; the starter weapon numbers above are assumptions until Items publishes bases.

---

## 5. Generic skill framework (for the Skills Programmer)

A Rite is **data + composable behaviours**. No Rite gets bespoke C# unless it is a new behaviour type. Full parameter lists: `skills.json → framework`.

### 5.1 Runtime pieces
- **RiteDefinition** (ScriptableObject from JSON) — ids, tags, `use`, `targeting`, `behaviours[]`, `payloads{}`, `insight[]`, `presentation`, `level_table`.
- **RiteInstance** — owner, level, socketed Glyphs, cooldown, live instances (traps, totems, minions, ground effects), cached **SkillStats**.
- **SkillStats** — a flat dictionary of skill-local stats rebuilt when level, Glyphs or sanity threshold change. Behaviours only read from it.
- **Targeting** — `direction`, `ground` (cursor point clamped to range and NavMesh), `self`, `target_enemy`.
- **CostAndCooldown** — Will, sanity, channel drain per tick, cooldown, refunds and resets.
- **UseTiming** — plays the anim clip time-scaled to the final use time and fires the behaviour on the clip's `release`/`hit` event; falls back to `hit_at_s`/`fire_at_s` timers (needed for the grey-box milestone where there are no clips).
- **HitPayload** — damage components or weapon-based damage, ailments `{id, chance_pct}`, stagger, knockback, statuses, on-hit/on-kill triggers. It is handed to the Gameplay damage pipeline (`IDamageable`). Skills never compute mitigation, crits or ailment magnitude.
- **StatusEffect** (`status_*`) — timed modifier bundle with VFX hook; used for curses, buffs, marks, roots.
- **Triggers** — `on_cast`, `on_hit`, `on_kill`, `on_end`, `on_land`, `on_trigger`, `on_buff_broken`, `on_minion_death`, `every_nth`. A trigger spawns a child behaviour or a payload by id. This is how Insight tiers add things (e.g. Brine Sigil's pool is `on_end_spawn: pool`).
- **PresentationHooks** — VFX/SFX/decal cue ids `<rite_id>.<phase>` for `cast`, `travel`, `impact`, `loop`, `end`, plus `.insight` variants.

### 5.2 Behaviours
| Behaviour | Used by | Key params |
|---|---|---|
| `projectile` | Torn Page, guns, Relic Hurl, Firebomb (lobbed), Wrong-Coloured Round (line) | count, speed, spread, pierce (−1 all), chain, subtype straight/lobbed/returning/line, multi-hit for pellets. Bullets ≥ 40 m/s use swept sphere casts, not physics bodies. Pooled. |
| `area` | Brine Sigil, slams, landings, Open the Eye (barrage) | shape circle/cone/line, anchor, offset, delay, hit time; barrage subtype with strikes & warnings |
| `ground_effect` | Colour Blight, Firebomb fire, Undertow hold | radius, duration, tick, max instances, `highest_only` stacking, seek speed |
| `melee_arc` | Knuckle Sermon, Anchor Sweep | range, arc, max targets, hit time, combo steps; hit-stop 60 ms (heavy 100 ms) |
| `channel` | Threnody, Typewriter Burst | tick, wind-up, child behaviour per tick, move-speed while channelling; dodge cancels instantly |
| `dash` | Impossible Angle (blink), Vault (leap_back), Leap of Faith (leap) | distance, air time, NavMesh sampling, phasing, untargetable, on_land |
| `summon` | Inkborn Servitors | minion id, count by level, follow/aggro/leash |
| `trap` | Tripwire Charge | arm time, trigger radius, blast radius, duration, max instances |
| `totem` | Driftwood Saint | duration, life % of owner, pulse, taunt |
| `buff` | Threshold Ward, Hip Flask, Iron Vow | status, duration (recast refreshes) |
| `curse` | Unwritten Name, Tolling Bell (Dead Man's Mark is a projectile applying a curse-class status) | area + hostile status. One player curse per enemy; newest replaces. Bosses take curse effects at 50% potency. |
| `aura` | none in slice | supported for future Rites (Will reservation) |

### 5.3 How Glyphs modify Rites
Glyphs never touch behaviour code. Each Glyph adds **mods** (skill-local stats) to SkillStats; behaviours read the resulting keys.
Build order: **(1)** base definition → **(2)** `level_table` row → **(3)** Glyph mods → **(4)** active Insight mods → **(5)** character/gear stats applied at hit time by the damage pipeline.
- `more_*` from Glyphs are separate multipliers; `increased` from gear/passives sum (Mechanics).
- Glyph conversion runs after the Rite's own conversions; total conversion capped at 100%.
- Glyph mods also apply to everything the Rite spawns (child behaviours, minions, traps, totems, ground effects).
- Invalid Glyphs (tag mismatch) are blocked in the UI and ignored by code if loaded from an old save.
- Skill-local stat keys (proposal for `DATA_SCHEMA.md`): `projectile_count_add, projectile_speed_pct, pierce_add, chain_add, spread_deg_set, area_pct, radius_add_m, range_add_m, more_damage_pct, more_area_damage_pct, more_melee_damage_pct, more_dot_damage_pct, more_summoned_damage_pct, use_speed_more_pct, duration_pct, duration_add_s, cooldown_add_s, cooldown_more_pct, cost_mult_pct, sanity_cost_add, convert_to_eldritch_pct, convert, gain_as_extra, ailment_chance_add, stagger_more_pct, max_instances_add, summoned_life_pct, insight_threshold_shift, strikes_add`.

### 5.4 Enemy reuse and the QA bot
- Enemies can own RiteInstances: no Glyphs, no Insight, cost ignored, level = monster level, plus an enemy **telegraph** block (decal shape, wind-up, colour per ART_DIRECTION §1.3: orange `#FF5A1F` standard, Hue + hatching for eldritch, white/red for unavoidable). Rites with a sanity cost are player-only. Each Rite's `ai.enemy_notes` says which enemy could reuse it — the Enemies agent decides.
- Each Rite's `ai.bot_hint` is a one-line usage rule for the QA playthrough bot (role 23), so the bot can play every class with its whole kit.

### 5.5 Quick-draw props (Gunfighter) and held props
Gunfighter damage always comes from the equipped `main_hand` firearm and every shot consumes rounds from that weapon's chambers (`rounds_per_use`/`rounds_per_tick`; the Classes "Chambers & Inscribed Rounds" mechanic applies to all gun Rites), but each gun Rite names a `weapon_prop` (`revolver`, `shotgun`, `tommy_gun`). If it differs from the equipped weapon mesh, the prop is drawn from the coat for that Rite (`prop_draw` / `prop_holster` anim events) and put away after. This gives the period arsenal on screen without a weapon-swap system. Items agent: all Gunfighter main-hand bases should count as `firearm`. Other props: `bottle`, `dynamite`, `flask`, `reliquary`, `handbell`, `spectral_anchor` — Props Artist list.

---

## 6. Animation, VFX and SFX requirements

### 6.1 Clips (humanoid, shared rig)
| Set | Clips |
|---|---|
| Shared (all classes) | `cast_forward`, `cast_ground`, `cast_point`, `cast_self`, `cast_channel` (enter/loop/exit), `throw_overhand`, `throw_underhand` |
| Occult Scholar | `blink`, `cast_summon`, `cast_skyward` |
| Gunfighter | `shoot_pistol`, `shoot_pistol_aimed`, `shoot_shotgun`, `shoot_smg_loop` (enter/loop/exit), `dash_back_shoot`, `drink_flask` |
| Zealot | `melee_jab_1`, `melee_jab_2`, `melee_hook`, `melee_slam`, `leap_slam`, `melee_swing_heavy`, `melee_swing_heavy_return`, `cast_self_fist`, `cast_ground_punch`, `ring_bell`, `plant_object`, `catch_relic` |

- Every clip needs a `release` (or `hit`) event; loops need `loop_start`; prop swaps need `prop_draw`/`prop_holster`.
- **Upper-body-only** (play over locomotion): `cast_self`, `cast_self_fist`, `drink_flask`, `catch_relic`, `cast_channel`, `shoot_smg_loop`. All others root the player for their use time and become **dodge-cancellable after the hit event** (responsiveness pillar, §12).
- Scholar clips assume a grimoire in the off-hand (Classes: off-hand `grimoire`/`lantern`; with a lantern, the page is torn from a pocket notebook — same clip).

### 6.2 VFX conventions
- Human magic (fire, salt, bells, gunpowder) is warm, physical and fog-affected. Anything eldritch uses `SG_Hue` (ignores fog, local chromatic aberration). Keep Hue pixels rare: a Rite's Hue is a core or an edge, never the whole effect.
- Player AoE indicators are thin bone-white rings (`#E8D8A8`); enemy versions use the ART_DIRECTION telegraph colours.
- All strobing effects (Open the Eye pillars, Typewriter muzzle flicker, Wrong-Coloured Round lance) have a **flash-reduction variant** driven by the accessibility setting.
- Impact feedback on every damaging hit: hit-stop (60/100 ms), small camera shake on heavy hits only (slam, sweep, Wrong-Coloured Round, Coach Gun at point blank), enemy flash.

### 6.3 SFX conventions
- Every Rite has at least: cast/fire, travel or loop (if any), impact (3+ variants, pitch-randomised ±5%), end. Insight variants add a layer (Hymn/Choir undertones, water) rather than replacing the base sound.
- No voice. Breath sounds (Hip Flask) are tagged `PLACEHOLDER_VO` for the later VO session.
- Audio Direction should pull per-Rite cue lists from `presentation.sfx`.

---

## 7. Design notes per class

- **Occult Scholar** — ranged caster that sets up (curse, sigils, blight) and pays out at low sanity. Strongest Insight tiers (Torn Page triples, Eye gets 9 pillars). Minions give it a body-blocker; Impossible Angle is the get-out.
- **Gunfighter** — mobile, precise, fast single-target; the arsenal escalates through the act (revolver → shotgun → firebomb → tommy gun → dynamite). Marks and traps reward planning. Insight changes are practical (ricochets, piercing, white-hot pellets) — intent made real.
- **Zealot** — melee bruiser with crowd control (taunt, root, pull, knockback, stagger) and the most defensive tools. Two halves in every effect: warm church light and dark sea water. Cheapest Insight Rite and Iron Vow's sanity shield fit "the most sanity-resistant".

---

## 8. Rite catalogue
Values below are generated from the data; growth columns show L1 → L10 → L15 → L20. `skills.json` has every level.

### 8.1 Occult Scholar

| Lvl | Id | Name | Key | Role | Tags |
|---|---|---|---|---|---|
| 1 | `rite_torn_page` | Torn Page | LMB | projectile | spell, projectile, eldritch |
| 2 | `rite_brine_sigil` | Brine Sigil | RMB | area | spell, area, cold |
| 4 | `rite_unwritten_name` | The Unwritten Name | Q | curse | spell, curse, area, duration, eldritch |
| 5 | `rite_impossible_angle` | Impossible Angle | E | dash | spell, movement, area, eldritch |
| 6 | `rite_inkborn_servitors` | Inkborn Servitors | R | summon | spell, minion, physical, eldritch |
| 7 | `rite_open_the_eye` | Open the Eye | F | area | spell, area, duration, eldritch, insight |
| 9 | `rite_threshold_ward` | Threshold Ward | — | buff | spell, buff, duration, cold, defensive |
| 11 | `rite_unheard_threnody` | The Unheard Threnody | — | channel | spell, channel, area, lightning, eldritch |
| 13 | `rite_colour_blight` | Colour Blight | — | ground_effect | spell, area, duration, eldritch |

#### `rite_torn_page` — Torn Page

*Tear a page from the grimoire. It folds itself into a dart edged with the Hue and flies true.*

- **Class / unlock / key:** Occult Scholar · level 1 · default LMB
- **Tags:** spell, projectile, eldritch · **Damage types:** eldritch
- **Use:** spell, 0.85 s · cooldown none · cost 2 Will (Will ×1.05/level)
- **Targeting:** direction, range 22 m
- **Behaviours:** `projectile`(count=1, speed_mps=16, spread_deg=0, pierce=0, chain=0, hit_radius_m=0.35, max_range_m=22)
- **Payload `main`:** 8–13 eldritch at L1 → 26–42 eldritch at L10 → 50–81 eldritch at L15 → 96–157 eldritch at L20 (+14%/level compounding); ailments dread 10%; stagger 60%
- **Insight (fractured or lower, insight_level ≥ 2):** Fires 2 extra pages in a 15 degree fan.
- **Insight (mad or lower, insight_level ≥ 3):** Pages pierce 1 additional enemy.
- **Animation:** `cast_forward` — Off-hand holds the open grimoire; main hand flicks a torn page forward. The page leaves at 60 % of the use time.
- **VFX:** A yellowed page rips free, folds mid-air into a dart edged in Hue light (SG_Hue). Trail of drifting ash-letters. Impact: page bursts into black letters that crawl outward 0.5 m and fade.
- **SFX:** Sharp paper tear; dry whoosh; impact is a soft wet thump with one whispered syllable (random from 6 variants).
- **Telegraph:** Player: none (aim line on hover optional). Enemy variant: caster raises a book, hand glows Hue for 0.5 s.
- **AI:** enemy-reusable: yes — Congregation Hearer/Deacon caster variant: use_time 0.9 s, no Insight, damage per enemy table. **Bot:** Default attack. Use at 4-20 m. Kite backwards when an enemy is within 3 m.

#### `rite_brine_sigil` — Brine Sigil

*Draw a salt circle on the ground. The sea answers from beneath it.*

- **Class / unlock / key:** Occult Scholar · level 2 · default RMB
- **Tags:** spell, area, cold · **Damage types:** cold
- **Use:** spell, 0.8 s · cooldown none · cost 8 Will (Will ×1.05/level)
- **Targeting:** ground, range 18 m
- **Behaviours:** `area`(shape=circle, radius_m=2.5, delay_s=0.7, anchor=cursor)
- **Payload `main`:** 11–17 cold at L1 → 36–55 cold at L10 → 69–106 cold at L15 → 133–205 cold at L20 (+14%/level compounding); ailments chill 40%, freeze 10%; stagger 100%; knockup: true
- **Payload `pool`:** ailments chill 100%; ground_effect: {"duration_s": 3, "radius_m": 2.5, "applies_status": "chill"}
- **Payload `echo`:** scale_of: "main"; damage_more_pct: -40
- **Insight (fractured or lower, insight_level ≥ 2):** The eruption leaves a brine pool for 3 s that chills everything standing in it.
- **Insight (mad or lower, insight_level ≥ 3):** A second eruption follows 0.6 s later at 60% damage.
- **Animation:** `cast_ground` — Palm sweeps down toward the target point; release at 0.45 s.
- **VFX:** Bone-white salt circle with tide glyphs draws itself on the ground (this is the telegraph). It fills with black water, then a 3 m geyser of green-grey seawater erupts; frost rime ring left on the ground for 1 s.
- **SFX:** Chalk-on-stone scrape while drawing; rising gurgle; crash of a breaking wave; brittle ice crackle tail.
- **Telegraph:** The salt circle is visible for the full 0.7 s delay (player colour #E8D8A8; enemy colour #FF5A1F fill).
- **AI:** enemy-reusable: yes — Tide-Bishop phase 1 and Deacons of the Tide: delay 1.2 s, cast 3 in a line toward the player. **Bot:** Cast on the densest enemy cluster within 18 m; lead moving targets by 0.7 s.

#### `rite_unwritten_name` — The Unwritten Name

*Write a name that was never meant for a mouth above the heads of your enemies. The world forgets to protect them.*

- **Class / unlock / key:** Occult Scholar · level 4 · default Q
- **Tags:** spell, curse, area, duration, eldritch · **Damage types:** none
- **Use:** spell, 0.5 s · cooldown none · cost 12 Will (Will ×1.05/level)
- **Targeting:** ground, range 20 m
- **Behaviours:** `curse`(shape=circle, radius_m=3.5, anchor=cursor, status=status_unwritten_name, duration_s=6, duration_per_level_s=0.2)
- **Payload `main`:** ailments dread 30%; status_stats: {"damage_taken_pct": 20, "damage_taken_pct_per_level": 1, "eldritch_resist_add": -15}
- **Insight (fractured or lower, insight_level ≥ 2):** A cursed enemy that dies speaks the Name: the curse spreads to enemies within 4 m (fresh duration).
- **Insight (mad or lower, insight_level ≥ 3):** Cursed enemies also deal 15% less damage.
- **Animation:** `cast_point` — Index finger writes a short stroke in the air toward the target; release at 0.25 s.
- **VFX:** Lines of Hue script coil above each cursed enemy's head, constantly rewriting themselves and never legible. Cursed enemies' outlines smudge like wet ink (bruise #4C3557 base).
- **SFX:** Scratch of a quill on parchment; while any enemy is cursed, a very quiet low choral murmur loop (ducked under combat).
- **Telegraph:** Player: bone-white ring at cursor. Enemy variant: ring of letters on the ground, 0.6 s.
- **AI:** enemy-reusable: yes — Tide-Bishop curse variant on the player: 6 s, -15% eldritch resist; cleansed by standing in a lamp's light. **Bot:** Cast first on any pack of 3+ or on rare/unique enemies; recast when status expires.

#### `rite_impossible_angle` — Impossible Angle

*Step through a corner of the room that is not there. The space you left behind folds shut, hard.*

- **Class / unlock / key:** Occult Scholar · level 5 · default E
- **Tags:** spell, movement, area, eldritch · **Damage types:** eldritch
- **Use:** spell, 0.25 s · cooldown 3.0 · cost 10 Will (Will ×1.05/level)
- **Targeting:** ground, range 9 m
- **Behaviours:** `dash`(mode=blink, max_distance_m=9, requires_navmesh=True, phases_through_enemies=True); `area`(shape=circle, radius_m=2.0, delay_s=0.4, anchor=origin)
- **Payload `main`:** 8–12 eldritch at L1 → 26–39 eldritch at L10 → 50–75 eldritch at L15 → 96–145 eldritch at L20 (+14%/level compounding); ailments dread 20%; stagger 80%
- **Insight (fractured or lower, insight_level ≥ 2):** Cooldown reduced by 1 s; arrive with 30% increased movement speed for 1.5 s.
- **Insight (mad or lower, insight_level ≥ 3):** The arrival point also folds shut (second detonation at destination).
- **Animation:** `blink` — 0.1 s twist-out, 0.15 s twist-in. Character mesh hidden between (VFX carries the motion).
- **VFX:** The body folds along a wrong angle into flat planar shards that slide into a seam in the air; reassembles at the destination leaving a 0.3 s afterimage. Origin seam snaps shut in a Hue flash with chromatic aberration.
- **SFX:** Glass-crack; a reversed inhale; detonation is a deep 'thoomp' with pressure-drop low end.
- **Telegraph:** Player: destination ghost marker while aiming. Enemy variant: 0.4 s seam visible at origin before detonation.
- **AI:** enemy-reusable: yes — Usable by Unseen enemies (blink-in ambush). Never used by bosses. **Bot:** Use to escape when life < 50% and an enemy is within 3 m, or to cross gaps on the bot's path.

#### `rite_inkborn_servitors` — Inkborn Servitors

*Ink pours from the open grimoire and stands up. It has too many joints and it is glad to see you.*

- **Class / unlock / key:** Occult Scholar · level 6 · default R
- **Tags:** spell, minion, physical, eldritch · **Damage types:** physical, eldritch
- **Use:** spell, 1.0 s · cooldown none · cost 20 Will (Will ×1.05/level)
- **Targeting:** self
- **Behaviours:** `summon`(minion=minion_inkborn, count=2, count_add_at_level={'10': 1, '16': 1}, spawn_radius_m=1.5, duration_s=0, resummon_rule=replace_oldest)
- **Payload `minion_hit`:** 3–6 physical, 1–2 eldritch at L1 → 10–20 physical, 3–7 eldritch at L10 → 19–38 physical, 6–13 eldritch at L15 → 36–72 physical, 12–24 eldritch at L20 (+14%/level compounding); stagger 30%
- **Minion `minion_inkborn`:** life 30 (+12%/level), attack every 1.0 s at 1.6 m, speed 6.0 m/s, follow 6 m / aggro 10 m / leash 15 m (teleport_to_owner).
- **Insight (fractured or lower, insight_level ≥ 2):** Servitors deal 30% more damage and their hits have 15% chance to inflict Dread.
- **Insight (mad or lower, insight_level ≥ 3):** A servitor that dies bursts for eldritch damage in 2 m (150% of its hit damage).
- **Animation:** `cast_summon` — Grimoire held open flat, tipped forward; ink pours for 0.6 s. Spawn event at 0.7 s.
- **VFX:** Ink spills from the grimoire into a pool, then rises into spindly hunched figures with Hue pinprick eyes. They drip constantly and leave ink footprints that fade in 2 s.
- **SFX:** Liquid glug; wet knuckle cracks as they stand; low chittering idle loop per minion (2 variants).
- **Telegraph:** None (non-damaging cast).
- **AI:** enemy-reusable: yes — Congregation 'Inkbinder' style caster may summon 1 at 1.5 s cast. Minion AI: follow owner within 6 m, attack nearest enemy within 10 m, teleport back if over 15 m. **Bot:** Keep servitors alive; recast when count < max and no enemy within 6 m.

#### `rite_open_the_eye` — Open the Eye

*Read the line you swore you would never read aloud. Something above the clouds opens an eye, and looks where you point.*

- **Class / unlock / key:** Occult Scholar · level 7 · default F
- **Tags:** spell, area, duration, eldritch, insight · **Damage types:** eldritch
- **Use:** spell, 0.9 s · cooldown 10 · cost **12 Sanity**
- **Targeting:** ground, range 20 m
- **Behaviours:** `area`(subtype=barrage, shape=circle, radius_m=5, anchor=cursor, duration_s=3, strikes=6, strike_radius_m=1.5, strike_warning_s=0.5, strike_targeting=random_weighted_to_enemies)
- **Payload `pillar`:** 18–26 eldritch at L1 → 59–85 eldritch at L10 → 113–163 eldritch at L15 → 217–313 eldritch at L20 (+14%/level compounding); ailments dread 35%; stagger 120%
- **Insight (fractured or lower, insight_level ≥ 2):** 9 pillars instead of 6.
- **Insight (mad or lower, insight_level ≥ 3):** The Eye follows the nearest rare or unique enemy inside the area, and pillars have 50% chance to target it directly.
- **Animation:** `cast_skyward` — Both arms raised, grimoire lifted overhead; 0.9 s with release at 0.6 s; loop 'cast_skyward_hold' not needed (barrage runs on its own).
- **VFX:** Clouds part in a ring above the area; an enormous lidded eye of the Hue opens and the iris contracts. Pillars of Hue light strike down (0.15 s each) leaving a 0.5 s after-image burn decal. Respect flashing-reduction setting: pillars become a fade-in column without strobe.
- **SFX:** Deep sub drone under the whole 3 s; one wet, enormous blink; each pillar is a high crystalline shriek (6 variants, pitch-randomised).
- **Telegraph:** Each strike point shows a 0.5 s Hue glint on the ground before impact (applies to the player and the enemy-boss version).
- **AI:** enemy-reusable: no — Player-only (sanity cost). Suggest Tide-Bishop phase 3 boss version 'The Star Looks Down' with identical presentation and eldritch hatched telegraph. **Bot:** Use on rare/unique or packs of 4+ when sanity > 30 (bot should not drive itself into Breakdown).

#### `rite_threshold_ward` — Threshold Ward

*A line of salt across a doorway has kept worse things out than this. Draw the doorway around yourself.*

- **Class / unlock / key:** Occult Scholar · level 9 · default none (player assigns)
- **Tags:** spell, buff, duration, cold, defensive · **Damage types:** cold
- **Use:** spell, 0.4 s · cooldown 8 · cost 18 Will (Will ×1.05/level)
- **Targeting:** self
- **Behaviours:** `buff`(status=status_threshold_ward, duration_s=6, target=self); `area`(shape=circle, radius_m=3, anchor=self, trigger=on_buff_broken)
- **Payload `ward`:** ward_flat: 30; ward_pct_of_max_will: 15; status_stats: {"sanity_loss_from_eldritch_reduced_pct": 30}
- **Payload `nova`:** 10–15 cold at L1 → 24–35 cold at L10 → 38–57 cold at L15 → 61–92 cold at L20 (+10%/level compounding); ailments chill 100%; stagger 60%
- **Insight (fractured or lower, insight_level ≥ 2):** Ward is 50% larger.
- **Insight (mad or lower, insight_level ≥ 3):** The breaking nova also inflicts Dread (50% chance).
- **Animation:** `cast_self` — Grimoire clasped to chest, head bowed; 0.4 s, effect at 0.2 s. Upper-body layer so it can play while moving.
- **VFX:** Salt lines draw a door-frame outline around the caster; a faint blue-white rune circle rotates at the feet. Hits make runes flare. Breaking: frost-glass shatter and a 3 m rime ring.
- **SFX:** Chalk on slate; low steady hum loop while active; glass-shatter crack on break.
- **Telegraph:** None.
- **AI:** enemy-reusable: yes — Deacon of the Tide elites can cast a ward on themselves or an ally (enemy barrier) - grants the elite a readable 'shielded' state. **Bot:** Cast when entering a fight with a rare/unique or when life < 70%.

#### `rite_unheard_threnody` — The Unheard Threnody

*Recite a passage that was written as music. The air plays it for you, on strings no one can see.*

- **Class / unlock / key:** Occult Scholar · level 11 · default none (player assigns)
- **Tags:** spell, channel, area, lightning, eldritch · **Damage types:** lightning, eldritch
- **Use:** spell, 0.25 s · cooldown none · cost 10 Will/s (channel) (Will ×1.05/level)
- **Targeting:** direction, range 8 m
- **Behaviours:** `channel`(tick_s=0.25, child=b_cone); `area`(shape=cone, length_m=8, angle_deg=50, anchor=self_forward)
- **Payload `tick`:** 2–3 lightning, 1–2 eldritch at L1 → 7–10 lightning, 3–7 eldritch at L10 → 13–19 lightning, 6–13 eldritch at L15 → 24–36 lightning, 12–24 eldritch at L20 (+14%/level compounding); ailments shock 15%; stagger 15%
- **Insight (fractured or lower, insight_level ≥ 2):** Cone widens to 75 degrees and ticks have 10% chance to inflict Dread.
- **Insight (mad or lower, insight_level ≥ 3):** Crescendo: each second of continuous channelling grants 10% more damage, up to 5 stacks.
- **Animation:** `cast_channel` — Enter 0.25 s / loop / exit 0.2 s. Free arm held out, fingers moving as if on a fingerboard. Lower body uses locomotion at 40% speed (upper/lower body split).
- **VFX:** Visible sound: concentric ripples bending the air, five staff-lines of Hue light warping through the cone, small blue lightning arcs jumping between the lines and enemies. Enemies in the cone vibrate (2 mm vertex jitter).
- **SFX:** An impossibly high, dissonant bowed-string drone, loopable, with layers fading in over 3 s (matches Crescendo). Electric crackle on hits. Must obey the 'reduce harsh audio' accessibility option (low-pass at 6 kHz).
- **Telegraph:** Player: cone outline while channelling. Enemy variant: 0.8 s cone decal, eldritch hatching.
- **AI:** enemy-reusable: yes — A choir-type enemy (Congregation singer) can use a 2 s version with the hatched cone telegraph; sanity drain comes from the eldritch damage as normal. **Bot:** Channel while 3+ enemies are within the cone; stop if life < 40%.

#### `rite_colour_blight` — Colour Blight

*Let a little of the Colour into the world. The grass goes grey first. Then everything else does.*

- **Class / unlock / key:** Occult Scholar · level 13 · default none (player assigns)
- **Tags:** spell, area, duration, eldritch · **Damage types:** eldritch
- **Use:** spell, 0.7 s · cooldown none · cost 16 Will (Will ×1.05/level)
- **Targeting:** ground, range 18 m
- **Behaviours:** `ground_effect`(shape=circle, radius_m=3, duration_s=5, tick_s=0.5, anchor=cursor, max_instances=3, stacking=highest_only)
- **Payload `dot`:** 14 eldritch/s at L1 → 46 eldritch/s at L10 → 88 eldritch/s at L15 → 169 eldritch/s at L20 (+14%/level compounding); status_stats: {"withered_eldritch_taken_pct_per_s": 4, "withered_max_stacks": 10}
- **Insight (fractured or lower, insight_level ≥ 2):** Blight patches creep toward the nearest enemy at 0.8 m/s.
- **Insight (mad or lower, insight_level ≥ 3):** Enemies that die inside spread a new 1.5 m patch lasting 3 s (does not count toward the limit).
- **Animation:** `cast_ground` — Shared with Brine Sigil; slower variant playback 0.7 s.
- **VFX:** Ground desaturates to grey in 0.3 s, then an oily, iridescent Hue seeps up through the cracks; plant meshes in the radius get a 'crumble to grey dust' dissolve; wrong-coloured heat haze shimmer.
- **SFX:** Crumbling ash; a faint high whine; ambient insect/bird layer locally ducks to silence inside the radius (nice horror cue).
- **Telegraph:** Desaturation spreads 0.3 s before damage starts (enemy version: 0.8 s).
- **AI:** enemy-reusable: yes — Colour-touched Hollow Fields enemies leave short blight patches with 0.8 s desaturation telegraph. **Bot:** Place under stationary or melee-locked enemies; place on boss feet.

### 8.2 Gunfighter

| Lvl | Id | Name | Key | Role | Tags |
|---|---|---|---|---|---|
| 1 | `rite_snap_shot` | Snap Shot | LMB | projectile | attack, projectile, physical |
| 2 | `rite_coach_gun_blast` | Coach Gun Blast | RMB | projectile | attack, projectile, area, physical |
| 4 | `rite_back_alley_vault` | Back-Alley Vault | E | dash | attack, movement, projectile, physical |
| 5 | `rite_bathtub_firebomb` | Bathtub Firebomb | Q | projectile | attack, projectile, area, duration, fire |
| 6 | `rite_typewriter_burst` | Typewriter Burst | R | channel | attack, projectile, channel, physical |
| 7 | `rite_wrong_coloured_round` | The Wrong-Coloured Round | F | projectile | attack, projectile, eldritch, insight |
| 9 | `rite_tripwire_charge` | Tripwire Charge | — | trap | trap, area, physical, fire, duration |
| 11 | `rite_dead_mans_mark` | Dead Man's Mark | — | projectile | attack, projectile, curse, duration, physical |
| 13 | `rite_hip_flask` | Hip Flask | — | buff | buff, duration, defensive |

#### `rite_snap_shot` — Snap Shot

*The cartridges come out of the box already marked. You stopped asking why.*

- **Class / unlock / key:** Gunfighter · level 1 · default LMB
- **Tags:** attack, projectile, physical · **Damage types:** physical, eldritch (insight)
- **Use:** attack, 0.42 s · cooldown none · cost free · requires firearm · prop `revolver` · uses 1 chamber round per shot
- **Targeting:** direction, range 24 m
- **Behaviours:** `projectile`(count=1, speed_mps=90, spread_deg=0, pierce=0, chain=0, hit_radius_m=0.25, max_range_m=24)
- **Payload `main`:** 76% weapon damage (+1.8%/level); added 2–2 physical at L1 → 5–8 physical at L10 → 10–15 physical at L15 → 19–29 physical at L20 (+14%/level compounding); ailments bleed 10%; stagger 60%
- **Insight (fractured or lower, insight_level ≥ 2):** Rounds ricochet to 1 more enemy within 6 m.
- **Insight (mad or lower, insight_level ≥ 3):** Ricochet twice, and gain 20% of physical damage as extra eldritch damage.
- **Animation:** `shoot_pistol` — One-handed revolver shot; recoil on wrist. The shot falls at 20 % of the use time; the last 65 % leaves the feet free.
- **VFX:** Warm sepia muzzle flash, thin smoke line; the bullet carries tiny etched glyphs that leave a faint script trail for 0.2 s. Impact: spark plus dark blood or ichor puff by enemy material.
- **SFX:** Sharp .38 crack (4 variants); brass tink; a faint glassy chime on hit (the ward in the round).
- **Telegraph:** Player: none. Enemy gunman variant: gun raise and a 0.4 s muzzle glint.
- **AI:** enemy-reusable: yes — Night-Tide Company gunmen use a variant with 0.8 s aim and glint telegraph. **Bot:** Default attack at 3-22 m; keep 6+ m from melee enemies.

#### `rite_coach_gun_blast` — Coach Gun Blast

*Pull the short double-barrel from inside the coat. At this range there is no such thing as aiming.*

- **Class / unlock / key:** Gunfighter · level 2 · default RMB
- **Tags:** attack, projectile, area, physical · **Damage types:** physical, fire (insight)
- **Use:** attack, 0.9 s · cooldown none · cost 6 Will (Will ×1.05/level) · requires firearm · prop `shotgun` · uses 1 chamber round per shot
- **Targeting:** direction, range 9 m
- **Behaviours:** `projectile`(count=7, speed_mps=40, spread_deg=40, pierce=0, chain=0, hit_radius_m=0.2, max_range_m=9, same_target_multi_hit=True, knockback={'min_hits': 4, 'distance_m': 2.5})
- **Payload `pellet`:** 35% weapon damage (+0.6%/level); added 1–2 physical at L1 → 3–7 physical at L10 → 6–13 physical at L15 → 12–24 physical at L20 (+14%/level compounding); ailments bleed 8%; stagger 25%
- **Insight (fractured or lower, insight_level ≥ 2):** Fires 3 extra pellets.
- **Insight (mad or lower, insight_level ≥ 3):** Pellets are white-hot: 30% of physical converted to fire; 20% burn chance per pellet.
- **Animation:** `shoot_shotgun` — Draws the coach gun from the coat (prop swap event at 0.1 s), two-handed hip fire at 0.4 s, re-holster. Uses the 'quick-draw' prop system (see framework).
- **VFX:** Big orange-white muzzle bloom, cone of grey smoke lingering 1 s, pellet tracers, sparks off walls, wet chunks on flesh enemies.
- **SFX:** Deep double boom; barrel break and shell-eject click during recovery.
- **Telegraph:** Player: faint 40 degree cone on aim (optional setting). Enemy variant: orange cone decal 0.8 s.
- **AI:** enemy-reusable: yes — Dockside heavy/enforcer enemy with 0.8 s cone telegraph. **Bot:** Use when 1+ enemies within 5 m, or to knock back melee rushers.

#### `rite_back_alley_vault` — Back-Alley Vault

*Every alley has a way out, if you are already moving.*

- **Class / unlock / key:** Gunfighter · level 4 · default E
- **Tags:** attack, movement, projectile, physical · **Damage types:** physical
- **Use:** attack, 0.45 s · cooldown 3.5 · cost 6 Will (Will ×1.05/level) · requires firearm · prop `revolver` · uses 1 chamber round per shot
- **Targeting:** direction, range 20 m
- **Behaviours:** `dash`(mode=leap_back, max_distance_m=6, duration_s=0.4, phases_through_enemies=True, invulnerable=False); `projectile`(count=1, speed_mps=45, spread_deg=20, pierce=0, hit_radius_m=0.25, max_range_m=20, fire_at_s=0.15)
- **Payload `main`:** 80% weapon damage (+1%/level); added 2–3 physical at L1 → 7–10 physical at L10 → 13–19 physical at L15 → 24–36 physical at L20 (+14%/level compounding); stagger 40%
- **Insight (fractured or lower, insight_level ≥ 2):** Fires 3 shots in a 20 degree fan.
- **Insight (mad or lower, insight_level ≥ 3):** Cooldown resets if a shot kills an enemy.
- **Animation:** `dash_back_shoot` — Back-leap away from the cursor with the gun arm aimed at it (aim IK). Root motion 6 m. Fire event at 0.15 s.
- **VFX:** Dust kick-up at take-off, coat flare, muzzle flash mid-air, brief 0.2 s afterimage at origin.
- **SFX:** Boot scuff, cloth whoosh, revolver crack, landing scrape.
- **Telegraph:** None.
- **AI:** enemy-reusable: yes — Elite gunmen may back-vault when the player closes to melee (cooldown 6 s). **Bot:** Use when a melee enemy is within 3 m and dodge is on cooldown.

#### `rite_bathtub_firebomb` — Bathtub Firebomb

*Bathtub gin is mostly good for two things. This is the other one.*

- **Class / unlock / key:** Gunfighter · level 5 · default Q
- **Tags:** attack, projectile, area, duration, fire · **Damage types:** fire, eldritch (insight)
- **Use:** attack, 0.7 s · cooldown none · cost 10 Will (Will ×1.05/level) · prop `bottle`
- **Targeting:** ground, range 14 m
- **Behaviours:** `projectile`(subtype=lobbed, count=1, flight_time_s=0.6, arc_height_m=3, max_range_m=14, on_land=['b_burst', 'b_fire']); `area`(shape=circle, radius_m=2.5, anchor=impact); `ground_effect`(shape=circle, radius_m=2.5, duration_s=3, tick_s=0.5, anchor=impact, stacking=highest_only)
- **Payload `burst`:** 10–15 fire at L1 → 33–49 fire at L10 → 63–94 fire at L15 → 121–181 fire at L20 (+14%/level compounding); ailments burn 50%; stagger 60%
- **Payload `burning`:** 6 fire/s at L1 → 20 fire/s at L10 → 38 fire/s at L15 → 72 fire/s at L20 (+14%/level compounding)
- **Insight (fractured or lower, insight_level ≥ 2):** The gin was cut with wharf water: 50% of fire converted to eldritch (Hue-green flames) and the fire lasts 2 s longer.
- **Insight (mad or lower, insight_level ≥ 3):** Throws a second bottle at a point 2.5 m beside the first.
- **Animation:** `throw_overhand` — Off-hand overhand lob; gun stays in main hand. Release at 0.35 s. Bottle prop spawned in off-hand at 0.05 s.
- **VFX:** Brown glass bottle with a burning rag wick, spinning in flight; shatter, fireball with blue alcohol flame at the base, a pooled flame decal that burns out. Insight: flames shift to Hue-green.
- **SFX:** Glass shatter, ignition 'whump', crackle loop for the pool duration.
- **Telegraph:** Landing circle shown during the 0.6 s flight (player bone-white; enemy orange).
- **AI:** enemy-reusable: yes — Night-Tide bootleggers throw the same bottle with an orange landing circle (1.0 s flight). **Bot:** Lob on packs of 3+ or on chokepoints the bot is retreating through.

#### `rite_typewriter_burst` — Typewriter Burst

*The drum holds fifty. The Thompson does not care what it is pointed at, and lately neither do you.*

- **Class / unlock / key:** Gunfighter · level 6 · default R
- **Tags:** attack, projectile, channel, physical · **Damage types:** physical, eldritch
- **Use:** attack, 0.25 s · cooldown none · cost 12 Will/s (channel) (Will ×1.05/level) · requires firearm · prop `tommy_gun` · uses 1 chamber round per tick
- **Targeting:** direction, range 20 m
- **Behaviours:** `channel`(tick_s=0.1, windup_s=0.25, child=b_round); `projectile`(count=1, speed_mps=50, spread_deg=12, spread_ramp_to_deg=20, spread_ramp_s=1.0, pierce=0, hit_radius_m=0.2, max_range_m=20)
- **Payload `round`:** 22% weapon damage (+0.4%/level); added 1 physical at L1 → 3 physical at L10 → 6 physical at L15 → 12 physical at L20 (+14%/level compounding); ailments bleed 3%; stagger 8%
- **Payload `tracer`:** 60% weapon damage (+0%/level); added 3–5 eldritch at L1 → 10–16 eldritch at L10 → 19–31 eldritch at L15 → 36–60 eldritch at L20 (+14%/level compounding); ailments dread 20%; area_radius_m: 1.5
- **Insight (fractured or lower, insight_level ≥ 2):** Rounds pierce 1 enemy.
- **Insight (mad or lower, insight_level ≥ 3):** Every 10th round is a star-tracer that explodes for eldritch damage in 1.5 m.
- **Animation:** `shoot_smg_loop` — Enter (draw tommy gun from coat, 0.25 s) / loop / exit. Upper-body aim with Animation Rigging aim constraint; lower body walks at 50% speed.
- **VFX:** Rapid muzzle flicker (obey flash-reduction setting: steady glow instead), pooled shell-casing particles spraying right, drum magazine prop, a tracer streak every 4th round.
- **SFX:** Rattling chatter loop built from randomised single shots, casing tinkle bed, empty click on release.
- **Telegraph:** Player: none. Enemy variant: 1.0 s sweeping orange cone decal before a 1.5 s burst.
- **AI:** enemy-reusable: yes — Night-Tide enforcer elite: 1.5 s bursts with a sweeping cone telegraph; must stop firing for 2 s between bursts. **Bot:** Channel at rare/unique targets or packs in a line; release when Will < 20%.

#### `rite_wrong_coloured_round` — The Wrong-Coloured Round

*On the train, the round left the barrel the wrong colour. You can make it happen again, if you are willing to see what you saw again.*

- **Class / unlock / key:** Gunfighter · level 7 · default F
- **Tags:** attack, projectile, eldritch, insight · **Damage types:** eldritch
- **Use:** attack, 1.0 s · cooldown 8 · cost **10 Sanity** · requires firearm · prop `revolver` · uses 1 chamber round per shot
- **Targeting:** direction, range 30 m
- **Behaviours:** `projectile`(subtype=line, count=1, speed_mps=120, pierce=-1, hit_radius_m=0.5, max_range_m=30)
- **Payload `main`:** 250% weapon damage (+5%/level); added 10–14 eldritch at L1 → 33–46 eldritch at L10 → 63–88 eldritch at L15 → 121–169 eldritch at L20 (+14%/level compounding); ailments dread 50%; stagger 250%; weapon_damage_convert: {"to": "eldritch", "pct": 100}
- **Insight (fractured or lower, insight_level ≥ 2):** The lance is wider (hit radius 1.2 m) and always staggers non-boss enemies.
- **Insight (mad or lower, insight_level ≥ 3):** Cooldown halved.
- **Animation:** `shoot_pistol_aimed` — Two-handed aimed stance; cocks hammer at 0.3 s (chime), fires at 0.7 s. Not cancellable after 0.5 s (commitment).
- **VFX:** The cylinder bleeds Hue light through its gaps during the cock; the shot is a 30 m lance of the Hue with heavy local chromatic aberration; leaves a seared line on the ground fading over 1 s.
- **SFX:** Hammer cock with an echoing glass chime; gunshot with a reversed reverb tail; a distant choir swell under the impact (ties to the Choir/Hymn motif).
- **Telegraph:** Player: 30 m aim line while cocking.
- **AI:** enemy-reusable: no — Player-only (sanity cost). **Bot:** Fire through lines of enemies or at rare/unique; only when sanity > 25.

#### `rite_tripwire_charge` — Tripwire Charge

*Three sticks of quarry dynamite and a length of brass wire. Old trench habits.*

- **Class / unlock / key:** Gunfighter · level 9 · default none (player assigns)
- **Tags:** trap, area, physical, fire, duration · **Damage types:** physical, fire
- **Use:** attack, 0.5 s · cooldown none · cost 10 Will (Will ×1.05/level) · prop `dynamite`
- **Targeting:** ground, range 10 m
- **Behaviours:** `trap`(arm_time_s=0.5, trigger_radius_m=1.5, blast_radius_m=3, duration_s=12, max_instances=3, throw_flight_s=0.35)
- **Payload `blast`:** 14–21 physical, 6–9 fire at L1 → 46–68 physical, 20–29 fire at L10 → 88–131 physical, 38–56 fire at L15 → 169–253 physical, 72–109 fire at L20 (+14%/level compounding); ailments burn 30%, bleed 20%; stagger 200%; knockback 1.5 m
- **Payload `shrapnel`:** scale_of: "blast"; damage_more_pct: -60; projectiles: 6; speed_mps: 30; max_range_m: 8
- **Insight (fractured or lower, insight_level ≥ 2):** Blasts also fling 6 shrapnel projectiles outward at 40% damage.
- **Insight (mad or lower, insight_level ≥ 3):** Traps within 5 m of a blast detonate in a chain, each 25% more damage than the last.
- **Animation:** `throw_underhand` — Underhand toss; release at 0.25 s; can be used while moving at 70% speed.
- **VFX:** Bundle of red dynamite tied with brass wire; on arming the wire glints and strings itself between two spikes. Blast: dirt, splinters, smoke column, scorch decal.
- **SFX:** Wire twang and arm click; short fuse hiss on trigger (0.1 s); concussive boom with debris patter.
- **Telegraph:** Armed traps show a small red glint visible to the player. Enemy-placed traps use an orange ring.
- **AI:** enemy-reusable: yes — Bootlegger trapper enemy may place 1 trap on its retreat path; orange trigger ring always visible. **Bot:** Drop traps in front of the bot when retreating from melee packs; keep 3 placed at boss arena chokepoints.

#### `rite_dead_mans_mark` — Dead Man's Mark

*A chalk round, a circled X. Whatever it hits is already a closed case.*

- **Class / unlock / key:** Gunfighter · level 11 · default none (player assigns)
- **Tags:** attack, projectile, curse, duration, physical · **Damage types:** none
- **Use:** attack, 0.5 s · cooldown none · cost 8 Will (Will ×1.05/level) · requires firearm · prop `revolver` · uses 1 chamber round per shot
- **Targeting:** direction, range 24 m
- **Behaviours:** `projectile`(count=1, speed_mps=45, pierce=0, hit_radius_m=0.3, max_range_m=24, on_hit_apply=status_dead_mans_mark)
- **Payload `main`:** 50% weapon damage (+1%/level); stagger 30%; status: {"id": "status_dead_mans_mark", "duration_s": 8, "max_marked": 1, "stats": {"damage_taken_from_owner_attacks_pct": 30}, "on_death": {"refund_will_pct_of_cost": 50, "restore_sanity": 3}}
- **Insight (fractured or lower, insight_level ≥ 2):** When the marked enemy dies, the Mark jumps to the nearest enemy within 10 m with full duration.
- **Insight (mad or lower, insight_level ≥ 3):** The marked enemy is continuously afflicted with Dread.
- **Animation:** `shoot_pistol` — Shared clip with Snap Shot.
- **VFX:** A circled X of chalk-white light hangs above the target, slowly turning; a faint chalk outline traces the target's silhouette as if on a pavement.
- **SFX:** A single loud pocket-watch tick on hit; quiet heartbeat loop while the mark lives; a flat 'case closed' thud (stamp) on the kill.
- **Telegraph:** None (player). Enemy sniper variant marks the player with a visible thin line for 1.2 s before firing.
- **AI:** enemy-reusable: yes — Enemy sharpshooter variant: marks the player (line telegraph 1.2 s), its next shot deals 30% more. **Bot:** Mark the highest-life enemy in view; always mark rare/unique/boss.

#### `rite_hip_flask` — Hip Flask

*It's against the law. So is most of what you'll do tonight.*

- **Class / unlock / key:** Gunfighter · level 13 · default none (player assigns)
- **Tags:** buff, duration, defensive · **Damage types:** none
- **Use:** self, 0.6 s · cooldown 16 · cost 15 Will (Will ×1.05/level) · prop `flask`
- **Targeting:** self
- **Behaviours:** `buff`(status=status_hip_flask, duration_s=8, target=self)
- **Payload `buff`:** status_stats: {"attack_speed_pct": 20, "damage_taken_less_pct": 15, "stagger_immune": true}; on_use: {"restore_sanity": 5}
- **Insight (fractured or lower, insight_level ≥ 2):** Also grants 20% increased movement speed.
- **Insight (mad or lower, insight_level ≥ 3):** Lasts 4 s longer.
- **Animation:** `drink_flask` — Off-hand takes a pull from a silver flask (prop), 0.6 s, upper-body layer: can move at 60% speed.
- **VFX:** Silver flask glint; warm amber (#E8A14A) aura flicker at the hands and a visible steam breath for the duration.
- **SFX:** Cap unscrew, a swallow, an exhale (non-verbal breath; tag PLACEHOLDER for later VO session), metallic cap click.
- **Telegraph:** None.
- **AI:** enemy-reusable: yes — Night-Tide elite 'drinks to enrage': same buff, flask raise is the readable tell (0.6 s). **Bot:** Use at the start of every rare/unique/boss fight.

### 8.3 Zealot

| Lvl | Id | Name | Key | Role | Tags |
|---|---|---|---|---|---|
| 1 | `rite_knuckle_sermon` | Knuckle Sermon | LMB | melee_arc | attack, melee, physical |
| 2 | `rite_relic_hurl` | Relic Hurl | RMB | projectile | attack, projectile, physical, fire |
| 4 | `rite_breakwater_slam` | Breakwater Slam | Q | area | attack, melee, area, physical |
| 5 | `rite_leap_of_faith` | Leap of Faith | E | dash | attack, movement, melee, area, physical |
| 6 | `rite_iron_vow` | Iron Vow | R | buff | buff, duration, defensive |
| 7 | `rite_call_the_undertow` | Call the Undertow | F | area | spell, area, duration, eldritch, insight |
| 9 | `rite_tolling_bell` | Tolling Bell | — | curse | curse, area, duration |
| 11 | `rite_driftwood_saint` | Driftwood Saint | — | totem | totem, area, fire, duration |
| 13 | `rite_anchor_sweep` | Anchor Sweep | — | melee_arc | attack, melee, area, physical |

#### `rite_knuckle_sermon` — Knuckle Sermon

*Three points, like any good sermon. The last one lands hardest.*

- **Class / unlock / key:** Zealot · level 1 · default LMB
- **Tags:** attack, melee, physical · **Damage types:** physical, eldritch (insight)
- **Use:** attack, combo 0.55 / 0.60 / 1.00 s (weapon damage × 1.0 / 1.1 / 2.1) · cooldown none · cost free · requires melee_or_unarmed
- **Targeting:** direction, range 2.2 m
- **Behaviours:** `melee_arc`(range_m=2.2, arc_deg=70, max_targets=3)
- **Payload `main`:** 100% weapon damage (+2%/level); added 3–5 physical at L1 → 8–16 physical at L10 → 16–31 physical at L15 → 30–59 physical at L20 (+14%/level compounding); ailments bleed 5%; stagger 70%
- **Payload `shockwave`:** scale_of: "main"; damage_more_pct: -40; shape: "cone"; length_m: 2.5; angle_deg: 60
- **Insight (fractured or lower, insight_level ≥ 2):** Abyssal fists: 30% of physical converted to eldritch, and the third hit sends a 2.5 m shockwave of dark water forward.
- **Insight (mad or lower, insight_level ≥ 3):** Third-hit hits inflict Dread and heal 2% of maximum life each.
- **Animation:** `melee_jab_1, melee_jab_2, melee_hook` — Three clips chained; each hit falls at half its step. The body lunges 0.35 / 0.35 / 0.6 m; the third punch knocks back 1 m. Holding LMB repeats the chain.
- **VFX:** Short impact flashes, cloth wraps snapping; blood spray by enemy material. Insight: dark seawater bursts from each impact and the Hue glows under the knuckle skin.
- **SFX:** Meaty thuds (6 variants), cloth snap, bone crack on the hook; Insight adds a wet undertow swell.
- **Telegraph:** Player: none. Enemy brawler variant: 0.5 s shoulder wind-up on the hook.
- **AI:** enemy-reusable: yes — Dockworker/brawler enemy variant with only steps 1 and 3; the hook has a 0.5 s readable wind-up. **Bot:** Default attack when an enemy is within 2.2 m; otherwise close distance (Leap of Faith or walk).

#### `rite_relic_hurl` — Relic Hurl

*A brass reliquary, packed with candle-ends and something older. Throw it hard; it always comes home.*

- **Class / unlock / key:** Zealot · level 2 · default RMB
- **Tags:** attack, projectile, physical, fire · **Damage types:** physical, fire
- **Use:** attack, 0.7 s · cooldown none · cost 6 Will (Will ×1.05/level) · prop `reliquary`
- **Targeting:** direction, range 14 m
- **Behaviours:** `projectile`(subtype=returning, count=1, speed_mps=18, pierce=-1, hit_radius_m=0.6, max_range_m=14, hits_on_return=True)
- **Payload `main`:** 8–12 physical, 4–6 fire at L1 → 26–39 physical, 13–20 fire at L10 → 50–75 physical, 25–38 fire at L15 → 96–145 physical, 48–72 fire at L20 (+14%/level compounding); ailments burn 25%; stagger 60%
- **Insight (fractured or lower, insight_level ≥ 2):** Abyssal tendrils trail the relic: enemies hit on the way back are pulled 1.5 m toward you.
- **Insight (mad or lower, insight_level ≥ 3):** Throws two relics in a 20 degree fan.
- **Animation:** `throw_overhand` — Shared with Bathtub Firebomb (mirror to main hand). Catch clip 'catch_relic' plays on upper body when the relic returns (non-blocking).
- **VFX:** A brass reliquary spinning end over end, trailing incense smoke and embers; ember ring on each hit; Insight: black tendrils whipping behind it.
- **SFX:** Spinning whirr (Doppler), a small bell-ding on each hit, sizzle of embers, solid catch thunk.
- **Telegraph:** Player: none. Enemy variant: 0.6 s raised-arm wind-up.
- **AI:** enemy-reusable: yes — Congregation Deacons may throw a returning lantern with the same behaviour. **Bot:** Use at 4-14 m targets, or when the path to melee is blocked.

#### `rite_breakwater_slam` — Breakwater Slam

*Bring both fists down like a sea wall. The cobbles remember the tide under them.*

- **Class / unlock / key:** Zealot · level 4 · default Q
- **Tags:** attack, melee, area, physical · **Damage types:** physical
- **Use:** attack, 1.1 s · cooldown none · cost 10 Will (Will ×1.05/level) · requires melee_or_unarmed
- **Targeting:** direction, range 1.5 m
- **Behaviours:** `area`(shape=circle, radius_m=3.2, anchor=self_forward, offset_m=1.5, hit_at_s=0.6)
- **Payload `main`:** 180% weapon damage (+3%/level); added 5–8 physical at L1 → 16–26 physical at L10 → 31–50 physical at L15 → 60–96 physical at L20 (+14%/level compounding); stagger 200%; knockback 1.0 m
- **Payload `aftershock`:** scale_of: "main"; damage_more_pct: -40; shape: "line"; length_m: 6; width_m: 1.5; delay_s: 0.25
- **Payload `puddle`:** ground_effect: {"radius_m": 3.2, "duration_s": 3, "applies_status": "chill"}
- **Insight (fractured or lower, insight_level ≥ 2):** An aftershock wave rolls 6 m forward in a line at 60% damage.
- **Insight (mad or lower, insight_level ≥ 3):** The slam leaves cold seawater for 3 s that chills enemies inside.
- **Animation:** `melee_slam` — Two-handed overhead slam; hit event at 0.6 s; 0.5 s recovery cancellable by dodge after 0.8 s.
- **VFX:** Ground cracks radiate, seawater spurts from the cracks, cobbles lift and drop, dust ring. Camera shake medium.
- **SFX:** Thunderous impact, stone crack, splash; low sub hit.
- **Telegraph:** Player: none. Enemy brute variant: 1.0 s orange circle decal filling edge-to-centre.
- **AI:** enemy-reusable: yes — Heavy brute enemy and the Tide-Bishop phase 2 use a version with a 1.0 s fill telegraph. **Bot:** Use when 3+ enemies within 3 m or to stagger an elite.

#### `rite_leap_of_faith` — Leap of Faith

*Jump. Something below will catch you. It always has.*

- **Class / unlock / key:** Zealot · level 5 · default E
- **Tags:** attack, movement, melee, area, physical · **Damage types:** physical
- **Use:** attack, 0.8 s · cooldown 4 · cost 10 Will (Will ×1.05/level) · requires melee_or_unarmed
- **Targeting:** ground, range 10 m
- **Behaviours:** `dash`(mode=leap, max_distance_m=10, min_distance_m=2, air_time_s=0.5, requires_navmesh=True, untargetable_by=melee, on_land=b_land); `area`(shape=circle, radius_m=2.5, anchor=self)
- **Payload `main`:** 120% weapon damage (+2%/level); added 3–5 physical at L1 → 10–16 physical at L10 → 19–31 physical at L15 → 36–60 physical at L20 (+14%/level compounding); stagger 120%; knockback 1.0 m
- **Payload `whirlpool`:** pull: {"radius_m": 4, "distance_m": 2.5}
- **Insight (fractured or lower, insight_level ≥ 2):** Landing opens a whirlpool that pulls enemies within 4 m toward the centre.
- **Insight (mad or lower, insight_level ≥ 3):** Cooldown reduced by 2 s and the landing inflicts Dread (40% chance).
- **Animation:** `leap_slam` — Take-off 0.15 s, arc driven by code (parabola, max height 2.5 m), land 0.15 s + 0.2 s recovery.
- **VFX:** Pale gold motes trail the arc; landing: a ring of warm light that is immediately swallowed by a ring of dark water (the Zealot's two halves). Insight: spiralling whirlpool decal.
- **SFX:** Cloth whoosh, heavy landing thud, a single church-bell overtone on impact.
- **Telegraph:** Player: landing ring while aiming. Enemy leaper variant: 0.6 s landing circle.
- **AI:** enemy-reusable: yes — Leaping enemy types (and Tide-Bishop 'Deep-Leap') reuse the behaviour with a landing-circle telegraph. **Bot:** Use to engage ranged enemies 6-10 m away, or to escape over a pack.

#### `rite_iron_vow` — Iron Vow

*You broke the first vow. Make this one count.*

- **Class / unlock / key:** Zealot · level 6 · default R
- **Tags:** buff, duration, defensive · **Damage types:** none
- **Use:** self, 0.5 s · cooldown 12 · cost 12 Will (Will ×1.05/level)
- **Targeting:** self
- **Behaviours:** `buff`(status=status_iron_vow, duration_s=8, target=self); `area`(shape=circle, radius_m=6, anchor=self)
- **Payload `vow`:** status_stats: {"armour_pct": 40, "poise_pct": 50, "damage_taken_recouped_as_life_pct": 20, "recoup_duration_s": 3}
- **Payload `taunt`:** taunt_s: 3; affects: "normal_magic"
- **Insight (fractured or lower, insight_level ≥ 2):** While vowed, eldritch damage taken does not reduce sanity.
- **Insight (mad or lower, insight_level ≥ 3):** Lasts 4 s longer.
- **Animation:** `cast_self_fist` — Fist to chest, head bowed, 0.5 s; effect at 0.25 s; upper-body layer.
- **VFX:** Iron-grey sheen across skin; rosary-like chain links materialise around both forearms; a faint sigil on the chest (verdigris #5C8A7A).
- **SFX:** Anvil clang; slow heavy heartbeat bed for the duration.
- **Telegraph:** None.
- **AI:** enemy-reusable: yes — Congregation elites can use a version (armour up, readable grey sheen). **Bot:** Use when 3+ enemies within 6 m or a rare/unique is in melee.

#### `rite_call_the_undertow` — Call the Undertow

*Strike the ground and call on what sleeps below the harbour. It is patient. It will let go when it is ready.*

- **Class / unlock / key:** Zealot · level 7 · default F
- **Tags:** spell, area, duration, eldritch, insight · **Damage types:** eldritch
- **Use:** spell, 0.7 s · cooldown 10 · cost **8 Sanity**
- **Targeting:** ground, range 12 m
- **Behaviours:** `area`(shape=circle, radius_m=4, anchor=cursor, delay_s=0.3); `ground_effect`(shape=circle, radius_m=4, duration_s=3, tick_s=0.5, anchor=cursor)
- **Payload `grasp`:** 12–18 eldritch at L1 → 39–59 eldritch at L10 → 75–113 eldritch at L15 → 145–217 eldritch at L20 (+14%/level compounding); ailments dread 40%; stagger 100%; status: {"id": "status_undertow_root", "duration_s": 2, "stats": {"rooted": true}, "boss_and_unique_substitute": {"movement_speed_less_pct": 50}}
- **Payload `hold`:** 6 eldritch/s at L1 → 20 eldritch/s at L10 → 38 eldritch/s at L15 → 72 eldritch/s at L20 (+14%/level compounding)
- **Insight (fractured or lower, insight_level ≥ 2):** Radius +1.5 m, and rooted enemies take 20% increased physical damage.
- **Insight (mad or lower, insight_level ≥ 3):** The tentacles drag held enemies 2 m toward the centre.
- **Animation:** `cast_ground_punch` — Kneel and punch the ground; impact at 0.35 s.
- **VFX:** The ground turns to dark water in the radius; barnacled black tentacles shot with Hue veins erupt and coil around enemies; constant drip and ripple decals.
- **SFX:** Deep bubbling rumble, wet slaps as tentacles grab, a ship-hull creak.
- **Telegraph:** Player: bone-white ring at cursor. Ground ripples for 0.3 s before the grasp (eldritch hatched in enemy version).
- **AI:** enemy-reusable: no — Player-only (sanity cost). Tide-Bishop has its own 'Tendril Grasp' using the same behaviour with a 1.0 s hatched ripple telegraph. **Bot:** Use on packs of 3+ or to root a fleeing/ranged rare; only when sanity > 20.

#### `rite_tolling_bell` — Tolling Bell

*The altar-boy's handbell. Everything that hears it remembers it owes a confession, and to whom.*

- **Class / unlock / key:** Zealot · level 9 · default none (player assigns)
- **Tags:** curse, area, duration · **Damage types:** eldritch
- **Use:** self, 0.6 s · cooldown 2 · cost 14 Will (Will ×1.05/level) · prop `handbell`
- **Targeting:** self
- **Behaviours:** `curse`(shape=circle, radius_m=6, anchor=self, status=status_tolled, duration_s=6)
- **Payload `toll`:** status_stats: {"taunted_to_owner": true, "taunt_affects": "normal_magic", "movement_speed_less_pct": 20, "physical_damage_taken_pct": 20}
- **Payload `insight_hit`:** 10–14 eldritch at L1 → 33–46 eldritch at L10 → 63–88 eldritch at L15 → 121–169 eldritch at L20 (+14%/level compounding); ailments dread 30%
- **Insight (fractured or lower, insight_level ≥ 2):** The toll also deals eldritch damage (Dread 30%).
- **Insight (mad or lower, insight_level ≥ 3):** Radius +3 m and the toll stuns for 0.5 s.
- **Animation:** `ring_bell` — Off-hand raises and swings a handbell twice; effect on the first swing at 0.3 s.
- **VFX:** Bronze handbell; visible sound rings expanding (warm gold; Hue at Insight); a small bell glyph over each tolled enemy.
- **SFX:** A deep church-bell toll with a long tail (signature sound); at Insight a muffled underwater echo follows.
- **Telegraph:** Player: ring at radius. Enemy priest variant: 0.6 s bell raise.
- **AI:** enemy-reusable: yes — Congregation priests ring a bell that buffs allies instead (separate enemy skill sharing presentation). **Bot:** Use to pull ranged enemies onto the bot; recast when 3+ untolled enemies within 6 m.

#### `rite_driftwood_saint` — Driftwood Saint

*Carved from a wreck's keel by a man who would not say which saint it was. The candles at its feet never go out.*

- **Class / unlock / key:** Zealot · level 11 · default none (player assigns)
- **Tags:** totem, area, fire, duration · **Damage types:** fire, eldritch (insight)
- **Use:** spell, 0.8 s · cooldown 6 · cost 18 Will (Will ×1.05/level)
- **Targeting:** ground, range 6 m
- **Behaviours:** `totem`(duration_s=10, max_instances=1, life_pct_of_owner_max=40, pulse_s=1.0, pulse_radius_m=4, taunt_radius_m=8, taunt_every_s=2)
- **Payload `pulse`:** 8–12 fire at L1 → 26–39 fire at L10 → 50–75 fire at L15 → 96–145 fire at L20 (+14%/level compounding); ailments burn 20%; stagger 30%
- **Insight (fractured or lower, insight_level ≥ 2):** The saint's face splits open: pulses deal 50% extra damage as eldritch and slow by 20% for 1 s.
- **Insight (mad or lower, insight_level ≥ 3):** Up to 2 saints at once.
- **Animation:** `plant_object` — Raise the effigy and drive it into the ground; plant event at 0.5 s.
- **VFX:** A crude timber saint with barnacles and kelp, 1.8 m tall, candles flickering at its feet; each pulse is a ring of warm fire light. Insight: the carved face splits and the Hue shows inside.
- **SFX:** Heavy wooden thunk on plant; per pulse, a candle-flare roar; creaking wood when hit.
- **Telegraph:** Player: placement ghost. Pulse radius ring always visible (bone-white).
- **AI:** enemy-reusable: no — Player-only. Enemies treat the totem as a valid target and prioritise it when taunted. **Bot:** Plant in front of the bot at the start of any rare/unique/boss fight.

#### `rite_anchor_sweep` — Anchor Sweep

*Reach down into the dark water and pull up the anchor of a ship that sank a century ago. Swing it.*

- **Class / unlock / key:** Zealot · level 13 · default none (player assigns)
- **Tags:** attack, melee, area, physical · **Damage types:** physical, eldritch (insight)
- **Use:** attack, 1.2 s · cooldown none · cost 16 Will (Will ×1.05/level) · requires melee_or_unarmed · prop `spectral_anchor`
- **Targeting:** direction, range 4.5 m
- **Behaviours:** `melee_arc`(range_m=4.5, arc_deg=240, max_targets=-1, hit_at_s=0.65)
- **Payload `main`:** 220% weapon damage (+3%/level); added 6–10 physical at L1 → 20–33 physical at L10 → 38–63 physical at L15 → 72–121 physical at L20 (+14%/level compounding); ailments bleed 30%; stagger 250%; knockback 3 m
- **Payload `backswing`:** scale_of: "main"; damage_more_pct: -40; arc_deg: 240; range_m: 4.5; delay_s: 0.35
- **Insight (fractured or lower, insight_level ≥ 2):** Range +1 m and 30% of physical converted to eldritch.
- **Insight (mad or lower, insight_level ≥ 3):** A backswing follows 0.35 s later at 60% damage.
- **Animation:** `melee_swing_heavy` — Two-handed wide swing, hit at 0.65 s; anchor prop rises from a water decal at 0.2 s. Mad backswing uses 'melee_swing_heavy_return'.
- **VFX:** A barnacle-crusted spectral anchor materialises from dark water at the Zealot's hands; the chain trails seawater; ground scrape decal along the arc. Camera shake heavy.
- **SFX:** Chain rattle, a ship-bell clang at peak, heavy whoosh, crunchy impacts.
- **Telegraph:** Player: none. Enemy/boss variant: 1.0 s arc decal.
- **AI:** enemy-reusable: yes — Candidate for Tide-Bishop phase 2 (anchor of the drowned church bell) with a 1.0 s arc decal. **Bot:** Use when surrounded (4+ within 4.5 m).

## 9. Glyph catalogue

| Id | Name | Allowed tags (any of) | Excluded | Effect | Cost × | Min drop level |
|---|---|---|---|---|---|---|
| `glyph_of_the_many` | Glyph of the Many | projectile | — | +2 projectiles (fired in a spread); 25% less damage. | 140% | 3 |
| `glyph_of_passage` | Glyph of Passage | projectile | — | Projectiles pierce 2 additional enemies; 20% increased projectile speed. | 120% | 2 |
| `glyph_of_the_wide_circle` | Glyph of the Wide Circle | area | — | 30% increased area of effect. | 130% | 2 |
| `glyph_of_the_narrow_way` | Glyph of the Narrow Way | area | — | 25% less area of effect; 30% more area damage. | 130% | 4 |
| `glyph_of_the_heavy_hand` | Glyph of the Heavy Hand | melee | — | 30% more melee damage; 40% more stagger. | 130% | 2 |
| `glyph_of_quick_hands` | Glyph of Quick Hands | attack, spell | channel | 20% more cast/attack speed; 10% less damage. | 120% | 1 |
| `glyph_of_lingering` | Glyph of Lingering | duration | — | 40% increased skill effect duration; 15% more damage over time. | 115% | 3 |
| `glyph_of_the_hue` | Glyph of the Hue | attack, spell | — | 50% of physical, fire, cold and lightning damage converted to eldritch; +20% chance to inflict Dread on hit. | 120% | 5 |
| `glyph_of_obedience` | Glyph of Obedience | minion, totem, trap | — | 35% more damage for minions, totems and traps; +1 to their maximum number; 20% increased minion/totem life. | 140% | 6 |
| `glyph_of_the_unquiet_mind` | Glyph of the Unquiet Mind | any | — | +1 insight_level for this Rite: its Fractured bonuses activate at Unsettled and its Mad bonuses at Fractured. Each use costs 1 sanity (channels: 1 sanity per second). | 100% | 7 |

- `glyph_of_the_many`: On returning or line projectiles, extra copies fan out 15 degrees apart. Lobbed projectiles land 2.5 m apart.
- `glyph_of_passage`: No effect on already infinite pierce (The Wrong-Coloured Round, Relic Hurl) except speed.
- `glyph_of_the_wide_circle`: Radius scales by sqrt(1 + area_pct/100); cones scale length and angle by the same factor (angle capped at 180).
- `glyph_of_the_narrow_way`: 'Area damage' = damage from area, ground_effect, melee_arc and trap blasts.
- `glyph_of_quick_hands`: Guaranteed first Glyph (see acquisition).
- `glyph_of_the_hue`: Conversion happens after the Rite's own conversions (total capped at 100%). Adds the 'eldritch' tag to the Rite while socketed.
- `glyph_of_obedience`: For Inkborn Servitors, +1 maximum minion.
- `glyph_of_the_unquiet_mind`: Signature risk Glyph. No effect at insight_level 0 (Lucid, Breakdown, Shattered). Sanity cost is never multiplied by cost multipliers.

---

## 10. Dependencies and hand-offs

- **Mechanics:** owns mitigation, crit, ailment magnitudes/durations, poise/stagger, global threshold bonuses, curse potency vs bosses (proposed 50%), `rooted`/`taunted` status semantics, Breakdown. Proposed new character stats used here: `rite_level_add`, `attack_speed_pct`, `cast_speed_pct`, `movement_speed_pct`, `armour_pct`, `poise_pct`, `damage_taken_pct`, `sanity_loss_from_eldritch_reduced_pct`.
- **Classes:** starting Rite per class (`rite_torn_page`, `rite_snap_shot`, `rite_knuckle_sermon`); `recommended_rites` in classes.json map to these ids by role (close but not exact levels: e.g. Classes asked for the Scholar minion at 5, here it is 6, and blink at 5 instead of 8 so every class has a movement Rite by level 5); Constellation nodes can reference Rite tags (e.g. "+20% increased damage with `curse` Rites") and Insight (e.g. keystone "Insight tiers count as one threshold lower").
- **Items & Loot:** Gunfighter main-hand bases (revolver, shotgun, tommy_gun) all count as `firearm` for gun Rites; Zealot weapons `melee` (brass_knuckles, cargo_hook, sledgehammer) with unarmed fallback; Relic Hurl uses the equipped off-hand `reliquary` mesh when one is equipped (damage unchanged); affix `rite_level_add` (amulet/charm); Rite and Glyph item frames; drop numbers in §2.1 are proposals.
- **Enemies:** `ai.enemy_notes` lists reusable Rites and the Tide-Bishop candidates (Brine Sigil, Unwritten Name curse, Breakwater Slam, Anchor Sweep, "The Star Looks Down" from Open the Eye, "Tendril Grasp" from Call the Undertow).
- **UI/UX:** Rite panel (6 slots × 3 Glyph sockets), Insight state on slot icons, Glyph tag-fit greying, Rite tooltips showing current-level numbers and both Insight tiers (active tier lit).
- **Audio / VFX / Animator / Props:** §6 and each Rite's `presentation`.

## 11. Objections to canon / prompt

1. **Default keys.** The prompt (§4) puts skills on Q/**W**/E/R while movement is **WASD** — W cannot be both. This doc uses **LMB, RMB, Q, E, R, F** for the 6 Rite slots, matching `design/ui/UI_SPEC.md`. **Resolved (D10):** the class signature action (Marginalia/Annotate, Chambers reload, Fervour/Testify) is on **T** (`keybinds.json class_action`); Rites keep F. Tonics stay on 1/2, dodge on Space.
2. **Name collision avoided.** Classes defines the Gunfighter mechanic "Chambers & Inscribed Rounds" and an `inscription_star_metal`. So the Gunfighter primary is **Snap Shot** (not "Inscribed Round") and the Insight Rite is **The Wrong-Coloured Round** (not "Star-Metal Round"). Inscriptions apply on top of gun Rites as Classes specifies.
3. **Glyph sockets.** CANON says "up to 3"; this doc opens all 3 on every Rite from level 1 because Glyph drops already gate power. If the Lead wants a socket-unlock curve, use 1 socket at L1, 2 at L4, 3 at L8 — no data change needed beyond `progression.rite_panel.socket_unlock`.
4. No objection to the damage/ailment/threshold ids; all are used exactly.
