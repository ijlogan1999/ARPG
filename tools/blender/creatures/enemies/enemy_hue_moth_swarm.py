"""Hue-Moth Swarm (enemy_hue_moth_swarm) - cloud 2-3 m (2.5 m), custom cluster rig + moth unit.

Silhouette: a churning cloud of thumb-sized moths, lit from within (VFX-driven).
Wrong: when it hovers still the moths arrange into a FACE that the player has never met
(shape key `face_form` moves every moth onto a face relief; eye/mouth holes stay empty).
On every wing an eye, and the eyes are lit.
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
from crlib import core, rig, pipeline, mats, shapes, flesh, textures
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_hue_moth_swarm"
N_MOTH = 220
CENTER = P(0, 0, 1.35)


BOX = (-.036, -.024, .072, .050)  # what the sheet shows of a moth seen from above
FORE = [(.0015, -.003), (.0020, -.008), (.0130, -.0165), (.0290, -.0205), (.0345, -.0150), (.0315, -.0050), (.0180, .0020), (.0030, .0020)]
HIND = [(.0015, .0000), (.0150, .0000), (.0240, .0050), (.0245, .0130), (.0170, .0205), (.0080, .0190), (.0020, .0100)]


def sheet():
    """Dusty wings with dark bands, veins, a worn edge, and on each wing an eye that is lit."""
    n = 1024; u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); X = (BOX[0] + u * BOX[2]).ravel(); Y = (BOX[1] + v * BOX[3]).ravel(); A = np.abs(X); Q = np.stack([X, Y, X * 0], 1) * 1000
    hind = Y > np.interp(A, [0, .018, .036], [.001, .001, -.006]); r = np.hypot(A, np.where(hind, Y, Y + .004)) * 1000; w = r + 3.0 * (flesh.noise(Q, .30, 2) - .5) + 1.1 * np.sin(np.arctan2(Y, A) * 14); an = np.arctan2(np.where(hind, Y, Y + .004), A)
    c = np.repeat(flesh.hexc("#8C8069")[None], n * n, 0) * (.70 + .50 * flesh.noise(Q, 1.4, 3))[:, None]; c = flesh.mix(c, flesh.hexc("#4A3C2D"), .75 * np.clip(1.4 - r / 9, 0, 1))
    for at, th, k in ((13, 1.0, .75), (20.5, 1.5, .85), (24, .5, .6), (29.5, 1.8, .7)): c = flesh.mix(c, flesh.hexc("#2A2420"), k * np.exp(-((w - at) / th) ** 2))
    c = flesh.mix(c, flesh.hexc("#C4B896"), .5 * np.exp(-((w - 16.8) / 1.1) ** 2)); c = flesh.mix(c, flesh.hexc("#3A2F25"), .45 * np.exp(-((np.mod(an * 6.5, 1) - .5) / .06) ** 2) * np.clip(r / 8 - .5, 0, 1)); g = np.zeros((n * n, 3))
    for ex, ey, er in ((.0225, -.0110, .0036), (.0155, .0105, .0028)):
        d = np.hypot(A - ex, (Y - ey) * 1.15) / er; c = flesh.mix(c, flesh.hexc("#1E1B1A"), np.clip((1.25 - d) * 6, 0, 1)); c = flesh.mix(c, flesh.hexc("#C9BC98"), np.clip((.92 - d) * 8, 0, 1)); c = flesh.mix(c, flesh.hexc("#23201E"), np.clip((.70 - d) * 9, 0, 1)); k = np.exp(-(d / .40) ** 2); c = flesh.mix(c, flesh.hexc("#B8FF2E"), k); g += k[:, None] * flesh.hexc("#B8FF2E") * .60
    b = np.clip((.0052 - A) / .0012, 0, 1) * (Y < .018) * (Y > -.018); fur = flesh.hexc("#5E4C38") * (.55 + .9 * flesh.noise(Q * (3, .6, 1), 1.2, 7))[:, None]; fur = flesh.mix(fur, flesh.hexc("#2A221B"), .6 * (np.sin(Y * 2600) > .3) * (Y > .002)); c = c * (1 - b)[:, None] + fur * b[:, None]; g *= (1 - b)[:, None]; tp = textures.tex_paths("Moth")
    for name, a in (("BaseColor", np.clip(c, .11, .82)), ("Emissive", g), ("Normal", np.repeat(np.array([[.5, .5, 1.]]), n * n, 0)), ("MaskMap", np.repeat(np.array([[0., 1., 0.]]), n * n, 0))):
        im = bpy.data.images.new("moth" + name, n, n, alpha=name == "MaskMap"); im.colorspace_settings.name = "Non-Color" if name in ("Normal", "MaskMap") else "sRGB"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(np.c_[a, np.full(n * n, .12 if name == "MaskMap" else 1.)].astype(np.float32).ravel()); im.filepath_raw = tp["BaseColor"].replace("BaseColor", name); im.file_format = "PNG"; im.save()


def moth(bm, mat):
    """One moth in local space (+X one wing, -Y head), transformed by mat."""
    uv = bm.loops.layers.uv.verify(); at = lambda x, y: ((x - BOX[0]) / BOX[2], (y - BOX[1]) / BOX[3])
    for sx in (1, -1):
        for W, z in ((FORE, .0006), (HIND, 0.)):
            v = [bm.verts.new(mat @ Vector((x * sx, y, z + .16 * x + 5. * x * x))) for x, y in W]
            for k in range(1, len(W) - 1):
                i = (0, k, k + 1) if sx > 0 else (0, k + 1, k); f = bm.faces.new([v[q] for q in i])
                for l, q in zip(f.loops, i): l[uv].uv = at(W[q][0] * sx, W[q][1])
    rings = [(-.0165, .0014), (-.0125, .0034), (-.0060, .0039), (.0030, .0032), (.0120, .0024), (.0172, .0006)]; R = [[(r * math.cos(a), y, .0012 + r * .9 * math.sin(a)) for a in np.arange(5) * 2 * math.pi / 5 + .3] for y, r in rings]; V = [[bm.verts.new(mat @ Vector(q)) for q in r] for r in R]
    for i in range(5):
        for j in range(5):
            q = ((i, j), (i, (j + 1) % 5), (i + 1, (j + 1) % 5), (i + 1, j)); f = bm.faces.new([V[a][b] for a, b in q]); f.smooth = True
            for l, (a, b) in zip(f.loops, q): l[uv].uv = at(R[a][b][0], R[a][b][1])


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
    bm = bmesh.new()
    for p in cloud_positions(rng, n):
        e = Euler(tuple(rng.uniform(-0.6, 0.6, 2)) + (rng.uniform(0, 2 * math.pi),)); moth(bm, Matrix.Translation(Vector(p)) @ e.to_matrix().to_4x4() @ Matrix.Scale(rng.uniform(.8, 1.35), 4))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); core.link(ob); me.materials.append(mats.get("Moth")); return ob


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
    core.reset_scene(); sheet()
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
    uB = [BoneSpec("body", (0, 0.012, 0), (0, -0.014, 0), None, True, (0, 0, 1)),
          BoneSpec("wing_l", (0.002, 0, 0), (0.03, 0, 0), "body", True, (0, 0, 1)),
          BoneSpec("wing_r", (-0.002, 0, 0), (-0.03, 0, 0), "body", True, (0, 0, 1))]
    uarm = rig.make_armature(uB, name="MothArmature")
    bm = bmesh.new(); moth(bm, Matrix.Identity(4)); me = bpy.data.meshes.new(EID + "_unit"); bm.to_mesh(me); bm.free(); unit = bpy.data.objects.new(EID + "_unit", me); core.link(unit); me.materials.append(mats.get("Moth"))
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
        "materials": ["M_Cr_Moth"], "shape_keys": ["face_form"], "previews": prev,
        "hallucination_variant": "material swap: all slots -> phantom material (VFX), no separate model",
        "notes": "Mostly VFX-driven: GPU particles use the unit moth; this cloud proxy (cluster bones cloud_01..08, "
                 "rigid per moth) gives the hero read and the face_form blendshape (moths arrange into a stranger's face; "
                 "eyes and mouth are empty holes). Split at 50% = two instances at half scale.",
        "props": [{"file": pipeline.rel(ufbx), "tris": core.tri_count(unit), "rig": "custom (body, wing_l, wing_r)",
                   "materials": ["M_Cr_Moth"], "notes": "single moth, 6.5 cm wingspan"}],
    }
    flesh.save(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
