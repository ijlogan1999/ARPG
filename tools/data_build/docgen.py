from common import *

FILE_SCHEMA = None

def type_str(s):
    if "$ref" in s:
        return "`" + s["$ref"].split("/")[-1] + "`"
    t = s.get("type", "any")
    if isinstance(t, list):
        t = " or ".join(t)
    if t == "array" and "items" in s:
        return "array of " + type_str(s["items"])
    return t

def constraints(s):
    c = []
    if "enum" in s:
        e = s["enum"]
        c.append("one of: " + ", ".join("`%s`" % x for x in e) if len(e) <= 14 else "enum (%d values, see schema)" % len(e))
    for k, lab in (("minimum", ">="), ("maximum", "<="), ("exclusiveMinimum", ">")):
        if k in s:
            c.append("%s %s" % (lab, s[k]))
    if "pattern" in s:
        c.append("pattern `%s`" % s["pattern"])
    if "x-id" in s:
        c.append("**id** (%s)" % s["x-id"])
    if "x-ref" in s:
        c.append("**ref** -> %s" % " or ".join(s["x-ref"].split("|")))
    if s.get("x-free"):
        c.append("free-form object")
    if s.get("type") == "array":
        if "minItems" in s:
            c.append("min %d items" % s["minItems"])
        if "maxItems" in s:
            c.append("max %d items" % s["maxItems"])
        it = s.get("items", {})
        if "x-ref" in it:
            c.append("items **ref** -> %s" % " or ".join(it["x-ref"].split("|")))
        if "enum" in it:
            c.append("items one of: " + ", ".join("`%s`" % x for x in it["enum"][:14]))
    return "; ".join(c)

def rows(s, path, req, out, depth=0):
    if depth > 6:
        return
    out.append((path, type_str(s), "yes" if req else "no", constraints(s), s.get("description", "")))
    target = s.get("items") if s.get("type") == "array" else s
    if target and target.get("properties") and not s.get("x-free"):
        for k, v in target["properties"].items():
            p = path + ("[]." if s.get("type") == "array" else ".") + k
            rows(v, p, k in target.get("required", []), out, depth + 1)

def table(s, root):
    out = []
    for k, v in s.get("properties", {}).items():
        rows(v, k, k in s.get("required", []), out)
    lines = ["| Field | Type | Req | Constraints / refs | Notes |", "|---|---|---|---|---|"]
    for p, t, r, c, d in out:
        lines.append("| `%s` | %s | %s | %s | %s |" % (p, t, r, c.replace("|", "\\|"), d.replace("|", "\\|").replace("\n", " ")))
    return "\n".join(lines)

FILE_OF = {}

def write_docs(unused):
    L = []
    L.append("# DATA_SCHEMA — Project Drowned Star game data\n")
    L.append("Owner: Data agent. Source of truth for every JSON file under `Assets/Data/`. Machine-readable twins: `Assets/Data/_schemas/*.schema.json` "
             "(JSON Schema draft-07 subset). Run `python3 tools/validate_data.py` after any data edit; it must exit 0.\n")
    L.append("## 1. Conventions\n")
    L.append("""- Every file is UTF-8 JSON with a top-level object and a `version` integer (dialogue scenes use `id` + `lines`).
- Entities live in arrays of objects with a unique `id` (snake_case, `^[a-z0-9_]+$`, type prefixes as in CANON: `rite_`, `glyph_`, `affix_`, `base_`, `uniq_`, `enemy_`, `node_`, `quest_`, `obj_`, `line_`, `lore_`, `npc_`, `mod_`, `atk_`, `wp_`, `haven_`, `qitem_`, `status_`, `inscription_`).
- Numbers are plain numbers. Percentages are whole numbers in fields ending `_pct` (20 = 20%). Times in seconds (`_s`), distances in metres (`_m`), speeds in m/s (`_mps`).
- All objects are strict: unknown keys are errors. Optional fields may be absent; `null` is only allowed where the type says so.
- Polymorphism uses a string discriminator only: `behaviours[].type`, `signature.id`, reward `kind`, loot table `kind`, effect `effect_id`, insight `op`. Fields of the other variants are simply absent.
- **Dictionaries.** Objects keyed by a *closed* enum are allowed and deserialise to plain classes with fixed properties: damage type (`resistances`), attribute (`str/dex/int`), item rarity, monster rarity, sanity state, zone id in `progression.pack_rules`. Open-ended keys (stat ids, payload ids, levels) are always arrays of objects. The only free-form maps are `params` objects, each read by the handler named next to it (unique `effect_id`, insight `op`, monster-mod `effect`); deserialise them as `Dictionary<string, JsonElement>` / `JObject`.
- Formula strings (e.g. `xp_formula`) are documentation; the numbers next to them are authoritative.
- Custom schema keywords: `x-id` marks a field that defines an id of a type; `x-ref` marks a field that must resolve to an id of that type (`a|b` = either). The validator uses them for cross-reference checks.

### 1.1 Stat modifiers
`mod` = `{stat, kind, value[, per_level]}`; `rolled_mod` = `{stat, kind, min, max[, text]}`. `kind` is one of `flat`, `increased`, `more`, `override` (rules in `stats.json modifier_kinds`). Item tooltip `text` uses `{0}` for the roll and `{0}`/`{1}` for a min/max pair; an empty `text` merges into the previous line.

### 1.2 Id types and where they are defined
""")
    L.append("| Id type | Defined in |\n|---|---|")
    from collections import defaultdict
    defs = defaultdict(list)
    def walk(s, f, path):
        if not isinstance(s, dict):
            return
        if "x-id" in s:
            defs[s["x-id"]].append("`%s` %s" % (f, path))
        for k, v in s.get("properties", {}).items():
            walk(v, f, path + "." + k)
        if "items" in s:
            walk(s["items"], f, path + "[]")
    for name, s in SCHEMAS.items():
        walk(s, name + (".json" if name not in ("dialogue_scene",) else ""), "")
    for k in sorted(defs):
        L.append("| `%s` | %s |" % (k, ", ".join(defs[k])))
    L.append("| `special_speaker` | `player`, `narrator`, `whisper` (npcs.json `special_speakers`) |")
    L.append("| `item_tag` | union of `item_bases.json bases[].tags` |")
    L.append("| `unlock_feature` | `stash` |")
    L.append("| `any` | literal `any` in glyph allowed_tags |\n")
    L.append("## 2. Files\n")
    order = ["stats", "constants", "progression", "classes", "constellation", "rites", "glyphs", "item_bases", "affixes", "uniques",
             "reagents", "tonics", "loot_tables", "vendors", "monster_mods", "enemies", "zones", "npcs", "quests", "lore_pickups",
             "dialogue_scene", "name_lists", "keybinds", "common"]
    for name in order:
        s = SCHEMAS[name]
        fname = "dialogue/<scene_id>.json" if name == "dialogue_scene" else ("_schemas/common.schema.json" if name == "common" else name + ".json")
        L.append("### `%s` — %s\n" % (fname, s.get("title", "")))
        L.append("Schema: `_schemas/%s.schema.json`.%s\n" % (name, (" " + s["description"]) if s.get("description") else ""))
        if name in DOCS:
            L.append(DOCS[name] + "\n")
        if name == "common":
            for dn, d in s["definitions"].items():
                L.append("**`%s`** — %s\n" % (dn, d.get("description", "")))
                L.append(table(d, dn) + "\n")
            continue
        if name == "constants":
            L.append("Shape is inferred from the data and locked (every key required, no extras); see the schema file for the full tree. Top-level sections:\n")
            L.append(", ".join("`%s`" % k for k in s["properties"]) + "\n")
            continue
        L.append(table(s, name) + "\n")
    L.append("## 3. Validator checks (tools/validate_data.py)\n")
    L.append("""1. Every data file parses and matches its schema (types, required, no unknown keys, enums, ranges, patterns, array sizes).
2. Ids are unique per id type across all files (e.g. line ids across every dialogue scene).
3. Every `x-ref` resolves (stats, classes, nodes, rites, rite tags, glyph tags, bases, item classes, item tags, affixes, uniques, tonics, reagents, loot tables, enemies, zones, waypoints, pack templates, quests, objectives, flags, npcs, lines, lore, quest items, actions, effects, statuses).
4. Constellation: edges reference existing nodes, no self/duplicate edges, graph connected, every class start node reachable from the root, class `start_node` matches the node's `class_start`.
5. Numeric sanity: min <= max for every rolled mod and damage range, affix tiers ordered (tier 1 highest ilvl and values), weights > 0, level tables complete and increasing, XP table strictly increasing, zone level ranges ordered, fixed pack levels inside the zone range.
6. Rites: payload/behaviour refs resolve inside each Rite, glyph tags exist on at least one Rite, class rite pools match `class_id`, default slots unique per class.
7. Items: starting gear fits the slot, affix allowed tags exist on some base, unique bases exist, encounter pools reference uniques.
8. Dialogue: every `next` / choice target exists; quest+state conditions refer to real quests; speakers resolve.
9. Every stat in stats.json is either used somewhere or reported as unused (warning only).
""")
    if unused:
        L.append("Stats registered but not referenced by any data yet (fine; Mechanics/code use them): " + ", ".join("`%s`" % u for u in unused) + ".\n")
    with open(REPO + "/design/DATA_SCHEMA.md", "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    # DATA_NOTES
    N = ["# DATA_NOTES — data-normalisation decisions (for the Lead to fold into swarm/DECISIONS.md)\n",
         "Each line is a choice made while building `Assets/Data/` where the drafts conflicted or were incomplete and DECISIONS.md did not cover it.\n"]
    from collections import OrderedDict as OD
    by = OD()
    for a, t in NOTES:
        by.setdefault(a, []).append(t)
    i = 1
    for a, ts in by.items():
        N.append("## %s\n" % a.title())
        for t in ts:
            N.append("- DN%02d %s" % (i, t)); i += 1
        N.append("")
    with open(REPO + "/design/DATA_NOTES.md", "w", encoding="utf-8") as f:
        f.write("\n".join(N) + "\n")
