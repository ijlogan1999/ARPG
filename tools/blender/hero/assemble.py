"""blender -b --factory-startup -noaudio -P assemble.py -- <a|under|tweed> [out=.blend] [lod=0] [hair=1] [zones=Zone,Zone]

Puts one look together from what goes into the game: the light meshes of its zones, their painted sheets, the weave tiles, hair cards and eyes.
-> hero/work/fig/low_<look>.blend with the collection HERO, which review.py and shot.py take. Every material has a value node CLAY: 1 shows plain clay with the baked relief.
"""
import sys, os, json, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hl, bpy, numpy as np
from zones import LOOKS
W = hl.WORK; TEX, ZON = os.path.join(W, "tex"), os.path.join(W, "zones")
# strength of the weave tile: relief, colour, shine
HUE = 1.25  # how strongly the bottom of the holes shines: no point of it may burn out to white, more area instead of more strength
WEAVE = dict(Wool=(.90, 1.2, .2), Linen=(1.15, 1.2, .4), Twill=(.60, .9, .4), Leather=(.45, .6, .4), Strap=(.35, .6, .3), Suede=(.70, .8, .4), Canvas=(.90, 1.2, .3), Calf=(.85, .8, .5), Tweed=(1.6, 1.1, .4), Skin=(1.0, 1.2, .6), Vellum=(.80, 1.2, .6))
SHEEN = dict(Wool=(.09, .45), Tweed=(.11, .4), Twill=(.08, .5), Suede=(.18, .4), Knit=(.14, .5), Linen=(.05, .5))  # cloth has short hairs that catch light at the edge
SPEC = dict(Wool=.06, Tweed=.20, Knit=.20, Suede=.22, Linen=.28, Twill=.28, Canvas=.25, Paper=.22, Strap=.20, Hue=.15)  # hairy cloth throws back less than smooth stuff (.5): black wool has to stay black in the light
SSS = dict(Skin=(.42, (.0080, .0024, .0012)), Vellum=(.40, (.0050, .0036, .0018)))
TILE = json.load(open(os.path.join(TEX, "detail.json"))) if os.path.exists(os.path.join(TEX, "detail.json")) else {}
TILE.update({a: TILE[b] for a, b in dict(Strap="Leather").items() if b in TILE}); SCAN = dict(Strap="Leather")  # a flat dry strap is leather that hardly shines at a graze


def picture(name, colour):
    im = bpy.data.images.load(os.path.join(TEX, name), check_existing=True); im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; return im


class Net:
    """A few words to build a node tree with."""
    def __init__(s, m): s.t = m.node_tree; s.n = s.t.nodes; s.b = s.n["Principled BSDF"]
    def on(s, v, q):
        if hasattr(v, "is_output"): s.t.links.new(v, q)
        else: q.default_value = v
    def tex(s, im, uv): q = s.n.new("ShaderNodeTexImage"); q.image = im; s.t.links.new(uv, q.inputs[0]); return q
    def m(s, op, *a):
        q = s.n.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate(a): s.on(v, q.inputs[i])
        return q.outputs[0]
    def split(s, c): q = s.n.new("ShaderNodeSeparateColor"); s.t.links.new(c, q.inputs[0]); return q.outputs
    def join(s, *a):
        q = s.n.new("ShaderNodeCombineColor")
        for i, v in enumerate(a): s.on(v, q.inputs[i])
        return q.outputs[0]
    def mix(s, f, a, b):
        q = s.n.new("ShaderNodeMix"); q.data_type = "RGBA"; s.on(f, q.inputs[0]); s.on(a, q.inputs[6]); s.on(b, q.inputs[7]); return q.outputs[2]


def painted(slot):
    """The maps of a sheet the way the game's material reads them."""
    sheet, kind = slot.split("_"); m = hl.principled(slot, (.5, .5, .5), .5); k = Net(m); clay = k.n.new("ShaderNodeValue"); clay.name = "CLAY"; clay.outputs[0].default_value = 0; q = k.n.new("ShaderNodeUVMap"); q.uv_map = "UVMap"; uv = q.outputs[0]
    C, N, M, E = (k.tex(picture("%s_%s.png" % (sheet, c), c == "C"), uv) for c in "CNME"); met, ao, det = k.split(M.outputs[0])[:3]; sm = M.outputs[1]; hue, thin, ear = k.split(E.outputs[0])[:3]; nx, ny, nz = k.split(N.outputs[0])[:3]; col = C.outputs[0]; rough = k.m("SUBTRACT", 1.0, sm)
    if kind in WEAVE and kind in TILE:
        q = k.n.new("ShaderNodeUVMap"); q.uv_map = "Metres"; sc = k.n.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[3].default_value = 1 / TILE[kind]; k.t.links.new(q.outputs[0], sc.inputs[0]); d = k.tex(picture("D_%s.png" % SCAN.get(kind, kind), False), sc.outputs[0]); dr, dg, db = k.split(d.outputs[0])[:3]; dn = d.outputs[1]; sn, sc_, ss = WEAVE[kind]; amt = k.m("MULTIPLY", det, sn)
        nx = k.m("MULTIPLY_ADD", k.m("SUBTRACT", dn, .5), amt, nx); ny = k.m("MULTIPLY_ADD", k.m("SUBTRACT", dg, .5), amt, ny); f = k.m("MULTIPLY_ADD", k.m("SUBTRACT", dr, .5), k.m("MULTIPLY", det, 2 * sc_), 1.0); x = k.n.new("ShaderNodeVectorMath"); x.operation = "SCALE"; k.t.links.new(col, x.inputs[0]); k.t.links.new(f, x.inputs[3]); col = x.outputs[0]
        rough = k.m("SUBTRACT", rough, k.m("MULTIPLY", k.m("SUBTRACT", db, .5), k.m("MULTIPLY", det, ss)))
    nm = k.n.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; k.t.links.new(k.join(nx, ny, nz), nm.inputs["Color"]); k.t.links.new(nm.outputs[0], k.b.inputs["Normal"]); cl = clay.outputs[0]; no = k.m("SUBTRACT", 1.0, cl)
    k.t.links.new(k.mix(cl, col, (.42, .40, .38, 1)), k.b.inputs["Base Color"]); k.t.links.new(k.m("ADD", k.m("MULTIPLY", rough, no), k.m("MULTIPLY", cl, .80)), k.b.inputs["Roughness"]); k.t.links.new(k.m("MULTIPLY", met, no), k.b.inputs["Metallic"])
    if kind in SHEEN: w, r = SHEEN[kind]; k.t.links.new(k.m("MULTIPLY", no, w), k.b.inputs["Sheen Weight"]); k.b.inputs["Sheen Roughness"].default_value = r
    if kind in SPEC: k.b.inputs["Specular IOR Level"].default_value = SPEC[kind]
    if kind in SSS: w, rad = SSS[kind]; k.b.inputs["Subsurface Radius"].default_value = [q / rad[0] for q in rad]; k.b.inputs["Subsurface Scale"].default_value = rad[0]; k.t.links.new(k.m("MULTIPLY", k.m("MULTIPLY", w, no), k.m("MULTIPLY", k.m("MULTIPLY_ADD", thin, -1.1, .6), k.m("MULTIPLY_ADD", ear, -.85, 1.0)) if kind == "Skin" else k.m("MULTIPLY_ADD", thin, .6, .4)), k.b.inputs["Subsurface Weight"]); k.b.inputs["Specular IOR Level"].default_value = .42
    if sheet == "Arm":  # the Hue: sick green straight on, magenta at a graze
        lw = k.n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .45; q = k.n.new("ShaderNodeValToRGB"); q.color_ramp.interpolation = "EASE"; q.color_ramp.elements[0].color = (*hl.srgb("#b8ff2e"), 1); q.color_ramp.elements[1].color = (*hl.srgb("#e040ff"), 1); q.color_ramp.elements[0].position = .52; q.color_ramp.elements[1].position = .90
        k.t.links.new(lw.outputs["Facing"], q.inputs[0]); k.t.links.new(q.outputs[0], k.b.inputs["Emission Color"]); k.t.links.new(k.m("MULTIPLY", k.m("MULTIPLY", hue, HUE), no), k.b.inputs["Emission Strength"])
    if kind != "Paper":  # as in the game: every sheet is drawn from its front only (cloth has an inner side of its own), and only what turns its front to a lamp throws a shadow
        g = k.n.new("ShaderNodeNewGeometry"); lp = k.n.new("ShaderNodeLightPath"); x = k.n.new("ShaderNodeMixShader"); cam, shd = lp.outputs["Is Camera Ray"], lp.outputs["Is Shadow Ray"]; ln = k.n.new("ShaderNodeAttribute"); ln.attribute_name = "lined"; ln = ln.outputs["Fac"]; k.t.links.new(k.m("ADD", k.m("ADD", k.m("MULTIPLY", g.outputs["Backfacing"], cam), k.m("MULTIPLY", k.m("SUBTRACT", 1.0, g.outputs["Backfacing"]), shd)), k.m("MULTIPLY", k.m("SUBTRACT", k.m("SUBTRACT", 1.0, cam), shd), k.m("LESS_THAN", lp.outputs["Ray Length"], k.m("ADD", .003, k.m("MULTIPLY", .014, k.m("ADD", k.m("MAXIMUM", ln, 0.0), k.m("MULTIPLY", g.outputs["Backfacing"], k.m("MAXIMUM", k.m("MULTIPLY", ln, -1.0), 0.0)))))))), x.inputs[0]); k.t.links.new(k.b.outputs[0], x.inputs[1]); k.t.links.new(k.n.new("ShaderNodeBsdfTransparent").outputs[0], x.inputs[2]); k.t.links.new(x.outputs[0], next(q for q in k.n if q.type == "OUTPUT_MATERIAL").inputs[0])
    return m


def put(name, D, col, mats):
    """A zone as an object: normals as stored, both layouts, one slot for every material."""
    V, F, U0, U1 = D["V"], D["F"], D["UV0"], D["UV1"]; o = hl.fast_mesh(name, V, F, U0[F], None, True); me = o.data; me.uv_layers.new(name="Metres").data.foreach_set("uv", U1[F].astype(np.float32).ravel()); me.uv_layers.active_index = 0
    inn = np.array([str(q).endswith(":in") for q in D["isls"]])[D["isl"]] if "isls" in D and len(D.get("isl", ())) == len(V) else np.zeros(len(V), bool); has = np.isin(D["part"], np.unique(D["part"][inn[F].any(1)])) if inn.any() else np.zeros(len(F), bool); ln = np.zeros(len(V), np.float32); ln[np.unique(F[has])] = -1; ln[inn] = 1; me.attributes.new("lined", "FLOAT", "POINT").data.foreach_set("value", ln)  # which cloth has an inner side, and where it is
    for s in D["mats"]: me.materials.append(mats.setdefault(str(s), None) or mats.__setitem__(str(s), painted(str(s))) or mats[str(s)])
    me.polygons.foreach_set("material_index", D["mat"].astype(np.int32)); me.normals_split_custom_set_from_vertices(D["N"].astype(float).tolist()); me.update()
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); return o


def hair(col, lod=0):
    """Cards, brows, lashes and eyes from the hair workshop, with its own materials."""
    p = os.path.join(W, "hair", "hair.npz")
    if not os.path.exists(p): return 0
    a, sys.argv = sys.argv, ["x", "--", "--lod", str(lod)]; sp = importlib.util.spec_from_file_location("hairlook", os.path.join(HERE, "hair", "look.py")); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H); O = H.load(lod); sys.argv = a; n = 0
    for k, o in O.items():
        n += len(o.data.polygons)
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o); o.name = "Hair_" + k
    return n


def look(a, lod=0, withhair=True, only=None):
    col = bpy.data.collections.new("HERO"); bpy.context.scene.collection.children.link(col); mats = {}; n = 0
    for z in only or LOOKS[a]: D = np.load(os.path.join(ZON, "%s_LOD%d.npz" % (z, lod))); put(z, D, col, mats); n += len(D["F"])
    h = hair(col, lod) if withhair else 0; print("ASSEMBLED", a, "LOD%d" % lod, n, "triangles +", h, "hair and eyes =", n + h); return col


if __name__ == "__main__":
    A = hl.args(); K = dict(q.split("=", 1) for q in A if "=" in q); hl.reset(); a = A[0]; look(a, int(K.get("lod", 0)), K.get("hair", "1") == "1", K["zones"].split(",") if "zones" in K else None); bpy.ops.wm.save_as_mainfile(filepath=K.get("out", os.path.join(W, "fig", "low_%s.blend" % a)), compress=False)
