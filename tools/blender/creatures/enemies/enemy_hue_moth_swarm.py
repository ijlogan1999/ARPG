"""Hue-Moth Swarm (enemy_hue_moth_swarm) - cloud 2-3 m (2.5 m), custom cluster rig + moth unit.

Silhouette: a churning cloud of thumb-sized moths, lit from within (VFX-driven).
Wrong: when it hovers still the moths arrange into a FACE that the player has never met
(shape key `face_form` moves every moth onto a face relief; eye/mouth holes stay empty).
Wings dusted with the Hue (M_Hue spot on every wing).
Deliverables: <id>.fbx = cloud proxy (220 moths LOD0 / 110 LOD1, cloud_01..08 cluster bones + face_form)
for the hero read; <id>_unit.fbx = single moth (body, wing_l, wing_r) for GPU particle meshes.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Euler, Vector
from crlib import core, rig, pipeline, mats, shapes
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_hue_moth_swarm"
N_MOTH = 220
CENTER = P(0, 0, 1.35)


def moth(bm_wing, bm_body, bm_hue, mat, span=0.065):
    """One moth in local space (+X right wing, -Y head), transformed by mat."""
    h = span / 2
    def tv(bm, co):
        return bm.verts.new(mat @ Vector(co))
    for sx in (1, -1):
        a = tv(bm_wing, (0.002 * sx, -0.008, 0)); b = tv(bm_wing, (h * sx, -0.014, 0.004))
        c = tv(bm_wing, (h * 0.9 * sx, 0.006, 0.002)); d = tv(bm_wing, (0.003 * sx, 0.01, 0))
        e = tv(bm_wing, (h * 0.55 * sx, 0.02, 0.0))
        bm_wing.faces.new((a, b, c, d) if sx > 0 else (d, c, b, a))
        bm_wing.faces.new((d, c, e) if sx > 0 else (e, c, d))
        p = (h * 0.6 * sx, -0.004, 0.0035)
        q = [tv(bm_hue, (p[0] + 0.006 * math.cos(t), p[1] + 0.006 * math.sin(t), p[2])) for t in (0, 2.1, 4.2)]
        bm_hue.faces.new(q if sx > 0 else list(reversed(q)))
    m4 = Matrix(mat)
    core.ellipsoid(bm_body, m4 @ Vector((0, 0, 0)), (0.004, 0.014, 0.004),
                   rot=tuple(math.degrees(a) for a in m4.to_euler()), segs=5, rings=3)


def cloud_positions(rng, n):
    pts = []
    while len(pts) < n:
        p = rng.uniform(-1, 1, 3)
        if np.linalg.norm(p) <= 1:
            pts.append(CENTER + p * P(1.25, 1.25, 0.95) * (0.35 + 0.65 * np.linalg.norm(p)))
    return pts


def face_targets(n):
    """A stranger's face drawn by moths (vertical relief facing -Y, ~0.9 x 1.25 m): outline, brows, eye rims,
    nose, mouth and cheekbones as lines; the rest of the moths fill the forehead/cheeks sparsely. Eyes and the
    mouth stay empty holes."""
    W, Hh = 0.45, 0.62
    z0 = CENTER[2] + 0.1
    lines = []
    def ln(pts):
        lines.extend(pts)
    ln([(W * math.cos(t), Hh * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 44, endpoint=False)])
    for sx in (1, -1):
        ln([(sx * 0.17 + 0.09 * math.cos(t), 0.12 + 0.055 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
        ln([(sx * (0.08 + 0.2 * u), 0.25 + 0.04 * math.sin(u * math.pi)) for u in np.linspace(0, 1, 8)])
        ln([(sx * (0.2 + 0.12 * u), -0.08 - 0.05 * u) for u in np.linspace(0, 1, 5)])
    ln([(0.012 * math.sin(u * 6), 0.12 - 0.3 * u) for u in np.linspace(0, 1, 8)] + [(-0.04, -0.19), (0.04, -0.19)])
    ln([(0.16 * math.cos(t), -0.33 + 0.045 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)])
    ln([(0.1 * (u - 0.5) * 2, -0.5 - 0.02 * math.cos(u * math.pi)) for u in np.linspace(0, 1, 5)])
    ln([(0.9 * W * math.cos(t), 0.92 * Hh * math.sin(t)) for t in np.linspace(0.15, math.pi - 0.15, 22)])  # hairline
    ln([(0.62 * W * math.cos(t), -0.15 + 0.55 * Hh * math.sin(t)) for t in np.linspace(math.pi + 0.5, 2 * math.pi - 0.5, 12)])  # jaw
    pts2 = list(lines)
    rng = np.random.default_rng(77)
    while len(pts2) < n:
        x, z = rng.uniform(-W, W), rng.uniform(-Hh, Hh)
        if (x / W) ** 2 + (z / Hh) ** 2 > 0.8:
            continue
        hole = min(((x - sx * 0.17) / 0.1) ** 2 + ((z - 0.12) / 0.07) ** 2 for sx in (1, -1)) < 1.3
        hole |= ((x / 0.17) ** 2 + ((z + 0.33) / 0.06) ** 2) < 1.4
        if not hole:
            pts2.append((x, z))
    out = []
    for x, z in pts2[:n]:
        depth = 0.22 * math.sqrt(max(0, 1 - (x / W) ** 2)) + 0.08 * math.exp(-((x / 0.05) ** 2 + ((z + 0.05) / 0.16) ** 2))
        out.append(P(x, -0.45 - depth, z0 + z))
    return out


def build_cloud(rng, n, name):
    bw, bb, bh = bmesh.new(), bmesh.new(), bmesh.new()
    pos = cloud_positions(rng, n)
    for p in pos:
        e = Euler(tuple(rng.uniform(-0.6, 0.6, 2)) + (rng.uniform(0, 2 * math.pi),))
        moth(bw, bb, bh, Matrix.Translation(Vector(p)) @ e.to_matrix().to_4x4())
    objs = []
    for bm, key in ((bw, "MothWing"), (bb, "MothWing"), (bh, "Hue")):
        me = bpy.data.meshes.new(name + key)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name + key, me)
        core.link(ob)
        me.materials.append(mats.get(key))
        objs.append(ob)
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    ob = objs[0]
    ob.name = ob.data.name = name
    for p in ob.data.polygons:
        p.use_smooth = False
    core.box_uv(ob)
    return ob


def moth_islands(ob):
    """Group islands per moth by nearest moth centre (wings, body and hue spots are separate islands)."""
    P0 = core.verts_np(ob)
    e = np.zeros(len(ob.data.edges) * 2, int)
    ob.data.edges.foreach_get("vertices", e)
    lab = rig.islands(len(P0), e.reshape(-1, 2))
    # body ellipsoids are the moth centres (closed islands with >10 verts)
    labs = np.unique(lab)
    cent = {l: P0[lab == l].mean(0) for l in labs}
    bodies = [l for l in labs if (lab == l).sum() > 10]
    bc = np.array([cent[l] for l in bodies])
    owner = {l: int(np.argmin(np.linalg.norm(bc - cent[l], axis=1))) for l in labs}
    moth_id = np.array([owner[l] for l in lab])
    return moth_id, bc


def skin_clusters(ob, arm_ob, cluster_heads):
    moth_id, bc = moth_islands(ob)
    names = [f"cloud_{k + 1:02d}" for k in range(len(cluster_heads))]
    vgs = [ob.vertex_groups.new(name=n) for n in names]
    for m in range(len(bc)):
        k = int(np.argmin(np.linalg.norm(np.array(cluster_heads) - bc[m], axis=1)))
        vgs[k].add([int(i) for i in np.where(moth_id == m)[0]], 1.0, "REPLACE")


def face_key(ob):
    moth_id, bc = moth_islands(ob)
    tg = face_targets(len(bc))
    # deterministic assignment: sort moths and targets by (z, x)
    om = np.lexsort((bc[:, 0], bc[:, 2]))
    ot = np.lexsort((np.array(tg)[:, 0], np.array(tg)[:, 2]))
    P0 = core.verts_np(ob)
    Q = P0.copy()
    for i_m, i_t in zip(om, ot):
        m = moth_id == i_m
        local = P0[m] - bc[i_m]
        # turn the moth so its wings face the viewer (-Y): crisp dots that draw the face
        w, v = np.linalg.eigh(np.cov(local.T))
        nrm = Vector(v[:, 0])
        if nrm.y > 0:
            nrm = -nrm
        R = np.array(nrm.rotation_difference(Vector((0, -1, 0))).to_matrix())
        Q[m] = local @ R.T + tg[i_t]
    return shapes.add_key(ob, "face_form", Q)


def build():
    core.reset_scene()
    rng = np.random.default_rng(41)
    heads = []
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1)),
         BoneSpec("cloud_core", CENTER, CENTER + P(0, 0, 0.3), "root", True, (0, -1, 0))]
    for k in range(8):
        a = 2 * math.pi * k / 8
        h = CENTER + P(0.75 * math.cos(a), 0.75 * math.sin(a), 0.35 * (1 if k % 2 else -1))
        heads.append(h)
        B.append(BoneSpec(f"cloud_{k + 1:02d}", h, h + P(0, 0, 0.2), "cloud_core", True, (0, -1, 0)))
    arm = rig.make_armature(B)
    lod0 = build_cloud(rng, N_MOTH, f"{EID}_LOD0")
    lod1 = build_cloud(np.random.default_rng(41), N_MOTH // 2, f"{EID}_LOD1")
    for o in (lod0, lod1):
        skin_clusters(o, arm, heads)
        face_key(o)
        rig.bind(o, arm)
    fbx = os.path.join(pipeline.ART_DIR, EID, f"{EID}.fbx")
    pipeline.export_fbx(fbx, [arm, lod0, lod1])
    # unit moth
    bw, bb, bh = bmesh.new(), bmesh.new(), bmesh.new()
    moth(bw, bb, bh, Matrix.Identity(4))
    uB = [BoneSpec("body", (0, 0.012, 0), (0, -0.014, 0), None, True, (0, 0, 1)),
          BoneSpec("wing_l", (0.002, 0, 0), (0.03, 0, 0), "body", True, (0, 0, 1)),
          BoneSpec("wing_r", (-0.002, 0, 0), (-0.03, 0, 0), "body", True, (0, 0, 1))]
    uarm = rig.make_armature(uB, name="MothArmature")
    uobjs = []
    for bm, key in ((bw, "MothWing"), (bb, "MothWing"), (bh, "Hue")):
        me = bpy.data.meshes.new("u" + key); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("u" + key, me); core.link(o); me.materials.append(mats.get(key)); uobjs.append(o)
    with bpy.context.temp_override(active_object=uobjs[0], selected_editable_objects=uobjs, object=uobjs[0]):
        bpy.ops.object.join()
    unit = uobjs[0]; unit.name = unit.data.name = f"{EID}_unit"
    Pu = core.verts_np(unit)
    for n, m in (("wing_l", Pu[:, 0] > 0.004), ("wing_r", Pu[:, 0] < -0.004), ("body", np.abs(Pu[:, 0]) <= 0.004)):
        unit.vertex_groups.new(name=n).add([int(i) for i in np.where(m)[0]], 1.0, "REPLACE")
    rig.bind(unit, uarm)
    ufbx = os.path.join(pipeline.ART_DIR, EID, f"{EID}_unit.fbx")
    pipeline.export_fbx(ufbx, [uarm, unit])
    unit.hide_render = True
    # previews: drifting cloud (iso), face formed (front)
    lod1.hide_render = True
    prev = pipeline.render_previews(EID, [lod0], hide_objs=[lod1], views=("iso", "side"))
    lod0.data.shape_keys.key_blocks["face_form"].value = 1.0
    prev += pipeline.render_previews(EID, [lod0], hide_objs=[lod1], tag="_face_form", views=("front", "iso"))
    dims = pipeline.measure([lod0])
    lod0.data.shape_keys.key_blocks["face_form"].value = 0.0
    frag = {
        "enemy_id": EID, "name": pipeline.enemy_data(EID).get("name"), "file": pipeline.rel(fbx), "variant": "base",
        "spec_size_m": 2.5, "spec_size_note": "cloud 2-3 m diameter",
        "measured_rest": pipeline.measure([lod0]), "measured_face_form": dims,
        "tris": {"LOD0": core.tri_count(lod0), "LOD1": core.tri_count(lod1)},
        "lod_meshes": [lod0.name, lod1.name], "rig": "custom_swarm", "bones": len(arm.data.bones),
        "deform_bones": sum(1 for b in arm.data.bones if b.use_deform), "sockets": [],
        "materials": ["M_Cr_MothWing", "M_Hue"], "shape_keys": ["face_form"], "previews": prev,
        "hallucination_variant": "material swap: all slots -> phantom material (VFX), no separate model",
        "notes": "Mostly VFX-driven: GPU particles use the unit moth; this cloud proxy (cluster bones cloud_01..08, "
                 "rigid per moth) gives the hero read and the face_form blendshape (moths arrange into a stranger's face; "
                 "eyes and mouth are empty holes). Split at 50% = two instances at half scale.",
        "props": [{"file": pipeline.rel(ufbx), "tris": core.tri_count(unit), "rig": "custom (body, wing_l, wing_r)",
                   "materials": ["M_Cr_MothWing", "M_Hue"], "notes": "single moth, 6.5 cm wingspan"}],
    }
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
