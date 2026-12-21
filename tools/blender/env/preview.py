"""
preview.py - small Cycles contact sheets of each kit family (docs/art_previews/env/).

    /opt/bpyenv/bin/python tools/blender/env/preview.py [Family ...] [--lod]

Camera matches the game: orthographic-ish view from yaw 45 deg, pitch 50 deg, so scale and
silhouette read as they will in play. Every sheet has a 1.8 m reference human box (orange)
at the front-left. Kept light: 640 px wide, 32 samples, 2 threads (no OIDN in this build).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import common  # noqa: E402
from common import MeshBuilder, REPO, make_lod, reset_scene  # noqa: E402
import kit  # noqa: E402

OUT = os.path.join(REPO, "docs", "art_previews", "env")


def _mat(name, hexcol, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = common.hex_rgba(hexcol)
    b.inputs["Roughness"].default_value = rough
    return m


def flag_backfaces():
    """Debug: paint back faces magenta in every material (Cycles has no backface culling)."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        out = nt.nodes.get("Material Output")
        src = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
        if src is None:
            continue
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1, 0, 1, 1)
        em.inputs["Strength"].default_value = 3
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])


def build_layout(pieces, lod=False, max_row=None, gap=1.0):
    objs = []
    for p in pieces:
        mb = MeshBuilder(p["id"])
        p["fn"](mb)
        ob = mb.to_object(p["id"])
        if lod:
            l1 = make_lod(ob, p["id"] + "_L1", kit.LOD_POLICY[p["cls"]][1] if isinstance(
                kit.LOD_POLICY[p["cls"]][1], float) else 0.5)
            objs.append((ob, l1))
        else:
            objs.append((ob,))
    # shelf packing along +X, rows going +Y (away from camera)
    dims = []
    for grp in objs:
        o = grp[0]
        xs = [v.co.x for v in o.data.vertices]
        ys = [v.co.y for v in o.data.vertices]
        dims.append((min(xs), max(xs), min(ys), max(ys)))
    total = sum((d[1] - d[0] + gap) * (d[3] - d[2] + gap) * len(g) for d, g in zip(dims, objs))
    max_row = max_row or max(12.0, math.sqrt(total) * 1.6)
    x = 0.0
    y = 0.0
    row_depth = 0.0
    for d, grp in zip(dims, objs):
        w = (d[1] - d[0]) * len(grp) + gap * (len(grp) - 1)
        if x > 0 and x + w > max_row:
            x = 0.0
            y += row_depth + gap * 1.5
            row_depth = 0.0
        for i, o in enumerate(grp):
            o.location = (x - d[0] + i * (d[1] - d[0] + gap), y - d[2], 0)
        x += w + gap * 1.5
        row_depth = max(row_depth, d[3] - d[2])
    return [o for g in objs for o in g]


def setup_render(objs, path, res=(640, 420), samples=32):
    sc = bpy.context.scene
    # reference human: 1.8 m box at the front-left
    bpy.context.view_layer.update()
    allp = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    mins = Vector((min(p.x for p in allp), min(p.y for p in allp), 0))
    hb = MeshBuilder("ref_human")
    hb.box((0, 0, 0.9), (0.5, 0.3, 1.8), "greybox")
    hum = hb.to_object("REF_Human_1.8m")
    hum.data.materials[0] = _mat("REF", "#D8602A", 0.5)
    hum.location = (mins.x - 1.0, mins.y - 0.8, 0)
    allobjs = objs + [hum]
    # ground
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.02))
    g = bpy.context.active_object
    g.data.materials.append(_mat("ground", "#3C3D3A", 0.8))
    # camera from the game angle (front-left, 50 deg down)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    yaw, pitch = math.radians(-30), math.radians(50)
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    pts = []
    for o in allobjs:
        for v in o.data.vertices:
            pts.append(o.matrix_world @ v.co)
    c = sum(pts, Vector()) / len(pts)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (lo + hi) * 0.5
    cam.location = c + d * 200
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    cs = [inv @ p for p in pts]
    w = max(p.x for p in cs) - min(p.x for p in cs)
    h = max(p.y for p in cs) - min(p.y for p in cs)
    cx = (max(p.x for p in cs) + min(p.x for p in cs)) * 0.5
    cy = (max(p.y for p in cs) + min(p.y for p in cs)) * 0.5
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    aspect = res[0] / res[1]
    cam.data.ortho_scale = max(w, h * aspect) * 1.06
    cam.data.clip_end = 1000
    sc.camera = cam
    # light
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.2
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-60))
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.32, 0.36, 0.42, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filter_size = 1.8
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print("[preview]", path, flush=True)


BACKFACES = False


def render_set(name, pieces, lod=False, res=(640, 420), max_row=None):
    reset_scene()
    objs = build_layout(pieces, lod=lod, max_row=max_row)
    if BACKFACES:
        flag_backfaces()
        name = "debug_backfaces_" + name
    setup_render(objs, os.path.join(OUT, name + ".png"), res=res)


VIGNETTE = [  # (piece id, x, y, rot_z) - a small harbour street to judge relative scale
    *[("EN_Terrain_Ground_Cobble_4x4", x * 4.0, y * 4.0, 0) for x in range(-2, 3) for y in range(-1, 1)],
    *[("EN_Terrain_Curb_Granite_4m", x * 4.0, 2.0, 180) for x in range(-2, 3)],
    *[("EN_Terrain_Ground_Mud_4x4", x * 4.0, -8.0, 0) for x in range(-2, 3)],
    ("EN_Harbor_Building_House_2Storey", -4.0, 8.4, 0),
    ("EN_Harbor_Building_Shop_2Storey", 7.0, 8.4, 0),
    ("PR_GasLampPost", -6.0, 1.4, 0), ("PR_GasLampPost", 6.0, 1.4, 0),
    ("PR_ModelT", 1.5, -1.0, 90),
    ("PR_Barrel", 3.3, 2.9, 0), ("PR_Barrel", 3.9, 3.2, 0), ("PR_Crate_1m", 4.6, 2.8, 10),
    ("PR_FireHydrant", -2.5, 2.8, 0), ("PR_HitchingPost", -8.5, 2.8, 0),
    ("EN_Harbor_Fence_Picket_4m", -8.0, -6.2, 0), ("EN_Harbor_Fence_Picket_4m", -4.0, -6.2, 0),
    ("PR_Crate_Stack", 8.0, -6.0, 0), ("PR_Bollard", 9.5, -4.0, 0),
]


def vignette():
    import math as _m
    reset_scene()
    reg = {p["id"]: p for p in kit.REGISTRY}
    objs = []
    cache = {}
    for i, (pid, x, y, rz) in enumerate(VIGNETTE):
        if pid not in cache:
            mb = MeshBuilder(pid)
            reg[pid]["fn"](mb)
            cache[pid] = mb.to_object(pid)
            ob = cache[pid]
        else:
            ob = cache[pid].copy()
            bpy.context.scene.collection.objects.link(ob)
        ob.location = (x, y, 0)
        ob.rotation_euler = (0, 0, _m.radians(rz))
        objs.append(ob)
    bpy.context.view_layer.update()
    setup_render(objs, os.path.join(OUT, "vignette_harbour_street.png"), res=(640, 420), samples=48)


def load():
    import build_all
    build_all.load_families()


SHEETS = None


def sheets():
    """(sheet name, piece filter) - several sheets per family where it is large."""
    R = kit.REGISTRY
    fam = lambda f: [p for p in R if p["family"] == f]
    out = []
    for f in sorted({p["family"] for p in R}):
        ps = fam(f)
        if f == "Town":
            walls = [p for p in ps if any(k in p["id"] for k in ("_Wall_", "_Foundation", "_Trim_"))]
            blds = [p for p in ps if "_Building_" in p["id"]]
            out.append(("town_walls", walls))
            out.append(("town_roofs_floors", [p for p in ps if p not in walls and p not in blds]))
            out.append(("town_buildings", blds))
        elif f == "Props":
            n = len(ps)
            half = (n + 1) // 2
            out.append(("props_a", ps[:half]))
            out.append(("props_b", ps[half:]))
        else:
            out.append((f.lower(), ps))
    return [(n, p) for n, p in out if p]


def render_all(fams=None, lod=True):
    load()
    for name, ps in sheets():
        if fams and not any(p["family"] in fams for p in ps):
            continue
        render_set(name, ps)
    if lod and not fams:
        pick = [p for p in kit.REGISTRY if p["id"] in (
            "PR_GasLampPost", "PR_Barrel", "PR_ModelT", "EN_Harbor_Wall_Clapboard_Window", "EN_Terrain_Rock_Medium_4m",
            "PR_Rowboat")]
        render_set("lod0_vs_lod1", pick, lod=True)
        vignette()


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--" in args:
        args = args[args.index("--") + 1:]
    load()
    want = [a for a in args if not a.startswith("--")]
    BACKFACES = "--backfaces" in args
    for name, ps in sheets():
        if want and name not in want:
            continue
        render_set(name, ps)
    if "--vignette" in args:
        vignette()
    if "--lod" in args:
        pick = [p for p in kit.REGISTRY if p["id"] in (
            "PR_GasLampPost", "PR_Barrel", "PR_ModelT", "EN_Harbor_Wall_Clapboard_Window", "EN_Terrain_Rock_Medium_4m",
            "PR_Rowboat")]
        render_set("lod0_vs_lod1", pick, lod=True)
