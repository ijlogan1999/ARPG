"""Rotations, the hero's skeleton, forward and inverse kinematics, curves and springs. Plain numpy, everything works on whole clips (first axis = frames).

R is always the world rotation of a bone against its rest pose, so the bone's frame in the world is R @ rest frame.
Blender axes: she faces -Y, Z up, her left is +X, metres. Bone frames: Y along the bone, X the hinge; turning about +X bends elbows,
closes fingers and lifts the thigh forward, about -X it bends the knee.
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
WORK = os.path.join(REPO, "hero", "work").replace("\\", "/")
ANIM = WORK + "/anim"
FPS = 30
X, Y, Z = np.eye(3)
SIDES = (("Left", 1), ("Right", -1))
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")

_S = json.load(open(WORK + "/rig/skeleton.json"))
NAMES = [b["name"] for b in _S]
IDX = {n: i for i, n in enumerate(NAMES)}
PARENT = [IDX[b["parent"]] if b["parent"] else -1 for b in _S]
J = np.array([b["head"] for b in _S], float)
TAIL = np.array([b["tail"] for b in _S], float)
F = np.array([b["frame"] for b in _S], float)
ORDER = sorted(range(len(NAMES)), key=lambda i: (lambda f: f(f, i))(lambda f, k: 0 if PARENT[k] < 0 else 1 + f(f, PARENT[k])))
j = lambda n: J[IDX[n]]
LEN = {n: float(np.linalg.norm(TAIL[i] - J[i])) for n, i in IDX.items()}
FOLIO = np.array([.226, 0, .868])  # middle of the finished book in the rest pose, the same number the exporter of the stage uses
BOOK_R = np.array([[-.3401, -.1045, -.9345], [-.9225, -.1556, .3532], [-.1823, .9823, -.0435]])  # how it hangs: columns forward, up, toward her


# rotations
def unit(v, axis=-1): return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-9)


def exp(v):
    """rotation vectors (..., 3) in radians to matrices"""
    v = np.asarray(v, float); t = np.linalg.norm(v, axis=-1); a = v / np.maximum(t, 1e-12)[..., None]; c, s = np.cos(t), np.sin(t); x, y, z = a[..., 0], a[..., 1], a[..., 2]; C = 1 - c
    return np.stack([np.stack([c + x * x * C, x * y * C - z * s, x * z * C + y * s], -1), np.stack([y * x * C + z * s, c + y * y * C, y * z * C - x * s], -1), np.stack([z * x * C - y * s, z * y * C + x * s, c + z * z * C], -1)], -2)


def quat(R):
    """matrices to quaternions w x y z, sign continuous along the first axis"""
    R = np.asarray(R, float); m = R.reshape(-1, 3, 3); q = np.empty((len(m), 4)); T = np.stack([1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2]], 1); k = T.argmax(1)
    A = np.empty((len(m), 4, 4)); a, b, c = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]; d, e, f = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    A[:, 0] = np.stack([T[:, 0], a, b, c], 1); A[:, 1] = np.stack([a, T[:, 1], d, e], 1); A[:, 2] = np.stack([b, d, T[:, 2], f], 1); A[:, 3] = np.stack([c, e, f, T[:, 3]], 1)
    q = unit(A[np.arange(len(m)), k]).reshape(R.shape[:-2] + (4,))
    if q.ndim > 1:
        s = np.sign((q[1:] * q[:-1]).sum(-1)); s[s == 0] = 1; q[1:] *= np.cumprod(s, 0)[..., None]
    return q


def mat(q):
    q = unit(np.asarray(q, float)); w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def log(R):
    """matrices to rotation vectors in radians, angle 0 to pi"""
    R = np.asarray(R, float); q = quat(R[None])[0] if R.ndim == 2 else quat(R); s = np.where(q[..., :1] < 0, -1.0, 1.0); q = q * s; n = np.linalg.norm(q[..., 1:], axis=-1, keepdims=True)
    return q[..., 1:] * np.where(n < 1e-8, 2.0, 2 * np.arctan2(n, q[..., :1]) / np.maximum(n, 1e-12))


def rot(axis, deg): return exp(np.asarray(axis, float) * np.radians(np.asarray(deg, float))[..., None])
def ang(A, B): return np.degrees(np.arccos(np.clip((np.einsum("...ij,...ij->...", A, B) - 1) / 2, -1, 1)))
def mix(A, B, w): return A @ exp(log(np.swapaxes(A, -1, -2) @ B) * np.asarray(w)[..., None])
def T_(R): return np.swapaxes(R, -1, -2)
def ap(R, v): return np.einsum("...ij,...j->...i", R, v)


def frame(y, x):
    """frame with Y along y and X as near to x as possible"""
    y = unit(y); x = unit(x - y * (x * y).sum(-1, keepdims=True)); return np.stack([x, y, np.cross(x, y)], -1)


def to_quat_curve(R, fn):
    """run a filter over the quaternions of a rotation curve"""
    return mat(fn(quat(R)))


# curves
def hermite_curve(k, v, s, t):
    """cubic through the keys k, v with slopes s"""
    t = np.asarray(t, float); i = np.clip(np.searchsorted(k, t, "right") - 1, 0, len(k) - 2); h = k[i + 1] - k[i]; e = (-1,) + (1,) * (v.ndim - 1); u, h = ((t - k[i]) / h).reshape(e), h.reshape(e)
    return (1 + 2 * u) * (1 - u) ** 2 * v[i] + u * (1 - u) ** 2 * h * s[i] + u * u * (3 - 2 * u) * v[i + 1] + u * u * (u - 1) * h * s[i + 1]


def firm(k, v):
    """monotone cubic (Fritsch and Carlson): never leaves the range of two neighbouring keys"""
    k, v = np.asarray(k, float), np.asarray(v, float); h = np.diff(k).reshape((-1,) + (1,) * (v.ndim - 1)); d = np.diff(v, axis=0) / h; s = np.zeros_like(v)
    if len(k) == 2: s[:] = d[0]
    else:
        a, b = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = d[:-1] * d[1:] > 0
        with np.errstate(divide="ignore", invalid="ignore"): s[1:-1] = np.where(ok, (a + b) / (a / d[:-1] + b / d[1:]), 0)
        for i, (h0, h1, d0, d1) in ((0, (h[0], h[1], d[0], d[1])), (-1, (h[-1], h[-2], d[-1], d[-2]))): e = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1); e = np.where(e * d0 <= 0, 0, e); s[i] = np.where((d0 * d1 <= 0) & (np.abs(e) > 3 * np.abs(d0)), 3 * d0, e)
    return lambda t: hermite_curve(k, v, s, t)


def soft(k, v, loop=False):
    """cubic spline without a jump in the bend; stands still at both ends, or runs on when loop"""
    k, v = np.asarray(k, float), np.asarray(v, float); n = len(k); h = np.diff(k); q = v.reshape(n, -1); d = np.diff(q, axis=0) / h[:, None]; A, r = np.eye(n), np.zeros_like(q)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i], 2 * (h[i] + h[i - 1]), h[i - 1]; r[i] = 3 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    if loop: A[0] = 0; A[0, 0], A[0, 1], A[0, n - 2] = 2 * (h[0] + h[-1]), h[-1], h[0]; r[0] = 3 * (h[-1] * d[0] + h[0] * d[-1]); A[-1, 0] = -1
    s = np.linalg.solve(A, r).reshape(v.shape); return lambda t: hermite_curve(k, v, s, t)


def curve(t, keys, kind="soft", loop=None):
    """keys [(time, value or vector)], soft: cubic (C2, for arcs), firm: no overshoot between keys (for angles that must stop), loop = period"""
    k = np.array([a[0] for a in keys], float); v = np.array([np.asarray(a[1], float) for a in keys])
    if loop:
        if abs(k[-1] - k[0] - loop) > 1e-6: k, v = np.append(k, k[0] + loop), np.concatenate([v, v[:1]])
        t = (np.asarray(t) - k[0]) % loop + k[0]
        if kind == "soft": return soft(k, v, True)(t)
        k3 = np.concatenate([k[:-1] - loop, k, k[1:] + loop]); v3 = np.concatenate([v[:-1], v, v[1:]]); return firm(k3, v3)(t)
    t = np.clip(t, k[0], k[-1])
    return (soft(k, v) if kind == "soft" and len(k) > 2 else firm(k, v))(t) if len(k) > 1 else np.repeat(v[:1], len(t), 0)


def rcurve(t, keys, kind="soft", loop=None):
    """keys [(time, matrix)], cubic through the quaternions"""
    q = quat(np.stack([k[1] for k in keys])); return mat(curve(t, list(zip([k[0] for k in keys], q)), kind, loop))


def ease(x, a=0.0, b=1.0):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def smooth(x, s, loop=False):
    """gaussian over frames, s in frames"""
    x = np.asarray(x, float)
    if s <= 0: return x
    n = len(x); r = int(4 * s + .5); w = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); w /= w.sum(); i = np.arange(n); out = np.zeros_like(x)
    for q, a in zip(range(-r, r + 1), w): out += a * x[(i + q) % n if loop else np.clip(i + q, 0, n - 1)]
    return out


def widest(x, r, loop=False):
    """highest value within r frames"""
    i = np.arange(len(x)); return np.max([x[(i + q) % len(x) if loop else np.clip(i + q, 0, len(x) - 1)] for q in range(-r, r + 1)], 0)


def smooth_rot(R, s, loop=False):
    if loop:
        q = quat(np.concatenate([R, R, R])); return mat(smooth(q, s))[len(R):2 * len(R)]
    return mat(smooth(quat(R), s))


def spring(x, hz, damp=.7, dt=1 / FPS, loop=False, sub=8):
    """the value that hangs on x by a spring: follows late, overshoots a little when damp < 1"""
    x = np.asarray(x, float); n = len(x); w = 2 * np.pi * hz; src = np.concatenate([x] * 4) if loop else x; y, v, out, h = src[0].copy(), np.zeros_like(src[0]), np.empty_like(src), dt / sub
    for i in range(len(src)):
        a, b = src[max(i - 1, 0)], src[i]
        for k in range(sub):
            g = a + (b - a) * (k + 1) / sub; v = v + h * (w * w * (g - y) - 2 * damp * w * v); y = y + h * v
        out[i] = y
    return out[3 * n:] if loop else out


def noise(n, hz, seed, dt=1 / FPS, loop=False, dims=1):
    """slow random curve, about 1 at its peaks; loops when asked to"""
    r = np.random.default_rng(seed); T = n * dt; t = np.arange(n) * dt; out = np.zeros((n, dims)); m = max(int(round(hz * T)), 1)
    for k in range(1, 2 * m + 1):
        a = np.exp(-((k - m) / (.55 * m + .3)) ** 2); out += a * r.normal(size=(1, dims)) * np.cos(2 * np.pi * k * t / T * (1 if loop else .93))[:, None] + a * r.normal(size=(1, dims)) * np.sin(2 * np.pi * k * t / T * (1 if loop else .93))[:, None]
    return out / np.maximum(np.abs(out).max(0), 1e-9)


# skeleton
def world(L, n=None):
    """local rotations {bone: (frames, 3, 3)} on top of the parent's motion, rest axes of the world -> R (frames, bones, 3, 3)"""
    n = n or len(next(iter(L.values()))); R = np.empty((n, len(NAMES), 3, 3))
    for i in ORDER:
        p = PARENT[i]; R[:, i] = np.eye(3) if p < 0 else R[:, p]
        if NAMES[i] in L: R[:, i] = R[:, i] @ L[NAMES[i]]
    return R


def fk(R, hips):
    P = np.empty(R.shape[:2] + (3,)); h = IDX["Hips"]
    for i in ORDER:
        p = PARENT[i]
        P[:, i] = hips if i == h else (np.zeros(3) if p < 0 else P[:, p] + ap(R[:, p], J[i] - J[p]))
    return P


def local(R):
    """world -> local against the parent"""
    L = np.empty_like(R)
    for i in range(len(NAMES)): L[:, i] = R[:, i] if PARENT[i] < 0 else T_(R[:, PARENT[i]]) @ R[:, i]
    return L


def two_bone(A, a, b, C, pole, soft=.985):
    """knee or elbow and end point of chains from A (n, 3) with lengths a, b to C (n, 3), bending toward pole. Reaches softly: no snap when stretched."""
    v = C - A; d = np.linalg.norm(v, axis=-1, keepdims=True); u = v / np.maximum(d, 1e-9); L = a + b; s = L * soft; m = L * (1 - soft) * .98
    d2 = np.where(d > s, s + m * (1 - np.exp(-(d - s) / m)), d); d2 = np.maximum(d2, abs(a - b) * 1.02)
    x = (a * a - b * b + d2 * d2) / (2 * d2); h = np.sqrt(np.maximum(a * a - x * x, 0)); w = unit(pole - u * (pole * u).sum(-1, keepdims=True))
    return A + u * x + w * h, A + u * d2


def limb(A, K, E, up, lo, pole, sign):
    """rotations of the two bones when their joints are at A, K, E. sign +1: hinge = cross(upper, lower) (arms), -1: legs"""
    a, b = unit(K - A), unit(E - K); n = np.cross(a, b); m = np.linalg.norm(n, axis=-1, keepdims=True); alt = unit(np.cross(unit(E - A), unit(pole))) * (-1)  # pole side: the middle joint lies toward pole
    n = n / np.maximum(m, 1e-9); s = np.sign((n * alt).sum(-1, keepdims=True)); s[s == 0] = 1; w = np.clip(m / .08, 0, 1); h = unit(n * s * w + alt * (1 - w)) * sign
    return frame(a, h) @ F[IDX[up]].T, frame(b, h) @ F[IDX[lo]].T
