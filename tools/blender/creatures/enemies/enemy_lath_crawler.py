"""Lath-Crawler (enemy_lath_crawler) - 2.4 m long, 0.6 m high crawling, 1.9 m reared. Custom multi-limb rig.

Somebody who lived between the walls for too long and went on growing there: one long starved back with three pairs of
shoulders, arms that bend once more than arms do, and human hands. The skin is the white of old plaster and has healed
round the laths it squeezed past. The head is still there,
blind, grown over and plastered; the face that works is on the belly, and looks up when the thing rears.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, flesh
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_lath_crawler"
LIMB_Y = (-0.75, -0.05, 0.62)
FC, FS = P(0, -.90, .190), 1.62  # the face: where, how large


def limb_pts(sx, y):
    return [P(0.17 * sx, y, 0.3), P(0.42 * sx, y - 0.02, 0.56), P(0.66 * sx, y - 0.06, 0.42), P(0.8 * sx, y - 0.1, 0.16), P(0.86 * sx, y - 0.16, 0.0)]


def armature():
    spine_pts = [P(0, 1.1 - k * 0.38, 0.3 + (0.02 if k == 5 else 0)) for k in range(7)]  # rear -> front (y 1.1 .. -1.18)
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1))]
    B += rig.chain("spine", spine_pts, "root", zaxis=(0, 0, 1))
    front = spine_pts[-2]
    B.append(BoneSpec("face", front + P(0, -0.05, -0.08), front + P(0, -0.05, -0.2), "spine_06", True, (0, -1, 0)))
    B.append(BoneSpec("jaw", front + P(0, 0.05, -0.08), front + P(0, 0.12, -0.16), "face", True, (0, -1, 0)))
    for li, y in enumerate(LIMB_Y):
        sp_i = min(range(len(spine_pts) - 1), key=lambda k: abs((spine_pts[k][1] + spine_pts[k + 1][1]) / 2 - y))
        for side, sx in (("l", 1), ("r", -1)): B += rig.chain(f"limb{'ABC'[li]}_{side}", limb_pts(sx, y), f"spine_{sp_i + 1:02d}", zaxis=(0, 0, 1))
    return rig.make_armature(B)


def back(y): return .388 + .022 * math.exp(-((y + .70) / .16) ** 2) + .020 * math.exp(-((y) / .16) ** 2) + .014 * math.exp(-((y - .66) / .16) ** 2) - .05 * max(0, y - .95) / .3 - .05 * max(0, -1.0 - y) / .2


LATHS = [(.90, .05, 24), (.47, .03, -31), (.36, -.05, 8), (-.27, -.03, -14), (-.33, .05, 38), (-.52, .0, -6), (-.98, .03, 19)]
SK = P(0, -1.285, .300)  # the old head


def skull(b):
    """A human head hanging forward, the ears still on it. The face itself is laid on in build()."""
    b.ball(SK + P(0, .020, .012), (.080, .104, .084), .035); b.ball(SK + P(0, -.050, -.052), (.052, .058, .050), .035); b.ball(SK + P(0, -.082, -.078), (.026, .026, .022), .02)
    b.ridge([SK + P(-.056, -.072, .022), SK + P(0, -.098, .020), SK + P(.056, -.072, .022)], .012, .009)
    for s in (1, -1):
        b.ball(SK + P(.031 * s, -.098, -.002), (.021, .024, .016), .014, cut=True); b.ridge([SK + P(.030 * s, -.088, -.026), SK + P(.066 * s, -.045, -.022), SK + P(.080 * s, .005, -.010)], .012, .010); b.ball(SK + P(.050 * s, -.066, -.052), (.018, .028, .022), .02, cut=True)
        b.ball(SK + P(.084 * s, .022, -.012), (.010, .020, .031), .008); b.ball(SK + P(.093 * s, .016, -.010), (.007, .011, .018), .006, cut=True); b.tube([P(.030 * s, -1.02, .345), P(.045 * s, -1.10, .335), P(.062 * s, -1.19, .315)], [.014, .016, .012], k=.02)
    b.tube([SK + P(0, -.094, .014), SK + P(.002, -.113, -.014), SK + P(.004, -.116, -.028)], [.008, .010, .012], k=.010); b.ridge([SK + P(-.026, -.092, -.054), SK + P(0, -.104, -.052), SK + P(.026, -.092, -.055)], .006, -.009)


def hips(b):
    """The other end was a person's too: hip bones, the sacrum, two thighs that stop."""
    b.ball(P(0, 1.05, .290), (.104, .094, .056), .04); b.ball(P(0, 1.14, .335), (.040, .070, .020), .03)
    for s in (1, -1):
        b.ridge([P(.045 * s, 1.03, .352), P(.112 * s, .985, .345), P(.150 * s, 1.01, .300)], .017, .018); b.ball(P(.062 * s, 1.150, .285), (.060, .070, .056), .03)
        b.tube([P(.088 * s, 1.10, .262), P((.128 if s > 0 else .112) * s, 1.19, .215), P((.150 if s > 0 else .120) * s, 1.27 if s > 0 else 1.22, .170)], [.045, .033, .021], k=.03); b.lump(P((.150 if s > 0 else .120) * s, 1.28 if s > 0 else 1.23, .165), .018, -.010)


def skin():
    b = flesh.Vol((-1.02, -1.50, -.02), (1.02, 1.36, .66), .0085)
    b.tube([P(0, 1.27, .27), P(0, 1.12, .285), P(0, .90, .30), P(0, .62, .305), P(0, .34, .300), P(0, .10, .31), P(0, -.05, .312), P(0, -.32, .302), P(0, -.58, .312), P(0, -.78, .315), P(0, -1.0, .305), P(0, -1.14, .292), P(0, -1.20, .285)],
           [(.045, .045), (.095, .062), (.112, .068), (.150, .082), (.104, .064), (.142, .080), (.150, .084), (.106, .066), (.146, .084), (.158, .092), (.135, .088), (.062, .060), (.050, .052)], k=.03); skull(b); hips(b)
    for k in range(27):  # spine
        y = 1.18 - k * .088 + .006 * math.sin(k * 2.3); b.ball(P(.004 * math.sin(k * 1.7), y, back(y) - .012), (.012, .021, .018 + .004 * math.sin(k * 3.1)), .02)
    r = np.random.default_rng(4)
    for s in (1, -1):
        b.ridge([P(.035 * s, y, back(y) - .01) for y in np.linspace(1.1, -1.05, 12)], .018, -.010)
        for y0 in LIMB_Y:  # a rib cage behind each pair of shoulders
            for k in range(7): y = y0 - .05 + k * .052; w = .150 * math.exp(-((y - y0) / .36) ** 2); b.ridge([P(.03 * s, y - .02, .385), P((w * .72) * s, y, .372), P((w + .008) * s, y + .02, .305), P(w * .72 * s, y + .035, .235), P(.03 * s, y + .015, .225)], .013, .011)
            b.tube([P(.045 * s, y0 + .07, .392), P(.115 * s, y0 + .02, .392), P(.165 * s, y0 - .01, .352)], [(.030, .016), (.045, .020), (.035, .030)], k=.03); b.ridge([P(.045 * s, y0 + .015, .408), P(.12 * s, y0 - .01, .402), P(.175 * s, y0 - .02, .365)], .012, .011); b.ridge([P(.03 * s, y0 - .06, .235), P(.10 * s, y0 - .06, .240), P(.17 * s, y0 - .035, .275)], .013, .013)
        for y0 in LIMB_Y:
            a, e1, e2, w, tip = limb_pts(s, y0); g0 = {LIMB_Y[0]: 1.34, LIMB_Y[1]: 1.0, LIMB_Y[2]: .78}[y0]; tube = lambda q, rad, **k: b.tube(q, np.array([(t, t) if np.isscalar(t) else t for t in rad]) * g0, **k)  # the front pair does the work
            tube([a - P(.03 * s, 0, 0), a + P(.03 * s, 0, .035), a + (e1 - a) * .5 + P(0, 0, .010), e1], [.052, .048, .033, .026], k=.035); b.ball(e1, (.032, .032, .030), .018); b.lump(e1 + P(.01 * s, .012, .032), .015, .009)
            tube([e1, e1 + (e2 - e1) * .35 + P(0, 0, .012), e2], [.027, .029, .020], k=.015); b.ball(e2, (.027, .029, .028), .015); b.lump(e2 + P(.022 * s, .01, .016), .013, .009)
            tube([e2, e2 + (w - e2) * .35 + P(.008 * s, 0, .004), w], [(.026, .022), (.026, .022), (.019, .015)], k=.012); b.ball(w, (.019, .022, .018), .012)
            for q, h, v in ((.014, .006, a), (-.012, .006, a)): b.ridge([a + P(.05 * s, q, .03), a + (e1 - a) * .55 + P(-.012 * s, q, .025), e1 + P(-.02 * s, q, -.004)], .009, .006)
            b.ridge([e2 + P(.012 * s, -.018, -.01), (e2 + w) / 2 + P(.014 * s, -.016, 0), w + P(.012 * s, -.010, .01)], .007, .006)
            p = w + P(.020 * s, -.040, -.062); tube([w, (w + p) / 2 + P(.006 * s, 0, .006), p], [(.018, .021), (.016, .032), (.013, .038)], k=.014, x=(s, 0, .3))
            for f in range(4):  # hand flat on the ground, too long in the finger
                g = (f - 1.5) / 1.5; k0 = p + P((.012 + .010 * (1 - abs(g))) * s, .028 * g, -.004); d = P((.090 - .012 * abs(g)) * s, -.030 + .075 * g, 0); j1 = k0 + d * .55 + P(0, 0, -.020); j2 = k0 + d * 1.15 + P(0, 0, -.052); j3 = k0 + d * 1.65; j3[2] = .008
                tube([k0 - d * .25, k0, j1, j2, j3], [.012, .0125, .0100, .0088, .0060], k=.006); [b.ball(j, .0112, .005) for j in (j1, j2)]
            k0 = p + P(-.008 * s, -.030, .020); j3 = k0 + P(.012 * s, -.095, 0); j3[2] = .008; b.tube([k0 + P(0, .02, .015), k0 + P(0, -.018, -.005), k0 + P(.004 * s, -.058, -.034), j3], [.015, .013, .010, .007], k=.008)
    for y, x, a in LATHS: d = P(math.cos(math.radians(a)), math.sin(math.radians(a)), 0); z = back(y) - .003; b.ridge([P(x, y, z) - d * .13 + P(0, 0, -.03), P(x, y, z), P(x, y, z) + d * .13 + P(0, 0, -.03)], .026, .012); [b.lump(P(x, y, z) + d * t + P(0, 0, -.012), (.030, .026, .022), .016) for t in (-.07, .08)]
    b.ridge([FC + P(.128 * math.cos(a), .152 * math.sin(a), .045) for a in np.linspace(0, 2 * math.pi, 25)], .026, .016, n=60, fade=False); b.ball(FC + P(0, .004, .010), (.116, .144, .100), .018, cut=True)  # the skin folds in round the face
    V, F = b.mesh(.003, 14., 2)
    def wrinkle(V, N):
        q = np.clip(N[:, 2], 0, 1); return .0022 * (flesh.noise(V, 60, 5) - .5) - .0016 * np.exp(-(flesh.cells(V, 26., 3) / .08) ** 2) * flesh.noise(V, 5, 6) + .0035 * np.clip((flesh.noise(V, 17, 8) - .55) * 5, 0, 1) * q
    def surface(V, N): k = rags(V); return wrinkle(V, N) * (1 - k) + k * (.0045 + .004 * (flesh.noise(V * (1, .4, 1), 26, 63) - .5) + .0008 * np.sin(V[:, 0] * 1500) * np.sin(V[:, 1] * 1500))
    return flesh.part("skin", V, F, tone, 9500, surface)


def rags(V):
    """What is left of a pair of dark trousers, grown into the skin of the hind end; 1 where there is cloth."""
    return np.clip((V[:, 1] - .80 - .34 * (flesh.noise(V * (1, .45, 1), 9, 61, 3) - .5)) * 26, 0, 1) * (np.abs(V[:, 0]) < .24) * np.clip((flesh.noise(V, 22, 62) - .30) * 14, 0, 1)


def tone(V, N, cav):
    n = len(V); c = np.repeat(flesh.hexc("#8E8374")[None], n, 0) * (.76 + .44 * flesh.noise(V, 9, 21))[:, None]; c = flesh.mix(c, flesh.hexc("#7A5A52"), .55 * np.clip((flesh.noise(V, 6, 22) - .50) * 6, 0, 1)); c = flesh.mix(c, flesh.hexc("#5C5A5E"), .45 * np.clip((flesh.noise(V, 4, 23) - .52) * 6, 0, 1))
    vein = np.exp(-(np.abs(flesh.noise(V, 11, 24, 3) - .5) / .010) ** 2); c = flesh.mix(c, flesh.hexc("#4D4450"), .30 * vein); dust = np.clip((flesh.noise(V, 17, 8) - .47) * 5, 0, 1) * np.clip(N[:, 2] + .25, 0, 1); c = flesh.mix(c, flesh.hexc("#B9B1A0"), .8 * dust)
    grime = np.clip((.15 - V[:, 2]) / .13, 0, 1) * (np.abs(V[:, 0]) > .5) * .7 + np.clip(-cav * .14, 0, .4); c = flesh.mix(c, flesh.hexc("#3A2F28"), np.clip(grime, 0, .85))
    back_ = flesh.smooth(V[:, 1], .15, 1.0) if hasattr(flesh, "smooth") else np.clip((V[:, 1] - .15) / .85, 0, 1); c = flesh.mix(c, c * np.array([.56, .52, .52]), back_); k = rags(V); c = flesh.mix(c, flesh.hexc("#2B2A2C") * (.75 + .5 * flesh.noise(V, 45, 64))[:, None], .95 * k)  # the hind end has not been used for years
    return np.clip(c * np.clip(1 + .08 * cav, .7, 1.2)[:, None], .11, .85), .62 + .28 * np.maximum(dust, k), np.zeros(n), np.zeros((n, 3))


def build():
    core.reset_scene(); arm = armature(); parts = [skin()]; r = np.random.default_rng(9)
    Vf, Ff, e, E = flesh.face("enemy_grey_husk"); T = lambda X: np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1) * FS + FC - P(0, 0, .055)
    V = T(Vf); k = np.clip((e - .62) / .38, 0, 1); V[:, 2] += .085 * k ** 2; V[:, :2] = FC[:2] + (V[:, :2] - FC[:2]) * (1 + .10 * k)[:, None]
    ex = T(E); near = np.min([np.linalg.norm((V - x) * (1, 1.25, 1), axis=1) for x in ex], 0) / FS
    def fcol(V, N, cav): c, ro, m, g = tone(V, N, cav); c = flesh.mix(c, flesh.hexc("#3E2C30"), .80 * np.exp(-(near / .017) ** 2)); u = (V[:, 1] - FC[1]) / FS; lip = np.exp(-((u - .030) / .009) ** 2 - (V[:, 0] / FS / .024) ** 2); c = flesh.mix(c, flesh.hexc("#5A3835"), .75 * lip); return c, ro - .1, m, g
    parts.append(flesh.part("face", V, Ff, fcol, 2600, share=1.5))
    b = flesh.Vol(ex.min(0) - .05, ex.max(0) + .05, .0028); [b.ball(x, .0135 * FS, .002) for x in ex]; parts.append(flesh.part("eyes", *b.mesh(), flesh.plain("#4A4844", .10, dirt=.15), 300))
    # the old head: somebody's own face, eyes healed shut, mouth half open under plaster
    Vh, Fh, e, E = flesh.face("npc_ozias_pell"); O = SK + P(0, -.112, -.012); k = np.clip((e - .60) / .40, 0, 1); V = Vh * (1.0, 1.0, .94) + O; V[:, 1] += .060 * k ** 2; V[:, :2] = O[:2] + (V[:, :2] - O[:2]) * (1 + .04 * k)[:, None]; eh = E * (1, 1, .94) + O; shut = np.min([np.linalg.norm((V - x) * (.75, .8, 1.5), axis=1) for x in eh], 0)
    def hcol(V, N, cav): c, ro, m, g = tone(V, N, cav); c = flesh.mix(c, flesh.hexc("#4A3436"), .72 * np.exp(-(shut / .019) ** 2)); lip = np.exp(-((V[:, 2] - O[2] + .040) / .010) ** 2 - ((V[:, 0]) / .026) ** 2); c = flesh.mix(c, flesh.hexc("#5E3E3A"), .7 * lip); return c, ro, m, g
    parts.append(flesh.part("oldface", V, Fh, hcol, 2200, lambda V, N: .0012 * (flesh.noise(V, 90, 5) - .5), share=1.6))
    b = flesh.Vol(eh.min(0) - .05, eh.max(0) + .05, .0022); [b.ball(x + P(0, .0015, 0), (.0150, .0135, .0125), .002) for x in eh]; [b.ridge([x + P(-.013, -.010, -.0035), x + P(0, -.0135, -.0060), x + P(.013, -.010, -.0035)], .0022, -.0030) for x in eh]; parts.append(flesh.part("lids", *b.mesh(), lambda V, N, cav: (np.clip(np.repeat(flesh.hexc("#75605A")[None], len(V), 0) * np.clip(1 + .22 * cav, .45, 1.2)[:, None], .11, .85), np.full(len(V), .55), np.zeros(len(V)), np.zeros((len(V), 3))), 400))
    b = flesh.Vol((-.42, -1.12, .30), (.42, 1.08, .48), .0042); pl = flesh.Vol((-.95, -1.12, .28), (.95, 1.08, .66), .0055); nails = []; hair = []
    for i, (y, x, a) in enumerate(LATHS):  # laths, broken off short
        d = P(math.cos(math.radians(a)), math.sin(math.radians(a)), (.42, -.30, .10, .36, -.45, -.08, .30)[i]); d /= np.linalg.norm(d); c = P(x, y, back(y) - .006); l, q = r.uniform(.13, .24), r.uniform(.13, .24); b.tube([c - d * l, c - d * (l - .02), c, c + d * (q - .025), c + d * q], [(.004, .0040), (.0150, .0046), (.0170, .0048), (.0160, .0046), (.006, .0035)], k=.002, x=(0, 1, 0))
        for t in (-.05, .06): nails.append((np.linspace(c + d * t + P(0, 0, -.01), c + d * t + P(.004, 0, .020), 3), .0028, .0028)); nails.append((np.linspace(c + d * t + P(.004, 0, .018), c + d * t + P(.004, 0, .021), 2), .0062, .0062))
        for t in r.uniform(-.8, .8, 2): m = c + d * t * min(l, q); pl.ball(m + P(0, r.uniform(-.02, .02), .002), (r.uniform(.014, .034), r.uniform(.014, .030), r.uniform(.005, .009)), .012)
        for _ in range(4): t = r.uniform(-1, 1); m = c + d * t * min(l, q); g = P(r.uniform(-.05, .05), r.uniform(-.06, .06), 0); hair.append((flesh.curve([m, m + g * .6 + P(0, 0, .018), m + g * 1.6 + P(0, 0, -.004)], 5), .0016, .0005))
    locks = []; C, R_ = SK + P(0, .020, .012), P(.080, .104, .084)
    for k in range(150):  # the hair: thin and matted, out of the crown, flat on the skull, then hanging beside the face and on the neck
        t0 = r.uniform(-1, 1); side = 1 if t0 > 0 else -1; if_ = r.random() < .16
        if if_: continue
        yy = r.uniform(-.45, .75); q0 = P(.10 * t0, yy, 1.0); q1 = P(.62 * side + .25 * t0, yy * 1.0 + .10, .62); q2 = P(.98 * side, yy * .8 + .18, .02); on = lambda q, up=0.: C + q / np.linalg.norm(q) * (R_ + .0015 + up); L = r.uniform(.03, .15) * (1.2 if yy < .2 else .8); e = on(q2, .003); j = r.normal(0, .006, 3)
        locks.append((flesh.curve([on(q0, -.004), on(q0 * .5 + q1 * .5, .002), on(q1, .003), e + j * .4, e + P(.006 * side, .008, -L * .5) + j, e + P(-.004 * side, .014, -L) + j * 2], 7), .0036, .0008))
    for y in LIMB_Y:
        for s in (1, -1):
            for j in (1, 2):
                q = limb_pts(s, y)[j] + P(0, .004, .030); pl.ball(q - P(0, 0, .004), (.026, .024, .008), .012); pl.ball(q + P(-.024 * s, .012, .002), (.018, .016, .008), .006)
                for _ in range(5): g = P(r.uniform(-.05, .05), r.uniform(-.05, .05), 0); hair.append((flesh.curve([q, q + g + P(0, 0, .014), q + g * 1.7 + P(0, 0, -.045)], 5), .0016, .0005))
    grain = lambda V, N: .0014 * (flesh.noise(V * (.08, 1, 1), 260, 3, 2) - .5)
    parts.append(flesh.part("lath", *b.mesh(.0012, 40), flesh.plain("#5E4A35", .85, f=np.array([4., 90., 90.]), dirt=.8), 1300, grain)); parts.append(flesh.part("plaster", *pl.mesh(.011, 45), flesh.plain("#A39B89", .95, dirt=.4), 1500, lambda V, N: .002 * (flesh.noise(V, 120, 6) - .5), .7))
    V, F = flesh.wires(nails, 5); parts.append(flesh.part("nails", V, F, flesh.plain("#6A4632", .7, .5, .6), 9999, share=.5)); V, F = flesh.wires(hair, 3); parts.append(flesh.part("horsehair", V, F, flesh.plain("#3A3028", .8), 9999, share=.35)); V, F = flesh.wires(locks, 3); parts.append(flesh.part("hair", V, F, flesh.plain("#5A4A3C", .75, dirt=.8), 9999, share=.35))
    sp = [f"spine_{k:02d}" for k in range(1, 7)]; li = [n.name for n in arm.data.bones if n.name.startswith("limb")]
    gb = {"skin": sp + li, "face": ["face", "spine_06"], "oldface": sp, "lids": sp, "hair": sp, "eyes": ["face"], "lath": sp, "nails": sp, "plaster": sp + li, "horsehair": sp + li}
    crawl = [("limbA_l_01", (0, 1, 0), 0), ("limbB_l_02", (1, 0, 0), 15), ("limbB_r_02", (1, 0, 0), -15), ("spine_04", (0, 0, 1), 8), ("spine_05", (0, 0, 1), -8)]
    f = flesh.finish(EID, parts, arm, "Crawler", group_bones=gb, rigid=("oldface", "lids", "hair", "lath", "nails", "eyes", "horsehair", "plaster"), rig_type="custom_multilimb", power=5., pose=crawl, views=((45, 50), (90, 20), (20, 25, (0, -.7, .3), 3.0), (0, -70, tuple(FC), 2.2), (150, 40), (60, 25, (.8, -.85, .1), 1.6)),
        notes="One sculpted body (crlib/flesh.py), one sheet. Rig: root, spine_01..06 (rear->front), face + jaw on the underside, six limbs limb{A,B,C}_{l,r}_01..04 (each with an extra elbow). Rest pose = crawl. It rears to show the face.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
