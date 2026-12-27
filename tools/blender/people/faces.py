"""Real differences between faces: the CC0 face shapes of MakeHuman (read as data from hero/work/src/mpfb) carried over onto the head of our own body.
python faces.py  writes hero/work/people/faces.npz: one displacement field per shape over the head vertices of base.npz."""
import os, sys, gzip, site; sys.path.append(site.getusersitepackages())
import numpy as np
from scipy.spatial import cKDTree
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")); M = os.path.join(R, "hero", "work", "src", "mpfb", "data"); W = os.path.join(R, "hero", "work")
AX = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1  # y up, decimetres -> z up, metres, face towards -y
LIST = ["head/head-age-incr", "head/head-fat-incr", "head/head-fat-decr", "head/head-square", "head/head-round", "head/head-oval", "head/head-triangular", "head/head-invertedtriangular", "head/head-diamond", "head/head-rectangular", "cheek/?-cheek-bones-incr", "cheek/?-cheek-bones-decr", "cheek/?-cheek-inner-decr", "cheek/?-cheek-volume-decr", "cheek/?-cheek-volume-incr",
        "chin/chin-prominent-incr", "chin/chin-prominent-decr", "chin/chin-width-incr", "chin/chin-width-decr", "chin/chin-height-incr", "chin/chin-height-decr", "chin/chin-jaw-drop-incr", "chin/chin-bones-incr", "chin/chin-prognathism-incr", "chin/chin-cleft-incr", "nose/nose-hump-incr", "nose/nose-scale-horiz-incr", "nose/nose-scale-horiz-decr", "nose/nose-scale-vert-incr", "nose/nose-scale-vert-decr", "nose/nose-scale-depth-incr", "nose/nose-scale-depth-decr",
        "nose/nose-point-down", "nose/nose-point-up", "nose/nose-volume-incr", "nose/nose-curve-convex", "nose/nose-curve-concave", "nose/nose-flaring-incr", "nose/nose-point-width-incr", "mouth/mouth-scale-horiz-incr", "mouth/mouth-scale-horiz-decr", "mouth/mouth-angles-down", "mouth/mouth-laugh-lines-out", "mouth/mouth-laugh-lines-in", "mouth/mouth-upperlip-volume-decr", "mouth/mouth-lowerlip-volume-decr", "mouth/mouth-lowerlip-volume-incr", "mouth/mouth-trans-down", "mouth/mouth-trans-up",
        "forehead/forehead-trans-backward", "forehead/forehead-nubian-incr", "forehead/forehead-temple-decr", "forehead/forehead-scale-vert-incr", "eyebrows/eyebrows-trans-down", "eyebrows/eyebrows-trans-forward", "eyebrows/eyebrows-angle-down", "eyebrows/eyebrows-angle-up", "eyes/?-eye-bag-incr", "eyes/?-eye-bag-out", "eyes/?-eye-eyefold-down", "eyes/?-eye-eyefold-convex", "ears/?-ear-scale-incr", "ears/?-ear-wing-incr", "ears/?-ear-lobe-incr", "neck/neck-double-incr"]


def target(name, n):
    D = np.zeros((n, 3))
    for p in ([name] if "?" not in name else [name.replace("?", s) for s in "lr"]):
        q = os.path.join(M, "targets", p + ".target.gz")
        for l in gzip.open(q, "rt"):
            t = l.split()
            if len(t) == 4 and t[0][0] != "#": D[int(t[0])] += [float(x) for x in t[1:]]
    return AX(D)


def profile(V):
    """Landmarks down the middle of a face from its outline: forward = -y."""
    m = V[(np.abs(V[:, 0]) < .004)]; m = m[m[:, 1] < np.median(V[:, 1]) - .02]; top = V[:, 2].max(); m = m[np.argsort(m[:, 2])]; z = np.arange(m[0, 2], m[-1, 2], .001)
    near = [m[np.abs(m[:, 2] - a) < .005] for a in z]; y = np.array([q[:, 1].min() if len(q) else np.nan for q in near]); ok = ~np.isnan(y); y = np.interp(z, z[ok], y[ok])
    w = (z > top - .16) & (z < top - .07); tip = np.nonzero(w)[0][np.argmin(y[w])]; ext = lambda a, b, s: (lambda i: i[np.argmin(s * y[i])])(np.nonzero((z >= z[tip] + a) & (z <= z[tip] + b))[0])
    i = [ext(.028, .050, -1), tip, ext(-.022, -.010, -1), ext(-.032, -.020, 1), ext(-.076, -.056, 1)]; return np.stack([np.zeros(5), y[i], z[i]], 1)


def tps(A, B, reg=1e-6):
    K = np.linalg.norm(A[:, None] - A[None], axis=2) + reg * np.eye(len(A)); P = np.hstack([np.ones((len(A), 1)), A]); L = np.block([[K, P], [P.T, np.zeros((4, 4))]]); c = np.linalg.lstsq(L, np.vstack([B, np.zeros((4, 3))]), rcond=None)[0]
    return lambda X: np.linalg.norm(X[:, None] - A[None], axis=2) @ c[:len(A)] + np.hstack([np.ones((len(X), 1)), X]) @ c[len(A):]


def normals(V, F):
    n = np.zeros_like(V); a = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); [np.add.at(n, F[:, k], a) for k in range(4)]; return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def main():
    v, fc, g = [], [], ""
    for l in open(os.path.join(M, "3dobjs", "base.obj")):
        t = l.split()
        if not t: continue
        if t[0] == "v": v.append([float(x) for x in t[1:4]])
        elif t[0] == "g": g = t[1]
        elif t[0] == "f" and g == "body": fc.append([int(x.split("/")[0]) - 1 for x in t[1:]][:4])
    n = len(v); v = AX(np.array(v)); fc = np.array(fc); v = v + target("macrodetails/caucasian-male-young", n)
    young = target("macrodetails/caucasian-male-young", n); T = {k.split("/")[1].replace("?-", ""): target(k, n) for k in LIST}
    T["old-man"] = target("macrodetails/caucasian-male-old", n) - young; T["old-woman"] = target("macrodetails/caucasian-female-old", n) - target("macrodetails/caucasian-female-young", n)
    b = np.unique(fc); top = v[b][:, 2].max(); h = b[v[b][:, 2] > top - .30]
    girl = target("macrodetails/caucasian-female-young", n); g0 = v - young + girl; g1 = v - young + target("macrodetails/caucasian-female-child", n)  # a child's head brought to the size and place of a grown one: what is left is its proportions
    hh = b[g0[b][:, 2] > g0[b][:, 2].max() - .21]; c0, c1 = g0[hh].mean(0), g1[hh].mean(0); k_ = np.sqrt(((g0[hh] - c0) ** 2).sum() / ((g1[hh] - c1) ** 2).sum()); T["child"] = (g1 - c1) * k_ + c0 - g0; print("child scale", round(float(k_), 3))
    D = np.load(os.path.join(W, "base.npz")); B = (D["VF"] + D["VM"]) / 2 - [0, 0, .0393]; tb = B[:, 2].max(); H = np.nonzero((B[:, 2] > tb - .30) & (np.abs(B[:, 0]) < .13))[0]; X = B[H]
    pa, pb = profile(v[h]), profile(X); print("ours", np.round(pb[:, 1:], 3).tolist()); print("mh", np.round(pa[:, 1:], 3).tolist())
    ext = lambda V, p: (lambda q: np.array([[q[:, 0].max(), 0, 0]]))(V[np.abs(V[:, 2] - p[0, 2]) < .03])
    def frame(V, p):  # sides of the head, crown, back of the head
        z = p[0, 2]; L = [*p]
        for dz in (.06, .03, 0, -.05, -.08):
            q = V[(np.abs(V[:, 2] - z - dz) < .005) & (V[:, 1] < p[0, 1] + .075)]; i = np.argmax(q[:, 0]); L += [q[i] * [1, 1, 1], q[i] * [-1, 1, 1]]
        q = V[np.abs(V[:, 0]) < .01]; L.append(q[np.argmax(q[:, 2])] * [0, 1, 1]); a = q[(q[:, 2] > z - .05)]; L.append(a[np.argmax(a[:, 1])] * [0, 1, 1]); return np.array(L)
    Y = tps(frame(v[h], pa), frame(X, pb))(v[h]); no = normals(v, fc)
    F3 = D["F"]; nb = normals(B, F3)[H]; tr = cKDTree(X); used = np.isin(fc, h).all(1); re = np.full(n, -1); re[h] = np.arange(len(h)); fh = re[fc[used]]
    lm = np.vstack([pa]); lt = cKDTree(v[h])
    for r in np.geomspace(.035, .006, 14):  # nearest points with a like normal pull, neighbours move together
        ny = normals(Y, fh); d, i = tr.query(Y, k=12); dot = (nb[i] * ny[:, None]).sum(2); c = np.where(dot > .55, d, 9).argmin(1); a = np.arange(len(Y)); ok = (dot[a, c] > .55) & (d[a, c] < r * 1.2 + .004); mv = np.where(ok[:, None], X[i[a, c]] - Y, 0)
        dd, ii = cKDTree(Y).query(Y, k=40); w = np.exp(-(dd / r) ** 2) * ok[ii]; s = w.sum(1); Y = Y + (mv[ii] * w[..., None]).sum(1) / np.maximum(s, .3)[:, None]
    d, _ = tr.query(Y[(v[h][:, 2] > top - .22)]); print("match mm", np.round(np.percentile(d, [50, 90, 99]) * 1000, 2)); print("profile after", np.round(profile(Y)[:, 1:], 3).tolist())
    yt = cKDTree(Y); gap = yt.query(Y, k=6)[0][:, 2:].mean(1); d, i = yt.query(X, k=28); sg = (gap[i[:, :10]]).mean(1); sg = sg[tr.query(X, k=30)[1]].mean(1)[:, None]; w = np.exp(-(d / (1.0 * sg)) ** 2) + 1e-9; w /= w.sum(1, keepdims=True)
    lo = np.nonzero(np.isin(H, D["L1"]))[0]; near = [cKDTree(X[lo]).query(X, k=20)]; ww = np.exp(-(near[0][0] / (.55 * sg)) ** 2) + 1e-9; ww /= ww.sum(1, keepdims=True); even = lambda q: (q[lo][near[0][1]] * ww[..., None]).sum(1)
    fade = np.clip((X[:, 2] - (tb - .27)) / .05, 0, 1)[:, None]
    out = {}
    for k, t in T.items():
        t = t[h]; t = t - (t[np.abs(v[h][:, 2] - pa[0, 2]) < .02].mean(0) if k.startswith("old") else 0); out[k] = (even(even((t[i] * w[..., None]).sum(1))) * fade).astype(np.float32)
    os.makedirs(os.path.join(W, "people"), exist_ok=True); np.savez_compressed(os.path.join(W, "people", "faces.npz"), H=H, **out); print({k: round(float(np.linalg.norm(q, axis=1).max() * 1000), 1) for k, q in out.items()})


main()
