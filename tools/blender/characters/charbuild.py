"""charbuild.py - assemble, skin, LOD, export and preview one character."""
import json
import math
import os
import time

import bpy
import numpy as np
from mathutils import Matrix

import anatomy
import bl
import garments as G
import materials
import preview
import rig
import sdf
import weights

BODY_H = 0.004


def log(*a):
    print("[charart]", *a, flush=True)


def build_body(lm, tris, name="Body"):
    model = anatomy.body_model(lm)
    v, q = sdf.mesh_model(model, h=BODY_H)
    obj = bl.mesh_from_arrays(name, v, q)
    bl.remove_small_islands(obj, 200)
    bl.smooth_mesh(obj, 0.5, 2)
    bl.decimate_to(obj, tris)
    bl.shade_smooth(obj)
    return obj, model


def build_garment(g, ctx):
    if g.mesh_fn is not None:
        obj = g.mesh_fn()
        obj.name = g.name
        obj.data.name = g.name
        if g.xform is not None:
            obj.data.transform(Matrix(g.xform.tolist()))
        return obj
    pieces = []
    for model, mat, h in g.parts:
        v, q = sdf.mesh_model(model, h, symmetric_x=g.symmetric)
        if not len(q):
            log("  (empty part)", g.name, mat)
            continue
        o = bl.mesh_from_arrays(g.name + "_part", v, q)
        bl.remove_small_islands(o, 12)
        bl.smooth_mesh(o, 0.5, g.smooth)
        o.data.materials.append(bpy.data.materials[mat])
        pieces.append(o)
    if not pieces:
        return None
    obj = pieces[0]
    if len(pieces) > 1:
        bl.select_only(obj)
        for p in pieces[1:]:
            p.select_set(True)
        bpy.ops.object.join()
    obj.name = g.name
    obj.data.name = g.name
    if g.xform is not None:
        obj.data.transform(Matrix(g.xform.tolist()))
    bl.decimate_to(obj, g.tris, symmetric=g.symmetric)
    bl.shade_smooth(obj)
    return obj


def weight_garment(obj, g, body, names):
    mode = g.weights[0]
    if mode == "rigid":
        W = np.zeros((len(obj.data.vertices), len(names)))
        W[:, names.index(g.weights[1])] = 1.0
    else:
        W = weights.transfer(body, obj, names)
        if mode == "skirt":
            _, top, bot, alpha = g.weights
            W = weights.skirt_blend(obj, names, W, top, bot, max_alpha=alpha)
            W = weights.smooth(obj, W, 4, 0.5)
        else:
            W = weights.smooth(obj, W, 1, 0.3)
    weights.write(obj, names, W)


def make_lod(obj, ratio=0.5):
    lod = obj.copy()
    lod.data = obj.data.copy()
    bl.link(lod)
    for m in list(lod.modifiers):
        lod.modifiers.remove(m)
    mod = lod.modifiers.new("dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    mod.vertex_group_factor = 0.0
    bl.apply_modifier(lod, mod)
    return lod


def export_fbx(path, objs, arm, bake_anim=False, deform_only=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs + [arm]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_ALL", global_scale=1.0, apply_unit_scale=False,
        axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
        use_armature_deform_only=deform_only, armature_nodetype="NULL",
        bake_anim=bake_anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.05 if not objs else 0.0,
        mesh_smooth_type="FACE", use_mesh_modifiers=False, use_tspace=False,
        path_mode="STRIP", embed_textures=False, use_custom_props=False,
    )


def socket_table(arm):
    out = {}
    for nm in ("prop_r", "prop_l", "hip_socket_l", "hip_socket_r", "spine_socket_back", "HeadTop_End"):
        b = arm.data.bones[nm]
        out[nm] = dict(parent=b.parent.name, head_blender=[round(c, 4) for c in b.head_local],
                       head_unity=[round(-b.head_local.x, 4), round(b.head_local.z, 4), round(-b.head_local.y, 4)])
    return out


def build_character(spec, out_root, preview_dir, do_preview=True, samples=24):
    """spec: dict(id, name, kind, variant, height, build, overrides, skin, body_tris, recipe)."""
    t0 = time.time()
    bl.reset_scene()
    materials.SPECS.clear()
    materials._cache.clear()
    cid = spec["id"]
    lm = anatomy.Landmarks(spec["variant"], spec["height"], spec.get("build", 1.0), spec.get("overrides"))
    body, model = build_body(lm, spec.get("body_tris", 14000))
    skin = materials.make(f"M_{cid}_Skin", "Skin", spec.get("skin", "#B98A72"))
    body.data.materials.append(skin)
    arm = rig.build_armature(lm)
    rig.skin_auto(body, arm)
    names = rig.deform_bones(arm)
    ctx = G.Ctx(lm, model, body)
    ctx.body_verts = np.array([v.co[:] for v in body.data.vertices])
    garments = spec["recipe"](ctx, cid) if spec.get("recipe") else []
    objs = []
    covers = []
    for g in garments:
        tg = time.time()
        o = build_garment(g, ctx)
        if o is None:
            continue
        weight_garment(o, g, body, names)
        objs.append(o)
        if g.covers:
            covers.append((o, g.covers))
        log(f"  {cid}.{g.name}: {bl.tri_count(o)} tris ({time.time() - tg:.1f}s)")
    if covers:
        faces = weights.covered_body_faces(body, covers, 0.06)
        if faces:
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(body.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in faces], context="FACES")
            loose = [v for v in bm.verts if not v.link_faces]
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
            bm.to_mesh(body.data)
            bm.free()
    all_objs = [body] + objs
    for o in all_objs:
        bl.uv_world_scale(o)
        rig.bind(o, arm)
    # LODs
    lod0, lod1 = [], []
    for o in all_objs:
        l1 = make_lod(o, 0.5)
        rig.bind(l1, arm)
        base = o.name
        o.name = base + "_LOD0"
        o.data.name = o.name
        l1.name = base + "_LOD1"
        l1.data.name = l1.name
        lod0.append(o)
        lod1.append(l1)
    tri0 = sum(bl.tri_count(o) for o in lod0)
    tri1 = sum(bl.tri_count(o) for o in lod1)
    rel = f"Assets/Art/Characters/{spec.get('folder', cid)}/{cid}.fbx"
    export_fbx(os.path.join(out_root, rel), lod0 + lod1, arm)
    info = dict(
        id=cid, name=spec["name"], kind=spec["kind"], body_variant=spec["variant"],
        file=rel, height_m=round(lm.height, 3), tris_lod0=tri0, tris_lod1=tri1,
        parts={o.name.replace("_LOD0", ""): bl.tri_count(o) for o in lod0},
        materials=list(materials.SPECS.values()),
        sockets=socket_table(arm), bones=len(arm.data.bones), deform_bones=len(names),
        lods={"LOD0": "suffix _LOD0 (100%)", "LOD1": "suffix _LOD1 (50%)"},
        notes=spec.get("notes", ""),
        colour_variants=spec.get("variants", None),
    )
    log(f"{cid}: LOD0 {tri0} tris, LOD1 {tri1} tris, {time.time() - t0:.0f}s")
    if do_preview:
        materials.preview_mode(True)
        for o in lod1:
            o.hide_render = True
        extra = spec.get("preview_props")
        if extra:
            extra(arm)
        rig.pose_relaxed(arm, **spec.get("preview_pose", {}))
        shown = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]
        preview.render_turnaround(shown, os.path.join(preview_dir, f"{cid}.png"), height=lm.height, samples=samples)
        rig.reset_pose(arm)
        materials.preview_mode(False)
    if spec.get("save_blend"):
        bpy.ops.wm.save_as_mainfile(filepath=spec["save_blend"])
    return info, arm, lod0
