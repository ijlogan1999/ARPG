# MECHANICS — Project Drowned Star (Core Mechanics design, v1)

Owner: Core Mechanics designer. Machine form of every constant and table below: `design/data_drafts/mechanics.json` (same key names). Where this doc and the JSON disagree, the JSON is wrong. Report it.

Conventions follow CANON: ids are `snake_case`. Percentages are whole numbers in `*_pct` keys. Times are in seconds and distances in metres. All math is in `float` (single precision is fine) unless marked integer. All random rolls go through one seeded `IRandom` so that tests are deterministic.

---

## 0. Decisions summary (for DECISIONS.md)

| # | Decision | Reason |
|---|---|---|
| M1 | **No player accuracy stat. Player hits always hit.** Enemy *attacks* roll against player Evasion using an **entropy counter** (not a pure random roll). | Misses on the player side feel bad in an isometric ARPG and add an extra affix to balance. Entropy removes streaks, so Evasion feels reliable. The dodge roll is the active defence, and Evasion is the passive one. |
| M2 | **Ward** is the energy layer (like Energy Shield). It absorbs all damage before Life and recharges after a delay. | INT-gear needs a defence. It also gives the Scholar a distinct defence identity. |
| M3 | Damage order: **base → conversion → added → increased → more → crit**. Converted damage scales only with modifiers for its **final** type (PoE2 rule). | Tooltips stay predictable and the implementation is a single pass. |
| M4 | **No stamina.** Dodge uses a 0.5 s cooldown that starts when the roll ends. | Less HUD clutter. The cooldown alone stops roll spam. |
| M5 | Sanity bonuses are **more** multipliers, so they stay meaningful late. Penalties are **more damage taken** plus world effects. | "Lower sanity = more power, more danger" should be felt at every level. |
| M6 | Sanity loss from Eldritch damage is a fraction of **max Life**: `20 × taken / max_life`. | It scales with level without retuning, and tankier characters lose less sanity. |
| M7 | Ailment chance (burn, shock, dread) depends on damage dealt versus the **ailment threshold** (PoE2-style). Bleed uses a flat chance only. Chill always applies on a cold hit. Freeze uses build-up. | Big hits naturally cause ailments, and the stats stay few. |
| M8 | Act I death costs **no XP**. A table per act exists (0/5/10 %). | Slice accessibility. Tension comes from the boss reset and the walk back. |
| M9 | The XP curve is tuned so that **both** main-path-only and full-clear players reach **level 15 on the Act boss kill**. | This meets the brief's level 15 at end of Act I. A simulation is in §11.4. |

---

## 1. Stat and modifier system

### 1.1 Modifier

```
Modifier { stat: StatId, kind: flat|increased|more|override, value: float,
           source_id: string, tags_required: Tag[] (optional), condition: ConditionId (optional),
           priority: int (override only, default 0) }
```

- **flat**: added to base.
- **increased**: additive percentage. All `increased` values on the same stat are summed, then applied once. Negative values mean "reduced".
- **more**: multiplicative percentage. Each one multiplies separately. Negative values mean "less".
- **override**: sets the final value, for example a keystone saying "Max Sanity is 50". If several overrides exist, the highest `priority` wins. On a priority tie, the **smaller** value wins (deterministic and conservative).
- `tags_required`: the modifier applies only when the query context has all of these tags (see §2.1). Example: `projectile_damage_pct` from a ring applies only to queries tagged `projectile`.
- `condition`: a named boolean, evaluated at query time. The minimum set: `sanity_at_or_below_<threshold>`, `target_chilled`, `target_shocked`, `target_bleeding`, `target_burning`, `target_dreaded`, `target_staggered`, `full_life`, `low_life` (≤ 35 %), `recently_dodged` (4 s), `recently_killed` (4 s), `in_safe_haven`, `in_lamplight`, `is_unseen_target`.

### 1.2 Two stat kinds

Every stat in §1.4 has a `kind`.

**`scalable`** (resources, armour, evasion, attributes, flat-added damage, poise and so on):

```
value = (base + Σflat) × (1 + Σincreased/100) × Π(1 + more_i/100)
if any override: value = winning_override.value
value = clamp(value, min, max)
if integer: value = floor(value)
```

**`additive`** (all `*_pct` stats, resistances, crit multiplier and similar):

```
value = base + Σflat            // the stat IS a percentage; "increased" is not allowed
if override: value = override
value = clamp(value, min, max)
```

Additive stats in the **damage, speed and damage-taken families** (`*_damage_pct`, `damage_pct`, `attack_speed_pct`, `cast_speed_pct`, `movement_speed_pct`, `damage_taken_pct`, `area_of_effect_pct`, `cooldown_recovery_pct`) may also carry `more` modifiers. These are **not** folded into the sum. They are collected as a list of multipliers that the consumer applies (see §2.4). Example: a Glyph "25 % more projectile damage" is `{stat: projectile_damage_pct, kind: more, value: 25, tags_required: [projectile]}`.

**Evaluation order inside a StatBlock** (and for cache invalidation):
1. Attributes (`str`, `dex`, `int`) are evaluated first.
2. Attribute-derived modifiers are injected (§1.3).
3. Shorthands are expanded: `elemental_res_pct` adds flat to fire/cold/lightning res, and `max_elemental_res_pct` does the same for the max res values. `elemental_damage_pct` is **not** expanded. It is matched by damage type at query time.
4. All other stats are evaluated.
5. Resources: when `max_life` changes, current Life keeps its **fraction** (ratio-preserving). Will and Ward do the same.

### 1.3 Attributes (per point)

| Attribute | Gives per point |
|---|---|
| `str` | +0.5 `max_life` (flat), +0.2 `melee_damage_pct`, +0.5 `poise` |
| `dex` | +2 `evasion` (flat), +0.2 `projectile_damage_pct` |
| `int` | +0.5 `max_will` (flat), +0.2 `spell_damage_pct`, +0.2 % increased `max_ward` |

Attribute requirements on items and Rites are owned by Items and Skills. The suggested default (the Classes agent owns final values) is: start at 10/10/10 with +15 in the primary attribute, then gain +2 primary and +0.5 to each other attribute per level.

### 1.4 Stat id list (complete for the slice)

The JSON gives each stat its kind, default, min, max and integer flag. **S** = scalable, **A** = additive. Defaults are 0 unless stated.

**Attributes (S, integer):** `str`, `dex`, `int`

**Resources (S):** `max_life`, `max_will`, `max_sanity` (default 100, max 100), `max_ward`

**Recovery:** `life_regen_per_sec` (S), `life_regen_pct` (A, % of max Life per s, max 20), `will_regen_pct` (A, default **4**), `will_regen_rate_pct` (A), `ward_recharge_rate_pct` (A), `ward_recharge_delay_pct` (A, min −75), `life_on_hit` (S), `life_on_kill` (S), `will_on_kill` (S), `life_leech_pct` (A), `life_recovery_pct` (A)

**Defence:** `armour` (S), `evasion` (S), `block_chance_pct` (A, max 50), `max_block_chance_pct` (A, default 50, max 75), `physical_damage_reduction_pct` (A, max 90), `fire_res_pct`, `cold_res_pct`, `lightning_res_pct`, `eldritch_res_pct` (A, min −100), `max_fire_res_pct`, `max_cold_res_pct`, `max_lightning_res_pct`, `max_eldritch_res_pct` (A, default **75**, max **90**), `elemental_res_pct`, `max_elemental_res_pct` (shorthands), `damage_taken_pct` (A, min −90), `poise` (S), `ailment_threshold_pct` (A), `self_ailment_duration_pct` (A, min −80), `light_radius_pct` (A)

**Offence (increased damage, A):** `damage_pct`, `physical_damage_pct`, `fire_damage_pct`, `cold_damage_pct`, `lightning_damage_pct`, `eldritch_damage_pct`, `elemental_damage_pct`, `attack_damage_pct`, `spell_damage_pct`, `melee_damage_pct`, `projectile_damage_pct`, `area_damage_pct`, `minion_damage_pct`, `damage_over_time_pct`

**Added damage (S):** `attack_added_<type>_min`, `attack_added_<type>_max`, `spell_added_<type>_min`, `spell_added_<type>_max` for each `<type>` in `physical|fire|cold|lightning|eldritch` (20 stats)

**Penetration (A):** `fire_pen_pct`, `cold_pen_pct`, `lightning_pen_pct`, `eldritch_pen_pct`

**Crit (A):** `crit_chance_base` (percentage points added to the skill or weapon base), `crit_chance_pct` (increased), `crit_multiplier_pct` (default **150**, min 100)

**Speed (A):** `attack_speed_pct`, `cast_speed_pct`, `movement_speed_pct` (min −70, max +100), `action_speed_pct` (min −70, max 0), `cooldown_recovery_pct`

**Skill (A):** `area_of_effect_pct`, `projectile_speed_pct`, `projectile_count` (integer), `skill_duration_pct`, `will_cost_pct`, `sanity_cost_pct`, `stagger_damage_pct`

**Minion:** `minion_life_pct` (A), `minion_count` (A, integer). `minion_damage_pct` is listed under offence.

**Ailments (A):** `bleed_chance_pct`, `burn_chance_pct`, `shock_chance_pct`, `dread_chance_pct`, `ailment_chance_pct`, `freeze_buildup_pct`, `chill_effect_pct`, `shock_effect_pct`, `dread_effect_pct`, `ailment_duration_pct`, `bleed_duration_pct`, `burn_duration_pct`, `chill_duration_pct`, `freeze_duration_pct`, `shock_duration_pct`, `dread_duration_pct`, `bleed_damage_pct`, `burn_damage_pct`, `bleed_avoid_pct`, `burn_avoid_pct`, `chill_avoid_pct`, `freeze_avoid_pct`, `shock_avoid_pct`, `dread_avoid_pct`

**Sanity:** `sanity_resistance_pct` (A, min −50, **max 75**), `sanity_regen_per_sec` (S), `sanity_on_kill` (S), `sanity_restore_pct` (A), `sanity_bonus_effect_pct` (A, max 200), `eldritch_sanity_ratio_pct` (A)

**Tonic / mobility / loot (A):** `tonic_charges_gained_pct`, `tonic_effect_pct`, `tonic_recovery_speed_pct`, `dodge_distance_pct` (±50), `dodge_cooldown_recovery_pct`, `item_rarity_pct`, `item_quantity_pct`, `xp_gain_pct`

Monsters use the same StatBlock and the same ids. Stats that have no meaning for a monster (sanity, tonics) are ignored.

**Unit-test anchors (StatBlock):**
- base 50, flat +10, +10, increased 20 %, 30 %, more 10 %, −20 % → `(70) × 1.5 × 1.1 × 0.8 = 92.4`. For integer `max_life` the result is **92**.
- Same stat plus override 40 (priority 0) and override 30 (priority 0) → **30**.
- `fire_res_pct` flat 40 + `elemental_res_pct` 20 → 60. The effective value is `min(60, max_fire_res_pct 75)` = 60.

---

## 2. Damage pipeline

### 2.1 Query context and tags

Every damage calculation carries a `DamageContext`:
- `skill_tags`, a subset of `attack, spell, melee, projectile, area, minion, dot, heavy, channel, trap, totem`
- `source` (attacker StatBlock)
- `target` (defender StatBlock)
- the target's live conditions

A stat or modifier applies only if its `tags_required ⊆ skill_tags`. Increased stats map to tags and types like this:
- `attack_damage_pct` needs `attack`.
- `spell_damage_pct` needs `spell`.
- `melee_damage_pct`, `projectile_damage_pct`, `area_damage_pct` and `minion_damage_pct` need the tag of the same name.
- `<type>_damage_pct` applies to the damage **portion** of that type.
- `elemental_damage_pct` applies to fire, cold and lightning portions.
- `damage_pct` applies to all.
- `damage_over_time_pct` applies only to DoT (§3).

### 2.2 Attacker side (per hit, per target)

For each damage type `t` in conversion order `[physical, lightning, cold, fire, eldritch]`:

1. **Base.**
   - *Attacks:* `weapon_roll[t] × skill.damage_effectiveness`. The weapon roll is a uniform float in `[min, max]` per type, rolled independently.
   - *Spells:* `skill_roll[t]`, from the Rite's base damage at its level.
   - *Minions:* use the minion's own StatBlock.
2. **Conversion.** Applies to **base** damage only. For each source type, sum the conversion % (from the skill, Glyphs and gear). If the sum is over 100, scale all of them down proportionally to 100. Conversion moves damage only **forward** in the order `physical → lightning → cold → fire → eldritch`, in a single pass in that order, so converted damage can be converted again further down the chain.
3. **Added.** Add `attack_added_t` (for attacks) or `spell_added_t` (for spells). Each is rolled uniformly between its min and max and **multiplied by `skill.damage_effectiveness`**. Added damage is **not** converted (M3).
4. **Increased.** `D_t *= 1 + (damage_pct + <t>_damage_pct + [elemental_damage_pct if t∈fire/cold/lightning] + Σ applicable tag stats) / 100`. The result is floored at 0.
5. **More.** `D_t *= Π(1 + more_i/100)` over all applicable `more` modifiers. This includes the sanity threshold bonus (§5.3), which applies to all damage the player deals.
6. **Crit.**
   - `chance = clamp((skill_base_crit + crit_chance_base) × (1 + crit_chance_pct/100), 0, 100)`.
   - Roll once per hit per target. If it crits, multiply every type by `crit_multiplier_pct/100`.
   - The default spell base crit is 5 %. Attacks use the weapon's base crit.
7. **Stagger build-up** is computed on the defender side from damage dealt (§6.4).

The output is a `Hit { D_physical, D_fire, D_cold, D_lightning, D_eldritch, is_crit, tags, source, ailment_flat_chances }`.

### 2.3 Defender side (in this order)

1. **I-frames.** If the defender is in dodge i-frames, the hit is ignored completely: no damage, no ailment, no on-hit effects.
2. **Evasion** (player defender only, hits tagged `attack`). The entropy method (M1):
   ```
   evade  = clamp(evasion / (evasion + 3 × attacker_accuracy), 0, 0.75)
   hit_pct = 100 × (1 − evade)
   entropy += hit_pct
   if entropy >= 100: entropy -= 100 → HIT  else → EVADED (show "Evaded", no damage, no ailments)
   ```
   - `entropy` is a single per-defender counter. It starts at uniform random 0–99 on spawn or load, and is saved.
   - Monster accuracy is `30 + 12 × level`.
   - Monsters **never** evade player hits (M1). Hits tagged `spell`, ground AoE and DoT can't be evaded.
3. **Block** (hits tagged `attack`, or `projectile` spells). Roll `block_chance_pct` (capped by `max_block_chance_pct`). A blocked hit deals 0 damage and applies no ailments. It still adds 25 % of its damage to the defender's stagger build-up.
4. **Armour** (physical portion only):
   ```
   dr = armour / (armour + 10 × D_physical_raw)
   dr_total = min(dr + physical_damage_reduction_pct/100, 0.90)
   P = D_physical × (1 − dr_total)
   ```
5. **Resistances** (fire, cold, lightning, eldritch):
   ```
   eff = clamp(min(res_t, max_res_t) − attacker.pen_t, −100, 90)
   E_t = D_t × (1 − eff/100)
   ```
   - The cap is 75 (`max_<t>_res_pct`) and the hard maximum is 90. **Act I has no resistance penalty**: base resistance is 0.
   - Penetration applies after the cap and can push resistance below 0.
6. **Damage-taken modifiers.**
   ```
   M = (1 + (damage_taken_pct + shock_effect)/100) × Π(more damage taken)
   ```
   The "more damage taken" multipliers include:
   - staggered target: 20 % more
   - sanity penalty (player at fractured or mad): 5 % or 12 % more
   - Dread on monsters is handled on the *attacker* side as "less damage dealt". It is not part of this step.

   Apply `M` to every type.
7. **Sanity loss** (player only): `loss = 20 × E_eldritch_after_M / max_life × (1 + eldritch_sanity_ratio_pct/100) × (1 − sanity_resistance_pct/100)`. This is computed **before Ward**, so Ward does not protect sanity.
8. **Ward.** `absorbed = min(ward, total)`, then `ward −= absorbed`, then `total −= absorbed`. Any damage at all resets the Ward recharge delay.
9. **Life.** `life −= total`. If life ≤ 0, the defender dies (player: §9). Life is a float. The UI shows `ceil(life)` while alive.
10. **Ailments** are evaluated using the post-step-5 per-type values, called **"dealt"** damage (§3). Then on-hit effects fire: life on hit, leech, and tonic charge gain on kill.

### 2.4 Worked example A — player hit (unit-test case)

**Setup.**
- Gunfighter, level 10, at **Fractured** sanity. Uses a projectile attack, tags `[attack, projectile]`, with damage effectiveness 120 % and "50 % physical converted to eldritch".
- Weapon physical roll = **12**. Ring adds fire to attacks, roll = **4**.
- Increased: `damage_pct` 10, `projectile_damage_pct` 30, `physical_damage_pct` 15, `eldritch_damage_pct` 20.
- More: Glyph "25 % more projectile damage" and the Fractured threshold (16 % more).
- Crit: base 5 (weapon) + 2 (Fractured `crit_chance_base`), `crit_chance_pct` 40. Crit multiplier is 150 + 20 (Fractured) = 170. **The roll crits.**
- Target: a **rare** level-10 monster with armour 120, fire res 20, eldritch res 0. It is **shocked** (20 %) and **staggered**.

| Step | physical | eldritch | fire |
|---|---|---|---|
| Base 12 × 1.2 | 14.4 | 0 | 0 |
| Conversion 50 % | 7.2 | 7.2 | 0 |
| Added 4 × 1.2 | 7.2 | 7.2 | 4.8 |
| Increased (1.55 / 1.60 / 1.40) | 11.16 | 11.52 | 6.72 |
| More 1.25 × 1.16 = 1.45 | 16.182 | 16.704 | 9.744 |
| Crit chance (5+2)×1.4 = **9.8 %** → crit ×1.70 | **27.509** | **28.397** | **16.565** |
| Armour: dr = 120/(120+275.09) = 0.3037 | 19.154 | — | — |
| Resistance (fire 20 %) | 19.154 | 28.397 | 13.252 |
| Sum before taken modifiers | | | **60.803** |
| × (1 + 20/100) shock × 1.20 staggered | | | **87.556** |

**Ailments from the same hit** (rare L10 threshold = 76.1 × 2.5 = **190.25**):
- Burn chance = 100 × 13.252 / 190.25 = **6.97 %**.
- Dread chance = 100 × 28.397 / 190.25 = **14.93 %**.
- If burn procs, its DoT = 20 % × 16.565 (attacker-side fire after crit) = 3.313/s. With `burn_damage_pct` 30 this becomes 4.307/s. After the target's 20 % fire res it ticks at **3.446/s** (then × the target's damage-taken modifier at tick time).

### 2.5 Worked example B — player taking damage

**Setup.**
- Player at **Mad**: 12 % more damage taken. Max Life 230, Ward 30, armour 200, eldritch res 20, `sanity_resistance_pct` 25.
- The incoming spell (not evadable) deals 40 eldritch and 15 physical.

**Steps.**
- Physical: dr = 200 / (200 + 150) = 0.5714, so 15 → 6.43, then × 1.12 = **7.20**.
- Eldritch: 40 × 0.80 = 32, then × 1.12 = **35.84**.
- Sanity loss = 20 × 35.84 / 230 × 0.75 = **2.337**.
- Total 43.04. Ward absorbs 30, so Life loses **13.04**.

### 2.6 Worked example C — evasion entropy

- Evasion 250 against an L10 attacker (accuracy 150): evade = 250 / (250 + 450) = 0.357, so hit_pct = 64.29.
- With entropy starting at 50, the sequence of 5 attacks is: 114.29→HIT (14.29), 78.57→EVADE, 142.86→HIT (42.86), 107.14→HIT (7.14), 71.43→EVADE.

### 2.7 Monster damage

```
attack_damage = monster_damage(level) × rarity.damage_mult × enemy.damage_mult × attack.damage_mult
```

`monster_damage(level)` is the table in §11.

- Each enemy attack defines a type split. Example: `{physical: 70, eldritch: 30}`.
- The ±20 % roll spread is uniform.
- The baseline cadence is one 1.0× attack per 1.4 s for a normal melee enemy.
- Monster crit is 5 % base with ×1.5. Only rare and above can crit.

---

## 3. Ailments

### 3.1 Ailment threshold

- **Monster:** `threshold = monster_life_base(level) × rarity.ailment_threshold_mult × enemy.ailment_threshold_mult`. The rarity multipliers are normal 1.0, magic 1.5, rare 2.5, unique 5.0, boss 8.0.
- **Player:** `threshold = max_life × (1 + ailment_threshold_pct/100)`.

### 3.2 Chance

| Ailment | Type | Chance model |
|---|---|---|
| `bleed` | physical | `bleed_chance_pct` only (flat roll per hit with physical damage > 0) |
| `burn` | fire | threshold chance |
| `shock` | lightning | threshold chance |
| `dread` | eldritch | threshold chance |
| `chill` | cold | always, on any hit dealing cold damage > 0 |
| `freeze` | cold | build-up |

**Threshold chance:**

```
chance_pct = clamp(flat_<ailment>_chance_pct + 1.0 × 100 × (dealt_t / threshold) × (1 + ailment_chance_pct/100), 0, 100)
```

- `dealt_t` is that type's damage after armour and resistance, before damage-taken modifiers.
- Then roll `<ailment>_avoid_pct` on the target. If the avoid roll succeeds, the ailment is not applied.

### 3.3 Effects, durations and stacking

Duration for all ailments:

```
duration = base × (1 + (ailment_duration_pct + <ailment>_duration_pct)/100) × target_rarity.ailment_duration_mult × (1 + target.self_ailment_duration_pct/100)
```

The rarity duration multipliers are normal 1.0, magic 1.0, rare 0.8, unique 0.6, boss 0.5.

| Ailment | Base duration | Magnitude | Stacking |
|---|---|---|---|
| **Bleed** | 5.0 s | DoT `= 15 % × attacker-side physical hit damage per s × (1 + (damage_over_time_pct + bleed_damage_pct)/100)` | Up to 8 stored. **Only the highest-DPS one deals damage.** All of them tick down. Mitigated **only** by `physical_damage_reduction_pct` (not armour). |
| **Burn** | 4.0 s | DoT `= 20 % × attacker-side fire hit damage per s × (1 + (damage_over_time_pct + burn_damage_pct)/100)` | Same as bleed (highest only, 8 stored). Mitigated by fire res. |
| **Chill** | 2.0 s | `slow = 0.5 × (cold_dealt / threshold)^0.4 × (1 + chill_effect_pct/100)`. Not applied if < 5 %, capped at 30 %. The slow is applied as `action_speed_pct = −slow×100`, which affects movement, attack, cast, animation and dodge duration. | Strongest only. A new chill replaces the current one if its magnitude is ≥ the current one (and refreshes duration). |
| **Freeze** | 1.0 s (player cap 0.6 s) | Build-up: `buildup += cold_dealt × (1 + freeze_buildup_pct/100)`. Freeze triggers at `buildup ≥ 0.5 × threshold`. While frozen: no actions, no dodge, and the target counts as chilled at the maximum. | Build-up decays at 20 % of the freeze threshold per s after 1.5 s without new build-up. After a freeze ends, the target is immune for **4 s** and build-up resets. **Unique and boss** targets get **+100 % freeze threshold per freeze** (cap ×4), which resets after 20 s without a freeze. |
| **Shock** | 4.0 s | +20 % increased damage taken × (1 + shock_effect_pct/100), max 50 % | Strongest only, refreshes duration. |
| **Dread** | 4.0 s per stack | Per stack: 8 % reduced movement speed. On monsters: 5 % less damage dealt. On the **player**: −1.0 sanity/s (reduced by `sanity_resistance_pct`). Every per-stack value is × (1 + dread_effect_pct/100). | Up to **3** independent stacks, each with its own timer. A 4th stack replaces the oldest. Dread does no damage. |

DoTs **ignore** evasion, block, armour and i-frames. They tick at **4 Hz** (every 0.25 s, dealing DPS × 0.25 per tick). On each tick, resistance and damage-taken modifiers are read live.

**Ailment unit-test anchors:**
- A chill from 10 cold against threshold 76.1 gives 22.2 % slow.
- A freeze on a normal L10 monster (threshold 76.1) triggers at 38.05 cumulative cold dealt.
- A burn proc from a 16.565 fire hit gives 3.313/s.

---

## 4. Ward, regeneration and recovery

| Stat | Value |
|---|---|
| Life regen in combat | 0 (only from `life_regen_per_sec` and `life_regen_pct` stats) |
| Out-of-combat regen | After **5 s** of no hit taken or dealt and no aggroed enemy within 20 m: **+2 % max Life/s** and **+4 % max Will/s** (on top of normal regen) |
| Will regen | `max_will × will_regen_pct(4)/100 × (1 + will_regen_rate_pct/100)` per s |
| Ward recharge | After **4 s** × (1 + ward_recharge_delay_pct/100) of no damage taken: `max_ward × 20 % × (1 + ward_recharge_rate_pct/100)` per s |
| Leech | `life_leech_pct` % of hit damage dealt, recovered evenly over 1 s. All leech combined is capped at **10 % max Life/s**. |
| Life on hit | At most once per skill use per target |
| Level up | Fully restores Life and Will, and gives +10 sanity |
| All Life recovery | × (1 + life_recovery_pct/100) |

**Will budget guidance for Skills:** sustainable spend = `max_will × 0.04` per s. At L1 a Scholar with 45 Will sustains 1.8 Will/s. A primary (left-click) Rite should cost ≤ 2 Will per use at L1 if it is used about once per second. Better still, Glyphs or primaries should be free or near-free.

---

## 5. Sanity

### 5.1 Basics

- Range 0–100 (`max_sanity` can be overridden). Sanity is a float.
- The HUD shows `floor`, except that any value in (0, 1) displays as 1.
- The threshold is chosen from `ceil(sanity)` using CANON ranges: Lucid 75–100, Unsettled 50–74, Fractured 25–49, Mad 1–24, Breakdown 0.
- No hysteresis. Threshold-change events fire once per crossing.

### 5.2 Sanity drains

| Source | Amount |
|---|---|
| Eldritch damage taken (hit or DoT) | `20 × eldritch_taken / max_life × (1 + eldritch_sanity_ratio_pct/100) × (1 − sanity_resistance_pct/100)` |
| **Horror sight**: an enemy first aggroes within 14 m with line of sight (once per instance) | `enemy.horror_rating (0–6; regulars 0–3, elites/bosses up to 6) + rarity bonus` (normal 0, magic 1, rare 2, unique 4, boss 10) × (1 − sanity_resistance). **Rate cap: 6 sanity per rolling 5 s** from this source. |
| Reading forbidden text (lore pickup flagged `forbidden`) | minor 5, major 10, once per pickup, × (1 − sanity_resistance) |
| Skill sanity cost | `skill.sanity_cost × (1 + sanity_cost_pct/100)`. **Not** reduced by sanity resistance. A skill is usable even if the cost ≥ current sanity: in that case sanity goes to 0 and Breakdown starts. |
| Dread | 1.0/s per stack (× dread effect, × (1 − sanity_resistance)) |
| Hallucination hit | normal 3, magic 4, rare 6 per hit (× (1 − sanity_resistance)) |
| Hue zone (Colour-touched ground volume `hue_zone`) | 1.0/s while inside |
| Deep darkness volume (`deep_darkness`, and not inside any light) | 0.5/s |
| Scripted events (boss, story) | defined by Enemies and Lore, as a flat value |

`sanity_resistance_pct` is capped at **75**. It applies to every *involuntary* loss and never to skill costs.

### 5.3 Sanity restores (all × (1 + sanity_restore_pct/100))

| Source | Amount |
|---|---|
| Safe haven (lamp-lit, radius 6 m) | +10/s up to 100. Also refills Tonics. |
| Lamplight (street gas lamps, `lamplight` volume, radius 4 m) | +1/s, **only up to 75** |
| Life Tonic | +3 instant per use |
| Sanity Tonic ("Laudanum", default base) | +20 over 3 s |
| Kill an Unseen enemy | +2 |
| `sanity_on_kill` | per kill of a real enemy (not hallucinations) |
| `sanity_regen_per_sec` | anywhere |
| Level up | +10 |
| Respawn | set to 75 |
| Natural regeneration | **none** |

### 5.4 Threshold table

Bonuses are scaled by `(1 + sanity_bonus_effect_pct/100)`. Penalties are never scaled.

| id | Insight level | Damage dealt (more) | `crit_chance_base` | `crit_multiplier_pct` | Player damage taken (more) | Distortion | Hallucination roll (interval / chance / group) | Pack hallucination add chance | Unseen | UI whispers/min |
|---|---|---|---|---|---|---|---|---|---|---|
| `lucid` | 0 | 0 | 0 | 0 | 0 | 0 | — | 0 | no | 0 |
| `unsettled` | 1 | +8 % | +1 | +10 | 0 | 1 | 45 s / 35 % / 1 | 0 | no | 0.5 |
| `fractured` | 2 | +16 % | +2 | +20 | +5 % | 2 | 30 s / 60 % / 1–2 | 15 % | **yes** | 1 |
| `mad` | 3 | +25 % | +3 | +35 | +12 % | 3 | 15 s / 85 % / 2–3 | 30 % | yes | 3 |
| `breakdown` | 0 | — | — | — | — | 3 | — | — | yes | 6 |

**Insight.**
- `insight_level` is an integer from 0 to 3 that Rites read. The Skills agent defines per-Rite bonuses at "Insight ≥ N".
- The boolean "Insight" flag is `insight_level ≥ 1`.
- Insight is 0 during Breakdown and during Shattered.

### 5.5 Hallucinations (rules)

**Spawning.**
- While the player is in a combat zone, not in a safe haven, and at Unsettled or below, roll every `interval` seconds. On success, spawn `group` hallucinations 8–14 m from the player, outside the camera frustum where possible.
- Hallucinations copy enemy archetypes from the current zone's spawn table. The rarity is normal, or magic with a 15 % chance.
- **Pack add:** when a real pack first aggroes, with chance `pack_add_chance`, add 1–2 hallucinated members of the same archetype.
- At most **6** alive at once.

**Behaviour.**
- They use real AI, real telegraphs and real hitboxes. They can be evaded, blocked and dodged.
- Their hits deal **0 Life damage**, apply no ailments, and cause sanity loss only (§5.2).
- They have 1 Life: any hit dissolves them, with a "smoke" VFX and no corpse.
- They give no XP, loot, tonic charges or on-kill triggers.
- They despawn after 20 s, or immediately (1 s fade) when the player reaches Lucid.

**Tells:** no shadow, no footstep audio, a 0.08 s flicker every 3–5 s, and a faint Hue rim. The accessibility slider `hallucination_tell_strength` (0–1, default 0.25) scales the rim and flicker.

### 5.6 Unseen enemies

- Spawned by `unseen_spawner` markers. Each spawner has `min_threshold`, which defaults to `fractured`. A spawner activates only when the player is within its radius **and** sanity ≤ the threshold's max.
- If the player's sanity rises above that threshold, Unseen keep fighting while in combat with the player; once they have been **out of combat for 5 s** with sanity still above the threshold, they fade out over 1 s and despawn (D27; `constants.json sanity.unseen.fade_out_delay` 5.0, `fade_requires_out_of_combat`). They never fade mid-fight, so a nearly-dead Unseen's loot is not lost. The spawner can trigger again later.
- **Rewards:** +50 % item quantity, +100 % item rarity, minimum drop rarity `magic`, 25 % more XP, +2 sanity on kill, 2 tonic charges.

### 5.7 Breakdown (sanity reaches 0)

Breakdown sequence:
1. **Start:** a psychic backlash knocks enemies within 5 m back 3 m (0 damage). Distortion is set to maximum. A "huge" screen shake plays.
2. **3.0 s loss of control:** input is locked and the character plays a stumble/kneel animation. The player is **not** invulnerable. Ailments other than Dread continue. All Dread stacks and hallucinations are cleared.
3. **End:** sanity is set to **30** (Fractured). The player gains:
   - **Shattered**, 20 s:
     - 20 % less damage dealt
     - −15 % movement speed
     - threshold bonuses and Insight suppressed (penalties stay)
     - 50 % less sanity restoration
   - **Numb**, 10 s: sanity cannot drop below 1 (no chained Breakdowns).
4. Breakdown is not death. A Breakdown counter is saved for stats and achievements.

### 5.8 Distortion and accessibility

Default post-process weights at intensity 1.0 (VFX owns the final look):

| Level | Vignette | Chromatic | Grain | Wave | Hue flash |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | — |
| 1 | 0.15 | 0.10 | 0.10 | 0 | — |
| 2 | 0.30 | 0.25 | 0.20 | 0.10 | — |
| 3 | 0.45 | 0.40 | 0.30 | 0.25 | every 20–40 s |

**Settings:**
- `distortion_intensity` (0–1, default 1) multiplies all weights and audio-distortion wet mix.
- `reduce_flashing` disables Hue flashes and caps chromatic at 0.15.
- `whisper_text_enabled` toggles the UI whisper text.
- `hallucination_tell_strength` is described in §5.5.
- `screen_shake_intensity` (0–1) scales screen shake.

**The mechanic (hallucinations, Unseen, bonuses, penalties) is never disabled by accessibility settings.**

### 5.9 Design target

An average player who ignores sanity should arrive at each mid-zone safe haven around **Unsettled–Fractured**, and should first touch **Mad** in z04/z05. Lore, Enemies and Level Design budget `horror_rating`, eldritch damage share and Hue zones against this.

---

## 6. Movement, dodge, feedback and stagger

### 6.1 Movement

| Parameter | Value |
|---|---|
| Base move speed | per class (`classes.json` `move_speed_mps`): Scholar **4.8**, Gunfighter **5.5**, Zealot **4.6** m/s, × (1 + movement_speed_pct/100) × (1 + action_speed_pct/100) |
| Acceleration / deceleration | per class, table below |
| Facing | Always faces the cursor (ground-plane raycast). Turn rate 1440°/s. |
| Backpedal | If the movement direction is > 120° from facing, speed × 0.9 |
| Travel | +25 % speed while no fight is on, +45 % in town (`movement.travel`); normal speed as soon as an enemy within 20 m is after the player or a hit lands, and for 5 s after the last hit |
| Skills | **Root** by default from windup to the start of the move window. Rites tagged `channel` allow movement at 50 % speed. |
| Skill timeline | `windup → commit (hit frame; Will and sanity cost paid here) → recovery` |
| Cancels | Dodge can cancel windup (no cost paid) or recovery. Another skill can cancel recovery after **50 %** of it has elapsed. |
| Move window | The last part of the use time (share per class, at least 0.12 s, never more than the recovery) leaves the feet free: holding move and a Rite gives shoot, step, shoot, step. It scales with attack and cast speed and does **not** change the rate of fire: a held Rite repeats only when its full use time is over, and moving never cancels it. |
| Lunge | Combo steps with `lunge_m` carry the body forward during the wind-up, stopping `movement.skill_timeline.lunge_stop_m` (1.1 m) from the nearest enemy ahead |
| Input buffer | 0.2 s (the last input wins) |
| Attack time | `base_time / ((1 + attack_speed_pct/100) × Π more × (1 + action_speed_pct/100))`. Cast time uses the same formula with cast speed. |
| Cooldowns | `base / (1 + cooldown_recovery_pct/100)` |
| Area | radius × sqrt(1 + area_of_effect_pct/100) |

Class rhythm (`classes.json` `feel`; from the playtest, D196):

| | Scholar | Gunfighter | Zealot |
|---|---|---|---|
| Wind-up, share of use time | 60 % | 20 % | 50 % |
| Move window, share of use time | 35 % | 65 % | 22 % |
| Accelerate / stop | 0.18 / 0.20 s | 0.06 / 0.05 s | 0.16 / 0.08 s |
| Dodge | 4.0 m in 0.50 s | 4.6 m in 0.40 s | 3.4 m in 0.45 s |
| Hit stop | × 0.6 | × 0.8 | × 1.3 |
| Shake | none | `recoil` per shot | `small` per hit, `medium` on the third punch |
| Basic Rite | Torn Page 0.85 s, 16 m/s | Snap Shot 0.42 s, 90 m/s | Knuckle Sermon 0.55 / 0.60 / 1.00 s, third punch 1 m knockback and +0.06 s hit stop |

### 6.2 Dodge roll (Space)

| Parameter | Value |
|---|---|
| Distance | per class (6.1): 4.0 / 4.6 / 3.4 m × (1 + dodge_distance_pct/100), ease-out curve |
| Duration | per class (6.1): 0.50 / 0.40 / 0.45 s (scaled by action speed, so a chill lengthens it but the distance stays the same) |
| I-frames | **0.05 s → 0.35 s** (0.30 s window) |
| Recovery | 0.10 s. Can cancel into a skill from 0.35 s. |
| Cooldown | **0.5 s**, starting at roll end, ÷ (1 + dodge_cooldown_recovery_pct/100) |
| Stamina | **None** (M4) |
| Direction | Movement input if any, otherwise toward the cursor |
| Collision | Passes through enemies. Blocked by walls and props. |
| Not possible while | frozen, stunned, staggered, in Breakdown |
| I-frames ignore | hits only. DoT ticks, ground hazards and ailment ticks still apply. |

### 6.3 Hit stop and screen shake

Hit stop is a **local** freeze of the attacker and target animators (not global time scale), except for the boss kill.

| Event | Hit stop |
|---|---|
| Player melee hit | 0.05 s (attacker and target) |
| Ranged hit | 0.03 s (target only) |
| Crit | +0.02 s |
| `heavy` skill | +0.04 s |
| Killing blow | +0.03 s |
| Player hit by a heavy attack | 0.06 s |
| Boss staggered | 0.20 s |
| Boss killed | global `timeScale` 0.2 for 0.4 s (real time) |
| Limits | max 0.15 s per second total; minimum 0.08 s gap between triggers |

Screen shake presets (amplitude m / duration s / frequency Hz), all × `screen_shake_intensity`, with linear falloff to 0 at 15 m from the player:

| Preset | Values | Used for |
|---|---|---|
| recoil | 0.03 / 0.08 / 30 | every shot of the Gunfighter |
| small | 0.04 / 0.10 / 25 | player crit dealt, heavy hit dealt, player hit taken, every melee hit of the Zealot |
| medium | 0.10 / 0.20 / 20 | player hit for > 20 % of Life, nearby enemy slam |
| large | 0.25 / 0.35 / 15 | boss slam, player death |
| huge | 0.45 / 0.60 / 12 | boss phase change, Breakdown |

### 6.4 Stagger and poise

**Enemies.**
- `stagger_threshold = max_life × rarity.stagger_threshold_mult × enemy.poise_mult (default 1)`. The rarity multipliers are normal 0.30, magic 0.35, rare 0.40, unique 0.35, boss 0.25.
- Build-up per hit = `damage dealt (post-mitigation, pre-Ward) × skill.stagger_mult × (1 + stagger_damage_pct/100)`. `stagger_mult` is 1.0 by default and **2.5 for `heavy` skills**. Blocked hits (§2.3) add 25 % of their damage.
- When build-up ≥ threshold, the enemy is **Staggered**: its action is interrupted (even `uninterruptible` attacks, which still build) and it **takes 20 % more damage**. Durations: normal 0.5 s, magic 0.75, rare 1.0, unique 1.25, boss 2.0.
- After a stagger, build-up resets and the enemy is immune to stagger for 2 s. Boss threshold grows **+25 % per stagger**.
- Decay: after 3 s without build-up, it falls by 5 % of the threshold per second.

**Player.**
- `threshold = 0.5 × max_life + poise`.
- Build-up comes from post-mitigation hit damage (Life + Ward). Attacks flagged `heavy` by Enemies count ×1.5.
- At the threshold: **stun 0.4 s**, then **3 s** immunity.
- Build-up holds for 1.5 s after the last hit, then decays to 0 over 0.5 s.

**Hit reactions:** any hit that doesn't stagger plays an additive flinch animation only (no interrupt).

---

## 7. Camera

| Parameter | Value |
|---|---|
| Projection | Perspective, **vertical FOV 30°** |
| Pitch / yaw | **50°** down / **45°**, fixed (no rotation) |
| Distance | default **22 m** (height ≈ 16.9 m), zoom range **16–26 m**, step 2 m, smooth 0.15 s. Boss arenas default to 24 m. |
| Follow | critically damped, smooth time **0.12 s**, no dead zone |
| Look-ahead | toward the cursor, 0.2 × cursor ground offset, capped at **2.0 m**, smooth 0.3 s |
| Clip planes | 0.5 / 120 m |
| Occlusion | Geometry between camera and player dithers to α 0.25 over 0.25 s (roofs, walls) |

Cinemachine mapping:
- Position Composer damping ≈ 0.6 on X/Y/Z approximates the 0.12 s smooth time.
- Look-ahead uses a cursor-target group with weight 0.2.

---

## 8. Tonics

| Parameter | Value |
|---|---|
| Slots | 2 (keys `1`, `2`) |
| Minimum gap between uses of the same Tonic | 0.5 s |
| Recovery instances | Concurrent. A new use adds a new instance. |
| Charges on kill | normal 1, magic 2, rare 4, unique 8, boss phase change 20, Unseen 2, hallucination 0. All × (1 + tonic_charges_gained_pct/100), applied to **both** Tonics. |
| Refill | Full at safe havens and on respawn |
| Default Life Tonic | max 30 charges, 10 per use (3 uses). Recovers **35 % max Life over 1.5 s** and +3 sanity instantly. Reference values only: **`Assets/Data/tonics.json` is authoritative** for every Tonic base (charges, recovery, duration; e.g. the small/medium/large Restoratives recover 30/35/40 %). |
| Default Sanity Tonic ("Laudanum") | max 40 charges, 20 per use (2 uses). Restores **20 sanity over 3 s** and 20 % max Will. |
| Modifiers | Amount × (1 + tonic_effect_pct/100). Duration ÷ (1 + tonic_recovery_speed_pct/100). |

Items owns Tonic base types and tiers. These are the default mechanics. Recovery is percentage-based on purpose, so it scales without per-tier retuning in the slice.

---

## 9. Death and respawn

**On death:**
- A 2.0 s death screen, then a "Rise" button.
- Respawn at the **last checkpoint touched in the current zone**: zone entry, waypoint, safe haven, or boss arena door.
- On respawn:
  - Life, Will and Ward are full.
  - **Sanity is set to 75.**
  - Tonics are full.
  - Ailments, buffs and hallucinations are cleared.
- Monsters:
  - Killed monsters stay dead.
  - Living monsters heal to full and reset to their spawn points.
  - The **boss** fully resets to phase 1 and the arena reopens.
- **XP loss:** Act I 0 % (the table `[0, 5, 10]` is ready per act; never de-levels). No item loss.

---

## 10. Hit chance decision (accuracy)

See M1. Player attacks and spells always hit. Monster attacks are checked against player Evasion with entropy. Monster spells and AoE are avoided by **dodging** and positioning, and mitigated by resistances, Ward and Armour.

Justification:
- It keeps the gear stat budget small (no accuracy affix).
- It keeps the Gunfighter's DEX identity in Evasion.
- It makes telegraphs the main skill test.
- Entropy prevents evasion streaks (both lucky and unlucky).

---

## 11. Leveling and difficulty curve

### 11.1 Formulas

```
xp_to_next(L)  = round_to_5( 52 × L² × 1.04^(L−1) )                 // defined for L = 1..99; total to 100 ≈ 385 M (int64)
monster_xp(L)  = max(1, round( 5 × L^1.15 × 1.035^(L−1) ))
kill_xp        = monster_xp(M) × rarity.xp_mult × level_penalty(P, M) × (1 + xp_gain_pct/100) × (1.25 if Unseen)   → round, min 1
level_penalty: safe = 3 + floor(P/16); d = max(|P − M| − safe, 0); mult = max(0.01, ((P+5)/(P+5+d^2.5))^1.5)
monster_life(L)   = 20 × 1.16^(min(L,20)−1) × 1.08^max(L−20,0)
monster_damage(L) = 6  × 1.12^(min(L,20)−1) × 1.06^max(L−20,0)
monster_accuracy(L) = 30 + 12L;   monster_armour_ref(L) = 10 + 8L   (armoured archetypes ×1–3)
player_life_base(L) = 50 + 10(L−1);   player_will_base(L) = 30 + 3(L−1)   (before attributes and gear)
ref_player_dps(L)  = 14 × 1.17^(L−1)   (single-target sustained, reasonably geared; Balance target)
```

- At the slice cap (level 15), XP stops accumulating.
- **Level-penalty anchors:** (P10, M14) → 0.908. (P10, M15) → 0.619. (P10, M5) → 0.619. (P15, M8) → 0.239.

### 11.2 Monster rarity multipliers

| Rarity | Life | Damage | XP | Stagger threshold | Stagger duration | Ailment threshold | Ailment duration | Tonic charges | Horror bonus |
|---|---|---|---|---|---|---|---|---|---|
| normal | 1.0 | 1.0 | 1 | 0.30 | 0.5 | 1.0 | 1.0 | 1 | 0 |
| magic | 2.5 | 1.15 | 2 | 0.35 | 0.75 | 1.5 | 1.0 | 2 | 1 |
| rare | 6.0 | 1.4 | 5 | 0.40 | 1.0 | 2.5 | 0.8 | 4 | 2 |
| unique (elite / mini-boss; mini-boss sets `life_mult` 30) | 18.0 | 1.6 | 15 | 0.35 | 1.25 | 5.0 | 0.6 | 8 | 4 |
| boss (Act boss, life summed over all 3 phases) | 120.0 | 1.8 | 60 | 0.25 | 2.0 | 8.0 | 0.5 | 0 (10 per phase change) | 10 |

### 11.3 Table, levels 1–15

The TTK columns are single target at `ref_player_dps`.

| L | xp_to_next | player life base | player will base | monster life | monster damage | monster accuracy | monster xp | ref DPS | ref player life (geared) | TTK normal (s) | TTK magic | TTK rare |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 50 | 50 | 30 | 20.0 | 6.0 | 42 | 5 | 14.0 | 60 | 1.43 | 3.57 | 8.57 |
| 2 | 215 | 60 | 33 | 23.2 | 6.7 | 54 | 11 | 16.4 | 74 | 1.41 | 3.54 | 8.49 |
| 3 | 505 | 70 | 36 | 26.9 | 7.5 | 66 | 19 | 19.2 | 88 | 1.40 | 3.50 | 8.41 |
| 4 | 935 | 80 | 39 | 31.2 | 8.4 | 78 | 27 | 22.4 | 102 | 1.39 | 3.48 | 8.36 |
| 5 | 1520 | 90 | 42 | 36.2 | 9.4 | 90 | 37 | 26.2 | 116 | 1.38 | 3.45 | 8.29 |
| 6 | 2280 | 100 | 45 | 42.0 | 10.6 | 102 | 47 | 30.7 | 130 | 1.37 | 3.42 | 8.21 |
| 7 | 3225 | 110 | 48 | 48.7 | 11.8 | 114 | 58 | 35.9 | 144 | 1.36 | 3.39 | 8.14 |
| 8 | 4380 | 120 | 51 | 56.5 | 13.3 | 126 | 70 | 42.0 | 158 | 1.35 | 3.36 | 8.07 |
| 9 | 5765 | 130 | 54 | 65.6 | 14.9 | 138 | 82 | 49.2 | 172 | 1.33 | 3.33 | 8.00 |
| 10 | 7400 | 140 | 57 | 76.1 | 16.6 | 150 | 96 | 57.5 | 186 | 1.32 | 3.31 | 7.94 |
| 11 | 9315 | 150 | 60 | 88.2 | 18.6 | 162 | 111 | 67.3 | 200 | 1.31 | 3.28 | 7.86 |
| 12 | 11525 | 160 | 63 | 102.3 | 20.9 | 174 | 127 | 78.7 | 214 | 1.30 | 3.25 | 7.80 |
| 13 | 14070 | 170 | 66 | 118.7 | 23.4 | 186 | 144 | 92.1 | 228 | 1.29 | 3.22 | 7.73 |
| 14 | 16970 | 180 | 69 | 137.7 | 26.2 | 198 | 163 | 107.8 | 242 | 1.28 | 3.19 | 7.66 |
| 15 | (cap) 20260 | 190 | 72 | 159.8 | 29.3 | 210 | 182 | 126.1 | 256 | 1.27 | 3.17 | 7.60 |

A normal monster's hit lands at about 8–11 % of reference player Life throughout the act.

**TTK targets** (Balance gate). Boss figures assume ×1.3 single-target focus and 65 % uptime:

| Target | TTK |
|---|---|
| normal | 0.8–1.5 s (AoE clears packs simultaneously) |
| magic | 2–3.5 s |
| rare | 6–10 s |
| unique elite | 20–30 s (L9 ×18: about 28 s) |
| mini-boss | 40–60 s (L8 ×30: about 48 s) |
| Act boss | 150–240 s total (L15 ×120: about 180 s) |

### 11.4 Act I XP simulation (assumptions for Level Design)

**Assumed kill counts** (normal / magic / rare / unique):

| Zone | Kills | Time |
|---|---|---|
| z01 | 30 / 3 / 1 | ~6 min |
| z02 | 160 / 20 / 6 | ~16 min |
| z02b (optional) | 60 / 8 / 3 / 1 | ~7 min |
| z03 | 160 / 20 / 6 / 1 | ~16 min |
| z04 | 150 / 20 / 6 / 1 | ~15 min |
| z05 | 100 / 14 / 5 | ~10 min |
| Boss | ×1 | |

Monster level rises linearly through each zone's range.

**Result (level at the end of each zone):**

| Zone | Full clear | Main path only |
|---|---|---|
| z01 | 3.1 | 3.1 |
| z02 | 7.7 | 7.7 |
| z02b | 8.9 | — |
| z03 | 11.2 | 10.6 |
| z04 | 13.4 | 13.0 |
| z05 | 14.9 | 14.6 |
| Boss kill | **15** | **15** |

Players run about 1 level above zone level, which is intended for a first-time slice. If Level Design changes the densities, rescale `xp_a` (52). Do not change the shape.

---

## Objections to canon

None. All canon names, ranges and ids are used as given.

## Open questions for Lead

1. **Death penalty.** Act I has 0 % XP loss. Is that acceptable, or do you want 5 % to add tension? (Table ready: `death_xp_loss_pct_by_act`.)
2. **Ward on gear.** I added Ward as the INT defence layer (M2). Items must add `max_ward` bases and affixes, or else the Lead cuts Ward and keeps the stat dormant.
3. **Block.** I included block (attacks and projectiles, cap 50) for Zealot off-hand relics and shields. If Items has no shields, block stays as passive-tree-only.
4. **Second Tonic.** I proposed a Sanity Tonic ("Laudanum") as the default for slot 2. Items and Lore should confirm the name and that it exists. Also consider whether a period opiate fits the tone guidelines; "Salts" is an alternative name.
5. **Attribute growth.** The +2 primary / +0.5 others per level is a suggestion. Classes owns it, and the Lead should lock it because 16 passive points alone barely move attributes.
6. **Hallucination tell strength** defaults to 0.25. Playtest whether hallucinations are too hard or too easy to spot.
7. **Breakdown not invulnerable.** A 3 s helpless period can kill in a big pack. The backlash knockback mitigates this. Confirm that this level of harshness is wanted.
8. **Unseen fade-out mid-fight** when sanity recovers. Resolved by D27: engaged Unseen stay until 5 s out of combat (§5.6).
9. **Kill-count assumptions** in §11.4 must be checked against Level Design's pack counts. The XP curve depends on them.
10. **`ref_player_dps`** needs to be validated by Skills, Items and Balance. Monster life is tuned against it.
