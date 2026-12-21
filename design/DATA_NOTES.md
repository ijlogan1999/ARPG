# DATA_NOTES — data-normalisation decisions (for the Lead to fold into swarm/DECISIONS.md)

Each line is a choice made while building `Assets/Data/` where the drafts conflicted or were incomplete and DECISIONS.md did not cover it.

## Enemies

- DN01 Monster rarity item quantity/rarity bonuses: Items' loot tables (loot_tables.json) are authoritative; Enemies' rarity.item_quantity_pct/item_rarity_pct (e.g. magic +60%/+30%) were dropped to avoid double counting.
- DN02 Monster mods given structured stat modifiers + named effect handlers (text kept); new stats physical_gain_as_eldritch_pct, sanity_loss_aura_per_sec, light_radius_aura_pct. 'poise_mult x2' -> poise more 100.
- DN03 Regular enemies, elites, mini-boss and boss merged into one enemies[] array with tier + fixed_rarity; boss phase attacks flattened into attacks[] with a phase field; sanity_on_sight renamed horror_rating (Mechanics' horror_sight base). Nell Greeley inherits the Hearer's stats/attacks (based_on).

## Controls

- DN04 Tonic keys: 1 and 2 only (mechanics/items have 2 tonic slots, D10 says 1-2); UI_SPEC's 'Tonics 1-4' should shrink to 2 slots.
- DN05 Map: Tab is the primary map-overlay key and M the secondary binding of the same action (task list asked for both M and Tab).

## Skills

- DN06 Rite default_key replaced by default_slot 1-6 (LMB, RMB, Q, E, R, F per D10); bindings live in keybinds.json.
- DN07 Rite status/insight stat dicts converted to stat modifiers: '*_less_pct' keys become kind 'more' with a negative value on the base stat (damage_taken_less_pct -> damage_taken_pct more -15), armour_pct/poise_pct -> armour/poise increased, eldritch_resist_add -> eldritch_res_pct.

## Classes

- DN08 Class action key is T (D10), not F as in classes.json drafts; stored as keybind_action 'class_action'.
- DN09 Gunfighter chamber/reload tables removed from the class; item bases' base_stats.chambers / reload_time_s are authoritative (D60: they apply to every class). dodge_reload_rounds gains rifle = 1.
- DN10 native_weapons now use item_class ids (grimoire->tome, sledgehammer->maul, cargo_hook->cudgel, trench_knife->ritual_dagger); Scholar's two-handed cane dropped (D53).
- DN11 recommended_rites (role text) replaced by rite_pool: the 9 class Rites from skills.json sorted by unlock_level; starting_rite = the level-1 Rite.

## Items

- DN12 Unique stat blocks renamed to Lore ids/names (D54): uniq_last_six -> uniq_the_montfaucon_witness, uniq_bootleggers_requiem -> uniq_night_tide_chopper, uniq_gravediggers_coach_gun -> uniq_bitter_harvest, uniq_marginalia -> uniq_codex_of_the_ninth_fathom, uniq_keepers_lamp -> uniq_lantern_of_the_low_mass, uniq_witch_house_athame -> uniq_whitcombes_last_lancet, uniq_bare_knuckle_saint -> uniq_last_spike_of_gallows_cut, uniq_harbourmasters_hook -> uniq_the_tide_bishops_thurible, uniq_drowned_mans_slicker -> uniq_the_undertakers_frock, uniq_crown_of_wrong_stars -> uniq_the_brass_saint, uniq_drowned_brides_band -> uniq_the_ring_that_came_back, uniq_ferrymans_dollar -> uniq_keepers_prism. Lore names left unused: uniq_st_brendans_drowned_medal, uniq_tidewalkers (kept in uniques.json unused_lore_names for Act II).
- DN13 uniq_bitter_harvest sits on the coach-gun block (Orchard-Father pool, Thessaly theme); its flavor line was adapted from 'Jonas's gloves' to 'Jonas's coach gun' - Lore to confirm wording.
- DN14 uniq_keepers_prism is the charm block (ex Ferryman's Dollar, breakdown cheat) so Abijah's quest gift (quest_s01) is a charm as ACT1_STORY says; uniq_the_ring_that_came_back is the ring block (Tom's quest_s02 'keep the ring' outcome).
- DN15 Life tonic default recovery: Mechanics' 35% vs Items' small vial 30% - tonics.json bases (Items) are authoritative; constants.json no longer carries tonic defaults.
- DN16 Placeholder encounter ids replaced: boss_tide_bishop -> lt_enc_tide_bishop (enemy_boss_tide_bishop), miniboss_z03 -> lt_enc_orchard_father, elite_z04 -> lt_enc_lantern_deacon, z02b_lighthouse_keeper_event -> lt_enc_wreck_captain (the Grey Rock elite).
- DN17 Lantern-Deacon unique: first kill guaranteed (ACT1_STORY m04 / ENEMIES say guaranteed; Items had 40%), 40% after; pool gains uniq_lantern_of_the_low_mass (story suggestion). Tide-Bishop pool gains uniq_the_tide_bishops_thurible (weight 25) per Lore's suggestion.
- DN18 Encounter guaranteed rares follow ENEMIES.md (boss 3, Orchard-Father 2, Lantern-Deacon 2, Wreck-Captain 1); Items' boss pool chances kept (mini-boss 40%, lighthouse 50%, boss repeat 35%).

## Levels

- DN19 Zone chest types mapped to Items' chest tables: chest_common -> chest_footlocker, chest_ornate -> chest_strongbox (z04 flooded crypt hall reliquary -> chest_reliquary), secrets' chest_secret -> chest_footlocker; z01_chest_01 (first carriage) -> chest_tutorial_footlocker (guaranteed magic class weapon). Crates and Hue-Lit Caches are not yet placed by Level Design.
- DN20 Duplicate waypoint id wp_cistern_stair (z04 and z05): z05's copy renamed wp_cistern_descent.
- DN21 Lore slots assigned to FLAVOR pickups in slot order; spare slots lore_z03_04 and lore_z04_03 left empty (lore_id null). Added lore_z00_02 at Pell's counter for lore_pells_price_list. lore_whitcombes_letter is given in the intro (no slot); lore_rumrunner_manifest has no z02b slot yet - Level Design to add one on the causeway wreck and re-check positions vs FLAVOR's suggested spots.
- DN22 Hub NPC 'npc_pell' renamed npc_ozias_pell (Lore id). Quest markers' objective text parsed into objectives[] (obj ids).

## Lore

- DN23 Speaker enemy_eben_coffin became npc_eben_coffin (new npcs.json entry: scripted, non-hostile, no enemy stats). Speakers enemy_orchard_father / enemy_lantern_deacon / enemy_nell_greeley remapped to the Enemies ids enemy_mini_orchard_father / enemy_elite_lantern_deacon / enemy_named_nell_greeley.
- DN24 Lore pickups marked [Sanity] cost the Mechanics 'minor' forbidden-reading amount (5); none use 'major' yet. Markdown emphasis converted to Unity rich-text tags.

## Quests

- DN25 Quest XP = 15% (main) / 10% (side) of the current level's xp_to_next (D72). Passive grants: quest_m03 (reward_passive_point_voss) and quest_s01 (reward_passive_point_lowe).
- DN26 quest_m02 reward adds the Skills acquisition beat: a choice of the class level-4 or level-5 Rite (the other is sold by Pell).
- DN27 Small invented numbers: Dutch pays $150 (clean flame) or $75 (Hue kept); Ada's Lucky Horseshoe Nail = rare charm (base_silver_dollar) with fixed +0.05 Sanity regen/s; Miriam's blessing = permanent +5% reduced Sanity loss (max Sanity is capped at 100, so not +5 max Sanity); Tom's gutting knife = magic base_trench_knife. Tonic +1 max charge suggestion for m03 not applied (Mechanics to decide).
- DN28 Prerequisites: m02-m05 chain on completion; s01/s02 need quest_m02 active (or later); s03 needs quest_m03 active; s04 needs quest_m04 active.

## Stats

- DN29 Stat registry = Mechanics' 131 stats + 50 new character/status/tonic stats + 6 keystone flags + 22 item-local + 30 skill-local ops. Remaps: armour_pct->armour (increased), poise_pct->poise (increased), phys_to_eldritch_pct->physical_to_eldritch_pct, eldritch_resist_add->eldritch_res_pct, attack_cast_speed_pct->attack_speed_pct + cast_speed_pct, *_less_pct -> base stat with kind 'more' and negative value.
- DN30 Kept as their own ids (no clean synonym): curse_effect_pct, curse_duration_pct, trap_damage_pct, trap_throw_speed_pct, trap_cooldown_recovery_pct, eldritch_damage_taken_pct, spell_crit_chance_pct, self_dread_duration_reduced_pct (positive = shorter), water_slow_reduced_pct, tonic_charges_used_reduced_pct. A tag-conditional modifier system can fold these later.

