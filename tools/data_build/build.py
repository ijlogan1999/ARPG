import sys, shutil
sys.path.insert(0, "/home/claude/data_build")
from common import *
import b_core, b_classes, b_skills, b_items, b_world, b_story
from b_stats import NEW_STATS, KEYSTONES, LOCAL_STATS, SKILL_LOCAL_DESC

WORDS = {"res": "Resistance", "pen": "Penetration", "crit": "Critical Strike", "max": "Maximum", "min": "Minimum",
         "pct": "", "flat": "", "str": "Strength", "dex": "Dexterity", "int": "Intellect", "aoe": "Area", "xp": "Experience"}
def humanize(sid):
    parts = [WORDS.get(w, w.capitalize()) for w in sid.split("_")]
    if sid.endswith("_per_sec"):
        parts = parts[:-2] + ["per Second"]
    return " ".join(p for p in parts if p).replace("Of", "of").strip()

def fmt_for(sid, kind, desc):
    m = re.match(r"(attack|spell)_added_([a-z]+)_(min|max)$", sid)
    if m:
        return "Adds {0} to {1} %s Damage to %ss" % (m.group(2).title(), m.group(1).title())
    if sid.endswith("_pen_pct"):
        return "Damage Penetrates {0}%% %s Resistance" % sid.split("_")[0].title()
    if sid.startswith("more_"):
        return "{0}%% more %s" % humanize(sid[5:])
    if sid.endswith("_add") or sid.endswith("_add_s") or sid.endswith("_add_m"):
        return "+{0} %s" % humanize(sid.rsplit("_add", 1)[0])
    if sid in ("str", "dex", "int"):
        return "+{0} to " + {"str": "Strength", "dex": "Dexterity", "int": "Intellect"}[sid]
    if sid.endswith("_res_pct"):
        return "+{0}% to " + humanize(sid)
    if sid.endswith("_avoid_pct"):
        return "{0}% chance to avoid " + sid.split("_")[0].title()
    if sid.endswith("_chance_pct") and sid.split("_")[0] in AILMENTS:
        return "{0}% chance to inflict " + sid.split("_")[0].title()
    if sid.endswith("_pct"):
        return "{0}% increased " + humanize(sid)
    if kind == "scalable":
        return "+{0} to " + humanize(sid)
    return "{0} " + humanize(sid)

def build_stats():
    texts = {}
    for a in IT["affixes"]:
        if len(a["tiers"][0]["stats"]) == 1:
            texts.setdefault(a["tiers"][0]["stats"][0]["stat"], a["text"])
    for b in IT["bases"]:
        for i in b["implicits"]:
            texts.setdefault(i["stat"], i["text"])
    stats = []
    seen = set()
    for s in MECH["stats"]:
        stats.append(OrderedDict(id=s["id"], name=humanize(s["id"]) if s["id"] not in ATTRS else {"str": "Strength", "dex": "Dexterity", "int": "Intellect"}[s["id"]],
                                 group=s["group"], scope="character", kind=s["kind"], default=s["default"], min=s["min"], max=s["max"],
                                 integer=s["integer"], format=texts.get(s["id"]) or fmt_for(s["id"], s["kind"], s["desc"]), description=s["desc"]))
        seen.add(s["id"])
    for (sid, group, scope, kind, d, mn, mx, integer, desc, f) in NEW_STATS:
        stats.append(OrderedDict(id=sid, name=humanize(sid), group=group, scope=scope, kind=kind, default=d, min=mn, max=mx,
                                 integer=integer, format=texts.get(sid, f), description=desc))
    for k in KEYSTONES:
        nm = next(n["name"] for n in CON["nodes"] if any(st["stat"] == k for st in n["stats"]))
        stats.append(OrderedDict(id=k, name=nm, group="keystone", scope="rule_flag", kind="flag", default=0, min=0, max=1, integer=True,
                                 format=nm, description="Keystone rule flag (value 1). Rules: design/classes/CONSTELLATION.md section 3."))
    for sid, f, desc in LOCAL_STATS:
        stats.append(OrderedDict(id=sid, name=humanize(sid.replace("local_", "")), group="item_local", scope="item_local",
                                 kind="additive", default=0, min=None, max=None, integer=False, format=f, description=desc))
    for sid, desc in SKILL_LOCAL_DESC.items():
        if sid in seen:
            continue
        stats.append(OrderedDict(id=sid, name=humanize(sid), group="skill_local", scope="skill_local", kind="additive", default=0,
                                 min=None, max=None, integer=sid.endswith("_add"), format=fmt_for(sid, "additive", desc),
                                 description=desc))
    ids = [s["id"] for s in stats]
    dup = {i for i in ids if ids.count(i) > 1}
    assert not dup, dup
    missing = sorted(set(USED_STATS) - set(ids))
    if missing:
        print("UNREGISTERED STATS:", [(m, USED_STATS[m]) for m in missing])
    unused = sorted(set(ids) - set(USED_STATS))
    FILES["stats.json"] = OrderedDict(version=1, modifier_kinds=[
        {"id": "flat", "rule": "Added to the base value."},
        {"id": "increased", "rule": "Summed with other 'increased' of the same stat, applied once: base * (1 + sum/100)."},
        {"id": "more", "rule": "Each one multiplies separately: * (1 + value/100). Negative = less."},
        {"id": "override", "rule": "Sets the value (last wins). Used by keystones/caps."}],
        stat_kinds=[{"id": "scalable", "rule": "Has a base value that flat/increased/more modify (Life, Armour...)."},
                    {"id": "additive", "rule": "A percentage or count that modifiers simply add to (X_pct stats)."},
                    {"id": "flag", "rule": "Boolean rule flag; any value >= 1 means on."},
                    {"id": "override", "rule": "A cap/limit; the lowest override wins."}],
        scopes=[{"id": "character", "rule": "Lives on the character/monster stat sheet."},
                {"id": "item_local", "rule": "Modifies the item it is on; never reaches the stat sheet."},
                {"id": "tonic_local", "rule": "Modifies the tonic it is on."},
                {"id": "skill_local", "rule": "Modifies one Rite (Glyph mods, Insight ops)."},
                {"id": "status", "rule": "Only meaningful inside a Rite status effect on a target."},
                {"id": "enemy", "rule": "Monster-only aura stats."},
                {"id": "rule_flag", "rule": "Keystone rule switches."}],
        stats=stats)
    note("stats", "Stat registry = Mechanics' 131 stats + %d new character/status/tonic stats + 6 keystone flags + %d item-local + %d skill-local ops. Remaps: armour_pct->armour (increased), poise_pct->poise (increased), phys_to_eldritch_pct->physical_to_eldritch_pct, eldritch_resist_add->eldritch_res_pct, attack_cast_speed_pct->attack_speed_pct + cast_speed_pct, *_less_pct -> base stat with kind 'more' and negative value." % (len(NEW_STATS), len(LOCAL_STATS), len([s for s in SKILL_LOCAL_DESC if s not in seen])))
    note("stats", "Kept as their own ids (no clean synonym): curse_effect_pct, curse_duration_pct, trap_damage_pct, trap_throw_speed_pct, trap_cooldown_recovery_pct, eldritch_damage_taken_pct, spell_crit_chance_pct, self_dread_duration_reduced_pct (positive = shorter), water_slow_reduced_pct, tonic_charges_used_reduced_pct. A tag-conditional modifier system can fold these later.")
    schema_file("stats", "Stat registry", Obj({"version": Int(),
        "modifier_kinds": Arr(Obj({"id": Str(enum=MOD_KINDS), "rule": Str()})),
        "stat_kinds": Arr(Obj({"id": Str(enum=["scalable", "additive", "flag", "override"]), "rule": Str()})),
        "scopes": Arr(Obj({"id": Str(), "rule": Str()})),
        "stats": Arr(Obj({"id": Id("stat"), "name": Str(min_len=1),
                          "group": Str(enum=sorted({s["group"] for s in stats})),
                          "scope": Str(enum=["character", "item_local", "tonic_local", "skill_local", "status", "enemy", "rule_flag"]),
                          "kind": Str(enum=["scalable", "additive", "flag", "override"]), "default": Num(),
                          "min": Num(nullable=True), "max": Num(nullable=True), "integer": Bool(),
                          "format": Str("Tooltip template; {0} = value.", min_len=1), "description": Str()}), min_items=1)}))
    DOCS["stats"] = ("Every `stat` field anywhere in the data must be an id here. Percentages are whole numbers. `min`/`max` are clamps on the final "
                     "value (null = unbounded). Item affixes use `local_*` stats for weapon/armour-local values. Skill-local ids are the `op`s Glyphs and "
                     "Insight tiers apply to a single Rite.")
    return unused

def main():
    b_core.build_constants()
    b_core.build_progression()
    b_core.build_keybinds()
    rites = b_skills.build_skills()
    rbc = {c: [r for r in rites if r["class_id"] == c] for c in CLASSES}
    b_classes.build_constellation()
    b_classes.build_classes(rbc)
    b_items.build_items()
    b_world.build_monster_mods()
    b_world.build_enemies()
    b_world.build_loot(b_items.UNIQUE_MAP)
    b_story.build_zones()
    b_story.build_npcs()
    b_story.build_quests()
    b_story.build_lore()
    b_story.build_dialogue()
    unused = build_stats()
    schema_file("common", "Shared definitions", {"type": "object"}, defs=common_defs())
    # write
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT + "/_schemas"); os.makedirs(OUT + "/dialogue")
    for rel, data in FILES.items():
        with open(os.path.join(OUT, rel), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False); f.write("\n")
    for name, s in SCHEMAS.items():
        with open(os.path.join(OUT, "_schemas", name + ".schema.json"), "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2, ensure_ascii=False); f.write("\n")
    import docgen
    docgen.write_docs(unused)
    print("wrote", len(FILES), "data files,", len(SCHEMAS), "schemas")

if __name__ == "__main__":
    main()
