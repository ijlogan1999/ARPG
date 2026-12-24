"""python -I check.py [clip ...]   numbers for each clip: sliding, soles, speed of the joints, hinges, wrists, hands against the things she wears"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so that python -I finds the files next to it
import numpy as np
import core as c, body as b
from core import IDX, J, F, NAMES, PARENT, ap, T_, unit

_A = None


def actor():
    global _A
    if _A is None:
        d = np.load(c.WORK + "/rig/actor.npz", allow_pickle=True); V, W, part, parts, names = d["V"].astype(float), d["W"].astype(float), d["part"], [str(p) for p in d["parts"]], [str(n) for n in d["bones"]]
        w = np.zeros((len(V), len(NAMES)))
        for k, n in enumerate(names): w[:, IDX[n]] = W[:, k]
        pick = lambda f, step=1: np.nonzero(np.isin(part, [i for i, p in enumerate(parts) if f(p)]))[0][::step]; _A = (V, w, pick)
    return _A


def skin(idx, R, P):
    V, W, _ = actor(); v, w = V[idx], W[idx]; out = np.zeros((len(R), len(idx), 3))
    for i in np.nonzero(w.max(0) > 1e-4)[0]:
        k = np.nonzero(w[:, i] > 1e-4)[0]; out[:, k] += w[None, k, i, None] * (np.einsum("nij,kj->nki", R[:, i], v[k] - J[i]) + P[:, None, i])
    return out


GROUP = dict(trunk=("Hips", "Spine", "Chest", "UpperChest", "LeftShoulder", "RightShoulder"), head=("Neck", "Head"), armL=("LeftUpperArm", "LeftLowerArm", "LeftHand"), armR=("RightUpperArm", "RightLowerArm", "RightHand"),
             legL=("LeftUpperLeg", "LeftLowerLeg"), legR=("RightUpperLeg", "RightLowerLeg"), shoeL=("LeftFoot", "LeftToes"), shoeR=("RightFoot", "RightToes"))


def lows(R, P, step=4, groups=GROUP):
    """height of the lowest point of each part of the body, per frame"""
    V, W, _ = actor(); top = W.argmax(1); out = {}
    for g, names in groups.items():
        ids = [i for i in range(len(NAMES)) if any(NAMES[i].startswith(k) or ("Arm" in names[0] and k.endswith("Hand") and NAMES[i].startswith(k[:-4]) and any(f in NAMES[i] for f in c.FINGERS)) for k in names)]; ix = np.nonzero(np.isin(top, ids))[0][::step]
        out[g] = np.concatenate([skin(ix, R[i:i + 40], P[i:i + 40])[..., 2].min(1) for i in range(0, len(R), 40)])
    return out


_T = None
TRUNK = ("Hips", "Spine", "Chest", "UpperChest")


def trunk_depth(R, P, p, coat=.03):
    """how deep points p (n, k, 3) are inside the trunk with a coat of 3 cm on it; the shape is read from the shirt in the rest pose"""
    global _T
    if _T is None:
        V, W, pick = actor(); ix = pick(lambda q: q in ("pshirt", "ptrousers", "waistband")); v = V[ix][np.isin(W[ix].argmax(1), [IDX[b] for b in TRUNK + ("LeftShoulder", "RightShoulder", "LeftUpperLeg", "RightUpperLeg")])]; zs = np.arange(1.01, 1.47, .03); ph = np.arange(24) * np.pi / 12; r = np.zeros((len(zs), 24)); cy = np.zeros(len(zs))
        for i, z in enumerate(zs):
            q = v[np.abs(v[:, 2] - z) < .045 - .015 * (z > 1.1)]; cy[i] = (q[:, 1].min() + q[:, 1].max()) / 2; a = np.arctan2(q[:, 1] - cy[i], q[:, 0]) % (2 * np.pi); d = np.hypot(q[:, 0], q[:, 1] - cy[i])
            for j in range(24): m = np.abs((a - ph[j] + np.pi) % (2 * np.pi) - np.pi) < .18; r[i, j] = d[m].max() if m.any() else np.nan
            ok = ~np.isnan(r[i]); r[i] = np.interp(ph, ph[ok], r[i][ok], period=2 * np.pi)
        _T = (zs, cy, r)
    zs, cy, r = _T; out = np.full(p.shape[:2], -1.0); lim = [1.0] + [J[IDX[b]][2] for b in TRUNK[1:]] + [1.45]
    for b, z0, z1 in zip(TRUNK, lim[:-1], lim[1:]):
        i = IDX[b]; q = np.einsum("nji,nkj->nki", R[:, i], p - P[:, None, i]) + J[i]; k = np.clip((q[..., 2] - zs[0]) / .03, 0, len(zs) - 1.001); lo = k.astype(int); f = k - lo; a = (np.arctan2(q[..., 1] - np.interp(q[..., 2], zs, cy), q[..., 0]) % (2 * np.pi)) / (np.pi / 12); j0 = a.astype(int) % 24; g = a - a.astype(int); j1 = (j0 + 1) % 24
        rr = (r[lo, j0] * (1 - g) + r[lo, j1] * g) * (1 - f) + (r[lo + 1, j0] * (1 - g) + r[lo + 1, j1] * g) * f; d = rr + coat - np.hypot(q[..., 0], q[..., 1] - np.interp(q[..., 2], zs, cy)); out = np.where((q[..., 2] >= z0) & (q[..., 2] < z1), np.maximum(out, d), out)
    return out


_L = None


def leg_depth(R, P, p):
    """how deep points p (n, k, 3) are inside one of the legs; radius by height and angle, read from the trousers in the rest pose"""
    global _L
    if _L is None:
        V, W, _ = actor(); top = W.argmax(1); _L = []
        for a, _s in c.SIDES:
            for up, lo in (("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot")):
                o, e = J[IDX[a + up]], J[IDX[a + lo]]; h = np.linalg.norm(e - o); z = (e - o) / h; x = unit(np.cross(z, np.array([0, 1.0, 0]))); M = np.stack([x, np.cross(z, x), z], 1); q = (V[[NAMES[i].startswith(a + up) for i in top]] - o) @ M
                u, d, g = q[:, 2] / h, np.hypot(q[:, 0], q[:, 1]), ((np.arctan2(q[:, 1], q[:, 0]) + np.pi) * 8 / np.pi).astype(int) % 16; k = np.floor(u * 24).astype(int); r = np.array([[np.median(d[m]) if m.any() else np.nan for m in [(k == i) & (g == j) for j in range(16)]] for i in range(24)])
                mid = np.array([np.median(v[~np.isnan(v)]) if (~np.isnan(v)).any() else np.nan for v in r]); ok = ~np.isnan(mid); mid = np.interp(np.arange(24), np.arange(24)[ok], mid[ok]); _L.append((IDX[a + up], o, h, M, np.where(np.isnan(r), mid[:, None], r)))
    out = np.full(p.shape[:2], -1.0)
    for i, o, h, M, r in _L:
        q = (np.einsum("nji,nkj->nki", R[:, i], p - P[:, None, i]) + J[i] - o) @ M; u = q[..., 2] / h; g = ((np.arctan2(q[..., 1], q[..., 0]) + np.pi) * 8 / np.pi).astype(int) % 16; out = np.where((u > .04) & (u < .97), np.maximum(out, r[np.clip((u * 24).astype(int), 0, 23), g] - np.hypot(q[..., 0], q[..., 1])), out)
    return out


def bend(R, up, lo):
    """bend of a hinge in degrees against the straight limb, signed: elbow and knee + is the natural way"""
    a, d, x = ap(R[:, IDX[up]], F[IDX[up]][:, 1]), ap(R[:, IDX[lo]], F[IDX[lo]][:, 1]), ap(R[:, IDX[up]], F[IDX[up]][:, 0]); s = 1 if "Arm" in up else -1
    return np.degrees(np.arctan2((np.cross(a, d) * x).sum(1), (a * d).sum(1))) * s


def boxes(R, P, folio=None):
    """signed depth functions of what she wears: positive = inside"""
    h, u, H, U = P[:, IDX["Hips"]], P[:, IDX["UpperChest"]], R[:, IDX["Hips"]], R[:, IDX["UpperChest"]]
    def box(M, o, half): return lambda p: np.min(half - np.abs(np.einsum("nji,nkj->nki", M, p - o[:, None])), -1)
    def book(p):
        """the finished book: a turned box, rounded along its top"""
        x, y, z = np.moveaxis(np.einsum("nji,nkj->nki", M @ c.BOOK_R, p - (o + ap(M, np.array([.002, .0014, 0])))[:, None]), -1, 0); top = .158 - .018 * np.clip(np.abs(z + .004) / .05, 0, 1) ** 3 - .03 * np.clip((np.abs(x) - .085) / .037, 0, 1) ** 2; return np.min(np.stack([.123 - np.abs(x), np.where(y > 0, top - y, .139 + y), .051 - np.abs(z + .001)]), 0)
    out = {}; M, o = (H, h + ap(H, c.FOLIO - J[IDX["Hips"]])) if folio is None else folio
    out["folio"] = box(M, o + ap(M, np.array([.29, 0, .86]) - c.FOLIO), np.array([.06, .13, .17])); out["book"] = book  # the box of the brief and the finished book
    for s in (1, -1): out["cover%+d" % s] = box(U, u + ap(U, np.array([s * .185, .035, 1.67]) - J[IDX["UpperChest"]]), np.array([.085, .085, .09]))
    up = unit(P[:, IDX["Chest"]] - h)
    def trunk(p):
        z = np.einsum("nki,ni->nk", p - h[:, None], np.tile(np.array([0, 0, 1.0]), (len(h), 1))) + J[IDX["Hips"]][2]; r = np.where(z > 1.0, 0, .19 + (1.0 - z) / .65 * .08); d = np.linalg.norm((p - h[:, None])[..., :2], axis=-1); return np.where((z < 1.0) & (z > .35), r - d, -1)
    out["skirt"] = trunk; out["trunk and coat"] = lambda p: trunk_depth(R, P, p); out["trunk"] = lambda p: trunk_depth(R, P, p, 0.); out["leg"] = lambda p: leg_depth(R, P, p)
    return out


def run(clip, verbose=True):
    d = np.load("%s/%s.npz" % (c.ANIM, clip), allow_pickle=True); R0 = d["R"].astype(float); R = np.repeat(np.eye(3)[None, None], len(R0), 0).repeat(len(NAMES), 1)
    for k, n in enumerate(d["bones"]): R[:, IDX[str(n)]] = R0[:, k]
    P = c.fk(R, d["hips"].astype(float)); root = np.concatenate([d["root"], np.zeros((len(R), 1))], 1).astype(float); con, loop, n = d["contact"], bool(d["loop"]), len(R); out = {}
    # sliding: heel point and ball point while they carry
    per = (root[-1] - root[0]) * n / (n - 1) if loop else None; worst = 0; where = ""; low = 0; lift = 0
    for k, (a, _) in enumerate(c.SIDES):
        heel, pad, tip = b.points(R, P, a)
        for i, p in ((0, heel), (1, pad)):
            w = p + root; m = con[:, 2 * k + i]; e = np.linalg.norm(np.diff(w, axis=0)[:, :2], axis=1); ok = m[1:] & m[:-1]
            if loop: e = np.append(e, np.linalg.norm((w[0] + per - w[-1])[:2])); ok = np.append(ok, m[0] & m[-1])
            if ok.any() and (e * ok).max() > worst: worst = (e * ok).max(); where = "%s %s frame %d" % (a, ("heel", "ball")[i], (e * ok).argmax())
            if m.any(): lift = max(lift, p[m][:, 2].max())
    out["slide mm/frame"] = (round(worst * 1000, 2), where); out["height of points in contact mm"] = round(lift * 1000, 1)
    V, W, pick = actor(); sole = skin(pick(lambda p: "Sole" in p), R, P); z = sole[..., 2].min(1); out["lowest sole mm"] = (round(z.min() * 1000, 1), "frame %d" % z.argmin())
    allz = min(skin(pick(lambda p: p in ("head", "arm", "lhand", "pshirt", "ptrousers"), 5), R[i:i + 30], P[i:i + 30])[..., 2].min() for i in range(0, n, 30)); out["lowest body point mm"] = round(allz * 1000, 1)
    # speed of the joints
    L = c.local(R); step = lambda A: np.concatenate([c.ang(A[1:], A[:-1]), c.ang(A[:1], A[-1:])]) if loop else c.ang(A[1:], A[:-1]); s = {NAMES[i]: step(L[:, i]) for i in range(len(NAMES))}; top = sorted(((v.max(), k, int(v.argmax())) for k, v in s.items()), reverse=True)[:3]; out["fastest joint deg/frame"] = ["%s %.1f at %d" % (k, v, i) for v, k, i in top]
    acc = {k: np.abs(np.diff(v)).max() for k, v in s.items()}; k = max(acc, key=acc.get); out["largest change of joint speed"] = "%s %.1f" % (k, acc[k])
    # hinges
    for nm, u, l in (("elbow", "UpperArm", "LowerArm"), ("knee", "UpperLeg", "LowerLeg")): out[nm + "s from to deg"] = [(a[0], round(float(q.min()), 1), round(float(q.max()), 1)) for a, _ in c.SIDES for q in [bend(R, a + u, a + l)]]
    # wrists: swing without the twist of the forearm
    for a, _ in c.SIDES:
        y0 = F[IDX[a + "LowerArm"]][:, 1]; h = F[IDX[a + "Hand"]][:, 1]; Q = L[:, IDX[a + "Hand"]]; tw = b.twist(Q, y0); S = Q @ c.exp(-y0 * tw[:, None]); out[a + " wrist bend, twist deg"] = (round(np.degrees(np.linalg.norm(c.log(S), axis=1)).max(), 1), np.degrees(tw).round(0).min(), np.degrees(tw).round(0).max())
    fol = (d["folio_R"].astype(float), d["folio_P"].astype(float)) if "folio_P" in d.files else None; B = boxes(R, P, fol); rep = []
    sleeve = np.nonzero(np.isin(W.argmax(1), [IDX[k] for k in NAMES if k.startswith("LeftLowerArm")]))[0][::5]
    for nm, ix, use in (("right hand and forearm", pick(lambda p: p == "arm", 7), ("folio", "book", "cover+1", "cover-1", "skirt", "trunk and coat", "leg")), ("left hand", pick(lambda p: p == "lhand", 7), ("cover+1", "cover-1", "skirt", "folio", "book", "trunk and coat", "leg")), ("left forearm", sleeve, ("cover+1", "trunk", "leg"))):
        q = skin(ix, R, P); far = np.abs(V[ix][:, 0]) > (0 if ix is sleeve else .33)  # the upper arm may lie against the trunk, but no part of an arm may be in a leg
        for bx in use:
            e = B[bx](q if bx == "leg" else q[:, far]).max(1)
            if e.max() > 0: rep.append("%s in %s %.0f mm at %d" % (nm, bx, e.max() * 1000, e.argmax()))
    out["touching"] = rep or "nothing"
    if loop:
        a, z_, m1 = c.ang(R[0], R[-1]).max(), 0, c.ang(R[1:], R[:-1]).max(); out["loop: last to first, largest step inside (deg)"] = (round(float(a), 1), round(float(m1), 1)); out["loop: hips gap mm"] = round(float(np.linalg.norm(d["hips"][0] - d["hips"][-1])) * 1000, 1)
    else: out["first frame against idle (deg, mm)"] = against_idle(R[0], P[0]); out["last frame against idle (deg, mm)"] = against_idle(R[-1], P[-1])
    if verbose:
        print("== %s: %d frames, %.2f s, events %s" % (clip, n, n / float(d["fps"]), d["events"]))
        for k, v in out.items(): print("   %-46s %s" % (k, v))
    return out


def against_idle(R, P):
    f = c.ANIM + "/idle.npz"
    if not os.path.exists(f): return None
    d = np.load(f, allow_pickle=True); Q = d["R"][0].astype(float); a = c.ang(R[[IDX[str(n)] for n in d["bones"]]], Q); Pi = c.fk(d["R"][:1].astype(float), d["hips"][:1].astype(float))[0]; k = a.argmax(); return "%s %.1f" % (d["bones"][k], a[k]), round(float(np.linalg.norm(P - Pi, axis=1).max()) * 1000, 1)


if __name__ == "__main__":
    for k in sys.argv[1:] or ["idle", "idle_restless", "walk", "run", "roll", "cast", "strike"]:
        if os.path.exists("%s/%s.npz" % (c.ANIM, k)): run(k)
