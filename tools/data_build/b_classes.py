"""classes.json and constellation.json"""
from common import *

def build_classes(rites_by_class):
    out = []
    for c in CLS["classes"]:
        b = c["base_stats"]
        sig_src = c["signature"]
        sig = OrderedDict(id=sig_src["id"], name=sig_src["name"], keybind_action="class_action")
        sid = sig_src["id"]
        if sid == "marginalia":
            sig["gain_per_spell_cast"] = sig_src["gain_per_spell_cast"]
            sig["max_stacks_by_state"] = [{"sanity_state": k, "max_stacks": v} for k, v in sig_src["max_stacks_by_threshold"].items()]
            sig["per_stack"] = dict_to_mods(sig_src["per_stack"], "classes.marginalia")
            sig["decay_interval_s"] = sig_src["decay_interval_s"]
            sig["decay_amount"] = sig_src["decay_amount"]
            sig["annotate"] = sig_src["annotate"]
        elif sid == "chambers":
            sig["reload_move_speed_pct"] = sig_src["reload_move_speed_pct"]
            sig["auto_reload_when_empty"] = sig_src["auto_reload_when_empty"]
            dr = dict(sig_src["dodge_reload_rounds"]); dr.setdefault("rifle", 1)
            sig["dodge_reload_rounds"] = [{"item_class": k, "rounds": v} for k, v in dr.items()]
            sig["inscribed_rounds_base"] = sig_src["inscribed_rounds_base"]
            sig["inscribed_bonus"] = {"more_damage_pct": sig_src["inscribed_bonus"]["damage_pct"],
                                      "conversion_pct": sig_src["inscribed_bonus"]["conversion_pct"]}
            ins = []
            for i in sig_src["inscriptions"]:
                eff = dict(i["effect"])
                sc = eff.pop("sanity_cost_per_shot", 0)
                ins.append(OrderedDict(id=i["id"], name=i["name"], element=i["element"], unlock_level=i["unlock_level"],
                                       mods=dict_to_mods(eff, "classes.inscriptions"), sanity_cost_per_shot=sc))
            sig["inscriptions"] = ins
        elif sid == "fervour":
            for k in ("max", "gain", "decay", "sanity_shield", "testify"):
                sig[k] = sig_src[k]
            sig["per_10_fervour"] = dict_to_mods(sig_src["per_10_fervour"], "classes.fervour")
        sig["modifier_stats"] = [use_stat(s, "classes.modifier_stats") for s in sig_src["modifier_stats"]]
        gear = [{"slot": k, "base": v} for k, v in c["starting_gear"].items()]
        tonics = [{"tonic": t["base"], "count": t["count"]} for t in c["starting_tonics"]]
        rites = sorted(rites_by_class[c["id"]], key=lambda r: (r["unlock_level"], r["id"]))
        out.append(OrderedDict(
            id=c["id"], name=c["name"], long_name=c.get("ui_long_name", c["name"]),
            primary_attribute=c["primary_attribute"], start_node=c["start_node"],
            starting_attributes=c["starting_attributes"], attributes_per_level=c["attributes_per_level"],
            base_life=b["max_life"], life_per_level=b["life_per_level"], base_will=b["max_will"],
            will_per_level=b["will_per_level"], base_sanity=b["max_sanity"], move_speed_mps=b["move_speed"],
            base_mods=[m for k in ("sanity_resistance_pct", "armour", "evasion") if b[k] for m in mod(k, b[k], "flat", "classes.base")],
            native_weapons={k: v for k, v in c["native_weapons"].items()},
            starting_gear=gear, starting_tonics=tonics,
            starting_rite=rites[0]["id"],
            rite_pool=[r["id"] for r in rites],
            signature=sig))
    # native weapon aliases -> item classes (Items' class_aliases_from_classes_json)
    alias = {"grimoire": "tome", "sledgehammer": "maul", "cargo_hook": "cudgel", "trench_knife": "ritual_dagger"}
    for c in out:
        nw = c["native_weapons"]
        for k in nw:
            nw[k] = sorted(set(alias.get(x, x) for x in nw[k]))
        # D53: canes are one-handed only
        nw["two_hand"] = [x for x in nw["two_hand"] if x != "walking_cane"]
    note("classes", "Class action key is T (D10), not F as in classes.json drafts; stored as keybind_action 'class_action'.")
    note("classes", "Gunfighter chamber/reload tables removed from the class; item bases' base_stats.chambers / reload_time_s are authoritative (D60: they apply to every class). dodge_reload_rounds gains rifle = 1.")
    note("classes", "native_weapons now use item_class ids (grimoire->tome, sledgehammer->maul, cargo_hook->cudgel, trench_knife->ritual_dagger); Scholar's two-handed cane dropped (D53).")
    note("classes", "recommended_rites (role text) replaced by rite_pool: the 9 class Rites from skills.json sorted by unlock_level; starting_rite = the level-1 Rite.")
    FILES["classes.json"] = OrderedDict(version=1, equip_rule=CLS["equip_rule"], classes=out)
    sigs = [c["signature"] for c in out]
    sig_schema = patch(infer_many(sigs), {"modifier_stats": Arr(Ref("stat"))})
    sig_schema["properties"]["id"] = Str("Signature discriminator.", enum=["marginalia", "chambers", "fervour"])
    sig_schema["properties"]["keybind_action"] = Ref("action")
    ins = sig_schema["properties"]["inscriptions"]["items"]["properties"]
    ins["id"] = Id("inscription", prefix="inscription_"); ins["element"] = Str(enum=DAMAGE_TYPES)
    sig_schema["properties"]["max_stacks_by_state"]["items"]["properties"]["sanity_state"] = Str(enum=SANITY_STATES)
    sig_schema["properties"]["dodge_reload_rounds"]["items"]["properties"]["item_class"] = Ref("item_class")
    nw = Obj({k: Arr(Ref("item_class")) for k in ("main_hand", "off_hand", "two_hand")})
    schema_file("classes", "Player classes", Obj({
        "version": Int(), "equip_rule": Str(),
        "classes": Arr(Obj({
            "id": Id("class"), "name": Str(min_len=1), "long_name": Str(),
            "primary_attribute": Str(enum=ATTRS), "start_node": Ref("node", "Class start node in constellation.json."),
            "starting_attributes": C("attributes"), "attributes_per_level": C("attributes"),
            "base_life": Num("Life before attributes at level 1.", xmin=0), "life_per_level": Num(mn=0),
            "base_will": Num(mn=0), "will_per_level": Num(mn=0), "base_sanity": Num(mn=1, mx=100),
            "move_speed_mps": Num("Base run speed in m/s.", xmin=0),
            "base_mods": Arr(C("mod"), "Class base modifiers (sanity resistance, armour, evasion)."),
            "native_weapons": nw,
            "starting_gear": Arr(Obj({"slot": Str(enum=SLOTS), "base": Ref("base", "item_bases.json id.")})),
            "starting_tonics": Arr(Obj({"tonic": Ref("tonic", "tonics.json base id."), "count": Int(mn=1)})),
            "starting_rite": Ref("rite"), "rite_pool": Arr(Ref("rite"), min_items=1),
            "signature": sig_schema}), min_items=1)}))

def build_constellation():
    nodes = []
    for n in CON["nodes"]:
        mods = []
        for s in n["stats"]:
            mods += mod(s["stat"], s["value"], s.get("kind", "flat"), "constellation")
        nodes.append(OrderedDict(id=n["id"], name=n["name"], type=n["type"], x=n["x"], y=n["y"],
                                 cluster=n["cluster"], class_start=n["class_start"], mods=mods,
                                 description=n["description"]))
    edges = [{"from": a, "to": b} for a, b in CON["edges"]]
    FILES["constellation.json"] = OrderedDict(version=1, coordinate_system=CON["coordinate_system"],
        points_available_in_slice=CON["points_available_in_slice"], root_node="node_pole", nodes=nodes, edges=edges)
    schema_file("constellation", "The Constellation (passive tree)", Obj({
        "version": Int(), "coordinate_system": Str(), "points_available_in_slice": Int(mn=0),
        "root_node": Ref("node", "Centre node (The Pole That Moved)."),
        "nodes": Arr(Obj({"id": Id("node", prefix="node_"), "name": Str(min_len=1),
                          "type": Str(enum=["minor", "notable", "keystone", "start"]),
                          "x": Num("Tree units, x right."), "y": Num("Tree units, y up (flip for screen)."),
                          "cluster": Str(), "class_start": Ref("class", "Set on the 3 start nodes.", nullable=True),
                          "mods": Arr(C("mod")), "description": Str()}), min_items=1),
        "edges": Arr(Obj({"from": Ref("node"), "to": Ref("node")}), "Undirected edges.", min_items=1)}))
    DOCS["constellation"] = ("Edges are undirected. Allocation: a node is allocatable if adjacent to an allocated node; each class starts with "
                             "its start node allocated. Other classes' start nodes cannot be taken or passed through (D62). Keystone rule flags "
                             "are stats `keystone_*` with value 1. The validator checks the graph is connected and every class start can reach the root.")
