"""Blighted Heifer (enemy_blighted_heifer) - 1.5 m at shoulder, 2.6 m long, custom quadruped rig.

Silhouette: dairy cow, emaciated and too long, head low.
Wrong: grey-white hide cracked like dried paint; the left flank peels open onto Hue light; too many
teeth and they are human molars; hind legs bend slightly the wrong way at the hock; a brass bell
on a rotting collar that never rings (bell has no clapper bone).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, pipeline, quad
from crlib.quad import P

EID = "enemy_blighted_heifer"


def build():
    core.reset_scene()
    spine = [P(0, 0.95, 1.30), P(0, 0.5, 1.25), P(0, 0.0, 1.27), P(0, -0.45, 1.36), P(0, -0.7, 1.40)]
    neck = [P(0, -0.98, 1.2), P(0, -1.18, 0.98)]
    head = [P(0, -1.2, 0.98), P(0, -1.5, 0.62)]
    tail = [P(0, 1.12, 1.25), P(0, 1.2, 0.95), P(0, 1.22, 0.65), P(0, 1.22, 0.4)]
    legs = {}
    for side, sx in (("l", 1), ("r", -1)):
        x = 0.17 * sx
        legs["f" + side] = [P(x, -0.62, 1.22), P(x * 1.05, -0.56, 0.86), P(x, -0.6, 0.46), P(x, -0.6, 0.13), P(x, -0.66, 0.0)]
        x = 0.19 * sx
        # hock bends FORWARD (wrong way)
        legs["b" + side] = [P(x, 0.9, 1.18), P(x, 0.72, 0.84), P(x, 0.62, 0.48), P(x, 0.8, 0.13), P(x, 0.76, 0.0)]
    L = dict(spine=spine, neck=neck, head=head, tail=tail, legs=legs)
    arm = rig.make_armature(quad.quad_specs(L))
    b = core.Builder()
    hide = b.group("hide", "HideAsh", voxel=0.014, disp=0.01, disp_scale=0.1, budget=9000)
    body = [P(0, 1.08, 1.22), P(0, 0.9, 1.2), P(0, 0.55, 1.12), P(0, 0.1, 1.06), P(0, -0.35, 1.1), P(0, -0.68, 1.2),
            P(0, -0.85, 1.22)]
    rad = [(0.14, 0.13), (0.22, 0.2), (0.2, 0.25), (0.25, 0.32), (0.26, 0.32), (0.22, 0.3), (0.15, 0.2)]
    core.tube(hide, body, rad, sides=18, xref=(1, 0, 0), smooth=3)
    core.tube(hide, [P(0, -0.7, 1.3), neck[0], neck[1], head[0] + P(0, -0.05, 0)], [0.15, 0.13, 0.11, 0.1], sides=12, smooth=3)
    # head: skull + muzzle
    core.tube(hide, [head[0] + P(0, 0.02, 0.06), head[0] + P(0, -0.12, -0.08), head[1] + P(0, 0.03, 0.03)],
              [(0.1, 0.12), (0.085, 0.1), (0.07, 0.07)], sides=12, smooth=3)
    core.ellipsoid(hide, head[1] + P(0, 0.0, 0.04), (0.075, 0.07, 0.06), segs=10, rings=6)
    core.tube(hide, [head[0] + P(0, -0.14, -0.15), head[1] + P(0, 0.06, -0.06)], [(0.05, 0.035), (0.05, 0.03)], sides=10,
              smooth=2)  # lower jaw, hanging open
    for sx in (1, -1):  # ears, horn nubs, hip hooks, pins, ribs
        core.ellipsoid(hide, head[0] + P(0.13 * sx, 0.03, 0.06), (0.09, 0.025, 0.04), rot=(0, 0, 20 * sx), segs=8, rings=6)
        core.ellipsoid(hide, P(0.2 * sx, 0.78, 1.33), (0.06, 0.06, 0.05), segs=8, rings=6)
        core.ellipsoid(hide, P(0.1 * sx, 1.08, 1.3), (0.045, 0.05, 0.04), segs=8, rings=6)
        for k in range(8):  # ribs: too many, standing out
            y = -0.45 + k * 0.11
            pts = [P(0.04 * sx, y, 1.38), P(0.2 * sx, y, 1.3), P(0.27 * sx, y + 0.02, 1.1), P(0.22 * sx, y + 0.04, 0.85)]
            core.tube(hide, pts, [0.022, 0.024, 0.022, 0.015], sides=6, smooth=2)
    for k in range(12):  # spine knobs
        core.ellipsoid(hide, P(0, 0.95 - k * 0.15, 1.33 + 0.05 * math.sin(k * 0.3) + (0.06 if k > 8 else 0)),
                       (0.035, 0.04, 0.03), segs=8, rings=4)
    for leg, pts in legs.items():
        r = [0.11, 0.07, 0.045, 0.04, 0.045] if leg[0] == "f" else [0.13, 0.08, 0.05, 0.04, 0.045]
        pts2 = [pts[0] + P(0, 0, 0.06)] + pts[1:]
        core.tube(hide, pts2, r, sides=10, smooth=2)
    # shrunken udder
    core.ellipsoid(hide, P(0, 0.62, 0.86), (0.1, 0.1, 0.07), segs=10, rings=6)
    tailg = b.group("tail", "HideAsh", remesh=False, budget=0)
    core.tube(tailg, [P(0, 1.1, 1.27)] + tail, [0.04, 0.025, 0.018, 0.014, 0.012], sides=6, smooth=3)
    core.ellipsoid(tailg, tail[-1] + P(0, 0, -0.08), (0.035, 0.035, 0.1), segs=6, rings=6)
    hooves = b.group("hooves", "EyeDark", remesh=False, budget=0)
    for leg, pts in legs.items():
        core.tube(hooves, [pts[-1] + P(0, 0.02, 0.06), pts[-1] + P(0, -0.02, 0.0)], [0.055, 0.06], sides=8, smooth=1)
    horns = b.group("horns", "Teeth", remesh=False, budget=0)
    for sx in (1, -1):
        hp = head[0] + P(0.07 * sx, 0.0, 0.12)
        core.tube(horns, [hp, hp + P(0.07 * sx, -0.02, 0.06), hp + P(0.09 * sx, -0.06, 0.13)], [0.025, 0.018, 0.004],
                  sides=6, smooth=2)
    teeth = b.group("molars", "Teeth", remesh=False, budget=0)
    for jaw_z, yoff in ((-0.005, 0.0), (-0.085, 0.03)):
        for k in range(14):
            t = k / 13
            for sx in (1, -1):
                c = head[0] + (head[1] - head[0]) * (0.45 + 0.5 * t) + P(0.045 * sx * (1 - 0.3 * t), yoff, jaw_z)
                core.box(teeth, c, (0.018, 0.017, 0.022))
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0)
    for sx in (1, -1):
        core.ellipsoid(eyes, head[0] + P(0.085 * sx, -0.08, 0.04), (0.018, 0.022, 0.018), segs=8, rings=6)
    # flank wound: Hue light inside, hide flaps peeling outward
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    core.ellipsoid(hue, P(0.255, 0.15, 1.05), (0.03, 0.22, 0.14), segs=14, rings=8)
    core.ellipsoid(hue, head[0] + P(0, -0.2, -0.1), (0.03, 0.05, 0.02), segs=8, rings=4)  # glow in the throat
    flaps = b.group("flaps", "HideAsh", voxel=0.008, budget=900)
    for k, (dy, dz, rx) in enumerate(((0.0, 0.16, -35), (0.2, 0.05, 0), (-0.2, 0.0, 0), (0.05, -0.15, 30))):
        core.box(flaps, P(0.29, 0.15 + dy, 1.05 + dz), (0.03, 0.14 if abs(dy) < 0.1 else 0.06, 0.06), rot=(rx, 0, 0))
    collar = b.group("collar", "Leather", voxel=0.008, budget=500)
    cc = (neck[0] + neck[1]) / 2 + P(0, 0.0, 0.0)
    core.tube(collar, [cc + P(0.15 * math.cos(a), 0.06 * math.sin(a) * 0.6, 0.13 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)],
              [0.016] * 13, sides=6, smooth=1, cap0=False, cap1=False)
    bell = b.group("bell", "Brass", remesh=False, budget=0)
    bc = cc + P(0, -0.02, -0.2)
    core.tube(bell, [bc + P(0, 0, 0.05), bc + P(0, 0, -0.07)], [0.035, 0.055], sides=12, smooth=1)
    leg_all = quad.bones(arm, "leg_")
    body_b = quad.bones(arm, "pelvis", "spine", "neck", "head", "jaw") + leg_all
    gb = {"hide": body_b, "flaps": ["spine_02", "spine_03"], "tail": quad.bones(arm, "tail", "pelvis"),
          "hooves": leg_all, "horns": ["head"], "molars": ["head", "jaw"], "eyes": ["head"], "hue": ["spine_02", "spine_03", "head"],
          "collar": quad.bones(arm, "neck"), "bell": quad.bones(arm, "neck")}
    pose = [("neck_01", (1, 0, 0), 10), ("head", (1, 0, 0), -12), ("tail_02", (1, 0, 0), 15),
            ("leg_fl_01", (1, 0, 0), 12), ("leg_fl_02", (1, 0, 0), -20), ("leg_br_01", (1, 0, 0), -10)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("horns", "eyes", "bell", "hooves"), pose=pose, rig_type="custom_quadruped",
        lod_ratio=0.5,
        notes="Custom quadruped rig: root, pelvis, spine_01..04, neck_01..02, head, jaw, tail_01..04, "
              "leg_{fl,fr,bl,br}_01..04. Hind hocks bend forward (wrong way) in the bind pose itself. "
              "Left-flank wound and throat glow = M_Hue; 2x14 human molars per jaw. Bell has no clapper (never rings). "
              "Charge/stun clips need no extra geometry.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
