"""Armature construction, deterministic distance-based skinning, preview posing."""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion

from . import core


class BoneSpec:
    __slots__ = ("name", "head", "tail", "parent", "deform", "zaxis", "connect")

    def __init__(self, name, head, tail, parent=None, deform=True, zaxis=(0, -1, 0), connect=False):
        self.name, self.head, self.tail, self.parent = name, tuple(head), tuple(tail), parent
        self.deform, self.zaxis, self.connect = deform, tuple(zaxis), connect


def make_armature(specs, name="Armature"):
    arm = bpy.data.armatures.new(name)
    arm.display_type = "STICK"
    ob = bpy.data.objects.new(name, arm)
    core.link(ob)
    core.set_active(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    for s in specs:
        b = eb.new(s.name)
        b.head = s.head
        b.tail = s.tail
        b.align_roll(Vector(s.zaxis))
        b.use_deform = s.deform
    for s in specs:
        if s.parent:
            eb[s.name].parent = eb[s.parent]
            eb[s.name].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def _seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def islands(nv, e):
    parent = np.arange(nv)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in e:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    return np.array([find(i) for i in range(nv)])


def _adjacency(me):
    nv = len(me.vertices)
    e = np.zeros(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    return e, nv


def skin(ob, arm_ob, group_bones=None, default_bones=None, power=4.0, smooth_iters=6,
         bone_radius=None, rigid_groups=()):
    """Assign weights by inverse distance to deform-bone segments.
    group_bones: {mesh group name: [allowed bone names]} (groups from core.Builder).
    rigid_groups: groups weighted 100% to their single nearest allowed bone (props, hats).
    bone_radius: {bone: r} -> distance measured from a capsule of that radius (thick bones).
    """
    arm = arm_ob.data
    deform = [b for b in arm.bones if b.use_deform]
    names = [b.name for b in deform]
    A = np.array([b.head_local for b in deform]); B = np.array([b.tail_local for b in deform])
    P = core.verts_np(ob)
    nv = len(P)
    D = np.stack([_seg_dist(P, A[i], B[i]) for i in range(len(deform))], 1)
    if bone_radius:
        for i, n in enumerate(names):
            if n in bone_radius:
                D[:, i] = np.maximum(D[:, i] - bone_radius[n], 0.0)
    allowed = np.ones((nv, len(deform)), bool)
    rigid = np.zeros(nv, bool)
    grp_names = [vg.name[6:] for vg in ob.vertex_groups if vg.name.startswith("__grp_")]
    if default_bones is not None:
        allowed[:] = np.isin(names, default_bones)[None, :]
    for g in grp_names:
        m = core.group_vertex_mask(ob, g)
        if group_bones and g in group_bones:
            allowed[m] = np.isin(names, group_bones[g])[None, :]
        if g in rigid_groups:
            rigid |= m
    Dm = np.where(allowed, D, 1e9)
    W = 1.0 / (Dm + 0.004) ** power
    W[~allowed] = 0
    # rigid groups: each connected island -> the allowed bone nearest to the island centroid
    e, _ = _adjacency(ob.data)
    if rigid.any():
        lab = islands(nv, e)
        for l in np.unique(lab[rigid]):
            m = (lab == l) & rigid
            c = P[m].mean(0)
            dc = np.array([_seg_dist(c[None], A[i], B[i])[0] for i in range(len(deform))])
            al = allowed[np.argmax(m)]
            dc[~al] = 1e9
            W[m] = 0
            W[m, int(np.argmin(dc))] = 1.0
    # smoothing along edges (not for rigid parts)
    W = W / np.maximum(W.sum(1, keepdims=True), 1e-12)
    for _ in range(smooth_iters):
        acc = np.zeros_like(W); cnt = np.zeros(nv)
        np.add.at(acc, e[:, 0], W[e[:, 1]]); np.add.at(acc, e[:, 1], W[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1)
        nb = acc / np.maximum(cnt, 1)[:, None]
        newW = 0.5 * W + 0.5 * nb
        newW[~allowed] = 0
        W = np.where(rigid[:, None], W, newW)
        W = W / np.maximum(W.sum(1, keepdims=True), 1e-12)
    # top-4, normalise
    idx = np.argsort(-W, 1)[:, :4]
    top = np.take_along_axis(W, idx, 1)
    top[top < 0.01] = 0
    top = top / np.maximum(top.sum(1, keepdims=True), 1e-12)
    # write vertex groups (remove helper __grp_ groups afterwards)
    vgs = {}
    for n in names:
        vgs[n] = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
    for vi in range(nv):
        for k in range(4):
            w = float(top[vi, k])
            if w > 0:
                vgs[names[idx[vi, k]]].add([vi], w, "REPLACE")
    return ob


def strip_helper_groups(ob):
    for vg in list(ob.vertex_groups):
        if vg.name.startswith("__grp_"):
            ob.vertex_groups.remove(vg)


def bind(ob, arm_ob):
    ob.parent = arm_ob
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = arm_ob
    m.use_deform_preserve_volume = False
    return m


# ----------------------------------------------------------------------------- posing (preview only)
def pose_world(arm_ob, bone, axis, deg):
    """Rotate a pose bone about an armature-space axis (applied on top of current pose)."""
    pb = arm_ob.pose.bones[bone]
    pb.rotation_mode = "QUATERNION"
    rest = pb.bone.matrix_local.to_3x3()
    # account for parent pose so the axis stays (roughly) world-aligned
    bpy.context.view_layer.update()
    cur = pb.matrix.to_3x3()
    local_axis = (cur.inverted() @ Vector(axis)).normalized()
    q = Quaternion(local_axis, math.radians(deg))
    pb.rotation_quaternion = pb.rotation_quaternion @ q
    bpy.context.view_layer.update()


def apply_pose(arm_ob, pose):
    """pose: list of (bone, axis(x,y,z), degrees) applied in order."""
    for bone, axis, deg in pose:
        if bone in arm_ob.pose.bones:
            pose_world(arm_ob, bone, axis, deg)


def clear_pose(arm_ob):
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def chain(prefix, points, parent, deform=True, zaxis=(0, 0, 1), start=1):
    """Bone chain specs along points: names prefix_01.. (ART 9.3 naming <part>_<side>_<index>)."""
    out = []
    par = parent
    for i in range(len(points) - 1):
        n = f"{prefix}_{i + start:02d}"
        out.append(BoneSpec(n, points[i], points[i + 1], par, deform, zaxis))
        par = n
    return out
