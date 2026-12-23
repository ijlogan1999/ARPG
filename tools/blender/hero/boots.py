"""Tall laced boots built over her own feet: a fan of cross sections from the toe, round the heel, up the shaft."""
import numpy as np
import tailor as T
from tailor import interp, lin, hull_radius, TH, NT
from sculpt import smoothstep, spline


def sections(nv_foot=22, nv_fan=26, nv_shaft=44):
    return nv_foot, nv_fan, nv_shaft


class Boot:
    """Surface point(u, v): u -1..1 around (0 = top of the foot / front of the shaft, +-1 = middle of the sole / back seam),
    v 0..1 from the toe to the top edge."""

    def __init__(s, body, J, Tp, side="Left", top=.475, off=.006):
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
        top_ = np.clip(np.cos(TH), 0, 1) ** .7
        for i in np.nonzero(ft)[0]:  # a high round toe box, not a sock
            R[i] += top_ * .010 * smoothstep((dd[i] - .085) / .05) + .0025 * smoothstep((dd[i] - .10) / .05)
        toe0 = int(np.nonzero(dd < s.tip - s.dome)[0][0])
        for _ in range(5):
            R[toe0:-1] = .25 * R[toe0 - 1:-2] + .5 * R[toe0:-1] + .25 * R[toe0 + 1:]
        for i in range(toe0):
            x = np.clip((s.tip - dd[i]) / s.dome, 0, 1); R[i] = R[toe0] * (1 - (1 - x) ** 2.5) ** (1 / 2.5)
        for _ in range(3):
            R = .25 * np.roll(R, 1, 1) + .5 * R + .25 * np.roll(R, -1, 1)
        s.O, s.A, s.R, s.k = O, A, np.concatenate([R, R[:, :1]], 1), k
        s.n = len(O); s.an, s.up = an, up
        # floor under the foot: ball flat at 14 mm, heel seat higher
        st = np.linspace(s.heel, s.toe, 24); fz = np.array([V[(np.abs((V - an) @ f - x) < .006)][:, 2].min() for x in st])
        heelz = np.sort(fz[st < .01])[:3].mean(); ball = .0125
        s.heelz = heelz
        s.floor = lambda d: interp(d, [s.heel, .012, .088, .13, s.tip], [heelz + .002, heelz - .001, .019, ball, ball + .006])

    def p(s, u, v, off=0.0):
        """u -1..1: 0 front, +-1 back/sole."""
        u, v, off = np.broadcast_arrays(*(np.asarray(q, float) for q in (u, v, off)))
        th = u * np.pi; a = np.clip(v * (s.n - 1), 0, s.n - 1.001); i = a.astype(int); f = a - i
        b = (th + np.pi) / (2 * np.pi) * NT; j = np.clip(b.astype(int), 0, NT - 1); g = b - j
        L = lambda M: M[i] * (1 - f)[..., None] + M[i + 1] * f[..., None]
        r = (s.R[i, j] * (1 - g) + s.R[i, j + 1] * g) * (1 - f) + (s.R[i + 1, j] * (1 - g) + s.R[i + 1, j + 1] * g) * f + off
        A = L(s.A); A = A / np.linalg.norm(A, axis=-1, keepdims=True)
        P = L(s.O) + r[..., None] * (np.cos(th)[..., None] * A + np.sin(th)[..., None] * s.l)
        # press everything under the foot onto the last's floor
        d = (P - s.an) @ s.f; fl = s.floor(d); low = P[..., 2] < fl
        P[..., 2] = np.where(low, fl + (P[..., 2] - fl) * .06, P[..., 2])
        return P

    def grid(s, nu=48, nv=90, off=0.0):
        u, v = np.meshgrid(np.linspace(-1, 1, nu + 1), np.linspace(0, 1, nv + 1))
        return s.p(u, v, off)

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


def sole(b, n=96):
    """Welted sole with a stacked heel: list of (V, F) solids."""
    o = b.outline(n); d = o[:, 0]; top = b.floor(d) + .001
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
    # heel: back third of the outline, closed by a curved breast
    m = d < .028; h = o[m]; k = np.argsort(np.arctan2(h[:, 1] - h[:, 1].mean(), -(h[:, 0] - .0))); h = h[k]
    a, c = h[0], h[-1]; br = np.array([a * (1 - t) + c * t + [-.006 * np.sin(np.pi * t), 0] for t in np.linspace(0, 1, 14)[1:-1]])[::-1]
    H = np.concatenate([h, br]); ht = b.floor(H[:, 0]) - th + .001
    rings = []
    for t, e in ((0, .0), (.0, .0), (.33, .0010), (.66, .0022), (.93, .0034), (1.0, .0040), (1.0, .02)):
        rings.append(b.world(shrink(H, e), ht * (1 - t)))
    out.append(slab(rings))
    return out
