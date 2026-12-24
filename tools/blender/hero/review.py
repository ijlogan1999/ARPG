"""blender -b -P review.py -- outprefix source(.npz|.blend) set[,set...]   Renders what every review has to look at.

sets: angles (8 round + above + below), clay, sil, wire, light (3 setups), close, game (the real game camera).
A .blend source must hold a collection "HERO"; everything in it is rendered as it is.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np, fig_render as fr
from mathutils import Vector

A = hl.args(); OUT, SRC, SETS = A[0], A[1], A[2].split(",")
C = Vector((0, 0, .94)); YAWS = [0, 45, 90, 135, 180, 225, 270, 315]
BARE = ("body", "lhand", "glove", "tendons", "armstitch", "nib", "Skin", "Arm", "Glove", "lcuff", "shirt", "pshirt")  # for the palms everything else steps aside
CLOSE = [("face", (0, -.04, 1.70), 0, 0, .34), ("face34", (0, -.03, 1.70), -48, 4, .36), ("face34b", (0, -.03, 1.70), 48, 4, .36), ("profile", (0, -.02, 1.70), -90, 0, .36),
         ("hand_r", (-.485, -.10, .955), -28, 6, .30), ("hand_r2", (-.485, -.10, .955), 100, 10, .30, BARE), ("hand_l", (.485, -.10, .955), 28, 6, .30), ("hand_l2", (.485, -.10, .955), -100, 10, .30, BARE),
         ("arm", (-.36, -.03, 1.17), -20, 5, .50), ("collar_f", (0, 0, 1.58), 0, -4, .62), ("collar_b", (0, .06, 1.62), 180, 8, .66), ("collar_s", (.05, .02, 1.60), 78, 12, .60),
         ("belt", (0, -.10, 1.12), 0, 4, .46), ("frog", (.22, -.06, 1.02), 40, 8, .50), ("book", (.27, -.02, .82), 100, 4, .56), ("strap", (-.10, -.04, 1.42), -14, 14, .50),
         ("boots", (0, -.03, .17), 0, 8, .56), ("boots_s", (0, -.02, .17), 75, 6, .56), ("hem", (.05, .02, .38), 160, 6, .66), ("lacing", (0, .12, 1.28), 180, 4, .56)]


def cam(c, w, yaw, pitch, fov=22, only=None):
    d = w / (2 * math.tan(math.radians(fov / 2))); hl.orbit(Vector(c), d, yaw, pitch, fov)
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = bool(only) and not o.name.startswith(only)


def source(mode):
    hl.reset()
    if SRC.endswith(".blend"):
        with bpy.data.libraries.load(SRC) as (a, b): b.collections = ["HERO"]
        bpy.context.scene.collection.children.link(b.collections[0]); own = [m for m in bpy.data.materials if m.node_tree and "CLAY" in m.node_tree.nodes]
        if mode == "clay" and own:  # the fine model shows its baked relief in plain clay; hair and eyes stay what they are
            for m in own: m.node_tree.nodes["CLAY"].outputs[0].default_value = 1
            return
        if mode != "color":
            m = MAT[mode]()
            for o in list(b.collections[0].objects):
                if o.type == "MESH":
                    if not o.material_slots: o.data.materials.append(m)
                    for s in o.material_slots: s.link = "OBJECT"; s.material = m
    else:
        fr.CLAY = MAT["clay"](); fr.SIL = MAT["sil"](); fr.load(SRC, "clay" if mode == "wire" else mode)
        if mode == "wire":
            m = MAT["wire"]()
            for o in bpy.data.objects:
                if o.type == "MESH": o.data.materials.clear(); o.data.materials.append(m)


def flat(col):
    m = bpy.data.materials.new("flat"); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1)
    n.links.new(e.outputs[0], n.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m


def wire():
    m = hl.principled("wire", (.50, .50, .52), .7); n = m.node_tree; w = n.nodes.new("ShaderNodeWireframe"); w.use_pixel_size = True; w.inputs[0].default_value = .9
    x = n.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (.55, .55, .57, 1); x.inputs[7].default_value = (.02, .03, .06, 1)
    n.links.new(w.outputs[0], x.inputs[0]); n.links.new(x.outputs[2], n.nodes["Principled BSDF"].inputs["Base Color"]); return m


MAT = dict(clay=lambda: hl.principled("clay", (.42, .40, .38), .55), sil=lambda: flat((0, 0, 0)), wire=wire)


def shots(name, L, cols, res, samples=24, fov=22):
    ps = []
    s = hl.gpu(samples, res, True, "Standard" if name == "sil" else "AgX")
    for i, (c, w, y, p, *q) in enumerate(L):
        cam(c, w, y, p, fov, *q); ps.append(hl.render(OUT + "_%s_%02d.png" % (name, i)))
    hl.sheet(ps, OUT + "_" + name + ".png", cols)
    for p in ps: os.remove(p)


def ground(col=(.055, .055, .06), rough=.38, size=14):
    o = hl.mesh("ground", [(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [(0, 1, 2, 3)], None, True, hl.principled("ground", col, rough)); return o


for S in SETS:
    if S == "angles":
        source("color"); hl.lights("neutral", C, 1.0); shots(S, [(C, 2.02, y, 4) for y in YAWS] + [((0, 0, .95), 1.75, 0, 82), ((0, 0, .95), 1.95, 0, -62)], 5, (590, 960))
    elif S == "clay":
        source("clay"); hl.lights("neutral", C, 1.0); shots(S, [(C, 2.02, y, 4) for y in (0, 45, 90, 180, 270, 315)], 6, (590, 960))
    elif S == "wire":
        source("wire"); hl.lights("neutral", C, 1.0); hl.world((.8, .8, .8), .8); shots(S, [(C, 2.02, y, 4) for y in (0, 180)] + [((0, 0, 1.60), .62, 0, 0), ((-.44, -.08, 1.03), .56, -28, 6)], 4, (900, 1600), 32)
    elif S == "sil":
        source("sil"); hl.world((.80, .78, .74), 1.0); shots(S, [(C, 2.02, y, 4) for y in YAWS] + [((0, 0, .85), 2.0, y, 50) for y in (45, 135, 225, 315)], 6, (470, 760), 8)
    elif S == "light":
        source("color"); g = ground(); ps = []; hl.gpu(48, (620, 1000))
        for k in ("neutral", "side", "mood"):
            hl.lights(k, C, 1.0)
            for y in (-25, 150): cam(C, 2.05, y, 6); ps.append(hl.render(OUT + "_light_%s_%d.png" % (k, y)))
        hl.sheet(ps, OUT + "_light.png", 6); [os.remove(p) for p in ps]
    elif S == "close":
        source("color"); hl.lights("neutral", Vector((0, 0, 1.2)), 1.0)
        for k in range(0, len(CLOSE), 8): shots("close%d" % (k // 8 + 1), [(q[1], q[4], q[2], q[3], *q[5:]) for q in CLOSE[k:k + 8]], 4, (720, 720), 48)
    elif S == "game":
        source("color"); ground((.045, .045, .05), .30, 40); hl.lights("mood", C, 1.9); hl.world((.05, .06, .075), 1.0); ps = []; hl.gpu(48, (480, 300)); s = bpy.context.scene
        for y in (45, 135, 225, 315):      # 1080 px high picture, fov 30, distance 17: she is about 150 px tall
            fov = 2 * math.degrees(math.atan(math.tan(math.radians(15)) * 300 / 1080)); hl.orbit(Vector((0, 0, .8)), 17, y, 50, fov); ps.append(hl.render(OUT + "_game_%d.png" % y))
        hl.sheet(ps, OUT + "_game.png", 2); [os.remove(p) for p in ps]
print("REVIEW done", SETS)
