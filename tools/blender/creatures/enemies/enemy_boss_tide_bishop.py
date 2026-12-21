"""Father Josiah Crane, the Tide-Bishop (enemy_boss_tide_bishop) - Act I boss, three phase meshes.

P1 The Sermon (1.9 m): tall priest in soaked vestments, mitre fused to the skull, boathook crozier,
   censer on a chain that is part of his left arm, congregation candles embedded in his back.
   Wrong: only the mouth moves (shape key jawOpen); vestments dry where they should be wet and wet where
   they shouldn't (material mask, see notes). Must read as tragic, not monstrous.
P2 The Mouth Opens (3.2 m): elongated, vestments split into strips and membrane, light pours from the
   throat and eyes, right arm opens from the elbow into four tendrils (tendril{A..D}_r_01..05).
P3 Low Tide (4 m total): torso rooted into a mass of Hue-glass roots rising to the fragment; afraid.
   Same humanoid bones for the upper body (+ glassroot{A..F}_01..03, legs buried).
Files: <id>.fbx (P1, shape keys jawOpen / jaw_unhinge), <id>_p2.fbx, <id>_p3.fbx.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, humanoid as H, pipeline, rig, shapes
from crlib.humanoid import P

EID = "enemy_boss_tide_bishop"


def mitre(b, sk, scale=1.0, fused=True):
    hb = sk["Head"]; hs = sk.s * sk.head_scale
    m = b.group("mitre", "ClothChasuble", voxel=0.008, disp=0.003, budget=1600)
    secs = [(0.12, 0.078, 0.092), (0.2, 0.085, 0.07), (0.3, 0.08, 0.05), (0.38 * scale, 0.055, 0.032), (0.44 * scale, 0.01, 0.01)]
    core.tube(m, [hb + P(0, 0.0, z) * hs for z, _, _ in secs], [(rx * hs, ry * hs) for _, rx, ry in secs], sides=14,
              xref=(1, 0, 0), smooth=2)
    for sx in (1, -1):  # lappets down the back
        core.tube(m, [hb + P(0.03 * sx, 0.08, 0.1) * hs, hb + P(0.035 * sx, 0.11, -0.05) * hs, hb + P(0.04 * sx, 0.12, -0.2) * hs],
                  [(0.02 * hs, 0.004), (0.022 * hs, 0.004), (0.022 * hs, 0.004)], sides=4, smooth=2, xref=(1, 0, 0))
    g = b.group("mitre_gold", "Gold", remesh=False, budget=0)
    core.tube(g, [hb + P(0, 0, 0.12) * hs, hb + P(0, 0, 0.135) * hs], [(0.082 * hs, 0.096 * hs), (0.083 * hs, 0.094 * hs)],
              sides=16, smooth=1)
    core.box(g, hb + P(0, -0.075, 0.25 * scale) * hs, (0.016 * hs, 0.01 * hs, 0.22 * scale * hs))
    core.box(g, hb + P(0, -0.07, 0.24 * scale) * hs, (0.08 * hs, 0.01 * hs, 0.016 * hs))
    return ["mitre", "mitre_gold"]


def fusion_veins(skin, sk, n=7, rng=None):
    """Skin creeping up onto the mitre: the mitre is fused to the skull."""
    hb = sk["Head"]; hs = sk.s * sk.head_scale
    for k in range(n):
        a = -1.2 + 2.4 * k / (n - 1)
        p0 = hb + P(0.075 * math.sin(a), -0.075 * math.cos(a) + 0.0, 0.1) * hs
        p1 = hb + P(0.07 * math.sin(a), -0.068 * math.cos(a), 0.19 + 0.02 * (k % 3)) * hs
        core.tube(skin, [p0, (p0 + p1) / 2 + P(0, -0.005, 0), p1], [0.008 * hs, 0.006 * hs, 0.002 * hs], sides=5, smooth=2)


def candles(b, sk, rng, n=9):
    wax = b.group("candles", "CandleWax", remesh=False, budget=0)
    fl = b.group("flames", "Flame", remesh=False, budget=0)
    s = sk.s
    for k in range(n):
        a = rng.uniform(-1.2, 1.2)
        z = rng.uniform(sk.z("Chest"), sk.z("UpperChest") + 0.08 * s)
        base = P(0.17 * math.sin(a) * s, 0.12 * math.cos(a) * s, z)
        d = P(math.sin(a) * 0.4, 1.0, rng.uniform(0.6, 1.2)); d /= np.linalg.norm(d)
        h = rng.uniform(0.07, 0.16) * s
        core.cylinder(wax, base, base + d * h, 0.016 * s, segs=8)
        core.ellipsoid(fl, base + d * (h + 0.022 * s), (0.008 * s, 0.008 * s, 0.018 * s), segs=6, rings=4)
    return ["candles", "flames"]


def censer(b, sk, side="Left", drop=0.55):
    """The censer chain grows out of his wrist (part of his arm)."""
    s = sk.s
    sx = 1 if side == "Left" else -1
    w = sk[side + "Hand"] + P(-0.01 * sx, 0, -0.03) * s
    c = w + P(0.02 * sx, 0, -drop) * s
    chain = b.group("censer_chain", "SkinDrowned", remesh=False, budget=0)
    for k in range(10):
        p = w + (c + P(0, 0, 0.1) * s - w) * (k + 0.5) / 10
        r = 0.012 * s * (1.0 - 0.04 * k)
        core.ellipsoid(chain, p, (r, r * 0.5, r * 2.0), rot=(0, 0, 90 * (k % 2)), segs=6, rings=4)
    br = b.group("censer", "Brass", remesh=False, budget=0)
    core.ellipsoid(br, c, (0.085 * s, 0.085 * s, 0.07 * s), segs=14, rings=8)
    core.tube(br, [c + P(0, 0, 0.05) * s, c + P(0, 0, 0.13) * s], [0.06 * s, 0.015 * s], sides=12, smooth=2)
    core.tube(br, [c + P(0, 0, -0.06) * s, c + P(0, 0, -0.1) * s], [0.03 * s, 0.04 * s], sides=10, smooth=1)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    for k in range(8):  # Hue glowing through the perforations
        a = 2 * math.pi * k / 8
        core.ellipsoid(hue, c + P(0.083 * math.cos(a), 0.083 * math.sin(a), 0.0) * s, (0.012 * s,) * 3, segs=5, rings=3)
    return c, w


def priest_body(b, sk, phase, rng):
    s = sk.s
    hz = sk.z("Hips")
    skin = b.group("skin", "SkinDrowned", voxel=0.008 if phase == 1 else 0.011, disp=0.003, disp_scale=0.05,
                   budget=4600 if phase == 1 else 4000)
    H.head(skin, sk, jaw=0.95 if phase == 1 else 1.0, cranium=0.96, brow=1.1)
    for sx in (1, -1):  # gaunt cheekbones
        core.ellipsoid(skin, sk["Head"] + P(0.048 * sx, -0.066, 0.085) * s * sk.head_scale, (0.02 * s, 0.015 * s, 0.014 * s),
                       segs=8, rings=4)
    fusion_veins(skin, sk, rng=rng)
    hands = ("Left", "Right") if phase != 2 else ("Left",)
    for side in hands:
        H.hand(skin, sk, side, scale=1.1, extra_joint=(phase == 2))
        j = sk.j
        core.tube(skin, [j[side + "LowerArm"] + (j[side + "Hand"] - j[side + "LowerArm"]) * 0.5, j[side + "Hand"]],
                  [0.032 * s, 0.027 * s], sides=10, smooth=1)
    alb = b.group("alb", "ClothVestment", voxel=0.013, disp=0.01, disp_scale=0.2, budget=5200 if phase == 1 else 4800)
    H.torso(alb, sk, inflate=0.018, w=0.95)
    for side in ("Left", "Right"):
        if phase == 2 and side == "Right":
            H.arm(alb, sk, side, inflate=0.02, to="Elbow", r=(0.055, 0.05, 0.05, 0.04))
        else:
            H.arm(alb, sk, side, inflate=0.018, cuff=0.025)
    if phase == 1:
        H.skirt(alb, sk, hz + 0.06 * s, 0.05 * s, (0.19 * s, 0.15 * s), (0.27 * s, 0.24 * s), flare_back=0.04)
    chas = b.group("chasuble", "ClothChasuble", voxel=0.013, disp=0.012, disp_scale=0.25, budget=4400 if phase == 1 else 3000)
    nz = sk.z("Neck"); uz = sk.z("UpperChest")
    if phase == 1:
        core.tube(chas, [P(0, 0, nz + 0.02 * s), P(0, 0, uz + 0.06 * s), P(0, 0, sk.z("Chest")), P(0, 0, hz), P(0, 0, 0.62 * s)],
                  [(0.1 * s, 0.085 * s), (0.31 * s, 0.17 * s), (0.33 * s, 0.17 * s), (0.32 * s, 0.17 * s), (0.31 * s, 0.17 * s)],
                  sides=20, smooth=2, xref=(1, 0, 0), cap_depth=0.05)
        gold = b.group("orphrey", "Gold", remesh=False, budget=0)
        core.box(gold, P(0, -0.172 * s, (uz + 0.62 * s) / 2), (0.06 * s, 0.006 * s, uz - 0.62 * s))
        for sx in (1, -1):
            core.box(gold, P(0.09 * sx * s, -0.165 * s, uz + 0.04 * s), (0.18 * s, 0.006 * s, 0.05 * s), rot=(0, -35 * sx, 0))
    else:
        # split vestments: ragged strips hanging from the shoulders/waist
        for k in range(10):
            a = 2 * math.pi * (k + 0.5) / 10
            top = P(0.27 * math.cos(a) * s, 0.17 * math.sin(a) * s, uz + 0.02 * s)
            mid = P(0.3 * math.cos(a) * s, 0.2 * math.sin(a) * s, hz)
            bot = P(0.36 * math.cos(a) * s, 0.26 * math.sin(a) * s, rng.uniform(0.1, 0.3) * s)
            core.tube(chas, [top, mid, bot], [(0.07 * s, 0.01 * s), (0.075 * s, 0.01 * s), (0.04 * s, 0.008 * s)], sides=4,
                      xref=(-math.sin(a), math.cos(a), 0), smooth=3)
    shoes = b.group("shoes", "LeatherBlack", voxel=0.01, budget=700)
    if phase != 3:
        for side in ("Left", "Right"):
            H.foot(shoes, sk, side, scale=0.95)
            if phase == 2:
                j = sk.j
                core.tube(skin, [j[side + "LowerLeg"], j[side + "Foot"]], [0.04 * s, 0.03 * s], sides=10, smooth=1)
    eyes = b.group("eyes", "EyeDark" if phase == 1 else "Hue", remesh=False, budget=0)
    H.eyes(eyes, sk, r=0.011)
    gb = {"alb": H.TORSO + ["Neck"] + H.ARMS + H.LEGS, "chasuble": H.TORSO + ["Neck"] + H.THIGHS + ["LeftUpperArm", "RightUpperArm"],
          "orphrey": H.TORSO, "shoes": H.LEGS, "eyes": ["Head"], "mitre": ["Head"], "mitre_gold": ["Head"],
          "candles": ["Chest", "UpperChest"], "flames": ["Chest", "UpperChest"]}
    return gb


def crozier(b, sk):
    """Boathook crozier through the right fist (pole along -Y in T-pose = upright when the forearm is forward)."""
    s = sk.s
    g = sk["RightHand"] + P(-0.05, 0, -0.015) * s
    w = b.group("crozier", "Wood", remesh=False, budget=0)
    core.cylinder(w, g + P(0, 0.75, 0) * s, g + P(0, -1.3, 0) * s, 0.02 * s, segs=8)
    i = b.group("crozier_iron", "Iron", remesh=False, budget=0)
    tip = g + P(0, -1.3, 0) * s
    core.tube(i, [tip, tip + P(0, -0.22, 0) * s], [0.016 * s, 0.003], sides=6, smooth=1)  # spike
    H.gaff_hook(i, tip + P(0, 0.02, 0) * s, (0, -1, 0), length=0.06 * s, hook_r=0.11 * s, r=0.014 * s, up=(1, 0, 0))
    # the crook: a fishing boathook bent into a shepherd's curl
    pts = [tip + P(0, 0.0, 0) * s] + [tip + P(-0.12 * (1 - math.cos(t)), -0.12 * math.sin(t) - 0.02, 0) * s for t in np.linspace(0.3, 3.6, 8)]
    core.tube(i, pts, [0.013 * s] * len(pts), sides=6, smooth=2)
    return ["crozier", "crozier_iron"]


# ----------------------------------------------------------------------------- phases
def phase1():
    core.reset_scene()
    rng = np.random.default_rng(101)
    sk = H.Skel(height=1.66, shoulder=1.0, girth=0.9, arm=1.04, hand=1.12, neck=1.1)
    s = sk.s
    extra = rig.chain("censer_chain", [sk["LeftHand"] + P(-0.01, 0, -0.03) * s, sk["LeftHand"] + P(0.0, 0, -0.3) * s,
                                       sk["LeftHand"] + P(0.01, 0, -0.55) * s], "LeftHand", zaxis=(0, -1, 0))
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    gb = priest_body(b, sk, 1, rng)
    mitre(b, sk, 1.0)
    candles(b, sk, rng)
    crozier(b, sk)
    censer(b, sk)
    cb = [x.name for x in extra]
    gb.update({"crozier": ["RightHand"], "crozier_iron": ["RightHand"], "censer_chain": ["LeftHand"] + cb,
               "censer": [cb[-1]], "hue": [cb[-1]]})
    rigid = ("mitre", "mitre_gold", "candles", "flames", "crozier", "crozier_iron", "censer", "hue", "eyes")
    pose = [("RightUpperArm", (0, 1, 0), -72), ("RightUpperArm", (0, 0, 1), 12), ("RightLowerArm", (1, 0, 0), -85),
            ("LeftUpperArm", (0, 1, 0), 75), ("LeftLowerArm", (1, 0, 0), -15), ("censer_chain_01", (0, 1, 0), -10),
            ("Neck", (1, 0, 0), 6), ("Head", (1, 0, 0), 4)]

    def shape_fn(o):
        return [shapes.jaw_open(o, sk, deg=14, name="jawOpen"),
                shapes.jaw_open(o, sk, deg=55, name="jaw_unhinge", extra_drop=0.05 * s)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=rigid, pose=pose, shape_fn=shape_fn, lod_ratio=0.6,
        notes="P1 The Sermon. Shared humanoid rig (+ censer_chain_01..02, the chain grows from his wrist). "
              "Only the mouth moves: drive jawOpen; jaw_unhinge = transition_1. Wet/dry wrongness: invert the "
              "SG_Wetness mask on M_Cr_ClothVestment/ClothChasuble (dry hem in water, wet shoulders). Candles (Flame, "
              "1850 K) are human light. Crozier rigid to RightHand, upright when the forearm points forward.")
    return frag


def phase2():
    core.reset_scene()
    rng = np.random.default_rng(202)
    sk = H.Skel(height=2.62, shoulder=1.0, girth=0.74, arm=1.22, leg=1.12, neck=1.45, hand=1.25, torso=1.15)
    s = sk.s
    el = sk["RightLowerArm"]
    extra = []
    tend_pts = {}
    for k, (dy, dz) in enumerate(((-0.35, 0.25), (0.3, 0.3), (-0.25, -0.35), (0.35, -0.3))):
        pts = [el]
        d = P(-1.0, dy, dz); d /= np.linalg.norm(d)
        for i in range(1, 6):  # 5 bones per tendril keeps the rig <= 80 deform bones (ART 9.1)
            curl = P(0, 0.12 * math.sin(i * 0.9 + k), 0.1 * math.cos(i * 0.7 + k)) * i
            pts.append(el + d * 0.36 * i + curl * 0.3)
        nm = f"tendril{'ABCD'[k]}_r"
        extra += rig.chain(nm, pts, "RightLowerArm", zaxis=(0, 0, 1))
        tend_pts[nm] = pts
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    gb = priest_body(b, sk, 2, rng)
    mitre(b, sk, 1.15)
    candles(b, sk, rng, n=6)
    c, w = censer(b, sk, drop=0.8)
    flesh = b.group("flesh", "FleshWrong", voxel=0.012, disp=0.01, disp_scale=0.1, budget=7000)
    for nm, pts in tend_pts.items():
        core.tube(flesh, pts, [0.06 * s * (1 - 0.13 * i) + 0.005 for i in range(len(pts))], sides=10, smooth=3)
    core.ellipsoid(flesh, el, (0.08 * s, 0.08 * s, 0.08 * s), segs=12, rings=8)
    # membranes: the vestments became webbing between the body and the arms
    memb = b.group("membrane", "FleshWrong", voxel=0.01, budget=2400, solidify=0.02)
    for side, sx in (("Left", 1), ("Right", -1)):
        j = sk.j
        a0 = P(0.15 * sx * s, 0.02, sk.z("Hips") + 0.05 * s)
        a1 = j[side + "LowerArm"]
        a2 = j[side + "UpperArm"]
        rows = [[a2 + (a1 - a2) * t for t in np.linspace(0, 1, 6)],
                [(a2 + (a1 - a2) * t) * 0.5 + a0 * 0.5 + P(0, 0.03, -0.1 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 6)],
                [a0 + (P(0, 0, sk.z("Chest")) - a0) * 0.0 + P(0.03 * sx * t, 0.0, 0.02 * t) for t in np.linspace(0, 1, 6)]]
        core.sheet(memb, rows)
    # light pouring from the throat: a Hue core inside the opened mouth
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    hb = sk["Head"]; hs = s
    core.ellipsoid(hue, hb + P(0, -0.04, 0.035) * hs, (0.03 * hs, 0.05 * hs, 0.04 * hs), segs=10, rings=6)
    core.tube(hue, [sk["Neck"] + P(0, -0.04, 0) * s, hb + P(0, -0.03, 0.03) * hs], [0.022 * s, 0.026 * s], sides=8, smooth=1)
    tb = [x.name for x in extra]
    cb = ["LeftHand"]
    gb.update({"flesh": tb + ["RightLowerArm", "RightUpperArm"], "censer_chain": ["LeftHand"], "censer": ["LeftHand"],
               "hue": ["Head", "Neck", "LeftHand"], "membrane": H.TORSO + H.ARMS})
    gb["alb"] = H.TORSO + ["Neck"] + H.ARMS + H.LEGS
    rigid = ("mitre", "mitre_gold", "candles", "flames", "censer", "eyes")
    pose = H.std_pose(arms_down=40, elbow=25, fwd=25, extra=[
        ("Spine", (1, 0, 0), 10), ("Neck", (1, 0, 0), 12), ("Head", (-1, 0, 0), 20),
        ("tendrilA_r_02", (0, 0, 1), 25), ("tendrilB_r_03", (0, 0, 1), -30), ("tendrilC_r_02", (1, 0, 0), 30),
        ("tendrilD_r_03", (1, 0, 0), -35), ("LeftUpperLeg", (1, 0, 0), -12), ("LeftLowerLeg", (1, 0, 0), 15)])

    def shape_fn(o):
        return [shapes.jaw_open(o, sk, deg=40, name="mouth_wide", extra_drop=0.04 * s)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=rigid, pose=pose, shape_fn=shape_fn, lod_ratio=0.6, file_tag="_p2",
        rig_type="humanoid+generic",
        notes="P2 The Mouth Opens (3.2 m incl. mitre). Same humanoid bone names (Avatar maps; scaled) + four "
              "tendril{A..D}_r_01..05 chains from RightLowerArm (no right hand). Vestment strips + FleshWrong "
              "membranes; Hue in throat/eyes. Voice/mouth desync is audio/animation.")
    return frag


def phase3():
    core.reset_scene()
    rng = np.random.default_rng(303)
    sk = H.Skel(height=1.66, shoulder=1.0, girth=0.9, arm=1.04, hand=1.12, neck=1.1)
    s = sk.s
    # roots rise from a mound around his sunken hips up behind him toward the fragment (to 4 m)
    extra = []
    root_pts = {}
    for k in range(6):
        a = math.radians(-60 + 120 * k / 5) + math.pi / 2  # behind (+Y)
        base = P(0.35 * math.cos(a), 0.35 * math.sin(a) + 0.05, 0.4)
        top = P(0.25 * math.cos(a) * 0.6, 0.6 + 0.25 * math.sin(a), 3.4 + 0.12 * (k % 3) + (0.45 if k in (2, 3) else 0))
        pts = [base + (top - base) * t + P(0.15 * math.sin(t * 5 + k), 0.12 * math.sin(t * 3 + k), 0) * math.sin(t * math.pi)
               for t in np.linspace(0, 1, 4)]
        nm = f"glassroot{'ABCDEF'[k]}"
        extra += rig.chain(nm, pts, "Root", zaxis=(1, 0, 0))
        root_pts[nm] = pts
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    gb = priest_body(b, sk, 3, rng)
    mitre(b, sk, 1.0)
    candles(b, sk, rng, n=5)
    glass = b.group("glass", "Chitin", voxel=0.02, disp=0.015, disp_scale=0.3, budget=9000)
    core.ellipsoid(glass, P(0, 0.05, 0.25), (1.2, 1.1, 0.42), segs=24, rings=12)  # mound on the dais
    for k in range(12):  # surface roots in the mound
        a = 2 * math.pi * k / 12
        core.tube(glass, [P(0.2 * math.cos(a), 0.2 * math.sin(a), 0.55), P(0.8 * math.cos(a), 0.8 * math.sin(a), 0.4),
                          P(1.6 * math.cos(a), 1.6 * math.sin(a), 0.05)], [0.12, 0.08, 0.02], sides=8, smooth=3)
    for nm, pts in root_pts.items():
        core.tube(glass, pts, [0.16 - 0.035 * i for i in range(len(pts))], sides=10, smooth=4)
    # roots grip his waist and back
    for k in range(5):
        a = 2 * math.pi * k / 5
        core.tube(glass, [P(0.3 * math.cos(a), 0.25 * math.sin(a), 0.5), P(0.2 * math.cos(a), 0.17 * math.sin(a), sk.z("Spine")),
                          P(0.17 * math.cos(a), 0.14 * math.sin(a) + 0.03, sk.z("Chest"))], [0.07, 0.05, 0.02], sides=8, smooth=3)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    for nm, pts in root_pts.items():  # Hue veins running up the glass roots
        vp = [p + P(0, -0.12, 0) for p in pts]
        core.tube(hue, vp, [0.03 - 0.005 * i for i in range(len(vp))], sides=6, smooth=4)
    for k in range(10):  # crystal shards on the mound
        a = 2 * math.pi * k / 10 + 0.2
        bpt = P(0.7 * math.cos(a), 0.7 * math.sin(a), 0.35)
        core.tube(hue, [bpt, bpt + P(0.1 * math.cos(a), 0.1 * math.sin(a), 0.35 + 0.15 * (k % 3))], [0.05, 0.002], sides=5, smooth=1)
    core.ellipsoid(hue, sk["UpperChest"] + P(0, -0.12, -0.05) * s, (0.05 * s, 0.02 * s, 0.07 * s), segs=8, rings=6)
    rb = [x.name for x in extra]
    gb.update({"glass": rb + ["Hips", "Spine", "Root"], "hue": rb + ["UpperChest"]})
    gb["alb"] = H.TORSO + ["Neck"] + H.ARMS
    rigid = ("mitre", "mitre_gold", "candles", "flames", "eyes")
    # afraid, begging: slumped forward, hands raised and clasped
    pose = [("Spine", (1, 0, 0), 18), ("Chest", (1, 0, 0), 10), ("Neck", (-1, 0, 0), 25), ("Head", (-1, 0, 0), 10),
            ("LeftUpperArm", (0, 1, 0), 60), ("RightUpperArm", (0, 1, 0), -60),
            ("LeftUpperArm", (0, 0, 1), -55), ("RightUpperArm", (0, 0, 1), 55),
            ("LeftLowerArm", (0, 0, 1), -70), ("RightLowerArm", (0, 0, 1), 70)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=rigid, pose=pose, lod_ratio=0.6, file_tag="_p3",
        rig_type="humanoid+generic", preview_views=("iso", "side", "front"),
        notes="P3 Low Tide: upper body on the shared humanoid bones (legs buried in the mound, no leg mesh), "
              "glassroot{A..F}_01..03 chains rise behind him toward the fragment (~4 m). Roots = M_Cr_Chitin "
              "(iridescent 'Hue-glass') with M_Hue veins and shards. Starfall Gaze origin: Head/eyes. "
              "Reflection of a weeping man is a VFX/planar-reflection trick (no mesh).")
    return frag


def build():
    frags = [phase1(), phase2(), phase3()]
    pipeline.save_fragments(EID, frags)
    return frags


if __name__ == "__main__":
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        print(build())
    else:
        print([{"1": phase1, "2": phase2, "3": phase3}[w]() for w in which])
