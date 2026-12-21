"""item_bases.json, affixes.json, uniques.json, reagents.json, tonics.json, name_lists.json"""
from common import *

# Items stat block -> Lore name/flavor (best thematic fit). Lore id becomes the final id.
UNIQUE_MAP = OrderedDict([
    ("uniq_last_six", "uniq_the_montfaucon_witness"),
    ("uniq_bootleggers_requiem", "uniq_night_tide_chopper"),
    ("uniq_gravediggers_coach_gun", "uniq_bitter_harvest"),
    ("uniq_marginalia", "uniq_codex_of_the_ninth_fathom"),
    ("uniq_keepers_lamp", "uniq_lantern_of_the_low_mass"),
    ("uniq_witch_house_athame", "uniq_whitcombes_last_lancet"),
    ("uniq_bare_knuckle_saint", "uniq_last_spike_of_gallows_cut"),
    ("uniq_harbourmasters_hook", "uniq_the_tide_bishops_thurible"),
    ("uniq_drowned_mans_slicker", "uniq_the_undertakers_frock"),
    ("uniq_crown_of_wrong_stars", "uniq_the_brass_saint"),
    ("uniq_drowned_brides_band", "uniq_the_ring_that_came_back"),
    ("uniq_ferrymans_dollar", "uniq_keepers_prism"),
])
UNUSED_LORE_UNIQUES = ["uniq_st_brendans_drowned_medal", "uniq_tidewalkers"]

def parse_flavor_uniques():
    txt = open(REPO + "/design/lore/FLAVOR.md", encoding="utf-8").read()
    sec = txt.split("## 3. Eldritch Unique items")[1].split("## 4.")[0]
    out = {}
    for m in re.finditer(r"### `(uniq_[a-z_]+)` — (.+?)\n\*(.+?)\*\n\*Hint:\* (.+?)\n", sec):
        out[m.group(1)] = {"name": m.group(2).strip(), "flavor": m.group(3).strip(), "hint": m.group(4).strip()}
    assert len(out) == 14, len(out)
    return out

EFFECT_DESC = {
    "nth_shot_hue_round": "Every Nth shot of this weapon is a Hue Round (convert, crit, pierce, sanity cost).",
    "hit_momentum_stacks": "Each hit grants stacking attack and movement speed; effect at max stacks; lost on dodge.",
    "corpse_burst_on_kill": "Enemies killed by this weapon burst for a % of their max Life as damage.",
    "more_spell_damage_per_missing_sanity": "More spell damage per missing Sanity.",
    "no_tonic_sanity": "Tonics cannot restore Sanity.",
    "light_radius_damage_taken": "Damage taken scales with light radius.",
    "sanity_floor": "Sanity cannot fall below a floor.",
    "no_unseen": "Unseen enemies never appear for the wearer.",
    "dread_deals_dot": "Dread inflicted by the wearer deals eldritch damage over time.",
    "dreaded_kill_restore": "Killing a Dreaded enemy restores Sanity.",
    "armour_to_added_phys": "Gain added physical damage per point of armour.",
    "melee_pull": "Melee hits pull enemies toward the wearer.",
    "more_damage_vs_staggered": "More damage against staggered enemies.",
    "in_water_regen": "Regenerate while standing in water.",
    "in_water_lightning_vuln": "Take increased lightning damage while in water.",
    "unseen_threshold_shift": "Unseen enemies appear one Sanity state earlier.",
    "unseen_kill_rarity": "Killing Unseen grants increased item rarity for a time.",
    "sanity_loss_increase": "Increased Sanity loss.",
    "eldritch_sanity_to_will": "Part of eldritch Sanity loss is taken from Will instead.",
    "breakdown_cheat": "Once per cooldown, avoid Breakdown.",
}

def build_items():
    bases = []
    classes = OrderedDict()
    for b in IT["bases"]:
        o = OrderedDict(id=b["id"], name=b["name"], item_class=b["item_class"], category=b["category"],
                        equip_slots=b["equip_slots"], hands=b.get("hands", 1), tags=b["tags"], grid=b["grid"],
                        drop_level=b["drop_level"], level_req=b["level_req"], attr_req=b["attr_req"],
                        base_stats=b["base_stats"],
                        implicits=[rmod(i["stat"], i["min"], i["max"], "flat", "item_bases", i["text"]) for i in b["implicits"]],
                        drop_weight=b["drop_weight"], vendor_base_value=b["vendor_base_value"])
        if "notes" in b:
            o["notes"] = b["notes"]
        bases.append(o)
        classes.setdefault(b["item_class"], b["category"])
    groups = {"revolver": "firearm", "shotgun": "firearm", "tommy_gun": "firearm", "rifle": "firearm", "tome": "tome",
              "ritual_dagger": "weapon", "walking_cane": "weapon", "sceptre": "weapon", "brass_knuckles": "weapon",
              "cudgel": "weapon", "maul": "weapon", "lantern": "off_hand", "hatch_shield": "off_hand",
              "reliquary": "off_hand", "bandolier": "off_hand", "belt": "armour", "amulet": "jewellery",
              "ring": "jewellery", "charm": "charm"}
    item_classes = [OrderedDict(id=k, category=v, name_group=groups.get(k, "armour")) for k, v in classes.items()]
    FILES["item_bases.json"] = OrderedDict(version=1, item_classes=item_classes, bases=bases)
    base_stat_keys = sorted({k for b in bases for k in b["base_stats"]})
    bs = Obj({k: (Bool() if k == "spell_weapon" else Num(mn=0)) for k in base_stat_keys}, req=[],
             desc="Base properties; weapons: physical_min/max, attacks_per_second, crit_chance_pct, range_m; firearms add chambers and reload_time_s; armour: armour/evasion/ward.")
    schema_file("item_bases", "Item base types", Obj({"version": Int(),
        "item_classes": Arr(Obj({"id": Id("item_class"), "category": Str(enum=["weapon", "off_hand", "armour", "accessory"]),
                                 "name_group": Str("Rare-name second-word list (name_lists.json).", enum=["weapon", "firearm", "tome", "armour", "off_hand", "jewellery", "charm"])})),
        "bases": Arr(Obj({
            "id": Id("base", prefix="base_"), "name": Str(min_len=1), "item_class": Ref("item_class"),
            "category": Str(enum=["weapon", "off_hand", "armour", "accessory"]),
            "equip_slots": Arr(Str(enum=SLOTS), min_items=1, unique=True), "hands": Int(mn=1, mx=2),
            "tags": Arr(Str(pattern="^[a-z0-9_]+$"), min_items=1, unique=True), "grid": C("grid"),
            "drop_level": Int(mn=1, mx=100), "level_req": Int(mn=1, mx=100),
            "attr_req": Obj({a: Int(mn=0) for a in ATTRS}, req=[]), "base_stats": bs,
            "implicits": Arr(C("rolled_mod")), "drop_weight": Num(xmin=0), "vendor_base_value": Num(mn=0),
            "notes": Str()}, opt=["notes"]), min_items=1)}))
    DOCS["item_bases"] = "Item tags (bases[].tags) are the vocabulary for affix allowed_tags. Gun chambers/reload live in base_stats and apply to every class (D60). Canes are one-handed (D53). One ground mesh per item_class (D50)."

    # ---------------- affixes
    affixes = []
    for a in IT["affixes"]:
        o = OrderedDict(id=a["id"], name=a["name"], type=a["type"], group=a["group"], text=a["text"],
                        allowed_tags=a["allowed_tags"], weight=a["weight"], local=a.get("local", False),
                        eldritch=a.get("eldritch", False), sanity=a.get("sanity", False))
        if "two_hand_multiplier" in a:
            o["two_hand_multiplier"] = a["two_hand_multiplier"]
        if "slot_multiplier" in a:
            o["tag_multipliers"] = [{"tag": k, "mult": v} for k, v in a["slot_multiplier"].items()]
        if "class_multiplier" in a:
            o["item_class_multipliers"] = [{"item_class": k, "mult": v} for k, v in a["class_multiplier"].items()]
        if a.get("same_roll"):
            o["same_roll"] = True
        o["tiers"] = [OrderedDict(tier=t["tier"], ilvl=t["ilvl"],
                                  stats=[rmod(s["stat"], s["min"], s["max"], "flat", "affixes") for s in t["stats"]])
                      for t in sorted(a["tiers"], key=lambda t: t["tier"])]
        affixes.append(o)
    FILES["affixes.json"] = OrderedDict(version=1, rules=OrderedDict(
        affix_count={"common": [0, 0], "magic": [1, 2], "rare": [3, 6]},
        affix_limits=IT["drop_rules"]["affix_limits"],
        magic_affix_count_weights=[{"count": int(k), "weight": v} for k, v in IT["drop_rules"]["magic_affix_count_weights"].items()],
        rare_affix_count_weights=[{"count": int(k), "weight": v} for k, v in IT["drop_rules"]["rare_affix_count_weights"].items()],
        tier_weights=[{"tier": int(k), "weight": v} for k, v in IT["drop_rules"]["tier_weights"].items()],
        magic_name_rule=IT["magic_name_rule"]), affixes=affixes)
    rolled_nt = Obj({"stat": Ref("stat"), "kind": Str(enum=MOD_KINDS), "min": Num(), "max": Num()})
    cw = Arr(Obj({"count": Int(mn=0), "weight": Num(xmin=0)}))
    lim = Obj({"prefix": Int(mn=0), "suffix": Int(mn=0)})
    schema_file("affixes", "Item affixes", Obj({"version": Int(),
        "rules": Obj({"affix_count": Obj({r: C("range2") for r in ("common", "magic", "rare")}),
                      "affix_limits": Obj({"magic": lim, "rare": lim}),
                      "magic_affix_count_weights": cw, "rare_affix_count_weights": cw,
                      "tier_weights": Arr(Obj({"tier": Int(mn=1), "weight": Num(xmin=0)})), "magic_name_rule": Str()}),
        "affixes": Arr(Obj({
            "id": Id("affix", prefix="affix_"), "name": Str("Name part used in magic item names.", min_len=1),
            "type": Str(enum=["prefix", "suffix"]), "group": Str("Only one affix per group per item."),
            "text": Str("Tooltip template; {0}/{1} = rolled values in stats order."),
            "allowed_tags": Arr(Ref("item_tag"), min_items=1), "weight": Num(xmin=0), "local": Bool("Applies to the item itself (local_* stats)."),
            "eldritch": Bool("Eldritch-tagged (Shard of the Hue reforge guarantees one)."), "sanity": Bool("Sanity-themed affix."),
            "two_hand_multiplier": Num(xmin=0), "tag_multipliers": Arr(Obj({"tag": Ref("item_tag"), "mult": Num(xmin=0)})),
            "item_class_multipliers": Arr(Obj({"item_class": Ref("item_class"), "mult": Num(xmin=0)})),
            "same_roll": Bool("All stats share one roll."),
            "tiers": Arr(Obj({"tier": Int("1 = best.", mn=1), "ilvl": Int("Minimum item level.", mn=1, mx=100),
                              "stats": Arr(rolled_nt, min_items=1)}), min_items=1)},
            opt=["two_hand_multiplier", "tag_multipliers", "item_class_multipliers", "same_roll"]), min_items=1)}))
    DOCS["affixes"] = "Tiers are listed best-first (tier 1 = highest ilvl and values). The validator checks that a higher tier number never needs a higher ilvl or rolls higher values."

    # ---------------- uniques
    flav = parse_flavor_uniques()
    boss_pool_by_draft = {}
    uniques = []
    for u in IT["uniques"]:
        nid = UNIQUE_MAP[u["id"]]
        f = flav[nid]
        mods = []
        for m in u["mods"]:
            mods.append(rmod(m["stat"], m["min"], m["max"], "flat", "uniques", m["text"]))
        flavor = f["flavor"]
        if nid == "uniq_bitter_harvest":
            flavor = "Jonas's coach gun, sap-stiff, still warm from the orchard. It remembers the work."
        uniques.append(OrderedDict(id=nid, name=f["name"], base=u["base"], drop_level=u["drop_level"], weight=u["weight"],
                                   world_drop=u["world_drop"], flavor=flavor, mods=mods,
                                   effects=[OrderedDict(effect_id=e["effect_id"], params=e["params"], text=e["text"]) for e in u["effects"]],
                                   build_intent=u["build_intent"], draft_id=u["id"], lore_hint=f["hint"]))
    effects = [OrderedDict(id=k, description=EFFECT_DESC[k]) for k in EFFECT_DESC]
    FILES["uniques.json"] = OrderedDict(version=1, effects=effects, unused_lore_names=[
        OrderedDict(id=k, name=flav[k]["name"], flavor=flav[k]["flavor"], hint=flav[k]["hint"]) for k in UNUSED_LORE_UNIQUES],
        uniques=uniques)
    pairs = ", ".join("%s -> %s" % (k, v) for k, v in UNIQUE_MAP.items())
    note("items", "Unique stat blocks renamed to Lore ids/names (D54): " + pairs + ". Lore names left unused: " + ", ".join(UNUSED_LORE_UNIQUES) + " (kept in uniques.json unused_lore_names for Act II).")
    note("items", "uniq_bitter_harvest sits on the coach-gun block (Orchard-Father pool, Thessaly theme); its flavor line was adapted from 'Jonas's gloves' to 'Jonas's coach gun' - Lore to confirm wording.")
    note("items", "uniq_keepers_prism is the charm block (ex Ferryman's Dollar, breakdown cheat) so Abijah's quest gift (quest_s01) is a charm as ACT1_STORY says; uniq_the_ring_that_came_back is the ring block (Tom's quest_s02 'keep the ring' outcome).")
    schema_file("uniques", "Eldritch Unique items", Obj({"version": Int(),
        "effects": Arr(Obj({"id": Id("effect"), "description": Str()}), "Registry of unique effect handlers."),
        "unused_lore_names": Arr(Obj({"id": Str(pattern="^uniq_"), "name": Str(), "flavor": Str(), "hint": Str()})),
        "uniques": Arr(Obj({
            "id": Id("unique", prefix="uniq_"), "name": Str(min_len=1), "base": Ref("base"),
            "drop_level": Int(mn=1, mx=100), "weight": Num("World-drop weight; 0 allowed only when world_drop is false.", mn=0), "world_drop": Bool("False = encounter/quest only."),
            "flavor": Str(min_len=1), "mods": Arr(C("rolled_mod")), "effects": Arr(C("effect")),
            "build_intent": Str(), "draft_id": Str("Id used in design/data_drafts/items.json."), "lore_hint": Str()}), min_items=1)}))

    # ---------------- reagents
    reag = []
    flv = {"reag_salt_of_unmaking": "Clear as glass. It forgets what it touches.",
           "reag_witch_glass": "Look through it once. Don't look through it twice.",
           "reag_star_metal_filings": "Warm, and faintly singing, like a kettle three rooms away."}
    for r in IT["reagents"]:
        o = OrderedDict(id=r["id"], name=r["name"], stack=r["stack"], drop_weight=r["drop_weight"], min_ilvl=r["min_ilvl"],
                        vendor_buy=r["vendor_buy"], vendor_sell=r["vendor_sell"], vendor_stocks=r["vendor_stocks"],
                        rule=r["rule"], targets=r["targets"], text=r["text"], flavor=flv.get(r["id"], ""))
        for k in ("sanity_cost", "unseen_weight_mult", "always"):
            if k in r:
                o[k] = r[k]
        if "outcomes" in r:
            o["outcomes"] = r["outcomes"]
        if "hue_implicits" in r:
            o["hue_implicits"] = [rmod(i["stat"], i["min"], i["max"], "flat", "reagents", i["text"]) for i in r["hue_implicits"]]
        reag.append(o)
    FILES["reagents.json"] = OrderedDict(version=1, reagents=reag)
    schema_file("reagents", "Reagents (crafting currency)", Obj({"version": Int(), "reagents": Arr(Obj({
        "id": Id("reagent", prefix="reag_"), "name": Str(min_len=1), "stack": Int(mn=1), "drop_weight": Num(xmin=0),
        "min_ilvl": Int(mn=1), "vendor_buy": Num("Price when bought from Pell; null = not sold.", mn=0, nullable=True),
        "vendor_sell": Num(mn=0), "vendor_stocks": Bool(),
        "rule": Str("Crafting handler.", enum=sorted({r["rule"] for r in reag})),
        "targets": Arr(Str(enum=ITEM_RARITIES + ["unidentified"]), min_items=1), "text": Str(), "flavor": Str(),
        "sanity_cost": Num(mn=0), "unseen_weight_mult": Num(xmin=0), "always": Str(),
        "outcomes": Arr(Obj({"id": Str(), "weight": Num(xmin=0), "text": Str()})),
        "hue_implicits": Arr(C("rolled_mod"))},
        opt=["sanity_cost", "unseen_weight_mult", "always", "outcomes", "hue_implicits"]), min_items=1)}))

    # ---------------- tonics
    T = IT["tonics"]
    tb = []
    for b in T["bases"]:
        o = OrderedDict(id=b["id"], name=b["name"], kind=b["kind"], drop_level=b["drop_level"], recover=b["recover"],
                        duration_s=b["duration_s"], max_charges=b["max_charges"], charges_per_use=b["charges_per_use"],
                        vendor_base_value=b["vendor_base_value"])
        if "side_effect" in b:
            se = b["side_effect"]
            o["side_effect"] = OrderedDict(mods=mod("attack_cast_speed_pct", se["attack_cast_speed_pct"], "flat", "tonics"),
                                           duration_s=se["duration_s"], text=se["text"])
        tb.append(o)
    ta = [OrderedDict(id=a["id"], name=a["name"], type=a["type"], text=a["text"], ilvl=a["ilvl"], weight=a["weight"],
                      mod=rmod(a["stat"], a["min"], a["max"], "flat", "tonic_affixes")) for a in T["affixes"]]
    rules = OrderedDict((k, v) for k, v in T["rules"].items() if k not in ("hotkeys", "source", "charges_per_kill", "refill_full_at", "stacking"))
    rules["keybind_actions"] = ["tonic_1", "tonic_2"]
    rules["charges_source"] = "constants.json tonics (charges_on_kill, unseen_kill_charges, boss_phase_change_charges)"
    rules["refill_full_at"] = T["rules"]["refill_full_at"]
    FILES["tonics.json"] = OrderedDict(version=1, rules=rules, bases=tb, affixes=ta)
    note("items", "Life tonic default recovery: Mechanics' 35% vs Items' small vial 30% - tonics.json bases (Items) are authoritative; constants.json no longer carries tonic defaults.")
    rec = Obj({"life_pct_of_max": Num(mn=0, mx=100), "will_pct_of_max": Num(mn=0, mx=100), "sanity": Num(mn=0, mx=100),
               "sanity_instant": Num(mn=0, mx=100)}, req=[])
    rs = infer(rules); rs["properties"]["keybind_actions"] = Arr(Ref("action"))
    schema_file("tonics", "Tonics (healing flasks)", Obj({"version": Int(), "rules": rs,
        "bases": Arr(Obj({"id": Id("tonic", prefix="base_tonic_"), "name": Str(min_len=1),
                          "kind": Str(enum=["life", "will", "sanity", "hybrid"]), "drop_level": Int(mn=1),
                          "recover": rec, "duration_s": Num(mn=0), "max_charges": Int(mn=1), "charges_per_use": Int(mn=1),
                          "vendor_base_value": Num(mn=0),
                          "side_effect": Obj({"mods": Arr(C("mod")), "duration_s": Num(mn=0), "text": Str()})}, opt=["side_effect"]), min_items=1),
        "affixes": Arr(Obj({"id": Id("tonic_affix", prefix="affix_tonic_"), "name": Str(), "type": Str(enum=["prefix", "suffix"]),
                            "text": Str(), "ilvl": Int(mn=1), "weight": Num(xmin=0), "mod": rolled_nt}))}))
    DOCS["tonics"] = "D25: the sanity tonic is Laudanum (base_tonic_laudanum). Two tonic slots bound to tonic_1 / tonic_2."

    # ---------------- name lists
    rn = IT["rare_names"]
    FILES["name_lists.json"] = OrderedDict(version=1,
        rare_item_rule=rn["rule"], rare_item_first=rn["first"],
        rare_item_second=[{"group": k, "words": v} for k, v in rn["second"].items()],
        magic_item_rule=IT["magic_name_rule"],
        rare_monster_rule="'<prefix> <suffix>' from the lists below (EN rarity.rare_name_parts).",
        rare_monster_prefix=EN["rarity"]["rare_name_parts"]["prefix"],
        rare_monster_suffix=EN["rarity"]["rare_name_parts"]["suffix"])
    FILES["progression.json"].pop("rare_monster_name_parts", None)
    SCHEMAS["progression"]["properties"].pop("rare_monster_name_parts", None)
    SCHEMAS["progression"]["required"].remove("rare_monster_name_parts")
    words = Arr(Str(min_len=1), min_items=1, unique=True)
    schema_file("name_lists", "Random name generators", Obj({"version": Int(), "rare_item_rule": Str(), "rare_item_first": words,
        "rare_item_second": Arr(Obj({"group": Str(enum=["weapon", "firearm", "tome", "armour", "off_hand", "jewellery", "charm"]), "words": words})),
        "magic_item_rule": Str(), "rare_monster_rule": Str(), "rare_monster_prefix": words, "rare_monster_suffix": words}))

    # vendor & drop rules are emitted with loot tables (b_world)
    return uniques
