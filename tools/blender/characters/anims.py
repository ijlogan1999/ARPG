"""anims.py - two proof-of-rig clips on the shared armature (1 s loops, 30 fps).

A_Shared_Idle_Breathe : relaxed stance, chest/shoulder breathing.
A_Shared_Walk         : in-place walk, two steps per second.
Events (add on the Unity clip; FBX cannot carry them): see EVENTS.
"""
import math

import bpy
from mathutils import Vector

import rig

FPS = 30
EVENTS = {
    "A_Shared_Walk": [{"time": 0.0, "function": "footstep_l"}, {"time": 0.5, "function": "footstep_r"}],
    "A_Shared_Idle_Breathe": [],
}


def _key_all(arm, frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)


def _new_action(arm, name):
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    return act


def _finish(act):
    try:
        fcurves = act.fcurves
    except AttributeError:  # Blender 5 layered actions
        fcurves = [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fc.modifiers.new("CYCLES")


def idle(arm):
    act = _new_action(arm, "A_Shared_Idle_Breathe")
    for i, f in enumerate((0, 15, 30)):
        b = math.sin(math.pi * i / 2) ** 2 if i < 2 else 0.0  # 0 -> 1 -> 0
        b = (0.0, 1.0, 0.0)[i]
        rig.pose_relaxed(arm)
        rig.rotate_world(arm, "Chest", (1, 0, 0), 2.0 * b)
        rig.rotate_world(arm, "UpperChest", (1, 0, 0), 1.5 * b)
        rig.rotate_world(arm, "Neck", (1, 0, 0), -2.5 * b)
        rig.rotate_world(arm, "Head", (1, 0, 0), -1.0 * b)
        for side, sx in (("Left", 1), ("Right", -1)):
            rig.rotate_world(arm, f"{side}Shoulder", (0, 1, 0), -sx * 1.5 * b)
            rig.rotate_world(arm, f"{side}UpperArm", (0, 1, 0), sx * 1.5 * b)
        arm.pose.bones["Hips"].location = (0, -0.003 * b, 0)
        bpy.context.view_layer.update()
        _key_all(arm, f)
    _finish(act)
    return act


def _walk_pose(arm, phase_left):
    """phase_left in {0:'L contact', 1:'R passing', 2:'R contact', 3:'L passing'}"""
    rig.pose_relaxed(arm, arms_down=74.0, elbow=14.0, fingers=20.0)
    mirror = phase_left in (2, 3)
    lead, trail = ("Left", "Right") if not mirror else ("Right", "Left")
    hips = arm.pose.bones["Hips"]
    if phase_left in (0, 2):
        # contact: lead leg forward, trail leg back pushing off
        rig.rotate_world(arm, f"{lead}UpperLeg", (1, 0, 0), -24)
        rig.rotate_world(arm, f"{lead}LowerLeg", (1, 0, 0), 4)
        rig.rotate_world(arm, f"{lead}Foot", (1, 0, 0), 14)
        rig.rotate_world(arm, f"{trail}UpperLeg", (1, 0, 0), 18)
        rig.rotate_world(arm, f"{trail}LowerLeg", (1, 0, 0), 14)
        rig.rotate_world(arm, f"{trail}Foot", (1, 0, 0), -16)
        hips.location = (0, -0.022, 0)
        swing = 1.0
    else:
        # passing: the support leg is straight, the other swings through bent
        sup, swg = (trail, lead)
        rig.rotate_world(arm, f"{sup}UpperLeg", (1, 0, 0), 2)
        rig.rotate_world(arm, f"{swg}UpperLeg", (1, 0, 0), -12)
        rig.rotate_world(arm, f"{swg}LowerLeg", (1, 0, 0), 46)
        rig.rotate_world(arm, f"{swg}Foot", (1, 0, 0), -8)
        hips.location = (0, 0.006, 0)
        swing = 0.0
    sgn = 1.0 if not mirror else -1.0
    # pelvis yaw and counter-rotating chest; arms swing opposite to legs
    rig.rotate_world(arm, "Hips", (0, 0, 1), 4.0 * sgn * swing)
    rig.rotate_world(arm, "Spine", (0, 0, 1), -3.0 * sgn * swing)
    rig.rotate_world(arm, "UpperChest", (0, 0, 1), -3.0 * sgn * swing)
    rig.rotate_world(arm, "Spine", (1, 0, 0), 3.0)
    for side in ("Left", "Right"):
        fwd = (side == "Right") != mirror
        rig.rotate_world(arm, f"{side}UpperArm", (1, 0, 0), (-16.0 if fwd else 14.0) * swing)
    bpy.context.view_layer.update()


def walk(arm):
    act = _new_action(arm, "A_Shared_Walk")
    for k, f in enumerate((0, 7.5, 15, 22.5, 30)):
        _walk_pose(arm, k % 4)
        _key_all(arm, f)
    _finish(act)
    return act


def setup_scene():
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = 0
    sc.frame_end = 30
