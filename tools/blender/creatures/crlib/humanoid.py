"""Shared Unity-Humanoid armature per ART_DIRECTION 9 + parametric body/clothing kit.

Bone names / hierarchy match ART_DIRECTION 9.2 exactly (Unity HumanBodyBones names,
Root carrier, *_Twist helpers, sockets prop_l/prop_r/spine_socket_back/hip_socket_l/r,
HeadTop_End, ik_* targets). Rest pose = T-pose, character faces -Y, left side = +X.
Bones are built for a 1.80 m reference and *proportion-scaled* per creature (the spec
says scale the mesh, not the rig, for other heights; for enemies far outside the 1.55-
1.95 m NPC range (Usher 2.6 m, Wreck-Captain 2.5 m) the joints are scaled with the mesh
so Unity's Humanoid avatar still maps 1:1 and retargeting just scales.)
"""
import math
import numpy as np
from . import core, rig
from .rig import BoneSpec

SIDES = (("Left", 1.0), ("Right", -1.0))
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")
SEGS = ("Proximal", "Intermediate", "Distal")


class Skel:
    """Joint positions (metres) for a T-pose humanoid."""

    def __init__(self, height=1.8, shoulder=1.0, hips=1.0, arm=1.0, arm_l=1.0, arm_r=1.0,
                 leg=1.0, neck=1.0, head=1.0, hand=1.0, torso=1.0, girth=1.0):
        top = 0.93 * leg + 0.51 * torso + 0.11 * neck + 0.213 * head
        s = height / top  # skull top lands exactly at `height` whatever the proportions
        self.s = s
        self.height = height
        self.girth = girth
        self.head_scale = head
        self.hand_scale = hand
        legz = leg  # leg length factor (relative)
        # vertical landmarks for 1.8 m, then scaled
        hip_z = 0.93 * legz
        tor = torso
        self.j = j = {}
        j["Root"] = np.array([0, 0, 0.0])
        j["Hips"] = np.array([0, 0.0, hip_z])
        j["Spine"] = np.array([0, 0.0, hip_z + 0.10 * tor])
        j["Chest"] = np.array([0, 0.0, hip_z + 0.23 * tor])
        j["UpperChest"] = np.array([0, 0.0, hip_z + 0.37 * tor])
        j["Neck"] = np.array([0, 0.005, hip_z + 0.51 * tor])
        j["Head"] = np.array([0, 0.0, hip_z + 0.51 * tor + 0.11 * neck])
        j["HeadTop"] = j["Head"] + np.array([0, 0, 0.213 * head])
        sh_z = hip_z + 0.515 * tor
        for side, sx in SIDES:
            al = arm * (arm_l if side == "Left" else arm_r)
            j[side + "Shoulder"] = np.array([0.025 * sx, 0.0, sh_z - 0.005])
            j[side + "UpperArm"] = np.array([0.175 * shoulder * sx, 0.01, sh_z])
            ua = j[side + "UpperArm"]
            j[side + "LowerArm"] = ua + np.array([0.28 * al * sx, 0, 0])
            j[side + "Hand"] = j[side + "LowerArm"] + np.array([0.255 * al * sx, 0, 0])
            hd = j[side + "Hand"]
            hs = hand
            j[side + "HandEnd"] = hd + np.array([0.09 * hs * sx, 0, 0])
            # fingers: proximal start, direction, segment lengths
            fdef = {
                "Index": ((0.090, -0.024, 0.0), (1, -0.08, 0), (0.042, 0.025, 0.020)),
                "Middle": ((0.092, -0.007, 0.0), (1, 0, 0), (0.046, 0.028, 0.021)),
                "Ring": ((0.088, 0.010, 0.0), (1, 0.06, 0), (0.042, 0.026, 0.020)),
                "Little": ((0.080, 0.026, -0.002), (1, 0.15, 0), (0.033, 0.020, 0.018)),
                "Thumb": ((0.025, -0.028, -0.010), (0.55, -0.75, -0.25), (0.040, 0.032, 0.026)),
            }
            for f, (o, d, ls) in fdef.items():
                d = np.array(d, float); d /= np.linalg.norm(d)
                d[0] *= sx
                p = hd + np.array([o[0] * sx, o[1], o[2]]) * hs
                pts = [p]
                for L in ls:
                    p = p + d * L * hs
                    pts.append(p)
                j[side + f] = pts
        for side, sx in SIDES:
            hx = 0.092 * hips * sx
            j[side + "UpperLeg"] = np.array([hx, 0.0, hip_z - 0.02])
            j[side + "LowerLeg"] = np.array([hx * 0.98, -0.005, 0.505 * legz])
            j[side + "Foot"] = np.array([hx * 0.97, 0.02, 0.085])
            j[side + "Toes"] = np.array([hx * 0.97, -0.10, 0.025])
            j[side + "ToesEnd"] = np.array([hx * 0.97, -0.165, 0.02])
        # scale everything
        for k, v in j.items():
            if isinstance(v, list):
                j[k] = [p * s for p in v]
            else:
                j[k] = v * s

    def __getitem__(self, k):
        return self.j[k]

    # -- convenient landmarks
    def z(self, name):
        return float(self.j[name][2])


def bone_specs(sk, extra=()):
    j = sk.j
    s = sk.s
    up = (0, 0, 1)
    fwd = (0, -1, 0)
    B = []
    B.append(BoneSpec("Root", (0, 0, 0), (0, 0.0, 0.2 * s), None, False, fwd))
    B.append(BoneSpec("Hips", j["Hips"], j["Spine"], "Root", True, fwd))
    B.append(BoneSpec("Spine", j["Spine"], j["Chest"], "Hips", True, fwd))
    B.append(BoneSpec("Chest", j["Chest"], j["UpperChest"], "Spine", True, fwd))
    B.append(BoneSpec("UpperChest", j["UpperChest"], j["Neck"], "Chest", True, fwd))
    B.append(BoneSpec("Neck", j["Neck"], j["Head"], "UpperChest", True, fwd))
    B.append(BoneSpec("Head", j["Head"], j["Head"] + np.array([0, 0, 0.17 * s * sk.head_scale]), "Neck", True, fwd))
    hs = sk.head_scale * s
    B.append(BoneSpec("LeftEye", j["Head"] + np.array([0.032, -0.075, 0.095]) * hs,
                      j["Head"] + np.array([0.032, -0.105, 0.095]) * hs, "Head", True, up))
    B.append(BoneSpec("RightEye", j["Head"] + np.array([-0.032, -0.075, 0.095]) * hs,
                      j["Head"] + np.array([-0.032, -0.105, 0.095]) * hs, "Head", True, up))
    B.append(BoneSpec("Jaw", j["Head"] + np.array([0, -0.005, 0.03]) * hs,
                      j["Head"] + np.array([0, -0.085, -0.035]) * hs, "Head", True, up))
    B.append(BoneSpec("HeadTop_End", j["HeadTop"], j["HeadTop"] + np.array([0, 0, 0.06 * s]), "Head", False, fwd))
    B.append(BoneSpec("spine_socket_back", j["UpperChest"] + np.array([0, 0.14, 0.02]) * s,
                      j["UpperChest"] + np.array([0, 0.14, 0.12]) * s, "UpperChest", False, fwd))
    for side, sx in SIDES:
        L = side
        zarm = (0, -1, 0)
        B.append(BoneSpec(L + "Shoulder", j[L + "Shoulder"], j[L + "UpperArm"], "UpperChest", True, zarm))
        B.append(BoneSpec(L + "UpperArm", j[L + "UpperArm"], j[L + "LowerArm"], L + "Shoulder", True, zarm))
        mid = (j[L + "UpperArm"] + j[L + "LowerArm"]) / 2
        B.append(BoneSpec(L + "UpperArm_Twist", mid, j[L + "LowerArm"], L + "UpperArm", True, zarm))
        B.append(BoneSpec(L + "LowerArm", j[L + "LowerArm"], j[L + "Hand"], L + "UpperArm", True, zarm))
        mid = (j[L + "LowerArm"] + j[L + "Hand"]) / 2
        B.append(BoneSpec(L + "LowerArm_Twist", mid, j[L + "Hand"], L + "LowerArm", True, zarm))
        B.append(BoneSpec(L + "Hand", j[L + "Hand"], j[L + "HandEnd"], L + "LowerArm", True, zarm))
        for f in FINGERS:
            pts = j[L + f]
            par = L + "Hand"
            for k, sg in enumerate(SEGS):
                n = f"{L}{f}{sg}"
                B.append(BoneSpec(n, pts[k], pts[k + 1], par, True, up))
                par = n
        pr = j[L + "Hand"] + np.array([0.05 * sx, 0.0, -0.035]) * s
        B.append(BoneSpec("prop_" + side[0].lower(), pr, pr + np.array([0, -0.1 * s, 0]), L + "Hand", False, up))
        B.append(BoneSpec(L + "UpperLeg", j[L + "UpperLeg"], j[L + "LowerLeg"], "Hips", True, fwd))
        B.append(BoneSpec(L + "LowerLeg", j[L + "LowerLeg"], j[L + "Foot"], L + "UpperLeg", True, fwd))
        B.append(BoneSpec(L + "Foot", j[L + "Foot"], j[L + "Toes"], L + "LowerLeg", True, up))
        B.append(BoneSpec(L + "Toes", j[L + "Toes"], j[L + "ToesEnd"], L + "Foot", True, up))
        hsock = j["Hips"] + np.array([0.19 * sx, 0.0, -0.06]) * s
        B.append(BoneSpec("hip_socket_" + side[0].lower(), hsock, hsock + np.array([0, 0, -0.1 * s]), "Hips", False, fwd))
    for side, sx in SIDES:
        c = side[0].lower()
        f = j[side + "Foot"]
        B.append(BoneSpec("ik_foot_" + c, (f[0], f[1], 0), (f[0], f[1] - 0.1 * s, 0), "Root", False, up))
        h = j[side + "Hand"]
        B.append(BoneSpec("ik_hand_" + c, h, h + np.array([0.1 * sx * s, 0, 0]), "Root", False, (0, -1, 0)))
    B.extend(extra)
    return B


def build_armature(sk, extra=()):
    return rig.make_armature(bone_specs(sk, extra))


# ----------------------------------------------------------------------------- bone sets for weighting
def bones_matching(arm_ob, *subs, exclude=()):
    out = []
    for b in arm_ob.data.bones:
        if not b.use_deform:
            continue
        if any(s in b.name for s in subs) and not any(e in b.name for e in exclude):
            out.append(b.name)
    return out


TORSO = ["Hips", "Spine", "Chest", "UpperChest"]
NECKHEAD = ["Neck", "Head"]


def arm_bones(side):
    return [side + n for n in ("Shoulder", "UpperArm", "UpperArm_Twist", "LowerArm", "LowerArm_Twist")]


def leg_bones(side):
    return [side + n for n in ("UpperLeg", "LowerLeg", "Foot", "Toes")]


ARMS = arm_bones("Left") + arm_bones("Right")
LEGS = leg_bones("Left") + leg_bones("Right")
THIGHS = ["LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"]


# ----------------------------------------------------------------------------- body kit
def P(*a):
    return np.array(a, float)


def torso(bm, sk, inflate=0.0, w=1.0, d=1.0, belly=0.0, chest=1.0, hunch=0.0, z0=None, z1=None,
          sections=None, sides=16, cap0=True, cap1=True, xshift=0.0):
    """Torso loft from crotch to neck base. Sections (fraction along hip->neck, rx, ry, yoff)."""
    s = sk.s * sk.girth
    hz = sk.z("Hips"); nz = sk.z("Neck")
    L = nz - hz
    sec = sections or [
        (-0.12, 0.150, 0.110, 0.0),
        (0.00, 0.175, 0.122, 0.0),
        (0.22, 0.148, 0.110, -0.012 - belly),
        (0.45, 0.160 * chest, 0.118 * chest, -0.01),
        (0.70, 0.178 * chest, 0.122 * chest, -0.012),
        (0.90, 0.185, 0.100, 0.005),
        (1.00, 0.110, 0.075, 0.01),
        (1.06, 0.065, 0.060, 0.012),
    ]
    pts, rad = [], []
    for f, rx, ry, yo in sec:
        z = hz + f * L
        if z0 is not None and z < z0 - 1e-6:
            continue
        if z1 is not None and z > z1 + 1e-6:
            continue
        y = yo * sk.s + hunch * max(f - 0.3, 0) ** 1.5 * 0.25 * sk.s
        pts.append(P(xshift, y, z))
        rad.append((rx * s * w + inflate, ry * s * d + inflate))
    core.tube(bm, pts, rad, sides=sides, cap0=cap0, cap1=cap1, smooth=3)


def skirt(bm, sk, z_top, z_bot, r_top, r_bot, flare_back=0.0, sides=20, yoff=0.0, open_front=0.0):
    """Coat skirt / dress below the waist: tapered elliptical tube, optional split at front."""
    s = sk.s
    n = 6
    pts, rad = [], []
    for i in range(n + 1):
        t = i / n
        z = z_top + (z_bot - z_top) * t
        rx = r_top[0] + (r_bot[0] - r_top[0]) * t ** 0.8
        ry = r_top[1] + (r_bot[1] - r_top[1]) * t ** 0.8
        pts.append(P(0, yoff + flare_back * t * 0.5, z))
        rad.append((rx, ry + flare_back * t * 0.5))

    def prof(a, f):
        return 1.0
    core.tube(bm, pts, rad, sides=sides, cap0=True, cap1=True, smooth=1, profile=prof, cap_depth=0.05)


def arm(bm, sk, side, inflate=0.0, r=(0.058, 0.045, 0.040, 0.030), to="Hand", start_in=0.6, cuff=0.0,
        sides=10, swell=0.0):
    j = sk.j
    s = sk.s * sk.girth
    sh = j[side + "UpperArm"]
    el = j[side + "LowerArm"]
    wr = j[side + "Hand"]
    inner = j[side + "Shoulder"] + (sh - j[side + "Shoulder"]) * start_in
    fore = el + (wr - el) * 0.35
    pts = [inner, sh, (sh + el) / 2, el, fore, wr]
    rr = [r[0] * 1.05, r[0], r[0] * 0.92 + swell, r[1], r[2] + swell * 0.5, r[3]]
    if to == "Elbow":
        pts, rr = pts[:4], rr[:4]
    rr = [x * s + inflate for x in rr]
    if cuff:
        rr[-1] += cuff
    core.tube(bm, pts, rr, sides=sides, xref=(0, 0, 1), smooth=2)


def hand(bm, sk, side, scale=1.0, finger_r=0.0095, extra_joint=False, claw=0.0, mitten=False):
    j = sk.j
    s = sk.s * scale
    sx = 1 if side == "Left" else -1
    hd = j[side + "Hand"]
    he = j[side + "HandEnd"]
    c = (hd + he) / 2 + P(0, 0, -0.003)
    hl = np.linalg.norm(he - hd)
    core.ellipsoid(bm, c, (hl * 0.62 * scale / (s / sk.s), 0.045 * s, 0.017 * s), segs=12, rings=8)
    core.ellipsoid(bm, hd + P(0.005 * sx, 0, 0), (0.03 * s, 0.032 * s, 0.022 * s), segs=10, rings=6)
    if mitten:
        core.ellipsoid(bm, he + P(0.03 * sx, 0, -0.005) * s, (0.045 * s, 0.045 * s, 0.018 * s), segs=10, rings=6)
        return
    for f in FINGERS:
        pts = list(j[side + f])
        if extra_joint and f in ("Index", "Middle", "Ring"):
            d = pts[-1] - pts[-2]
            pts.append(pts[-1] + d * 1.1)
        if claw:
            d = pts[-1] - pts[-2]
            pts.append(pts[-1] + d / np.linalg.norm(d) * claw)
        fr = finger_r * s * (1.25 if f == "Thumb" else 1.0)
        rr = [fr * (1.0 - 0.12 * k) for k in range(len(pts))]
        if claw:
            rr[-1] = fr * 0.2
        core.tube(bm, pts, rr, sides=6, smooth=2)


def leg(bm, sk, side, inflate=0.0, r=(0.088, 0.072, 0.052, 0.054, 0.034), to="Foot", sides=12, top_in=0.5):
    j = sk.j
    s = sk.s * sk.girth
    hp = j[side + "UpperLeg"]
    kn = j[side + "LowerLeg"]
    an = j[side + "Foot"]
    top = hp + P(-hp[0] * top_in, 0, 0.04 * sk.s)
    pts = [top, hp, hp + (kn - hp) * 0.45, kn, kn + (an - kn) * 0.3, an]
    rr = [r[0] * 1.05, r[0], r[1], r[2], r[3], r[4]]
    if to == "Knee":
        pts, rr = pts[:4], rr[:4]
    rr = [x * s + inflate for x in rr]
    core.tube(bm, pts, rr, sides=sides, xref=(1, 0, 0), smooth=2)


def foot(bm, sk, side, scale=1.0, boot_h=0.0, inflate=0.0):
    j = sk.j
    s = sk.s * scale
    an = j[side + "Foot"]
    te = j[side + "ToesEnd"]
    heel = P(an[0], an[1] + 0.045 * s, 0.05 * s)
    toe = P(te[0], te[1] - 0.01 * s, 0.035 * s)
    mid = (heel + toe) / 2 + P(0, 0, 0.015 * s)
    core.tube(bm, [heel, mid, toe], [(0.045 * s + inflate, 0.05 * s + inflate), (0.05 * s + inflate, 0.045 * s + inflate),
                                     (0.042 * s + inflate, 0.03 * s + inflate)],
              sides=10, xref=(1, 0, 0), smooth=3)
    if boot_h > 0:
        core.tube(bm, [an + P(0, 0.01, -0.06) * s, an + P(0, 0, boot_h) * s],
                  [0.052 * s + inflate, 0.05 * s + inflate], sides=10, smooth=2)


def head(bm, sk, jaw=1.0, cranium=1.0, nose=True, ears=True, brow=0.0, tilt=0.0, faceless=False,
         cheek_split=0.0):
    j = sk.j
    s = sk.s * sk.head_scale
    hb = j["Head"]
    nb = j["Neck"]
    core.tube(bm, [nb + P(0, 0.0, -0.03) * sk.s, hb + P(0, 0.005, 0.02) * s], [0.058 * sk.s * sk.girth, 0.05 * s],
              sides=10, smooth=2)
    c = hb + P(0, -0.005, 0.105) * s
    core.ellipsoid(bm, c, (0.074 * s * cranium, 0.092 * s * cranium, 0.108 * s), segs=16, rings=12)
    core.ellipsoid(bm, hb + P(0, -0.045, 0.045) * s, (0.058 * s, 0.06 * s * jaw, 0.05 * s * jaw), segs=12, rings=8)
    if not faceless:
        if nose:
            core.ellipsoid(bm, hb + P(0, -0.1, 0.1) * s, (0.012 * s, 0.018 * s, 0.026 * s), rot=(-15, 0, 0), segs=8, rings=6)
        if brow:
            core.ellipsoid(bm, hb + P(0, -0.083, 0.128) * s, (0.06 * s, 0.018 * s, 0.014 * s * brow), segs=10, rings=6)
        core.ellipsoid(bm, hb + P(0, -0.075, 0.035) * s, (0.03 * s, 0.025 * s, 0.022 * s), segs=8, rings=6)  # chin
    if ears:
        for sx in (1, -1):
            core.ellipsoid(bm, hb + P(0.073 * sx, 0.0, 0.1) * s, (0.012 * s, 0.02 * s, 0.03 * s), segs=8, rings=6)


def eyes(bm, sk, r=0.013, spread=1.0, yoff=0.0, zoff=0.0, count=2, scale_z=1.0):
    s = sk.s * sk.head_scale
    hb = sk.j["Head"]
    for sx in ((1, -1) if count == 2 else (0,)):
        core.ellipsoid(bm, hb + P(0.032 * sx * spread, -0.079 + yoff, 0.098 + zoff) * s, (r * s, r * s * 0.6, r * s * scale_z),
                       segs=8, rings=6)


# ----------------------------------------------------------------------------- hats & props
def hat_souwester(bm, sk, tilt_back=0.0):
    hb = sk.j["Head"]
    s = sk.s * sk.head_scale
    c = hb + P(0, 0.0, 0.15) * s
    core.ellipsoid(bm, c, (0.088 * s, 0.1 * s, 0.075 * s), segs=14, rings=8)
    # brim: wide, long at the back
    core.ellipsoid(bm, hb + P(0, 0.035, 0.125) * s, (0.15 * s, 0.175 * s, 0.014 * s), rot=(-12 - tilt_back, 0, 0), segs=18, rings=6)


def hat_fedora(bm, sk):
    hb = sk.j["Head"]
    s = sk.s * sk.head_scale
    core.tube(bm, [hb + P(0, 0, 0.155) * s, hb + P(0, 0, 0.235) * s], [(0.083 * s, 0.098 * s), (0.07 * s, 0.085 * s)],
              sides=14, smooth=2)
    core.ellipsoid(bm, hb + P(0, -0.005, 0.158) * s, (0.16 * s, 0.17 * s, 0.01 * s), segs=18, rings=6)
    core.ellipsoid(bm, hb + P(0, 0, 0.232) * s, (0.05 * s, 0.07 * s, 0.012 * s), segs=10, rings=4)


def gaff_hook(bm, base, direction, length=1.0, hook_r=0.07, r=0.014, up=(0, 0, 1)):
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    tip = base + d * length
    core.tube(bm, [base, tip], [r, r * 0.9], sides=8, smooth=1)
    u = np.asarray(up, float)
    u = u - d * np.dot(u, d); u /= np.linalg.norm(u)
    pts = [tip]
    for k in range(1, 7):
        a = math.pi * k / 6 * 1.1
        pts.append(tip + d * math.sin(a) * hook_r + u * (1 - math.cos(a)) * hook_r)
    core.tube(bm, pts, [r * 0.6 * (1 - 0.1 * i) for i in range(len(pts))], sides=6, smooth=2)
    return tip


def lantern(bm, c, s=1.0):
    core.tube(bm, [c + P(0, 0, -0.12) * s, c + P(0, 0, -0.1) * s], [0.07 * s, 0.07 * s], sides=10, smooth=1)
    core.tube(bm, [c + P(0, 0, 0.1) * s, c + P(0, 0, 0.14) * s], [0.07 * s, 0.03 * s], sides=10, smooth=1)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        core.cylinder(bm, c + P(0.055 * sx, 0.055 * sy, -0.1) * s, c + P(0.055 * sx, 0.055 * sy, 0.1) * s, 0.006 * s, segs=5)
    core.tube(bm, [c + P(0, 0, 0.14) * s, c + P(0, 0, 0.2) * s], [0.01 * s, 0.01 * s], sides=5, smooth=1)


def std_pose(arms_down=72, elbow=20, fwd=8, extra=()):
    """Relaxed preview pose (arms lowered from T-pose)."""
    p = [
        ("LeftUpperArm", (0, 1, 0), arms_down), ("RightUpperArm", (0, 1, 0), -arms_down),
        ("LeftUpperArm", (1, 0, 0), -fwd), ("RightUpperArm", (1, 0, 0), -fwd),
        ("LeftLowerArm", (1, 0, 0), -elbow), ("RightLowerArm", (1, 0, 0), -elbow),
    ]
    return p + list(extra)
