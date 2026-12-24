"""blender -b -P review.py -- outprefix source(.npz|.blend) set[,set...]   Renders what every review has to look at.

sets: angles (8 round + above + below), clay, sil, wire, light (3 setups), close, game (the real game camera); of a .blend also net (triangles close up) and grid (squares of 2 cm on the cloth).
RV_CLAY=1: everything that would be in colour comes in plain clay with the baked relief.
A .blend source must hold a collection "HERO"; everything in it is rendered as it is.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np, fig_render as fr
from mathutils import Vector

A = hl.args(); OUT, SRC, SETS = A[0], A[1], A[2].split(","); PLAIN = os.environ.get("RV_CLAY") == "1"
C = Vector((0, 0, .94)); YAWS = [0, 45, 90, 135, 180, 225, 270, 315]
BARE = .255  # for the palms the picture starts so many metres in front of the hand: what stands between is left out, sleeves and cuffs stay. What hangs on the belt is left out too
HUNG = ("pages", "leaf", "slips", "wrap", "whipping", "frog", "cuffbuttons", "bookchain", "swag", "sat", "Bound_Folio", "Tweed_Satchel")
CLOSE = [("face", (0, -.04, 1.70), 0, 0, .34), ("face34", (0, -.03, 1.70), -48, 4, .36), ("face34b", (0, -.03, 1.70), 48, 4, .36), ("profile", (0, -.02, 1.70), -90, 0, .36),
         ("hand_r", (-.485, -.10, .955), -28, 6, .30), ("hand_r2", (-.485, -.10, .955), 100, 10, .30, BARE), ("hand_l", (.485, -.10, .955), 28, 6, .30), ("hand_l2", (.485, -.10, .955), -100, 10, .30, BARE),
         ("arm", (-.36, -.03, 1.17), -20, 5, .50), ("collar_f", (0, 0, 1.58), 0, -4, .62), ("collar_b", (0, .06, 1.62), 180, 8, .66), ("collar_s", (.05, .02, 1.60), 78, 12, .60),
         ("belt", (0, -.10, 1.12), 0, 4, .46), ("frog", (.22, -.06, 1.02), 40, 8, .50), ("book", (.27, -.02, .82), 100, 4, .56), ("strap", (-.10, -.04, 1.42), -14, 14, .50),
         ("boots", (0, -.03, .17), 0, 8, .56), ("boots_s", (0, -.02, .17), 75, 6, .56), ("hem", (.05, .02, .38), 160, 6, .66), ("lacing", (0, .12, 1.28), 180, 4, .56),
         ("holes", (-.385, -.04, 1.10), 10, 0, .13), ("holes_up", (-.375, -.04, 1.11), -12, 35, .16), ("wrist_l", (.425, -.04, 1.045), 60, 8, .26), ("crown", (0, -.02, 1.79), 90, 6, .30)]


WEAR = [("shirt_f", (0, -.08, 1.40), 0, 2, .56), ("shirt_b", (0, .10, 1.36), 180, 4, .62), ("waist", (0, -.10, 1.10), -14, 4, .50), ("seat", (0, .10, .97), 180, 4, .56),
        ("cuff", (.42, -.04, 1.08), 40, 4, .30), ("sleeve_r", (-.23, 0, 1.36), -50, 5, .44), ("shoes", (0, -.03, .17), 20, 8, .56), ("shoes_b", (0, .02, .17), -110, 6, .56)]  # the plain clothes under everything

# every cloth from so near that its threads can be counted: point, yaw, pitch, width
MACRO = dict(low_a=[((.165, -.01, 1.535), 25, 38, .17), ((.05, -.15, 1.34), 0, 4, .17), ((.318, .064, 1.240), 125, 4, .19), ((-.05, .13, 1.03), 180, 4, .24), ((-.105, -.05, 1.50), -25, 32, .17), ((-.315, -.01, 1.245), -38, 4, .17), ((-.365, -.04, 1.115), -52, 0, .17), ((-.49, -.10, .945), -62, 8, .19)],
             low_tweed=[((-.17, -.02, 1.47), -50, 25, .19), ((.30, .00, 1.27), 62, 4, .19), ((.415, -.04, 1.095), 60, 8, .17), ((.085, -.03, 1.545), 18, 36, .17), ((0, -.14, 1.40), 0, 4, .17), ((.13, -.14, .96), 20, 4, .22), ((.315, .07, 1.235), 145, 4, .19), ((-.25, -.05, .92), -40, 10, .24)],
             low_under=[((.07, -.12, 1.40), 6, 4, .17), ((.42, -.05, 1.065), 40, 4, .15), ((.04, -.05, 1.545), 24, 8, .16), ((-.245, -.01, 1.33), -50, 5, .19), ((.10, -.05, .57), 8, 4, .19), ((-.06, .12, .95), 180, 4, .22), ((.045, .12, 1.36), 180, 4, .18), ((.12, -.03, .13), 35, 10, .24)])


def cam(c, w, yaw, pitch, fov=22, only=None):
    d = w / (2 * math.tan(math.radians(fov / 2))); hl.orbit(Vector(c), d, yaw, pitch, fov); bpy.context.scene.camera.data.clip_start = d - only if isinstance(only, float) else .01
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = isinstance(only, float) and o.name.startswith(HUNG) or isinstance(only, tuple) and not o.name.startswith(only)


def source(mode):
    hl.reset(); mode = "clay" if PLAIN and mode == "color" else mode
    if SRC.endswith(".blend"):
        with bpy.data.libraries.load(SRC) as (a, b): b.collections = ["HERO"]
        bpy.context.scene.collection.children.link(b.collections[0]); own = [m for m in bpy.data.materials if m.node_tree and "CLAY" in m.node_tree.nodes]
        if mode == "clay" and own:  # the fine model shows its baked relief in plain clay; hair and eyes stay what they are
            for m in own: m.node_tree.nodes["CLAY"].outputs[0].default_value = 1
            return
        if mode == "sil":  # cards of hair are cut out by their picture, the wet film of the eyes does not count
            h = cutout(os.path.join(hl.WORK, "hair", "tex", "T_Hair_BaseColor.png"))
            for o in list(b.collections[0].objects):
                if o.name.startswith(("Hair_Hair", "Hair_Brows", "Hair_Lashes")): o.data.materials.clear(); o.data.materials.append(h); o["cut"] = 1
        if mode != "color":
            m = MAT[mode]()
            for o in list(b.collections[0].objects):
                if o.type == "MESH" and "cut" not in o:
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


def cutout(path):
    m = bpy.data.materials.new("cutout"); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (0, 0, 0, 1); t = n.nodes.new("ShaderNodeBsdfTransparent"); x = n.nodes.new("ShaderNodeMixShader"); i = n.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(path, check_existing=True); i.image.alpha_mode = "CHANNEL_PACKED"
    n.links.new(i.outputs[1], x.inputs[0]); n.links.new(t.outputs[0], x.inputs[1]); n.links.new(e.outputs[0], x.inputs[2]); n.links.new(x.outputs[0], n.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m


def wire():
    m = hl.principled("wire", (.50, .50, .52), .7); n = m.node_tree; w = n.nodes.new("ShaderNodeWireframe"); w.use_pixel_size = True; w.inputs[0].default_value = .9
    x = n.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (.55, .55, .57, 1); x.inputs[7].default_value = (.02, .03, .06, 1)
    n.links.new(w.outputs[0], x.inputs[0]); n.links.new(x.outputs[2], n.nodes["Principled BSDF"].inputs["Base Color"]); return m


def grid():
    """Squares of two centimetres in the cloth's own layout: where they are bent or of another size, a picture on them would be stretched. Colours change with the way up."""
    m = hl.principled("grid", (.5, .5, .5), .7); n = m.node_tree; u = n.nodes.new("ShaderNodeUVMap"); u.uv_map = "Metres"; c = n.nodes.new("ShaderNodeTexChecker"); c.inputs["Scale"].default_value = 50; c.inputs["Color1"].default_value = (.70, .66, .58, 1); c.inputs["Color2"].default_value = (.10, .16, .20, 1); w = n.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Y"; w.wave_profile = "SAW"; w.inputs["Scale"].default_value = 50 / 3.14159 / 2; x = n.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = .55
    n.links.new(u.outputs[0], c.inputs["Vector"]); n.links.new(u.outputs[0], w.inputs["Vector"]); n.links.new(c.outputs[0], x.inputs[6]); n.links.new(w.outputs[0], x.inputs[7]); n.links.new(x.outputs[2], n.nodes["Principled BSDF"].inputs["Base Color"]); return m


MAT = dict(grid=grid, clay=lambda: hl.principled("clay", (.42, .40, .38), .55), sil=lambda: flat((0, 0, 0)), wire=wire)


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
    elif S == "net":
        source("wire"); hl.lights("neutral", Vector((0, 0, 1.2)), 1.0); hl.world((.8, .8, .8), .8)
        shots(S, [((0, -.04, 1.70), .30, 0, 0), ((0, -.03, 1.70), .32, -60, 2), ((-.485, -.10, .955), .28, -28, 6), ((.485, -.10, .955), .28, 28, 6), ((-.30, 0, 1.26), .34, -30, 4), ((.24, 0, 1.44), .40, 40, 10), ((-.09, 0, .52), .40, -30, 4), ((0, -.03, .14), .50, 30, 10)], 4, (900, 900), 32)
    elif S == "grid":
        source("grid"); hl.lights("neutral", C, 1.0); shots(S, [(C, 2.02, y, 4) for y in (0, 90, 180, 270)] + [((0, -.03, 1.70), .34, -30, 2), ((-.40, -.05, 1.10), .46, -28, 6), ((.10, 0, 1.40), .60, 20, 6), ((.06, -.02, .24), .50, 2, 6)], 4, (900, 900))
    elif S == "sil":
        source("sil"); hl.world((.80, .78, .74), 1.0); shots(S, [(C, 2.02, y, 4) for y in YAWS] + [((0, 0, .85), 2.0, y, 50) for y in (45, 135, 225, 315)], 6, (470, 760), 8)
    elif S == "light":
        source("color"); g = ground(); ps = []; hl.gpu(48, (620, 1000))
        for k in ("neutral", "side", "mood"):
            hl.lights(k, C, 1.0)
            for y in (-25, 150): cam(C, 2.05, y, 6); ps.append(hl.render(OUT + "_light_%s_%d.png" % (k, y)))
        hl.sheet(ps, OUT + "_light.png", 6); [os.remove(p) for p in ps]
    elif S == "wear":
        source("color"); hl.lights("neutral", Vector((0, 0, 1.1)), 1.0); shots("close", [(q[1], q[4], q[2], q[3]) for q in WEAR], 4, (720, 720), 48)
    elif S == "close":
        source("color"); hl.lights("neutral", Vector((0, 0, 1.2)), 1.0)
        for k in range(0, len(CLOSE), 8): shots("close%d" % (k // 8 + 1), [(q[1], q[4], q[2], q[3], *q[5:]) for q in CLOSE[k:k + 8]], 4, (720, 720), 48)
    elif S == "macro":
        key = os.path.splitext(os.path.basename(SRC))[0]; source("color"); hl.lights("neutral", C, 1.0); shots("macro", [(c, w, y, p) for c, y, p, w in MACRO[key]], 4, (720, 720), 48)
    elif S == "game":
        source("color"); ground((.045, .045, .05), .30, 40); hl.lights("mood", C, 1.9); hl.world((.05, .06, .075), 1.0); ps = []; hl.gpu(48, (480, 300)); s = bpy.context.scene
        for y in (45, 135, 225, 315):      # 1080 px high picture, fov 30, distance 17: she is about 150 px tall
            fov = 2 * math.degrees(math.atan(math.tan(math.radians(15)) * 300 / 1080)); hl.orbit(Vector((0, 0, .8)), 17, y, 50, fov); ps.append(hl.render(OUT + "_game_%d.png" % y))
        hl.sheet(ps, OUT + "_game.png", 2); [os.remove(p) for p in ps]
print("REVIEW done", SETS)
