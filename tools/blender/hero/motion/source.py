"""Motion capture carried over to the hero: directions of the limbs, not copied angles; travel along -Y; metres of the hero's legs."""
import csv, os
import numpy as np
import core as c, bvh
from core import IDX, J, X, Y, Z, unit, ap, T_
from body import angles, foot_axis

MOCAP = os.environ.get("HERO_MOCAP", c.ANIM + "/mocap")  # cmu/<subject>_<trial>.bvh and style100/<Style>_<ID FW FR>.bvh, see README.md
MAP = {"cmu": dict(spine=("LowerBack", "Spine", "Spine1"), neck="Neck1", head="Head", leg=("UpLeg", "Leg", "Foot", "ToeBase"), arm=("Shoulder", "Arm", "ForeArm", "Hand")),
       "style100": dict(spine=("Chest", "Chest2", "Chest4"), neck="Neck", head="Head", leg=("Hip", "Knee", "Ankle", "Toe"), arm=("Collar", "Shoulder", "Elbow", "Wrist"))}


class Take:
    """hips (n, 3) scaled to her legs; hipsR, chest, head (n, 3, 3); per side: ankle (against the hips joint), knee, pitch, yaw, toe; arm directions"""
    def __init__(s, name, kind="cmu", a=0, b=None, mirror=False, turn=None):
        k = bvh.read("%s/%s/%s.bvh" % (MOCAP, kind, name), kind); k = k.cut(a, b if b else len(k.P)); m = MAP[kind]; s.fps = k.fps; P, R = k.P, k.R
        if mirror:  # her left becomes the actor's right
            q = np.diag([-1., 1, 1]); P = P @ q; R = q @ R @ q; sw = lambda n: n.replace("Left", "#").replace("Right", "Left").replace("#", "Right"); o = [k.names.index(sw(n)) for n in k.names]; P, R = P[:, o], R[:, o]
        h = P[:, 0]; d = h[-1] - h[0] if turn is None else np.array([np.sin(np.radians(turn)), -np.cos(np.radians(turn)), 0]); t = np.arctan2(d[0], -d[1]); q = c.rot(Z, -np.degrees(t)); P, R = P @ q.T, q @ R; s.P, s.Rs, s.names, s.k = P, R, k.names, k
        p = lambda n: P[:, k.names.index(n)]; r = lambda n: R[:, k.names.index(n)]; s.p, s.r = p, r; s.n = len(P)
        up, lo, fo, to = m["leg"]; leg = np.mean([np.linalg.norm(p(a + up) - p(a + lo), axis=1).mean() + np.linalg.norm(p(a + lo) - p(a + fo), axis=1).mean() for a, _ in c.SIDES]); s.scale = (c.LEN["LeftUpperLeg"] + c.LEN["LeftLowerLeg"]) / leg
        s.hipsR, s.chest, s.headR = r("Hips"), r(m["spine"][2]), r(m["head"]); s.mid = (p("Left" + up) + p("Right" + up)) / 2; s.hips = s.mid * s.scale; s.leg, s.arm = {}, {}
        for a, sx in c.SIDES:
            A, K, E, T = p(a + up), p(a + lo), p(a + fo), p(a + to); f = unit(T - E); q = {}
            q["thigh"], q["shin"], q["foot"] = unit(K - A), unit(E - K), f; q["pitch"] = np.degrees(np.arcsin(f[:, 2])); q["yaw"] = np.degrees(np.arctan2(f[:, 0], -f[:, 1])); q["toe"] = T * s.scale
            q["ankle"] = E * s.scale; q["rel"] = (E - A) * s.scale; q["knee"] = unit(K - (A + E) / 2 + 1e-6); s.leg[a] = q
            co, sh, el, wr = m["arm"]; s.arm[a] = dict(up=unit(p(a + el) - p(a + sh)), lo=unit(p(a + wr) - p(a + el)), hand=r(a + wr))


def strikes(t, side):
    """frames of heel strike and toe off (Zeni: ankle furthest in front of and behind the pelvis)"""
    q = t.leg[side]; y = c.smooth(-(q["ankle"] - t.hips)[:, 1], t.fps * .02); w = int(t.fps * .16)
    hi = [i for i in range(1, len(y) - 1) if y[i] == y[max(i - w, 0):i + w + 1].max() and w // 2 < i < len(y) - w // 2]; lo = [i for i in range(1, len(y) - 1) if y[i] == y[max(i - w, 0):i + w + 1].min() and w // 2 < i < len(y) - w // 2]
    return hi, lo


def fourier(x, m, harmonics):
    """one period given as samples -> smooth periodic curve with m samples; keeps the first harmonics"""
    n = len(x); f = np.fft.rfft(x, axis=0) / n; h = np.arange(len(f)); keep = np.exp(-np.maximum(h - harmonics, 0) ** 2 / 2.0); f = f * keep.reshape((-1,) + (1,) * (x.ndim - 1)); t = np.arange(m) / m
    e = np.exp(2j * np.pi * np.outer(t, h)); g = f.copy(); g[1:] *= 2
    return np.real(np.tensordot(e, g, (1, 0)))


def period(x, i0, i1, m=240, warp=None):
    """cut x from frame i0 to i1 into one period of m samples; the gap between end and start is spread over the whole length. warp: [(source phase, wanted phase)]"""
    u = np.arange(m) / m
    if warp: u = c.firm([w[1] for w in warp], [w[0] for w in warp])(u)
    i = i0 + u * (i1 - i0); lo = np.floor(i).astype(int); f = (i - lo).reshape((-1,) + (1,) * (x.ndim - 1)); y = x[lo] * (1 - f) + x[np.minimum(lo + 1, len(x) - 1)] * f; gap = x[i1] - x[i0]
    return y - gap * u.reshape((-1,) + (1,) * (x.ndim - 1)) + gap * .5


def style_cut(style, kind):
    r = {q["STYLE_NAME"]: q for q in csv.DictReader(open(MOCAP + "/style100/Frame_Cuts.csv"))}[style]; return int(r[kind + "_START"]), int(r[kind + "_STOP"])
