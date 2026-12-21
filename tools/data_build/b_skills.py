"""rites.json and glyphs.json"""
from common import *
from b_stats import SKILL_LOCAL_DESC

KEY_TO_SLOT = {"LMB": 1, "RMB": 2, "Q": 3, "E": 4, "R": 5, "F": 6}
INSIGHT_OPS = {}
INSIGHT_USE = {}
INSIGHT_TEXT = {}

def conv_insight_mod(k, v, src):
    if k in ("status_add", "self_buff"):
        mods, params = [], {}
        for kk, vv in v.items():
            if kk == "duration_s" or isinstance(vv, str):
                params[kk] = vv
            else:
                mods += mod(kk, vv, "flat", src)
        o = OrderedDict(op=k, mods=mods)
        if params:
            o["params"] = params
        INSIGHT_OPS.setdefault(k, "Adds modifiers to the Rite's status (status_add) or to the caster for params.duration_s (self_buff).")
        return o
    if k not in SKILL_LOCAL_DESC:
        INSIGHT_OPS.setdefault(k, None)
        INSIGHT_USE.setdefault(k, src.split(".")[-1])
    if isinstance(v, bool):
        return OrderedDict(op=k, value=1 if v else 0)
    if isinstance(v, (int, float)):
        return OrderedDict(op=k, value=v)
    if isinstance(v, str):
        return OrderedDict(op=k, ref=v)
    if isinstance(v, dict):
        return OrderedDict(op=k, params=v)
    raise TypeError((k, v))

def conv_payload(pid, p, src):
    o = OrderedDict(id=pid)
    for k, v in p.items():
        if k == "ailments":
            o["ailments"] = [{"ailment": a["id"], "chance_pct": a["chance_pct"]} for a in v]
        elif k == "status_stats":
            v = dict(v)
            per_level = v.pop("damage_taken_pct_per_level", None)
            if "recoup_duration_s" in v:
                o["recoup_duration_s"] = v.pop("recoup_duration_s")
            if "taunt_affects" in v:
                o["affects"] = v.pop("taunt_affects")
            mods = []
            for kk, vv in v.items():
                mods += mod(kk, vv, "flat", src, per_level=per_level if kk == "damage_taken_pct" else None)
            o["status_mods"] = mods
        elif k == "status":
            st = OrderedDict(status=v["id"], duration_s=v["duration_s"])
            if "max_marked" in v:
                st["max_marked"] = v["max_marked"]
            st["mods"] = dict_to_mods(v.get("stats", {}), src)
            if "on_death" in v:
                st["on_death"] = v["on_death"]
            if "boss_and_unique_substitute" in v:
                st["substitute_mods"] = dict_to_mods(v["boss_and_unique_substitute"], src)
            o["status"] = st
        elif k == "ground_effect":
            o["ground_effect"] = {"duration_s": v["duration_s"], "radius_m": v["radius_m"], "applies_ailment": v["applies_status"]}
        else:
            o[k] = v
    return o

def build_skills():
    rites = []
    statuses = OrderedDict()
    for sid in SK["framework"]["status_ids"]:
        statuses[sid] = None
    for r in SK["rites"]:
        src = "rites." + r["id"]
        use = dict(r["use"])
        if "combo" in use:
            use["combo"] = [dict(c) for c in use["combo"]]
        beh = []
        for b in r["behaviours"]:
            b = OrderedDict(b)
            if "on_land" in b and isinstance(b["on_land"], str):
                b["on_land"] = [b["on_land"]]
            if "status" in b:
                statuses[b["status"]] = r["id"]
            if "on_hit_apply" in b:
                statuses[b["on_hit_apply"]] = r["id"]
            beh.append(b)
        payloads = [conv_payload(k, v, src) for k, v in r["payloads"].items()]
        for p in payloads:
            if "status" in p:
                statuses[p["status"]["status"]] = r["id"]
        ins = []
        for i in r["insight"]:
            for k in i["mods"]:
                INSIGHT_TEXT.setdefault(k, (r["id"], i["text"]))
            ins.append(OrderedDict(sanity_state=i["threshold"], insight_level_min=i["insight_level_min"], text=i["text"],
                                   mods=[conv_insight_mod(k, v, src) for k, v in i["mods"].items()]))
        lt = []
        for row in r["level_table"]:
            o = OrderedDict((k, v) for k, v in row.items() if k != "payloads")
            pls = []
            for pid, pv in row.get("payloads", {}).items():
                po = OrderedDict(payload=pid)
                for k, v in pv.items():
                    if k in ("damage", "dot_per_s"):
                        po[k] = [{"type": t, "min": mm[0], "max": mm[1]} for t, mm in v.items()]
                    else:
                        po[k] = v
                pls.append(po)
            o["payloads"] = pls
            lt.append(o)
        o = OrderedDict(id=r["id"], name=r["name"], class_id=r["class"], unlock_level=r["unlock_level"],
                        default_slot=KEY_TO_SLOT.get(r["default_key"]), tags=r["tags"], damage_types=r["damage_types"],
                        description=r["description"], use=use, targeting=r["targeting"], behaviours=beh,
                        growth_pct_per_level=r["growth_pct_per_level"], payloads=payloads, insight=ins)
        if "minion" in r:
            o["minion"] = r["minion"]
        o["presentation"] = r["presentation"]
        o["ai"] = r["ai"]
        o["level_table"] = lt
        rites.append(o)
    for sid in statuses:
        if statuses[sid] is None:
            for r in SK["rites"]:
                if sid in json.dumps(r):
                    statuses[sid] = r["id"]
    tags = sorted({t for r in rites for t in r["tags"]})
    ops_desc = {"on_end_spawn": "When the main behaviour ends, spawn the named payload.",
                "on_end_spawn_delayed": "Spawn params.payload after params.delay_s.",
                "status_add": INSIGHT_OPS.get("status_add")}
    ops = [OrderedDict(id=k, description=v or ops_desc.get(k) or ("Bespoke handler. First used by %s: %s" % INSIGHT_TEXT[k])) for k, v in sorted(INSIGHT_OPS.items())]
    FILES["rites.json"] = OrderedDict(version=1, formulas=SK["formulas"], rules=OrderedDict(
        rite_level=SK["progression"]["rite_level_rule"], unlock=SK["progression"]["unlock_rule"],
        class_lock=SK["progression"]["class_lock"], glyph_rules=SK["progression"]["glyph_rules"],
        respec=SK["progression"]["respec"], rite_level_cap=20, rite_slots=6, glyph_sockets_per_rite=3,
        slot_keybind_actions=["rite_slot_%d" % i for i in range(1, 7)]),
        acquisition=OrderedDict(start=SK["acquisition"]["start"], guaranteed=SK["acquisition"]["guaranteed"],
                                rite_drop_chance_pct=SK["acquisition"]["random_drops"]["rite_drop_chance_pct"],
                                glyph_drop_chance_pct=SK["acquisition"]["random_drops"]["glyph_drop_chance_pct"],
                                smart_loot=SK["acquisition"]["random_drops"]["smart_loot"],
                                glyph_roll=SK["acquisition"]["random_drops"]["glyph_roll"],
                                vendor=SK["acquisition"]["vendor"], item_shape=SK["acquisition"]["item_shape"]),
        tags=[{"id": t} for t in tags],
        statuses=[{"id": k, "source_rite": v} for k, v in statuses.items()],
        insight_ops=ops,
        weapon_props=SK["framework"]["weapon_props"]["props"],
        rites=rites)
    note("skills", "Rite default_key replaced by default_slot 1-6 (LMB, RMB, Q, E, R, F per D10); bindings live in keybinds.json.")
    note("skills", "Rite status/insight stat dicts converted to stat modifiers: '*_less_pct' keys become kind 'more' with a negative value on the base stat (damage_taken_less_pct -> damage_taken_pct more -15), armour_pct/poise_pct -> armour/poise increased, eldritch_resist_add -> eldritch_res_pct.")

    glyphs = []
    for g in SK["glyphs"]:
        glyphs.append(OrderedDict(id=g["id"], name=g["name"], allowed_tags=g["allowed_tags"], excluded_tags=g["excluded_tags"],
                                  effect_text=g["effect"],
                                  mods=[OrderedDict(op=use_stat(k, "glyphs"), **({"value": v} if not isinstance(v, dict) else {"params": v})) for k, v in g["mods"].items()],
                                  cost_mult_pct=g["cost_mult_pct"], min_drop_level=g["min_drop_level"], notes=g["notes"]))
    FILES["glyphs.json"] = OrderedDict(version=1, glyphs=glyphs)

    # ---------------- schemas
    op = Obj({"op": Ref("stat|insight_op", "Skill-local stat id (stats.json scope skill_local) or an insight_ops id."),
              "value": Num(), "ref": Str("Payload / behaviour / target id the op refers to."), "params": Free(),
              "mods": Arr(C("mod"))}, req=["op"])
    ail = Obj({"ailment": Str(enum=AILMENTS), "chance_pct": Num(mn=0, mx=100)})
    pl_schema = patch(infer_many(payloads for r in rites for payloads in r["payloads"]),
                      {"id": Str("Payload id, unique within the Rite."), "damage": Arr(C("damage_range")),
                       "dot_per_s": Arr(C("damage_range")), "ailments": Arr(ail),
                       "kind": Str(enum=["spell", "attack", "base", "minion", "ward", "none"]),
                       "scale_of": Str("Payload id in the same Rite whose level-scaled damage this one copies.")})
    pl_schema["properties"]["status"]["properties"]["status"] = Ref("status")
    pl_schema["properties"]["ground_effect"]["properties"]["applies_ailment"] = Str(enum=AILMENTS)
    pl_schema["properties"]["weapon_damage_convert"]["properties"]["to"] = Str(enum=DAMAGE_TYPES)
    beh_schema = infer_many(b for r in rites for b in r["behaviours"])
    beh_schema["properties"]["type"] = Str("Behaviour discriminator.", enum=list(SK["framework"]["behaviours"].keys()))
    beh_schema["properties"]["payload"] = Str("Payload id in this Rite (null for none).") | {"type": ["string", "null"]}
    beh_schema["properties"]["status"] = Ref("status")
    beh_schema["properties"]["on_hit_apply"] = Ref("status")
    lt_schema = patch(infer_many(row for r in rites for row in r["level_table"]),
                      {"payloads": Arr(patch(infer_many(p for r in rites for row in r["level_table"] for p in row["payloads"]),
                                             {"damage": Arr(C("damage_range")), "dot_per_s": Arr(C("damage_range"))}))})
    lt_schema["properties"]["level"] = Int(mn=1, mx=20)
    use_schema = infer_many(r["use"] for r in rites)
    use_schema["properties"]["type"] = Str(enum=["attack", "spell", "self"])
    use_schema["properties"]["weapon_prop"] = Str(enum=SK["framework"]["weapon_props"]["props"])
    rite = Obj({
        "id": Id("rite", prefix="rite_"), "name": Str(min_len=1), "class_id": Ref("class"),
        "unlock_level": Int(mn=1, mx=100), "default_slot": Int("Default Rite slot 1-6 (null = not slotted by default).", mn=1, mx=6, nullable=True),
        "tags": Arr(Ref("rite_tag"), min_items=1, unique=True), "damage_types": Arr(Str(enum=DAMAGE_TYPES)),
        "description": Str(), "use": use_schema,
        "targeting": Obj({"mode": Str(enum=["direction", "ground", "self", "target_enemy"]), "range_m": Num(mn=0)}),
        "behaviours": Arr(beh_schema, min_items=1), "growth_pct_per_level": Num(mn=0),
        "payloads": Arr(pl_schema), "insight": Arr(Obj({"sanity_state": Str(enum=SANITY_STATES), "insight_level_min": Int(mn=1, mx=3),
                                                         "text": Str(), "mods": Arr(op)})),
        "minion": infer(next(r["minion"] for r in rites if "minion" in r)),
        "presentation": infer_many(r["presentation"] for r in rites), "ai": infer_many(r["ai"] for r in rites),
        "level_table": Arr(lt_schema, "One row per Rite level 1..20.", min_items=20, max_items=20)}, opt=["minion"])
    rite["properties"]["minion"]["properties"]["id"] = Id("minion", prefix="minion_")
    acq = infer(FILES["rites.json"]["acquisition"])
    schema_file("rites", "Rites (active skills)", Obj({
        "version": Int(), "formulas": infer(SK["formulas"]), "rules": infer(FILES["rites.json"]["rules"]),
        "acquisition": acq,
        "tags": Arr(Obj({"id": Id("rite_tag")})), "statuses": Arr(Obj({"id": Id("status", prefix="status_"), "source_rite": Ref("rite")})),
        "insight_ops": Arr(Obj({"id": Id("insight_op"), "description": Str()})),
        "weapon_props": Arr(Str()), "rites": Arr(rite, min_items=1)}))
    FILES["rites.json"]["rules"]["slot_keybind_actions"]  # keep
    SCHEMAS["rites"]["properties"]["rules"]["properties"]["slot_keybind_actions"] = Arr(Ref("action"))
    DOCS["rites"] = ("Behaviours are a tagged union on `type` (projectile, area, ground_effect, melee_arc, channel, dash, summon, trap, totem, buff, aura, curse); "
                     "every behaviour field is optional except id/type. `payload`, `child`, `on_land` name payload / behaviour ids inside the same Rite. "
                     "Insight `mods[].op` is either a skill-local stat (numeric `value`) or a bespoke op from `insight_ops` (with `ref`, `params` or `mods`). "
                     "`params` objects are the only free-form maps; each is read by the handler named by its `op`.")
    schema_file("glyphs", "Glyphs (support gems)", Obj({"version": Int(), "glyphs": Arr(Obj({
        "id": Id("glyph", prefix="glyph_"), "name": Str(min_len=1),
        "allowed_tags": Arr(Str("Rite tag id or 'any'.", ref="rite_tag|any"), min_items=1),
        "excluded_tags": Arr(Ref("rite_tag")), "effect_text": Str(),
        "mods": Arr(Obj({"op": Ref("stat", "Skill-local stat id."), "value": Num(), "params": Free()}, req=["op"]), min_items=1),
        "cost_mult_pct": Num(xmin=0), "min_drop_level": Int(mn=1), "notes": Str()}), min_items=1)}))
    return rites
