"""Generic quadruped rig (custom, ART 9.3 naming <part>_<side>_<index>), shared by heifer / whelp / rats."""
import numpy as np
from . import rig
from .rig import BoneSpec


def P(*a):
    return np.array(a, float)


def quad_specs(L, tail=True, jaw=True):
    """L: landmarks dict:
       spine: list of points from pelvis (rear) to chest (front)
       neck: list of points from chest to head base; head: [head base, nose]
       tail: list of points from pelvis backwards
       legs: {'fl': [shoulder, elbow, knee, fetlock, toe], 'fr':..., 'bl':..., 'br':...}
    """
    B = [BoneSpec("root", (0, 0, 0), (0, -0.25, 0), None, False, (0, 0, 1))]
    sp = L["spine"]
    B.append(BoneSpec("pelvis", sp[0] + P(0, 0.12, 0), sp[0], "root", True, (0, 0, 1)))
    B += rig.chain("spine", sp, "pelvis", zaxis=(0, 0, 1))
    last_spine = f"spine_{len(sp) - 1:02d}"
    nk = [sp[-1]] + list(L["neck"])
    B += rig.chain("neck", nk, last_spine, zaxis=(0, 0, 1))
    last_neck = f"neck_{len(nk) - 1:02d}"
    h0, h1 = L["head"]
    B.append(BoneSpec("head", h0, h1, last_neck, True, (0, 0, 1)))
    if jaw:
        hl = float(np.linalg.norm(h1 - h0))
        B.append(BoneSpec("jaw", h0 + (h1 - h0) * 0.3 + P(0, 0, -0.12 * hl), h1 + P(0, 0, -0.18 * hl), "head", True, (0, 0, 1)))
    if tail and L.get("tail"):
        B += rig.chain("tail", [sp[0] + P(0, 0.12, 0)] + list(L["tail"]), "pelvis", zaxis=(0, 0, 1))
    for leg, pts in L["legs"].items():
        par = "spine_01" if leg[0] == "f" and False else ("pelvis" if leg[0] == "b" else last_spine)
        side = leg[1]
        names = []
        for i in range(len(pts) - 1):
            n = f"leg_{leg}_{i + 1:02d}"
            B.append(BoneSpec(n, pts[i], pts[i + 1], par if i == 0 else names[-1], True, (0, -1, 0)))
            names.append(n)
    return B


def leg_bones(arm_ob, leg):
    return [b.name for b in arm_ob.data.bones if b.name.startswith(f"leg_{leg}_")]


def bones(arm_ob, *prefix):
    return [b.name for b in arm_ob.data.bones if b.use_deform and any(b.name.startswith(p) for p in prefix)]
