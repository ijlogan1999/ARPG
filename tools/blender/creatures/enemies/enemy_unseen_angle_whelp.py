"""Angle-Whelp (enemy_unseen_angle_whelp) - 1.2 m at shoulder, 2.2 m long, custom quadruped rig (Unseen).

Silhouette: lean hound made of folded planes, like a paper dog with knife edges.
Wrong: never a curve - every part is a flat-shaded prism with 3-4 sided sections (rule 8);
blue-grey fluid drips UPWARD from it (thin shards above the back); matte surfaces with no thickness
edge-on (PaperMatte, double-sided). Snap-90 movement is animation.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, rig, pipeline, quad
from crlib.quad import P

EID = "enemy_unseen_angle_whelp"


def blade(bm, pts, widths, sides=3, xref=(1, 0, 0), twist=0.0):
    core.tube(bm, pts, widths, sides=sides, smooth=1, xref=xref, twist=twist, cap_depth=0.0)


def build():
    core.reset_scene()
    spine = [P(0, 0.62, 1.02), P(0, 0.2, 1.06), P(0, -0.2, 1.14), P(0, -0.48, 1.2)]
    neck = [P(0, -0.72, 1.36), P(0, -0.86, 1.42)]
    head = [P(0, -0.86, 1.42), P(0, -1.2, 1.32)]
    tail = [P(0, 0.8, 1.06), P(0, 0.98, 1.0), P(0, 1.08, 0.86)]
    legs = {}
    for side, sx in (("l", 1), ("r", -1)):
        x = 0.12 * sx
        legs["f" + side] = [P(x, -0.45, 1.08), P(x, -0.38, 0.7), P(x, -0.46, 0.3), P(x, -0.46, 0.08), P(x, -0.58, 0.0)]
        legs["b" + side] = [P(x, 0.62, 0.98), P(x, 0.42, 0.62), P(x, 0.72, 0.3), P(x, 0.7, 0.08), P(x, 0.6, 0.0)]
    L = dict(spine=spine, neck=neck, head=head, tail=tail, legs=legs)
    specs = quad.quad_specs(L)
    b = core.Builder()
    pp = b.group("planes", "PaperMatte", remesh=False, budget=0, flat=True)
    # torso: deep keel-shaped ribcage (diamond section), narrow waist
    blade(pp, [P(0, 0.75, 1.04), P(0, 0.45, 1.02), P(0, 0.05, 1.05), P(0, -0.3, 1.1), P(0, -0.58, 1.2), P(0, -0.72, 1.3)],
          [(0.1, 0.1), (0.11, 0.13), (0.09, 0.12), (0.15, 0.3), (0.16, 0.32), (0.1, 0.16)], sides=4)
    # chest keel folded down
    blade(pp, [P(0, -0.15, 0.95), P(0, -0.45, 0.82), P(0, -0.62, 1.0)], [(0.02, 0.1), (0.03, 0.14), (0.02, 0.06)], sides=3,
          xref=(0, 0, 1))
    blade(pp, [P(0, -0.66, 1.26), neck[0], neck[1]], [(0.08, 0.12), (0.07, 0.1), (0.06, 0.08)], sides=4)
    # head: long wedge with a folded snout; ears as flat triangles
    blade(pp, [head[0] + P(0, 0.05, 0.02), head[0] + P(0, -0.12, 0.0), head[1] + P(0, 0.06, -0.02), head[1]],
          [(0.08, 0.09), (0.09, 0.08), (0.04, 0.05), (0.005, 0.01)], sides=4, twist=0.785)
    for sx in (1, -1):
        blade(pp, [head[0] + P(0.05 * sx, 0.04, 0.05), head[0] + P(0.09 * sx, 0.1, 0.22)], [(0.04, 0.003), (0.002, 0.002)],
              sides=3, xref=(0, 1, 0))
    for leg, pts in legs.items():
        w = [(0.07, 0.03), (0.05, 0.025), (0.035, 0.02), (0.03, 0.02), (0.02, 0.01)]
        blade(pp, pts, w, sides=3, xref=(0, 1, 0))
        core.tube(pp, [pts[-2], pts[-1] + P(0, -0.08, 0)], [(0.04, 0.012), (0.002, 0.002)], sides=3, smooth=1,
                  xref=(1, 0, 0), cap_depth=0.0)  # knife paw
    blade(pp, [P(0, 0.72, 1.05)] + tail, [(0.03, 0.02), (0.025, 0.015), (0.015, 0.01), (0.002, 0.002)], sides=3)
    # spine fins (folded ridge)
    for k in range(6):
        y = 0.5 - k * 0.2
        blade(pp, [P(0, y, 1.1 + 0.04 * k), P(0, y + 0.06, 1.26 + 0.05 * k)], [(0.003, 0.06), (0.002, 0.002)], sides=3,
              xref=(1, 0, 0))
    drip = b.group("drips_up", "PaperMatte", remesh=False, budget=0, flat=True)
    rng = np.random.default_rng(3)
    for k in range(9):  # fluid that drips upward: thin rising shards above the back / jaw
        c = P(rng.uniform(-0.1, 0.1), rng.uniform(-0.8, 0.6), 1.25 + rng.uniform(0, 0.1))
        if k < 2:
            c = head[1] + P(0, 0.1 * k, 0.03)
        h = rng.uniform(0.12, 0.3)
        blade(drip, [c, c + P(0, 0, h * 0.6), c + P(0, 0, h)], [(0.012, 0.012), (0.007, 0.007), (0.001, 0.001)], sides=3)
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0, flat=True)
    for sx in (1, -1):
        blade(eyes, [head[0] + P(0.075 * sx, -0.12, 0.03), head[0] + P(0.062 * sx, -0.2, 0.025)], [(0.003, 0.012), (0.002, 0.002)],
              sides=3, xref=(0, 0, 1))
    core.scale_all(specs, b, 0.9)  # 1.2 m at the shoulder (ENEMIES.md), ears above
    arm = rig.make_armature(specs)
    allb = quad.bones(arm, "pelvis", "spine", "neck", "head", "jaw", "tail", "leg_")
    gb = {"planes": allb, "drips_up": quad.bones(arm, "spine", "head", "neck"), "eyes": ["head"]}
    pose = [("neck_01", (1, 0, 0), -8), ("head", (1, 0, 0), 18), ("leg_fl_01", (1, 0, 0), 30), ("leg_fl_02", (1, 0, 0), -40),
            ("leg_br_01", (1, 0, 0), -25), ("spine_03", (0, 0, 1), 15)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("drips_up", "eyes"), pose=pose, rig_type="custom_quadruped",
        lod_ratio=0.6, weight_power=6.0, smooth_iters=2,
        notes="Hard-edged flat-shaded prisms only (no curves anywhere). Material M_Cr_PaperMatte: smoothness 0, "
              "double-sided. Upward 'drips' are geometry shards rigid to spine/head (VFX may add rising particles). "
              "Low tri count is deliberate (folded planes); weights are sharp (power 6) so parts move like hinged paper.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
