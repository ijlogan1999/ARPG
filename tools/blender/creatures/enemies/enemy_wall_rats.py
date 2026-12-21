"""Wall-Rats (enemy_wall_rats) - 0.3 m swarm unit (GPU-instanced, VAT) + crack spawner prop.

Silhouette: rats, many, moving as a carpet.
Wrong: tails have too many joints (12 visible knuckles, tail_01..12 bones); the front feet are tiny
human hands; gnawed ears; eyes that reflect no light (EyeDark, smoothness 0 in the undercroft).
Unit budget 300-600 tris (ART 8). The crack spawner is a wall-mounted prop with a `spawn_point` empty.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import bpy
import bmesh
import numpy as np
from crlib import core, rig, pipeline, quad, mats
from crlib.quad import P

EID = "enemy_wall_rats"


def crack_spawner():
    """Wall crack (1.1 x 0.8 m footprint on a wall plane at y=0, wall normal -Y) with broken lath and dark hole."""
    rng = np.random.default_rng(31)
    objs = []
    # dark jagged hole (slightly recessed void)
    bm = bmesh.new()
    n = 18
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        r = 0.22 + 0.12 * rng.random() + (0.12 if k in (3, 4, 12) else 0.0)
        pts.append((r * 1.3 * math.cos(a), 0.0, 0.28 + r * math.sin(a) * 0.9))
    rim = [bm.verts.new(p) for p in pts]
    back = [bm.verts.new((p[0] * 0.6, 0.12, 0.28 + (p[2] - 0.28) * 0.6)) for p in pts]
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((rim[k], rim[k2], back[k2], back[k]))
    bm.faces.new(list(reversed(back)))
    void = _obj(bm, "crack_void", "EyeDark")
    # broken plaster chunks around the rim
    bm = bmesh.new()
    for k in range(n):
        p = np.array(pts[k]) * np.array([1.08, 1, 1]) + np.array([0, -0.02, 0])
        p[2] = 0.28 + (p[2] - 0.28) * 1.08
        core.ellipsoid(bm, p, (0.05 + 0.04 * rng.random(), 0.018, 0.04 + 0.03 * rng.random()),
                       rot=(0, rng.random() * 90, 0), segs=6, rings=4)
    plaster = _obj(bm, "crack_plaster", "BonePlaster")
    # snapped lath strips across the hole + horsehair
    bm = bmesh.new()
    for z, (x0, x1) in ((0.18, (-0.45, -0.05)), (0.3, (0.1, 0.5)), (0.42, (-0.5, -0.15)), (0.42, (0.05, 0.45))):
        core.box(bm, P((x0 + x1) / 2, 0.05, z), (x1 - x0, 0.012, 0.035), rot=(0, rng.uniform(-12, 12), 0))
    lath = _obj(bm, "crack_lath", "Wood")
    bm = bmesh.new()
    for k in range(12):
        c = P(rng.uniform(-0.3, 0.3), 0.0, 0.28 + rng.uniform(-0.2, 0.2))
        core.tube(bm, [c, c + P(rng.uniform(-0.1, 0.1), -0.04, rng.uniform(-0.12, 0.0))], [0.003, 0.001], sides=3, smooth=1)
    hair = _obj(bm, "crack_horsehair", "Hair")
    objs = [void, plaster, lath, hair]
    with bpy.context.temp_override(active_object=void, selected_editable_objects=objs, object=void):
        bpy.ops.object.join()
    void.name = void.data.name = "enemy_wall_rats_crack_spawner"
    sp = bpy.data.objects.new("spawn_point", None)
    sp.location = (0, 0.05, 0.25)
    core.link(sp)
    sp.parent = void
    return void, sp


def _wall_bm():
    bm = bmesh.new()
    for c, sz in (((-0.85, 0.15, 0.9), (0.8, 0.3, 1.8)), ((0.85, 0.15, 0.9), (0.8, 0.3, 1.8)),
                  ((0.0, 0.15, 1.25), (0.9, 0.3, 1.1))):
        core.box(bm, c, sz)
    return bm


def _obj(bm, name, mkey):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    core.link(ob)
    me.materials.append(mats.get(mkey))
    core.box_uv(ob)
    return ob


def build():
    core.reset_scene()
    S = 1.0  # body ~0.3 m nose to rump
    spine = [P(0, 0.1, 0.065), P(0, 0.02, 0.075), P(0, -0.06, 0.07)]
    neck = [P(0, -0.1, 0.07)]
    head = [P(0, -0.1, 0.07), P(0, -0.19, 0.045)]
    tail = [P(0, 0.12 + 0.03 * k, 0.05 - 0.004 * k + 0.012 * math.sin(k * 0.9)) for k in range(1, 13)]
    tail = [p + P(0.012 * math.sin(k * 0.7), 0, 0) for k, p in enumerate(tail)]
    legs = {}
    for side, sx in (("l", 1), ("r", -1)):
        legs["f" + side] = [P(0.025 * sx, -0.06, 0.05), P(0.035 * sx, -0.07, 0.02), P(0.035 * sx, -0.085, 0.004)]
        legs["b" + side] = [P(0.03 * sx, 0.08, 0.05), P(0.045 * sx, 0.1, 0.02), P(0.045 * sx, 0.075, 0.004)]
    L = dict(spine=spine, neck=neck, head=head, tail=tail, legs=legs)
    arm = rig.make_armature(quad.quad_specs(L))
    b = core.Builder()
    fur = b.group("fur", "FurRat", voxel=0.006, disp=0.002, disp_scale=0.02, budget=210)
    core.tube(fur, [P(0, 0.13, 0.05), P(0, 0.08, 0.065), P(0, 0.0, 0.07), P(0, -0.07, 0.065), P(0, -0.12, 0.06),
                    P(0, -0.2, 0.04)],
              [(0.025, 0.02), (0.045, 0.045), (0.042, 0.045), (0.032, 0.035), (0.026, 0.028), (0.006, 0.006)], sides=10, smooth=2)
    for leg, pts in legs.items():
        core.tube(fur, [pts[0] + P(0, 0, 0.015)] + pts[1:], [0.014, 0.008, 0.006], sides=5, smooth=1)
    ears = b.group("ears", "FurRat", remesh=False, budget=0)
    for sx in (1, -1):
        c = head[0] + P(0.022 * sx, 0.005, 0.03)
        core.ellipsoid(ears, c, (0.013, 0.004, 0.014), rot=(0, 0, 25 * sx), segs=5, rings=3)
    tailg = b.group("tail", "FurRat", remesh=False, budget=0)
    tp = [P(0, 0.12, 0.052)] + tail
    pts, rr = [], []
    for k in range(len(tp) - 1):  # knuckle bulge at every joint: too many joints
        rk = 0.0065 * (1 - 0.06 * k)
        pts += [tp[k], (tp[k] + tp[k + 1]) / 2]
        rr += [rk * 1.5, rk * 0.8]
    pts.append(tp[-1]); rr.append(0.002)
    core.tube(tailg, pts, rr, sides=3, smooth=1)
    hands = b.group("hands", "SkinPallid", remesh=False, budget=0)
    for side in ("l", "r"):
        sx = 1 if side == "l" else -1
        w = legs["f" + side][-1]
        for f in range(4):
            a = math.radians(-30 + 20 * f)
            d = P(math.sin(a) * sx * 0.5, -math.cos(a), 0)
            core.tube(hands, [w, w + d * 0.012], [0.0018, 0.0014], sides=3, smooth=1)
        core.tube(hands, [w, w + P(0.012 * sx, -0.002, 0.002)], [0.002, 0.0015], sides=3, smooth=1)  # thumb
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0)
    for sx in (1, -1):
        core.ellipsoid(eyes, head[0] + P(0.019 * sx, -0.035, 0.012), (0.006, 0.006, 0.006), segs=5, rings=3)
    allb = quad.bones(arm, "pelvis", "spine", "neck", "head", "jaw", "leg_")
    gb = {"fur": allb, "ears": ["head"], "tail": quad.bones(arm, "tail", "pelvis"), "hands": quad.bones(arm, "leg_f"),
          "eyes": ["head"]}
    crack, sp = crack_spawner()
    crack.hide_render = True
    pose = [("tail_03", (0, 0, 1), 25), ("tail_06", (0, 0, 1), -35), ("tail_09", (0, 0, 1), 30), ("head", (0, 0, 1), 15)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("ears", "eyes"), pose=pose, rig_type="custom_quadruped",
        weight_power=6.0, smooth_iters=2, preview_views=("iso", "side", "iso_close"),
        notes="Single swarm unit; GPU-instanced with a vertex animation texture (VAT) baked from this rig "
              "(root, pelvis, spine_01..02, neck_01, head, jaw, tail_01..12, leg_{fl,fr,bl,br}_01..02). "
              "Front paws are tiny human hands (pallid skin). Eyes M_Cr_EyeDark (no reflections). "
              "Rat-king knots / synchronized waves are VAT + instancing, not separate meshes.")
    crack.location = (0, 0, 0); crack.rotation_euler = (0, 0, 0)
    crack.hide_render = False
    lod0.hide_render = True
    wall = _obj(_wall_bm(), "preview_wall", "BonePlaster")  # preview-only backdrop with the hole cut out
    crack.rotation_euler = (0, 0, math.radians(90)); wall.rotation_euler = (0, 0, math.radians(90))
    prev = pipeline.render_previews(EID, [crack], tag="_crack_spawner", views=("iso",), extra_objs=[wall])
    bpy.data.objects.remove(wall, do_unlink=True)
    crack.rotation_euler = (0, 0, 0)
    frag["previews"] += prev
    path = os.path.join(pipeline.ART_DIR, EID, f"{EID}_crack_spawner.fbx")
    pipeline.export_fbx(path, [crack, sp])
    frag["props"] = [{"file": pipeline.rel(path), "tris": core.tri_count(crack), "rig": "none (static prop)",
                      "sockets": ["spawn_point (empty, rats emerge along -Y)"],
                      "materials": ["M_Cr_EyeDark", "M_Cr_BonePlaster", "M_Cr_Wood", "M_Cr_Hair"],
                      "notes": "Mount flush on a wall: local -Y = out of the wall, origin at floor level."}]
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
