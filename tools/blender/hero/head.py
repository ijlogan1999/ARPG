"""Her face, sculpted by numbers on the level 3 body: fifty-two, broken nose, one tired eyelid, one half of the mouth still polite.

python head.py            -> hero/work/body1.npz (V level 3 with the new head) and hero/work/t/head1.npz for a look
"""
import os, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
import rig, body as BD
from sculpt import Mesh, fall, smoothstep, spline
from tailor import WORK
X, Y, Z = 0, 1, 2
EYE = np.array([.0320, -.1219, 1.7486])


class Face(Mesh):
    def refresh(s):
        N = s.normals(); m = (N[:, 1] < -.05) & (s.V[:, 1] < .02) & (s.V[:, 2] > 1.50); s.fi = np.nonzero(m)[0]; s.t2 = cKDTree(s.V[s.fi][:, [0, 2]])

    def on(s, x, z):
        """Point on the front of the face at (x, z)."""
        d, i = s.t2.query([x, z], k=24); q = s.V[s.fi[i]]; k = q[:, 1] < q[:, 1].min() + .006; w = 1 / (d[k] + 2e-4); return np.array([x, (q[k, 1] * w).sum() / w.sum(), z])

    def line(s, pts, width, depth, bulge=.35, taper=True, mask=None, n=24, wide=2.6):
        """Wrinkle through (x, z) points on the front of the face."""
        P = spline(np.array([[x, 0, z] for x, z in pts], float), n); s.crease(np.array([s.on(p[0], p[2]) for p in P]), width, depth, taper, bulge, mask, wide)

    def push(s, c, r, amt, scale=(1, 1, 1), p=1.0):
        """Along the surface normal; negative goes in."""
        s.inflate(c, r, amt, scale, p)


def sculpt(V, F):
    m = Face(V, F); v = m.V
    # ---- proportions: a long face with little flesh on it
    z = v[:, Z]; hd = smoothstep((z - 1.585) / .05); low = np.where(z < 1.745, (z - 1.745) * .075, 0) * smoothstep((z - 1.545) / .085); v[:, Z] += low
    z = v[:, Z]; jaw = smoothstep((1.715 - z) / .055) * smoothstep((z - 1.585) / .03) * smoothstep((.030 - v[:, Y]) / .05); v[:, X] *= 1 - .150 * jaw * (.10 + .90 * smoothstep((-.040 - v[:, Y]) / .050))
    z = v[:, Z]; nk = smoothstep((1.665 - z) / .05) * smoothstep((z - 1.535) / .045); v[:, X] *= 1 - (.150 + .105 * np.exp(-((z - 1.632) / .030) ** 2)) * nk; v[:, Y] += (.012 - v[:, Y]) * .10 * nk * smoothstep((.012 - v[:, Y]) / .02) * smoothstep((1.625 - z) / .02); ch = smoothstep((1.652 - z) / .02) * smoothstep((-.095 - v[:, Y]) / .02); v[:, X] *= 1 - .13 * ch
    m.refresh()
    for s in (1, -1):
        m.grab((.060 * s, -.092, 1.727), .030, (.0040 * s, -.0025, .0008), (1, 1.2, .72))       # cheekbone
        m.push((.053 * s, -.100, 1.690), .036, -.0088 - .0008 * s, (.85, 1.0, 1.1)); m.push((.060 * s, -.066, 1.684), .032, -.0050, (1, 1.1, 1.2))  # hollow under it
        m.push((.066 * s, -.084, 1.786), .030, -.0052, (1, 1, 1.1))                               # temple
        m.grab((.032 * s, -.140, 1.752), .030, (0, .0042, 0), (1.1, 1, .85))                      # deep set
        m.grab((.032 * s, -.152, 1.7715), .017, (.0008 * s, -.0012, .0002), (1.7, 1.2, .62))     # brow bone above it
        m.grab((.0560 * s, -.022, 1.676), .048, (.0006 * s + .0004, .0010, .0014), (.9, 1.0, .95))  # corner of the jaw, below and in front of the ear
        m.push((.056 * s, -.064, 1.690), .026, -.0022, (1, 1.0, 1.1))                             # hollow between it and the cheekbone
    m.smooth(fall(np.linalg.norm((v - [0, -.07, 1.72]) / [1, 1, 1.4], axis=1), .12) * .35, 6); m.refresh()
    # ---- nose: broken on the ninth of August, set by herself
    x, y, z = v.T; nose = smoothstep((.0215 - np.abs(x)) / .007) * smoothstep((-.128 - y) / .012) * smoothstep((z - 1.7015) / .006) * smoothstep((1.768 - z) / .010)
    bend = np.interp(z, [1.700, 1.712, 1.722, 1.733, 1.742, 1.752, 1.765], [.0034, .0044, .0052, .0068, .0050, .0010, 0]); v[:, X] += bend * nose
    m.grab((.0025, -.160, 1.7415), .0150, (.0010, -.0060, 0), (.78, 1.6, .80)); m.push((.0060, -.154, 1.7395), .0080, .0016, (1, 1.2, 1.1)); m.push((-.0060, -.152, 1.7345), .0070, -.0011, (1, 1.2, 1.3))  # bone, with the step where it healed
    tip = fall(np.linalg.norm((v - [.005, -.166, 1.7165]) / [1, 1.2, 1], axis=1), .017); v[:, Z] -= .0052 * tip; v[:, Y] -= .0028 * tip; v[:, X] = .0050 + (v[:, X] - .0050) * (1 - .22 * tip)
    m.grab((.019, -.146, 1.7120), .0085, (-.0022, .0010, .0016)); m.grab((-.0130, -.146, 1.7110), .0090, (.0022, 0, -.0006)); m.refresh()
    # ---- eyes
    def lid(s, up, low=0.0, r=.0105):  # lids slide on the eyeball: the distance from its centre never shrinks
        c = EYE * [s, 1, 1]; q = m.V - c; d0 = np.linalg.norm(q, axis=1); near = (d0 < .024) & (q[:, 1] < .004); m.grab((.0322 * s, -.1350, 1.7560), r, (0, 0, up), (1.55, 1.3, .95)); m.grab((.0322 * s, -.1335, 1.7425), r * .9, (0, 0, low), (1.55, 1.3, .8)); q = m.V - c; d1 = np.linalg.norm(q, axis=1); k = near & (d1 < d0); m.V[k] = c + q[k] * (d0[k] / d1[k])[:, None]
    lid(-1, -.0040, .0008); lid(1, -.0008, .0002)
    m.grab((-.034, -.151, 1.7755), .020, (-.001, -.0006, .0046), (1.6, 1, .75)); m.grab((.027, -.152, 1.7730), .018, (-.0010, -.0012, -.0026), (1.4, 1, .7)); m.refresh()   # she lifts the right brow to see under the lid
    for s, k in ((1, 1.0), (-1, 1.15)):
        m.line([(.0195 * s, 1.7600), (.0300 * s, 1.7645 - .0012 * (s < 0)), (.0410 * s, 1.7618), (.0480 * s, 1.7560)], .0013, .0011 * k, .5)                                       # fold of the upper lid
        m.push((.0310 * s, -.146, 1.7372), .0105, .0020 * k, (1.55, 1, .62)); m.refresh()                                                                             # bag
        m.line([(.0170 * s, 1.7440), (.0215 * s, 1.7345), (.0310 * s, 1.7297 - .0010 * k), (.0415 * s, 1.7330), (.0475 * s, 1.7400)], .0022, .0013 * k, .30)
        m.line([(.0195 * s, 1.7418), (.0290 * s, 1.7382), (.0400 * s, 1.7400)], .0011, .0004, .4)
        m.line([(.0205 * s, 1.7335), (.0300 * s, 1.7235), (.0415 * s, 1.7205)], .0034, .0009 * k, .2)                                                                  # tear trough runs into the cheek
        for a, b, c, d in ((.0480, 1.7535, .0600, 1.7590), (.0485, 1.7500, .0620, 1.7500), (.0475, 1.7460, .0590, 1.7405), (.0470, 1.7425, .0545, 1.7345)): m.line([(a * s, b), ((a + c) / 2 * s, (b + d) / 2 + .0006), (c * s, d)], .0009, .00022 * k, .4)
    # ---- forehead: the lines sit higher on the right, where the brow works
    for z0, a, d in ((1.7905, .0013, .00020), (1.8005, .0022, .00036), (1.8110, .0030, .00024)): m.line([(x0, z0 + a * np.cos((x0 + .030) * 55) - .02 * abs(x0) ** 1.2 + .0007 * np.sin(x0 * 190 + z0 * 900)) for x0 in np.linspace(-.047, .036, 9)], .0016, d, .55)
    m.line([(-.0055, 1.7630), (-.0072, 1.7720), (-.0060, 1.7815)], .0019, .0005, .5); m.line([(.0078, 1.7620), (.0088, 1.7700), (.0074, 1.7775)], .0019, .0007, .5); m.line([(-.011, 1.7585), (.0, 1.7560), (.011, 1.7588)], .0010, .0008, .4)
    # ---- mouth
    ml = 1.6752; m.refresh(); x, y, z = v.T; w = smoothstep((.030 - np.abs(x)) / .010) * smoothstep((-.118 - y) / .012); q = z - ml; band = np.exp(-(q / .0125) ** 4) * w; v[:, Z] = ml + q * (1 - .36 * band); v[:, Y] += .0026 * np.exp(-(q / .0085) ** 2) * w
    v[:, X] *= 1 + .05 * np.exp(-(q / .012) ** 2) * w; m.grab((.0255, -.132, ml - .0005), .0135, (.0008, .0012, -.0046)); m.grab((-.0255, -.132, ml), .0130, (-.0016, .0012, .0029)); m.grab((-.012, -.146, ml + .004), .012, (0, 0, .0008)); m.refresh()
    for s, k in ((1, 1.2), (-1, .9)):
        m.line([(.0175 * s, 1.7170), (.0255 * s, 1.7060), (.0325 * s, 1.6910), (.0352 * s, 1.6770), (.0335 * s, 1.6660)], .0036, .0014 * k, .50, wide=3.0)               # from the nostril past the mouth
        m.line([(.0268 * s, 1.6735 - .002 * (s > 0)), (.0292 * s, 1.6650), (.0285 * s, 1.6530), (.0262 * s, 1.6440)], .0028, .0007 * k, .35)                            # from the corner to the jaw
        m.line([(.0400 * s, 1.7060), (.0445 * s, 1.6890), (.0435 * s, 1.6700)], .0040, .0004 * k, .2)
    x, y, z = m.V.T; fr = (np.abs(x) < .027) & (y < -.128) & (np.abs(z - ml) < .010); g = []  # close the mouth: measure the slit column by column and meet in the middle
    xs = np.linspace(-.024, .024, 13)
    for x0 in xs:
        k = fr & (np.abs(x - x0) < .0022); ys = y[k].min(); k &= y < ys + .0045; zz = np.sort(z[k]); d = np.diff(zz); i = np.argmax(d * (np.abs(zz[:-1] + d / 2 - ml) < .005)); g.append((zz[i], zz[i + 1]))
    g = np.array(g); lo, up = np.interp(x, xs, g[:, 0]), np.interp(x, xs, g[:, 1]); mid = (lo + up) / 2; w = smoothstep((.0275 - np.abs(x)) / .004) * smoothstep((-.120 - y) / .010); u = np.where(z > mid, 1, -1); h = np.where(z > mid, up - mid, mid - lo) - .00012; f = np.exp(-((z - np.where(z > mid, up, lo)) / .0055) ** 2); m.V[:, Z] -= u * h * f * w; print("mouth gap mm", ((g[:, 1] - g[:, 0]) * 1000).round(2))
    m.push((0, -.142, 1.6560), .0130, -.0020, (1.6, 1, .6)); m.grab((.0012, -.142, 1.6335), .017, (.0012, -.0030, -.0022), (.95, 1, .9)); m.line([(.0008, 1.6400), (.0014, 1.6310)], .0020, .0004, .3)
    # ---- jaw: a clear edge from the ear to the chin, hollow below it
    m.refresh()
    def onto(pts, n=28):  # the line laid on the skin
        P = spline(np.array(pts, float), n); vi = np.nonzero((np.sign(m.V[:, 0]) == np.sign(P[:, 0].mean())) | (np.abs(m.V[:, 0]) < .004))[0]; t = cKDTree(m.V[vi]); P = m.V[vi][t.query(P)[1]]
        for _ in range(4): P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
        return P
    def cord(pts, w0, h, k=1.0): d, u = m.curve_dist(onto(pts)); f = np.exp(-(d / w0) ** 2) * np.sin(np.pi * np.clip(u, 0, 1)) ** .5; f[~np.isfinite(d)] = 0; i = np.nonzero(f > 1e-3)[0]; N = m.normals(); m.V[i] += N[i] * (f[i] * h)[:, None]
    for s in (1, -1):
        J_ = [(.062 * s, -.012, 1.690), (.0585 * s, -.026, 1.668), (.0505 * s, -.058, 1.650), (.0375 * s, -.092, 1.637), (.020 * s, -.120, 1.628), (.004 * s, -.131, 1.624)]; cord(J_, .0070, .0029 + .0003 * s)
        for c, r_, a in (((.050 * s, -.034, 1.638), .026, -.0036), ((.037 * s, -.066, 1.622), .026, -.0084), ((.018 * s, -.096, 1.611), .022, -.0040)): m.push(c, r_, a, (1.1, 1.2, .8))
    # ---- neck: cords, hollows, a windpipe
    for s in (1, -1):
        m.push((.024 * s, -.060, 1.578), .019, -.0052, (.8, 1.2, 1.9)); m.push((.047 * s, -.010, 1.592), .024, -.0048, (1, 1, 1.6)); cord([(.058 * s, .006, 1.684), (.049 * s, -.010, 1.645), (.038 * s, -.030, 1.595), (.024 * s, -.048, 1.553), (.0125 * s, -.060, 1.526)], .0072, .0072 + .0007 * s); cord([(.050 * s, -.004, 1.630), (.050 * s, -.012, 1.590), (.052 * s, -.026, 1.545)], .0060, .0026 - .0006 * s); cord([(.013 * s, -.088, 1.618), (.0165 * s, -.074, 1.590), (.021 * s, -.063, 1.553)], .0032, .0020 + .0005 * s); cord([(.012 * s, -.066, 1.518), (.042 * s, -.062, 1.526), (.075 * s, -.048, 1.538), (.115 * s, -.022, 1.552)], .0072, .0078 + .0005 * s)
        m.push((.052 * s, -.040, 1.553), .028, -.0105, (1.4, 1, .62)); m.push((.048 * s, -.074, 1.500), .026, -.0044, (1.5, 1, .62))
    m.grab((0, -.070, 1.527), .0150, (0, .0105, -.0010), (.80, 1.6, 1.15)); m.smooth(fall(np.linalg.norm(m.V - [0, -.064, 1.527], axis=1), .020) * .5, 8); m.push((0, -.074, 1.596), .012, .0026, (.8, 1.4, 1.2))
    for z0, d in ((1.603, .0004), (1.582, .0006), (1.566, .0004)): m.line([(x0, z0 + .10 * abs(x0) + .001 * np.sin(x0 * 130)) for x0 in np.linspace(-.036, .036, 7)], .0011, d, .5)
    for k in range(4): m.line([(.0055 * (1 if k % 2 else -1), 1.500 - .022 * k), (.030, 1.492 - .022 * k), (.052, 1.496 - .022 * k)], .006, .0007, .2); m.line([(-.0055, 1.500 - .022 * k), (-.030, 1.492 - .022 * k), (-.052, 1.496 - .022 * k)], .006, .0007, .2)
    # ---- ears: age makes them bigger; the left one stands off
    for s, a in ((1, 11), (-1, 5)):
        c = np.array([.0655 * s, -.004, 1.722]); w = smoothstep((np.abs(m.V[:, X]) - .0660) / .006) * smoothstep((m.V[:, Y] + .024) / .012) * smoothstep((.050 - m.V[:, Y]) / .02) * smoothstep((m.V[:, Z] - 1.678) / .008) * smoothstep((1.768 - m.V[:, Z]) / .010) * (np.sign(m.V[:, X]) == s); q = (m.V - c) @ (rig.rot([0, 0, 1], a * s) * 1.0).T * [1.05, 1.10, 1.12 + .02 * (s > 0)]; m.V += w[:, None] * (q + c - m.V)
    # ---- the lobe grows out of the cheek without a crack
    for _ in range(3):
        N_ = m.normals(); a_, b_ = m.E[:, 0], m.E[:, 1]; dv = 1 - (N_[a_] * N_[b_]).sum(1); c_ = np.zeros(len(m.V)); np.maximum.at(c_, a_, dv); np.maximum.at(c_, b_, dv); box = (np.abs(m.V[:, X]) > .052) & (np.abs(m.V[:, X]) < .080) & (m.V[:, Z] > 1.680) & (m.V[:, Z] < 1.708) & (m.V[:, Y] > -.075) & (m.V[:, Y] < -.030)
        k_ = np.clip(m.diffuse((c_ > .35) * box * 1.0, 14) * 8, 0, 1); m.smooth(k_, 60)
    # ---- nothing alive is smooth
    r = np.random.default_rng(8); P = m.V; nn = np.zeros(len(P))
    for sc, am in ((.030, .00022), (.013, .00012), (.006, .00006)):
        k = r.normal(0, 1, (8, 3)); k /= np.linalg.norm(k, axis=1)[:, None]; nn += am * np.sin((P @ k.T) * (2 * np.pi / (sc * r.uniform(.7, 1.4, 8))) + r.uniform(0, 6.28, 8)).sum(1) / 2.6
    a = fall(np.linalg.norm((P - [0, -.09, 1.70]) / [1, 1, 1.4], axis=1), .11); m.V += m.normals() * (nn * a)[:, None]; return m.V


def hers(V, F):
    """Round 3 said: an old man. A shorter and lighter lower third, jaw corners higher and closer, a finer nose and brow, a neck like a stalk. Severe, not pretty."""
    m = Face(V, F); v = m.V; z0 = v[:, Z].copy(); y0 = v[:, Y].copy()
    front = smoothstep((-.018 - y0) / .060)
    v[:, Z] += np.interp(z0, [1.575, 1.606, 1.624, 1.640, 1.655, 1.6752, 1.690, 1.7015], [0, .0036, .0078, .0074, .0064, .0048, .0024, 0]) * front   # upper lip and chin shorter, the lines under the nose stay
    z, y = v[:, Z], v[:, Y]; side = np.sign(v[:, X]); ax = np.abs(v[:, X])
    c = np.exp(-(((y + .014) / .036) ** 2 + ((z - 1.664) / .030) ** 2)) * smoothstep((ax - .030) / .018) * smoothstep((.0635 - ax) / .004 + .5); v[:, X] -= side * .0074 * c; v[:, Z] += .0036 * c                                                              # corner of the jaw: in and up
    e = np.exp(-(((y + .062) / .036) ** 2 + ((z - 1.652) / .020) ** 2)) * smoothstep((ax - .020) / .014); v[:, X] -= side * .0026 * e                                                                              # and the edge between it and the chin
    ch = smoothstep((1.664 - z) / .022) * smoothstep((z - 1.606) / .012) * smoothstep((-.070 - y) / .034); v[:, X] *= 1 - .060 * ch; v[:, Y] += .0022 * ch * smoothstep((-.105 - y) / .02)                         # a lighter chin
    ck = np.exp(-(((y + .058) / .040) ** 2 + ((z - 1.7230) / .016) ** 2)) * smoothstep((ax - .045) / .012) * smoothstep((.0660 - ax) / .004 + .6); v[:, X] -= side * .0030 * ck                                      # the cheekbones a little closer, so the face does not pinch below them
    z = v[:, Z]; nk = smoothstep((1.650 - z) / .030) * smoothstep((z - 1.530) / .035); v[:, X] *= 1 - .085 * nk; v[:, Y] += (.012 - v[:, Y]) * .060 * nk                                                              # the long thin neck of her class
    x, y, z = v.T; ns = smoothstep((.0260 - np.abs(x - .004)) / .008) * smoothstep((-.126 - y) / .012) * smoothstep((z - 1.6990) / .006) * smoothstep((1.746 - z) / .020); v[:, X] = .0045 + (x - .0045) * (1 - .130 * ns)                  # nose finer, still set wrong
    m.refresh()
    for s in (1, -1):
        m.push((.0320 * s, -.150, 1.7725), .0150, -.0011, (1.7, 1.2, .7)); m.push((.0550 * s, -.084, 1.6990), .021, -.0022, (1, 1.35, .85)); m.refresh()                                                             # brow bone softer; hollow under the cheekbone
        m.line([(.0570 * s, 1.7070), (.0530 * s, 1.6980), (.0485 * s, 1.6870), (.0455 * s, 1.6750)], .0048, .0008 + .0002 * s, .40, wide=3.0)                                                                             # where the cheek has fallen in
        m.line([(.0520 * s, 1.7270), (.0560 * s, 1.7180), (.0575 * s, 1.7080)], .0014, .00025, .4)
    for x0, a in ((-.0165, .7), (-.0095, 1.0), (-.003, .8), (.0055, 1.0), (.012, .8), (.018, .6)): m.line([(x0 * .92, 1.6965), (x0, 1.6915), (x0 * 1.05, 1.6865)], .0009, .00020 * a, .4)                             # fine upright lines over the lip
    m.push((.0, -.146, 1.6843), .0105, .0013, (2.0, 1, .50)); m.push((.0, -.144, 1.6752), .0105, .0017, (1.8, 1, .55)); return m.V


def corner(m):
    """Round 8 said: from the side the lower jaw is a mask. Measured: the opening of the ear lies at y -50 mm, the corner sat behind it at -36. Now it is at -65, a little higher, with a hollow behind it
    that runs down from the ear in front of the neck muscle. The table gives half widths in millimetres, seen from the side: rows from under the ear to under the chin, columns from the nape to the chin."""
    from scipy.interpolate import RegularGridInterpolator; from scipy.ndimage import gaussian_filter
    ys = np.arange(0, -.1376, -.0125); zs = np.arange(1.7150, 1.6240, -.0075); o = np.nan; v = m.V
    want = np.array([[o] * 12, [o] * 12, [o, o, 56.6, 56.4, o, o, o, o, o, o, o, o],
                     [o, 48.0, 53.8, 52.2, 49.8, 52.6, 53.4, 50.4, o, o, o, o], [o, 44.6, 50.2, 46.8, 45.2, 52.2, 52.4, 48.2, 44.8, o, o, o], [o, 42.0, 47.2, 43.0, 41.6, 51.4, 51.2, 46.6, 43.4, o, o, o],
                     [o, 40.2, 44.8, 40.4, 38.8, 49.2, 49.6, 45.4, 42.8, o, o, o], [o, 39.0, 42.8, 38.5, 36.4, 45.0, 47.4, 44.0, 41.2, o, o, o], [o, 38.4, 41.2, 37.0, 34.4, 37.0, 43.0, 41.0, 37.6, o, o, o],
                     [o, 38.2, 39.9, 35.8, 32.3, 30.2, 34.6, 35.6, 32.2, o, o, o], [o, 38.2, 38.9, 35.0, 30.4, 24.0, 22.0, 26.0, 26.8, o, o, o], [o, o, 38.2, 34.7, 28.0, 20.2, 16.7, o, o, o, o, o], [o] * 12]) / 1000
    P = v[v[:, 0] > .012]; t = cKDTree(P[:, 1:3]); base = np.zeros(want.shape)
    for i, z in enumerate(zs):
        for j, y in enumerate(ys): k = t.query_ball_point([y, z], .0022); base[i, j] = np.quantile(P[k, 0], .92) if len(k) else np.nan
    D = np.where(np.isfinite(want) & np.isfinite(base), want - base, 0.0); B = np.where(np.isfinite(base), base, .015); g = np.meshgrid(np.arange(zs[-1], zs[0], .0015), np.arange(ys[-1], ys[0], .0015), indexing="ij"); on = lambda G: RegularGridInterpolator((zs[::-1], ys[::-1]), G[::-1, ::-1], bounds_error=False, fill_value=None)(np.stack(g, -1)); fine = lambda G: RegularGridInterpolator((g[0][:, 0], g[1][0]), G, bounds_error=False, fill_value=None); S, Bs = fine(gaussian_filter(on(D), 2.2)), fine(gaussian_filter(on(B), 1.0))
    for s in (1, -1):
        ax, y, z = v[:, 0] * s, v[:, 1], v[:, 2]; k = np.nonzero((ax > .010) & (y < .0) & (y > -.1370) & (z > 1.6255) & (z < 1.7145))[0]; q = np.stack([z[k], y[k]], 1); out = smoothstep((ax[k] - Bs(q) + .0120) / .0070); lobe = smoothstep((ax[k] - .0585) / .003) * smoothstep((z[k] - 1.6915) / .003); v[k, 0] += s * S(q) * out * (1 - lobe)
    ax = np.abs(v[:, 0]); y, z = v[:, 1], v[:, 2]; w = smoothstep((ax - .012) / .01) * smoothstep((1.6940 - z) / .006) * smoothstep((z - 1.6300) / .008) * smoothstep((-.004 - y) / .010) * smoothstep((y + .100) / .014); m.smooth(w * .8, 14); m.refresh()


def jawline(m):
    """Round 7 said: as soon as she turns her head the jaw runs into the neck. One edge from below the ear to the chin, one long hollow in front of the chewing muscle, no small lumps beside it."""
    def onto(pts, s, n=40):
        P = spline(np.array(pts, float) * [s, 1, 1], n); vi = np.nonzero(m.V[:, 0] * s > -.002)[0]; P = m.V[vi][cKDTree(m.V[vi]).query(P)[1]]
        for _ in range(8): P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
        return P
    corner(m)
    for s in (1, -1):
        v = m.V; ax = v[:, 0] * s; free = (1 - smoothstep((ax - .0550) / .0035) * smoothstep((v[:, 1] + .062) / .010) * smoothstep((v[:, 2] - 1.676) / .006)) * smoothstep((1.6880 - v[:, 2]) / .008); w = (1 - smoothstep((v[:, 2] - 1.668) / .010) * smoothstep((v[:, 1] + .070) / .014)) * smoothstep((ax - .028) / .010) * smoothstep((v[:, 2] - 1.646) / .010) * smoothstep((1.710 - v[:, 2]) / .012) * smoothstep((v[:, 1] + .104) / .016) * smoothstep((-.020 - v[:, 1]) / .012); m.smooth(w * .85, 46)
        P = onto([(.0530, -.0585, 1.6900), (.0520, -.0605, 1.6750), (.0480, -.0665, 1.6610), (.0430, -.0800, 1.6500), (.0330, -.0970, 1.6390), (.0180, -.1140, 1.6300), (.0040, -.1240, 1.6260)], s); d, u = m.curve_dist(P); near = P[cKDTree(P).query(m.V)[1]]; e = (m.V - near) @ np.array([.60 * s, 0, .80]); ok = np.isfinite(d); d = np.where(ok, d, 1.0); a = np.interp(u, [0, .06, .26, .78, .95, 1], [0, 0, 1, .85, 0, 0]) * ok * (ax > 0) * free
        lo = smoothstep((d - .0015) / .0060) * np.exp(-(np.maximum(d - .0080, 0) / .0130) ** 2) * (e < 0) * a; up = np.exp(-((d * np.sign(e) - .0020) / .0050) ** 2) * a; n = m.normals(); m.V += n * (.0007 * up - .0026 * lo)[:, None]; m.smooth(np.exp(-((d - .012) / .008) ** 2) * (e < 0) * a * .6, 4)
        C = onto([(.0590, -.0700, 1.7070), (.0530, -.0820, 1.6920), (.0480, -.0900, 1.6750), (.0425, -.0960, 1.6600)], s); d, u = m.curve_dist(C); f = np.where(np.isfinite(d), np.exp(-(np.where(np.isfinite(d), d, 1) / .0100) ** 2) * np.sin(np.pi * np.clip(u * .86 + .10, 0, 1)) ** .7, 0) * (ax > 0); m.V -= m.normals() * (f * (.0024 + .0004 * s))[:, None]
        q = onto([(.0545, -.0640, 1.6900), (.0535, -.0690, 1.6780), (.0500, -.0750, 1.6660)], s); d, u = m.curve_dist(q); f = np.where(np.isfinite(d), np.exp(-(np.where(np.isfinite(d), d, 1) / .0085) ** 2) * np.sin(np.pi * np.clip(u, 0, 1)) ** .6, 0) * (ax > 0) * free; m.V += m.normals() * (f * .0012)[:, None]  # the muscle itself, behind the hollow
    m.refresh()


def last(V, F):
    """Round 4 said: ear lobes like a shelf, a box in the throat. Lobes end round and close to the jaw, the jaw starts lower, the windpipe is a soft tube between the cords."""
    m = Face(V, F); v = m.V; z, y = v[:, Z].copy(), v[:, Y].copy(); ax = np.abs(v[:, X]); sd = np.sign(v[:, X])
    ear = smoothstep((z - 1.685) / .006) * smoothstep((ax - .0590) / .004) * smoothstep((y + .078) / .012) * smoothstep((.014 - y) / .02); lim = np.interp(z, [1.692, 1.696, 1.702, 1.710, 1.719, 1.730, 1.742], [.0585, .0620, .0672, .0722, .0768, .0812, .0900]); v[:, X] -= sd * np.logaddexp(0, (ax - lim) / .0024) * .0024 * ear * .84
    r = np.exp(-(((y + .038) / .030) ** 2 + ((z - 1.684) / .018) ** 2)) * smoothstep((ax - .034) / .014) * (1 - ear); v[:, X] += sd * .0034 * r
    for s in (1, -1): m.grab((.0505 * s, -.041, 1.660), .034, (-.0004 * s, .0014, -.0034), (1, 1.15, .95))
    c = np.exp(-(((v[:, Y] + .036) / .024) ** 2 + ((v[:, Z] - 1.655) / .016) ** 2)) * smoothstep((np.abs(v[:, X]) - .030) / .012); v[:, X] -= sd * .0022 * c; m.smooth(c * .7, 30)  # the corner is a curve, not an edge
    w = np.exp(-(((np.abs(v[:, X]) - .057) / .009) ** 2 + ((v[:, Z] - 1.692) / .009) ** 2)) * smoothstep((.004 - v[:, Y]) / .01) * smoothstep((v[:, Y] + .080) / .015); m.smooth(w * .55, 10)
    w = np.exp(-((v[:, X] / .021) ** 2 + ((v[:, Z] - 1.586) / .030) ** 2)) * smoothstep((-.028 - v[:, Y]) / .015); m.smooth(w * .65, 26); m.refresh(); m.push((0, -.068, 1.590), .0150, .0013, (.9, 1.2, 2.3)); jawline(m); lobes(m); corners(m); bone(m); return m.V


def bone(m):
    """Round 10 said: the jaw is one size smaller than the skull. She has lost flesh, not bone: its corners come out by half a centimetre, the left one a little more, the hollow under the cheekbone stays."""
    v = m.V; ax, y, z = np.abs(v[:, X]), v[:, Y], v[:, Z]; sd = np.sign(v[:, X]); lobe = smoothstep((ax - .0575) / .003) * smoothstep((z - 1.6890) / .004) * smoothstep((y + .070) / .010)
    g = np.exp(-(np.maximum(np.abs(y + .0640) - .008, 0) / .026) ** 2) * smoothstep((ax - .024) / .018) * (1 - lobe); zs = [1.622, 1.640, 1.652, 1.664, 1.678, 1.690, 1.699, 1.710]; ks = np.arange(1.60, 1.73, .0005); K = lambda a: np.interp(z, ks, gaussian_filter1d(np.interp(ks, zs, a), 7))
    v[:, X] += sd * np.where(sd > 0, K([0, .0010, .0040, .0060, .0056, .0050, .0030, 0]), K([0, .0008, .0030, .0046, .0048, .0052, .0034, 0])) * g; m.refresh()
    w = np.exp(-(((y + .060) / .020) ** 2 + ((z - 1.6930) / .009) ** 2)) * smoothstep((ax - .040) / .008) * (1 - lobe); m.smooth(w * .7, 24); m.refresh()


def lobes(m, r=.0088):
    """At the front of the lobe the skin lay folded over itself, inside out. The patch is taken out and grown in again, as smooth as its rim allows."""
    from scipy.sparse import coo_matrix, diags; from scipy.sparse.linalg import splu
    n = len(m.V); a, b = m.E[:, 0], m.E[:, 1]; A = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); L = diags(np.ones(n)) - diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; Q = (L.T @ L).tocsr(); F = np.asarray(m.F)
    for s in (1, -1):
        for go in range(3):
            P = m.V[F]; k = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); k /= np.maximum(np.linalg.norm(k, axis=1), 1e-12)[:, None]; c = P.mean(1); box = (c[:, 0] * s > .050) & (c[:, 0] * s < .078) & (c[:, 1] > -.068) & (c[:, 1] < -.0475) & (c[:, 2] > 1.687) & (c[:, 2] < 1.7045); bad = box & (k @ np.array([.90 * s, -.36, -.22]) < -.02); print("lobe", s, "faces inside out", int(bad.sum()), c[bad].mean(0).round(4) if bad.any() else "")
            if bad.sum() < 3: break
            o = np.median(c[bad], 0); i = np.nonzero(np.linalg.norm((m.V - o) * [1, 1, 1], axis=1) < r * (1 + .25 * go))[0]; j = np.setdiff1d(np.arange(n), i); X_ = splu(Q[i][:, i].tocsc()).solve(-(Q[i][:, j] @ m.V[j])); m.V[i] = X_
    m.refresh()


def corners(m, st=.00015):
    """The slit of the mouth gaped at both ends, like a small torn hole. Seen from the side of the mouth, row by row, its two rims are brought together."""
    from scipy.ndimage import grey_closing, maximum_filter, gaussian_filter1d
    for s, y0 in ((1, -.0855), (-1, -.0855)):
        for go in range(3):
            d, e = np.array([.72 * s, -.694, 0]), np.array([.694 * s, .72, 0]); v = m.V; u, z, h = v @ e, v[:, 2], v @ d; k = (np.abs(z - 1.6755) < .012) & (np.abs(u - y0) < .014) & (h > h[(np.abs(z - 1.6755) < .012) & (np.abs(u - y0) < .014)].max() - .02); F = np.asarray(m.F); f = F[k[F].all(1)]; Q = v[f]; P = np.concatenate([Q[:, 0] * (1 - a) * (1 - b) + Q[:, 1] * a * (1 - b) + Q[:, 2] * a * b + Q[:, 3] * (1 - a) * b for a in (0, .33, .67) for b in (0, .33, .67)])
            nu, nz = int(.024 / st), int(.018 / st); iu, iz = np.round((P @ e - y0 + .012) / st).astype(int), np.round((P[:, 2] - 1.6665) / st).astype(int); ok = (iu >= 0) & (iu < nu) & (iz >= 0) & (iz < nz); D = np.full((nz, nu), -1.0); np.maximum.at(D, (iz[ok], iu[ok]), (P @ d)[ok]); D = maximum_filter(D, 3); low = grey_closing(D, (1, int(.0044 / st))) - D > .00055; low[:, :int(.004 / st)] = False
            from scipy.ndimage import label; lab, n = label(low); 
            if not n: break
            size = np.bincount(lab.ravel())[1:]; at = [np.argwhere(lab == i + 1).mean(0) for i in range(n)]; score = [size[i] * np.exp(-((at[i][1] * st - .012) / .005) ** 2 - ((at[i][0] * st - .010) / .005) ** 2) for i in range(n)]; j = int(np.argmax(score)); w = lab == j + 1; r = np.nonzero(w.any(1))[0]; print("corner of the mouth", s, "open cells", int(size[j]), "widest mm %.2f" % (w.sum(1).max() * st * 1000))
            if size[j] < 12: break
            a = np.array([np.nonzero(w[q])[0].min() for q in r]) * st + y0 - .012; b = (np.array([np.nonzero(w[q])[0].max() for q in r]) + 1) * st + y0 - .012; zz = r * st + 1.6665; pad = np.arange(1, 14) * st; Z = np.r_[zz[0] - pad[::-1], zz, zz[-1] + pad]; g = np.r_[np.zeros(13), b - a, np.zeros(13)]; mi = np.r_[np.full(13, (a[0] + b[0]) / 2), (a + b) / 2, np.full(13, (a[-1] + b[-1]) / 2)]; g, mi = gaussian_filter1d(g, 1.2), gaussian_filter1d(mi, 3)
            gz, mz = np.interp(z, Z, g, 0, 0), np.interp(z, Z, mi); x = u - mz; near = np.maximum(np.abs(x) - gz / 2, 0); m.V[k] -= (np.sign(x) * np.minimum(np.abs(x), gz / 2) * .96 * np.exp(-(near / .0042) ** 2))[k][:, None] * e
    m.refresh()


def longer(V, W, names, J, T, dl=.024, hand=1.05, thin=.075):
    """The changed arm: the forearm has grown by two and a half centimetres and the hand with it, and there is less round the bone."""
    J, T = ({k: np.array(q, float) for k, q in d.items()} for d in (J, T)); e, w = J["RightLowerArm"], J["RightHand"]; L = np.linalg.norm(w - e); ax = (w - e) / L; y = rig.frames(J, T)["RightHand"][:, 1]; col = lambda *n: sum(W[:, i] for i, k in enumerate(names) if k.startswith("Right") and any(q in k for q in n)); arm = smoothstep((col("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little") - .3) / .3); h = np.clip(col("Hand", "Thumb", "Index", "Middle", "Ring", "Little"), 0, 1)
    V = V.astype(float).copy(); t = (V - e) @ ax / L; c0 = e + ax * (t * L)[:, None]; g = arm * smoothstep((t - .02) / .28) * (1 - smoothstep((t - .84) / .18)); V += (c0 - V) * (thin * g)[:, None]
    mv = lambda P, t, h: ax * (dl * np.clip(t, 0, 1))[:, None] + y * (np.maximum((P - w) @ y, 0) * (hand - 1) * h)[:, None]; V += mv(V, t, h) * arm[:, None]
    for d in (J, T):
        for k in d:
            if k.startswith("Right") and any(q in k for q in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")): p = d[k][None]; d[k] = (p + mv(p, (p - e) @ ax / L, np.ones(1)))[0]
    return V, J, T


def eyeballs():
    """The base's own eyes carried through the same reshaping: centre and radius per side."""
    D = np.load(os.path.join(WORK, "base.npz")); B = np.load(os.path.join(WORK, "body0.npz")); M, J, T = rig.pose(G=BD.REST, L=BD.RESTL, scale=BD.proportions()); nm = [str(n) for n in B["names"]]; dz = B["J"][nm.index("Head")][2] - J["Head"][2]; out = {}
    for s in "LR":
        E = D[f"E_female_eye_{s}_v"]; A, t = M["Head"]; P = E @ A.T + t + [0, 0, dz]; c = P[P[:, 1] > np.quantile(P[:, 1], .3)]; q = np.linalg.lstsq(np.c_[2 * c, np.ones(len(c))], (c ** 2).sum(1), rcond=None)[0]; out[s] = (q[:3], np.sqrt(q[3] + (q[:3] ** 2).sum()))
    return out


if __name__ == "__main__":
    t = time.time(); D = np.load(os.path.join(WORK, "base.npz")); B = dict(np.load(os.path.join(WORK, "body0.npz"))); V, F = B["V"].astype(float), D["F"]; H = np.load(os.path.join(WORK, "t", "head0.npz")); i = H["idx"]; f = H["F"]
    P = V[i].copy(); Q = last(hers(sculpt(P, f), f), f); w = smoothstep((P[:, 2] - 1.455) / .03) * smoothstep((.17 - np.abs(P[:, 0])) / .05); V[i] = P + (Q - P) * w[:, None]; k = smoothstep((V[:, 1] - .015) / .05) * np.exp(-((V[:, 2] - .995) / .075) ** 2) * (np.abs(V[:, 0]) < .20); V[:, 1] -= .024 * k; h = np.exp(-((V[:, 2] - .985) / .080) ** 2) * smoothstep((np.abs(V[:, 0]) - .035) / .085) * (np.abs(V[:, 0]) < .27); V[:, 0] += np.sign(V[:, 0]) * -.0030 * h; import anatomy; nm_ = [str(n) for n in B["names"]]; V = anatomy.arms(V, F, np.load(os.path.join(WORK, "w3.npy")), nm_, {n: B["J"][k_] for k_, n in enumerate(nm_)}, {str(n): B["T"][k_] for k_, n in enumerate(B["Tn"])}); V, J_, T_ = longer(V, np.load(os.path.join(WORK, "w3.npy")), nm_, {n: B["J"][k_] for k_, n in enumerate(nm_)}, {str(n): B["T"][k_] for k_, n in enumerate(B["Tn"])}); B["J"] = np.array([J_[n] for n in nm_]).astype(B["J"].dtype); B["T"] = np.array([T_[str(n)] for n in B["Tn"]]).astype(B["T"].dtype); B["V"] = V.astype(np.float32); np.savez(os.path.join(WORK, "body1.npz"), **B)
    from hero import uvsphere
    EV, EF, IV, IF, n, n2 = [], [], [], [], 0, 0
    for s, (c, r) in eyeballs().items():
        c = c + [0, .0040, 0]; print(s, c.round(4), round(r, 5)); v, q = uvsphere(r); EV.append(v + c); EF.append(q + n); n += len(v); k = v[:, 1] < -r * .87; v2 = v * 1.01 + c; ff = q[k[q].all(1)]; IV.append(v2); IF.append(ff + n2); n2 += len(v2)
    np.savez(os.path.join(WORK, "t", "head1.npz"), V=V[i], F=f, EV=np.concatenate(EV), EF=np.concatenate(EF), IV=np.concatenate(IV), IF=np.concatenate(IF)); print("%.1fs" % (time.time() - t))
