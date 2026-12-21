"""Tiny JSON-Schema DSL used by the data builder (not shipped in the repo).

Every object is strict (additionalProperties false) unless free=True.
Custom keywords:
  x-id  : this string field is the id of an entity of the named id type (registry).
  x-ref : this string field must resolve to an id of the named id type(s) ("a|b" = any of).
"""
import copy

def _d(s, desc):
    if desc:
        s["description"] = desc
    return s

def Str(desc=None, enum=None, pattern=None, ref=None, idof=None, min_len=None):
    s = {"type": "string"}
    if enum is not None:
        s["enum"] = list(enum)
    if pattern:
        s["pattern"] = pattern
    if ref:
        s["x-ref"] = ref
    if idof:
        s["x-id"] = idof
        s.setdefault("pattern", "^[a-z0-9_]+$")
    if min_len is not None:
        s["minLength"] = min_len
    return _d(s, desc)

def Id(idtype, desc=None, prefix=None):
    s = Str(desc or f"Unique {idtype} id.", idof=idtype)
    if prefix:
        s["pattern"] = "^" + prefix + "[a-z0-9_]+$"
    return s

def Ref(idtype, desc=None, nullable=False):
    s = Str(desc, ref=idtype)
    if nullable:
        s["type"] = ["string", "null"]
    return s

def Num(desc=None, mn=None, mx=None, nullable=False, xmin=None):
    s = {"type": ["number", "null"] if nullable else "number"}
    if mn is not None:
        s["minimum"] = mn
    if mx is not None:
        s["maximum"] = mx
    if xmin is not None:
        s["exclusiveMinimum"] = xmin
    return _d(s, desc)

def Int(desc=None, mn=None, mx=None, nullable=False):
    s = {"type": ["integer", "null"] if nullable else "integer"}
    if mn is not None:
        s["minimum"] = mn
    if mx is not None:
        s["maximum"] = mx
    return _d(s, desc)

def Bool(desc=None):
    return _d({"type": "boolean"}, desc)

def Arr(item, desc=None, min_items=None, max_items=None, unique=False):
    s = {"type": "array", "items": item}
    if min_items is not None:
        s["minItems"] = min_items
    if max_items is not None:
        s["maxItems"] = max_items
    if unique:
        s["uniqueItems"] = True
    return _d(s, desc)

def Obj(props, req=None, opt=None, desc=None, free=False, nullable=False):
    """props: dict name->schema (all required unless listed in opt). req overrides."""
    s = {"type": ["object", "null"] if nullable else "object", "properties": props}
    if req is None:
        opt = set(opt or [])
        req = [k for k in props if k not in opt]
    s["required"] = list(req)
    s["additionalProperties"] = bool(free)
    return _d(s, desc)

def Free(desc=None):
    return _d({"type": "object", "additionalProperties": True,
               "x-free": True}, desc or "Free-form parameter object read by a named handler.")

def RefDef(name, desc=None):
    s = {"$ref": "#/definitions/" + name}
    return _d(s, desc)

def Nullable(s):
    s = copy.deepcopy(s)
    t = s.get("type")
    if isinstance(t, str):
        s["type"] = [t, "null"]
    elif isinstance(t, list) and "null" not in t:
        s["type"] = t + ["null"]
    return s

def opt_all(obj_schema, keep_required=("id",)):
    obj_schema["required"] = [k for k in obj_schema["required"] if k in keep_required]
    return obj_schema

# ---------------------------------------------------------------- inference
def infer(v, path=""):
    """Infer a strict schema from an example value (used for constants-style blobs)."""
    if isinstance(v, bool):
        return {"type": "boolean"}
    if isinstance(v, int):
        return {"type": "number"}
    if isinstance(v, float):
        return {"type": "number"}
    if isinstance(v, str):
        return {"type": "string"}
    if v is None:
        return {"type": "null"}
    if isinstance(v, list):
        if not v:
            return {"type": "array"}
        schemas = [infer(x, path + "[]") for x in v]
        merged = schemas[0]
        for s in schemas[1:]:
            merged = merge(merged, s)
        return {"type": "array", "items": merged}
    if isinstance(v, dict):
        return {"type": "object",
                "properties": {k: infer(x, path + "." + k) for k, x in v.items()},
                "required": list(v.keys()), "additionalProperties": False}
    raise TypeError(type(v))

def _types(s):
    t = s.get("type")
    return set(t) if isinstance(t, list) else {t}

def merge(a, b):
    if a == b:
        return a
    ta, tb = _types(a), _types(b)
    if ta == {"object"} and tb == {"object"}:
        props = dict(a["properties"])
        for k, s in b["properties"].items():
            props[k] = merge(props[k], s) if k in props else s
        req = [k for k in a["required"] if k in b["required"]]
        return {"type": "object", "properties": props, "required": req, "additionalProperties": False}
    if ta == {"array"} and tb == {"array"}:
        if "items" in a and "items" in b:
            return {"type": "array", "items": merge(a["items"], b["items"])}
        return a if "items" in a else b
    t = sorted((ta | tb) - {None})
    out = {"type": t if len(t) > 1 else t[0]}
    # keep object/array detail if one side has it
    for s in (a, b):
        if "properties" in s:
            out.update({k: s[k] for k in ("properties", "required", "additionalProperties")})
        if "items" in s:
            out["items"] = s["items"]
    return out
