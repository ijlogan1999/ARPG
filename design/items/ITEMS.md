# ITEMS & LOOT — Project Drowned Star (Act I vertical slice)

Owner: Items & Loot design agent. Machine data: `design/data_drafts/items.json`. Simulator: `design/items/sim_drops.py`.
Binding inputs: `design/CANON.md` (rarities, slots, 12×5 grid). Cross-checked against `data_drafts/classes.json` (starting gear ids, chambers) and `data_drafts/mechanics.json` (stat ids, tonic rules, Unseen loot bonus, "player hits always hit").

**At a glance**
- **82 base types** across 22 item classes, each with drop level, level and attribute requirements, implicits, grid size and base stats. All 17 starting-gear ids from `classes.json` exist here.
- **38 prefixes and 39 suffixes**, most with 5 tiers (T1 = best) gated at item level 1/4/8/12/15. 12 are Eldritch- or sanity-themed.
- **12 uniques** (`uniq_*`). Each one changes how a build plays. Names are placeholders; the Lore agent's names and flavour text get merged in.
- **8 reagents**, each with an exact rule. **9 tonic bases** in 4 kinds (life, will, sanity, hybrid), plus 9 tonic affixes.
- **Drops**: item level = monster level. Loot tables are set per monster rarity, for chests and for bosses. Unseen and sanity give bonuses. Currency is **dollars ($)**.
- **Identification is kept**, in a light form (§4).
- Simulated Act I haul per run: **about 294 items (23 rares, 4.5 uniques), about $2,500 in cash and about 61 reagents** (§13).

---

## 1. Design goals

1. **Loot is exciting in 75 minutes.** The player should see their first rare in Gallows Cut or early in the Saltworks. They should see their first unique by mid-act (the Ferryman's Dollar, Last Six, Coach Gun and Slicker are all available from ilvl 2–4). They should see 4–5 uniques in total, including the guaranteed one from the Tide-Bishop.
2. **Readable over deep.** One name per affix group, not per tier. The tooltip shows the tier as `[T2]` (Alt-hold). This saves authoring about 350 tier names and reads better.
3. **Sanity is a loot axis.** Eldritch affixes reward low sanity (Unhinged, Dreaming, Unseen Hunt). Sanity affixes protect it (Skeptic, Steady Nerves, Sound Mind). Unseen enemies, Hue-Lit Caches and Shards of the Hue pay out at low sanity. Every unique takes a side.
4. **The system scales to level 100 without rework.** The slice tiers stop at ilvl 15. Future tiers are added *above* T1 by renumbering (the importer sorts by `ilvl`), and the weights already make high tiers rare.
5. **Period-true and tasteful.** Fedoras, pea coats, Brodie helmets, coach guns, the Trench Broom, the chandler's tool belt. Church items are reliquaries, censers and a door-ward cut from an iron-banded door. Nothing mocks real faiths or peoples.

---

## 2. Item anatomy

| Field | Rule |
|---|---|
| **Item level (ilvl)** | The level of the monster or area that dropped it. It gates which affix tiers can roll and which bases or uniques can drop. |
| **Base type** | Fixed name, class, `equip_slots`, `grid` (w×h cells), `drop_level` (lowest ilvl at which it drops), `level_req` (= drop_level), `attr_req`, `base_stats`, `implicits`. |
| **Implicit** | Fixed to the base. Rolls inside its range when the item drops. A reagent never changes it, except the Shard of the Hue (§7). |
| **Affixes** | Prefixes and suffixes from the pools (§5). One affix per *group* per item. |
| **Rarity** | `common` (0 affixes), `magic` (1–2: up to 1 prefix and 1 suffix), `rare` (3–6: up to 3 prefixes and 3 suffixes), `unique` (fixed mods + effects). |
| **Attribute requirement** | Single-attribute base: `round(8 + 3 × drop_level)`. Two-attribute base: 60% of that in each. So dl1 = 11, dl5 = 23, dl10 = 38, dl13 = 47. Classes start at 24 primary and 12–14 off-attributes and gain +3 primary per level (classes.json), so every dl1 base, including off-class ones, can be worn at level 1. |
| **Local vs global** | Mods marked `local: true` change the item's own base stats (weapon damage, armour on that piece). Everything else adds to the character's stat sheet using mechanics.json stat ids. |

**Tags** drive affix eligibility (`allowed_tags`: an affix can roll on an item if they share any tag):
`weapon, attack_weapon` (every weapon except tomes), `one_hand, two_hand, firearm, ranged, projectile_weapon, melee, caster` (tome, dagger, cane, sceptre, lantern, reliquary), item class ids (`revolver, shotgun, tommy_gun, rifle, ritual_dagger, walking_cane, sceptre, brass_knuckles, cudgel, maul, tome, lantern, hatch_shield, shield, reliquary, bandolier`), `off_hand`, `armour_piece, head, body, hands, feet`, `def_ar, def_ev, def_ward`, `belt, amulet, ring, jewellery, charm`, `str, dex, int`.

**Defences.** Armour (STR), Evasion (DEX) and Ward (INT, the recharging barrier from mechanics.json). A single-defence base gets `(10 + 6·dl) × slot_mult` armour or evasion, or `(5 + 3·dl) × slot_mult` ward. A hybrid gets 55% of each. Slot multipliers: head 1.0, body 2.0, hands 0.7, feet 0.8, shield 1.4, reliquary 0.6, lantern 0.8.

**Weapon rules.**
- Revolvers, brass knuckles and tomes may be held in either hand. This supports the Gunfighter's dual revolvers, the Zealot's two-fisted knuckles and the Scholar's dagger-plus-grimoire (classes.json).
- Two-handed weapons block the off-hand slot. The one exception: a firearm can always be paired with a **bandolier** (the quiver equivalent).
- Firearms carry `chambers` and `reload_time_s`, copied from classes.json (revolver 6/1.1 s, shotgun 2/0.9 s, tommy gun 30/1.6 s). **Rifles are new: 5 chambers, 1.4 s reload** (Classes and Mechanics, please confirm).
- Tomes have no attack. They exist for implicits and caster mods.

---

## 3. Base types (82)

Grid is w×h on the 12×5 inventory (canon). Values: weapons show physical damage, attacks per second, base crit % and range (m); armour shows its fixed defences.

### Weapons

| id | Name | Class | Hands / slots | Grid | Drop lvl | Req | Phys | APS | Crit % | Range m | Implicit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `base_service_revolver` | .38 Service Revolver | revolver | 1H main/off | 2×2 | 1 | 11 DEX | 3–7 | 1.5 | 6.0 | 18 (6 ch) | (15-20)% increased Critical Strike Chance |
| `base_snub_nose_revolver` | Snub-Nose Revolver | revolver | 1H main/off | 2×2 | 5 | 23 DEX | 5–10 | 1.7 | 6.0 | 14 (6 ch) | 3% increased Movement Speed |
| `base_long_barrel_revolver` | Long-Barrel .45 | revolver | 1H main/off | 2×2 | 10 | 38 DEX | 10–20 | 1.35 | 7.0 | 22 (6 ch) | (20-25)% increased Projectile Speed |
| `base_coach_gun` | Double-Barrel Coach Gun | shotgun | 2H main | 1×4 | 2 | 8 DEX 8 STR | 8–18 | 0.9 | 5.0 | 9 (2 ch) | 20% chance to Knock Back on hit |
| `base_trench_shotgun` | Trench Pump Shotgun | shotgun | 2H main | 1×4 | 9 | 21 DEX 21 STR | 16–34 | 1.0 | 5.0 | 10 (2 ch) | (20-25)% increased Stagger |
| `base_drum_tommy_gun` | Drum-Fed Submachine Gun | tommy_gun | 2H main | 2×3 | 6 | 26 DEX | 3–7 | 3.2 | 4.0 | 15 (30 ch) | (10-14)% increased Projectile Damage |
| `base_trench_broom` | Trench Broom | tommy_gun | 2H main | 2×3 | 12 | 44 DEX | 5–11 | 3.4 | 4.0 | 16 (30 ch) | (15-20)% increased Reload Speed |
| `base_lever_rifle` | Lever-Action Rifle | rifle | 2H main | 1×4 | 3 | 17 DEX | 11–21 | 0.95 | 7.0 | 26 (5 ch) | 20% increased Projectile Speed |
| `base_bolt_rifle` | Bolt-Action Service Rifle | rifle | 2H main | 1×4 | 11 | 41 DEX | 22–40 | 0.85 | 8.0 | 30 (5 ch) | +(20-25)% to Critical Strike Multiplier |
| `base_brass_letter_opener` | Brass Letter Opener | ritual_dagger | 1H main | 1×3 | 1 | 7 DEX 7 INT | 2–6 | 1.5 | 7.0 | 1.6 | (25-30)% increased global Critical Strike Chance |
| `base_trench_knife` | Trench Knife | ritual_dagger | 1H main | 1×3 | 4 | 20 DEX | 4–10 | 1.55 | 6.5 | 1.6 | 10% chance to cause Bleeding on hit |
| `base_ritual_athame` | Ritual Athame | ritual_dagger | 1H main | 1×3 | 8 | 19 DEX 19 INT | 5–16 | 1.45 | 7.5 | 1.6 | (8-10)% chance to inflict Dread on hit |
| `base_ash_walking_cane` | Ash Walking Cane | walking_cane | 1H main | 1×3 | 1 | 7 INT 7 STR | 3–7 | 1.25 | 6.0 | 2.0 | (8-12)% increased Spell Damage |
| `base_sword_cane` | Sword-Cane | walking_cane | 1H main | 1×3 | 8 | 19 INT 19 DEX | 7–14 | 1.35 | 7.0 | 2.0 | (6-8)% increased Cast Speed |
| `base_brass_censer` | Brass Censer | sceptre | 1H main | 1×3 | 3 | 10 STR 10 INT | 5–9 | 1.2 | 6.0 | 1.9 | (10-12)% increased Elemental Damage |
| `base_coral_crozier` | Coral Crozier | sceptre | 1H main | 1×3 | 10 | 23 STR 23 INT | 10–18 | 1.25 | 6.0 | 2.0 | (12-16)% increased Eldritch Damage |
| `base_brass_knuckles` | Brass Knuckles | brass_knuckles | 1H main/off | 2×1 | 1 | 11 STR | 3–6 | 1.8 | 5.0 | 1.4 | 15% increased Stagger |
| `base_spiked_knuckle_duster` | Spiked Knuckle-Duster | brass_knuckles | 1H main/off | 2×1 | 8 | 19 STR 19 DEX | 6–13 | 1.8 | 5.5 | 1.4 | 15% chance to cause Bleeding on hit |
| `base_police_nightstick` | Police Nightstick | cudgel | 1H main | 1×3 | 1 | 11 STR | 4–9 | 1.35 | 5.0 | 1.8 | 20% increased Stagger |
| `base_cargo_hook` | Cargo Hook | cudgel | 1H main | 1×3 | 4 | 12 STR 12 DEX | 6–12 | 1.4 | 5.5 | 2.0 | Gain (2-3) Life per enemy hit |
| `base_railway_sledge` | Railway Sledge | maul | 2H main | 2×4 | 3 | 17 STR | 13–27 | 0.95 | 5.0 | 2.3 | 30% increased Stagger |
| `base_anchor_fluke_maul` | Anchor-Fluke Maul | maul | 2H main | 2×4 | 11 | 41 STR | 28–56 | 0.9 | 5.0 | 2.4 | (15-20)% increased Area of Effect |
| `base_cracked_grimoire` | Cracked Grimoire | tome | 1H main/off | 2×2 | 1 | 11 INT | spell | — | — | — | (10-14)% increased Spell Damage |
| `base_annotated_almanac` | Annotated Farmer's Almanac | tome | 1H main/off | 2×2 | 5 | 23 INT | spell | — | — | — | +(15-20) to maximum Will; (8-10)% increased Spell Damage |
| `base_unbound_codex` | Unbound Codex | tome | 1H main/off | 2×2 | 10 | 38 INT | spell | — | — | — | (18-24)% increased Eldritch Damage |

### Off-hands

| id | Name | Class | Slots | Grid | Drop lvl | Req | Defences | Implicit |
|---|---|---|---|---|---|---|---|---|
| `base_hurricane_lantern` | Hurricane Lantern | lantern | off_hand | 2×2 | 1 | 11 INT | ward 6 | 15% increased Light Radius |
| `base_bullseye_lantern` | Bullseye Lantern | lantern | off_hand | 2×2 | 8 | 32 INT | ward 23 | 10% increased Light Radius; (10-14)% increased Spell Damage |
| `base_hatch_cover` | Hatch-Cover Shield | hatch_shield | off_hand | 2×3 | 1 | 11 STR | armour 22 | 20% Chance to Block |
| `base_iron_banded_door` | Iron-Banded Door-Ward | hatch_shield | off_hand | 2×3 | 8 | 19 STR 19 INT | armour 45, ward 22 | 22% Chance to Block; +(8-10)% to Eldritch Resistance |
| `base_tin_reliquary` | Tin Reliquary | reliquary | off_hand | 1×2 | 2 | 8 STR 8 INT | armour 7, ward 4 | 10% increased Stagger; (6-8)% increased Spell Damage |
| `base_saints_reliquary` | Saint's-Finger Reliquary | reliquary | off_hand | 1×2 | 10 | 23 STR 23 INT | armour 23, ward 12 | (8-10)% reduced Sanity loss |
| `base_shell_bandolier` | Shell Bandolier | bandolier | off_hand | 1×3 | 1 | 11 DEX | — | Adds 1 to 3 Physical Damage to Firearm Attacks |
| `base_inscribed_bandolier` | Inscribed-Round Bandolier | bandolier | off_hand | 1×3 | 8 | 32 DEX | — | +1 Inscribed Round per reload |

### Armour

| id | Name | Class | Slots | Grid | Drop lvl | Req | Defences | Implicit |
|---|---|---|---|---|---|---|---|---|
| `base_battered_fedora` | Battered Fedora | head_armour | head | 2×2 | 1 | 11 DEX | evasion 16 | — |
| `base_brodie_helmet` | Brodie Helmet | head_armour | head | 2×2 | 1 | 11 STR | armour 16 | — |
| `base_mourning_veil` | Mourning Veil | head_armour | head | 2×2 | 1 | 11 INT | ward 8 | — |
| `base_bowler_hat` | Steel-Lined Bowler | head_armour | head | 2×2 | 5 | 14 STR 14 DEX | armour 22, evasion 22 | — |
| `base_salt_crusted_mitre` | Salt-Crusted Mitre | head_armour | head | 2×2 | 8 | 19 STR 19 INT | armour 32, ward 16 | 5% reduced Sanity loss |
| `base_leather_flying_cap` | Leather Flying Cap & Goggles | head_armour | head | 2×2 | 8 | 19 DEX 19 INT | evasion 32, ward 16 | 10% increased Light Radius |
| `base_brass_diving_helmet` | Brass Diving Helmet | head_armour | head | 2×2 | 11 | 41 STR | armour 76 | +(12-15)% to Cold Resistance; 20% reduced Dread duration on you |
| `base_dockers_pea_coat` | Docker's Pea Coat | body_armour | body | 2×3 | 1 | 11 STR | armour 32 | — |
| `base_army_trench_coat` | Army Trench Coat | body_armour | body | 2×3 | 1 | 11 DEX | evasion 32 | — |
| `base_tweed_jacket` | Tweed Jacket | body_armour | body | 2×3 | 1 | 11 INT | ward 16 | — |
| `base_oilskin_slicker` | Oilskin Slicker | body_armour | body | 2×3 | 4 | 12 STR 12 DEX | armour 37, evasion 37 | +(8-10)% to Cold Resistance |
| `base_clerical_vestments` | Clerical Vestments | body_armour | body | 2×3 | 7 | 17 STR 17 INT | armour 57, ward 29 | — |
| `base_three_piece_suit` | Three-Piece Suit | body_armour | body | 2×3 | 7 | 17 DEX 17 INT | evasion 57, ward 29 | — |
| `base_army_greatcoat` | Army Greatcoat | body_armour | body | 2×3 | 10 | 38 STR | armour 140 | — |
| `base_long_duster` | Long Duster | body_armour | body | 2×3 | 10 | 38 DEX | evasion 140 | — |
| `base_seance_robe` | Seance Robe | body_armour | body | 2×3 | 10 | 38 INT | ward 70 | +(6-8)% to Eldritch Resistance |
| `base_taped_wraps` | Taped Boxing Wraps | hands_armour | hands | 2×2 | 1 | 11 STR | armour 11 | Adds 1 to 2 Physical Damage to Attacks |
| `base_driving_gloves` | Driving Gloves | hands_armour | hands | 2×2 | 1 | 11 DEX | evasion 11 | — |
| `base_kid_gloves` | Kid-Leather Gloves | hands_armour | hands | 2×2 | 1 | 11 INT | ward 6 | — |
| `base_longshoreman_gloves` | Longshoreman's Gloves | hands_armour | hands | 2×2 | 6 | 16 STR 16 DEX | armour 18, evasion 18 | — |
| `base_embalmers_gloves` | Embalmer's Rubber Gloves | hands_armour | hands | 2×2 | 9 | 21 STR 21 INT | armour 25, ward 12 | — |
| `base_fingerless_gloves` | Fingerless Shooting Gloves | hands_armour | hands | 2×2 | 9 | 21 DEX 21 INT | evasion 25, ward 12 | (4-5)% increased Attack Speed |
| `base_hobnail_boots` | Hobnail Boots | feet_armour | feet | 2×2 | 1 | 11 STR | armour 13 | — |
| `base_army_boots` | Army Boots | feet_armour | feet | 2×2 | 1 | 11 DEX | evasion 13 | — |
| `base_worn_oxfords` | Worn Oxfords | feet_armour | feet | 2×2 | 1 | 11 INT | ward 6 | — |
| `base_rubber_galoshes` | Rubber Galoshes | feet_armour | feet | 2×2 | 5 | 14 STR 14 DEX | armour 18, evasion 18 | 50% reduced movement penalty from water |
| `base_fishermans_waders` | Fisherman's Waders | feet_armour | feet | 2×2 | 9 | 21 STR 21 INT | armour 28, ward 14 | Immune to movement penalty from water |
| `base_crepe_soled_shoes` | Crepe-Soled Shoes | feet_armour | feet | 2×2 | 9 | 21 DEX 21 INT | evasion 28, ward 14 | 5% increased Movement Speed |

### Belts, amulets, rings, charms

| id | Name | Class | Slots | Grid | Drop lvl | Req | Defences | Implicit |
|---|---|---|---|---|---|---|---|---|
| `base_satchel_strap` | Satchel Strap | belt | belt | 2×1 | 1 | — | — | +(10-15) to maximum Will |
| `base_cartridge_belt` | Cartridge Belt | belt | belt | 2×1 | 1 | — | — | (8-12)% increased Reload Speed |
| `base_leather_belt` | Heavy Leather Belt | belt | belt | 2×1 | 1 | — | — | +(12-18) to maximum Life |
| `base_tool_belt` | Chandler's Tool Belt | belt | belt | 2×1 | 8 | — | — | (15-20)% increased Tonic Charges gained |
| `base_silver_locket` | Silver Locket | amulet | amulet | 1×1 | 1 | — | — | +(10-15) to maximum Life |
| `base_scrimshaw_pendant` | Scrimshaw Pendant | amulet | amulet | 1×1 | 3 | — | — | +(10-14) to Strength |
| `base_compass_fob` | Compass Fob | amulet | amulet | 1×1 | 3 | — | — | +(10-14) to Dexterity |
| `base_jet_cameo` | Jet Cameo | amulet | amulet | 1×1 | 3 | — | — | +(10-14) to Intellect |
| `base_star_glass_pendant` | Star-Glass Pendant | amulet | amulet | 1×1 | 12 | — | — | (12-16)% increased Eldritch Damage |
| `base_iron_ring` | Iron Ring | ring | ring_l/ring_r | 1×1 | 1 | — | — | Adds 1 to 3 Physical Damage to Attacks |
| `base_coral_ring` | Coral Ring | ring | ring_l/ring_r | 1×1 | 1 | — | — | +(8-12) to maximum Life |
| `base_garnet_ring` | Garnet Ring | ring | ring_l/ring_r | 1×1 | 3 | — | — | +(12-16)% to Fire Resistance |
| `base_moonstone_ring` | Moonstone Ring | ring | ring_l/ring_r | 1×1 | 3 | — | — | +(12-16)% to Cold Resistance |
| `base_opal_ring` | Opal Ring | ring | ring_l/ring_r | 1×1 | 3 | — | — | +(12-16)% to Lightning Resistance |
| `base_jet_mourning_ring` | Jet Mourning Ring | ring | ring_l/ring_r | 1×1 | 7 | — | — | +(8-12)% to Eldritch Resistance |
| `base_st_brendan_medal` | St. Brendan Medal | charm | charm | 1×1 | 1 | — | — | 5% reduced Sanity loss |
| `base_rabbits_foot` | Rabbit's Foot | charm | charm | 1×1 | 1 | — | — | (10-12)% increased global Critical Strike Chance |
| `base_silver_dollar` | Silver Dollar | charm | charm | 1×1 | 2 | — | — | (6-8)% increased Rarity of Items found |
| `base_hag_stone` | Hag-Stone | charm | charm | 1×1 | 4 | — | — | (20-25)% reduced Dread duration on you |
| `base_pocket_watch` | Stopped Pocket Watch | charm | charm | 1×1 | 7 | — | — | (8-10)% increased Dodge Roll cooldown recovery |
| `base_tintype_photograph` | Tintype Photograph | charm | charm | 1×1 | 10 | — | — | Regenerate 6 Sanity per minute while Lucid |

## 4. Rarity, naming and identification

**Affix counts.**
- Magic items roll 1 affix 40% of the time and 2 affixes 60% of the time. They can have at most 1 prefix and 1 suffix.
- Rare items roll 3 / 4 / 5 / 6 affixes with weights 30 / 35 / 23 / 12. They can have at most 3 prefixes and 3 suffixes.
- For each affix, pick prefix or suffix at random among the types with free capacity. If that pool is empty for the base, try the other type. If both are empty, stop.

**Choosing an affix and its tier.**
1. Pick among eligible affixes by `weight`. An affix is eligible if it matches a tag, its group is not already on the item, and at least one of its tiers has `ilvl <=` the item level.
2. Pick a tier among the unlocked ones using `tier_weights` (T1 35, T2 55, T3 75, T4 90, T5 100).
3. Roll each stat uniformly within the tier's range, then apply multipliers. `two_hand_multiplier` (×1.7) applies to flat added damage on 2H weapons. `slot_multiplier` (×1.5) applies to flat defences on body armour and shields. `class_multiplier` makes Extended give ×5 chambers on tommy guns.

**Names.**
- Magic items are named `<Prefix> <Base> <Suffix>`, for example *Riveted Police Nightstick of the Butcher*.
- Rare items are named `<first> <second>` from two lists in `items.json → rare_names`. The first list has 40 period and occult words (Brine, Gallows, Tallow, Vesper, Sexton's, Gaslight, Bootleg, Undertow…). The second list depends on the item class: weapon, firearm, tome, armour, off-hand, jewellery or charm (Verdict, Report, Palimpsest, Cerement, Beacon, Tether, Omen…). The base name shows on the second line. Reroll if the two words repeat or the pair matches a unique's name.
- Unique items use the Lore agent's names. The `name_placeholder` values here are stand-ins.

**Identification: KEPT, in a light form.**
- Only **rare and unique** items drop unidentified. Their label reads "Unexamined <Base>" in the rarity colour, and the item level and implicits stay visible. Common and magic items drop identified, so there's no busywork on the 90% of drops that are trash.
- Two ways to identify:
  - **Jeweller's Loupe** (a common reagent; about 24 drop per run against about 27 rares and uniques).
  - **Ozias Pell's "Examine All"** at $2 + ilvl per item. This matches his NPC text: a loupe and a pinch of salt.
- **Identifying a unique costs 3 Sanity.** You understand what it is, and the knowledge costs you.
- You can't equip an unidentified item. Unidentified items sell for half.
- Why keep it: the master prompt asks for "a vendor who buys, sells and identifies", and the unidentified-unique beam followed by the reveal is a strong moment. Why light: the act is short, so ID never gates more than a click.

---

## 5. Affix pools

Ranges are listed from **T5 (lowest) → T1 (best)**. The ilvl gates follow the same order. "×1.7 2H" means flat damage is multiplied on two-handed weapons. Prefixes and suffixes with ⚝ are Eldritch- or sanity-themed.

### Prefixes (38)

| id | Name | Text | Allowed tags | Weight | ilvl gates | Values T5→T1 | Notes |
|---|---|---|---|---|---|---|---|
| `affix_local_phys_pct` | Honed | {0}% increased Physical Damage | attack_weapon | 1000 | 1/4/8/12/15 | 15–24 / 25–39 / 40–59 / 60–79 / 80–99 | local |
| `affix_local_added_phys` | Riveted | Adds {0} to {1} Physical Damage | attack_weapon | 900 | 1/4/8/12/15 | (1–2)–(3–4) / (2–3)–(5–7) / (4–5)–(8–10) / (5–7)–(11–14) / (7–9)–(15–19) | local, ×1.7 2H |
| `affix_local_added_fire` | Kerosene | Adds {0} to {1} Fire Damage | attack_weapon | 700 | 1/4/8/12/15 | (1–2)–(3–5) / (2–4)–(6–8) / (4–6)–(9–12) / (6–8)–(13–17) / (8–11)–(18–23) | local, ×1.7 2H |
| `affix_local_added_cold` | Nor'easter | Adds {0} to {1} Cold Damage | attack_weapon | 700 | 1/4/8/12/15 | (1–2)–(3–4) / (2–3)–(5–8) / (4–5)–(9–11) / (5–7)–(12–16) / (7–10)–(17–22) | local, ×1.7 2H |
| `affix_local_added_lightning` | Dynamo | Adds {0} to {1} Lightning Damage | attack_weapon | 700 | 1/4/8/12/15 | (1)–(4–6) / (1–2)–(8–11) / (1–3)–(13–17) / (2–4)–(19–24) / (2–5)–(26–32) | local, ×1.7 2H |
| `affix_local_added_eldritch` | Hue-Touched ⚝ | Adds {0} to {1} Eldritch Damage | attack_weapon | 250 | 3/7/11/15 | (2–3)–(5–7) / (4–6)–(9–12) / (6–9)–(14–18) / (9–12)–(20–26) | local, ×1.7 2H |
| `affix_spell_damage_pct` | Scholar's | {0}% increased Spell Damage | caster | 1000 | 1/4/8/12/15 | 8–12 / 13–19 / 20–29 / 30–39 / 40–49 |  |
| `affix_added_fire_spell` | Brimstone | Adds {0} to {1} Fire Damage to Spells | caster | 600 | 1/4/8/12/15 | (1–2)–(3–4) / (2–3)–(5–7) / (3–5)–(8–11) / (5–7)–(12–15) / (7–9)–(16–20) |  |
| `affix_added_cold_spell` | Rime-Written | Adds {0} to {1} Cold Damage to Spells | caster | 600 | 1/4/8/12/15 | (1–2)–(3–4) / (2–3)–(5–7) / (3–5)–(8–11) / (5–7)–(12–15) / (7–9)–(16–20) |  |
| `affix_added_lightning_spell` | Galvanic | Adds {0} to {1} Lightning Damage to Spells | caster | 600 | 1/4/8/12/15 | (1)–(4–6) / (1–2)–(7–10) / (1–3)–(12–16) / (2–4)–(17–22) / (2–5)–(24–29) |  |
| `affix_added_eldritch_spell` | Starlit ⚝ | Adds {0} to {1} Eldritch Damage to Spells | caster | 250 | 3/7/11/15 | (2–3)–(4–6) / (3–5)–(8–10) / (5–7)–(12–15) / (7–10)–(17–21) |  |
| `affix_elemental_damage_pct` | Alchemist's | {0}% increased Elemental Damage | weapon, amulet, ring, bandolier, charm | 500 | 1/4/8/12/15 | 6–10 / 11–15 / 16–22 / 23–29 / 30–36 |  |
| `affix_eldritch_damage_pct` | Abyssal ⚝ | {0}% increased Eldritch Damage | caster, amulet, ring, charm | 300 | 3/7/11/15 | 8–12 / 13–18 / 19–25 / 26–32 |  |
| `affix_local_phys_stagger` | Weighted | {0}% increased Physical Damage / {1}% increased Stagger | attack_weapon | 500 | 1/4/8/12/15 | 6–10 & 6–10 / 11–15 & 11–15 / 16–22 & 16–20 / 23–29 & 21–25 / 30–36 & 26–30 | local |
| `affix_area_of_effect` | Sweeping | {0}% increased Area of Effect | maul, cudgel, sceptre, amulet, reliquary, tome, hands | 400 | 1/4/8/12/15 | 5–7 / 8–10 / 11–13 / 14–16 / 17–20 |  |
| `affix_minion_damage_pct` | Conjurer's | Minions deal {0}% increased Damage | tome, lantern, head, amulet | 400 | 1/4/8/12/15 | 8–12 / 13–19 / 20–27 / 28–35 / 36–44 |  |
| `affix_minion_life_pct` | Shepherd's | Minions have {0}% increased maximum Life | tome, lantern, body, amulet | 400 | 1/4/8/12/15 | 8–12 / 13–18 / 19–25 / 26–32 / 33–40 |  |
| `affix_added_phys_attacks` | Barbed | Adds {0} to {1} Physical Damage to Attacks | ring, hands, amulet, bandolier | 500 | 1/4/8/12/15 | (1)–(2–3) / (1–2)–(3–4) / (2–3)–(5–6) / (3–4)–(7–8) / (4–5)–(9–11) |  |
| `affix_projectile_damage_pct` | Ballistic | {0}% increased Projectile Damage | bandolier, amulet, firearm | 500 | 1/4/8/12/15 | 6–10 / 11–16 / 17–23 / 24–30 / 31–38 |  |
| `affix_max_life` | Stout | +{0} to maximum Life | armour_piece, belt, ring, amulet, shield, reliquary, bandolier, charm | 1000 | 1/4/8/12/15 | 8–14 / 15–24 / 25–39 / 40–54 / 55–69 |  |
| `affix_max_will` | Lettered | +{0} to maximum Will | head, hands, ring, amulet, tome, lantern, belt, reliquary | 800 | 1/4/8/12/15 | 6–10 / 11–17 / 18–26 / 27–35 / 36–45 |  |
| `affix_local_armour` | Iron-Clad | +{0} to Armour | def_ar | 800 | 1/4/8/12/15 | 6–12 / 13–25 / 26–45 / 46–70 / 71–100 | local, ×1.5 body/1.5 shield |
| `affix_local_armour_pct` | Plated | {0}% increased Armour | def_ar | 700 | 1/4/8/12/15 | 15–26 / 27–42 / 43–60 / 61–80 / 81–100 | local |
| `affix_local_evasion` | Nimble | +{0} to Evasion Rating | def_ev | 800 | 1/4/8/12/15 | 6–12 / 13–25 / 26–45 / 46–70 / 71–100 | local, ×1.5 body |
| `affix_local_evasion_pct` | Shadowed | {0}% increased Evasion Rating | def_ev | 700 | 1/4/8/12/15 | 15–26 / 27–42 / 43–60 / 61–80 / 81–100 | local |
| `affix_local_ward` | Warded | +{0} to maximum Ward | def_ward | 800 | 1/4/8/12/15 | 3–6 / 7–12 / 13–20 / 21–30 / 31–42 | local, ×1.5 body |
| `affix_local_ward_pct` | Hallowed | {0}% increased maximum Ward | def_ward | 700 | 1/4/8/12/15 | 15–26 / 27–42 / 43–60 / 61–80 / 81–100 | local |
| `affix_local_def_life` | Reinforced | {0}% increased Defences / +{1} to maximum Life | def_ar, def_ev, def_ward | 500 | 1/4/8/12/15 | 6–13 & 5–8 / 14–20 & 9–13 / 21–28 & 14–19 / 29–35 & 20–25 / 36–42 & 26–32 | local |
| `affix_movement_speed` | Fleet | {0}% increased Movement Speed | feet | 600 | 1/4/8/12/15 | 8–10 / 11–14 / 15–19 / 20–24 / 25–30 |  |
| `affix_life_on_hit` | Leech-Kissed | Gain {0} Life per enemy hit with Attacks | attack_weapon, ring, hands | 400 | 1/4/8/12/15 | 1 / 2 / 3 / 4–5 / 6–7 |  |
| `affix_local_chambers` | Extended | +{0} Chambers | firearm | 400 | 5/12 | 1 / 2 | local, ×5 tommy gun |
| `affix_ailment_damage_pct` | Festering | {0}% increased Damage with Ailments | weapon, amulet, ring | 400 | 1/4/8/12/15 | 8–12 / 13–18 / 19–25 / 26–32 / 33–40 |  |
| `affix_physical_damage_pct` | Brutal | {0}% increased Physical Damage | belt, amulet, ring, charm | 500 | 1/4/8/12/15 | 5–8 / 9–12 / 13–16 / 17–20 / 21–25 |  |
| `affix_global_armour` | Girded | +{0} to Armour | belt, amulet | 500 | 1/4/8/12/15 | 10–20 / 21–40 / 41–65 / 66–90 / 91–120 |  |
| `affix_insight_damage` | Unhinged ⚝ | {0}% increased Damage while Fractured or Mad | weapon, amulet, ring, head, charm | 300 | 6/10/14 | 15–22 / 23–32 / 33–42 |  |
| `affix_damage_per_missing_sanity` | Dreaming ⚝ | {0}% increased Damage per 10 Sanity missing | tome, lantern, amulet, charm, sceptre, walking_cane | 200 | 8/12/15 | 1 / 2 / 3 |  |
| `affix_phys_to_eldritch` | Hue-Bled ⚝ | {0}% of Physical Damage from this weapon converted to Eldritch Damage | attack_weapon | 200 | 10/13/15 | 15–20 / 21–27 / 28–35 | local |
| `affix_dread_effect_pct` | Nightmare's ⚝ | {0}% increased Effect of Dread you inflict | caster, attack_weapon, amulet | 250 | 5/10/15 | 10–15 / 16–22 / 23–30 |  |

### Suffixes (39)

| id | Name | Text | Allowed tags | Weight | ilvl gates | Values T5→T1 | Notes |
|---|---|---|---|---|---|---|---|
| `affix_str` | of the Stevedore | +{0} to Strength | weapon, armour_piece, belt, ring, amulet, off_hand, charm | 1000 | 1/4/8/12/15 | 5–8 / 9–12 / 13–17 / 18–22 / 23–28 |  |
| `affix_dex` | of the Pickpocket | +{0} to Dexterity | weapon, armour_piece, belt, ring, amulet, off_hand, charm | 1000 | 1/4/8/12/15 | 5–8 / 9–12 / 13–17 / 18–22 / 23–28 |  |
| `affix_int` | of the Archivist | +{0} to Intellect | weapon, armour_piece, belt, ring, amulet, off_hand, charm | 1000 | 1/4/8/12/15 | 5–8 / 9–12 / 13–17 / 18–22 / 23–28 |  |
| `affix_all_attributes` | of the Polymath | +{0} to all Attributes | amulet, charm | 300 | 1/4/8/12/15 | 2–4 / 5–7 / 8–10 / 11–13 / 14–16 | same roll to all |
| `affix_fire_res` | of the Stoker | +{0}% to Fire Resistance | armour_piece, belt, ring, amulet, off_hand, charm | 1000 | 1/4/8/12/15 | 6–11 / 12–17 / 18–23 / 24–29 / 30–35 |  |
| `affix_cold_res` | of the Trawlerman | +{0}% to Cold Resistance | armour_piece, belt, ring, amulet, off_hand, charm | 1000 | 1/4/8/12/15 | 6–11 / 12–17 / 18–23 / 24–29 / 30–35 |  |
| `affix_lightning_res` | of the Lineman | +{0}% to Lightning Resistance | armour_piece, belt, ring, amulet, off_hand, charm | 1000 | 1/4/8/12/15 | 6–11 / 12–17 / 18–23 / 24–29 / 30–35 |  |
| `affix_eldritch_res` | of the Unbeliever | +{0}% to Eldritch Resistance | armour_piece, belt, ring, amulet, off_hand, charm | 400 | 3/7/11/15 | 5–9 / 10–14 / 15–19 / 20–24 |  |
| `affix_all_ele_res` | of the Lighthouse | +{0}% to all Elemental Resistances | ring, amulet, charm, shield | 300 | 1/4/8/12/15 | 3–5 / 6–8 / 9–11 / 12–14 / 15–17 |  |
| `affix_local_attack_speed` | of the Quick-Draw | {0}% increased Attack Speed | attack_weapon | 800 | 1/4/8/12/15 | 5–7 / 8–10 / 11–13 / 14–16 / 17–20 | local |
| `affix_attack_speed` | of the Bootlegger | {0}% increased Attack Speed | hands, ring, bandolier, amulet | 400 | 1/4/8/12/15 | 3–4 / 5–6 / 7–8 / 9–10 / 11–13 |  |
| `affix_cast_speed` | of the Recitation | {0}% increased Cast Speed | caster, amulet, ring | 700 | 1/4/8/12/15 | 5–7 / 8–10 / 11–13 / 14–16 / 17–20 |  |
| `affix_local_crit_chance` | of Ruin | {0}% increased Critical Strike Chance | attack_weapon | 700 | 1/4/8/12/15 | 10–14 / 15–19 / 20–24 / 25–29 / 30–35 | local |
| `affix_spell_crit_chance` | of Revelation | {0}% increased Critical Strike Chance for Spells | caster | 600 | 1/4/8/12/15 | 15–24 / 25–34 / 35–49 / 50–64 / 65–80 |  |
| `affix_crit_multi` | of the Undertaker | +{0}% to Critical Strike Multiplier | weapon, amulet | 500 | 1/4/8/12/15 | 8–12 / 13–17 / 18–22 / 23–27 / 28–33 |  |
| `affix_life_regen` | of the Convalescent | Regenerate {0} Life per second | body, belt, head, ring, amulet, shield | 600 | 1/4/8/12/15 | 0.5–1.0 / 1.1–2.0 / 2.1–3.5 / 3.6–5.0 / 5.1–7.0 |  |
| `affix_will_regen_pct` | of the Contemplative | {0}% increased Will Regeneration Rate | tome, lantern, ring, amulet, head, reliquary | 600 | 1/4/8/12/15 | 10–19 / 20–29 / 30–39 / 40–49 / 50–60 |  |
| `affix_life_on_kill` | of the Butcher | Gain {0} Life per enemy killed | weapon, hands, ring | 500 | 1/4/8/12/15 | 2–3 / 4–5 / 6–8 / 9–11 / 12–15 |  |
| `affix_will_on_kill` | of the Inkwell | Gain {0} Will per enemy killed | weapon, hands, ring | 500 | 1/4/8/12/15 | 1–2 / 2–3 / 3–4 / 4–5 / 5–7 |  |
| `affix_bleed_chance` | of the Gutter | {0}% chance to cause Bleeding on hit | melee, shotgun | 500 | 1/4/8/12/15 | 5–8 / 9–12 / 13–16 / 17–20 / 21–25 |  |
| `affix_burn_chance` | of Kindling | {0}% chance to Burn on hit | weapon, caster | 400 | 1/4/8/12/15 | 5–8 / 9–12 / 13–16 / 17–20 / 21–25 |  |
| `affix_freeze_buildup` | of the Ice-House | {0}% increased Freeze Buildup | weapon, caster | 400 | 1/4/8/12/15 | 10–15 / 16–22 / 23–30 / 31–38 / 39–45 |  |
| `affix_shock_chance` | of the Power-Line | {0}% chance to Shock on hit | weapon, caster | 400 | 1/4/8/12/15 | 5–8 / 9–12 / 13–16 / 17–20 / 21–25 |  |
| `affix_stagger_pct` | of the Longshoreman | {0}% increased Stagger | cudgel, maul, brass_knuckles, shield, hands, sceptre, reliquary, shotgun | 500 | 1/4/8/12/15 | 10–15 / 16–22 / 23–30 / 31–38 / 39–45 |  |
| `affix_dodge_cd` | of the Escape Artist | {0}% increased Dodge Roll cooldown recovery | feet, belt, charm | 350 | 3/8/13 | 5–8 / 9–12 / 13–16 |  |
| `affix_tonic_charges` | of the Apothecary | {0}% increased Tonic Charges gained | belt | 600 | 1/4/8/12/15 | 10–15 / 16–22 / 23–30 / 31–38 / 39–45 |  |
| `affix_tonic_effect` | of the Patent Medicine | {0}% increased Tonic recovery | belt, amulet | 400 | 1/4/8/12/15 | 5–8 / 9–12 / 13–16 / 17–20 / 21–25 |  |
| `affix_reload_speed` | of the Speed-Loader | {0}% increased Reload Speed | firearm, bandolier, hands, belt | 500 | 1/4/8/12/15 | 8–12 / 13–17 / 18–23 / 24–29 / 30–36 |  |
| `affix_projectile_speed` | of the Rifled Barrel | {0}% increased Projectile Speed | bandolier, firearm | 400 | 1/4/8/12/15 | 10–15 / 16–22 / 23–30 / 31–38 / 39–45 |  |
| `affix_pierce_chance` | of the Armour-Piercer | Projectiles have {0}% chance to Pierce | bandolier, rifle, revolver | 350 | 4/8/12/15 | 8–12 / 13–18 / 19–25 / 26–32 |  |
| `affix_light_radius` | of the Lantern-Bearer | {0}% increased Light Radius | lantern, head, amulet, charm | 400 | 1/4/8/12/15 | 8–10 / 11–13 / 14–16 / 17–20 / 21–25 |  |
| `affix_block_chance` | of the Bulwark | +{0}% Chance to Block | shield | 600 | 1/4/8/12/15 | 2–3 / 4–5 / 6–7 / 8–9 / 10–12 | local |
| `affix_item_rarity` | of the Grave-Robber | {0}% increased Rarity of Items found | head, ring, amulet, charm, feet | 400 | 1/4/8/12/15 | 6–9 / 10–13 / 14–17 / 18–21 / 22–26 |  |
| `affix_fervour_gain` | of Fervour | {0}% increased Fervour gained | brass_knuckles, cudgel, maul, reliquary, amulet, hands | 300 | 2/7/12 | 8–12 / 13–18 / 19–25 |  |
| `affix_sanity_on_kill` | of Steady Nerves ⚝ | {0}% chance to recover 1 Sanity when you kill an enemy | weapon, ring, amulet, charm | 350 | 2/6/10/14 | 5–8 / 9–12 / 13–16 / 17–20 |  |
| `affix_sanity_loss_reduced` | of the Skeptic ⚝ | {0}% reduced Sanity loss | head, body, amulet, charm, reliquary | 500 | 1/5/10/15 | 4–6 / 7–9 / 10–12 / 13–15 |  |
| `affix_dread_duration_self` | of the Lamplighter ⚝ | {0}% reduced Dread duration on you | head, feet, charm, shield, body, lantern | 400 | 1/4/8/12/15 | 10–15 / 16–22 / 23–30 / 31–38 / 39–45 |  |
| `affix_unseen_damage` | of the Unseen Hunt ⚝ | {0}% increased Damage against Unseen enemies | weapon, amulet, charm, ring | 250 | 6/10/14 | 15–22 / 23–32 / 33–45 |  |
| `affix_res_while_lucid` | of Sound Mind ⚝ | +{0}% to all Resistances while Lucid | body, shield, amulet, charm, head | 300 | 4/9/14 | 5–7 / 8–10 / 11–14 |  |

Tier weights: T1 35, T2 55, T3 75, T4 90, T5 100. So at ilvl 15 a 5-tier affix is T1 about 10% of the time; at ilvl 8, T3 is the best and most likely.

---

## 6. Uniques (12)

Names are placeholders, and the Lore agent's names and flavour text will be merged in. Each unique has fixed mods (rolled within ranges, like a PoE unique) and one or more `effects` with machine `effect_id` and `params` (see `items.json`). "World" means it can drop from any monster or chest at or above its drop level.

| id | Placeholder name | Base | Drop lvl | Source (weight) | Mods | Effects | Build it enables |
|---|---|---|---|---|---|---|---|
| `uniq_last_six` | **The Last Six** | .38 Service Revolver | 4 | world (100); miniboss_z03 | (60-80)% increased Physical Damage; (8-12)% increased Attack Speed; +(10-15) to Dexterity | Every 6th shot fired with this weapon is a Hue Round: converted to Eldritch Damage, always Critically Strikes and Pierces all enemies. Firing a Hue Round costs 2 Sanity. | Gunfighter: turns the 6-chamber cylinder into a rhythm; the 6th round is the payload. Pushes the player toward lower sanity on purpose. |
| `uniq_bootleggers_requiem` | **The Bootlegger's Requiem** | Drum-Fed Submachine Gun | 7 | world (70); elite_z04 | Adds 2 to 5-7 Physical Damage; You take 10% increased Damage; +20 Chambers | Each hit grants 2% increased Attack Speed and 1% increased Movement Speed for 2 s, up to 15 stacks. While at 15 stacks, hits inflict Dread. Dodge Rolling removes all stacks. | Hold-to-fire spray build that rewards standing your ground instead of rolling: a deliberate tension with the dodge. |
| `uniq_gravediggers_coach_gun` | **Gravedigger's Coach Gun** | Double-Barrel Coach Gun | 3 | world (100); miniboss_z03 | Adds 4 to 9-12 Fire Damage; (25-35)% increased Stagger; Gain (4-6) Life per enemy killed | Enemies killed by this weapon burst, dealing 10% of their maximum Life as Fire Damage to enemies within 3 m. | Pack-clearing chain reactions. Strong in the Saltworks swarms; a reason a Zealot or Scholar might pick up a shotgun. |
| `uniq_marginalia` | **Marginalia** | Annotated Farmer's Almanac | 6 | world (80); boss_tide_bishop | (30-40)% increased Spell Damage; +(15-20) to Intellect; +(20-30) to maximum Will | Spells deal 1% more Damage per Sanity missing (up to 75%). You cannot recover Sanity from Tonics. | Occult Scholar 'drown in it' build: live at Mad without the Laudanum safety valve; recover only at havens or via kill effects. |
| `uniq_keepers_lamp` | **The Keeper's Lamp** | Hurricane Lantern | 5 | world (30); z02b_lighthouse_keeper_event | (30-40)% increased Light Radius; +(15-25) to maximum Ward; +(15-20)% to Fire Resistance | Enemies inside your Light Radius take 12% increased Damage. Your Sanity cannot fall below 25. You cannot become Mad. Unseen enemies never appear for you. | The 'stay Lucid' counter-build: safety and light at the cost of Mad-tier power and Unseen loot. |
| `uniq_witch_house_athame` | **The Witch-House Athame** | Ritual Athame | 8 | world (70); elite_z04 | Adds 4 to 9-12 Eldritch Damage to Spells; (10-15)% increased Cast Speed | Dread you inflict deals 20 Eldritch Damage per second (scales with Spell Damage). Killing an enemy afflicted by your Dread restores 2 Sanity and 5 Will. | Eldritch damage-over-time with sanity sustain: lets a Scholar spend sanity freely and earn it back from kills. |
| `uniq_bare_knuckle_saint` | **The Bare-Knuckle Saint** | Brass Knuckles | 4 | world (100) | +(12-18) to Strength; (25-35)% increased Armour; +(20-30) to maximum Life | Attacks with this weapon gain 1 to 2 added Physical Damage per 40 Armour you have (up to 30 to 60). | Zealot tank build: stack armour, punch with it. Works in either hand. |
| `uniq_harbourmasters_hook` | **The Harbourmaster's Hook** | Cargo Hook | 5 | world (80); elite_z04 | (50-70)% increased Physical Damage; +(10-15) to Strength; (30-40)% increased Stagger | Melee hits pull enemies up to 2 m towards you (not bosses or heavy enemies). Hits against Staggered enemies deal 40% more Damage. | Zealot crowd-gathering; pairs with slams and Testify. |
| `uniq_drowned_mans_slicker` | **The Drowned Man's Slicker** | Oilskin Slicker | 4 | world (100); miniboss_z03 | (40-60)% increased Armour and Evasion; +(30-45) to maximum Life; +(20-30)% to Cold Resistance | While standing in water: regenerate 2% of maximum Life and 0.5 Sanity per second, and ignore movement penalties from water. You take 25% increased Lightning Damage while standing in water. | Turns the flooded Saltworks and Star-Cistern into home ground; a positioning build for any class. |
| `uniq_crown_of_wrong_stars` | **Crown of Wrong Stars** | Salt-Crusted Mitre | 12 | boss only; boss_tide_bishop | (60-80)% increased maximum Ward; +(15-25) to Intellect; (20-30)% increased Damage while Fractured or Mad | Unseen enemies appear for you as though your Sanity were one threshold lower. Unseen enemies you kill drop items with 50% increased Rarity. You take 20% increased Sanity loss. | Boss-exclusive (the Tide-Bishop). A loot-hunter helm for the post-boss replay: invite the Unseen in. |
| `uniq_drowned_brides_band` | **The Drowned Bride's Band** | Jet Mourning Ring | 9 | world (60); boss_tide_bishop | +(25-35) to maximum Will; (30-40)% increased Will Regeneration Rate; -10% to Eldritch Resistance | Sanity loss from Eldritch Hits is taken from Will instead, at 3 Will per 1 Sanity. If you lack the Will, the rest is taken from Sanity. | Mind-over-madness: turns a big Will pool into a sanity buffer. Scholar defence; odd but strong for Zealot hybrids. |
| `uniq_ferrymans_dollar` | **The Ferryman's Dollar** | Silver Dollar | 2 | world (120) | (15-25)% increased Rarity of Items found; +(5-8)% to all Elemental Resistances | When you would suffer a Breakdown, your Sanity is set to 30 instead. 180 s cooldown. | The safety net that lets any build flirt with Mad. Common-ish so most players see one unique early. |

---

## 7. Reagents (crafting currency)

All reagents are 1×1 and stackable. To use one, right-click it, then click the target item. The UI greys out items the reagent can't be used on. A **Hue-Touched** item refuses every reagent except the Loupe.

| id | Name | Exact rule | Valid targets | Drop weight | Min ilvl | Stack | Vendor buys at | Vendor sells at |
|---|---|---|---|---|---|---|---|---|
| `reag_loupe` | **Jeweller's Loupe** | Identifies an item. | unidentified | 400 | 1 | 40 | $1 | $5 |
| `reag_quickening_ink` | **Quickening Ink** | Turns a common item into a magic item with 1-2 random affixes. | common | 250 | 1 | 20 | $3 | $15 |
| `reag_brine_wash` | **Brine Wash** | Removes all affixes; the item becomes common. Implicits are kept. | magic, rare | 110 | 1 | 20 | $4 | $20 |
| `reag_witch_glass` | **Witch-Glass** | Rerolls all affixes on a magic or rare item. Rarity is kept; rare affix count rerolls (3-6). | magic, rare | 120 | 2 | 20 | $9 | $45 |
| `reag_salt_of_unmaking` | **Salt of Unmaking** | Removes one random affix from a magic or rare item. Rarity is kept, even at 0 affixes. | magic, rare | 80 | 3 | 20 | $8 | not sold |
| `reag_star_metal_filings` | **Star-Metal Filings** | Upgrades a magic item to rare, keeping its affixes and adding random affixes until it has at least 3 (always adds at least 1). | magic | 60 | 3 | 20 | $12 | not sold |
| `reag_drowned_pearl` | **Drowned Pearl** | Adds one random affix to a rare item with fewer than 6 affixes. | rare | 18 | 7 | 10 | $30 | not sold |
| `reag_hue_shard` | **Shard of the Hue** | Touch an item with the Hue. Unpredictable. The item can never be altered again. The item becomes Hue-Touched: it can no longer be modified by any reagent except the Loupe. Using a Shard costs 5 Sanity. | common, magic, rare, unique | 12 (×5 from Unseen) | 6 | 10 | $25 | not sold |

**Edge cases.**
- *Witch-Glass* on a magic item rerolls 1–2 affixes; on a rare it rerolls the count (3–6). It uses the item's own ilvl.
- *Salt of Unmaking* may leave a rare item with 0 affixes. It stays rare, and a Pearl, Witch-Glass or Filings can still be used on it.
- *Star-Metal Filings* on a 1-affix magic item gives a 3-affix rare. On a 2-affix magic item it gives a 3-affix rare.
- *Drowned Pearl* never exceeds 3 prefixes or 3 suffixes. If the eligible pool is empty the Pearl isn't consumed.
- *Brine Wash* keeps implicits and item level.
- *Shard of the Hue* rolls one outcome (weights 30/25/20/25):
  - **Hue implicit:** the implicit is replaced by one of 6 Hue implicits (Eldritch res, damage while Fractured, sanity on kill, damage vs Unseen, Eldritch damage, rarity).
  - **Reforge:** the item becomes a rare with 4–6 affixes, at least one of them Eldritch-tagged. A unique gets a Hue implicit instead.
  - **Ascend:** one affix rises one tier, ignoring ilvl. This is the only way to see a "T0" before Act II.
  - **Nothing.**
  - Whatever the outcome, the item becomes Hue-Touched (its name plate shimmers with the Hue) and the player loses 5 Sanity.

The vendor sells only the Loupe, Ink, Brine Wash and Witch-Glass (3 per refresh). Filings, Salt, Pearl and Shard are drop-only, so they stay exciting to find. The sell price is about 20% of the buy price.

---

## 8. Tonics

Slot count, charge gains and refill rules follow mechanics.json `tonics`:
- **2 tonic slots** (keys 1, 2).
- Charges per kill: normal 1, magic 2, rare 4, unique 8, boss 0. Unseen kills give +2. A boss phase change gives +10.
- Tonics refill at safe havens and on respawn.
- The 2-slot limit makes the choice matter: most players run Restorative + Laudanum, and Scholars may swap the Laudanum for Smelling Salts.

| id | Name | Kind | Drop lvl | Recovers | Duration | Max / per use | Notes |
|---|---|---|---|---|---|---|---|
| `base_tonic_restorative_small` | Restorative Tonic (Vial) | life | 1 | life_pct_of_max 30, sanity_instant 3 | 1.5 s | 30 / 10 |  |
| `base_tonic_restorative_medium` | Restorative Tonic (Bottle) | life | 5 | life_pct_of_max 35, sanity_instant 3 | 1.5 s | 30 / 10 |  |
| `base_tonic_restorative_large` | Restorative Tonic (Apothecary Bottle) | life | 10 | life_pct_of_max 40, sanity_instant 3 | 1.5 s | 35 / 10 |  |
| `base_tonic_smelling_salts` | Smelling Salts | will | 1 | will_pct_of_max 40 | 2.0 s | 30 / 10 |  |
| `base_tonic_smelling_salts_strong` | Ammoniac Smelling Salts | will | 7 | will_pct_of_max 55 | 2.0 s | 32 / 10 |  |
| `base_tonic_laudanum` | Laudanum | sanity | 3 | sanity 20, will_pct_of_max 20 | 3.0 s | 40 / 20 | -10% Attack and Cast Speed for 5 s (drowsy) |
| `base_tonic_laudanum_strong` | Black-Drop Laudanum | sanity | 9 | sanity 26, will_pct_of_max 20 | 3.0 s | 45 / 20 | -10% Attack and Cast Speed for 5 s (drowsy) |
| `base_tonic_doctors_elixir` | Doctor's Elixir | hybrid | 4 | life_pct_of_max 20, will_pct_of_max 20 | 2.0 s | 30 / 12 |  |
| `base_tonic_doctors_elixir_strong` | Doctor's Elixir (Double Strength) | hybrid | 10 | life_pct_of_max 26, will_pct_of_max 26 | 2.0 s | 32 / 12 |  |

**Rules.**
- Tonics are common or magic only. A magic tonic has at most 1 prefix and 1 suffix. They are 1×2 in the grid.
- Life tonics restore 3 Sanity instantly (mechanics `life_tonic_instant`).
- Laudanum adds a *drowsy* side effect: −10% attack and cast speed for 5 s, so it is never a free top-up.
- Tonic drops are a separate pull (§9). Choose a tonic base with drop_level ≤ ilvl, weighted equally. Tonics are magic 25% of the time.

**Tonic affixes:**

| id | Name | Type | Effect | Min ilvl | Range |
|---|---|---|---|---|---|
| `affix_tonic_concentrated` | Concentrated | prefix | X% increased amount recovered | 1 | 20–40 |
| `affix_tonic_bonded` | Bottled-in-Bond | prefix | +X to maximum Charges | 1 | 10–20 |
| `affix_tonic_quick` | Quick-Acting | prefix | X% faster recovery (same total) | 3 | 40–70 |
| `affix_tonic_frugal` | Watered | prefix | X% reduced Charges used | 5 | 15–25 |
| `affix_tonic_stanching` | of Stanching | suffix | Removes Bleeding on use; immune to Bleeding during effect | 2 | 1–1 |
| `affix_tonic_warming` | of Warming | suffix | Removes Chill and Freeze on use; immune during effect | 4 | 1–1 |
| `affix_tonic_clarity` | of Clarity | suffix | Removes Dread on use; immune to Dread during effect | 6 | 1–1 |
| `affix_tonic_second_wind` | of the Second Wind | suffix | X% increased Movement Speed during effect | 3 | 8–14 |
| `affix_tonic_iron_lungs` | of Iron Lungs | suffix | X% increased Armour and Evasion during effect | 5 | 30–50 |

---

## 9. Drop system

### 9.1 Item level
- `ilvl = monster level`. Chests use the area level.
- Unique monsters and bosses drop at monster level + 1, so the Tide-Bishop (lvl 14–15) can drop ilvl 15 items, which unlocks T1 affixes.
- The system cap is 100. In the slice, affix tiers stop at 15.

### 9.2 Per-kill loot tables (by monster rarity)
Each "item pull" is an independent roll at `item_chance × (1 + quantity%/100)`. Guaranteed items roll their rarity with the given floor.

| Monster rarity | Item pulls × chance | Guaranteed | Rarity bonus | Gold chance × mult | Reagent chance (pulls) | Tonic chance |
|---|---|---|---|---|---|---|
| normal | 1 × 9% | — | +0% | 8% × 1 | 2.5% (1) | 1.2% |
| magic | 2 × 20% | — | +50% | 25% × 2 | 6% (1) | 3% |
| rare | 4 × 40% | 1× magic+ | +150% | 60% × 4 | 20% (1) | 5% |
| unique | 3 × 100% | 1× rare+ | +300% | 100% × 8 | 50% (2) | 20% |
| boss | 6 × 100% | 2× rare+ | +400% | 100% × 20 | 100% (3) | 50% |

**Unseen enemies** (they exist only at Fractured or lower; mechanics.json `sanity.unseen`):
- +100% rarity and +50% quantity.
- Every item drops at least **magic**.
- Reagent chance ×2, and Shard of the Hue weight ×5.

**Proposed sanity-state rarity bonus** (Mechanics to accept or reject): Unsettled +5%, Fractured +15%, Mad +30%. This reinforces "lower sanity = more power, more danger, better loot" without touching combat math.

### 9.3 Rarity roll
```
w = {common 700, magic 250, rare 45, unique 5}
R = player item_rarity_pct + monster rarity_bonus + unseen bonus + sanity-state bonus
w.magic  *= 1 + R/100
w.rare   *= (1 + R/100) * curve
w.unique *= (1 + R/100) * curve        curve = min(1, 0.4 + 0.06 * ilvl)   # quiet tutorial
if guaranteed floor: drop weights below the floor
roll; if unique and no world-drop unique with drop_level <= ilvl -> rare
```
At ilvl 8 with no bonus this gives about 74% common, 22% magic, 3.2% rare and 0.3% unique.

### 9.4 Base selection
1. Pick a category: weapon 30, off-hand 8, armour 45, accessory 17.
2. Within the category, pick a base with `drop_level ≤ ilvl` by `drop_weight`. Weapons and armour are 1000, off-hands 800, belts, amulets and rings 700, charms 500.
3. **Smart loot:** bases whose `attr_req` includes the player's primary attribute get ×1.5 weight. Accessories have no requirement, so they are unaffected.

### 9.5 Uniques and boss pools
- **World drops:** every unique except the Crown, weighted by `weight` (30–120) and gated by `drop_level`.
- **Encounter pools** (rolled in addition to the normal table):

| Encounter | Chance | Pool |
|---|---|---|
| `boss_tide_bishop` (z05) | **100% on first kill**, 35% on repeat kills | Crown of Wrong Stars 50 (**boss-only**), Marginalia 25, Drowned Bride's Band 25 |
| `miniboss_z03` (Hollow Fields) | 40% | Gravedigger's Coach Gun, Drowned Man's Slicker, The Last Six |
| `elite_z04` (St. Brendan's) | 40% | Witch-House Athame, Harbourmaster's Hook, Bootlegger's Requiem |
| `z02b_lighthouse_keeper_event` (Grey Rock Light) | 50% | The Keeper's Lamp (a target farm; also a rare world drop) |

The encounter ids are placeholders for the Enemies and Level agents' real ids.

### 9.6 Chests
| id | What | Item pulls × chance | Guaranteed | Rarity bonus | Gold | Reagents |
|---|---|---|---|---|---|---|
| `chest_crate` | Crate / Barrel (breakable) | 1 × 5% | — | +0% | 25% × 0.5 | 2% |
| `chest_footlocker` | Footlocker | 2 × 50% | — | +25% | 60% × 2 | 15% |
| `chest_strongbox` | Customs Strongbox (guarded) | 4 × 75% | 1× magic+ | +100% | 100% × 4 | 40% + 1 guaranteed |
| `chest_reliquary` | Reliquary (St. Brendan's, z04 only) | 3 × 100% | 1× rare+ | +200% | 100% × 4 | 60% + 2 guaranteed |
| `chest_hue_cache` | Hue-Lit Cache (visible only while Fractured or lower) | 3 × 100% | — | +250% | 50% × 3 | 60%; unique weight ×3, 50% Shard of the Hue |

Chest placement belongs to Level Design. Suggested placement:
- **Crates:** 10–20 per zone.
- **Footlockers:** 2–4 per zone.
- **Strongboxes:** 1 per combat zone, guarded by a pack.
- **Reliquary:** 1 in z04.
- **Hue-Lit Caches:** 1–2 per zone from z03 on, visible only below 50 Sanity.
- The stalled train in Gallows Cut should hold a **scripted footlocker** that guarantees a magic weapon for the player's class (tutorial payoff).

### 9.7 Currency: dollars
- Cash drops as "loose bills and coin": `max(1, round((1 + 0.8·ilvl) × gold_mult × U(0.6, 1.4)))` dollars.
- Cash is auto-picked up within 1.5 m. It is not an inventory item; the wallet shows on the inventory screen.
- Why dollars: they are period-true, immediately readable, and the Lore vendor is a chandler, not a fence. Scrip would read as company-town flavour and confuse players.

---

## 10. Vendor (Ozias Pell, `npc_ozias_pell`)

```
value = vendor_base_value × rarity_mult × (1 + 0.05·ilvl) × (1 + 0.08·affix_count)
          rarity_mult: common 1, magic 2.5, rare 6, unique 15 (uniques count as 4 affixes)
          vendor_base_value per base = class_value × (1 + 0.15·drop_level)   (in items.json)
sell to vendor  = max($1, floor(value × 0.5))      unidentified: half that
buy from vendor = ceil(value × 4)                  (an 8× spread, so drops always beat buying)
```
Typical buy prices (simulated averages): common $22, magic $64, rare $199. A unique would be about $567, but the vendor never stocks uniques.

- **Stock:** 6 common, 5 magic and 1 rare. Item level = player level, capped at the highest area reached. Smart loot is on. Tonics: one of every tonic base the player's level allows, infinite. Reagents: Loupe, Quickening Ink, Brine Wash, and Witch-Glass (3 per refresh).
- **Refresh:** on player level-up, and on the first return to the hub after activating a new waypoint.
- **Buyback:** the last 12 sold items, at the price the vendor paid.
- **Identification:** "Examine All" costs $2 + ilvl per item. A unique costs 3 Sanity to examine (the salt goes clear).
- **Economy check** (sim, per Act I run): about $2,500 in cash plus about $2,100 if the player sells *everything*; realistically $3,000–3,500 spendable. That covers about 4 vendor rares, or a steady trickle of Witch-Glass and ID. Enough to feel rich, not enough to skip loot.

---

## 11. Inventory, stash and grid sizes

- Canon: inventory 12×5 = 60 cells; stash tab 12×12. Recommended: 4 stash tabs in the slice. The 4th can be a dedicated reagent tab with fixed slots.
- Sizes: 2H long guns and the Coach Gun 1×4; tommy guns 2×3; mauls 2×4; 1H blades, canes, sceptres and cudgels 1×3; revolvers and tomes 2×2; knuckles 2×1; lanterns 2×2; shields 2×3; reliquaries 1×2; bandoliers 1×3; helmets, gloves and boots 2×2; body armour 2×3; belts 2×1; rings, amulets, charms and reagents 1×1; tonics 1×2.
- A full kit takes about 32 cells, so the 60-cell bag carries a few weapons plus pickups. That's enough pressure for a return to town about once per zone, which is the intended rhythm.
- Equipping auto-swaps: if the item doesn't fit back into the grid, it drops at your feet. Ctrl-click sells or stashes. Shift-click moves stacks.

---

## 12. Presentation requirements (Art, Audio, UI)

| Kind | Label text | Label border / bg | Beam | Minimap | Drop sound |
|---|---|---|---|---|---|
| common | #D8CDB4 |  / #0E1A1C | none | — | sfx_loot_drop_<material> |
| magic | #7C9CC9 | #3D5A80 / #0E1A1C | none | — | sfx_loot_drop_<material> + sfx_loot_magic_chime |
| rare | #E2C25A | #8A6D24 / #1A140C | #E8A14A, 2.5 m | diamond_amber | sfx_loot_rare (brass bell, low hum tail 1.5 s) |
| unique | #9BCB6C | hue_cycle / #1A0F24 | hue_cycle (SG_Hue), 8 m | star_hue | sfx_loot_unique (reversed choir chord into distant foghorn swell, 3 s) |
| reagent | #C9A66B |  / #0E1A1C | none | — | sfx_loot_reagent (glass vial tink) |
| reagent_rare | #C9A66B |  /  | #C9A66B, 1.5 m | — | sfx_loot_reagent_rare |
| hue_shard | hue_ref #C6FF3A (cycling) |  /  | hue_cycle, 4 m | — | sfx_loot_hue_shard (detuned glass harmonics) |
| gold | #A8B88A |  /  | none | — | sfx_loot_coins |
| tonic | #5C8A7A |  /  | none | — | sfx_loot_bottle |

- **Unique moment:** a tall Hue beam (8 m, `SG_Hue` cycling, with a ground ring), a 3 s reversed-choir-into-foghorn sting, and a 0.3 s vignette pulse that turns off with the reduce-flashing setting. Text-only fallback for colour-blind players: the unique label also gets a ✶ glyph.
- **Rare:** a short amber beam (2.5 m, `lamp_amber`), a brass bell with a low hum tail.
- **Ground labels:** show on drop; hold Alt to show all. Labels stack vertically and never overlap. Labels for drops behind the camera are clamped to the screen edge for rare and above.
- **Drop motion:** items arc out over 0.6 s, with a heavier arc for 2H weapons. Each item class has a ground mesh (about 22 meshes, not 82: the base name is in the label). Icons are per base (82 icons, Art Deco frame by rarity). Fallback: one icon per item class plus a tint.
- **Material drop sounds** (Audio): `cloth`, `leather`, `metal_light`, `metal_heavy` (mauls, shields, the diving helmet), `glass` (tonics, reagents, lanterns), `paper` (tomes), `coin`.
- **Tooltip** (UI): name in rarity colour, base name, item level, requirements (red if unmet), base stats (modified values in blue), a divider, implicits, a divider, affixes. Alt shows `[P/S Tn]` and ranges. Unique effects are in italic Hue-tinted text. Flavour text goes at the bottom (from Lore). A comparison panel shows the equipped item, with green and red deltas.

---

## 13. Simulator (`design/items/sim_drops.py`)

The script loads `items.json` and implements the whole generator (base pick, rarity, affix and tier roll, naming, uniques, loot tables, chests, boss pools, vendor value). It is the reference implementation for the Items Programmer. Run it with `python3 design/items/sim_drops.py [--seed N] [--runs N] [--class gunfighter|occult_scholar|zealot]`.

The Act I simulation uses **assumed** encounter counts: z01 60/6/1 normal/magic/rare, z02 260/30/6, z02b 90/10/3, z03 260/30/7, z04 240/28/7 and z05 160/20/5, plus crates, footlockers, strongboxes, the reliquary, the miniboss, the elite, the keeper event and the boss. Unseen share is 0–6% per zone. Enemies and Level Design own the real numbers. Re-run the script once theirs exist.

Output for seed 1928, Gunfighter:

```
items.json: 82 bases, 38 prefixes, 39 suffixes, 12 uniques, 8 reagents
seed 1928, player class gunfighter

=== 1. 1000 items per item level (normal-monster rolls, 0% rarity bonus) ===

-- ilvl 1 --
  rarity:   common 70.8%  magic 27.3%  rare 1.9%  unique 0.0%
  category: armour 45.0%  weapon 29.3%  accessory 17.3%  off_hand 8.4%
  magic avg affixes 1.51; rare avg affixes 3.95
  affix tiers rolled: T5 488
  [COMMON] Iron Ring
    ilvl 1 | req lvl 1 {} | grid 1x1
    (implicit) Adds 1 to 3 Physical Damage to Attacks
  [MAGIC] Alchemist's St. Brendan Medal of the Archivist
    ilvl 1 | req lvl 1 {} | grid 1x1
    (implicit) 5% reduced Sanity loss
    +8 to Intellect   [S T5]
    8% increased Elemental Damage   [P T5]
  [RARE] Wrack Rebuke  (Brass Letter Opener)
    ilvl 1 | req lvl 1 {'dex': 7, 'int': 7} | grid 1x3 | 2-6 phys, 1.5 aps, 7.0% crit
    (implicit) 29% increased global Critical Strike Chance
    +5 to Intellect   [S T5]
    7% increased Attack Speed   [S T5]
    Adds 1 to 4 Lightning Damage to Spells   [P T5]
    14% increased Critical Strike Chance   [S T5]
  [RARE] Bellwether Habit  (Worn Oxfords)
    ilvl 1 | req lvl 1 {'int': 11} | grid 2x2 | ward 6
    +5 to maximum Ward   [P T5]
    +13 to maximum Life   [P T5]
    11% increased Defences / +6 to maximum Life   [P T5]
    +7 to Dexterity   [S T5]

-- ilvl 8 --
  rarity:   common 74.3%  magic 22.2%  rare 3.2%  unique 0.3%
  category: armour 44.9%  weapon 31.2%  accessory 14.9%  off_hand 9.0%
  magic avg affixes 1.66; rare avg affixes 4.19
  affix tiers rolled: T2 2  T3 178  T4 167  T5 156
  [RARE] Cipher Remedy  (Brass Letter Opener)
    ilvl 8 | req lvl 1 {'dex': 7, 'int': 7} | grid 1x3 | 2-6 phys, 1.5 aps, 7.0% crit
    (implicit) 30% increased global Critical Strike Chance
    +7 to Strength   [S T5]
    8% increased Damage with Ailments   [P T5]
    Gain 6 Life per enemy killed   [S T3]
    Adds 2 to 5 Fire Damage to Spells   [P T4]
    +11 to Intellect   [S T4]
  [MAGIC] Shadowed Battered Fedora of the Grave-Robber
    ilvl 8 | req lvl 1 {'dex': 11} | grid 2x2 | evasion 16
    17% increased Rarity of Items found   [S T3]
    46% increased Evasion Rating   [P T3]
  [COMMON] Mourning Veil
    ilvl 8 | req lvl 1 {'int': 11} | grid 2x2 | ward 8
  [RARE] Sexton's Wrap  (Brodie Helmet)
    ilvl 8 | req lvl 1 {'str': 11} | grid 2x2 | armour 16
    29% reduced Dread duration on you   [S T3]
    +10 to Strength   [S T4]
    +11% to Cold Resistance   [S T5]
    +15 to maximum Will   [P T4]
  [UNIQUE] The Last Six  (.38 Service Revolver)
    ilvl 8 | req lvl 1 {'dex': 11} | grid 2x2 | 3-7 phys, 1.5 aps, 6.0% crit
    (implicit) 16% increased Critical Strike Chance
    66% increased Physical Damage
    9% increased Attack Speed
    +15 to Dexterity
    * Every 6th shot fired with this weapon is a Hue Round: converted to Eldritch Damage, always Critically Strikes and Pierces all enemies. Firing a Hue Round costs 2 Sanity.
  [UNIQUE] The Witch-House Athame  (Ritual Athame)
    ilvl 8 | req lvl 8 {'dex': 19, 'int': 19} | grid 1x3 | 5-16 phys, 1.45 aps, 7.5% crit
    (implicit) 8% chance to inflict Dread on hit
    Adds 4 to 12 Eldritch Damage to Spells
    15% increased Cast Speed
    * Dread you inflict deals 20 Eldritch Damage per second (scales with Spell Damage).
    * Killing an enemy afflicted by your Dread restores 2 Sanity and 5 Will.

-- ilvl 15 --
  rarity:   common 73.0%  magic 22.3%  rare 4.1%  unique 0.6%
  category: armour 46.3%  weapon 30.4%  accessory 15.8%  off_hand 7.5%
  magic avg affixes 1.58; rare avg affixes 4.10
  affix tiers rolled: T1 43  T2 90  T3 136  T4 129  T5 123
  [RARE] Starless Habit  (Army Trench Coat)
    ilvl 15 | req lvl 1 {'dex': 11} | grid 2x3 | evasion 32
    +53 to Evasion Rating   [P T3]
    27% increased Defences / +16 to maximum Life   [P T3]
    +7 to Strength   [S T5]
  [UNIQUE] The Drowned Bride's Band  (Jet Mourning Ring)
    ilvl 15 | req lvl 7 {} | grid 1x1
    (implicit) +9% to Eldritch Resistance
    +32 to maximum Will
    35% increased Will Regeneration Rate
    -10% to Eldritch Resistance
    * Sanity loss from Eldritch Hits is taken from Will instead, at 3 Will per 1 Sanity. If you lack the Will, the rest is taken from Sanity.
  [COMMON] Docker's Pea Coat
    ilvl 15 | req lvl 1 {'str': 11} | grid 2x3 | armour 32
  [MAGIC] Alchemist's Star-Glass Pendant
    ilvl 15 | req lvl 12 {} | grid 1x1
    (implicit) 12% increased Eldritch Damage
    17% increased Elemental Damage   [P T3]
  [RARE] Pallid Cerement  (Embalmer's Rubber Gloves)
    ilvl 15 | req lvl 9 {'str': 21, 'int': 21} | grid 2x2 | armour 25, ward 12
    +11 to Dexterity   [S T4]
    19% increased Reload Speed   [S T3]
    +13% to Cold Resistance   [S T4]
    +5 to maximum Ward   [P T5]
  [UNIQUE] The Ferryman's Dollar  (Silver Dollar)
    ilvl 15 | req lvl 2 {} | grid 1x1
    (implicit) 6% increased Rarity of Items found
    15% increased Rarity of Items found
    +7% to all Elemental Resistances
    * When you would suffer a Breakdown, your Sanity is set to 30 instead. 180 s cooldown.

=== 2. Full Act I run (assumed encounter counts), mean of 200 runs ===
  items dropped: 293.5  (common 146.6, magic 119.5, rare 22.9, unique 4.50)
  dollars picked up: $2497   vendor would pay for every item: $2101   tonics: 19.0
  vendor BUY price of an average dropped item: common $22, magic $64, rare $199, unique $567
  reagents: reag_loupe 23.7, reag_quickening_ink 14.8, reag_witch_glass 6.8, reag_brine_wash 6.4, reag_salt_of_unmaking 4.5, reag_star_metal_filings 3.4, reag_drowned_pearl 0.7, reag_hue_shard 0.6
  uniques per run by id: uniq_keepers_lamp 0.54, uniq_crown_of_wrong_stars 0.46, uniq_marginalia 0.42, uniq_last_six 0.42, uniq_drowned_brides_band 0.39, uniq_drowned_mans_slicker 0.38, uniq_ferrymans_dollar 0.38, uniq_gravediggers_coach_gun 0.36, uniq_harbourmasters_hook 0.34, uniq_bare_knuckle_saint 0.29, uniq_bootleggers_requiem 0.28, uniq_witch_house_athame 0.23
  rares per zone: z01_rail_cut 0.5, z02_saltworks 2.8, z02b_lighthouse 1.7, z03_hollow_fields 5.3, z04_st_brine 6.8, z05_cistern 5.8
```

**What the numbers say.**
- Normal-monster drops are about 71–74% common, 22–27% magic, 2–4% rare and 0–0.6% unique. Rares become more frequent as ilvl rises because of the tutorial curve.
- T1 affixes appear only at ilvl 15, as about 9% of rolled tiers.
- A full run yields about 23 rares, rising per zone from 0.5 in z01 to about 6–7 in z04 and z05, and 4.5 uniques, of which about 2.3 come from encounter pools. Each unique has a 20–55% chance of appearing in any given run, so replays find different ones.
- Reagent haul: about 24 Loupes, 15 Ink, 7 Witch-Glass, 6 Brine, 4.5 Salt, 3.4 Filings, and about 0.7 each of Pearls and Shards. That is enough to craft 2–3 meaningful items per run, and Pearls and Shards stay events.

---

## 14. Notes for the Items Programmer

**Generation order:**
1. Roll the item pull.
2. Roll rarity.
3. If unique, pick the unique, roll its mods and stop.
4. Otherwise pick a base.
5. Roll implicits.
6. Roll the affix count.
7. Roll affixes (prefix/suffix alternation, groups, tiers, multipliers).
8. Name the item.
9. Set `identified` (rare and unique start false).

Store `ilvl`, the base id, the rolled implicit values and the affix list (`id`, `tier`, `values`) so saves are exact.

**Local mods** apply in this order on the item: flat added → % increased → conversion (Hue-Bled). Then the item's final stats feed the character.

**Unique effects** are keyed by `effect_id` with `params`. Each needs a small handler:
`nth_shot_hue_round, hit_momentum_stacks, corpse_burst_on_kill, more_spell_damage_per_missing_sanity, no_tonic_sanity, light_radius_damage_taken, sanity_floor, no_unseen, dread_deals_dot, dreaded_kill_restore, armour_to_added_phys, melee_pull, more_damage_vs_staggered, in_water_regen, in_water_lightning_vuln, unseen_threshold_shift, unseen_kill_rarity, sanity_loss_increase, eldritch_sanity_to_will, breakdown_cheat`.

**Stats this file uses that are not in mechanics.json** (Mechanics or the Lead must add them, or map them to existing stats):
`ailment_damage_pct`, `all_res_pct_while_lucid`, `armour_pct`, `chamber_count_flat`, `damage_pct_per_10_missing_sanity`, `damage_pct_while_fractured_or_lower`, `damage_vs_unseen_pct`, `fervour_gain_pct`, `inscribed_rounds_flat`, `knockback_chance_pct`, `pierce_chance_pct`, `reload_speed_pct`, `sanity_on_kill_chance_pct`, `sanity_regen_per_min_while_lucid`, `self_dread_duration_reduced_pct`, `spell_crit_chance_pct`, `water_slow_reduced_pct`

`local_*` stats are item-local by design and never reach the stat sheet. Where mechanics.json uses `<stat>` plus `kind: increased`, this file writes `<stat>_pct` (canon convention). The Lead should map these when normalising, for example `armour_pct` → `armour` (increased) and `local_defences_pct` → the item's own defences (increased).

---

## 15. Cross-agent reconciliation

- **Classes:** all `starting_gear` and `starting_tonics` ids in classes.json exist here.
  - `base_cracked_grimoire` is a tome. Tomes may go in the off-hand, which matches the Scholar's dagger-plus-grimoire.
  - Item class aliases are in `items.json → class_aliases_from_classes_json`: `cargo_hook` is a cudgel base, `sledgehammer` is `maul`, `grimoire` is `tome`, and `trench_knife` is a `ritual_dagger` base.
  - The Scholar's two-handed cane: I've kept canes **one-handed only** in the slice, to save a 2H staff animation set.
  - I added rifles (chambers 5, reload 1.4 s). Classes should add them to `chambers`, or accept them as an any-class dexterity weapon.
- **Mechanics:**
  - Stat ids are aligned (crit_multiplier_pct, stagger_damage_pct, sanity_resistance_pct, will_regen_rate_pct, dodge_cooldown_recovery_pct, elemental_res_pct, attack_added_physical_*).
  - **Accuracy was removed** from every affix and implicit, because `player_hits_always_hit` is true.
  - Freeze uses `freeze_buildup_pct`.
  - Tonics use 2 slots, % recovery and the mechanics charge table. Res cap is 75, so resistance tiers max at 35 per affix and need about 3 pieces to cap one element. Eldritch res is rarer (weight 400, max 24).
- **Lore:** Ozias Pell identifies with a loupe and salt, which maps to the Jeweller's Loupe, the "Examine All" service and Salt of Unmaking. Please supply final names and flavour for the 12 `uniq_*` ids. Their `build_intent` lines describe the fantasy each one should carry.
- **Enemies / Level Design:** replace the placeholder encounter ids (`miniboss_z03`, `elite_z04`, `z02b_lighthouse_keeper_event`) with your real ones. Please honour the chest placement guidance in §9.6.
- **Art / Audio / UI:** §12 is the spec. The colours come from ART_DIRECTION.md (`bone`, `lamp_amber`, `hue_ref`, `bruise_deep`, `sea_black`).

## Objections to canon

None blocking. One note: canon has no quiver slot, so the bandolier uses `off_hand`. That deliberately makes dual revolvers and a bandolier mutually exclusive, which is a good trade-off rather than a problem.
