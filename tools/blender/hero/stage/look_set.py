"""SET_OUT=FOLDER blender -b --factory-startup -noaudio -P look_set.py -- VIEW[,VIEW ...] [SAMPLES] [WIDTH]   -> FOLDER/look_<view>.png

Pictures of the set without Unity: builds it with set.py, gives it materials like those of HeroSet.cs (function Stuff) and lights it as at night: sky, weak light from above,
gas lamp, all in nits and lux. Back faces are not drawn, as in Unity, but hold off the light. Textures that are not in FOLDER are taken from the project. Views: a, b, c (places of the portraits), game, arch, gate and more in VIEWS. LOOK_EV: exposure, -2.3 unless set.
"""
import bpy, sys, os, math, time, importlib.util
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); spec = importlib.util.spec_from_file_location("stage_set", os.path.join(HERE, "set.py")); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
arg = sys.argv[sys.argv.index("--") + 1:]; samples = int(arg[1]) if len(arg) > 1 else 40; wide = int(arg[2]) if len(arg) > 2 else 760; HOME = os.path.join(HERE, "..", "..", "..", "..", "Assets", "Art", "HeroStage", "Textures")
# eye, direction, upright angle of view, height / width, nearest thing seen
VIEWS = dict(a=((1.7, 1.2, 3.8), (-.94, .02, -.34), 32, 1.0, .1), b=((-1.2, 1.3, 6.0), (.2, .03, -1), 34, 1.0, 1.6), c=((-4, 1.6, 0), (-.6, 0, .8), 40, .75, .1), game=((1.5 - 22 * math.cos(math.radians(50)) * .70711, 22 * math.sin(math.radians(50)), 1.2 - 22 * math.cos(math.radians(50)) * .70711), (math.cos(math.radians(50)) * .70711, -math.sin(math.radians(50)), math.cos(math.radians(50)) * .70711), 30, .5625, .1),
    arch=((-2.3, 1.7, 1.2), (-.2, .22, 1), 36, .8, .1), gate=((1.6, 1.5, -2.6), (1, -.03, -.42), 40, .8, .1), one=((-9.5, 1.5, -5.5), (-.62, .10, -.62), 50, .7, .1), two=((-10, 1.5, 1.5), (-1, .16, -.03), 46, .9, .1), three=((-7, 1.5, -8), (-.08, .10, -1), 50, .7, .1), four=((4, 1.5, -9.5), (.18, .06, -1), 50, .7, .1), lane=((1.0, 15, -10), (.70, -.62, .42), 34, .6, .1), net=((-3.0, 1.6, -12), (-.21, .05, -.98), 40, .8, .1), ship=((.2, 1.7, -17.5), (.12, .20, -1), 62, .8, .1), rig=((-6, 3, -13), (.42, .42, -.9), 50, 1.0, .1), nook=((2.0, 2.3, -2.2), (.80, -.50, .55), 44, .7, .1), boxes=((1.6, 1.9, 2.4), (.42, -.30, 1), 50, .9, .1), plate=((-2.4, 2.6, .8), (-.2, .43, 1), 34, .62, .1), wire=((1.5, 3.7, 2.9), (.33, .52, 1), 46, .9, .1), hoops=((3.7, 1.15, 3.3), (.55, -.36, 1), 40, .8, .1), loft=((-13, 1.6, 2.4), (-1, .28, -.12), 60, 1.0, .1), high=((-6, 15, -3), (-.72, -.62, -.62), 50, .6, .1))


def orbit(x, z, hero, yaw, pitch, dist, fov, target, ratio, side=0.0):
    """The camera of a portrait, as HeroCapture.Aim sets it for a shot of the review."""
    p, q = math.radians(pitch), math.radians(hero + 180 - yaw); f = np.array([math.sin(q) * math.cos(p), -math.sin(p), math.cos(q) * math.cos(p)]); return tuple(np.array([x, target, z]) + side * np.array([math.cos(q), 0, -math.sin(q)]) - f * dist), tuple(f), fov, ratio, .05


HERO = dict(p1=(-.6, 1.4), p3=(-1.2, 2.0), p7=(-1.5, -1.5), masts=(-5, -4), yardback=(1.5, 1.2), near=(1.5, 1.2), face=(1.5, 1.2))      # where she stands in the picture; a dark dummy holds her place
VIEWS.update(p1=orbit(-.6, 1.4, 165, 25, -2, 4.5, 34, 1.25, .633, .7), p7=orbit(-1.5, -1.5, 101, 30, -3, 7.5, 34, 1.9, .633, 1.3), masts=orbit(-5, -4, 19, 25, -9, 4.6, 34, 1.3, .633, .6), yardback=orbit(1.5, 1.2, 215, 205, 8, 4.4, 30, .95, 1.25), near=orbit(1.5, 1.2, 215, 25, 8, 4.4, 30, .95, 1.25), face=orbit(1.5, 1.2, 215, 5, 2, .75, 30, 1.68, 1.0))


def image(n, data): f = "T_Stage_%s.png" % n; q = os.path.join(S.OUT, "Textures", f); i = bpy.data.images.load(q if os.path.exists(q) else os.path.join(HOME, f), check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i


class Mat:
    def __init__(s, name): s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.new("ShaderNodeOutputMaterial"); s.b = s.new("ShaderNodeBsdfPrincipled"); s.t.links.new(s.b.outputs[0], s.out.inputs[0]); name != "Stage_LampGlass" and s.cull(); s.uv = s.new("ShaderNodeUVMap"); s.col = s.new("ShaderNodeVertexColor"); s.col.layer_name = "Col"
    def new(s, k): return s.t.nodes.new(k)
    def cull(s): x, g, l = s.new("ShaderNodeMixShader"), s.new("ShaderNodeNewGeometry"), s.new("ShaderNodeLightPath"); s.to(s.math("MULTIPLY", g.outputs["Backfacing"], l.outputs["Is Camera Ray"]), x.inputs[0]); s.to(s.b.outputs[0], x.inputs[1]); s.to(s.new("ShaderNodeBsdfTransparent").outputs[0], x.inputs[2]); s.to(x.outputs[0], s.out.inputs[0])
    def to(s, a, b): s.t.links.new(a, b)
    def tex(s, n, size, data): v = s.new("ShaderNodeVectorMath"); v.operation = "SCALE"; v.inputs[3].default_value = 1 / size; s.to(s.uv.outputs[0], v.inputs[0]); i = s.new("ShaderNodeTexImage"); i.image = image(n, data); s.to(v.outputs[0], i.inputs[0]); return i
    def mix(s, a, b, f, mode="MIX"):
        m = s.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = mode; (s.to(f, m.inputs[0]) if hasattr(f, "links") else setattr(m.inputs[0], "default_value", f))
        for q, i in ((a, 6), (b, 7)): (s.to(q, m.inputs[i]) if hasattr(q, "links") else setattr(m.inputs[i], "default_value", (*q, 1)))
        return m.outputs[2]
    def math(s, op, *a, clamp=False):
        m = s.new("ShaderNodeMath"); m.operation = op; m.use_clamp = clamp
        for k, q in enumerate(a): (s.to(q, m.inputs[k]) if hasattr(q, "links") else setattr(m.inputs[k], "default_value", q))
        return m.outputs[0]
    def layer(s, st, size, tint, lo, hi):
        """colour, smoothness, normal of one texture set"""
        c = s.mix(s.tex(st + "_BaseColor", size, False).outputs[0], tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in tint), 1.0, "MULTIPLY"); k = s.new("ShaderNodeSeparateColor"); a = s.tex(st + "_MaskMap", size, True); s.to(a.outputs[0], k.inputs[0]); sm = s.math("MULTIPLY_ADD", a.outputs[1], hi - lo, lo); return c, sm, s.tex(("Stone" if st in ("BrickOne", "Lime") else st) + "_Normal", size, True).outputs[0], k.outputs[0]
    def done(s, c, sm, n, metal=None): s.to(c, s.b.inputs["Base Color"]); s.to(s.math("SUBTRACT", 1.0, sm), s.b.inputs["Roughness"]); q = s.new("ShaderNodeNormalMap"); s.to(n, q.inputs["Color"]); s.to(q.outputs[0], s.b.inputs["Normal"]); metal and s.to(metal, s.b.inputs["Metallic"])


def plain(name, st, size, tint=(1, 1, 1), lo=0, hi=1): m = Mat(name); c, sm, n, k = m.layer(st, size, tint, lo, hi); m.done(c, sm, n, k)
def smooth(name, c, r): m = Mat(name); m.b.inputs["Base Color"].default_value = (*c, 1); m.b.inputs["Roughness"].default_value = 1 - r


def layers(name, *L):
    m = Mat(name); w = m.new("ShaderNodeSeparateColor"); m.to(m.tex("Patches_Mask", 3.1, True).outputs[0], w.inputs[0]); v = m.new("ShaderNodeSeparateColor"); m.to(m.col.outputs[0], v.inputs[0]); c, sm, n, _ = m.layer(*L[0])
    for k in range(1, len(L)): f = m.math("ADD", w.outputs[k - 1], m.math("MULTIPLY_ADD", v.outputs[k - 1], 2.0, -1.0), clamp=True); a, b, d, _ = m.layer(*L[k]); c, n = m.mix(c, a, f), m.mix(n, d, f); sm = m.math("ADD", m.math("MULTIPLY", sm, m.math("SUBTRACT", 1.0, f)), m.math("MULTIPLY", b, f))
    m.done(c, sm, n)


def cover(name, st, size, rough=.7): m = Mat(name); i = m.tex(st + "_BaseColor", size, False); m.to(i.outputs[0], m.b.inputs["Base Color"]); m.to(i.outputs[1], m.b.inputs["Alpha"]); m.b.inputs["Roughness"].default_value = rough


def board(st, dry, wet, mud, size=4, lo=0.0, hi=.62): return (st, size, dry, lo, hi), (st, size, wet, .18, .80), (st, size, mud, 0, .45)     # dry, wet, splashed with mud: three times the same boards, so that the grain stays


def materials():
    """The entries that HeroSet.Stuff needs for the new slots, and the old ones as they are."""
    lime = ("Lime", 2.1, (.8, .8, .78), 0, .6)
    for n, st, z, a, b in (("Stage_Wall", "Brick", 2.5, (.76, .90, .86), (.55, .645, .625)), ("Stage_Wall1", "Brick", 2.5, (.76, .90, .86), (.55, .645, .625)), ("Stage_Fill", "BrickFill", 1.1, (.78, .81, .80), (.565, .585, .58))): layers(n, (st, z, a, .05, .75), (st, z, b, .22, .62), lime)
    layers("Stage_Ground", ("Cobble", 2, (.8, .8, .8), .2, .98), ("Cobble", 2, (.52, .53, .55), .45, 1), ("Silt", 1.3, (1, 1, 1), .05, .40)); plain("Stage_Brick", "BrickOne", 1.3, (.68, .77, .80)); plain("Stage_Stone", "Stone", 2); plain("Stage_Iron", "Iron", 2); plain("Stage_LampFrame", "Iron", 2); plain("Stage_Rust", "Rust", 1.6); plain("Stage_Wood", "Wood", 2); plain("Stage_Boards", "Boards", 2, hi=.45)
    smooth("Stage_Glass", (.012, .014, .016), .93); smooth("Stage_Black", (.002, .002, .002), .3); smooth("Stage_Rope", (.09, .066, .040), .35); smooth("Stage_LampGlass", (.10, .085, .06), .88); bpy.data.materials["Stage_LampGlass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .16; smooth("Stage_Mantle", (0, 0, 0), .3); b = bpy.data.materials["Stage_Mantle"].node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (1, .62, .26, 1); b.inputs["Emission Strength"].default_value = 900
    for n, a in NEW.items(): layers(n, *a) if isinstance(a[0], tuple) else cover(n, *a[1:]) if a[0] == "cover" else smooth(n, *a[1:]) if a[0] == "smooth" else plain(n, *a)


# colours are written as in HeroSet.cs, that is as sRGB numbers; the rope is linear, as Smooth() wants it
NEW = dict(Stage_ShedPaint=board("Paint", (.89, .89, .88), (.74, .74, .74), (.67, .64, .59)), Stage_ShedTar=board("Tar", (.98, .98, .98), (.87, .87, .88), (.99, .95, .90)), Stage_ShedGrey=board("Grey", (.89, .89, .88), (.74, .74, .75), (.74, .71, .65)),
    Stage_ShedShingle=board("Shingle", (.85, .85, .84), (.71, .72, .72), (.68, .67, .61), 8), Stage_RoofShingle=board("Shingle", (.72, .72, .72), (.62, .62, .63), (.63, .64, .57), 8, .05, .75), Stage_RoofPaper=board("TarPaper", (.95, .95, .95), (.82, .82, .83), (.88, .87, .80), 4, .05, .85), Stage_Footing=board("Stone", (.93, .93, .93), (.77, .77, .77), (.78, .76, .69), 2, 0, .8),
    Stage_TrimSlate=("Paint", 4, (.74, .77, .75), 0, .7), Stage_TrimBrown=("Paint", 4, (.71, .67, .62), 0, .7), Stage_TrimBone=("Paint", 4, (.91, .90, .88), 0, .7), Stage_ShedIron=("Rust", 1.6, (.74, 1, 1), 0, .8), Stage_Pane=("Pane", 1), Stage_Marks=("cover", "Marks", 1), Stage_Net=("cover", "Net", 1), Stage_ShedRope=("smooth", (.045, .036, .026), .3),
    # second round: iron that rusts by vertex red, enamel, net heap, wire and rigging, porcelain, canvas
    Stage_OldIron=(("Iron", 1.2, (.88, .81, .75), 0, .8), ("Rust", 1.2, (.74, .84, .92), 0, .5), ("Rust", 1.2, (.74, .84, .92), 0, .5)), Stage_Sign=("Sign", 1), Stage_Heap=board("Heap", (.97, .97, .97), (.87, .87, .88), (.95, .93, .85), 1), Stage_Cable=("smooth", (.0128, .0122, .0116), .38), Stage_Porcelain=("smooth", (.33, .31, .26), .74), Stage_Sail=("smooth", (.066, .059, .047), .2))


if __name__ == "__main__":
    t0 = time.time(); S.X.fresh(); obs = S.ground(), S.walls(), S.things(), *S.lamp(), S.far(); print("BUILT %.1f s" % (time.time() - t0), {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in obs}, flush=True); materials(); missing = [m.name for o in obs for m in o.data.materials if not m.use_nodes or m.name not in {*NEW, "Stage_Wall", "Stage_Wall1", "Stage_Fill", "Stage_Ground", "Stage_Brick", "Stage_Stone", "Stage_Iron", "Stage_LampFrame", "Stage_Rust", "Stage_Wood", "Stage_Boards", "Stage_Glass", "Stage_Black", "Stage_Rope", "Stage_LampGlass", "Stage_Mantle"}]; print("without a material:", missing)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 16; sc.cycles.device = "CPU"; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = float(os.environ.get("LOOK_EV", -2.3))
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree; e = t.nodes.new("ShaderNodeTexEnvironment"); q = os.path.join(S.OUT, "Textures", "T_Stage_Sky.exr"); e.image = bpy.data.images.load(q if os.path.exists(q) else os.path.join(HOME, "T_Stage_Sky.exr")); mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.pi / 2); co = t.nodes.new("ShaderNodeTexCoord"); t.links.new(co.outputs["Generated"], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], t.nodes["Background"].inputs[0])
    B = lambda v: Vector((-v[0], -v[2], v[1]))
    def light(kind, at, d, power, c): l = bpy.data.lights.new(kind, kind); l.energy = power; l.color = c; o = bpy.data.objects.new(kind, l); sc.collection.objects.link(o); o.location = B(at); o.rotation_euler = B(d).to_track_quat("-Z", "Y").to_euler(); return l
    y, p = math.radians(278), math.radians(50); light("SUN", (0, 20, 0), (math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)), 13, (.87, .87, .90)).angle = .05; light("POINT", (-1.05, 3.24, 4.38), (0, -1, 0), 6300, (1, .66, .36)).shadow_soft_size = .03
    who = S.Piece("Dummy"); who.lathe((0, 0, 0), ((.10, 0), (.12, .3), (.30, .35), (.24, .9), (.19, 1.1), (.27, 1.42), (.09, 1.50), (.07, 1.56), (.11, 1.66), (.09, 1.76), (.0, 1.80)), "Stage_Cable", 20); who = who.object()
    for v in arg[0].split(","):
        who.hide_render = v not in HERO; who.location = B((HERO.get(v, (0, 0))[0], 0, HERO.get(v, (0, 0))[1]))
        eye, d, fov, ratio, near = VIEWS[v]; c = bpy.data.cameras.new(v); o = bpy.data.objects.new(v, c); sc.collection.objects.link(o); o.location = B(eye); o.rotation_euler = B(d).to_track_quat("-Z", "Y").to_euler(); c.sensor_fit = "VERTICAL"; c.angle = math.radians(fov); c.clip_start = near; c.clip_end = 300; sc.camera = o; sc.render.resolution_x = wide if ratio <= .8 else int(wide * .85); sc.render.resolution_y = int(sc.render.resolution_x * ratio); sc.render.filepath = os.path.join(S.OUT, "look_%s.png" % v); t0 = time.time(); bpy.ops.render.render(write_still=True); print("LOOK", v, "%.0f s" % (time.time() - t0), flush=True)
