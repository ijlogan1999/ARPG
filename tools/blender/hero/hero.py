"""The Occult Scholar, built part by part. Everything is drafted on her rest pose and carried or simulated into the wanted pose.

python hero.py <pose> [out name]      -> hero/work/fig/<name>.npz
"""
import sys, os, time
import numpy as np
from scipy.interpolate import LinearNDInterpolator, CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree, ConvexHull
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components as sp_cc
import rig, figure as f, tailor as T, coat as C, boots, hair as H
from figure import Parts, tube, chain, box, place, join, follow
from sculpt import smoothstep, spline, fall
from tailor import interp, lin, resample
from designs import BREAK, two, flat, blades, board_shape, strap, band, belt_loop, bones, folio, INK, WOOL, SKIN, CALF, BONE, BRASS, SLATE, TOB
DEG = np.pi / 180
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
OLIVE, VELLUM, GLOVE, LEATHER, LINEN, IRON, THREAD = "#3a3a2b", "#c6b792", "#5c5b57", "#33211a", "#b5a888", "#4b443a", "#a89a78"


def noise(P, scale, seed=0, octaves=3):
    """Cheap smooth 3D value noise in -1..1."""
    r = np.random.default_rng(seed); out = np.zeros(len(P)); amp = 1.0; tot = 0
    for o in range(octaves):
        k = r.normal(0, 1, (10, 3)); k /= np.linalg.norm(k, axis=1)[:, None]; w = 2 * np.pi / (scale / 2 ** o) * r.uniform(.6, 1.4, 10); ph = r.uniform(0, 6.28, 10)
        out += amp * np.sin((P @ k.T) * w + ph).sum(1) / 3.2; tot += amp; amp *= .55
    return np.clip(out / tot, -1, 1)


class Hero:
    def __init__(s, pose="lucid"):
        s.b, s.J, s.Tp = f.rest(); s.pose = pose; s.body, s.J2, s.T2, s.M = f.posed(pose); s.P = Parts(); s.tr = T.Trunk(s.b)
        r = f.rest("L1"); s.b1 = f.posed(pose, "L1")[0]; s.M1 = s.M; s.r1 = r
        s.drafts = []; s.o = s.J["LeftUpperArm"][2] - 1.438  # heights in coat.py were drafted barefoot

    # ---------------------------------------------------------------- helpers
    def put(s, name, X, F, *a, smooth=None):
        s.P.put(name, follow(np.asarray(X, float), s.M, smooth=smooth) if s.pose != "a" else X, F, *a)

    def under(s, **kw):
        r = s.r1; U = f.under(r[0].V, r[0].N, r[0].W, r[0].names, r[1], **kw); return rig.skin(U, r[0].W, s.M, r[0].names), s.b1.F

    def mannequin(s, level):
        """Her rest body blown up until shirt, waistcoat, trousers and the coat's shoulder pads are inside. The coat is drafted and hung on this."""
        b, J, _t = f.rest(level); U = f.under(b.V, b.N, b.W, b.names, J, torso=.006, pad=s.PADS, arm=.007, wide=(.034, .031)); q = T.Body(U, b.F, b.W, b.names, J); t = T.cKDTree(np.concatenate(s.drafts)); P = t.data; d, i = t.query(U, k=24, distance_upper_bound=.045); ok = np.isfinite(d); D = P[np.where(ok, i, 0)] - U[:, None]
        h = (D * q.N[:, None]).sum(2); lat = np.linalg.norm(D - h[..., None] * q.N[:, None], axis=2); h = np.where(ok & (lat < .016), h, -1).max(1) + .0055; far = b.bone(("Hand", "LowerArm", "Head", "Neck", "Foot", "Toes", "Thumb", "Index", "Middle", "Ring", "Little")) > .3; h = np.where(far, 0, np.clip(h, 0, .030)); from sculpt import Mesh
        m = Mesh(U, b.F); h = np.maximum(m.diffuse(h, 14 if level == "L1" else 40), 0); return T.Body(U + q.N * h[:, None], b.F, b.W, b.names, J)

    def surface(s, *names):
        V, F, n = [], [], 0
        for k in names:
            v, q = s.__dict__.get("flat", {}).get(k) or s.P[k][:2]; v, q = np.asarray(v), np.asarray(q); nn = T.Body(v, q).N; o = v - s.J2["Chest"]; o[:, 2] = 0
            if (nn * o).sum() < 0: q = q[:, ::-1]
            V.append(v); F.append(q + n); n += len(v)
        return T.Body(np.concatenate(V), np.concatenate(F))

    STN = (12, 9, 7)
    HOLES = ((.68, .55, .0335, .0145, 12), (.40, .14, .0225, .0112, -14), (.500, -1.27, .0145, .0088, 8)); WRITE = 0.0; CORDS = 5; STRAPS = ("Left", "Right"); LOOSE = 1.0; WLONG = 0.0; WOPEN = (.030, .034)

    # ---------------------------------------------------------------- body
    def skin(s):
        """Face and neck, the bare left wrist, and the arm that has turned to vellum. Built on the finest level of the body."""
        b, J = finearm(s.J, s.HOLES), s.J; s.fineb = b; V = b.V.copy(); n = len(V); rgb = np.tile(hexc("#a28b79"), (n, 1)); q = noise(V, .05, 1); rgb *= (1 + .05 * q)[:, None]
        arm = b.bone(("RightUpperArm", "RightLowerArm", "RightHand", "RightThumb", "RightIndex", "RightMiddle", "RightRing", "RightLittle"))
        e, w = J["RightLowerArm"], J["RightHand"]; ax = w - e; L = np.linalg.norm(ax); ax /= L; t = (V - e) @ ax / L
        a = arm > .5; up = (J["RightUpperArm"] - e); up /= np.linalg.norm(up); tu = (V - e) @ up  # distance above the elbow along the upper arm
        edge = .075 + .010 * noise(V, .03, 5); v = a * smoothstep((edge - np.where(t > 0, -1.0, tu)) / .012)
        vel = hexc(VELLUM) * (1 + .05 * noise(V, .025, 9)[:, None]) * (1 - .10 * smoothstep(noise(V, .012, 3) - .3)[:, None]); rgb = rgb * (1 - v[:, None]) + vel * v[:, None]
        tide = a * np.exp(-((np.where(t > 0, -1.0, tu) - edge) / .006) ** 2); rgb = rgb * (1 - .75 * tide[:, None]) + hexc("#5a3b22") * .75 * tide[:, None]
        sc = H.scalp(b, J) * .8; rgb = rgb * (1 - sc[:, None]) + hexc("#4b4139") * sc[:, None]
        ink = np.zeros(n)  # ink on the fingertips
        for k, a0 in (("Index", 1.0), ("Middle", .8), ("Thumb", .7), ("Ring", .35)):
            d = J["Right" + k + "Distal"]; tip = s.Tp["Right" + k + "Distal"]; m = b.bone(("Right" + k,)); u = (V - d) @ (tip - d) / ((tip - d) @ (tip - d)) + .42 * noise(V, .020, 11) + .12 * noise(V, .006, 12); ink = np.maximum(ink, m * a0 * (.70 * smoothstep((u - .02) / .50) + .30 * smoothstep((u + .95) / .9)))
        rgb = rgb * (1 - .88 * ink[:, None]) + hexc("#231f22") * .88 * ink[:, None]
        V = s.nib(b, s.lips_(b, s.root_(b, s.joints_(b, V))))
        # three holes, the way they open in stretched parchment: steep walls, a rolled rim, the skin pulled toward them
        s.holes = []; A = np.array([0, -1.0, 0]); A -= ax * (A @ ax); A /= np.linalg.norm(A); B = np.cross(ax, A); glow = np.zeros(n); C0 = e + ax * (t * L)[:, None]; rad = V - C0; r = np.linalg.norm(rad, axis=1); ph = np.arctan2(rad @ B, rad @ A); dep = np.zeros(n)
        for hi, (t0, p0, la, lb, tilt) in enumerate(s.HOLES):
            du = (t - t0) * L; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * r; c, si = np.cos(tilt * DEG), np.sin(tilt * DEG); x, y = du * c + dv * si, -du * si + dv * c; an = np.arctan2(y / lb, x / la); wob = holewob(an, hi); k = np.sqrt((x / la) ** 2 + (y / lb) ** 2 + 1e-9) / wob; k = np.where(a & (t > 0), k, 9); d = (k - 1) * np.sqrt(x * x + y * y) / np.maximum(k, .05); d = np.where(k < .3, -.01, d)
            dep += -.0112 * smoothstep((-d - .0002) / .0022) * (k < 1.2) + holelip(d, an, hi); pr = holestitch(hi, la, lb, s.STN[hi]); dst = cKDTree(pr).query(np.stack([x, y], 1)[k < 2.2])[0]; dep[np.nonzero(k < 2.2)[0]] -= .0011 * np.exp(-(dst / .0011) ** 2)  # the thread pulls every prick hole down
            glow = np.maximum(glow, smoothstep((-d - .0020) / .0012) * (k < 1)); rim = np.exp(-((d - .0010) / .0026) ** 2); rgb = rgb * (1 - .50 * rim[:, None]) + hexc("#8b6a3f") * .50 * rim[:, None]; rgb *= (1 - .85 * smoothstep((-d - .0006) / .0018) * (k < 1.05))[:, None]; s.holes.append((t0, p0, la, lb, tilt))
        V += b.N * dep[:, None]
        if s.WRITE:  # her own hand, mirrored, shows through from the inside
            ln = np.exp(-(((ph * .034 / .0066) % 1 - .5) / .20) ** 2); wd = smoothstep((noise(np.stack([t * L * 6, np.floor(ph * .034 / .0066) * .37, ph * 0], 1), .085, 61) + .25) / .2); wr = v * ln * wd * s.WRITE * (glow < .1); rgb = rgb * (1 - .72 * wr[:, None]) + hexc("#2b2320") * .72 * wr[:, None]
        s.glove(rgb); el, wl = J["LeftLowerArm"], J["LeftHand"]; Ll = np.linalg.norm(wl - el); tl = (V - el) @ (wl - el) / Ll; wrist = (b.bone(("LeftLowerArm", "LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle")) > .5) & (tl > Ll - .16) & (tl < Ll + .010)
        keep = (b.bone(("Head", "Neck", "Jaw", "Eye", "UpperChest", "Shoulder")) > .3) & (V[:, 2] > 1.36) | (arm > .3) | wrist
        F = b.F[keep[b.F].all(1)]; u = np.unique(F); m = np.full(n, -1); m[u] = np.arange(len(u)); X = rig.skin(V, b.W, s.M, b.names)[u]; s.bodyidx = u
        s.P.put("body", X, m[F], SKIN, 0, 0, .5); s.P.paint("body", rgb[u], glow[u] * 9.0, np.where(v > .5, .38, .5)[u]); s.armframe = (e, ax, L, A, B)
        # tendons deep in the holes, stitches that keep the edges from running
        Ld, Lt = [], []; b2 = s.b; rn = np.random.default_rng(21)
        def at(tt, pp, rr):
            tt, pp = np.broadcast_arrays(np.asarray(tt, float), np.asarray(pp, float)); c0 = e + ax * (tt * L)[..., None]; dirn = np.cos(pp)[..., None] * A + np.sin(pp)[..., None] * B; p = c0 + dirn * .03
            for _ in range(3):
                dd, nn, _c = b2.dist(p); p = p + dirn * (rr - dd)[..., None]
            return p
        def hole(q, x, y, h):  # x along, y across the hole, in metres on the skin, h above it
            t0, p0, la, lb, tilt = q; c, si = np.cos(tilt * DEG), np.sin(tilt * DEG); x, y, h = np.broadcast_arrays(*(np.asarray(k, float) for k in (x, y, h))); tt, v = t0 + (x * c - y * si) / L, x * si + y * c; p = p0 + v / .027
            for _ in range(3): p = p0 + v / np.linalg.norm(at(tt, p, 0 * h) - e - ax * (tt * L)[..., None], axis=-1)
            return at(tt, p, h)
        for hi, (t0, p0, la, lb, tilt) in enumerate(s.holes):
            for o, rt, h0, sl in ((-.80, .0012, -.0088, .10), (-.47, .0027, -.0101, -.05), (-.12, .0011, -.0082, .17), (.13, .0024, -.0102, .04), (.47, .0011, -.0083, -.20), (.70, .0020, -.0099, -.05)):  # cords of every thickness that run on under the skin in both directions, thicker where they go into the flesh; the thin ones cross the thick ones, and light stands between them
                u_ = np.linspace(-1.45, 1.45, 18); Ld.append(tube(hole(s.holes[hi], u_ * la, (o + sl * u_) * lb * .86 + .0010 * np.sin(u_ * 1.9 + o * 5 + hi), h0 * min((lb / .0145) ** .55, 1) - .0030 * np.clip(np.abs(u_) - .75, 0, 1) + .0007 * np.sin(u_ * 2.6 + o * 9 + hi)), rt * (lb / .0145) ** .8 * (.84 + .17 * u_ ** 2 + .09 * np.sin(u_ * 4.5 + o * 7 + 2 * hi)), 10))
            u_ = np.linspace(0, 1, 12); Ld.append(tube(hole(s.holes[hi], (-1.15 + 1.45 * u_) * la, (-.30 + .62 * u_ ** 1.4) * lb * .86, (-.0084 + .0022 * u_ ** 2) * min((lb / .0145) ** .55, 1)), .00050 * (1 - .75 * u_ ** 3), 8))  # one fibre has let go of its cord and ends in the open
            pr = holestitch(hi, la, lb, s.STN[hi]); m_ = len(pr)
            for k in range(m_):  # overcast by hand: out of a prick hole, over the lip, into the hole
                an = np.arctan2(pr[k, 1] / lb, pr[k, 0] / la); an2 = an + (.10 + .05 * rn.random()); w1, w2 = holewob(an, hi), holewob(an2, hi); e1 = np.array([la * np.cos(an) * w1, lb * np.sin(an) * w1]); e2 = np.array([la * np.cos(an2) * w2, lb * np.sin(an2) * w2]); nx = pr[k] - e1; dq = np.linalg.norm(nx); nx /= dq; qs = np.linspace(0, 1, 13); d = np.interp(qs, [0, .08, .62, .82, 1], [dq, dq - .0002, .0012, -.0004, -.0016]); P_ = e1 + (e2 - e1) * smoothstep(qs)[:, None] + nx * d[:, None]; h = np.interp(qs, [0, .08, .16, .62, .80, .90, 1], [-.0022, -.0004, .0004, .0005, .0002, -.0014, -.0046]) + np.where(d > -.0002, holelip(d, an, hi), 0); Lt.append(tube(hole(s.holes[hi], P_[:, 0], P_[:, 1], h), .00062, 5))
        v_, F_ = join(Ld); s.put("tendons", v_, F_, "#8d7f6a", 0, 0, .35); v_, F_ = join(Lt); s.put("armstitch", v_, F_, "#2c2622", 0, 0, .6)

    ROOT = (((-.0070, 1.7594), (-.0034, 1.7573), (.0008, 1.7571)), .00056, .0011), (((.0020, 1.7534), (.0052, 1.7543), (.0080, 1.7563)), .00036, .0009)

    def root_(s, b, V):
        """One groove ran from eye to eye like the bridge of a pair of glasses. A frown leaves two short creases at the root of the nose, never level, each with a soft swelling above it."""
        from scipy.sparse import coo_matrix, diags
        V = V.copy(); x, z = V[:, 0], V[:, 2]; on = (np.abs(x) < .030) & (z > 1.738) & (z < 1.778) & (V[:, 1] < -.118); F = b.F[on[b.F].all(1)]; u = np.unique(F); m = np.full(len(V), -1); m[u] = np.arange(len(u)); F = m[F]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(u),) * 2).tocsr(); A = diags(1 / np.asarray(A.sum(1)).ravel()) @ A; P, N = V[u].copy(), b.N[u]; h = np.median(np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1))
        w = smoothstep((.0172 - np.abs(x[u])) / .0045) * smoothstep((z[u] - 1.7505) / .0035) * smoothstep((1.7650 - z[u]) / .0035); it = int(np.clip(round((.0030 / h) ** 2 / .3), 12, 260))
        for _ in range(it): P += (.6 * w)[:, None] * (A @ P - P)
        for q, dep, wd in s.ROOT:
            C = spline(np.array([(a, 0, c) for a, c in q], float), 60)[:, [0, 2]]; d, j = cKDTree(C).query(P[:, [0, 2]]); t = j / 59.0; up = np.sign(P[:, 2] - C[j, 1]); k = np.sin(np.pi * np.clip(t, .02, .98)) ** .8; P += N * (dep * k * (-np.exp(-(d / wd) ** 1.6) + np.where(up > 0, .55, .20) * np.exp(-((d - 2.4 * wd) / (1.5 * wd)) ** 2)))[:, None]
        V[u] = P; return V

    def lips_(s, b, V):
        """Above the upper lip the head was sculpted with a row of even upright lines, which reads as a shaved moustache. They go, the groove under the nose stays; the few uneven lines of her age come with the skin's texture."""
        from scipy.sparse import coo_matrix, diags
        x, y, z = b.V.T; on = (np.abs(x) < .040) & (z > 1.672) & (z < 1.714) & (y < -.112); F = b.F[on[b.F].all(1)]; u = np.unique(F); m = np.full(len(V), -1); m[u] = np.arange(len(u)); F = m[F]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(u),) * 2).tocsr(); A = diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        P0, N = V[u], b.N[u]; out = -N[:, 1] > .25; w = smoothstep((.031 - np.abs(x[u])) / .007) * smoothstep((z[u] - 1.6825) / .0035) * smoothstep((1.7065 - z[u]) / .0045) * out; h = np.median(np.linalg.norm(P0[e[:, 0]] - P0[e[:, 1]], axis=1)); it = int(np.clip(round((.0021 / h) ** 2 / .3), 8, 160)); P = P0.copy()
        for _ in range(it): P += (.6 * w)[:, None] * (A @ P - P)
        d = ((P0 - P) * N).sum(1); g = d.copy()
        for _ in range(2 * it): g = .3 * g + .7 * (A @ g)
        q = np.clip(d - g, -.0010, .0010) * np.minimum(w * 1.4, 1) * .88; V = V.copy(); P = P0 - N * q[:, None]
        w2 = sum(np.exp(-(np.linalg.norm((P0 - c) * [1, 1, .8], axis=1) / .0050) ** 2) for c in ((.0222, -.1370, 1.6802), (-.0207, -.1394, 1.6779))) * out  # and the corners of the mouth lose their notch
        for _ in range(90): P += (.6 * np.minimum(1.3 * w2, 1))[:, None] * (A @ P - P)
        zl = np.interp(P0[:, 0], (-.0192, 0, .0207), (1.6768, 1.6790, 1.6791)); x_ = P0[:, 0]; P[:, 2] += np.exp(-((P0[:, 2] - zl) / .0042) ** 2) * smoothstep((.0200 - np.abs(x_)) / .004) * (-.0005 * np.exp(-((x_ + .0008) / .0040) ** 2) + .0004 * np.exp(-((x_ - .0082) / .0036) ** 2) + .0002 * np.exp(-((x_ + .0088) / .0032) ** 2) - .0004 * np.exp(-((x_ - .0150) / .0030) ** 2))  # the line between them is no ruler's line: it sags in the middle and lies differently on both sides
        P[:, 1] += .0011 * np.exp(-(P0[:, 0] / .0125) ** 2) * np.exp(-((P0[:, 2] - 1.6828) / .0030) ** 2) * smoothstep((-.1515 - P0[:, 1]) / .0020)  # its edge is round, not a beak
        for cx, cy, cz, r_, k_ in ((.0207, -.1376, 1.6791, .0032, .0012), (-.0192, -.1399, 1.6768, .0036, .0010)): g_ = np.exp(-(np.hypot(P0[:, 0] - cx, 1.15 * (P0[:, 2] - cz)) / r_) ** 2) * smoothstep((cy + .0060 - P0[:, 1]) / .003); P[:, 1] -= .30 * k_ * g_  # and the corners are a little less deep
        from scipy.ndimage import grey_closing, distance_transform_edt, maximum_filter, map_coordinates
        for cx, cz in ((.0226, 1.6778), (-.0236, 1.6799)):  # the corners: no pit. Both lips are drawn together until they touch, the line between them runs out into the cheek
            h_, m_ = .0002, 50; fs = b.F[((np.hypot(x - cx, z - cz) < .014) & (y < -.110))[b.F].all(1)]; rr = np.hypot(*np.meshgrid(np.arange(-m_, m_ + 1), np.arange(-m_, m_ + 1))) * h_ < .0062; a_, b_ = np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 1, 8)); w_ = np.stack([(1 - a_) * (1 - b_), a_ * (1 - b_), a_ * b_, (1 - a_) * b_], -1).reshape(-1, 4); r_ = np.arange(-9, 10); disc = np.hypot(*np.meshgrid(r_, r_)) < 9.5
            for _ in range(5):
                V[u] = P; Q = np.einsum("kc,fcd->fkd", w_, V[fs]).reshape(-1, 3); i_ = np.round((Q[:, 0] - cx) / h_).astype(int) + m_, np.round((Q[:, 2] - cz) / h_).astype(int) + m_; ok = (np.minimum(*i_) >= 0) & (np.maximum(*i_) <= 2 * m_); E = np.full((2 * m_ + 1,) * 2, 9.0); np.minimum.at(E, (i_[0][ok], i_[1][ok]), Q[ok, 1]); ho = E > 8; E[ho] = E[~ho][cKDTree(np.argwhere(~ho)).query(np.argwhere(ho))[1]]; C_ = -grey_closing(-E, footprint=disc); gap = (E - C_ > .00055) & rr
                if not gap.any(): break
                dt = distance_transform_edt(gap); ax_ = np.argwhere(gap & (dt >= maximum_filter(dt, 3) - .01)); g_ = dt[ax_[:, 0], ax_[:, 1]] * h_; q2 = np.stack([(P[:, 0] - cx) / h_ + m_, (P[:, 2] - cz) / h_ + m_], 1); dd, j = cKDTree(ax_).query(q2); g_ = g_[j]; dd = dd * h_; at = map_coordinates(C_, q2.T, order=1, mode="nearest"); sh = np.minimum(g_ * .9, dd) * np.exp(-(np.maximum(dd - g_, 0) / .0022) ** 2) * smoothstep((at + .0045 - P[:, 1]) / .0020) * smoothstep((.0062 - np.hypot(P[:, 0] - cx, P[:, 2] - cz)) / .0024); to = (ax_[j] - q2) * h_; to /= np.maximum(np.linalg.norm(to, axis=1), 1e-7)[:, None]; P[:, 0] += to[:, 0] * sh; P[:, 2] += to[:, 1] * sh
            print("corner of the mouth: gap of %.1f mm2 left, half as wide as %.1f mm" % (gap.sum() * (h_ * 1e3) ** 2, 1e3 * (distance_transform_edt(gap).max() * h_)))
        V[u] = P; print("upper lip calmed: %d points, %.2f mm mesh, up to %.2f mm" % ((w > .1).sum(), h * 1e3, np.abs(q).max() * 1e3)); return V

    def joints_(s, b, V):
        """The sculpted base has one sharp line right round the inside of every finger joint, like a tied thread. Only that line goes, the shape of the finger stays; fine broken creases come with the skin's texture."""
        from scipy.sparse import coo_matrix, diags
        J = s.J; on = b.bone(tuple(S + k for S in ("Left", "Right") for k in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little"))) > .5; F = b.F[on[b.F].all(1)]; u = np.unique(F); m = np.full(len(V), -1); m[u] = np.arange(len(u)); F = m[F]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(u),) * 2).tocsr(); A = diags(1 / np.asarray(A.sum(1)).ravel()) @ A; P0, N = V[u], b.N[u]; w = np.zeros(len(u)); fr = rig.frames(J, s.Tp)
        for S in ("Left", "Right"):
            dors = -fr[S + "Hand"][:, 2]; pal = smoothstep((.62 - N @ dors) / .5); w = np.maximum(w, .30 * pal * b.bone((S + "Hand",))[u])
            for k in ("Thumb", "Index", "Middle", "Ring", "Little"):
                q = [J[S + k + j] for j in ("Proximal", "Intermediate", "Distal")] + [s.Tp[S + k + "Distal"]]; own = b.bone((S + k,))[u]
                for i in (1, 2): a = q[i + 1] - q[i - 1]; a = a / np.linalg.norm(a); l = (P0 - q[i]) @ a; w = np.maximum(w, own * pal * np.exp(-(np.maximum(np.abs(l) - .0030, 0) / .0030) ** 2))
                a = q[1] - q[0]; a = a / np.linalg.norm(a); l = (P0 - q[0]) @ a; w = np.maximum(w, .75 * own * pal * np.exp(-((l - .020) / .010) ** 2))
        P = P0.copy()
        for _ in range(46): P += (.7 * w)[:, None] * (A @ P - P)
        d = ((P0 - P) * N).sum(1); g = d.copy()
        for _ in range(60): g = .3 * g + .7 * (A @ g)
        V = V.copy(); V[u] = P0 - N * (np.clip(d - g, -.0012, .0012) * np.minimum(w * 1.3, 1))[:, None]; return V

    def glove(s, rgb):
        """Grey handling glove from the reading room: a size too long at the fingertips, soft cuff buttoned on the inside of the wrist, one corner turned over."""
        b, J = s.b, s.J; e, w = J["LeftLowerArm"], J["LeftHand"]; L = np.linalg.norm(w - e); ax = (w - e) / L; t = (b.V - e) @ ax; arm = b.bone(("LeftLowerArm", "LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle")) > .5; cut = L - .012
        from sculpt import Mesh
        s.glovef = np.nonzero((arm & (t > cut))[b.F].all(1))[0]; F = b.F[s.glovef]; u = np.unique(F); m = np.full(len(b.V), -1); m[u] = np.arange(len(u)); F = m[F]; N = b.N[u]; X = Mesh(b.V[u], F); X.V += N * .0016; tipw = np.zeros(len(u)); fr = rig.frames(J, s.Tp); dors = -fr["LeftHand"][:, 2]; add = np.zeros((len(u), 3)); r_ = np.random.default_rng(14)
        k_ = 0
        for k in ("Thumb", "Index", "Middle", "Ring", "Little"):
            d, tp = J[f"Left{k}Distal"], s.Tp[f"Left{k}Distal"]; uu = (b.V[u] - d) @ (tp - d) / ((tp - d) @ (tp - d)); md = b.bone((f"Left{k}Distal",))[u]; tipw = np.maximum(tipw, smoothstep((uu + .15) / .5) * (md > .3)); add += (tp - d)[None] / np.linalg.norm(tp - d) * (.0092 * smoothstep((uu - .40) / .6) * smoothstep((md - .3) / .4))[:, None]; q_ = b.V[u] - d; q_ -= np.outer(q_ @ (tp - d), tp - d) / ((tp - d) @ (tp - d)); add += q_ * (.30 * smoothstep((uu - .30) / .55) * (md > .3))[:, None]; add -= dors * (((b.V[u] - d) @ dors) * .46 * smoothstep((uu - .55) / .5) * (md > .3))[:, None]; add += dors * (.0015 * np.sin(uu * 13 + k_ * 2.0) * smoothstep((uu - .1) / .3) * (md > .3))[:, None]; k_ += 1  # the tips are empty: flat and creased
        back = (b.bone(("LeftHand",))[u] + .6 * b.bone(("LeftIndexProximal", "LeftMiddleProximal", "LeftRingProximal", "LeftLittleProximal"))[u]) * smoothstep((X.normals() @ dors - .05) / .45); X.smooth(np.clip(.20 + .75 * tipw + .75 * back, 0, .96), 12); X.smooth(np.clip(back, 0, .95), 26); tw = (b.V[u] - w) @ ax; X.smooth(.96 * smoothstep((tw + .022) / .006) * (1 - smoothstep((tw - .030) / .014)), 40); X.V += add; full_ = T.Body(b.V, b.F); stay = lambda Y: Y + ax * ((t[u] - (Y - e) @ ax) * (1 - smoothstep((tw - .010) / .022)))[:, None]; X.V = stay(X.V)  # smoothing pulls the open edge towards the fingers; at the wrist every point keeps its place along the arm, or the leather's grain would be stretched there
        for _ in range(16): e_, n_, _c = full_.dist(X.V, 6); X.V += n_ * np.clip(.0017 - e_, 0, .004)[:, None]; X.smooth(np.clip(.50 + .45 * back + .25 * tipw, 0, .95), 3)  # leather bridges every hollow between tendons and joints
        for _ in range(34):  # and from knuckle to knuckle: every dip on the back is filled, no tendon shows
            P_ = X.V.copy(); X.smooth(np.clip(.95 * back, 0, .95), 10); n1_ = X.normals(); X.V = P_ + n1_ * (np.maximum(((X.V - P_) * n1_).sum(1), 0) * np.minimum(back * 1.2, 1))[:, None]
        X.smooth(np.clip(.9 * back, 0, .9), 24)
        for k in ("Thumb", "Index", "Middle", "Ring", "Little"):  # a finger of a glove is a tube: no thicker at the joints than between them
            q0 = [J[f"Left{k}{j}"] for j in ("Proximal", "Intermediate", "Distal")] + [s.Tp[f"Left{k}Distal"]]; own = smoothstep((b.bone((f"Left{k}Proximal", f"Left{k}Intermediate", f"Left{k}Distal"))[u] - .55) / .35); g_ = np.nonzero(own > 0)[0]; Q = X.V[g_]; best = np.full(len(g_), 9.0); vv = np.zeros(len(g_)); ce = np.zeros((len(g_), 3)); l0 = 0.0
            for p_, i_ in zip(q0[:-1], q0[1:]): a_ = i_ - p_; le = np.linalg.norm(a_); f_ = np.clip((Q - p_) @ a_ / le ** 2, 0, 1); c_ = p_ + f_[:, None] * a_; d_ = np.linalg.norm(Q - c_, axis=1); z_ = d_ < best; best[z_], vv[z_], ce[z_] = d_[z_], l0 + f_[z_] * le, c_[z_]; l0 += le
            gr = np.linspace(0, l0, 40); med = np.array([np.median(best[np.abs(vv - x) < l0 / 26]) if (np.abs(vv - x) < l0 / 26).sum() > 8 else np.nan for x in gr]); med = np.interp(gr, gr[np.isfinite(med)], med[np.isfinite(med)]); top_ = np.array([med[max(0, i - 7):i + 8].max() for i in range(40)])
            for _ in range(20): top_[1:-1] = .25 * top_[:-2] + .5 * top_[1:-1] + .25 * top_[2:]
            fac = np.interp(vv, gr, np.clip(top_ / med, 1, 1.30)) - 1; fac = .85 * fac * smoothstep((vv - .012) / .016) * (1 - smoothstep((vv - l0 + .003) / .008)) * own[g_]; sl_ = .0011 * smoothstep((vv - .022) / .012) * (1 - smoothstep((vv - l0 + .016) / .012)); r1 = np.random.default_rng(len(k) * 7 + ord(k[0])); X.V[g_] = Q + (Q - ce) * fac[:, None]
            for a_ in (.33, .63): v0_ = l0 * (a_ + r1.uniform(-.06, .06)); sk_ = r1.uniform(.5, 1.0) * r1.choice((-1, 1)); fi_ = (Q - ce) @ dors / np.maximum(np.linalg.norm(Q - ce, axis=1), 1e-6); sl_ += r1.uniform(.0005, .0009) * np.exp(-((vv - v0_ - .008 * sk_ * np.sqrt(np.maximum(1 - fi_ ** 2, 0))) / .0040) ** 2) * np.clip(.35 - .75 * fi_, 0, 1)  # a size too big: slack between the joints, most of it on the inside
            X.V[g_] += (Q - ce) / np.maximum(np.linalg.norm(Q - ce, axis=1), 1e-6)[:, None] * (sl_ * own[g_])[:, None]
        e_, n_, _c = full_.dist(X.V, 6); X.V += n_ * np.clip(.0013 - e_, 0, .004)[:, None]
        nn = X.normals(); h = np.zeros(len(u)); tp0, ti = J["LeftThumbProximal"], J["LeftThumbIntermediate"]; at_ = (ti - tp0) / np.linalg.norm(ti - tp0); q_ = b.V[u] - tp0; s_ = q_ @ at_ + .10 * (q_ @ dors); mt = smoothstep((b.bone(("LeftThumb",))[u] + b.bone(("LeftHand",))[u] * smoothstep((.034 - np.linalg.norm(q_, axis=1)) / .012) - .25) / .4)
        h += mt * (-.0034 * np.exp(-((s_ - .003) / .0030) ** 2) + .0024 * np.exp(-((s_ - .0105) / .0050) ** 2) + .0018 * np.exp(-((s_ + .0055) / .0048) ** 2))  # the one deep fold, where the thumb is set in
        for k in ("Index", "Middle", "Ring", "Little"):  # the leather folds across the joints
            p, i = J[f"Left{k}Proximal"], J[f"Left{k}Intermediate"]; al = (i - p) / np.linalg.norm(i - p); s_ = (b.V[u] - i) @ al; mk = (b.bone((f"Left{k}Proximal", f"Left{k}Intermediate"))[u] > .5) * smoothstep((-(nn @ dors) + .1) / .5); h -= .0007 * mk * np.exp(-(s_ / .0026) ** 2); h += .0006 * mk * (np.exp(-((s_ - .0042) / .0025) ** 2) + np.exp(-((s_ + .0042) / .0025) ** 2))
        kn = np.array([J["Left" + k + "Proximal"] for k in ("Index", "Middle", "Ring", "Little")]); acr = kn[3] - kn[0]; acr /= np.linalg.norm(acr); fwd = np.cross(acr, dors); fwd *= np.sign(fwd @ (J["LeftMiddleIntermediate"] - kn[1])); fwd /= np.linalg.norm(fwd); q_ = b.V[u] - kn.mean(0); x_, y_ = q_ @ acr, q_ @ fwd; bk = smoothstep((nn @ dors - .10) / .45) * (b.bone(("LeftHand", "LeftIndexProximal", "LeftMiddleProximal", "LeftRingProximal", "LeftLittleProximal"))[u] > .5)
        ridge = lambda d, w_, a_: a_ * (np.exp(-(d / w_) ** 2) - .55 * np.exp(-((d - 1.9 * w_) / (1.2 * w_)) ** 2))
        for i_, (y0, sl, a_, x0, x1) in enumerate(((.0070, .20, .0021, -.038, .022), (-.0135, -.14, .0017, -.012, .040))): h += bk * ridge(y_ - y0 - sl * x_ - .0014 * np.sin(x_ * 120 + i_), .0050, a_) * smoothstep((x_ - x0) / .010) * smoothstep((x1 - x_) / .010)  # spare leather piles up at the roots of the fingers
        h += bk * ridge(y_ + .043 + .42 * x_ - .0030 * np.sin(x_ * 70), .0066, .0024) * smoothstep((x_ + .042) / .012) * smoothstep((.034 - x_) / .012)  # and one long fold runs from the thumb across the back
        tw = (b.V[u] - w) @ ax; c_ = b.V[u] - w - ax * tw[:, None]; ph = np.arctan2(c_ @ np.cross(ax, dors), c_ @ dors); near = smoothstep((tw + .014) / .006) * (1 - smoothstep((tw - .030) / .012))
        for t0_, sw, p1, a_, p2, in_ in ((.0020, .0070, .7, .0019, 2.7, .70), (.0180, .0080, 2.3, .0017, 3.0, .80)): h += near * ridge(tw - t0_ - sw * np.cos(ph - p1), .0044, a_) * (1 - in_ + in_ * np.cos(ph - p2))  # two folds come round from the back and cross the inside of the wrist
        X = X.V + nn * h[:, None]
        for k, len_ in (("Thumb", .0055), ("Index", .0060), ("Middle", .0050), ("Ring", .0062), ("Little", .0070)):  # cut for a bigger hand: the last half inch of every finger is air, blunt and a little flat
            d, tp = J[f"Left{k}Distal"], s.Tp[f"Left{k}Distal"]; a_ = (tp - d) / np.linalg.norm(tp - d); m_ = np.nonzero(b.bone((f"Left{k}Distal",))[u] > .30)[0]; q_ = X[m_] - d; v_ = q_ @ a_; rv = q_ - np.outer(v_, a_); r0 = np.linalg.norm(rv, axis=1); end = v_.max(); mid_ = (v_ > .35 * end) & (v_ < .55 * end); cen_ = rv[mid_].mean(0); rv = rv - cen_ * smoothstep(v_ / (.4 * end))[:, None]; R_ = np.quantile(np.linalg.norm(rv[mid_], axis=1), .6) * 1.10; vc = end - R_ * .92; r0 = np.maximum(np.linalg.norm(rv, axis=1), 1e-6); th_ = np.arctan2(r0, v_ - vc); cap = v_ > vc; c_, s_ = np.abs(np.cos(th_)) ** .86, np.abs(np.sin(th_)) ** .80; rn = np.where(cap, R_ * s_, r0 + (R_ - r0) * smoothstep((v_ - .30 * end) / (.35 * end))); vn = np.where(cap, vc + R_ * .92 * c_, v_); g_ = smoothstep((v_ - .25 * end) / (.5 * end)); vn = vn + len_ * g_; e_ = rv / r0[:, None] * rn[:, None]; pd = e_ @ dors; e_ = e_ - np.outer(pd, dors) * (.26 * g_)[:, None]; e_ = e_ + np.outer(.0013 * np.sin(vn * 620 + len(k)) * g_ * smoothstep(pd / .004), dors); w_ = smoothstep((b.bone((f"Left{k}Distal",))[u][m_] - .30) / .4)[:, None]; X[m_] = X[m_] * (1 - w_) + (d + cen_ * smoothstep(v_ / (.4 * end))[:, None] + np.outer(vn, a_) + e_) * w_
        for k, amp_, o_ in (("Index", .0021, -.0015), ("Ring", .0024, .0010)):  # too long as well: one flat fold lies round the root of two fingers
            p, i = J[f"Left{k}Proximal"], J[f"Left{k}Intermediate"]; al = (i - p) / np.linalg.norm(i - p); s_ = (b.V[u] - p) @ al - .0165 - o_; mk = smoothstep((b.bone((f"Left{k}Proximal", f"Left{k}Intermediate"))[u] - .45) / .3); X += nn * (mk * amp_ * np.where(s_ < 0, np.exp(-(s_ / .0065) ** 2), np.exp(-(s_ / .0028) ** 2)) * np.clip(.35 + .65 * (nn @ dors) + .3 * np.sin(np.arange(1) + len(k)), 0, 1))[:, None]
        web = (J["LeftThumbIntermediate"] * .45 + J["LeftIndexProximal"] * .55); q_ = b.V[u] - web; pd = q_ @ dors; X += (nn * .0052 + .0030 * (web - J["LeftHand"]) / np.linalg.norm(web - J["LeftHand"])) * (np.exp(-(np.linalg.norm(q_, axis=1) / .0205) ** 2) * (1 + .45 * np.sin(pd * 420 + 1)))[:, None]  # and the crook of the thumb is a loose web
        ed = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); E, c = np.unique(ed, axis=0, return_counts=True); E = E[c == 1]; nb = {}
        for a, q in E: nb.setdefault(a, []).append(q); nb.setdefault(q, []).append(a)
        lp = [E[0, 0]]; prev = -1
        while True:
            nx = [q for q in nb[lp[-1]] if q != prev]; prev = lp[-1]
            if nx[0] == lp[0] and len(lp) > 2: break
            lp.append(nx[0])
        lp = np.array(lp); X = stay(X); X[lp] += ax * (cut - (X[lp] - e) @ ax)[:, None]; c0 = X[lp].mean(0); o = X[lp] - c0; o -= ax * (o @ ax)[:, None]; o /= np.linalg.norm(o, axis=1)[:, None]; ph = np.arctan2(o @ np.cross(ax, dors), o @ dors); n = len(lp); R = [lp]; V = [X]; k = len(X); full = T.Body(b.V, b.F)
        ob = np.exp(-((np.angle(np.exp(1j * (ph - .95)))) / .50) ** 2)  # where the corner is turned over
        for a, hh in enumerate((.007, .015, .023, .031, .038, .0435)):
            P = X[lp] - ax * (hh * (1 - .10 * np.sin(ph + 1)))[:, None]; e_, n_, _c = full.dist(P, 8); rest_ = P - n_ * e_[:, None]; lift = .0026 + .0014 * np.sin(ph * 3 + hh * 120) * np.sin(np.pi * min(hh / .044, 1)) + .0068 * smoothstep(hh / .040); V.append(rest_ + n_ * lift[:, None]); R.append(np.arange(k, k + n)); k += n
        P = V[-1]; last = R[-1]
        for down, out in ((-.0004, -.0011), (.0045, -.0016), (.0165, -.0018)): V.append(P + ax * down + o * out); R.append(np.arange(k, k + n)); k += n  # cut and turned in once: a rim as thick as the leather, open all round
        Q = [F]; a0 = F[np.nonzero((F == lp[0]).any(1) & (F == lp[1]).any(1))[0][0]].tolist(); same = a0[(a0.index(lp[0]) + 1) % 4] == lp[1]
        for a, q in zip(R[:-1], R[1:]): p = np.stack([a, np.roll(a, -1), np.roll(q, -1), q], 1); Q.append(p[:, ::-1] if same else p)
        V = np.concatenate(V); s.gloveR = R; s.put("glove", V, np.concatenate(Q), GLOVE, 0, 1, .8); full2 = T.Body(V, np.concatenate(Q))
        ip = int(np.argmin(np.abs(np.angle(np.exp(1j * (ph - np.pi)))))); ps = [V[r_[ip]] for r_ in R[1:7]]; c1 = (ps[2] + ps[3]) / 2; e_, n_, _c = full2.dist(c1[None], 6); n_ = n_[0] * np.sign(n_[0] @ (c1 - c0 + ax * ((c0 - c1) @ ax))); s.put("glovebutton", *button(c1 + n_ * .0012, n_, .0046), "#3a3632", 0, 0, .4)
        sl = np.array([p + (p - c0 - ax * ((p - c0) @ ax)) * .0 for p in ps]); side = np.cross(ax, n_); side /= np.linalg.norm(side); Lw = []
        for sg in (-1, 1): Lw.append(tube(full2.drop(sl + side * .0016 * sg, .0006, 3), .0007, 5))
        v, F_ = join(Lw); s.put("gloveslit", v, F_, "#3f3e3b", 0, 0, .8)

    # ---------------------------------------------------------------- under the coat
    def trousers(s, frames=40):
        b, J = s.b, s.J; g = T.Garment("trousers"); V = b.V; zc = V[(np.abs(V[:, 0]) < .004) & (b.bone(("Hips", "UpperLeg")) > .5)][:, 2].min(); s.zc = zc; ids = {}
        nl, nc = 64, 46; zs = np.concatenate([np.linspace(1.235, zc + .012, 22), np.linspace(zc - .004, .405, nl - 21)]); u = np.linspace(0, 1, nc + 1)
        for q, S in ((1, "Left"), (-1, "Right")):
            sel = (b.bone((S + "UpperLeg", S + "LowerLeg", S + "Foot")) + .5 * b.bone(("Hips",)) > .45) & (V[:, 0] * q > -.004); VV = V[sel]; X = []
            def ring(z):
                m = np.abs(VV[:, 2] - z) < .006; P = VV[m][:, :2]; c = (P.min(0) + P.max(0)) / 2; return c, T.hull_radius(P, c)
            zz = np.arange(.38, zc + .001, .012); C0, R0 = zip(*[ring(z) for z in zz]); C0, R0 = np.array(C0), np.array(R0); R0 = np.concatenate([R0, R0[:, :1]], 1)
            for z in zs:
                zq = min(z, zc - .004); i = np.clip((zq - zz[0]) / .012, 0, len(zz) - 1.001); k = int(i); w = i - k; c = C0[k] * (1 - w) + C0[k + 1] * w; R = R0[k] * (1 - w) + R0[k + 1] * w
                off = lin(z, [.40, .47, .56, .70, .93, 1.10, 1.24], np.array([.006, .008, .010, .013, .013, .012, .009]) * np.array([1, s.LOOSE, s.LOOSE, s.LOOSE, s.LOOSE, 1, 1])); ph = q * (-np.pi / 2 + 2 * np.pi * u); th = (ph + np.pi) % (2 * np.pi) - np.pi
                r = np.interp(th, np.append(T.TH, np.pi), R) + off * np.where(np.abs(ph) > np.pi * 1.0, 1, 1); leg = np.stack([c[0] + r * np.sin(ph), c[1] - r * np.cos(ph), np.full(nc + 1, z)], 1)
                if z > zc:
                    tr = s.tr.p(q * np.pi * u, z, off); w = smoothstep((z - zc) / .125); p = leg * (1 - w) + tr * w; p[[0, -1], 0] = 0
                else: p = leg
                X.append(p)
            X = np.array(X); X = b.push(X, .007); X[zs > zc, 0, 0] = 0; X[zs > zc, -1, 0] = 0; ids[S] = g.add(S + "Leg", X, long=1.085)
            low = zs <= zc; g.sew(ids[S][low, 0], ids[S][low, -1])
        up = zs > zc - .001
        for e in (0, -1): g.sew(ids["Left"][up, e], ids["Right"][up, e])
        for S in ids:
            g.pin[S] = (np.concatenate([ids[S][:2].ravel(), ids[S][-3:].ravel()]), 1.0)
        s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()]))
        if s.pose == "a": return s.tucked()  # the coat is hung over the narrow draft, the cloth itself is the plain pair
        D, V = f.drape("h_trousers_" + s.pose, g, s.M, [(s.b1.V, s.b1.F)], frames=frames, quality=6, bend=.018, gsm=.32); s.gt = g; g.ids = ids; D["F"] = f.outward(D, V, g, s.J2); s.Vt, s.Dt = V, D; W, F = f.weld(D, V); s.P.put("trousers", W, F, "#383a3a", .0016, 1, .9)

    def boots(s):
        for S in ("Left", "Right"):
            B = boots.Boot(s.b, s.J, s.Tp, S); B.wear = True; v0 = .555; lac = lambda v: smoothstep((v - v0 + .175) / .03); us = np.unique(np.round(np.concatenate([np.linspace(-1, 1, 45), [-.076, -.066, -.058, -.050, -.025, .025, .050, .058, .066, .076]]), 4))
            u, v = np.meshgrid(us, np.linspace(0, 1, 101)); a = np.abs(u); G = B.p(u, v, lac(v) * (-.0030 * smoothstep((.060 - a) / .010) + .0010 * np.exp(-((a - .068) / .007) ** 2)))  # the shaft stands open over a tongue
            for k, h in ((1, .55), (0, 0.0)): c = G[k + 1].mean(0); G[k] = c + (G[k + 1] - c) * h + B.f * (.0018 if k else .0026)
            X, Fb = closed(boots.toe(G)); s.put(S + "Boot", X, Fb, "#2a1c15", .002, 1, .42)
            for i, (V, F, n) in enumerate(boots.sole(B)): s.put(f"{S}Sole{i}", V, F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)
            L, Le = [], []; rows = np.linspace(v0 - .155, .975, 12); ue = .088
            for k, v in enumerate(rows):  # brass eyelets, straight bars across the gap, crossings between them
                for sg in (-1, 1): p = B.p(np.array([sg * ue]), np.array([v]), .0008)[0]; q = B.p(np.array([sg * ue, sg * (ue + .02)]), np.array([v, v]), .0008); r = B.p(np.array([sg * ue]), np.array([v + .012]), .0008)[0] - p; r /= np.linalg.norm(r); x = q[1] - q[0]; x -= r * (x @ r); x /= np.linalg.norm(x); e = np.linspace(0, 2 * np.pi, 9)[:-1]; Le.append(tube(p + np.cos(e)[:, None] * r * .0030 + np.sin(e)[:, None] * x * .0030, .0009, 4, True))
            z = np.linspace(-1, 1, 11); rs = .0019; up_ = lambda o: .0006 + .0030 * (1 - z ** 6) + o * np.exp(-(z / .30) ** 2)  # a round cord, crossed from eyelet to eyelet, one over the other
            L.append(tube(B.p(z * ue, np.full(11, rows[0]), up_(0)), rs, 6))
            for k in range(len(rows) - 1):
                for sg in (1, -1): L.append(tube(B.p(sg * z * ue, rows[k] + (rows[k + 1] - rows[k]) * (z + 1) / 2 + .0016 * np.sin(z * 2 + k * 1.7), up_(.0021 * sg * (-1) ** k + .0021)), rs, 6))
            kn = B.p(np.array([0.0]), np.array([rows[-1]]), .0062)[0]; e_ = B.p(np.array([-.05, .05]), np.array([rows[-1]] * 2), .0062); sx = (e_[1] - e_[0]) / np.linalg.norm(e_[1] - e_[0]); fw = np.cross(sx, [0, 0, 1.0]); fw *= np.sign(fw @ B.f); dn = np.array([0, 0, -1.0])
            L.append(tube(B.p(z * ue, np.full(11, rows[-1]), up_(.0010)), rs, 6)); a_ = np.linspace(0, 2 * np.pi, 13)[:-1]; L.append(tube(kn + sx * (np.cos(a_) * .0042)[:, None] + dn * (np.sin(a_) * .0050)[:, None] + fw * (.0012 * np.sin(2 * a_))[:, None], .0021, 6, True))
            for sg, lp, en in ((1, .040, .058), (-1, .033, .070)):  # tied in a bow that has slipped to one side
                w_ = np.linspace(0, 1, 15); lo = np.stack([np.sin(np.pi * w_) ** .8 * lp * .62 * (1 if sg > 0 else .9), (1 - np.cos(2 * np.pi * w_)) / 2 * lp + .010 * np.sin(2 * np.pi * w_)], 1); L.append(tube(kn + sx * (sg * lo[:, 0])[:, None] + dn * (lo[:, 1] * .85)[:, None] + fw * (.0015 + .0040 * np.sin(np.pi * w_))[:, None], rs, 6)); w_ = np.linspace(0, 1, 10); L.append(tube(kn + sx * (sg * (.004 + .013 * w_ ** .7))[:, None] + dn * (en * w_)[:, None] + fw * (.0010 + .0034 * np.sin(np.pi * w_ * .9))[:, None], rs, 6))
            v, F = join(L); s.put(S + "Laces", v, F, "#1c1815" if S == "Left" else "#8d7c5c", 0, 0, .7); v, F = join(Le); s.put(S + "Eyelets", v, F, BRASS, 0, 0, .4, 1.0)
            for k in (-1, 1): s.put(f"{S}Facing{k}", *tube(B.p(np.full(24, k * .118), np.linspace(v0 - .19, 1.0, 24), .0006), .0010, 5), "#1f1510", 0, 0, .5)  # stitching of the eyelet stay

    def waistcoat(s):
        b, J = s.b, s.J; hem = lambda a: np.interp(a, [0, 10, 40, 95, 180], [1.120, 1.100, 1.140, 1.155, 1.155]) - s.WLONG
        g = C.coat(b, s.tr, J, d=.0080, pad=.001, wide=-.050, hem=hem, flare=flat(.02), folds=(0, 0, 0), belt=False, overlap=(.012, .012), sleeves=False, vent=1.0, zk=1.215, zh=1.05, zwaist=1.135, nl=20, ease_hip=.012, ease_waist=.004, ease_free=.008, vopen=s.WOPEN, zbreak=1.292, neck_open=.0)
        D, V = f.drape("h_waist_" + s.pose, g, s.M, [(s.b1.V, s.b1.F)], frames=24, quality=6, bend=.05, gsm=.35); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); D["F"] = f.outward(D, V, g, s.J2); s.Dw = D; W, F = f.weld(D, V); s.waistF = F; s.gw, s.Vw = g, V; V = s.gape(V) if s.pose == "a" else V; s.Vw = V; W, F = f.weld(D, V); s.P.put("waistcoat", W, F, TOB, .0036, 1, .85)
        L = []
        G = V[g.ids["LeftF"]]
        for z in np.linspace(1.350, 1.190, 5):
            r = np.abs(g.panels["LeftFront"]["X"][:, 0, 2] - z).argmin(); p = G[r, 1]; n = T.Body(W, F).dist(p[None])[1][0]; L.append(button(p + n * .003, n, .0075))
        v, F2 = join(L); s.P.put("wbuttons", v, F2, "#3a2f24", 0, 0, .4)

    def gape(s, V):
        """She has lost eleven kilos since it was cut: from the top button up the front edges stand a finger's width off the shirt."""
        V = V.copy()
        for S in ("Left", "Right"):
            i = s.gw.ids[S + "F"]; X = V[i]; arc = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); z = X[..., 2]; h = .0150 * smoothstep((z - 1.300) / .075) * (1 - smoothstep((z - 1.455) / .045)) * np.exp(-(arc / (.050 + .012 * (S == "Right"))) ** 2) * (1.15 if S == "Left" else .9); n = np.array([0, -1.0, 0]) + .35 * np.array([1.0 if S == "Left" else -1.0, 0, 0]); V[i] = X + (n / np.linalg.norm(n)) * h[..., None]
        return V

    def shirt(s):
        """Linen: what shows between the lapels, the soft collar, and the rolled right sleeve."""
        if s.pose == "a": return s.oneshirt()
        b, J = s.b, s.J; V, N = b.V, b.N; m = (N[:, 1] < -.15) & (V[:, 1] < .0) & (V[:, 2] > 1.15) & (V[:, 2] < 1.62) & (np.abs(V[:, 0]) < .16) & (b.bone(("Arm", "Hand", "Head", "Jaw")) < .4); P2, y2 = V[m][:, [0, 2]], V[m][:, 1]; tf = cKDTree(P2); L = []
        def front(x, z):
            d, i = tf.query(np.stack([x, z], -1).reshape(-1, 2), k=20); y = y2[i]; w = (y < y.min(1, keepdims=True) + .008) / (d + .002) ** 2; return ((y * w).sum(1) / w.sum(1)).reshape(x.shape)
        nz, nx = 64, 22; c = np.linspace(0, 1, nx); v = np.linspace(0, 1, nz)[:, None]
        for q in (1, -1):  # two fronts and a placket, open at the throat, the collar stud hangs from its hole
            top = 1.538 + .30 * np.maximum(c * .105 - .012, 0) ; zz = 1.215 + (top - 1.215) * v; sl = .0015 + .024 * smoothstep((zz - 1.425) / .115) - .009 * (1 - smoothstep((zz - 1.40) / .05)); sl = sl - .013 * (1 - smoothstep((zz - 1.418) / .012)); xx = q * (sl + (.134 - sl) * c ** 1.1) + .004; k = c[None] * .105; plc = .0013 * smoothstep((.026 - k) / .002); X = np.stack([xx, np.zeros_like(xx), zz], -1); wr = .0024 * noise((X * [1, 1, .30]).reshape(-1, 3), .034, 21 + q).reshape(xx.shape) * smoothstep(k / .03); y = front(xx, zz)
            for _ in range(6): y[1:-1, 1:-1] = .2 * (y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:] + y[1:-1, 1:-1])
            X[..., 1] = y - (.0060 + (.0016 if q > 0 else 0) + plc + wr); L.append((X.reshape(-1, 3), (T.grid_faces(nz, nx) if q < 0 else T.grid_faces(nz, nx)[:, ::-1]).tolist()))
        vs, Fs = join(L); s.put("shirt", vs, np.array(Fs), LINEN, .001, 0, .8)
        # collar: a stand round the neck and two soft leaves, one tired
        n = 72; ph = np.linspace(-1, 1, n); th = ph * 158 * DEG; R = []; neck = (b.bone(("Neck", "Head", "UpperChest", "Shoulder")) > .5)
        base = []
        for a in th:  # around the neck, back = 0
            z = 1.560 - .034 * (1 - np.cos(a)) / 2 * 1.55; c = np.array([0, lerp1(z, 1.50, 1.60, .000, -.022), z]); d = np.array([np.sin(a), np.cos(a), 0]); q = V[neck & (np.abs(V[:, 2] - z) < .008)] - c; h = q @ d; side = np.abs(q @ np.array([d[1], -d[0], 0])) < .010; base.append(c + d * (min(h[side].max() if side.any() else .06, .075) + .004))
        base = np.array(base); 
        for _ in range(6): base[1:-1] = .25 * base[:-2] + .5 * base[1:-1] + .25 * base[2:]
        o = np.stack([np.sin(th), np.cos(th), np.zeros(n)], 1); up = np.array([0, 0, 1.0]); f1 = np.abs(ph); bk_ = smoothstep((f1 - .40) / .28); leaf = (.040 + .028 * f1 ** 3) * (.20 + .80 * bk_); rows = [base - up * .006, base + up * .012, base + up * .030 + o * .0012, base + up * .0352 + o * .0028]
        tip = np.sign(ph)[:, None] * np.array([1.0, 0, 0]) * (f1 ** 6)[:, None] * .022
        for t in (.25, .5, .75, 1.0): rows.append(base + up * (.035 - leaf * t * (.92 if t < 1 else .95))[:, None] + o * (.0040 + (.0125 * t ** .8 + .004 * np.sin(ph * 5 + 1) * t) * (.2 + .8 * bk_))[:, None] + tip * t - np.array([0, .010, 0]) * (f1 ** 5 * t)[:, None])
        X = np.array(rows); kq = np.array([0, 0, 0, 0, .06, .30, .66, 1.0])[:, None] * (smoothstep((f1 - .80) / .20) * (ph < 0))[None]; X = X + kq[..., None] * (np.array([-.0035, -.0120, .0085]))  # the right point has gone limp and turns up
        s.put("scollar", X.reshape(-1, 3), T.grid_faces(len(rows), n), LINEN, .0011, 1, .75)
        s.rsleeve()

    def oneshirt(s):
        """The very shirt she wears without the coat, collar and cuff and all. Only its right upper arm is the gathered piece that shows in the torn armhole; the glove goes over the cuff."""
        import plain, gear; U = gear.Under; old = s.__dict__.get("tag"); s.SH, s.OPEN, s.DEEP, s.tag = U.SH, U.OPEN, U.DEEP, "scholar_a"; d0 = len(s.drafts); plain.Plain.plain_shirt(s); del s.drafts[d0:]; gear.opened(s); plain.cuffed(s, slim=.30, split=.95); plain.Plain.collar_on(s)
        if old is not None: s.tag = old
        r = s.gs.panels["RightSleeve"]["id"]; D = s.Ds; D["F"] = D["F"][~((D["F"] >= r.min()) & (D["F"] <= r.max())).all(1)]; W, F = f.weld(D, s.Vs); s.P.pop("pshirt"); s.P.put("shirt", W, F, LINEN, .0012, 1, .85); s.hole_ = cKDTree(W).query(np.asarray(s.Vs, float)[r[0]])[1]; s.ring_ = W[s.hole_]; s.rsleeve()
        e, w = s.J2["LeftLowerArm"], s.J2["LeftHand"]; ax = (w - e) / np.linalg.norm(w - e); G, FG, *q = s.P["glove"]; G = np.array(G, float); u = (w - G) @ ax; m = u > -.006; C = s.cuffC; B = T.Body(C.reshape(-1, 3), T.grid_faces(*C.shape[:2])); c = w - ax * u[:, None]; o = G - c; o /= np.linalg.norm(o, axis=1)[:, None]; k = B.t.query(c + o * .034, 6)[1]; out = ((B.V[k] - c[:, None]) * o[:, None]).sum(2).max(1); need = s.gloveband(G, w, ax, u, o, m, out); s.P["glove"] = (G + o * need[:, None], FG, *q); t = cKDTree(G)
        R = s.gloveR; X = np.array(s.P["glove"][0], float); out_, rim = R[:-3], X[R[-4]]; Y = np.stack([X[r] for r in out_[::-1]]); l_ = np.cumsum(np.concatenate([np.zeros((1, len(rim))), np.linalg.norm(np.diff(Y, axis=0), axis=2)]), axis=0); o_ = rim - (w - ax * ((w - rim) @ ax)[:, None]); o_ /= np.linalg.norm(o_, axis=1)[:, None]
        for r, d_, h_ in zip(R[-3:], (.0004, .0050, .0170), (.0016, .0025, .0026)): X[r] = np.stack([[np.interp(d_, l_[:, c], Y[:, c, k_]) for k_ in range(3)] for c in range(len(rim))]) - o_ * h_  # the turned edge follows the wall it is glued to
        X[R[-3]] += ax * -.0002; s.P["glove"] = (X, *s.P["glove"][1:])
        for nm in ("glovebutton", "gloveslit"): V, F, *a = s.P[nm]; V = np.asarray(V, float); i = t.query(V.mean(0) if nm == "glovebutton" else V)[1]; s.P[nm] = (V + o[i] * need[i][..., None] if nm == "gloveslit" else V + o[i] * need[i], F, *a)

    def gloveband(s, G, w, ax, u, o, m, out):
        """How far every point of the glove's cuff has to move so that it becomes one even, slightly flared band that stands off the shirt cuff all round."""
        r = ((G - (w - ax * u[:, None])) * o).sum(1); a1 = np.array([0, -1.0, 0]); a1 -= ax * (a1 @ ax); a1 /= np.linalg.norm(a1); ph = np.arctan2(o @ np.cross(ax, a1), o @ a1); N = 48; g = np.linspace(-np.pi, np.pi, N + 1)[:-1]; ang = lambda a: np.abs(np.angle(np.exp(1j * a))); R = s.gloveR
        def loop(v, i, q=.85): return np.array([(lambda k: np.quantile(v[i][k], q) if k.any() else np.nan)(ang(ph[i] - a) < .16) for a in g])
        def fill(v): k = np.isfinite(v); return np.interp(g, g[k], v[k], period=2 * np.pi)
        def soft(v, n):
            for _ in range(n): v = .25 * np.roll(v, 1) + .5 * v + .25 * np.roll(v, -1)
            return v
        i0 = np.nonzero((u > -.016) & (u < -.004))[0]; i1 = np.nonzero(m & (u > .018) & (u < .050))[0]; base = soft(fill(loop(r, i0, .5)), 5); lim = soft(fill(loop(out, i1, 1.0)), 2); hem = np.maximum(soft(lim, 14) + .0046, lim + .0036); k = smoothstep((u + .010) / .030); lin = np.interp(ph, g, base, period=2 * np.pi) * (1 - k) + np.interp(ph, g, hem, period=2 * np.pi) * k + .0024 * np.maximum((u - .020) / .030, 0) ** 1.5 + .0007 * np.sin(ph * 2 + u * 40 + 1)
        return np.where(m, (lin - r) * smoothstep((u + .010) / .012), 0)

    # ---------------------------------------------------------------- the coat
    @staticmethod
    def skirt(q, a, z, t):
        """How the skirt of the coat hangs, as a sculptor would set it: a (degrees) runs from the front round the own side of each half, z is the height, t the hips under it. Returns points and how much they count.
        The cloth lies on the seat, spans it and from there falls outwards in a straight line, so that the hem is as wide as the shoulders. The pleats that are sewn down under the belt open into two deep folds on her left;
        on her right, where only one panel is left, the wool swings out behind the leg in one S and shows its lining."""
        I = np.interp; S = smoothstep; sg = 1 - 2 * q; zs = np.maximum(z, 1.045); rad = sg * a * DEG; c = t.c(zs); hull = sum(w * t.r(rad + x * DEG, zs) for x, w in ((-24, .14), (-12, .22), (0, .28), (12, .22), (24, .14))); d = np.clip((1.045 - z) / .795, 0, 1.25)
        pipe = lambda p: 2 * np.abs(np.cos(np.pi * p)) ** 1.25 - 1  # round outside and sharp inside, like cloth over a rope
        calm = 1 - np.exp(-((a - 180) / 15.0) ** 2) * S((z - .700) / .10)  # down to the vent the two halves are one piece
        if q == 0:
            w = a + 2.6 * np.sin(z * 5.3 + a / 38.0) * S((a - 30) / 40) * calm; p = PchipInterpolator([-30, 22, 47, 71, 95, 119, 141, 164, 187, 212], [-.7, 0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4])(w)
            A = I(a, [-14, 22, 47, 71, 95, 119, 141, 164, 187, 205], [.004, .010, .014, .021, .031, .056, .062, .056, .036, .018]); z0 = I(a, [-14, 47, 71, 95, 119, 141, 164, 187], [.82, .82, .90, .94, 1.04, 1.01, .96, .92]); G = np.clip((z0 - z) / (z0 - .25), 0, 1.1) ** .90
            o = I(a, [-15, 0, 20, 50, 80, 100, 130, 160, 180, 200], [.030, .034, .045, .082, .112, .116, .116, .112, .108, .108]) * d ** 1.08 + A * G * pipe(p) * calm; k = S((a - 14) / 30)
        else:
            e = I(z, [.08, .46, .60, .86, .925], [104, 100, 97, 96, 95]); p = PchipInterpolator([78, 101, 125, 151, 178, 205], [-.4, 0, .5, 1, 1.5, 2])(a + 2.0 * np.sin(z * 6.0) * calm); A = I(a, [96, 125, 151, 178], [.006, .036, .038, .020]); G = np.clip((.985 - z) / .46, 0, 1) ** 1.1
            o = I(a, [95, 130, 160, 180, 200], [.106, .108, .110, .108, .108]) * np.minimum(d, .74 + .10 * np.clip(d - .74, 0, 1)) ** 1.08 + A * G * pipe(p) * calm; o += (I(z, [.46, .60, .925], [.302, .302, .166]) - hull - .013 - I(e, [95, 130], [.106, .108]) * np.minimum(d, .74) ** 1.08).clip(0) * np.exp(-((a - e) / 24.0) ** 2) * S((z - .02) / .20); k = S((a - 97) / 12) + S((.945 - z) / .05) - S((a - 97) / 12) * S((.945 - z) / .05)
        r = hull + I(z, [.95, 1.045], [.013, .010]) + o; return np.stack([c[..., 0] + r * np.sin(rad), c[..., 1] - r * np.cos(rad), z], -1), k * S((1.045 - z) / .12)

    IRON = (((.088, -.045, 1.505), .046, 50), ((-.088, -.045, 1.505), .046, 50), ((.105, -.088, 1.425), .060, 30), ((-.105, -.088, 1.425), .060, 30), ((.182, .085, 1.385), .050, 40), ((.160, .095, 1.412), .046, 60), ((.030, .090, 1.330), .060, 12), ((-.176, .074, 1.396), .066, 110), ((-.190, -.034, 1.378), .040, 50), ((-.176, -.056, 1.423), .040, 50), ((.205, -.040, 1.440), .070, 70), ((.186, -.052, 1.375), .060, 60), ((.215, -.020, 1.500), .050, 40))
    SAG, TIGHT, CROSS = .037, .010, .004
    TAIL = staticmethod(lambda z: (np.interp(z, [.08, .46, .60, .86, .925], [104, 100, 97, 96, 95]), np.interp(z, [.08, .20, .34, .50, .64, .760, .785], [150, 156, 165, 177, 187, 190, 180])))  # the right half of the back: closed down to the vent, then it lies under the left half; its outer edge is one cut from the hip down, its end one point
    LAP = staticmethod(lambda z: (np.full_like(z, 95.0), np.interp(z, [.25, .60, .715, .785], [197, 198, 198, 180])))  # the left half laps over it by a hand's breadth from the vent on
    BITE = staticmethod(lambda a: .012 * smoothstep((a - 47) / 3) - .0035 * np.clip(a / 47, 0, 1))  # straight cut of the shears, with a step where she set them again
    BOOKAT = dict(z=.868, tilt=9, size=(.212, .276, .080))
    GAPE = staticmethod(lambda z: (.0170 - .0036 * np.cos(2 * np.pi * (z - 1.194) / .0625)) * smoothstep((1.470 - z) / .045) * smoothstep((z - 1.168) / .045))
    COAT = dict(d=.0075, hem=(lambda a: np.where(a < 95, .100 + .175 * (np.clip(a, 0, 95) / 95) ** .95, np.interp(a, [95, 120, 150, 180, 198], [.275, .290, .222, .140, .100])), lambda a: np.interp(a, [0, 90, 91, 97, 110, 120, 130, 140, 146, 152, 180], [.30, .30, .598, .590, .535, .470, .385, .280, .208, .130, .060])), fexp=(1.9, 1.6), flare=(lambda a: np.interp(a, [0, 35, 80, 180], [.006, .018, .110, .085]), lambda a: np.interp(a, [0, 90, 100, 130, 150, 165, 180], [.0, .03, .038, .072, .084, .085, .085])), sleeve=(1.0, .13), overlap=(.055, .030), neck_open=.35, vopen=(.052, .046), zbreak=1.165,
                sweep=(15, 6), short=(None, (14, .955, 1.0, BITE)), split=.731, seat=.0060, bfolds=((.0060, .017), (.0060, .009)), facing=.50, stiff=.40, folds=(6.5, .0030, .022), wide=(.031, .026), pad=.001, st=((.236, .012, 1.480), (.229, .012, 1.508)), cuff_ease=.030, ease_waist=.007, ease_above=.014, ease_hip=.003, sleeve_ease=.022, gape=GAPE, taper=(LAP, TAIL), skirt=skirt)

    CLOTH = dict(bend=.12, gsm=.65)

    def coat(s, frames=75, **kw):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); a = {**s.COAT, **kw}; col = [(rig.skin(m1.V, m1.W, s.M, m1.names), m1.F)]; t2 = T.Trunk(m2); g = C.coat(m2, t2, s.J, **a); D, V = f.drape("h_coat_" + s.pose, g, s.M, col, legs=.15, frames=frames, quality=8, **s.CLOTH); D["F"] = f.outward(D, V, g, s.J2)
        s.g, s.D = g, D; V = s.armhole(s.relax(V, s.IRON if s.pose == "a" else ())); V = s.setin(V) if s.pose == "a" else V; lay = s.cinch(V); V = lay(V); V = s.hug(V); V = s.drag(V) if s.pose == "a" else V; V = s.pleats(s.fall(V)) if s.pose == "a" else V; g, D = s.g, s.D; s.bookframe(V); V = s.dent(s.sway(V)) if s.pose == "a" else V; s.V = s.tight(s.strain(V)); W, F = f.weld(D, s.V)
        i = s.g.panels["RightFront"]["id"]; s.cuts["RightFront"] = (i[-1], np.tile([0, 0, -1.0], (i.shape[1], 1)), ((.030, 0, -.0036), (.041, -.0012, -.0062), (.024, -.0034, -.0054), (.038, -.0024, -.0082), (.027, -.0052, -.0064), (.045, -.0034, -.0088), (.060, -.0062, -.0100))); s.P.put("coat", W, F, WOOL, .0038, 1, .9); s.P.inside("coat", "#46442f"); s.W, s.F = W, F; s.dye(); s.lapels(); s.turnback(); s.back(); s.belt(); s.buttons(); s.cuff(); s.flaps()

    def dye(s):
        W = s.W; b = T.Body(W, s.F); z = W[:, 2]; n1, n2 = noise(W, .22, 41), noise(W, .05, 42); rgb = np.tile(hexc("#232427"), (len(W), 1)) * (1 + .10 * n1 + .06 * n2)[:, None]
        fade = smoothstep((b.N[:, 2] - .25) / .5) * smoothstep((z - 1.38) / .12); rgb = rgb * (1 - .45 * fade[:, None]) + hexc("#45433a") * .45 * fade[:, None]
        seam = np.zeros(len(W)); t = T.cKDTree(np.concatenate([s.V[s.D["sew"][:, 0]]])); d, _i = t.query(W); seam = np.exp(-(d / .010) ** 2) * (.6 + .4 * n2); rgb = rgb * (1 - .55 * seam[:, None]) + hexc("#4c4b36") * .55 * seam[:, None]
        mud = smoothstep((.42 + .12 * n1 + .05 * n2 - z) / .34); rgb = rgb * (1 - .62 * mud[:, None]) + hexc("#4b4134") * .62 * mud[:, None]; salt = np.exp(-((z - (.44 + .11 * n1 + .03 * n2)) / .012) ** 2); rgb = rgb * (1 - .30 * salt[:, None]) + hexc("#8d8674") * .30 * salt[:, None]; s.P.paint("coat", np.clip(rgb, 0, 1))

    def panel(s, name):
        """Grid of a simulated panel and its outward normals."""
        X = s.V[s.g.panels[name]["id"]]; du, dv = np.gradient(X, axis=1), np.gradient(X, axis=0); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
        c = X.mean((0, 1)); o = X - c * [0, 0, 1] - [0, 0, 0]; o[..., 2] = 0
        if (n * o).sum() < 0: n = -n
        return X, n

    def on(s, X, N, row, arc, h):
        """Point on a panel: fractional row, distance along the row from its first edge, height above the cloth."""
        row = np.clip(row, 0, len(X) - 1.001); i = int(row); w = row - i; A = X[i] * (1 - w) + X[i + 1] * w; n = N[i] * (1 - w) + N[i + 1] * w; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))); p = np.array([np.interp(arc, l, A[:, k]) for k in range(3)]); q = np.array([np.interp(arc, l, n[:, k]) for k in range(3)]); return p + q / np.linalg.norm(q) * h

    def lapels(s):
        """Pressed flat by years of an iron: a straight outer edge, one notch, one soft roll."""
        va = s.g.va
        for S, wmax, peak, r1 in (("Left", .132, 5.2, va + 8), ("Right", .112, 4.4, va + 7)):  # where the old collar was cut off the lapel ends in one straight cut that runs up to its peak
            X, N = s.panel(S + "Front"); r0 = 6.6; ns = 14; nf = 6; ts = np.linspace(0, 1, 37); nt = len(ts) - 1; G = np.zeros((nt + 1, ns + 1, 3)); h = np.zeros((nt + 1, ns + 1)); iron = lambda A, k, ax: [A := np.moveaxis((lambda q: np.concatenate([q[:1], .25 * q[:-2] + .5 * q[1:-1] + .25 * q[2:], q[-1:]]))(np.moveaxis(A, ax, 0)), 0, ax) for _ in range(k)][-1]
            for i, t in enumerate(ts):
                w = wmax * np.interp(t, [0, .06, .30, .60, .85, 1], [1.0, .985, .84, .57, .27, .012]); up = -peak * np.interp(t, [0, .16, .42], [1.0, .62, 0])
                for j, u in enumerate(np.linspace(0, 1, ns + 1)): G[i, j] = s.on(X, N, r0 + t * (r1 - r0) + up * u ** 1.15, u * w, 0); h[i, j] = .0050 + .0062 * np.sin(np.pi * min(u * 3.2 + .16, 1)) * np.exp(-u * 3.0) + (.0030 * u + .0060 * u ** 3 * (.75 + .25 * np.sin(5 * t + (S == "Left")))) * np.interp(t, [0, .75, 1], [1, .8, .15])
            G = iron(iron(G, 14, 1), 60, 0); SF = s.surface("coat"); need = 0 * h; nn = SF.dist(G.reshape(-1, 3), 8)[1].reshape(G.shape); nn = iron(iron(nn, 10, 1), 20, 0); nn /= np.linalg.norm(nn, axis=2)[..., None]
            for _ in range(10):  # the iron rides over every ripple of the cloth below
                e = SF.dist((G + nn * need[..., None]).reshape(-1, 3), 8)[0].reshape(h.shape); need = np.maximum(need + np.maximum(h - e, 0), 0); need = np.maximum(iron(iron(need, 3, 0), 2, 1), need - .0008)
            P = G + nn * need[..., None]; P = iron(iron(P, 4, 0), 2, 1); d = P[:, 1] - P[:, 0]; d = iron(d / np.linalg.norm(d, axis=1)[:, None], 12, 0); d /= np.linalg.norm(d, axis=1)[:, None]; n0 = nn[:, 0]; rho = .0052 * np.interp(ts, [0, .9, 1], [1, .9, .4]); c = P[:, 0] - n0 * rho[:, None]; R = np.stack([c - d * (rho * np.cos(q))[:, None] + n0 * (rho * np.sin(q))[:, None] for q in np.radians(np.linspace(-65, 72, nf))], 1); G = np.concatenate([R, P], 1)  # and the front rolls over into it
            s.P.put("lapel" + S, G.reshape(-1, 3), T.grid_faces(nt + 1, nf + ns + 1), WOOL, .0052, 1, .9); s.__dict__.setdefault("flat", {})["lapel" + S] = (P.reshape(-1, 3), T.grid_faces(nt + 1, ns + 1))  # what lies on it does not feel the roll

    BW, BT, PADS, BOARD = .047, .0042, (.020, .037), .0140

    def cinch(s, V, n=200):
        """Lay the belt's inner face round the coat: tight at the waist, hanging lower on her left where the book pulls.
        Returns a function that presses cloth inside it, with a soft bulge above and below."""
        loop = belt_loop(s.g, V); L = resample(np.vstack([loop, loop[:1]]), n + 1)[:-1]
        for _ in range(34): L = .25 * np.roll(L, 1, 0) + .5 * L + .25 * np.roll(L, -1, 0)
        c = L.mean(0); a = np.arctan2(L[:, 1] - c[1], L[:, 0] - c[0]); L[:, 2] = c[2] + .006 - s.SAG * (.5 + .5 * np.cos(a + .10)) ** 1.6
        t = np.roll(L, -1, 0) - np.roll(L, 1, 0); o = np.cross(t, [0, 0, 1.0]); o /= np.linalg.norm(o, axis=1)[:, None]; o *= np.sign(((L - c) * o).sum(1).mean()); kt = cKDTree(L[:, :2])
        def frame(P): _d, i = kt.query(P[:, :2]); return i, (P - L[i])[:, 2], ((P - L[i]) * o[i]).sum(1)
        u = np.unique(s.D["F"]); u = u[np.abs(V[u, 2] - c[2]) < .12]; i, z, h = frame(V[u]); m = (np.abs(h) < .045) & (np.abs(z) < s.BW / 2 + .004); E = np.full(n, np.nan)
        for k in range(n):
            q = m & (np.minimum((i - k) % n, (k - i) % n) <= 2)
            if q.any(): E[k] = np.quantile(h[q], .70)
        E = np.interp(np.arange(n), np.nonzero(np.isfinite(E))[0], E[np.isfinite(E)])
        for _ in range(30): E = .25 * np.roll(E, 1) + .5 * E + .25 * np.roll(E, -1)
        E = E - s.TIGHT; P = L + o * (E - .0005)[:, None]; H_ = P[ConvexHull(P[:, :2]).vertices]; area = lambda Q: np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - Q[:, 1] * np.roll(Q[:, 0], -1))  # a belt under tension runs straight over every hollow
        if area(H_) * area(P) < 0: H_ = H_[::-1]
        L = resample(np.vstack([H_, H_[:1]]), n + 1)[:-1]; L = np.roll(L, -int(np.argmin(np.linalg.norm(L[:, :2] - P[0, :2], axis=1))), 0)
        for _ in range(12): L = .25 * np.roll(L, 1, 0) + .5 * L + .25 * np.roll(L, -1, 0)
        a = np.arctan2(L[:, 1] - c[1], L[:, 0] - c[0]); L[:, 2] = c[2] + .006 - s.SAG * (.5 + .5 * np.cos(a + .10)) ** 1.6
        t = np.roll(L, -1, 0) - np.roll(L, 1, 0); o = np.cross(t, [0, 0, 1.0]); o /= np.linalg.norm(o, axis=1)[:, None]; o *= np.sign(((L - c) * o).sum(1).mean()); kt = cKDTree(L[:, :2]); E = np.zeros(n); s.L, s.oL = L, o
        def lay(V):
            V = V.copy(); u = np.nonzero(np.abs(V[:, 2] - c[2]) < .14)[0]; i, z, h = frame(V[u]); ok = np.abs(h) < .055; z = np.abs(z); k = 1 - smoothstep((z - s.BW / 2 - .001) / .034); k2 = 1 - smoothstep((z - s.BW / 2 - .001) / .014); q = np.maximum(h - E[i], 0); V[u] -= o[i] * np.where(ok, q * k + .0035 * k2 * (q > 0), 0)[:, None]; return V
        return lay

    def rawedges(s):
        """Last of all the shears: until now every tool wanted whole squares of cloth."""
        W, F, *q = s.P["coat"]; V, F, mix = shears(W, F, s.V, s.cuts); s.P["coat"] = (V.astype(np.float32), F, *q); c = s.P.vc.get("coat")
        if c is not None and len(mix): a, b, k = (np.array(x) for x in zip(*mix)); s.P.vc["coat"] = tuple(None if x is None else np.concatenate([x, x[a.astype(int)] * (1 - k).reshape((-1,) + (1,) * (x.ndim - 1)) + x[b.astype(int)] * k.reshape((-1,) + (1,) * (x.ndim - 1))]) for x in c)

    def tight(s, V):
        """Nothing of the coat may stand in the belt: a tight belt presses every seam flat. The half that lies underneath gives way a little more."""
        V = V.copy(); kt = cKDTree(s.L[:, :2]); o = s.oL
        for n in s.g.panels:
            if "Sleeve" in n: continue
            i = np.unique(s.g.panels[n]["id"]); i = i[np.abs(V[i, 2] - s.L[:, 2].mean()) < .10]; k = kt.query(V[i, :2])[1]; q = V[i] - s.L[k]; h = (q * o[k]).sum(1); d = np.maximum(np.abs(q[:, 2]) - s.BW / 2 - .003, 0); lim = -.0044 - .0034 * n.startswith("Right") * (1 - smoothstep(d / .014)) + 1.9 * d + 14 * d ** 2; V[i] -= o[k] * (np.maximum(h - lim, 0) * (np.abs(h) < .06))[:, None]
        return V

    def sway(s, V):
        """Cloth never hangs along a ruler: the long front edge swings out over the thigh and in below the knee; the lead in the hem pulls the last two hands straight."""
        i = s.g.panels["LeftFront"]["id"]; X = V[i]; l = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), 1)], 1); z = X[..., 2]; k = (.024 * np.exp(-((z - .800) / .120) ** 2) - .017 * np.exp(-((z - .505) / .105) ** 2)) * np.exp(-(l / .125) ** 2) * smoothstep((1.12 - z) / .10); V = V.copy(); V[i] = X + k[..., None] * np.array([-.62, -.95, 0]); return V

    def setin(s, V):
        """The left sleeve, cut and set in like a tailor would: a rounded padded head that rises out of the seam, a loose tube on a bent arm, and few folds with a reason: two that hang from the armpit in front, two behind, two where the elbow bends, one break above the turned cuff."""
        V = V.copy(); I = s.g.panels["LeftSleeve"]["id"]; X = V[I]; m, n = X.shape[0] - 1, X.shape[1] - 1; e0, e1, e2 = (s.J2[k] for k in ("LeftUpperArm", "LeftLowerArm", "LeftHand")); un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
        A = X[0].copy(); A[-1] = A[0] = (A[0] + A[-1]) / 2; B = A.copy()  # the armhole: an even arch instead of a peak
        for _ in range(9): B[1:-1] = .25 * B[:-2] + .5 * B[1:-1] + .25 * B[2:]; B[0] = B[-1] = .25 * B[1] + .25 * B[-2] + .5 * B[0]
        c = B[:-1].mean(0); B = c + (B - c) * 1.030; B[:, 0] += .004 * np.exp(-((np.arange(n + 1) - n / 2) / 4.5) ** 2); d = B - A; t = cKDTree(A[:-1])
        for S in ("LeftFront", "LeftBack"):  # the body of the coat goes with it
            i = s.g.panels[S]["id"]; P = V[i].reshape(-1, 3); q, k = t.query(P, 5); w = 1 / (q + .002) ** 2; w /= w.sum(1, keepdims=True); V[i] = (P + (d[:-1][k] * w[..., None]).sum(1) * (1 - smoothstep((q[:, 0] - .004) / .060))[:, None]).reshape(V[i].shape)
        d1, d2 = un(e1 - e0), un(e2 - e1); L1 = np.linalg.norm(e1 - e0); fr = np.array([0, -1.0, 0]); ln = np.append(0, np.cumsum(np.linalg.norm(np.diff(X[:, :-1].mean(1), axis=0), axis=1))); Cx = X[:, :-1].mean(1); j1 = 13; s_end = L1 + (Cx[-1] - e1) @ d2; s1 = (Cx[j1] - e0) @ d1; sj = np.where(np.arange(m + 1) < j1, 0, s1 + (s_end - s1) * np.clip((np.arange(m + 1) - j1) / (m - j1), 0, 1))
        def axis(u):  # the arm's own line, bent over a hand's breadth at the elbow
            u = np.asarray(u, float); k = np.clip((u - L1 + .085) / .170, 0, 1)[..., None]; a, b = e1 - d1 * .085, e1 + d2 * .085; return (1 - k) ** 2 * a + 2 * k * (1 - k) * e1 + k ** 2 * b + d1 * np.minimum(u - L1 + .085, 0)[..., None] + d2 * np.maximum(u - L1 - .085, 0)[..., None]
        ph = np.linspace(-np.pi, np.pi, n + 1)  # 0 = outside of the arm, + = front, the seam lies underneath
        ph = ph if np.linalg.norm(X[j1, n * 3 // 4] - X[j1, n // 4] - 0) and (X[j1, n * 3 // 4] - X[j1, n // 4]) @ fr > 0 else -ph
        def ring(u, r):
            c = axis(u); t_ = un(axis(u + .004) - axis(u - .004)); dn = np.array([0, 0, -1.0]) - t_ * -t_[:, 2:]; c = c + dn * np.interp((u - s1) / (s_end - s1), [0, .35, 1], [0, .0030, .0095])[:, None]; out = np.array([1.0, 0, .15]); out = un(out - t_ * (t_ @ out)[..., None]); f_ = un(np.cross(t_, out)); f_ = f_ * np.sign(f_ @ fr)[..., None]; return c[:, None] + (out[:, None] * np.cos(ph)[..., None] + f_[:, None] * np.sin(ph)[..., None]) * r[..., None], out, f_
        u = sj[j1:]; v = (u - u[0]) / (u[-1] - u[0]); R0 = np.interp(v, [0, .12, .30, .45, .62, .80, 1], [.0555, .0550, .0545, .0550, .0530, .0495, .0490]); r = R0[:, None] * (1 + .045 * np.cos(2 * ph + .5)[None]) + .0050 * np.cos(ph + np.pi)[None] * np.interp(v, [0, .4, 1], [1, .7, .5])[:, None]
        r -= np.interp(v, [.55, .80, 1], [0, .0045, .0075])[:, None] * np.exp(-(np.angle(np.exp(1j * (ph - 1.15))) / .42) ** 2)[None] - np.interp(v, [.55, .85, 1], [0, .0022, .0034])[:, None] * np.sin(3 * ph + .6)[None]  # one shallow dent where the hem has been grabbed a thousand times
        Y, out, f_ = ring(u, r); T1 = un(axis(u[:1] + .01) - axis(u[:1] - .01))[0]; Z = np.zeros_like(X); Z[j1:] = Y; Z[0] = B; w = np.linspace(0, 1, j1 + 1)[:, None, None]; top = np.maximum(np.cos(ph), 0) ** .7; und = np.maximum(-np.cos(ph), 0)
        t0 = un(np.array([1.0, 0, -.10])[None] * (1 - und * .75)[:, None] + np.array([.35, 0, -.9])[None] * (und * .75)[:, None] + un(B - B[:-1].mean(0)) * .30); m0 = t0 * (.072 * top + .066 * (1 - top) * (1 - und) + .045 * und)[:, None]; m1 = T1[None] * (.150 * top + .090 * (1 - top) * (1 - und) + .040 * und)[:, None]
        h00, h10, h01, h11 = 2 * w ** 3 - 3 * w ** 2 + 1, w ** 3 - 2 * w ** 2 + w, -2 * w ** 3 + 3 * w ** 2, w ** 3 - w ** 2; Z[:j1 + 1] = h00 * B + h10 * m0 + h01 * Y[0] + h11 * m1
        for _ in range(10): Q = np.concatenate([Z[:, -2:-1], Z, Z[:, 1:2]], 1); a = smoothstep((np.arange(1, m) - 4) / 5) * (1 - smoothstep((np.arange(1, m) - 17) / 6)); Z[1:-1] += a[:, None, None] * .5 * (.25 * (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) - Z[1:-1])
        N = np.cross(np.gradient(Z, axis=1), np.gradient(Z, axis=0)); N = un(N); cz = Z[:, :-1].mean(1, keepdims=True); N *= np.sign((N * (Z - cz)).sum(2).mean()); al = np.concatenate([np.zeros((1, n + 1)), np.cumsum(np.linalg.norm(np.diff(Z, axis=0), axis=2), 0)])
        lv = np.concatenate([np.zeros((1, n + 1)), np.cumsum(np.linalg.norm(np.diff(Z, axis=0), axis=2), 0)]); down = lv[-1][None] - lv; h = np.zeros_like(lv); P_ = ph[None] * np.ones_like(lv); rid = lambda x, w_: np.exp(-(x / w_) ** 2) - .70 * np.exp(-((x - 1.70 * w_) / (.95 * w_)) ** 2); wrap = lambda a: np.angle(np.exp(1j * a))
        for f0, f1, h0, h1, a_, w_, bow in s.SLEEVEFOLDS:  # from one angle round the arm to another, height above the cuff's end there and here
            x = wrap(P_ - f0) * np.sign(f1 - f0) / abs(f1 - f0); g = np.interp(x, [-.35, 0, 1, 1.35], [h0 - .35 * (h1 - h0), h0, h1, h1 + .35 * (h1 - h0)]) + bow * np.sin(np.pi * np.clip(x, 0, 1)); h += a_ * rid(g - down, w_ * (1 + .35 * np.clip(x, 0, 1))) * smoothstep((x + .12) / .30) * (1 - smoothstep((x - .55) / .55))
        h += .0021 * noise(Z.reshape(-1, 3), .075, 77).reshape(h.shape) + .0009 * noise(Z.reshape(-1, 3), .034, 78).reshape(h.shape); h *= smoothstep((lv - .012) / .045); h += .0030 * np.exp(-((lv - .011) / .009) ** 2) * (1 - und) - .0022 * np.exp(-(lv / .0035) ** 2); h[:, -1] = h[:, 0] = (h[:, 0] + h[:, -1]) / 2; Z = Z + N * h[..., None]; Z[:, -1] = Z[:, 0] = (Z[:, 0] + Z[:, -1]) / 2
        body = T.Body(s.b1.V, s.b1.F); q = body.push(Z[2:].copy(), .0062, 3); Z[2:] = q; Z[:, -1] = Z[:, 0]; V[I] = Z; s.g.panels["LeftSleeve"]["P"] = T.flatten(Z); print("sleeve set in: tip %.3f -> %.3f out, %.3f -> %.3f high" % (A[:, 0].max(), B[:, 0].max(), A[:, 2].max(), B[:, 2].max())); return V
    SLEEVEFOLDS = ((-.35, 1.15, .455, .262, .0088, .0260, .014), (-.9, -2.0, .415, .330, .0050, .0200, .006), (2.75, .75, .292, .232, .0125, .0155, .012), (2.55, 1.1, .246, .208, .0075, .0140, .004), (-2.75, -.65, .296, .214, .0125, .0170, .010), (-2.6, -1.3, .246, .205, .0070, .0150, .004), (3.05, 1.05, .206, .128, .0150, .0200, -.010), (-2.75, -1.25, .150, .070, .0115, .0175, .006), (2.7, 1.6, .118, .078, .0050, .0150, .003))

    def sleevehead(s, V):
        """Round 8 said: the left shoulder looks like a sleeveless coat over a jacket. The head of the sleeve is padded and carries the corner: it goes on round from the shoulder instead of hanging straight down from it."""
        V = V.copy(); i = s.g.panels["LeftSleeve"]["id"]; X = V[i]; e0, e1 = s.J2["LeftUpperArm"], s.J2["LeftLowerArm"]; d = (e1 - e0) / np.linalg.norm(e1 - e0); out = np.array([1.0, 0, .15]); out -= d * (out @ d); out /= np.linalg.norm(out); c = X.mean(1, keepdims=True); q = X - c; q -= (q @ d)[..., None] * d; r = np.maximum(np.linalg.norm(q, axis=2, keepdims=True), 1e-6); f_ = (q @ out)[..., None] / r; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2).max(1)))[:, None, None]; top = np.append(0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2)[:, X.shape[1] // 2]))[:, None, None]
        h = .0235 * smoothstep(top / .034) * (1 - smoothstep((top - .050) / .150)) * smoothstep((f_ - .05) / .75); g = h[..., 0]
        for _ in range(16): e = np.pad(g, 1, mode="edge"); g = .5 * g + .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:])
        g[0] = 0; V[i] = X + (q / r * .55 + out * .45) * g[..., None]; print("sleeve head filled by", g.max().round(4)); return V

    def hug(s, V):
        """Under the belt the pleats are sewn down for a hand's breadth: the wool follows the pelvis and only opens from the seat."""
        m = s.mannequin("L2"); t = T.Trunk(T.Body(rig.skin(m.V, m.W, s.M, m.names), m.F, m.W, m.names, s.J2), zmin=.70, zmax=1.35); V = V.copy(); kt = cKDTree(s.L[:, :2])
        for S, sg, lift in (("Left", 1, .0045), ("Right", -1, 0.0)):
            for n in ("Front", "Back"):
                i = s.g.panels[S + n]["id"]; X = V[i]; d = s.L[kt.query(X[..., :2].reshape(-1, 2))[1], 2].reshape(i.shape) - s.BW / 2 - X[..., 2]; c = t.c(X[..., 2]); q = X[..., :2] - c; r = np.linalg.norm(q, axis=-1); th = np.arctan2(q[..., 0], -q[..., 1]); a = np.degrees(np.abs(th)); o = r - t.r(th, X[..., 2])
                lim = .0050 + lift + .035 * np.clip(d, 0, .2); w = smoothstep((d - .085) / .125); go = np.where((d > -.004) & (d < .24), np.maximum(o - lim, 0) * (1 - w), 0) * smoothstep((a - 28) / 26)
                for _ in range(4): e = np.pad(go, 1, mode="edge"); go = .5 * go + .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:])
                V[i] = X - np.concatenate([q / np.maximum(r, 1e-6)[..., None] * go[..., None], 0 * go[..., None]], -1)
        return V

    PLEATS = dict(LeftBack=((.030, .945, .0056, .10), (.090, 1.000, .0062, .16), (.150, .968, .0050, .22)), RightBack=((.038, .966, .0054, .10), (.100, 1.008, .0050, .16)))  # from the seam in the back, where the last stitch sits, how thick, how far they fan out
    SPRUNG = dict(LeftBack=(0, 1), RightBack=(0,))
    pleatx = staticmethod(lambda z, x0, k, j: x0 + k * np.maximum(1.13 - z, 0) + .0016 * np.sin(z * 60 + j * 2))

    DRAG = ((((4, 1.257), (-32, 1.262), (-68, 1.284), (-108, 1.306)), .0150, .0092), (((2, 1.262), (-30, 1.297), (-62, 1.342), (-96, 1.396)), .0190, .0112), (((-20, 1.318), (-44, 1.368), (-64, 1.420), (-78, 1.452)), .0140, .0072), (((-90, 1.222), (-83, 1.258), (-74, 1.292)), .0125, .0052),
            (((10, 1.262), (38, 1.300), (66, 1.356), (90, 1.415)), .0175, .0100), (((99, 1.220), (93, 1.258), (87, 1.298)), .0140, .0055))  # path (degrees from the front, height), half width at the start, height

    PULL = (((152, 1.446), (134, 1.452), (112, 1.466)), .0070, .0068), (((151, 1.380), (130, 1.390), (104, 1.412)), .0082, .0078), (((152, 1.262), (131, 1.249), (102, 1.240)), .0088, .0070), (((-152, 1.446), (-136, 1.439), (-118, 1.428)), .0068, .0060), (((-150, 1.327), (-130, 1.339), (-103, 1.364)), .0085, .0078), (((-151, 1.379), (-136, 1.387), (-118, 1.402)), .0064, .0050)

    def drag(s, V):
        """Wool as thick as a blanket does not crease like a shirt. The many small gathers of the simulation go; a few wide folds with a reason take their place: they hang from the top button and stand on the belt, and the cloth blouses a little over it."""
        m = s.mannequin("L2"); t = T.Trunk(T.Body(rig.skin(m.V, m.W, s.M, m.names), m.F, m.W, m.names, s.J2), zmin=1.00, zmax=1.50); W, F = f.weld(s.D, V); W = np.asarray(W, float); sl = np.zeros(len(V), bool)
        for n in s.g.panels:
            if "Sleeve" in n: sl[s.g.panels[n]["id"].ravel()] = True
        to = cKDTree(W).query(V)[1]; arm = np.zeros(len(W), bool); arm[to[sl]] = True; z = W[:, 2]; c = t.c(z); q = W[:, :2] - c; r = np.linalg.norm(q, axis=1); th = np.arctan2(q[:, 0], -q[:, 1]); a = np.degrees(th); o = r - t.r(th, z); zb = s.L[cKDTree(s.L[:, :2]).query(W[:, :2])[1], 2] + s.BW / 2; d = z - zb
        e = np.concatenate([[(q_[i], q_[(i + 1) % len(q_)]) for i in range(len(q_))] for q_ in F]); from scipy.sparse import coo_matrix, diags; A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(W),) * 2).tocsr(); A.data[:] = 1; A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        far = cKDTree(W[arm]).query(W)[0]; side = 1 - smoothstep((np.abs(a) - 106) / 24); M = smoothstep((d - .001) / .018) * (1 - smoothstep((z - 1.385) / .070)) * side * smoothstep((far - .012) / .040) * ~arm; tip = smoothstep((np.hypot(u0 := th * .150 - .018, z - 1.257) - .022) / .038); M *= tip; os = o.copy()
        for _ in range(34): os += .8 * M * (A @ os - os)
        h = np.zeros(len(W)); R0 = .150; u = th * R0; ub = (np.pi - np.abs(th)) * R0; Mb = smoothstep((np.abs(a) - 100) / 14) * smoothstep((ub - .052) / .030) * smoothstep((z - 1.212) / .030) * (1 - smoothstep((z - 1.440) / .045)) * smoothstep((far - .012) / .040) * ~arm; hb = np.zeros(len(W))
        for _ in range(26): os += .8 * np.maximum(Mb - M, 0) * (A @ os - os)
        for path, w_, amp in s.PULL:  # behind, the bands draw a few long shallow folds out of the wool, strongest at the stitches
            P = spline(np.array([[np.radians(k) * R0, zz, 0] for k, zz in path], float), 80)[:, :2]; k = cKDTree(P).query(np.stack([u, z], 1))[1]; tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; v = np.stack([u, z], 1) - P[k]; x = v[:, 0] * -tg[k, 1] + v[:, 1] * tg[k, 0]; p = np.clip(k / 79 + (v * tg[k]).sum(1) / .10 * ((k == 0) | (k == 79)), -1, 2); w = w_ * (.80 + .70 * np.clip(p, 0, 1)); hb += amp * (np.exp(-(x / w) ** 2) - .35 * np.exp(-((np.abs(x) - 1.95 * w) / (.95 * w)) ** 2)) * smoothstep((p + .12) / .16) * np.clip(1 - p, 0, 1) ** 1.3 * smoothstep((far - .004) / .045) * ~arm
        for path, w_, amp in s.DRAG:
            P = spline(np.array([[np.radians(k) * R0, zz, 0] for k, zz in path], float), 80)[:, :2]; k = cKDTree(P).query(np.stack([u, z], 1))[1]; tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; v = np.stack([u, z], 1) - P[k]; x = v[:, 0] * -tg[k, 1] + v[:, 1] * tg[k, 0]; al = (v * tg[k]).sum(1); p = k / 79 + al / .20 * ((k == 0) | (k == 79)); w = w_ * (.80 + .55 * np.clip(p, 0, 1)); x = x * np.where(x * np.sign(tg[k, 0] + 1e-9) < 0, 1.22, .90)
            h += amp * (np.exp(-(x / w) ** 2) - .38 * np.exp(-((np.abs(x) - 1.95 * w) / (.95 * w)) ** 2)) * smoothstep((p + .02) / .20) * (1 - smoothstep((p - .58) / .46))
        h += .0080 * np.exp(-((d - .030) / .0195) ** 2) * (.30 + .70 * smoothstep((np.abs(a) - 22) / 40)) * (1 + .28 * np.sin(a / 13.0 + 1) + .12 * np.sin(a / 5.1)); h *= smoothstep((d - .002) / .014) * side * smoothstep((far - .004) / .045) * (1 - smoothstep((z - 1.425) / .05)) * ~arm * tip
        dr = os + h + hb - o; V = V.copy(); V[:, :2] += (q / np.maximum(r, 1e-6)[:, None] * dr[:, None])[to]; print("front laid: gathers %.1f mm away, folds up to %.1f mm" % (np.abs(os - o).max() * 1e3, h.max() * 1e3)); return V

    def pleats(s, V):
        """Under the belt the fullness of the skirt is laid in folds as broad as a finger, one over the other, and stitched down by hand along the edge. Below the last stitch each one opens into one of the deep folds. The cloth between them lies smooth over the seat."""
        from plain import recols; s.g.ids.update({"cut " + k: c[0] for k, c in s.cuts.items()})  # the numbers of the cut edges have to follow the new columns
        for n, E in s.PLEATS.items():  # the fold needs columns closer together
            i = s.g.panels[n]["id"]; X = V[i]; z = X[..., 2]; M = smoothstep((1.122 - z) / .020) * smoothstep((z - .760) / .190); M[:, 0] = M[:, -1] = 0
            for _ in range(40): e = np.pad(X, ((1, 1), (1, 1), (0, 0)), mode="edge"); X = X + .7 * M[..., None] * (.25 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) - X)
            V = V.copy(); V[i] = X; c = X.shape[1]; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(X[int(np.abs(z[:, 0] - 1.05).argmin())], axis=0), axis=1))); to = int(np.searchsorted(l, max(q[0] for q in E) + .075)); s.g, V = recols(s.g, V, n, np.unique(np.concatenate([np.arange(c), np.arange(0, min(to, c - 2) + .01, 1 / 3)]).round(6)))
        for n, E in s.PLEATS.items():  # and the two columns beside the edge have to stand right on it, one below and one on top, or the edge would be a slope
            p_ = s.g.panels[n]; i = p_["id"]; X = V[i]; m = np.arange(X.shape[1]); arc = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); z = X[..., 2]; go = arc.copy(); r_ = .0080
            for j, (x0, ze, amp, k) in enumerate(E): x = arc - s.pleatx(z, x0, k, j); on = smoothstep((1.146 - z) / .010) * smoothstep((z - ze + .012) / .020); t = np.clip(np.abs(x) / r_, 1e-4, 1); go += np.where(np.abs(x) < r_, np.sign(x) * r_ * t ** (1 + 1.8 * on) - x, 0)
            for A in (X, p_["P"], p_["X"]):
                for q in range(len(X)): c = np.interp(go[q], arc[q], m); A[q] = np.stack([np.interp(c, m, A[q, :, w_]) for w_ in range(A.shape[2])], 1)
            V[i] = X
        s.cuts.update({k: (s.g.ids.pop("cut " + k),) + tuple(c[1:]) for k, c in list(s.cuts.items())}); D = s.g.pack(); D["F"] = f.outward(D, V, s.g, s.J2); s.D = D; s.V = V; V = V.copy(); s.pleatarc = {}
        for n, E in s.PLEATS.items():
            X, N = s.panel(n); arc = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); z = X[..., 2]; h = 0 * z; s.pleatarc[n] = arc
            for j, (x0, ze, amp, k) in enumerate(E):
                x = arc - s.pleatx(z, x0, k, j); on = smoothstep((1.140 - z) / .014) * smoothstep((z - ze + .045) / .070); o_ = 1 - smoothstep((z - ze + .010) / .030); w = .0003 + .014 * o_; y = np.where(x < .017, 1 - .10 * np.maximum(x, 0) / .017, .90 * (1 - smoothstep((x - .017) / .030)))
                h += amp * smoothstep((x + .5 * w) / w) * y * on - .0010 * np.exp(-((x + .0030) / .0040) ** 2) * (x < 0) * on
            for j in s.SPRUNG[n]:  # where the stitches end the cloth springs open and runs on into the nearest deep fold of the skirt
                x0, ze, amp, k = E[j]; lo_ = .56; i = int(np.abs(z[:, z.shape[1] // 2] - lo_).argmin()); u_ = np.linspace(0, arc[i, -1], 60); r = np.interp(u_, arc[i], np.hypot(X[i, :, 0], X[i, :, 1])); r = r - np.polyval(np.polyfit(u_, r, 3), u_); pk = [m for m in range(2, 58) if r[m] == r[max(m - 3, 0):m + 4].max()]; a0 = float(s.pleatx(ze, x0, k, j)) + .006; a1 = min((u_[m] for m in pk), key=lambda q: abs(q - a0 - .02)) if pk else a0 + .02; u = np.clip((ze - z) / (ze - lo_), 0, 1); c = a0 + (a1 - a0) * smoothstep(u); x = arc - c; w = .0110 + .036 * u; q = np.where(x > 0, x / (1.35 * w), x / (.90 * w))
                h += .0074 * smoothstep((ze + .040 - z) / .050) * (1 - smoothstep((u - .40) / .60)) * (np.exp(-q ** 2) - .24 * np.exp(-((q + 2.0) / 1.1) ** 2))
            V[s.g.panels[n]["id"]] = X + N * h[..., None]
        return V

    def pleatthreads(s):
        """Running stitches a finger's breadth apart along every fold, and three across its end."""
        r = np.random.default_rng(41); L = []
        for n, E in s.PLEATS.items():
            X, N = s.panel(n); zc = X[:, 0, 2]; row = lambda zz: float(np.interp(-zz, -zc, np.arange(len(zc)))); arc, m = s.pleatarc[n], np.arange(X.shape[1])
            def on(zz, x, h):  # x is measured on the cloth as it lay before the folds rose, or every edge would push the next one aside
                r_ = np.clip(row(zz), 0, len(X) - 1.001); i = int(r_); w = r_ - i; c = np.interp(x, arc[i] * (1 - w) + arc[i + 1] * w, m); p, q = (np.array([np.interp(c, m, A[i, :, k_] * (1 - w) + A[i + 1, :, k_] * w) for k_ in range(3)]) for A in (X, N)); return p + q / np.linalg.norm(q) * h
            for j, (x0, ze, amp, k) in enumerate(E):
                at = lambda zz, o, h: on(zz, float(s.pleatx(zz, x0, k, j)) + o, h); s.pleatedge = getattr(s, "pleatedge", []) + [[np.array([at(q, o, .0002) for q in np.arange(1.134, ze - .012, -.0016)]) for o in (-.0007, .0007)]]  # foot and lip of the fold, for the painter
                zz = 1.126
                while zz > ze + .014: l = r.uniform(.0060, .0085); o = .0052 + r.uniform(-.0007, .0007); L.append(tube(spline(np.array([at(q_, o, h_) for q_, h_ in zip(zz - l * np.linspace(0, 1, 5), (-.0012, .0012, .0015, .0012, -.0012))]), 10), .0008, 5)); zz -= l + r.uniform(.0055, .0095)
                for i in range(3): za = ze + .009 - .0032 * i + r.uniform(-.0005, .0005); zb = za - r.uniform(-.001, .002); L.append(tube(spline(np.array([at(za, -.0052, -.0010), at(za, -.0044, .0014), at(za, .0010, .0020), at(zb, .0066, .0016), at(zb, .0076, -.0012)]), 9), .0008, 5))
        return L

    def fall(s, V):
        """The simulated cloth finds its way from the belt over the hips; from there on it hangs in the folds it was cut for (skirt). What the simulation knows better, the small unrest between the folds, stays."""
        m = s.mannequin("L2"); t = T.Trunk(T.Body(rig.skin(m.V, m.W, s.M, m.names), m.F, m.W, m.names, s.J2), zmin=.70, zmax=1.35); t0 = T.Trunk(m, zmin=.70, zmax=1.35); V = V.copy(); at = lambda z: np.maximum(z, 1.045)
        soft = lambda A, k: [A := (lambda e: .5 * A + .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]))(np.pad(A, 1, mode="edge")) for _ in range(k)][-1]
        for n, q in (("RightBack", 1), ("LeftBack", 0), ("LeftFront", 0)):
            sg = 1 - 2 * q; pol = lambda P, t: (lambda e: (np.degrees(np.arctan2(sg * e[..., 0], -e[..., 1])), np.linalg.norm(e, axis=-1)))(P[..., :2] - t.c(at(P[..., 2]))); wrap = lambda a: np.where(a < -60, a + 360, a)
            i = s.g.panels[n]["id"]; X = V[i]; D = s.g.panels[n]["X"]; a, r = pol(X, t); ad, _r = pol(D, t0); a, ad = wrap(a), wrap(ad); z = X[..., 2]; k = s.skirt(q, ad, np.where(D[..., 2] < 1.045, D[..., 2], z), t)[1]; k = np.where(D[..., 2] < 1.06, k, 0); a1 = a * (1 - k) + ad * k; z1 = z * (1 - k) + (D[..., 2] - .006) * k; Y = s.skirt(q, a1, z1, t)[0]; fine = np.clip(r - soft(r, 14), -.004, .004) * (1 - np.exp(-((a1 - 180) / 9) ** 2))
            c = t.c(at(z1)); e = Y[..., :2] - c; rr = np.linalg.norm(e, axis=-1); r1 = r * (1 - k) + (rr + .35 * fine) * k
            lap = smoothstep((.805 - z1) / .04)
            if n == "RightBack": Y = s.skirt(0, 360 - a1, z1, t)[0]; u = np.linalg.norm(Y[..., :2] - c, axis=-1) - .0075; w = smoothstep((a1 - 154) / 9) * lap; r1 = np.where(r1 > u, r1 * (1 - w) + u * w, r1)  # from the vent on it lies under the left half
            if n == "LeftBack": r1 += .0040 * lap * smoothstep((a1 - 189) / 9)  # whose edge stands off a little
            V[i] = np.stack([c[..., 0] + r1 * np.sin(sg * a1 * DEG), c[..., 1] - r1 * np.cos(a1 * DEG), z1], -1); print("%-10s hem x %.3f..%.3f  z %.3f..%.3f" % (n, V[i][-1, :, 0].min(), V[i][-1, :, 0].max(), V[i][-1, :, 2].min(), V[i][-1, :, 2].max()))
        return V

    def belt(s):
        """Officer's belt with a two-pronged buckle, tail through the keeper, two dees for the cross strap and a ring for the chain."""
        w, th = s.BW, s.BT; L, o = s.L, s.oL; n = len(L); s.Larc = np.append(0, np.cumsum(np.linalg.norm(np.roll(L, -1, 0) - L, axis=1))); i = np.argmin(np.linalg.norm(L[:, :2] - [-.012, L[:, 1].min()], axis=1)); s.q0 = s.Larc[i]
        wv = .0006 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 9 + 1); X = np.stack([L + o * (h + wv * (h > 0))[:, None] + np.array([0, 0, 1.0]) * a * w for a, h in ((-.5, np.full(n, -.0012)), (-.5, np.full(n, th - .0010)), (-.5 + .018, np.full(n, th)), (-.5 + .055, np.full(n, th)), (.5 - .055, np.full(n, th)), (.5 - .018, np.full(n, th)), (.5, np.full(n, th - .0010)), (.5, np.full(n, -.0012)))], 1); i = np.arange(n * 8).reshape(n, 8); s.P.put("belt", X.reshape(-1, 3), np.stack([i[:, :-1], i[:, 1:], np.roll(i, -1, 0)[:, 1:], np.roll(i, -1, 0)[:, :-1]], -1).reshape(-1, 4), LEATHER, 0, 0, .5)
        up = np.array([0, 0, 1.0]); nrm = lambda q: (lambda d: d / np.linalg.norm(d, axis=-1, keepdims=True))(s.bp(q, 0, 1.0) - s.bp(q, 0, 0.0)); r = .0030; hb = .031; wa = .029
        # tail: comes from under the far bar, over the hinge bar, along the belt, pointed end
        q = np.linspace(-.030, .152, 60); h = th + .0002 + (2 * r + .0006) * np.exp(-((q - wa) / .0085) ** 2) + th * smoothstep((q - wa + .012) / .012) - .0040 * (1 - smoothstep((q + .030) / .012)); W = (w - .006) * np.sqrt(np.clip(1 - np.clip((q - .124) / .0285, 0, 1) ** 2.2, .002, 1)); s.ribbon("belttail", s.bp(q, 0, h - th), nrm(q), W, th, up=up)
        # frame, two prongs, holes
        ang = np.linspace(0, 2 * np.pi, 49)[:-1]; sq = lambda c_: np.sign(c_) * np.abs(c_) ** .28; fq, fa = wa * sq(np.cos(ang)), hb * sq(np.sin(ang)); fh = np.where(fq > 0, th + r, 2 * th + r * .2 + .0020 * (1 - np.abs(fa) / hb)); s.P.put("buckle", *tube(s.bp(fq, fa, fh), r, 8, True), BRASS, 0, 0, .35, 1.0, 1); Lp, Lh = [], []
        for a in (-.0115, .0115):
            q = np.linspace(.019, -wa - .0042, 12); Lp.append(tube(s.bp(q, np.full(12, a), np.interp(q, [-wa - .004, -wa, -.02, .010, .019], [2 * th + 2 * r + .0010, 2 * th + 2 * r + .0016, 2 * th + r + .0018, 2 * th - .0002, th + .001])), np.interp(np.arange(12), [0, 9, 11], [.0023, .0021, .0014]), 8))
            for q1 in (.044, .069, .094, .119):
                if abs(q1 - .081) < .010: continue
                c, nn = s.bp(q1, a, 2 * th + .0004), nrm(np.array(q1)); t = np.cross(up, nn); e = np.linspace(0, 2 * np.pi, 13)[:-1]; Lh.append((np.concatenate([c + (np.cos(e)[:, None] * t + np.sin(e)[:, None] * up) * .0021]), [list(range(12))]))
        v, F = join(Lp); s.P.put("prongs", v, F, BRASS, 0, 0, .35, 1.0); v, F = join(Lh); s.P.put("beltholes", v, F, "#0a0807", 0, 0, .9)
        def loop(name, q1, wd, h1, th1=.0026, wrap=.0035):  # a leather keeper round belt and tail
            y = np.array([-w / 2 - wrap, -w / 2 - wrap, -w / 2 - wrap * .4, -w / 4, w / 4, w / 2 + wrap * .4, w / 2 + wrap, w / 2 + wrap]); hh = np.array([-.002, h1 * .5, h1, h1 + .0004, h1 + .0004, h1, h1 * .5, -.002]); y, hh = (np.interp(np.linspace(0, 7, 29), np.arange(8), q) for q in (y, hh)); P = s.bp(np.full(29, q1), y, hh); d = np.gradient(P, axis=0); t = np.cross(up, nrm(np.array(q1))); N = np.cross(d, t); N *= np.sign((N * (P - s.bp(q1, 0, -.03))).sum(1))[:, None]; s.ribbon(name, P, N / np.linalg.norm(N, axis=1)[:, None], wd, th1, up=t); return t
        loop("keeper", .081, .014, 2 * th + .0004); c = s.bp(.081, -w / 2 - .0125, th + .0030); t, nn = np.cross(up, nrm(np.array(.081))), nrm(np.array(.081)); e = np.linspace(0, 2 * np.pi, 25)[:-1]; s.P.put("chainring", *tube(c + np.cos(e)[:, None] * t * .0085 + np.sin(e)[:, None] * (up * .0082 + nn * .0014), .0016, 6, True), BRASS, 0, 0, .35, 1.0); s.ring = c - up * .0070
        # cross strap: dee before the hip, over the chest, under the right shoulder flap, down the back, dee behind the hip
        lh = s.J2["LeftUpperLeg"]; s.qh = s.qat(lh[0] + .12, lh[1] - .006); s.hip = s.bp(s.qh, 0, th); S = s.surface("coat", "lapelRight", "lapelLeft"); ra = s.J2["RightUpperArm"]; ends = []
        for k, q1 in enumerate((s.qh - .072, s.qh + .074)):
            ends.append((q1, loop("deeloop%d" % k, q1, .021, th + .0004)))
        A0, B0 = s.bp(ends[0][0], w / 2 + .026, th + .004), s.bp(ends[1][0], w / 2 + .026, th + .004);  # high enough that the ring that holds it can be seen
        sh = np.array([ra[0] + s.CROSS, ra[1] + .002, ra[2] + .070])
        Q = spline([A0, (.035, -.150, 1.330), (-.060, -.130, 1.440), sh + [.004, -.050, -.012], sh, sh + [.002, .055, -.018], (-.075, .115, 1.40), (.045, .115, 1.285), B0], 90)
        SF = s.surface("coat", "lapelRight", "lapelLeft", "waistcoat", "shirt"); iz = int(np.argmax(Q[:, 2])); fr_ = np.arange(len(Q)) < iz - 4  # taut across the chest, lying on the back
        for it in range(14):
            for _i in range(10 if it < 10 else 2): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
            Q = np.where(fr_[:, None], SF.push(Q, .0034, 1), Q); q_ = S.drop(Q, .0014, 1); Q[2:-2] = np.where(fr_[2:-2, None], Q[2:-2], q_[2:-2])
            a_ = Q[:iz + 1], Q[iz:]; Q = np.concatenate([resample(a_[0], iz + 1), resample(a_[1], len(Q) - iz)[1:]]); Q[iz] = Q[iz] * [0, 1, 1] + sh * [1, 0, 0]
        Q = resample(Q, 110); SL = s.surface("lapelRight", "lapelLeft")
        for _ in range(6):
            e, n_, c_ = SL.dist(Q, 8); near = (SL.t.query(Q)[0] < .022) & (np.arange(len(Q)) < 66); h_ = np.where(near, np.clip(.0048 - e, 0, .014), 0)
            for _i in range(3): h_[1:-1] = np.maximum(h_[1:-1], .25 * h_[:-2] + .5 * h_[1:-1] + .25 * h_[2:])
            Q[2:-2] += (n_ * h_[:, None])[2:-2]
        i_ = np.arange(len(Q)); fr2 = i_ < int(np.argmax(Q[:, 2])) - 3; Q0 = Q.copy()
        for _ in range(60): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
        for _ in range(5):
            e, n_, c_ = SF.dist(Q, 8); e2, n2, _c2 = SL.dist(Q, 8); nr = SL.t.query(Q)[0] < .020; d_ = np.maximum(np.maximum(.0034 - e, 0), np.where(nr, np.clip(.0046 - e2, 0, .012), 0)); [d_.__setitem__(slice(1, -1), np.maximum(d_[1:-1], .25 * d_[:-2] + .5 * d_[1:-1] + .25 * d_[2:])) for _i in range(10)]; Q[2:-2] += (np.where((d_ > np.maximum(.0034 - e, 0))[:, None], n2, n_) * d_[:, None])[2:-2]; Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
        ib = np.nonzero(~fr2)[0]
        for _ in range(30):  # and along the shortest way over the back
            for _i in range(6): Q0[ib[2:-2]] = .25 * Q0[ib[1:-3]] + .5 * Q0[ib[2:-2]] + .25 * Q0[ib[3:-1]]
            Q0[ib[2:-2]] = S.drop(Q0[ib[2:-2]], .0014, 1)
        bt_ = cKDTree(s.bandV); _e, n0, _c = S.dist(Q0, 12); lift = np.zeros(len(Q0)); tq = np.gradient(Q0, axis=0); tq /= np.linalg.norm(tq, axis=1)[:, None]  # over the bands, not under them
        for i in np.nonzero(~fr2)[0]:
            j = bt_.query_ball_point(Q0[i], .024)
            if j:
                d_ = s.bandV[j] - Q0[i]; ok = (np.abs(d_ @ tq[i]) < .007) & (np.abs(d_ @ np.cross(n0[i], tq[i])) < .0175)
                if ok.any(): lift[i] = max((d_[ok] @ n0[i]).max() + .0004, 0)
        for _ in range(60): lift[1:-1] = np.maximum(lift[1:-1], .5 * (lift[:-2] + lift[2:]))
        for _ in range(4): lift[1:-1] = .25 * lift[:-2] + .5 * lift[1:-1] + .25 * lift[2:]
        Q0 = Q0 + n0 * lift[:, None]
        w_ = smoothstep((int(np.argmax(Q0[:, 2])) - 2 - i_) / 8)[:, None]; Q = Q * w_ + Q0 * (1 - w_); Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]; _e, N, _c = S.dist(Q, 24); N[0], N[-1] = nrm(np.array(ends[0][0])), nrm(np.array(ends[1][0]))
        for _ in range(8): N[1:-1] = .25 * N[:-2] + .5 * N[1:-1] + .25 * N[2:]
        N /= np.linalg.norm(N, axis=1)[:, None]; tq = np.gradient(Q, axis=0); B_ = np.cross(N, tq); B_ /= np.linalg.norm(B_, axis=1)[:, None]
        if s.pose == "a": from gear import Tweed; Q = Tweed.press(s, ("coat", "lapelRight", "lapelLeft"), s.surface("coat", "lapelRight", "lapelLeft"), Q, N, B_, .0155, .0020, depth=.0042)
        s.ribbon("cross", Q, N, .031, .0038); s.crossQ, s.crossN = Q, N; Ld, Ls = [], []
        for k, (q1, t) in enumerate(ends):  # brass dee held by the loop, strap end folded over it and closed with a stud
            m = np.arange(24) if k == 0 else np.arange(len(Q) - 1, len(Q) - 25, -1); c_, n_, b_ = Q[m], N[m], B_[m]; al = np.append(0, np.cumsum(np.linalg.norm(np.diff(c_, axis=0), axis=1))); d = (c_[3] - c_[0]) / np.linalg.norm(c_[3] - c_[0]); wire, ts, turn = .0018, .0034, .058; R_ = wire + ts; on = lambda A, q: np.stack([np.interp(q, al, A[:, j]) for j in range(3)], -1)
            q = np.linspace(turn, .001, 13); gap = np.interp(q, [0, .012, turn], [2 * wire, .0008, .0004]); up_ = on(c_, q) + on(n_, q) * (ts + .0038 + gap)[:, None]; cb = c_[0] + n_[0] * (R_ + .0004) - d * .0006; an = np.linspace(90, -90, 9)[1:-1] * DEG; lp = cb - d * (np.cos(an) * R_)[:, None] + n_[0] * (np.sin(an) * R_)[:, None]; nl = (lp - cb) / R_; C_ = np.concatenate([up_, lp]); Nn = np.concatenate([on(n_, q), nl]); ww = np.full(len(C_), .0305); ww[:3] = [.0190, .0262, .0298]  # C_: middle of the strip's inner side
            s.ribbon("crossend%d" % k, C_ - Nn * ts * 0, Nn, ww, ts, up=np.concatenate([on(b_, q), np.repeat(b_[:1], 7, 0)])); [Ls.append(button(on(c_, z) + on(n_, z) * (2 * ts + .0038 + .0008 + .0004), on(n_, z), .0052)) for z in (.022, .043)]
            t_ = t / np.linalg.norm(t) * np.sign(t @ b_[0]); base = s.bp(q1, w / 2 + .0035, th + .0032); K = np.array([base - t_ * .0125, base + t_ * .0125, cb + b_[0] * .0188, cb - b_[0] * .0188]); D = np.concatenate([K[i] + (K[(i + 1) % 4] - K[i]) * np.linspace(0, 1, 13)[:-1, None] for i in range(4)])
            for _ in range(5): D = .25 * np.roll(D, 1, 0) + .5 * D + .25 * np.roll(D, -1, 0)
            Ld.append(tube(D, wire, 7, True))
        v, F = join(Ld); s.P.put("dees", v, F, BRASS, 0, 0, .35, 1.0); v, F = join(Ls); s.P.put("studs", v, F, BRASS, 0, 0, .35, 1.0); s.L0 = s.L; s.L = s.L + o * th

    def back(s):
        """The back seam stands open over an olive gusset. Five bands, cut from the torn spine of the book, hold it together: rolled over the gap, flat where they are sewn through the wool."""
        XL, NL = s.panel("LeftBack"); XR, NR = s.panel("RightBack"); r0, r1, R = s.bandrows()
        G = np.array([[s.on(XL, NL, r, .016, -.0050), s.on(XL, NL, r, .003, -.0046), s.on(XL, NL, r, .0, -.0040) * .7 + s.on(XR, NR, r, .0, -.0040) * .3, s.on(XL, NL, r, .0, -.0036) * .5 + s.on(XR, NR, r, .0, -.0036) * .5, s.on(XR, NR, r, .0, -.0040) * .7 + s.on(XL, NL, r, .0, -.0040) * .3, s.on(XR, NR, r, .003, -.0046), s.on(XR, NR, r, .016, -.0050)] for r in np.linspace(r0, r1, 40)]); s.P.put("gusset", G.reshape(-1, 3), T.grid_faces(40, 7), OLIVE, .0010, 1, .9); s.gussetG = G; S_ = s.surface("coat")
        Lb, Lt, top = [], [], []; rn = np.random.default_rng(3); m = 14; rr = np.linspace(0, 2 * np.pi, m + 1)[:-1]; nq = 33; se = lambda v, p: np.sign(v) * np.abs(v) ** p
        for k, r in enumerate(R):
            hw = (.066, .057, .064, .051, .058)[k % 5]; q = np.linspace(-1, 1, nq); sk = (.0036, -.0052, .0012, -.0030, .0058)[k % 5]; c = np.array([(s.on(XR, NR, r, -x * hw, .0012) if x < 0 else s.on(XL, NL, r, x * hw, .0012)) for x in q]); mid = np.abs(q) * hw < .012; c[mid] = np.stack([np.interp(q[mid], q[~mid], c[~mid][:, j]) for j in range(3)], 1); c[:, 2] += sk * q
            for _ in range(3): c[1:-1] = .25 * c[:-2] + .5 * c[1:-1] + .25 * c[2:]
            c = S_.push(c, .0012, 2); _e, n, _c = S_.dist(c, 12)
            for _ in range(6): n[1:-1] = .25 * n[:-2] + .5 * n[1:-1] + .25 * n[2:]
            n /= np.linalg.norm(n, axis=1)[:, None]; tg = np.gradient(c, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; b = np.cross(n, tg); b *= np.sign(b[:, 2:3]); tab = smoothstep((np.abs(q) * hw - .019) / .012); hz = .0080 + .0014 * tab + rn.uniform(-.0005, .0005, nq); hn = .0068 - .0040 * tab; p = 1 - .60 * tab; ee = 1 - .16 * smoothstep((np.abs(q) - .96) / .04)
            V = np.stack([c[i] + b[i] * (se(np.cos(rr), p[i]) * hz[i] * ee[i])[:, None] + n[i] * (np.maximum(se(np.sin(rr), p[i]), -.35) * hn[i] + .0012)[:, None] for i in range(nq)]); i_ = np.arange(nq * m).reshape(nq, m); F = np.stack([i_[:-1], np.roll(i_, -1, 1)[:-1], np.roll(i_, -1, 1)[1:], i_[1:]], -1).reshape(-1, 4); f0 = np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0]) @ (V[0, 0] - V[0].mean(0)); F = F if f0 < 0 else F[:, ::-1]; Lb.append((V.reshape(-1, 3), F.tolist() + [list(range(m)), list(range((nq - 1) * m, nq * m))[::-1]])); top.append(V.reshape(-1, 3))
            at = lambda x, y, h: np.array([np.interp(x / hw, q, c[:, j]) for j in range(3)]) + np.array([np.interp(x / hw, q, b[:, j]) for j in range(3)]) * y + np.array([np.interp(x / hw, q, n[:, j]) for j in range(3)]) * h
            for sg in (-1, 1):  # whipped to the coat round all three free sides: up through the wool, over the edge, down through the leather
                P_ = [((x, y * .0094, 0, y)) for y in (-1, 1) for x in np.linspace(.036, hw - .006, 3)] + [((hw, y, 1, 0)) for y in (-.0050, .0050)]
                for x, y, ex, ey in P_:
                    if k == 3 and sg == 1 and ey == -1 and x == P_[1][0]: continue  # one has torn out
                    j = rn.uniform(-.0009, .0009, 2); o = np.array([ex, ey], float); q2 = [np.array([x, y]) + o * d + np.array([j[0] * (1 - ex) + 0, j[1] * ex]) * (1 if d > 0 else -.4) for d in (-.0036, -.0030, -.0004, .0012, .0030, .0036)]; Lt.append(tube(spline([at(sg * a_[0], a_[1], h) for a_, h in zip(q2, (.0024, .0046, .0044, .0026, .0010, -.0014))], 8), .00095, 4))
            if k < len(R) - 1:
                for (A, NA) in ((XL, NL), (XR, NR)):  # and one long stitch along each edge from band to band
                    a, d = .0100, R[k + 1] - R[k]; Lt.append(tube(spline([s.on(A, NA, r + d * t, a + .0008 * np.sin(9 * t + k), h) for t, h in ((.16, -.0030), (.20, .0022), (.36, .0026), (.50, -.0020), (.64, .0026), (.80, .0022), (.84, -.0030))], 22), .00085, 5))
        s.bandV = np.concatenate(top); v, F = join(Lb); s.P.put("bands", v, F, "#38231b", 0, 0, .5); s.P.paint("bands", hexc("#3c261d") * (1 + .20 * noise(v, .03, 12))[:, None]); v, F = join(Lt); s.P.put("lacing", v, F, "#6d6450", 0, 0, .7)

    def buttons(s):
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; L = []
        for zz, arc, rad in ((1.262, .046, .0135), (1.262, .205, .0135), (1.075, .050, .0135), (1.075, .190, .0135), (.945, .053, .0135)):
            r = np.interp(-zz, -z, np.arange(len(z))); p, q = s.on(X, N, r, arc, .0025), s.on(X, N, r, arc, .02); n = (q - p) / np.linalg.norm(q - p); L.append(button(p, n, rad))
        L.append(button(s.turnbtn[0] + s.turnbtn[1] * .0024, s.turnbtn[1], .0135)); v, F = join(L); s.P.put("buttons", v, F, BRASS, 0, 0, .4, 1.0); r = np.interp(-.945, -z, np.arange(len(z))); L = []  # one is missing: it holds the corner of the hem now, its threads are left
        for k, (a, b, ln, tw) in enumerate(((-.0022, .10, .013, .5), (.0020, -.06, .009, 2.1), (-.0018, -.10, .017, 3.6), (.0024, .08, .007, 5.0))): t = np.linspace(0, 1, 7); L.append(tube(np.array([s.on(X, N, r + b * (1 - q) + ln * 45 * q * abs(np.sin(tw)), .193 + a * (1 - q) + ln * q * np.cos(tw) * .7, -.001 + .0040 * np.sin(np.pi * min(q * 1.2, 1)) + .0012) for q in t]), .0006, 5))
        s.pleatedge = []; pt_ = s.pleatthreads() if s.pose == "a" else []
        for nm, k in (("pleatlow", 0), ("pleathigh", 1)) if pt_ else (): s.P.put(nm, *join([tube(q[k], .0003, 4) for q in s.pleatedge]), "#1c1c1a", 0, 0, .9)
        v, F = join(L + pt_); s.P.put("bthreads", v, F, "#2b2a22", 0, 0, .9)

    def cuff(s):
        """Left sleeve turned back twice: olive inside, because the dye never reached it."""
        X = s.V[s.g.panels["LeftSleeve"]["id"]][::-1][:, :-1]; w = float(np.linalg.norm(np.diff(X[:8], axis=0), axis=2).sum(0).mean()); d = X[0] - X[0].mean(0); d = smoothstep((-d[:, 2] / np.linalg.norm(d, axis=1) + .15) / .95); V, F = turned(X, ((.034, -.0024), (.009, -.0024), (.0014, -.0017), (-.0008, -.0004), (-.0014, .0010), (-.0008, .0028), (.0026, .0046), (.010, .0052), (.026, .0053), (.044, .0054), (w - .013, .0056), (w - .0034, .0057), (w - .0010, .0054), (w, .0046), (w - .0011, .0040), (w - .0001, .0034), (w - .0012, .0022), (w - .0090, .0006)), .045, press=None, wave=.0005, lo=.0026, least=.0040, sag=.0042 * d); s.P.put("cuff", V, F, OLIVE, 0, 1, .9)  # ironed flat over the edge, two layers at the upper rim; on the underside it falls away from the sleeve

    def flaps(s):
        """Pocket flaps and shoulder straps: what says army greatcoat even in the dark."""
        for S, z0, a0, w, drop in (("Right", 1.050, .150, .138, .016), ("Left", 1.050, .175, .150, .026)):
            X, N = s.panel(S + "Front"); z = s.g.panels[S + "Front"]["X"][:, 0, 2]; nu, nv = 16, 7; G = np.zeros((nv + 1, nu + 1, 3)); prof = []
            for i, v in enumerate(np.linspace(0, 1, nv + 1)):
                for j, u in enumerate(np.linspace(0, 1, nu + 1)):
                    zz = z0 - drop * u - (.062 + .006 * np.sin(np.pi * u)) * v; a_ = a0 + w * u
                    if i == 0: prof.append(np.array([s.on(X, N, k_, a_, 0)[2] for k_ in range(s.g.va, len(X))]))
                    G[i, j] = s.on(X, N, s.g.va + np.interp(-zz, -prof[j], np.arange(len(prof[j]))), a_, (.0026 + .0010 * v) if S == "Right" else (.0036 + .0024 * v))
            s.P.put("flap" + S, G.reshape(-1, 3), T.grid_faces(nv + 1, nu + 1), WOOL, .0040, 1, .9); p = G[-2, nu // 2]; n = np.cross(G[-2, nu // 2 + 1] - p, G[-3, nu // 2] - p); n *= np.sign(n @ (p - s.J2["Hips"]) ); n /= np.linalg.norm(n)
            s.P.put("flapb" + S, *button(p + n * .003, n, .0105), "#2b241c" if S == "Right" else BRASS, 0, 0, .4, 0.0 if S == "Right" else 1.0)
        S_ = s.surface("coat"); C_ = s.surface("coat", "cross")
        for S in s.STRAPS:  # along the shoulder seam, sewn into the sleeve head, buttoned near the collar
            q = resample(s.V[s.g.ids[S + "F"][0]][::-1], 60); B = C_ if S == "Right" else S_; nt, nw = 22, 8; G = np.zeros((nt + 1, nw + 1, 3)); ln, ov_ = (.112, .0015) if S == "Left" else (.150, .006)
            for a, t in enumerate(np.linspace(0, 1, nt + 1)):
                k = min((t * (ln + ov_) - ov_) / np.linalg.norm(q[1] - q[0]), 58.0); m = max(int(k), 0); c = q[m] + (q[m + 1] - q[m]) * (k - m); d = q[m + 1] - q[m]; side = np.cross(d, [0, 0, 1.0]); side /= np.linalg.norm(side); w = .0225 - .0035 * t; u = np.linspace(-1, 1, nw + 1); G[a] = c + side * (u * w)[:, None] - d / np.linalg.norm(d) * (.013 * np.abs(u) ** 1.3 * smoothstep((t - .80) / .2))[:, None]
            D_ = B.drop(G, .0034, 5); up = np.array([0, 0, 1.0]); hz = D_[..., 2].copy()  # height of the cloth under it; the strap itself bends only slowly and never lies in a hollow
            for _ in range(40): e_ = np.pad(hz, 1, mode="edge"); hz = np.maximum(.25 * (e_[:-2, 1:-1] + e_[2:, 1:-1]) + .5 * hz, D_[..., 2]) if _ < 26 else .25 * (e_[:-2, 1:-1] + e_[2:, 1:-1]) + .5 * hz
            sh_ = (hz - hz[:, nw // 2:nw // 2 + 1]).mean(0); hz = hz[:, nw // 2:nw // 2 + 1] + .45 * (hz - hz[:, nw // 2:nw // 2 + 1]) + .55 * .5 * (sh_ + sh_[::-1]); hz += np.maximum(D_[..., 2] - hz, 0).max(1, keepdims=True) * .75; G = np.concatenate([G[..., :2], hz[..., None]], 2); n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); n /= np.linalg.norm(n, axis=2, keepdims=True); n *= np.sign(n[..., 2:])
            G[0] -= n[0] * .0110; G[1] -= n[1] * .0062; G[2] -= n[2] * .0026; G[3] -= n[3] * .0008; s.P.put("epaulette" + S, G.reshape(-1, 3), T.grid_faces(nt + 1, nw + 1), WOOL, .0044, 1, .9); p = G[-5, nw // 2]; nn = np.cross(G[-4, nw // 2] - G[-6, nw // 2], G[-5, nw // 2 + 1] - G[-5, nw // 2 - 1]); nn *= np.sign(nn[2]); nn /= np.linalg.norm(nn); s.P.put("epb" + S, *button(p + nn * .0030, nn, .0092), BRASS, 0, 0, .4, 1.0)

    # ---------------------------------------------------------------- covers, book, chain, hair
    def collar(s, **kw):
        k = dict(ztop=(1.782, 1.770), width=.210, open_=(14, 12), lean=3, rise=(-36, -34), base=(0, .114, 1.607), gap=(.021, .025)); k.update(kw); s.boards_(**k)

    def boards_(s, ztop, width, open_, lean, rise, base, gap):
        """Her collar: the two covers of the folio stand open behind her head like the book they came from, sawn off at the foot, still joined by the
        lowest third of the torn spine and whip-stitched into a fold of the old coat collar. Far enough back that the head can turn and the arms can go up."""
        s.cover = {}; s.foot = {}; th = s.BOARD; ht = th / 2; base = np.array(base, float); s.bk = dict(width=width, base=base, gap=gap, lean=lean); o_ = s.surface("coat", "epauletteLeft", "epauletteRight", "lapelLeft", "lapelRight")
        for q in (1, -1):
            S = "LR"[q < 0]; a = open_[q < 0] * DEG; ex = np.array([q * np.cos(a), -np.sin(a), 0]); ez = np.array([0, 0, 1.0]); out = np.array([q * np.sin(a), np.cos(a), 0]); R = np.stack([ex, ez, out], 1); R = rig.rot(np.array([1.0, 0, 0]), -lean) @ rig.rot(np.cross(ex, ez), rise[q < 0]) @ R; bs = base + [q * (gap[q < 0] + .004), 0, 0]
            at = lambda P, R=R, bs=bs: bones(s.M, "UpperChest", place(np.asarray(P, float), R, bs)); s.cover[S] = at; h = (ztop[q < 0] - bs[2]) / R[2, 1]
            end = 1.0
            # the saw cut: a straight line just above whatever lies on the shoulder
            v = np.linspace(-.05, .16, 64); lo = []
            for u in np.linspace(.03, end, 14):
                P = np.concatenate([at(np.stack([np.full(64, u * width), v, np.full(64, z)], 1)) for z in (-ht, ht)]); e = o_.dist(P, 8)[0].reshape(2, -1).min(0); bad = np.nonzero(e < .0030)[0]; lo.append(v[bad[-1]] if len(bad) else -.02)
            lo = np.array(lo); uu = np.linspace(.03, end, 14); best = min(((np.max(lo - b * uu) + b * uu - lo).sum(), b) for b in np.linspace(-.25, .75, 201)); b_ = best[1]; a_ = np.max(lo - b_ * uu)
            U, top, tO, tI = (torncorner if q > 0 else brokenoak)(h, width, a_, b_)
            bot = a_ + b_ * U; s.foot[S] = (a_, b_, end); top = np.maximum(top, bot + .012); print("cover", S, "height %.3f foot %.3f..%.3f" % (h, bot[0], bot[-1]))
            nv = 14; warp = lambda x, y: .010 * ((x / width - .5) ** 2 * 1.2 + (y / h - .5) ** 2 * .8 + .5 * x / width * y / h); X_ = np.stack([np.stack([U * width, bot + (top - bot) * t, 0 * U], 1) for t in np.linspace(0, 1, nv + 1)]); X_[..., 2] = warp(X_[..., 0], X_[..., 1]); s.__dict__.setdefault("warp", {})[S] = warp; m = X_.shape[0] * X_.shape[1]; V = np.concatenate([(X_ + [0, 0, ht]).reshape(-1, 3), (X_ - [0, 0, ht]).reshape(-1, 3)]); F0 = T.grid_faces(nv + 1, len(U)); i = np.arange(m).reshape(nv + 1, len(U)); rim = np.concatenate([i[0, :-1], i[:-1, -1], i[-1, :0:-1], i[:0:-1, 0]]); r2 = np.roll(rim, -1); F = np.concatenate([F0[:, ::-1], F0 + m, np.stack([rim, r2, r2 + m, rim + m], 1)]); F = F[:, ::-1] if q < 0 else F
            L = [(V, F.tolist())]; s.P.__dict__.setdefault("sheet", {})["board" + S] = (at(X_.reshape(-1, 3)).reshape(X_.shape), th, .0022, q)
            if True:  # both faces broke at their own height, with the torn fibres between them
                rows = np.linspace(0, 1, 11); G2 = []
                for tp_, sg in ((np.maximum(tO, bot + .012), 1), (np.maximum(tI, bot + .012), -1)):
                    y = np.concatenate([bot + (np.minimum(top, tp_) - bot) * t for t in rows] + [np.minimum(top, tp_) + np.maximum(tp_ - top, .0002) * t for t in (.3, .6, .85, 1.0)]).reshape(15, -1); x = np.broadcast_to(U * width, y.shape); thin = 1 - .34 * np.clip((y - top) / .050, 0, 1); over = np.maximum(y - top, 0); G2.append(np.stack([x + over * leanx(U, q), y, warp(x, y) + sg * ht * thin + over * leanz(U, q)], -1))
                GO, GI = G2; nu_ = len(U); fb = noise(np.stack([U * width, 0 * U, 0 * U], 1), .0028, 5); GM = .5 * (GO[-1] + GI[-1]) + np.stack([0 * U, .0011 * fb - .0004, .0008 * np.roll(fb, 3)], 1); m = GO.shape[0] * nu_; V = np.concatenate([GO.reshape(-1, 3), GI.reshape(-1, 3), GM]); F0 = T.grid_faces(15, nu_); i = np.arange(m).reshape(15, nu_); quad = lambda a, b: np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1); mi = 2 * m + np.arange(nu_)
                F = np.concatenate([F0[:, ::-1], F0 + m, quad(i[0], i[0] + m), quad(i[:, -1], i[:, -1] + m), quad(i[::-1, 0], i[::-1, 0] + m), quad(i[-1, ::-1], mi[::-1]), quad(mi[::-1], i[-1, ::-1] + m)])[:, ::-1].tolist() + [[i[-1, -1], i[-1, -1] + m, mi[-1]], [i[-1, 0] + m, i[-1, 0], mi[0]]]; F = [p[::-1] for p in F] if q > 0 else F; L = [(V, F)]; s.P.__dict__["sheet"]["board" + S] = (at(GO.reshape(-1, 3)).reshape(GO.shape), at(GI.reshape(-1, 3)).reshape(GI.shape), at(GM), q)
            v_, F_ = join(L); s.P.put("board" + S, at(v_), F_, CALF, 0, 0, .74, 0, 0)
            rgb = np.tile(hexc("#4b2d21"), (len(v_), 1)); nn = noise(v_, .06, 31 + q); rgb *= (1 + .18 * nn)[:, None]; u, y = v_[:, 0] / width, v_[:, 1]; tp = np.interp(u, U, top); bt = a_ + b_ * u; ed = np.minimum(np.minimum((1 - u) * width, y - bt), tp - y); wear = smoothstep((.009 + .004 * nn - ed) / .007); rgb = rgb * (1 - .75 * wear[:, None]) + hexc("#a07c54") * .75 * wear[:, None]
            n1 = len(V); inner = np.zeros(len(v_), bool); inner[m:n1] = True; full = np.minimum(np.minimum((1 - u) * width, u * width + .02), h - y); fr = np.maximum(np.exp(-((full - .021) / .0022) ** 2), .7 * np.exp(-((full - .030) / .0014) ** 2)) * (np.arange(len(v_)) < m); brk_ = np.nonzero(tI < h - .001)[0]; d2 = cKDTree(resample(np.stack([U[brk_] * width, tI[brk_]], 1), 900)).query(v_[:, :2])[0]; torn = inner * smoothstep((.0078 + .0036 * nn - d2) / .0014); mar = marble(v_[:, :2], width); s.P.__dict__.setdefault("mar", {})["board" + S] = np.c_[v_[:, :2], inner * (1 - .5 * wear) * (1 - torn)]; rgb = np.where(inner[:, None], mar * (1 - .5 * wear[:, None]), rgb * (1 - .6 * fr[:, None]) + hexc("#7d6a42") * .6 * fr[:, None])
            if True: gr = noise(v_ * [1, .06, 1], .0022, 9); wood = hexc("#6f5d43") * (1 + .16 * gr)[:, None]; tear = np.where(inner, torn, 1.0 if q < 0 else smoothstep((.0070 + .0050 * nn - (tp - y)) / .0015) * smoothstep((.44 * KL - u) / .02)); rgb = rgb * (1 - tear[:, None]) + wood * tear[:, None]
            s.P.paint("board" + S, rgb)
            if q < 0:  # the leather outside: lies on the oak, hangs over the break in one place and is short of it in another
                Uc = np.linspace(0, 1, 61); topc = np.interp(Uc, U, top); tcp = topc - np.interp(Uc, np.array([0, .08, .17, .24, .33, .41, .468, .478, .552, .562, .66 / KR, .76 / KR, .86 / KR, .93 / KR, 1.0 / KR]) * KR, [.006, .012, .021, .009, .024, .016, .010, .0012, .0012, .012, .019, .008, .023, .014, .017]) + .0013 * noise(np.stack([Uc * width, 0 * Uc, 0 * Uc], 1), .010, 5) * (np.abs(Uc - .515 * KR) > .045); nv2 = 12; bt = a_ + b_ * Uc; tcp = np.maximum(tcp, bt + .010); over = 0 * Uc
                G = np.stack([np.stack([Uc * width, bt + (tcp - bt) * t, 0 * Uc], 1) for t in np.linspace(0, 1, nv2 + 1)]); G[..., 2] = ht + .0011 + warp(G[..., 0], G[..., 1]) + .35 * over[None] * np.linspace(0, 1, nv2 + 1)[:, None] ** 6; f_ = T.grid_faces(nv2 + 1, 61); s.P.put("calfR", at(G.reshape(-1, 3)), f_[:, ::-1] if q > 0 else f_, CALF, .0015, 0, .5, 0, 1); g3 = G.reshape(-1, 3); nn = noise(g3, .06, 37); rgb = hexc("#4b2d21") * (1 + .18 * nn)[:, None]; ed = np.minimum((tcp[None] - G[..., 1]).ravel(), ((1 - Uc) * width + 0 * G[..., 1]).ravel()); w_ = smoothstep((.005 + .003 * nn - ed) / .004); s.P.paint("calfR", rgb * (1 - .75 * w_[:, None]) + hexc("#a07c54") * .75 * w_[:, None])
                ut = .515 * KR; uo, ui = np.interp(ut, U, tO), np.interp(ut, U, tI); pth = resample(spline(np.array([[uo - .0065, ht + .0016, 0], [uo + .0002, ht + .0017, 0], [uo + .0021, ht * .45, 0], [ui + .0025, -ht * .45, 0], [ui + .0003, -ht - .0016, 0], [ui - .010, -ht - .0023, 0], [ui - .024, -ht - .0036, 0], [ui - .037, -ht - .0092, 0]]), 80), 22); tt = np.linspace(0, 1, 22); un = np.linspace(-1, 1, 9); wd_ = np.interp(tt, [0, .35, .7, 1], [.0078, .0080, .0062, .0036]); GT = np.stack([np.stack([ut * width + .0035 * t_ ** 2 + un * w0_ + .0006 * np.sin(k * 1.7 + un * 2), p[0] - .0035 * (un * .6 + .4 * np.sin(un * 7)) * (t_ ** 5), p[1] - .0012 * un ** 2 * t_ + warp(ut * width, p[0])], 1) for k, (p, w0_, t_) in enumerate(zip(pth, wd_, tt))])  # one tongue of the calf held on and hangs over the wood to the inside
                pass
            s.turnin(S, at, tI, U, width, h, ht, warp)
            Lm = []
            for cy in ((1,) if q > 0 else ()):  # one brass shoe is left, on the corner that never touched the floor
                Lm += cornerplate(width, h, ht, warp)
            if Lm:
                v_, F_ = join(Lm[:2]); s.P.put("shoe" + S, at(v_), F_, BRASS, .0009, 0, .42, 1.0, 0); v_, F_ = join(Lm[2:]); s.P.put("shoepin" + S, at(v_), F_, BRASS, 0, 0, .42, 1.0, 0); Ls = []  # and the stumps of two raised bands, where the spine was ripped off this board
                stump = []
                for k, (vb, x1, xe, x0, lie) in enumerate(()):
                    x = np.concatenate([np.linspace(x1, xe, 9), np.linspace(xe, x0, 8)[1:]]); on = np.clip((x1 - x) / (x1 - xe), 0, 1); off = np.clip((xe - x) / (xe - x0), 0, 1); y = vb + lie * off ** 1.6 + .0007 * np.sin(x * 260 + k); z = ht + warp(x, y) - .0030 + .0068 * smoothstep(on / .8) - .0030 * off ** 1.5; r = .0040 + .0040 * smoothstep(on / .8) - .0009 * off + .0005 * np.sin(x * 420 + 2 * k)
                    P_ = np.stack([x, y, z], 1); v_, F_, c_ = stub(P_, r, .0042, 40 + k); stump.append((at(v_), F_, hexc("#38231b") * (1 + .2 * noise(v_, .012, 91))[:, None] * (1 - c_[:, None]) + hexc("#74432c") * c_[:, None])); d = P_[-1] - P_[-3]; d /= np.linalg.norm(d); e1 = np.cross(d, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
                    for j, (ln, ph) in enumerate(((.008, 0.3), (.005, 3.4), (.007, 5.4))): t = np.linspace(0, 1, 10)[:, None]; a = ph + t * 5.5 + k; v_, F_ = tube(P_[-1] - d * .006 + d * (ln + .006) * t + (np.cos(a) * e1 + np.sin(a) * e2) * (.0024 + .0030 * t ** 3), .0019 - .0008 * t[:, 0] ** 4, 6); stump.append((at(v_), F_, hexc("#a08a63") * (1 + .15 * noise(v_, .004, 92))[:, None]))
        # the spine: a thin gutter of calf, ripped off the left board, still part of the right one's cover. It kept its old round. Two raised bands cross it and step out of the torn edge.
        fL, fR = s.cover["L"], s.cover["R"]; SW = .060; aR, bR, _e = s.foot["R"]; SY = (aR + .010, aR + .010 + .112); xo = np.linspace(-.026, 0, 7); xf = np.linspace(0, 1, 20)[1:]; nv = 56; nu = 7 + 19; yy = np.linspace(0, 1, nv); G = np.zeros((nv, nu, 3)); BY = (SY[0] + .042, SY[0] + .084); brk = aR + .034
        o0, wx, wy, wz = (fR(np.array([p_]))[0] for p_ in ([0, 0, 0.0], [1, 0, 0.0], [0, 1, 0.0], [0, 0, 1.0])); wx, wy, wz = wx - o0, wy - o0, wz - o0; sv = np.linspace(0, .16, 321); tilt = np.arctan2(-wx[2], wy[2])  # only its foot is still glued to the oak: above the break it stands up again by itself and falls over backwards, away from her neck
        al, be = 1.12 * tilt * smoothstep((sv + .006) / .040), 62 * DEG * smoothstep((sv - .010) / .085) ** 1.1; d0 = np.cos(al)[:, None] * wy - np.sin(al)[:, None] * wx; w0 = np.cos(al)[:, None] * wx + np.sin(al)[:, None] * wy; d_ = np.cos(be)[:, None] * d0 + np.sin(be)[:, None] * wz; n_ = np.cos(be)[:, None] * wz - np.sin(be)[:, None] * d0; C0 = np.concatenate([np.zeros((1, 3)), np.cumsum(.5 * (d_[1:] + d_[:-1]) * (sv[1] - sv[0]), axis=0)])
        def bend(p):
            y0 = brk - .004; s_ = np.clip(p[:, 1] - y0, 0, sv[-1]); I = lambda A: np.stack([np.interp(s_, sv, A[:, k]) for k in range(3)], 1); return o0 + wy * np.minimum(p[:, 1], y0)[:, None] + I(C0) + p[:, :1] * I(w0) + p[:, 2:] * I(n_)
        jag = lambda t: .0026 * np.sin(t * 58 + 1) + .0018 * np.sin(t * 143 + 2)
        for a, t in enumerate(yy):
            wd = SW; out_ = jag(t) - .012 * (1 - smoothstep(t / .16)); k = np.linspace(0, 1, 60); phi = (13 - 42 * k ** 1.1) * DEG; cx, cz = (np.append(0, np.cumsum(q[1:]) * wd / 59) for q in (np.cos(phi), np.sin(phi))); xs = np.concatenate([-xo * (1 - .72 * smoothstep((SY[0] + (SY[1] - SY[0]) * t - brk + .006) / .022)), -np.interp(xf, k, cx)]); z = np.concatenate([.0002 + .0026 * smoothstep((.024 + xo) / .014) * 0 + .0030 * smoothstep((xo + .024) / .016), .0032 + np.interp(xf, k, cz)])
            q = np.concatenate([np.zeros(7), xf]); xs = xs - out_ * q ** 10; top = SY[1] - .004 * np.sin(xs * 95 + 1) - .0030 * np.sin(xs * 260) - .20 * np.maximum(xs - .004, 0) - .62 * np.maximum(-xs - .010, 0); y = SY[0] + (top - SY[0]) * t; up_ = np.maximum(y - brk, 0) / .10; z = z + .010 * up_ ** 1.7
            band = sum(np.exp(-((y - c - .0016 * np.sin(q * 5 + j)) / .0050) ** 4) for j, c in enumerate(BY)); lift = .0050 * band * smoothstep((.016 - xs) / .012); nz = np.concatenate([np.ones(7), np.cos(np.interp(xf, k, phi))]); nx = np.concatenate([np.zeros(7), np.sin(np.interp(xf, k, phi))]); G[a] = bend(np.stack([xs + nx * lift, y, ht + z + nz * lift], 1))
        gv = G.reshape(-1, 3); F = T.grid_faces(nv, nu); s.spineG = G; s.P.put("spine", gv, F[:, ::-1], "#2e1c16", .0030, 1, .5); rgb = hexc("#38231b") * (1 + .15 * noise(gv, .04, 77))[:, None]; tt, qq = np.repeat(yy, nu), np.tile(np.concatenate([np.zeros(7), xf]), nv); e_ = np.maximum(smoothstep((tt - .955) / .03), smoothstep((qq - .95) / .03)); hb = np.repeat(np.array([[np.exp(-((SY[0] + (SY[1] - SY[0]) * t - c) / .0040) ** 2) for c in BY] for t in yy]).max(1), nu); w_ = np.clip(.55 * e_ + .35 * hb, 0, 1); s.P.paint("spine", rgb * (1 - w_[:, None]) + hexc("#8a6a48") * w_[:, None])
        L_ = []; ry = (np.array(BY) - SY[0]) / (SY[1] - SY[0])  # the cords inside the bands: leather round hemp, torn off
        for j, t in enumerate(ry):
            a = int(np.abs(yy - t).argmin()); p, d = G[a, -3], G[a, -1] - G[a, -4]; d /= np.linalg.norm(d); P_ = p + d * np.linspace(0, np.linalg.norm(G[a, -1] - p) + .005, 7)[:, None]; v_, F_, c_ = stub(P_, np.full(7, .0040), .0030, 60 + j); L_.append((v_, F_, hexc("#38231b") * (1 + .2 * noise(v_, .012, 91))[:, None] * (1 - c_[:, None]) + hexc("#74432c") * c_[:, None])); q = np.linspace(0, 1, 8); e1 = np.cross(d, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
            for i in range(4): o = 2 * np.pi * i / 4 + j; v_, F_ = tube(P_[-1] - d * .004 + d * ((.010 + .003 * (i % 3)) * q)[:, None] + (np.cos(o) * e1 + np.sin(o) * e2) * (.0012 + .0040 * q ** 2.2)[:, None] + np.array([0, 0, -1.0]) * (.004 * q ** 2)[:, None], .0010 - .0004 * q ** 3, 5); L_.append((v_, F_, hexc("#a08a63") * (1 + .15 * noise(v_, .004, 92))[:, None]))
        stump += L_; v_, F_ = join([(a, b) for a, b, c in stump]); s.P.put("stumps", v_, F_, CALF, 0, 0, .6); s.P.paint("stumps", np.concatenate([c for a, b, c in stump]))
        s.stand_(ht)

    def turnin(s, S, at, tI, U, width, h, ht, warp):
        """The calf is drawn over the edges and pasted down inside, a finger wide: it frames the marbled paper, as on every bound book."""
        a_, b_, _e = s.foot[S]; w = .0135; L = []; whole = U[tI >= h - .0006]; x0 = (whole.min() if len(whole) else 1.0) * width + .002; r = np.random.default_rng(5 + (S == "R")); lift = .0004
        for side in (0, 1):  # up the fore edge, then along what is left of the top edge
            t = np.linspace(0, 1, 26); e = (np.linspace(a_ + b_ + .010, h + .0007, 26) if side == 0 else np.linspace(x0, width + .0007, 26)); far = (h if side == 0 else width) - e
            if side and width - x0 < .03: continue
            D = np.minimum(w + .0006 * np.sin(t * 9 + side) + .0005 * r.normal(0, 1, 26), np.maximum(far, 0) + .0004); D = np.where(np.arange(26) < 2, D * np.array([.55, .85] + [1] * 24), D) if side else D; rows = []
            for d, z in ((.0052, 1), (.0022, 1), (-.0009, .55), (-.0009, -.55), (.0016, -1), (.35, -1), (.70, -1), (1.0, -1)):
                k = d if d < .01 else None; a = np.full(26, d) if k is not None else D * d; a = np.minimum(a, np.maximum(far, 0) + .0003) if d > 0 else a; zz = np.full(26, z * ht) if abs(z) < 1 else np.full(26, z * (ht + (lift if d < 1 else .0003))); x, y = (width - a, e) if side == 0 else (e, h - a); rows.append(np.stack([x, y, warp(x, y) + zz], 1))
            G = np.array(rows); F = T.grid_faces(len(G), 26); n = np.cross(G[-1, 12] - G[-2, 12], G[-1, 13] - G[-1, 12]); L.append((G.reshape(-1, 3), (F if n[2] < 0 else F[:, ::-1]).tolist()))
        v, F = join(L); s.P.put("turn" + S, at(v), F, CALF, .0007, 0, .5, 0, 0); nn = noise(v, .05, 71); s.P.paint("turn" + S, hexc("#38231b") * (1 + .18 * nn)[:, None])

    def stubs(s, h=.060):
        """What stays in a binding when the text block is cut out: stubs, cut with a hurried knife, fanned wide in the space between the covers: a pale bar from board to board."""
        r = np.random.default_rng(12); L = []; aL, aR = s.foot["L"][0], s.foot["R"][0]; ht = s.BOARD / 2; f0 = (s.cover["L"](np.array([[0, aL, -ht]]))[0] + s.cover["R"](np.array([[0, aR, -ht]]))[0]) / 2; lean = s.bk["lean"] * DEG; up = np.array([0, np.sin(lean), np.cos(lean)]); skin = T.Body(s.body.V, s.b.F) if hasattr(s.b, "F") else s.b
        for a in np.concatenate([np.linspace(-71, -20, 8), np.linspace(-8, 8, 3), np.linspace(20, 71, 8)]) + r.normal(0, 2.0, 19):
            wd = np.interp(abs(a), [0, 15, 35, 60, 71], [.010, .016, .030, .046, .053]) * r.uniform(.86, 1.06); d = np.array([np.sin(a * DEG), -np.cos(a * DEG), 0]); nv, nu = 9, 8; sl = r.uniform(-.20, .20); hh = h * r.uniform(.84, 1.0); v = np.linspace(0, 1, nv); root = f0 + [np.sin(a * DEG) * .010, -.0035 - .0030 * np.cos(a * DEG), .002]; X = np.zeros((nv, nu, 3)); un = np.linspace(0, 1, nu); cut = 1 + sl * (un - .3) + .05 * np.sin(un * 7 + a)
            for k, u in enumerate(un): X[:, k] = root + up * (hh * cut[k] * v)[:, None] + d * (wd * u * (.80 + .20 * v))[:, None]
            c = np.cross(d, up); X += c * (.0045 * np.sin(v * 2.0 + a)[:, None] * un[None] ** 2 * r.uniform(.4, 1.2))[..., None]
            for S in "LR":  # they lie before the boards, not in them
                g_ = s.P.sheet["board" + S][1]; F_ = T.grid_faces(*g_.shape[:2]); B_ = T.Body(g_.reshape(-1, 3), F_); w_ = s.cover[S](np.array([[.1, .05, -.1]]))[0] - s.cover[S](np.array([[.1, .05, 0]]))[0]; B_ = B_ if (B_.N @ w_).mean() > 0 else T.Body(g_.reshape(-1, 3), F_[:, ::-1]); e_, n_, _c = B_.dist(X.reshape(-1, 3), 8); near = B_.t.query(X.reshape(-1, 3))[0] < .03; X = X + (n_ * (np.maximum(.0022 + .0016 * r.random() - e_, 0) * near)[:, None]).reshape(X.shape)
            X = skin.push(X, .0040, 3); L.append((X.reshape(-1, 3), T.grid_faces(nv, nu).tolist()))
        v, F = join(L); z0 = f0[2]; s.P.put("stubs", v, np.array(F), BONE, .0007, 0, .9); s.P.paint("stubs", hexc(BONE) * (.86 + .14 * noise(v, .03, 3) - .25 * smoothstep((z0 + .03 - v[:, 2]) / .03))[:, None])

    def book(s, swag=True):
        """A girdle book, the way monks carried them: no boards (she wears those), the block wrapped like a parcel in the sleeve cut off her coat,
        drawn together above it, whipped with cord and hung in a leather frog on the belt. The sleeve is a hand too short: the foot of the block stays bare.
        The empty cuff has fallen over the edge and hangs down flat on the outside, its two buttons in line."""
        W = s.W; R, c = s.bookR, s.bookc; X, Y, Z = s.bsize; w = lambda p: c + np.asarray(p) @ R.T; zz_ = np.array([0, 0, 1.0])
        L = s.L; bp = s.bp(s.qh); bn = s.bp(s.qh, 0, 1.0) - bp; bn /= np.linalg.norm(bn); t0 = np.cross(zz_, bn); zn = bp[2] - .076; q = W[(np.abs(W[:, 2] - zn) < .016) & (np.abs((W - bp) @ t0) < .045) & ((W - bp) @ bn > -.06) & ((W - bp) @ bn < .045)]; hh = max(((q - bp) @ bn).max() + .0025, .0012); nk = bp + bn * (hh + .0036 + .0245); nk[2] = zn; NK = (nk - c) @ R  # the neck of the sack in book space, tight against the hip
        th = lambda q: Z * (.90 + .20 * (q / X + .5))  # damp has swollen the fore edge
        nu = 60; cr = .003; TY, SL = (-.070, .062), (.017, -.024); T0, T1 = TY  # the two turns of chain: level on the face that shows, pulled together towards her hip
        P2 = resample(np.array([[-X / 2 - .0100, -Y / 2, 0], [X / 2 - .010, -Y / 2, 0], [X / 2 - .006, -Y / 2 + cr, 0], [X / 2 - .006, Y / 2 - cr, 0], [X / 2 - .010, Y / 2, 0], [-X / 2 + .045, Y / 2, 0], [-X / 2 - .0100, Y / 2 - .010, 0]]), 90); u = np.linspace(-.5, .5, nu + 1); rr = np.random.default_rng(4); pg = np.convolve(rr.normal(0, 1, nu + 9), np.ones(3) / 3, "same")[4:-4]; G = np.zeros((90, nu + 1, 3))
        for a, p in enumerate(P2):
            f1 = np.clip((p[0] / X + .5), 0, 1) ** 6; sag = .0035 * np.sin(p[1] * 21 + 1) * f1; G[a] = np.stack([p[0] - .010 * f1 * np.cos(np.pi * u) + .0016 * pg * f1, p[1] + .0012 * pg * (1 - f1) * np.sign(p[1]), u * (th(max(p[0], -X / 2)) - .004) * (1 - (max(-X / 2 - p[0], 0) / .0132) ** 2) ** .45 + sag], 1)
        s.P.put("pages", w(G.reshape(-1, 3)), T.grid_faces(90, nu + 1), BONE, 0, 0, .9); line = np.tile(.80 + .20 * np.clip(np.convolve(rr.normal(0, 1.2, nu + 5), np.ones(2) / 2, "same")[2:-2], -1, 1), 90); V = G.reshape(-1, 3); s.P.paint("pages", hexc(BONE) * (line * (1 - .35 * smoothstep(noise(V, .09, 6) - .1)))[:, None])
        L2 = []  # paper slips, her place marks
        for y1, zz, wd, ln, cu, tilt in ((-.37, -.24, .009, .013, 4, -.10), (-.165, .15, .012, .036, -15, .16), (-.145, .20, .010, .050, -11, .07), (.03, -.08, .010, .011, 3, -.05), (.115, .27, .010, .029, 16, -.20), (.34, -.14, .011, .040, 12, .12)):  # torn off and stuck in as she read: two at the same place
            t = np.linspace(-.02, ln, 7); q = np.stack([np.stack([X / 2 - .010 + t, y1 * Y + b * wd * (1 - .25 * (t > ln * .8) * (b > 0)) + tilt * t - 6 * np.maximum(t, 0) ** 2, zz * Z + cu * np.maximum(t, 0) ** 2 + .05 * b * wd], 1) for b in (-.5, .5)], 1); L2.append((q.reshape(-1, 3), T.grid_faces(7, 2).tolist()))
        v, F = join(L2); s.P.put("slips", w(v), np.array(F), "#c9b98f", .0006, 0, .9)
        # the wrap: one piece of wool from the outer fore edge round the spine to the inner one, gathered at the neck
        nc, nb, ng = 96, 58, 22; cc = np.linspace(0, 1, nc); rows = []; o = .0040; zf, zs = th(X / 2) / 2 + o, th(-X / 2) / 2 + o
        base = [np.array([X / 2 + .012 - (X + .012) * q, -(zf + (zs - zf) * q), 0]) for q in np.linspace(0, 1, 30)] + [np.array([-X / 2 - .013 * np.sin(q), -zs * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .8, 0]) for q in np.linspace(0, np.pi, 16)[1:-1]] + [np.array([-X / 2 + (X + .012) * q, zs + (zf - zs) * q, 0]) for q in np.linspace(0, 1, 30)]
        B = resample(np.array(base), 6 * nc)[:, :2]; B0 = B.copy()
        for _ in range(60): B[1:-1] += .5 * (.5 * (B[:-2] + B[2:]) - B[1:-1])
        B = B0 + (B - B0) * smoothstep(np.minimum(np.arange(6 * nc), np.arange(6 * nc)[::-1]) / 40.0)[:, None]; B = resample(np.column_stack([B, 0 * B[:, 0]]), nc)[:, :2]; tg = np.gradient(B, axis=0); nn = np.stack([tg[:, 1], -tg[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]; nn *= np.sign((nn * (B - B.mean(0))).sum()); ang = np.pi * (1 - 2 * cc)  # the slit faces the fore edge
        ka, kb = .0480, .0140; kc, ks = -np.cos(ang * .985), -np.sin(ang * .985); KV = (-t0 * (ka * kc)[:, None] - bn * (kb * ks)[:, None]) @ R; kn = np.stack([kc / ka, ks / kb], 1); kn /= np.linalg.norm(kn, axis=1)[:, None]; KV_n = (-t0 * kn[:, :1] - bn * kn[:, 1:]) @ R; pl = np.cos(2 * np.pi * (14.5 * cc + .30 * np.sin(2 * np.pi * cc * 2 + 1))); wr = noise(np.stack([B[:, 0], cc * 0, B[:, 1]], 1), .07, 5); flat_ = np.clip(1 - np.abs(np.abs(B[:, 1]) - zf) / .02, 0, 1) * (np.abs(B[:, 0]) < X / 2)
        dx, dl = .125, np.hypot(.125, T1 - T0); zq_ = np.clip(B[:, 1] / zs, -1, 1); inn_ = smoothstep((zq_ + 1) / 2); bk = smoothstep((-X / 2 + .004 - B[:, 0]) / .008); ty = [a + q * inn_ for a, q in zip(TY, SL)]; y0w = -Y / 2 + .026 - .039 * smoothstep((.34 * X - B[:, 0]) / (.60 * X)); y1w = Y / 2 + .003 - .009 * bk * (1 - inn_) + .0022 * np.sin(cc * 23 + 2)  # at the back the cut sleeve hangs below the block, in front it is too short
        DF = ((.150, .013, .42, .8, .02), (.262, .012, .55, .7, -.02), (.372, .012, .30, 1.0, .035), (.438, .010, .58, .75, .02), (.500, .012, .52, .7, -.02), (.566, .010, .50, .8, -.015), (.634, .012, .34, 1.0, -.035), (.742, .012, .55, .7, .02), (.860, .013, .45, .8, -.02)); fo = lambda t: np.clip(sum(k_ * np.exp(-((cc - c0 - dr * (1 - t)) / w0) ** 2) * smoothstep((t - t0_) / (1 - t0_)) for c0, w0, t0_, k_, dr in DF), 0, 1.1)  # folds that the neck draws up over the shoulder of the block
        # the bare foot of the block: flyleaves at both sides, the sewn back between them
        Bf = B[2:-2] - nn[2:-2] * (o - .0004); sp_ = smoothstep((-X / 2 + .004 - Bf[:, 0]) / .006); ga = sp_ * .0010 * np.abs(np.sin(np.linspace(0, 1, len(Bf)) * np.pi * 34)); lf = np.array([np.stack([Bf[:, 0] - ga * 0 + nn[2:-2, 0] * (ga - .0006 * (j == 0)), np.full(len(Bf), -Y / 2 + yy + .0008 * np.sin(np.arange(len(Bf)) * .7) * (j == 0)), Bf[:, 1] + nn[2:-2, 1] * (ga - .0006 * (j == 0))], 1) for j, yy in enumerate((0, .003, .012, .024, .044, .060))]); V = lf.reshape(-1, 3); s.P.put("leaf", w(V), T.grid_faces(6, len(Bf))[:, ::-1], "#a3926e", .0008, 0, .9); s.P.paint("leaf", (hexc("#a3926e") * (1 - np.tile(sp_, 6))[:, None] + hexc("#6d5a41") * np.tile(sp_, 6)[:, None]) * (1 + .16 * noise(V, .03, 8))[:, None])
        lw = np.append(0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))); kb_, ab_, bb_ = bites(lw[-1], 23); iw = np.clip(np.searchsorted(kb_, lw, "right") - 1, 0, len(ab_) - 1); cutw = -.45 * (ab_[iw] + (bb_[iw] - ab_[iw]) * (lw - kb_[iw]) / (kb_[iw + 1] - kb_[iw]))
        for t in np.linspace(0, 1, nb + 1):  # the chain bites into the wool; between the turns it bags out
            y = y0w + (y1w - y0w) * t; yy = y + .0030 * np.sin(cc * 31 + 1); dg = np.abs(B[:, 0] - (-.070 + dx * (y - T0) / (T1 - T0))) * (T1 - T0) / dl; dgo = np.exp(-(dg / .0080) ** 2) * (B[:, 1] < 0) * flat_ * smoothstep((y - T0 + .004) / .01) * smoothstep((T1 - y + .004) / .01); wide = np.maximum(sum(np.exp(-((yy - a) / .0150) ** 2) for a in ty), np.exp(-(dg / .0135) ** 2) * (B[:, 1] < 0) * flat_ * smoothstep((y - T0 + .010) / .02) * smoothstep((T1 - y + .010) / .02))
            run = np.clip(sum(k * np.exp(-((cc - q0 - .012 * np.sin(t * 5 + q0 * 40)) / w0) ** 2) * smoothstep((t - t0_) / (1.02 - t0_)) for q0, w0, t0_, k in ((.075, .011, .30, 1), (.205, .012, .15, 1), (.330, .012, .42, .7), (.590, .017, .50, .6), (.665, .012, .25, 1), (.815, .012, .35, .8), (.905, .014, .50, 1))), 0, 1); w2 = noise(np.stack([B[:, 0], y, B[:, 1]], 1), .085, 15).clip(-1.4, 1.4); fr_ = smoothstep((-Y / 2 + .004 - y) / .012)
            roll = sum(np.exp(-((np.abs(yy - a) - .0165) / .0070) ** 2) for a in ty) * (.65 + .35 * np.sin(cc * 57 + 3)); bd = sum(np.exp(-((y - a) / .0052) ** 2) for a in (-.108, -.030, .020, .102)) * bk * (1 - np.abs(zq_) ** 5)  # the bands the book was sewn on press through the wool, and so do the two edges of its back
            h = -.0060 * np.maximum(sum(np.exp(-((yy - a) / .0085) ** 2) for a in ty), dgo) + .0038 * roll + .0058 * (1 - wide) * (.72 + .28 * wr.clip(-1, 1)) * (.35 + .65 * smoothstep(t / .14)) * (1 - .70 * bk) + .0056 * bd - .0014 * bk * (1 - np.clip(bd, 0, 1)) + .0024 * np.exp(-((B[:, 0] + X / 2 + .001) / .006) ** 2) * (1 - .6 * wide) + .0040 * run * (1 - .75 * wide) + .0078 * fo(t) * (1 - .8 * wide) + .0026 * w2 * (1 - .7 * wide) + .0016 * np.sin(np.pi * np.clip((B[:, 0] / X + .5), 0, 1)) * np.sin(np.pi * t) ** .7 * flat_ + .0008 * wr + .0014 * np.sin(cc * 40 + t * 5) * (t < .12) - .0035 * fr_ + .0026 * fr_ * np.sin(cc * 41 + 2)
            rows.append(np.stack([B[:, 0] + nn[:, 0] * h + .003 * np.sin(t * 17) * (np.abs(cc - .5) > .49), y + (.0030 * np.sin(cc * 9 + 1) + cutw) * (t < .02), B[:, 1] + nn[:, 1] * h], 1))
        y1 = Y / 2 + .003; B2 = resample(np.array([[X / 2 + .012, -.003 - (zf - .003) * q, 0] for q in np.linspace(0, 1, 12)] + [list(p) for p in base] + [[X / 2 + .012, zf - (zf - .003) * q, 0] for q in np.linspace(0, 1, 12)]), nc)[:, :2]  # above the block the two edges meet
        for t in np.linspace(0, 1, ng + 1)[1:]:  # over the hard edge, flat across the top of the block, then up into the neck
            cl = smoothstep(t / .28); k = t ** .86; Bt = B * (1 - cl) + B2 * cl; k = t ** 1.05; A = np.stack([Bt[:, 0], 0 * cc, Bt[:, 1]], 1) * (1 - k) + (NK + KV) * [1, 0, 1] * k; amp = .0046 * np.sin(np.pi * np.clip(t * .86, 0, 1)) ** 1.1 + .0012 * t; q = A + (np.stack([nn[:, 0], 0 * cc, nn[:, 1]], 1) * (1 - k) + KV_n * k) * (amp * pl)[:, None]; rise = .22 * t ** .8 + .78 * t ** 2.1; ff = fo(1.0) * (1 - t); q = q + np.stack([nn[:, 0], 0 * cc, nn[:, 1]], 1) * (.0078 * ff * (1 - t) ** .5)[:, None]; rows.append(q * [1, 0, 1] + np.stack([0 * cc, y1w + (NK[1] + KV[:, 1] * t - y1w) * rise + .0065 * ff * np.sin(np.pi * np.clip(t * 1.7 + .08, 0, 1)) + .0026 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)) * pl, 0 * cc], 1))
        # the empty cuff: out of the whipping, over the edge of the block, down its outer face
        nkw = w(NK); s.nk = nkw; d0 = -R[:, 2] * 1.0; d0[2] = 0; d0 /= np.linalg.norm(d0); tv = np.cross(zz_, d0); PW = w(np.array(rows).reshape(-1, 3)); body = T.Body(PW, T.grid_faces(len(rows), nc)); body.N *= np.sign((body.N * (body.V - w([0, 0, 0]))).sum())
        rel = PW - nkw; ze = w([0, T1 + .012, 0])[2] - nkw[2]; zq = np.linspace(-.022, ze, 14); oq = np.array([np.quantile((rel @ d0)[(np.abs(rel @ tv) < .058) & (np.abs(rel[:, 2] - z) < .008)], .985) for z in zq]); oq = np.maximum.accumulate(oq); oq[1:-1] = .25 * oq[:-2] + .5 * oq[1:-1] + .25 * oq[2:]  # how far out the sack stands below the neck
        pth_ = spline(np.array([[0, 0], [.0003, .0050], [.0040, .0110], [.0130, .0132], [.0235, .0092], [.0318, .0000], [max(.0345, oq[0] + .0070), -.0120]] + [[max(o_ + .0076, .0345), z] for o_, z in zip(oq, zq)]), 260); al = np.append(0, np.cumsum(np.linalg.norm(np.diff(pth_, axis=0), axis=1))); LT = al[-1]
        def path(l):
            l = min(l, LT); a, b = np.interp(l, al, pth_[:, 0]), np.interp(l, al, pth_[:, 1]); e_ = np.array([np.interp(min(l + .003, LT), al, pth_[:, q]) - np.interp(max(l - .003, 0), al, pth_[:, q]) for q in (0, 1)]); e_ /= np.linalg.norm(e_); e = d0 * e_[0] + zz_ * e_[1]; return nkw + d0 * a + zz_ * b, e, np.cross(tv, e)
        wa = lambda l: np.interp(l, [0, .005, .012, .026, .055, LT], [.0480, .0486, .0510, .0545, .0580, .0600]); wb = lambda l: np.interp(l, [0, .005, .012, .026, .055, LT - .02, LT], [.0140, .0128, .0090, .0062, .0054, .0054, .0066]); S = [(l, wa(l), wb(l)) for l in np.concatenate([[.003, .007, .012], np.linspace(.018, LT, 16)])]
        K = []; ph = np.arctan2(-np.sin(ang), -np.cos(ang)); a_w = np.array([(R @ np.array([np.cos(q), 0, np.sin(q)])) for q in ph]); phw = np.arctan2(a_w @ tv, a_w @ d0); tb = .040  # turned back by four centimetres, as on the other sleeve
        for back, SS in ((0, S), (1, [(LT, wa(LT) + .0018, wb(LT) + .0024)] + [(l, wa(l) + .0034, wb(l) + .0046) for l in (LT - .0015, LT - .010, LT - .020, LT - .030, LT - tb + .001)] + [(LT - tb, wa(LT - tb) + .0010, wb(LT - tb) + .0022)])):
            for (l, a_, b_) in SS:
                p, e, up_ = path(l); k = smoothstep(l / .022); sq = np.abs(np.cos(phw)) ** (1 - .62 * k) * np.sign(np.cos(phw)); am = .0014 * (1 - .8 * k) * pl * (1 - .5 * back); wob = .0011 * k * np.sin(2 * phw + 30 * l) + .0008 * k * np.sin(3 * phw + 1); K.append(p - d0 * (.0150 * np.abs(np.sin(phw)) ** 2.4 * (1 - smoothstep((l - .030) / .075)) * smoothstep(l / .012))[:, None] + tv * (np.sin(phw) * (a_ + am))[:, None] + up_ * (sq * (b_ + am) + wob)[:, None] + e * (.0050 * k * np.sin(phw + .6))[:, None])
        K = np.array(K); nS = len(S); xq = np.linspace(-.066, .066, 23); OD = np.array([[np.quantile((rel @ d0)[m], .95) if (m := (np.abs(rel @ tv - x) < .010) & (np.abs(rel[:, 2] - z) < .009)).sum() > 4 else np.nan for x in xq] for z in zq])
        for r in OD: g_ = np.isfinite(r); r[:] = np.interp(xq, xq[g_], r[g_])
        OD = OD - oq[:, None]; tq = (t0 @ d0) / (t0 @ tv); top_ = smoothstep((zq + .046) / .030)[:, None]; OD = OD * (1 - top_) + (xq * tq)[None] * top_  # the neck hangs along the hip, the block is turned: the empty sleeve twists with the neck and lies on the slope of the sack, no tunnel under it
        for _ in range(3): OD[:, 1:-1] = .25 * OD[:, :-2] + .5 * OD[:, 1:-1] + .25 * OD[:, 2:]; OD[1:-1] = .25 * OD[:-2] + .5 * OD[1:-1] + .25 * OD[2:]
        from scipy.interpolate import RegularGridInterpolator as RGI; fo = RGI((-zq, xq), OD, bounds_error=False, fill_value=None); r_ = K - nkw; K = K + d0 * fo(np.stack([np.clip(-r_[..., 2], -zq[0], -zq[-1]), np.clip(r_ @ tv, xq[0], xq[-1])], -1))[..., None]
        for _ in range(5):  # it lies on the block, it does not go into it
            e_, n_, _c = body.dist(K[3:].reshape(-1, 3), 8); near = body.t.query(K[3:].reshape(-1, 3))[0] < .06; dd = (np.maximum(.0050 - e_, 0) * near).reshape(K[3:].shape[:2]); mv = np.minimum(dd, .010)
            for _k in range(10): mv = .25 * np.roll(mv, 1, 1) + .5 * mv + .25 * np.roll(mv, -1, 1)
            mv = np.stack([np.convolve(np.pad(m_, 1, mode="edge"), [.25, .5, .25], "valid") for m_ in mv.T], 1); K[3:] += (d0 * .95 + zz_ * .15)[None, None] * (mv * .9)[..., None]
        for r in K: rows.append((r - c) @ R)
        RW = np.array(rows); s.wrap = RW; nr = len(RW); s.P.put("wrap", w(RW.reshape(-1, 3)), T.grid_faces(nr, nc)[:, ::-1], WOOL, .0038, 1, .9); vv = w(RW.reshape(-1, 3)); rgb = np.tile(hexc("#232427"), (len(vv), 1)) * (1 + .12 * noise(vv, .05, 44))[:, None]; s.P.inside("wrap", "#46442f"); e1 = np.tile(np.exp(-((np.minimum(cc, 1 - cc)) / .012) ** 2), nr) * (np.repeat(np.arange(nr), nc) < nb + 6); s.P.paint("wrap", rgb * (1 - .5 * e1[:, None]) + hexc("#4c4b36") * .5 * e1[:, None])
        rg = np.linspace(0, 2 * np.pi, 41)[:-1]; Lw = []  # cord whipping, leather frog, buttons
        for k in range(5): Lw.append(tube(nkw - t0 * (((ka + .0040) * np.cos(rg) + .0006 * np.sin(rg * 3 + k)))[:, None] - bn * ((kb + .0040) * np.sin(rg))[:, None] + zz_ * (-.0150 + .0043 * k + .0012 * np.sin(rg + k))[:, None], .0021, 6, True))
        v, F = join([(a, np.asarray(b).tolist()) for a, b in Lw]); s.P.put("whipping", v, np.array(F), THREAD, 0, 0, .7)
        # the frog: one strap of belt leather, folded over the belt, riveted to itself below it, lying on the coat down to the neck of the sack
        bw_ = s.BW; C_ = s.surface("coat"); z1 = nkw[2] - bp[2]; uj = np.linspace(-.5, .5, 9); ra = np.concatenate([[bw_ / 2 - .010, bw_ / 2 - .003, bw_ / 2 + .0024, bw_ / 2 + .0030, bw_ / 2 + .0010, bw_ / 2 - .006], np.linspace(bw_ / 2 - .014, -bw_ / 2 + .004, 5), np.linspace(-bw_ / 2 - .004, z1 - .024, 15)]); rh = np.concatenate([[-s.BT - .0026, -s.BT - .0024, -s.BT * .75, -.0010, .0014, .0021], np.full(5, .0021), np.full(15, .0021)]); t_ = np.clip((-bw_ / 2 - ra) / (-bw_ / 2 - z1), 0, 1.2); wd = .045 - .015 * smoothstep(t_ / .95); wd = np.where(np.arange(len(ra)) == len(ra) - 1, wd * .62, np.where(np.arange(len(ra)) == len(ra) - 2, wd * .90, wd)); G = np.stack([s.bp(s.qh + uj * w_ - .008 * smoothstep(t) , a_, h_) for a_, h_, w_, t in zip(ra, rh, wd, t_)]); G[-1, :, 2] += .004 * (np.abs(uj) * 2) ** 2; m0 = 11; q_ = C_.drop(G[m0:].reshape(-1, 3), .0042, 8).reshape(G[m0:].shape); k_ = smoothstep((np.arange(len(q_)) + 1) / 5)[:, None, None]; G[m0:] = G[m0:] * (1 - k_) + q_ * k_
        for _ in range(8): G[m0 - 1:-1] = .25 * G[m0 - 2:-2] + .5 * G[m0 - 1:-1] + .25 * G[m0:]
        G[m0:] = C_.push(G[m0:].reshape(-1, 3), .0036, 2).reshape(G[m0:].shape); G[m0 + 1:-1, 1:-1] = .2 * (G[m0 + 1:-1, 1:-1] + G[m0:-2, 1:-1] + G[m0 + 2:, 1:-1] + G[m0 + 1:-1, :-2] + G[m0 + 1:-1, 2:]); F = T.grid_faces(*G.shape[:2]); n = np.cross(G[9, 4] - G[8, 4], G[8, 5] - G[8, 4]); F = F if n @ bn > 0 else F[:, ::-1]; s.P.put("frog", G.reshape(-1, 3), F, LEATHER, .0034, 1, .5); s.frogG = G; Lr = []
        for j in (2, 6): nr_ = np.cross(G[m0 + 2, j] - G[m0 + 1, j], G[m0 + 1, j + 1] - G[m0 + 1, j]); nr_ *= np.sign(nr_ @ bn); nr_ /= np.linalg.norm(nr_); Lr.append(button(G[m0 + 1, j] + nr_ * .0016, nr_, .0042))
        v, F = join(Lr); s.P.put("frogrivets", v, F, BRASS, 0, 0, .4, 1.0)
        sa, sb = ka + .0072, kb + .0072; e_ = np.linspace(0, 2 * np.pi, 121); sq_ = lambda c, p: np.sign(c) * np.abs(c) ** p; q2 = resample(np.stack([sa * sq_(np.cos(e_), .92), sb * sq_(np.sin(e_), .80), 0 * e_], 1), 64); tq2 = np.gradient(q2, axis=0); tq2[0] = tq2[-1] = q2[1] - q2[-2]; n2_ = np.stack([-tq2[:, 1], tq2[:, 0]], 1); n2_ /= np.linalg.norm(n2_, axis=1)[:, None]; n2_ *= np.sign((n2_ * q2[:, :2]).sum()); s.ribbon("frogstrap", nkw + zz_ * -.0060 + t0 * q2[:, :1] + bn * q2[:, 1:2], t0 * n2_[:, :1] + bn * n2_[:, 1:], .0140, .0028, up=[0, 0, 1.0])  # round the neck of the sack and riveted to the frog behind it
        Lb = []
        for ro in (nr - 2, nr - 5):  # the two sleeve buttons, one below the other along the seam, both on the band
            Xo = w(RW[ro]); oo = Xo - Xo.mean(0); out = oo @ d0 > 0; i = np.nonzero(out)[0][np.argmin(np.abs((oo @ tv)[out] - .019))]; du = Xo[(i + 2) % nc] - Xo[(i - 2) % nc]; dv = w(RW[ro + 1, i]) - w(RW[ro - 1, i]); n = np.cross(du, dv); n *= np.sign(n @ d0); n /= np.linalg.norm(n); Lb.append(button(Xo[i] + n * .0022, n, .0088))
        v, F = join(Lb); s.P.put("cuffbuttons", v, F, BRASS, 0, 0, .4, 1.0)
        # one library chain: round the foot of the block, up across its face, round the head of it, and from there to the front of the belt
        off = -.0002; ring_ = lambda y: np.stack([B[:, 0] + nn[:, 0] * off, y, B[:, 1] + nn[:, 1] * off], 1); fr = lambda y, q: np.array([[X / 2 + .0135, y - .004, -zf * .5], [X / 2 + .0125, y - .006, 0], [X / 2 + .0135, y + .55 * q - .004, zf * .5]]); Lc = []; s.turns = []
        RB = RW[:nb + 1]; o3 = np.stack([nn[:, 0], 0 * cc, nn[:, 1]], 1); groove = lambda y: np.stack([[np.interp(y[j], RB[:, j, 1], RB[:, j, k]) for k in range(3)] for j in range(nc)]) + o3 * .0044  # it lies in the groove it has pressed, also where that runs round an edge
        for y, y_, q_ in zip(TY, ty, SL): q = groove(y_); pth = resample(np.vstack([q, fr(y, q_)[::-1], q[:1]]), 160); s.turns.append(pth); Lc.append(chain(pth, .028, .0031))
        zo = lambda x: -(zf + (zs - zf) * (.5 - x / X)) - .0012; t = np.linspace(.03, .97, 40); x_ = -.070 + dx * t; y_ = T0 + (T1 - T0) * t; dia = np.stack([x_, y_, zo(x_)], 1); Lc.append(chain(dia, .028, .0031))
        v, F = join(Lc); s.P.put("bookchain", w(v), F, IRON, 0, 0, .4, .9)
        if swag:
            a = s.ring; b2 = w([X / 2 + .016, TY[1] - .006, -.010]); m = (a + b2) / 2 + [.0, -.040, -.085]; s.P.put("swag", *chain(resample(spline([a, m, b2], 60), 80), .028, .0032), IRON, 0, 0, .4, .9)

    def cull(s):
        """Take away what nobody can see: lower layers under the coat, so nothing can poke through."""
        s.body0 = s.P["body"]; t = T.Body(s.W, s.F); e = np.sort(np.concatenate([s.F[:, [0, 1]], s.F[:, [1, 2]], s.F[:, [2, 3]], s.F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); edge = np.zeros(len(s.W), bool); edge[np.unique(E[n == 1])] = True
        rim_ = edge.copy()
        for _ in range(3): edge[np.unique(E[edge[E].any(1)])] = True  # two centimetres of every lower layer stay under the edges
        def behind(V, N, C, off=.0090, reach=.085, step=.006):  # walk outward along the normal: how far away is the cover (9 = there is none)
            t = cKDTree(C); g = np.full(len(V), 9.0); near = np.nonzero(t.query(V, distance_upper_bound=reach + .02, workers=-1)[0] < 9)[0]
            for h in np.arange(-.030, reach, step):
                q = near[g[near] > 8]; d, i = t.query(V[q] + N[q] * h, distance_upper_bound=off, workers=-1); ok = np.isfinite(d); g[q[ok]] = ((C[i[ok]] - V[q[ok]]) * N[q[ok]]).sum(1)
            return g
        def inner(k):
            V, F = np.asarray(s.P[k][0], float), np.asarray(s.P[k][1]); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); m = np.ones(len(V), bool); m[np.unique(E[n == 1])] = False; return V[m]
        q = s.F[~edge[s.F].any(1)]; dense = lambda V, q: np.concatenate([V[np.unique(q)], V[q].mean(1)] + [(V[q[:, k]] + V[q[:, (k + 1) % 4]]) / 2 for k in range(2)]); Cv, Ca = dense(s.W, q), dense(s.W, s.F); s.Wv, s.Sv = inner("waistcoat"), inner("shirt")
        def islands(F, vis, few=80):  # a visible speck in the middle of a hidden part is a gap in the test, not a gap in the coat
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
            e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = e[vis[e].all(1)]; n = len(vis); _k, l = cc(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False); return vis & (np.bincount(l)[l] >= few)
        def socket(k, V, N):  # round the torn armhole shirt and waistcoat go on under the coat: a raised arm opens it wide
            return cKDTree(s.ring_).query(V)[0] < dict(waistcoat=.080, shirt=.055)[k] if k in ("waistcoat", "shirt") and hasattr(s, "ring_") else np.zeros(len(V), bool)
        for k in ("waistcoat", "shirt", "trousers", "body"):
            V, F, *a = s.P[k]; V = np.asarray(V, float); F = np.asarray(F); N = T.Body(V, F).N; N = N * (np.sign((N * ((V - s.J2["Chest"]) * [1, 1, 0])).sum()) if k == "shirt" else 1); gap = behind(V, N, Cv); g0 = gap.copy()
            if k == "body": g1 = behind(V, N, np.concatenate([s.Sv, s.Wv])); g1 = np.where(V[:, 2] < 1.545 + s.J2["Neck"][2] - s.J["Neck"][2], g1, 9); gap = np.minimum(gap, g1); far = (np.linalg.norm(V - s.J2["RightHand"], axis=1) > .30) & (np.linalg.norm(V - s.J2["LeftHand"], axis=1) > .16); gap = np.where(far, gap, 9)
            if k == "shirt": gap = np.minimum(gap, behind(V, N, s.Wv))
            if k == "shirt": sh_need = np.maximum(.0048 - behind(V, N, s.Wv), 0)
            if k == "trousers": gap = np.where(V[:, 2] > 1.10, gap, 9)
            gap = np.where((k == "body") & (np.abs(V[:, 0] - s.J2["Neck"][0]) < .034) & (V[:, 1] < s.J2["Neck"][1] - .03) & (V[:, 2] > s.J2["Neck"][2] - .175), 9, gap); hid = ~islands(F, gap >= 8); d = cKDTree(V[~hid]).query(V)[0] if (~hid).any() else np.zeros(len(V)); go = hid & (d > dict(waistcoat=.040, shirt=.034, body=.010).get(k, .016)) & ~socket(k, V, N); need = np.where(hid & ~go, np.maximum(.0065 - gap, 0), 0); need = np.maximum(need, np.where(~go, np.maximum(.0060 - behind(V, N, Ca), 0), 0)) if k in ("waistcoat", "shirt", "trousers") else need; need = np.maximum(need, np.where(~go, sh_need, 0)) if k == "shirt" else need; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); q = need.copy()
            for _ in range(6):
                z = np.zeros(len(V)); c = np.zeros(len(V)); np.add.at(z, e[:, 0], q[e[:, 1]]); np.add.at(z, e[:, 1], q[e[:, 0]]); np.add.at(c, e.ravel(), 1); q = np.where(hid | (need > 0), np.maximum(need, .5 * q + .5 * z / np.maximum(c, 1)), .5 * z / np.maximum(c, 1) * .6)
            hold = np.zeros(len(V))
            if k == "shirt":  # the last hand's breadth of the left sleeve is gathered into its cuff: pressed flat as a whole, never point by point, and never taken away
                w_ = s.J2["LeftHand"]; ax_ = w_ - s.J2["LeftLowerArm"]; ax_ = ax_ / np.linalg.norm(ax_); u_ = (w_ - V) @ ax_; hold = (np.linalg.norm(V - w_ + ax_ * u_[:, None], axis=1) < .080) * (u_ > -.04) * (1 - smoothstep((u_ - .125) / .030)); go &= hold <= 0; pr = np.clip(.0062 - behind(V, N, Ca), 0, .02) * (hold > 0); out_ = V - w_ + ax_ * u_[:, None]; out_ /= np.maximum(np.linalg.norm(out_, axis=1), 1e-6)[:, None]
                for _ in range(24): z = np.zeros(len(V)); c = np.zeros(len(V)); np.add.at(z, e[:, 0], pr[e[:, 1]]); np.add.at(z, e[:, 1], pr[e[:, 0]]); np.add.at(c, e.ravel(), 1); pr = np.maximum(.985 * pr, z / np.maximum(c, 1)) * (hold > 0)
                print("sleeve at the cuff pressed in by at most %.1f mm, %d points" % (pr.max() * 1000, (pr > .0005).sum())); pr = pr * hold * smoothstep((u_ - .0800) / .0060); V = V - out_ * np.minimum(pr, np.maximum(np.linalg.norm(V - w_ + ax_ * u_[:, None], axis=1) - .0335, 0))[:, None]; q = q * (1 - hold)
            V = V - N * q[:, None]
            if k != "body":
                if k == "shirt":
                    wc = T.Body(np.asarray(s.P["waistcoat"][0], float), np.asarray(s.P["waistcoat"][1]))
                    for _ in range(4): e_, n_, c_ = wc.dist(V, 5); bad = (e_ > -.0052) & (e_ < .030) & (np.linalg.norm(V - c_ - n_ * e_[:, None], axis=1) < .010); V = V - n_ * (np.where(bad, e_ + .0056, 0))[:, None]
                for _ in range(3): e_, n_, c_ = t.dist(V, 4); d_, i_ = t.t.query(V); bad = (e_ > -.0050) & (e_ < .030) & (np.linalg.norm(V - c_ - n_ * e_[:, None], axis=1) < .008) & ~rim_[i_]; V = V - n_ * (np.where(bad & (hold <= 0), e_ + .0055, 0))[:, None]
            s.__dict__.setdefault("culled", {})[k] = (F.copy(), go.copy(), V.copy()); F = F[~go[F].all(1)]; u = np.unique(F); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.hole_ = m[s.hole_] if k == "shirt" and hasattr(s, "hole_") else getattr(s, "hole_", None); s.P[k] = (V[u].astype(np.float32), m[F], *a); vc = s.P.__dict__.get("vc", {})
            if k in vc: vc[k] = tuple(None if q_ is None else q_[u] for q_ in vc[k])

    def cap(s, m=10, j=8):
        """The gathered sleeve goes on up to the armhole of the shirt: a raised arm opens the torn shoulder of the coat, and between shirt and sleeve there was nothing."""
        if s.pose != "a" or getattr(s, "hole_", None) is None: return
        S, W = (T.Body(np.asarray(s.P[k][0], float), np.asarray(s.P[k][1])) for k in ("shirt", "waistcoat")); C = T.Body(np.asarray(s.W, float), s.F); e0 = s.J2["RightUpperArm"]; ax = s.J2["RightLowerArm"] - e0; ax = ax / np.linalg.norm(ax); A1 = np.array([0, -1.0, 0]); A1 -= ax * (A1 @ ax); A1 /= np.linalg.norm(A1); B1 = np.cross(ax, A1)
        cyl = lambda P: ((P - e0) @ ax, np.arctan2((P - e0) @ B1, (P - e0) @ A1), np.hypot((P - e0) @ A1, (P - e0) @ B1)); back = lambda t, a, r: e0 + ax * t[..., None] + A1 * (np.cos(a) * r)[..., None] + B1 * (np.sin(a) * r)[..., None]
        for B in (S, C, W): B.N *= np.sign((B.N * ((B.V - [0, .01, 1.35]) * [1, 1, 0])).sum())
        V, F, *q = s.P["rsleeve"]; X = np.asarray(V, float).reshape(-1, 72, 3); t, a, r = cyl(X); a0 = np.angle(np.exp(1j * a[:j + 1]).mean(0)); h = s.hole_[s.hole_ >= 0]; assert len(h) > 30, "the armhole of the shirt is gone"
        tR, aR, rR = cyl(S.V[h]); o = np.argsort(aR); sm = lambda v, k: [v := .25 * np.roll(v, 1) + .5 * v + .25 * np.roll(v, -1) for _ in range(k)][-1]; tg, rg = (sm(np.interp(a0, aR[o], v[o], period=2 * np.pi), 3) for v in (tR, rR))
        t1, r1 = t[j], r[j]; way = np.abs(t1 - tg) + np.abs(r1 - rg); Y = []
        for k in range(m):
            u = k / m; tk = tg + (t1 - tg) * u; tube_ = np.array([np.interp(tk[c], t[:j + 1, c], r[:j + 1, c]) for c in range(72)]); w = smoothstep(u * way / np.minimum(.055, way)); Y.append(back(tk, a0, rg + (tube_ - rg) * w))
        Y = np.array(Y + [X[j]])
        for _ in range(6): Y[1:-1] = .5 * Y[1:-1] + .25 * (Y[:-2] + Y[2:]); Y[1:-1] = .5 * Y[1:-1] + .25 * (np.roll(Y[1:-1], 1, 1) + np.roll(Y[1:-1], -1, 1))
        def under(P, B, gap):  # stays below a layer wherever one lies over it
            for _ in range(4): e, n, c = B.dist(P, 5); b = (e > -gap) & (e < .035) & (np.linalg.norm(P - c - n * e[..., None], axis=-1) < .009); P = P - n * np.where(b, e + gap + .0004, 0)[..., None]
            return P
        M = Y[1:-1]
        for _ in range(3): M = under(under(M, W, .0032), C, .0058); N = np.concatenate([Y[:1], M, Y[-1:]]); M = .6 * M + .2 * (N[:-2] + N[2:])
        Y[1:-1] = under(under(M, W, .0030), C, .0055); d = Y[0] - Y[1]; d /= np.linalg.norm(d, axis=1)[:, None]; L = Y[0] + d * .008; e, n, _c = S.dist(L, 4); L -= n * (e + .0016)[:, None]; Y[0] -= S.dist(Y[0], 4)[1] * .0009  # its edge lies a finger's breadth below the shirt
        X = np.concatenate([L[None], Y, X[j + 1:]]); i = np.arange(len(X) * 72).reshape(-1, 72); G = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); f0 = [int(v) for v in F[0]]; G = G if f0[1] == f0[0] + 72 else G[:, ::-1]; s.P["rsleeve"] = (X.reshape(-1, 3).astype(np.float32), G, *q)
        print("sleeve joined to the shirt: way from the armhole to the gathers %.0f to %.0f mm, %d rows" % (1e3 * way.min(), 1e3 * way.max(), len(X)))

    def wbcull(s):
        V, F, *a = s.P["wbuttons"]; t = cKDTree(s.W); n = 140; keep = [k for k in range(len(V) // n) if t.query(V[k * n:(k + 1) * n].mean(0))[0] > .022]; L = [(V[k * n:(k + 1) * n], [[i - k * n for i in f_] for f_ in F if k * n <= f_[0] < (k + 1) * n]) for k in keep]
        if L: v, q = join(L); s.P["wbuttons"] = (v.astype(np.float32), q, *a)
        else: del s.P["wbuttons"]
        if s.pose == "a": import plain; plain.Plain.shirtbuttons(s, (1.392, 1.322), "coat", "lapelLeft", "lapelRight", "waistcoat", "cross")

    def hair(s, n=900, seed=3, **kw):
        G, r = H.guides(s.b, s.J, n, seed, **kw); w = .0020 + .0034 * r; L = []
        for q, k in zip(G, w): L.append(tube(q, k * np.interp(np.linspace(0, 1, len(q)), [0, .2, .7, 1], [.8, 1, .75, .12]), 5))
        s.brows() if hasattr(s, "holes") else None; v, F = join(L); s.put("hair", v, F, "#26211e", 0, 0, .62); m = len(v); z = np.repeat(np.array([q[0, 2] for q in G]), [len(q) * 5 for q in G]); x = np.repeat(np.array([abs(q[0, 0]) for q in G]), [len(q) * 5 for q in G]); gr = smoothstep((x - .052) / .02) * smoothstep((1.80 - z) / .05); rr = np.repeat(r, [len(q) * 5 for q in G]); g = np.clip(gr * .9 * (rr > .35) + .5 * (rr > .93), 0, 1); s.P.paint("hair", hexc("#26211e") * (1 - g[:, None]) + hexc("#77716a") * g[:, None])

    def brows(s):
        """Plucked to a line in 1912, when that was modern. They never grew back."""
        r = np.random.default_rng(17); L = []; b = f.rest("L3")[0]; fc = np.nonzero((b.V[:, 1] < -.06) & (b.V[:, 2] > 1.74) & (b.V[:, 2] < 1.81))[0]; t2 = cKDTree(b.V[fc][:, [0, 2]])
        def on(x, z): d, i = t2.query(np.stack([x, z], -1), k=6); w = 1 / (d + 3e-4); w /= w.sum(-1, keepdims=True); return (b.V[fc[i]] * w[..., None]).sum(-2) * [0, 1, 0] + np.stack([x, 0 * x, z], -1), (b.N[fc[i]] * w[..., None]).sum(-2)
        for q, zs in ((1, [1.7690, 1.7738, 1.7760, 1.7712]), (-1, [1.7718, 1.7782, 1.7822, 1.7770])):
            for u in np.sort(r.uniform(0, 1, 74)):
                x0 = np.interp(u, [0, 1], [.0125, .0490]); z = lambda x: np.interp(x, np.linspace(.0125, .0490, 24), spline(np.array([[a, b_, 0] for a, b_ in zip((.0125, .026, .039, .049), zs)]), 24)[:, 1]); ln = r.uniform(.0050, .0085) * (1 - .35 * u); w = np.linspace(0, 1, 6); off = r.uniform(-.0011, .0011) * (1 - .75 * u); x = x0 + ln * w * .94; zz = np.array([z(k) for k in x]) + off * (1 - .7 * w) + .0007 * np.sin(np.pi * w) * (1 - u) - .0002; P, N = on(q * x, zz); L.append(tube(P + N * (.0001 + .0008 * np.sin(np.pi * w * .8))[:, None], .00026 * np.array([1, 1.1, 1, .85, .6, .15]), 4))
        v, F = join(L); s.put("brow", v, F, "#2b2522", 0, 0, .6)

    def eyes(s):
        for S, q in (("Left", 1), ("Right", -1)):
            c = np.array([.0320 * q, -.1181, 1.7486]); V, F = uvsphere(.01165); V = V + c; s.put("eye" + S, V, F, "#c9c2b6", 0, 0, .15)
            d = (V - c); d /= np.linalg.norm(d, axis=1)[:, None]; k = np.degrees(np.arccos(np.clip(-d[:, 1], -1, 1))); rgb = np.tile(hexc("#978c80"), (len(V), 1)); iris = smoothstep((30 - k) / 3); pup = smoothstep(((13 if q > 0 else 7) - k) / 2.5); rgb = rgb * (1 - iris[:, None]) + hexc("#3d463f") * iris[:, None]; rgb = rgb * (1 - pup[:, None]) + .01 * pup[:, None]; s.P.paint("eye" + S, rgb)

    def bp(s, q, a=0.0, h=0.0):
        """Point on the belt: q metres along it from the middle of the front (toward her left), a from its middle line up, h away from the coat."""
        q, a, h = np.broadcast_arrays(*(np.asarray(x, float) for x in (q, a, h))); n = len(s.L); l = s.Larc; x = np.mod(q + s.q0, l[-1]); P = np.stack([np.interp(x, l, np.append(s.L[:, k], s.L[0, k])) for k in range(3)], -1); O = np.stack([np.interp(x, l, np.append(s.oL[:, k], s.oL[0, k])) for k in range(3)], -1); O /= np.linalg.norm(O, axis=-1, keepdims=True)
        return P + O * h[..., None] + np.array([0, 0, 1.0]) * a[..., None]

    def qat(s, x, y):
        """Belt position nearest to a point seen from above."""
        i = np.argmin(np.linalg.norm(s.L[:, :2] - [x, y], axis=1)); q = s.Larc[i] - s.q0; L = s.Larc[-1]; return (q + L / 2) % L - L / 2

    def ribbon(s, name, C, N, w, th, col=LEATHER, rough=.5, up=None, **k):
        """Flat strip with soft edges along the points C: N is its outward side, w its width (number or per point)."""
        C, N = np.asarray(C, float), np.asarray(N, float); m = len(C); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.broadcast_to(N, C.shape); B = np.cross(N, t) if up is None else np.broadcast_to(np.asarray(up, float), C.shape); B = B - t * (B * t).sum(1)[:, None]; B /= np.linalg.norm(B, axis=1)[:, None]; N2 = np.cross(t, B); N2 *= np.sign((N2 * N).sum(1))[:, None]; w = np.broadcast_to(np.asarray(w, float), (m,)); e = np.minimum(.0012, w * .12)
        S = ((-.5, 0, 0.0), (-.5, 0, 1.0 - .0009 / th), (-.5, .8, 1.0), (-.5, 2.2, 1.0), (.5, -2.2, 1.0), (.5, -.8, 1.0), (.5, 0, 1.0 - .0009 / th), (.5, 0, 0.0)); R = np.stack([C + B * (a * w + b * e)[:, None] + N2 * (h * th) for a, b, h in S], 1); V = R.reshape(-1, 3); q = (m - 1) * 8; F = T.grid_faces(m, 8); flip = np.sign((np.cross(B[0], t[0]) @ N2[0])); F = F if flip > 0 else F[:, ::-1]; F = np.concatenate([F, np.stack([np.arange(m - 1) * 8 + 7, np.arange(1, m) * 8 + 7, np.arange(1, m) * 8, np.arange(m - 1) * 8], 1)[:, :: (1 if flip > 0 else -1)], [[0, 1, 6, 7], [1, 2, 5, 6], [2, 3, 4, 5], [q + 7, q + 6, q + 1, q], [q + 6, q + 5, q + 2, q + 1], [q + 5, q + 4, q + 3, q + 2]]])
        if name: s.P.put(name, V, F, col, 0, 0, rough, 0, 1)
        return V, F

    def rsleeve(s):
        """The shirt's right sleeve: runs up into the armhole, held by a brass garter, folded over twice above the elbow: two flat turns of linen, not a ring."""
        b, J = s.b, s.J; A = J["RightUpperArm"]; E = J["RightLowerArm"]; sel = b.bone(("RightUpperArm", "RightLowerArm", "RightShoulder")) > .4; limb = T.Limb(b, [A, E, J["RightHand"]], sel); nu = 72; ph = np.linspace(0, 2 * np.pi, nu + 1)[:-1]
        P = ((.000, .0060, .3, 0), (.030, .0090, .6, 0), (.060, .0104, .9, 0), (.090, .0118, 1.1, 0), (.120, .0132, 1.3, 0), (.150, .0150, 1.5, 0), (.180, .0166, 1.6, 0), (.205, .0168, 1.4, 0), (.222, .0142, 1.0, 0), (.232, .0108, .6, 0), (.238, .0098, .3, 0), (.244, .0108, .6, 0), (.254, .0136, 1.0, 0), (.268, .0138, 1.0, 0), (.281, .0122, .8, 0), (.292, .0108, .6, 0),
             (.2925, .0128, .3, 1), (.2935, .0146, .3, 1), (.2965, .0152, .4, 1), (.306, .0156, .6, 1), (.320, .0160, .8, 1), (.335, .0163, .9, 1), (.350, .0166, .9, 1), (.364, .0168, .8, 1), (.375, .0168, .6, 1), (.3815, .0162, .4, 1), (.3835, .0146, .3, 1), (.3832, .0118, .3, 2), (.3850, .0112, .6, 2), (.3920, .0114, 1.0, 2), (.4000, .0112, 1.1, 2), (.4085, .0104, 1.0, 2), (.4105, .0088, .7, 2), (.4090, .0070, .4, 2), (.398, .0058, .1, 2), (.380, .0048, 0, 2)); X = []
        for t0, o0, k, bd in P:
            fold = (.0022 * np.sin(ph * 5 + t0 * 38 + 1.2 * np.sin(ph * 2)) + .0016 * np.sin(ph * 9 - t0 * 55 + 2) + .0008 * np.sin(ph * 17 + t0 * 20)) if not bd else ((.0019 if bd == 1 else .0016) * np.sin(ph * 3 + t0 * 46) + .0012 * np.sin(ph * 7 - t0 * 60 + 1) + .0007 * np.sin(ph * 12 + t0 * 25)) + sum(a_ * (np.exp(-(q_ / .30) ** 2) - .7 * np.exp(-((q_ - .50) / .30) ** 2)) for a_, q_ in ((.0032, np.angle(np.exp(1j * (ph - .8 - (t0 - .30) * 16)))), (.0026, np.angle(np.exp(1j * (ph + 1.9 - (t0 - .30) * -13)))), (.0024, np.angle(np.exp(1j * (ph - 2.7 - (t0 - .30) * 9)))))); X.append(limb.p(ph, t0 + (.0105 * np.sin(ph + 2.2) + .0034 * np.sin(ph * 3 + 1)) * min(t0 / .2, 1) + (0 if not bd else .0050 * np.sin(ph + .4) * smoothstep((t0 - .375) / .010) if bd == 1 else (.0105 * np.sin(ph + 2.6) + .0022 * np.sin(ph * 3 + .5)) * smoothstep((t0 - .384) / .020)), np.maximum(o0 + fold * k, .003)))
        X = np.array(X); i = np.arange(len(X) * nu).reshape(-1, nu); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); s.put("rsleeve", X.reshape(-1, 3), F, LINEN, 0, 1, .8); X = np.asarray(s.P["rsleeve"][0], float); N = T.Body(X, F).N; tt = (np.array([p[0] for p in P]) * 79).astype(int); c = follow(limb.ax[tt][:, None] * np.ones((1, nu, 1)), s.M).reshape(-1, 3) if s.pose != "a" else np.repeat(limb.ax[tt], nu, 0)
        if (N * (X - c)).sum() < 0: s.P["rsleeve"] = (s.P["rsleeve"][0], F[:, ::-1], *s.P["rsleeve"][2:])
        t = .238; g = np.linspace(0, 2 * np.pi, 97)[:-1]; r = limb.p(g, np.full(96, t) + .0105 * np.sin(g + 2.2) + .0034 * np.sin(g * 3 + 1), .0112 + .0004 * np.sin(g * 24)); v, F = tube(r, .0022, 8, True); s.put("garter", v, F, BRASS, 0, 0, .35, 1.0)

    def armhole(s, V):
        """The cut edge of the right armhole falls onto the linen."""
        q = s.g.ids["RightS"]; V = V.copy(); m = len(q) - 1; e0, w0 = s.J2["RightUpperArm"], s.J2["RightLowerArm"]; ax = (w0 - e0) / np.linalg.norm(w0 - e0); A1 = np.array([0, -1.0, 0]); A1 -= ax * (A1 @ ax); A1 /= np.linalg.norm(A1); B1 = np.cross(ax, A1); cyl = lambda P: ((P - e0) @ ax, np.arctan2((P - e0) @ B1, (P - e0) @ A1), np.hypot((P - e0) @ A1, (P - e0) @ B1))
        t0, f0, r0 = cyl(V[q[0]]); fg = np.linspace(-np.pi, np.pi, 73)[:-1]; o = np.argsort(f0); sm = lambda v, k=9: [v := .25 * np.roll(v, 1) + .5 * v + .25 * np.roll(v, -1) for _ in range(k)][-1]; tg, rg = (sm(np.interp(fg, f0[o], v[o], period=2 * np.pi)) for v in (t0, r0))
        W = np.array(s.P["rsleeve"][0], float); t, a, r = cyl(W); te, re_ = (np.interp(a, fg, v, period=2 * np.pi) for v in (tg, rg)); cap = re_ - .0075 + .30 * np.maximum(t - te, 0); X = np.minimum(r, cap).reshape(-1, 72); n_ = 12  # the gathered linen has to pass through the armhole: no wider than the hole itself, then it swells slowly
        for _ in range(4): X[1:n_] = .25 * X[:n_ - 1] + .5 * X[1:n_] + .25 * X[2:n_ + 1]; X[:n_] = .25 * np.roll(X[:n_], 1, 1) + .5 * X[:n_] + .25 * np.roll(X[:n_], -1, 1)
        ph_ = np.linspace(0, 2 * np.pi, 73)[:-1]; am_ = np.interp(np.arange(len(X)), [0, 3, 6, 8, 10, 11, 12], [.0010, .0022, .0034, .0040, .0024, .0008, 0])[:, None]; ro = np.arange(len(X))[:, None]; X -= am_ * ((1 - np.abs(np.sin(5.5 * ph_ + .7 * np.sin(2 * ph_ + .4) + .10 * ro))) ** 1.4 * (.65 + .35 * np.sin(3 * ph_ + 1 + .2 * ro)) + .25 * (1 - np.abs(np.sin(8.5 * ph_ - .16 * ro))) ** 2)  # small pleats run up from the garter and die out at the hole
        k = X.ravel() / r; ctr = e0 + ax * t[:, None]; s.P["rsleeve"] = ((ctr + (W - ctr) * k[:, None]).astype(np.float32), *s.P["rsleeve"][1:]); B = T.Body(np.asarray(s.P["rsleeve"][0], float), s.P["rsleeve"][1])
        G = np.array(s.P["garter"][0], float).reshape(-1, 8, 3); c = G.mean(1); lin = T.Body(np.asarray(s.P["rsleeve"][0], float), s.P["rsleeve"][1]); mid = (e0 + ax * ((c - e0) @ ax)[:, None]); lin.N *= np.sign((lin.N * (lin.V - (e0 + ax * ((lin.V - e0) @ ax)[:, None]))).sum()); o_ = c - mid; o_ /= np.linalg.norm(o_, axis=1)[:, None]; e, n, _c = lin.dist(c, 6); mv = .0012 - e
        for _ in range(3): mv = np.maximum(mv, .25 * np.roll(mv, 1) + .5 * mv + .25 * np.roll(mv, -1))
        for _ in range(4): mv = .25 * np.roll(mv, 1) + .5 * mv + .25 * np.roll(mv, -1)
        G += (o_ * mv[:, None])[:, None]; s.P["garter"] = (G.reshape(-1, 3).astype(np.float32), *s.P["garter"][1:])  # the brass spring sits on the pleats
        R_ = np.asarray(s.P["rsleeve"][0], float).reshape(-1, 72, 3)[2:12]; B2 = T.Body(R_.reshape(-1, 3), T.grid_faces(10, 72)); B2.N *= np.sign((B2.N * (B2.V - np.repeat(R_.mean(1), 72, 0))).sum())  # the coat goes round the linen, also under the arm
        ids = np.concatenate([s.g.ids["RightF"][3:s.g.va + 9, -12:].ravel(), s.g.ids["RightB"][3:s.g.va + 9, -12:].ravel()])
        for _ in range(3): e, n, _c = B2.dist(V[ids], 4); d = B2.t.query(V[ids])[0]; V[ids] += n * (np.where((e < .0050) & (e > -.040) & (d < .045), .0050 - e, 0))[:, None]
        t_, ph_, rr_ = cyl(np.asarray(s.P["rsleeve"][0], float)); tb, pb = np.linspace(-.08, .20, 29), np.linspace(-np.pi, np.pi, 41)[:-1]; RL = np.array([[(lambda k: rr_[k].max() if k.any() else np.nan)((np.abs(t_ - t) < .009) & (np.abs(np.angle(np.exp(1j * (ph_ - a)))) < .13)) for a in pb] for t in tb])  # how far out the linen comes, round the arm
        for r_ in RL.T: g_ = np.isfinite(r_); r_[:] = np.interp(tb, tb[g_], r_[g_]) if g_.any() else np.nanmedian(RL)
        for _ in range(3): RL = .25 * np.roll(RL, 1, 1) + .5 * RL + .25 * np.roll(RL, -1, 1); RL[1:-1] = .25 * RL[:-2] + .5 * RL[1:-1] + .25 * RL[2:]
        from scipy.interpolate import RegularGridInterpolator as RGI; lin_ = RGI((tb, np.append(pb, np.pi)), np.concatenate([RL, RL[:, :1]], 1), bounds_error=False, fill_value=None); u = np.linspace(0, 1, q.shape[1]); L_ = np.interp(u, [0, .10, .24, .40, .50, .60, .76, .90, 1], [.006, .014, .034, .048, .052, .048, .036, .014, .006]); L_[1:-1] = .25 * L_[:-2] + .5 * L_[1:-1] + .25 * L_[2:]
        p0 = V[q[0]]; t0, f0, r0 = cyl(p0); end = lin_(np.stack([t0 + L_, f0], 1)) + .0056; end = np.minimum(end, r0 + .004); end[1:-1] = .25 * end[:-2] + .5 * end[1:-1] + .25 * end[2:]
        for r in range(1, m + 1):
            k = r / m; t1 = t0 + L_ * k; rad = np.maximum(r0 + (end - r0) * smoothstep(k * 1.35), lin_(np.stack([t1, f0], 1)) + .0046); V[q[r]] = e0 + ax * t1[:, None] + A1 * (np.cos(f0) * rad)[:, None] + B1 * (np.sin(f0) * rad)[:, None]
        for _ in range(4): V[q[1:, 1:-1]] = .2 * (V[q[1:, 1:-1]] + V[q[:-1, 1:-1]] + V[q[np.minimum(np.arange(1, m + 1) + 1, m)][:, 1:-1]] + V[q[1:, :-2]] + V[q[1:, 2:]])
        fr_ = np.clip((np.cos(f0) + .25) / .8, 0, 1) * np.clip(np.minimum(u, 1 - u) / .10, 0, 1)  # in front the raw edge rolls outward, away from the linen, so that the thickness of the wool shows
        for r in range(1, m + 1): d_ = V[q[r]] - (e0 + ax * ((V[q[r]] - e0) @ ax)[:, None]); V[q[r]] += d_ / np.linalg.norm(d_, axis=1)[:, None] * (.0052 * smoothstep((r / m - .45) / .55) * fr_)[:, None]
        V[q[:, -1]] = V[q[:, 0]]; s.cuts = {"RightS": (q[m], np.tile(ax, (q.shape[1], 1)), 3)}; return V

    def tucked(s):
        """The very trousers she wears with low shoes, pushed into the boots: from the knee down the leg gathers in a few long folds, and what is left over hangs across the edge of the boot, behind and outside. In front the knee keeps the cloth smooth: gathers all round looked like the knuckles of a fist."""
        import plain, types; from gear import Under as U
        old = {k: s.__dict__.get(k) for k in ("tag", "D")}; s.TR, s.HEM, s.TILT, s.tag, s.seat = U.TR, U.HEM, U.TILT, "scholar_a", types.MethodType(plain.Plain.seat, s); d0 = len(s.drafts); plain.Plain.trousers(s); del s.drafts[d0:]; s.P.pop("ptrousers"); g, V, s.D = s.gt, s.Vt, s.Dt; V = s.relax(V, U.IRON); s.__dict__.update({k: v for k, v in old.items() if v is not None})
        n = T.Garment("trousers"); ids = {}; W = []; seg = (4, 5, 4, 4, 4, 3, 3, 2, 2, 2, 2, 3)
        for S, q in (("Left", 1), ("Right", -1)):
            p = g.panels[S + "Leg"]; X, P, Y0 = V[p["id"]], p["P"], p["X"][:, 0, 2]; k0 = int(np.argmin(np.abs(X[..., 2].mean(1) - .705))); B = boots.Boot(s.b, s.J, s.Tp, S); e = B.p(np.linspace(-1, 1, 161), np.ones(161)); c = (e.min(0) + e.max(0)) / 2; ang = lambda Q, c: np.arctan2(Q[..., 0] - c[0], -(Q[..., 1] - c[1])); o = np.argsort(ang(e, c)); per = lambda a, v: np.interp(a, ang(e, c)[o], v[o], period=2 * np.pi)
            A = X[k0]; ca = (A.min(0) + A.max(0)) / 2; th = np.unwrap(ang(A, ca)); er = np.stack([np.sin(th), -np.cos(th)], 1); Re, Ze = per(th, np.hypot(*(e - c)[:, :2].T)), per(th, e[:, 2]); hang = smoothstep((er @ np.array([-q * .60, -.80]) + .30) / 1.25); h = (.011 if q > 0 else .015) * hang ** 1.3 * (1 + .10 * np.sin(2 * th + q) + .34 * np.sin(3 * th + 1.9 * q) + .20 * np.sin(5 * th + .7 - q));  # pouches, no edge as straight as a hem
            own = np.clip(.95 + .85 * np.sin(th * 1.0 + (2.3 if q > 0 else .4)) + .35 * np.sin(3 * th + 1.7 * q), .22, 2.0) * (1 - .80 * np.exp(-(np.angle(np.exp(1j * (th + .30 * q))) / .95) ** 4)); brk_ = np.exp(-(np.angle(np.exp(1j * (th - q * (100 if q > 0 else 82) * DEG))) / .62) ** 2)
            lo = np.array([(.0140, .080), (.0118, .042), (.0100, .023), (.0085, .012), (.0070, .0065), (.0060, .0045), (.0045, .0040), (.0030, .0042), (0, .0036), (-.0035, -.003), (-.0050, -.034)]); hi = np.array([(.0140, .086), (.0138, .036), (.0126, .005), (.0110, .005), (.0094, -.0005), (.0036, -.0032), (.0031, .0000), (.0031, .0030), (0, .0046), (-.0038, -.003), (-.0050, -.034)]); dn = np.array([0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0.0])
            f_ = lambda a: 1 - 2.3 * (1 - np.abs(np.sin(a))) ** 1.7; am = np.array([.30, .34, .34, .30, .24, .18, .1, .05, 0, 0, 0]); C_ = [A]
            for k in range(11):  # rings from the knee over the edge and into the boot
                ph = 3.0 * th + .50 * np.sin(th + 1.1 * q) + .45 * np.sin(2 * th - .6) + .9 * q + (1.35 - .42 * k if k < 4 else 0); r = Re + lo[k, 0] * (1 - hang) + hi[k, 0] * hang + am[k] * (.0078 + .0025 * hang) * own * f_(ph) + (.0050, .0020, -.0050, -.0015, .0010, 0, 0, 0, 0, 0, 0)[k] * brk_; r = np.maximum(r, Re + .0030) if k < 8 else r; z = Ze + lo[k, 1] * (1 - hang) + (hi[k, 1] - dn[k] * h) * hang; C_.append(np.stack([c[0] + r * er[:, 0], c[1] + r * er[:, 1], z], 1))
            ph = 3.0 * th + .50 * np.sin(th + 1.1 * q) + .45 * np.sin(2 * th - .6) + .9 * q + 1.55; C_.insert(1, A * .52 + C_[1] * .48 + er @ np.eye(2, 3) * (.0012 * np.minimum(own, 1) * f_(ph))[:, None])
            C_ = np.array(C_); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C_, axis=0), axis=2).mean(1))]); t0 = (X[k0] - X[k0 - 3]); t0 /= np.linalg.norm(t0, axis=1)[:, None]; sp = CubicSpline(l, C_, axis=0, bc_type=((1, t0), (2, np.zeros_like(t0)))); tt = np.concatenate([np.linspace(l[k], l[k + 1], m + 1)[1:] for k, m in enumerate(seg)]); G = sp(tt)
            hg = G[..., 2] - Ze; a_ = np.angle(np.exp(1j * q * (th - q * np.pi)))[None]; go = (tt <= l[7])[:, None] * smoothstep((hg - .003) / .016); ds = np.zeros_like(hg); rid = lambda x, w_: np.exp(-(x / w_) ** 2) - .70 * np.exp(-((x - 1.70 * w_) / (.95 * w_)) ** 2)  # a_: 0 behind, - outside, + inside
            for a0, a1, z0, z1, am_, w_, bow in (((.5, -2.5, .098, .026, .0098, .0135, .012), (2.6, 1.1, .074, .038, .0062, .0115, .003), (-.5, -1.5, .044, .020, .0052, .0100, 0)) if q < 0 else ((.4, -2.3, .090, .022, .0082, .0130, .010), (2.5, .9, .060, .030, .0060, .0110, .002), (-2.9, -2.0, .090, .062, .0046, .0110, 0))):
                x = (a_ - a0) / (a1 - a0); y = np.interp(x, [-.3, 0, 1, 1.3], [z0 - .3 * (z1 - z0), z0, z1, z1 + .3 * (z1 - z0)]) + bow * np.sin(np.pi * np.clip(x, 0, 1)); ds += am_ * rid(y - hg, w_) * smoothstep((x + .10) / .28) * (1 - smoothstep((x - .60) / .45))
            G = G + (er @ np.eye(2, 3))[None] * (ds * go)[..., None]
            z_ = G[..., 2]; m = z_ > Ze + .012; b = T.Body(s.b1.V, s.b1.F); Q = G[m]; G[m] = b.push(Q[None], .0055, 3)[0]; Xn = np.concatenate([X[:k0 + 1], G]); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Xn[k0:], axis=0), axis=2).mean(1))]); lp = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[k0:], axis=0), axis=2).mean(1))]); u = np.interp(arc[1:], lp, np.arange(len(lp))); u0 = np.minimum(u.astype(int), len(lp) - 2); fr = (u - u0)[:, None, None]; Pn = P[k0:][u0] * (1 - fr) + P[k0:][u0 + 1] * fr; Pn[..., 1] += (np.sign(P[k0 + 1, 0, 1] - P[k0, 0, 1]) * np.maximum(arc[1:] - lp[-1], 0))[:, None]
            low = np.arange(len(Xn)) >= int(np.argmax(Y0 <= s.zc + 1e-6)); Xn[low, -1] = Xn[low, 0] = (Xn[low, 0] + Xn[low, -1]) / 2; ids[S] = n.add(S + "Leg", Xn, np.concatenate([P[:k0 + 1], Pn]), None); n.sew(ids[S][low, 0], ids[S][low, -1]); W.append(Xn.reshape(-1, 3)); up = Y0[:k0] > s.zc - .001
        for e in (0, -1): n.sew(ids["Left"][:k0][up, e], ids["Right"][:k0][up, e])
        j = int(np.argmax(Y0 <= s.zc + 1e-6)); n.sew(ids["Left"][j:j + 1, 0], ids["Right"][j:j + 1, 0]); n.ids = ids; D = n.pack(); V = np.concatenate(W); D["F"] = f.outward(D, V, n, s.J2); s.gt, s.Vt, s.Dt = n, V, D; W, F = f.weld(D, V); s.P.put("trousers", W, F, "#383a3a", .0016, 1, .9)

    def turnback(s):
        """The front corner of the long side is folded back and buttoned, as soldiers did it on the march: olive shows. The cloth rolls round the edge, lies on the coat, and between edge and button it stands off."""
        X, N = s.panel("LeftFront"); zr = s.g.panels["LeftFront"]["X"][:, 0, 2]; r0 = np.interp(-.66, -zr, np.arange(len(zr))); r1 = len(zr) - 1.02; nt, nf, nu = 40, 8, 13; G = np.zeros((nt + 1, nf - 1 + nu, 3))
        for a, t in enumerate(np.linspace(0, 1, nt + 1)):
            w = .152 * t ** 1.08 * (1 + .075 * np.sin(6.6 * t + .4)) + .0030; rho = .0016 + .0046 * smoothstep(t / .16); row = lambda u: r0 + (r1 - r0) * (t - (.20 * t + .035 * np.sin(np.pi * t)) * u); p0 = s.on(X, N, row(0), 0, 0); d = s.on(X, N, row(0), .008, 0) - p0; d /= np.linalg.norm(d); n = s.on(X, N, row(0), 0, .01) - p0; n /= np.linalg.norm(n)
            for j, f_ in enumerate(np.radians(np.linspace(-70, 82, nf))): G[a, j] = p0 + d * (.0022 - rho * np.cos(f_)) + n * rho * np.sin(f_)  # round the edge
            for j, u in enumerate(np.linspace(0, 1, nu + 1)[1:]):
                hold = np.exp(-((t - .80) / .10) ** 2 - ((u - .80) / .22) ** 2); lift = (.0100 * u ** 1.8 * (.62 + .38 * np.sin(8.5 * t + .6)) + .0035 * np.sin(np.pi * u) * (.5 + .5 * np.sin(11 * t))) * smoothstep(t / .25) * (1 - .92 * hold); G[a, nf - 1 + j] = s.on(X, N, row(u), .0022 + u * w, rho * (1 - .22 * u) + lift + .0004)
        s.P.put("turnback", G.reshape(-1, 3), T.grid_faces(nt + 1, nf - 1 + nu), OLIVE, .0038, 1, .9); i, j = int(round(.80 * nt)), nf - 1 + int(round(.80 * nu)) - 1; p = G[i, j]; n = np.cross(G[i, j + 1] - G[i, j - 1], G[i + 1, j] - G[i - 1, j]); n *= np.sign(n @ (p - s.J2["LeftLowerLeg"] * [1, 1, 0] - [0, 0, p[2]])); s.turnbtn = (p, n / np.linalg.norm(n))

    def stand_(s, ht):
        """What is left of the coat collar carries the covers: folded up round their foot, its fall sewn flat on the back. Whip stitches through the oak, running stitches into the coat."""
        C_ = s.surface("coat", "epauletteLeft", "epauletteRight"); up = np.array([0, 0, 1.0]); w = s.bk["width"]; H_ = .032; xe = w - .044; tp = lambda x: .13 + .87 * (1 - smoothstep((np.asarray(x) - (w - .100)) / .054)); r = np.random.default_rng(9); wp = s.warp; ys = (H_, .024, .015, .007, .0005); of = (.0024, .0036, .0044, .0052, .0062)
        def board(S, xs):
            a, b, _e = s.foot[S]; f_ = s.cover[S]; out = []; ex = .0012 * (S == "R")
            for x in xs: y0 = a + b * x / w; k = tp(x); out.append([f_(np.array([[x, y0 + dy * k, ht + wp[S](x, y0 + dy * k) + dz + ex]]))[0] for dy, dz in zip(ys, of)])
            return out
        colsR = board("R", np.linspace(xe, .003, 21)); colsL = board("L", np.linspace(.003, xe - .003, 21)); mid = []; a_L, a_R = s.foot["L"][0], s.foot["R"][0]
        for k in np.linspace(0, 1, 9)[1:-1]:
            mid.append([s.cover["R"](np.array([[0, a_R + d, ht + o_]]))[0] * (1 - k) + s.cover["L"](np.array([[0, a_L + d, ht + o_]]))[0] * k + [0, .0030 * np.sin(np.pi * k), 0] for d, o_ in zip(ys, of)])
        X = np.array(colsR + mid + colsL).transpose(1, 0, 2); n = X.shape[1]
        for _ in range(3): X[:, 1:-1] = .25 * X[:, :-2] + .5 * X[:, 1:-1] + .25 * X[:, 2:]
        OBS = [s.surface("calfR", "spine")]
        for S in "LR":  # the outside of each board as a sheet with normals that look away from her
            g_ = s.P.sheet["board" + S][0]; F = T.grid_faces(*g_.shape[:2]); B_ = T.Body(g_.reshape(-1, 3), F); d_ = s.cover[S](np.array([[.1, .05, .1]]))[0] - s.cover[S](np.array([[.1, .05, 0]]))[0]; OBS.append(B_ if (B_.N @ d_).mean() > 0 else T.Body(g_.reshape(-1, 3), F[:, ::-1]))
        def clear(X, off, near=.03):
            for B_ in OBS:
                e, n_, c_ = B_.dist(X.reshape(-1, 3), 8); d_ = B_.t.query(X.reshape(-1, 3))[0]; X = X + (n_ * np.where((d_ < near) & (e < off), off - e, 0)[:, None]).reshape(X.shape)
            return X
        for _ in range(3): X = clear(X, .0030); X[:, 1:-1] = .15 * X[:, :-2] + .7 * X[:, 1:-1] + .15 * X[:, 2:]
        X[0] += up * (.0020 * np.convolve(r.normal(0, 1, n + 4), np.ones(5) / 5, "valid"))[:, None]; lo = X[-1]; o = np.gradient(lo, axis=0); o = np.stack([-o[:, 1], o[:, 0], 0 * o[:, 0]], 1); o /= np.linalg.norm(o, axis=1)[:, None]; o *= np.sign((o * (lo - s.J2["Neck"] - [0, -.04, 0])).sum(1).mean())
        mid_ = np.exp(-(np.abs(np.arange(n) - (n - 1) / 2) / 9) ** 2); fall = np.outer((.007, .014, .022, .030), 1 - .46 * mid_) + np.outer((0, 0, 0, 1), .0016 * np.convolve(r.normal(0, 1, n + 4), np.ones(5) / 5, "valid")); fall *= .22 + .78 * smoothstep(np.minimum(np.arange(n), np.arange(n)[::-1]) / 9); L_ = [X]; p = lo.copy(); z0 = lo[:, 2]
        for d, h in zip(fall, (.0036, .0022, .0014, .0010)):  # down over the back
            q = p.copy(); q[:, 2] = z0 - d; q = C_.drop(q, h, 6); q[:, 2] = np.minimum(q[:, 2], p[:, 2] - .004); q = C_.push(q, h, 2); p = q; L_.append(q[None])
        X = np.concatenate(L_)
        for _ in range(3): X[1:-1, 1:-1] = .2 * (X[1:-1, 1:-1] + X[2:, 1:-1] + X[:-2, 1:-1] + X[1:-1, 2:] + X[1:-1, :-2])
        X[:5] = clear(X[:5], .0028); X[6:] = C_.push(X[6:], .0010, 2)
        if "cross" in s.P:  # it lies over the strap in one soft hump
            K_ = s.surface("cross"); e, n_, _c = K_.dist(X[5:].reshape(-1, 3), 8); nr = K_.t.query(X[5:].reshape(-1, 3))[0]; go = (np.maximum(.0030 - e, 0) * (nr < .012) * (e > -.012)).reshape(X[5:].shape[:2])
            for _ in range(5): q_ = np.pad(go, 1, mode="edge"); go = np.maximum(go, .98 * (.5 * go + .125 * (q_[:-2, 1:-1] + q_[2:, 1:-1] + q_[1:-1, :-2] + q_[1:-1, 2:])))
            X[5:] += C_.dist(X[5:].reshape(-1, 3), 8)[1].reshape(X[5:].shape) * go[..., None]
        s.standX = X; s.P.put("stand", X[::-1].reshape(-1, 3), T.grid_faces(len(X), n), WOOL, .0024, 1, .9); s.P.inside("stand", "#46442f"); Lt = []; SF = T.Body(X.reshape(-1, 3), T.grid_faces(len(X), n))
        for S, x0, x1, m in (("L", .012, xe - .010, 9), ("R", .034, xe - .008, 8)):  # whip stitch over the upper edge of the strip into the board
            a, b, _e = s.foot[S]; f_ = s.cover[S]; k = .0012 * (S == "R")
            for x in np.linspace(x0, x1, m) + r.normal(0, .0022, m):
                y = a + b * x / w + H_ * tp(x); i, j = x + r.uniform(-.0014, .0014), x + .0034 + r.uniform(-.0018, .0018); z_ = ht + wp[S](x, y) + k; p = f_(np.array([[i, y - .0074, z_ + .0024], [i, y - .0062, z_ + .0052], [i * .7 + j * .3, y - .0008, z_ + .0052], [i * .45 + j * .55, y + .0020, z_ + .0030], [i * .15 + j * .85, y + .0050, z_ + .0011], [j, y + .0072, z_ + .0008], [j, y + .0080, z_ - .0022]])); Lt.append(tube(spline(p, 10), .0009, 5))  # drawn tight: it lies on the wool, bends over its edge and goes into the hole
        e_ = X[-2] * .55 + X[-1] * .45; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(e_, axis=0), axis=1))); Nn = np.cross(np.gradient(e_, axis=0), X[-2] - X[-1]); Nn /= np.linalg.norm(Nn, axis=1)[:, None]; Nn *= np.sign((Nn * o).sum(1).mean()); q0 = .006
        while q0 < l[-1] - .012:  # running stitches hold the fall to the back
            ln = r.uniform(.0060, .0085); t = np.linspace(0, 1, 6); d = q0 + ln * t; P_ = np.stack([np.interp(d, l, e_[:, j]) for j in range(3)], 1); n_ = np.stack([np.interp(d, l, Nn[:, j]) for j in range(3)], 1); q0 += ln + r.uniform(.0050, .0085); Lt += [] if hasattr(s, "crossQ") and np.linalg.norm(s.crossQ - P_.mean(0), axis=1).min() < .025 else [tube(P_ + n_ * (np.array([-.0012, .0020, .0026, .0026, .0020, -.0012]))[:, None], .0009, 5)]  # left open where the strap slides through
        if hasattr(s, "crossQ"):  # the slot for the strap: left open, and tacked at both ends so that it does not tear
            qs = np.linspace(0, l[-1], 400); Pq = np.stack([np.interp(qs, l, e_[:, j]) for j in range(3)], 1); in_ = np.nonzero(cKDTree(s.crossQ).query(Pq)[0] < .0205)[0]; vv = X[-2] - X[-1]; vv /= np.linalg.norm(vv, axis=1)[:, None]
            for q1, sg in ((qs[in_[0]], -1), (qs[in_[-1]], 1)) if len(in_) else ():
                for k in range(4):
                    d = q1 + sg * (.0010 + .0027 * k)
                    if not .003 < d < l[-1] - .003: continue
                    p, n_, v_ = (np.array([np.interp(d, l, A_[:, j]) for j in range(3)]) for A_ in (e_, Nn, vv)); c_ = p - v_ * (.0098 + .0008 * (k % 2)); c_ = C_.drop(c_[None], .0004, 4)[0]; Lt.append(tube(spline(np.array([p + v_ * .0075 - n_ * .0010, p + v_ * .0066 + n_ * .0030, p + n_ * .0036, p - v_ * .0062 + n_ * .0022, c_ + n_ * .0016, c_ - n_ * .0016]), 12), .0011, 5))
        # in front the old collar is folded up round the foot of the boards: two fingers of undyed wool, held by coarse stitches through the oak
        Lw = []; warp_ = lambda S, x, y: s.warp[S](x, y)
        for S, m in (("L", 7), ("R", 6)):
            a, b, _e = s.foot[S]; f_ = s.cover[S]; xs = np.linspace(.004, xe, 30); y = a + b * xs / w; kt = tp(xs); wob = .0014 * np.sin(xs * 90 + (S == "R")) + .0010 * np.sin(xs * 210)
            G = [f_(np.stack([xs, y + dy * kt + wob * (dy > .015) * kt, warp_(S, xs, y + dy * kt) - ht - dz], 1)) for dy, dz in ((.0225, .0016), (.0190, .0028), (.0120, .0032), (.0050, .0038), (.0005, .0052))]; lo = G[-1]; inn = f_(np.stack([xs, y, -ht - .0062 + warp_(S, xs, y)], 1)) - lo; inn /= np.linalg.norm(inn, axis=1)[:, None]
            G += [C_.drop(lo + inn * .0030 - up * .003, .0024, 6), C_.drop(lo + inn * .0080 - up * .006, .0020, 6)]; G = np.array(G)
            for _ in range(3): G[1:-1, 1:-1] = .2 * (G[1:-1, 1:-1] + G[2:, 1:-1] + G[:-2, 1:-1] + G[1:-1, 2:] + G[1:-1, :-2])
            F = T.grid_faces(len(G), 30); n = np.cross(G[1, 15] - G[0, 15], G[0, 16] - G[0, 15]); Lw.append((G.reshape(-1, 3), (F if n @ (f_(np.array([[.1, .05, -.1]]))[0] - f_(np.array([[.1, .05, 0]]))[0]) > 0 else F[:, ::-1]).tolist()))
            for x in np.linspace(.018, xe - .012, m) + r.normal(0, .0022, m):
                yy = a + b * x / w + .0225 * tp(x); sl = r.uniform(-.0030, .0030); b_ = warp_(S, x, yy) - ht; p = f_(np.array([[x, yy - .0086, b_ - .0020], [x, yy - .0074, b_ - .0050], [x + sl * .3, yy - .0010, b_ - .0046], [x + sl * .55, yy + .0020, b_ - .0024], [x + sl * .85, yy + .0052, b_ - .0010], [x + sl, yy + .0076, b_ - .0008], [x + sl, yy + .0085, b_ + .0018]])); Lt.append(tube(spline(p, 10), .0010, 5))
        v_, F_ = join(Lw); s.P.put("welt", v_, F_, OLIVE, .0026, 1, .9); v_, F_ = join(Lt); s.P.put("whip", v_, F_, THREAD, 0, 0, .7)

    def nib(s, b, V):
        """The nail of the right index finger has grown out into the nib of a pen: two shoulders, a breather hole, a slit, two points that no longer meet. The flesh is drawn tight behind it."""
        J, T2 = s.J, s.Tp; d, tip = J["RightIndexDistal"], T2["RightIndexDistal"]; R = rig.frames(J, T2)["RightIndexDistal"]; y = R[:, 1]; dors = -R[:, 2]; x = R[:, 0]; l = np.linalg.norm(tip - d); m = b.bone(("RightIndexDistal",)); q = V - d; u = q @ y / l; g = smoothstep((m - .25) / .5)
        k = 1 - .40 * smoothstep((u - .35) / .80); lx = q @ x; lz = q @ dors; kz = 1 - .30 * smoothstep((u - .45) / .75); V = V + g[:, None] * ((lx * (k - 1))[:, None] * x + ((lz + .0010) * (kz - 1))[:, None] * dors)
        q = V - d; on = g > .9; ly, lz, lx = (q @ y)[on], (q @ dors)[on], (q @ x)[on]; near = np.abs(lx) < .0014; bins = np.arange(.003, .034, .0015); top = np.array([lz[near & (np.abs(ly - c) < .0012)].max() if (near & (np.abs(ly - c) < .0012)).any() else np.nan for c in bins]); ok = ~np.isnan(top); fl = lambda c: np.interp(c, bins[ok], top[ok]); end = ly.max()
        Y = np.concatenate([np.linspace(.0050, .0185, 9), np.linspace(.0185, .0225, 11)[1:], np.linspace(.0225, .0415, 19)[1:]]); z1_ = fl(.0130) + .0010; zc = np.interp(Y, [.0050, .0085, .0130, .0415], [fl(.0050) - .0010, fl(.0085) + .0003, z1_, z1_ - .0044])  # straight as steel
        W = np.interp(Y, [.0050, .0090, .0140, .0195, .0225, .0238, .0252, .0275, .0305, .0340, .0380, .0415], [.0036, .0046, .0050, .0056, .0059, .0056, .0046, .0036, .0027, .0018, .0010, .00045]); sag = np.interp(Y, [.0050, .0130, .0225, .0260, .0415], [.0026, .0025, .0022, .0012, .0002]); hole = np.sqrt(np.maximum(.00135 ** 2 - (Y - .0205) ** 2, 0)); slit = np.interp(Y, [.0205, .0210, .0320, .0415], [0, .00022, .00030, .00046]); gap = np.maximum(hole, slit); out = []; C = []
        for sg in (-1, 1):
            n = 8; f = np.linspace(0, 1, n)[None]; X = sg * (gap[:, None] + (np.maximum(W, gap + .0003) - gap)[:, None] * f); Z = zc[:, None] - sag[:, None] * (np.abs(X) / W[:, None]) ** 2; e_ = smoothstep((Y - .027) / .0145)[:, None]; Yy = Y[:, None] + (.0008 if sg > 0 else 0) * e_; Z = Z + (.0005 if sg > 0 else -.0001) * e_; G = d + X[..., None] * x + Yy[..., None] * y + Z[..., None] * dors
            N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N /= np.linalg.norm(N, axis=2)[..., None]; N *= np.sign((N @ dors).mean()); th_ = np.interp(Y, [.005, .020, .0415], [.0008, .0007, .00040])[:, None, None]; A, B_ = G, G - N * th_; nr = len(Y); v = np.concatenate([A.reshape(-1, 3), B_.reshape(-1, 3)]); F = T.grid_faces(nr, n); nn = np.cross(A[1, 0] - A[0, 0], A[0, 1] - A[0, 0]); F = F if (np.cross(v[F[0, 1]] - v[F[0, 0]], v[F[0, 2]] - v[F[0, 0]]) @ dors) > 0 else F[:, ::-1]; o = nr * n; i = np.arange(nr * n).reshape(nr, n); rim = np.concatenate([i[0, :], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]); r2 = np.roll(rim, -1); side = np.stack([rim, r2, r2 + o, rim + o], 1)
            c = v[side[0]]; sn = np.cross(c[1] - c[0], c[2] - c[0]); side = side if sn @ (c.mean(0) - v.mean(0)) > 0 else side[:, ::-1]; out.append((v, np.concatenate([F, F[:, ::-1] + o, side]))); C += [np.tile(np.repeat(Y, n), 2)]
        v_, F_ = join(out); c = np.concatenate(C) + .0016 * noise(v_, .004, 21); w1 = smoothstep((c - .0290) / .0030)[:, None]; s.P.put("nib", v_, F_, "#3a3129", 0, 0, .30); s.P.paint("nib", hexc("#857552") * (1 - w1) + hexc("#17151a") * w1)
        q = V - d; lx, ly, lz = q @ x, q @ y, q @ dors; wy = np.interp(ly, Y, W); zn = np.interp(ly, Y, zc) - np.interp(ly, Y, sag) * np.minimum(np.abs(lx) / wy, 1.25) ** 2 - .0009  # the flesh lies under the nib, a fold of it round the root and the sides
        w2 = smoothstep((ly - .0082) / .0012) * (1 - smoothstep((np.abs(lx) - wy - .0001) / .0010)) * (g > .5); return V - dors * (np.maximum(lz - zn, 0) * w2)[:, None]

    def relax(s, V, seeds):
        """Iron out single folds that have run into themselves: (centre, radius, passes)."""
        F = np.asarray(s.D["F"]); sw = np.asarray(s.D["sew"]); n = len(V); lab = sp_cc(csr_matrix((np.ones(len(sw)), (sw[:, 0], sw[:, 1])), (n, n)), directed=False)[1]; m = lab.max() + 1; cnt = np.bincount(lab, minlength=m)[:, None]
        E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E = lab[E]; A = csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)); A.data[:] = 1; dg = np.asarray(A.sum(1)).ravel()[:, None]
        for c, r, it in seeds:
            Q = np.stack([np.bincount(lab, V[:, k], m) for k in range(3)], 1) / cnt; w = fall(np.linalg.norm(Q - np.array(c), axis=1), r)[:, None] ** .5
            for _ in range(it): Q += w * .6 * (A @ Q / dg - Q)
            on = w[lab, 0] > 0; V = np.where(on[:, None], Q[lab], V)
        return V

    def bookframe(s, W):
        """Where the folio hangs: against the outside of her left thigh, its lower front corner swung forward. The coat gives way behind it."""
        X, Y, Z = s.BOOKAT["size"]; z, tilt = s.BOOKAT["z"], s.BOOKAT["tilt"]; y0 = s.J2["LeftUpperLeg"][1] - .004; e = lambda zz: np.quantile(W[(np.abs(W[:, 2] - zz) < .03) & (np.abs(W[:, 1] - y0) < .11) & (W[:, 0] > 0)][:, 0], .97); x1, x2 = e(z + .12), e(z - .12); lay = np.degrees(np.arctan2(x2 - x1, .24)); x = max((x1 + x2) / 2, x1 - .01) + Z / 2 - .019
        R0 = np.stack([np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0])], 1); s.bookR = rig.rot([1, 0, 0], tilt) @ rig.rot([0, 1, 0], -np.clip(lay, -4, 18)) @ rig.rot([0, 0, 1], -20) @ R0; s.bookc = np.array([x, y0, z]); s.bsize = (X, Y, Z)

    def dent(s, V):
        """Press the coat in behind the folio."""
        X, Y, Z = s.bsize; V = V.copy()
        for n in ("LeftFront", "LeftBack"):
            i = s.g.panels[n]["id"]; q = (V[i] - s.bookc) @ s.bookR; lim = Z / 2 + .0125; fx = np.maximum(np.abs(q[..., 0]) - X / 2 - .004, 0); fy = np.maximum(np.abs(q[..., 1]) - Y / 2 - .004, 0); d = np.maximum(lim - .35 * np.hypot(fx, fy) ** 1.0 * 1.6 - q[..., 2], 0) * (q[..., 2] > -.06); d *= smoothstep((.060 - np.hypot(fx, fy)) / .045)
            for _ in range(6): e = np.pad(d, 1, mode="edge"); d = np.maximum(d, .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) * 2 * .98)
            V[i] = V[i] + s.bookR[:, 2] * d[..., None]
        return V

    def bandrows(s):
        """Rows of the coat's back where the five bands lie."""
        z = s.g.panels["LeftBack"]["X"][:, 0, 2]; op = np.nonzero(s.g.gape)[0]; r0, r1 = op[0] - 1, op[-1] + 1; zs = np.linspace(z[r0 + 1] - .018, z[r1 - 1] + .016, s.CORDS) + np.resize([0, .0045, -.0035, .0050, 0], s.CORDS); return r0, r1, [np.interp(-q, -z, np.arange(len(z))) for q in zs]

    def strain(s, V):
        """The wool pulls towards the ten places where the bands are sewn through it."""
        s.V = V; V = V.copy(); r0, r1, R = s.bandrows()
        for S in ("Left", "Right"):
            X, N = s.panel(S + "Back"); l = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), 1)], 1); h = np.zeros(l.shape)
            for k, r in enumerate(R):
                hw = .062 - .0035 * k; p = s.on(X, N, r, hw, 0); d = l - hw + .004; dz = (X[..., 2] - p[2] + .004 * k) / (1 + np.maximum(d, 0) * 6); h += .0036 * np.cos(2 * np.pi * dz / .034) * np.exp(-(dz / .020) ** 2) * smoothstep((d + .014) / .016) * np.exp(-np.maximum(d, 0) / .046)
            i = s.g.panels[S + "Back"]["id"]; V[i] += N * h[..., None]
        return V


OAK = np.array([(0, .235), (.052, .252), (.056, .238), (.118, .262), (.122, .330), (.136, .338), (.140, .270), (.205, .292), (.209, .312), (.262, .330), (.266, .420), (.284, .432), (.288, .388), (.296, .392), (.300, .345), (.372, .386), (.376, .402), (.410, .432), (.414, .560), (.424, .572), (.428, .505), (.440, .520), (.444, .468), (.475, .505), (.479, .640), (.498, .815), (.503, .810), (.515, .645), (.519, .610), (.535, .650), (.539, .765), (.556, .805), (.560, .905), (.578, .950), (.582, 1.10), (1.0, 1.30)])  # it broke when she tore the spine out: one steep edge along the grain with short fibres, and a single sliver that still clings to the board
SPLINT = ()
TORN = np.array([(0, .100), (.0400, .120), (.0440, .180), (.1000, .165), (.1040, .215), (.1700, .235), (.1740, .160), (.2500, .175), (.2540, .250), (.3300, .300), (.3600, .380), (.3680, .360), (.3900, .270), (.3940, .240), (.4100, .250), (.4140, .400), (.4300, .440), (.4330, .620), (.4460, .660), (.4490, .850), (.4620, .905), (.4660, 1.10), (1.0, 1.30)])  # the left board split clean along the grain, a hand's breadth from the spine




def fibres(K, seed, wide=.0125, long=.026):
    """Oak does not break into thorns. Along the grain it leaves bundles of short blunt splinters, some a millimetre, some a few, all standing one way. K: the line of the break itself, going up; wide and long: a splinter in parts of the board's width and height."""
    r = np.random.default_rng(seed); x, o = 0.0, []; tuft = 0.0
    while x < K[:-1, 0].max():
        if r.random() < .30: tuft = r.uniform(.15, 1.0) ** 1.3
        w = wide * r.uniform(.55, 1.5); h = np.interp(x + w / 2, *K.T) + long * tuft * r.uniform(.25, 1.0); o += [(x + w * .12, h + long * .10 * r.uniform(-1, 1)), (x + w * .88, h)]; x += w
    return np.array([(0, K[0, 1]), *o, (max(x, K[-2, 0]) + .004, K[-2, 1]), (1.0, K[-1, 1])])


OAK = fibres(np.array([(0, .235), (.060, .240), (.125, .262), (.200, .285), (.262, .322), (.310, .348), (.370, .385), (.414, .430), (.440, .500), (.476, .520), (.492, .620), (.520, .655), (.536, .760), (.558, .810), (.566, .930), (.582, 1.10), (1.0, 1.30)]), 11)
TORN = fibres(np.array([(0, .165), (.080, .172), (.180, .182), (.280, .186), (.350, .204), (.392, .235), (.402, .520), (.424, .548), (.430, 1.10), (1.0, 1.30)]), 12, .020, .030)  # oak splits along the grain: a straight edge, parallel to the one she used to open
KL, KR = .33, .86; OAK, TORN = (np.stack([np.where(K[:, 0] < .9999, K[:, 0] * k, K[:, 0]), K[:, 1]], 1) for K, k in ((OAK, KR), (TORN, KL))); SPLINT = tuple((a * KR, b * KR, c, d) for a, b, c, d in SPLINT)  # how much of its width each board lost


def bites(n, seed):
    """Where shears were set again along n metres of cloth, and how far the cut had run off by then: short and long bites, no two alike, and some that run into the next."""
    if isinstance(seed, tuple): l = np.append(0, np.cumsum([q[0] for q in seed])); l[-1] = max(l[-1], n + .001); return l, np.array([q[1] for q in seed]), np.array([q[2] for q in seed])
    r = np.random.default_rng(seed); l = [0.0]
    while l[-1] < n: k = r.random(); l.append(l[-1] + (r.uniform(.010, .017) if k < .32 else r.uniform(.019, .029) if k < .70 else r.uniform(.033, .047)))
    l = np.array(l); m = len(l) - 1; a, b = np.zeros(m), np.zeros(m); q = 0.0
    for i in range(m): a[i] = q; b[i] = q - min((l[i + 1] - l[i]) * r.uniform(.07, .30), .0085); q = b[i] + r.uniform(0, .0010) if r.random() < .30 and b[i] > -.006 else r.uniform(-.0012, .0024)
    return l, a, b


def shears(W, F, V, cuts):
    """The mesh W, F with raw cut edges: each edge gets straight bites with a small step between them, so it no longer runs like a hem."""
    W = [np.array(W, float)]; F = [list(q) for q in np.asarray(F).tolist()]; mix = []; t = cKDTree(W[0]); n0 = len(W[0]); E = {}
    for k, q in enumerate(F):
        for a, b in zip(q, q[1:] + q[:1]): E.setdefault((min(a, b), max(a, b)), []).append(k)
    for ids, out, seed in cuts.values():
        P = np.asarray(V, float)[ids]; w = t.query(P)[1]; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); k, a, b = bites(l[-1], seed); h = lambda x, i: a[i] + (b[i] - a[i]) * (x - k[i]) / (k[i + 1] - k[i]); where = np.clip(np.searchsorted(k, l, "right") - 1, 0, len(a) - 1); W[0][w] = P + out * np.array([h(x, i) for x, i in zip(l, where)])[:, None]
        for j in range(len(P) - 1):
            cut = [i for i in range(1, len(k) - 1) if l[j] + .0012 < k[i] < l[j + 1] - .0012]; f_ = E.get((min(w[j], w[j + 1]), max(w[j], w[j + 1])), [])
            if not cut or len(f_) != 1 or w[j] == w[j + 1]: continue
            new = []
            for i in cut:
                for x, i_ in ((k[i] - .0010, i - 1), (k[i] + .0010, i)): c = (x - l[j]) / (l[j + 1] - l[j]); W.append((P[j] * (1 - c) + P[j + 1] * c + (out[j] * (1 - c) + out[j + 1] * c) * h(x, i_))[None]); new.append(n0); mix.append((w[j], w[j + 1], c)); n0 += 1
            q = F[f_[0]]; i0, i1 = q.index(w[j]), q.index(w[j + 1])
            if (i0 + 1) % len(q) == i1: F[f_[0]] = q[:i0 + 1] + new + q[i0 + 1:]
            else: F[f_[0]] = q[:i1 + 1] + new[::-1] + q[i1 + 1:]
    return np.concatenate(W), F, mix


def leanx(U, q): return 0 * U + sum(np.where((U > a) & (U < b), lx, 0) for a, b, lx, lz in SPLINT) if q < 0 else 0 * U
def leanz(U, q): return 0 * U + sum(np.where((U > a) & (U < b), lz, 0) for a, b, lx, lz in SPLINT) if q < 0 else 0 * U


def broken(h, width, a, b, K, fr, cap=9.0):
    """A board broken along the grain. Columns, the line down to which it is whole, the edge of the outer and of the inner face."""
    U = np.unique(np.round(np.concatenate([np.linspace(0, 1, 84), K[:, 0]]), 4)); P = np.stack([U * width, 0 * U, 0 * U], 1); Hs = h - a; lin = a + b * U; p = np.interp(U, *K.T); lo = np.array([p[(U > u - .060) & (U < u + .060)].min() for u in U])
    for _ in range(6): lo[1:-1] = .25 * lo[:-2] + .5 * lo[1:-1] + .25 * lo[2:]
    lo = np.minimum(lo, p); s = np.sin(U * 8.5 + .4); fib = .0010 * noise(P, .0030, 8) * (p < cap); dO, dI = fr * np.maximum(-s, 0), fr * np.maximum(s, 0); lid = lambda v: np.minimum(v, h)
    return (U, lin + Hs * lo, lin + Hs * np.maximum(p - dO, lo) + fib, lin + Hs * np.maximum(p - dI, lo) + np.roll(fib, 5)) if cap > 5 else (U, lid(lin + Hs * lo), lid(lin + Hs * np.maximum(p - dO, lo) + fib), lid(lin + Hs * np.maximum(p - dI, lo) + np.roll(fib, 5)))


def brokenoak(h, width, a, b): return broken(h, width, a, b, OAK, .016, 1.0)  # the right cover broke over the edge of a lectern
def torncorner(h, width, a, b): return broken(h, width, a, b, TORN, .020, 1.0)  # the left one lost the corner by the spine when the spine was ripped off


def stub(P, r, rag, seed, n=14):
    """A torn end of leather piping: tube along P that opens at its end with a ragged lip and an inner wall. Returns V, F and how torn each vertex is."""
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t[0], [.3, .2, 1.0]); A = []; q = np.random.default_rng(seed)
    for d in t: a = a - d * (a @ d); a = a / np.linalg.norm(a); A.append(a)
    A = np.array(A); B = np.cross(t, A); th = np.linspace(0, 2 * np.pi, n, endpoint=False); w = rag * np.interp(np.arange(n), np.arange(0, n + 1, 2), np.append(q.uniform(-1, 1, n // 2), 0)[:n // 2 + 1]); R = [P[i] + r[i] * (np.cos(th)[:, None] * A[i] + np.sin(th)[:, None] * B[i]) + (w * {len(P) - 1: 1.0, len(P) - 2: .45}.get(i, 0))[:, None] * t[i] for i in range(len(P))]
    ring = lambda k, back: P[-1] - t[-1] * back + r[-1] * k * (np.cos(th)[:, None] * A[-1] + np.sin(th)[:, None] * B[-1]) + (w * .9 * (back < .002))[:, None] * t[-1]
    R += [ring(.80, .0004), ring(.72, .0060)]; m = len(R); i = np.arange(n); j = (i + 1) % n; F = np.concatenate([np.stack([k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i], 1) for k in range(m - 1)]).tolist() + [list(range(n))[::-1], list(range((m - 1) * n, m * n))]; c = np.zeros(m); c[-5:] = .15, .75, 1, 1, .5
    return np.concatenate(R), F, np.repeat(c, n)


def cornerplate(width, h, ht, warp):
    """A corner of thin brass, folded over both edges, mitred in the corner and held by three pins: [strip on the top edge, strip on the side, pins]."""
    out = []
    for side in (0, 1):
        L = .042; t = np.linspace(0, 1, 15); e = -.0006 + (L + .0006) * t; D = np.minimum(np.maximum(e, .0004), .0215 * (1 - t) ** .75 + .0042 + .0016 * np.sin(np.pi * t * 3) * (t > .3)); rows = []
        for k, (d, z) in enumerate(((1.0, 1), (.66, 1), (.33, 1), (.06, 1), (None, .55), (None, -.55), (.06, -1), (.33, -1), (.62, -1))):
            if d is None: a_, z_ = np.full(15, -.0007), np.full(15, z * ht)
            else: a_ = D * d; z_ = np.full(15, z * (ht + .0008)) + (.0010 * np.sin(t * 7 + 1) * (d > .9) if z > 0 else 0)
            x, y = (width - e, h - a_) if side == 0 else (width - a_, h - e); rows.append(np.stack([x, y, warp(x, y) + z_], 1))
        G = np.array(rows); F = T.grid_faces(9, 15); n = np.cross(G[0, 8] - G[0, 7], G[1, 7] - G[0, 7]); out.append((G.reshape(-1, 3), (F if n[2] > 0 else F[:, ::-1]).tolist()))
    for x, y in ((.0085, .0085), (.0290, .0060), (.0060, .0290)): p = np.array([width - x, h - y, ht + .0016 + warp(width - x, h - y)]); out.append(button(p, np.array([0, 0, 1.0]), .0023))
    return out


def holewob(an, hi): return 1 + .030 * np.sin(2 * an + hi * 2.1) + .018 * np.sin(3 * an + 1 + hi)  # an oval, cut by nobody
def holelip(d, an, hi): return .0025 * (1 + .16 * np.sin(2 * an + 1.7 * hi)) * np.exp(-(np.abs(d - .0017) / .0022) ** 2.4) - .0009 * np.exp(-((d - .0082) / .0032) ** 2)  # the lip of a hole in stretched parchment is rolled and thick


def holestitch(hi, la, lb, n):
    """Prick holes round a hole, evenly along its edge, as evenly as a left hand can."""
    a = np.linspace(0, 2 * np.pi, 721); r = np.random.default_rng(40 + hi); w = holewob(a, hi); E = np.stack([la * np.cos(a) * w, lb * np.sin(a) * w], 1); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))); q = np.interp((np.arange(n) + .3 + r.uniform(-.13, .13, n)) / n * l[-1], l, a); nx = np.stack([np.cos(q) / la, np.sin(q) / lb], 1); nx /= np.linalg.norm(nx, axis=1)[:, None]; w = holewob(q, hi)
    return np.stack([la * np.cos(q) * w, lb * np.sin(q) * w], 1) + nx * (.0052 + r.uniform(-.0007, .0009, n))[:, None]


FINEARM = {}


def finearm(J, holes, times=2):
    """The finest level of the body, twice refined round the three holes, so that their lips are round. New points come after the old ones. b.par, b.pc: parent face of every face and its corners' place in it."""
    b = f.rest("L3")[0]; key = (id(b), holes)
    if key in FINEARM: return FINEARM[key]
    V, F, W = b.V.copy(), np.asarray(b.F), b.W; par = np.arange(len(F)); pc = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1.0]]), (len(F), 1, 1)); e, w = J["RightLowerArm"], J["RightHand"]; L = np.linalg.norm(w - e); ax = (w - e) / L; A = np.array([0, -1.0, 0]); A -= ax * (A @ ax); A /= np.linalg.norm(A); B = np.cross(ax, A); arm = b.bone(("RightLowerArm", "RightHand")) > .5
    for it in range(times):
        c = V[F].mean(1); t = (c - e) @ ax / L; r = c - e - ax * (t * L)[:, None]; rr = np.linalg.norm(r, axis=1); ph = np.arctan2(r @ B, r @ A); sel = np.zeros(len(F), bool); near = (rr < .06) & (t > 0) & (t < 1); near &= arm[np.minimum(F[:, 0], len(arm) - 1)] | (F[:, 0] >= len(arm))
        for t0, p0, la, lb, tilt in holes: du = (t - t0) * L; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * rr; q = np.radians(tilt); x, y = du * np.cos(q) + dv * np.sin(q), -du * np.sin(q) + dv * np.cos(q); g = (.0125, .0095)[it]; sel |= near & ((x / (la + g)) ** 2 + (y / (lb + g)) ** 2 < 1)
        Q = F[sel]; n = len(V); m = len(Q); ed = np.sort(np.stack([Q, np.roll(Q, -1, 1)], 2).reshape(-1, 2), 1); E, inv, cnt = np.unique(ed, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); fp = V[Q].mean(1); mid = V[E].mean(1); fs = np.zeros((len(E), 3)); np.add.at(fs, inv, np.repeat(fp, 4, 0)); inn = cnt == 2; ep = np.where(inn[:, None], .5 * mid + .5 * fs / np.maximum(cnt, 1)[:, None], mid)
        val = np.bincount(Q.ravel(), minlength=n); rim = np.zeros(n, bool); rim[E[~inn]] = True; fa = np.zeros((n, 3)); np.add.at(fa, Q.ravel(), np.repeat(fp, 4, 0)); ea = np.zeros((n, 3)); ec = np.zeros(n); [(np.add.at(ea, E[:, k], mid), np.add.at(ec, E[:, k], 1)) for k in (0, 1)]; u = (val > 2) & ~rim; V = V.copy(); V[u] = (fa[u] / val[u, None] + 2 * ea[u] / ec[u, None] + (val[u, None] - 3) * V[u]) / val[u, None]
        mi = n + inv.reshape(-1, 4); ci = n + len(E) + np.arange(m); V = np.concatenate([V, ep, fp]); W = np.concatenate([W, W[E].mean(1), W[Q].mean(1)]); pq = pc[sel]; pm = (pq + np.roll(pq, -1, 1)) / 2; pz = pq.mean(1); N4 = [np.stack([Q[:, k], mi[:, k], ci, mi[:, k - 1]], 1) for k in range(4)]; P4 = [np.stack([pq[:, k], pm[:, k], pz, pm[:, k - 1]], 1) for k in range(4)]; roll = lambda a, k: np.roll(a, k, 1)
        F = np.concatenate([F[~sel]] + [roll(N4[k], k) for k in range(4)]); pc = np.concatenate([pc[~sel]] + [roll(P4[k], k) for k in range(4)]); par = np.concatenate([par[~sel]] + [par[sel]] * 4)
    q = T.Body(V, F, W, b.names, J); q.par, q.pc = par, pc; FINEARM[key] = q; print("arm: %d points more round the holes" % (len(V) - len(b.V))); return q


def lerp1(x, a, b, u, v):
    t = np.clip((x - a) / (b - a), 0, 1); return u + (v - u) * t


def closed(G):
    """Grid whose first and last column are the same line and whose first row is a point: one welded skin."""
    nv, nu, _ = G.shape; i = np.arange(nv * nu).reshape(nv, nu); i[:, -1] = i[:, 0]; i[0] = i[0, 0]; F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); u, k = np.unique(F, return_inverse=True); F = k.reshape(-1, 4); f0 = T.grid_faces(nv, nu); out = []
    for q in (F if (f0[0] == [0, 1, nu + 1, nu]).all() else F[:, ::-1]): p = list(dict.fromkeys(q.tolist())); out.append(p)
    return G.reshape(-1, 3)[u], out


def uvsphere(r, n=32, m=20):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); ph = np.linspace(.02, np.pi - .02, m); V = np.stack([np.stack([r * np.sin(p) * np.cos(th), -np.full(n, r * np.cos(p)), r * np.sin(p) * np.sin(th)], 1) for p in ph]).reshape(-1, 3); i = np.arange(m * n).reshape(m, n)
    return V, np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)


def turned(X, prof, wob=0.0, seam=0.0, press=None, wave=0.0, lo=.0030, least=.0034, sag=None):
    """Rows of a hem turned to the outside. X: tube of cloth, hem first, closed ring without a double column; prof: (height above the hem, distance from the cloth), from the inside round the fold and up; seam: depth of the furrow where its two ends are sewn together, the edge runs through there; lo: what lies further out belongs to the outer layer, least: how near press may bring it; sag: how far it falls away from the sleeve at the top, per column."""
    du = np.roll(X, -1, 1) - np.roll(X, 1, 1); n = np.cross(du, np.gradient(X, axis=0)); n /= np.linalg.norm(n, axis=2)[..., None]; n *= np.sign((n * (X - X.mean(1, keepdims=True))).sum()); l = np.concatenate([np.zeros((1, X.shape[1])), np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2), axis=0)]); G = []; ph = np.linspace(0, 2 * np.pi, X.shape[1] + 1)[:-1]; k_ = 1 + wob * (np.sin(ph + 1) + .5 * np.sin(2 * ph)); hk = 1 - (0 if press is None else press); top = int(np.argmax([a * (h > lo) for a, h in prof]))
    for _ in range(3): n = .25 * np.roll(n, 1, 1) + .5 * n + .25 * np.roll(n, -1, 1)
    for j, (a, h) in enumerate(prof):
        a_ = a * (k_ if a > .004 else 1 + 0 * k_); p = np.stack([[np.interp(max(a_[c], 0), l[:, c], X[:, c, k]) for k in range(3)] for c in range(X.shape[1])]); m = np.stack([[np.interp(max(a_[c], 0), l[:, c], n[:, c, k]) for k in range(3)] for c in range(X.shape[1])]); m /= np.linalg.norm(m, axis=1)[:, None]; d = X[0] - X[1]; d /= np.linalg.norm(d, axis=1)[:, None]
        h_ = (np.maximum(h * hk, least) if h > lo else h * 1.0) + wave * smoothstep(a / .03) * np.sin(3 * ph + .8 + a * 30) * (h > lo) - (seam * np.exp(-(np.minimum(ph, 2 * np.pi - ph) / .035) ** 2) if h > lo else 0) + (0 if sag is None or not (h > lo or top < j < len(prof) - 1) else sag * smoothstep((a - .002) / .034)); G.append(p + d * np.maximum(-a_, 0)[:, None] + m * np.broadcast_to(h_, len(m))[:, None])
    G = np.array(G); i = np.arange(G.shape[0] * G.shape[1]).reshape(G.shape[:2]); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); V = G.reshape(-1, 3); f_ = F[7 * G.shape[1]]; return V, F if np.cross(V[f_[1]] - V[f_[0]], V[f_[3]] - V[f_[0]]) @ (V[f_[0]] - G[7].mean(0)) > 0 else F[:, ::-1]


def button(p, n, r):
    """Domed button seen along n."""
    n = n / np.linalg.norm(n); a = np.cross(n, [.3, .2, 1.0]); a /= np.linalg.norm(a); b = np.cross(n, a); th = np.linspace(0, 2 * np.pi, 20, endpoint=False); c = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b; R = [(.92, 0), (1.0, .10), (1.0, .20), (.90, .27), (.80, .24), (.55, .34), (.15, .40)]; V = np.concatenate([p + c * r * k + n * r * h for k, h in R]); F = []
    for k in range(len(R) - 1):
        i = np.arange(20); j = (i + 1) % 20; F += np.stack([k * 20 + i, k * 20 + j, (k + 1) * 20 + j, (k + 1) * 20 + i], 1).tolist()
    return V, F + [list(range((len(R) - 1) * 20, len(R) * 20))]


def frame_ring(c, a, b, n, wa, wb, r):
    """Rectangular wire frame, for buckles and slides."""
    P = np.array([c + a * x * wa + b * y * wb + n * .0015 * (1 - abs(y)) for x, y in ((-1, -1), (0, -1.03), (1, -1), (1.03, 0), (1, 1), (0, 1.03), (-1, 1), (-1.03, 0))]); Q = resample(np.vstack([P, P[:1]]), 49)[:-1]; return tube(Q, r, 6, True)


def combed(x, y, seed, calm=0.0):
    """Combed marbled paper: colours thrown on the bath in drops of every size, drawn out into bands, then a comb pulled through once, crosswise. Returns colours 0..1 (sRGB); calm 0..1 lets it fade into the bath."""
    r = np.random.default_rng(seed); x, y = np.asarray(x, float), np.asarray(y, float); wob = lambda p, q, k: sum(np.sin((p * np.cos(o) + q * np.sin(o)) * w + h) for o, w, h in zip(r.uniform(0, 6.28, k), r.uniform(28, 95, k), r.uniform(0, 6.28, k))) / k ** .5
    s = y + .0042 * wob(x, y, 5); t = x + .0016 * wob(x, y, 5); lo, hi = t.min() - .03, t.max() + .03; tk = np.arange(lo, hi, .0105); tk = tk + r.normal(0, .0009, len(tk)); am = np.where(np.arange(len(tk)) % 2, .85, 1.0) * r.uniform(.8, 1.15, len(tk)) * .0190
    j = np.clip(np.searchsorted(tk, t), 1, len(tk) - 1); s = s + am[j - 1] * np.exp(-np.abs(t - tk[j - 1]) / .0030) + am[j] * np.exp(-np.abs(tk[j] - t) / .0030)  # every tooth drags the colour along and leaves the rest behind in arches
    n = 900; wd = np.exp(r.normal(np.log(.0036), .62, n)); ed = np.cumsum(np.clip(wd, .0009, .0125)); ed = ed - ed[n // 2] + (s.min() + s.max()) / 2; pal = np.array([[.330, .262, .185], [.275, .215, .150], [.335, .125, .098], [.140, .190, .215], [.430, .325, .180], [.545, .490, .375]]); pick = r.choice(6, n, p=(.34, .20, .15, .13, .08, .10)); pick = np.where(np.append(False, pick[1:] == pick[:-1]), (pick + 1) % 6, pick)
    k = np.clip(np.searchsorted(ed, s), 1, n - 1); d0, d1 = s - ed[k - 1], ed[k] - s; w = np.clip(.5 + np.minimum(d0, d1) / .0005, 0, 1)[..., None]; near = np.where(d0 < d1, pick[k - 1], pick[np.minimum(k + 1, n - 1)]); c = pal[pick[k]] * w + pal[near] * (1 - w); spot = np.clip(.5 + .8 * wob(x, y, 6), 0, 1)[..., None]
    c = c * (1 - .16 * spot) + pal[1] * .16 * spot; f_ = np.clip(.40 + .47 * np.asarray(calm, float), 0, 1); return c * (1 - f_[..., None]) + np.array([.300, .238, .168]) * f_[..., None]


def marble(P, width=.21):
    """The endpaper of the folio, quieter where it stands next to her face."""
    return combed(P[:, 0], P[:, 1], 31, 1 - smoothstep((P[:, 0] / width - .15) / .65)) * .94


def papersheet(path):
    """The same paper as a picture for the preview: x -20..240 mm, y -30..270 mm, five dots to the millimetre."""
    from PIL import Image
    g = np.stack(np.meshgrid((np.arange(1300) + .5) / 5000 - .02, .27 - (np.arange(1500) + .5) / 5000), -1); Image.fromarray((np.clip(marble(g.reshape(-1, 2)), 0, 1).reshape(1500, 1300, 3) * 255).astype(np.uint8)).save(path)


def anchors(h):
    """Points in space for the numbers on the turnaround."""
    J, T2 = h.J2, f.posed(h.pose)[2]; e, ax, L, A, B = h.armframe; w = lambda *p: h.bookc + h.bookR @ np.array(p); c = lambda k, *p: h.cover[k](np.array([p]))[0]; X, Y, Z = h.bsize; m = lambda k: np.asarray(h.P[k][0]).mean(0); hem = lambda q: h.W[np.argmin(h.W @ q)]
    hole = follow((e + ax * .55 * L + A * .03)[None], h.M)[0]; XB, NB = h.panel("RightBack"); XL, NL = h.panel("LeftFront")
    return dict(boardL=c("L", .15, .20, 0), boardR=c("R", .12, .15, 0), spine=h.spineG[len(h.spineG) // 2, h.spineG.shape[1] // 2], brow=J["RightEye"] + [0, -.02, .004], nose=J["Head"] + [0, -.13, .03], ep=m("epauletteRight"), cross=m("cross"), garter=m("garter"), hole=hole, tide=follow((e - ax * .02 + A * .03)[None], h.M)[0], nib=T2["RightIndexDistal"], buckle=m("buckle"), flap=m("flapRight"), knee=J["LeftLowerLeg"], kneeR=J["RightLowerLeg"], lace=m("RightLaces"), laceL=m("LeftLaces"), neck=h.nk, pages=w(X / 2, -.03, 0), chain=m("swag"), glove=J["LeftMiddleProximal"], hem=XL[-3, 6], hemB=h.panel("LeftBack")[0][-3, 6], tail=XB[-4, 5], lacing=m("lacing"), cut=XB[60, -1], cuff=m("cuff"), whip=m("whip"), waist=m("waistcoat"), boot=J["RightFoot"], wrap=w(0, -.02, -Z / 2 - .006), rsleeve=m("rsleeve"), sleeveL=J["LeftLowerArm"])


def build(pose="lucid"):
    h = Hero(pose); t = time.time()
    for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "coat", "collar", "stubs", "book", "hair", "cull", "wbcull", "rawedges", "cap"):
        getattr(h, k)(); print("%-10s %.1fs" % (k, time.time() - t), flush=True)
    return h


if __name__ == "__main__":
    if "fine" in sys.argv: f.FINE.update(f.FINEST); sys.argv.remove("fine")
    pose = sys.argv[1] if len(sys.argv) > 1 else "lucid"; h = build(pose); n = sys.argv[2] if len(sys.argv) > 2 else "hero_" + pose; h.P.save(os.path.join(f.FIG, n + ".npz")); np.savez(os.path.join(f.FIG, n + "_anchors.npz"), **anchors(h))
