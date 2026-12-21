"""Tidebound Dockhand (enemy_tidebound_dockhand) - 1.85 m, humanoid rig.

Silhouette: broad dockworker, yellow oilskin coat + sou'wester, gaff hook in right hand,
head tilted too far back. Wrong: never breathes (animation), porcelain-wet blue-grey skin,
gill slits at the jaw (ART 7.2 Drowned: rules 4, 6, 1); Hue in eyes and veins.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from crlib import core, humanoid as H, pipeline
from crlib.humanoid import P

EID = "enemy_tidebound_dockhand"


def build():
    core.reset_scene()
    sk = H.Skel(height=1.80, shoulder=1.2, hips=1.05, girth=1.12, arm=1.03, hand=1.2)
    s = sk.s
    arm = H.build_armature(sk, extra=[
        H.BoneSpec(f"gill_{c}_{i:02d}", sk["Neck"] + P(0.045 * sx, -0.03, 0.02 + 0.025 * i) * s,
                   sk["Neck"] + P(0.055 * sx, -0.045, 0.02 + 0.025 * i) * s, "Neck", True, (0, 0, 1))
        for c, sx in (("l", 1), ("r", -1)) for i in range(1, 4)])
    b = core.Builder()
    skin = b.group("skin", "SkinDrownedPale", voxel=0.009, disp=0.004, disp_scale=0.05, budget=3600)
    H.head(skin, sk, jaw=1.1, brow=1.0)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side, scale=1.1)
    # gill slits: ridges along the jaw/neck
    for sx in (1, -1):
        for i in range(3):
            core.tube(skin, [sk["Neck"] + P(0.045 * sx, -0.045, 0.02 + 0.03 * i) * s,
                             sk["Neck"] + P(0.06 * sx, 0.0, 0.03 + 0.03 * i) * s], [0.006 * s, 0.006 * s], sides=6, smooth=1)
    coat = b.group("coat", "OilskinYellow", voxel=0.014, disp=0.012, disp_scale=0.25, budget=4800)
    H.torso(coat, sk, inflate=0.03, belly=0.02, chest=1.05)
    for side in ("Left", "Right"):
        H.arm(coat, sk, side, inflate=0.022, cuff=0.01)
    hz = sk.z("Hips")
    H.skirt(coat, sk, hz + 0.05 * s, 0.5 * s, (0.21 * s * 1.12, 0.155 * s * 1.12), (0.25 * s, 0.2 * s), flare_back=0.03)
    # collar
    core.tube(coat, [sk["Neck"] + P(0, 0.005, -0.04) * s, sk["Neck"] + P(0, 0.01, 0.05) * s],
              [(0.085 * s, 0.075 * s), (0.08 * s, 0.075 * s)], sides=14, smooth=1, cap0=False, cap1=False)
    b.groups["coat"]["solidify"] = 0.0
    trousers = b.group("trousers", "WoolNavy", voxel=0.013, disp=0.006, budget=1600)
    for side in ("Left", "Right"):
        H.leg(trousers, sk, side, inflate=0.012)
    boots = b.group("boots", "LeatherBlack", voxel=0.01, disp=0.0, budget=1000)
    for side in ("Left", "Right"):
        H.foot(boots, sk, side, scale=1.1, boot_h=0.28, inflate=0.006)
    hat = b.group("hat", "OilskinYellow", voxel=0.008, disp=0.003, budget=900)
    H.hat_souwester(hat, sk)
    # gaff hook in right hand (pole forward along -Y in rest)
    grip = sk["RightHand"] + P(-0.05, 0, -0.01) * s
    pole = b.group("gaff_pole", "Wood", remesh=False, budget=0)
    core.tube(pole, [grip + P(0, 0.35, 0), grip + P(0, -0.75, 0)], [0.016, 0.014], sides=8, smooth=1)
    hook = b.group("gaff_hook", "Iron", remesh=False, budget=0)
    H.gaff_hook(hook, grip + P(0, -0.75, 0), (0, -1, 0), length=0.08, hook_r=0.09, r=0.016, up=(0, 0, 1))
    barn = b.group("barnacles", "Barnacle", voxel=0.006, budget=700)
    for (x, y, z, r) in ((0.17, 0.03, 1.42, 0.035), (0.2, -0.02, 1.38, 0.025), (0.12, 0.08, 1.36, 0.03),
                         (-0.09, 0.05, 0.2, 0.03), (-0.1, -0.06, 0.12, 0.025)):
        core.ellipsoid(barn, P(x, y, z) * s * 1.0, (r, r, r * 0.7), segs=8, rings=6)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    H.eyes(hue, sk, r=0.012)
    # veins of Hue on the backs of the hands
    for side, sx in (("Left", 1), ("Right", -1)):
        h0 = sk[side + "Hand"]
        core.tube(hue, [h0 + P(-0.08 * sx, 0, 0.03) * s, h0 + P(0.0, 0.0, 0.022) * s, h0 + P(0.06 * sx, 0.01, 0.019) * s],
                  [0.004, 0.004, 0.003], sides=5, smooth=2)
    eyes_dark = None
    gb = {
        "coat": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS,
        "trousers": ["Hips"] + H.LEGS,
        "boots": H.LEGS,
        "hat": ["Head"],
        "gaff_pole": ["RightHand"], "gaff_hook": ["RightHand"],
        "barnacles": H.TORSO + H.ARMS + H.LEGS,
        "hue": ["Head", "LeftHand", "RightHand"],
    }
    pose = H.std_pose(arms_down=68, elbow=35, extra=[
        ("Neck", (-1, 0, 0), 22), ("Head", (-1, 0, 0), 30),
        ("Spine", (1, 0, 0), 8), ("Chest", (1, 0, 0), 6),
        ("LeftUpperLeg", (1, 0, 0), -10), ("LeftLowerLeg", (1, 0, 0), 14),
    ])
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("hat", "gaff_pole", "gaff_hook"), pose=pose,
        notes="Head-back stoop is an animation pose (rest is T-pose). Water pouring from mouth/sleeves is VFX "
              "(socket: Head/Jaw, LeftHand/RightHand). Extra non-mapped deform bones gill_l/r_01..03 per ART 9.3. "
              "Hue: eyes + hand veins in M_Hue.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
