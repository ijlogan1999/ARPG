#!/usr/bin/env python3
"""Validate Project Drowned Star game data (Assets/Data/**.json).

Standard library only. Usage:
    python3 tools/validate_data.py [--data Assets/Data] [--quiet]

Checks (see design/DATA_SCHEMA.md section 3):
  1. every data file matches its JSON Schema (Assets/Data/_schemas, draft-07 subset + x-id / x-ref)
  2. ids unique per id type
  3. every cross-reference resolves
  4. constellation graph, class/rite/item/zone/loot/dialogue consistency
  5. numeric sanity (min <= max, tiers ordered, weights > 0, tables increasing)
Exit code 0 = clean (warnings allowed), 1 = errors.
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Ctx:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.infos = []
        self.ids = defaultdict(dict)      # id type -> id -> location
        self.refs = []                    # (types, value, location)

    def err(self, loc, msg):
        self.errors.append("%s: %s" % (loc, msg))

    def warn(self, loc, msg):
        self.warnings.append("%s: %s" % (loc, msg))

    def info(self, loc, msg):
        self.infos.append("%s: %s" % (loc, msg))


# --------------------------------------------------------------------------- schema validation
class SchemaSet:
    def __init__(self, schema_dir):
        self.schemas = {}
        for fn in sorted(os.listdir(schema_dir)):
            if fn.endswith(".schema.json"):
                with open(os.path.join(schema_dir, fn), encoding="utf-8") as f:
                    self.schemas[fn] = json.load(f)

    def resolve(self, ref, current):
        if "#" in ref:
            fn, frag = ref.split("#", 1)
        else:
            fn, frag = ref, ""
        doc = self.schemas[fn] if fn else self.schemas[current]
        node = doc
        for part in [p for p in frag.split("/") if p]:
            node = node[part]
        return node, (fn or current)


TYPE_CHECK = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def validate(v, s, path, ctx, ss, cur):
    if "$ref" in s:
        target, fn = ss.resolve(s["$ref"], cur)
        validate(v, target, path, ctx, ss, fn)
        return
    t = s.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(TYPE_CHECK[x](v) for x in types):
            ctx.err(path, "expected %s, got %s" % ("|".join(types), type(v).__name__ if v is not None else "null"))
            return
    if "enum" in s and v not in s["enum"]:
        ctx.err(path, "value %r not in enum %s" % (v, s["enum"][:12]))
    if "const" in s and v != s["const"]:
        ctx.err(path, "value %r != const %r" % (v, s["const"]))
    if TYPE_CHECK["number"](v):
        if "minimum" in s and v < s["minimum"]:
            ctx.err(path, "%r < minimum %r" % (v, s["minimum"]))
        if "maximum" in s and v > s["maximum"]:
            ctx.err(path, "%r > maximum %r" % (v, s["maximum"]))
        if "exclusiveMinimum" in s and v <= s["exclusiveMinimum"]:
            ctx.err(path, "%r <= exclusiveMinimum %r" % (v, s["exclusiveMinimum"]))
    if isinstance(v, str):
        if "minLength" in s and len(v) < s["minLength"]:
            ctx.err(path, "string shorter than %d" % s["minLength"])
        if "pattern" in s and not re.search(s["pattern"], v):
            ctx.err(path, "%r does not match pattern %s" % (v, s["pattern"]))
        if "x-id" in s:
            tbl = ctx.ids[s["x-id"]]
            if v in tbl:
                ctx.err(path, "duplicate %s id %r (first at %s)" % (s["x-id"], v, tbl[v]))
            else:
                tbl[v] = path
        if "x-ref" in s:
            ctx.refs.append((s["x-ref"].split("|"), v, path))
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]:
            ctx.err(path, "needs at least %d items, has %d" % (s["minItems"], len(v)))
        if "maxItems" in s and len(v) > s["maxItems"]:
            ctx.err(path, "allows at most %d items, has %d" % (s["maxItems"], len(v)))
        if s.get("uniqueItems"):
            seen = set()
            for x in v:
                k = json.dumps(x, sort_keys=True)
                if k in seen:
                    ctx.err(path, "duplicate item %s" % k[:60])
                seen.add(k)
        if "items" in s:
            for i, x in enumerate(v):
                validate(x, s["items"], "%s[%d]" % (path, i), ctx, ss, cur)
    if isinstance(v, dict):
        props = s.get("properties", {})
        for r in s.get("required", []):
            if r not in v:
                ctx.err(path, "missing required field '%s'" % r)
        ap = s.get("additionalProperties", True)
        for k, x in v.items():
            sub = path + "." + k
            if k in props:
                validate(x, props[k], sub, ctx, ss, cur)
            elif ap is False:
                ctx.err(path, "unknown field '%s'" % k)
            elif isinstance(ap, dict):
                validate(x, ap, sub, ctx, ss, cur)


# --------------------------------------------------------------------------- helpers
def walk(o, path=""):
    yield path, o
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, "%s[%d]" % (path, i))


def by_id(lst):
    return {x["id"]: x for x in lst}


# --------------------------------------------------------------------------- semantic checks
def check_constellation(D, ctx):
    c = D["constellation.json"]
    nodes = by_id(c["nodes"])
    adj = defaultdict(set)
    seen = set()
    for i, e in enumerate(c["edges"]):
        loc = "constellation.json.edges[%d]" % i
        a, b = e["from"], e["to"]
        if a == b:
            ctx.err(loc, "self edge on %s" % a)
        key = tuple(sorted((a, b)))
        if key in seen:
            ctx.err(loc, "duplicate edge %s-%s" % key)
        seen.add(key)
        if a in nodes and b in nodes:
            adj[a].add(b)
            adj[b].add(a)
    root = c["root_node"]
    if root in nodes:
        reach = {root}
        q = deque([root])
        while q:
            n = q.popleft()
            for m in adj[n]:
                if m not in reach:
                    reach.add(m)
                    q.append(m)
        missing = sorted(set(nodes) - reach)
        if missing:
            ctx.err("constellation.json", "graph not connected; unreachable from %s: %s" % (root, missing[:10]))
    starts = {n["class_start"]: n["id"] for n in c["nodes"] if n["class_start"]}
    for n in c["nodes"]:
        if (n["type"] == "start") != bool(n["class_start"]):
            ctx.err("constellation.json node " + n["id"], "type 'start' and class_start must go together")
        if not adj[n["id"]]:
            ctx.err("constellation.json node " + n["id"], "isolated node")
    for cl in D["classes.json"]["classes"]:
        if starts.get(cl["id"]) != cl["start_node"]:
            ctx.err("classes.json " + cl["id"], "start_node %s is not the node with class_start=%s" % (cl["start_node"], cl["id"]))
    # D62: each class must reach the root without passing other classes' start nodes
    for cls, start in starts.items():
        blocked = set(starts.values()) - {start}
        reach = {start}
        q = deque([start])
        while q:
            n = q.popleft()
            for m in adj[n]:
                if m not in reach and m not in blocked:
                    reach.add(m)
                    q.append(m)
        if root not in reach:
            ctx.err("constellation.json", "class %s cannot reach %s without crossing another start" % (cls, root))
    pts = c["points_available_in_slice"]
    if pts <= 0:
        ctx.err("constellation.json", "points_available_in_slice must be > 0")


def check_numbers(D, ctx):
    for fn, data in D.items():
        for path, o in walk(data):
            loc = fn + path
            if isinstance(o, dict):
                mn, mx = o.get("min"), o.get("max")
                if isinstance(mn, (int, float)) and isinstance(mx, (int, float)) and not isinstance(mn, bool):
                    if mn > mx and not (fn == "stats.json"):
                        ctx.err(loc, "min %r > max %r" % (mn, mx))
                    if fn == "stats.json" and mn > mx:
                        ctx.err(loc, "stat clamp min %r > max %r" % (mn, mx))
                for k, v in o.items():
                    if k == "weight" and o.get("world_drop") is False:
                        continue
                    if (k == "weight" or k.endswith("_weight")) and isinstance(v, (int, float)) and not isinstance(v, bool) and v <= 0:
                        ctx.err(loc + "." + k, "weight must be > 0")
                    if k in ("level_range", "count", "preferred_range_m", "target_fight_time_s", "spawn_distance") and \
                            isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and v[0] > v[1]:
                        ctx.err(loc + "." + k, "range %r is reversed" % v)
                if "physical_min" in o and "physical_max" in o and o["physical_min"] > o["physical_max"]:
                    ctx.err(loc, "physical_min > physical_max")
    # weight maps
    for k, v in D["loot_tables.json"]["rules"]["rarity_weights"].items():
        if v <= 0:
            ctx.err("loot_tables.json rules.rarity_weights." + k, "weight must be > 0")
    for k, v in D["loot_tables.json"]["rules"]["category_weights"].items():
        if v <= 0:
            ctx.err("loot_tables.json rules.category_weights." + k, "weight must be > 0")
    # progression tables
    p = D["progression.json"]
    rows = p["xp_table"]
    for i, r in enumerate(rows):
        if r["level"] != i + 1:
            ctx.err("progression.json.xp_table[%d]" % i, "levels must be 1..100 in order")
        if 0 < i < 99 and r["xp_to_next"] <= rows[i - 1]["xp_to_next"]:
            ctx.err("progression.json.xp_table[%d]" % i, "xp_to_next not increasing")
        if i and r["total_xp"] != rows[i - 1]["total_xp"] + rows[i - 1]["xp_to_next"]:
            ctx.err("progression.json.xp_table[%d]" % i, "total_xp is not cumulative")
    if rows and rows[-1]["xp_to_next"] != 0:
        ctx.err("progression.json.xp_table[99]", "level 100 must have xp_to_next 0")
    ms = p["monster_scaling"]
    for i in range(1, len(ms)):
        for k in ("life", "damage", "xp", "accuracy"):
            if ms[i][k] < ms[i - 1][k]:
                ctx.err("progression.json.monster_scaling[%d]" % i, "%s decreases" % k)
        if ms[i]["level"] != i + 1:
            ctx.err("progression.json.monster_scaling[%d]" % i, "levels must be 1..100 in order")
    if [r["id"] for r in p["monster_rarities"]] != ["normal", "magic", "rare", "unique", "boss"]:
        ctx.err("progression.json.monster_rarities", "must list normal, magic, rare, unique, boss in order")
    for r in p["monster_rarities"]:
        if r["random_mods_min"] > r["random_mods_max"]:
            ctx.err("progression.json.monster_rarities." + r["id"], "random_mods_min > random_mods_max")
    cap = p["level_cap_slice"]
    if cap > p["level_cap_system"]:
        ctx.err("progression.json", "level_cap_slice > level_cap_system")


def check_affixes(D, ctx):
    for a in D["affixes.json"]["affixes"]:
        loc = "affixes.json " + a["id"]
        tiers = a["tiers"]
        nums = [t["tier"] for t in tiers]
        if nums != list(range(1, len(tiers) + 1)):
            ctx.err(loc, "tiers must be numbered 1..N in order, got %s" % nums)
        for t1, t2 in zip(tiers, tiers[1:]):
            if t2["ilvl"] > t1["ilvl"]:
                ctx.err(loc, "tier %d needs higher ilvl than tier %d" % (t2["tier"], t1["tier"]))
            if len(t1["stats"]) != len(t2["stats"]):
                ctx.err(loc, "tiers %d/%d have different stat counts" % (t1["tier"], t2["tier"]))
                continue
            for s1, s2 in zip(t1["stats"], t2["stats"]):
                if s1["stat"] != s2["stat"]:
                    ctx.err(loc, "tiers %d/%d roll different stats" % (t1["tier"], t2["tier"]))
                elif abs(s2["max"]) > abs(s1["max"]) or abs(s2["min"]) > abs(s1["min"]):
                    ctx.err(loc, "tier %d rolls higher than tier %d for %s" % (t2["tier"], t1["tier"], s1["stat"]))
        if a.get("same_roll"):
            for t in tiers:
                if len({(s["min"], s["max"], s["kind"]) for s in t["stats"]}) > 1:
                    ctx.err(loc, "same_roll tier %d has stats with different ranges/kinds" % t["tier"])
        if not any(t["ilvl"] <= 1 for t in tiers) and min(t["ilvl"] for t in tiers) > 15:
            ctx.warn(loc, "no tier can roll in the level 1-15 slice")
    rules = D["affixes.json"]["rules"]
    tw = [x["tier"] for x in rules["tier_weights"]]
    if tw != sorted(tw):
        ctx.err("affixes.json rules.tier_weights", "tiers must be ascending")


def check_classes_items(D, ctx):
    bases = by_id(D["item_bases.json"]["bases"])
    rites = by_id(D["rites.json"]["rites"])
    for c in D["classes.json"]["classes"]:
        loc = "classes.json " + c["id"]
        slots = [g["slot"] for g in c["starting_gear"]]
        if len(slots) != len(set(slots)):
            ctx.err(loc, "starting_gear has a duplicate slot")
        for g in c["starting_gear"]:
            b = bases.get(g["base"])
            if b:
                if g["slot"] not in b["equip_slots"]:
                    ctx.err(loc, "starting base %s cannot be equipped in %s" % (g["base"], g["slot"]))
                for a, need in b["attr_req"].items():
                    if c["starting_attributes"][a] < need:
                        ctx.err(loc, "starting base %s needs %s %d, class starts with %d" % (g["base"], a, need, c["starting_attributes"][a]))
        for rid in c["rite_pool"]:
            r = rites.get(rid)
            if r and r["class_id"] != c["id"]:
                ctx.err(loc, "rite_pool has %s of class %s" % (rid, r["class_id"]))
        own = sorted(r["id"] for r in rites.values() if r["class_id"] == c["id"] and not r.get("basic_attack"))
        if sorted(c["rite_pool"]) != own:
            ctx.err(loc, "rite_pool does not list exactly the class's Rites")
        sr = rites.get(c["starting_rite"])
        if sr and (sr["unlock_level"] != 1 or sr["class_id"] != c["id"]):
            ctx.err(loc, "starting_rite must be a level-1 Rite of the class")
    tags = {t for b in bases.values() for t in b["tags"]}
    used = set()
    for a in D["affixes.json"]["affixes"]:
        used |= set(a["allowed_tags"])
    for b in bases.values():
        loc = "item_bases.json " + b["id"]
        if b["level_req"] < 1 or b["drop_level"] < 1:
            ctx.err(loc, "levels must be >= 1")
        if b["hands"] == 2 and "off_hand" in b["equip_slots"]:
            ctx.err(loc, "two-handed base cannot go in off_hand")
        if b["category"] == "weapon" and "physical_min" not in b["base_stats"] and not b["base_stats"].get("spell_weapon"):
            ctx.err(loc, "weapon without physical damage")
        if b["item_class"] in ("revolver", "shotgun", "tommy_gun", "rifle"):
            if not b["base_stats"].get("chambers") or not b["base_stats"].get("reload_time_s"):
                ctx.err(loc, "firearm needs chambers and reload_time_s (D60)")
    for u in D["uniques.json"]["uniques"]:
        b = bases.get(u["base"])
        if b and u["drop_level"] < b["drop_level"]:
            ctx.warn("uniques.json " + u["id"], "drop_level below its base's drop_level")
    effects = {e["id"] for e in D["uniques.json"]["effects"]}
    used_eff = {e["effect_id"] for u in D["uniques.json"]["uniques"] for e in u["effects"]}
    for e in sorted(effects - used_eff):
        ctx.warn("uniques.json effects", "effect %s not used by any unique" % e)
    return tags


def check_rites(D, ctx):
    tags_used = set()
    for r in D["rites.json"]["rites"]:
        loc = "rites.json " + r["id"]
        tags_used |= set(r["tags"])
        pids = [p["id"] for p in r["payloads"]]
        if len(pids) != len(set(pids)):
            ctx.err(loc, "duplicate payload ids")
        bids = [b["id"] for b in r["behaviours"]]
        if len(bids) != len(set(bids)):
            ctx.err(loc, "duplicate behaviour ids")
        for b in r["behaviours"]:
            if b.get("payload") and b["payload"] not in pids:
                ctx.err(loc, "behaviour %s payload %s not defined" % (b["id"], b["payload"]))
            for k in ("child",):
                if b.get(k) and b[k] not in bids:
                    ctx.err(loc, "behaviour %s %s %s not defined" % (b["id"], k, b[k]))
            for x in b.get("on_land", []):
                if x not in bids:
                    ctx.err(loc, "behaviour %s on_land %s not defined" % (b["id"], x))
        for p in r["payloads"]:
            if p.get("scale_of") and p["scale_of"] not in pids:
                ctx.err(loc, "payload %s scale_of %s not defined" % (p["id"], p["scale_of"]))
            for d in p.get("damage", []):
                if d["type"] not in r["damage_types"] and p.get("kind") != "minion":
                    ctx.warn(loc, "payload %s deals %s not listed in damage_types" % (p["id"], d["type"]))
        lv = [row["level"] for row in r["level_table"]]
        if lv != list(range(1, len(lv) + 1)):
            ctx.err(loc, "level_table levels must be 1..N")
        prev = {}
        for row in r["level_table"]:
            for pl in row["payloads"]:
                if pl["payload"] not in pids:
                    ctx.err(loc, "level %d references payload %s" % (row["level"], pl["payload"]))
                for d in pl.get("damage", []):
                    key = (pl["payload"], d["type"])
                    if key in prev and d["max"] < prev[key]:
                        ctx.err(loc, "level %d %s %s damage decreases" % (row["level"], pl["payload"], d["type"]))
                    prev[key] = d["max"]
        for i in r["insight"]:
            if i["insight_level_min"] != {"unsettled": 1, "fractured": 2, "mad": 3}.get(i["sanity_state"]):
                ctx.err(loc, "insight %s has insight_level_min %d" % (i["sanity_state"], i["insight_level_min"]))
    for c in ("occult_scholar", "gunfighter", "zealot"):
        slots = [r["default_slot"] for r in D["rites.json"]["rites"] if r["class_id"] == c and r["default_slot"]]
        if len(slots) != len(set(slots)):
            ctx.err("rites.json", "class %s has two Rites on the same default slot" % c)
    for g in D["glyphs.json"]["glyphs"]:
        fits = [r for r in D["rites.json"]["rites"]
                if ("any" in g["allowed_tags"] or set(g["allowed_tags"]) & set(r["tags"])) and not set(g["excluded_tags"]) & set(r["tags"])]
        if not fits:
            ctx.err("glyphs.json " + g["id"], "fits no Rite")
    stats = by_id(D["stats.json"]["stats"])
    for g in D["glyphs.json"]["glyphs"]:
        for m in g["mods"]:
            if m["op"] in stats and stats[m["op"]]["scope"] not in ("skill_local", "character"):
                ctx.err("glyphs.json " + g["id"], "op %s is not a skill-local or character stat" % m["op"])



TELEGRAPH_NEEDS = {"cone": ("radius_m", "angle_deg"), "circle": ("radius_m",), "line": ("length_m", "width_m"),
                   "ring": ("radius_m", "thickness_m"), "band": ("length_m", "thickness_m"),
                   "safe_ring": ("radius_m", "inner_radius_m", "thickness_m"), "tell": (), "none": ()}
USE_NEEDS_VALUES = {"hp_threshold", "interval", "life_below_pct", "after_attacks", "swarm", "support_buff", "support_ward", "lights_nearby"}
MIN_DECAL_WINDUP_S = 0.35
# encounter_params keys each scripted encounter reads (Core/AI/Behaviours/EncounterBehaviours.cs fails loudly without them).
ENCOUNTER_PARAM_KEYS = {
    "wreck_captain": ("beam_length_m", "beam_width_m", "beam_deg_per_s", "beam_reverse_every_s", "beam_shutter_s", "beam_tick_s",
                      "beam_hit_mult", "beam_sanity_per_tick", "beam_self_life_pct", "beam_self_stagger_s"),
    "orchard_father": ("patch_every_s", "patch_radius_m", "patch_max", "patch_sanity_per_s", "patch_slow_pct", "drum_radius_m",
                       "drum_self_life_pct", "drum_respawn_s", "arena_radius_m"),
    "lantern_deacon": ("lights_out_s", "lights_out_heal_pct_per_s", "lights_out_light_radius_m", "lights_out_sanity_per_s",
                       "brazier_count", "brazier_radius_m", "salt_line_m", "salt_block_s", "salt_add_slow_pct", "flame_trail_s",
                       "hue_flame_eldritch_pct"),
    "tide_bishop": ("soft_enrage_s", "soft_enrage_phase", "soft_enrage_phase_s", "soft_attack_speed_pct", "soft_water_level",
                    "soft_water_rise_s", "soft_tide_interval_s", "hard_enrage_s", "hard_sanity_per_s", "escape_s", "escape_water_mps",
                    "escape_damage_pct_per_s", "p1_rise_attack", "p1_rise_by_hp_pct", "p1_rise_by_s", "drain_s",
                    "star_notices_damage_taken_pct", "brazier_radius_m", "brazier_sanity_per_s", "dais_radius_m"),
    "great_skeleton": ("wake_radius_m", "way_out_radius_m", "lunge_mps", "reach_m"),
}


def check_enemy_ai(ctx, e, enemies, phases):
    """Core/AI data (DATA_SCHEMA.md enemies ai/telegraphs/use/add_waves): structured telegraphs on every damaging
    attack with the fields their shape needs, wind-up floors, trigger values, follow-up and wave references."""
    loc = "enemies.json " + e["id"]
    own = {a["id"]: a for a in e["attacks"]}
    for a in e["attacks"]:
        tel = a.get("telegraphs")
        dm = a["damage_mult"] if isinstance(a["damage_mult"], list) else [a["damage_mult"]]
        damaging = a.get("damage_type") is not None and any(x > 0 for x in dm)
        if not tel:
            ctx.err(loc, "attack %s has no structured telegraphs (Core/AI needs them)" % a["id"])
            continue
        wind = a["windup_s"] if isinstance(a["windup_s"], list) else [a["windup_s"]]
        if len(wind) > 1 and len(tel) != len(wind):
            ctx.err(loc, "attack %s has %d wind-ups but %d telegraphs (one per step)" % (a["id"], len(wind), len(tel)))
        use = a.get("use", {"trigger": "default"})
        for i, t in enumerate(tel):
            for k in TELEGRAPH_NEEDS[t["shape"]]:
                if k not in t:
                    ctx.err(loc, "attack %s telegraph %d (%s) needs %s" % (a["id"], i, t["shape"], k))
            w = wind[min(i, len(wind) - 1)]
            if t["shape"] not in ("tell", "none") and use["trigger"] != "continuous" and w < MIN_DECAL_WINDUP_S - 1e-9:
                ctx.err(loc, "attack %s decal wind-up %.2f s is below the %.2f s floor (ENEMIES.md telegraph rules)" % (a["id"], w, MIN_DECAL_WINDUP_S))
        if damaging and all(t["shape"] == "none" for t in tel):
            ctx.err(loc, "damaging attack %s has no telegraph (shape none)" % a["id"])
        if use["trigger"] in USE_NEEDS_VALUES and not use.get("values"):
            ctx.err(loc, "attack %s use.trigger %s needs values" % (a["id"], use["trigger"]))
        fu = a.get("follow_up")
        if fu and fu["attack"] not in own:
            ctx.err(loc, "attack %s follow_up %s is not an attack of this enemy" % (a["id"], fu["attack"]))
        if (a.get("hits", 1) > 1 or len(dm) > len(wind)) and "hit_interval_s" not in a:
            ctx.err(loc, "multi-hit attack %s needs hit_interval_s" % a["id"])
    ai = e.get("ai", {})
    if ai.get("archetype") in ENCOUNTER_PARAM_KEYS:
        if not e.get("phases"):
            ctx.err(loc, "encounter archetype %s needs phases" % ai["archetype"])
        if "encounter_params" not in e:
            ctx.err(loc, "encounter archetype %s needs encounter_params" % ai["archetype"])
    if "orbit_m" in ai and ai["orbit_m"][0] > ai["orbit_m"][1]:
        ctx.err(loc, "ai.orbit_m min above max")
    water = set()
    arena = e.get("arena")
    if isinstance(arena, dict):
        water = {w["id"] for w in arena.get("water_levels", [])}
    for p in e.get("phases", []):
        if "water_level" in p and p["water_level"] not in water:
            ctx.err(loc, "phase %s water_level %s not in arena.water_levels" % (p["id"], p["water_level"]))
    for i, w in enumerate(e.get("add_waves", [])):
        if w["enemy"] not in enemies:
            ctx.err(loc, "add_waves[%d] enemy %s unknown" % (i, w["enemy"]))
        if "via_attack" in w and w["via_attack"] not in own:
            ctx.err(loc, "add_waves[%d] via_attack %s is not an attack of this enemy" % (i, w["via_attack"]))
        for k in ("phase", "despawn_at_phase"):
            if k in w and w[k] not in phases:
                ctx.err(loc, "add_waves[%d] %s %s undefined" % (i, k, w[k]))
        if ("phase" in w) != ("every_s" in w):
            ctx.err(loc, "add_waves[%d] needs phase and every_s together" % i)
        if "phase" not in w and "at_hp_pct" not in w:
            ctx.err(loc, "add_waves[%d] needs at_hp_pct or phase" % i)
        we = enemies.get(w["enemy"])
        if we is not None and w.get("attacks"):
            src = we if we["attacks"] or "based_on" not in we else enemies.get(we["based_on"], we)
            wave_attacks = {a["id"] for a in src["attacks"]}
            for aid in w["attacks"]:
                if aid not in wave_attacks:
                    ctx.err(loc, "add_waves[%d] attack %s is not an attack of %s" % (i, aid, w["enemy"]))
    need = ENCOUNTER_PARAM_KEYS.get(ai.get("archetype"), ())
    params = e.get("encounter_params", {})
    for k in need:
        if k not in params:
            ctx.err(loc, "encounter_params.%s is required by archetype %s" % (k, ai["archetype"]))

def check_anims(D, ctx, root):
    """Every clip named by a Rite or an enemy attack exists in the art manifests."""
    with open(os.path.join(root, "Assets", "Art", "Characters", "character_manifest.json"), encoding="utf-8") as f:
        shared = {a["id"][2:] for a in json.load(f)["animations"]}
    with open(os.path.join(root, "Assets", "Art", "Creatures", "creature_manifest.json"), encoding="utf-8") as f:
        own = {os.path.splitext(os.path.basename(v["file"]))[0]: {c["clip"] for c in v.get("clips", [])}
               for c in json.load(f)["creatures"] for v in c["variants"]}
    for r in D["rites.json"]["rites"]:
        names = [c["anim"] for c in r["use"].get("combo", [])] or [r["presentation"]["anim"]]
        for n in names:
            if n not in shared:
                ctx.err("rites.json " + r["id"], "no clip %s" % n)
    for e in D["enemies.json"]["enemies"]:
        have = own.get(e["id"], set()) if e["anim_set"] == "own" else shared
        for a in e.get("attacks", []):
            if a["anim"] not in have:
                ctx.err("enemies.json " + a["id"], "no clip %s for %s" % (a["anim"], e["id"]))
    for c in D["classes.json"]["classes"]:
        t = c["feel"]
        if t["move_window_ratio"] > 1 - t["windup_ratio"] + 1e-9:
            ctx.err("classes.json " + c["id"], "move_window_ratio is longer than the recovery")


def check_zones(D, ctx):
    templates = by_id(D["zones.json"]["pack_templates"])
    for z in D["zones.json"]["zones"]:
        loc = "zones.json " + z["id"]
        subs = {s["id"]: s for s in z["submaps"]}
        for s in z["submaps"]:
            if len(s["layout_ascii"]) != s["height_cells"]:
                ctx.err(loc, "submap %s has %d rows, height_cells %d" % (s["id"], len(s["layout_ascii"]), s["height_cells"]))
            for i, row in enumerate(s["layout_ascii"]):
                if len(row) != s["width_cells"]:
                    ctx.err(loc, "submap %s row %d has %d cols, width_cells %d" % (s["id"], i, len(row), s["width_cells"]))
                    break
        lo, hi = z["level_range"]
        for path, o in walk(z):
            if isinstance(o, dict) and "submap" in o and "cell" in o:
                s = subs.get(o["submap"])
                if not s:
                    ctx.err(loc + path, "submap %s is not in this zone" % o["submap"])
                else:
                    c, r = o["cell"]
                    if not (0 <= c < s["width_cells"] and 0 <= r < s["height_cells"]):
                        ctx.err(loc + path, "cell %s outside submap %s" % (o["cell"], s["id"]))
        pool = set(z["enemy_pool"])
        for p in z["fixed_packs"] + z["elite_packs"]:
            if z["type"] != "hub" and not (lo <= p["monster_level"] <= hi):
                ctx.err(loc + " pack " + p["id"], "monster_level %d outside zone range %s" % (p["monster_level"], z["level_range"]))
            t = templates.get(p["template"])
            if t:
                for m in t["members"]:
                    if m["enemy"] not in pool:
                        ctx.err(loc + " pack " + p["id"], "member %s not in zone enemy_pool" % m["enemy"])
        for tid in z["random_packs"]["pool"]:
            t = templates.get(tid)
            if t:
                for m in t["members"]:
                    if m["enemy"] not in pool:
                        ctx.err(loc + " random pack " + tid, "member %s not in zone enemy_pool" % m["enemy"])
        for u in z["unseen_points"]:
            for e in u["enemies"]:
                if e not in z["unseen"]:
                    ctx.err(loc + " " + u["id"], "%s not in zone unseen list" % e)
    enemies = by_id(D["enemies.json"]["enemies"])
    zones = by_id(D["zones.json"]["zones"])
    ail = D["constants.json"]["ailments"]["types"]
    horror_max = D["constants.json"]["sanity"]["drains"]["horror_sight"]["rating_max"]
    for e in enemies.values():
        if e["horror_rating"] > horror_max:
            ctx.err("enemies.json " + e["id"], "horror_rating %s above constants rating_max %s" % (e["horror_rating"], horror_max))
        for a in e["attacks"]:
            if a.get("ailment") and not ail[a["ailment"]]["enemies_can_inflict"]:
                ctx.err("enemies.json " + e["id"], "attack %s inflicts %s, which enemies cannot inflict in Act I (D30)" % (a["id"], a["ailment"]))
            if a.get("ailment") and ail[a["ailment"]]["model"] == "chance" and not a.get("ailment_chance_pct"):
                ctx.err("enemies.json " + e["id"], "attack %s inflicts %s (flat-chance model) without ailment_chance_pct" % (a["id"], a["ailment"]))
            tags = set(a["tags"])
            if len(tags & {"attack", "spell"}) != 1 or not tags & {"melee", "projectile", "area"}:
                ctx.err("enemies.json " + e["id"], "attack %s tags need exactly one of attack/spell and at least one of melee/projectile/area" % a["id"])
    for e in enemies.values():
        for zid in e["zones"]:
            z = zones.get(zid)
            if z and e["tier"] in ("regular",) and e["id"] not in z["enemy_pool"]:
                ctx.warn("enemies.json " + e["id"], "lists zone %s but is not in its enemy_pool" % zid)
        if e["tier"] == "unseen" and "unseen_min_threshold" not in e:
            ctx.err("enemies.json " + e["id"], "unseen enemy needs unseen_min_threshold")
        if e["tier"] in ("elite", "mini_boss", "boss") and not e.get("monster_level"):
            ctx.err("enemies.json " + e["id"], "fixed encounter needs monster_level")
        aids = [a["id"] for a in e["attacks"]]
        phases = {p["id"] for p in e.get("phases", [])} | {"both"}
        for a in e["attacks"]:
            if "phase" in a and a["phase"] not in phases:
                ctx.err("enemies.json " + e["id"], "attack %s phase %s undefined" % (a["id"], a["phase"]))
        if e.get("tier") != "unique_named" and not aids:
            ctx.err("enemies.json " + e["id"], "no attacks")
        check_enemy_ai(ctx, e, enemies, phases)
    for t in D["loot_tables.json"]["tables"]:
        if t["kind"] == "encounter":
            e = enemies.get(t.get("source_enemy"))
            if not e or e.get("loot_table") != t["id"]:
                ctx.err("loot_tables.json " + t["id"], "source_enemy does not point back to this table")
        if t["kind"] == "monster" and "monster_rarity" not in t:
            ctx.err("loot_tables.json " + t["id"], "monster table needs monster_rarity")
        g = sum(x["count"] for x in t["guaranteed"])
        if g > t["item_pulls"] + 3:
            ctx.warn("loot_tables.json " + t["id"], "many guaranteed items vs pulls")
    lore = by_id(D["lore_pickups.json"]["pickups"])
    slots = {}
    for z in zones.values():
        for l in z["lore"]:
            slots[l["id"]] = (z["id"], l["lore_id"])
            if l["lore_id"] and l["lore_id"] in lore and lore[l["lore_id"]]["zone"] != z["id"]:
                ctx.err("zones.json " + z["id"] + " " + l["id"], "lore %s belongs to zone %s" % (l["lore_id"], lore[l["lore_id"]]["zone"]))
    for p in lore.values():
        if p["placement"] == "slot":
            if not p["slot"] or slots.get(p["slot"], (None, None))[1] != p["id"]:
                ctx.err("lore_pickups.json " + p["id"], "slot %s does not hold this pickup" % p["slot"])
        elif p["placement"] == "unplaced":
            ctx.warn("lore_pickups.json " + p["id"], "not placed in any zone yet")
    spare = {l["id"] for z in zones.values() for l in z["lore"] if l.get("spare")}
    for sid, (zid, lid) in slots.items():
        if lid is None and sid in spare:
            ctx.info("zones.json " + zid + " " + sid, "spare lore slot (intentionally empty)")
        elif lid is None:
            ctx.warn("zones.json " + zid + " " + sid, "lore slot has no pickup")
        elif sid in spare:
            ctx.err("zones.json " + zid + " " + sid, "slot marked spare but holds %s" % lid)


def check_quests_dialogue(D, ctx):
    quests = by_id(D["quests.json"]["quests"])
    for q in quests.values():
        for r in q["requires_complete"] + q["requires_active"]:
            if r == q["id"]:
                ctx.err("quests.json " + q["id"], "requires itself")
    passive = sum(q["rewards"]["passive_points"] for q in quests.values())
    p = D["progression.json"]["passive_points"]
    if passive != p["from_quests"]:
        ctx.err("quests.json", "quests grant %d passive points, progression says %d" % (passive, p["from_quests"]))
    cap = D["progression.json"]["level_cap_slice"]
    if (cap - 1) * p["per_level_after_1"] + p["from_quests"] != p["total_at_slice_cap"] or \
            p["total_at_slice_cap"] != D["constellation.json"]["points_available_in_slice"]:
        ctx.err("progression.json passive_points", "does not add up to constellation points_available_in_slice")
    obj_owner = {o["id"]: q["id"] for q in quests.values() for o in q["objectives"]}
    target_types = {"kill": ("enemy",), "reach": ("zone", "submap", "quest_marker"), "pick_up": ("quest_item",), "talk": ("npc",),
                    "flag": ("flag",), "read_lore": ("lore",), "light_haven": ("haven",), "turn_in": ("npc",)}
    for q in quests.values():
        for o in q["objectives"]:
            loc = "quests.json " + o["id"]
            for rule in (o, o.get("alternative")):
                if not rule:
                    continue
                if not any(rule["target"] in ctx.ids.get(t, {}) for t in target_types[rule["type"]]):
                    ctx.err(loc, "%s target %s is not a %s" % (rule["type"], rule["target"], " or ".join(target_types[rule["type"]])))
                if rule.get("count", 1) != 1 and rule["type"] != "kill":
                    ctx.err(loc, "count is only meaningful for kill objectives")
    for z in D["zones.json"]["zones"]:
        for e in z["exits"]:
            u = e["unlock"]
            if u is not None and ("flag" in u) == ("quest" in u or "state" in u) or u and ("quest" in u) != ("state" in u):
                ctx.err("zones.json " + z["id"] + " exit to " + e["to"], "unlock needs exactly {flag} or {quest, state}")
    lines = {}
    for fn, data in D.items():
        if fn.startswith("dialogue/"):
            for l in data["lines"]:
                lines[l["id"]] = (fn, l)
    for lid, (fn, l) in lines.items():
        c = l["conditions"]
        loc = fn + " " + lid
        if ("quest" in c) != ("state" in c):
            ctx.err(loc, "conditions.quest and conditions.state must appear together")
        if "objective" in c and c["objective"] not in obj_owner:
            ctx.err(loc, "objective %s belongs to no quest" % c["objective"])
        if l["choices"] and l.get("next"):
            ctx.err(loc, "line has both choices and next")
        if l["end"] and (l["choices"] or l.get("next")):
            ctx.err(loc, "end line cannot continue")


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "Assets", "Data"))
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    data_dir = args.data
    ctx = Ctx()
    ss = SchemaSet(os.path.join(data_dir, "_schemas"))
    D = {}
    for dirpath, _, files in os.walk(data_dir):
        if "_schemas" in dirpath:
            continue
        for fn in sorted(files):
            if not fn.endswith(".json"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, fn), data_dir).replace(os.sep, "/")
            try:
                with open(os.path.join(dirpath, fn), encoding="utf-8") as f:
                    D[rel] = json.load(f)
            except (ValueError, OSError) as e:
                ctx.err(rel, "cannot parse: %s" % e)
    D = dict(sorted(D.items()))
    for rel, data in D.items():
        sname = "dialogue_scene.schema.json" if rel.startswith("dialogue/") else rel.replace(".json", ".schema.json")
        if sname not in ss.schemas:
            ctx.err(rel, "no schema %s" % sname)
            continue
        validate(data, ss.schemas[sname], rel, ctx, ss, sname)
    required = ["stats.json", "constants.json", "progression.json", "classes.json", "constellation.json", "rites.json", "glyphs.json",
                "item_bases.json", "affixes.json", "uniques.json", "reagents.json", "tonics.json", "loot_tables.json", "vendors.json",
                "monster_mods.json", "enemies.json", "zones.json", "npcs.json", "quests.json", "lore_pickups.json", "name_lists.json",
                "keybinds.json", "sounds.json"]
    for r in required:
        if r not in D:
            ctx.err(r, "required file missing")
    if ctx.errors and any(r not in D for r in required):
        return report(ctx, D, args)

    # derived registries
    ctx.ids["item_tag"] = {t: "item_bases.json" for b in D["item_bases.json"]["bases"] for t in b["tags"]}
    ctx.ids["special_speaker"] = {s: "npcs.json" for s in D["npcs.json"]["special_speakers"]}
    ctx.ids["unlock_feature"] = {"stash": "builtin"}
    ctx.ids["any"] = {"any": "builtin"}
    for types, v, loc in ctx.refs:
        if not any(v in ctx.ids.get(t, {}) for t in types):
            ctx.err(loc, "unresolved reference %r (expected %s)" % (v, " or ".join(types)))

    stats = by_id(D["stats.json"]["stats"])
    used = set()
    for fn, data in D.items():
        if fn == "stats.json":
            continue
        for path, o in walk(data):
            if isinstance(o, dict) and isinstance(o.get("stat"), str):
                used.add(o["stat"])
                st = stats.get(o["stat"])
                if st and st["scope"] == "skill_local":
                    ctx.err(fn + path, "skill-local stat %s used as a character modifier" % o["stat"])
                if st and "min" in o and st["integer"] and any(isinstance(o[k], float) and not o[k].is_integer() for k in ("min", "max")):
                    ctx.err(fn + path, "stat %s is integer but rolls a fraction" % o["stat"])
            if isinstance(o, dict) and isinstance(o.get("op"), str):
                used.add(o["op"])
        for path, o in walk(data):
            if path.endswith("modifier_stats") and isinstance(o, list):
                used |= set(o)
    unused = sorted(set(stats) - used)

    for chk in (check_constellation, check_numbers, check_affixes, check_classes_items, check_rites, check_zones, lambda D, ctx: check_sounds(D, ctx, ROOT), lambda D, ctx: check_anims(D, ctx, ROOT), check_quests_dialogue):
        try:
            chk(D, ctx)
        except (KeyError, TypeError, ValueError) as e:
            ctx.err(chk.__name__, "check crashed on malformed data: %r" % e)
    return report(ctx, D, args, unused)


def check_sounds(D, ctx, root):
    """Everything that makes a sound has one, and every sound has its clips (tools/audio/synth.py)."""
    d = D["sounds.json"]
    groups = {g["id"] for g in d["mix"]["groups"]}
    for e in d["events"]:
        loc = "sounds.json " + e["id"]
        if e["group"] not in groups:
            ctx.err(loc, "unknown group %r" % e["group"])
        for i in range(1, e["variants"] + 1):
            clip = os.path.join(root, "Assets", "Audio", e["group"], "%s_%02d.ogg" % (e["id"], i))
            if not os.path.exists(clip):
                ctx.err(loc, "no clip %s; run tools/audio/synth.py" % os.path.basename(clip))
    for x in d["mix"]["duck"]:
        if x["group"] not in groups or (x["by"] not in groups and x["by"] != "loot_unique"):
            ctx.err("sounds.json duck", "unknown group in %r" % x)
    if len(d["music"]["layer_at"]) != len(d["music"]["combat"]) or len(d["music"]["combat"]) != len(d["music"]["boss"]):
        ctx.err("sounds.json music", "one layer_at per combat stem and per boss stem")
    if [r["at"] for r in d["sanity"]] != sorted((r["at"] for r in d["sanity"]), reverse=True):
        ctx.err("sounds.json sanity", "rows must fall")
    for name, key, want in (("rites", "rite", [r["id"] for r in D["rites.json"]["rites"]]),
                            ("zones", "zone", [z["id"] for z in D["zones.json"]["zones"]]),
                            ("enemies", "enemy", [e["id"] for e in D["enemies.json"]["enemies"]])):
        have = [r[key] for r in d[name]]
        for m in sorted(set(want) ^ set(have)):
            ctx.err("sounds.json " + name, "%s is missing or unknown" % m)
    attacks = {a["attack"] for e in d["enemies"] for a in e["attacks"]}
    for e in D["enemies.json"]["enemies"]:
        for a in e["attacks"]:
            if a["id"] not in attacks:
                ctx.err("sounds.json enemies", "no sounds for " + a["id"])


def report(ctx, D, args, unused=()):
    counts = {k: len(v) for k, v in sorted(ctx.ids.items())}
    print("validate_data: %d data files" % len(D))
    print("ids per type: " + ", ".join("%s=%d" % kv for kv in counts.items()))
    if unused:
        print("stats not referenced by data (info): %d" % len(unused))
    for i in ctx.infos:
        print("info: " + i)
    if ctx.warnings and not args.quiet:
        print("\nWARNINGS (%d):" % len(ctx.warnings))
        for w in ctx.warnings:
            print("  - " + w)
    if ctx.errors:
        print("\nERRORS (%d):" % len(ctx.errors))
        for e in ctx.errors[:400]:
            print("  - " + e)
        if len(ctx.errors) > 400:
            print("  ... %d more" % (len(ctx.errors) - 400))
        print("\nFAILED: %d errors, %d warnings" % (len(ctx.errors), len(ctx.warnings)))
        return 1
    print("\nOK: 0 errors, %d warnings" % len(ctx.warnings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
