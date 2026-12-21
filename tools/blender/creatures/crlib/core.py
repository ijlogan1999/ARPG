"""Core geometry helpers for procedural creatures (Blender 5.x, headless).

Modelling approach (deterministic, no randomness without a fixed seed):
  * Creatures are assembled from *parts* (lofted tubes, ellipsoids, boxes) collected
    into named *groups*; each group has one material.
  * Each group is fused into a single watertight surface with a voxel remesh,
    smoothed, given a low-amplitude procedural displacement, then decimated to a
    triangle budget. Different groups (skin / coat / hat / props) stay separate
    shells, like layered clothing.
  * All groups are joined into one mesh object `<id>_LOD0` with one material slot
    per group material.
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

V = Vector
_tex_cache = {}


# ----------------------------------------------------------------------------- scene
def reset_scene():
    _tex_cache.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    return sc


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def set_active(obj):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


# ----------------------------------------------------------------------------- math
def catmull(points, n):
    """Catmull-Rom resample of a list of tuples/arrays (any dimension), n sub-steps per segment."""
    P = [np.asarray(p, dtype=float) for p in points]
    if len(P) < 3 or n <= 1:
        return P
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


def lerp(a, b, t):
    return a + (b - a) * t


# ----------------------------------------------------------------------------- primitives -> bmesh
def tube(bm, points, radii, sides=12, cap0=True, cap1=True, xref=(1, 0, 0), smooth=3,
         profile=None, twist=0.0, cap_depth=0.5):
    """Lofted tube along `points`.
    radii: per-point float or (rx, ry). rx is measured along `xref` projected onto the
    section plane, ry perpendicular. profile: optional f(angle)->scale for non-elliptic sections.
    """
    pts = [np.asarray(p, float) for p in points]
    rr = [np.asarray(r if isinstance(r, (tuple, list)) else (r, r), float) for r in radii]
    if smooth > 1 and len(pts) >= 3:
        pts = catmull(pts, smooth)
        rr = catmull(rr, smooth)
    elif smooth > 1 and len(pts) == 2:
        pts = [lerp(pts[0], pts[1], t) for t in np.linspace(0, 1, smooth + 1)]
        rr = [lerp(rr[0], rr[1], t) for t in np.linspace(0, 1, smooth + 1)]
    n = len(pts)
    xr = np.asarray(xref, float)
    rings = []
    prev_x = None
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t / (np.linalg.norm(t) + 1e-12)
        ref = xr if prev_x is None else prev_x
        x = ref - t * np.dot(ref, t)
        if np.linalg.norm(x) < 1e-6:
            x = np.cross(t, (0, 0, 1)) if abs(t[2]) < 0.9 else np.cross(t, (0, 1, 0))
        x /= np.linalg.norm(x)
        # bias towards xref to avoid drift
        x2 = xr - t * np.dot(xr, t)
        if np.linalg.norm(x2) > 1e-3:
            x2 /= np.linalg.norm(x2)
            x = x2 if np.dot(x, x2) > -0.5 else x
        prev_x = x
        y = np.cross(t, x)
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + twist
            s = profile(a, i / max(n - 1, 1)) if profile else 1.0
            co = p + x * math.cos(a) * rr[i][0] * s + y * math.sin(a) * rr[i][1] * s
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if cap0:
        c = bm.verts.new(pts[0] - (pts[1] - pts[0]) / np.linalg.norm(pts[1] - pts[0]) * min(rr[0]) * cap_depth)
        for k in range(sides):
            bm.faces.new((rings[0][(k + 1) % sides], rings[0][k], c))
    if cap1:
        c = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2]) * min(rr[-1]) * cap_depth)
        for k in range(sides):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], c))
    return rings


def ellipsoid(bm, center, radii, rot=(0, 0, 0), segs=16, rings=10):
    """Ellipsoid; rot is Euler degrees."""
    mat = Matrix.Translation(V(center)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() \
        @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=mat)


def box(bm, center, size, rot=(0, 0, 0)):
    mat = Matrix.Translation(V(center)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() \
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def cylinder(bm, p0, p1, r0, r1=None, segs=12):
    r1 = r0 if r1 is None else r1
    tube(bm, [p0, p1], [r0, r1], sides=segs, smooth=1)


def sheet(bm, points_grid):
    """Quad sheet from a 2D list [row][col] of points (open surface; give it thickness via group solidify)."""
    rows = [[bm.verts.new(p) for p in row] for row in points_grid]
    for i in range(len(rows) - 1):
        for j in range(len(rows[0]) - 1):
            bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
    return rows


def transform_bm(bm, mat, verts=None):
    bmesh.ops.transform(bm, matrix=mat, verts=list(verts if verts is not None else bm.verts))


# ----------------------------------------------------------------------------- groups
class Builder:
    """Collects parts per group. group spec: material key + processing options."""

    def __init__(self):
        self.groups = {}  # name -> dict(bm, opts)

    def group(self, name, material, voxel=0.012, smooth=4, disp=0.0, disp_scale=0.15,
              budget=3000, remesh=True, weights=None, flat=False, solidify=0.0, sharp=False):
        if name not in self.groups:
            self.groups[name] = dict(bm=bmesh.new(), material=material, voxel=voxel, smooth=smooth,
                                     disp=disp, disp_scale=disp_scale, budget=budget, remesh=remesh,
                                     weights=weights, flat=flat, solidify=solidify, sharp=sharp)
        return self.groups[name]["bm"]

    def bm(self, name):
        return self.groups[name]["bm"]


def _bm_to_obj(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    return ob


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def _disp_tex(scale, seed):
    key = (round(scale, 4), seed)
    if key not in _tex_cache:
        t = bpy.data.textures.new(f"disp_{len(_tex_cache)}", "CLOUDS")
        t.noise_scale = scale
        t.noise_depth = 3
        t.noise_basis = "ORIGINAL_PERLIN"
        _tex_cache[key] = t
    return _tex_cache[key]


def process_group(name, g, seed=0):
    bm = g["bm"]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _bm_to_obj(bm, "grp_" + name)
    if g["solidify"] > 0:
        m = ob.modifiers.new("solid", "SOLIDIFY")
        m.thickness = g["solidify"]
        m.offset = 0
        apply_modifiers(ob)
    if g["remesh"]:
        m = ob.modifiers.new("remesh", "REMESH")
        m.mode = "VOXEL"
        m.voxel_size = g["voxel"]
        m.adaptivity = 0.0
        apply_modifiers(ob)
        if g["smooth"] > 0:
            m = ob.modifiers.new("smooth", "LAPLACIANSMOOTH") if False else ob.modifiers.new("smooth", "SMOOTH")
            m.factor = 0.5
            m.iterations = g["smooth"]
            apply_modifiers(ob)
    if g["disp"] > 0:
        m = ob.modifiers.new("disp", "DISPLACE")
        m.texture = _disp_tex(g["disp_scale"], seed)
        m.strength = g["disp"]
        m.mid_level = 0.5
        m.texture_coords = "GLOBAL"
        apply_modifiers(ob)
    tc = tri_count(ob)
    if g["budget"] and tc > g["budget"]:
        m = ob.modifiers.new("dec", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.ratio = g["budget"] / tc
        m.use_collapse_triangulate = True
        apply_modifiers(ob)
    print(f"  group {name}: {tri_count(ob)} tris")
    # shading
    for p in ob.data.polygons:
        p.use_smooth = not g["flat"]
    return ob


# ----------------------------------------------------------------------------- uv
def box_uv(ob, scale=1.0):
    """World-metre box projection (1 UV unit = 1 m / scale). Tiling textures, Repeat wrap."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    for p in me.polygons:
        n = p.normal
        ax = int(np.argmax(np.abs((n.x, n.y, n.z))))
        for li in p.loop_indices:
            c = co[me.loops[li].vertex_index] * scale
            if ax == 0:
                uv[li].uv = (c[1] * (1 if n.x > 0 else -1), c[2])
            elif ax == 1:
                uv[li].uv = (c[0] * (-1 if n.y > 0 else 1), c[2])
            else:
                uv[li].uv = (c[0], c[1] * (1 if n.z > 0 else -1))


# ----------------------------------------------------------------------------- build
def build_mesh(builder, name, mat_getter, seed=0):
    """Process all groups, join into one object with one slot per material key.
    Returns (obj, [material keys in slot order])."""
    objs = []
    mats = []
    for gname in sorted(builder.groups):  # sorted -> deterministic
        g = builder.groups[gname]
        if len(g["bm"].verts) == 0:
            continue
        ob = process_group(gname, g, seed)
        vg = ob.vertex_groups.new(name="__grp_" + gname)
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
        mkey = g["material"]
        if mkey not in mats:
            mats.append(mkey)
        ob.data.materials.append(mat_getter(mkey))
        for p in ob.data.polygons:
            p.material_index = 0
        objs.append(ob)
    base = objs[0]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=base, selected_editable_objects=objs, object=base):
            bpy.ops.object.join()
    base.name = name
    base.data.name = name
    slot_keys = []
    for ms in base.material_slots:
        for k in mats:
            if mat_getter(k) == ms.material:
                slot_keys.append(k)
                break
    return base, slot_keys


def group_vertex_mask(ob, gname):
    vg = ob.vertex_groups.get("__grp_" + gname)
    mask = np.zeros(len(ob.data.vertices), bool)
    if vg is None:
        return mask
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group == vg.index and g.weight > 0.5:
                mask[v.index] = True
    return mask


def verts_np(ob):
    co = np.zeros(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def scale_all(specs, builder, f):
    """Uniformly scale bone specs and every group's bmesh about the origin (for size tuning)."""
    for sp in specs:
        sp.head = tuple(np.asarray(sp.head) * f)
        sp.tail = tuple(np.asarray(sp.tail) * f)
    for g in builder.groups.values():
        bmesh.ops.scale(g["bm"], vec=(f, f, f), verts=list(g["bm"].verts))
