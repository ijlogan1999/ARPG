# THE CONSTELLATION — passive tree

Owner: Classes agent. Data: `design/data_drafts/constellation.json`, generated and validated by `design/classes/gen_constellation.py`. To change the tree, edit the generator and re-run `python3 -I gen_constellation.py ../data_drafts/constellation.json /tmp/frag.md`. The generator checks for unique ids, dangling or duplicate edges, connectivity, and node spacing, and prints the reachability numbers below.

**Fiction:** since the Star fell, the sky over Marrow Harbor is wrong. The Constellation is the player's own private star chart: the stars they have *noticed* moving. Every point spent is a star the character has learned to steer by, or one that has started steering them.

---

## 1. Layout

- **Coordinates:** tree units from about −905 to 905, **x right, y up** (math convention; the UI flips y for screen space). The origin is the central notable *The Pole That Moved*. Nodes are at least 53 units apart, so a node radius of 18 (minor), 26 (notable), 36 (keystone), or 30 (start) never overlaps.
- **Shape:** a six-spoked wheel.
  - **Three class wedges** at 90° (Occult Scholar, top), 210° (Gunfighter, lower left), and 330° (Zealot, lower right). Each start node sits at radius 260.
  - **Three shared hybrid wedges** between them: 150° *The Witch-House* (Scholar/Gunfighter), 270° *The Speakeasy* (Gunfighter/Zealot), and 30° *The Drowned Choir* (Zealot/Scholar).
  - **The hub:** a ring of 6 minors at radius 110 around *The Pole That Moved* links every wedge.
  - **The rim:** six outer arcs at radius about 890, each with 3 nodes and a notable in the middle, link each class's outer spine to both neighbouring hybrid wedges. This makes the tree a loop, so there is more than one route to a keystone.
- **Each class wedge** (23 nodes) has the same topology, with different contents:
  - start → **core** minor (toward the hub)
  - start → two minors → **left notable** (counter-clockwise, which leads on into the hybrid wedge)
  - start → two minors → **right notable** (clockwise, which leads into the other hybrid wedge)
  - start → **outer spine**: 2 minors → notable → a fork of 2 minors → minor → notable → minor → **KEYSTONE**
  - From the spine's first notable, two **side clusters** (2 minors → notable) branch left and right.
- **Each hybrid wedge** (13 nodes): an inner minor (linked to the hub ring), two entry minors (one per neighbouring class, attached to that class's branch notable), a **hub notable**, two side notables, and an outward spine to a notable and a **KEYSTONE**.

```
                         Unbound Mind (KS)
                               |
       Comet's Tail rim  . . . S spine . . .  Ebbing Arc rim
   Wrong Angles (KS)      The Wainscot  The Unread Page      Hymn from Below (KS)
     Witch-House        Lantern  [SCHOLAR]  Marginal Hand      Drowned Choir
              \                     |                       /
               Inscribed Round   ( POLE )   Penitent
   Orion rim     [GUNFIGHTER] ---- hub ---- [ZEALOT]     Fisher's Net rim
   Dead Man's Hand (KS)   Trench   Speakeasy   Ring    The Unbending Vow (KS)
               Hangman's Belt rim    |    Broken Plough rim
                                 Dry Law (KS)
```

## 2. Named constellations (clusters)

| Region | Cluster | Theme |
|---|---|---|
| Centre | **The Pole That Moved** | Small Life and Will, all attributes; the shared crossroads |
| Scholar | **The Lectern** (start) | Intellect |
| Scholar | **The Lantern** | Will and sanity sustain, light radius |
| Scholar | **The Marginal Hand** | Spell damage, cast speed, extra Marginalia |
| Scholar | **The Unbound Library** | Eldritch damage, crit, leading to *Unbound Mind* |
| Scholar | **The Wainscot** | Minions |
| Scholar | **The Unread Page** | Curses, area |
| Gunfighter | **The Badge** (start) | Dexterity |
| Gunfighter | **The Trench** | Life, evasion (veteran) |
| Gunfighter | **The Inscribed Round** | Eldritch bullets, extra Inscribed Rounds |
| Gunfighter | **The Long Night Road** | Projectile crit, chambers, leading to *Dead Man's Hand* |
| Gunfighter | **The Snare** | Traps |
| Gunfighter | **The Getaway Car** | Movement, dodge recovery, dodge-reload |
| Zealot | **The Anvil** (start) | Strength |
| Zealot | **The Penitent** | Sanity resistance, Fervour |
| Zealot | **The Ring** | Melee damage, attack speed, stagger (boxer) |
| Zealot | **The Anchor** | Life, armour, regen, leading to *The Unbending Vow* |
| Zealot | **The Reliquary** | Fire, burn, eldritch resistance |
| Zealot | **The Bell Rope** | Stun, area, stagger |
| Hybrid S/G | **The Witch-House** | Crit, lightning, cold, mobility, leading to *Wrong Angles* |
| Hybrid G/Z | **The Speakeasy** | Physical, bleed, tonics, attack speed, leading to *Dry Law* |
| Hybrid Z/S | **The Drowned Choir** | Eldritch, Dread, sanity, Will, leading to *Hymn from Below* |
| Rim | **The Comet's Tail**, **The Ebbing Arc**, **Orion Misplaced**, **The Hangman's Belt**, **The Broken Plough**, **The Fisher's Net** | Outer arcs linking a class spine to a hybrid wedge, each with one notable |

## 3. Keystones (6)

Each keystone carries a flag stat `keystone_<id>: 1`. The code reads the flag for the rule change, and the numeric stats are ordinary modifiers.

| Keystone | Where | Benefit | Drawback |
|---|---|---|---|
| **Unbound Mind** `node_s_ks` | Scholar spine (8 pts) | +25% Damage, +1 max Marginalia | Sanity cannot be restored above 50 by any source; Breakdown resets you to 15 Sanity |
| **Dead Man's Hand** `node_g_ks` | Gunfighter spine (8 pts) | The last round of each cylinder or magazine always crits, with +75% crit multiplier | Crit chance is 0 on every other shot; non-firearm hits never crit; 20% reduced reload speed |
| **The Unbending Vow** `node_z_ks` | Zealot spine (8 pts) | +30% Armour, +12% Life; Dodge is replaced by **Brace** (1.0 s, 50% less damage taken, stagger and knockback immune, +10 Fervour per hit taken; same cooldown as Dodge) | You can never dodge roll: no i-frames, no repositioning |
| **Wrong Angles** `node_sg_ks` | Witch-House (9 pts from Scholar or Gunfighter) | Dodge becomes a 6 m instant **blink** that passes through enemies and gaps of 1 m or less, with 0.25 s of i-frames on arrival; 30% faster dodge recovery | Each blink costs 3 Sanity; blinking while Mad leaves a hallucinated phantom behind |
| **Dry Law** `node_gz_ks` | Speakeasy (9 pts from Gunfighter or Zealot) | Regenerate 1.5% max Life per second; recover 4% max Life on kill | Cannot use Tonics of any kind |
| **Hymn from Below** `node_sz_ks` | Drowned Choir (9 pts from Zealot or Scholar) | 40% of physical damage is converted to eldritch; +25% Dread chance on eldritch hits; your Dread also slows enemy attack speed by 10% | You take 20% increased eldritch damage, which also drains Sanity |

## 4. Point budget and reachability (16 points in the slice)

- Each class has **23 nodes in its own wedge** and **80 nodes within 8 points** of its start, so the first ~15 points always have meaningful local choices.
- Every class reaches **3 keystones within 9 points**: its own (8) and both neighbouring hybrids (9). The opposite hybrid and the other classes' keystones cost 12–13 points, still within the 16-point slice budget.
- **Two keystones in one build cost 13 points.** For example, a Scholar takes Unbound Mind (8), then 3 rim nodes, the Witch-House notable, and Wrong Angles (5 more). That leaves 3 points. Two keystones is a deliberate all-in choice with no room for defensive notables.

Example 16-point builds:
- **Scholar "Lamp-Reader" (safe):** The Lantern (3) → Witch-House entry → hub notable (3) → The Marginal Hand (3) → spine to *Forbidden Folio* (3) → *The Wainscot* (3) = 15, plus 1 spare. No keystone.
- **Gunfighter "Dead-Eye":** spine to *Dead Man's Hand* (8) → *Scripture in the Casing* (3) → *Running Boards and Rain* (3) → Trench minors (2) = 16.
- **Zealot "Drowned Choir":** The Penitent (3) → Drowned Choir entry → hub → spine → *Hymn from Below* (6, 9 total) → *The Bell Under the Water* (2) → The Ring (3) → Anchor minor (2) = 16.

## 5. Node design rules used
- **Stat entries** are `{"stat", "kind", "value"}`. `kind` uses Core Mechanics' `modifier_kinds` (`flat` | `increased` | `more` | `override`). For Mechanics stats that are already percentages (kind `additive`, e.g. `spell_damage_pct`), `flat` means "add this number". Stat ids use Mechanics' ids from `design/data_drafts/mechanics.json` wherever one exists. The generator authors in a shorthand and translates through its `XLATE` table, and the human-readable `description` is written before translation.
- **Minor:** one stat, small (+8–12 flat or +3–12%). Names come from the stat ("Spell Damage") the way PoE names them. The UI can show the cluster name as a subtitle.
- **Notable:** a named period or occult phrase, 2–3 stats worth roughly 3 minors, plus italic flavour in `description`. A few notables carry a small drawback (*Angles That Are Not Right*: +5% sanity loss).
- **Start:** no stats. `class_start` holds the class id. Other classes' start nodes are **never allocatable and cannot be pathed through**. All reachability numbers in §4 are computed with them blocked. The UI should render them as large sigils.
- **Allocation rule (for UI and code):** a node can be allocated if it is adjacent to an allocated node or to your class's start. A node can be refunded only if the remaining allocated set stays connected to your start. Respec is free in town in this slice (recommendation; logged for the Lead).

## 6. Node table (notables, keystones, starts)

| Cluster | Node id | Name | Type | Stats |
|---|---|---|---|---|
| The Pole That Moved | `node_pole` | The Pole That Moved | notable | `max_life` increased 6, `max_will` increased 6, `sanity_resistance_pct` flat 6, `str` flat 5, `dex` flat 5, `int` flat 5 |
| The Lectern | `node_s_start` | The Scholar's Lectern | start | — |
| The Lantern | `node_s_l3` | Lamp Against the Dark | notable | `will_regen_rate_pct` flat 20, `sanity_resistance_pct` flat 8, `light_radius_pct` flat 15 |
| The Marginal Hand | `node_s_m3` | Annotated in a Dead Hand | notable | `spell_damage_pct` flat 16, `marginalia_max_stacks` flat 1 |
| The Unbound Library | `node_s_o3` | Forbidden Folio | notable | `eldritch_damage_pct` flat 18, `dread_chance_pct` flat 10, `int` flat 5 |
| The Unbound Library | `node_s_o6` | Geometry of the Garret | notable | `cast_speed_pct` flat 8, `crit_chance_pct` flat 20, `crit_multiplier_pct` flat 15 |
| The Unbound Library | `node_s_ks` | Unbound Mind | keystone | `keystone_unbound_mind` flat 1, `damage_pct` flat 25, `marginalia_max_stacks` flat 1, `sanity_restore_cap` flat 50 |
| The Wainscot | `node_s_f3` | The Thing in the Wainscot | notable | `minion_damage_pct` flat 20, `minion_attack_speed_pct` flat 10, `minion_life_pct` flat 10 |
| The Unread Page | `node_s_c3` | Words Better Left Unread | notable | `curse_effect_pct` flat 15, `area_of_effect_pct` flat 10 |
| The Badge | `node_g_start` | The Gunfighter's Badge | start | — |
| The Trench | `node_g_l3` | Over the Top | notable | `max_life` increased 8, `evasion` increased 15, `movement_speed_pct` flat 4 |
| The Inscribed Round | `node_g_m3` | Scripture in the Casing | notable | `inscribed_rounds_flat` flat 1, `eldritch_damage_pct` flat 12 |
| The Long Night Road | `node_g_o3` | Dead-Eye | notable | `crit_chance_pct` flat 20, `projectile_damage_pct` flat 12 |
| The Long Night Road | `node_g_o6` | Six for the Devil | notable | `chamber_count_flat` flat 1, `attack_speed_pct` flat 6, `crit_multiplier_pct` flat 15 |
| The Long Night Road | `node_g_ks` | Dead Man's Hand | keystone | `keystone_dead_mans_hand` flat 1, `crit_multiplier_pct` flat 75, `reload_speed_pct` flat -20 |
| The Snare | `node_g_f3` | Bear-Trap Patience | notable | `trap_damage_pct` flat 20, `area_of_effect_pct` flat 10, `trap_cooldown_recovery_pct` flat 10 |
| The Getaway Car | `node_g_c3` | Running Boards and Rain | notable | `movement_speed_pct` flat 6, `dodge_cooldown_recovery_pct` flat 12, `reload_on_dodge_flat` flat 1 |
| The Anvil | `node_z_start` | The Zealot's Anvil | start | — |
| The Penitent | `node_z_l3` | Mortification | notable | `fervour_sanity_absorb_pct` flat 25, `sanity_resistance_pct` flat 8, `max_life` flat 15 |
| The Ring | `node_z_m3` | The Eighth Round | notable | `attack_speed_pct` flat 8, `melee_damage_pct` flat 12, `stagger_damage_pct` flat 15 |
| The Anchor | `node_z_o3` | Dockside Shoulders | notable | `max_life` increased 10, `armour` increased 20 |
| The Anchor | `node_z_o6` | Weighed Down With Chain | notable | `armour` increased 25, `poise` increased 20, `max_life` increased 6 |
| The Anchor | `node_z_ks` | The Unbending Vow | keystone | `keystone_unbending_vow` flat 1, `armour` increased 30, `max_life` increased 12 |
| The Reliquary | `node_z_f3` | Bone of a Saint, Unconfirmed | notable | `fire_damage_pct` flat 15, `burn_chance_pct` flat 10, `eldritch_res_pct` flat 8 |
| The Bell Rope | `node_z_c3` | Ring the Bell Backwards | notable | `area_of_effect_pct` flat 12, `stun_duration_pct` flat 15, `stagger_damage_pct` flat 15 |
| The Witch-House | `node_sg_hub` | Angles That Are Not Right | notable | `crit_chance_pct` flat 20, `damage_pct` flat 10, `sanity_resistance_pct` flat -5 |
| The Witch-House | `node_sg_sa` | Static Between Stations | notable | `lightning_damage_pct` flat 18, `shock_chance_pct` flat 10 |
| The Witch-House | `node_sg_sb` | Frost on the Inside of the Glass | notable | `cold_damage_pct` flat 18, `chill_effect_pct` flat 15 |
| The Witch-House | `node_sg_h2` | The Landlady Never Saw Him Leave | notable | `dodge_cooldown_recovery_pct` flat 10, `movement_speed_pct` flat 5, `evasion` increased 15 |
| The Witch-House | `node_sg_ks` | Wrong Angles | keystone | `keystone_wrong_angles` flat 1, `dodge_cooldown_recovery_pct` flat 30 |
| The Speakeasy | `node_gz_hub` | Last Call at the Blind Tiger | notable | `attack_speed_pct` flat 8, `life_on_kill` flat 5, `physical_damage_pct` flat 12 |
| The Speakeasy | `node_gz_sa` | Razor in the Hatband | notable | `bleed_chance_pct` flat 15, `bleed_damage_pct` flat 20 |
| The Speakeasy | `node_gz_sb` | Bathtub Gin | notable | `tonic_effect_pct` flat 20, `tonic_charges_gained_pct` flat 15, `sanity_restore_pct` flat 10 |
| The Speakeasy | `node_gz_h2` | Raid at Midnight | notable | `movement_speed_pct` flat 4, `attack_speed_pct` flat 6, `stagger_damage_pct` flat 10 |
| The Speakeasy | `node_gz_ks` | Dry Law | keystone | `keystone_dry_law` flat 1, `life_regen_pct` flat 1.5, `life_on_kill_pct` flat 4 |
| The Drowned Choir | `node_sz_hub` | Hymnal Swollen With Seawater | notable | `eldritch_damage_pct` flat 18, `dread_effect_pct` flat 15, `eldritch_res_pct` flat 10 |
| The Drowned Choir | `node_sz_sa` | The Bell Under the Water | notable | `eldritch_res_pct` flat 15, `sanity_resistance_pct` flat 10, `max_life` increased 5 |
| The Drowned Choir | `node_sz_sb` | Antiphon | notable | `will_regen_rate_pct` flat 20, `max_will` increased 10, `curse_effect_pct` flat 8 |
| The Drowned Choir | `node_sz_h2` | What the Tide Returns | notable | `sanity_restore_pct` flat 15, `life_on_kill` flat 4, `eldritch_damage_pct` flat 10 |
| The Drowned Choir | `node_sz_ks` | Hymn from Below | keystone | `keystone_hymn_from_below` flat 1, `phys_to_eldritch_pct` flat 40, `dread_chance_pct` flat 25, `eldritch_damage_taken_pct` flat 20 |
| The Comet's Tail | `node_rim_s_sg_2` | Ill Omen over Essex | notable | `crit_chance_pct` flat 15, `spell_damage_pct` flat 10 |
| The Ebbing Arc | `node_rim_s_sz_2` | Low Tide at the Wrong Hour | notable | `eldritch_damage_pct` flat 12, `max_will` increased 8 |
| Orion Misplaced | `node_rim_g_sg_2` | The Hunter Has Moved | notable | `projectile_damage_pct` flat 12, `crit_multiplier_pct` flat 12 |
| The Hangman's Belt | `node_rim_g_gz_2` | Three Knots | notable | `attack_speed_pct` flat 6, `max_life` flat 15 |
| The Broken Plough | `node_rim_z_gz_2` | Furrow of Iron | notable | `armour` increased 15, `melee_damage_pct` flat 10 |
| The Fisher's Net | `node_rim_z_sz_2` | Hauled Up Wrong | notable | `max_life` increased 6, `eldritch_res_pct` flat 10 |

### Reachability (validated)

- occult_scholar: nodes within 8 pts=80, within 16 pts=132; keystone costs (points)=Unbound Mind=8, Wrong Angles=9, Hymn from Below=9, Dry Law=12, Dead Man's Hand=13, The Unbending Vow=13
- gunfighter: nodes within 8 pts=80, within 16 pts=132; keystone costs (points)=Dead Man's Hand=8, Wrong Angles=9, Dry Law=9, Hymn from Below=12, Unbound Mind=13, The Unbending Vow=13
- zealot: nodes within 8 pts=80, within 16 pts=132; keystone costs (points)=The Unbending Vow=8, Dry Law=9, Hymn from Below=9, Wrong Angles=12, Unbound Mind=13, Dead Man's Hand=13

Totals: 133 nodes (37 notable, 87 minor, 3 start, 6 keystone), 153 edges.

### Stat ids used in constellation.json

`area_of_effect_pct`, `armour`, `attack_damage_pct`, `attack_speed_pct`, `bleed_chance_pct`, `bleed_damage_pct`, `block_chance_pct`, `burn_chance_pct`, `cast_speed_pct`, `chamber_count_flat`, `chill_effect_pct`, `cold_damage_pct`, `crit_chance_pct`, `crit_multiplier_pct`, `curse_duration_pct`, `curse_effect_pct`, `damage_pct`, `dex`, `dodge_cooldown_recovery_pct`, `dread_chance_pct`, `dread_effect_pct`, `eldritch_damage_pct`, `eldritch_damage_taken_pct`, `eldritch_res_pct`, `evasion`, `fervour_gain_pct`, `fervour_sanity_absorb_pct`, `fire_damage_pct`, `fire_res_pct`, `inscribed_rounds_flat`, `int`, `keystone_dead_mans_hand`, `keystone_dry_law`, `keystone_hymn_from_below`, `keystone_unbending_vow`, `keystone_unbound_mind`, `keystone_wrong_angles`, `life_on_kill`, `life_on_kill_pct`, `life_regen_pct`, `life_regen_per_sec`, `light_radius_pct`, `lightning_damage_pct`, `marginalia_max_stacks`, `max_life`, `max_will`, `melee_damage_pct`, `minion_attack_speed_pct`, `minion_damage_pct`, `minion_life_pct`, `movement_speed_pct`, `phys_to_eldritch_pct`, `physical_damage_pct`, `poise`, `projectile_damage_pct`, `reload_on_dodge_flat`, `reload_speed_pct`, `sanity_resistance_pct`, `sanity_restore_cap`, `sanity_restore_pct`, `shock_chance_pct`, `spell_damage_pct`, `stagger_damage_pct`, `str`, `stun_duration_pct`, `tonic_charges_gained_pct`, `tonic_effect_pct`, `trap_cooldown_recovery_pct`, `trap_damage_pct`, `trap_throw_speed_pct`, `will_regen_rate_pct`

### New stat ids (not yet in mechanics.json — Lead to add or remap)
| Stat id | Meaning |
|---|---|
| `marginalia_max_stacks` | + maximum Marginalia at every threshold except Breakdown (Scholar) |
| `chamber_count_flat` | + rounds per firearm cylinder/magazine (×5 for Tommy Gun) |
| `inscribed_rounds_flat` | + Inscribed rounds at the end of each cylinder (Gunfighter) |
| `reload_speed_pct` | increased reload speed (negative = slower) |
| `reload_on_dodge_flat` | + rounds loaded by each dodge roll (×4 for Tommy Gun; Gunfighter) |
| `fervour_gain_pct` | increased Fervour gained (Zealot) |
| `fervour_sanity_absorb_pct` | increased Sanity absorbed per point of Fervour (Zealot) |
| `curse_effect_pct`, `curse_duration_pct` | increased curse effect / duration (could map to `skill_duration_pct` with a `curse` tag) |
| `minion_attack_speed_pct` | increased minion attack speed |
| `trap_damage_pct`, `trap_throw_speed_pct`, `trap_cooldown_recovery_pct` | trap scaling (could map to tag-conditional `damage_pct`, `cast_speed_pct`, `cooldown_recovery_pct`) |
| `stun_duration_pct` | increased duration of stuns you inflict |
| `life_on_kill_pct` | % of max Life recovered on kill |
| `phys_to_eldritch_pct` | % physical converted to eldritch (fits Mechanics' `conversion_order`) |
| `eldritch_damage_taken_pct` | increased eldritch damage taken (could be a tag-conditional `damage_taken_pct`) |
| `sanity_restore_cap` | absolute cap on restored Sanity (keystone only) |
| `keystone_unbound_mind`, `keystone_dead_mans_hand`, `keystone_unbending_vow`, `keystone_wrong_angles`, `keystone_dry_law`, `keystone_hymn_from_below` | boolean rule flags (value 1) |

Sign conventions after translation: `sanity_resistance_pct` positive means less Sanity loss, and `dodge_cooldown_recovery_pct` positive means faster dodge recovery. `life_regen_pct` is a percentage of max Life per second and may be fractional (1.5).

## Objections to canon
None.
