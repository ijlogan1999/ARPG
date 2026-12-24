"""Poses that show whether the skin and the clothes bend well. Axes of G: X to her left, Y backwards, Z up; degrees, on top of what the parent does. L turns about the bone's own axes (x closes a joint)."""
import numpy as np
F4 = ("Index", "Middle", "Ring", "Little")


# how far index, middle, ring and little finger bend until their tips press into the palm, measured on the finished hands (the glove is thicker, the bare fingers are longer)
FIST = dict(Right=((88, 120, 57), (92, 121, 58), (95, 121, 60), (101, 125, 70)), Left=((88, 112, 62), (91, 113, 64), (94, 114, 66), (100, 121, 73)))
THUMB = dict(Right=(12, 15, -27, 34, 52), Left=(8, -21, 25, 35, 60))  # its root (x, y, z), its middle and its last joint: it lies across index and middle finger from outside


def fist(S, k=1.0):
    L = {}
    for f, a in zip(F4, FIST[S]):
        for j, q in zip(("Proximal", "Intermediate", "Distal"), a): L[S + f + j] = [("x", q * k)]
    a = THUMB[S]; L[S + "ThumbProximal"] = [(c, q * k) for c, q in zip("xyz", a)]; L[S + "ThumbIntermediate"] = [("x", a[3] * k)]; L[S + "ThumbDistal"] = [("x", a[4] * k)]; return L


def arms(up, fwd=0.0, elbow=0.0, shrug=.33):
    """Both arms lifted sideways by up degrees (0 hangs), fwd to the front (for raised arms the other way round: below 0 is to the front); the collarbone takes its share."""
    G = {}
    for S, s in (("Left", 1), ("Right", -1)): c = max(up - 30, 0) * shrug; G[S + "Shoulder"] = [("Y", -s * c)]; G[S + "UpperArm"] = [("Y", -s * (up - 27 - c)), ("X", -fwd)]; G[S + "LowerArm"] = [("X", -elbow)]
    return G


POSES = dict(
    rest=dict(), overhead=dict(G=dict(arms(164, -18), UpperChest=[("X", -6)], Head=[("X", -8)])), sides=dict(G=arms(90)), down=dict(G=arms(6)),
    cast=dict(G={**{k: v for k, v in arms(130, -40).items() if k[0] == "R"}, "LeftUpperArm": [("Y", 8), ("X", -22)], "LeftLowerArm": [("X", -58)], "Chest": [("Z", 8)], "Head": [("Z", -8), ("X", -6)]}),
    front=dict(G={"LeftShoulder": [("Z", -14)], "RightShoulder": [("Z", 14)], "LeftUpperArm": [("Y", 27), ("X", -90)], "RightUpperArm": [("Y", -27), ("X", -90)]}),
    crouch=dict(root=(0, .10, -.52), feet={"Left": (.05, -.05, 14), "Right": (-.05, .02, -14)}, G={"Hips": [("X", 22)], "Spine": [("X", 16)], "Chest": [("X", 14)], "Neck": [("X", -18)], "Head": [("X", -20)], "LeftUpperArm": [("Y", 14), ("X", -42)], "RightUpperArm": [("Y", -14), ("X", -42)], "LeftLowerArm": [("X", -62)], "RightLowerArm": [("X", -62)]}),
    twist=dict(G={"Spine": [("Z", 14)], "Chest": [("Z", 16)], "UpperChest": [("Z", 16)], "Neck": [("Z", 22)], "Head": [("Z", 30)], "LeftUpperArm": [("Y", 10), ("X", 28)], "RightUpperArm": [("Y", -10), ("X", -34)]}),
    fists=dict(L={**fist("Left"), **fist("Right")}),
    elbows=dict(G={"LeftUpperArm": [("Y", 12)], "RightUpperArm": [("Y", -12)], "LeftLowerArm": [("X", -128)], "RightLowerArm": [("X", -128)]}),
    stride=dict(root=(0, 0, -.16), feet={"Left": (.0, -.48, 4), "Right": (.0, .46, -6), "RightPitch": 42, "RightLift": .07}, G={"Hips": [("Z", -8), ("X", 3)], "Chest": [("Z", 10)], "LeftUpperArm": [("Y", 14), ("X", 30)], "RightUpperArm": [("Y", -14), ("X", -30)]}),
    knee=dict(root=(0, 0, 0), G={"LeftUpperLeg": [("X", -92)], "LeftLowerLeg": [("X", 100)], "LeftFoot": [("X", 20)]}),
    roll=dict(G={"LeftUpperArm": [("Y", 27), ("X", -70)], "RightUpperArm": [("Y", -27), ("X", -70)], "LeftLowerArm": [("Y", 0)], "RightLowerArm": [("Y", 0)]}, L={"LeftHand": [("y", 80)], "RightHand": [("y", -80)]}),
    wrists=dict(L={"LeftHand": [("x", 62)], "RightHand": [("x", -58)]}), feet=dict(L={"LeftFoot": [("x", -28)], "RightFoot": [("x", 24)], "LeftToes": [("x", 38)], "RightToes": [("x", -34)]}),
    nod=dict(G={"Neck": [("X", 26)], "Head": [("X", 26)]}), up=dict(G={"Neck": [("X", -24)], "Head": [("X", -24)]}), side=dict(G={"Neck": [("Z", 30)], "Head": [("Z", 42)]}), jaw=dict(L={"Jaw": [("x", 16)]}))


def pose(stage, name):
    k = POSES[name]; return stage.still(G=k.get("G"), L=k.get("L"), root=k.get("root", (0, 0, 0)), feet=k.get("feet"))
