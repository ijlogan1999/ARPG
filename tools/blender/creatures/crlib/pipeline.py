"""Finishing pipeline: UVs, skinning, LODs, shape keys, FBX export, previews, manifest fragment."""
import json
import math
import os
import bpy
import numpy as np
from mathutils import Vector

from . import core, mats, rig, textures

REPO = textures.REPO
ART_DIR = os.path.join(REPO, "Assets", "Art", "Creatures")
PREVIEW_DIR = os.path.join(REPO, "docs", "art_previews", "creatures")

_enemies = None


def enemy_data(eid):
    global _enemies
    if _enemies is None:
        with open(os.path.join(REPO, "Assets", "Data", "enemies.json")) as f:
            _enemies = {e["id"]: e for e in json.load(f)["enemies"]}
    return _enemies.get(eid, {})


def rel(p):
    return os.path.relpath(p, REPO).replace(os.sep, "/")


# ----------------------------------------------------------------------------- LOD
def make_lod(ob, ratio, name, symmetry=False):
    lod = ob.copy()
    lod.data = ob.data.copy()
    lod.name = name
    lod.data.name = name
    core.link(lod)
    for m in list(lod.modifiers):
        lod.modifiers.remove(m)
    m = lod.modifiers.new("dec", "DECIMATE")
    m.decimate_type = "COLLAPSE"
    m.ratio = ratio
    m.use_collapse_triangulate = True
    if symmetry:
        m.use_symmetry = True
        m.symmetry_axis = "X"
    core.apply_modifiers(lod)
    return lod


# ----------------------------------------------------------------------------- export
def export_fbx(path, objects):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"ARMATURE", "MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=False, use_space_transform=True, add_leaf_bones=False,
        primary_bone_axis="Y", secondary_bone_axis="X",
        use_armature_deform_only=False,  # keep Root + sockets (non-deform) in the file
        bake_anim=False, mesh_smooth_type="FACE", use_mesh_modifiers=False,
        use_triangles=False, path_mode="RELATIVE", embed_textures=False,
        use_custom_props=False, armature_nodetype="NULL", use_tspace=True)


# ----------------------------------------------------------------------------- preview
def _hide(objs, hidden):
    for o in objs:
        o.hide_render = hidden


def _world():
    w = bpy.data.worlds.new("preview")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.05, 0.06, 0.07, 1)
    bg.inputs["Strength"].default_value = 1.0
    bpy.context.scene.world = w


def _preview_rig(bounds, ref_pos=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast" if False else "None"
    sc.view_settings.exposure = 0.3
    _world()
    lo, hi = bounds
    size = hi - lo
    ext = max(size)
    # ground
    me = bpy.data.meshes.new("ground")
    g = ext * 4 + 6
    me.from_pydata([(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [], [(0, 1, 2, 3)])
    gr = bpy.data.objects.new("ground", me)
    core.link(gr)
    gm = bpy.data.materials.new("ground"); gm.use_nodes = True
    b = gm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.035, 0.038, 0.04, 1)
    b.inputs["Roughness"].default_value = 0.35
    me.materials.append(gm)
    # reference human box 1.8 m
    rb = bpy.data.meshes.new("ref")
    import bmesh
    bm = bmesh.new()
    core.box(bm, (0, 0, 0.9), (0.45, 0.25, 1.8))
    bm.to_mesh(rb); bm.free()
    ref = bpy.data.objects.new("ref_human_1.8m", rb)
    off = max(hi[0], hi[1], -lo[0], -lo[1]) * 0.8 + 0.3
    ref.location = ref_pos if ref_pos is not None else (off, off, 0)
    core.link(ref)
    rm = bpy.data.materials.new("ref"); rm.use_nodes = True
    b = rm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.25, 0.22, 0.18, 1)
    b.inputs["Roughness"].default_value = 0.8
    rb.materials.append(rm)
    # lights
    def sun(name, rot, strength, col):
        l = bpy.data.lights.new(name, "SUN"); l.energy = strength; l.color = col; l.angle = math.radians(8)
        o = bpy.data.objects.new(name, l); o.rotation_euler = [math.radians(a) for a in rot]; core.link(o)
    sun("key", (50, 0, -20), 3.2, (1.0, 0.92, 0.82))
    sun("rim", (60, 0, 160), 2.5, (0.62, 0.72, 0.9))
    sun("fill", (70, 0, 100), 0.6, (0.7, 0.75, 0.85))
    cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_d); core.link(cam)
    sc.camera = cam
    return cam, ref


def _frame(cam, pts, direction, res=(640, 640)):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    d = Vector(direction).normalized()
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    m = cam.matrix_world.to_3x3()
    right = m @ Vector((1, 0, 0)); up = m @ Vector((0, 1, 0))
    P = np.array(pts)
    xs = P @ np.array(right); ys = P @ np.array(up)
    cx = (xs.min() + xs.max()) / 2; cy = (ys.min() + ys.max()) / 2
    span = max(xs.max() - xs.min(), (ys.max() - ys.min()) * res[0] / res[1]) * 1.12
    cam.data.ortho_scale = span
    center = right * cx + up * cy
    cam.location = Vector(center) + d * 60
    cam.data.clip_end = 200


def eval_points(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = o.matrix_world
        pts.extend([mw @ v.co for v in me.vertices])
        ev.to_mesh_clear()
    return np.array(pts)


def render_previews(eid, mesh_objs, hide_objs=(), tag="", views=("iso", "side"), arm_ob=None, view_poses=None,
                    extra_objs=(), ground_snap=True, ref_pos=None, res=(640, 640)):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    _hide(hide_objs, True)
    def posefor(v):
        if arm_ob is not None and view_poses and v in view_poses:
            rig.clear_pose(arm_ob)
            rig.apply_pose(arm_ob, view_poses[v])
        if arm_ob is not None and ground_snap:
            arm_ob.location.z = 0.0
            bpy.context.view_layer.update()
            arm_ob.location.z = -float(eval_points(mesh_objs)[:, 2].min())
            bpy.context.view_layer.update()
    allpts = []
    for v in views:
        posefor(v)
        allpts.append(eval_points(list(mesh_objs) + list(extra_objs)))
    pts = np.vstack(allpts)
    lo, hi = pts.min(0), pts.max(0)
    before = set(bpy.data.objects)
    cam, ref = _preview_rig((lo, hi), ref_pos)
    preview_objs = [o for o in bpy.data.objects if o not in before]
    allp = np.vstack([pts, np.array([[ref.location.x + sx * 0.225, ref.location.y + sy * 0.125, z]
                                     for sx in (-1, 1) for sy in (-1, 1) for z in (0, 1.8)])])
    out = []
    pitch = math.radians(50)
    dirs = {
        "iso": (math.cos(pitch) * math.sin(math.radians(45)), -math.cos(pitch) * math.cos(math.radians(45)), math.sin(pitch)),
        "side": (1.0, 0.0, 0.08),
        "front": (0.0, -1.0, 0.1),
        "top": (0.0, -0.05, 1.0),
    }
    for vi, v in enumerate(views):
        posefor(v)
        close = v.endswith("_close")
        ref.hide_render = close
        vp = allpts[vi] if close else np.vstack([allpts[vi], allp[-8:]])
        _frame(cam, vp, dirs[v.replace("_close", "")], res=res)
        p = os.path.join(PREVIEW_DIR, f"{eid}{tag}_{v}.png")
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append(rel(p))
    _hide(hide_objs, False)
    for o in preview_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    return out


# ----------------------------------------------------------------------------- manifest
def write_fragment(eid, frag):
    d = os.path.join(ART_DIR, eid)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"{eid}.creature.json"), "w") as f:
        json.dump(frag, f, indent=2, sort_keys=False)
        f.write("\n")


def measure(objs):
    pts = eval_points(objs)
    lo, hi = pts.min(0), pts.max(0)
    return {"height_m": round(float(hi[2] - max(lo[2], 0.0)), 3),
            "length_m": round(float(hi[1] - lo[1]), 3),
            "width_m": round(float(hi[0] - lo[0]), 3)}


def sockets(arm_ob):
    return sorted(b.name for b in arm_ob.data.bones if not b.use_deform and b.name != "Root")


def finish(eid, builder, arm_ob, *, group_bones=None, default_bones=None, rigid_groups=(), bone_radius=None,
           lod_ratio=0.5, symmetry=False, shape_fn=None, rig_type="humanoid", pose=None, notes="",
           file_tag="", extra_manifest=None, preview_views=("iso", "side"), weight_power=4.0,
           smooth_iters=6, view_poses=None, extra_objs=(), export_extra=(), lod_fn=None):
    """Build mesh from builder, skin to arm_ob, make LOD1, export FBX, render previews, write fragment."""
    name = f"{eid}{file_tag}"
    lod0, slot_keys = core.build_mesh(builder, name + "_LOD0", mats.get)
    core.box_uv(lod0)
    rig.skin(lod0, arm_ob, group_bones=group_bones, default_bones=default_bones, rigid_groups=rigid_groups,
             bone_radius=bone_radius, power=weight_power, smooth_iters=smooth_iters)
    lod1 = lod_fn(lod0, name + "_LOD1") if lod_fn else make_lod(lod0, lod_ratio, name + "_LOD1", symmetry=symmetry)
    keys = []
    if shape_fn:
        for o in (lod0, lod1):
            keys = shape_fn(o) or keys
    for o in (lod0, lod1):
        rig.strip_helper_groups(o)
    for o in (lod0, lod1):
        rig.bind(o, arm_ob)
    arm_ob.name = "Armature"
    arm_ob.data.name = "Armature"
    fbx = os.path.join(ART_DIR, eid, f"{name}.fbx")
    export_fbx(fbx, [arm_ob, lod0, lod1] + list(export_extra))
    dims_rest = measure([lod0])
    # preview pose
    if pose:
        rig.apply_pose(arm_ob, pose)
    dims_pose = measure([lod0])
    prev = render_previews(eid, [lod0], hide_objs=[lod1, arm_ob], tag=file_tag, views=preview_views,
                           arm_ob=arm_ob, view_poses=view_poses, extra_objs=extra_objs)
    ed = enemy_data(eid)
    frag = {
        "enemy_id": eid,
        "name": ed.get("name", eid),
        "file": rel(fbx),
        "variant": file_tag.strip("_") or "base",
        "spec_size_m": ed.get("size_m"),
        "spec_size_note": ed.get("size_note", ""),
        "measured_rest": dims_rest,
        "measured_preview_pose": dims_pose,
        "tris": {"LOD0": core.tri_count(lod0), "LOD1": core.tri_count(lod1)},
        "lod_meshes": [lod0.name, lod1.name],
        "rig": rig_type,
        "bones": len(arm_ob.data.bones),
        "deform_bones": sum(1 for b in arm_ob.data.bones if b.use_deform),
        "sockets": sockets(arm_ob),
        "materials": [mats.mat_name(k) for k in slot_keys],
        "shape_keys": keys,
        "previews": prev,
        "hallucination_variant": "material swap: all slots -> phantom material (VFX), no separate model",
        "notes": notes,
    }
    if extra_manifest:
        frag.update(extra_manifest)
    return frag, lod0, lod1


def save_fragments(eid, frags):
    write_fragment(eid, {"enemy_id": eid, "variants": frags})
