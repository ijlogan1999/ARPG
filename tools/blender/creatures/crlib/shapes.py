"""Procedural shape keys (blendshapes). Functions of vertex position so LOD0/LOD1 get the same keys."""
import math
import numpy as np
from mathutils import Matrix, Vector
from . import core


def _normals(ob):
    n = np.zeros(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("normal", n)
    return n.reshape(-1, 3)


def add_key(ob, name, co):
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis", from_mix=False)
    k = ob.shape_key_add(name=name, from_mix=False)
    k.data.foreach_set("co", np.asarray(co, np.float32).ravel())
    k.value = 0.0  # Blender 5 creates new keys at 1.0
    return name


def gmask(ob, gname):
    return core.group_vertex_mask(ob, gname)


def falloff(P, center, radius):
    d = np.linalg.norm(P - np.asarray(center), axis=1)
    return np.clip(1 - d / radius, 0, 1) ** 2 * (3 - 2 * np.clip(1 - d / radius, 0, 1))


def rotate_about(P, pivot, axis, deg, w):
    R = np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))
    Q = (P - pivot) @ R.T + pivot
    return P + (Q - P) * w[:, None]


def jaw_open(ob, sk, deg=25, name="jawOpen", groups=None, extra_drop=0.0):
    P = core.verts_np(ob)
    s = sk.s * sk.head_scale
    hb = sk.j["Head"]
    pivot = hb + np.array([0, 0.0, 0.06]) * s
    rel = P - hb
    mouth_z = 0.06 * s
    w = np.clip((mouth_z - rel[:, 2]) / (0.03 * s), 0, 1)  # below mouth line
    w *= np.clip((-rel[:, 1] + 0.0 * s) / (0.03 * s), 0, 1)  # front half of head
    w *= (rel[:, 2] > -0.08 * s) & (np.abs(rel[:, 0]) < 0.09 * s) & (rel[:, 1] < 0.06 * s)
    if groups:
        m = np.zeros(len(P), bool)
        for g in groups:
            m |= gmask(ob, g)
        w *= m
    Q = rotate_about(P, pivot, (1, 0, 0), deg, w)
    if extra_drop:
        Q[:, 2] -= extra_drop * w
    return add_key(ob, name, Q)


def push(ob, name, mask_w, amount, direction=None):
    P = core.verts_np(ob)
    d = _normals(ob) if direction is None else np.broadcast_to(np.asarray(direction, float), P.shape)
    return add_key(ob, name, P + d * (amount * mask_w)[:, None])


def scale_region(ob, name, mask_w, center, factor):
    P = core.verts_np(ob)
    c = np.asarray(center)
    Q = c + (P - c) * factor
    return add_key(ob, name, P + (Q - P) * mask_w[:, None])


def gill_keys(ob, arm_ob, sk):
    P = core.verts_np(ob)
    m = gmask(ob, "gills") | gmask(ob, "hue")
    keys = []
    for side, sx in (("l", 1), ("r", -1)):
        w = (m & (P[:, 0] * sx > 0)).astype(float)
        keys.append(push(ob, f"gills_open_{side}", w, 0.008 * sk.s))
    return keys
