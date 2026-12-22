"""The Unclassified (enemy_elite_unclassified) - the museum's centrepiece skeleton, 7.4 m with its tail, 1.7 m at the knees.

Same family as the Lath-Crawler: long, flat, too many limbs with an extra elbow. Here it is all bone: an open cage of
ribs, eight legs, a long skull with human teeth, a tail that ends in blades.
Wrong: every rib carries a museum number, and the numbers do not come from one animal.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, pipeline
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_elite_unclassified"
LIMB_Y = (-1.45, -0.55, 0.4, 1.3)          # A at the front, D at the back
SPINE_Y = [1.75 - k * 0.5 for k in range(8)]  # rear -> front


def spine_z(y):
    return 1.12 + 0.16 * math.cos(y / 1.9 * math.pi / 2)


def limb_pts(sx, y):
    out = 1.0 + 0.08 * math.cos(y * 1.5)
    rake = -0.28 if y < 0 else 0.28
    return [P(0.24 * sx, y, spine_z(y) - 0.06), P(0.82 * sx * out, y + rake * 0.3, 1.68), P(1.28 * sx * out, y + rake * 0.8, 0.95),
            P(1.46 * sx * out, y + rake * 1.2, 0.32), P(1.58 * sx * out, y + rake * 1.6, 0.0)]


def build():
    core.reset_scene()
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1))]
    B += rig.chain("spine", [P(0, y, spine_z(y)) for y in SPINE_Y], "root", zaxis=(0, 0, 1))      # 7 bones, y 1.75 .. -1.75
    neck = [P(0, -1.75, spine_z(1.75)), P(0, -2.1, 1.3), P(0, -2.45, 1.42)]
    B += rig.chain("neck", neck, "spine_07", zaxis=(0, 0, 1))
    B.append(BoneSpec("skull", neck[-1], neck[-1] + P(0, -0.8, -0.12), "neck_02", True, (0, 0, 1)))
    B.append(BoneSpec("jaw", neck[-1] + P(0, -0.08, -0.12), neck[-1] + P(0, -0.75, -0.24), "skull", True, (0, 0, 1)))
    tail = [P(0, 1.75, spine_z(1.75)), P(0, 2.3, 1.12), P(0, 2.85, 1.02), P(0, 3.4, 0.98), P(0, 3.95, 1.05)]
    B += rig.chain("tail", tail, "spine_01", zaxis=(0, 0, 1))
    limb_names = []
    for li, y in enumerate(LIMB_Y):
        sp = min(range(7), key=lambda k: abs((SPINE_Y[k] + SPINE_Y[k + 1]) / 2 - y))
        for side, sx in (("l", 1), ("r", -1)):
            nm = f"limb{'ABCD'[li]}_{side}"
            B += rig.chain(nm, limb_pts(sx, y), f"spine_{sp + 1:02d}", zaxis=(0, 0, 1))
            limb_names.append(nm)
    arm = rig.make_armature(B)

    b = core.Builder()
    rng = np.random.default_rng(113)
    # vertebrae: a knuckled column with high spines
    back = b.group("back", "BonePlaster", voxel=0.016, disp=0.005, disp_scale=0.1, budget=7000)
    line = tail[:0:-1] + [P(0, y, spine_z(y)) for y in SPINE_Y] + neck[1:]
    core.tube(back, line, [0.03, 0.045, 0.055, 0.065] + [0.075] * 8 + [0.07, 0.065], sides=8, smooth=3)
    n = 46
    for k in range(n):
        y = 3.85 - k * (3.85 + 2.4) / (n - 1)
        body = -1.75 <= y <= 1.75
        if body:
            z, s = spine_z(y), 0.105
        elif y > 1.75:
            q = (y - 1.75) / 2.2
            z, s = float(np.interp(y, [1.75, 2.3, 2.85, 3.4, 3.95], [p[2] for p in tail])), 0.1 - 0.06 * q
        else:
            z, s = float(np.interp(-y, [1.75, 2.1, 2.45], [p[2] for p in neck])), 0.095
        core.ellipsoid(back, P(0, y, z), (s * 1.3, 0.056, s * 1.15), segs=9, rings=6)
        high = (0.3 + 0.16 * math.cos(y * 0.9)) if body else 0.12 + 0.1 * (s / 0.1)
        core.tube(back, [P(0, y, z + 0.04), P(0, y + 0.05, z + high * 0.6), P(0, y + 0.1, z + high)], [(0.03, 0.046), (0.024, 0.04), (0.012, 0.022)], sides=6, smooth=2)
        for sx in (1, -1):
            core.tube(back, [P(0.05 * sx, y, z), P((0.1 + s) * sx, y + 0.03, z + 0.03)], [0.022, 0.01], sides=5, smooth=1)
    # tail blades
    for k, y in enumerate((3.35, 3.6, 3.85)):
        for sx in (1, -1):
            core.tube(back, [P(0.02 * sx, y, 1.02), P(0.24 * sx, y + 0.16, 1.05), P((0.46 - k * 0.05) * sx, y + 0.42, 1.0)],
                      [(0.03, 0.06), (0.014, 0.055), (0.003, 0.006)], sides=6, smooth=3)
    # the cage: ribs that hang open at the bottom like fingers
    ribs = b.group("ribs", "BonePlaster", voxel=0.011, budget=9000)
    m = 15
    for k in range(m):
        y = 1.6 - k * 3.2 / (m - 1)
        w = 0.36 + 0.2 * math.cos(y / 1.7 * math.pi / 2)
        z0, drop = spine_z(y), 0.62 + 0.18 * math.cos(y / 1.7 * math.pi / 2)
        for sx in (1, -1):
            j = rng.uniform(-0.03, 0.03)
            core.tube(ribs, [P(0.05 * sx, y, z0), P(w * 0.72 * sx, y + 0.03, z0 + 0.05), P(w * sx, y + 0.05 + j, z0 - drop * 0.42),
                             P(w * 0.82 * sx, y - 0.02 + j, z0 - drop * 0.82), P(w * 0.34 * sx, y - 0.14 + j, z0 - drop)],
                      [(0.04, 0.032), (0.046, 0.03), (0.046, 0.027), (0.036, 0.024), (0.011, 0.009)], sides=6, smooth=3)
    limbs = b.group("limbs", "BonePlaster", voxel=0.014, disp=0.004, disp_scale=0.1, budget=9000)
    for li, y in enumerate(LIMB_Y):
        for sx in (1, -1):
            pts = limb_pts(sx, y)
            for i, (r0, r1) in enumerate(((0.085, 0.066), (0.07, 0.054), (0.056, 0.04), (0.042, 0.016))):   # long bones: thick ends, thin shafts
                a, c = np.asarray(pts[i], float), np.asarray(pts[i + 1], float)
                core.tube(limbs, [a, a + (c - a) * 0.12, a + (c - a) * 0.5, a + (c - a) * 0.88, c], [r0 * 1.25, r0 * 0.8, r0 * 0.62, r1 * 0.95, r1 * 1.3], sides=8, smooth=2)
                if i:
                    core.ellipsoid(limbs, pts[i], (r0 * 1.7, r0 * 1.7, r0 * 1.5), segs=8, rings=6)
            for f in range(3):
                an = math.radians(-40 + 40 * f)
                d = np.asarray(P(math.cos(an) * 0.35 * sx, (-1 if y < 0 else 1) * 0.3 + math.sin(an) * 0.35, 0), float)
                h = np.asarray(pts[3], float)
                core.tube(limbs, [h, h + d * 0.5 + P(0, 0, -0.1), h + d + P(0, 0, -0.31)], [0.034, 0.026, 0.006], sides=5, smooth=2)
    # skull: long, low, a horse's length with a man's teeth
    hd = np.asarray(neck[-1], float)
    head = b.group("head", "BonePlaster", voxel=0.012, disp=0.003, budget=5000)
    core.ellipsoid(head, hd + P(0, -0.08, 0.05), (0.2, 0.26, 0.17), segs=16, rings=10)
    core.tube(head, [hd + P(0, -0.15, 0.05), hd + P(0, -0.45, 0.02), hd + P(0, -0.78, -0.07), hd + P(0, -0.92, -0.12)],
              [(0.17, 0.13), (0.12, 0.1), (0.095, 0.07), (0.05, 0.035)], sides=12, smooth=3)
    for sx in (1, -1):
        core.tube(head, [hd + P(0.17 * sx, 0.0, 0.0), hd + P(0.22 * sx, -0.2, -0.02), hd + P(0.12 * sx, -0.42, -0.02)], [0.035, 0.03, 0.03], sides=7, smooth=2)  # cheekbones
        core.tube(head, [hd + P(0.1 * sx, 0.02, 0.15), hd + P(0.2 * sx, 0.24, 0.27), hd + P(0.22 * sx, 0.5, 0.26)], [0.045, 0.028, 0.006], sides=7, smooth=3)  # horn stumps
    jaw = b.group("jawbone", "BonePlaster", voxel=0.011, budget=2200)
    for sx in (1, -1):
        core.tube(jaw, [hd + P(0.15 * sx, -0.05, -0.06), hd + P(0.14 * sx, -0.18, -0.2), hd + P(0.08 * sx, -0.55, -0.23), hd + P(0.0, -0.84, -0.23)],
                  [0.03, 0.042, 0.034, 0.03], sides=8, smooth=3)
    dark = b.group("sockets", "EyeDark", remesh=False, budget=0)
    for sx in (1, -1):
        core.ellipsoid(dark, hd + P(0.135 * sx, -0.2, 0.075), (0.05, 0.075, 0.055), segs=10, rings=7)
        core.ellipsoid(dark, hd + P(0.04 * sx, -0.84, -0.055), (0.018, 0.04, 0.02), segs=8, rings=5)
    teeth = b.group("teeth", "Teeth", remesh=False, budget=0)
    low = b.group("teeth_low", "Teeth", remesh=False, budget=0)
    for k in range(11):
        q = k / 10
        for sx in (1, -1):
            x, y = (0.105 - 0.07 * q) * sx, -0.36 - 0.52 * q
            core.box(teeth, hd + P(x, y, -0.085 - 0.045 * q), (0.026, 0.034, 0.05), rot=(0, rng.uniform(-6, 6), 0))
            core.box(low, hd + P(x * 0.85, y + 0.02, -0.19), (0.024, 0.032, 0.045), rot=(0, rng.uniform(-6, 6), 0))
    # accession tags wired to it, and the wire that once held it together
    tags = b.group("tags", "PaperMatte", remesh=False, budget=0, flat=True)
    wire = b.group("wire", "IronDark", remesh=False, budget=0)
    for k in range(9):
        y = 1.45 - k * 0.36
        sx = 1 if k % 2 else -1
        w = 0.36 + 0.2 * math.cos(y / 1.7 * math.pi / 2)
        top = P(w * sx * 1.02, y + 0.05, spine_z(y) - 0.3)
        core.tube(wire, [top, top + P(0.03 * sx, 0, -0.1)], [0.004, 0.004], sides=4, smooth=1)
        core.box(tags, top + P(0.035 * sx, 0, -0.15), (0.006, 0.085, 0.12), rot=(rng.uniform(-12, 12), 0, rng.uniform(-14, 14)))
    for y in (-1.5, 0.0, 1.5):
        for sx in (1, -1):
            core.tube(wire, [P(0.1 * sx, y, spine_z(y) + 0.1), P(0.14 * sx, y + 0.02, spine_z(y) - 0.08), P(0, y + 0.02, spine_z(y) - 0.14)], [0.008] * 3, sides=5, smooth=2)

    spine_b = [f"spine_{k:02d}" for k in range(1, 8)]
    column = spine_b + ["neck_01", "neck_02"] + [f"tail_{k:02d}" for k in range(1, 5)]
    limb_b = [x.name for x in arm.data.bones if x.name.startswith("limb")]
    gb = {"back": column, "ribs": spine_b, "limbs": limb_b, "head": ["skull"], "jawbone": ["jaw"], "sockets": ["skull"], "teeth": ["skull"], "teeth_low": ["jaw"],
          "tags": spine_b, "wire": spine_b}
    rear = [("spine_05", (-1, 0, 0), 14), ("spine_06", (-1, 0, 0), 16), ("spine_07", (-1, 0, 0), 14), ("neck_01", (1, 0, 0), 16), ("neck_02", (1, 0, 0), 18), ("jaw", (1, 0, 0), 24),
            ("limbA_l_01", (0, 1, 0), -34), ("limbA_r_01", (0, 1, 0), 34), ("tail_02", (-1, 0, 0), -14), ("tail_03", (-1, 0, 0), -14)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("sockets", "teeth", "teeth_low", "tags", "wire", "ribs"), pose=[],
        view_poses={"iso": [], "side": rear, "front": rear}, preview_views=("iso", "side", "front"),
        rig_type="custom_multilimb", weight_power=6.0, lod_ratio=0.5,
        notes="Custom rig: root, spine_01..07 (rear->front), neck_01..02, skull + jaw, tail_01..04, eight limbs limb{A..D}_{l,r}_01..04. "
              "Rest pose = standing. The museum mount is frame 0 of the clip 'awaken'.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
