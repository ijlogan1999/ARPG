"""monster_mods, enemies, loot_tables, vendors, zones, quests, npcs, lore_pickups, dialogue"""
from common import *
import glob

SPEAKER_REMAP = {"enemy_orchard_father": "enemy_mini_orchard_father", "enemy_lantern_deacon": "enemy_elite_lantern_deacon",
                 "enemy_nell_greeley": "enemy_named_nell_greeley", "enemy_eben_coffin": "npc_eben_coffin"}

MOD_STRUCT = {
    "mod_brine_soaked": ([("max_life", "increased", 40), ("cold_res_pct", "flat", 30)], [("death_puddle", {"radius_m": 3, "duration_s": 4, "applies_ailment": "chill", "movement_speed_pct": -15})]),
    "mod_hue_touched": ([("physical_gain_as_eldritch_pct", "flat", 30), ("dread_chance_pct", "flat", 20)], []),
    "mod_whispering": ([("sanity_loss_aura_per_sec", "flat", 0.6)], [("aura", {"radius_m": 8, "whisper_text": True})]),
    "mod_barnacled": ([("armour", "increased", 60), ("poise", "more", 100), ("bleed_avoid_pct", "flat", 100)], []),
    "mod_gaunt": ([("movement_speed_pct", "flat", 25), ("attack_speed_pct", "flat", 20), ("max_life", "increased", -15)], []),
    "mod_hollow": ([], [("death_burst", {"delay_s": 1.0, "radius_m": 2.5, "damage_type": "eldritch", "damage_pct_of_hit": 100, "applies_ailment": "dread"})]),
    "mod_kindred": ([], [("ally_aura", {"radius_m": 10, "damage_pct": 20, "movement_speed_pct": 15, "stops_when_staggered": True})]),
    "mod_lamp_eater": ([("light_radius_aura_pct", "flat", -40)], [("aura", {"radius_m": 10, "extinguishes_player_lamps": True})]),
    "mod_tidebound_step": ([], [("water_blink", {"interval_s": 6, "max_distance_m": 8, "tell_s": 0.5})]),
    "mod_many_mouthed": ([("life_leech_pct", "flat", 5)], [("regen_when_unhit", {"life_regen_pct": 2, "after_s": 4})]),
    "mod_star_marked": ([], [("phantom_on_hit", {"chance_pct": 20})]),
}
ZONE_SHORT = {"z01": "z01_rail_cut", "z02": "z02_saltworks", "z02b": "z02b_lighthouse", "z03": "z03_hollow_fields",
              "z04": "z04_st_brine", "z05": "z05_cistern"}

def build_monster_mods():
    mm = []
    order = list(ZONE_SHORT.values())
    for m in EN["monster_mods"]:
        stats, effs = MOD_STRUCT[m["id"]]
        o = OrderedDict(id=m["id"], name=m["name"], allowed_rarities=m["allowed"], weight=m["weight"],
                        mods=[x for s, k, v in stats for x in mod(s, v, k, "monster_mods")],
                        effects=[OrderedDict(effect=e, params=p) for e, p in effs],
                        text=m["effect"], visual=m["visual"])
        if "zone_min" in m:
            o["min_zone"] = ZONE_SHORT[m["zone_min"]]
        if "zones" in m:
            o["zones"] = m["zones"]
        mm.append(o)
    FILES["monster_mods.json"] = OrderedDict(version=1, zone_order=order, mods=mm)
    note("enemies", "Monster mods given structured stat modifiers + named effect handlers (text kept); new stats physical_gain_as_eldritch_pct, sanity_loss_aura_per_sec, light_radius_aura_pct. 'poise_mult x2' -> poise more 100.")
    schema_file("monster_mods", "Monster modifiers (magic/rare)", Obj({"version": Int(),
        "zone_order": Arr(Ref("zone"), "Critical-path order used by min_zone."),
        "mods": Arr(Obj({"id": Id("monster_mod", prefix="mod_"), "name": Str(min_len=1),
                         "allowed_rarities": Arr(Str(enum=["magic", "rare"]), min_items=1), "weight": Num(xmin=0),
                         "mods": Arr(C("mod")), "effects": Arr(Obj({"effect": Str(enum=sorted({e for v in MOD_STRUCT.values() for e, _ in v[1]})), "params": Free()})),
                         "text": Str(), "visual": Str(), "min_zone": Ref("zone"), "zones": Arr(Ref("zone"))},
                        opt=["min_zone", "zones"]), min_items=1)}))

def norm_attack(a, phase=None):
    o = OrderedDict()
    for k, v in a.items():
        if k in ("ailment", "damage_type") and v == "none":
            v = None
        o[k] = v
    if phase and "phase" not in o:
        o["phase"] = phase
    o.setdefault("ailment", None)
    return o

def build_enemies():
    out = []
    loot_ref = {"enemy_boss_tide_bishop": "lt_enc_tide_bishop", "enemy_mini_orchard_father": "lt_enc_orchard_father",
                "enemy_elite_lantern_deacon": "lt_enc_lantern_deacon", "enemy_elite_wreck_captain": "lt_enc_wreck_captain",
                "enemy_named_nell_greeley": "lt_enc_nell_greeley", "enemy_unseen_colour_that_walks": "lt_enc_colour_that_walks"}
    fixed = {"elite": "unique", "mini_boss": "unique", "boss": "boss", "unique_named": "unique"}
    allx = EN["enemies"] + EN["elites"] + [EN["boss"]]
    for x in allx:
        x = copy.deepcopy(x)
        o = OrderedDict(id=x["id"], name=x["name"], tier=x["tier"], fixed_rarity=fixed.get(x["tier"]),
                        faction=x.get("faction"), role=x["role"])
        o["zones"] = x.get("zones") or [x["zone"]]
        o["monster_level"] = x.get("monster_level")
        for k in ("life_mult", "damage_mult", "xp_mult", "poise_mult"):
            o[k] = x.get(k, 1.0)
        o["horror_rating"] = x.get("sanity_on_sight", 0)
        if x.get("base"):
            o["based_on"] = x["base"]
            base = next(b for b in EN["enemies"] if b["id"] == x["base"])
            for k in ("move_speed_mps", "resistances", "animations", "sfx", "size_m", "aggro_radius_m", "leash_m", "behaviour"):
                x.setdefault(k, copy.deepcopy(base.get(k)))
            x["attacks"] = []  # uses the base enemy's attacks (attacks_note); avoids duplicate attack ids
        for k in ("size_m", "aggro_radius_m", "leash_m", "move_speed_mps", "resistances"):
            if x.get(k) is not None:
                o[k] = x[k]
        if x["tier"] == "unseen":
            o["unseen_min_threshold"] = x["threshold"]
        atks = [norm_attack(a) for a in x.get("attacks", [])]
        phases = []
        for p in x.get("phases", []):
            p = OrderedDict(p)
            for a in p.pop("attacks", []):
                atks.append(norm_attack(a, p["id"]))
            phases.append(p)
        o["attacks"] = atks
        if phases:
            o["phases"] = phases
        if "loot" in x or x["id"] in loot_ref:
            o["loot_table"] = loot_ref[x["id"]]
        extras = OrderedDict()
        for k in ("behaviour", "pack", "preferred_range_m", "spawner", "size_note", "ambush_trigger_m", "flies",
                  "stagger_immune", "phases_through_walls", "spawn_note", "attacks_note", "optional", "arena",
                  "target_fight_time_s", "arena_hazard", "adds", "sanity_pressure", "enrage", "death", "music_hooks",
                  "expected_player_level", "life_split_note", "poise_note", "name_note", "total_life_vs_normal",
                  "loot", "drop", "guaranteed_drop"):
            if k in x:
                extras[{"loot": "loot_notes", "drop": "drop_notes", "guaranteed_drop": "drop_notes"}.get(k, k)] = x[k]
        o.update(extras)
        o["visual"] = x["visual"]
        sfx = x.get("sfx", [])
        fixed_sfx = []
        for s in sfx:
            if fixed_sfx and not s.startswith("sfx_"):
                fixed_sfx[-1] += ", " + s
            else:
                fixed_sfx.append(s)
        o["animations"] = x.get("animations", [])
        o["sfx"] = fixed_sfx
        out.append(o)
    FILES["enemies.json"] = OrderedDict(version=1, conventions=EN["conventions"],
        hallucinations=EN["hallucinations"], unseen_rules=EN["unseen_rules"], enemies=out)
    note("enemies", "Regular enemies, elites, mini-boss and boss merged into one enemies[] array with tier + fixed_rarity; boss phase attacks flattened into attacks[] with a phase field; sanity_on_sight renamed horror_rating (Mechanics' horror_sight base). Nell Greeley inherits the Hearer's stats/attacks (based_on).")
    atk = patch(infer_many(a for e in out for a in e["attacks"]), {
        "damage_type": NEnum(DAMAGE_TYPES),
        "colour": Str("Telegraph colour = damage type palette.", enum=DAMAGE_TYPES),
        "ailment": NEnum(AILMENTS), "id": Id("attack", prefix="atk_")})
    es = patch(infer_many(out), {"attacks": Arr(atk), "id": Id("enemy", prefix="enemy_"),
        "tier": Str(enum=["regular", "unique_named", "unseen", "elite", "mini_boss", "boss"]),
        "fixed_rarity": NEnum(["unique", "boss"]),
        "zones": Arr(Ref("zone"), min_items=1), "resistances": C("resistances"), "loot_table": Ref("loot_table"),
        "unseen_min_threshold": Str(enum=["fractured", "mad"]), "based_on": Ref("enemy"),
        "life_mult": Num(xmin=0), "damage_mult": Num(xmin=0), "xp_mult": Num(xmin=0), "poise_mult": Num(mn=0),
        "horror_rating": Num("One-time sanity loss on first sight (Mechanics horror_sight base).", mn=0),
        "monster_level": Int("Fixed level for elites/boss; null = from zone pack.", mn=1, mx=100, nullable=True)})
    es["properties"]["move_speed_mps"] = Obj({"walk": Num(mn=0), "chase": Num(mn=0), "charge": Num(mn=0)}, opt=["charge"])
    schema_file("enemies", "Enemies, elites and bosses", Obj({"version": Int(),
        "conventions": infer(EN["conventions"]), "hallucinations": infer(EN["hallucinations"]),
        "unseen_rules": infer(EN["unseen_rules"]), "enemies": Arr(es, min_items=1)}))
    DOCS["enemies"] = ("Final monster stats = progression.monster_scaling[level] x progression.monster_rarities[rarity] x the archetype "
                       "life_mult/damage_mult/xp_mult here. Regular enemies roll rarity at spawn; elites/mini-boss/boss/named have fixed_rarity. "
                       "Attack damage_mult multiplies the monster's own hit. Tier 'unseen' spawns only at U points when Sanity <= unseen_min_threshold.")
    return out

CHEST_MAP = {"chest_common": "chest_footlocker", "chest_ornate": "chest_strongbox", "chest_secret": "chest_footlocker"}

def build_loot(uniq_map):
    DR = IT["drop_rules"]
    tables = []
    def base_row(tid, kind, src, **kw):
        o = OrderedDict(id=tid, kind=kind)
        o.update(kw)
        return o
    for r in MONSTER_RARITIES:
        x = DR["monster_rarity"][r]
        o = base_row("lt_monster_" + r, "monster", None, monster_rarity=r, item_pulls=x["item_pulls"], item_chance_pct=x["item_chance_pct"],
                     guaranteed=x.get("guaranteed", []), rarity_bonus_pct=x["rarity_bonus_pct"], quantity_bonus_pct=x["quantity_bonus_pct"],
                     gold_chance_pct=x["gold_chance_pct"], gold_mult=x["gold_mult"], reagent_chance_pct=x["reagent_chance_pct"],
                     reagent_pulls=x.get("reagent_pulls", 1), tonic_chance_pct=x["tonic_chance_pct"])
        tables.append(o)
    for cid, x in IT["chests"].items():
        o = base_row(cid, "chest", None, name=x["name"], item_pulls=x["item_pulls"], item_chance_pct=x["item_chance_pct"],
                     guaranteed=[{"min_rarity": g if isinstance(g, str) else g.get("min_rarity"), "count": 1} for g in x.get("guaranteed", [])] if x.get("guaranteed") and isinstance(x["guaranteed"][0], str) else x.get("guaranteed", []),
                     rarity_bonus_pct=x["rarity_bonus_pct"], quantity_bonus_pct=0, gold_chance_pct=x["gold_chance_pct"],
                     gold_mult=x["gold_mult"], reagent_chance_pct=x["reagent_chance_pct"], reagent_pulls=1,
                     reagent_guaranteed=x.get("reagent_guaranteed", 0), tonic_chance_pct=0)
        if "unique_weight_mult" in x:
            o["unique_weight_mult"] = x["unique_weight_mult"]
        if "hue_shard_chance_pct" in x:
            o["hue_shard_chance_pct"] = x["hue_shard_chance_pct"]
        if cid == "chest_hue_cache":
            o["visible_at_or_below"] = "fractured"
        tables.append(o)
    tables.append(base_row("chest_tutorial_footlocker", "chest", None, name="Luggage Rack Footlocker (scripted)", item_pulls=2,
                           item_chance_pct=50, guaranteed=[{"min_rarity": "magic", "count": 1, "category": "weapon", "class_appropriate": True}],
                           rarity_bonus_pct=25, quantity_bonus_pct=0, gold_chance_pct=60, gold_mult=2, reagent_chance_pct=15,
                           reagent_pulls=1, reagent_guaranteed=0, tonic_chance_pct=0))
    BP = IT["boss_pools"]
    def pool(key, first, chance, extra=()):
        p = BP[key]
        ents = [{"unique": uniq_map[e["unique"]], "weight": e["weight"]} for e in p["pool"]] + list(extra)
        return OrderedDict(first_kill_chance_pct=first, chance_pct=chance, entries=ents)
    u = DR["monster_rarity"]["unique"]; b = DR["monster_rarity"]["boss"]
    def enc(tid, enemy, rar, guaranteed, unique_pool, notes, **kw):
        x = DR["monster_rarity"][rar]
        o = base_row(tid, "encounter", None, source_enemy=enemy, monster_rarity=rar, item_pulls=x["item_pulls"],
                     item_chance_pct=x["item_chance_pct"], guaranteed=guaranteed, rarity_bonus_pct=x["rarity_bonus_pct"],
                     quantity_bonus_pct=0, gold_chance_pct=x["gold_chance_pct"], gold_mult=x["gold_mult"],
                     reagent_chance_pct=x["reagent_chance_pct"], reagent_pulls=x.get("reagent_pulls", 1),
                     tonic_chance_pct=x["tonic_chance_pct"])
        o.update(kw)
        if unique_pool:
            o["unique_pool"] = unique_pool
        o["notes"] = notes
        return o
    tables.append(enc("lt_enc_tide_bishop", "enemy_boss_tide_bishop", "boss", [{"min_rarity": "rare", "count": 3}],
                      pool("boss_tide_bishop", 100, BP["boss_tide_bishop"]["repeat_chance_pct"], [{"unique": "uniq_the_tide_bishops_thurible", "weight": 25}]),
                      "Guaranteed unique on first kill (+1 extra unique roll), 3 rares, 3 reagents.",
                      reagent_guaranteed=3, first_kill_extra_unique_rolls=1, guaranteed_glyphs=1))
    tables.append(enc("lt_enc_orchard_father", "enemy_mini_orchard_father", "unique", [{"min_rarity": "rare", "count": 2}],
                      pool("miniboss_z03", 0, BP["miniboss_z03"]["chance_pct"]), "Thessaly Shard quest item always; 1 random Glyph guaranteed (skills acquisition).",
                      guaranteed_glyphs=1, quest_items=["qitem_thessaly_shard"]))
    tables.append(enc("lt_enc_lantern_deacon", "enemy_elite_lantern_deacon", "unique", [{"min_rarity": "rare", "count": 2}],
                      pool("elite_z04", 100, BP["elite_z04"]["chance_pct"], [{"unique": "uniq_lantern_of_the_low_mass", "weight": 1}]),
                      "Guaranteed unique on first kill (quest_m04 reward), 40% after; 1 random Glyph guaranteed.", guaranteed_glyphs=1))
    tables.append(enc("lt_enc_wreck_captain", "enemy_elite_wreck_captain", "unique", [{"min_rarity": "rare", "count": 1}],
                      pool("z02b_lighthouse_keeper_event", 0, BP["z02b_lighthouse_keeper_event"]["chance_pct"]),
                      "Grey Rock Light encounter pool (Lantern of the Low Mass target farm)."))
    tables.append(enc("lt_enc_nell_greeley", "enemy_named_nell_greeley", "unique", [{"min_rarity": "rare", "count": 1}], None,
                      "Nell's ring quest item always (also granted if she is named and spared).", quest_items=["qitem_nells_ring"]))
    tables.append(enc("lt_enc_colour_that_walks", "enemy_unseen_colour_that_walks", "rare", [{"min_rarity": "rare", "count": 1}], None,
                      "Unseen: guaranteed rare + 1 reagent (Enemies' proposal, accepted).", reagent_guaranteed=1))
    note("items", "Placeholder encounter ids replaced: boss_tide_bishop -> lt_enc_tide_bishop (enemy_boss_tide_bishop), miniboss_z03 -> lt_enc_orchard_father, elite_z04 -> lt_enc_lantern_deacon, z02b_lighthouse_keeper_event -> lt_enc_wreck_captain (the Grey Rock elite).")
    note("items", "Lantern-Deacon unique: first kill guaranteed (ACT1_STORY m04 / ENEMIES say guaranteed; Items had 40%), 40% after; pool gains uniq_lantern_of_the_low_mass (story suggestion). Tide-Bishop pool gains uniq_the_tide_bishops_thurible (weight 25) per Lore's suggestion.")
    note("items", "Encounter guaranteed rares follow ENEMIES.md (boss 3, Orchard-Father 2, Lantern-Deacon 2, Wreck-Captain 1); Items' boss pool chances kept (mini-boss 40%, lighthouse 50%, boss repeat 35%).")
    note("levels", "Zone chest types mapped to Items' chest tables: chest_common -> chest_footlocker, chest_ornate -> chest_strongbox (z04 flooded crypt hall reliquary -> chest_reliquary), secrets' chest_secret -> chest_footlocker; z01_chest_01 (first carriage) -> chest_tutorial_footlocker (guaranteed magic class weapon). Crates and Hue-Lit Caches are not yet placed by Level Design.")
    rules = OrderedDict(
        item_level=DR["item_level"]["rule"], rarity_weights=DR["rarity_weights"], rarity_formula=DR["rarity_formula"],
        ilvl_curve={"base": 0.4, "per_ilvl": 0.06, "max": 1.0}, quantity_formula=DR["quantity_formula"],
        category_weights=DR["category_weights"], smart_loot=DR["smart_loot"],
        unseen_bonus={k: v for k, v in DR["unseen_bonus"].items() if k != "source"},
        sanity_state_rarity_bonus_pct=[{"sanity_state": k, "pct": v} for k, v in DR["sanity_state_rarity_bonus_pct_proposal"].items()],
        gold=DR["gold"], gold_autopickup_radius_m=DR["pickup"]["gold_autopickup_radius_m"], label_show_rule=DR["pickup"]["label_show_rule"],
        world_unique_rule="Every unique with world_drop true and drop_level <= ilvl, weighted by uniques[].weight.",
        presentation=IT["presentation"])
    FILES["loot_tables.json"] = OrderedDict(version=1, rules=rules, tables=tables)
    gr = Obj({"min_rarity": Str(enum=ITEM_RARITIES), "count": Int(mn=1), "category": Str(enum=["weapon", "off_hand", "armour", "accessory"]),
              "class_appropriate": Bool()}, opt=["category", "class_appropriate"])
    tschema = Obj({
        "id": Id("loot_table"), "kind": Str(enum=["monster", "chest", "encounter"]), "name": Str(),
        "source_enemy": Ref("enemy"), "monster_rarity": Str(enum=MONSTER_RARITIES),
        "item_pulls": Int(mn=0), "item_chance_pct": Num(mn=0, mx=100), "guaranteed": Arr(gr),
        "rarity_bonus_pct": Num(mn=0), "quantity_bonus_pct": Num(mn=0), "gold_chance_pct": Num(mn=0, mx=100), "gold_mult": Num(mn=0),
        "reagent_chance_pct": Num(mn=0, mx=100), "reagent_pulls": Int(mn=0), "reagent_guaranteed": Int(mn=0),
        "tonic_chance_pct": Num(mn=0, mx=100), "unique_weight_mult": Num(xmin=0), "hue_shard_chance_pct": Num(mn=0, mx=100),
        "visible_at_or_below": Str(enum=SANITY_STATES), "first_kill_extra_unique_rolls": Int(mn=0), "guaranteed_glyphs": Int(mn=0),
        "quest_items": Arr(Ref("quest_item")),
        "unique_pool": Obj({"first_kill_chance_pct": Num(mn=0, mx=100), "chance_pct": Num(mn=0, mx=100),
                            "entries": Arr(Obj({"unique": Ref("unique"), "weight": Num(xmin=0)}), min_items=1)}),
        "notes": Str()}, req=["id", "kind", "item_pulls", "item_chance_pct", "guaranteed", "rarity_bonus_pct", "quantity_bonus_pct",
                              "gold_chance_pct", "gold_mult", "reagent_chance_pct", "reagent_pulls", "tonic_chance_pct"])
    rs = infer(rules)
    rs["properties"]["sanity_state_rarity_bonus_pct"] = Arr(Obj({"sanity_state": Str(enum=SANITY_STATES), "pct": Num(mn=0)}))
    rs["properties"]["rarity_weights"] = Obj({r: Num(mn=0) for r in ITEM_RARITIES})
    schema_file("loot_tables", "Loot tables and drop rules", Obj({"version": Int(), "rules": rs, "tables": Arr(tschema, min_items=1)}))
    DOCS["loot_tables"] = ("Regular monsters use lt_monster_<rarity>. Elites/bosses/named use enemies[].loot_table (kind encounter), which replaces the rarity table. "
                           "Zone chests reference chest tables. D29: sanity_state_rarity_bonus_pct is accepted (Unsettled +5, Fractured +15, Mad +30).")

    V = IT["vendor"]
    FILES["vendors.json"] = OrderedDict(version=1, vendors=[OrderedDict(
        id="vendor_pell", npc="npc_ozias_pell", zone="z00_marrow_harbor", item_value_formula=V["item_value_formula"],
        rarity_mult=V["rarity_mult"], sell_to_vendor=V["sell_to_vendor"], buy_from_vendor=V["buy_from_vendor"],
        buyback=V["buyback"], stock_grid=V["stock"]["grid"], stock_items=V["stock"]["items"], stock_ilvl=V["stock"]["ilvl"],
        smart_loot=V["stock"]["smart_loot"], tonic_stock=V["stock"]["tonic_stock"], stock_reagents=V["stock"]["reagents"],
        sells_all_class_rites=True, random_glyphs_in_stock=2, refresh=V["refresh"], identify=V["identify"],
        contraband_flag="flag_lamp_clean")])
    vs = infer(FILES["vendors.json"])
    vv = vs["properties"]["vendors"]["items"]["properties"]
    vv["id"] = Id("vendor"); vv["npc"] = Ref("npc"); vv["zone"] = Ref("zone"); vv["stock_reagents"] = Arr(Ref("reagent"))
    vv["contraband_flag"] = Ref("flag"); vv["rarity_mult"] = Obj({r: Num(xmin=0) for r in ITEM_RARITIES})
    vv["stock_items"] = Arr(Obj({"rarity": Str(enum=ITEM_RARITIES), "count": Int(mn=0)}))
    schema_file("vendors", "Vendors", vs)
    DOCS["vendors"] = "D42: the hub vendor sells every Rite the player's level allows. Reagent buy/sell prices live in reagents.json."
