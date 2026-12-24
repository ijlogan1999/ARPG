"""What the exporter works out by itself for the head: where the eyeballs sit, and two shapes that close the lids. Plain numpy."""
import os
import numpy as np
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def eyeballs(zones):
    """Centre and radius of both eyes: dict(L=(c, r), R=(c, r)). From eye_L, eye_R of Body_Eyes_LOD0.npz (x, y, z, r) or fitted to its material *_Eye; empty without that file."""
    f = os.path.join(zones, "Body_Eyes_LOD0.npz"); out = {}
    if not os.path.exists(f): return out
    D = np.load(f)
    if "eye_L" in D.files: return {k: (D["eye_" + k][:3].astype(float), float(D["eye_" + k][3])) for k in "LR"}
    m = [i for i, n in enumerate(D["mats"]) if str(n).endswith("_Eye")] or [0]; P = D["V"][np.unique(D["F"][np.isin(D["mat"], m)])].astype(float)
    for k, s in (("L", 1), ("R", -1)):
        p = P[P[:, 0] * s > 0]; x = np.linalg.lstsq(np.column_stack([2 * p, np.ones(len(p))]), (p * p).sum(1), rcond=None)[0]; out[k] = (x[:3], float(np.sqrt(x[3] + x[:3] @ x[:3])))
    return out


def lids(V, c, r):
    """Edges of both lids as angles above the look ahead, for places from one corner of the eye to the other: (a, low, high)."""
    q = V - c; d = np.linalg.norm(q, axis=1); m = (q[:, 1] < .002) & (d < r + .0042); e = np.degrees(np.arctan2(q[m, 2], -q[m, 1])); x = q[m, 0]; R = {}
    for way in (1, -1):
        mid = 3.0
        for a in np.arange(0, 1.45 * r, .0008) * way:
            o = np.sort(e[np.abs(x - a) < .0016]); k = np.searchsorted(o, mid)
            if k == 0 or k == len(o) or o[k] - o[k - 1] < 7: break
            R[round(float(a), 5)] = (o[k - 1], o[k]); mid = .5 * mid + .25 * (o[k - 1] + o[k])
    a = np.array(sorted(R)); L = np.array([R[k] for k in sorted(R)]); assert len(a) > 8, "no opening between the lids found"
    soft = lambda y: np.convolve(np.pad(y, 2, mode="edge"), [.1, .2, .4, .2, .1], "valid"); return a, soft(L[:, 0]), soft(L[:, 1])


def spread(V, F, S, keep, turns=80):
    """Lets offsets run out softly over the skin, so that folds and bags move as a whole: every point takes the mean of its neighbours, held to its own offset by keep."""
    _, one, back = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True); back = back.reshape(-1); f = back[F]; e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); i, j = np.concatenate([e, e[:, ::-1]]).T; n = len(one)
    count = np.maximum(np.bincount(i, minlength=n), 1)[:, None]; S0 = S[one].astype(float); k = keep[one][:, None]; T = S0
    for _ in range(turns): T = k * S0 + (1 - k) * np.stack([np.bincount(i, T[j, a], n) for a in range(3)], 1) / count
    return T[back]


def blink(V, c, r, F=None, clear=.0016):
    """Offsets that close one eye: the upper lid comes down nearly all the way and a little over the lower one, both slide on the ball."""
    V = V.astype(float); a, lo, hi = lids(V, c, r); q = V - c; d = np.linalg.norm(q, axis=1); e = np.degrees(np.arctan2(q[:, 2], -q[:, 1])); x = np.clip(q[:, 0], a[0], a[-1]); l, h = np.interp(x, a, lo), np.interp(x, a, hi); shut = l + .24 * (h - l)
    side = 1 - step(0, .0035, np.maximum(a[0] - q[:, 0], q[:, 0] - a[-1])); near = (1 - step(r + .0045, r + .0135, d)) * (q[:, 1] < .004) * side; up = e > (l + h) / 2
    w = np.where(up, 1 - step(0, 42, e - h), 1 - step(0, 30, l - e)) * near; turn = np.radians(np.where(up, shut - 5 - h, shut - l) * w); ry, rz = q[:, 1], q[:, 2]; s, k = np.sin(-turn), np.cos(turn); P = np.stack([q[:, 0], ry * k - rz * s, ry * s + rz * k], 1)
    edge = np.interp(x, a, [min(d[(np.abs(q[:, 0] - g) < .002) & (np.abs(e - f) < 6)].min(initial=r + clear) for f in (n, o)) for g, n, o in zip(a, lo, hi)]); out = np.clip(r + clear - edge, 0, .0025) * w; P *= (1 + out / np.maximum(d, 1e-6))[:, None]
    if F is not None:
        rim = (1 - step(5, 11, np.where(up, np.abs(e - h), np.abs(l - e)))) * (1 - step(r + .003, r + .006, d)) * (side > .5) * (q[:, 1] < .004); lid = up & (rim < .5) & (e < h + 34) & (d < r + .0075) & (side > .5) & (q[:, 1] < 0)
        S = spread(V, F, P - q, np.maximum(rim, np.where(lid, .30, .03))); P = q + S; far = np.linalg.norm(P, axis=1); on = (rim > 0) | lid; P[on] *= np.maximum(1, (r + clear) / far[on])[:, None]   # nothing of a lid sinks into the ball
    return (P - q).astype(np.float32)


if __name__ == "__main__":
    import sys
    Z = sys.argv[1]; D = np.load(os.path.join(Z, "Body_Head_LOD0.npz"))
    for k, (c, r) in eyeballs(Z).items(): a, lo, hi = lids(D["V"], c, r); S = blink(D["V"], c, r, D["F"]); n = np.linalg.norm(S, axis=1); print(k, "centre", c.round(4), "radius %.4f" % r, "opening %.1f mm wide, from %.0f to %.0f degrees in the middle" % ((a[-1] - a[0]) * 1e3, np.interp(0, a, lo), np.interp(0, a, hi)), "moves %d points by up to %.1f mm" % ((n > 1e-4).sum(), n.max() * 1e3))
