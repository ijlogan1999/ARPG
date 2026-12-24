"""Walk and run: one stride of motion capture, made even, put on her legs with planted feet, travel at constant speed."""
import numpy as np
import core as c, body as b, source
from core import IDX, J, X, Y, Z, ap, T_, unit


def hermite(u, p0, v0, p1, v1):
    u = u[:, None]; return (1 + 2 * u) * (1 - u) ** 2 * p0 + u * (1 - u) ** 2 * v0 + u * u * (3 - 2 * u) * p1 + u * u * (u - 1) * v1


def even(x, m, sign, keep):
    """x (m, k) over a stride; the second half should repeat the first one with `sign` per column (left and right swapped). keep: how much of the difference stays"""
    y = np.roll(x, -(m // 2), 0) * sign; s = (x + y) / 2; return s + (x - s) * keep


class Stride:
    """curves over one stride, phase 0 = left strike; m samples"""
    def __init__(s, name, i0, i1, r0, m, keep=.3, kind="cmu", harm=5, foot_harm=9, **kw):
        t = source.Take(name, kind, **kw); w = [(0, 0), ((r0 - i0) / (i1 - i0), .5), (1, 1)]; per = lambda x, h: source.fourier(source.period(x, i0, i1, 240, w), m, h); s.t, s.m = t, m
        q = lambda R: np.unwrap(np.radians(b.angles(R)), axis=0) * 180 / np.pi; travel = t.hips[i1] - t.hips[i0]; s.stride, s.time = -travel[1], (i1 - i0) / t.fps
        H = per(t.hips, harm); H = H - H.mean(0); s.hips = even(H, m, [-1, 1, 1], keep); sg = [-1, 1, -1]
        s.hipsA = even(per(q(t.hipsR), harm), m, sg, keep); s.chest = even(per(q(t.chest), harm), m, sg, keep); s.head = even(per(q(t.headR), harm), m, sg, keep)
        rel = {a: per(np.concatenate([(t.leg[a]["ankle"] - t.hips)[:, :2], t.leg[a]["ankle"][:, 2:]], 1), foot_harm) for a, _ in c.SIDES}; pit = {a: per(t.leg[a]["pitch"][:, None], foot_harm) for a, _ in c.SIDES}; half = m // 2
        # both feet as seen from their own strike, the right one mirrored
        L, R = rel["Left"], np.roll(rel["Right"], -half, 0) * [-1, 1, 1]; low = lambda q: q + Z * (J[IDX["LeftFoot"]][2] - np.median(q[int(.14 * m):int(.30 * m), 2])); L, R = low(L), low(R); M = (L + R) / 2; s.rel = {"Left": M + (L - M) * keep, "Right": (M + (R - M) * keep) * [-1, 1, 1]}
        flat = lambda p: np.median(p[int(.14 * m):int(.30 * m)]); pl, pr = pit["Left"][:, 0], np.roll(pit["Right"][:, 0], -half); pl, pr = pl - flat(pl), pr - flat(pr); M = (pl + pr) / 2; s.pitch = {"Left": M + (pl - M) * keep, "Right": M + (pr - M) * keep}


def feet(B, S, stride, on, off, hips_y, line, out, yaw, pitch, lift=1.0, flat=(.10, .36), clear=.018, carry=0.):
    """Feet of a stride. on, off: phases of ground contact after the strike; line: distance of the ankles from the middle; out: how far the swinging foot
    goes round; pitch: keys (phase after the strike, degrees), + toes up; clear: how high the sole passes over the ground;
    carry: how much higher the foot is carried while it passes the other one.
    Returns contacts (n, 4): left heel, left ball, right heel, right ball."""
    m = S.m; B.swing = {}; con = np.zeros((m, 4), bool); ph = np.arange(m) / m; dur, L = off - on, 1 - off + on; e = .5 / m
    for k, (a, sx) in enumerate(c.SIDES):
        lag = 0 if a == "Left" else .5; psi = (ph - lag - on) % 1; r = S.rel[a] * [1, stride / S.stride, 1]; keys = pitch[a] if isinstance(pitch, dict) else pitch; pit = lambda q: c.curve((q + on) % 1, keys, "firm", 1.0); mid = (ph > flat[0]) & (ph < flat[1]); hy = np.interp((ph + lag) % 1, np.append(ph, 1), np.append(hips_y, hips_y[0]))
        y0 = np.mean((r[:, 1] + hy - stride * ph)[mid]); at = lambda q, z: np.interp((q + on) % 1, np.append(ph, 1), np.append(z, z[0])); ground = lambda q: np.stack([np.full(len(q), sx * line), y0 + stride * (q + on)], 1); plant = lambda q: b.foot_flat(a, ground(q), yaw * -sx, pit(q))
        path = lambda q: np.stack([0 * q, at(q, r[:, 1] + hy), J[IDX["LeftFoot"]][2] + (at(q, r[:, 2]) - J[IDX["LeftFoot"]][2]) * lift], 1)
        # swing: the captured path, moved so that it leaves and meets the planted foot without a jump in place or speed
        q0, q1 = np.array([dur]), np.array([0.0]); u = np.clip((psi - dur) / L, 0, 1); d0, d1 = plant(q0)[0] - path(q0), plant(q1)[0] - path(q1); v = lambda f, q: (f(q + e) - f(q - e)) / (2 * e) * L; foot = lambda q: plant(q)[0]; v0, v1 = np.clip(v(foot, q0) - v(path, q0), -.45, .45), np.clip(v(foot, q1) - v(path, q1), -.45, .45)
        sw = path(psi) + hermite(u, d0, v0, d1, v1); bump = np.sin(np.pi * u) ** 2; sw[:, 0] += sx * out * bump; sw[:, 2] += carry * c.curve(u, [(0, 0), (.30, 0), (.64, 1), (.78, .90), (.91, .42), (1, 0)], "firm"); A, R, toe = plant(psi); stand = psi <= dur + 1e-9; T = np.where(stand[:, None], A, sw); lat = b.foot_axis(a); t0 = b.foot_flat(a, ground(q0), 0, pit(q0))[2][0]
        R = np.where(stand[:, None, None], R, c.rot(Z, np.full(m, yaw * -sx)) @ c.rot(lat, pit(psi))); toe = np.where(stand, toe, t0 * (1 - ease_(u / .40)))
        low = b.sole_low(a, T, R, toe)
        # keep the sole off the ground on its way
        need = np.where(stand, 0, np.maximum(clear * np.minimum(bump * 2.2, 1) - low, 0)); order = np.argsort(psi); nd = need[order]; from_ = nd.max(); nd = np.maximum(c.smooth(nd, m * .035), nd * 0); T[order, 2] += np.where(stand[order], 0, nd * np.minimum(bump[order] * 6, 1)); T[order, 2] += 0
        B.foot[a] = dict(to=T, R=R, toe=toe, soft=.997); B.swing[a] = u; pt = pit(psi); con[:, 2 * k] = stand & (pt >= -.3); con[:, 2 * k + 1] = stand & (pt <= .3); B.low = getattr(B, "low", []) + [round(float(from_), 4)]
    return con


def ease_(x): return c.ease(x)


def reach_limit(B, con, r=.985, loop=True, trail=None):
    """swinging legs: the ankle comes no further from the hip than this, so that the knee never snaps straight before the strike;
    trail: the same as keys over the swing (0 = the toe leaves), so that the knee begins to bend in time"""
    L = c.LEN["LeftUpperLeg"] + c.LEN["LeftLowerLeg"]
    for k, (a, _) in enumerate(c.SIDES):
        on = con[:, 2 * k] | con[:, 2 * k + 1]; h = B.hips + ap(B.hipsR, J[IDX[a + "UpperLeg"]] - J[IDX["Hips"]]); v = B.foot[a]["to"] - h; d = np.linalg.norm(v, axis=1); q = r if trail is None else c.curve(B.swing[a], trail, "firm"); e = np.where(on, 0, np.maximum(d - q * L, 0)); B.foot[a]["to"] = B.foot[a]["to"] - (v / d[:, None]) * np.where(on, 0, c.smooth(e, 1.5, loop))[:, None]


def sink(B, con, r=.988, w=5, loop=True):
    """lower the hips just enough that no planted leg is stretched"""
    lim = np.full(B.n, 9.0); L = c.LEN["LeftUpperLeg"] + c.LEN["LeftLowerLeg"]
    for k, (a, _) in enumerate(c.SIDES):
        o = ap(B.hipsR, J[IDX[a + "UpperLeg"]] - J[IDX["Hips"]]); h = B.hips + o; d = B.foot[a]["to"] - h; xy = (d[:, :2] ** 2).sum(1); z = B.foot[a]["to"][:, 2] + np.sqrt(np.maximum((r * L) ** 2 - xy, .05)) - o[:, 2]; on = con[:, 2 * k] | con[:, 2 * k + 1]; lim = np.where(on, np.minimum(lim, z), lim)
    e = np.maximum(B.hips[:, 2] - lim, 0); from_ = e.copy()
    e = c.smooth(c.widest(e, w, loop), w * .55, loop); B.hips = B.hips - e[:, None] * Z; return from_.max()


def steps(side, t, path, turn, plan, clear=.0):
    """Feet of a one-shot. path (n, 3), turn (n, 3, 3): free movement of the ankle and the shoe; plan: [dict(t0, t1, xy, yaw, pitch keys, step)] where the foot stands;
    step = height of a plain step that leads to this place instead of the free movement. In between the free movement is moved so that it leaves and meets the planted foot without a jump. Returns the foot control and the contacts (n, 2)."""
    n = len(t); dt = t[1] - t[0]; A, R, toe, con = path.copy(), turn.copy(), np.zeros(n), np.zeros((n, 2), bool); pl = []
    for q in plan:
        pit = c.curve(t, q["pitch"], "firm"); pl.append(b.foot_flat(side, q["xy"], q["yaw"], pit)); m = (np.arange(n) >= round(q["t0"] / dt)) & (np.arange(n) <= round(q["t1"] / dt)); A[m], R[m], toe[m] = [w[m] for w in pl[-1]]; con[m, 0] = pit[m] >= -.3; con[m, 1] = pit[m] <= .3
    for k in range(len(plan) + 1):
        i0 = int(round(plan[k - 1]["t1"] / dt)) if k else None; i1 = int(round(plan[k]["t0"] / dt)) if k < len(plan) else None
        if (i1 is not None and i1 <= 0) or (i0 is not None and i0 >= n - 1): continue
        a = slice(0 if i0 is None else i0 + 1, n if i1 is None else i1); i0, i1, p0, p1 = (i0, i1, pl[k - 1], pl[k]) if i0 is not None and i1 is not None else ((i1, i1, pl[k], pl[k]) if i0 is None else (i0, i0, pl[k - 1], pl[k - 1])); idx = np.arange(n)[a]; u = np.clip((idx - i0) / max(i1 - i0, 1), 0, 1); L = max(i1 - i0, 1)
        d0, d1 = p0[0][i0] - path[i0], p1[0][i1] - path[i1]; w0, w1 = 1 - c.ease(u, 0, .5), c.ease(u, .5, 1)
        if i0 == i1: w0, w1 = w0 * 0, w1 * 0 + 1
        if k < len(plan) and k and plan[k].get("step"):
            e = c.ease(u, 0, .96)[:, None]; A[a] = p0[0][i0] * (1 - e) + p1[0][i1] * e + Z * (plan[k]["step"] * np.sin(np.pi * np.clip(u, 0, 1)) ** 1.3)[:, None]; r = c.log(p0[1][i0].T @ p1[1][i1]); R[a] = p0[1][i0] @ c.exp(r * c.ease(u, .02, .9)[:, None]); toe[a] = p0[2][i0] * (1 - c.ease(u, 0, .6)) + p1[2][i1] * c.ease(u, .6, 1); continue
        A[a] = path[a] + w0[:, None] * d0 + w1[:, None] * d1; r0, r1 = c.log(p0[1][i0] @ turn[i0].T), c.log(p1[1][i1] @ turn[i1].T); R[a] = c.exp(r0 * w0[:, None] + r1 * w1[:, None]) @ turn[a]; toe[a] = p0[2][i0] * (1 - c.ease(u, 0, .45)) + p1[2][i1] * c.ease(u, .6, 1)
    return dict(to=A, R=R, toe=toe, soft=.997), con


def knees_up(B, zmin=.07, s=3.0):
    """turns a bent leg about the line from hip to ankle until the knee is not in the ground any more; returns what is still missing in height"""
    miss = np.zeros(B.n)
    for a, _ in c.SIDES:
        A, K, E = [B.P[:, IDX[a + k]] for k in ("UpperLeg", "LowerLeg", "Foot")]; u = unit(E - A); M = A + u * ((K - A) * u).sum(1)[:, None]; r = np.linalg.norm(K - M, axis=1); e1 = unit(K - M); e2 = np.cross(u, e1); f0 = np.arctan2(e2[:, 2], e1[:, 2]); h = r * np.hypot(e1[:, 2], e2[:, 2])
        q = (zmin - M[:, 2]) / np.maximum(h, 1e-6); w = np.arccos(np.clip(q, -1, 1)); f = np.where(np.abs(f0) <= w, 0, f0 - np.sign(f0) * w) * (r > .02); f = c.smooth(f, s); B.foot[a]["pole"] = np.cos(f)[:, None] * e1 + np.sin(f)[:, None] * e2; miss = np.maximum(miss, zmin - (M[:, 2] + h))
    return np.maximum(miss, 0)
