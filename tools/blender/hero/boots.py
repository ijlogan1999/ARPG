"""Tall laced boots built over her own feet: a fan of cross sections from the toe, round the heel, up the shaft."""
import numpy as np
import tailor as T
from tailor import interp, lin, hull_radius, TH, NT
from sculpt import smoothstep, spline
DEG = np.pi / 180


def sections(nv_foot=22, nv_fan=26, nv_shaft=44):
    return nv_foot, nv_fan, nv_shaft


class Boot:
    BLUNT = 0.0  # 1: the wide round toe of a work boot
    """Surface point(u, v): u -1..1 around (0 = top of the foot / front of the shaft, +-1 = middle of the sole / back seam),
    v 0..1 from the toe to the top edge."""

    def __init__(s, body, J, Tp, side="Left", top=.475, off=.006, low=0.0):
        s.wear = False; s.low = low  # the shoe goes this much lower under the heel than the foot in it: a flat heel under a foot that stands on a last
        s.side = side; sx = 1 if side == "Left" else -1; s.sx = sx
        an, ba, tip, kn = J[side + "Foot"], J[side + "Toes"], Tp[side + "Toes"], J[side + "LowerLeg"]
        V = body.V[(body.V[:, 0] * sx > .02) & (body.V[:, 2] < top + .06)]
        f = tip - an; f[2] = 0; f /= np.linalg.norm(f); s.f = f  # forward
        l = np.array([f[1] * -1, f[0], 0.0]) * -1  # lateral axis, to her left when f points forward (-Y)
        s.l = l; up = np.array([0, 0, 1.0])
        q = (V - an) @ f; foot = V[V[:, 2] < .14]
        qf = (foot - an) @ f; s.toe, s.heel = qf.max(), qf.min()
        cl = np.median((foot - an) @ l); s.cl = cl
        hinge = an + f * .058 + up * .030  # crease in front of the ankle
        O, A, N, kind = [], [], [], []
        nf, na, ns = sections()
        s.tip = s.toe + .013; s.dome = .036
        for t in np.linspace(0, 1, nf, endpoint=False):  # foot: upright planes from toe to instep, close together at the tip
            d = s.tip + (.062 - s.tip) * (.55 * t + .45 * t ** 2.4) if t > 0 else s.tip
            z = lin(d, [.05, .11, s.toe + .012], [.075, .050, .034])
            O.append(an * [1, 1, 0] + f * d + l * lin(d, [.05, s.toe], [0.0, cl]) + up * z); A.append(up); kind.append(0)
        for t in np.linspace(0, 1, na, endpoint=False):  # fan: planes turn about the hinge from upright to level
            a = t * np.pi / 2
            dirn = up * np.cos(a) * 1.0 + f * np.sin(a)  # 'front/top' direction inside the plane
            c = hinge - dirn * lin(t, [0, .5, 1], [.052, .062, .060]); O.append(c); A.append(dirn); kind.append(1)
        z0 = hinge[2]
        for t in np.linspace(0, 1, ns):
            z = z0 + (top - z0) * t; w = np.clip((z - an[2]) / (kn[2] - an[2]), 0, 1)
            m = np.abs(V[:, 2] - z) < .008; P = V[m]; c = np.array([(P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2, z])
            O.append(c); A.append(f); kind.append(2)
        O, A = np.array(O), np.array(A); k = np.array(kind)
        # no jump where the three parts meet
        for _ in range(6):
            O[1:-1] = .25 * O[:-2] + .5 * O[1:-1] + .25 * O[2:]
        R = []
        for o, a in zip(O, A):
            n = np.cross(l, a); h = (V - o) @ n; m = np.abs(h) < .007
            P = np.stack([(V[m] - o) @ l, -((V[m] - o) @ a)], 1); m2 = np.linalg.norm(P, axis=1) < .125
            P = P[m2]
            R.append(hull_radius(P, np.zeros(2)) if len(P) > 10 else np.full(NT, np.nan))
        R = np.array(R) + off
        # toe: close the front like a last, a little past the toes
        good = np.isfinite(R).all(1) & (R.min(1) > .004); first = np.nonzero(good)[0][0]
        for j in range(NT):
            R[:, j] = np.interp(np.arange(len(R)), np.nonzero(good)[0], R[good, j])
        dd = np.array([(o - an) @ f for o in O]); ft = (k == 0)
        # floor under the foot, needed for the last
        st = np.linspace(s.heel, s.toe, 24); fz = np.array([V[(np.abs((V - an) @ f - x) < .006)][:, 2].min() for x in st]); heelz = np.sort(fz[st < .01])[:3].mean(); ball = .0125
        s.floor = lambda d: interp(d, [s.heel, .012, .088, .13, s.tip], [heelz + .002, heelz - .001, .019, ball, ball + .006]) - s.sink(d)
        X_ = [0, .004, .010, .02, .04, .07, .085, .12, .16, .21]; HW = [.004, .017, .026, .034, .0415, .0465, .0475, .043, .0365, .034]; HT = [.010, .022, .031, .037, .0425, .0475, .053, .070, .090, .115]
        HW, HT = np.array(HW) + s.BLUNT * np.array([.010, .012, .0095, .007, .0045, .002, .001, 0, 0, 0]), np.array(HT) + s.BLUNT * np.array([.012, .012, .010, .008, .006, .004, .002, 0, 0, 0])
        for i in np.nonzero(ft)[0]:
            x = s.tip - dd[i]; hw, ht = np.interp(x, X_, HW), np.interp(x, X_, HT); fl = float(s.floor(np.array(dd[i]))); zc = O[i, 2]; rr = np.arange(0, .16, .0006); yy = rr[:, None] * np.sin(TH)[None]; zz = zc - fl + rr[:, None] * np.cos(TH)[None]
            wide = 1 - .10 * np.clip(zz / ht, 0, 1); inside = (np.abs(yy) / (hw * wide)) ** 2.5 + np.where(zz > ht * .38, (zz - ht * .38) / (ht * .62), (ht * .38 - zz) / (ht * .38 + .001) * .92) ** np.where(zz > ht * .38, 2.1, 5.0) < 1
            Rn = np.where(inside.any(0), rr[len(rr) - 1 - np.argmax(inside[::-1], 0)], 0); w = smoothstep((x - .115) / .05); R[i] = Rn * (1 - w) + R[i] * w
        for _ in range(3):
            R[1:-1] = .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]
        for _ in range(3):
            R = .25 * np.roll(R, 1, 1) + .5 * R + .25 * np.roll(R, -1, 1)
        s.O, s.A, s.R, s.k = O, A, np.concatenate([R, R[:, :1]], 1), k
        s.n = len(O); s.an, s.up = an, up
        s.heelz = heelz

    def sink(s, d): return s.low * smoothstep((.085 - np.asarray(d, float)) / .085)

    def p(s, u, v, off=0.0):
        """u -1..1: 0 front, +-1 back/sole."""
        u, v, off = np.broadcast_arrays(*(np.asarray(q, float) for q in (u, v, off)))
        th = u * np.pi; a = np.clip(v * (s.n - 1), 0, s.n - 1.001); i = a.astype(int); f = a - i
        b = (th + np.pi) / (2 * np.pi) * NT; j = np.clip(b.astype(int), 0, NT - 1); g = b - j
        L = lambda M: M[i] * (1 - f)[..., None] + M[i + 1] * f[..., None]
        r = (s.R[i, j] * (1 - g) + s.R[i, j + 1] * g) * (1 - f) + (s.R[i + 1, j] * (1 - g) + s.R[i + 1, j + 1] * g) * f + off
        A = L(s.A); A = A / np.linalg.norm(A, axis=-1, keepdims=True)
        o_ = np.cos(th)[..., None] * A + np.sin(th)[..., None] * s.l; P = L(s.O) + r[..., None] * o_
        if s.wear: P = P + o_ * s.worn(P, np.abs(u))[..., None]
        # press everything under the foot onto the last's floor
        d = (P - s.an) @ s.f; fl = s.floor(d)
        if s.low: P[..., 2] -= (s.sink(d) + .012 * smoothstep((.040 - d) / .040)) * (1 - smoothstep((P[..., 2] - s.heelz - .004) / .060))  # the heel cup reaches all the way down and stands flat on its seat
        low = P[..., 2] < fl
        P[..., 2] = np.where(low, fl + (P[..., 2] - fl) * .06, P[..., 2])
        return P

    def worn(s, P, a):
        """Where a boot has bent ten thousand times: two deep folds over the ankle, two shallow ones behind the toecap, and the toecap itself as a second layer of leather."""
        d, z, l = (P - s.an) @ s.f, P[..., 2], (P - s.an) @ s.l; h = np.zeros(d.shape); q = s.sx
        for d0, z0, tilt, dep, wd in ((.056, .150 + .003 * q, 62, .0056, .0040), (.047, .181 - .002 * q, 78, .0064, .0044), (.038, .211 + .004 * q, 88, .0026, .0040)):
            n = np.array([-np.cos(tilt * DEG), np.sin(tilt * DEG)]); e = (d - d0) * n[0] + (z - z0) * n[1] + .16 * np.abs(l) + .05 * q * l + .0014 * np.sin(l * 160 + z0 * 90); w = (1 - smoothstep((a - .34 - .06 * q * np.sign(l)) / .26)) * smoothstep((d + .030) / .045)
            h += (s.wear != "low") * w * (-dep * np.exp(-(e / wd) ** 2) + .62 * dep * np.exp(-((e - .0100) / .0062) ** 2) + .50 * dep * np.exp(-((e + .0098) / .0060) ** 2))
        top = 1 - smoothstep((a - .40) / .22)
        k = 1.7 if s.wear == "low" else 1.0  # the thin leather of a town shoe bends in round shallow folds, not in creases
        for d0, dep in ((.127 - .002 * q, .0030), (.1105 - .003 * (k > 1), .0036)): e = (d - d0 + 3.4 * l ** 2 - .10 * q * l) / k; h += top * dep * (.72 if k > 1 else 1) * (-np.exp(-(e / .0032) ** 2) + .60 * np.exp(-((np.abs(e) - .0078) / .0048) ** 2))
        c = d - .1480 + 2.2 * l ** 2; h += (s.wear != "low") * .0013 * smoothstep(c / .0016) + (s.wear != "low") * .0030 * smoothstep(c / .018) * (1 - smoothstep((c - .030) / .028)) * (1 - smoothstep((a - .30) / .25)); return h

    def grid(s, nu=48, nv=90, off=0.0):
        u, v = np.meshgrid(np.linspace(-1, 1, nu + 1), np.linspace(0, 1, nv + 1)); G = s.p(u, v, off)
        for k, h in ((1, .55), (0, 0.0)): c = G[k + 1].mean(0); G[k] = c + (G[k + 1] - c) * h + s.f * (.0018 if k else .0026)  # the toe closes in a point
        return G

    def outline(s, n=80, out=.004):
        """Feather line: where the upper meets the sole, as a closed loop seen from above, pushed out by `out`."""
        d = np.linspace(s.heel + .001, s.toe + .010, 60)
        G = s.grid(160, 200); P = G.reshape(-1, 3); P = P[P[:, 2] < s.an[2] * .5 + .03]
        q = np.stack([(P - s.an) @ s.f, (P - s.an) @ s.l], 1)
        zf = s.floor(q[:, 0]); q = q[P[:, 2] < zf + .012]
        from scipy.spatial import ConvexHull
        # waist of the sole: hull in two halves would lose the arch, so take widths per station and smooth them
        lo, hi = [], []
        for x in d:
            m = np.abs(q[:, 0] - x) < .004; y = q[m, 1]
            lo.append(y.min() if m.any() else np.nan); hi.append(y.max() if m.any() else np.nan)
        lo, hi = np.array(lo), np.array(hi); ok = np.isfinite(lo)
        lo, hi = np.interp(d, d[ok], lo[ok]), np.interp(d, d[ok], hi[ok])
        for _ in range(8):
            lo[1:-1] = .25 * lo[:-2] + .5 * lo[1:-1] + .25 * lo[2:]; hi[1:-1] = .25 * hi[:-2] + .5 * hi[1:-1] + .25 * hi[2:]
        loop = np.concatenate([np.stack([d, hi], 1), np.stack([d[::-1], lo[::-1]], 1)])
        for _ in range(3):
            loop = .25 * np.roll(loop, 1, 0) + .5 * loop + .25 * np.roll(loop, -1, 0)
        c = np.vstack([loop, loop[:1]]); loop = T.resample(c, n + 1)[:-1]
        t = np.roll(loop, -1, 0) - np.roll(loop, 1, 0); nrm = np.stack([t[:, 1], -t[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        if ((loop - loop.mean(0)) * nrm).sum() < 0: nrm = -nrm
        return loop + nrm * out

    def world(s, dl, z):
        dl = np.asarray(dl); return s.an * [1, 1, 0] + dl[..., :1] * s.f + dl[..., 1:2] * s.l + np.asarray(z)[..., None] * s.up


def toe(G, n=16, it=14):
    """The tip of the last, rubbed smooth: no crease where the rows close."""
    G = G.copy(); w = (.5 * smoothstep(np.linspace(1.3, 0, n)))[:, None, None]
    for _ in range(it):
        A = G[:n + 1]; m = A[:, :-1]; up = np.concatenate([np.repeat(m[1:2].mean(1, keepdims=True), m.shape[1], 1), m[1:-1]])[:n]; L = (np.roll(m, 1, 1)[:n] + np.roll(m, -1, 1)[:n] + up + m[1:n + 1]) / 4; B = m[:n] + w * (L - m[:n]); B[0] = B[1].mean(0) + (m[0, 0] - m[1].mean(0)); G[:n, :-1] = B; G[:n, -1] = B[:, 0]
    p0 = G[0, 0].copy(); f = (p0 - G[n + 6, :-1].mean(0)) * [1, 1, 0]; f /= np.linalg.norm(f); m = next(r for r in range(2, len(G)) if (p0 - G[r, :-1].mean(0)) @ f > .019)
    Q = G[m]; T_ = G[m] - G[m + 2]; T_ /= np.linalg.norm(T_, axis=1)[:, None]; e = Q - p0; ax = -(e @ f); e = e + ax[:, None] * f; P1 = p0 + e * .5523; P2 = Q + T_ * (.5523 * ax / np.maximum(T_ @ f, .35))[:, None]; t = np.linspace(0, 1, 60)[:, None, None]  # and then a dome from the vamp to the tip: no flat front
    B = (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * P1 + 3 * t ** 2 * (1 - t) * P2 + t ** 3 * Q; l = np.concatenate([np.zeros((1, B.shape[1])), np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=2), 0)]); q = np.linspace(0, 1, m + 1)
    for j in range(B.shape[1]): G[:m + 1, j] = np.stack([np.interp(q * l[-1, j], l[:, j], B[:, j, k]) for k in range(3)], 1)
    return G


def topline(b, us, zs):
    """v of the top edge for every u, given its height over the ground."""
    u = np.linspace(-1, 1, 161); v = np.linspace(.35, 1, 400); Z = b.p(u[None], v[:, None])[..., 2]; zt = np.interp(np.abs(u), us, zs); k = np.array([np.interp(1, *(lambda m: ([0, 1], [0, v[m]]))(int(np.argmax(Z[:, i] >= zt[i])) if (Z[:, i] >= zt[i]).any() else len(v) - 1)) for i in range(161)])
    for _ in range(6): k = .25 * np.roll(k, 1) + .5 * k + .25 * np.roll(k, -1)
    return lambda q, v=None: np.interp(q, u, k) if v is None else np.where(v < .35, v, .35 + (v - .35) * (np.interp(q, u, k) - .35) / .65)  # with v: rows 0..1 between toe and top edge


def lowline(b, ds, zs):
    """Top edge of a low shoe: its height over the ground for every distance in front of the ankle joint. Same use as topline."""
    u = np.linspace(-1, 1, 161); v = np.linspace(.12, 1, 700); P = b.p(u[None], v[:, None]); Z, D = P[..., 2], (P - b.an) @ b.f; ok = Z >= np.interp(D, ds, zs); k = np.array([v[int(np.argmax(ok[:, i]))] if ok[:, i].any() else 1.0 for i in range(161)])
    for _ in range(5): k = .25 * np.roll(k, 1) + .5 * k + .25 * np.roll(k, -1)
    k[0] = k[-1] = (k[0] + k[-1]) / 2; q0 = .12
    return lambda q, v=None: np.interp(q, u, k) if v is None else np.where(v < q0, v, q0 + (v - q0) * (np.interp(q, u, k) - q0) / (1 - q0))


def sole(b, n=96):
    """Welted sole with a stacked heel: list of (V, F) solids."""
    o = b.outline(n, out=.004 - .0065 * b.BLUNT); d = o[:, 0]; top = b.floor(d) + .001
    out = []
    def slab(rings, cap=True):
        V = np.concatenate(rings); m = len(rings[0]); F = []
        for k in range(len(rings) - 1):
            i = np.arange(m); j = (i + 1) % m; F.append(np.stack([k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i], 1))
        return V, np.concatenate(F), m
    def shrink(o, e):
        c = o.mean(0); t = np.roll(o, -1, 0) - np.roll(o, 1, 0); nn = np.stack([t[:, 1], -t[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]
        if ((o - c) * nn).sum() < 0: nn = -nn
        return o - nn * e
    th = .0095
    spring = np.clip((d - .15) / .06, 0, 1) ** 2 * .006
    R = [b.world(shrink(o, .012), top + spring), b.world(shrink(o, .0008), top + spring), b.world(o, top + spring - .001), b.world(o, top + spring - th + .001), b.world(shrink(o, .001), top + spring - th), b.world(shrink(o, .02), top + spring - th)]
    out.append(slab(R))
    # heel: back third of the outline, closed by a curved breast, stacked in lifts and drawn in toward the ground
    m = d < .028; h = o[m]; k = np.argsort(np.arctan2(h[:, 1] - h[:, 1].mean(), -(h[:, 0] - .0))); h = h[k]
    a, c = h[0], h[-1]; br = np.array([a * (1 - t) + c * t + [-.006 * np.sin(np.pi * t), 0] for t in np.linspace(0, 1, 14)[1:-1]])[::-1]
    H = np.concatenate([h, br]); H = T.resample(np.vstack([H, H[:1]]), 73)[:-1]
    for _ in range(3): H = .25 * np.roll(H, 1, 0) + .5 * H + .25 * np.roll(H, -1, 0)  # no knife edge at the breast corners
    ht = b.floor(H[:, 0]) - th + .001; c0 = np.array([H[:, 0].max() - .012, H[:, 1].mean()]); half = np.abs(H - c0).max(0); rings = []
    rings.append(b.world(c0 + (H - c0) * (1 - .0014 / half), ht + .0030)); lev = [(0, 0)]  # the heel goes up into the sole: two faces that only touch open a gap as soon as either is simplified
    for q in (.23, .49, .80): lev += [(q - .012, 0), (q, .0001), (q + .012, 0)]  # the joints between the lifts are hair-thin: tex.py draws them
    lev += [(.985, 0), (1.0, .0008), (1.0, .012)]
    for t, e in lev:
        sh = 1 - (np.array([.0105, .0075]) * (t * .55 + .45 * t * t) + e) / half; rings.append(b.world(c0 + (H - c0) * sh, ht * (1 - t)))
    out.append(slab(rings))
    return out
