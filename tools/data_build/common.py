import json, os, re, math, copy
from collections import OrderedDict
from dsl import *

REPO = "/home/claude/arpg"
DRAFTS = REPO + "/design/data_drafts"
OUT = REPO + "/Assets/Data"

def load(name):
    with open(os.path.join(DRAFTS, name + ".json"), encoding="utf-8") as f:
        return json.load(f)

MECH = load("mechanics"); CLS = load("classes"); CON = load("constellation"); SK = load("skills")
IT = load("items"); EN = load("enemies"); ZN = load("zones")

NOTES = []          # (area, text) lines for design/DATA_NOTES.md
def note(area, text):
    NOTES.append((area, text))

FILES = OrderedDict()    # relative path -> data
SCHEMAS = OrderedDict()  # schema name -> schema
DOCS = OrderedDict()     # schema name -> extra markdown notes

DAMAGE_TYPES = ["physical", "fire", "cold", "lightning", "eldritch"]
AILMENTS = ["bleed", "burn", "chill", "freeze", "shock", "dread"]
SANITY_STATES = ["lucid", "unsettled", "fractured", "mad", "breakdown"]
ITEM_RARITIES = ["common", "magic", "rare", "unique"]
MONSTER_RARITIES = ["normal", "magic", "rare", "unique", "boss"]
SLOTS = ["main_hand", "off_hand", "head", "body", "hands", "feet", "belt", "amulet", "ring_l", "ring_r", "charm"]
ATTRS = ["str", "dex", "int"]
CLASSES = ["occult_scholar", "gunfighter", "zealot"]
MOD_KINDS = ["flat", "increased", "more", "override"]

USED_STATS = {}  # stat -> first source

def use_stat(stat, src):
    USED_STATS.setdefault(stat, src)
    return stat

def mod(stat, value, kind="flat", src="?", per_level=None):
    """Normalise one modifier through REMAP. Returns list of mod dicts."""
    from b_stats import REMAP
    sign = 1
    if stat == "attack_cast_speed_pct":
        return mod("attack_speed_pct", value, kind, src) + mod("cast_speed_pct", value, kind, src)
    if stat in REMAP:
        cid, k2, sign = REMAP[stat]
        stat = cid
        if k2:
            kind = k2
    if isinstance(value, bool):
        value = 1 if value else 0
    m = {"stat": use_stat(stat, src), "kind": kind, "value": value * sign if sign != 1 else value}
    if per_level is not None:
        m["per_level"] = per_level
    return [m]

def rmod(stat, mn, mx, kind="flat", src="?", text=None):
    """Rolled modifier (min..max)."""
    from b_stats import REMAP
    if stat in REMAP:
        cid, k2, sign = REMAP[stat]
        stat = cid
        if k2:
            kind = k2
    m = {"stat": use_stat(stat, src), "kind": kind, "min": mn, "max": mx}
    if text is not None:
        m["text"] = text
    return m

def dict_to_mods(d, src, kind="flat"):
    out = []
    for k, v in d.items():
        out += mod(k, v, kind, src)
    return out

# ---- shared schema definitions (referenced from every schema via common.schema.json)
def common_defs():
    return {
        "mod": Obj({"stat": Ref("stat", "Stat id (stats.json)."),
                    "kind": Str("How the value combines (see stats.json modifier_kinds).", enum=MOD_KINDS),
                    "value": Num("Value. Percentages are whole numbers."),
                    "per_level": Num("Added per Rite level above 1 (Rite statuses only).")},
                   opt=["per_level"], desc="A fixed stat modifier."),
        "rolled_mod": Obj({"stat": Ref("stat", "Stat id (stats.json)."),
                           "kind": Str(enum=MOD_KINDS),
                           "min": Num("Minimum roll (inclusive)."), "max": Num("Maximum roll (inclusive)."),
                           "text": Str("Tooltip template; {0} = rolled value, {1} = second value of a min/max pair. Empty = merged into the previous line.")},
                          opt=["text"], desc="A stat modifier rolled between min and max when the item drops."),
        "damage_range": Obj({"type": Str(enum=DAMAGE_TYPES), "min": Num(mn=0), "max": Num(mn=0)}, desc="A damage roll of one type."),
        "range2": Arr(Num(), min_items=2, max_items=2, desc="[min, max] pair."),
        "vec2": Arr(Num(), min_items=2, max_items=2, desc="[x, z] metres."),
        "cell": Arr(Int(mn=0), min_items=2, max_items=2, desc="[col, row] map cell."),
        "grid": Obj({"w": Int(mn=1), "h": Int(mn=1)}, desc="Inventory footprint in cells."),
        "attributes": Obj({a: Int(mn=0) for a in ATTRS}, desc="Strength / Dexterity / Intellect."),
        "resistances": Obj({t: Num(mn=-100, mx=100) for t in DAMAGE_TYPES}, desc="Resistance % per damage type (negative = takes more)."),
        "effect": Obj({"effect_id": Ref("effect", "Handler id (effects registry in uniques.json)."),
                       "params": Free(), "text": Str("Tooltip text.")}, desc="A scripted effect handled by code."),
    }

def schema_file(name, title, root, defs=None, desc=None):
    s = {"$schema": "http://json-schema.org/draft-07/schema#", "$id": name + ".schema.json",
         "title": title}
    if desc:
        s["description"] = desc
    s.update(root)
    if defs:
        s["definitions"] = defs
    SCHEMAS[name] = s
    return s

C = lambda name: {"$ref": "common.schema.json#/definitions/" + name}

def round_to(x, n=5):
    return int(n * round(x / n))

MOD_ARRAY_KEYS = {"mods", "per_stack", "per_10_fervour", "status_mods", "base_mods", "stats_mods", "side_effect_mods", "substitute_mods"}

def patch(schema, repl=None):
    """Walk an inferred schema; replace known keys with reference schemas."""
    repl = dict(repl or {})
    def walk(s, depth=0):
        if not isinstance(s, dict):
            return s
        if s.get("type") == "object" or (isinstance(s.get("type"), list) and "object" in s["type"]):
            for k, v in list(s.get("properties", {}).items()):
                if k in repl and depth == 0:
                    s["properties"][k] = copy.deepcopy(repl[k])
                elif k in MOD_ARRAY_KEYS:
                    s["properties"][k] = Arr(C("mod"))
                else:
                    walk(v, depth + 1)
        if "items" in s:
            walk(s["items"], depth)
        return s
    return walk(copy.deepcopy(schema))

def infer_many(values):
    s = None
    for v in values:
        s = infer(v) if s is None else merge(s, infer(v))
    return s

def NEnum(values, desc=None):
    s = Str(desc, enum=list(values) + [None])
    s["type"] = ["string", "null"]
    return s
