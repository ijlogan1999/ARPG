"""preview.py - small Cycles CPU turnaround renders for review.

Panels: front, side (from character's left), 3/4 from above at the game's
camera pitch (50 deg), composited side by side into one PNG.
"""
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

import bl


def _setup_render(w, h, samples=24, transparent=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX" if "AgX" in [v.identifier for v in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.look = "None"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2


def _world(color=(0.18, 0.19, 0.2), strength=0.6):
    w = bpy.data.worlds.get("PreviewWorld") or bpy.data.worlds.new("PreviewWorld")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*color, 1.0)
    bg.inputs[1].default_value = strength
    bpy.context.scene.world = w


def _lights(center, height):
    objs = []
    for name, loc, energy, size, col in (
        ("key", (-2.2, -3.0, 3.2), 380, 1.5, (1.0, 0.92, 0.82)),
        ("fill", (3.0, -2.0, 1.6), 110, 2.5, (0.85, 0.9, 1.0)),
        ("rim", (1.0, 3.0, 2.8), 300, 1.0, (0.9, 0.95, 1.0)),
    ):
        ld = bpy.data.lights.new("PV_" + name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        o = bpy.data.objects.new("PV_" + name, ld)
        o.location = Vector(loc) * (height / 1.8) + Vector((center.x, center.y, 0))
        _look_at(o, center)
        bl.link(o)
        objs.append(o)
    # ground
    me = bpy.data.meshes.new("PV_ground")
    s = 6.0
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("PV_ground", me)
    mat = bpy.data.materials.new("PV_ground")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.09, 0.085, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    me.materials.append(mat)
    bl.link(g)
    objs.append(g)
    return objs


def _look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def _camera(name, loc, target, ortho=None, lens=50):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    o = bpy.data.objects.new(name, cd)
    o.location = loc
    _look_at(o, target)
    bl.link(o)
    return o


def _load_px(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px


def save_png(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new("tmp_save", w, h, alpha=True)
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def render_turnaround(objects, out_path, height=1.8, panel=(300, 520), samples=24, extra_views=None,
                      silhouette=False, views_only=None):
    """objects: list of objects to show (others hidden). Writes a composite PNG."""
    sc = bpy.context.scene
    keep = set(objects)
    hidden = []
    for o in sc.objects:
        if o not in keep and o.type in {"MESH", "CURVE", "EMPTY", "ARMATURE"}:
            if not o.hide_render:
                hidden.append(o)
                o.hide_render = True
    # bounds
    pts = []
    for o in objects:
        if o.type == "MESH":
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (lo + hi) * 0.5
    H = max(hi.z, height)
    tgt = Vector((center.x, center.y, H * 0.5))
    W = max(hi.x - lo.x, hi.y - lo.y)
    if panel[0] > panel[1]:
        ortho = max(W * 1.08, H * 1.12 * panel[0] / panel[1])
    else:
        ortho = max(H * 1.08, W * 1.08 * panel[1] / panel[0])
    _world((0.16, 0.17, 0.18), 0.5) if not silhouette else _world((1.0, 1.0, 1.0), 1.0)
    aux = _lights(center, H)
    views = [
        ("front", _camera("PV_front", tgt + Vector((0, -6, 0)), tgt, ortho=ortho)),
        ("side", _camera("PV_side", tgt + Vector((6, 0, 0)), tgt, ortho=ortho)),
    ]
    # game camera: pitch 50 deg, yaw 45 deg, 16 m, FOV 30 -> tight crop via lens
    pitch, yaw, dist = math.radians(50), math.radians(45 + 180 + 30), 16.0
    loc = tgt + Vector((math.sin(yaw) * math.cos(pitch) * dist * -1, -math.cos(yaw) * math.cos(pitch) * dist * -1, 0))
    loc = Vector((tgt.x + dist * math.cos(pitch) * math.sin(math.radians(-30)), tgt.y - dist * math.cos(pitch) * math.cos(math.radians(-30)), tgt.z + dist * math.sin(pitch)))
    views.append(("iso", _camera("PV_iso", loc, tgt, lens=50 * 16.0 / 5.5 * (1.8 / H) * 0.95)))
    q = Vector((-math.sin(math.radians(35)), -math.cos(math.radians(35)), 0.35)).normalized()
    views.append(("iso3q", _camera("PV_iso3q", tgt + q * 6, tgt, ortho=ortho)))
    for v in extra_views or []:
        views.append(v)
    if views_only:
        for name, cam in views:
            if name not in views_only:
                bpy.data.objects.remove(cam, do_unlink=True)
        views = [v for v in views if v[0] in views_only]
    else:
        bpy.data.objects.remove(views[3][1], do_unlink=True)
        views = views[:3] + views[4:]
    _setup_render(panel[0], panel[1], samples, transparent=False)
    if silhouette:
        for a in aux:
            a.hide_render = True
        bpy.context.scene.view_settings.view_transform = "Standard"
    tmp = tempfile.mkdtemp()
    panels = []
    for name, cam in views:
        sc.camera = cam
        p = os.path.join(tmp, name + ".png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        panels.append(_load_px(p))
    comp = np.concatenate(panels, axis=1)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    save_png(comp, out_path)
    # cleanup
    for _, cam in views:
        bpy.data.objects.remove(cam, do_unlink=True)
    for o in aux:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in hidden:
        o.hide_render = False
    return out_path


def render_object_grid(objects, out_path, cols=3, panel=(320, 240), samples=24, view_dir=(1, 0.35, 0.25)):
    """One panel per object (others hidden), side-ish view, ortho fit."""
    sc = bpy.context.scene
    for o in objects:
        o.hide_render = True
    _world((0.16, 0.17, 0.18), 0.6)
    aux = _lights(Vector((0, 0, 0)), 0.6)
    aux[-1].hide_render = True  # no ground
    _setup_render(panel[0], panel[1], samples)
    tmp = tempfile.mkdtemp()
    tiles = []
    for i, o in enumerate(objects):
        o.hide_render = False
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        c = (lo + hi) / 2
        ext = max((hi - lo).length * 0.9, 0.1)
        d = Vector(view_dir).normalized()
        cam = _camera("PV_obj", c + d * 3.0, c, ortho=ext * 1.05)
        for L in aux[:-1]:
            L.location = c + (L.location - Vector((0, 0, 0))).normalized() * 3.0
            _look_at(L, c)
        sc.camera = cam
        p = os.path.join(tmp, f"o{i}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        tiles.append(_load_px(p))
        bpy.data.objects.remove(cam, do_unlink=True)
        o.hide_render = True
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.concatenate(tiles[r * cols:(r + 1) * cols], axis=1) for r in range(len(tiles) // cols)]
    save_png(np.concatenate(rows[::-1], axis=0), out_path)
    for o in aux:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in objects:
        o.hide_render = False
