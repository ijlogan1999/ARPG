# DATA_SCHEMA — Project Drowned Star game data

Owner: Data agent. Source of truth for every JSON file under `Assets/Data/`. Machine-readable twins: `Assets/Data/_schemas/*.schema.json` (JSON Schema draft-07 subset). Run `python3 tools/validate_data.py` after any data edit; it must exit 0.

## 1. Conventions

- Every file is UTF-8 JSON with a top-level object and a `version` integer (dialogue scenes use `id` + `lines`).
- Entities live in arrays of objects with a unique `id` (snake_case, `^[a-z0-9_]+$`, type prefixes as in CANON: `rite_`, `glyph_`, `affix_`, `base_`, `uniq_`, `enemy_`, `node_`, `quest_`, `obj_`, `line_`, `lore_`, `npc_`, `mod_`, `atk_`, `wp_`, `haven_`, `qitem_`, `status_`, `inscription_`).
- Numbers are plain numbers. Percentages are whole numbers in fields ending `_pct` (20 = 20%). Times in seconds (`_s`), distances in metres (`_m`), speeds in m/s (`_mps`).
- All objects are strict: unknown keys are errors. Optional fields may be absent; `null` is only allowed where the type says so.
- Polymorphism uses a string discriminator only: `behaviours[].type`, `signature.id`, reward `kind`, loot table `kind`, effect `effect_id`, insight `op`. Fields of the other variants are simply absent.
- **Dictionaries.** Objects keyed by a *closed* enum are allowed and deserialise to plain classes with fixed properties: damage type (`resistances`), attribute (`str/dex/int`), item rarity, monster rarity, sanity state, zone id in `progression.pack_rules`. Open-ended keys (stat ids, payload ids, levels) are always arrays of objects. The only free-form maps are `params` objects, each read by the handler named next to it (unique `effect_id`, insight `op`, monster-mod `effect`); deserialise them as `Dictionary<string, JsonElement>` / `JObject`.
- Formula strings (e.g. `xp_formula`) are documentation; the numbers next to them are authoritative.
- Custom schema keywords: `x-id` marks a field that defines an id of a type; `x-ref` marks a field that must resolve to an id of that type (`a|b` = either). The validator uses them for cross-reference checks.

### 1.1 Stat modifiers
`mod` = `{stat, kind, value[, per_level]}`; `rolled_mod` = `{stat, kind, min, max[, text][, tags_required]}`; `tags_required` (skill tag ids, incl. `firearm`) limits the modifier to hits/queries carrying all those tags (e.g. bandolier "to Firearm Attacks", D129). `kind` is one of `flat`, `increased`, `more`, `override` (rules in `stats.json modifier_kinds`). Item tooltip `text` uses `{0}` for the roll and `{0}`/`{1}` for a min/max pair; an empty `text` merges into the previous line.

### 1.2 Id types and where they are defined

| Id type | Defined in |
|---|---|
| `action` | `keybinds.json` .actions[].id |
| `affix` | `affixes.json` .affixes[].id |
| `attack` | `enemies.json` .enemies[].attacks[].id |
| `base` | `item_bases.json` .bases[].id |
| `chest` | `zones.json` .zones[].chests[].id |
| `class` | `classes.json` .classes[].id |
| `effect` | `uniques.json` .effects[].id |
| `enemy` | `enemies.json` .enemies[].id |
| `flag` | `quests.json` .flags[].id |
| `glyph` | `glyphs.json` .glyphs[].id |
| `haven` | `zones.json` .zones[].havens[].id |
| `inscription` | `classes.json` .classes[].signature.inscriptions[].id |
| `insight_op` | `rites.json` .insight_ops[].id |
| `item_class` | `item_bases.json` .item_classes[].id |
| `line` | `dialogue_scene` .lines[].id |
| `loot_table` | `loot_tables.json` .tables[].id |
| `lore` | `lore_pickups.json` .pickups[].id |
| `lore_slot` | `zones.json` .zones[].lore[].id |
| `minion` | `rites.json` .rites[].minion.id |
| `monster_mod` | `monster_mods.json` .mods[].id |
| `monster_rarity` | `progression.json` .monster_rarities[].id |
| `node` | `constellation.json` .nodes[].id |
| `npc` | `npcs.json` .npcs[].id |
| `objective` | `quests.json` .quests[].objectives[].id |
| `pack` | `zones.json` .zones[].fixed_packs[].id, `zones.json` .zones[].elite_packs[].id |
| `pack_template` | `zones.json` .pack_templates[].id |
| `quest` | `quests.json` .quests[].id |
| `quest_item` | `quests.json` .quest_items[].id |
| `quest_marker` | `zones.json` .zones[].quest_markers[].id |
| `reagent` | `reagents.json` .reagents[].id |
| `rite` | `rites.json` .rites[].id |
| `rite_tag` | `rites.json` .tags[].id |
| `scene` | `dialogue_scene` .id |
| `secret` | `zones.json` .zones[].secrets[].id |
| `stat` | `stats.json` .stats[].id |
| `status` | `rites.json` .statuses[].id |
| `submap` | `zones.json` .zones[].submaps[].id |
| `tonic` | `tonics.json` .bases[].id |
| `tonic_affix` | `tonics.json` .affixes[].id |
| `unique` | `uniques.json` .uniques[].id |
| `unseen_point` | `zones.json` .zones[].unseen_points[].id |
| `vendor` | `vendors.json` .vendors[].id |
| `waypoint` | `zones.json` .zones[].waypoints[].id |
| `zone` | `zones.json` .zones[].id |
| `special_speaker` | `player`, `narrator`, `whisper` (npcs.json `special_speakers`) |
| `item_tag` | union of `item_bases.json bases[].tags` |
| `unlock_feature` | `stash` |
| `any` | literal `any` in glyph allowed_tags |

## 2. Files

### `stats.json` — Stat registry

Schema: `_schemas/stats.schema.json`.

Every `stat` field anywhere in the data must be an id here. Percentages are whole numbers. `min`/`max` are clamps on the final value (null = unbounded). Item affixes use `local_*` stats for weapon/armour-local values. Skill-local ids are the `op`s Glyphs and Insight tiers apply to a single Rite.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `modifier_kinds` | array of object | yes |  |  |
| `modifier_kinds[].id` | string | yes | one of: `flat`, `increased`, `more`, `override` |  |
| `modifier_kinds[].rule` | string | yes |  |  |
| `stat_kinds` | array of object | yes |  |  |
| `stat_kinds[].id` | string | yes | one of: `scalable`, `additive`, `flag`, `override` |  |
| `stat_kinds[].rule` | string | yes |  |  |
| `scopes` | array of object | yes |  |  |
| `scopes[].id` | string | yes |  |  |
| `scopes[].rule` | string | yes |  |  |
| `stats` | array of object | yes | min 1 items |  |
| `stats[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (stat) | Unique stat id. |
| `stats[].name` | string | yes |  |  |
| `stats[].group` | string | yes | enum (18 values, see schema) |  |
| `stats[].scope` | string | yes | one of: `character`, `item_local`, `tonic_local`, `skill_local`, `status`, `enemy`, `rule_flag` |  |
| `stats[].kind` | string | yes | one of: `scalable`, `additive`, `flag`, `override` |  |
| `stats[].default` | number | yes |  |  |
| `stats[].min` | number or null | yes |  |  |
| `stats[].max` | number or null | yes |  |  |
| `stats[].integer` | boolean | yes |  |  |
| `stats[].format` | string | yes |  | Tooltip template; {0} = value. |
| `stats[].description` | string | yes |  |  |

### `constants.json` — Global mechanics constants

Schema: `_schemas/constants.schema.json`. Formula coefficients and tuning numbers from MECHANICS.md. Shape is fixed (every key required); formula strings are documentation for programmers, the numbers beside them are authoritative.

Shape is inferred from the data and locked (every key required, no extras); see the schema file for the full tree. Integration keys read by Core (D120, D123): `sanity.drains.horror_sight.rating_max` (6; enemy `horror_rating` cap), `sanity.hallucinations.magic_chance_pct` (15), `ttk_targets.ref_dps_base` / `ref_dps_growth` (ref_player_dps = 14 × 1.17^(L−1)), `movement.dodge.blink` (Wrong Angles: `keystone_flag`, `distance_m` 6, `arrival_iframes_s` 0.25, `sanity_cost` 3, `max_gap_m` 1) and `movement.dodge.brace` (The Unbending Vow: `keystone_flag`, `duration_s` 1, `damage_taken_more_pct` −50, `fervour_per_hit_taken` 10). Top-level sections:

`version`, `units`, `modifier_kinds`, `damage_types`, `conversion_order`, `damage_tags`, `ailment_ids`, `sanity_state_ids`, `item_rarities`, `monster_rarities`, `equipment_slots`, `attributes`, `player_base`, `damage`, `crit`, `ailments`, `sanity`, `movement`, `feedback`, `stagger`, `camera`, `combat_state`, `ttk_targets`, `tonics`, `death`, `inventory`, `identification`, `respec`, `flavor_strings`

### `progression.json` — Levelling and monster scaling

Schema: `_schemas/progression.schema.json`.

Monster stats = `monster_scaling[level]` x `monster_rarities[rarity]` x the enemy's archetype `life_mult` / `damage_mult` / `xp_mult` (enemies.json). Zone-keyed objects in `pack_rules` use zone ids as keys (closed set, validated).

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `level_cap_slice` | integer | yes | >= 1; <= 100 |  |
| `level_cap_system` | integer | yes | >= 1; <= 100 |  |
| `xp_formula` | string | yes |  |  |
| `monster_xp_formula` | string | yes |  |  |
| `level_penalty` | object | yes |  |  |
| `level_penalty.formula` | string | yes |  |  |
| `level_penalty.safe_base` | number | yes |  |  |
| `level_penalty.safe_per_levels` | number | yes |  |  |
| `level_penalty.exponent_inner` | number | yes |  |  |
| `level_penalty.exponent_outer` | number | yes |  |  |
| `level_penalty.min_mult` | number | yes |  |  |
| `unseen_xp_more_pct` | number | yes | >= 0 |  |
| `quest_xp_pct_of_level` | object | yes |  | D72 |
| `quest_xp_pct_of_level.main` | number | yes | >= 0 |  |
| `quest_xp_pct_of_level.side` | number | yes | >= 0 |  |
| `passive_points` | object | yes |  |  |
| `passive_points.per_level_after_1` | number | yes |  |  |
| `passive_points.from_quests` | number | yes |  |  |
| `passive_points.total_at_slice_cap` | number | yes |  |  |
| `death_xp_loss_pct_by_act` | array of number | yes |  |  |
| `xp_table` | array of object | yes | min 100 items; max 100 items | Rows for levels 1..100 in order. |
| `xp_table[].level` | integer | yes | >= 1; <= 100 |  |
| `xp_table[].xp_to_next` | integer | yes | >= 0 | XP needed for the next level (0 at 100). |
| `xp_table[].total_xp` | integer | yes | >= 0 | Cumulative XP at the start of this level. |
| `monster_scaling` | array of object | yes | min 100 items; max 100 items | Rows for monster levels 1..100. |
| `monster_scaling[].level` | integer | yes | >= 1; <= 100 |  |
| `monster_scaling[].life` | number | yes | > 0 | Base life of a 1.0x archetype normal monster. |
| `monster_scaling[].damage` | number | yes | > 0 | Average hit of a 1.0x archetype attack. |
| `monster_scaling[].accuracy` | number | yes | >= 0 |  |
| `monster_scaling[].armour_ref` | number | yes | >= 0 |  |
| `monster_scaling[].xp` | integer | yes | >= 1 |  |
| `monster_scaling[].ailment_threshold` | number | yes | > 0 |  |
| `monster_rarities` | array of object | yes |  | Per monster rarity multipliers (normal, magic, rare, unique, boss). |
| `monster_rarities[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (monster_rarity) | Unique monster_rarity id. |
| `monster_rarities[].life_mult` | number | yes | >= 0 |  |
| `monster_rarities[].damage_mult` | number | yes | >= 0 |  |
| `monster_rarities[].xp_mult` | number | yes | >= 0 |  |
| `monster_rarities[].stagger_threshold_mult` | number | yes | >= 0 |  |
| `monster_rarities[].stagger_duration` | number | yes | >= 0 |  |
| `monster_rarities[].ailment_threshold_mult` | number | yes | >= 0 |  |
| `monster_rarities[].ailment_duration_mult` | number | yes | >= 0 |  |
| `monster_rarities[].tonic_charges_on_kill` | number | yes | >= 0 |  |
| `monster_rarities[].horror_bonus` | number | yes | >= 0 |  |
| `monster_rarities[].random_mods_min` | number | yes | >= 0 |  |
| `monster_rarities[].random_mods_max` | number | yes | >= 0 |  |
| `monster_rarities[].size_scale` | number | yes | >= 0 |  |
| `monster_rarities[].windup_mult` | number | yes | >= 0 |  |
| `monster_rarities[].rim_light` | string | yes |  |  |
| `pack_rules` | object | yes |  |  |
| `pack_rules.magic_pack_max_members` | integer | yes | >= 1 |  |
| `pack_rules.rare_escort_leash_m` | number | yes | >= 0 |  |
| `pack_rules.magic_pack_chance_pct_by_zone` | object | yes |  |  |
| `pack_rules.magic_pack_chance_pct_by_zone.z01_rail_cut` | number | yes | >= 0; <= 100 |  |
| `pack_rules.magic_pack_chance_pct_by_zone.z02_saltworks` | number | yes | >= 0; <= 100 |  |
| `pack_rules.magic_pack_chance_pct_by_zone.z02b_lighthouse` | number | yes | >= 0; <= 100 |  |
| `pack_rules.magic_pack_chance_pct_by_zone.z03_hollow_fields` | number | yes | >= 0; <= 100 |  |
| `pack_rules.magic_pack_chance_pct_by_zone.z04_st_brine` | number | yes | >= 0; <= 100 |  |
| `pack_rules.magic_pack_chance_pct_by_zone.z05_cistern` | number | yes | >= 0; <= 100 |  |
| `pack_rules.rare_pack_chance_pct_by_zone` | object | yes |  |  |
| `pack_rules.rare_pack_chance_pct_by_zone.z01_rail_cut` | number | yes | >= 0; <= 100 |  |
| `pack_rules.rare_pack_chance_pct_by_zone.z02_saltworks` | number | yes | >= 0; <= 100 |  |
| `pack_rules.rare_pack_chance_pct_by_zone.z02b_lighthouse` | number | yes | >= 0; <= 100 |  |
| `pack_rules.rare_pack_chance_pct_by_zone.z03_hollow_fields` | number | yes | >= 0; <= 100 |  |
| `pack_rules.rare_pack_chance_pct_by_zone.z04_st_brine` | number | yes | >= 0; <= 100 |  |
| `pack_rules.rare_pack_chance_pct_by_zone.z05_cistern` | number | yes | >= 0; <= 100 |  |

### `classes.json` — Player classes

Schema: `_schemas/classes.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `equip_rule` | string | yes |  |  |
| `classes` | array of object | yes | min 1 items |  |
| `classes[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (class) | Unique class id. |
| `classes[].name` | string | yes |  |  |
| `classes[].long_name` | string | yes |  |  |
| `classes[].primary_attribute` | string | yes | one of: `str`, `dex`, `int` |  |
| `classes[].start_node` | string | yes | **ref** -> node | Class start node in constellation.json. |
| `classes[].starting_attributes` | `attributes` | yes |  |  |
| `classes[].attributes_per_level` | `attributes` | yes |  |  |
| `classes[].base_life` | number | yes | > 0 | Life before attributes at level 1. |
| `classes[].life_per_level` | number | yes | >= 0 |  |
| `classes[].base_will` | number | yes | >= 0 |  |
| `classes[].will_per_level` | number | yes | >= 0 |  |
| `classes[].base_sanity` | number | yes | >= 1; <= 100 |  |
| `classes[].move_speed_mps` | number | yes | > 0 | Base run speed in m/s. |
| `classes[].base_mods` | array of `mod` | yes |  | Class base modifiers (sanity resistance, armour, evasion). |
| `classes[].native_weapons` | object | yes |  |  |
| `classes[].native_weapons.main_hand` | array of string | yes | items **ref** -> item_class |  |
| `classes[].native_weapons.off_hand` | array of string | yes | items **ref** -> item_class |  |
| `classes[].native_weapons.two_hand` | array of string | yes | items **ref** -> item_class |  |
| `classes[].starting_gear` | array of object | yes |  |  |
| `classes[].starting_gear[].slot` | string | yes | one of: `main_hand`, `off_hand`, `head`, `body`, `hands`, `feet`, `belt`, `amulet`, `ring_l`, `ring_r`, `charm` |  |
| `classes[].starting_gear[].base` | string | yes | **ref** -> base | item_bases.json id. |
| `classes[].starting_tonics` | array of object | yes |  |  |
| `classes[].starting_tonics[].tonic` | string | yes | **ref** -> tonic | tonics.json base id. |
| `classes[].starting_tonics[].count` | integer | yes | >= 1 |  |
| `classes[].starting_rite` | string | yes | **ref** -> rite |  |
| `classes[].rite_pool` | array of string | yes | min 1 items; items **ref** -> rite |  |
| `classes[].signature` | object | yes |  |  |
| `classes[].signature.id` | string | yes | one of: `marginalia`, `chambers`, `fervour` | Signature discriminator. |
| `classes[].signature.name` | string | yes |  |  |
| `classes[].signature.keybind_action` | string | yes | **ref** -> action |  |
| `classes[].signature.gain_per_spell_cast` | number | no |  |  |
| `classes[].signature.max_stacks_by_state` | array of object | no |  |  |
| `classes[].signature.max_stacks_by_state[].sanity_state` | string | yes | one of: `lucid`, `unsettled`, `fractured`, `mad`, `breakdown` |  |
| `classes[].signature.max_stacks_by_state[].max_stacks` | number | yes |  |  |
| `classes[].signature.per_stack` | array of `mod` | no |  |  |
| `classes[].signature.decay_interval_s` | number | no |  |  |
| `classes[].signature.decay_amount` | number | no |  |  |
| `classes[].signature.annotate` | object | no |  |  |
| `classes[].signature.annotate.min_stacks` | number | yes |  |  |
| `classes[].signature.annotate.window_s` | number | yes |  |  |
| `classes[].signature.annotate.echo_delay_s` | number | yes |  |  |
| `classes[].signature.annotate.echo_damage_base_pct` | number | yes |  |  |
| `classes[].signature.annotate.echo_damage_per_stack_pct` | number | yes |  |  |
| `classes[].signature.annotate.echo_damage_cap_pct` | number | yes |  |  |
| `classes[].signature.annotate.sanity_cost_per_stack` | number | yes |  |  |
| `classes[].signature.annotate.cooldown_s` | number | yes |  |  |
| `classes[].signature.modifier_stats` | array of string | yes | items **ref** -> stat |  |
| `classes[].signature.reload_move_speed_pct` | number | no |  |  |
| `classes[].signature.auto_reload_when_empty` | boolean | no |  |  |
| `classes[].signature.dodge_reload_rounds` | array of object | no |  |  |
| `classes[].signature.dodge_reload_rounds[].item_class` | string | yes | **ref** -> item_class |  |
| `classes[].signature.dodge_reload_rounds[].rounds` | number | yes |  |  |
| `classes[].signature.inscribed_rounds_base` | number | no |  |  |
| `classes[].signature.inscribed_bonus` | object | no |  |  |
| `classes[].signature.inscribed_bonus.more_damage_pct` | number | yes |  |  |
| `classes[].signature.inscribed_bonus.conversion_pct` | number | yes |  |  |
| `classes[].signature.inscriptions` | array of object | no |  |  |
| `classes[].signature.inscriptions[].id` | string | yes | pattern `^inscription_[a-z0-9_]+$`; **id** (inscription) | Unique inscription id. |
| `classes[].signature.inscriptions[].name` | string | yes |  |  |
| `classes[].signature.inscriptions[].element` | string | yes | one of: `physical`, `fire`, `cold`, `lightning`, `eldritch` |  |
| `classes[].signature.inscriptions[].unlock_level` | number | yes |  |  |
| `classes[].signature.inscriptions[].mods` | array of `mod` | yes |  |  |
| `classes[].signature.inscriptions[].sanity_cost_per_shot` | number | yes |  |  |
| `classes[].signature.inscriptions[].light_pool` | object | no |  | Inscribed shots leave a light pool (Phosphor). |
| `classes[].signature.inscriptions[].light_pool.radius_m` | number | yes | >= 0 |  |
| `classes[].signature.inscriptions[].light_pool.duration_s` | number | yes | >= 0 |  |
| `classes[].signature.max` | number | no |  |  |
| `classes[].signature.gain` | object | no |  |  |
| `classes[].signature.gain.per_melee_hit` | number | yes |  |  |
| `classes[].signature.gain.per_melee_hit_cap_per_attack` | number | yes |  |  |
| `classes[].signature.gain.per_kill` | number | yes |  |  |
| `classes[].signature.gain.per_2pct_max_life_taken` | number | yes |  |  |
| `classes[].signature.decay` | object | no |  |  |
| `classes[].signature.decay.delay_s` | number | yes |  |  |
| `classes[].signature.decay.per_s` | number | yes |  |  |
| `classes[].signature.sanity_shield` | object | no |  |  |
| `classes[].signature.sanity_shield.fervour_per_sanity_absorbed` | number | yes |  |  |
| `classes[].signature.sanity_shield.min_fervour_to_absorb` | number | yes |  |  |
| `classes[].signature.sanity_shield.absorbs` | string | yes |  |  |
| `classes[].signature.testify` | object | no |  |  |
| `classes[].signature.testify.min_fervour` | number | yes |  |  |
| `classes[].signature.testify.consumes` | string | yes |  |  |
| `classes[].signature.testify.radius_m` | number | yes |  |  |
| `classes[].signature.testify.damage_pct_of_main_hand` | number | yes |  |  |
| `classes[].signature.testify.extra_damage_pct_per_fervour_over_60` | number | yes |  |  |
| `classes[].signature.testify.stun_s` | number | yes |  |  |
| `classes[].signature.testify.heavy_enemy_poise_damage` | number | yes |  |  |
| `classes[].signature.testify.sanity_restored_per_10_fervour` | number | yes |  |  |
| `classes[].signature.testify.cooldown_s` | number | yes |  |  |
| `classes[].signature.testify.cast_time_s` | number | yes |  |  |
| `classes[].signature.per_10_fervour` | array of `mod` | no |  |  |

### `constellation.json` — The Constellation (passive tree)

Schema: `_schemas/constellation.schema.json`.

Edges are undirected. Allocation: a node is allocatable if adjacent to an allocated node; each class starts with its start node allocated. Other classes' start nodes cannot be taken or passed through (D62). Keystone rule flags are stats `keystone_*` with value 1. The validator checks the graph is connected and every class start can reach the root.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `coordinate_system` | string | yes |  |  |
| `points_available_in_slice` | integer | yes | >= 0 |  |
| `root_node` | string | yes | **ref** -> node | Centre node (The Pole That Moved). |
| `nodes` | array of object | yes | min 1 items |  |
| `nodes[].id` | string | yes | pattern `^node_[a-z0-9_]+$`; **id** (node) | Unique node id. |
| `nodes[].name` | string | yes |  |  |
| `nodes[].type` | string | yes | one of: `minor`, `notable`, `keystone`, `start` |  |
| `nodes[].x` | number | yes |  | Tree units, x right. |
| `nodes[].y` | number | yes |  | Tree units, y up (flip for screen). |
| `nodes[].cluster` | string | yes |  |  |
| `nodes[].class_start` | string or null | yes | **ref** -> class | Set on the 3 start nodes. |
| `nodes[].mods` | array of `mod` | yes |  |  |
| `nodes[].description` | string | yes |  |  |
| `edges` | array of object | yes | min 1 items | Undirected edges. |
| `edges[].from` | string | yes | **ref** -> node |  |
| `edges[].to` | string | yes | **ref** -> node |  |

### `rites.json` — Rites (active skills)

Schema: `_schemas/rites.schema.json`.

Behaviours are a tagged union on `type` (projectile, area, ground_effect, melee_arc, channel, dash, summon, trap, totem, buff, aura, curse); every behaviour field is optional except id/type. `payload`, `child`, `on_land` name payload / behaviour ids inside the same Rite. Insight `mods[].op` is either a skill-local stat (numeric `value`) or a bespoke op from `insight_ops` (with `ref`, `params` or `mods`). `params` objects are the only free-form maps; each is read by the handler named by its `op`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `formulas` | object | yes |  |  |
| `formulas.rite_level` | string | yes |  |  |
| `formulas.spell_or_base_damage` | string | yes |  |  |
| `formulas.attack_damage` | string | yes |  |  |
| `formulas.kind_base` | string | yes |  |  |
| `formulas.will_cost` | string | yes |  |  |
| `formulas.sanity_cost` | string | yes |  |  |
| `formulas.area` | string | yes |  |  |
| `formulas.more_vs_increased` | string | yes |  |  |
| `formulas.use_time` | string | yes |  |  |
| `formulas.insight_active` | string | yes |  |  |
| `rules` | object | yes |  |  |
| `rules.rite_level` | string | yes |  |  |
| `rules.unlock` | string | yes |  |  |
| `rules.class_lock` | string | yes |  |  |
| `rules.glyph_rules` | string | yes |  |  |
| `rules.respec` | string | yes |  |  |
| `rules.rite_level_cap` | number | yes |  |  |
| `rules.rite_slots` | number | yes |  |  |
| `rules.glyph_sockets_per_rite` | number | yes |  |  |
| `rules.slot_keybind_actions` | array of string | yes | items **ref** -> action |  |
| `acquisition` | object | yes |  |  |
| `acquisition.start` | string | yes |  |  |
| `acquisition.guaranteed` | array of object | yes |  |  |
| `acquisition.guaranteed[].what` | string | yes |  |  |
| `acquisition.guaranteed[].where` | string | yes |  |  |
| `acquisition.guaranteed[].why` | string | yes |  |  |
| `acquisition.rite_drop_chance_pct` | object | yes |  |  |
| `acquisition.rite_drop_chance_pct.normal` | number | yes |  |  |
| `acquisition.rite_drop_chance_pct.magic` | number | yes |  |  |
| `acquisition.rite_drop_chance_pct.rare` | number | yes |  |  |
| `acquisition.rite_drop_chance_pct.unique_monster` | number | yes |  |  |
| `acquisition.rite_drop_chance_pct.act_boss` | number | yes |  |  |
| `acquisition.rite_drop_chance_pct.chest` | number | yes |  |  |
| `acquisition.rite_drop_chance_pct.unseen_enemy_bonus_mult` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct` | object | yes |  |  |
| `acquisition.glyph_drop_chance_pct.normal` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct.magic` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct.rare` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct.unique_monster` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct.act_boss` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct.chest` | number | yes |  |  |
| `acquisition.glyph_drop_chance_pct.unseen_enemy_bonus_mult` | number | yes |  |  |
| `acquisition.smart_loot` | string | yes |  |  |
| `acquisition.rite_unlock_level_slack` | integer | yes | >= 0 | Rite drops need unlock_level <= area_level + this (2). |
| `acquisition.unowned_rite_weight_mult` | number | yes | > 0 | Weight of Rites the player does not own (owned = 1); 4. |
| `acquisition.glyph_roll` | string | yes |  |  |
| `acquisition.vendor` | string | yes |  |  |
| `acquisition.item_shape` | string | yes |  |  |
| `tags` | array of object | yes |  |  |
| `tags[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (rite_tag) | Unique rite_tag id. |
| `statuses` | array of object | yes |  |  |
| `statuses[].id` | string | yes | pattern `^status_[a-z0-9_]+$`; **id** (status) | Unique status id. |
| `statuses[].source_rite` | string | yes | **ref** -> rite |  |
| `insight_ops` | array of object | yes |  |  |
| `insight_ops[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (insight_op) | Unique insight_op id. |
| `insight_ops[].description` | string | yes |  |  |
| `weapon_props` | array of string | yes |  |  |
| `rites` | array of object | yes | min 1 items |  |
| `rites[].id` | string | yes | pattern `^rite_[a-z0-9_]+$`; **id** (rite) | Unique rite id. |
| `rites[].name` | string | yes |  |  |
| `rites[].class_id` | string | yes | **ref** -> class |  |
| `rites[].unlock_level` | integer | yes | >= 1; <= 100 |  |
| `rites[].default_slot` | integer or null | yes | >= 1; <= 6 | Default Rite slot 1-6 (null = not slotted by default). |
| `rites[].tags` | array of string | yes | min 1 items; items **ref** -> rite_tag |  |
| `rites[].damage_types` | array of string | yes | items one of: `physical`, `fire`, `cold`, `lightning`, `eldritch` |  |
| `rites[].description` | string | yes |  |  |
| `rites[].use` | object | yes |  |  |
| `rites[].use.type` | string | yes | one of: `attack`, `spell`, `self` |  |
| `rites[].use.use_time_s` | number | yes |  |  |
| `rites[].use.cooldown_s` | number | yes |  |  |
| `rites[].use.cost_will` | number | yes |  |  |
| `rites[].use.cost_sanity` | number | yes |  |  |
| `rites[].use.cost_will_per_s` | number | no |  |  |
| `rites[].use.tick_s` | number | no |  |  |
| `rites[].use.channel_move_speed_pct` | number | no |  |  |
| `rites[].use.rounds_per_use` | number | no |  |  |
| `rites[].use.requires_weapon` | string | no |  |  |
| `rites[].use.weapon_prop` | string | no | one of: `revolver`, `shotgun`, `tommy_gun`, `bottle`, `dynamite`, `flask`, `reliquary`, `handbell`, `spectral_anchor` |  |
| `rites[].use.rounds_per_tick` | number | no |  |  |
| `rites[].use.combo` | array of object | no |  |  |
| `rites[].use.combo[].step` | number | yes |  |  |
| `rites[].use.combo[].use_time_s` | number | yes |  |  |
| `rites[].use.combo[].weapon_damage_pct_mult` | number | yes |  |  |
| `rites[].use.combo[].anim` | string | yes |  |  |
| `rites[].use.combo[].stagger_more_pct` | number | no |  |  |
| `rites[].use.combo_reset_s` | number | no |  |  |
| `rites[].targeting` | object | yes |  |  |
| `rites[].targeting.mode` | string | yes | one of: `direction`, `ground`, `self`, `target_enemy` |  |
| `rites[].targeting.range_m` | number | yes | >= 0 |  |
| `rites[].behaviours` | array of object | yes | min 1 items |  |
| `rites[].behaviours[].id` | string | yes |  |  |
| `rites[].behaviours[].type` | string | yes | one of: `projectile`, `area`, `ground_effect`, `melee_arc`, `channel`, `dash`, `summon`, `trap`, `totem`, `buff`, `aura`, `curse` | Behaviour discriminator. |
| `rites[].behaviours[].payload` | string or null | no |  | Payload id in this Rite (null for none). |
| `rites[].behaviours[].count` | number | no |  |  |
| `rites[].behaviours[].speed_mps` | number | no |  |  |
| `rites[].behaviours[].spread_deg` | number | no |  |  |
| `rites[].behaviours[].pierce` | number | no |  |  |
| `rites[].behaviours[].chain` | number | no |  |  |
| `rites[].behaviours[].hit_radius_m` | number | no |  |  |
| `rites[].behaviours[].max_range_m` | number | no |  |  |
| `rites[].behaviours[].shape` | string | no |  |  |
| `rites[].behaviours[].radius_m` | number | no |  |  |
| `rites[].behaviours[].delay_s` | number | no |  |  |
| `rites[].behaviours[].anchor` | string | no |  |  |
| `rites[].behaviours[].status` | string | no | **ref** -> status |  |
| `rites[].behaviours[].duration_s` | number | no |  |  |
| `rites[].behaviours[].duration_per_level_s` | number | no |  |  |
| `rites[].behaviours[].mode` | string | no |  |  |
| `rites[].behaviours[].max_distance_m` | number | no |  |  |
| `rites[].behaviours[].requires_navmesh` | boolean | no |  |  |
| `rites[].behaviours[].phases_through_enemies` | boolean | no |  |  |
| `rites[].behaviours[].minion` | string | no |  |  |
| `rites[].behaviours[].count_add_at_level` | object | no |  |  |
| `rites[].behaviours[].count_add_at_level.10` | number | yes |  |  |
| `rites[].behaviours[].count_add_at_level.16` | number | yes |  |  |
| `rites[].behaviours[].spawn_radius_m` | number | no |  |  |
| `rites[].behaviours[].resummon_rule` | string | no |  |  |
| `rites[].behaviours[].subtype` | string | no |  |  |
| `rites[].behaviours[].strikes` | number | no |  |  |
| `rites[].behaviours[].strike_radius_m` | number | no |  |  |
| `rites[].behaviours[].strike_warning_s` | number | no |  |  |
| `rites[].behaviours[].strike_targeting` | string | no |  |  |
| `rites[].behaviours[].target` | string | no |  |  |
| `rites[].behaviours[].trigger` | string | no |  |  |
| `rites[].behaviours[].tick_s` | number | no |  |  |
| `rites[].behaviours[].child` | string | no |  |  |
| `rites[].behaviours[].length_m` | number | no |  |  |
| `rites[].behaviours[].angle_deg` | number | no |  |  |
| `rites[].behaviours[].max_instances` | number | no |  |  |
| `rites[].behaviours[].stacking` | string | no |  |  |
| `rites[].behaviours[].same_target_multi_hit` | boolean | no |  |  |
| `rites[].behaviours[].knockback` | object | no |  |  |
| `rites[].behaviours[].knockback.min_hits` | number | yes |  |  |
| `rites[].behaviours[].knockback.distance_m` | number | yes |  |  |
| `rites[].behaviours[].invulnerable` | boolean | no |  |  |
| `rites[].behaviours[].fire_at_s` | number | no |  |  |
| `rites[].behaviours[].flight_time_s` | number | no |  |  |
| `rites[].behaviours[].arc_height_m` | number | no |  |  |
| `rites[].behaviours[].on_land` | array of string | no |  |  |
| `rites[].behaviours[].windup_s` | number | no |  |  |
| `rites[].behaviours[].spread_ramp_to_deg` | number | no |  |  |
| `rites[].behaviours[].spread_ramp_s` | number | no |  |  |
| `rites[].behaviours[].arm_time_s` | number | no |  |  |
| `rites[].behaviours[].trigger_radius_m` | number | no |  |  |
| `rites[].behaviours[].blast_radius_m` | number | no |  |  |
| `rites[].behaviours[].throw_flight_s` | number | no |  |  |
| `rites[].behaviours[].on_hit_apply` | string | no | **ref** -> status |  |
| `rites[].behaviours[].range_m` | number | no |  |  |
| `rites[].behaviours[].arc_deg` | number | no |  |  |
| `rites[].behaviours[].max_targets` | number | no |  |  |
| `rites[].behaviours[].hits_on_return` | boolean | no |  |  |
| `rites[].behaviours[].offset_m` | number | no |  |  |
| `rites[].behaviours[].hit_at_s` | number | no |  |  |
| `rites[].behaviours[].min_distance_m` | number | no |  |  |
| `rites[].behaviours[].air_time_s` | number | no |  |  |
| `rites[].behaviours[].untargetable_by` | string | no |  |  |
| `rites[].behaviours[].life_pct_of_owner_max` | number | no |  |  |
| `rites[].behaviours[].pulse_s` | number | no |  |  |
| `rites[].behaviours[].pulse_radius_m` | number | no |  |  |
| `rites[].behaviours[].taunt_radius_m` | number | no |  |  |
| `rites[].behaviours[].taunt_every_s` | number | no |  |  |
| `rites[].growth_pct_per_level` | number | yes | >= 0 |  |
| `rites[].payloads` | array of object | yes |  |  |
| `rites[].payloads[].id` | string | yes |  | Payload id, unique within the Rite. |
| `rites[].payloads[].kind` | string | yes | one of: `spell`, `attack`, `base`, `minion`, `ward`, `none` |  |
| `rites[].payloads[].damage` | array of `damage_range` | no |  |  |
| `rites[].payloads[].ailments` | array of object | no |  |  |
| `rites[].payloads[].ailments[].ailment` | string | yes | one of: `bleed`, `burn`, `chill`, `freeze`, `shock`, `dread` |  |
| `rites[].payloads[].ailments[].chance_pct` | number | yes | >= 0; <= 100 |  |
| `rites[].payloads[].stagger_pct` | number | no |  |  |
| `rites[].payloads[].knockup` | boolean | no |  |  |
| `rites[].payloads[].ground_effect` | object | no |  |  |
| `rites[].payloads[].ground_effect.duration_s` | number | yes |  |  |
| `rites[].payloads[].ground_effect.radius_m` | number | yes |  |  |
| `rites[].payloads[].ground_effect.applies_ailment` | string | yes | one of: `bleed`, `burn`, `chill`, `freeze`, `shock`, `dread` |  |
| `rites[].payloads[].scale_of` | string | no |  | Payload id in the same Rite whose level-scaled damage this one copies. |
| `rites[].payloads[].damage_more_pct` | number | no |  |  |
| `rites[].payloads[].status_mods` | array of `mod` | no |  |  |
| `rites[].payloads[].ward_flat` | number | no |  |  |
| `rites[].payloads[].ward_pct_of_max_will` | number | no |  |  |
| `rites[].payloads[].dot_per_s` | array of `damage_range` | no |  |  |
| `rites[].payloads[].weapon_damage_pct` | number | no |  |  |
| `rites[].payloads[].weapon_damage_pct_per_level` | number | no |  |  |
| `rites[].payloads[].area_radius_m` | number | no |  |  |
| `rites[].payloads[].weapon_damage_convert` | object | no |  |  |
| `rites[].payloads[].weapon_damage_convert.to` | string | yes | one of: `physical`, `fire`, `cold`, `lightning`, `eldritch` |  |
| `rites[].payloads[].weapon_damage_convert.pct` | number | yes |  |  |
| `rites[].payloads[].knockback_m` | number | no |  |  |
| `rites[].payloads[].projectiles` | number | no |  |  |
| `rites[].payloads[].speed_mps` | number | no |  |  |
| `rites[].payloads[].max_range_m` | number | no |  |  |
| `rites[].payloads[].status` | object | no |  |  |
| `rites[].payloads[].status.status` | string | yes | **ref** -> status |  |
| `rites[].payloads[].status.duration_s` | number | yes |  |  |
| `rites[].payloads[].status.max_marked` | number | no |  |  |
| `rites[].payloads[].status.mods` | array of `mod` | yes |  |  |
| `rites[].payloads[].status.on_death` | object | no |  |  |
| `rites[].payloads[].status.on_death.refund_will_pct_of_cost` | number | yes |  |  |
| `rites[].payloads[].status.on_death.restore_sanity` | number | yes |  |  |
| `rites[].payloads[].status.substitute_mods` | array of `mod` | no |  |  |
| `rites[].payloads[].on_use` | object | no |  |  |
| `rites[].payloads[].on_use.restore_sanity` | number | yes |  |  |
| `rites[].payloads[].shape` | string | no |  |  |
| `rites[].payloads[].length_m` | number | no |  |  |
| `rites[].payloads[].angle_deg` | number | no |  |  |
| `rites[].payloads[].width_m` | number | no |  |  |
| `rites[].payloads[].delay_s` | number | no |  |  |
| `rites[].payloads[].pull` | object | no |  |  |
| `rites[].payloads[].pull.radius_m` | number | yes |  |  |
| `rites[].payloads[].pull.distance_m` | number | yes |  |  |
| `rites[].payloads[].recoup_duration_s` | number | no |  |  |
| `rites[].payloads[].taunt_s` | number | no |  |  |
| `rites[].payloads[].affects` | string | no |  |  |
| `rites[].payloads[].arc_deg` | number | no |  |  |
| `rites[].payloads[].range_m` | number | no |  |  |
| `rites[].insight` | array of object | yes |  |  |
| `rites[].insight[].sanity_state` | string | yes | one of: `lucid`, `unsettled`, `fractured`, `mad`, `breakdown` |  |
| `rites[].insight[].insight_level_min` | integer | yes | >= 1; <= 3 |  |
| `rites[].insight[].text` | string | yes |  |  |
| `rites[].insight[].mods` | array of object | yes |  |  |
| `rites[].insight[].mods[].op` | string | yes | **ref** -> stat or insight_op | Skill-local stat id (stats.json scope skill_local) or an insight_ops id. |
| `rites[].insight[].mods[].value` | number | no |  |  |
| `rites[].insight[].mods[].ref` | string | no |  | Payload / behaviour / target id the op refers to. |
| `rites[].insight[].mods[].params` | object | no | free-form object | Free-form parameter object read by a named handler. |
| `rites[].insight[].mods[].mods` | array of `mod` | no |  |  |
| `rites[].minion` | object | no |  |  |
| `rites[].minion.id` | string | yes | pattern `^minion_[a-z0-9_]+$`; **id** (minion) | Unique minion id. |
| `rites[].minion.life` | number | yes |  |  |
| `rites[].minion.life_growth_pct` | number | yes |  |  |
| `rites[].minion.attack_time_s` | number | yes |  |  |
| `rites[].minion.melee_range_m` | number | yes |  |  |
| `rites[].minion.move_speed_mps` | number | yes |  |  |
| `rites[].minion.armour` | number | yes |  |  |
| `rites[].minion.follow_radius_m` | number | yes |  |  |
| `rites[].minion.aggro_radius_m` | number | yes |  |  |
| `rites[].minion.leash_m` | number | yes |  |  |
| `rites[].minion.leash_rule` | string | yes |  |  |
| `rites[].presentation` | object | yes |  |  |
| `rites[].presentation.anim` | string | yes |  |  |
| `rites[].presentation.anim_notes` | string | yes |  |  |
| `rites[].presentation.weapon_prop` | null or string | yes |  |  |
| `rites[].presentation.vfx` | string | yes |  |  |
| `rites[].presentation.sfx` | string | yes |  |  |
| `rites[].presentation.telegraph` | string | yes |  |  |
| `rites[].ai` | object | yes |  |  |
| `rites[].ai.enemy_reusable` | boolean | yes |  |  |
| `rites[].ai.enemy_notes` | string | yes |  |  |
| `rites[].ai.bot_hint` | string | yes |  |  |
| `rites[].level_table` | array of object | yes | min 20 items; max 20 items | One row per Rite level 1..20. |
| `rites[].level_table[].level` | integer | yes | >= 1; <= 20 |  |
| `rites[].level_table[].cost_will` | number | no |  |  |
| `rites[].level_table[].payloads` | array of object | yes |  |  |
| `rites[].level_table[].payloads[].payload` | string | yes |  |  |
| `rites[].level_table[].payloads[].damage` | array of `damage_range` | no |  |  |
| `rites[].level_table[].payloads[].damage_taken_pct` | number | no |  |  |
| `rites[].level_table[].payloads[].ward_flat` | number | no |  |  |
| `rites[].level_table[].payloads[].ward_pct_of_max_will` | number | no |  |  |
| `rites[].level_table[].payloads[].dot_per_s` | array of `damage_range` | no |  |  |
| `rites[].level_table[].payloads[].weapon_damage_pct` | number | no |  |  |
| `rites[].level_table[].duration_s` | number | no |  |  |
| `rites[].level_table[].minion_life` | number | no |  |  |
| `rites[].level_table[].minion_count` | number | no |  |  |
| `rites[].level_table[].cost_will_per_s` | number | no |  |  |

### `glyphs.json` — Glyphs (support gems)

Schema: `_schemas/glyphs.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `glyphs` | array of object | yes | min 1 items |  |
| `glyphs[].id` | string | yes | pattern `^glyph_[a-z0-9_]+$`; **id** (glyph) | Unique glyph id. |
| `glyphs[].name` | string | yes |  |  |
| `glyphs[].allowed_tags` | array of string | yes | min 1 items; items **ref** -> rite_tag or any |  |
| `glyphs[].excluded_tags` | array of string | yes | items **ref** -> rite_tag |  |
| `glyphs[].effect_text` | string | yes |  |  |
| `glyphs[].mods` | array of object | yes | min 1 items |  |
| `glyphs[].mods[].op` | string | yes | **ref** -> stat | Skill-local stat id. |
| `glyphs[].mods[].value` | number | no |  |  |
| `glyphs[].mods[].params` | object | no | free-form object | Free-form parameter object read by a named handler. |
| `glyphs[].cost_mult_pct` | number | yes | > 0 |  |
| `glyphs[].min_drop_level` | integer | yes | >= 1 |  |
| `glyphs[].notes` | string | yes |  |  |

### `item_bases.json` — Item base types

Schema: `_schemas/item_bases.schema.json`.

Item tags (bases[].tags) are the vocabulary for affix allowed_tags. Gun chambers/reload live in base_stats and apply to every class (D60). Canes are one-handed (D53). One ground mesh per item_class (D50).

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `item_classes` | array of object | yes |  |  |
| `item_classes[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (item_class) | Unique item_class id. |
| `item_classes[].category` | string | yes | one of: `weapon`, `off_hand`, `armour`, `accessory` |  |
| `item_classes[].name_group` | string | yes | one of: `weapon`, `firearm`, `tome`, `armour`, `off_hand`, `jewellery`, `charm` | Rare-name second-word list (name_lists.json). |
| `bases` | array of object | yes | min 1 items |  |
| `bases[].id` | string | yes | pattern `^base_[a-z0-9_]+$`; **id** (base) | Unique base id. |
| `bases[].name` | string | yes |  |  |
| `bases[].item_class` | string | yes | **ref** -> item_class |  |
| `bases[].category` | string | yes | one of: `weapon`, `off_hand`, `armour`, `accessory` |  |
| `bases[].equip_slots` | array of string | yes | min 1 items; items one of: `main_hand`, `off_hand`, `head`, `body`, `hands`, `feet`, `belt`, `amulet`, `ring_l`, `ring_r`, `charm` |  |
| `bases[].hands` | integer | yes | >= 1; <= 2 |  |
| `bases[].tags` | array of string | yes | min 1 items |  |
| `bases[].grid` | `grid` | yes |  |  |
| `bases[].drop_level` | integer | yes | >= 1; <= 100 |  |
| `bases[].level_req` | integer | yes | >= 1; <= 100 |  |
| `bases[].attr_req` | object | yes |  |  |
| `bases[].attr_req.str` | integer | no | >= 0 |  |
| `bases[].attr_req.dex` | integer | no | >= 0 |  |
| `bases[].attr_req.int` | integer | no | >= 0 |  |
| `bases[].base_stats` | object | yes |  | Base properties; weapons: physical_min/max, attacks_per_second, crit_chance_pct, range_m; firearms add chambers and reload_time_s; armour: armour/evasion/ward. |
| `bases[].base_stats.armour` | number | no | >= 0 |  |
| `bases[].base_stats.attacks_per_second` | number | no | >= 0 |  |
| `bases[].base_stats.chambers` | number | no | >= 0 |  |
| `bases[].base_stats.crit_chance_pct` | number | no | >= 0 |  |
| `bases[].base_stats.evasion` | number | no | >= 0 |  |
| `bases[].base_stats.physical_max` | number | no | >= 0 |  |
| `bases[].base_stats.physical_min` | number | no | >= 0 |  |
| `bases[].base_stats.range_m` | number | no | >= 0 |  |
| `bases[].base_stats.reload_time_s` | number | no | >= 0 |  |
| `bases[].base_stats.spell_weapon` | boolean | no |  |  |
| `bases[].base_stats.ward` | number | no | >= 0 |  |
| `bases[].implicits` | array of `rolled_mod` | yes |  |  |
| `bases[].drop_weight` | number | yes | > 0 |  |
| `bases[].vendor_base_value` | number | yes | >= 0 |  |
| `bases[].notes` | string | no |  |  |

### `affixes.json` — Item affixes

Schema: `_schemas/affixes.schema.json`.

Tiers are listed best-first (tier 1 = highest ilvl and values). The validator checks that a higher tier number never needs a higher ilvl or rolls higher values.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `rules` | object | yes |  |  |
| `rules.affix_count` | object | yes |  |  |
| `rules.affix_count.common` | `range2` | yes |  |  |
| `rules.affix_count.magic` | `range2` | yes |  |  |
| `rules.affix_count.rare` | `range2` | yes |  |  |
| `rules.affix_limits` | object | yes |  |  |
| `rules.affix_limits.magic` | object | yes |  |  |
| `rules.affix_limits.magic.prefix` | integer | yes | >= 0 |  |
| `rules.affix_limits.magic.suffix` | integer | yes | >= 0 |  |
| `rules.affix_limits.rare` | object | yes |  |  |
| `rules.affix_limits.rare.prefix` | integer | yes | >= 0 |  |
| `rules.affix_limits.rare.suffix` | integer | yes | >= 0 |  |
| `rules.magic_affix_count_weights` | array of object | yes |  |  |
| `rules.magic_affix_count_weights[].count` | integer | yes | >= 0 |  |
| `rules.magic_affix_count_weights[].weight` | number | yes | > 0 |  |
| `rules.rare_affix_count_weights` | array of object | yes |  |  |
| `rules.rare_affix_count_weights[].count` | integer | yes | >= 0 |  |
| `rules.rare_affix_count_weights[].weight` | number | yes | > 0 |  |
| `rules.tier_weights` | array of object | yes |  |  |
| `rules.tier_weights[].tier` | integer | yes | >= 1 |  |
| `rules.tier_weights[].weight` | number | yes | > 0 |  |
| `rules.magic_name_rule` | string | yes |  |  |
| `affixes` | array of object | yes | min 1 items |  |
| `affixes[].id` | string | yes | pattern `^affix_[a-z0-9_]+$`; **id** (affix) | Unique affix id. |
| `affixes[].name` | string | yes |  | Name part used in magic item names. |
| `affixes[].type` | string | yes | one of: `prefix`, `suffix` |  |
| `affixes[].group` | string | yes |  | Only one affix per group per item. |
| `affixes[].text` | string | yes |  | Tooltip template; {0}/{1} = rolled values in stats order. |
| `affixes[].allowed_tags` | array of string | yes | min 1 items; items **ref** -> item_tag |  |
| `affixes[].weight` | number | yes | > 0 |  |
| `affixes[].local` | boolean | yes |  | Applies to the item itself (local_* stats). |
| `affixes[].eldritch` | boolean | yes |  | Eldritch-tagged (Shard of the Hue reforge guarantees one). |
| `affixes[].sanity` | boolean | yes |  | Sanity-themed affix. |
| `affixes[].two_hand_multiplier` | number | no | > 0 |  |
| `affixes[].tag_multipliers` | array of object | no |  |  |
| `affixes[].tag_multipliers[].tag` | string | yes | **ref** -> item_tag |  |
| `affixes[].tag_multipliers[].mult` | number | yes | > 0 |  |
| `affixes[].item_class_multipliers` | array of object | no |  |  |
| `affixes[].item_class_multipliers[].item_class` | string | yes | **ref** -> item_class |  |
| `affixes[].item_class_multipliers[].mult` | number | yes | > 0 |  |
| `affixes[].same_roll` | boolean | no |  | All stats share one roll. |
| `affixes[].tiers` | array of object | yes | min 1 items |  |
| `affixes[].tiers[].tier` | integer | yes | >= 1 | 1 = best. |
| `affixes[].tiers[].ilvl` | integer | yes | >= 1; <= 100 | Minimum item level. |
| `affixes[].tiers[].stats` | array of object | yes | min 1 items |  |
| `affixes[].tiers[].stats[].stat` | string | yes | **ref** -> stat |  |
| `affixes[].tiers[].stats[].kind` | string | yes | one of: `flat`, `increased`, `more`, `override` |  |
| `affixes[].tiers[].stats[].min` | number | yes |  |  |
| `affixes[].tiers[].stats[].max` | number | yes |  |  |

### `uniques.json` — Eldritch Unique items

Schema: `_schemas/uniques.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `effects` | array of object | yes |  | Registry of unique effect handlers. |
| `effects[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (effect) | Unique effect id. |
| `effects[].description` | string | yes |  |  |
| `unused_lore_names` | array of object | yes |  |  |
| `unused_lore_names[].id` | string | yes | pattern `^uniq_` |  |
| `unused_lore_names[].name` | string | yes |  |  |
| `unused_lore_names[].flavor` | string | yes |  |  |
| `unused_lore_names[].hint` | string | yes |  |  |
| `uniques` | array of object | yes | min 1 items |  |
| `uniques[].id` | string | yes | pattern `^uniq_[a-z0-9_]+$`; **id** (unique) | Unique unique id. |
| `uniques[].name` | string | yes |  |  |
| `uniques[].base` | string | yes | **ref** -> base |  |
| `uniques[].drop_level` | integer | yes | >= 1; <= 100 |  |
| `uniques[].weight` | number | yes | >= 0 | World-drop weight; 0 allowed only when world_drop is false. |
| `uniques[].world_drop` | boolean | yes |  | False = encounter/quest only. |
| `uniques[].flavor` | string | yes |  |  |
| `uniques[].mods` | array of `rolled_mod` | yes |  |  |
| `uniques[].effects` | array of `effect` | yes |  |  |
| `uniques[].build_intent` | string | yes |  |  |
| `uniques[].draft_id` | string | yes |  | Id used in design/data_drafts/items.json. |
| `uniques[].lore_hint` | string | yes |  |  |

### `reagents.json` — Reagents (crafting currency)

Schema: `_schemas/reagents.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `reagents` | array of object | yes | min 1 items |  |
| `reagents[].id` | string | yes | pattern `^reag_[a-z0-9_]+$`; **id** (reagent) | Unique reagent id. |
| `reagents[].name` | string | yes |  |  |
| `reagents[].stack` | integer | yes | >= 1 |  |
| `reagents[].drop_weight` | number | yes | > 0 |  |
| `reagents[].min_ilvl` | integer | yes | >= 1 |  |
| `reagents[].vendor_buy` | number or null | yes | >= 0 | Price when bought from Pell; null = not sold. |
| `reagents[].vendor_sell` | number | yes | >= 0 |  |
| `reagents[].vendor_stocks` | boolean | yes |  |  |
| `reagents[].rule` | string | yes | one of: `add_affix_rare`, `hue_touch`, `identify`, `remove_random_affix`, `reroll_affixes`, `scour`, `upgrade_common_to_magic`, `upgrade_magic_to_rare` | Crafting handler. |
| `reagents[].targets` | array of string | yes | min 1 items; items one of: `common`, `magic`, `rare`, `unique`, `unidentified` |  |
| `reagents[].text` | string | yes |  |  |
| `reagents[].flavor` | string | yes |  |  |
| `reagents[].sanity_cost` | number | no | >= 0 |  |
| `reagents[].unseen_weight_mult` | number | no | > 0 |  |
| `reagents[].always` | string | no |  |  |
| `reagents[].outcomes` | array of object | no |  |  |
| `reagents[].outcomes[].id` | string | yes |  |  |
| `reagents[].outcomes[].weight` | number | yes | > 0 |  |
| `reagents[].outcomes[].text` | string | yes |  |  |
| `reagents[].outcomes[].affix_count` | `range2` | no |  | `hue_reforge`: affix count [min, max] of the rerolled rare ([4, 6]). |
| `reagents[].hue_implicits` | array of `rolled_mod` | no |  |  |

### `tonics.json` — Tonics (healing flasks)

Schema: `_schemas/tonics.schema.json`.

D25: the sanity tonic is Laudanum (base_tonic_laudanum). Two tonic slots bound to tonic_1 / tonic_2.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `rules` | object | yes |  |  |
| `rules.tonic_slots` | number | yes |  |  |
| `rules.rarities_allowed` | array of string | yes |  |  |
| `rules.drop_magic_chance_pct` | number | yes |  |  |
| `rules.drop_base_selection` | string | yes |  |  |
| `rules.magic_affix_limits` | object | yes |  |  |
| `rules.magic_affix_limits.prefix` | number | yes |  |  |
| `rules.magic_affix_limits.suffix` | number | yes |  |  |
| `rules.grid` | object | yes |  |  |
| `rules.grid.w` | number | yes |  |  |
| `rules.grid.h` | number | yes |  |  |
| `rules.life_tonic_sanity_instant` | number | yes |  |  |
| `rules.keybind_actions` | array of string | yes | items **ref** -> action |  |
| `rules.charges_source` | string | yes |  |  |
| `rules.refill_full_at` | array of string | yes |  |  |
| `bases` | array of object | yes | min 1 items |  |
| `bases[].id` | string | yes | pattern `^base_tonic_[a-z0-9_]+$`; **id** (tonic) | Unique tonic id. |
| `bases[].name` | string | yes |  |  |
| `bases[].kind` | string | yes | one of: `life`, `will`, `sanity`, `hybrid` |  |
| `bases[].drop_level` | integer | yes | >= 1 |  |
| `bases[].recover` | object | yes |  |  |
| `bases[].recover.life_pct_of_max` | number | no | >= 0; <= 100 |  |
| `bases[].recover.will_pct_of_max` | number | no | >= 0; <= 100 |  |
| `bases[].recover.sanity` | number | no | >= 0; <= 100 |  |
| `bases[].recover.sanity_instant` | number | no | >= 0; <= 100 |  |
| `bases[].duration_s` | number | yes | >= 0 |  |
| `bases[].max_charges` | integer | yes | >= 1 |  |
| `bases[].charges_per_use` | integer | yes | >= 1 |  |
| `bases[].vendor_base_value` | number | yes | >= 0 |  |
| `bases[].side_effect` | object | no |  |  |
| `bases[].side_effect.mods` | array of `mod` | yes |  |  |
| `bases[].side_effect.duration_s` | number | yes | >= 0 |  |
| `bases[].side_effect.text` | string | yes |  |  |
| `affixes` | array of object | yes |  |  |
| `affixes[].id` | string | yes | pattern `^affix_tonic_[a-z0-9_]+$`; **id** (tonic_affix) | Unique tonic_affix id. |
| `affixes[].name` | string | yes |  |  |
| `affixes[].type` | string | yes | one of: `prefix`, `suffix` |  |
| `affixes[].text` | string | yes |  |  |
| `affixes[].ilvl` | integer | yes | >= 1 |  |
| `affixes[].weight` | number | yes | > 0 |  |
| `affixes[].mod` | object | yes |  |  |
| `affixes[].mod.stat` | string | yes | **ref** -> stat |  |
| `affixes[].mod.kind` | string | yes | one of: `flat`, `increased`, `more`, `override` |  |
| `affixes[].mod.min` | number | yes |  |  |
| `affixes[].mod.max` | number | yes |  |  |

### `loot_tables.json` — Loot tables and drop rules

Schema: `_schemas/loot_tables.schema.json`.

Regular monsters use lt_monster_<rarity>. Elites/bosses/named use enemies[].loot_table (kind encounter), which replaces the rarity table. Zone chests reference chest tables. D29: sanity_state_rarity_bonus_pct is accepted (Unsettled +5, Fractured +15, Mad +30).

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `rules` | object | yes |  |  |
| `rules.item_level` | string | yes |  |  |
| `rules.rarity_weights` | object | yes |  |  |
| `rules.rarity_weights.common` | number | yes | >= 0 |  |
| `rules.rarity_weights.magic` | number | yes | >= 0 |  |
| `rules.rarity_weights.rare` | number | yes | >= 0 |  |
| `rules.rarity_weights.unique` | number | yes | >= 0 |  |
| `rules.rarity_formula` | string | yes |  |  |
| `rules.ilvl_curve` | object | yes |  |  |
| `rules.ilvl_curve.base` | number | yes |  |  |
| `rules.ilvl_curve.per_ilvl` | number | yes |  |  |
| `rules.ilvl_curve.max` | number | yes |  |  |
| `rules.quantity_formula` | string | yes |  |  |
| `rules.category_weights` | object | yes |  |  |
| `rules.category_weights.weapon` | number | yes |  |  |
| `rules.category_weights.off_hand` | number | yes |  |  |
| `rules.category_weights.armour` | number | yes |  |  |
| `rules.category_weights.accessory` | number | yes |  |  |
| `rules.smart_loot` | object | yes |  |  |
| `rules.smart_loot.primary_attribute_weight_mult` | number | yes |  |  |
| `rules.smart_loot.text` | string | yes |  |  |
| `rules.unseen_bonus` | object | yes |  |  |
| `rules.unseen_bonus.rarity_bonus_pct` | number | yes |  |  |
| `rules.unseen_bonus.quantity_bonus_pct` | number | yes |  |  |
| `rules.unseen_bonus.min_drop_rarity` | string | yes |  |  |
| `rules.unseen_bonus.reagent_chance_mult` | number | yes |  |  |
| `rules.unseen_bonus.hue_shard_weight_mult` | number | yes |  |  |
| `rules.sanity_state_rarity_bonus_pct` | array of object | yes |  |  |
| `rules.sanity_state_rarity_bonus_pct[].sanity_state` | string | yes | one of: `lucid`, `unsettled`, `fractured`, `mad`, `breakdown` |  |
| `rules.sanity_state_rarity_bonus_pct[].pct` | number | yes | >= 0 |  |
| `rules.gold` | object | yes |  |  |
| `rules.gold.currency` | string | yes |  |  |
| `rules.gold.symbol` | string | yes |  |  |
| `rules.gold.formula` | string | yes |  |  |
| `rules.gold.base` | number | yes | >= 0 | Dollars = max(1, round((base + per_ilvl·ilvl) × gold_mult × uniform(roll))). |
| `rules.gold.per_ilvl` | number | yes | >= 0 |  |
| `rules.gold.roll` | `range2` | yes |  | Uniform roll multiplier [0.6, 1.4]. |
| `rules.gold_autopickup_radius_m` | number | yes |  |  |
| `rules.label_show_rule` | string | yes |  |  |
| `rules.world_unique_rule` | string | yes |  |  |
| `rules.presentation` | object | yes |  |  |
| `rules.presentation.common` | object | yes |  |  |
| `rules.presentation.common.label_text` | string | yes |  |  |
| `rules.presentation.common.label_bg` | string | yes |  |  |
| `rules.presentation.common.beam` | null | yes |  |  |
| `rules.presentation.common.minimap_icon` | null | yes |  |  |
| `rules.presentation.common.drop_sfx` | string | yes |  |  |
| `rules.presentation.common.notes` | string | yes |  |  |
| `rules.presentation.magic` | object | yes |  |  |
| `rules.presentation.magic.label_text` | string | yes |  |  |
| `rules.presentation.magic.label_bg` | string | yes |  |  |
| `rules.presentation.magic.label_border` | string | yes |  |  |
| `rules.presentation.magic.beam` | null | yes |  |  |
| `rules.presentation.magic.minimap_icon` | null | yes |  |  |
| `rules.presentation.magic.drop_sfx` | string | yes |  |  |
| `rules.presentation.rare` | object | yes |  |  |
| `rules.presentation.rare.label_text` | string | yes |  |  |
| `rules.presentation.rare.label_bg` | string | yes |  |  |
| `rules.presentation.rare.label_border` | string | yes |  |  |
| `rules.presentation.rare.beam` | object | yes |  |  |
| `rules.presentation.rare.beam.color` | string | yes |  |  |
| `rules.presentation.rare.beam.height_m` | number | yes |  |  |
| `rules.presentation.rare.beam.pulse` | boolean | yes |  |  |
| `rules.presentation.rare.minimap_icon` | string | yes |  |  |
| `rules.presentation.rare.drop_sfx` | string | yes |  |  |
| `rules.presentation.unique` | object | yes |  |  |
| `rules.presentation.unique.label_text` | string | yes |  |  |
| `rules.presentation.unique.label_text_alt` | string | yes |  |  |
| `rules.presentation.unique.label_bg` | string | yes |  |  |
| `rules.presentation.unique.label_border` | string | yes |  |  |
| `rules.presentation.unique.beam` | object | yes |  |  |
| `rules.presentation.unique.beam.color` | string | yes |  |  |
| `rules.presentation.unique.beam.height_m` | number | yes |  |  |
| `rules.presentation.unique.beam.pulse` | boolean | yes |  |  |
| `rules.presentation.unique.beam.ground_ring` | boolean | yes |  |  |
| `rules.presentation.unique.minimap_icon` | string | yes |  |  |
| `rules.presentation.unique.drop_sfx` | string | yes |  |  |
| `rules.presentation.unique.camera` | string | yes |  |  |
| `rules.presentation.reagent` | object | yes |  |  |
| `rules.presentation.reagent.label_text` | string | yes |  |  |
| `rules.presentation.reagent.label_bg` | string | yes |  |  |
| `rules.presentation.reagent.beam` | null | yes |  |  |
| `rules.presentation.reagent.drop_sfx` | string | yes |  |  |
| `rules.presentation.reagent_rare` | object | yes |  |  |
| `rules.presentation.reagent_rare.applies_to` | array of string | yes |  |  |
| `rules.presentation.reagent_rare.label_text` | string | yes |  |  |
| `rules.presentation.reagent_rare.beam` | object | yes |  |  |
| `rules.presentation.reagent_rare.beam.color` | string | yes |  |  |
| `rules.presentation.reagent_rare.beam.height_m` | number | yes |  |  |
| `rules.presentation.reagent_rare.drop_sfx` | string | yes |  |  |
| `rules.presentation.hue_shard` | object | yes |  |  |
| `rules.presentation.hue_shard.label_text` | string | yes |  |  |
| `rules.presentation.hue_shard.beam` | object | yes |  |  |
| `rules.presentation.hue_shard.beam.color` | string | yes |  |  |
| `rules.presentation.hue_shard.beam.height_m` | number | yes |  |  |
| `rules.presentation.hue_shard.drop_sfx` | string | yes |  |  |
| `rules.presentation.gold` | object | yes |  |  |
| `rules.presentation.gold.label_text` | string | yes |  |  |
| `rules.presentation.gold.beam` | null | yes |  |  |
| `rules.presentation.gold.drop_sfx` | string | yes |  |  |
| `rules.presentation.gold.pickup_sfx` | string | yes |  |  |
| `rules.presentation.tonic` | object | yes |  |  |
| `rules.presentation.tonic.label_text` | string | yes |  |  |
| `rules.presentation.tonic.beam` | null | yes |  |  |
| `rules.presentation.tonic.drop_sfx` | string | yes |  |  |
| `rules.presentation.unidentified` | object | yes |  |  |
| `rules.presentation.unidentified.name_display` | string | yes |  |  |
| `rules.presentation.unidentified.label_text` | string | yes |  |  |
| `tables` | array of object | yes | min 1 items |  |
| `tables[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (loot_table) | Unique loot_table id. |
| `tables[].kind` | string | yes | one of: `monster`, `chest`, `encounter` |  |
| `tables[].name` | string | no |  |  |
| `tables[].source_enemy` | string | no | **ref** -> enemy |  |
| `tables[].monster_rarity` | string | no | one of: `normal`, `magic`, `rare`, `unique`, `boss` |  |
| `tables[].item_pulls` | integer | yes | >= 0 |  |
| `tables[].item_chance_pct` | number | yes | >= 0; <= 100 |  |
| `tables[].guaranteed` | array of object | yes |  |  |
| `tables[].guaranteed[].min_rarity` | string | yes | one of: `common`, `magic`, `rare`, `unique` |  |
| `tables[].guaranteed[].count` | integer | yes | >= 1 |  |
| `tables[].guaranteed[].category` | string | no | one of: `weapon`, `off_hand`, `armour`, `accessory` |  |
| `tables[].guaranteed[].class_appropriate` | boolean | no |  |  |
| `tables[].rarity_bonus_pct` | number | yes | >= 0 |  |
| `tables[].quantity_bonus_pct` | number | yes | >= 0 |  |
| `tables[].gold_chance_pct` | number | yes | >= 0; <= 100 |  |
| `tables[].gold_mult` | number | yes | >= 0 |  |
| `tables[].reagent_chance_pct` | number | yes | >= 0; <= 100 |  |
| `tables[].reagent_pulls` | integer | yes | >= 0 |  |
| `tables[].reagent_guaranteed` | integer | no | >= 0 |  |
| `tables[].tonic_chance_pct` | number | yes | >= 0; <= 100 |  |
| `tables[].unique_weight_mult` | number | no | > 0 |  |
| `tables[].hue_shard_chance_pct` | number | no | >= 0; <= 100 |  |
| `tables[].visible_at_or_below` | string | no | one of: `lucid`, `unsettled`, `fractured`, `mad`, `breakdown` |  |
| `tables[].first_kill_extra_unique_rolls` | integer | no | >= 0 |  |
| `tables[].guaranteed_glyphs` | integer | no | >= 0 |  |
| `tables[].quest_items` | array of string | no | items **ref** -> quest_item |  |
| `tables[].unique_pool` | object | no |  |  |
| `tables[].unique_pool.first_kill_chance_pct` | number | yes | >= 0; <= 100 |  |
| `tables[].unique_pool.chance_pct` | number | yes | >= 0; <= 100 |  |
| `tables[].unique_pool.entries` | array of object | yes | min 1 items |  |
| `tables[].unique_pool.entries[].unique` | string | yes | **ref** -> unique |  |
| `tables[].unique_pool.entries[].weight` | number | yes | > 0 |  |
| `tables[].notes` | string | no |  |  |

### `vendors.json` — Vendors

Schema: `_schemas/vendors.schema.json`.

D42: the hub vendor sells every Rite the player's level allows. Reagent buy/sell prices live in reagents.json.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | number | yes |  |  |
| `vendors` | array of object | yes |  |  |
| `vendors[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (vendor) | Unique vendor id. |
| `vendors[].npc` | string | yes | **ref** -> npc |  |
| `vendors[].zone` | string | yes | **ref** -> zone |  |
| `vendors[].item_value_formula` | string | yes |  |  |
| `vendors[].value_coefficients` | object | yes |  | Numbers of item_value_formula. |
| `vendors[].value_coefficients.ilvl_coef` | number | yes | >= 0 | 0.05 |
| `vendors[].value_coefficients.affix_coef` | number | yes | >= 0 | 0.08 |
| `vendors[].value_coefficients.unique_affix_equivalent` | integer | yes | >= 0 | Uniques count as this many affixes (4). |
| `vendors[].rarity_mult` | object | yes |  |  |
| `vendors[].rarity_mult.common` | number | yes | > 0 |  |
| `vendors[].rarity_mult.magic` | number | yes | > 0 |  |
| `vendors[].rarity_mult.rare` | number | yes | > 0 |  |
| `vendors[].rarity_mult.unique` | number | yes | > 0 |  |
| `vendors[].sell_to_vendor` | string | yes |  |  |
| `vendors[].sell_factor` | number | yes | > 0 | Sell = max(1, floor(value × sell_factor)). |
| `vendors[].unidentified_sell_factor` | number | yes | > 0 | Extra multiplier when unidentified. |
| `vendors[].buy_from_vendor` | string | yes |  |  |
| `vendors[].buy_factor` | number | yes | > 0 | Buy = ceil(value × buy_factor). |
| `vendors[].buyback` | object | yes |  |  |
| `vendors[].buyback.slots` | number | yes |  |  |
| `vendors[].buyback.price` | string | yes |  |  |
| `vendors[].stock_grid` | object | yes |  |  |
| `vendors[].stock_grid.w` | number | yes |  |  |
| `vendors[].stock_grid.h` | number | yes |  |  |
| `vendors[].stock_items` | array of object | yes |  |  |
| `vendors[].stock_items[].rarity` | string | yes | one of: `common`, `magic`, `rare`, `unique` |  |
| `vendors[].stock_items[].count` | integer | yes | >= 0 |  |
| `vendors[].stock_ilvl` | string | yes |  |  |
| `vendors[].smart_loot` | boolean | yes |  |  |
| `vendors[].tonic_stock` | string | yes |  |  |
| `vendors[].stock_reagents` | array of string | yes | items **ref** -> reagent |  |
| `vendors[].reagent_stock_per_refresh` | integer | yes | >= 0 | Units of each stocked reagent per refresh (3). |
| `vendors[].sells_all_class_rites` | boolean | yes |  |  |
| `vendors[].skill_prices` | object | yes |  | Rite buy = rite_per_unlock_level × max(1, unlock_level); Glyph buy = glyph_base + glyph_per_min_drop_level × min_drop_level; sell = buy ÷ sell_divisor (min 1). |
| `vendors[].skill_prices.formula` | string | yes |  |  |
| `vendors[].skill_prices.rite_per_unlock_level` | number | yes | >= 0 | 20 |
| `vendors[].skill_prices.glyph_base` | number | yes | >= 0 | 40 |
| `vendors[].skill_prices.glyph_per_min_drop_level` | number | yes | >= 0 | 10 |
| `vendors[].skill_prices.sell_divisor` | number | yes | > 0 | 8 |
| `vendors[].random_glyphs_in_stock` | number | yes |  |  |
| `vendors[].refresh` | array of string | yes |  |  |
| `vendors[].identify` | object | yes |  |  |
| `vendors[].identify.service` | boolean | yes |  |  |
| `vendors[].identify.price_formula` | string | yes |  |  |
| `vendors[].identify.price_base` | number | yes | >= 0 | Examine price = price_base + price_per_ilvl × max(1, ilvl). |
| `vendors[].identify.price_per_ilvl` | number | yes | >= 0 |  |
| `vendors[].identify.button` | string | yes |  |  |
| `vendors[].identify.unique_sanity_cost` | number | yes |  |  |
| `vendors[].contraband_flag` | string | yes | **ref** -> flag |  |

### `monster_mods.json` — Monster modifiers (magic/rare)

Schema: `_schemas/monster_mods.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `zone_order` | array of string | yes | items **ref** -> zone | Critical-path order used by min_zone. |
| `mods` | array of object | yes | min 1 items |  |
| `mods[].id` | string | yes | pattern `^mod_[a-z0-9_]+$`; **id** (monster_mod) | Unique monster_mod id. |
| `mods[].name` | string | yes |  |  |
| `mods[].allowed_rarities` | array of string | yes | min 1 items; items one of: `magic`, `rare` |  |
| `mods[].weight` | number | yes | > 0 |  |
| `mods[].mods` | array of `mod` | yes |  |  |
| `mods[].effects` | array of object | yes |  |  |
| `mods[].effects[].effect` | string | yes | one of: `ally_aura`, `aura`, `death_burst`, `death_puddle`, `phantom_on_hit`, `regen_when_unhit`, `water_blink` |  |
| `mods[].effects[].params` | object | yes | free-form object | Free-form parameter object read by a named handler. |
| `mods[].text` | string | yes |  |  |
| `mods[].visual` | string | yes |  |  |
| `mods[].min_zone` | string | no | **ref** -> zone |  |
| `mods[].zones` | array of string | no | items **ref** -> zone |  |

### `enemies.json` — Enemies, elites and bosses

Schema: `_schemas/enemies.schema.json`.

Final monster stats = progression.monster_scaling[level] x progression.monster_rarities[rarity] x the archetype life_mult/damage_mult/xp_mult here. Regular enemies roll rarity at spawn; elites/mini-boss/boss/named have fixed_rarity. Attack damage_mult multiplies the monster's own hit. Tier 'unseen' spawns only at U points when Sanity <= unseen_min_threshold.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `conventions` | object | yes |  |  |
| `conventions.level_curve_note` | string | yes |  |  |
| `conventions.player_reference_speed_mps` | number | yes |  |  |
| `conventions.poise_note` | string | yes |  |  |
| `conventions.telegraph_colours` | object | yes |  |  |
| `conventions.telegraph_colours.physical` | string | yes |  |  |
| `conventions.telegraph_colours.fire` | string | yes |  |  |
| `conventions.telegraph_colours.cold` | string | yes |  |  |
| `conventions.telegraph_colours.lightning` | string | yes |  |  |
| `conventions.telegraph_colours.eldritch` | string | yes |  |  |
| `conventions.telegraph_rules` | array of string | yes |  |  |
| `conventions.wind_up_scaling` | string | yes |  |  |
| `conventions.resist_cap_note` | string | yes |  |  |
| `conventions.sanity_on_sight_note` | string | yes |  |  |
| `hallucinations` | object | yes |  |  |
| `hallucinations.source` | string | yes |  |  |
| `hallucinations.model_rule` | string | yes |  |  |
| `hallucinations.tells` | string | yes |  |  |
| `hallucinations.scripted` | array of string | yes |  |  |
| `hallucinations.proposal_real_in_disguise` | string | yes |  |  |
| `unseen_rules` | object | yes |  |  |
| `unseen_rules.source` | string | yes |  |  |
| `unseen_rules.this_file` | string | yes |  |  |
| `unseen_rules.additions_proposed` | string | yes |  |  |
| `unseen_rules.spawner_radius_m` | number | yes | >= 0 | U marker activation radius (Core/AI UnseenSpawner). |
| `unseen_rules.max_alive_per_zone` | integer | yes | >= 0 | Unseen alive at once per zone. |
| `unseen_rules.max_alive_by_zone` | object | no | free-form object | Per-zone overrides of max_alive_per_zone (zone id -> count). |
| `enemies` | array of object | yes | min 1 items |  |
| `enemies[].id` | string | yes | pattern `^enemy_[a-z0-9_]+$`; **id** (enemy) | Unique enemy id. |
| `enemies[].name` | string | yes |  |  |
| `enemies[].tier` | string | yes | one of: `regular`, `unique_named`, `unseen`, `elite`, `mini_boss`, `boss` |  |
| `enemies[].fixed_rarity` | string or null | yes | one of: `unique`, `boss`, `None` |  |
| `enemies[].faction` | null or string | yes |  |  |
| `enemies[].role` | string | yes |  |  |
| `enemies[].zones` | array of string | yes | min 1 items; items **ref** -> zone |  |
| `enemies[].monster_level` | integer or null | yes | >= 1; <= 100 | Fixed level for elites/boss; null = from zone pack. |
| `enemies[].life_mult` | number | yes | > 0 |  |
| `enemies[].damage_mult` | number | yes | > 0 |  |
| `enemies[].xp_mult` | number | yes | > 0 |  |
| `enemies[].poise_mult` | number | yes | >= 0 |  |
| `enemies[].horror_rating` | number | yes | 0–6 | One-time sanity loss on first sight (Mechanics horror_sight base). Regulars 0–3; elites, mini-bosses and bosses up to 6 (`constants.drains.horror_sight.rating_max`, D120). |
| `enemies[].size_m` | number | no |  |  |
| `enemies[].aggro_radius_m` | number or string | no |  |  |
| `enemies[].leash_m` | number | no |  |  |
| `enemies[].move_speed_mps` | object | yes |  |  |
| `enemies[].move_speed_mps.walk` | number | yes | >= 0 |  |
| `enemies[].move_speed_mps.chase` | number | yes | >= 0 |  |
| `enemies[].move_speed_mps.charge` | number | no | >= 0 |  |
| `enemies[].resistances` | `resistances` | yes |  |  |
| `enemies[].attacks` | array of object | yes |  |  |
| `enemies[].attacks[].id` | string | yes | pattern `^atk_[a-z0-9_]+$`; **id** (attack) | Unique attack id. |
| `enemies[].attacks[].name` | string | yes |  |  |
| `enemies[].attacks[].tags` | array of string | yes | min 2 items; unique; items one of: `attack`, `spell`, `melee`, `projectile`, `area` | Hit tags (D121): exactly one of attack/spell plus at least one of melee/projectile/area. `Monster.BuildAttackSpec` uses them by default; attack hits can be evaded, spells cannot. |
| `enemies[].attacks[].range_m` | number | yes |  |  |
| `enemies[].attacks[].windup_s` | array or number | yes |  |  |
| `enemies[].attacks[].recovery_s` | number | no |  |  |
| `enemies[].attacks[].cooldown_s` | number | no |  |  |
| `enemies[].attacks[].telegraph` | string | yes |  |  |
| `enemies[].attacks[].colour` | string | yes | one of: `physical`, `fire`, `cold`, `lightning`, `eldritch` | Telegraph colour = damage type palette. |
| `enemies[].attacks[].damage_type` | string or null | yes | one of: `physical`, `fire`, `cold`, `lightning`, `eldritch`, `None` |  |
| `enemies[].attacks[].damage_mult` | array or number | yes |  |  |
| `enemies[].attacks[].ailment` | string or null | yes | one of: `bleed`, `burn`, `chill`, `freeze`, `shock`, `dread`, `None` |  |
| `enemies[].attacks[].ailment_chance_pct` | number | no |  | Flat ailment chance. Required for flat-chance ailments (bleed, `constants.ailments.types.<id>.model` = `chance`); optional bonus for threshold ailments. |
| `enemies[].attacks[].counterplay` | string | yes |  |  |
| `enemies[].attacks[].notes` | string | no |  |  |
| `enemies[].attacks[].hits` | number | no |  |  |
| `enemies[].attacks[].channel_s` | number | no |  |  |
| `enemies[].attacks[].phase` | string | no |  |  |
| `enemies[].attacks[].telegraphs` | array of object | no | min 1 items | Structured telegraphs read by Core/AI (the free-text telegraph stays for designers). |
| `enemies[].attacks[].telegraphs[].shape` | string | yes | one of: `cone`, `circle`, `line`, `ring`, `band`, `safe_ring`, `tell`, `none` | Decal shape; tell = body/animation tell only (no ground decal); none = no telegraph (non-damaging utility). |
| `enemies[].attacks[].telegraphs[].anchor` | string | yes | one of: `self`, `target`, `landing`, `behind_target`, `wall`, `corner`, `corpse`, `arena`, `ally`, `ahead` | Where the decal is drawn: self (from the monster, facing the target), target (the player's position at wind-up start), behind_target, wall/corner (from the anchor it emerges from), corpse, arena (arena-relative, placed by the encounter), ally, ahead (in a line ahead of the monster). |
| `enemies[].attacks[].telegraphs[].radius_m` | number | no | >= 0 | Circle/ring/cone radius (cone and ring: reach). |
| `enemies[].attacks[].telegraphs[].angle_deg` | number | no | >= 0; <= 360 | Cone arc. |
| `enemies[].attacks[].telegraphs[].length_m` | number | no | >= 0 | Line/band length. |
| `enemies[].attacks[].telegraphs[].width_m` | number | no | >= 0 | Line width. |
| `enemies[].attacks[].telegraphs[].thickness_m` | number | no | >= 0 | Ring/band thickness; safe_ring: width of the safe annulus beyond inner_radius_m. |
| `enemies[].attacks[].telegraphs[].inner_radius_m` | number | no | >= 0 | safe_ring: inner edge of the safe annulus. |
| `enemies[].attacks[].telegraphs[].count` | integer | no | >= 1 | Number of decals (default 1). |
| `enemies[].attacks[].telegraphs[].interval_s` | number | no | >= 0 | Delay between successive decals of this entry (each has its own full fill). |
| `enemies[].attacks[].telegraphs[].spacing_m` | number | no | >= 0 | Distance between parallel lines or between decals placed ahead. |
| `enemies[].attacks[].telegraphs[].travel_s` | number | no | >= 0 | Time the effect travels after the fill (projectile flight, ring expansion, band crossing, sweep). |
| `enemies[].attacks[].telegraphs[].sweep_deg` | number | no | >= 0 | Rotation of a line/cone over travel_s (or the active burst). |
| `enemies[].attacks[].telegraphs[].closing` | boolean | no |  | Ring closes from radius_m inwards instead of expanding. |
| `enemies[].attacks[].telegraphs[].grab` | boolean | no |  | Grab: double outline. |
| `enemies[].attacks[].telegraphs[].unblockable` | boolean | no |  | White pulsing rim: cover does not block it; leave or roll through. |
| `enemies[].attacks[].min_range_m` | number | no | >= 0 | AI only starts the attack at or beyond this distance (default 0). |
| `enemies[].attacks[].weight` | number | no | >= 0 | AI selection weight among ready attacks (default 1). |
| `enemies[].attacks[].hit_interval_s` | number | no | >= 0 | Seconds between the hits of a multi-hit attack (hits or a damage_mult list without separate wind-ups). |
| `enemies[].attacks[].sanity_loss_on_hit` | number | no | >= 0 | Extra flat Sanity lost when the hit lands (AttackRequest.SanityLossOnHit). |
| `enemies[].attacks[].use` | object | no |  | When the AI may use the attack (default: whenever ready and in range). |
| `enemies[].attacks[].use.trigger` | string | yes | enum (15 values, see schema) |  |
| `enemies[].attacks[].use.values` | array of number | no |  | Trigger parameters: hp_threshold = life % marks; interval = seconds; life_below_pct = %; after_attacks = count; swarm = members touching; support_buff = engaged allies; support_ward = ally life %; lights_nearby = radius m. |
| `enemies[].attacks[].use.once` | boolean | no |  | Fires at most once per value. |
| `enemies[].attacks[].use.min_zone` | string | no | **ref** -> zone | Only from this zone on (monster_mods.json zone_order). |
| `enemies[].attacks[].use.rare_anywhere` | boolean | no |  | Rare and better monsters ignore min_zone. |
| `enemies[].attacks[].follow_up` | object | no |  | Attack chained immediately after this one lands (e.g. a hook into a sweep). |
| `enemies[].attacks[].follow_up.attack` | string | yes | **ref** -> attack |  |
| `enemies[].attacks[].follow_up.windup_s` | number | yes | >= 0 |  |
| `enemies[].attacks[].leaves_hazard` | object | no |  | Ground hazard left where the attack lands (AiEvent Hazard). |
| `enemies[].attacks[].leaves_hazard.id` | string | yes |  | Hazard id for the view/level (brine_puddle, burning_ground, ...). |
| `enemies[].attacks[].leaves_hazard.radius_m` | number | yes | >= 0 |  |
| `enemies[].attacks[].leaves_hazard.duration_s` | number | yes | >= 0 |  |
| `enemies[].attacks[].leaves_hazard.movement_speed_pct` | number | no |  | Slow applied to the player inside (negative). |
| `enemies[].behaviour` | object | no |  |  |
| `enemies[].behaviour.states` | array of string | yes |  |  |
| `enemies[].behaviour.notes` | string | yes |  |  |
| `enemies[].pack` | object | no |  |  |
| `enemies[].pack.min` | number | yes |  |  |
| `enemies[].pack.max` | number | yes |  |  |
| `enemies[].pack.typical` | string | yes |  |  |
| `enemies[].visual` | object | yes |  |  |
| `enemies[].visual.silhouette` | string | yes |  |  |
| `enemies[].visual.wrong` | string | yes |  |  |
| `enemies[].visual.description` | string | no |  |  |
| `enemies[].animations` | array of string | yes |  |  |
| `enemies[].sfx` | array of string | yes |  |  |
| `enemies[].preferred_range_m` | array of number | no |  |  |
| `enemies[].spawner` | object | no |  |  |
| `enemies[].spawner.id` | string | yes |  |  |
| `enemies[].spawner.name` | string | yes |  |  |
| `enemies[].spawner.life_mult` | number | yes |  |  |
| `enemies[].spawner.total_rats` | array of number | yes |  |  |
| `enemies[].spawner.stream` | string | yes |  |  |
| `enemies[].size_note` | string | no |  |  |
| `enemies[].ambush_trigger_m` | number | no |  |  |
| `enemies[].flies` | boolean | no |  |  |
| `enemies[].stagger_immune` | boolean | no |  |  |
| `enemies[].based_on` | string | no | **ref** -> enemy |  |
| `enemies[].loot_table` | string | no | **ref** -> loot_table |  |
| `enemies[].attacks_note` | string | no |  |  |
| `enemies[].drop_notes` | string | no |  |  |
| `enemies[].unseen_min_threshold` | string | no | one of: `fractured`, `mad` |  |
| `enemies[].spawn_note` | string | no |  |  |
| `enemies[].phases_through_walls` | boolean | no |  |  |
| `enemies[].phases` | array of object | no |  |  |
| `enemies[].phases[].id` | string | yes |  |  |
| `enemies[].phases[].hp_range_pct` | array of number | no |  |  |
| `enemies[].phases[].name` | string | yes |  |  |
| `enemies[].phases[].change` | string | no |  |  |
| `enemies[].phases[].water` | string | no |  |  |
| `enemies[].phases[].form` | string | no |  |  |
| `enemies[].phases[].sanity_pressure` | string | no |  |  |
| `enemies[].phases[].adds` | string | no |  |  |
| `enemies[].phases[].at_hp_pct` | number | no |  |  |
| `enemies[].phases[].duration_s` | number | no |  |  |
| `enemies[].phases[].notes` | string | no |  |  |
| `enemies[].phases[].attack_speed_pct` | number | no |  | Attack speed bonus during the phase. |
| `enemies[].phases[].ambient_sanity_per_s` | number | no | >= 0 | Ambient Sanity drain during the phase. |
| `enemies[].phases[].water_level` | string | no |  | Arena water level id (arena.water_levels) during the phase. |
| `enemies[].phases[].rooted` | boolean | no |  | The monster does not move during the phase. |
| `enemies[].phases[].transition_s` | number | no | >= 0 | Invulnerable transition at the start of the phase (when no separate transition entry exists). |
| `enemies[].optional` | boolean | no |  |  |
| `enemies[].arena` | object or string | no |  |  |
| `enemies[].arena.shape` | string | yes |  |  |
| `enemies[].arena.water_levels` | array of object | yes |  |  |
| `enemies[].arena.water_levels[].id` | string | yes |  |  |
| `enemies[].arena.water_levels[].depth_m` | number | yes |  |  |
| `enemies[].arena.water_levels[].name` | string | yes |  |  |
| `enemies[].arena.water_levels[].effect` | string | yes |  |  |
| `enemies[].arena.braziers` | string | yes |  |  |
| `enemies[].target_fight_time_s` | array of number | no |  |  |
| `enemies[].arena_hazard` | string | no |  |  |
| `enemies[].adds` | string | no |  |  |
| `enemies[].sanity_pressure` | string | no |  |  |
| `enemies[].name_note` | string | no |  |  |
| `enemies[].total_life_vs_normal` | number | no |  |  |
| `enemies[].loot_notes` | string | no |  |  |
| `enemies[].enrage` | object | no |  |  |
| `enemies[].enrage.soft` | string | yes |  |  |
| `enemies[].enrage.hard` | string | yes |  |  |
| `enemies[].death` | string | no |  |  |
| `enemies[].music_hooks` | string | no |  |  |
| `enemies[].expected_player_level` | number | no |  |  |
| `enemies[].life_split_note` | string | no |  |  |
| `enemies[].poise_note` | string | no |  |  |
| `enemies[].ai` | object | yes |  | Core/AI tuning (archetype and behaviour numbers from ENEMIES.md). |
| `enemies[].ai.archetype` | string | yes | enum (19 values, see schema) | Core/AI behaviour class. |
| `enemies[].ai.exhibit_radius_m` | number | no | >= 0 | Museum exhibit (zones fixed_packs exhibit_yaw_deg): player distance that brings it to life. |
| `enemies[].ai.exhibit_wake_s` | number | no | >= 0 | Museum exhibit: seconds from the first rattle to its first step. |
| `enemies[].ai.start_state` | string | no | one of: `idle`, `dormant`, `hidden`, `disguised`, `guard`, `kneel_passive` | Initial state (default idle). |
| `enemies[].ai.orbit_m` | array of number | no | min 2 items; max 2 items | Flanker orbit band [min, max] m. |
| `enemies[].ai.wake_radius_m` | number | no | >= 0 | Dormant/hidden/disguised: player distance that wakes it. |
| `enemies[].ai.wake_s` | number | no | >= 0 | Seconds to rise/awaken. |
| `enemies[].ai.alert_s` | number | no | >= 0 | Alert (head-snap/shout) duration before engaging. |
| `enemies[].ai.call_radius_m` | number | no | >= 0 | Alerts packmates within this radius. |
| `enemies[].ai.flee_below_pct` | number | no | >= 0 | Flees below this life %. |
| `enemies[].ai.return_above_pct` | number | no | >= 0 | Returns above this life % (flanker). |
| `enemies[].ai.flee_search_m` | number | no | >= 0 | Search radius for water/exit when fleeing. |
| `enemies[].ai.flee_return_s` | number | no | >= 0 | Seconds fleeing before returning. |
| `enemies[].ai.regen_pct_per_s` | number | no | >= 0 | Life %/s regenerated while fleeing in water. |
| `enemies[].ai.behind_arc_deg` | number | no | >= 0 | Flanker: arc behind the player it prefers. |
| `enemies[].ai.kite_within_m` | number | no | >= 0 | Kiter: backpedal when the player is closer. |
| `enemies[].ai.kite_backpedals` | number | no | >= 0 | Kiter: backpedals before spraying. |
| `enemies[].ai.backpedal_mps` | number | no | >= 0 | Kiter backpedal speed. |
| `enemies[].ai.reposition_m` | number | no | >= 0 | Side-step distance after a ranged attack. |
| `enemies[].ai.emit_count` | number | no | >= 0 | Swarm spawner: members per emission. |
| `enemies[].ai.emit_interval_s` | number | no | >= 0 | Swarm spawner: seconds between emissions. |
| `enemies[].ai.scatter_dead_pct` | number | no | >= 0 | Swarm scatters when this % of the stream is dead. |
| `enemies[].ai.scatter_s` | number | no | >= 0 | Seconds scattered. |
| `enemies[].ai.retreat_after_s` | number | no | >= 0 | Ambusher: seconds of combat before retreating. |
| `enemies[].ai.retreat_below_pct` | number | no | >= 0 | Ambusher: retreats below this life %. |
| `enemies[].ai.retreats_max` | number | no | >= 0 | Ambusher: max retreats. |
| `enemies[].ai.retreat_s` | number | no | >= 0 | Seconds to sink into the wall (interruptible). |
| `enemies[].ai.reemerge_s` | number | no | >= 0 | Seconds hidden before re-emerging. |
| `enemies[].ai.reemerge_radius_m` | number | no | >= 0 | Re-emerges at an anchor within this radius. |
| `enemies[].ai.cover_search_m` | number | no | >= 0 | Gunner: cover search radius. |
| `enemies[].ai.reposition_every_s` | number | no | >= 0 | Gunner: reposition interval. |
| `enemies[].ai.melee_within_m` | number | no | >= 0 | Gunner: melee when the player is closer. |
| `enemies[].ai.reload_s` | number | no | >= 0 | Gunner: exposed reload after a burst. |
| `enemies[].ai.blink_m` | number | no | >= 0 | Caster: blink distance. |
| `enemies[].ai.blink_cooldown_s` | number | no | >= 0 | Caster: blink cooldown. |
| `enemies[].ai.blink_trigger_m` | number | no | >= 0 | Caster: blinks when the player is closer. |
| `enemies[].ai.provoke_radius_m` | number | no | >= 0 | kneel_passive: aggro when a packmate is hit within this radius. |
| `enemies[].ai.kill_sanity_loss` | number | no | >= 0 | Sanity the player loses for killing it while passive. |
| `enemies[].ai.awaken_sanity_loss` | number | no | >= 0 | Sanity lost the first time it awakens. |
| `enemies[].ai.stun_s` | number | no | >= 0 | Charger: self-stun on collision. |
| `enemies[].ai.stun_damage_taken_pct` | number | no | >= 0 | Damage taken while stunned. |
| `enemies[].ai.herd_delay_s` | number | no | >= 0 | Charger: second herd member charges this much later. |
| `enemies[].ai.death_burst_delay_s` | number | no | >= 0 | Horde: seconds from death to the on-death burst. |
| `enemies[].ai.lure_radius_m` | number | no | >= 0 | Moth: player within this of a light lures it. |
| `enemies[].ai.lure_s` | number | no | >= 0 | Moth: seconds lured. |
| `enemies[].ai.lure_damage_taken_pct` | number | no | >= 0 | Moth: damage taken while lured. |
| `enemies[].ai.split_at_pct` | number | no | >= 0 | Moth: splits at this life %. |
| `enemies[].ai.stagger_s` | number | no | >= 0 | Stagger duration override (AI hold). |
| `enemies[].ai.enrage_below_pct` | number | no | >= 0 | Enrages below this life %. |
| `enemies[].ai.enrage_attack_speed_pct` | number | no | >= 0 | Attack speed while enraged. |
| `enemies[].ai.attacks_before_recede` | number | no | >= 0 | Angle hunter: attacks before receding. |
| `enemies[].ai.drain_heal_pct` | number | no | >= 0 | Drifter: life % healed per light drained. |
| `enemies[].ai.projectile_count` | number | no | >= 0 | Projectiles per cast (fan). |
| `enemies[].ai.projectile_fan_deg` | number | no | >= 0 | Fan arc for projectile_count. |
| `enemies[].ai.buff_attack_speed_pct` | number | no | >= 0 | Caster support_buff: allies' attack speed. |
| `enemies[].ai.buff_regen_pct_per_s` | number | no | >= 0 | Caster support_buff: allies' life regen %/s. |
| `enemies[].ai.buff_s` | number | no | >= 0 | Caster support_buff duration. |
| `enemies[].ai.ward_pct` | number | no | >= 0 | Caster support_ward: ward as % of the ally's max life. |
| `enemies[].ai.ward_s` | number | no | >= 0 | Caster support_ward duration. |
| `enemies[].ai.spawner_radius_m` | number | no | >= 0 | Unseen: spawner activation radius (U markers). |
| `enemies[].add_waves` | array of object | no |  | Scripted adds for named/elite/boss encounters (Core/AI EncounterController). |
| `enemies[].add_waves[].at_hp_pct` | number | no | >= 0 | Spawns when the encounter's life falls to this % (100 = at the start). |
| `enemies[].add_waves[].phase` | string | no |  | Spawns repeatedly during this phase (with every_s). |
| `enemies[].add_waves[].every_s` | number | no | >= 0 | Repeat interval during phase. |
| `enemies[].add_waves[].via_attack` | string | no | **ref** -> attack | Spawned when this attack completes instead of instantly. |
| `enemies[].add_waves[].enemy` | string | yes | **ref** -> enemy |  |
| `enemies[].add_waves[].count` | integer | yes | >= 1 |  |
| `enemies[].add_waves[].max_alive` | integer | no | >= 1 | Cap on this wave's members alive. |
| `enemies[].add_waves[].phantom` | boolean | no |  | Hallucinations (sanity-only damage) regardless of Sanity. |
| `enemies[].add_waves[].kneel` | boolean | no |  | Spawn in kneel_passive state. |
| `enemies[].add_waves[].release_every_s` | number | no | >= 0 | Kneeling members stand one by one at this interval (all at once if one is attacked). |
| `enemies[].add_waves[].despawn_at_phase` | string | no |  | Members die when this phase starts. |
| `enemies[].add_waves[].tag` | string | no |  | Placement hint for the level (niche, ledge, reflection). |
| `enemies[].add_waves[].attacks` | array of string | no | items **ref** -> attack | Phantom echoes of an encounter monster use only these attacks (e.g. phantom Cranes cast Grasp of the Deep). |
| `enemies[].encounter_params` | object | no | free-form object | Named numbers for an elite/boss encounter script (keys per encounter in DATA_SCHEMA.md); read by Core/AI and missing keys fail loudly. |

#### Core/AI fields (`Assets/Scripts/Core/AI`, wave 2)

The AI layer reads enemies.json directly; these fields exist for it.

- **`attacks[].telegraphs`**: required on every attack. There is one entry per wind-up step (a combo with 3 `windup_s` values has 3 entries). Each entry is the ground decal (or body `tell`) that fills over the step's wind-up; damage lands when the fill ends.
  - Shapes: `cone`, `circle`, `line`, `ring`, `band`, `safe_ring`, `tell`, `none`. The validator checks that each shape has the size fields it needs.
  - Anchors: `self`, `target`, `landing`, `behind_target`, `wall`, `corner`, `corpse`, `arena`, `ally`, `ahead`.
  - Optional fields: `count` and `interval_s` (several decals, each with its own full fill), `spacing_m`, `travel_s` (projectile flight / moving band; the hit lands after travel), `sweep_deg`, `closing`, `grab` (double outline), `unblockable` (white pulsing rim).
  - Timing: AI wind-up = `windup_s` x rarity `windup_mult` / (1 + attack speed), never below 0.35 s for a decal (`AiDirector.MinDecalWindup`).
- **`attacks[].use`**: when the AI may use the attack.
  - `trigger` values: `default`, `opener`, `on_death`, `hp_threshold` (values = life % marks), `interval` (values[0] = seconds), `life_below_pct`, `after_attacks`, `swarm` (values[0] = members touching), `target_disabled`, `support_buff` (values[0] = engaged allies), `support_ward` (values[0] = ally life %), `lights_nearby` (values[0] = radius), `continuous`, `teleport`, `charge`.
  - `once` makes each value fire at most once.
  - `min_zone` / `rare_anywhere` gate an attack by zone (diver Helmet Flood).
- **Other per-attack fields:**
  - `min_range_m`, `weight`: selection band and weight.
  - `hit_interval_s`: spacing of extra hits; `hits` or a `damage_mult` list longer than `windup_s` means extra hits after the fill.
  - `cooldown_s`, `recovery_s`: required by the AI on elites and the boss.
  - `follow_up {attack, windup_s}`: a chained attack with its own shorter wind-up (Boathook Cast into Crozier Sweep).
  - `sanity_loss_on_hit`: flat Sanity lost when the hit lands (`AttackRequest.SanityLossOnHit`).
  - `leaves_hazard {id, radius_m, duration_s}`: a ground hazard emitted as an `AiEvent` Hazard.
- **`ai`**: required on every enemy.
  - `archetype` picks the behaviour class: `brute`, `flanker`, `kiter`, `swarm`, `ambusher`, `gunner`, `caster`, `disguised`, `charger`, `horde`, `moth`, `heavy`, `stalker`, `angle_hunter`, `drifter`, `wreck_captain`, `orchard_father`, `lantern_deacon`, `tide_bishop`.
  - The other keys are tuning numbers from ENEMIES.md and are only read by the archetypes named in their notes above.
  - Speeds, aggro radius and leash come from the existing `move_speed_mps`, `aggro_radius_m` and `leash_m` fields.
- **`phases[]`** gains `attack_speed_pct`, `ambient_sanity_per_s`, `water_level` (an id in `arena.water_levels`), `rooted` and `transition_s`.
  - Transitions: a phase entry with `at_hp_pct` + `duration_s` is the invulnerable transition into the phase whose `hp_range_pct` starts at that %. `transition_s` on a combat phase gives a transition without its own entry.
  - Life is held at the threshold during a transition, so phases cannot be skipped. The stagger bar resets at each phase.
- **`add_waves[]`**: scripted adds.
  - Each wave fires once at `at_hp_pct`, or after `via_attack` completes for that threshold, or every `every_s` during `phase` (capped by `max_alive`).
  - Flags: `kneel` (passive, released one per `release_every_s`, or all at once when one is attacked), `phantom` (hallucination rules), `despawn_at_phase`, `tag` (level placement hint), and `attacks` (attack filter for phantom echoes; it must be attacks of the wave's enemy).
- **`encounter_params`**: free-form numbers read by the encounter scripts, which fail loudly on a missing key. The validator checks the required keys per archetype (`ENCOUNTER_PARAM_KEYS`):
  - `wreck_captain`: beam_length_m, beam_width_m, beam_deg_per_s [p1, p2], beam_reverse_every_s, beam_shutter_s, beam_tick_s, beam_hit_mult, beam_sanity_per_tick, beam_self_life_pct, beam_self_stagger_s.
  - `orchard_father`: patch_every_s, patch_radius_m, patch_max, patch_sanity_per_s, patch_slow_pct, drum_radius_m, drum_self_life_pct, drum_respawn_s, arena_radius_m.
  - `lantern_deacon`: lights_out_s, lights_out_heal_pct_per_s, lights_out_light_radius_m, lights_out_sanity_per_s, brazier_count, brazier_radius_m, brazier_relight_s, salt_line_m, salt_block_s, salt_add_slow_pct, flame_trail_s [p1, p2, p3], hue_flame_eldritch_pct.
  - `tide_bishop`: soft_enrage_s, soft_enrage_phase, soft_enrage_phase_s, soft_attack_speed_pct, soft_water_level, soft_water_rise_s, soft_tide_interval_s, hard_enrage_s, hard_sanity_per_s, escape_s, escape_water_mps, escape_damage_pct_per_s, p1_rise_attack, p1_rise_by_hp_pct, p1_rise_by_s, drain_s, star_notices_damage_taken_pct, brazier_radius_m, brazier_sanity_per_s, dais_radius_m, arena_radius_m, talk_radius_m.
- **`unseen_rules`** gains `spawner_radius_m`, `max_alive_per_zone` and `max_alive_by_zone`, which are read by `UnseenSpawner`.

### `zones.json` — Zones (Act I)

Schema: `_schemas/zones.schema.json`.

Positions: `pos_m` = [x, z] metres from the submap's south-west corner (x east, z north); `cell` = [col, row] with row 0 at the north edge; 4 m cells. `layout_ascii` uses the legend symbols. Every pack/chest/lore/marker carries the submap it sits on.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `cell_m` | number | yes | > 0 |  |
| `legend` | array of object | yes |  |  |
| `legend[].symbol` | string | yes |  |  |
| `legend[].meaning` | string | yes |  |  |
| `pack_templates` | array of object | yes | min 1 items |  |
| `pack_templates[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (pack_template) | Unique pack_template id. |
| `pack_templates[].rare_leader` | string or null | yes | **ref** -> enemy |  |
| `pack_templates[].members` | array of object | yes | min 1 items |  |
| `pack_templates[].members[].enemy` | string | yes | **ref** -> enemy |  |
| `pack_templates[].members[].count` | `range2` | yes |  |  |
| `pack_templates[].text` | string | yes |  |  |
| `pack_templates[].note` | string | no |  |  |
| `pacing` | object | yes |  |  |
| `pacing.with_optional_z02b` | array of object | yes |  |  |
| `pacing.with_optional_z02b[].zone` | string | yes |  |  |
| `pacing.with_optional_z02b[].xp_fixed_packs` | number | yes |  |  |
| `pacing.with_optional_z02b[].xp_random_packs` | number | yes |  |  |
| `pacing.with_optional_z02b[].xp_boss` | number | yes |  |  |
| `pacing.with_optional_z02b[].kills` | number | yes |  |  |
| `pacing.with_optional_z02b[].level_before_boss` | number | yes |  |  |
| `pacing.with_optional_z02b[].level_at_exit` | number | yes |  |  |
| `pacing.without_optional_z02b` | array of object | yes |  |  |
| `pacing.without_optional_z02b[].zone` | string | yes |  |  |
| `pacing.without_optional_z02b[].xp_fixed_packs` | number | yes |  |  |
| `pacing.without_optional_z02b[].xp_random_packs` | number | yes |  |  |
| `pacing.without_optional_z02b[].xp_boss` | number | yes |  |  |
| `pacing.without_optional_z02b[].kills` | number | yes |  |  |
| `pacing.without_optional_z02b[].level_before_boss` | number | yes |  |  |
| `pacing.without_optional_z02b[].level_at_exit` | number | yes |  |  |
| `pacing.est_minutes` | object | yes |  |  |
| `pacing.est_minutes.z01_rail_cut` | number | yes |  |  |
| `pacing.est_minutes.z00_marrow_harbor` | number | yes |  |  |
| `pacing.est_minutes.z02_saltworks` | number | yes |  |  |
| `pacing.est_minutes.z02b_lighthouse` | number | yes |  |  |
| `pacing.est_minutes.z03_hollow_fields` | number | yes |  |  |
| `pacing.est_minutes.z04_st_brine` | number | yes |  |  |
| `pacing.est_minutes.z05_cistern` | number | yes |  |  |
| `pacing.est_minutes_total_with_optional` | number | yes |  |  |
| `pacing.est_minutes_total_without_optional` | number | yes |  |  |
| `zones` | array of object | yes | min 1 items |  |
| `zones[].id` | string | yes | pattern `^z[a-z0-9_]+$`; **id** (zone) | Unique zone id. |
| `zones[].name` | string | yes |  |  |
| `zones[].type` | string | yes | one of: `hub`, `combat`, `boss` |  |
| `zones[].level_range` | `range2` | yes |  |  |
| `zones[].optional` | boolean | yes |  |  |
| `zones[].entry_title` | string | yes |  |  |
| `zones[].entry_subtitle` | string | yes |  |  |
| `zones[].entry_text` | string | yes |  |  |
| `zones[].purpose` | string | yes |  |  |
| `zones[].critical_path` | string | yes |  |  |
| `zones[].lighting` | string | yes |  |  |
| `zones[].ambience` | string | yes |  |  |
| `zones[].est_minutes` | number | yes | >= 0 |  |
| `zones[].magic_pack_chance_pct` | number | yes | >= 0; <= 100 |  |
| `zones[].rare_pack_chance_pct` | number | yes | >= 0; <= 100 |  |
| `zones[].enemy_pool` | array of string | yes | items **ref** -> enemy |  |
| `zones[].unseen` | array of string | yes | items **ref** -> enemy |  |
| `zones[].random_packs` | object | yes |  |  |
| `zones[].random_packs.count` | integer | yes | >= 0 |  |
| `zones[].random_packs.pool` | array of string | yes | items **ref** -> pack_template |  |
| `zones[].kill_xp_pct` | number | yes | >= 0 | Share of the normal XP that a kill gives here (bosses always 100). |
| `zones[].breakables[]` | object | yes | `id`, `count`, `loot_table` (**ref**), `submap`, `cell`, `pos_m` | Crates and barrels that any hit breaks. |
| `zones[].waypoints` | array of object | yes |  |  |
| `zones[].waypoints[].id` | string | yes | pattern `^wp_[a-z0-9_]+$`; **id** (waypoint) | Unique waypoint id. |
| `zones[].waypoints[].desc` | string | yes |  |  |
| `zones[].waypoints[].submap` | string | yes | **ref** -> submap |  |
| `zones[].waypoints[].cell` | `cell` | yes |  |  |
| `zones[].waypoints[].pos_m` | `vec2` | yes |  |  |
| `zones[].havens` | array of object | yes |  |  |
| `zones[].havens[].id` | string | yes | pattern `^haven_[a-z0-9_]+$`; **id** (haven) | Unique haven id. |
| `zones[].havens[].flags_on_lit` | array of string | no | items **ref** -> flag | World flags set when the player relights this haven, whatever the quest state. |
| `zones[].havens[].submap` | string | yes | **ref** -> submap |  |
| `zones[].havens[].cell` | `cell` | yes |  |  |
| `zones[].havens[].pos_m` | `vec2` | yes |  |  |
| `zones[].exits` | array of object | yes |  |  |
| `zones[].exits[].to` | string | yes | **ref** -> zone |  |
| `zones[].exits[].label` | string | yes |  |  |
| `zones[].exits[].unlock` | object or null | yes |  | Unlock condition: null = always open; `{flag}` or `{quest, state}` (exactly one form, D125). |
| `zones[].exits[].unlock.flag` | string | no | **ref** -> flag | Open once the flag is set. |
| `zones[].exits[].unlock.quest` | string | no | **ref** -> quest | Open once the quest has reached `state` (a later state also counts). |
| `zones[].exits[].unlock.state` | string | no | one of: `not_started`, `active`, `ready`, `complete` |  |
| `zones[].exits[].submap` | string | yes | **ref** -> submap |  |
| `zones[].exits[].cell` | `cell` | yes |  |  |
| `zones[].exits[].pos_m` | `vec2` | yes |  |  |
| `zones[].entrances` | array of object | yes |  |  |
| `zones[].entrances[].from` | string or null | yes | **ref** -> zone | Zone the player arrives from; null = new game start. |
| `zones[].entrances[].label` | string | yes |  |  |
| `zones[].entrances[].submap` | string | yes | **ref** -> submap |  |
| `zones[].entrances[].cell` | `cell` | yes |  |  |
| `zones[].entrances[].pos_m` | `vec2` | yes |  |  |
| `zones[].submaps` | array of object | yes | min 1 items |  |
| `zones[].submaps[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (submap) | Unique submap id. |
| `zones[].submaps[].cell_m` | number | yes | > 0 |  |
| `zones[].submaps[].width_cells` | integer | yes | >= 1 |  |
| `zones[].submaps[].height_cells` | integer | yes | >= 1 |  |
| `zones[].submaps[].size_m` | `vec2` | yes |  |  |
| `zones[].submaps[].note` | string | yes |  |  |
| `zones[].submaps[].layout_ascii` | array of string | yes | min 1 items |  |
| `zones[].fixed_packs` | array of object | yes |  |  |
| `zones[].fixed_packs[].exhibit_yaw_deg` | number | no | 0 to 360 | Stands as a museum exhibit, turned to this angle (0 = north, clockwise), until the player is close or hits it. |
| `zones[].bosses[].exhibit_yaw_deg` | number | no | 0 to 360 | The same for a boss. |
| `zones[].bosses[].dead_flag` | string (flag) | no |  | World flag set when it dies; it never comes back after that. |
| `zones[].fixed_packs[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (pack) | Unique pack id. |
| `zones[].fixed_packs[].small` | boolean | no |  | A few monsters between the big packs. |
| `zones[].fixed_packs[].roam_m` | number | no | >= 0 | The pack walks about within this distance until it sees the player. |
| `zones[].fixed_packs[].template` | string | yes | **ref** -> pack_template |  |
| `zones[].fixed_packs[].monster_level` | integer | yes | >= 1; <= 100 |  |
| `zones[].fixed_packs[].magic_chance_pct` | number | yes | >= 0; <= 100 |  |
| `zones[].fixed_packs[].rare_chance_pct` | number | yes | >= 0; <= 100 |  |
| `zones[].fixed_packs[].note` | string | yes |  |  |
| `zones[].fixed_packs[].submap` | string | yes | **ref** -> submap |  |
| `zones[].fixed_packs[].cell` | `cell` | yes |  |  |
| `zones[].fixed_packs[].pos_m` | `vec2` | yes |  |  |
| `zones[].elite_packs` | array of object | yes |  |  |
| `zones[].elite_packs[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (pack) | Unique pack id. |
| `zones[].elite_packs[].template` | string | yes | **ref** -> pack_template |  |
| `zones[].elite_packs[].monster_level` | integer | yes | >= 1; <= 100 |  |
| `zones[].elite_packs[].note` | string | yes |  |  |
| `zones[].elite_packs[].submap` | string | yes | **ref** -> submap |  |
| `zones[].elite_packs[].cell` | `cell` | yes |  |  |
| `zones[].elite_packs[].pos_m` | `vec2` | yes |  |  |
| `zones[].bosses` | array of object | yes |  |  |
| `zones[].bosses[].enemy` | string | yes | **ref** -> enemy |  |
| `zones[].bosses[].submap` | string | yes | **ref** -> submap |  |
| `zones[].bosses[].cell` | `cell` | yes |  |  |
| `zones[].bosses[].pos_m` | `vec2` | yes |  |  |
| `zones[].chests` | array of object | yes |  |  |
| `zones[].chests[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (chest) | Unique chest id. |
| `zones[].chests[].loot_table` | string | yes | **ref** -> loot_table |  |
| `zones[].chests[].desc` | string | yes |  |  |
| `zones[].chests[].submap` | string | yes | **ref** -> submap |  |
| `zones[].chests[].cell` | `cell` | yes |  |  |
| `zones[].chests[].pos_m` | `vec2` | yes |  |  |
| `zones[].secrets` | array of object | yes |  |  |
| `zones[].secrets[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (secret) | Unique secret id. |
| `zones[].secrets[].loot_table` | string | yes | **ref** -> loot_table |  |
| `zones[].secrets[].desc` | string | yes |  |  |
| `zones[].secrets[].submap` | string | yes | **ref** -> submap |  |
| `zones[].secrets[].cell` | `cell` | yes |  |  |
| `zones[].secrets[].pos_m` | `vec2` | yes |  |  |
| `zones[].lore` | array of object | yes |  |  |
| `zones[].lore[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (lore_slot) | Unique lore_slot id. |
| `zones[].lore[].lore_id` | string or null | yes | **ref** -> lore |  |
| `zones[].lore[].spare` | boolean | no |  | Intentionally empty slot for future lore: reported as info instead of a warning (D127). |
| `zones[].lore[].submap` | string | yes | **ref** -> submap |  |
| `zones[].lore[].cell` | `cell` | yes |  |  |
| `zones[].lore[].pos_m` | `vec2` | yes |  |  |
| `zones[].quest_markers` | array of object | yes |  |  |
| `zones[].quest_markers[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (quest_marker) | Unique quest_marker id. |
| `zones[].quest_markers[].objectives` | array of string | yes | min 1 items; items **ref** -> objective |  |
| `zones[].quest_markers[].desc` | string | yes |  |  |
| `zones[].quest_markers[].submap` | string | yes | **ref** -> submap |  |
| `zones[].quest_markers[].cell` | `cell` | yes |  |  |
| `zones[].quest_markers[].pos_m` | `vec2` | yes |  |  |
| `zones[].unseen_points` | array of object | yes |  |  |
| `zones[].unseen_points[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (unseen_point) | Unique unseen_point id. |
| `zones[].unseen_points[].enemies` | array of string | yes | min 1 items; items **ref** -> enemy |  |
| `zones[].unseen_points[].submap` | string | yes | **ref** -> submap |  |
| `zones[].unseen_points[].cell` | `cell` | yes |  |  |
| `zones[].unseen_points[].pos_m` | `vec2` | yes |  |  |
| `zones[].stairs` | array of object | yes |  |  |
| `zones[].stairs[].dir` | string | yes | one of: `up`, `down` |  |
| `zones[].stairs[].submap` | string | yes | **ref** -> submap |  |
| `zones[].stairs[].cell` | `cell` | yes |  |  |
| `zones[].stairs[].pos_m` | `vec2` | yes |  |  |
| `zones[].hub_npcs` | array of object | no |  |  |
| `zones[].hub_npcs[].npc` | string | yes | **ref** -> npc |  |
| `zones[].hub_npcs[].role` | string | yes |  |  |
| `zones[].hub_npcs[].place` | string | yes |  |  |
| `zones[].hub_npcs[].marker` | string | yes |  |  |
| `zones[].hub_npcs[].submap` | string | yes | **ref** -> submap |  |
| `zones[].hub_npcs[].cell` | `cell` | yes |  |  |
| `zones[].hub_npcs[].pos_m` | `vec2` | yes |  |  |
| `zones[].hub_npcs[].needs_flag` | string | no | **ref** -> flag | Only there once this world flag is set. |
| `zones[].stash` | object | no |  |  |
| `zones[].stash.marker` | string | yes |  |  |
| `zones[].stash.submap` | string | yes | **ref** -> submap |  |
| `zones[].stash.cell` | `cell` | yes |  |  |
| `zones[].stash.pos_m` | `vec2` | yes |  |  |
| `zones[].services` | object | no |  |  |
| `zones[].services.waypoint` | string | yes |  |  |
| `zones[].services.haven` | string | yes |  |  |
| `zones[].services.train_station` | string | yes |  |  |
| `zones[].tide` | object | no |  | The sea comes and goes: at high tide everything but the dry symbols is under water. |
| `zones[].tide.low_s` / `.turn_s` / `.high_s` | number | yes | > 0 | Seconds dry, seconds to rise or fall, seconds at high water. |
| `zones[].tide.speed_pct` | number | yes | -100..0 | Movement speed of a player who stands in it. |
| `zones[].tide.lightning_taken_pct` | number | yes | >= 0 | More lightning damage for everything that stands in it. |
| `zones[].tide.dry_symbols` | string | yes |  | Map symbols that are never flooded. |
| `zones[].tide.warning` | string | yes |  | Said the first time the water rises. |
| `zones[].walkers` | array of object | no |  | People who walk into the sea in their sleep unless the player reaches them. |
| `zones[].walkers[].npc` | string | yes | **ref** -> npc |  |
| `zones[].walkers[].flag` | string | yes | **ref** -> flag | Set when they are woken; they are not here again after that. |
| `zones[].walkers[].guide` | boolean | no |  | Leads the player along the path once the flag is set. |
| `zones[].walkers[].starts_with` | string | no | **ref** -> npc | Sets off together with this walker. |
| `zones[].walkers[].start_within_m` / `.speed_mps` | number | yes | > 0 |  |
| `zones[].walkers[].xp_pct_of_level` | number | yes | >= 0 | XP for waking them, in percent of what the level needs. |
| `zones[].walkers[].wake_line` | string | yes |  |  |
| `zones[].walkers[].submap` / `.path[]` | string / {cell, pos_m} | yes | min 2 points |  |

### `npcs.json` — Story characters

Schema: `_schemas/npcs.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `special_speakers` | array of string | yes | items one of: `player`, `narrator`, `whisper` |  |
| `npcs` | array of object | yes | min 1 items |  |
| `npcs[].id` | string | yes | pattern `^npc_[a-z0-9_]+$`; **id** (npc) | Unique npc id. |
| `npcs[].name` | string | yes |  |  |
| `npcs[].title` | string | yes |  |  |
| `npcs[].zones` | array of string | yes | items **ref** -> zone |  |
| `npcs[].role` | string | yes |  |  |
| `npcs[].enemy` | string or null | yes | **ref** -> enemy | Combat stats when this character is fought. |
| `npcs[].voice` | string | yes |  |  |

### `quests.json` — Quests, objectives and world flags

Schema: `_schemas/quests.schema.json`.

Quest states (dialogue conditions.state): not_started, active, ready, complete. `quest_*_complete` flags are set when the quest is turned in. Passive-point grants total 2 (CANON: 16 points at level 15).

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `states` | array of string | yes | items one of: `not_started`, `active`, `ready`, `complete` |  |
| `flags` | array of object | yes |  | World flags (booleans) and the quest that sets them. |
| `flags[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (flag) | Unique flag id. |
| `flags[].quest` | string | yes | **ref** -> quest |  |
| `quest_items` | array of object | yes |  |  |
| `quest_items[].id` | string | yes | pattern `^qitem_[a-z0-9_]+$`; **id** (quest_item) | Unique quest_item id. |
| `quest_items[].name` | string | yes |  |  |
| `quest_items[].quest` | string | yes | **ref** -> quest |  |
| `quests` | array of object | yes | min 1 items |  |
| `quests[].id` | string | yes | pattern `^quest_[a-z0-9_]+$`; **id** (quest) | Unique quest id. |
| `quests[].name` | string | yes |  |  |
| `quests[].type` | string | yes | one of: `main`, `side` |  |
| `quests[].giver` | string or null | yes | **ref** -> npc |  |
| `quests[].zones` | array of string | yes | min 1 items; items **ref** -> zone |  |
| `quests[].requires_complete` | array of string | yes | items **ref** -> quest |  |
| `quests[].requires_active` | array of string | yes | items **ref** -> quest | Any of these active or complete. |
| `quests[].objectives` | array of object | yes | min 1 items |  |
| `quests[].objectives[].id` | string | yes | pattern `^obj_[a-z0-9_]+$`; **id** (objective) | Unique objective id. |
| `quests[].objectives[].text` | string | yes |  |  |
| `quests[].objectives[].optional` | boolean | yes |  |  |
| `quests[].objectives[].type` | string | yes | one of: `kill`, `reach`, `pick_up`, `talk`, `flag`, `read_lore`, `light_haven`, `turn_in` | How the objective completes (D125). `talk` also completes when a conversation whose lines name the objective finishes; `turn_in` completes at turn-in. |
| `quests[].objectives[].target` | string | yes | **ref** -> enemy, zone, submap, quest_marker, quest_item, npc, flag, lore or haven (by type) | kill: enemy; reach: zone/submap/quest marker; pick_up: quest item; talk/turn_in: npc; flag; read_lore: lore; light_haven: haven. |
| `quests[].objectives[].count` | integer | yes | >= 1 | Kills needed (kill, counted across the whole game); 1 for other types. |
| `quests[].objectives[].zone` | string | no | **ref** -> zone | Zone where the objective happens (map/journal). |
| `quests[].objectives[].flags_on_complete` | array of string | no | items **ref** -> flag | World flags set when the objective completes (quest flags that no dialogue line sets). |
| `quests[].objectives[].alternative` | object | no |  | A second rule `{type, target[, count]}` that also completes the objective (its flags are not set). |
| `quests[].rewards` | object | yes |  |  |
| `quests[].rewards.xp_pct_of_level` | number | yes | >= 0; <= 100 |  |
| `quests[].rewards.passive_points` | integer | yes | >= 0 |  |
| `quests[].rewards.passive_point_grant` | string | no |  |  |
| `quests[].rewards.items` | array of object | no |  |  |
| `quests[].rewards.items[].kind` | string | yes | one of: `generated_item`, `generated_item_choice`, `unique`, `named_item`, `rite_choice` |  |
| `quests[].rewards.items[].count` | integer | yes | >= 1 |  |
| `quests[].rewards.items[].pick` | integer | no | >= 1 |  |
| `quests[].rewards.items[].rarity` | string | no | one of: `common`, `magic`, `rare`, `unique` |  |
| `quests[].rewards.items[].category` | string | no | one of: `weapon`, `off_hand`, `armour`, `accessory` |  |
| `quests[].rewards.items[].class_appropriate` | boolean | no |  |  |
| `quests[].rewards.items[].unique` | string | no | **ref** -> unique |  |
| `quests[].rewards.items[].name` | string | no |  |  |
| `quests[].rewards.items[].base` | string | no | **ref** -> base |  |
| `quests[].rewards.items[].fixed_mods` | array of `mod` | no |  |  |
| `quests[].rewards.items[].rite_unlock_levels` | array of integer | no |  |  |
| `quests[].rewards.items[].requires_flag` | string | no | **ref** -> flag |  |
| `quests[].rewards.gold` | array of object | no |  |  |
| `quests[].rewards.gold[].amount` | number | yes | >= 0 |  |
| `quests[].rewards.gold[].requires_flag` | string | no | **ref** -> flag |  |
| `quests[].rewards.tonic_charges` | integer | no | >= 0 |  |
| `quests[].rewards.permanent_mods` | array of `mod` | no |  |  |
| `quests[].rewards.reagents_random` | integer | no | >= 0 |  |
| `quests[].rewards.unlocks` | array of string | no | items **ref** -> waypoint or unlock_feature |  |
| `quests[].rewards.notes` | string | no |  |  |
| `quests[].flags_set` | array of string | yes | items **ref** -> flag |  |
| `quests[].choice_flags` | array of array of string | yes |  | Mutually exclusive flag groups set by player choices. |

### `lore_pickups.json` — Lore pickups (readable documents)

Schema: `_schemas/lore_pickups.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `text_markup` | string | yes |  |  |
| `forbidden_reading_sanity` | string | yes |  |  |
| `pickups` | array of object | yes | min 1 items |  |
| `pickups[].id` | string | yes | pattern `^lore_[a-z0-9_]+$`; **id** (lore) | Unique lore id. |
| `pickups[].title` | string | yes |  |  |
| `pickups[].zone` | string | yes | **ref** -> zone |  |
| `pickups[].spot` | string | yes |  |  |
| `pickups[].sanity_cost` | number | yes | >= 0; <= 100 |  |
| `pickups[].text` | string | yes |  |  |
| `pickups[].placement` | string | yes | one of: `slot`, `given_in_intro`, `unplaced` |  |
| `pickups[].slot` | string or null | yes | **ref** -> lore_slot |  |
| `pickups[].quest_item` | string or null | yes | **ref** -> quest_item |  |

### `dialogue/<scene_id>.json` — Dialogue scene (one file per scene under dialogue/)

Schema: `_schemas/dialogue_scene.schema.json`.

Applies to every file in Assets/Data/dialogue/. Line ids are unique across all scenes. Lines in a matching state block play in order unless choices/next redirect; `end` closes the conversation. Barks (`conditions.trigger`) with the same trigger form a random pool.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (scene) | Unique scene id. |
| `lines` | array of object | yes | min 1 items |  |
| `lines[].id` | string | yes | pattern `^line_[a-z0-9_]+$`; **id** (line) | Unique line id. |
| `lines[].speaker` | string | yes | **ref** -> npc or enemy or special_speaker | npc id, enemy id, or player / narrator / whisper. |
| `lines[].text` | string | yes |  |  |
| `lines[].emotion` | string | yes | enum (22 values, see schema) |  |
| `lines[].direction` | string | yes |  | VO direction. |
| `lines[].conditions` | object | yes |  | All present keys must match. quest+state go together. |
| `lines[].conditions.quest` | string | no | **ref** -> quest |  |
| `lines[].conditions.state` | string | no | one of: `not_started`, `active`, `ready`, `complete` |  |
| `lines[].conditions.objective` | string | no | **ref** -> objective |  |
| `lines[].conditions.class` | string | no | **ref** -> class |  |
| `lines[].conditions.flag` | string | no | **ref** -> flag |  |
| `lines[].conditions.flag_not` | string | no | **ref** -> flag |  |
| `lines[].conditions.trigger` | string | no | enum (41 values, see schema) |  |
| `lines[].conditions.sanity_state` | string | no | one of: `lucid`, `unsettled`, `fractured`, `mad`, `breakdown` |  |
| `lines[].conditions.zone` | string | no | **ref** -> zone |  |
| `lines[].conditions.enemy` | string | no | **ref** -> enemy |  |
| `lines[].conditions.first_meeting` | boolean | no |  |  |
| `lines[].choices` | array of object | yes |  |  |
| `lines[].choices[].text` | string | yes |  |  |
| `lines[].choices[].next` | string | yes | **ref** -> line |  |
| `lines[].next` | string | no | **ref** -> line |  |
| `lines[].end` | boolean | yes |  |  |
| `lines[].sets_flags` | array of string | yes | items **ref** -> flag |  |

### `name_lists.json` — Random name generators

Schema: `_schemas/name_lists.schema.json`.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `rare_item_rule` | string | yes |  |  |
| `rare_item_first` | array of string | yes | min 1 items |  |
| `rare_item_second` | array of object | yes |  |  |
| `rare_item_second[].group` | string | yes | one of: `weapon`, `firearm`, `tome`, `armour`, `off_hand`, `jewellery`, `charm` |  |
| `rare_item_second[].words` | array of string | yes | min 1 items |  |
| `magic_item_rule` | string | yes |  |  |
| `rare_monster_rule` | string | yes |  |  |
| `rare_monster_prefix` | array of string | yes | min 1 items |  |
| `rare_monster_suffix` | array of string | yes | min 1 items |  |

### `keybinds.json` — Default key bindings

Schema: `_schemas/keybinds.schema.json`.

D10: WASD moves; Rite slots are LMB, RMB, Q, E, R, F; the class signature action is T; dodge is Space. All rebindable.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `version` | integer | yes |  |  |
| `binding_format` | string | yes |  |  |
| `actions` | array of object | yes | min 1 items |  |
| `actions[].id` | string | yes | pattern `^[a-z0-9_]+$`; **id** (action) | Unique action id. |
| `actions[].name` | string | yes |  |  |
| `actions[].group` | string | yes | one of: `movement`, `skills`, `tonics`, `interface` |  |
| `actions[].primary` | string | yes | pattern `^<(Keyboard\|Mouse)>/` | Input System control path. |
| `actions[].secondary` | string or null | yes | pattern `^<(Keyboard\|Mouse)>/` |  |
| `actions[].rebindable` | boolean | yes |  |  |
| `actions[].rite_slot` | integer | no | >= 1; <= 6 |  |
| `actions[].tonic_slot` | integer | no | >= 1; <= 2 |  |

### `_schemas/common.schema.json` — Shared definitions

Schema: `_schemas/common.schema.json`.

**`mod`** — A fixed stat modifier.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `stat` | string | yes | **ref** -> stat | Stat id (stats.json). |
| `kind` | string | yes | one of: `flat`, `increased`, `more`, `override` | How the value combines (see stats.json modifier_kinds). |
| `value` | number | yes |  | Value. Percentages are whole numbers. |
| `per_level` | number | no |  | Added per Rite level above 1 (Rite statuses only). |

**`rolled_mod`** — A stat modifier rolled between min and max when the item drops.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `stat` | string | yes | **ref** -> stat | Stat id (stats.json). |
| `kind` | string | yes | one of: `flat`, `increased`, `more`, `override` |  |
| `min` | number | yes |  | Minimum roll (inclusive). |
| `max` | number | yes |  | Maximum roll (inclusive). |
| `text` | string | no |  | Tooltip template; {0} = rolled value, {1} = second value of a min/max pair. Empty = merged into the previous line. |

**`damage_range`** — A damage roll of one type.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `type` | string | yes | one of: `physical`, `fire`, `cold`, `lightning`, `eldritch` |  |
| `min` | number | yes | >= 0 |  |
| `max` | number | yes | >= 0 |  |

**`range2`** — [min, max] pair.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|

**`vec2`** — [x, z] metres.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|

**`cell`** — [col, row] map cell.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|

**`grid`** — Inventory footprint in cells.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `w` | integer | yes | >= 1 |  |
| `h` | integer | yes | >= 1 |  |

**`attributes`** — Strength / Dexterity / Intellect.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `str` | integer | yes | >= 0 |  |
| `dex` | integer | yes | >= 0 |  |
| `int` | integer | yes | >= 0 |  |

**`resistances`** — Resistance % per damage type (negative = takes more).

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `physical` | number | yes | >= -100; <= 100 |  |
| `fire` | number | yes | >= -100; <= 100 |  |
| `cold` | number | yes | >= -100; <= 100 |  |
| `lightning` | number | yes | >= -100; <= 100 |  |
| `eldritch` | number | yes | >= -100; <= 100 |  |

**`effect`** — A scripted effect handled by code.

| Field | Type | Req | Constraints / refs | Notes |
|---|---|---|---|---|
| `effect_id` | string | yes | **ref** -> effect | Handler id (effects registry in uniques.json). |
| `params` | object | yes | free-form object | Free-form parameter object read by a named handler. |
| `text` | string | yes |  | Tooltip text. |

## 3. Validator checks (tools/validate_data.py)

1. Every data file parses and matches its schema (types, required, no unknown keys, enums, ranges, patterns, array sizes).
2. Ids are unique per id type across all files (e.g. line ids across every dialogue scene).
3. Every `x-ref` resolves (stats, classes, nodes, rites, rite tags, glyph tags, bases, item classes, item tags, affixes, uniques, tonics, reagents, loot tables, enemies, zones, waypoints, pack templates, quests, objectives, flags, npcs, lines, lore, quest items, actions, effects, statuses).
4. Constellation: edges reference existing nodes, no self/duplicate edges, graph connected, every class start node reachable from the root, class `start_node` matches the node's `class_start`.
5. Numeric sanity: min <= max for every rolled mod and damage range, affix tiers ordered (tier 1 highest ilvl and values), weights > 0, level tables complete and increasing, XP table strictly increasing, zone level ranges ordered, fixed pack levels inside the zone range.
6. Rites: payload/behaviour refs resolve inside each Rite, glyph tags exist on at least one Rite, class rite pools match `class_id`, default slots unique per class.
7. Items: starting gear fits the slot, affix allowed tags exist on some base, unique bases exist, encounter pools reference uniques.
8. Dialogue: every `next` / choice target exists; quest+state conditions refer to real quests; speakers resolve.
9. Every stat in stats.json is either used somewhere or reported as unused (warning only).
10. Enemy AI data (Core/AI):
    - every attack has structured `telegraphs` with the size fields its shape needs, and combos have one telegraph per wind-up;
    - decal wind-ups are at least 0.35 s (except `continuous`), and a damaging attack cannot have only `none` telegraphs;
    - `use` triggers that need values have them;
    - `follow_up`, `via_attack` and `add_waves[].attacks` resolve to real attacks;
    - multi-hit attacks have `hit_interval_s`;
    - `ai.orbit_m` is ordered, and phase `water_level` ids exist;
    - waves have `at_hp_pct` or `phase` + `every_s`;
    - encounter archetypes have phases and their required `encounter_params` keys.
10. Integration checks (D120–D133): `affixes[].same_roll` tiers roll identical ranges; enemy `horror_rating` <= `constants.sanity.drains.horror_sight.rating_max`; flat-chance ailments (bleed) carry `ailment_chance_pct`; attack `tags` = one of attack/spell + at least one of melee/projectile/area; quest objective `target` matches its `type` and `count` > 1 only on kill; exit `unlock` is exactly `{flag}` or `{quest, state}`; lore slots marked `spare` must be empty and are reported as info.

Stats registered but not referenced by any data yet (fine; Mechanics/code use them): `action_speed_pct`, `ailment_chance_pct`, `ailment_duration_pct`, `ailment_threshold_pct`, `area_damage_pct`, `attack_added_cold_max`, `attack_added_cold_min`, `attack_added_eldritch_max`, `attack_added_eldritch_min`, `attack_added_fire_max`, `attack_added_fire_min`, `attack_added_lightning_max`, `attack_added_lightning_min`, `bleed_duration_pct`, `burn_avoid_pct`, `burn_damage_pct`, `burn_duration_pct`, `chain_add`, `chill_avoid_pct`, `chill_duration_pct`, `cold_pen_pct`, `convert`, `cooldown_add_s`, `cooldown_more_pct`, `cooldown_recovery_pct`, `cost_mult_pct`, `crit_chance_base`, `damage_over_time_pct`, `dodge_distance_pct`, `dread_avoid_pct`, `dread_duration_pct`, `duration_add_s`, `eldritch_pen_pct`, `eldritch_sanity_ratio_pct`, `fire_pen_pct`, `freeze_avoid_pct`, `freeze_duration_pct`, `gain_as_extra`, `item_quantity_pct`, `life_recovery_pct`, `lightning_pen_pct`, `max_block_chance_pct`, `max_cold_res_pct`, `max_eldritch_res_pct`, `max_elemental_res_pct`, `max_fire_res_pct`, `max_lightning_res_pct`, `max_sanity`, `minion_count`, `physical_damage_reduction_pct`, `projectile_count`, `radius_add_m`, `range_add_m`, `rite_level_add` (read by the Rite panel, D124), `rounds_per_tick`, `rounds_per_use`, `sanity_bonus_effect_pct`, `sanity_cost_pct`, `sanity_on_kill`, `self_ailment_duration_pct`, `shock_avoid_pct`, `shock_duration_pct`, `shock_effect_pct`, `skill_duration_pct`, `spell_added_physical_max`, `spell_added_physical_min`, `spread_deg_set`, `strikes_add`, `ward_recharge_delay_pct`, `ward_recharge_rate_pct`, `will_cost_pct`, `will_regen_pct`, `xp_gain_pct`.
