"""Teeth, gums and tongue. They lie behind the closed lips and are seen when the jaw opens.

Metres in the space of the figure (she looks to -y). The upper teeth hang on the head, the lower ones and the tongue on the jaw. Colours lie in three free corners of the eye sheet
(left half: enamel top left, gum top right, tongue bottom right), so no further material is needed. A woman of 52 who smokes and forgets to sleep: stained, uneven, one front tooth chipped on the
side where her nose was broken.
"""
import numpy as np
from scipy.ndimage import gaussian_filter
K = .132  # side of a corner patch, half sheet = 1
AT = dict(enamel=(0, 1), gum=(1, 1), tongue=(1, 0))  # corner of the left half: right?, top?
OCT = np.array([(-.5, -.24), (-.31, -.5), (.31, -.5), (.5, -.24), (.5, .24), (.31, .5), (-.31, .5), (-.5, .24)])  # section of a tooth: across, out (minus is out)
#            width, depth at the gum, depth at the edge, height (mm), rings
UP = [(8.4, 5.6, 2.0, 9.6, 1), (6.5, 5.2, 2.0, 8.8, 1), (7.4, 6.8, 2.8, 9.8, 1), (7.0, 7.6, 5.6, 8.2, 1), (6.8, 7.8, 6.4, 7.6, 0), (9.8, 9.0, 8.0, 7.0, 0), (9.4, 9.0, 8.0, 6.6, 0)]
LOW = [(5.3, 5.0, 1.8, 8.8, 1), (5.8, 5.2, 1.9, 9.0, 1), (6.6, 6.4, 2.6, 10.0, 1), (6.9, 7.0, 5.0, 8.4, 1), (7.0, 7.4, 6.0, 7.8, 0), (10.6, 8.8, 8.0, 7.0, 0), (10.2, 8.8, 8.0, 6.6, 0)]


def patch(name, u, v):
    r, t = AT[name]; a = .004 + np.clip(u, .02, .98) * K; b = .004 + np.clip(v, .02, .98) * K; return np.stack([(1 - a if r else a) * .5, 1 - b if t else b], -1)


def arch(half, front, back, n=600):
    """Middle line of a row of teeth from the front to her left: (length along it, place, direction out)."""
    t = np.linspace(0, 1.62, n); q = 2 / 2.35; x = half * np.abs(np.sin(t)) ** q * np.sign(np.sin(t)); y = back + (front - back) * np.abs(np.cos(t)) ** q * np.sign(np.cos(t)); P = np.stack([x, y], 1); d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12); d[0] = (1, 0); s = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); return s, P, np.stack([d[:, 1], -d[:, 0]], 1)


def solid(V, F, UV):
    """Smooth directions, and every triangle looking out."""
    V, F = np.asarray(V, float), np.asarray(F, int); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, k], n) for k in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); a = np.cross(N, [0, 0, 1.0]); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); return dict(V=V, F=F, UV=np.asarray(UV, float), N=N, T=np.concatenate([a, np.ones((len(V), 1))], 1))


def row(spec, half, front, back, z, up, r, chip=None):
    """A row of teeth with its gum. z: height of the biting edge, up: +1 gum above (upper row), -1 below."""
    s, P, O = arch(half, front, back); V, F, U = [], [], []; n0 = 0
    def add(v, f, u): nonlocal n0; V.append(v); F.append(np.asarray(f) + n0); U.append(u); n0 += len(v)
    for side in (1, -1):
        at = 0.0
        for k, (w, d0, d1, h, fine) in enumerate(spec):
            w, d0, d1, h = w * 1e-3, d0 * 1e-3, d1 * 1e-3, h * 1e-3; m = at + w / 2; at += w * .985; p = np.array([np.interp(m, s, P[:, j]) for j in (0, 1)]); o = np.array([np.interp(m, s, O[:, j]) for j in (0, 1)]); a = np.radians(r.normal(0, 3.2 if k < 4 else 1.5)); o = np.array([o[0] * np.cos(a) - o[1] * np.sin(a), o[0] * np.sin(a) + o[1] * np.cos(a)]); o /= np.linalg.norm(o); t = np.array([-o[1], o[0]]); dz = r.normal(0, .28e-3); tilt = r.normal(0, .035)
            rings = ((0, .80, 1.0), (.46, 1.0, .92), (.93, .98, None), (1.0, .86, None)) if fine else ((0, .86, 1.0), (.75, 1.0, 1.0), (1.0, .84, .80)); X = []
            for q, ww, dd in rings:
                dep = d1 * (1.12 if q < 1 else .80) if dd is None else d0 * dd; sec = OCT * [w * ww, dep]; e = np.full(8, z + dz + up * h * (1 - q)) + up * tilt * sec[:, 0]
                if q == 1 and chip == (side, k): e = e + up * .0017 * np.clip((sec[:, 0] * side) / (w * .43), 0, 1)
                lean = -.0010 * (1 - q) if fine else 0; X.append(np.column_stack([p[0] + t[0] * sec[:, 0] - o[0] * (sec[:, 1] + lean), p[1] + t[1] * sec[:, 0] - o[1] * (sec[:, 1] + lean), e]))
            v = np.concatenate(X); v[:, 0] *= side; m_ = len(rings); f = []
            for i in range(m_ - 1):
                for j in range(8): a_, b_, c_, d_ = i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j; f += [(a_, b_, c_), (a_, c_, d_)]
            c0 = (m_ - 1) * 8; f += [(c0, c0 + j, c0 + j + 1) for j in range(1, 7)]; f = np.array(f); nrm = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); mid = v[f].mean(1) - v.mean(0); f = f if (nrm * mid).sum() > 0 else f[:, ::-1]
            u0 = r.uniform(0, .62); add(v, f, patch("enamel", u0 + .19 + .36 * np.tile(OCT[:, 0], m_), np.repeat([q for q, *_ in rings], 8) * .96 + .02))
    # the gum: one strip round the arch, out, over the ridge, in
    m = np.linspace(0, sum(q[0] for q in spec) * 1e-3 * .97, 9); pts = []
    for c in np.concatenate([-m[:0:-1], m]): a = abs(c); p = np.array([np.interp(a, s, P[:, j]) for j in (0, 1)]); o = np.array([np.interp(a, s, O[:, j]) for j in (0, 1)]); wd = np.interp(a, np.cumsum([q[0] for q in spec]) * 1e-3, [q[1] for q in spec]) * 1e-3; hh = np.interp(a, np.cumsum([q[0] for q in spec]) * 1e-3, [q[3] for q in spec]) * 1e-3; pts.append([[p[0] * np.sign(c) + o[0] * np.sign(c) * e if c else o[0] * e, p[1] + o[1] * e, z + up * (hh + l)] for e, l in ((wd * .62, .0085), (wd * .52, -.0010), (-wd * .52, -.0010), (-wd * .62, .0085))])
    G = np.array(pts); a, b = G.shape[:2]; i = np.arange(a * b).reshape(a, b); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); v = G.reshape(-1, 3); nrm = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f if (nrm[:, 2] * -up).sum() > 0 else f[:, ::-1]; uu, vv = np.meshgrid(np.linspace(0, 1, a), np.array([0, .38, .62, 1.0]), indexing="ij"); add(v, f, patch("gum", uu.ravel(), vv.ravel()))
    return solid(np.concatenate(V), np.concatenate(F), np.concatenate(U))


def tongue():
    """The back of the tongue, lying in the floor of the mouth; its edges go down to the gums."""
    u = np.linspace(-1, 1, 7); w = np.linspace(0, 1, 8); y = -.1345 + .056 * w; half = .0175 * np.clip(np.sin(np.pi * (.17 + .47 * w)), 0, 1) ** .6 * np.array([.55, .86, 1, 1, 1, 1, 1, 1]); top = 1.6660 + .0105 * np.sin(np.pi * np.clip(.10 + .72 * w, 0, 1)); X = np.stack([half[:, None] * u, np.broadcast_to(y[:, None], (8, 7)), top[:, None] - .0085 * np.abs(u) ** 2.6 - .0010 * np.exp(-(u / .16) ** 2) + .0005 * u], -1)
    i = np.arange(56).reshape(8, 7); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); v = X.reshape(-1, 3); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f if n[:, 2].sum() > 0 else f[:, ::-1]; uu, vv = np.meshgrid(w, (u + 1) / 2, indexing="ij"); return solid(v, f, patch("tongue", uu.ravel(), vv.ravel()))


def build():
    """{part: (arrays, bone)}"""
    r = np.random.default_rng(1874); return dict(TeethUp=(row(UP, .0240, -.1423, -.0985, 1.6766, 1, r, chip=(1, 0)), "Head"), TeethLow=(row(LOW, .0214, -.1390, -.0975, 1.6782, -1, r), "Jaw"), Tongue=(tongue(), "Jaw"))


def paint(col, hgt, ao, smo, mix, hx, N):
    """The three patches of the left half, painted into its arrays (row 0 is the top)."""
    r = np.random.default_rng(1874); k = int(N * (K + .010)); cl = lambda s: (lambda a: a / a.std())(gaussian_filter(r.normal(0, 1, (k, k)), s, mode="wrap")); t = (np.arange(k) + .5) / k; f = N / 2048; ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    u, v = np.meshgrid(t, t); g = np.s_[:k, :k]; streak = gaussian_filter(r.normal(0, 1, (k, k)), (26 * f, 1.6 * f), mode="wrap"); streak /= streak.std(); n1, n2 = cl(16 * f), cl(5 * f)  # enamel: v 0 at the gum, 1 at the edge
    c = mix(np.broadcast_to(hx("#a8976f"), (k, k, 3)), hx("#7b6240"), .75 * ss((.34 - v) / .30) + .10 * np.clip(n1, 0, 2)); c = mix(c, hx("#9a968a"), .45 * ss((v - .72) / .24)); c = mix(c, hx("#6b5236"), .30 * ss((streak - .9) / 1.2)); c = c * (1 + .04 * n2 + .05 * n1)[..., None]; col[g], hgt[g], ao[g], smo[g] = c, .012 * streak, .34 + .36 * ss(v / .8), .74 - .06 * np.clip(n2, 0, 1.5)
    g = np.s_[:k, N - k:]; n1, n2 = cl(20 * f), cl(6 * f); c = mix(np.broadcast_to(hx("#5d3d39"), (k, k, 3)), hx("#7a5850"), .35 * np.clip(.5 + .5 * n1, 0, 1)); c = mix(c, hx("#432a29"), .35 * ss(np.abs(v - .5) * 2 - .3)); col[g], hgt[g], ao[g], smo[g] = c * (1 + .05 * n2)[..., None], .02 * n2, .34, .76
    g = np.s_[N - k:, N - k:]; n1, n2, n3 = cl(18 * f), cl(4 * f), cl(1.8 * f); v2 = v; c = mix(np.broadcast_to(hx("#6d4c47"), (k, k, 3)), hx("#83685c"), .5 * ss((.42 - np.abs(v2 - .5)) / .25) * (1 + .4 * n1)); c = mix(c, hx("#4c3230"), .5 * np.exp(-((v2 - .5) / .02) ** 2)); col[g], hgt[g], ao[g], smo[g] = c * (1 + .06 * n2)[..., None], .020 * n3 + .03 * n2, .42, .62


if __name__ == "__main__":
    for k, (p, b) in build().items(): print("%-9s %4d triangles %4d points  %s  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f mm" % (k, len(p["F"]), len(p["V"]), b, *(q for j in range(3) for q in (p["V"][:, j].min() * 1e3, p["V"][:, j].max() * 1e3))))
