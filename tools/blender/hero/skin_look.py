"""blender -b --factory-startup -noaudio -P skin_look.py -- <name> [views, comma] [light=soft|side|rake|both] [res=900] [spp=96] [mode=paint|clay|dense|flat] [hair=1]

Looks at the painted sheets Skin and Arm on the light mesh, as the game shows them: -> hero/work/skin/<name>_<view>_<light>.png and one contact sheet <name>_<light>.png
The skin lets light in (radius and weight below are the numbers for Unity), the small tiles D_Skin and D_Vellum lie on top where the sheets ask for them.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np, fig_render as fr
from mathutils import Vector
G, TEX, OUT = (os.path.join(hl.WORK, k) for k in ("game", "tex", "skin")); TILES = os.environ.get("TILES", TEX)
# view: (looks at, width of the picture in metres, yaw (0 front, 90 her left side), pitch)
V = dict(front=((.000, -.05, 1.708), .27, 0, 0), q_right=((-.004, -.05, 1.706), .27, -42, 2), q_left=((.004, -.05, 1.706), .27, 42, 2), p_right=((0, -.045, 1.705), .27, -90, 0), p_left=((0, -.045, 1.705), .27, 90, 0),
         eyes=((.000, -.13, 1.750), .135, 0, 0), eye_r=((-.034, -.13, 1.748), .060, -14, 0), eye_l=((.034, -.13, 1.748), .060, 14, 0), nose=((.004, -.15, 1.722), .070, -18, 4), mouth=((.000, -.14, 1.684), .085, 12, 0), cheek=((-.048, -.09, 1.705), .080, -52, 0), ear_l=((.070, -.03, 1.722), .100, 80, 0), ear_r=((-.070, -.03, 1.722), .100, -80, 0), neck=((0, -.05, 1.585), .24, 6, 0), scalp=((0, -.03, 1.80), .26, -25, 40), shoulder=((-.200, -.02, 1.440), .30, -50, 12),
         arm_out=((-.400, -.03, 1.085), .52, -62, 6), arm_in=((-.400, -.03, 1.085), .52, 62, 4), arm_back=((-.400, -.03, 1.085), .52, 205, 6), arm_front=((-.400, -.03, 1.085), .52, 0, 0), holes=((-.412, -.052, 1.083), .125, -36, 10), hole_big=((-.415, -.050, 1.070), .075, -36, 6), tide=((-.262, .02, 1.325), .17, -40, 0),
         hand_top=((-.512, -.115, .905), .25, -58, 26), hand_palm=((-.505, -.115, .905), .25, 108, -4), hand_side=((-.505, -.115, .905), .25, 20, 6), nib=((-.540, -.172, .838), .052, -70, 20), nib2=((-.540, -.172, .838), .052, 60, 0), wrist=((-.462, -.060, .985), .14, -60, 16),
         lhand_top=((.490, -.100, .925), .25, 58, 26), lhand_palm=((.483, -.100, .925), .25, -108, -4), lhand_nails=((.520, -.140, .885), .085, 58, 24), lknuck=((.500, -.105, .935), .10, 58, 30), lwrist=((.42, -.04, 1.05), .26, 62, 8),
         nailL=((.547, -.138, .846), .045, 50, 38), nailR=((-.552, -.140, .826), .050, -50, 38), nailT=((.460, -.170, .925), .040, 10, 30))
SETS = dict(head="front,q_right,q_left,p_right,p_left,eyes,mouth,nose,ear_l,ear_r,neck,scalp", face="front,q_right,q_left,p_right,eyes,mouth", close="eye_r,eye_l,nose,mouth,cheek,neck", arm="arm_out,arm_in,arm_back,holes,hole_big,tide,hand_top,hand_palm,hand_side,nib,nib2,wrist", left="lhand_top,lhand_palm,lhand_nails,lwrist")
# light under the surface: weight, radius per colour in metres, what the surface shows
SSS = dict(Skin=(.42, (.0080, .0034, .0017)), Vellum=(.40, (.0050, .0036, .0018)), Horn=(.15, (.0030, .0018, .0008)))
SHEET = dict(Skin=(5.0, "D_Skin", .032), Arm=(5.0, "D_Vellum", .050))


def picture(name, colour):
    f = os.path.join(TEX, name) if os.path.exists(os.path.join(TEX, name)) else os.path.join(TILES, name); im = bpy.data.images.load(f, check_existing=True); im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; im.alpha_mode = "STRAIGHT" if colour else "CHANNEL_PACKED"; return im


class Net:
    """A few words to build a node tree with."""
    def __init__(s, m): s.t = m.node_tree; s.n = s.t.nodes; s.b = s.n["Principled BSDF"]
    def tex(s, im, uv, inter="Cubic"): q = s.n.new("ShaderNodeTexImage"); q.image = im; q.interpolation = inter; s.t.links.new(uv, q.inputs[0]); return q
    def m(s, op, a, b=0.0, c=0.0):
        q = s.n.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((a, b, c)):
            if hasattr(v, "is_output"): s.t.links.new(v, q.inputs[i])
            elif i < len(q.inputs): q.inputs[i].default_value = v
        return q.outputs[0]
    def split(s, c): q = s.n.new("ShaderNodeSeparateColor"); s.t.links.new(c, q.inputs[0]); return q.outputs
    def join(s, r, g, b):
        q = s.n.new("ShaderNodeCombineColor")
        for i, v in enumerate((r, g, b)):
            if hasattr(v, "is_output"): s.t.links.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]


def painted(sheet, kind, tile, mm, width, gain=.8):
    """The four maps of a sheet the way the game's material reads them."""
    m = hl.principled(sheet + kind + tile, (.5, .5, .5), .5); k = Net(m); L = k.t.links; uv = k.n.new("ShaderNodeUVMap").outputs[0]; C, N, M, E = (k.tex(picture("%s_%s.png" % (sheet, q), q == "C"), uv) for q in "CNME"); sc = k.n.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[3].default_value = width / mm; L.new(uv, sc.inputs[0])
    d = k.tex(picture(tile + ".png", False), sc.outputs[0]); dr, dg, db = k.split(d.outputs[0])[:3]; dn = d.outputs[1]; met, ao, det = k.split(M.outputs[0])[:3]; sm = M.outputs[1]; hue, thin = k.split(E.outputs[0])[:2]; nx, ny, nz = k.split(N.outputs[0])[:3]
    x = k.m("ADD", nx, k.m("MULTIPLY", k.m("SUBTRACT", dn, .5), k.m("MULTIPLY", det, gain))); y = k.m("ADD", ny, k.m("MULTIPLY", k.m("SUBTRACT", dg, .5), k.m("MULTIPLY", det, gain))); nm = k.n.new("ShaderNodeNormalMap"); L.new(k.join(x, y, nz), nm.inputs["Color"]); L.new(nm.outputs[0], k.b.inputs["Normal"])
    f = k.m("MULTIPLY_ADD", k.m("MULTIPLY", k.m("SUBTRACT", dr, .5), det), 1.2, 1.0); mx = k.n.new("ShaderNodeVectorMath"); mx.operation = "SCALE"; L.new(C.outputs[0], mx.inputs[0]); L.new(f, mx.inputs[3])
    L.new(mx.outputs[0], k.b.inputs["Base Color"]); r = k.m("SUBTRACT", k.m("SUBTRACT", 1.0, sm), k.m("MULTIPLY", k.m("SUBTRACT", db, .5), k.m("MULTIPLY", det, .6))); L.new(r, k.b.inputs["Roughness"]); L.new(met, k.b.inputs["Metallic"])
    w, rad = SSS[kind]; k.b.inputs["Subsurface Radius"].default_value = [q / rad[0] for q in rad]; k.b.inputs["Subsurface Scale"].default_value = rad[0]; L.new(k.m("MULTIPLY", w, k.m("MULTIPLY_ADD", thin, .6, .4)), k.b.inputs["Subsurface Weight"]); k.b.inputs["Specular IOR Level"].default_value = .42
    lw = k.n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .45; q = k.n.new("ShaderNodeValToRGB"); q.color_ramp.interpolation = "EASE"; q.color_ramp.elements[0].color = (*hl.srgb("#b8ff2e"), 1); q.color_ramp.elements[1].color = (*hl.srgb("#e040ff"), 1); q.color_ramp.elements[0].position = .12; q.color_ramp.elements[1].position = .62; L.new(lw.outputs["Facing"], q.inputs[0]); L.new(q.outputs[0], k.b.inputs["Emission Color"]); L.new(k.m("MULTIPLY", hue, 1.0), k.b.inputs["Emission Strength"]); return m


def flat(sheet):
    m = bpy.data.materials.new("flat" + sheet); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new("ShaderNodeEmission"); u = n.nodes.new("ShaderNodeUVMap"); t = n.nodes.new("ShaderNodeTexImage"); t.image = picture(sheet + "_C.png", True); n.links.new(u.outputs[0], t.inputs[0]); n.links.new(t.outputs[0], e.inputs[0]); n.links.new(e.outputs[0], n.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m


def body(mode, sheets):
    for S in sheets:
        Z = np.load(os.path.join(G, "sheet_%s.npz" % S)); names = [str(q) for q in Z["names"]]; part = Z["LP"][Z["LF"][:, 0]]; w = 4096 / float(Z["px"]) / 1000; w = w / 1.25 if S == "Skin" else w
        for j, n in enumerate(names):
            F = Z["LF"][part == j]; u = np.unique(F); q = np.full(len(Z["LV"]), -1); q[u] = np.arange(len(u)); F = q[F]
            if mode == "clay": mt = CLAY
            elif mode == "flat": mt = flat(S)
            else: kind = dict(arm="Vellum", nib="Horn").get(n, "Skin"); mt = painted(S, kind, "D_Vellum" if n == "arm" else "D_Skin", .050 if n == "arm" else .032, w)
            o = hl.fast_mesh(n, Z["LV"][u], F, Z["LT"][u][F].reshape(-1, 2), mt, True); o.data.normals_split_custom_set_from_vertices(Z["LN"][u].astype(float).tolist())


def dense(sheets):
    for S in sheets:
        Z = np.load(os.path.join(G, "sheet_%s.npz" % S)); names = [str(q) for q in Z["names"]]; part = Z["HP"][Z["HF"][:, 0]]
        for j, n in enumerate(names): F = Z["HF"][part == j]; u = np.unique(F); q = np.full(len(Z["HV"]), -1); q[u] = np.arange(len(u)); o = hl.fast_mesh(n, Z["HV"][u], q[F], None, CLAY, True); o.data.normals_split_custom_set_from_vertices(Z["HN"][u].astype(float).tolist())


def light(kind, c, w):
    """soft: big key from the upper left of the picture, weak fill, one rim. side: one hard lamp from the side, shows every bump. rake: the same from the other side and lower."""
    hl.clear_lights(); right = Vector((CAM.matrix_world.col[0][:3])); up = Vector((CAM.matrix_world.col[1][:3])); back = Vector((CAM.matrix_world.col[2][:3])); c = Vector(c); s = max(w, .16) * 2.2; at = lambda x, y, z: c + (right * x + up * y + back * z) * s; p = s * s
    if kind == "soft": hl.world((.36, .39, .43), .42); hl.area("key", at(-1.5, 1.35, 1.7), c, 1.25 * s, 62 * p, (1, .955, .90)); hl.area("fill", at(1.9, .1, 1.5), c, 1.8 * s, 9 * p, (.86, .93, 1)); hl.area("rim", at(1.5, 1.1, -1.7), c, .8 * s, 60 * p, (.92, .96, 1))
    else: q = -1 if kind == "side" else 1; hl.world((.30, .33, .36), .10); hl.area("key", at(2.4 * q, .55, .55), c, .22 * s, 78 * p, (1, .96, .91)); hl.area("rim", at(-1.6 * q, .6, -1.4), c, .5 * s, 9 * p, (.8, .88, 1))


a = [q for q in hl.args() if "=" not in q]; o = dict(q.split("=") for q in hl.args() if "=" in q); mode = o.get("mode", "paint"); res = int(o.get("res", 900)); views = [v for q in (a[1] if len(a) > 1 else "head,arm,left").split(",") for v in SETS.get(q, q).split(",")]; hl.reset(); CLAY = hl.principled("clay", (.42, .40, .38), .50); head = any(V[v][0][2] > 1.45 or v == "shoulder" for v in views); arms = any(V[v][0][2] < 1.45 for v in views); sheets = (["Skin"] if head else []) + (["Arm"] if arms else [])
dense(sheets) if mode == "dense" else body(mode, sheets)
if head:
    src = os.path.join(hl.WORK, "fig", "hero_a.npz"); names = [str(k) for k in np.load(src)["names"]]; want = ("eyeLeft", "eyeRight", "brow") + (("hair",) if o.get("hair", "1") == "1" else ()); fr.CLAY = CLAY; fr.load(src, "clay" if mode in ("clay", "dense") else "color", [k for k in names if k not in want])
s = hl.gpu(int(o.get("spp", 96)), (res, res), True, "Standard" if mode == "flat" else "AgX", None, float(o.get("exp", 0))); s.cycles.max_bounces = 12; os.makedirs(OUT, exist_ok=True)
for kind in (("soft", "side") if o.get("light") == "both" else (o.get("light", "soft"),)):
    ps = []
    for v in views: c, w, yaw, pitch = V[v]; CAM = hl.orbit(Vector(c), w / (2 * math.tan(math.radians(9))), yaw, pitch, 18); bpy.context.view_layer.update(); light(kind, c, w); ps.append(hl.render(os.path.join(OUT, "%s_%s_%s.png" % (a[0], v, kind))))
    if len(ps) > 1: hl.sheet(ps, os.path.join(OUT, "%s_%s.png" % (a[0], kind)), min(4, math.ceil(math.sqrt(len(ps) * 1.3))))
print("LOOK done", len(views))
