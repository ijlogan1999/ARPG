"""Stat registry: mechanics stats + every new stat id used by classes, constellation, items, skills, enemies."""
from common import *

# stat ids remapped to one canonical id: draft_id -> (canonical_id, kind_override or None, value_sign)
REMAP = {
    "armour_pct": ("armour", "increased", 1),
    "poise_pct": ("poise", "increased", 1),
    "phys_to_eldritch_pct": ("physical_to_eldritch_pct", None, 1),
    "eldritch_resist_add": ("eldritch_res_pct", None, 1),
    "attack_cast_speed_pct": (None, None, 1),  # split into attack_speed_pct + cast_speed_pct by caller
    "max_life_pct": ("max_life", "increased", 1),
    "evasion_pct": ("evasion", "increased", 1),
    "max_ward_pct": ("max_ward", "increased", 1),
    "damage_taken_less_pct": ("damage_taken_pct", "more", -1),
    "movement_speed_less_pct": ("movement_speed_pct", "more", -1),
    "damage_dealt_less_pct": ("damage_pct", "more", -1),
}

# (id, group, scope, kind, default, min, max, integer, description, format)
NEW_STATS = [
    # class mechanics
    ("marginalia_max_stacks", "class", "character", "additive", 0, 0, None, True, "Additional maximum Marginalia at every Sanity state except Breakdown (Occult Scholar).", "+{0} maximum Marginalia"),
    ("chamber_count_flat", "class", "character", "additive", 0, None, None, True, "Additional rounds per firearm cylinder/magazine (x5 for Tommy Guns).", "+{0} Chambers"),
    ("inscribed_rounds_flat", "class", "character", "additive", 0, 0, None, True, "Additional Inscribed Rounds at the end of each cylinder (Gunfighter only).", "+{0} Inscribed Rounds"),
    ("reload_speed_pct", "class", "character", "additive", 0, -80, None, False, "Increased firearm reload speed (negative = slower).", "{0}% increased Reload Speed"),
    ("reload_on_dodge_flat", "class", "character", "additive", 0, 0, None, True, "Additional rounds loaded by each dodge roll (x4 for Tommy Guns; Gunfighter only).", "Dodge Rolls load {0} additional rounds"),
    ("fervour_gain_pct", "class", "character", "additive", 0, -100, None, False, "Increased Fervour gained (Zealot).", "{0}% increased Fervour gained"),
    ("fervour_sanity_absorb_pct", "class", "character", "additive", 0, -100, None, False, "Increased Sanity absorbed per point of Fervour (Zealot).", "{0}% increased Sanity absorbed by Fervour"),
    ("damage_vs_hue_touched_pct", "offence", "character", "additive", 0, None, None, False, "Increased damage against Hue-touched enemies.", "{0}% increased Damage against Hue-touched enemies"),
    # offence
    ("curse_effect_pct", "skill", "character", "additive", 0, -80, None, False, "Increased effect of curses you apply.", "{0}% increased Curse Effect"),
    ("curse_duration_pct", "skill", "character", "additive", 0, -80, None, False, "Increased duration of curses you apply.", "{0}% increased Curse Duration"),
    ("minion_attack_speed_pct", "minion", "character", "additive", 0, -80, None, False, "Increased minion attack speed.", "Minions have {0}% increased Attack Speed"),
    ("trap_damage_pct", "offence", "character", "additive", 0, None, None, False, "Increased damage with trap-tagged Rites.", "{0}% increased Trap Damage"),
    ("trap_throw_speed_pct", "speed", "character", "additive", 0, -80, None, False, "Increased use speed of trap-tagged Rites.", "{0}% increased Trap Throwing Speed"),
    ("trap_cooldown_recovery_pct", "speed", "character", "additive", 0, -50, None, False, "Increased cooldown recovery of trap-tagged Rites.", "{0}% increased Trap Cooldown Recovery"),
    ("stun_duration_pct", "offence", "character", "additive", 0, -80, None, False, "Increased duration of stuns you inflict.", "{0}% increased Stun Duration"),
    ("physical_to_eldritch_pct", "offence", "character", "additive", 0, 0, 100, False, "% of physical damage converted to eldritch (Mechanics conversion order).", "{0}% of Physical Damage converted to Eldritch Damage"),
    ("physical_gain_as_eldritch_pct", "offence", "character", "additive", 0, 0, None, False, "Gain % of physical damage as extra eldritch damage (monster mod Hue-Touched).", "Gain {0}% of Physical Damage as extra Eldritch Damage"),
    ("spell_crit_chance_pct", "offence", "character", "additive", 0, None, None, False, "Increased critical strike chance for spells.", "{0}% increased Spell Critical Strike Chance"),
    ("ailment_damage_pct", "ailment", "character", "additive", 0, None, None, False, "Increased damage of damage-over-time ailments (bleed, burn).", "{0}% increased Damage with Ailments"),
    ("damage_vs_unseen_pct", "offence", "character", "additive", 0, None, None, False, "Increased damage against Unseen enemies.", "{0}% increased Damage against Unseen enemies"),
    ("damage_pct_while_fractured_or_lower", "sanity", "character", "additive", 0, None, None, False, "Increased damage while Fractured, Mad or in Breakdown.", "{0}% increased Damage while Fractured or Mad"),
    ("damage_pct_per_10_missing_sanity", "sanity", "character", "additive", 0, None, None, False, "Increased damage per 10 missing Sanity.", "{0}% increased Damage per 10 missing Sanity"),
    ("knockback_chance_pct", "offence", "character", "additive", 0, 0, 100, False, "Chance to knock enemies back on hit.", "{0}% chance to Knock Back on Hit"),
    ("pierce_chance_pct", "skill", "character", "additive", 0, 0, 100, False, "Chance for projectiles to pierce an additional enemy.", "Projectiles have {0}% chance to Pierce an additional enemy"),
    # defence / recovery
    ("eldritch_damage_taken_pct", "defence", "character", "additive", 0, -90, None, False, "Increased eldritch damage taken (negative = reduced).", "{0}% increased Eldritch Damage taken"),
    ("physical_damage_taken_pct", "defence", "character", "additive", 0, -90, None, False, "Increased physical damage taken (used by debuffs on enemies).", "{0}% increased Physical Damage taken"),
    ("all_res_pct_while_lucid", "defence", "character", "additive", 0, None, None, False, "Added to every resistance while Lucid.", "+{0}% to all Resistances while Lucid"),
    ("life_on_kill_pct", "recovery", "character", "additive", 0, 0, None, False, "% of maximum Life recovered on kill.", "Recover {0}% of maximum Life on kill"),
    ("damage_taken_recouped_as_life_pct", "recovery", "character", "additive", 0, 0, 100, False, "% of damage taken recovered as Life over 3 s.", "{0}% of Damage taken Recouped as Life"),
    ("self_dread_duration_reduced_pct", "defence", "character", "additive", 0, 0, 90, False, "Reduced duration of Dread on you (positive = shorter).", "{0}% reduced Duration of Dread on you"),
    ("water_slow_reduced_pct", "mobility", "character", "additive", 0, 0, 100, False, "Reduced movement penalty from shallow water.", "{0}% reduced Movement Speed penalty from Water"),
    ("stagger_immune", "defence", "character", "flag", 0, 0, 1, True, "Rule flag: cannot be staggered while 1.", "Cannot be Staggered"),
    ("rooted", "defence", "status", "flag", 0, 0, 1, True, "Rule flag on statuses: target cannot move while 1.", "Rooted"),
    ("taunted_to_owner", "defence", "status", "flag", 0, 0, 1, True, "Rule flag on statuses: target must attack the status owner.", "Taunted"),
    ("damage_taken_from_owner_attacks_pct", "defence", "status", "additive", 0, None, None, False, "Increased damage taken from the status owner's attacks (Dead Man's Mark).", "Takes {0}% increased Damage from your Attacks"),
    ("withered_eldritch_taken_pct_per_s", "defence", "status", "additive", 0, 0, None, False, "Withered: increased eldritch damage taken per second of exposure.", "{0}% increased Eldritch Damage taken per second"),
    ("withered_max_stacks", "defence", "status", "additive", 0, 0, None, True, "Withered: maximum stacks.", "Up to {0} Withered stacks"),
    # sanity
    ("sanity_restore_cap", "sanity", "character", "override", 100, 0, 100, True, "Absolute cap on Sanity restoration (keystone only; default 100 = no cap).", "Sanity cannot be restored above {0}"),
    ("sanity_on_kill_chance_pct", "sanity", "character", "additive", 0, 0, 100, False, "Chance to recover 1 Sanity on kill.", "{0}% chance to recover 1 Sanity when you kill an enemy"),
    ("sanity_regen_per_min_while_lucid", "sanity", "character", "scalable", 0, 0, None, False, "Sanity regenerated per minute while Lucid.", "Regenerate {0} Sanity per minute while Lucid"),
    ("sanity_loss_from_eldritch_reduced_pct", "sanity", "character", "additive", 0, 0, 100, False, "Reduced Sanity loss from Eldritch damage taken.", "{0}% reduced Sanity loss from Eldritch Damage"),
    ("sanity_loss_aura_per_sec", "sanity", "enemy", "scalable", 0, 0, None, False, "Enemy aura: Sanity drained per second from the player inside the aura radius.", "Drains {0} Sanity per second nearby"),
    ("light_radius_aura_pct", "utility", "enemy", "additive", 0, -100, None, False, "Enemy aura: increased (negative = reduced) light radius for the player inside the aura.", "Nearby light radius {0}%"),
    # tonic-local
    ("tonic_max_charges_flat", "tonic", "tonic_local", "additive", 0, None, None, True, "Additional maximum charges on this tonic.", "+{0} to maximum Charges"),
    ("tonic_charges_used_reduced_pct", "tonic", "tonic_local", "additive", 0, 0, 90, False, "Reduced charges used by this tonic.", "{0}% reduced Charges used"),
    ("tonic_cure_bleed", "tonic", "tonic_local", "flag", 0, 0, 1, True, "Using this tonic removes Bleed.", "Removes Bleeding when used"),
    ("tonic_cure_chill", "tonic", "tonic_local", "flag", 0, 0, 1, True, "Using this tonic removes Chill and Freeze.", "Removes Chill and Freeze when used"),
    ("tonic_cure_dread", "tonic", "tonic_local", "flag", 0, 0, 1, True, "Using this tonic removes Dread.", "Removes Dread when used"),
    ("tonic_defences_pct", "tonic", "tonic_local", "additive", 0, 0, None, False, "Increased Armour and Evasion during this tonic's effect.", "{0}% increased Armour and Evasion during effect"),
    ("tonic_movement_speed_pct", "tonic", "tonic_local", "additive", 0, 0, None, False, "Increased movement speed during this tonic's effect.", "{0}% increased Movement Speed during effect"),
]

KEYSTONES = ["keystone_unbound_mind", "keystone_dead_mans_hand", "keystone_unbending_vow",
             "keystone_wrong_angles", "keystone_dry_law", "keystone_hymn_from_below"]

LOCAL_STATS = [
    ("local_physical_damage_pct", "{0}% increased Physical Damage", "Increased physical damage of this weapon."),
    ("local_attack_speed_pct", "{0}% increased Attack Speed", "Increased attack speed of this weapon."),
    ("local_crit_chance_pct", "{0}% increased Critical Strike Chance", "Increased critical strike chance of this weapon."),
    ("local_added_physical_min", "Adds {0} to {1} Physical Damage", "Physical damage added to this weapon (min)."),
    ("local_added_physical_max", "Adds {0} to {1} Physical Damage", "Physical damage added to this weapon (max)."),
    ("local_added_fire_min", "Adds {0} to {1} Fire Damage", "Fire damage added to this weapon (min)."),
    ("local_added_fire_max", "Adds {0} to {1} Fire Damage", "Fire damage added to this weapon (max)."),
    ("local_added_cold_min", "Adds {0} to {1} Cold Damage", "Cold damage added to this weapon (min)."),
    ("local_added_cold_max", "Adds {0} to {1} Cold Damage", "Cold damage added to this weapon (max)."),
    ("local_added_lightning_min", "Adds {0} to {1} Lightning Damage", "Lightning damage added to this weapon (min)."),
    ("local_added_lightning_max", "Adds {0} to {1} Lightning Damage", "Lightning damage added to this weapon (max)."),
    ("local_added_eldritch_min", "Adds {0} to {1} Eldritch Damage", "Eldritch damage added to this weapon (min)."),
    ("local_added_eldritch_max", "Adds {0} to {1} Eldritch Damage", "Eldritch damage added to this weapon (max)."),
    ("local_physical_to_eldritch_pct", "{0}% of Physical Damage converted to Eldritch Damage", "Conversion applied to this weapon only."),
    ("local_armour_flat", "+{0} to Armour", "Armour added to this item."),
    ("local_armour_pct", "{0}% increased Armour", "Increased armour of this item."),
    ("local_evasion_flat", "+{0} to Evasion Rating", "Evasion added to this item."),
    ("local_evasion_pct", "{0}% increased Evasion Rating", "Increased evasion of this item."),
    ("local_ward_flat", "+{0} to maximum Ward", "Ward added to this item."),
    ("local_ward_pct", "{0}% increased Ward", "Increased ward of this item."),
    ("local_defences_pct", "{0}% increased Armour, Evasion and Ward", "Increased all defences of this item."),
    ("local_block_chance_pct", "+{0}% Chance to Block", "Block chance added to this shield."),
]

# skill-local "ops" that Glyphs and Insight tiers apply to a single Rite (numeric).
SKILL_LOCAL_DESC = {
    "projectile_count_add": "Additional projectiles fired.", "projectile_speed_pct": "Increased projectile speed.",
    "pierce_add": "Projectiles pierce additional enemies.", "chain_add": "Additional chains.",
    "spread_deg_set": "Sets projectile spread angle (degrees).", "area_pct": "Increased area of effect for this Rite.",
    "radius_add_m": "Added radius (m).", "range_add_m": "Added range (m).", "more_damage_pct": "More damage (separate multiplier).",
    "more_area_damage_pct": "More area damage.", "more_melee_damage_pct": "More melee damage.",
    "more_dot_damage_pct": "More damage over time.", "more_summoned_damage_pct": "More minion damage.",
    "use_speed_more_pct": "More use speed.", "duration_pct": "Increased duration for this Rite.",
    "duration_add_s": "Added duration (s).", "cooldown_add_s": "Added cooldown (s, negative = shorter).",
    "cooldown_more_pct": "More cooldown (negative = shorter).", "cost_mult_pct": "Will cost multiplier (%).",
    "sanity_cost_add": "Added Sanity cost per use.", "convert_to_eldritch_pct": "% of damage converted to eldritch.",
    "convert": "Damage conversion (params: from, to, pct).", "gain_as_extra": "Gain damage as extra (params: from, to, pct).",
    "ailment_chance_add": "Added chance (percentage points) to every ailment this Rite inflicts.",
    "stagger_more_pct": "More stagger build-up.", "max_instances_add": "Additional max instances (traps, totems, ground effects).",
    "summoned_life_pct": "Increased minion life.", "insight_level_add": "Added insight level for this Rite.",
    "strikes_add": "Additional strikes.", "rounds_per_use": "Rounds consumed per use.", "rounds_per_tick": "Rounds consumed per channel tick.",
}
