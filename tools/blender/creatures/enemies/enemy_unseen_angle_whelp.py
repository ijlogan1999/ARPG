"""Angle-Whelp (enemy_unseen_angle_whelp) - 1.2 m at shoulder, 2.2 m long, custom quadruped rig (Unseen).

A starved sighthound that something has folded out of flat sheets, by eye, from the memory of a dog: the anatomy is right,
the curves are missing. Old survey paper, worn white along the folds, with the lines of a drawing still on it. What it
bleeds is slate blue, and drips upwards.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, quad, flesh
from crlib.quad import P

EID = "enemy_unseen_angle_whelp"


def skeleton():
    spine = [P(0, 0.62, 1.02), P(0, 0.2, 1.06), P(0, -0.2, 1.14), P(0, -0.48, 1.2)]
    neck = [P(0, -0.72, 1.36), P(0, -0.86, 1.42)]
    head = [P(0, -0.86, 1.42), P(0, -1.2, 1.32)]
    tail = [P(0, 0.8, 1.06), P(0, 0.98, 1.0), P(0, 1.08, 0.86)]
    legs = {}
    for side, sx in (("l", 1), ("r", -1)):
        x = 0.12 * sx
        legs["f" + side] = [P(x, -0.45, 1.08), P(x, -0.38, 0.7), P(x, -0.46, 0.3), P(x, -0.46, 0.08), P(x, -0.58, 0.0)]
        legs["b" + side] = [P(x, 0.62, 0.98), P(x, 0.42, 0.62), P(x, 0.72, 0.3), P(x, 0.7, 0.08), P(x, 0.6, 0.0)]
    return dict(spine=spine, neck=neck, head=head, tail=tail, legs=legs)


def hound(L):
    b = flesh.Vol((-.34, -1.34, -.02), (.34, 1.22, 1.74), .0075)
    b.tube([P(0, .74, 1.02), P(0, .56, 1.02), P(0, .34, 1.04), P(0, .12, 1.04), P(0, -.14, 1.02), P(0, -.38, 1.02), P(0, -.56, 1.10), P(0, -.68, 1.22)], [(.055, .06), (.095, .10), (.072, .078), (.080, .095), (.120, .205), (.125, .245), (.105, .195), (.060, .10)], k=.03)
    b.tube([P(0, -.56, 1.20), P(0, -.70, 1.31), P(0, -.80, 1.40), P(0, -.86, 1.43)], [(.070, .115), (.050, .085), (.046, .066), (.048, .060)], k=.05)
    b.tube([P(0, -.82, 1.435), P(0, -.93, 1.425), P(0, -1.03, 1.390), P(0, -1.16, 1.345), P(0, -1.25, 1.315)], [(.050, .050), (.062, .056), (.042, .042), (.026, .030), (.018, .020)], k=.02)
    b.tube([P(0, -.90, 1.375), P(0, -1.03, 1.325), P(0, -1.20, 1.262)], [(.040, .020), (.026, .016), (.012, .009)], k=.012); b.tube([P(0, -1.00, 1.352), P(0, -1.12, 1.312), P(0, -1.32, 1.250)], [(.08, .005), (.08, .010), (.08, .018)], k=.006, cut=True)
    for k in range(9): y = .60 - k * .135; z = np.interp(-y, [-.6, -.2, .2, .48, .6], [1.115, 1.125, 1.205, 1.262, 1.31]); b.tube([P(0, y - .02, z - .05), P(0, y + .015, z + .045 + .03 * math.sin(k * 1.3) ** 2)], [(.010, .035), (.003, .008)], k=.012)
    b.tube([P(0, .70, 1.06), *L["tail"], P(0, 1.10, .70)], [.034, .020, .014, .009, .004], k=.03)
    for s in (1, -1):
        b.tube([P(.040 * s, -.845, 1.470), P(.068 * s, -.800, 1.560), P(.074 * s, -.735, 1.650)], [(.030, .010), (.026, .007), (.004, .003)], k=.010, x=(0, 1, .4)); b.ball(P(.050 * s, -.955, 1.445), (.018, .026, .014), .008, cut=True)
        for k in range(7): y = -.46 + k * .085; b.ridge([P(.05 * s, y, 1.20), P(.125 * s, y + .015, 1.10), P(.125 * s, y + .05, .96), P(.05 * s, y + .04, .84)], .018, .014)
        f = L["legs"]["fl" if s > 0 else "fr"]; x = f[0][0]
        b.tube([P(.055 * s, -.50, 1.26), P(.105 * s, -.56, 1.08), P(.115 * s, -.47, .90), P(x, -.385, .72)], [(.024, .070), (.040, .095), (.042, .080), (.028, .040)], k=.03); b.tube([P(x, -.375, .73), P(x, -.42, .52), P(x, -.46, .31)], [(.024, .036), (.020, .026), (.018, .021)], k=.015); b.ball(P(x, -.462, .30), (.022, .026, .030), .012); b.tube([P(x, -.46, .30), P(x, -.462, .18), P(x, -.47, .07)], [(.016, .018), (.015, .016), (.021, .022)], k=.01)
        h = L["legs"]["bl" if s > 0 else "br"]
        b.tube([P(.070 * s, .62, 1.04), P(.110 * s, .56, .86), P(.115 * s, .46, .70), P(x, .43, .62)], [(.050, .110), (.052, .105), (.040, .062), (.028, .040)], k=.03); b.tube([P(x, .42, .63), P(x, .58, .46), P(x, .71, .31)], [(.030, .046), (.022, .028), (.014, .020)], k=.02); b.ball(P(x, .735, .305), (.016, .026, .028), .012); b.tube([P(x, .72, .30), P(x, .71, .18), P(x, .70, .07)], [(.015, .018), (.014, .016), (.020, .021)], k=.01)
        for y in (-.47, .70):
            for i in (-1, 0, 1): b.tube([P(x + .012 * i, y, .055), P(x + .030 * i, y - .055, .040), P(x + .040 * i, y - .11, .004)], [.016, .013, .003], k=.008)
    V, F = b.mesh(); return V * .9, F


def flaps(V, F, seed=11):
    """Where a fold has given way the sheet stands off the body, its free edge torn. Two skins, a hair apart."""
    r = np.random.default_rng(seed); N = flesh.normals(flesh.raw(V, F)); X, T = [], []
    # place on the hound, which way the sheet runs, along what it is still held, length, width, how far it stands off
    for at, run, held, l, w, off in (((.12, -.52, 1.02), (0, .5, -1), (0, 1, .4), .20, .20, .55), ((-.12, -.40, .96), (0, .8, -.6), (0, .5, 1), .23, .17, .70), ((.09, -.06, 1.04), (0, 1, .1), (0, 0, 1), .19, .20, .50), ((-.08, .20, 1.03), (0, .9, -.5), (0, .4, 1), .17, .15, .80), ((.10, .58, .88), (0, .6, -1), (0, 1, .5), .22, .17, .50), ((-.11, .60, .92), (0, .9, -.3), (0, .2, 1), .20, .16, .60),
                                      ((.03, -.68, 1.34), (0, 1, -.3), (1, 0, .2), .19, .11, .75), ((-.03, -.30, 1.21), (0, 1, .25), (1, 0, 0), .22, .13, .60), ((.02, .34, 1.12), (0, 1, .2), (1, 0, 0), .18, .11, .70), ((.05, -.92, 1.38), (0, 1, -.1), (0, .1, 1), .13, .07, .60), ((-.09, -.44, .62), (0, 1, .2), (0, 0, 1), .10, .13, .50), ((.10, .50, .55), (0, 1, .5), (0, -.5, 1), .10, .14, .55)):
        i = np.argmin(np.linalg.norm(V - np.array(at) * .9, axis=1)); n = N[i]; tan = lambda q: (lambda k: k / np.linalg.norm(k))(np.array(q, float) - n * (np.array(q, float) @ n)); g, h = tan(run), np.array(held, float); h = h - n * (h @ n); h -= g * (h @ g); h /= np.linalg.norm(h); c = 2; k = 2; l, w = l * 1.5, w * 1.25; o = V[i] - n * .012 - g * .02; torn = l * r.uniform(.62, 1.0, c + 1); torn[r.integers(0, c + 1)] *= .70; P = np.zeros((k + 1, c + 1, 3)); fold = r.uniform(-.35, .35, k)
        for q in range(c + 1):
            p = o + h * (q / c - .5) * w * (1 - .18 * r.random()); P[0, q] = p; a = 0
            for j in range(k): a += off * (1.0 if j else .55) + fold[j] * .5 * (j > 0); p = p + (g * math.cos(a) + n * math.sin(a)) * torn[q] / k; P[j + 1, q] = p + n * .004 * r.normal()
        f_ = np.array([(j * (c + 1) + q, j * (c + 1) + q + 1, (j + 1) * (c + 1) + q + 1, (j + 1) * (c + 1) + q) for j in range(k) for q in range(c)]); tri = np.array([t for a_, b_, c_, d_ in f_ for t in ((a_, b_, c_), (a_, c_, d_))]); up = np.cross(h, g) if np.cross(h, g) @ n > 0 else -np.cross(h, g); fl = P.reshape(-1, 3); m = np.cross(fl[tri[0, 1]] - fl[tri[0, 0]], fl[tri[0, 2]] - fl[tri[0, 0]]) @ up
        if m < 0: tri = tri[:, ::-1]
        for s_, t_ in ((1, tri), (-1, tri[:, ::-1])): T.append(t_ + sum(map(len, X))); X.append(fl + n * .0011 * s_)
    return np.concatenate(X), np.concatenate(T)


def paper(V, N, e, f):
    r = np.random.default_rng(6); n = len(V); tone = r.uniform(.80, 1.12, f.max() + 1)[f]; c = np.repeat(flesh.hexc("#A0967E")[None], n, 0) * (tone * (.84 + .30 * flesh.noise(V, 14, 3)))[:, None]
    c = flesh.mix(c, flesh.hexc("#6B5638"), .70 * np.clip((flesh.noise(V, 5, 8) - .50) * 5, 0, 1)); q = r.normal(size=(f.max() + 1, 3))[f]; d = np.cross(N, q); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; w = np.einsum("ij,ij->i", V, d); u = np.einsum("ij,ij->i", V, np.cross(N, d)); on = (r.random(f.max() + 1) < .60)[f]
    line = np.exp(-((w * 38 % 1 - .5) / .055) ** 2) * on * (flesh.noise(V, 9, 5) > .42) + np.exp(-((u * 7 % 1 - .5) / .012) ** 2) * on; c = flesh.mix(c, flesh.hexc("#2F3E52"), np.clip(.80 * line, 0, .85))  # what was drawn on the sheet
    fold = np.exp(-(e / .0016) ** 2); dark = np.exp(-(e / .011) ** 2); c = flesh.mix(c, flesh.hexc("#4B4C4A"), .30 * dark); c = flesh.mix(c, flesh.hexc("#D0C8B0"), fold * .85 * np.clip((flesh.noise(V, 11, 9) - .42) * 6, 0, 1))
    wet = np.clip((flesh.noise(V, 6, 15) - .60) * 10, 0, 1) * np.clip((V[:, 2] - .5) * 3, 0, 1); c = flesh.mix(c, flesh.hexc("#2A3947"), .8 * wet); low = np.clip((.22 - V[:, 2]) / .2, 0, 1); c = flesh.mix(c, flesh.hexc("#2C2A27"), .6 * low)
    return np.clip(c, .11, .82), .95 - .55 * wet, np.zeros(n), np.zeros((n, 3))


def build():
    core.reset_scene(); L = skeleton(); specs = quad.quad_specs(L); core.scale_all(specs, core.Builder(), .9); arm = rig.make_armature(specs); V, F = hound(L); parts = [flesh.folded("planes", V, F, 520, paper), flesh.folded("flaps", *flaps(V, F), None, paper, sub=3)]
    r = np.random.default_rng(3); b = flesh.Vol((-.14, -1.20, .94), (.14, .66, 1.76), .004)  # what drips, upwards: a hanging bead, a thread, a drop on its way
    for y, x in ((-1.08, .008), (-.40, .03), (-.18, -.03), (.34, -.01)):
        z = np.interp(-y, [-.55, -.2, .2, .5, .62, .72, .9, 1.08], [1.02, 1.05, 1.11, 1.16, 1.25, 1.37, 1.47, 1.40]); h = r.uniform(.14, .26); b.tube([P(x, y, z - .03), P(x, y, z + .03), P(x + .004, y, z + h * .6), P(x + .003, y, z + h)], [.020, .0070, .0040, .0045], k=.004); b.ball(P(x + .003, y, z + h), (.0095, .0095, .017), .006)
    sm = lambda q: (q[0] * .9, q[1]); parts.append(flesh.part("drips", *sm(b.mesh()), flesh.plain("#2C3C4C", .12, dirt=.25), 900, share=.7))
    b = flesh.Vol((-.07, -.92, 1.26), (.07, -.80, 1.34), .0025); [b.ball(P(.047 * s, -.862, 1.297), (.010, .016, .009), .002) for s in (1, -1)]; parts.append(flesh.part("eyes", *b.mesh(), flesh.plain("#25272A", .15, dirt=.1), 120, share=.6))
    allb = quad.bones(arm, "pelvis", "spine", "neck", "head", "jaw", "tail", "leg_"); pose = [("neck_01", (1, 0, 0), -8), ("head", (1, 0, 0), 18), ("leg_fl_01", (1, 0, 0), 30), ("leg_fl_02", (1, 0, 0), -40), ("leg_br_01", (1, 0, 0), -25), ("spine_03", (0, 0, 1), 15)]
    f = flesh.finish(EID, parts, arm, "Whelp", group_bones=dict(planes=allb, flaps=quad.bones(arm, "pelvis", "spine", "neck", "head", "leg_"), drips=quad.bones(arm, "spine", "head", "neck"), eyes=["head"]), rigid=("drips", "eyes"), power=6., smooth=2, lod=.6, pose=pose, cage=.004, views=((45, 50), (90, 8), (35, 12, (0, -.85, 1.2), 2.4), (215, 25)),
        notes="A sculpted hound folded into flat triangles (crlib/flesh.py, folded); flat shading, matte, one sheet. The drips rise and are stiff on spine and head.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
