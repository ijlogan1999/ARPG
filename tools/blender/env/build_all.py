"""
build_all.py - rebuild the whole environment kit for Project Drowned Star.

Usage (headless, from the repo root):
    /opt/bpyenv/bin/python tools/blender/env/build_all.py                 # textures + all FBX + manifest
    /opt/bpyenv/bin/python tools/blender/env/build_all.py --skip-textures
    /opt/bpyenv/bin/python tools/blender/env/build_all.py --families Town,Dock --skip-textures
    /opt/bpyenv/bin/python tools/blender/env/build_all.py --only EN_Harbor_Wall_Clapboard_Window --skip-textures
    /opt/bpyenv/bin/python tools/blender/env/build_all.py --previews       # also render docs/art_previews/env/*.png
(or `blender -b -P tools/blender/env/build_all.py -- <args>`)

Outputs:
    Assets/Art/Textures/Environment/T_<mat>_{BaseColor,Normal,MaskMap[,Height]}.png  (textures.py)
    Assets/Art/Environment/<Family>/<PieceId>.fbx   root empty <PieceId> with children
        <PieceId>_LOD0, _LOD1[, _LOD2] (Unity auto-creates the LODGroup) and socket_* empties
    Assets/Art/Environment/kit_manifest.json

Conventions:
    1 unit = 1 m. FBX: Y up, -Z forward, unit scale applied, space transform baked so the
    root and children import with identity rotation and scale 1 in Unity.
    The model's front / a wall's outer face looks Unity +Z (Blender -Y).
    Manifest bounds are in Unity coordinates (x right, y up, z forward) relative to the pivot.
    Deterministic: geometry depends only on piece ids and fixed seeds.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402

import common  # noqa: E402
from common import MeshBuilder, OUT_ENV, REPO, export_fbx, make_hull_lod, make_lod, reset_scene, tri_count  # noqa: E402
import kit  # noqa: E402

FAMILY_MODULES = ["fam_terrain", "fam_town", "fam_dock", "fam_fence", "fam_church", "fam_cave",
                  "fam_rail", "fam_props", "fam_props2", "fam_museum", "fam_statues", "fam_carpets", "fam_furniture"]


def load_families():
    import importlib
    for m in FAMILY_MODULES:
        if os.path.exists(os.path.join(HERE, m + ".py")):
            importlib.import_module(m)


def unity_bounds(obj):
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    # Blender (x, y, z) -> Unity (-x, z, -y)
    mn = [-max(xs), min(zs), -max(ys)]
    mx = [-min(xs), max(zs), -min(ys)]
    return [round(v, 3) for v in mn], [round(v, 3) for v in mx]


def build_piece(p):
    reset_scene()
    pid = p["id"]
    mb = MeshBuilder(pid)
    p["fn"](mb)
    own = getattr(mb, "lods", None)  # a piece may bring its finished meshes (trees.py)
    objs = own(pid, common.get_material) if own else [mb.to_object(pid + "_LOD0")]
    lod0 = objs[0]
    policy = [] if own else kit.LOD_POLICY[p["cls"]]
    for i, r in enumerate(policy[1:], start=1):
        name = f"{pid}_LOD{i}"
        objs.append(make_hull_lod(lod0, name) if r == "hull" else make_lod(lod0, name, r))
    root = bpy.data.objects.new(pid, None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        o.parent = root
    socks = []
    for sname, m in mb.sockets:
        e = bpy.data.objects.new(sname, None)
        e.empty_display_size = 0.2
        bpy.context.scene.collection.objects.link(e)
        e.parent = root
        e.matrix_world = m
        loc = m.to_translation()
        socks.append({"name": sname, "pos": [round(-loc.x, 3), round(loc.z, 3), round(-loc.y, 3)]})
    rel = f"Assets/Art/Environment/{p['family']}/{pid}.fbx"
    export_fbx(os.path.join(REPO, rel), [root] + objs + [bpy.data.objects[s["name"]] for s in socks])
    mn, mx = unity_bounds(lod0)
    entry = {
        "id": pid,
        "family": p["family"],
        "file": rel,
        "class": p["cls"],
        "grid_snap_m": p["snap"],
        "pivot": kit.PIVOTS.get(p["pivot"], p["pivot"]),
        "footprint_m": [round(mx[0] - mn[0], 2), round(mx[2] - mn[2], 2)],
        "height_m": round(mx[1] - mn[1], 2),
        "bounds_min": mn,
        "bounds_max": mx,
        "collider": "box (bounds)" if p["cls"] in ("module", "building", "tile") else "box or capsule (bounds)",
        "lods": [{"name": o.name, "tris": tri_count(o)} for o in objs],
        "materials": ["M_" + m for m in mb.mat_ids],
        "sockets": socks,
        "tags": p["tags"],
    }
    if p["note"]:
        entry["note"] = p["note"]
    return entry


def write_manifest(entries, built_ids):
    path = os.path.join(OUT_ENV, "kit_manifest.json")
    old = {}
    if os.path.exists(path):
        with open(path) as f:
            for e in json.load(f).get("pieces", []):
                old[e["id"]] = e
    for e in entries:
        old[e["id"]] = e
    valid = {p["id"] for p in kit.REGISTRY}
    pieces = [old[k] for k in sorted(old) if k in valid]
    mats = sorted({m for e in pieces for m in e["materials"]})
    mat_info = {}
    for m in mats:
        mid = m[2:]
        spec = common.MATS[mid]
        info = {"albedo_srgb": spec["col"], "roughness": spec.get("rough"), "metallic": spec.get("metal", 0.0)}
        if "emit" in spec:
            info["emissive"] = True
        if "alpha" in spec:
            info["transparent_alpha"] = spec["alpha"]
        if "cutout" in spec:
            info["cutout"] = spec["cutout"]
        ts = common.texture_set(mid)
        if ts:
            info["textures"] = ts
            info["tiling_m"] = common.TILE_M
        mat_info[m] = info
    doc = {
        "schema": "drowned_star.env_kit_manifest.v1",
        "generator": "tools/blender/env/build_all.py",
        "units": "metres; Unity coordinates (x right, y up, z forward); front/outer face looks +Z",
        "fbx": "Y up, -Z forward, unit scale applied, transforms baked; root empty + <id>_LOD0..n + socket_* empties",
        "uv": f"box-projected object space, 1 UV unit = {common.TILE_M} m (512 px/m with 1024 textures)",
        "storey_height_m": 4.0,
        "piece_count": len(pieces),
        "materials": mat_info,
        "pieces": pieces,
    }
    os.makedirs(OUT_ENV, exist_ok=True)
    with open(path, "w") as f:
        json.dump(doc, f, indent=1)
    return path


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-textures", action="store_true")
    ap.add_argument("--skip-export", action="store_true")
    ap.add_argument("--previews", action="store_true")
    a = ap.parse_args(argv)
    if not a.skip_textures:
        import textures
        textures.main([])
    load_families()
    fams = [f for f in a.families.split(",") if f]
    only = set(x for x in a.only.split(",") if x)
    todo = [p for p in kit.REGISTRY if (not fams or p["family"] in fams) and (not only or p["id"] in only)]
    entries = []
    if not a.skip_export:
        t0 = time.time()
        for p in todo:
            e = build_piece(p)
            entries.append(e)
            print(f"[env] {e['id']:48s} " + " / ".join(str(l["tris"]) for l in e["lods"]), flush=True)
        path = write_manifest(entries, {p["id"] for p in todo})
        print(f"[env] {len(entries)} pieces in {time.time() - t0:.1f}s -> {path}")
    if a.previews:
        import preview
        preview.render_all(fams or None)


if __name__ == "__main__":
    # FBX node UUIDs derive from Python string hashes: pin the hash seed (re-exec once) so
    # repeated builds produce the same bytes as far as the exporter allows.
    if os.environ.get("PYTHONHASHSEED") != "0" and os.path.basename(sys.executable).startswith("python"):
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(args)
