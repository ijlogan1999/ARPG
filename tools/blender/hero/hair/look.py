"""Pictures of the hair, brows and eyes on her head, with Cycles.

blender -b --factory-startup -noaudio -P look.py -- [views] [--light soft|side|sideL|rim|flat|black] [--res 1000] [--lod 0] [--old] [--nohair] [--paint] [--tag name] [--samples 64]

views: names of VIEWS with commas, or a group: all, head, eyes, game, black. --old shows the sculpted hair and plain eyes of hero_a.npz instead.
--paint: on the light mesh of the game with the painted skin (game/sheet_Skin.npz, tex/Skin_*.png) instead of the dense figure.
Pictures go to hero/work/hair/look/<tag>_<view>.png, one sheet of all of them to <tag>.png.
"""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import hl
A = hl.args(); OUT = os.path.join(hl.WORK, "hair"); LOOK = os.path.join(OUT, "look"); TEX = os.path.join(OUT, "tex")
def arg(k, d): return A[A.index(k) + 1] if k in A else d
OLD = "--old" in A; LOD = int(arg("--lod", 0)); RES = int(arg("--res", 1000)); LIGHT = arg("--light", "soft"); TAG = arg("--tag", "old" if OLD else "look"); SAMPLES = int(arg("--samples", 64))
# name: target, width of the picture in metres, yaw (0 = her face, 90 = her left side), pitch
VIEWS = dict(front=((0, -.03, 1.755), .30, 0, 2), left34=((0, -.03, 1.755), .30, 42, 4), right34=((0, -.03, 1.755), .30, -42, 4), left=((0, -.035, 1.755), .30, 90, 2), right=((0, -.035, 1.755), .30, -90, 2), back=((0, -.03, 1.745), .30, 180, 4), back34=((0, -.03, 1.755), .30, -140, 14),
             top=((0, -.045, 1.80), .28, 0, 78), crown=((.015, -.01, 1.85), .15, 160, 55), nape=((0, .03, 1.685), .15, 172, -2), line=((-.005, -.115, 1.805), .115, -8, 12), temple=((-.070, -.065, 1.770), .11, -72, 4), templeL=((.070, -.065, 1.770), .11, 72, 4), part=((.030, -.075, 1.835), .10, 20, 52), earL=((.060, .030, 1.700), .12, 112, 4), earR=((-.060, .030, 1.700), .12, -112, 4),
             eyes=((0, -.125, 1.752), .118, 0, 0), eyeR=((-.032, -.128, 1.7500), .042, 0, 0), eyeL=((.032, -.128, 1.7500), .042, 0, 0), sideR=((-.032, -.128, 1.7500), .034, -68, 4), sideL=((.032, -.128, 1.7500), .034, 72, 4), corner=((-.021, -.128, 1.7490), .020, 22, 8), browR=((-.032, -.14, 1.768), .058, -12, 6), browL=((.032, -.14, 1.768), .058, 12, 6),
             game=((0, 0, .95), 2.55, 45, 50), game_back=((0, 0, .95), 2.55, 205, 50), gamehead=((0, -.02, 1.74), .50, 45, 50))
GROUPS = dict(head=["front", "left34", "right34", "left", "right", "back", "back34", "top"], close=["crown", "nape", "line", "temple", "templeL", "part", "earL", "earR"], eyes=["eyes", "eyeR", "eyeL", "sideR", "sideL", "corner", "browR", "browL"], game=["game", "game_back", "gamehead"], black=["front", "left", "right", "back", "left34", "right34"])
GROUPS["all"] = GROUPS["head"] + GROUPS["close"] + GROUPS["eyes"]
COVERS = ("boardL", "turnL", "shoeL", "shoepinL", "boardR", "calfR", "turnR", "stumps", "spine", "stand", "welt", "whip", "stubs")  # they stand in front of the nape


def nodes(m):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; return nt, b


def image(name, color=True):
    p = os.path.join(TEX, name); im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = "sRGB" if color else "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; return im


def tex(nt, name, color=True):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(name, color); t.interpolation = "Linear"; return t


def normal(nt, name, strength):
    n = nt.nodes.new("ShaderNodeNormalMap"); n.uv_map = "UVMap"; n.inputs["Strength"].default_value = strength; nt.links.new(tex(nt, name, False).outputs[0], n.inputs["Color"]); return n.outputs[0]


def hair_material():
    """Like HDRP's hair: colour from the sheet, one highlight across the strands, a wider second one, normals of the head's volume."""
    m = hl.principled("Hair_Hair", (.03, .03, .03), .42); nt, b = nodes(m); c = tex(nt, "T_Hair_BaseColor.png"); nt.links.new(c.outputs[0], b.inputs["Base Color"]); lp = nt.nodes.new("ShaderNodeLightPath")
    def m2(op, x, y):
        q = nt.nodes.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: nt.links.new(v, q.inputs[i])
        return q.outputs[0]
    near = m2("MULTIPLY", m2("SUBTRACT", 1.0, lp.outputs["Is Camera Ray"]), m2("LESS_THAN", lp.outputs["Ray Length"], .006)); nt.links.new(m2("MULTIPLY", c.outputs[1], m2("SUBTRACT", 1.0, near)), b.inputs["Alpha"])  # a card does not shade itself or the one right under it, like in the game
    b.inputs["Anisotropic"].default_value = .72;  t = nt.nodes.new("ShaderNodeTangent"); t.direction_type = "UV_MAP"; t.uv_map = "UVMap"; nt.links.new(t.outputs[0], b.inputs["Tangent"]); nt.links.new(normal(nt, "T_Hair_Normal.png", .55), b.inputs["Normal"])
    d = tex(nt, "T_Hair_Data.png", False); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(d.outputs[0], s.inputs[0]); r = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(s.outputs[1], r.inputs[0]); r.inputs[3].default_value, r.inputs[4].default_value = .48, .66; nt.links.new(r.outputs[0], b.inputs["Roughness"])
    def fade(x, lo, hi): q = nt.nodes.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; nt.links.new(x, q.inputs[0]); q.inputs[1].default_value, q.inputs[2].default_value = lo, hi; return q.outputs[0]
    own = m2("ADD", .10, m2("MULTIPLY", .90, m2("MULTIPLY", s.outputs[1], s.outputs[1]))); ends = m2("MULTIPLY", fade(s.outputs[0], .06, .34), m2("SUBTRACT", 1.0, m2("MULTIPLY", .92, fade(s.outputs[0], .62, .92))))  # every strand has a shine of its own, none at the root and none at the cut end: there a row of cards would light up as a row of dots
    nt.links.new(m2("MULTIPLY", .17, m2("MULTIPLY", m2("MULTIPLY", own, ends), c.outputs[1])), b.inputs["Specular IOR Level"]); return m


def eye_material():
    m = hl.principled("Eyes_Eye", (.6, .6, .6), .45); nt, b = nodes(m); i = nt.nodes.new("ShaderNodeMath"); i.operation = "SUBTRACT"; i.inputs[0].default_value = 1; nt.links.new(tex(nt, "T_Eye_MaskMap.png", False).outputs[1], i.inputs[1]); nt.links.new(i.outputs[0], b.inputs["Roughness"]); nt.links.new(tex(nt, "T_Eye_BaseColor.png").outputs[0], b.inputs["Base Color"]); b.inputs["Subsurface Weight"].default_value = .12; b.inputs["Subsurface Radius"].default_value = (.0014, .0005, .0003); b.inputs["Subsurface Scale"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = .25
    nt.links.new(normal(nt, "T_Eye_Normal.png", 1.0), b.inputs["Normal"]); return m


def clear(name, rough, ior=1.376):
    """Water: only the mirror image is seen, as HDRP's transparent Lit does it."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); x = nt.nodes.new("ShaderNodeMixShader"); f = nt.nodes.new("ShaderNodeFresnel"); f.inputs[0].default_value = ior; g = nt.nodes.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = rough; t = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(f.outputs[0], x.inputs[0]); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(g.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); return m


def shade_material():
    m = hl.principled("Eyes_Shadow", (.010, .006, .005), 1.0); nt, b = nodes(m); b.inputs["Specular IOR Level"].default_value = 0; c = nt.nodes.new("ShaderNodeAttribute"); c.attribute_name = "C"; nt.links.new(c.outputs["Alpha"], b.inputs["Alpha"]); return m


def skin_material(name, D):
    import fig_render as fr
    m = fr.painted(name, hl.srgb(str(D[name + "|C"])), float(D[name + "|P"][2]), 0.0, D); nt, b = nodes(m); b.inputs["Subsurface Weight"].default_value = .10; b.inputs["Subsurface Radius"].default_value = (.006, .0022, .0012); b.inputs["Subsurface Scale"].default_value = 1.0
    return m


def body(skip=()):
    import fig_render as fr
    fr.CLAY = fr.SIL = None; p = os.path.join(hl.WORK, "fig", "hero_a.npz")
    for k in range(6):  # the lead rebuilds it now and then
        try: D = np.load(p); D["body|V"]; break
        except Exception as e: print("wait for", p, e); time.sleep(30)
    drop = set(skip) | (set() if OLD else {"hair", "brow", "eyeLeft", "eyeRight"}) | ({"body"} if "--paint" in A else set()); O = fr.load(p, "color", drop)
    if "--paint" in A: O["body"] = painted(); return O
    o = O["body"]; o.data.materials.clear(); o.data.materials.append(skin_material("body", D)); return O


def painted():
    """The head as the game gets it: light mesh, painted sheets."""
    Z = np.load(os.path.join(hl.WORK, "game", "sheet_Skin.npz")); F = Z["LF"]; m = hl.principled("Skin", (.5, .4, .35), .5); nt, b = nodes(m); f = lambda k, c: os.path.join(hl.WORK, "tex", "Skin_%s.png" % k)
    def t(k, c): im = bpy.data.images.load(f(k, c), check_existing=True); im.colorspace_settings.name = "sRGB" if c else "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; q = nt.nodes.new("ShaderNodeTexImage"); q.image = im; return q
    nt.links.new(t("C", True).outputs[0], b.inputs["Base Color"]); n = nt.nodes.new("ShaderNodeNormalMap"); n.uv_map = "UVMap"; nt.links.new(t("N", False).outputs[0], n.inputs["Color"]); nt.links.new(n.outputs[0], b.inputs["Normal"]); i = nt.nodes.new("ShaderNodeMath"); i.operation = "SUBTRACT"; i.inputs[0].default_value = 1; nt.links.new(t("M", False).outputs[1], i.inputs[1]); nt.links.new(i.outputs[0], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = .35; b.inputs["Subsurface Radius"].default_value = (1, .42, .21); b.inputs["Subsurface Scale"].default_value = .008; b.inputs["Specular IOR Level"].default_value = .42; o = hl.fast_mesh("skin", Z["LV"], F, Z["LT"][F].reshape(-1, 2), m, True); o.data.normals_split_custom_set_from_vertices(Z["LN"].astype(float).tolist()); return o


def part(D, k, mats):
    """One part of hair.npz as it will arrive in the game: points, normals and tangents as stored."""
    V, F, T, N = D[k + "|V"], D[k + "|F"], D[k + "|UV"], D[k + "|N"]; o = hl.fast_mesh(k, V, F, T[F], mats[str(D[k + "|M"])], True); o.data.normals_split_custom_set_from_vertices(N.tolist())
    if k + "|C" in D: c = o.data.attributes.new("C", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", D[k + "|C"].astype(np.float32).ravel())
    return o


def load(lod=0):
    D = np.load(os.path.join(OUT, "hair.npz")); mats = {}; O = {}; names = [str(n) for n in D["names"]]
    for k in names:
        if k.startswith("Hair_LOD") and (k != "Hair_LOD%d" % lod or "--nohair" in A): continue
        s = str(D[k + "|M"]); mats.setdefault(s, dict(Hair_Hair=hair_material, Eyes_Eye=eye_material, Eyes_Cornea=lambda: clear("Eyes_Cornea", .012), Eyes_Tear=lambda: clear("Eyes_Tear", .03, 1.34), Eyes_Shadow=shade_material)[s]() if s not in mats else mats[s]); O[k] = part(D, k, mats)
    return O


def lights(kind, c, s=1.0):
    """soft: one big key, weak fill, strong light from behind. side: one hard lamp. rim: nearly only from behind."""
    hl.clear_lights(); at = lambda x, y, z: (c[0] + x * s, c[1] + y * s, c[2] + z * s); p = s * s
    if kind == "soft": hl.world((.30, .32, .35), .35); hl.area("key", at(-1.6, -2.4, 1.7), c, 1.6 * s, 95 * p, (1, .96, .91)); hl.area("fill", at(2.4, -1.8, .4), c, 2.2 * s, 18 * p, (.88, .94, 1)); hl.area("rim", at(1.3, 2.3, 1.7), c, .8 * s, 80 * p, (1, 1, 1)); hl.area("rim2", at(-1.9, 1.9, 1.1), c, .6 * s, 40 * p, (.8, .9, 1))
    elif kind == "side": hl.world((.02, .02, .022), .7); hl.area("key", at(-2.4, -.35, .8), c, .35 * s, 130 * p, (1, .94, .86)); hl.area("kick", at(1.8, 1.7, 1.0), c, .6 * s, 16 * p, (.75, .85, 1))
    elif kind == "sideL": hl.world((.02, .02, .022), .7); hl.area("key", at(2.4, -.35, .8), c, .35 * s, 130 * p, (1, .94, .86)); hl.area("kick", at(-1.8, 1.7, 1.0), c, .6 * s, 16 * p, (.75, .85, 1))
    elif kind == "rim": hl.world((.05, .055, .065), .5); hl.area("rim", at(.9, 2.3, 1.5), c, .5 * s, 190 * p); hl.area("rim2", at(-1.6, 1.7, .9), c, .5 * s, 120 * p, (.85, .92, 1)); hl.area("key", at(-1.4, -2.4, 1.6), c, 1.8 * s, 14 * p)
    elif kind == "game": hl.world((.16, .19, .22), .55); hl.area("sky", at(.6, 1.0, 5.0), c, 3.5 * s, 260 * p, (.72, .82, 1)); hl.area("lamp", at(-2.8, -1.6, 2.2), c, .5 * s, 260 * p, (1, .72, .42)); hl.area("back", at(2.2, 2.6, 2.2), c, .9 * s, 150 * p, (.75, .85, 1))


def round_lamps():
    """Round lamps leave round lights in the eyes."""
    for l in bpy.data.lights:
        if l.type == "AREA" and l.shape == "SQUARE": l.shape = "DISK"


def flat():
    """Colours of the sheets without any light, to judge where the grey hair is."""
    for m in bpy.data.materials:
        if not m.node_tree or "Principled BSDF" not in m.node_tree.nodes: continue
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; o = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]; e = nt.nodes.new("ShaderNodeEmission"); x = nt.nodes.new("ShaderNodeMixShader"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); c, a = b.inputs["Base Color"], b.inputs["Alpha"]; e.inputs[0].default_value = c.default_value; x.inputs[0].default_value = a.default_value
        if c.is_linked: nt.links.new(c.links[0].from_socket, e.inputs[0])
        if a.is_linked: nt.links.new(a.links[0].from_socket, x.inputs[0])
        nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0])


def black():
    """Outline: everything black on grey, brightness 0."""
    m = bpy.data.materials.new("black"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (0, 0, 0, 1); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    h = bpy.data.materials.new("black_hair"); h.use_nodes = True; nt = h.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (0, 0, 0, 1); t = nt.nodes.new("ShaderNodeBsdfTransparent"); x = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    if not OLD: nt.links.new(tex(nt, "T_Hair_BaseColor.png").outputs[1], x.inputs[0]); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0])
    for q in bpy.data.objects:
        if q.type == "MESH": q.data.materials.clear(); q.data.materials.append(h if q.name.startswith(("Hair", "Brows", "Lashes")) and not OLD else m)


if __name__ == "__main__":
    want = []; [want.extend(GROUPS.get(v, [v])) for v in (A[0] if A and not A[0].startswith("--") else "head").split(",")]; os.makedirs(LOOK, exist_ok=True); hl.reset(); sil = LIGHT == "black"
    O = body(() if any(v.startswith("game") for v in want) or "--covers" in A else COVERS)
    if not OLD: O.update(load(LOD))
    if sil: black()
    if LIGHT == "flat": flat()
    ps = []; s = hl.gpu(8 if sil else SAMPLES, (RES, RES), not sil, "Standard" if sil or LIGHT == "flat" else "AgX"); s.cycles.transparent_max_bounces = 64
    for v in want:
        c, w, yaw, pitch = VIEWS[v]; c = Vector(c); fov = 14; d = w / (2 * math.tan(math.radians(fov / 2))); g = v in ("game", "game_back")
        if sil: hl.clear_lights(); hl.world((.8, .78, .74), 1)
        elif LIGHT == "flat": hl.clear_lights(); hl.world((.45, .45, .45), 1)
        else: lights("game" if v.startswith("game") else LIGHT, c, 1.6 if g else 1.0); round_lamps()
        r = (int(RES * .5), int(RES * .5)) if g else (RES, RES); s.render.resolution_x, s.render.resolution_y = r; hl.orbit(c, d, yaw, pitch, fov)
        if g: s.render.resolution_x = s.render.resolution_y = 212; s.cycles.samples = 256
        ps.append(hl.render(os.path.join(LOOK, "%s_%s.png" % (TAG, v)))); s.cycles.samples = 8 if sil else SAMPLES
    print("LOOK", len(ps))
