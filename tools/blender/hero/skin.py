"""Paints the two sheets of the body: Skin (head, neck, scalp) and Arm (the arm that turned to vellum, the left hand, nib, tendons, stitches).

python tex.py Skin Arm [q=4]   -> hero/work/tex/{Skin,Arm}_{C,N,M,E}.png       look at them with skin_look.py

Skin is mixed the way it is built: a pale ground, and blood, vein, brown and yellow in it. All four are densities (how much light they take away), so that a red patch gets
darker and redder at once and two patches that meet never turn to grey mud. She is 52, gaunt, was well looked after once and has not slept for years. Salt wind did the rest.
Marks are given on the face as (x, z) seen from the front and dropped onto the surface, in metres. Her left is +x. Nothing is mirrored.
"""
import os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter1d
import tailor as T
from paint import hx, ss, noise, un
from sculpt import spline
from tex import wave, joints, palm, axes
BLOOD, VEIN, BROWN, YEL = (np.array(v, np.float32) for v in ((.10, .95, .80), (.80, .42, .16), (.35, .70, 1.15), (.02, .10, .55)))
LOW, HIGH = hx("#1c1c1c"), hx("#d8cdb4")


# ------------------------------------------------------------------------------------------------ small tools
def lin(c): c = np.asarray(c, np.float32); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32)
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055).astype(np.float32)
def den(h): return -np.log(np.maximum(lin(hx(h)), 1e-4)).astype(np.float32)
def blob(P, c, r): q = (P - np.float32(c)) / np.float32(r); return np.exp(-(q * q).sum(-1))


def soft(P, wave_, seed): return noise(P, wave_ * 24, seed, "spot")  # smooth swellings of one length, nothing fine in them


def lines(Q, gap, seed, sharp=.38):
    """A net of fine lines about gap apart, 1 on the line. Feed it stretched coordinates and the lines run along the stretch."""
    return np.exp(-(noise(Q, gap * 48, seed, "spot") / sharp) ** 2)


class Bits:
    """The points of one piece in one long row, and the brushes for skin. Only pixels that really lie on the skin take part: in the gutter round a piece the baked
    position may already belong to the neighbour, so the gutter copies the nearest good pixel at the end."""
    def __init__(s, p):
        s.p, s.mpp = p, p.mpp; s.co = p.sh.core[p.b] & p.m
        if not s.co.any(): s.co = p.m.copy()
        g = lambda k: np.asarray(p.sh.m[k][p.b], np.float32)[s.co]; s.P, s.N, s.ao, s.cv = (g(k) for k in ("pos", "wn", "ao", "cv")); s.nz = g("nrm")[:, 2]; s.x, s.y = p.x[s.co], p.y[s.co]; s.n = len(s.P); f = lambda v: np.full(s.n, v, np.float32); s.h, s.R, s.S, s.E, s.T, s.low = f(0), f(.55), f(.18), f(0), f(1), f(0); s.D = np.zeros((s.n, 3), np.float32)

    def add(s, what, t, i=None):
        """More of one pigment."""
        if i is None: s.D += what * np.asarray(t, np.float32)[:, None]
        else: s.D[i] += what * np.asarray(t, np.float32)[:, None]

    def to(s, col, t, i=None):
        """Towards a colour."""
        d = den(col) if isinstance(col, str) else col; t = np.broadcast_to(np.asarray(t, np.float32), (s.n if i is None else len(i),))[:, None]
        if i is None: s.D += (d - s.D) * t
        else: q = s.D[i]; s.D[i] = q + (d - q) * t

    def scatter(s, i, step, seed, share=None):
        """Points on the skin about step apart and never much closer, like pores: neither a grid nor pure chance. share thins them out."""
        r = np.random.default_rng(seed); k = 1.75 * s.mpp ** 2 / step ** 2 * (1 if share is None else np.clip(share, 0, 1)); j = i[r.random(len(i)) < k]; j = r.permutation(j)
        if len(j) < 2: return s.P[j]
        Q = s.P[j] + r.uniform(-.5, .5, (len(j), 3)).astype(np.float32) * s.mpp; a = cKDTree(Q).query_pairs(step * .62, output_type="ndarray"); ok = np.ones(len(j), bool); ok[a.max(1)] = False; return Q[ok]

    def strokes(s, i, curves, reach):
        """Many fine curves at once. curves: (points, width, strength). Returns for the points i: distance to the nearest curve (9 = none near), its width there, its strength there,
        the length along it and its number. A curve starts and ends thin."""
        o = [np.full(len(i), v, np.float32) for v in (9., 1e-4, 0., 0.)]; n = np.zeros(len(i), int)
        if not curves: return (*o, n)
        A = []
        for k, (q, w, a) in enumerate(curves): l = np.append(0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))); u = l / max(l[-1], 1e-9); e = np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1) ** .55; A.append(np.column_stack([q, w * (.45 + .55 * e), a * e, l, np.full(len(q), k)]))
        A = np.concatenate(A); d, j = cKDTree(A[:, :3]).query(s.P[i], distance_upper_bound=reach, workers=4); g = np.isfinite(d); j = j[g]; o[0][g] = d[g]
        for c in (1, 2, 3): o[c][g] = A[j, 2 + c]
        n[g] = A[j, 6].astype(int); return (*o, n)

    def groove(s, i, d, w, a, lip=.30, valley=0.):
        """A line pressed into the skin with a soft raised edge on both sides. Lines finer than a pixel get wider and shallower. valley: the soft wide fold round the line."""
        k = np.maximum(w, .62 * s.mpp); a = 1.9 * a; b = a * w / k; m = np.exp(-(d / k) ** 2); s.h[i] += b * (lip * np.exp(-((d - 2.3 * k) / (1.3 * k)) ** 2) - m)
        if valley: s.h[i] += valley * a * (.35 * np.exp(-((d - 10 * w) / (4.5 * w)) ** 2) - np.exp(-(d / (4.6 * w)) ** 2))
        return m * np.minimum(1, b / 2.2e-4)

    def done(s):
        """Everything onto the sheet."""
        p, S, b = s.p, s.p.sh, s.p.b; I = np.full(s.co.shape, -1, np.int32); I[s.co] = np.arange(s.n); g = p.m & ~s.co
        if g.any(): e = edt(~s.co, return_distances=False, return_indices=True); I[g] = I[e[0][g], e[1][g]]
        j = I[p.m]; c = srgb(np.exp(-s.D)); c = np.clip(c, LOW + (hx("#0c0a0a") - LOW) * s.low[:, None], HIGH)
        for A, v in ((S.C, c), (S.H, s.h), (S.R, np.clip(s.R, .16, 1)), (S.D, np.clip(s.T, 0, 1)), (S.S, np.clip(s.S, 0, 1)), (S.E, np.clip(s.E, 0, 1))): A[b][p.m] = v[j]
        S.M[b][p.m] = 0
        if np.ndim(getattr(s, "ear", 0)):  # third channel of the extra map: on the head the ears, through which the preview's light would shine far too orange, on the arm the violet light in the holes
            if not hasattr(S, "K"): S.K = np.zeros_like(S.E)
            S.K[b][p.m] = np.clip(s.ear, 0, 1)[j]


def path(q, step=.00018):
    """A smooth curve through a few points, with a point every step."""
    q = np.asarray(q, float); c = spline(q, 40) if len(q) > 2 else np.linspace(q[0], q[-1], 40); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))); t = np.linspace(0, l[-1], max(4, int(l[-1] / step))); return np.stack([np.interp(t, l, c[:, k]) for k in range(c.shape[1])], 1)


class Front:
    """The face seen from the front: drops (x, z) onto the skin."""
    def __init__(s, P, N, g=.0005):
        m = (N[:, 1] < -.05) & (P[:, 1] < -.015) & (P[:, 2] > 1.48); P = P[m]; s.g = g; s.o = np.array([-.09, 1.48]); i = ((P[:, [0, 2]] - s.o) / g).astype(int); s.Y = np.full((361, 760), 9., np.float32); ok = (i >= 0).all(1) & (i[:, 0] < 361) & (i[:, 1] < 760); np.minimum.at(s.Y, (i[ok, 0], i[ok, 1]), P[ok, 1]); e = edt(s.Y > 8, return_distances=False, return_indices=True); s.Y = s.Y[e[0], e[1]]
    def __call__(s, q): q = np.asarray(q, float); i = np.clip(((q - s.o) / s.g).astype(int), 0, [360, 759]); return np.column_stack([q[:, 0], s.Y[i[:, 0], i[:, 1]], q[:, 1]])


def dropper(P):
    """Moves the points of a curve onto the skin and evens them out, so that it stays a curve where the skin is steep."""
    P = P[::3]; t = cKDTree(P); return lambda q: gaussian_filter1d(P[t.query(np.asarray(q, float), workers=4)[1]], 3., axis=0, mode="nearest")


# ------------------------------------------------------------------------------------------------ the face
# Where the shape already has a fold, the paint gives it the sharp bottom that no sculpting brush leaves. (x, z), seen from the front.
BROWLINES = ([(-.044, 1.7917), (-.034, 1.7921), (-.021, 1.7915), (-.006, 1.7919), (.001, 1.7908), (.010, 1.7895), (.021, 1.7896), (.031, 1.7899)], [(-.045, 1.8008), (-.035, 1.8021), (-.024, 1.8031), (-.012, 1.8018), (-.004, 1.8004), (.006, 1.7996), (.016, 1.7984), (.025, 1.7974), (.034, 1.7977)], [(-.042, 1.8139), (-.034, 1.8143), (-.022, 1.8129), (-.007, 1.8127), (.002, 1.8108), (.011, 1.8086), (.022, 1.8086), (.032, 1.8084)])
FROWN = ([(-.0056, 1.7806), (-.0070, 1.7770), (-.0075, 1.7732), (-.0067, 1.7692), (-.0056, 1.7645)], [(.0076, 1.7772), (.0087, 1.7742), (.0088, 1.7700), (.0084, 1.7660), (.0075, 1.7628)], [(-.0070, 1.7594), (-.0034, 1.7573), (.0008, 1.7571)], [(.0020, 1.7534), (.0052, 1.7543), (.0080, 1.7563)])
CROW_R = ([(-.0485, 1.7540), (-.0525, 1.7562), (-.0600, 1.7598)], [(-.0480, 1.7503), (-.0540, 1.7507), (-.0615, 1.7512)], [(-.0478, 1.7461), (-.0520, 1.7444), (-.0590, 1.7408)], [(-.0472, 1.7420), (-.0505, 1.7388), (-.0542, 1.7345)])
CROW_L = ([(.0492, 1.7558), (.0540, 1.7578), (.0600, 1.7592)], [(.0487, 1.7505), (.0550, 1.7505), (.0620, 1.7512)], [(.0480, 1.7462), (.0535, 1.7437), (.0595, 1.7407)], [(.0470, 1.7425), (.0510, 1.7389), (.0553, 1.7345)], [(.0500, 1.7535), (.0550, 1.7541), (.0610, 1.7555)], [(.0490, 1.7484), (.0545, 1.7470), (.0605, 1.7452)])
BAG_R = [(-.0475, 1.7392), (-.0435, 1.7345), (-.0385, 1.7308), (-.0335, 1.7285), (-.0300, 1.7283), (-.0255, 1.7303), (-.0210, 1.7345), (-.0180, 1.7390)]
BAG_L = [(.0195, 1.7385), (.0220, 1.7330), (.0260, 1.7295), (.0305, 1.7283), (.0350, 1.7295), (.0400, 1.7330), (.0445, 1.7370), (.0470, 1.7400)]
FOLD_R = [(-.0475, 1.7570), (-.0445, 1.7610), (-.0400, 1.7635), (-.0350, 1.7644), (-.0300, 1.7643), (-.0250, 1.7630), (-.0205, 1.7610)]
FOLD_L = [(.0200, 1.7605), (.0240, 1.7630), (.0290, 1.7648), (.0330, 1.7651), (.0375, 1.7643), (.0425, 1.7618), (.0465, 1.7580)]
NOSELIP_R = [(-.0205, 1.7135), (-.0240, 1.7085), (-.0275, 1.7025), (-.0312, 1.6955), (-.0340, 1.6880), (-.0346, 1.6800), (-.0340, 1.6720)]
NOSELIP_L = [(.0205, 1.7145), (.0245, 1.7080), (.0285, 1.7010), (.0318, 1.6945), (.0338, 1.6875), (.0346, 1.6800), (.0340, 1.6705), (.0332, 1.6640)]
SAD_R = [(-.0262, 1.6790), (-.0290, 1.6725), (-.0282, 1.6640), (-.0262, 1.6560), (-.0230, 1.6500)]
SAD_L = [(.0250, 1.6765), (.0280, 1.6720), (.0287, 1.6650), (.0275, 1.6580)]
CHEEK_R, CHEEK_L = [(-.0525, 1.7260), (-.0550, 1.7190), (-.0565, 1.7105)], [(.0535, 1.7240), (.0555, 1.7190), (.0565, 1.7140)]
LIPUP = ([-.0245, -.0180, -.0110, -.0052, -.0004, .0046, .0110, .0180, .0245], [1.6803, 1.6829, 1.6848, 1.6859, 1.6847, 1.6857, 1.6843, 1.6821, 1.6786])
LIPLOW = ([-.0245, -.0180, -.0100, .0000, .0100, .0180, .0245], [1.6797, 1.6754, 1.6726, 1.6717, 1.6722, 1.6748, 1.6772])
MOUTH = ([-.0250, -.0200, -.0120, .0000, .0120, .0200, .0250], [1.6803, 1.6788, 1.6794, 1.6793, 1.6790, 1.6782, 1.6775])
EYES = {-1: np.array([-.032, -.1219, 1.7486]), 1: np.array([.032, -.1219, 1.7486])}
# colour, middle, reach, strength. Left and right are given one by one, because no face is even.
PATCHES = (
    ("#bca48a", (.003, -.145, 1.808), (.052, .06, .027), .85),    # forehead: thin skin over bone, little blood, so the yellow shows
    ("#a89485", (-.064, -.080, 1.785), (.016, .032, .026), .70), ("#ab9687", (.064, -.080, 1.787), (.016, .032, .026), .60),  # temples: thin, the vein lies near
    ("#af8674", (-.053, -.103, 1.734), (.019, .032, .014), .74), ("#ae8272", (.053, -.102, 1.736), (.021, .032, .016), .76),  # cheek bones stand in the wind
    ("#b18b7a", (-.033, -.135, 1.717), (.018, .034, .018), .66), ("#b08a7a", (.035, -.135, 1.716), (.020, .036, .020), .66),  # inner cheeks: broken veins
    ("#b39a80", (-.052, -.085, 1.695), (.017, .045, .019), .66), ("#b1977e", (.051, -.085, 1.693), (.017, .045, .019), .66),  # hollow cheeks: no fat, no blood
    ("#b89d82", (.000, -.145, 1.689), (.024, .030, .010), .62), ("#b4977f", (.001, -.145, 1.667), (.026, .030, .010), .58),   # round the mouth thin and yellowish
    ("#b18570", (-.0315, -.130, 1.689), (.0065, .030, .015), .42), ("#b0846f", (.0320, -.130, 1.687), (.0065, .030, .015), .42),   # a little rose in the folds beside it
    ("#b58f78", (.001, -.140, 1.648), (.016, .030, .011), .66), ("#b59a81", (-.036, -.105, 1.650), (.020, .040, .016), .55), ("#b4987f", (.037, -.105, 1.649), (.020, .040, .016), .55),   # chin and jaw
    ("#b39483", (.004, -.155, 1.731), (.011, .032, .024), .50),   # ridge of the nose
    ("#ad8476", (.006, -.168, 1.7125), (.013, .019, .0105), .62), ("#a57060", (-.0095, -.148, 1.7105), (.0055, .014, .0060), .66), ("#a66e5e", (.0175, -.148, 1.7100), (.0055, .014, .0065), .72),  # tip and wings: cold air
    ("#83655c", (-.0325, -.122, 1.7535), (.021, .030, .0130), .78), ("#8b6c62", (.0325, -.122, 1.7540), (.021, .030, .0125), .70),  # sockets: brown and violet. The right one, whose lid hangs, is the darker
    ("#705253", (-.0172, -.130, 1.7440), (.0062, .020, .0080), .78), ("#785954", (.0182, -.130, 1.7435), (.0057, .020, .0074), .70),  # inner corners, where a night without sleep shows first
    ("#84696b", (-.0325, -.125, 1.7365), (.0145, .025, .0064), .76), ("#8b6f70", (.0330, -.125, 1.7360), (.0145, .025, .0060), .68))  # bags: blue veins under crepe
RED = ("#af8674", "#ae8272", "#b18b7a", "#b08a7a", "#b39483", "#ad8476")  # what the wind has done
SHINE = ((.385, (.003, -.145, 1.806), (.046, .06, .024), .9), (.365, (.004, -.160, 1.724), (.011, .035, .024), .95), (.45, (-.032, -.13, 1.757), (.016, .03, .007), .9), (.46, (.032, -.13, 1.757), (.016, .03, .007), .9), (.44, (-.032, -.13, 1.737), (.015, .03, .006), .7), (.45, (.032, -.13, 1.737), (.015, .03, .006), .7), (.42, (.000, -.145, 1.650), (.012, .03, .010), .7),
         (.49, (-.048, -.115, 1.733), (.014, .03, .008), .6), (.48, (.049, -.115, 1.734), (.014, .03, .008), .6), (.58, (-.052, -.10, 1.750), (.009, .03, .012), .8), (.58, (.053, -.10, 1.750), (.010, .03, .012), .8))  # fat skin shines: forehead, nose, lids, chin; a little on the cheek bones; the crow's feet are dry
SPOTS = (((-.0600, -.088, 1.7730), .0034, .55), ((-.0545, -.100, 1.7405), .0021, .42), ((.0390, -.128, 1.8040), .0025, .45), ((.0628, -.078, 1.7805), .0029, .50), ((.0455, -.118, 1.7165), .0016, .38), ((-.0445, -.118, 1.7990), .0016, .32), ((.0520, -.070, 1.6690), .0019, .34), ((-.0075, -.155, 1.7265), .0011, .40), ((.0570, -.098, 1.7300), .0013, .45), ((-.0565, -.068, 1.6930), .0014, .35))  # sun, forty years of ferry decks


def walks(starts, seed, step=.00035):
    """Broken veins: thin threads that wander and fork. starts: (x, z, direction in degrees, how many, how long)."""
    r = np.random.default_rng(seed); o = []
    for x, z, a, n, L in starts:
        for _ in range(n):
            todo = [(np.array([x, z]) + r.normal(0, .0035, 2) * [1, .8], np.radians(a + r.normal(0, 38)), L * r.uniform(.5, 1.4), 1.0)]
            while todo:
                q, d, l, w = todo.pop(); P = [q]; m = max(5, int(l / step)); turn = r.normal(0, .06)
                for k in range(m):
                    turn = .82 * turn + r.normal(0, .075); d += turn; q = q + step * np.array([np.cos(d), np.sin(d)]); P.append(q)
                    if r.random() < .035 and w > .5: todo.append((q, d + r.choice([-1, 1]) * r.uniform(.5, 1.1), l * (1 - k / m) * r.uniform(.4, .9), w * .7))
                o.append((np.array(P), w))
    return o


def hairline(P):
    """How much hair grows here, the same line the hair stands on, and how much of it is grey."""
    q = P - joints()["Head"].astype(np.float32); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; front = .112 - .20 * np.maximum(.030 - np.abs(x - .045), 0)
    line = np.where(y < -.0800, front, np.interp(y, (-.0800, -.0740, -.0660, -.0580, -.0500, -.0430, -.0390, -.0350, -.0300, -.0170, -.0040, .0080, .0200, .0400, .0600), (.112, .106, .092, .077, .061, .047, .043, .047, .060, .067, .062, .040, .006, -.022, -.034))) + np.where(q[:, 0] > 0, .003, 0) * ss(-.060, -.050, y)  # down in front of the ear, over it at a finger's breadth, behind it to the nape
    e = np.hypot((y + .0165) / .0165, (z - .036) / .025); ring = np.where(x > .050, ss(1.02, 1.40, e), 1); burn = ss(-.056, -.050, y) * ss(-.028, -.034, y) * ss(.085, .060, z)
    return z - line, y < -.108, np.exp(-((y + .046) / .020) ** 2) * ss(.118, .100, z) * ss(.040, .052, x) * np.where(q[:, 0] < 0, 1, .60), ring * (1 - .45 * burn)


class Head:
    """What is known about the head before the first stroke: the curves, dropped onto the skin once, so that every piece of the layout gets the same lines."""
    def __init__(s, b, inside):
        s.F = F = Front(b.P, b.N); r = np.random.default_rng(1912); s.sock = {k: cKDTree(inside[k][::2]) for k in inside}; drop = dropper(b.P[(b.P[:, 2] > 1.53) & (b.P[:, 1] < .02)]); c = lambda q: drop(F(path(q))); s.sharp, s.pale, s.fine, s.soft, s.brow = [], [], [], [], []
        def cut(q, w, a, to, gaps=.25, long=(.22, .55)):
            """One long line, drawn as several strokes that do not quite meet. Lines on a face are never one piece."""
            C = c(q); n = len(C); k = 0
            while k < n - 25: m = int(r.uniform(*long) * n) + 25; to.append((C[k:min(k + m, n)], w * r.uniform(.8, 1.2), a * r.uniform(.7, 1.15))); k += int(m * r.uniform(1 - gaps * .4, 1 + gaps * .4))
        for q, a, x0, x1 in zip(BROWLINES, (.00009, .00013, .00010), (-.010, .013, -.020), (-.016, .003, -.026)): cut([p for p in q if p[0] < x0], .00046, a * .22, s.sharp, .1, (.55, 1.)); cut([p for p in q if p[0] > x1], .00050, a * .38, s.sharp, .1, (.55, 1.)); s.brow.append((c(q), .00135, a * .95))  # she lifts the left brow. Long shallow furrows from one side to the other; the lines at their bottom hardly show
        cut(FROWN[0], .00026, .00009, s.sharp); cut(FROWN[1], .00032, .00015, s.sharp); cut(FROWN[2], .00026, .00006, s.sharp); cut(FROWN[3], .00024, .00004, s.sharp)
        for q in CROW_R: cut(q, .00024, .00009, s.pale)
        for q in CROW_L: cut(q, .00022, .00008, s.pale)
        for q, a in ((BAG_R, .00007), (BAG_L, .00006), (FOLD_R, .00007), (FOLD_L, .00006), (CHEEK_R, .00004), (CHEEK_L, .00004)): cut(q, .00026, a, s.sharp)
        for q, w, a in ((NOSELIP_R, .00080, .00008), (NOSELIP_L, .00085, .00009), (SAD_R, .00055, .00005), (SAD_L, .00060, .00006)): cut(q, w, a, s.soft, .05, (.9, 1.0))  # the folds beside the mouth are folds: one soft furrow each, not a crack
        s.slit = {}
        for k, E in EYES.items():  # the lids end in a roll 3 mm thick; what counts is the line where it turns away from us
            g = (np.abs(b.P[:, 0] - E[0]) < .0150) & (np.abs(b.P[:, 2] - E[2]) < .0110) & (b.P[:, 1] < -.105) & (b.N[:, 1] < -.20); q, n = b.P[g], b.N[g]; j = ((q[:, 0] - E[0]) / .0005 + 30.5).astype(int); o = []
            for up in (1, -1): z = np.full(61, 9.); w = ((q[:, 2] - E[2]) * up > -.0015) & (n[:, 2] * up < .15); np.minimum.at(z, j[w], q[w, 2] * up); ok = z < 8; o.append(gaussian_filter1d(np.interp(np.arange(61), np.nonzero(ok)[0], z[ok] * up), 1.5))
            s.slit[k] = (np.arange(-30, 31) * .0005, *o)
        # thinner companions: a fold that is used for thirty years brings a second one along
        for q, dx, dz, w, a in ((BAG_R, .0006, .0026, .00018, .00006), (BAG_R, .0008, .0050, .00015, .00004), (BAG_L, -.0004, .0024, .00018, .00005), (BAG_L, -.0006, .0046, .00015, .00004), (BAG_R, -.0008, -.0034, .00020, .00005), (BAG_L, .0008, -.0032, .00020, .00004), (NOSELIP_L[2:], .0036, -.0012, .00024, .00003), (SAD_R[1:4], -.0031, .0016, .00020, .00002), (CHEEK_R, .0042, -.0060, .00020, .00005), (CHEEK_L, -.0040, -.0070, .00020, .00006), (FROWN[1][1:], .0030, -.0010, .00018, .00005)): cut([(x + dx + r.normal(0, .0003), z + dz + r.normal(0, .0003)) for x, z in q], w, a, s.sharp, .9)
        # finer lines between the big ones: forehead, between the brows, beside the eyes, over and under the lips
        for _ in range(26): x0 = r.uniform(-.046, .020); L = r.uniform(.010, .026); z0 = r.uniform(1.784, 1.822); s.fine.append((c([(x0 + L * u, z0 - .0045 * ss(-.012, .014, x0 + L * u) + .0012 * np.sin(5 * u + x0 * 300) + .0006 * r.normal()) for u in np.linspace(0, 1, 5)]), r.uniform(.00012, .0002), r.uniform(.00002, .00005)))
        for _ in range(9): x0 = r.normal(.001, .005); z0 = r.uniform(1.763, 1.776); s.fine.append((c([(x0, z0), (x0 + r.normal(0, .0007), z0 + .003), (x0 + r.normal(0, .001), z0 + r.uniform(.005, .009))]), .00015, r.uniform(.00002, .00005)))
        for sg, n in ((-1, 15), (1, 19)):
            for _ in range(n): a = r.uniform(-62, 40); R0, R1 = r.uniform(.0165, .021), r.uniform(.024, .034); s.fine.append((c([(sg * .032 + sg * q * np.cos(np.radians(a + 9 * (k - 1) * .5)), 1.7492 + q * np.sin(np.radians(a + 9 * (k - 1) * .5))) for k, q in enumerate(np.linspace(R0, R1, 4))]), r.uniform(.00012, .0002), r.uniform(.00002, .00005)))
        for x0, L, w_, a_ in ((-.0190, .0052, .00060, .000030), (-.0142, .0098, .00085, .000055), (-.0098, .0064, .00055, .000034), (-.0052, .0040, .00050, .000022), (.0061, .0072, .00070, .000040), (.0118, .0045, .00055, .000026), (.0171, .0088, .00080, .000048)): z0 = np.interp(x0, *LIPUP); s.soft.append((c([(x0 * .99, z0 - .0012), (x0 * 1.04 + r.normal(0, .0004), z0 + L * .45), (x0 * 1.10 + r.normal(0, .0007), z0 + L)]), w_, a_))  # from pursing the lips: they start on the lip and fade out above it
        for _ in range(16): x0 = r.uniform(-.021, .021); L = r.uniform(.002, .005); z0 = np.interp(x0, *LIPLOW) + r.uniform(-.0004, .0006); s.fine.append((c([(x0, z0), (x0 * 1.03, z0 - L * .5), (x0 * 1.05, z0 - L)]), r.uniform(.00015, .00024), r.uniform(.00003, .00007)))
        for q, dx in ((NOSELIP_R, -1), (NOSELIP_L, 1)):  # short lines that run into the fold beside the mouth
            for _ in range(3): p = np.array(q[r.integers(1, len(q))]) + r.normal(0, .0012, 2); s.fine.append((c([p, p + [dx * .003, .0016], p + [dx * r.uniform(.005, .009), r.uniform(.002, .005)]]), .00016, r.uniform(.00002, .00005)))
        for x0, x1, z0, z1, a, w in ((-.049, .021, 1.6035, 1.5985, .00010, .00070), (-.012, .050, 1.5845, 1.5800, .00009, .00066), (-.043, -.004, 1.5700, 1.5672, .00006, .00050), (.012, .040, 1.6120, 1.6098, .00004, .0003), (-.046, -.020, 1.5905, 1.5885, .00004, .0003), (.020, .047, 1.5610, 1.5635, .00004, .0003)):  # the lines of a thin throat: none runs all the way round, each fades out before the next begins
            x = np.linspace(x0, x1, 8); cut(list(zip(x, np.linspace(z0, z1, 8) + 3.3 * (x ** 2 - (.5 * (x0 + x1)) ** 2) + r.normal(0, .0009, 8))), w, a, s.sharp, .5, (.35, .8))
        # broken veins: most beside the wings of the nose, fewer out on the cheek bones
        s.veins = [(drop(F(q)), .00011 * w + .00002, .75 * w) for q, w in walks(((-.0150, 1.7125, 165, 13, .0055), (.0225, 1.7130, 15, 15, .0060), (-.0350, 1.7210, 170, 9, .0060), (.0390, 1.7205, 10, 12, .0065), (-.0060, 1.7180, 100, 3, .0040), (.0130, 1.7175, 80, 4, .0040), (.0050, 1.7090, 90, 4, .0030), (-.0480, 1.7330, 160, 5, .0050), (.0500, 1.7350, 20, 7, .0055), (.0030, 1.6520, 90, 3, .0030)), 7)]
        tv = lambda q: drop(path(q)); s.temple = [(tv(q), w, a) for q, w, a in (([(-.0545, -.107, 1.7705), (-.0605, -.095, 1.7770), (-.0625, -.090, 1.7850), (-.0655, -.079, 1.7905), (-.0650, -.078, 1.8010)], .0013, 1.0), ([(-.0625, -.090, 1.7850), (-.0600, -.098, 1.7930), (-.0560, -.104, 1.8030)], .0010, .7), ([(.0580, -.101, 1.7730), (.0640, -.086, 1.7820), (.0625, -.090, 1.7925), (.0600, -.093, 1.8040)], .0012, .75), ([(-.0640, -.070, 1.7560), (-.0660, -.066, 1.7660), (-.0645, -.080, 1.7760)], .0009, .5))]
        s.neckv = [(tv(q), w, a) for q, w, a in (([(-.047, -.014, 1.660), (-.045, -.022, 1.630), (-.046, -.020, 1.600), (-.050, -.018, 1.570), (-.056, -.018, 1.548)], .0024, .8), ([(.045, -.018, 1.650), (.046, -.022, 1.615), (.049, -.020, 1.585), (.052, -.018, 1.555)], .0022, .55))]
        s.scar = F(path([(-.0085, 1.7462), (-.0035, 1.7440), (.0025, 1.7418), (.0085, 1.7402), (.0125, 1.7378)])); s.split = F(path([(.0062, 1.6779), (.0067, 1.6758), (.0064, 1.6738)]))
        s.dots = [np.array(v) for v in ((-.036, 1.6630), (.0215, 1.6605))]


def ground(b):
    """The skin every part starts from, the same for head and arms, so that nothing shows where two pieces of the layout meet: weathered above the collar, white where cloth has
    covered it for a lifetime. Returns the slow noises that the rest is hung on and how strongly the blood shows."""
    P = b.P; n = noise(P, .085, 401), noise(P, .032, 402), noise(P, .013, 403, "rough"), noise(P, .0050, 404, "rough"); b.D[:] = den("#b29682"); body = ss(1.545, 1.500, P[:, 2] - .6 * np.maximum(np.abs(P[:, 0]) - .05, 0)); b.to("#b8a18d", .8 * body); b.R[:] = .52 + .06 * body; b.T[:] = np.clip(.50 + .18 * n[1] + .07 * n[2], .15, 1); return n, body, 1 - .65 * body


def lift(D, up=.17, less=.12):
    """Living skin one step lighter and less orange, with everything that is painted on it: after the arm her face has to be the lightest thing on the figure."""
    m = D.mean(1, keepdims=True); return (m + (D - m) * (1 - less) - up).astype(np.float32)


def blood(b, n, mot):
    """Blood is never even: big slow clouds, blotches, and a fine net that opens and closes. It adds more than it takes, or pale patches turn green."""
    P = b.P; v = .040 * n[0] + .048 * n[1] + .034 * n[2] + .022 * n[3]; b.add(BLOOD, mot * np.where(v < 0, .45 * v, v)); b.add(BROWN, .040 * noise(P, .060, 407) + .035 * noise(P, .008, 408, "rough")); b.add(YEL, .06 * noise(P, .045, 409)); b.add(VEIN, .028 * np.clip(noise(P, .024, 410), 0, 3) * (.4 + mot * .5)); b.R += .020 * n[1] + .025 * n[2] + .012 * n[3]; deep = ss(.80, .30, b.ao); b.add(BROWN, .22 * deep); b.add(BLOOD, .16 * deep)


def face(b, H):
    """Skin of the head, neck and what the open collar shows. Works on every piece of the head, because everything is measured in space."""
    P, N = b.P, b.N; x, y, z = P.T; (n1, n2, n3, n4), body, mot = ground(b); W = np.stack([n2, noise(P, .05, 405), noise(P, .05, 406)], 1) * .0022
    if np.ndim(b.ear) == 0: b.ear = ss(.0010, .0040, np.abs(x) - .0600 - .278 * (z - 1.70)) * ss(-.076, -.068, y) * ss(-.010, -.022, y) * ss(1.690, 1.697, z) * ss(1.758, 1.753, z)  # what stands off the side of the head
    V = blob(P, (0, -.085, 1.515), (.040, .09, .050)) * ss(.2, -.5, N[:, 1]); b.to("#ab8771", .75 * V)
    neck = ss(1.655, 1.625, z + .25 * (y + .10)) * (1 - body); b.to("#b29a86", .6 * neck); side = neck * ss(.022, .050, np.abs(x)) * ss(.35, -.35, N[:, 1]); side *= ss(1.535, 1.560, z); b.to("#a9836f", .45 * side * np.clip(.75 + .30 * n2, 0, 1)); mot += .35 * side; b.R += .08 * neck  # the sides of the neck redden in the sun, the shadow of the chin keeps its own skin white
    f = np.nonzero((z > 1.615) & (y < .035))[0]; Q = P[f] + W[f]
    spo = np.clip(.82 + .30 * soft(P[f], .0125, 411) + .30 * noise(P[f], .0060, 412, "rough"), .15, 1.15)  # the red runs out in spots, never in a line
    for col, c, r, k in PATCHES: b.to(col, np.clip(k * blob(Q, c, r) * (spo if col in RED else 1), 0, 1), f)
    b.to("#ab8b7e", .70 * b.ear); mot = mot * (1 - .5 * b.ear)
    for v, c, r, k in SHINE: t = k * blob(Q, c, r); b.R[f] += (v - b.R[f]) * t
    ck = blob(Q, (-.043, -.12, 1.724), (.020, .035, .020)) + blob(Q, (.045, -.12, 1.724), (.021, .035, .020)); nose = blob(Q, (.004, -.158, 1.722), (.013, .030, .021)); chin = blob(Q, (.001, -.14, 1.650), (.017, .03, .012)); fore = ss(1.772, 1.785, z[f]); mot[f] += .65 * ck + .32 * nose - .35 * fore
    blood(b, (n1, n2, n3, n4), mot)
    Pf, xf, yf, zf, Nf = P[f], x[f], y[f], z[f], N[f]; front = ss(.15, -.25, Nf[:, 1]); sg = np.where(xf < 0, -1, 1)
    # ---- eyes
    lid = np.zeros(len(f), np.float32); crepe = lid.copy(); rim = lid.copy(); lash = lid.copy()
    for k, E in EYES.items():
        m = np.nonzero((np.abs(xf - E[0]) < .034) & (np.abs(zf - E[2]) < .034) & (yf < -.085))[0]
        if not len(m): continue
        dx, dz = (xf[m] - E[0]) * k, zf[m] - E[2]; rr = np.hypot(dx, dz * 1.12); th = np.arctan2(dz, dx); up = ss(0, .002, dz); fold = np.interp(xf[m], *np.array(FOLD_R if k < 0 else FOLD_L).T); lid[m] = np.maximum(lid[m], ss(.0165, .0135, rr) * up * ss(fold + .0004, fold - .0006, zf[m])); d = H.sock[k].query(Pf[m], distance_upper_bound=.007, workers=4)[0] if k in H.sock else np.full(len(m), 9.); d = np.minimum(d, 9.)
        under = ss(.0125, .0150, rr) * ss(.0300, .0215, rr) * ss(.0010, -.0040, dz) * ss(-.024, -.012, -np.abs(dx) + .002); crepe[m] = np.maximum(crepe[m], np.maximum(under, .8 * ss(.0105, .0125, rr) * ss(.0165, .0140, rr) * ss(0, -.003, dz)))
        X, zu, zl = H.slit[k]; eu, el = zf[m] - np.interp(xf[m] - E[0], X, zu), np.interp(xf[m] - E[0], X, zl) - zf[m]; wid = ss(.0118, .0098, np.abs(xf[m] - E[0])); Ny = Nf[m, 1]; near = d < .0062; rim[m] = np.maximum(rim[m], ss(-.45, -.15, Ny) * near)
        root = np.clip(.55 + .55 * noise(np.stack([xf[m], 0 * xf[m] + .1 * k, .06 * zf[m]], 1).astype(np.float32), .0095, 420 + k, "spot"), 0, 1); q = np.maximum(ss(-.0012, -.0004, eu) * ss(.0011, .0004, eu) * .90, ss(.0021, .0008, eu) * ss(-.0002, .0003, eu) * .55 * root) * (np.abs(eu) < .004) * (dz > -.003); q = np.maximum(q, (ss(-.0005, .0001, el) * ss(.0008, .0003, el) * .42 + ss(.0016, .0006, el) * ss(0, .0004, el) * .30 * root) * (np.abs(el) < .004) * (dz < .002)); lash[m] = np.maximum(lash[m], q * wid * near * ss(-.0110, -.0070, dx))  # a dark line where the lashes stand, thinner towards the nose
        # crepe: lines that follow the eye, crossed by others that slant to the cheek; thin skin with nothing below it
        U = np.stack([th * .020 * .24, rr, np.full(len(m), .5 * k)], 1).astype(np.float32); U2 = np.stack([(th * .020 + rr * 1.1) * .30, (rr - th * .020 * .8), np.full(len(m), .5 * k + .2)], 1).astype(np.float32); l1, l2 = lines(U, .00105, 421, .42), lines(U2, .0013, 422, .40); t = crepe[m]; fd = np.exp(-((zf[m] - fold - .0004) / np.where(zf[m] > fold, .0024, .0016)) ** 2) * up * ss(.0190, .0140, np.abs(dx)); b.add(BROWN, .50 * fd, f[m]); b.add(BLOOD, .14 * fd, f[m]); b.h[f[m]] -= .00008 * fd + t * (.000075 * l1 + .000050 * l2) + .000022 * lid[m] * lines(U2, .0011, 423, .40); b.add(BROWN, .11 * t * l1 + .05 * t * l2, f[m])
    b.to("#9d7a6d", .55 * lid, f); b.add(BROWN, .06 * lid * noise(Pf, .009, 425), f); b.add(VEIN, .05 * lid * np.clip(noise(Pf, .010, 424) + .4, 0, 2), f); b.to("#a2695f", .62 * rim * np.clip(.85 + .25 * noise(Pf, .006, 426), 0, 1), f); b.to("#1f1815", .92 * lash, f); b.low[f] = np.maximum(b.low[f], lash); b.R[f] -= .16 * rim; b.S[f] = np.maximum(b.S[f], np.maximum(.55 * lid, .45 * crepe * .6)); b.S[f] = np.maximum(b.S[f], .5 * rim)
    b.R[f] += (.78 - b.R[f]) * ss(.80, .50, b.nz[f]) * ss(.036, .026, np.abs(xf - sg * .032)) * ss(.018, .010, np.abs(zf - 1.760))  # the light mesh cuts the corner in the fold of the lid; a shine there would show it
    # ---- mouth: thin lips with a border that has blurred, dry, cracked across, one split that keeps opening
    up, lo, mo = (np.interp(xf, *v).astype(np.float32) for v in (LIPUP, LIPLOW, MOUTH)); wob = .00022 * soft(Pf, .0050, 430); dl = np.minimum(up - zf, zf - lo) + wob; lip = ss(-.0010, .0015 + .0006 * noise(Pf, .014, 436), dl) * (np.abs(xf) < .0250) * ss(-.120, -.126, yf); upper = zf > mo; crack = lines(np.stack([xf * 1.0, (zf - mo) * .16, upper * .3], 1).astype(np.float32), .00095, 431, .42) * (.45 + .55 * ss(-1, 1, noise(Pf, .010, 432))); fl = ss(.5, 1.5, noise(Pf, .0065, 433, "rough") + .6 * noise(Pf, .016, 434)) * lip
    b.to("#935f53", (.60 + .08 * noise(Pf, .012, 437)) * lip * (1 - .12 * upper), f); b.add(VEIN, .07 * lip * upper, f); b.add(BLOOD, .10 * lip * noise(Pf, .008, 435), f); b.add(BROWN, .22 * lip * crack * ss(-.0002, .0014, dl), f); b.to("#ab8a7a", .32 * fl, f); wet = lip * ss(.0016, .0003, np.abs(zf - mo)); b.to("#7f4c46", .5 * wet, f); b.h[f] += lip * ss(-.0004, .0014, dl) * (-.000070 * crack + .000035 * fl); b.R[f] += (.47 + .12 * fl - .13 * wet - b.R[f]) * lip; b.S[f] = np.maximum(b.S[f], .40 * lip)
    bord = np.exp(-(dl / .0007) ** 2) * (np.abs(xf) < .024) * ss(-.120, -.126, yf); b.add(BLOOD, -.06 * bord, f); b.h[f] += .00005 * bord
    cor = np.exp(-(np.hypot(xf + .0250, zf - 1.6800) / .0028) ** 2) + np.exp(-(np.hypot(xf - .0247, zf - 1.6765) / .0030) ** 2); b.add(BLOOD, .28 * cor, f); b.add(BROWN, .20 * cor, f)  # the corners stay sore
    # ---- nostrils: dark, and red where the light comes through the wing
    nos = np.maximum(blob(Pf, (-.0040, -.150, 1.7100), (.0060, .014, .0062)), blob(Pf, (.0112, -.150, 1.7095), (.0060, .014, .0062))); hole = ss(.25, .6, nos) * ss(.48, .20, b.ao[f]); b.to("#6a3a30", .75 * ss(.3, .7, nos) * ss(.85, .5, b.ao[f]), f); b.to("#120b0a", .93 * hole, f); b.low[f] = np.maximum(b.low[f], hole); b.S[f] = np.maximum(b.S[f], .55 * np.minimum(1, blob(Pf, (-.0095, -.148, 1.7105), (.0055, .014, .0055)) + blob(Pf, (.0175, -.148, 1.7100), (.0055, .014, .0060))))
    # ---- lines
    skin = (1 - lid) * (1 - lip) * (1 - rim) * (1 - lash)
    d, w, a, _, _ = b.strokes(f, H.sharp, .0050); m = b.groove(f, d, w, a * .72, valley=3.4); v = np.exp(-(d / (4 * w)) ** 2) * np.minimum(1, a / 1e-4); b.add(BROWN, .20 * m + .06 * v, f); b.add(BLOOD, .06 * m + .05 * v, f); b.R[f] += .05 * m
    d, w, a, _, _ = b.strokes(f, H.pale, .0040); m = b.groove(f, d, w, a * .8, valley=2.6); b.to("#bda792", .28 * m, f)  # she squints into the wind: the sun never reached the bottom of these lines
    d, w, a, _, _ = b.strokes(f, H.fine, .0014); m = b.groove(f, d, w, a * (1 - lip)); b.add(BROWN, .34 * m, f); b.add(BLOOD, .13 * m, f)
    d, w, a, _, _ = b.strokes(f, H.soft, .0040); m = b.groove(f, d, w, a * (1 - .6 * lip), lip=.15, valley=2.2); b.add(BROWN, .30 * m, f); b.add(BLOOD, .16 * m, f)
    d, w, a, _, _ = b.strokes(f, H.brow, .0085); m = b.groove(f, d, w, a, lip=.40, valley=1.5); b.add(BROWN, .06 * m, f); b.add(BLOOD, .05 * m, f)  # the light draws these, not the paint
    # cheeks: a fine net, one set of lines runs with the smile, one across it
    u = .072 * np.arctan2(np.abs(xf), -(yf + .045)); s_ = sg * .3; wn = .0012 * n2[f]
    for deg, gap, k, sd in ((58, .0014, .000042, 441), (-24, .0017, .000034, 442)): c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); A = u * c - (zf - 1.7) * s; B = u * s + (zf - 1.7) * c + wn; l = lines(np.stack([A * .30, B, s_], 1).astype(np.float32), gap, sd, .42) * ss(-1.0, .8, n1[f] + .7 * n2[f]); b.h[f] -= k * l * skin * front * np.clip(.35 + ck, 0, 1.1); b.add(BROWN, .035 * l * skin * ck, f)
    b.h[f] += .000030 * chin * noise(Pf, .052, 443, "spot") * skin  # the chin puckers when she presses her lips together
    # ---- pores: points on the skin. Large and stretched downwards beside the nose, large and round on the tip, small on the forehead
    nl = nose + .8 * blob(Q, (.006, -.168, 1.712), (.012, .02, .010)); ic = np.clip(blob(Q, (-.028, -.14, 1.713), (.013, .035, .013)) + blob(Q, (.032, -.14, 1.712), (.014, .035, .014)), 0, 1); rest = np.clip(1 - nl - ic - fore, 0, 1) * front; q = []
    for reg, step, rad, dep, lng, sd in ((np.clip(nl * 1.3, 0, 1), .00078, .000265, .000170, 1.0, 451), (np.clip(ic * 1.2, 0, 1), .00098, .000290, .000160, 1.55, 452), (chin, .00115, .00024, .000075, 1.1, 453), (fore * front, .00088, .00018, .000062, 1.0, 454), (rest, .00125, .00021, .000070, 1.3, 455)):
        C = b.scatter(f, step, sd, reg * skin); r = np.random.default_rng(sd + 9); q.append(np.column_stack([C, rad * r.lognormal(0, .28, len(C)), dep * r.lognormal(0, .35, len(C)), np.full(len(C), lng)]))
    b.h[f] += (.000050 * noise(Pf, .0085, 481) + .000024 * noise(Pf, .0036, 482, "rough")) * skin * front * np.clip(.35 + .9 * nl + .5 * ic + .35 * fore + .4 * chin, 0, 1.3)  # skin of fifty-two years is not a balloon
    q = np.concatenate(q).astype(np.float32)
    if len(q):
        d, j = cKDTree(q[:, :3]).query(Pf, k=2, distance_upper_bound=.0011, workers=4); por = np.zeros(len(f), np.float32); dn = un(np.stack([.35 * sg, 0 * xf, -np.ones_like(xf)], 1))
        for c in (0, 1): g = np.isfinite(d[:, c]); o = Pf[g] - q[j[g, c], :3]; l = (o * dn[g]).sum(1); lg = q[j[g, c], 5]; e = np.sqrt(np.maximum((o * o).sum(1) - l * l * (1 - 1 / lg ** 2), 0)); rd = np.maximum(q[j[g, c], 3], .55 * b.mpp); t = np.exp(-(e / rd) ** 2) * (q[j[g, c], 3] / rd) ** 2; b.h[f[g]] -= t * q[j[g, c], 4]; por[g] = np.maximum(por[g], t * np.minimum(1, q[j[g, c], 4] / 9e-5))
        dots = .12 + .88 * ss(1.694, 1.708, zf); b.add(BLOOD, .16 * por * skin * dots, f); b.add(BROWN, .26 * por * skin * dots, f); b.R[f] += .07 * por  # below the nose the pores are only relief: coloured, they are a shaved beard
        lp = blob(Q, (.000, -.146, 1.6905), (.0235, .030, .0070)) * skin; l = lines(np.stack([xf + .0006 * n2[f], (zf - 1.69) * .13, 0 * xf], 1).astype(np.float32), .0023, 456, .26) * np.clip(.65 + .5 * noise(Pf, .009, 457), 0, 1); b.h[f] -= .000085 * l * lp; b.add(BROWN, .15 * l * lp, f); b.add(BLOOD, .08 * l * lp, f)  # fine upright lines over the lip
    # ---- veins, spots, scar
    d, w, a, _, _ = b.strokes(f, H.veins, .0008); k = np.maximum(w, .5 * b.mpp); m = np.exp(-(d / k) ** 2) * a * (w / k) * skin; b.add(BLOOD, 1.0 * m, f); b.add(VEIN, .16 * m, f)
    d, w, a, _, _ = b.strokes(f, H.temple, .006); m = np.exp(-(d / w) ** 2) * a; b.add(VEIN, .26 * m, f); b.h[f] += .00016 * m
    for c, r, k in SPOTS: q = np.linalg.norm(Pf - np.float32(c), axis=1); g = np.nonzero(q < r * 2.2)[0]; e = q[g] * (1 + .30 * noise(Pf[g], .007, 461) + .10 * noise(Pf[g], .002, 462)); m = k * ss(r * 1.1, r * .55, e) * (.8 + .2 * np.clip(noise(Pf[g], .003, 463, "rough"), -1, 1)); b.add(BROWN, 1.45 * m, f[g]); b.R[f[g]] += .06 * m
    sun = np.clip(fore * .8 + ck + nose * .8, 0, 1) * front * skin; C = b.scatter(f, .0046, 465, sun * .75)
    if len(C): r = np.random.default_rng(466); rd, k = r.uniform(.00030, .00085, len(C)), r.beta(1.3, 3, len(C)) * .62; d, j = cKDTree(C).query(Pf, distance_upper_bound=.002, workers=4); g = np.isfinite(d); m = np.zeros(len(f), np.float32); e = d[g] * (1 + .25 * n4[f[g]]); m[g] = ss(1.5, .4, e / rd[j[g]]) * k[j[g]]; b.add(BROWN, m, f)
    d = cKDTree(H.scar).query(Pf, distance_upper_bound=.004, workers=4)[0]; d = np.minimum(d, 9.); m = np.exp(-(d / .00052) ** 2); b.to("#bd9b8a", .55 * m, f); b.add(BLOOD, .10 * np.exp(-((d - .0012) / .0007) ** 2), f); b.h[f] += -.00005 * m + .00003 * np.exp(-((d - .0011) / .0006) ** 2); b.R[f] -= .10 * m  # the scar over the bridge: paler and smoother than the skin beside it
    d = np.minimum(cKDTree(H.split).query(Pf, distance_upper_bound=.004, workers=4)[0], 9.); m = np.exp(-(d / .00024) ** 2) * lip; b.to("#4e211d", .85 * m, f); b.h[f] -= .00016 * m; b.add(BLOOD, .18 * np.exp(-(d / .0012) ** 2) * lip, f)
    for c, r, k in zip(H.dots, (.00085, .0006), (1., .8)): q = np.linalg.norm(Pf - H.F(c[None])[0], axis=1); m = ss(r * 1.25, r * .75, q * (1 + .1 * n4[f])); b.to("#5a3c2c", .72 * m * k, f); b.h[f] += .00022 * np.sqrt(np.clip(1 - (q / r / 1.2) ** 2, 0, 1))  # two moles
    # dry skin comes off in small pale scales where the wind hits
    dry = np.clip(ck * .8 + nose * .5 + .35 * fore + .5 * chin, 0, 1) * skin * front; sc = ss(1.15, 1.9, noise(Pf, .030, 471, "spot") + .55 * noise(Pf, .009, 472, "rough")) * dry; b.to("#c4ad9a", .30 * sc, f); b.h[f] += .000022 * sc; b.R[f] += .07 * sc
    # the brows: under the hairs the skin is a shade darker, most at the inner end; it holds the line at a distance. The left one is the thicker of the two
    for s_, (bx, bz), k_ in ((1, ((.0125, .026, .039, .049), (1.7690, 1.7738, 1.7760, 1.7712)), .50), (-1, ((.0125, .026, .039, .049), (1.7718, 1.7782, 1.7822, 1.7770)), .40)):
        xb = s_ * Pf[:, 0]; g = np.nonzero((xb > .010) & (xb < .052) & (np.abs(Pf[:, 2] - 1.776) < .014))[0]; xb = xb[g]; q = (xb - .0125) / .0355; e_ = Pf[g, 2] - np.interp(xb, bx, bz) - .0022 * ss(.25, 0, q) - .0009 + .0008 * noise(Pf[g], .0045, 474); wd_ = .0026 * (1 - .62 * np.clip(q, 0, 1)); b.to("#5a463b", k_ * np.exp(-(e_ / wd_) ** 2) * ss(-.04, .06, q) * ss(1.02, .80, q) * np.clip(.80 + .45 * noise(Pf[g], .0030, 473, "rough"), .2, 1.2), f[g])
    # above the plucked brows a few roots still stand
    br = np.maximum(blob(Pf, (-.031, -.135, 1.7815), (.016, .03, .0032)), blob(Pf, (.031, -.135, 1.7795), (.016, .03, .0030))); C = b.scatter(f, .00105, 475, .75 * ss(.15, .7, br))
    if len(C): d = np.minimum(cKDTree(C).query(Pf, distance_upper_bound=.0009, workers=4)[0], 9.); m = np.exp(-(d / max(.00013, .55 * b.mpp)) ** 2) * min(1, .00013 / (.55 * b.mpp)); b.to("#4a3a30", .40 * m, f)
    # ---- neck: a net of slanting diamonds, hair roots as small pale bumps, the big veins at the sides
    k = np.nonzero((z > 1.44) & (z < 1.665) & (np.abs(x) < .12) & (N[:, 1] < .35))[0]
    if len(k):
        Pk, t = P[k], np.maximum(neck, .7 * V)[k]; u = .055 * np.arctan2(Pk[:, 0], -(Pk[:, 1] - .005)); v = Pk[:, 2] - 1.55
        for deg, gap, h, sd in ((32, .0017, .000060, 481), (-35, .0019, .000054, 482), (4, .0030, .000060, 483)): c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); l = lines(np.stack([(u * c + v * s) * .26, -u * s + v * c + .0012 * n2[k], 0 * u], 1).astype(np.float32), gap, sd, .42); b.h[k] -= h * l * t; b.add(BROWN, .040 * l * t, k)
        C = b.scatter(k, .0019, 484, t * .8)
        if len(C): d = np.minimum(cKDTree(C).query(Pk, distance_upper_bound=.0015, workers=4)[0], 9.); m = np.exp(-(d / .00036) ** 2) * t; b.h[k] += .000030 * m; b.add(BLOOD, -.05 * m, k)
        d, w, a, _, _ = b.strokes(k, H.sharp, .0050); g = z[k] <= 1.615; m = b.groove(k[g], d[g], w[g], a[g], valley=1.2); b.add(BROWN, .24 * m, k[g]); b.add(BLOOD, .14 * m, k[g])
        d, w, a, _, _ = b.strokes(k, H.neckv, .008); m = np.exp(-(d / w) ** 2) * a; b.add(VEIN, .20 * m, k); b.h[k] += .00022 * m
        C = b.scatter(k, .0085, 485, .7 * V[k] + .25 * t); r = np.random.default_rng(486); rd = r.uniform(.0004, .0014, max(len(C), 1)); kk = r.beta(1.4, 3, max(len(C), 1)) * .5
        if len(C): d, j = cKDTree(C).query(Pk, distance_upper_bound=.004, workers=4); g = np.isfinite(d); b.add(BROWN, ss(1.4, .5, d[g] * (1 + .3 * n3[k[g]]) / rd[j[g]]) * kk[j[g]], k[g])
    # ---- ears: thin, cold, red at the rim; light passes through
    er = b.ear * ss(20, 160, b.cv); b.add(BLOOD, .17 * er + .04 * b.ear * n2); b.S = np.maximum(b.S, .12 * b.ear); b.R += (.48 - b.R) * .6 * b.ear; b.to("#54403a", .60 * b.ear * ss(.40, .12, b.ao)); beh = ss(.030, .016, np.linalg.norm((P - [0, -.0365, 1.727]) * [0, 1, .8], axis=1)) * ss(.045, .056, np.abs(P[:, 0])) * ss(-.050, -.040, P[:, 1]); mD = b.D.mean(1, keepdims=True); b.D = mD + (b.D - mD) * (1 - .45 * beh * ss(.85, .45, b.ao))[:, None]
    # ---- scalp: full of dark roots, so the parting is no chalk line; along the hair line the short hairs that do not reach the knot, grey at the temples
    hl, no, grey, thin = hairline(P); no = np.maximum(no, ss(.15, .6, b.ear)); on = ss(-.006, .022, hl + .003 * n2) * (1 - no) * (z > 1.60) * thin; b.to("#483c35", .84 * on); b.R += (.63 - b.R) * .8 * on; deep = on * ss(.014, .042, hl); b.to("#2a2320", .88 * deep); b.R += (.90 - b.R) * .9 * deep; pq = P - joints()["Head"].astype(np.float32); pl = ss(.0085, .0035, np.abs(pq[:, 0] - (.0305 + .0022 * np.sin(pq[:, 1] * 105 + .6) + .0010 * np.sin(pq[:, 1] * 330 + 2)))) * ss(.0, .3, on) * ss(-.004, .006, hl); b.to("#a98d7a", .92 * pl); b.R += (.92 - b.R) * pl; hl = hl + .0022 * n2 + .0016 * n3; by = ss(-.052, -.036, P[:, 1] - joints()["Head"][1]); fr_ = ss(-.052, -.060, P[:, 1] - joints()["Head"][1]); near = np.maximum(ss(-.0070 + .0105 * fr_, .006 + .0070 * fr_, hl), by * .62 * ss(-.026, .002, hl) ** 1.4) * (1 - no) * (z > 1.60) * ss(.095, .045, y) * thin; g = np.nonzero(near > .02)[0]
    if len(g):
        C = b.scatter(g, .00080, 491, near[g] ** 1.3 * (.22 + .78 * ss(-.010, .012, hl[g]))); hc = den("#2e2722") * (1 - .30 * grey[g, None]) + den("#8d867d") * .30 * grey[g, None]
        if len(C):
            r = np.random.default_rng(492); yc = C[:, 1] - joints()["Head"][1]; low = ss(-.062, -.052, yc) * ss(.035, .050, np.abs(C[:, 0])); back = un(np.stack([.25 * np.sign(C[:, 0]) * (1 - low), 1 - .55 * low * ss(-.020, -.034, yc), (.55 - 6 * np.maximum(C[:, 1], 0)) * (1 - low) - .95 * low], 1) + r.normal(0, .22, (len(C), 3))).astype(np.float32); old = r.random(len(C)) < .30 * hairline(C)[2]; lg, st = (r.uniform(.0010, .0032, len(C)) * np.where(r.random(len(C)) < .10, 1.9, 1) * (1 + .55 * low)).astype(np.float32), r.uniform(.55, 1.0, len(C)).astype(np.float32); w = max(.00007, .55 * b.mpp); d, j = cKDTree(C + back * lg[:, None] * .5).query(P[g], k=5, distance_upper_bound=.0016, workers=4); m, white = np.zeros(len(g), np.float32), np.zeros(len(g), bool)
            for c in range(5): q = np.isfinite(d[:, c]); k = j[q, c]; o = P[g[q]] - C[k]; l = (o * back[k]).sum(1); u = l / lg[k]; e = np.sqrt(np.maximum((o * o).sum(1) - np.clip(l, 0, lg[k]) ** 2 - 2 * np.clip(l, 0, lg[k]) * (l - np.clip(l, 0, lg[k])), 0)); v_ = st[k] * np.exp(-(e / (w * (1.15 - .5 * np.clip(u, 0, 1)))) ** 2); white[q] = np.where(v_ > m[q], old[k], white[q]); m[q] = np.maximum(m[q], v_)
            b.to("#2e2722", .92 * m * min(1, .00013 / w) * ~white, g); b.to("#77726a", .70 * m * min(1, .00013 / w) * white, g)
        b.to(hc, .46 * near[g] * ss(-.005, .020, hl[g]) * np.clip(.8 + .25 * n3[g], 0, 1), g)  # cropped with a razor: a grey shadow under the longer hair, never bare skin
    b.S = np.maximum(b.S, .18); b.T[f] = b.T[f] * np.clip(1 - .5 * lid - lip - rim - .5 * crepe - .35 * fore, 0, 1); b.T *= 1 - .4 * on


def skin_sheet(S):
    """The head. Biggest piece first, because it knows where the lines go."""
    B = sorted((Bits(p) for p in S.pieces("head")), key=lambda b: -b.n); mouth = [b for b in B[1:] if np.abs(b.P[:, 0].mean()) < .01]; sock = {k: b for b in B[1:] if b not in mouth and b.P[:, 1].mean() < -.09 for k in (-1, 1) if k * b.P[:, 0].mean() > 0}; H = Head(B[0], {k: b.P for k, b in sock.items()})
    for b in B:
        n3 = noise(b.P, .012, 403, "rough"); b.ear = 0
        if b is not B[0] and np.abs(b.P[:, 0].mean()) > .05: q = B[0]; g = (q.ear < .3) & (np.abs(q.P[:, 0]) > .045) & (np.abs(q.P[:, 2] - 1.725) < .05); b.ear = ss(.0004, .0075, cKDTree(q.P[g][::3]).query(b.P, workers=4)[0]).astype(np.float32)  # the inside of an ear is a piece of its own: its red grows out of the skin of the cheek, or the seam shows
        if b in mouth: b.to("#6d3d37", 1); b.add(BLOOD, .15 * n3); b.to("#2a1614", .85 * ss(.0015, .010, np.abs(b.P[:, 1] + .145) * (b.P[:, 1] > -.145))); b.R[:] = .34; b.T[:] = 0; b.S[:] = .4  # wet inside
        elif any(b is q for q in sock.values()): b.to("#5a332d", 1); b.add(BLOOD, .15 * n3); b.to("#a5665c", .85 * np.clip(1.4 * sum(blob(b.P, (k * .0188, -.1300, 1.7478), (.0042, .006, .0036)) for k in (-1, 1)), 0, 1)); b.R[:] = .30; b.T[:] = 0; b.S[:] = 0  # the wet side of the lids, and the small red corner beside the nose
        else: face(b, H); b.D = lift(b.D)
        b.done()


# ------------------------------------------------------------------------------------------------ arms and hands
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")
# nails: middle of the cuticle and of the free edge, half width; measured in the frame of the last bone (across, along)
NAILS = dict(LeftThumb=((.0032, .0114), (.0040, .0226), .0054), LeftIndex=((-.0042, .0110), (-.0041, .0214), .0040), LeftMiddle=((-.0058, .0090), (-.0072, .0207), .0043), LeftRing=((-.0058, .0090), (-.0089, .0220), .0042), LeftLittle=((-.0032, .0076), (-.0042, .0173), .0030),
             RightThumb=((-.0034, .0116), (-.0051, .0248), .0054), RightMiddle=((.0047, .0112), (.0061, .0237), .0041), RightRing=((.0052, .0108), (.0078, .0243), .0037), RightLittle=((.0031, .0078), (.0043, .0187), .0031))
INKED = dict(Index=1.0, Middle=.80, Thumb=.70, Ring=.35)  # how far up a finger of the right hand the ink has climbed
_B = {}


def bones():
    if not _B: _B.update({b["name"]: tuple(np.array(b[k], np.float32) for k in ("head", "tail", "frame")) for b in json.load(open(os.path.join(T.WORK, "rig", "skeleton.json")))})
    return _B


def limb(P, side):
    """Where a point lies on the lower arm: t along it (0 elbow, 1 wrist), r off its axis, ph round it (0 in front, palm side at -1.5), tu up the upper arm; and the frame."""
    J = joints(); e, w = J[side + "LowerArm"], J[side + "Hand"]; ax = w - e; L = np.linalg.norm(ax); ax = ax / L; A = np.array([0, -1., 0]); A -= ax * (A @ ax); A /= np.linalg.norm(A); B = np.cross(ax, A) * (1 if side == "Right" else -1); up = un(J[side + "UpperArm"] - e); ax, A, B, up = (v.astype(np.float32) for v in (ax, A, B, up))
    q = P - e.astype(np.float32); t = q @ ax / np.float32(L); rad = q - ax * (t * np.float32(L))[:, None]; return t, np.linalg.norm(rad, axis=1), np.arctan2(rad @ B, rad @ A), q @ up, (e, ax, L, A, B)


def seg(P, a, b): ab = (b - a).astype(np.float32); u = np.clip((P - a) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(P - a - u[:, None] * ab, axis=1)


class Hand:
    """A hand taken apart: which finger every point belongs to, how far it looks away from the palm, and per finger the joints in its own frame."""
    def __init__(s, b, side, t):
        s.b, s.side, B = b, side, bones(); J = {k: v[0] for k, v in B.items()}; s.pn = palm(J, side).astype(np.float32); s.dor = -(b.N @ s.pn); s.i = i = np.nonzero(t > .90)[0]; s.fi = np.full(b.n, -1); s.J, s.B = J, B
        if not len(i): return
        P = b.P[i]; best = np.full(len(i), .0155, np.float32)
        for k, f in enumerate(FINGERS):
            a, m, d, tip = J[side + f + "Proximal"], J[side + f + "Intermediate"], J[side + f + "Distal"], B[side + f + "Distal"][1]; q = np.minimum(np.minimum(seg(P, a, m), seg(P, m, d)), seg(P, d, tip)); g = (q < best) & ((P - a) @ un(m - a) > (.012 if f != "Thumb" else .010)); best[g] = q[g]; s.fi[i[g]] = k
    def on(s, f): return np.nonzero(s.fi == FINGERS.index(f))[0]
    def frame(s, f, at):
        """Axis along the finger at a joint, sideways, and up (away from the palm)."""
        q = [s.J[s.side + f + k] for k in ("Proximal", "Intermediate", "Distal")] + [s.B[s.side + f + "Distal"][1]]; k = ("Proximal", "Intermediate", "Distal").index(at); a = un(un(q[k + 1] - q[k]) + (un(q[k] - q[k - 1]) if k else 0)); up = -s.pn if f != "Thumb" else -s.B[s.side + "ThumbDistal"][2][:, 2]; up = un(up - a * (up @ a)); return q[k], a.astype(np.float32), np.cross(a, up).astype(np.float32), up.astype(np.float32)
    def nail(s, f):
        """Points of the last bone: position on the nail along (0 cuticle, 1 free edge) and across (-1..1), and how much it is nail."""
        k = s.side + f; i = s.on(f)
        if k not in NAILS or not len(i): return i, None, None, None, None
        (x0, y0), (x1, y1), hw = NAILS[k]; d, _, F = s.B[k + "Distal"]; q = (s.b.P[i] - d) @ F; ax = np.array([x1 - x0, y1 - y0]); l = np.linalg.norm(ax); ax = ax / l; u = ((q[:, 0] - x0) * ax[0] + (q[:, 1] - y0) * ax[1]) / l; c = ((q[:, 0] - x0) * ax[1] - (q[:, 1] - y0) * ax[0]) / hw; up = ss(.05, .35, -(s.b.N[i] @ F[:, 2])); return i, u.astype(np.float32), c.astype(np.float32), up, l


def creases(b, i, J0, a, side, up, offs, w, deep, bow, wide, seed, tone=1.0, short=False):
    """Lines across a finger over a joint. They bow away from the middle of the joint, like the skin that has to stretch there. up: +1 back of the finger, -1 the inside. short: lines that begin and end anywhere, none goes right round."""
    q = b.P[i] - J0.astype(np.float32); l, c, h = q @ a, q @ side, q @ up; r = np.random.default_rng(seed); g = ss(-.001, .003, h) * np.exp(-(c / wide) ** 4); wob = soft(b.P[i], .0090, seed + 1) * .00030; tot = np.zeros(len(i), np.float32)
    for o in offs:
        o = o + r.normal(0, .0002); ln = o * (1 + .42 * bow * (c / wide) ** 2) + wob * r.uniform(.6, 1.5); d = np.abs(l - ln); k = r.uniform(.65, 1.2) * g * ss(1.15, .75, np.abs(c / wide) + r.uniform(-.25, .25))
        if short: m0, h0 = r.uniform(-.40, .40), r.uniform(.30, .62); d = np.abs(l - ln - (c - m0 * wide) * r.uniform(-.16, .16)); k = k * ss(h0 + .22, h0 - .12, np.abs(c / wide - m0))
        tot = np.maximum(tot, b.groove(i, d, np.full(len(i), w, np.float32), deep * k * np.float32(1), valley=1.0))
    b.add(BROWN, .20 * tone * tot, i); b.add(BLOOD, .12 * tone * tot, i); return tot


def flesh(b, side, t, skin):
    """The parts of the arms that are still skin. skin: how much of it is, 0..1."""
    P = b.P; n, _, mot = ground(b); low = ss(.55, .95, t); H = Hand(b, side, t); hand = ss(.70, 1.04, t + .05 * n[1]); mot = mot + .15 * hand; b.to("#b39883", .70 * hand); b.to("#ad8f79", .45 * hand * ss(.1, .7, H.dor)); blood(b, n, mot); b.R += (.50 - b.R) * .5 * hand  # hands have been outside all her life
    C = b.scatter(np.arange(b.n), .0060, 510, skin * (.25 + .6 * low) * ss(-.3, .4, H.dor) * (1 - .75 * hand))
    if len(C): r = np.random.default_rng(511); rd, k = r.uniform(.0004, .0016, len(C)), r.beta(1.3, 3, len(C)) * .5; d, j = cKDTree(C).query(P, distance_upper_bound=.004, workers=4); g = np.isfinite(d); b.add(BROWN, ss(1.4, .45, d[g] * (1 + .28 * n[3][g]) / rd[j[g]]) * k[j[g]] * skin[g], g.nonzero()[0])  # sun spots
    return n, H, hand


def left(b):
    """The left hand is still hers: bony, veined, the skin loose over every knuckle. Ink in the folds that no soap reaches, and the pale place where a ring sat for twenty years."""
    P = b.P; t, _, _, _, (e, ax, L, A, B) = limb(P, "Left"); (_, n2, n3, n4), H, hand = flesh(b, "Left", t, np.ones(b.n, np.float32)); J = H.J; dor = ss(-.05, .45, H.dor); inn = 1 - dor
    at = lambda th, f: e + ax * (L * f) + (A * np.cos(np.radians(th)) + B * np.sin(np.radians(th))) * .030; wr = J["LeftHand"]; y = un(J["LeftMiddleProximal"] - wr); dv = -H.pn; dv = un(dv - y * (dv @ y)); ul = un(J["LeftLittleProximal"] - J["LeftIndexProximal"]); R, I_, M, Li = (J["Left%sProximal" % k] for k in ("Ring", "Index", "Middle", "Little"))
    if b.n > 60000 / max(1, (b.mpp / .00018) ** 2):
        drop = dropper(P); cur = [([at(th, f) for th, f in q], w, a) for q, w, a in (([(20, .30), (36, .38), (52, .46), (48, .64), (66, .84)], .0017, .8), ([(-60, .28), (-88, .44), (-70, .62), (-52, .80)], .0016, .7), ([(110, .42), (84, .58), (66, .70)], .0014, .6))] + [([wr + dv * .018 + ul * .016 + y * .010, (R + Li) * .30 + wr * .40 + dv * .017 + ul * .006, (R + Li) * .43 + wr * .14 + dv * .016], .0015, 1.), ([wr + dv * .016 - ul * .016 + y * .020, I_ * .5 + wr * .5 + dv * .014 - ul * .010, (I_ + M) * .43 + wr * .14 + dv * .016], .0015, .95), ([M * .55 + wr * .45 + dv * .016 + ul * .004, (M + R) * .42 + wr * .16 + dv * .016], .0011, .6), ([wr + dv * .016 - ul * .004 + y * .030, (wr + M) * .5 + dv * .015 - ul * .006, I_ * .55 + wr * .45 + dv * .014 - ul * .008], .0010, .7), ([(R + wr) * .5 + dv * .016 + ul * .004, (M + wr) * .5 + dv * .016 + y * .012, (M + I_) * .40 + wr * .20 + dv * .015], .0009, .6)]
        d, w, a, _, _ = b.strokes(np.arange(b.n), [(drop(path(q, .0006)), w, a) for q, w, a in cur], .006); m = np.exp(-(d / w) ** 2) * a * dor; b.add(VEIN, .60 * m)  # the shape already lifts these veins, the paint only makes them blue
    th_ = np.exp(-(np.linalg.norm(P - (J["LeftThumbProximal"] + dv * .012).astype(np.float32), axis=1) / .030) ** 2) + .75 * np.exp(-(np.linalg.norm(P - (wr + dv * .016 - ul * .010).astype(np.float32), axis=1) / .026) ** 2); g = np.nonzero(H.dor > .1)[0]; C = b.scatter(g, .0085, 515, np.clip(.06 + .62 * th_[g], 0, .8) * ss(.35, .8, hand[g]))
    if len(C):  # the bigger spots that come with fifty: weak tea, soft at the edge, one as big as a lentil and the next hardly there, most of them where the sun lay on the wheel of the ferry, towards thumb and wrist
        q = np.random.default_rng(516); rd = np.clip(np.exp(q.normal(np.log(.00115), .62, len(C))), .0004, .0046); k = q.uniform(.12, .40, len(C)) * np.clip(.0016 / rd, .55, 1.15); d, j = cKDTree(C).query(P, distance_upper_bound=.009, workers=4); g = np.isfinite(d); t_ = ss(1.55, .15, d[g] * (1 + .24 * noise(P[g], .007, 517) + .06 * n4[g]) / rd[j[g]]) * k[j[g]]; b.add(BROWN, .62 * t_, g.nonzero()[0]); b.add(YEL, .75 * t_, g.nonzero()[0]); b.add(BLOOD, -.10 * t_, g.nonzero()[0])
    # loose skin on the back of the hand: a net of slanting diamonds, stretched to nothing over the knuckles
    yy, cc = P @ y.astype(np.float32), P @ ul.astype(np.float32); net = 0
    for deg, gap, h, sd in ((38, .0013, .000048, 521), (-40, .0015, .000042, 522), (88, .0021, .000034, 523)): c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); l = lines(np.stack([(yy * c + cc * s) * .32, -yy * s + cc * c + .0008 * n2, P @ H.pn * .4], 1).astype(np.float32), gap, sd, .42) * (.35 + .65 * hand); b.h -= h * l * dor; net = net + l
    b.add(BROWN, .055 * net * dor * hand); b.R += .08 * dor * hand; rid = ss(12, 100, b.cv) * dor * hand; b.add(BLOOD, .075 * rid * np.clip(.8 + .4 * n3, 0, 2)); b.add(BROWN, .055 * rid); b.R += .10 * rid  # stretched over a tendon the skin is thin, not polished
    g = np.nonzero(dor * hand > .15)[0]; C = b.scatter(g, .0021, 518, .85 * (dor * hand)[g])
    if len(C): d = np.minimum(cKDTree(C).query(P[g], distance_upper_bound=.0015, workers=4)[0], 9.); m = np.exp(-(d / .00034) ** 2) * (dor * hand)[g]; b.h[g] -= .000026 * m; b.add(BROWN, .13 * m, g); b.R[g] += .05 * m  # pores, as on the neck
    for k, f in enumerate(FINGERS):
        g = H.on(f)
        if not len(g): continue
        for jn, offs, wd, dp in ((("Intermediate", (-.0062, -.0042, -.0024, -.0007, .0010, .0028, .0048), .0072, .00011), ("Distal", (-.0026, -.0010, .0006, .0022), .0062, .00008)) if f != "Thumb" else (("Distal", (-.0052, -.0032, -.0014, .0004, .0022, .0042), .0082, .00011),)):
            J0, a, sd, up = H.frame(f, jn); creases(b, g, J0, a, sd, up, offs, .00024, dp, 1.0, wd, 530 + 7 * k + len(offs)); creases(b, g, J0, a, sd, -up, (-.0021, -.0004, .0012, .0028) if jn == "Intermediate" else (-.0008, .0010), .00028, .00010, -.5, wd, 580 + 7 * k + len(offs), .8, True)
            q = np.linalg.norm(P[g] - J0 - up * .006, axis=1); m = np.exp(-(q / .0095) ** 2) * ss(-.1, .5, H.dor[g]); b.add(BLOOD, .37 * m * np.clip(.8 + .4 * n3[g], 0, 2), g); b.add(BROWN, .07 * m + .22 * m * ss(-10, -120, b.cv[g]) + .10 * m * np.clip(n3[g], 0, 1), g)  # knuckles go red in the cold, and their folds keep the dirt
        J0, a, sd, up = H.frame(f, "Proximal"); q = np.linalg.norm(P - J0 - up * .008, axis=1); m = np.exp(-(q / .0110) ** 2) * dor; b.add(BLOOD, (.26 if f != "Thumb" else .10) * m * np.clip(.85 + .35 * n3, 0, 2))
        tip = H.B["Left" + f + "Distal"][1]; q = np.linalg.norm(P[g] - tip, axis=1); b.add(BLOOD, .29 * np.exp(-(q / .012) ** 2), g); b.S[g] = np.maximum(b.S[g], .45 * np.exp(-(q / .012) ** 2))
        prints(b, g, H, f, .000011); nail(b, H, f, dict(Thumb=.65, Index=.80, Middle=.72, Ring=.40, Little=.34)[f])
    # palm: redder at the balls, lines where it folds
    pal = inn * hand; b.add(BLOOD, pal * (.02 + .055 * noise(P, .026, 543) + .035 * noise(P, .0075, 544, "rough"))); b.add(BROWN, -.04 * pal); hard = sum(np.exp(-(np.linalg.norm(P - J["Left%sProximal" % k] - H.pn * .014, axis=1) / .0085) ** 2) for k in FINGERS[1:]) * ss(.2, -.5, H.dor); b.to("#bfa586", .42 * np.clip(hard, 0, 1) * np.clip(.8 + .3 * n3, 0, 1)); b.R -= .05 * np.clip(hard, 0, 1); fold = ss(-20, -140, b.cv) * pal; b.add(BLOOD, .16 * fold); b.add(BROWN, .14 * fold); b.h -= .00004 * pal * lines(P * [1, 1, 1], .0032, 541, .30); b.R += .05 * pal
    # the ring: pale, smooth, a little narrower than the rest of the finger
    g = H.on("Ring"); J0, a, sd, up = H.frame("Ring", "Proximal"); J1 = H.J["LeftRingIntermediate"]; l = (P[g] - J0) @ a; c = np.linalg.norm(J1 - J0) * .58; k = l - c + .0004 * n3[g]; m = ss(.0036, .0017, np.abs(k)); b.to("#bfa897", .40 * m, g); b.h[g] -= .00016 * m; b.R[g] -= .07 * m; b.T[g] *= 1 - .6 * m; ed = np.exp(-((np.abs(k) - .0030) / .0004) ** 2); b.add(BLOOD, .13 * ed, g); b.h[g] += .00005 * ed
    b.S = np.maximum(b.S, .16); b.T = np.clip(b.T * (1 + .25 * dor * hand), 0, 1)


def prints(b, g, H, f, h):
    """The print of the finger: loops round the middle of the pad, half a millimetre from ridge to ridge."""
    d, tip, F = H.B[H.side + f + "Distal"]; q = (b.P[g] - d) @ F; l = np.linalg.norm(tip - d); u = (q[:, 1] - .62 * l); c = q[:, 0]; w = noise(b.P[g], .012, 545 + FINGERS.index(f)); s_ = np.sqrt((c * 1.15) ** 2 + np.maximum(u + .003, 0) ** 2 * .75 + (.35 * np.minimum(u + .003, 0)) ** 2 + 1e-9) + .00022 * w; m = ss(.15, .6, b.N[g] @ F[:, 2]) * ss(.0165, .010, np.hypot(c, u)); p = .5 + .5 * np.sin(2 * np.pi * s_ / .00056); b.h[g] += h * p * m; return p * m


def nail(b, H, f, ink, horn=False):
    """A short nail that nobody files any more: ridges along it, a dull white moon, a torn cuticle, dirt or ink under the edge."""
    i, u, c, up, l = H.nail(f)
    if u is None: return
    P = b.P[i]; k = FINGERS.index(f); w = .020 * soft(P, .0045, 550 + k); u0 = .10 * c * c + w; u1 = 1 - .13 * c * c + .5 * w; m = ss(-.03, .03, u - u0) * ss(.02, -.02, u - u1) * ss(1.05, .95, np.abs(c)) * up; Q = np.stack([c * .004, u * l * .04, np.full(len(i), .01 * k)], 1).astype(np.float32); rg = noise(Q, .0105, 551 + k, "spot"); moon = ss(.30, .20, u + .10 * c * c) * (.55 if f in ("Thumb", "Index", "Middle") else .2); free = ss(-.10, -.06, u - u1)
    b.to("#b7a274" if horn else "#b08e80", .85 * m, i); b.to("#c9b98f" if horn else "#c3b29f", .55 * m * moon, i); b.to("#b8ab90", .75 * m * free, i); b.add(BROWN, m * (.05 * rg + (.16 if horn else .05)), i); b.h[i] += m * (.000012 * rg + .00004); b.R[i] += (.36 + .05 * rg - b.R[i]) * m; b.T[i] *= 1 - m; b.S[i] = np.maximum(b.S[i], .35 * m)
    wall = np.maximum(np.exp(-((np.abs(c) - 1.06) / .07) ** 2) * ss(-.05, .1, u) * ss(1.08, .95, u), np.exp(-((u - u0 + .035) / .035) ** 2) * ss(1.1, .9, np.abs(c))) * up; edge = np.exp(-((u - u1 + .09) / .022) ** 2) * m; b.to("#6a5646", .30 * edge * np.clip(.5 + .6 * noise(P, .008, 556 + k), 0, 1), i); b.h[i] -= .00008 * wall; b.add(BLOOD, .0 if horn else .22 * wall, i) if not horn else None
    if ink: spot = ss(-.1, 1.1, noise(P, .010, 552 + k)); b.to("#30323c", ink * np.clip(.50 * wall + .8 * edge, 0, 1) * spot, i); d, _, F = H.B[H.side + f + "Distal"]; q = (P - d) @ F; b.to("#5a5250", .38 * ink * ss(.2, 1.5, noise(P, .012, 553 + k) + .4 * noise(P, .004, 554 + k, "rough")) * ss(-.004, .008, q[:, 1]) * (1 - m), i)
    cut = np.exp(-((u - u0 + .08) / .05) ** 2) * up * ss(1.1, .9, np.abs(c)); b.to("#c2ab9a", .35 * cut * ss(-.3, .8, noise(P, .004, 555 + k)), i); b.h[i] += .00005 * cut


# ------------------------------------------------------------------------------------------------ the arm that became a page
RULE, FIRST, PAGE = .0066, .26, (-.84, 1.30)  # distance of the ruled lines; the two long edges of the page on the forearm, as angles round it: the outer face, from the thumb's side to the back of the elbow


def rows_of_hair(b, dot, share, seed=600, wide=1.0):
    """Hair roots of a calf: round dots in slanting rows, strong and weak by turns, never quite regular. The rows run on over the whole flat skin as it once lay on the frame."""
    x, y = b.x + .0026 * soft(b.P, .060, seed), b.y + .0026 * soft(b.P, .060, seed + 1); t = limb(b.P, "Right")[0]; m = (t > .1) & (t < .9); g = np.linalg.lstsq(np.column_stack([x[m], y[m], np.ones(m.sum())])[::9], t[m][::9], rcond=None)[0]; w = np.arctan2(g[1], g[0]) + np.radians(27); a, c = x * np.cos(w) + y * np.sin(w) + 1, -x * np.sin(w) + y * np.cos(w) + 1
    H = np.random.default_rng(seed).random((8192, 5)).astype(np.float32); ds, dq = .00118 * wide, .00165 * wide; j = np.floor(c / dq).astype(int); p = a / ds + .5 * (j % 2); i = np.floor(p).astype(int); R = H[(i * 797 + j * 3571) % 8192]; u = (p - i - .5 - (R[:, 0] - .5) * .62) * ds; v = (c / dq - j - .5 - (R[:, 1] - .5) * .44) * dq; rad = dot * (.80 + .50 * R[:, 2]); k = np.maximum(rad, .56 * b.mpp)
    return np.exp(-(u * u + v * v) / (k * k)) * (rad / k) ** 1.5 * np.where(i % 2, 1, .55) * (.25 + .75 * R[:, 3]) * (R[:, 4] < share)


def athole(hero, hi, t, r, ph, L):
    """Where a point of the smooth arm lies at the hole hi: along and across it, the angle round it, k (1 at the edge) and the distance from the edge (+ outside)."""
    t0, p0, la, lb, tilt = hero.Hero.HOLES[hi]; c, s = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); du = (t - t0) * L; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * r; x, y = du * c + dv * s, -du * s + dv * c; an = np.arctan2(y / lb, x / la); k = np.sqrt((x / la) ** 2 + (y / lb) ** 2 + 1e-9) / hero.holewob(an, hi); return x, y, an, k, np.where(k < .3, -.01, (k - 1) * np.hypot(x, y) / np.maximum(k, .05))


def holes(b, t, L):
    """For every stitched hole: distance from its edge (+ outside), angle round it, and the prick holes of the seam. The shape pushed lips out and floors in after it had measured
    the holes on the smooth arm, so every point is first put back to where it was, with the help of the mesh the shape was made on."""
    import hero; f = hero.finearm(joints(), hero.Hero.HOLES); tv, rv, pv, *_ = limb(f.V.astype(np.float32), "Right"); m = np.nonzero((tv > .20) & (tv < .90) & (rv < .06))[0]; dep = np.zeros(len(m))
    for hi, (_, _, la, lb, _) in enumerate(hero.Hero.HOLES): x, y, an, k, d = athole(hero, hi, tv[m], rv[m], pv[m], L); ds = cKDTree(hero.holestitch(hi, la, lb, hero.Hero.STN[hi])).query(np.column_stack([x, y]))[0]; dep += np.where(k < 9, -.0112 * ss(0, 1, (-d - .0002) / .0022) * (k < 1.2) + hero.holelip(d, an, hi), 0) - .0011 * np.exp(-(ds / .0011) ** 2) * (k < 2.2)
    off = f.N[m] * dep[:, None]; i = np.nonzero((t > .24) & (t < .86))[0]; o = []
    if not len(i): return o
    # the table of holes and the body can be newer than the bake. Then the paint would stand beside the shape, so say it aloud
    tree = cKDTree(f.V); _, ra, pa, *_ = limb(b.P[i], "Right")
    def above(k): n = tree.query(b.P[k], workers=4)[1]; return ((b.P[k] - f.V[n]) * f.N[n]).sum(1) * 1000  # mm over the smooth arm
    miss = np.median(np.abs(above(np.nonzero((t > -.15) & (t < .95))[0][::40])))
    if miss > .15: print("arm: body1.npz is not the arm of the bake, %.1f mm apart. Seams will miss their stitches: bake again, then paint again" % miss)
    for hi in range(len(hero.Hero.HOLES)):
        mid = i[athole(hero, hi, t[i], ra, pa, L)[3] < .45][::10]
        if len(mid) > 20 and np.median(above(mid)) > -3: print("arm: the bake has no hole where hero.Hero.HOLES says number %d is. Rim and dark floor will stand beside it: bake again, then paint again" % (hi + 1))
    d, j = cKDTree(f.V[m] + off).query(b.P[i], k=4, workers=4); w = 1 / (d + 2e-5) ** 2; Q = b.P[i] - ((off[j] * w[..., None]).sum(1) / w.sum(1)[:, None]).astype(np.float32); tq, rq, pq, *_ = limb(Q, "Right")
    for hi, (_, _, la, lb, _) in enumerate(hero.Hero.HOLES):
        x, y, an, k, d = athole(hero, hi, tq, rq, pq, L); g = d < .034; pr = hero.holestitch(hi, la, lb, hero.Hero.STN[hi]); xy = np.column_stack([x, y])[g]; ds, ks = cKDTree(pr).query(xy); pc = pr[ks]; ou = pc / np.array([la, lb]) ** 2; ou /= np.linalg.norm(ou, axis=1)[:, None]; q = xy - pc; o.append({n: np.asarray(v, np.float32) for n, v in dict(d=d[g], an=an[g], ds=ds, run=(q * ou).sum(1), off=q[:, 0] * ou[:, 1] - q[:, 1] * ou[:, 0], k=k[g], x=x[g], y=y[g]).items()} | dict(i=i[g], hi=hi, la=la, lb=lb))
    return o


def vellum(b):
    """The right arm. Above the elbow it is skin. Four fingers higher than the joint it stops, with the brown line that water leaves on a page, and below it is calf vellum: dry, no blood,
    no veins, hair side out, flesh side in, pricked and ruled for a scribe. Somebody has written on it before and scraped it clean. Ink climbs up from the pen."""
    P = b.P; t, r, ph, tu, (e, ax, L, _, _) = limb(P, "Right"); up = np.where(t > 0, -1, tu).astype(np.float32); edge = .0315 - .0085 * np.cos(ph + 1.31) + .0036 * soft(P, .060, 601) + .0011 * soft(P, .022, 602) + .00022 * soft(P, .0060, 603) + .00006 * noise(P, .004, 604, "rough"); arc_ = np.stack([np.cos(ph), np.sin(ph), 0 * ph], 1).astype(np.float32) * .045; gapn, wide_ = ss(.30, .95, soft(arc_, .046, 706)), ss(-.7, 1.2, soft(arc_, .030, 689)); edge = edge + gapn * (.0022 * soft(P, .0085, 690) + .0012 * noise(P, .0045, 691)); v = ss(.0005 + .0030 * gapn, -.0005 - .0030 * gapn, up - edge); sk = 1 - v  # in two or three places the line is broken: there the page runs out into the skin
    (_, n2, n3, n4), H, hand = flesh(b, "Right", t, sk); D0, R0, h0, S0 = lift(b.D), b.R.copy(), b.h.copy(), b.S.copy(); b.R[:] = .435; b.h[:] = 0; dor = H.dor; hair = ss(-.55, .30, dor + .16 * n2)  # 1 hair side, 0 flesh side
    # the skin itself: whiter and smoother inside, yellower outside, cloudy where it is thin enough for light to come through
    b.D[:] = den("#d8ceb4"); b.to("#cfc29d", .85 * hair); m1, m2, m3 = noise(P, .10, 611), noise(P, .036, 612), noise(P, .010, 613, "rough"); b.add(BROWN, .045 * m1 + .030 * m2 + .012 * m3 + .010 * noise(P, .0036, 614, "rough")); b.add(YEL, .06 * m2 + .06 * m1); thin = ss(.2, 1.5, .8 * soft(P, .040, 615) + .5 * m2 + .15 * m3); b.to("#bfa873", .30 * thin); b.S[:] = .22 + .24 * thin; b.R -= .045 * thin
    hairp = np.maximum(hair, .66 * hand); grain = np.clip(ss(-.7, 1.0, noise(P, .055, 616) + .35 * m3), .08, 1) * hairp; pit = np.maximum(rows_of_hair(b, .000215, .84) * grain, .80 * rows_of_hair(b, .00037, .62, 606, 1.9) * np.clip(ss(-.5, .9, noise(P, .070, 617) + .3 * m3) * hairp * (1 + .5 * hand), 0, 1)); b.to("#b9a67c", .16 * ss(.3, 1., grain)); b.to("#644b2d", .62 * pit); b.h -= .000050 * pit; b.R += .05 * pit
    # cockled: long low waves along the arm, stiff, as a page that dried on something round. Finer ones across them where the skin is loose
    U = P - ax * ((P - e) @ ax * .20)[:, None]; cr = (1 - np.minimum(np.abs(soft(P * [1, 1, .8], .034, 626)), 1)) ** 7 * ss(-.4, 1., m1) - (1 - np.minimum(np.abs(soft(P, .027, 627)), 1)) ** 7 * ss(-.4, 1., -m1); b.h += v * (.00013 * (1 - .75 * hand) * cr + .0000025 * noise(P, .0022, 628, "rough") + .00040 * soft(U, .027, 621) + .00010 * soft(P, .012, 622) + .00022 * soft(P, .048, 623)); bone = ss(45, 190, b.cv + 14 * m1); hol = ss(-25, -150, b.cv + 6 * m2); b.R -= .095 * bone; b.R += .085 * hol + .022 * m2 + .030 * m3 + .035 * (1 - hair); b.to("#d0c4a4", .30 * bone * (1 - .4 * hair)); b.to("#94794e", .18 * hol)  # shiny and pale over bone, dust in the hollows
    # the knife that scraped it: short curved strokes, side by side, turning from patch to patch
    q1, q2 = (P - e) @ ax, ph * np.minimum(r, .040); tw = .55 * m1; sc = noise(np.stack([(q1 * np.cos(tw) + q2 * np.sin(tw)) * 9., (q2 * np.cos(tw) - q1 * np.sin(tw)) * .8, .02 * np.floor(m2)], 1).astype(np.float32), .060, 624, "rough") * ss(-.6, .9, noise(P, .032, 625)); b.h += .0000022 * sc; b.R += .018 * sc
    # ruled with a blunt point: furrows along the arm, a little grey from the lead. Two lines round the arm at each end, prick holes where the ruler was laid on
    qr = ph * .034; ln = q1 / RULE; k = np.round(ln - FIRST); z0, z1 = .035, .925; tk = (k + FIRST) * RULE / L; page = (tk > z0) & (tk < z1); rr = np.minimum(r, .040); dl = np.abs((ln - FIRST - k) * RULE + .00007 * wave(qr, .060, 631) + .00022 * wave(qr, .150, 632)); RK = np.random.default_rng(633).random((64, 4)).astype(np.float32)[(k.astype(int) + 32) % 64]; pa, pb = PAGE[0] + .022 * wave(q1, .17, 636), PAGE[1] + .022 * wave(q1, .19, 637); run = ss(-.0004, .0004, (ph - pa) * rr + .0080 * RK[:, 0] ** 3) * ss(-.0004, .0004, (pb - ph) * rr + .0095 * RK[:, 1] ** 3); wl = max(.00018, .6 * b.mpp); fade = np.clip(.50 + .55 * soft(P, .030, 634) + .20 * soft(P, .011, 635) - .4 * hol, .04, 1) * (.55 + .45 * RK[:, 2]); rl = np.exp(-(dl / wl) ** 2) * run * page * fade; bl = 0
    for pe, s_, o_ in ((pa, 1, 641), (pa, 1.55, 642), (pb, -1, 643)): bl = np.maximum(bl, np.exp(-(((ph - pe) * rr - .0052 * s_ + .0002 * wave(q1, .05, o_)) / wl) ** 2) * (t > .012) * (t < .950) * fade)  # and two lines and one line that shut the writing in
    out = np.ones(b.n, np.float32); HO = holes(b, t, float(L))
    for h in HO: out[h["i"]] = np.minimum(out[h["i"]], ss(.0052, .0078, h["d"]))
    rl = np.maximum(rl, bl) * v * out; b.to("#776c5b", .58 * rl); b.h -= .000070 * rl; b.R += .04 * rl
    for pe, j in ((pa, 2), (pb, 3)): pk = np.hypot((ph - pe) * rr + .0009 * (RK[:, j] - .5), (ln - FIRST - k) * RULE + .0005 * (RK[:, 5 - j] - .5)); s_ = page * v * out; b.to("#33251a", .88 * np.exp(-(pk / max(.00042, .62 * b.mpp)) ** 2) * s_); b.to("#8d7147", .42 * np.exp(-(pk / .00115) ** 2) * s_); b.h += s_ * (.00010 * np.exp(-((pk - .0007) / .00035) ** 2) - .00030 * np.exp(-(pk / .00034) ** 2))
    # what was written here before: only the uprights are left, in the length of words, and the paler, rougher places where the knife went back twice
    lw = np.floor(ln); fr = ln - lw - .5; word = ss(-.30, .10, noise(np.stack([qr * 1.0, lw * .37, 0 * qr], 1).astype(np.float32), .088, 641)); beat = qr / .00118 + .30 * noise(np.stack([qr, lw * .11, 0 * qr], 1).astype(np.float32), .006, 642) + fr * .55; bi = np.floor(beat); RB = np.random.default_rng(643).random((4096, 3)).astype(np.float32)[(bi * 13 + lw * 311).astype(int) % 4096]; tall = .17 + .15 * (RB[:, 0] > .84); low = -.17 - .15 * (RB[:, 1] > .90); st = np.exp(-((beat - bi - .5) * .00118 / max(.00021, .55 * b.mpp)) ** 2) * ss(tall + .03, tall - .02, fr) * ss(low - .03, low + .02, fr) * (RB[:, 2] < .88)
    u = beat - .5; bj = np.floor(u); u = u - bj; RJ = np.random.default_rng(647).random((4096, 1)).astype(np.float32)[(bj * 17 + lw * 211).astype(int) % 4096, 0]; st = np.maximum(st, .8 * np.exp(-((fr + .14 - .28 * u) / .030) ** 2) * (RJ < .55)); st = np.maximum(st, .9 * np.exp(-((np.abs(fr) - .145) / .030) ** 2) * np.exp(-((beat - bi - .5) / .19) ** 2) * (RB[:, 2] < .88))  # thin strokes that climb from one upright to the next, and thick ends: enough to look like a hand, not enough to read
    inner = ss(.0085, .0095, (ph - pa) * rr) * ss(.0060, .0070, (pb - ph) * rr); wr = st * word * page * v * out * inner; left_ = np.clip(.30 + .55 * noise(P, .030, 644) + .25 * m3, 0, 1.15); b.to("#6a563c", .19 * wr * left_); b.h -= .000016 * wr * left_; b.R += .05 * wr; again = ss(1.05, 1.7, noise(P, .050, 645) + .35 * m3) * v * out * page * inner * ss(z0, z0 + .05, t); b.to("#d8cdb0", .40 * again); b.R += .10 * again; b.h += .000018 * again * noise(P, .0045, 646, "rough")
    # stiff folds at wrist and elbow: vellum does not wrinkle, it breaks, and the break is pale with dust in it
    for tj, wd, gp, sd in ((1.005, .055, .0042, 651), (.0, .075, .0060, 652)): z = np.exp(-(((t - tj) * L) / (wd * .45)) ** 2) * v; l = lines(np.stack([q1, q2 * .22 + .15 * q1, 0 * q1], 1).astype(np.float32), gp, sd, .065) * z * ss(-.2, 1.0, m2 + .1); b.h -= .00013 * l; b.to("#7d6540", .26 * l); b.to("#d4c8aa", .22 * ss(.15, .6, lines(np.stack([q1 + .0004, q2 * .22 + .15 * q1, 0 * q1], 1).astype(np.float32), gp, sd, .45) - l) * z)
    k = hand * hair * (1 - ss(.15, .6, np.maximum(np.exp(-((t - 1.005) * L / .02) ** 2), 0))); net = np.maximum(lines(np.stack([q1 * .55 + .3 * q2, q2, .5 * r], 1).astype(np.float32), .0036, 655, .16), .8 * lines(np.stack([q1 * .6 - .5 * q2, q2 * .8, .5 * r], 1).astype(np.float32), .0052, 656, .12)) * ss(-.9, .7, m2 + .5 * m1); b.h -= .000070 * k * net; b.to("#8a7449", .16 * k * net); b.R += .035 * k  # dry skin that still has to move breaks into a fine net
    if hand.max() > .1:
        i = np.nonzero(hand > .05)[0]; w_, kn = np.zeros(len(i), np.float32), np.zeros(len(i), np.float32); up_ = -H.pn
        for f, wd in (("Thumb", .011), ("Index", .0095), ("Middle", .0095), ("Ring", .0090), ("Little", .0085)):
            for jn, s_ in (("Proximal", 1.25), ("Intermediate", .85), ("Distal", .7)): kn = np.maximum(kn, np.exp(-(np.linalg.norm(P[i] - H.J["Right" + f + jn] - up_ * .010 * s_, axis=1) / (wd * s_)) ** 2))
        for a_, c_ in zip(FINGERS[:-1], FINGERS[1:]): A_, C_ = H.J["Right" + a_ + "Proximal"], H.J["Right" + c_ + "Proximal"]; A1, C1 = H.J["Right" + a_ + "Intermediate"], H.J["Right" + c_ + "Intermediate"]; web = (.5 * (A_ + C_) * .45 + .5 * (A1 + C1) * .55); w_ = np.maximum(w_, np.exp(-(np.linalg.norm(P[i] - web, axis=1) / .0125) ** 2))
        lit = J0_ = joints()["RightLittleProximal"]; wr_ = joints()["RightHand"]; ed = np.exp(-(seg(P[i], wr_ * .8 + lit * .2, lit) / .0165) ** 4) * ss(.55, -.25, np.abs(dor[i]) - .1); warm = np.clip(np.maximum.reduce([.75 * kn, w_, .75 * ed]) * (.80 + .30 * m2[i]), 0, 1) * hand[i]; b.to("#c39a6c", .50 * warm, i); b.add(BLOOD, .035 * warm, i); b.S[i] = np.maximum(b.S[i], .55 * warm); b.R[i] -= .05 * warm
    fingers(b, H, hand, dor, m2, m3)
    b.ear = np.zeros(b.n, np.float32)  # on this sheet the third channel of the extra map is the violet that the Hue throws
    # ---- the holes: thick dry rims that curl, cracks run out from them, dirt where the thread goes in, and light from below
    for h in HO:
        i, d, an, ds = h["i"], h["d"], h["an"], h["ds"]; mm = m3[i]; sm = soft(P[i], .014, 660); arc = np.stack([an * .5 * (h["la"] + h["lb"]), d * .08, np.full(len(i), .3 * h["hi"])], 1).astype(np.float32); ray = noise(arc, .030, 659, "rough")
        b.to("#b89c66", .42 * ss(.016, .002, d + .0022 * sm) * ss(-.001, .001, d), i)
        dw = d + .0005 * soft(P[i], .0060, 658) + .00018 * ray; rim = np.exp(-(np.maximum(np.abs(dw - .0016) - .0005, 0) / .0014) ** 2); b.to("#bd9d60", .58 * rim, i); b.to("#8a6636", np.clip(.24 * rim * ss(.1, 1.4, ray), 0, 1), i); b.to("#6b4a26", .62 * np.exp(-((dw - .0001) / .0007) ** 2), i); b.to("#d6c9a6", .50 * np.exp(-((dw - .0024) / .0008) ** 2) * ss(-.6, .9, sm - .5 * ray), i); b.R[i] += (.33 + .04 * mm + .05 * ray - b.R[i]) * .85 * rim; b.S[i] = np.maximum(b.S[i], .75 * rim); b.h[i] += .000055 * np.exp(-((d - .0020) / .0024) ** 2) * ray
        ck = lines(arc * [1, 1.3, 1], .0034, 661 + h["hi"], .13) * ss(.0066 + .002 * mm, .0010, d) * ss(-.0010, .0004, d); b.to("#3d2a18", .60 * ck, i); b.h[i] -= .00016 * ck
        pull = np.exp(-(h["off"] / (.0007 + .10 * np.maximum(h["run"], 0))) ** 2) * ss(.0, .0015, h["run"]) * np.exp(-np.maximum(h["run"], 0) / .0075); b.h[i] += .00036 * pull; b.R[i] -= .05 * pull  # every stitch pulls a small ridge out of the skin
        b.to("#5b4227", .60 * np.exp(-(ds / .0017) ** 2) * np.clip(.7 + .4 * mm, 0, 1), i); b.to("#221811", .92 * np.exp(-(ds / .00072) ** 2), i); b.h[i] -= .00026 * np.exp(-(ds / .0007) ** 2)
        ins = ss(.0001, -.0010, d); b.to("#33251a", .92 * ins, i); flo = ss(-.0014, -.0026, d); b.to("#15110f", .95 * flo, i); b.R[i] += (.70 - b.R[i]) * ins; b.S[i] *= 1 - ins; b.S[i] += .5 * ins * (1 - flo); b.h[i] += flo * .00020 * soft(P[i], .0130, 665)  # the floor is not quite even, in slow swells: no crumbs of the other colour
        rise = ss(-.0024, -.0024 - min(.0050, .60 * h["lb"]), d); deep = ss(-.0030, -.80 * h["lb"], d); b.E[i] = np.maximum(b.E[i], rise ** 1.8 * (.30 + .70 * deep) * (.90 + .10 * np.clip(soft(P[i], .0090, 663), -1, 1))); b.ear[i] = np.maximum(b.ear[i], np.clip(.36 * ss(-.0026, -.0052, d) * (1 - .92 * rise) + .06 * rise * (1 - deep), 0, 1))  # brightest at the deepest point; it dies on the last three millimetres before the wall, and what is left there is a broad violet veil that ends well under the rim. The wall itself stays clean
    # ---- where the page stops: the brown line of dried water, older lines below it, and above it skin that is sore and comes off in scales
    b.D = D0 + (b.D - D0) * v[:, None]; b.R = R0 + (b.R - R0) * v; b.S = S0 + (b.S - S0) * v; b.h = h0 + (b.h - h0) * v; b.T *= sk; du = up - edge; near = t < .05
    if near.any():
        i = np.nonzero(near & (np.abs(du) < .075))[0]; d, gp, wd_ = du[i], gapn[i], wide_[i]; ln_ = (1 - .93 * gp) * np.clip(.72 + .22 * m2[i], .3, 1); lw_ = .0007 + .0036 * wd_ ** 1.5
        a = np.exp(np.minimum(d, 0) / lw_) * ss(.0008, -.0002, d) * ln_; b.to("#5c3f22", (.78 - .22 * wd_) * a, i); b.to("#967847", .52 * np.exp(np.minimum(d, 0) / (.0045 + .006 * wd_)) * ss(.0010, -.0005, d) * np.clip(.8 + .3 * m2[i], .3, 1.2) * (1 - .55 * gp), i)  # one to six millimetres wide, as the water left it
        for off, k, wd in ((-.0125, .30 * ss(-1., .8, m1[i]), .0009), (-.0290, .22 * ss(-.6, 1., -m1[i]), .0008)): q = d - off - .0040 * soft(P[i], .055, 683) - .0007 * soft(P[i], .015, 684); b.to("#84663c", k * np.exp(-(np.abs(q) / wd) ** np.where(q > 0, 2., .9)), i)
        far = np.maximum(d, 0); raw = ss(-.0002, .0010, d) * np.exp(-(far / .0165) ** 2); b.add(BLOOD, .40 * raw * np.clip(.80 + .50 * n2[i] + .25 * n3[i], .1, 2), i); b.add(BROWN, .05 * raw, i); b.add(YEL, .10 * raw, i); b.S[i] *= 1 - .3 * raw
        isl = ss(1.35, 1.75, noise(P[i], .17, 685, "spot") + .22 * n4[i] + .25 * n3[i] + 1.1 * np.exp(-far / .0045) - .35) * ss(.0006, .0018, d) * ss(.0215, .0130, d); b.to("#8d7147", .55 * isl, i); b.to("#cbbb91", .80 * ss(.35, .95, isl), i); b.R[i] -= .10 * isl; b.T[i] *= 1 - .8 * isl  # the first islands of vellum in what is still hers, each with a brown shore
        sc = ss(.35, 1.15, noise(P[i], .034, 681, "spot") + .5 * n4[i]) * ss(-.0002, .0010, d) * np.exp(-(far / .0185) ** 2) * (1 - isl); b.to("#cdbda4", .52 * sc, i); b.h[i] += .00010 * sc; b.R[i] += .12 * sc + .10 * raw; ck = lines(np.stack([ph[i] * .040, up[i] * .55, 0 * d], 1).astype(np.float32), .0030, 692, .20) * raw; b.h[i] -= .00007 * ck; b.add(BLOOD, .16 * ck, i)  # dry, split and scaly on its last two centimetres
        # three veins come down to the line, turn brown and end in the page
        k = np.nonzero((t < .06) & (up > -.03) & (up < .16))[0]
        if len(k) > 5000:
            tr = cKDTree(np.column_stack([up[k], ph[k] * .045])); cur = []
            for p0, p1, u0, dn, w_, a_ in ((.30, .52, .105, .0105, .00125, 1.0), (1.02, .84, .095, .0140, .00150, .9), (1.52, 1.34, .110, .0075, .00105, .8), (.66, .78, .052, .0060, .00080, .7)):
                s_ = np.linspace(0, 1, 90); ps = p0 + (p1 - p0) * s_ + .055 * np.sin(s_ * 5.2 + p0 * 9) * (1 - s_ * .4); e1 = float(edge[k][tr.query([[.03, p1 * .045]])[1][0]]); us = u0 + (e1 - dn - u0) * s_; j = tr.query(np.column_stack([us, ps * .045]))[1]; cur.append((gaussian_filter1d(P[k][j].astype(float), 4., axis=0, mode="nearest"), w_, a_))
            i = np.nonzero((t < .06) & (up > -.03) & (up < .13))[0]; q, w_, a_, _, _ = b.strokes(i, cur, .0062); m = np.exp(-(q / w_) ** 2) * a_; tn = ss(.013, -.0005, du[i]); old = m * tn * ss(-.0165, -.0050, du[i]); b.add(VEIN, .36 * m * (1 - tn), i); b.add(BROWN, .42 * old, i); b.to("#6e4a28", .42 * old, i); b.h[i] += .00016 * np.exp(-(q / (1.5 * w_)) ** 2) * a_ * (1 - .8 * tn)


def fingers(b, H, hand, dor, m2, m3):
    """The writing hand: joints that crease like folded parchment, yellow nails, and ink that has climbed out of the pen into the finger tips along every line of the skin. It is iron ink that has soaked in: matt, brown where it ends, worn from the pads."""
    P = b.P; ink = np.zeros(b.n, np.float32); i = H.i
    if not len(i): return
    pal = ss(.25, -.35, dor) * hand; fold = ss(-15, -120, b.cv) * hand; b.to("#b39257", .34 * ss(-3, -70, b.cv) * hand); b.to("#765c36", .40 * fold * np.where(H.fi >= 0, 1, .30)); b.to("#a8905f", .22 * pal * ss(-1.2, 1.4, soft(P, .040, 704))); fine = np.maximum(lines(P, .0036, 703, .24), .7 * lines(P * [1.0, .5, .9], .0021, 705, .26)); b.h -= .00007 * pal * fine; b.to("#8a7449", .17 * pal * fine); edge_ = ss(.62, .12, np.abs(dor)) * hand * (H.fi >= 0); b.to("#caa26c", .24 * edge_); b.S = np.maximum(b.S, .55 * edge_)  # the inside of the hand is what everything was held with: darker, polished
    b.R -= .05 * pal; b.S = np.maximum(b.S, .30 * hand)
    for k, f in enumerate(FINGERS):
        g = H.on(f)
        if not len(g): continue
        d, tip, F = H.B["Right" + f + "Distal"]; l = np.linalg.norm(tip - d); fo = np.zeros(len(g), np.float32)
        for jn, offs, wd, dp in ((("Intermediate", (-.0055, -.0032, -.0010, .0012, .0036), .0070, .00012), ("Distal", (-.0024, -.0004, .0018), .0060, .00009)) if f != "Thumb" else (("Distal", (-.0045, -.0022, .0002, .0028), .0080, .00012),)):
            J0, a, sd, up = H.frame(f, jn); m = creases(b, g, J0, a, sd, up, offs, .00022, dp, .7, wd, 710 + 7 * k + len(offs), 0.); b.to("#6a5030", .50 * m, g); fo = np.maximum(fo, m); q = np.linalg.norm(P[g] - J0 - up * .007, axis=1); b.R[g] -= .07 * np.exp(-(q / .008) ** 2); b.to("#d2c6a8", .30 * np.exp(-(q / .0065) ** 2) * ss(.1, .6, dor[g]), g); m = creases(b, g, J0, a, sd, -up, (-.0021, -.0004, .0012, .0028) if jn == "Intermediate" else (-.0008, .0010), .00028, .00010, -.5, wd, 760 + 7 * k + len(offs), 0., True); b.to("#6a5030", .45 * m, g); fo = np.maximum(fo, m)
        pr = prints(b, g, H, f, .000014); nail(b, H, f, 0, True)
        if f in INKED:
            # first the lines of the skin fill, far ahead of the rest; then the skin between them drowns
            q = (P[g] - d) @ F; ph_ = np.arctan2(q[:, 0], q[:, 2]) * .0075; kI = INKED[f]; u = q[:, 1] / l + .11 * soft(P[g], .011, 721) + .03 * soft(P[g], .0042, 722) + .02 * m3[g]; lo_ = 1.08 - 1.02 * kI; at = lambda s: np.stack([s, 0 * u + .02 * k], 1); nt = 0
            for deg, gap, sd in ((38, .00062, 723), (-35, .00068, 724)): c_, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg)); nt = np.maximum(nt, lines(np.column_stack([(q[:, 1] * c_ + ph_ * s_) * .34, at(-q[:, 1] * s_ + ph_ * c_)]).astype(np.float32), gap, sd + 10 * k, .30))
            wick = lines(np.column_stack([q[:, 1] * .10, at(ph_ + .0004 * m2[g])]).astype(np.float32), .0012, 725 + k, .16); far = noise(np.column_stack([ph_, at(0 * u)]).astype(np.float32), .0060, 727); full = ss(lo_, lo_ + .13, u + .16 * (nt - .35) + .12 * wick + .20 * fo); wash = ss(lo_ - .62, lo_ + .10, u); up_ = ss(lo_ - 1.2 - .5 * far, lo_ - .1, u); less = (1 - full) * (.45 + .55 * kI)
            b.to("#5b5c62", .16 * wash * less, g); b.to("#262936", np.clip((.62 * nt * wash + .62 * wick * up_ + .46 * pr * wash + .92 * fo * ss(lo_ - 1.7, lo_ - .4, u)) * less, 0, 1), g)
            i2, u2, c2, k2, _l = H.nail(f)
            if u2 is not None: wl = np.exp(-((np.abs(c2) - 1.10) / .11) ** 2) * ss(-.30, .02, u2) * ss(1.12, .95, u2) + np.exp(-((u2 + .06) / .07) ** 2) * ss(1.25, .95, np.abs(c2)); b.to("#20222c", .85 * kI ** .5 * np.clip(wl * k2 * np.clip(.75 + .4 * m3[i2], 0, 1.2), 0, 1), i2)  # it creeps round the nails first
            b.to("#23232a", .92 * full, g); b.to("#3d3d43", .42 * full * ss(-.1, 1.1, soft(P[g], .0045, 726) + .4 * m3[g]), g); b.to("#2e2016", .85 * ss(.02, .30, full) * ss(.98, .55, full), g); ink[g] = full
            worn_ = full * ss(.10, .70, (b.N[g] @ F)[:, 2]) * ss(-.7, .7, soft(P[g], .0060, 728) + .5 * m3[g]); b.to("#6d6351", worn_ * (.16 + .34 * (1 - np.clip(pr, 0, 1))), g)
            if u2 is not None: nm = k2 * ss(1.0, .90, np.abs(c2)) * ss(.00, .08, u2) * ss(1.03, .95, u2) * ink[i2]; scr = lines(np.stack([c2 * .0060, u2 * .0011, 0 * u2 + .01 * k], 1).astype(np.float32), .00075, 729 + k, .22); b.to("#5a5141", nm * np.clip(.50 + .30 * m3[i2], 0, 1), i2); b.to("#9c8d6d", .55 * nm * scr * ss(-.6, .6, m2[i2] + .6 * m3[i2]), i2); b.h[i2] -= .000020 * nm * scr
            b.R[g] += (.57 + .06 * m3[g] + .05 * worn_ - b.R[g]) * full * .92
    J0 = H.J["RightIndexIntermediate"]; q = np.linalg.norm(P[i] - H.J["RightThumbDistal"], axis=1); b.to("#5d4c36", .30 * np.exp(-(q / .018) ** 2) * ss(.2, 1.4, m2[i] + .5 * m3[i]), i)  # where the pen leaked against the thumb


def nib(b, inside):
    """The nail of the index finger has grown into a pen. Horn: brown at the root, black where forty bottles of ink went through, the grain runs to the point, the edges worn to a paler brown."""
    d, _, F = bones()["RightIndexDistal"]; q = (b.P - d) @ F; x, y, z = q.T; n2, n3 = noise(b.P, .008, 801), noise(b.P, .0026, 802, "rough"); g1 = noise(np.stack([x, y * .06, z], 1), .0050, 803, "spot"); g2 = noise(np.stack([x * 1., y * .10, z], 1), .0110, 804, "rough"); u = ss(.0060, .0250, y + .0006 * n2 + .0009 * g1); b.D[:] = den("#96804f"); b.to("#5a4128", ss(.0, .50, u)); b.to("#191512", .94 * ss(.30, 1., u)); b.add(BROWN, (1 - .65 * u) * (.16 * g1 + .14 * g2)); b.h += .000011 * g1 + .000014 * g2 + .000010 * np.sin(2 * np.pi * (y + .0004 * n2) / .0013) * (1 - u); b.R[:] = .36 + .05 * n2 + .05 * n3 + .05 * g1
    worn = ss(250, 900, b.cv + 160 * n3); b.to("#7a5b3c", .62 * worn * (1 - inside)); b.R += .07 * worn; ink = ss(.2, .9, .35 * n2 + ss(.016, .032, y)) * ss(.014, .022, y); b.to("#1c1c20", .75 * ink); b.R += (.24 - b.R) * .55 * ink * ss(-.2, .8, n3); crust = ss(.9, 1.6, noise(b.P, .0052, 805, "rough")) * ink; b.R += .30 * crust; b.h += .00002 * crust
    if inside: b.to("#16130f", .85); b.R[:] = .52 + .08 * n3; b.h += .00003 * n3
    b.S[:] = .10 * (1 - u); b.T[:] = 0


def sinew(b, k):
    """What is left of the tendons: dry cords the colour of old bone, made of fibres, with rests of a dull skin round them. The Hue lies on the floor behind them: their sides and backs are green with it, a thin edge from where we stand."""
    import hero; a, c = axes(b.p); a, c = a[b.co], c[b.co]; t, r, ph, _, (e, ax, L, _, _) = limb(b.P, "Right"); q = b.P - e; out = (b.N * un(q - ax * (q @ ax)[:, None])).sum(1); H = [athole(hero, hi, t, r, ph, L) + (hero.Hero.HOLES[hi][2],) for hi in range(len(hero.Hero.HOLES))]; x, *_, la = min(H, key=lambda h: np.median(np.hypot(h[0], h[1])) / h[5])
    tw = c * 1.0 + .10 * a + .0004 * np.sin(a * 190 + 2 * k); q = lambda gap, sd: soft(np.stack([a * .010, tw, np.full(b.n, .04 * k)], 1).astype(np.float32), gap, sd); f1, f2 = q(.0017, 821), q(.0006, 822); n2 = noise(b.P, .030, 823); gap = np.exp(-((f1 - .15) / .34) ** 2) * (.55 + .45 * ss(-.6, .8, f2)); end = ss(.95, .25, np.abs(x) / la + .05 * f1 + .05 * n2)
    mem = ss(.15, 1.1, noise(b.P, .0095, 825) + .4 * n2); b.D[:] = den("#8b8066"); b.add(BROWN, .10 * f2 + .08 * n2); b.to("#b3a88a", .60 * ss(.3, 1.3, f1) * (1 - .6 * mem)); b.to("#57452f", .66 * gap * (1 - .7 * mem)); b.to("#9c9071", .45 * mem); b.h += (1 - .75 * mem) * (.00021 * np.abs(f1 - .15) + .00005 * f2) + .00006 * mem; b.to("#5d4a33", .60 * (1 - end)); b.to("#2b2018", .93 * ss(.55, .0, end)); b.R[:] = .53 + .05 * n2 + .08 * gap + .05 * mem; lit = ss(.62, -.10, out + .05 * f1) * (.25 + .75 * end); b.to("#8fae3c", .62 * lit * ss(.95, .30, np.abs(x) / la)); b.E[:] = .15 * ss(.30, -.45, out) ** 1.4 * end; b.ear = (.05 * ss(.25, -.35, out) * end).astype(np.float32); b.S[:] = .30 + .15 * mem; b.T[:] = 0


def arm_sheet(S):
    k = 0
    for p in S.pieces("arm", "lhand", "nib", "nib:in", "tendons", "armstitch"):
        b = Bits(p); n = p.name.split(".")[0]
        if n == "arm": vellum(b)
        elif n == "lhand": left(b); b.D = lift(b.D, -.035, .27); b.S = np.maximum(b.S, .30)  # a quarter less colour: beside the grey coat it looked boiled
        elif n.startswith("nib"): nib(b, n.endswith("in"))
        elif n == "tendons": sinew(b, k); k += 1
        else:  # one stitch, shared by all: linen thread, twisted, brown at both ends where it goes through the skin
            a, c = axes(p); a, c = a[b.co], c[b.co]; q = np.sin(2 * np.pi * (a / .0011 + c / .0010)); end = ss(.30, .95, np.abs(a) / (np.ptp(a) / 2)); b.D[:] = den("#9a8862"); b.add(BROWN, .16 - .14 * q); b.to("#2f2318", .85 * end); b.h += .00006 * q; b.R[:] = .80; b.T[:] = 0; b.S[:] = .1
        b.done()


SHEETS = dict(Skin=skin_sheet, Arm=arm_sheet)
