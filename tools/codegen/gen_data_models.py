#!/usr/bin/env python3
"""Generate C# data model classes for Assets/Data from Assets/Data/_schemas.

Usage (from the repo root):
    python3 tools/codegen/gen_data_models.py

Writes Assets/Scripts/Core/Data/Generated/*.g.cs. Never edit those files by hand:
change the schema (and DATA_SCHEMA.md), then re-run this script and `dotnet test`.

Mapping rules
- object with properties  -> sealed class, one property per key (PascalCase, [JsonProperty("key")]).
- required key            -> Required.Always (Required.AllowNull when the schema allows null).
- optional key            -> Required.DisallowNull; optional arrays default to an empty list.
- string/number/integer/boolean -> string/double/int/bool (nullable value types when optional or null-able).
- array                   -> List<T>.
- free-form object (x-free / additionalProperties true, no properties) -> JObject.
- $ref into common.schema.json -> hand-named shared classes (StatMod, RolledMod, DamageRange, Range2, ...).
- ["array","number"]      -> NumberList (a single number reads as a one-element list).
- ["number","string"]     -> NumberOrText. ["object","string"] -> ObjectOrText<T>.
- Strings keep their schema enum values as strings; the generated DataWalker checks enums, x-id and x-ref.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCHEMA_DIR = os.path.join(ROOT, "Assets", "Data", "_schemas")
OUT_DIR = os.path.join(ROOT, "Assets", "Scripts", "Core", "Data", "Generated")
NS = "DrownedStar.Core.Data"

# Root class per schema file.
ROOT_NAMES = {
    "dialogue_scene": "DialogueScene",
}
# Common definitions ($ref targets).
COMMON = {
    "mod": "StatMod",
    "rolled_mod": "RolledMod",
    "damage_range": "DamageRange",
    "range2": "Range2",
    "vec2": "Vec2",
    "cell": "Cell",
    "grid": "GridSize",
    "attributes": "AttributeSet",
    "resistances": "ResistanceSet",
    "effect": "EffectRef",
}
HANDWRITTEN = {"Range2", "Vec2", "Cell"}  # array-shaped, see Data/JsonTypes.cs

# Explicit class names for json paths (file stem + path). Everything else is derived.
NAME_OVERRIDES = {
    "item_bases.bases[]": "ItemBaseDef",
    "item_bases.item_classes[]": "ItemClassDef",
    "tonics.bases[]": "TonicBaseDef",
    "tonics.affixes[]": "TonicAffixDef",
    "uniques.effects[]": "UniqueEffectDef",
    "uniques.uniques[]": "UniqueDef",
    "uniques.unused_lore_names[]": "UnusedLoreName",
    "keybinds.actions[]": "KeybindActionDef",
    "sounds.events[]": "SoundEventDef",
    "sounds.enemies[]": "EnemySoundsDef",
    "sounds.zones[]": "ZoneSoundsDef",
    "sounds.rites[]": "RiteSoundsDef",
    "sounds.sanity[]": "SanityMixRow",
    "constellation.nodes[]": "ConstellationNodeDef",
    "constellation.edges[]": "ConstellationEdge",
    "loot_tables.tables[]": "LootTableDef",
    "monster_mods.mods[]": "MonsterModDef",
    "lore_pickups.pickups[]": "LorePickupDef",
    "progression.xp_table[]": "XpTableRow",
    "progression.monster_scaling[]": "MonsterScalingRow",
    "progression.monster_rarities[]": "MonsterRarityDef",
    "rites.rites[]": "RiteDef",
    "rites.statuses[]": "RiteStatusDef",
    "rites.insight_ops[]": "InsightOpDef",
    "rites.tags[]": "RiteTagDef",
    "glyphs.glyphs[]": "GlyphDef",
    "affixes.affixes[]": "AffixDef",
    "reagents.reagents[]": "ReagentDef",
    "vendors.vendors[]": "VendorDef",
    "enemies.enemies[]": "EnemyDef",
    "enemies.enemies[].attacks[]": "EnemyAttackDef",
    "zones.zones[]": "ZoneDef",
    "zones.pack_templates[]": "PackTemplateDef",
    "npcs.npcs[]": "NpcDef",
    "quests.quests[]": "QuestDef",
    "quests.flags[]": "QuestFlagDef",
    "quests.quest_items[]": "QuestItemDef",
    "classes.classes[]": "ClassDef",
    "stats.stats[]": "StatDef",
    "rites.rites[].level_table[]": "RiteLevelRow",
    "rites.rites[].level_table[].payloads[]": "RiteLevelPayload",
    "dialogue_scene.lines[]": "DialogueLine",
    "dialogue_scene.lines[].conditions": "DialogueConditions",
    "dialogue_scene.lines[].choices[]": "DialogueChoice",
}

SINGULAR = {
    "statuses": "status", "bases": "base", "aliases": "alias", "classes": "class", "lore": "lore",
    "stairs": "stair", "edges": "edge", "mods": "mod", "items": "item", "rarities": "rarity",
    "entries": "entry", "bosses": "boss", "choices": "choice", "phases": "phase", "pickups": "pickup",
    "affixes": "affix", "glyphs": "glyph", "reagents": "reagent", "words": "word", "tiers": "tier",
}

CS_KEYWORDS = {"class", "int", "string", "default", "base", "object", "event", "params", "operator"}


def pascal(s):
    parts = re.split(r"[^A-Za-z0-9]+", s)
    out = "".join(p[:1].upper() + p[1:] for p in parts if p)
    if not out or out[0].isdigit():
        out = "L" + out
    return out


def singular(s):
    if s in SINGULAR:
        return SINGULAR[s]
    if s.endswith("ies"):
        return s[:-3] + "y"
    if s.endswith("sses") or s.endswith("uses") or s.endswith("xes"):
        return s[:-2]
    if s.endswith("s") and not s.endswith("ss"):
        return s[:-1]
    return s


def stem_of(cls):
    for suf in ("File", "Def"):
        if cls.endswith(suf) and len(cls) > len(suf):
            return cls[: -len(suf)]
    return cls


def xml(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Gen:
    def __init__(self):
        self.classes = {}      # name -> dict(path, props, doc)
        self.order = []
        self.enums = {}        # tuple(values) -> field name
        self.file_of = {}      # class -> schema stem

    def enum_field(self, values):
        key = tuple(values)
        if key not in self.enums:
            self.enums[key] = "E%d" % len(self.enums)
        return self.enums[key]

    def add_class(self, name, path, schema, stem):
        if name in self.classes:
            if self.classes[name]["path"] != path:
                raise SystemExit("class name collision: %s for %s and %s (add a NAME_OVERRIDES entry)" % (name, path, self.classes[name]["path"]))
            return name
        entry = {"path": path, "props": [], "doc": schema.get("description") or schema.get("title")}
        self.classes[name] = entry
        self.order.append(name)
        self.file_of[name] = stem
        required = set(schema.get("required", []))
        for key, ps in schema.get("properties", {}).items():
            prop = pascal(key)
            if prop == name:
                prop += "Value"
            entry["props"].append(self.prop(name, key, prop, ps, key in required, path, stem))
        return name

    def child_name(self, parent, key, is_array, path, stem):
        if path in NAME_OVERRIDES:
            return NAME_OVERRIDES[path]
        part = pascal(singular(key) if is_array else key)
        return stem_of(parent) + part

    def type_of(self, parent, key, s, path, stem, is_array_item=False):
        """Returns (cs_type, kind, info). kind: scalar|enum|object|list|free|special"""
        if "$ref" in s:
            ref = s["$ref"].split("/")[-1]
            return COMMON[ref], "object" if COMMON[ref] not in HANDWRITTEN else "special", {}
        t = s.get("type")
        types = t if isinstance(t, list) else [t]
        nullable = "null" in types
        core = [x for x in types if x != "null"]
        info = {"nullable": nullable}
        if "x-id" in s:
            info["xid"] = s["x-id"]
        if "x-ref" in s:
            info["xref"] = s["x-ref"]
        if "enum" in s:
            info["enum"] = [v for v in s["enum"] if v is not None]
        if not core and t is not None:
            return "JToken", "free", info  # schema allows only null (placeholder fields)
        if len(core) == 1:
            c = core[0]
            if c == "string":
                return "string", "scalar", info
            if c == "number":
                return "double", "scalar", info
            if c == "integer":
                return "int", "scalar", info
            if c == "boolean":
                return "bool", "scalar", info
            if c == "object":
                if "properties" not in s:
                    return "JObject", "free", info
                name = self.child_name(parent, key, is_array_item, path, stem)
                self.add_class(name, path, s, stem)
                return name, "object", info
            if c == "array":
                items = s.get("items", {})
                it, ik, ii = self.type_of(parent, key, items, path + "[]", stem, True)
                info["item_kind"] = ik
                info["item_info"] = ii
                return "List<%s>" % it, "list", info
            if c is None and "properties" in s:
                name = self.child_name(parent, key, is_array_item, path, stem)
                self.add_class(name, path, s, stem)
                return name, "object", info
        if set(core) == {"array", "number"}:
            return "NumberList", "special", info
        if set(core) == {"number", "string"}:
            return "NumberOrText", "special", info
        if set(core) == {"object", "string"}:
            name = self.child_name(parent, key, False, path, stem)
            self.add_class(name, path, s, stem)
            return "ObjectOrText<%s>" % name, "objtext", dict(info, inner=name)
        raise SystemExit("unsupported schema type %r at %s" % (t, path))

    def prop(self, cls, key, prop, s, required, path, stem):
        cs, kind, info = self.type_of(cls, key, s, path + "." + key, stem)
        nullable = info.get("nullable", False)
        value_type = cs in ("double", "int", "bool")
        if value_type and (nullable or not required):
            cs += "?"
        if required:
            req = "Required.AllowNull" if nullable else "Required.Always"
        else:
            req = "Required.DisallowNull" if not nullable else "Required.Default"
        init = ""
        if kind == "list" and not required and not nullable:
            init = " = new %s();" % cs
        doc = s.get("description")
        return {"key": key, "prop": prop, "cs": cs, "kind": kind, "info": info, "req": req, "init": init,
                "doc": doc, "required": required}

    # ------------------------------------------------------------------ emit
    def emit_class(self, name):
        c = self.classes[name]
        lines = []
        doc = c["doc"] or ""
        summary = "Model for <c>%s</c>." % xml(c["path"].replace("dialogue_scene", "dialogue/*.json").split(".", 1)[0] + ".json" + (" " + c["path"].split(".", 1)[1] if "." in c["path"] else ""))
        if c["path"].startswith("common"):
            summary = "Shared data shape (<c>common.schema.json</c>)."
        if doc:
            summary += " " + xml(doc)
        lines.append("    /// <summary>%s</summary>" % summary)
        lines.append("    public sealed partial class %s" % name)
        lines.append("    {")
        for p in c["props"]:
            d = xml(p["doc"]) if p["doc"] else ("JSON key <c>%s</c>." % xml(p["key"]))
            extra = []
            if "xref" in p["info"]:
                extra.append("References a <c>%s</c> id." % xml(p["info"]["xref"]))
            if "xid" in p["info"]:
                extra.append("Defines a <c>%s</c> id." % xml(p["info"]["xid"]))
            if "enum" in p["info"]:
                extra.append("One of: %s." % ", ".join("<c>%s</c>" % xml(str(v)) for v in p["info"]["enum"]))
            ii = p["info"].get("item_info", {})
            if "xref" in ii:
                extra.append("Items reference <c>%s</c> ids." % xml(ii["xref"]))
            if "enum" in ii:
                extra.append("Items are one of: %s." % ", ".join("<c>%s</c>" % xml(str(v)) for v in ii["enum"]))
            if not p["required"]:
                extra.append("Optional.")
            lines.append("        /// <summary>%s</summary>" % " ".join([d] + extra))
            lines.append('        [JsonProperty("%s", Required = %s)]' % (p["key"], p["req"]))
            lines.append("        public %s %s { get; set; }%s" % (p["cs"], p["prop"], p["init"]))
            lines.append("")
        if lines[-1] == "":
            lines.pop()
        lines.append("    }")
        return "\n".join(lines)

    def emit_walk(self, name):
        c = self.classes[name]
        out = ["        internal static void Walk(%s o, string p, DataWalker w)" % name, "        {", "            if (o == null) return;"]
        keys = {pp["key"]: pp for pp in c["props"]}
        if "stat" in keys and "kind" in keys and keys["stat"]["cs"] == "string" and keys["kind"]["cs"] == "string":
            out.append("            w.StatModifier(o.Stat, o.Kind, p);")
        for p in c["props"]:
            k, prop, info = p["key"], p["prop"], p["info"]
            path = 'p + ".%s"' % k
            if p["kind"] == "scalar" and p["cs"].startswith("string"):
                if "xid" in info:
                    out.append('            w.DefineId("%s", o.%s, %s);' % (info["xid"], prop, path))
                if "xref" in info:
                    out.append('            w.Ref("%s", o.%s, %s);' % (info["xref"], prop, path))
                if "enum" in info:
                    out.append("            w.Enum(o.%s, %s, %s);" % (prop, self.enum_field(info["enum"]), path))
            elif p["kind"] == "object":
                out.append("            Walk(o.%s, %s, w);" % (prop, path))
            elif p["kind"] == "objtext":
                out.append("            if (o.%s != null && o.%s.Value != null) Walk(o.%s.Value, %s, w);" % (prop, prop, prop, path))
            elif p["kind"] == "list":
                ik, ii = info["item_kind"], info["item_info"]
                body = None
                if ik == "object":
                    body = 'Walk(o.%s[i], %s + "[" + i + "]", w);' % (prop, path)
                elif ik == "scalar":
                    parts = []
                    if "xref" in ii:
                        parts.append('w.Ref("%s", o.%s[i], %s + "[" + i + "]");' % (ii["xref"], prop, path))
                    if "enum" in ii:
                        parts.append('w.Enum(o.%s[i], %s, %s + "[" + i + "]");' % (prop, self.enum_field(ii["enum"]), path))
                    if "xid" in ii:
                        parts.append('w.DefineId("%s", o.%s[i], %s + "[" + i + "]");' % (ii["xid"], prop, path))
                    body = " ".join(parts) if parts else None
                if body:
                    out.append("            if (o.%s != null) for (int i = 0; i < o.%s.Count; i++) { %s }" % (prop, prop, body))
        out.append("        }")
        return "\n".join(out)


HEADER = """// <auto-generated>
// Generated by tools/codegen/gen_data_models.py from Assets/Data/_schemas/%s.
// Do not edit by hand: change the schema, then re-run the generator.
// </auto-generated>
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace %s
{
"""


def main():
    g = Gen()
    files = sorted(f for f in os.listdir(SCHEMA_DIR) if f.endswith(".schema.json"))
    roots = {}
    # common first
    common = json.load(open(os.path.join(SCHEMA_DIR, "common.schema.json"), encoding="utf-8"))
    for key, name in COMMON.items():
        if name in HANDWRITTEN:
            continue
        g.add_class(name, "common.definitions." + key, common["definitions"][key], "common")
    for fn in files:
        stem = fn[: -len(".schema.json")]
        if stem == "common":
            continue
        s = json.load(open(os.path.join(SCHEMA_DIR, fn), encoding="utf-8"))
        name = ROOT_NAMES.get(stem, pascal(stem) + "File")
        roots[stem] = name
        g.add_class(name, stem, s, stem)
    os.makedirs(OUT_DIR, exist_ok=True)
    for f in os.listdir(OUT_DIR):
        if f.endswith(".g.cs"):
            os.remove(os.path.join(OUT_DIR, f))
    by_file = {}
    for name in g.order:
        by_file.setdefault(g.file_of[name], []).append(name)
    for stem, names in by_file.items():
        body = "\n\n".join(g.emit_class(n) for n in names)
        with open(os.path.join(OUT_DIR, pascal(stem) + ".g.cs"), "w", encoding="utf-8", newline="\n") as f:
            f.write(HEADER % (stem + ".schema.json", NS) + body + "\n}\n")
    walks = "\n\n".join(g.emit_walk(n) for n in g.order)
    enums = "\n".join("        private static readonly string[] %s = { %s };" % (fld, ", ".join(json.dumps(v) for v in vals))
                      for vals, fld in g.enums.items())
    roots_cs = "\n".join('            { "%s", typeof(%s) },' % (stem, name) for stem, name in sorted(roots.items()))
    with open(os.path.join(OUT_DIR, "DataWalker.g.cs"), "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER % ("*", NS))
        f.write("""    /// <summary>Generated traversal of every data model: registers x-id definitions, x-ref references and enum checks with a <see cref="DataWalker"/>.</summary>
    internal static partial class DataModelWalk
    {
        /// <summary>Root model type for each schema file stem (e.g. <c>rites</c> -> <see cref="RitesFile"/>).</summary>
        internal static readonly Dictionary<string, System.Type> RootTypes = new Dictionary<string, System.Type>
        {
%s
        };

%s

%s
    }
}
""" % (roots_cs, enums, walks))
    print("generated %d classes into %s" % (len(g.order), os.path.relpath(OUT_DIR, ROOT)))
    for n in g.order:
        print("  ", n, "<-", g.classes[n]["path"])


if __name__ == "__main__":
    main()
