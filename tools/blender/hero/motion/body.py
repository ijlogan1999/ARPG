"""Builds the hero's pose for a whole clip from a few controls: hips, chest, head, two arms, two feet, fingers, eyes.

Angles in degrees. yaw + turns to her left, pitch + leans forward, roll + leans to her left. Every control is an array over the frames
or one value for the whole clip.
"""
import numpy as np
import core as c
from core import IDX, F, J, X, Y, Z, exp, log, T_, ap, frame, unit

# sole of the left shoe against the ankle joint, rest pose; the right one is its mirror image
HEEL = np.array([.104, .100, .0]); BALL = np.array([.134, -.075, .025]); TIP = np.array([.152, -.135, .008]); PAD = np.array([.140, -.085, .004])


_SOLE = {}


def sole(side):
    """points of the shoe near the ground in the rest pose and how much they follow the toes"""
    if side not in _SOLE:
        d = np.load(c.WORK + "/rig/actor.npz", allow_pickle=True); names = [str(n) for n in d["bones"]]; V, W = d["V"].astype(float), d["W"].astype(float); sx = 1 if side == "Left" else -1; k = np.nonzero((V[:, 2] < .045) & (V[:, 0] * sx > .03))[0]; _SOLE[side] = V[k], W[k, names.index(side + "Toes")]
    return _SOLE[side]


def sole_low(side, A, R, toe):
    """height of the lowest point of the shoe for ankles A, foot rotations R and toe bends"""
    V, w = sole(side); a, ball, lat = J[IDX[side + "Foot"]], J[IDX[side + "Toes"]], foot_axis(side); T = A + ap(R, ball - a); Q = R @ c.rot(lat, np.broadcast_to(toe, (len(A),)))
    return ((A[:, 2:] + R[:, 2] @ (V - a).T) * (1 - w) + (T[:, 2:] + Q[:, 2] @ (V - ball).T) * w).min(1)


def side_pt(p, s): return p if s == "Left" else p * np.array([-1, 1, 1])
def arr(v, n, d=1):
    v = np.asarray(v, float)
    if d == 1: return np.broadcast_to(v, (n,)) if v.ndim < 2 else v[:, 0]
    return np.broadcast_to(v, (n, d))


def ypr(yaw=0, pitch=0, roll=0, n=None):
    """turn, then lean forward, then lean sideways"""
    n = n or max(np.size(yaw), np.size(pitch), np.size(roll)); a = [np.broadcast_to(np.asarray(k, float), (n,)) for k in (yaw, pitch, roll)]
    return c.rot(Z, a[0]) @ c.rot(X, a[1]) @ c.rot(Y, a[2])


def angles(R):
    """(yaw, pitch, roll) of ypr"""
    p = np.arcsin(np.clip(R[..., 2, 1], -1, 1)); return np.degrees(np.stack([np.arctan2(-R[..., 0, 1], R[..., 1, 1]), p, np.arctan2(-R[..., 2, 0], R[..., 2, 2])], -1))


def shoulder(side, up, fwd):
    s = 1 if side == "Left" else -1; return c.rot(Y, -s * np.asarray(up, float)) @ c.rot(Z, -s * np.asarray(fwd, float))


def own(bone, *turns):
    """rotation of a bone about its own rest axes: ("x", degrees), ..., the first one is the outermost"""
    f = F[IDX[bone]]; m = np.eye(3)
    for a, d in turns: m = m @ c.rot(f[:, "xyz".index(a)], d)
    return m


def curl(side, v, spread=0.0, thumb=None):
    """finger rotations. v (n, 4) or 4 values: bend of index to little, 0 straight, 90 fist; thumb: (bend, across the palm) or (bend, across, out of the palm's plane)"""
    out = {}; v = np.atleast_2d(np.asarray(v, float)); s = np.atleast_1d(np.asarray(spread, float)); fan = (-1.0, -.25, .45, 1.1)
    for k, f in enumerate(c.FINGERS[1:]):
        q = v[:, k]; out[side + f + "Proximal"] = own(side + f + "Proximal", ("z", (1 if side == "Left" else -1) * fan[k] * s), ("x", q * .85)); out[side + f + "Intermediate"] = own(side + f + "Intermediate", ("x", q * 1.1)); out[side + f + "Distal"] = own(side + f + "Distal", ("x", q * .65))
    t = np.atleast_2d(np.asarray(thumb if thumb is not None else (10., 0.), float)); b, a = t[:, 0], t[:, 1]
    out[side + "ThumbProximal"] = own(side + "ThumbProximal", ("y", (1 if side == "Left" else -1) * a), ("x", b * .5 + a * .3)); out[side + "ThumbIntermediate"] = own(side + "ThumbIntermediate", ("x", b)); out[side + "ThumbDistal"] = own(side + "ThumbDistal", ("x", b * 1.1))
    if t.shape[1] > 2: out[side + "ThumbProximal"] = own(side + "ThumbProximal", ("z", (1 if side == "Left" else -1) * t[:, 2])) @ out[side + "ThumbProximal"]
    return out


def hand_from_arm(side, R_low, flex=0.0, dev=0.0, pron=0.0):
    """hand on the forearm: pron + turns the palm down and back, flex + bends to the palm, dev + bends to the little finger"""
    s = 1 if side == "Left" else -1; h = side + "Hand"; ax = F[IDX[side + "LowerArm"]][:, 1]
    return R_low @ c.rot(ax, s * np.asarray(pron, float)) @ own(h, ("x", flex), ("z", s * np.asarray(dev, float)))


def hand_frame(side, y, palm):
    """rotation of a hand whose fingers point along y and whose palm looks along palm"""
    y = unit(np.asarray(y, float)); z = np.asarray(palm, float); z = unit(z - y * (z * y).sum(-1, keepdims=True)); return np.stack([np.cross(y, z), y, z], -1) @ F[IDX[side + "Hand"]].T


def foot_flat(side, xy, yaw=0.0, pitch=0.0, lift=0.0, bend=42.0):
    """Planted foot. xy: ground point under the ankle when the foot is flat; yaw against the rest pose (+ to her left);
    pitch + toes up on the heel, - heel up on the ball: the toes stay flat until they are bent by `bend`, then the shoe rolls over its tip.
    Returns ankle, foot rotation, toe bend."""
    n = max(np.size(yaw), np.size(pitch), np.size(lift), len(np.atleast_2d(xy))); xy = np.broadcast_to(np.atleast_2d(xy), (n, 2)); yaw, pitch, lift = [np.broadcast_to(np.asarray(k, float), (n,)) for k in (yaw, pitch, lift)]
    a = J[IDX[side + "Foot"]]; lat = foot_axis(side); Rz = c.rot(Z, yaw); R = Rz @ c.rot(lat, pitch); g = np.concatenate([xy, np.zeros((n, 1))], 1) + lift[:, None] * Z; o = a * [1, 1, 0]
    heel, ball, tip = side_pt(HEEL, side), side_pt(BALL, side), side_pt(TIP, side); toe = np.minimum(np.maximum(-pitch, 0), bend); over = np.minimum(pitch + toe, 0)
    Q = Rz @ c.rot(lat, over); T = g + ap(Rz, tip - o) + ap(Q, ball - tip); A = np.where((pitch >= 0)[:, None], g + ap(Rz, heel - o) + ap(R, a - heel), T + ap(R, a - ball)); return A + (lift - sole_low(side, A, R, toe))[:, None] * Z, R, toe


def foot_axis(side):
    """turning about it lifts the toes"""
    f = J[IDX[side + "Toes"]] - J[IDX[side + "Foot"]]; f = unit(f * [1, 1, 0]); return np.cross(f, Z)


def points(R, P, side):
    """heel, pad, tip of a shoe in the world"""
    a, t = IDX[side + "Foot"], IDX[side + "Toes"]
    return P[:, a] + ap(R[:, a], side_pt(HEEL, side) - J[a]), P[:, t] + ap(R[:, t], side_pt(PAD, side) - J[t]), P[:, t] + ap(R[:, t], side_pt(TIP, side) - J[t])


class Body:
    """Collects the controls and builds R, hips."""
    def __init__(s, n):
        s.n = n; s.hips = np.repeat(J[IDX["Hips"]][None], n, 0); s.hipsR = np.repeat(np.eye(3)[None], n, 0); s.chest = np.repeat(np.eye(3)[None], n, 0); s.head = np.repeat(np.eye(3)[None], n, 0)
        s.poke = np.full(n, 8.0); s.share = (.28, .36, .36); s.neck = .5; s.bow = np.zeros(n); s.clav = {a: np.zeros((n, 2)) for a, _ in c.SIDES}; s.auto = 1.0
        s.arm, s.foot, s.fing, s.eyes, s.jaw, s.extra = {}, {}, {}, np.zeros((n, 2)), np.zeros(n), {}

    def torso(s):
        """rotations from the hips to the head, shoulders without arms"""
        L = {"Hips": s.hipsR}; v = log(T_(s.hipsR) @ s.chest)
        for b, w in zip(("Spine", "Chest", "UpperChest"), s.share): L[b] = exp(v * w)
        if np.any(s.bow): L["Spine"] = c.rot(Y, -s.bow) @ L["Spine"]; L["UpperChest"] = T_(s.hipsR @ L["Spine"] @ L["Chest"]) @ s.chest  # the ribs move sideways over the hips, + to her right, and keep their tilt
        q = log(T_(s.chest) @ s.head); k = c.rot(X, s.poke); L["Neck"] = exp(q * s.neck) @ k; L["Head"] = T_(s.chest @ L["Neck"]) @ s.head
        for a, _ in c.SIDES: L[a + "Shoulder"] = shoulder(a, s.clav[a][:, 0], s.clav[a][:, 1])
        return L

    def build_torso(s):
        """joints of the trunk only, to hang arms and legs on"""
        R = c.world(s.torso(), s.n); return R, c.fk(R, s.hips)

    def build(s):
        n, L = s.n, s.torso(); R = c.world(L, n); P = c.fk(R, s.hips)
        # shoulders go up and forward with the arm, about a third of the way
        for turn in range(2):
            for a, sx in c.SIDES:
                if a not in s.arm: continue
                q = s.arm[a]; up, lo, ha = a + "UpperArm", a + "LowerArm", a + "Hand"; A = P[:, IDX[up]]
                if "cto" in q:  # wrist and pole given in the space of the chest, cw = how much they count
                    w, U = np.asarray(q["cw"], float).reshape(-1, 1), IDX["UpperChest"]; a_, b_ = P[:, U] + ap(R[:, U], q["cto"] - J[U]), ap(R[:, U], q["cpole"]); q = {**q, "to": q["to"] * (1 - w) + a_ * w, "pole": unit(unit(q["pole"]) * (1 - w) + unit(b_) * w)}
                if "dirs" in q: K = A + q["dirs"][0] * c.LEN[up]; E = K + q["dirs"][1] * c.LEN[lo]; Ru, Rl = c.limb(A, K, E, up, lo, K - (A + E) / 2, 1)
                elif "to" in q:
                    K, E = c.two_bone(A, c.LEN[up], c.LEN[lo], q["to"], q["pole"], q.get("soft", .985)); Ru, Rl = c.limb(A, K, E, up, lo, q["pole"], 1)
                else: Ru, Rl = q["Ru"], q["Rl"]
                if turn == 0 and s.auto:
                    d = ap(T_(R[:, IDX["UpperChest"]]), ap(Ru, F[IDX[up]][:, 1])); el = np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1))) + 62; f = np.degrees(np.arcsin(np.clip(-d[:, 1], -1, 1)))
                    add = np.stack([np.clip(el - 25, 0, 120) * .26, np.clip(f - 5, -40, 80) * .16], 1) * s.auto; L[a + "Shoulder"] = shoulder(a, s.clav[a][:, 0] + add[:, 0], s.clav[a][:, 1] + add[:, 1])
                    continue
                Rh = q["hand"](Rl, K if "Ru" not in q else None) if callable(q.get("hand")) else q.get("hand", Rl); L[up] = T_(R[:, IDX[a + "Shoulder"]]) @ Ru; L[lo] = T_(Ru) @ Rl; L[ha] = T_(Rl) @ Rh
                h = c.F[IDX[lo]][:, 1]; tw = twist(L[ha], h); L[lo + "_Twist"] = exp(h * (tw * .5)[:, None])
            R = c.world(L, n); P = c.fk(R, s.hips)
        for a, sx in c.SIDES:
            q = s.foot[a]; up, lo, fo, to = a + "UpperLeg", a + "LowerLeg", a + "Foot", a + "Toes"; A = P[:, IDX[up]]
            K, E = c.two_bone(A, c.LEN[up], c.LEN[lo], q["to"], q["pole"], q.get("soft", .99)); Ru, Rl = c.limb(A, K, E, up, lo, q["pole"], -1)
            L[up], L[lo], L[fo] = T_(R[:, IDX["Hips"]]) @ Ru, T_(Ru) @ Rl, T_(Rl) @ q["R"]; L[to] = c.rot(foot_axis(a), arr(q.get("toe", 0.0), n))
        for a, f in s.fing.items(): L |= {k: np.broadcast_to(v, (n, 3, 3)) for k, v in f.items()}
        look = ypr(s.eyes[:, 0], s.eyes[:, 1], 0, n); L["LeftEye"] = L["RightEye"] = look; L["Jaw"] = c.rot(X, s.jaw); L |= s.extra
        s.R = c.world(L, n); s.P = c.fk(s.R, s.hips); return s.R, s.P


def twist(Q, axis):
    """angle in radians of the turn about axis inside the rotation Q"""
    q = c.quat(Q); return 2 * np.arctan2((q[:, 1:] * axis).sum(1) * np.sign(q[:, 0] + 1e-12), np.abs(q[:, 0]))


def arm_fk(side, chest, abd, flex, turn, elbow):
    """Upper arm and forearm by angles in the chest: abd away from the body, flex forward, turn + rolls the forearm outward, elbow bend."""
    s = 1 if side == "Left" else -1; up, lo = side + "UpperArm", side + "LowerArm"; d = c.rot(X, -np.asarray(flex, float)) @ c.rot(Y, -s * np.asarray(abd, float)); down = -Z
    y = ap(d, down); fwd = ap(d, -Y); n = np.cross(y, fwd); h = ap(exp(y * np.radians(s * np.asarray(turn, float))[..., None]), n)
    Ru = chest @ (frame(y, h) @ F[IDX[up]].T); yl = ap(exp(h * np.radians(np.asarray(elbow, float))[..., None]), y); return Ru, chest @ (frame(yl, h) @ F[IDX[lo]].T)


def keep_out(B, side, gap=.004, turns=3, coat=.03, frames=None, s=3.0):
    """moves a wrist away from the trunk until hand and forearm are outside the coat"""
    import check
    V, W, pick = check.actor(); ids = [i for i in range(len(c.NAMES)) if c.NAMES[i].startswith(side) and any(k in c.NAMES[i] for k in ("Hand",) + c.FINGERS)]; ix = np.nonzero(np.isin(W.argmax(1), ids))[0][::11]; fo = np.nonzero(W.argmax(1) == IDX[side + "LowerArm"])[0]; ix = np.concatenate([ix, fo[::13]])
    for _ in range(turns):
        R, P = B.build(); p = check.skin(ix, R, P); d = check.trunk_depth(R, P, p, coat); e = np.maximum(d.max(1) + gap, 0) * (1 if frames is None else frames)
        if e.max() < .001: break
        U_ = IDX["Chest"]; q = p[np.arange(B.n), d.argmax(1)] - P[:, U_]; q = ap(T_(R[:, U_]), q) * [1, 1, 0]; out = ap(R[:, U_], unit(q)); B.arm[side]["to"] = B.arm[side]["to"] + c.smooth(out * e[:, None], s) * 1.15
        if "cto" in B.arm[side]: B.arm[side]["cto"] = B.arm[side]["cto"] + c.smooth(unit(q) * e[:, None], s) * 1.15
    return round(float(e.max()), 4)
