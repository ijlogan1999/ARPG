"""rig.py - the shared Unity-Humanoid armature (ART_DIRECTION 9.1/9.2).

Bone names are exactly Unity HumanBodyBones names; sockets/helpers per spec.
Bone roll: Y along the bone, X is the primary bend axis (knees, elbows,
fingers, spine).

Socket frames (weapon FBX are modelled in this frame, grip at origin):
  prop_r / prop_l : origin at the grip centre inside the closed fist.
                    +Y = along the forearm away from the body (barrel / blade
                    direction in T-pose), +Z = thumb side (top of a pistol).
  hip_socket_l/r  : on the outer hip at belt height, +Y down the thigh,
                    +Z forward.
  spine_socket_back: centre of the upper back, +Y up, +Z backwards (away
                    from the body).
  HeadTop_End     : crown of the head (hat socket), +Y up, +Z forward.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import bl

FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")
SEGS = ("Proximal", "Intermediate", "Distal")

NON_DEFORM = {"Root", "HeadTop_End", "LeftEye", "RightEye", "prop_l", "prop_r", "spine_socket_back",
              "hip_socket_l", "hip_socket_r", "ik_foot_l", "ik_foot_r", "ik_hand_l", "ik_hand_r"}

HUMANOID_MAPPED = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "LeftEye", "RightEye", "Jaw",
                   "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand",
                   "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand",
                   "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "LeftToes",
                   "RightUpperLeg", "RightLowerLeg", "RightFoot", "RightToes"] + \
                  [f"{s}{f}{g}" for s in ("Left", "Right") for f in FINGERS for g in SEGS]


def _vec(a):
    return Vector((float(a[0]), float(a[1]), float(a[2])))


def build_armature(lm, name="Armature"):
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bl.link(arm)
    bl.select_only(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    s = lm.s
    P = lm.p
    bones = {}

    def bone(nm, head, tail, parent=None, roll_z=None, connect=False, deform=True):
        b = eb.new(nm)
        b.head = _vec(head)
        b.tail = _vec(tail)
        if roll_z is not None:
            b.align_roll(_vec(roll_z))
        if parent:
            b.parent = bones[parent]
            b.use_connect = connect
        b.use_deform = deform and nm not in NON_DEFORM
        bones[nm] = b
        return b

    FWD = (0, -1, 0)
    up = np.array([0, 0, 1.0])
    bone("Root", (0, 0, 0), (0, 0, 0.12 * s), None, roll_z=FWD)
    bone("Hips", P("hips"), P("spine"), "Root", roll_z=FWD)
    bone("Spine", P("spine"), P("chest"), "Hips", roll_z=FWD, connect=True)
    bone("Chest", P("chest"), P("upper_chest"), "Spine", roll_z=FWD, connect=True)
    bone("UpperChest", P("upper_chest"), P("neck"), "Chest", roll_z=FWD, connect=True)
    bone("Neck", P("neck"), P("head"), "UpperChest", roll_z=FWD, connect=True)
    hs = s * lm.base["head_scale"]
    head = P("head")
    bone("Head", head, head + np.array([0, 0, 0.14]) * hs, "Neck", roll_z=FWD, connect=True)
    bone("HeadTop_End", P("head_top"), P("head_top") + up * 0.06 * s, "Head", roll_z=FWD)
    for side, sx in (("Left", 1), ("Right", -1)):
        e = head + np.array([sx * 0.033, -0.083, 0.092]) * hs
        bone(f"{side}Eye", e, e + np.array([0, -0.03, 0]) * s, "Head", roll_z=(0, 0, 1))
    bone("Jaw", head + np.array([0, -0.005, 0.045]) * hs, head + np.array([0, -0.085, -0.005]) * hs, "Head", roll_z=(0, 0, 1))
    bone("spine_socket_back", P("upper_chest") + np.array([0, 0.15, 0.04]) * s,
         P("upper_chest") + np.array([0, 0.15, 0.14]) * s, "UpperChest", roll_z=(0, 1, 0))

    for side, sx, S in (("Left", 1, "L"), ("Right", -1, "R")):
        sh, el, wr = P("shoulder", S), P("elbow", S), P("wrist", S)
        cl = P("clavicle", S)
        arm_roll = (0, sx * 1.0, 0)  # => X axis = +Z world for both sides (elbow bends forward around X)
        bone(f"{side}Shoulder", cl, sh, "UpperChest", roll_z=arm_roll)
        bone(f"{side}UpperArm", sh, el, f"{side}Shoulder", roll_z=arm_roll, connect=True)
        bone(f"{side}UpperArm_Twist", sh + (el - sh) * 0.5, el - (el - sh) * 0.05, f"{side}UpperArm", roll_z=arm_roll)
        bone(f"{side}LowerArm", el, wr, f"{side}UpperArm", roll_z=arm_roll, connect=True)
        bone(f"{side}LowerArm_Twist", el + (wr - el) * 0.5, wr - (wr - el) * 0.05, f"{side}LowerArm", roll_z=arm_roll)
        hp = lm.hand_points(S)
        bone(f"{side}Hand", wr, hp["Middle"][0], f"{side}LowerArm", roll_z=(0, 0, -1.0 * sx), connect=True)
        for f in FINGERS:
            pts = hp[f]
            par = f"{side}Hand"
            for i, g in enumerate(SEGS):
                nm = f"{side}{f}{g}"
                bone(nm, pts[i], pts[i + 1], par, roll_z=(0, 0, -1.0 * sx), connect=(i > 0))
                par = nm
        # weapon socket: fist centre, below the palm (fingers wrap round it)
        grip = hp["palm"] + np.array([sx * 0.028, -0.004, -0.024]) * s
        bone(f"prop_{S.lower()}", grip, grip + np.array([sx * 0.10, 0, 0]), f"{side}Hand", roll_z=FWD)
        # legs
        hj, kn, an, ba, to = P("hip_joint", S), P("knee", S), P("ankle", S), P("ball", S), P("toe", S)
        bone(f"{side}UpperLeg", hj, kn, "Hips", roll_z=FWD)
        bone(f"{side}LowerLeg", kn, an, f"{side}UpperLeg", roll_z=FWD, connect=True)
        bone(f"{side}Foot", an, ba, f"{side}LowerLeg", roll_z=(0, 0, 1), connect=True)
        bone(f"{side}Toes", ba, to, f"{side}Foot", roll_z=(0, 0, 1), connect=True)
        hsock = P("hips") + np.array([sx * 0.175, 0.0, -0.02]) * s
        bone(f"hip_socket_{S.lower()}", hsock, hsock - up * 0.10 * s, "Hips", roll_z=FWD)
        foot_ik = np.array([an[0], an[1], 0.0])
        bone(f"ik_foot_{S.lower()}", foot_ik, foot_ik + np.array([0, -0.12, 0]) * s, "Root", roll_z=(0, 0, 1))
        bone(f"ik_hand_{S.lower()}", wr, wr + np.array([sx * 0.10, 0, 0]) * s, "Root", roll_z=FWD)
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.data.display_type = "STICK"
    arm.show_in_front = True
    return arm


def deform_bones(arm):
    return [b.name for b in arm.data.bones if b.use_deform]


def skin_auto(obj, arm):
    """Unity-ready automatic (bone-heat) weights, max 4 influences, normalised."""
    bl.select_only(obj)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    limit_and_normalize(obj)
    missing = unweighted_vertices(obj)
    return missing


def unweighted_vertices(obj):
    n = 0
    for v in obj.data.vertices:
        if not any(g.weight > 1e-4 for g in v.groups):
            n += 1
    return n


def limit_and_normalize(obj, limit=4):
    bl.select_only(obj)
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=0.01, keep_single=True)
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=limit)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def bind(obj, arm):
    """Parent obj to arm with an Armature modifier (weights already present)."""
    obj.parent = arm
    obj.matrix_parent_inverse = Matrix.Identity(4)
    mod = obj.modifiers.get("Armature") or obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    return mod


def rigid_weights(obj, bone_name):
    for g in list(obj.vertex_groups):
        obj.vertex_groups.remove(g)
    g = obj.vertex_groups.new(name=bone_name)
    g.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")


# ------------------------------------------------------------------ posing
def rotate_world(arm, bone_name, axis, deg):
    """Rotate a pose bone about a world-space axis through its head."""
    pb = arm.pose.bones[bone_name]
    bpy.context.view_layer.update()
    M = pb.matrix.copy()
    head = M.to_translation()
    R = Matrix.Rotation(math.radians(deg), 4, Vector(axis))
    pb.matrix = Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ M
    bpy.context.view_layer.update()


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def pose_relaxed(arm, arms_down=72.0, elbow=12.0, fingers=18.0):
    """A-pose-ish 'standing' pose for previews (arms down, slight bend)."""
    reset_pose(arm)
    for side, sx in (("Left", 1), ("Right", -1)):
        rotate_world(arm, f"{side}Shoulder", (0, 1, 0), sx * 6)
        rotate_world(arm, f"{side}UpperArm", (0, 1, 0), sx * (arms_down - 6))
        rotate_world(arm, f"{side}UpperArm", (0, 0, 1), sx * -4)
        # forearm bends forward (towards -Y)
        lb = arm.pose.bones[f"{side}LowerArm"]
        ax = (lb.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
        rotate_world(arm, f"{side}LowerArm", ax, -sx * elbow if False else elbow_sign(arm, side) * elbow)
        for f in ("Index", "Middle", "Ring", "Little"):
            for g in SEGS:
                b = arm.pose.bones[f"{side}{f}{g}"]
                ax = (b.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
                rotate_world(arm, b.name, ax, finger_sign(arm, side) * fingers)


def elbow_sign(arm, side):
    """+1/-1 so that a positive bend moves the forearm towards the front (-Y)."""
    lb = arm.pose.bones[f"{side}LowerArm"]
    ax = (lb.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
    d = (lb.tail - lb.head).normalized()
    test = Matrix.Rotation(math.radians(10), 3, ax) @ d
    return 1.0 if (test - d).y < 0 else -1.0


def finger_sign(arm, side):
    b = arm.pose.bones[f"{side}MiddleProximal"]
    ax = (b.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
    d = (b.tail - b.head).normalized()
    # curl = towards the palm side in rest pose; palm faces down (-Z) in T-pose,
    # after arms-down it faces inward; use the bone's -Z(local) as palm normal
    palm = (b.matrix.to_3x3() @ Vector((0, 0, 1))).normalized() * -1.0
    palm = (b.bone.matrix_local.to_3x3() @ Vector((0, 0, 1)))
    test = Matrix.Rotation(math.radians(10), 3, ax) @ d
    # in rest pose palm is -Z world
    rest_ax = (b.bone.matrix_local.to_3x3() @ Vector((1, 0, 0))).normalized()
    rest_d = (b.bone.tail_local - b.bone.head_local).normalized()
    t = Matrix.Rotation(math.radians(10), 3, rest_ax) @ rest_d
    return 1.0 if (t - rest_d).z < 0 else -1.0
