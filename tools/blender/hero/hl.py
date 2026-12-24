"""Shared Blender helpers: clean scene, GPU rendering, light setups, cameras, contact sheets."""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(REPO, "hero", "work")


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def gpu(samples=64, res=(1000, 1000), denoise=True, transform="AgX", look=None, exposure=0.0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    c = s.cycles
    c.device = "GPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = denoise
    if denoise:
        c.denoiser = "OPTIX"
    c.max_bounces, c.transparent_max_bounces = 8, 32
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.view_settings.view_transform = transform
    if look:
        s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"
    return s


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mesh(name, verts, faces, uv=None, smooth=True, mat=None):
    """uv: list of per-corner (u, v) in face order."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in verts], [], [tuple(int(i) for i in f) for f in faces])
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        lay.data.foreach_set("uv", np.asarray(uv, np.float32).reshape(-1))
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if mat:
        me.materials.append(mat)
    return o


def principled(name, color=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color[:3], 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def srgb(h):
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def subsurf(o, lv=2):
    m = o.modifiers.new("ss", "SUBSURF")
    m.levels = m.render_levels = lv
    return m


def world(color=(0.05, 0.05, 0.055), strength=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    return w


def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None, spread=None):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.color, l.size = power, color, size
    if size_y:
        l.shape, l.size_y = "RECTANGLE", size_y
    if spread:
        l.spread = math.radians(spread)
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def clear_lights():
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)


def lights(kind, center=(0, 0, 1.0), scale=1.0):
    """neutral | side | mood"""
    clear_lights()
    cx, cy, cz = center
    s = scale
    def at(x, y, z):
        return (cx + x * s, cy + y * s, cz + z * s)
    p = s * s
    if kind == "neutral":
        world((0.32, 0.33, 0.35), 0.55)
        area("key", at(-2.2, -3.0, 2.2), center, 2.2 * s, 170 * p, (1.0, 0.97, 0.93))
        area("fill", at(3.0, -2.2, 0.8), center, 2.6 * s, 55 * p, (0.9, 0.95, 1.0))
        area("rim", at(1.6, 3.0, 2.4), center, 1.6 * s, 130 * p, (1.0, 1.0, 1.0))
        area("floor", at(0.2, -0.6, -2.4), center, 3.0 * s, 16 * p, (1.0, 1.0, 1.0))  # what a studio floor throws back
    elif kind == "side":
        world((0.02, 0.02, 0.022), 0.6)
        area("key", at(-3.4, -0.5, 1.1), center, 0.7 * s, 300 * p, (1.0, 0.95, 0.88))
        area("kick", at(2.6, 2.4, 1.4), center, 0.8 * s, 34 * p, (0.75, 0.85, 1.0))
    elif kind == "mood":
        world((0.015, 0.019, 0.021), 1.0)  # night, sky and lamp as grey as the game's camera makes them (white balance, saturation -14)
        area("moon", at(2.4, 2.8, 4.2), center, 1.4 * s, 210 * p, (0.74, 0.81, 0.92))
        area("lamp", at(-2.6, -1.7, 1.9), center, 0.45 * s, 120 * p, (1.0, 0.80, 0.60))
        area("bounce", at(0.5, -3.2, -0.6), center, 2.4 * s, 9 * p, (0.60, 0.67, 0.69))
    return kind


def camera(loc, target, fov=30.0, ortho=None, name="cam", roll=0.0):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = "VERTICAL"
    cd.angle = math.radians(fov)
    cd.clip_start, cd.clip_end = 0.01, 200
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    o = link(bpy.data.objects.new(name, cd))
    o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    o.rotation_euler = q.to_euler()
    if roll:
        o.rotation_euler.rotate_axis("Z", math.radians(roll))
    bpy.context.scene.camera = o
    return o


def orbit(target, dist, yaw, pitch=0.0, fov=30.0, **kw):
    """yaw 0 = from the front (camera at -Y), 90 = from the figure's left (+X)."""
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * dist
    return camera(Vector(target) + d, target, fov, **kw)


def render(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER %s %.1fs" % (os.path.basename(path), time.time() - t), flush=True)
    return path


def pixels(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1]


def sheet(paths, out, cols, pad=6, bg=0.08):
    ims = [pixels(p)[..., :3] for p in paths]
    h, w = max(i.shape[0] for i in ims), max(i.shape[1] for i in ims)
    rows = (len(ims) + cols - 1) // cols
    S = np.full((rows * h + (rows + 1) * pad, cols * w + (cols + 1) * pad, 3), bg, np.float32)
    for k, i in enumerate(ims):
        y, x = pad + (k // cols) * (h + pad), pad + (k % cols) * (w + pad)
        S[y:y + i.shape[0], x:x + i.shape[1]] = i
    save(S, out)
    return out


def save(a, out):
    h, w = a.shape[:2]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = bpy.data.images.new("out", w, h, alpha=False)
    b = np.ones((h, w, 4), np.float32)
    b[..., :a.shape[2]] = a[::-1]
    im.pixels.foreach_set(b.reshape(-1))
    im.filepath_raw = out
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def fast_mesh(name, V, F, UV=None, mat=None, smooth=True):
    """Big meshes: V (n,3), F (m,k) all faces with the same corner count, UV (m,k,2)."""
    V, F = np.asarray(V, np.float32), np.asarray(F, np.int32)
    m, k = F.shape
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.reshape(-1))
    me.loops.add(m * k); me.loops.foreach_set("vertex_index", F.reshape(-1))
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, m * k, k, dtype=np.int32))
    if UV is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(UV, np.float32).reshape(-1))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.full(m, smooth))
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if mat:
        me.materials.append(mat)
    return o


def crop(V, F, UV, keep_v):
    """Keep faces whose corners are all in keep_v (bool per vertex)."""
    fk = keep_v[F].all(1)
    f = F[fk]
    used = np.unique(f)
    m = np.full(len(V), -1, np.int64)
    m[used] = np.arange(len(used))
    return V[used], m[f], (UV[fk] if UV is not None else None), used
