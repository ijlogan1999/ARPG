"""weights.py - numpy helpers for skin weights (read, blend, limit 4, normalise)."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

import bl


def read(obj, names):
    idx = {g.index: names.index(g.name) for g in obj.vertex_groups if g.name in names}
    W = np.zeros((len(obj.data.vertices), len(names)), dtype=np.float64)
    for v in obj.data.vertices:
        for g in v.groups:
            j = idx.get(g.group)
            if j is not None:
                W[v.index, j] = g.weight
    return W


def write(obj, names, W, limit=4):
    W = np.asarray(W, dtype=np.float64).copy()
    if limit:
        order = np.argsort(-W, axis=1)
        keep = np.zeros_like(W, dtype=bool)
        np.put_along_axis(keep, order[:, :limit], True, axis=1)
        W = np.where(keep, W, 0.0)
    W[W < 0.01] = 0.0
    s = W.sum(1, keepdims=True)
    W = np.where(s > 0, W / np.maximum(s, 1e-12), 0.0)
    for g in list(obj.vertex_groups):
        obj.vertex_groups.remove(g)
    groups = [obj.vertex_groups.new(name=n) for n in names]
    for j, g in enumerate(groups):
        nz = np.nonzero(W[:, j])[0]
        for i in nz:
            g.add([int(i)], float(W[i, j]), "REPLACE")
    # drop empty groups
    for j, g in enumerate(groups):
        if not np.any(W[:, j]):
            obj.vertex_groups.remove(g)
    return W


def transfer(src, dst, names):
    """Nearest-surface interpolated weights from src (skinned body) to dst."""
    me = src.data
    verts = [src.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    Ws = read(src, names)
    out = np.zeros((len(dst.data.vertices), len(names)))
    for v in dst.data.vertices:
        co = dst.matrix_world @ v.co
        loc, nrm, fi, dist = tree.find_nearest(co)
        if fi is None:
            continue
        pv = polys[fi]
        # barycentric-ish: inverse distance to the face's vertices
        ds = np.array([(verts[i] - loc).length for i in pv]) + 1e-6
        w = 1.0 / ds
        w /= w.sum()
        out[v.index] = (Ws[list(pv)] * w[:, None]).sum(0)
    return out


def smooth(obj, W, iterations=2, factor=0.5):
    me = obj.data
    n = len(me.vertices)
    e = np.zeros(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    for _ in range(iterations):
        acc = np.zeros_like(W)
        cnt = np.zeros(n)
        np.add.at(acc, e[:, 0], W[e[:, 1]])
        np.add.at(acc, e[:, 1], W[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1)
        np.add.at(cnt, e[:, 1], 1)
        avg = acc / np.maximum(cnt, 1)[:, None]
        W = W * (1 - factor) + avg * factor
    return W


def skirt_blend(obj, names, W, top_z, bottom_z, hips="Hips", max_alpha=0.6):
    """Coat tails / skirts: below top_z, pull weights toward Hips so the cloth
    does not split between the legs (alpha ramps 0 -> max_alpha at bottom_z)."""
    j = names.index(hips)
    z = np.array([(obj.matrix_world @ v.co).z for v in obj.data.vertices])
    a = np.clip((top_z - z) / max(top_z - bottom_z, 1e-6), 0, 1) * max_alpha
    H = np.zeros_like(W)
    H[:, j] = 1.0
    # keep leg influence but cap: legs only drive what remains
    return W * (1 - a[:, None]) + H * a[:, None]


def covered_body_faces(body, covers, max_dist):
    """Indices of body faces fully hidden under garments (ray along normals)."""
    trees = []
    for g, d in covers:
        me = g.data
        vs = [g.matrix_world @ v.co for v in me.vertices]
        trees.append((BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons]), d))
    me = body.data
    cov = np.zeros(len(me.vertices), dtype=bool)
    for v in me.vertices:
        co = body.matrix_world @ v.co
        n = (body.matrix_world.to_3x3() @ v.normal).normalized()
        for tree, d in trees:
            hit = tree.ray_cast(co + n * 0.0005, n, d)
            if hit[0] is not None:
                cov[v.index] = True
                break
    faces = [p.index for p in me.polygons if all(cov[i] for i in p.vertices)]
    return faces
