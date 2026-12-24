"""python -I clips.py [clip ...]   makes hero/work/anim/<clip>.npz. One function per clip; every number in here is a decision by eye."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so that python -I finds the files next to it
import numpy as np
import core as c, body as b, gait, source
from core import FPS, IDX, J, X, Y, Z, ap, curve, ease, exp, rot, rcurve, smooth, spring, T_, unit
from body import Body, curl, hand_from_arm, ypr, shoulder

U = 4  # curves are made at four times the frame rate


def save(name, B, root, con, loop, events=None, step=U, **extra):
    os.makedirs(c.ANIM, exist_ok=True); R, P = (B.R, B.P) if hasattr(B, "R") else B.build(); i = slice(0, None, step); q = c.mat(c.quat(R[i]))
    np.savez_compressed("%s/%s.npz" % (c.ANIM, name), fps=float(FPS), bones=np.array(c.NAMES), R=q.astype(np.float32), hips=B.hips[i].astype(np.float32), root=np.asarray(root[i], np.float32), loop=bool(loop), contact=np.asarray(con[i], bool), events=json.dumps(events or {}), **{k: np.asarray(v[i], np.float32) for k, v in extra.items()})
    print("%-13s %3d frames %.2f s, travel %.2f m, %.2f m/s" % (name, len(q), len(q) / FPS, np.linalg.norm(root[i][-1] - root[i][0]), np.linalg.norm(root[i][-1] - root[i][0]) / max((len(q) - 1) / FPS, 1e-9)))


# how she carries herself ---------------------------------------------------------------------------------------------------------------
WET = dict(to=(-.455, -.160, 1.092), pole=(-.62, .74, -.25), flex=-8., dev=4., pron=28.)  # the right arm, away from her
BOOK = dict(to=(.281, -.082, 1.100), pole=(.65, .75, 0.), flex=7.4, dev=-13.4, pron=20.7)  # the left hand when it is near the book but not on it
OPEN, REST = (8., 16., 24., 30.), (25., 27., 29., 31.)
FOLIO = c.FOLIO  # middle of the finished book where it hangs in the rest pose
ON_BOOK, ON_BOOK_R = np.array([.2401, -.1136, 1.0974]), b.hand_frame("Left", (-.466, -.80, -.967), (-.295, .6, -.8))  # over its upper front corner, fitted to the finished mesh


def on_book(hips, hipsR): return hips + ap(hipsR, ON_BOOK - J[IDX["Hips"]])


def arm(B, side, to, pole, flex=0., dev=0., pron=0., soft=.985):
    n = B.n; to, pole = np.broadcast_to(np.asarray(to, float), (n, 3)).copy(), np.broadcast_to(np.asarray(pole, float), (n, 3)).copy()
    B.arm[side] = dict(to=to, pole=pole, soft=soft, hand=lambda Rl, K: hand_from_arm(side, Rl, flex, dev, pron))


def hands(B, right=OPEN, left=REST, spread=5., rthumb=(12., 4.), lthumb=(16., 10.), lspread=1.):
    B.fing["Right"] = curl("Right", right, spread, rthumb); B.fing["Left"] = curl("Left", left, lspread, lthumb)


def period_t(n): return np.arange(n) / n


# standing ------------------------------------------------------------------------------------------------------------------------------
class Pose(dict):
    """named controls of the standing figure; every value may be a number, a vector or a curve over the frames"""
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__

    def __add__(s, o): return Pose({**s, **o})


STAND = Pose(hips=(.030, .014, 1.0375), hip=(7., 0., -2.8), chest=(-1., 1.5, .4), head=(-9., 3.0, 1.0), poke=10., clavL=(-1., 0.), clavR=(-.5, 0.),
             footL=(.108, .070), yawL=2., footR=(-.137, -.040), yawR=-13., kneeL=(.16, -1., 0.), kneeR=(-.30, -1., 0.),
             **{"R" + k: v for k, v in WET.items()}, **{"L" + k: v for k, v in BOOK.items()}, fingR=OPEN, fingL=REST, spread=5., thumbR=(12., 4.), thumbL=(16., 10.), eyes=(0., 0.), jaw=0., book=1., press=(0., 0., 0.))


def lay_on_book(B, w=1., press=(0., 0., 0.)):
    """left hand on the outer cover, w = how much; it goes with the hips like the book does"""
    q = B.arm["Left"]; w = np.broadcast_to(np.asarray(w, float), (B.n,)); free = q["hand"]; q["to"] = q["to"] * (1 - w[:, None]) + (on_book(B.hips, B.hipsR) + ap(B.hipsR, np.broadcast_to(np.asarray(press, float), (B.n, 3)))) * w[:, None]; q["hand"] = lambda Rl, K: c.mix(free(Rl, K), B.hipsR @ ON_BOOK_R, w)


def stand(n, p=STAND):
    """both feet planted in p's places; lift/pitch of the feet may be curves"""
    B = Body(n); f = lambda v, d: np.broadcast_to(np.asarray(v, float), (n, d)).copy(); B.hips = f(p.hips, 3); h, t, k = f(p.hip, 3), f(p.chest, 3), f(p.head, 3); B.hipsR, B.chest, B.head = ypr(*h.T), ypr(*t.T), ypr(*k.T)
    B.poke = np.broadcast_to(np.asarray(p.poke, float), (n,)).copy(); B.clav = {"Left": f(p.clavL, 2), "Right": f(p.clavR, 2)}
    for a in "LR":
        s = "Left" if a == "L" else "Right"; A, R, toe = b.foot_flat(s, f(p["foot" + a], 2), p["yaw" + a], p.get("pitch" + a, 0.), p.get("lift" + a, 0.)); B.foot[s] = dict(to=A, R=R, toe=toe, pole=unit(ap(c.rot(Z, h[:, 0] * .5), f(p["knee" + a], 3))), soft=.997)
        arm(B, s, p[a + "to"], p[a + "pole"], p[a + "flex"], p[a + "dev"], p[a + "pron"])
    lay_on_book(B, p.book, p.press)
    hands(B, f(p.fingR, 4), f(p.fingL, 4), p.spread, f(p.thumbR, 2), f(p.thumbL, 2)); B.eyes = f(p.eyes, 2); B.jaw = np.broadcast_to(np.asarray(p.jaw, float), (n,)).copy(); return B


def planted(n): return np.ones((n, 4), bool)


def idle():
    """Hand-made on the sway of a person standing still (100STYLE Neutral_ID): breath, a little weight, eyes. The arm follows late."""
    n = 216; m = n * U; t = np.arange(m) / m; T = n / FPS; a0, _ = source.style_cut("Neutral", "ID"); k = source.Take("Neutral_ID", "style100", a0 + 60, a0 + 60 + int(T * 60) + 2, turn=0); per = lambda x: source.fourier(source.period(x, 0, len(x) - 1, 480), m, 7); lim = lambda x, r: r * np.tanh((x - x.mean(0)) / r)
    sway = lim(per(k.hips), [.007, .006, .002]) * .8; hip = lim(per(b.angles(k.hipsR)), 1.2) * .5; ch = lim(per(b.angles(k.chest)), 1.5) * .5; hd = lim(per(b.angles(k.headR)), 2.5) * .45
    # two breaths, the second one deeper and later
    air = curve(t, [(0, 0), (.17, 1), (.24, .93), (.46, 0), (.53, .02), (.72, 1.35), (.79, 1.25)], "firm", 1.0); late = np.roll(air, int(.045 * m)); wt = curve(t, [(0, 0), (.30, 1), (.62, .15), (.85, -.35)], "soft", 1.0)
    p = Pose(STAND); z = np.zeros(m); P = STAND
    p.hips = P.hips + sway + np.stack([.006 * wt, .002 * wt, -.0012 * wt + .0022 * air], 1); p.hip = np.array(P.hip) + hip + np.stack([.4 * wt, .15 * air, -.5 * wt], 1); p.chest = np.array(P.chest) + ch * .6 + np.stack([.2 * wt, -2.0 * air, .25 * wt], 1)
    look = curve(t, [(0, 0), (.205, 0), (.265, -2.6), (.40, -2.3), (.46, 1.0), (.665, 1.0), (.715, 3.2), (.75, 2.8), (.83, 0)], "firm", 1.0)  # the head goes a little way after the eyes
    p.head = np.array(P.head) + hd + np.stack([look, .35 * air, z], 1); p.clavL = np.array(P.clavL) + np.stack([2.3 * late, .4 * late], 1); p.clavR = np.array(P.clavR) + np.stack([2.8 * late, .7 * late], 1)
    body = p.hips - P.hips + np.stack([z, -.006 * air, .014 * air], 1); lag = spring(body, .9, .6, 1 / FPS / U, True); drift = c.noise(m, .35, 5, T / m, True, 3) * [.004, .005, .004]
    p.Rto = np.array(P.Rto) + lag * [1.1, 1.1, 1.3] + drift; p.Rflex = P.Rflex + 250 * (body - lag)[:, 2] + 1.2 * late; p.Rpron = P.Rpron + 1.5 * np.roll(air, int(.08 * m)); p.press = np.stack([0 * z, z, .0020 * air], 1)
    f = np.stack([curve(t, [(0, 0), (.10 + .03 * i, .6), (.35 + .02 * i, 0), (.60 + .035 * i, 1), (.78 + .02 * i, .1)], "firm", 1.0) for i in range(4)], 1); p.fingR = np.array(P.fingR) + f * [7, 12, 14, 13]; p.fingL = np.array(P.fingL) + np.roll(f, m // 3, 0) * 2
    p.eyes = np.stack([curve(t, [(0, 0), (.20, 0), (.21, -7), (.40, -7), (.41, 3), (.66, 3), (.67, 9), (.74, 9), (.75, 0)], "firm", 1.0), curve(t, [(0, 0), (.20, 0), (.21, 3), (.40, 3), (.41, -1), (.66, -1), (.67, 2), (.75, 2), (.76, 0)], "firm", 1.0)], 1)
    for q, v in p.items():  # frame 0 is the standing pose itself: the one-shots start and end there
        if isinstance(v, np.ndarray) and len(v) == m: p[q] = v - v[0] + np.asarray(STAND[q])
    B = stand(m, p); save("idle", B, np.zeros((m, 2)), planted(m), True); return B


# walk ----------------------------------------------------------------------------------------------------------------------------------
STEP = [(0, 24), (.05, 13), (.105, 0), (.35, 0), (.43, -5), (.50, -14), (.56, -28), (.61, -45), (.66, -57), (.73, -50), (.81, -26), (.90, 4), (.96, 20)]


def walk():
    """CMU 07_08, a slow walk with a long stride. A full glass: bounce made small, head level, right arm carried, left hand by the book."""
    N, stride = 31, 1.36; m = N * U; S = gait.Stride("07_08", 25, 170, 98, m, a=2); ph = period_t(m); w = 2 * np.pi * ph; B = Body(m)
    osc = S.hips * [.62, .55, 0]; osc[:, 2] = -.0165 * np.cos(2 * (w - .10)); B.hips = J[IDX["Hips"]] + osc + [.004, .0, -.029]  # height: a plain wave, lowest just after the heel comes down
    A = S.hipsA - S.hipsA.mean(0); B.hipsR = ypr(A[:, 0] * .95, 2.0 + A[:, 1] * .6, A[:, 2] * .55 - .6)
    C = S.chest - S.chest.mean(0); B.chest = ypr(C[:, 0] * .45, 1.5 + C[:, 1] * .35, C[:, 2] * .35 + .4); H = S.head - S.head.mean(0); B.head = ypr(H[:, 0] * .25 - 1, 2.5 + H[:, 1] * .15, H[:, 2] * .2); B.poke[:] = 10
    con = gait.feet(B, S, stride, 0, .61, osc[:, 1], line=.060, out=.012, yaw=3.0, pitch=STEP, lift=.92); print("sink", gait.sink(B, con, .995, 14).round(4), "raised", B.low); gait.reach_limit(B, con, .992)
    for a, sx in c.SIDES: B.foot[a]["pole"] = unit(ap(ypr(A[:, 0] * .4), np.array([sx * .10, -1., 0])))
    # right arm: hangs on the trunk by a slow spring, so it comes late and does not swing
    up = B.hips[:, 2] - B.hips[:, 2].mean(); base = np.array([-.455, -.250, 1.075]); body = np.stack([osc[:, 0] * .5, osc[:, 1] * .3, up * .9], 1); lag = spring(body, 1.6, .55, 1 / FPS / U, True); arm(B, "Right", base + lag, WET["pole"], flex=-8 + 160 * (body - lag)[:, 2], dev=4, pron=30)
    arm(B, "Left", BOOK["to"], BOOK["pole"]); lay_on_book(B, 1., np.stack([0 * w, -.003 - .003 * np.cos(w - np.pi - .5), .003 + .002 * np.cos(2 * w - .6)], 1))
    hands(B); root = np.stack([0 * ph, -stride * ph], 1); save("walk", B, root, con, True); return B


# run -----------------------------------------------------------------------------------------------------------------------------------
STRIDE = [(0, 8), (.07, 9), (.11, 0), (.20, 0), (.28, -22), (.36, -50), (.41, -60), (.53, -44), (.64, -38), (.74, -56), (.82, -36), (.90, -8), (.96, 5)]


def run():
    """CMU 16_45 without the athlete: low heels, upright, right arm held out, left hand down by the book."""
    N, stride = 20, 2.80; m = N * U; S = gait.Stride("16_45", 48, 131, 90, m, a=2, keep=.25); ph = period_t(m); w = 2 * np.pi * ph; B = Body(m)
    osc = S.hips * [.8, .8, .80]; B.hips = J[IDX["Hips"]] + osc + [.004, .0, -.055]
    A = S.hipsA - S.hipsA.mean(0); B.hipsR = ypr(A[:, 0], 6.0 + A[:, 1] * .7, A[:, 2] * .7 - .8)
    C = S.chest - S.chest.mean(0); B.chest = ypr(C[:, 0] * .55, 7.5 + C[:, 1] * .7, C[:, 2] * .5 + .6); H = S.head - S.head.mean(0); B.head = ypr(H[:, 0] * .3 - 1, 4 + H[:, 1] * .4, H[:, 2] * .3); B.poke[:] = 11
    con = gait.feet(B, S, stride, .07, .36, osc[:, 1], line=.050, out=.020, yaw=2.0, pitch=STRIDE, lift=.74, flat=(.11, .21), clear=.03, carry=.07); print("sink", gait.sink(B, con, .985, 3).round(4), "raised", B.low); gait.reach_limit(B, con, trail=[(0, .985), (.05, .985), (.13, .977), (.20, .958), (.27, .925), (.34, .880), (.41, .83), (.48, .80), (.56, .985), (1, .985)])
    for a, sx in c.SIDES: B.foot[a]["pole"] = unit(ap(ypr(A[:, 0] * .4), np.array([sx * .10, -1., 0])))
    up = B.hips[:, 2] - B.hips[:, 2].mean(); body = np.stack([osc[:, 0] * .6, osc[:, 1] * .4, up], 1); lag = spring(body, 2.2, .45, 1 / FPS / U, True); arm(B, "Right", np.array([-.500, -.215, 1.140]) + lag * [1, 1, .8], (-.70, .68, -.22), flex=-6 + 110 * (body - lag)[:, 2], dev=4, pron=34)
    thigh = 1 - ease(np.abs((ph - .89 + .5) % 1 - .5), 0, .27)  # the left thigh comes up beside the hand, the hand makes room
    arm(B, "Left", BOOK["to"], BOOK["pole"]); lay_on_book(B, 1., np.stack([.010 * thigh, -.006 - .004 * np.cos(w - np.pi - .5) - .012 * thigh, .007 + .004 * np.cos(2 * w - .8)], 1))
    hands(B, right=(14., 24., 32., 38.), left=(23., 27., 30., 33.)); root = np.stack([0 * ph, -stride * ph], 1); save("run", B, root, con, True); return B


# roll ----------------------------------------------------------------------------------------------------------------------------------
def knee_round(cap, leg, new, ref, e, on):
    """way the knee looks: from the captured one (cap, about the line leg) round the outside to ref (about the line new); e = 0..1. Two opposite directions blended straight would flip"""
    side = lambda u: (lambda x: (x, np.cross(u, x)))(unit(ref - u * (u * ref).sum(1)[:, None])); u0, u1 = unit(leg), unit(new); x, y = side(u0); phi = np.unwrap(np.where(on, np.arctan2((cap * y).sum(1), (cap * x).sum(1)), 0)) * (1 - e); x, y = side(u1); return np.where(on[:, None], np.cos(phi)[:, None] * x + np.sin(phi)[:, None] * y, cap)


def tucked(H, thigh, shin, w, sx, hip, knee, out=(12, 4)):
    """draws a leg up to the body: angles of hip and knee go from the captured ones to (hip, knee) by the share w; H = frame of the hips"""
    ang = lambda d: np.degrees(np.arctan2(-d[:, 1], -d[:, 2])); side = lambda d: np.degrees(np.arcsin(np.clip(d[:, 0], -1, 1)))
    way = lambda p, x: (lambda p, x: np.stack([np.sin(x), -np.sin(p) * np.cos(x), -np.cos(p) * np.cos(x)], 1))(np.radians(p), np.radians(x))
    a, b_ = ap(T_(H), thigh), ap(T_(H), shin); p = (ang(a) + 90) % 360 - 90; k = (p - ang(b_) + 60) % 360 - 60; to = lambda x, y: x + (y - x) * w
    p, k = to(p, hip), to(k, knee); return ap(H, way(p, to(side(a), sx * out[0]))), ap(H, way(p - k, to(side(b_), sx * out[1])))


def roll():
    """CMU 128_11 mirrored, so that she goes over the left shoulder; faster down than up; right arm hand-made, held up out of the dirt; body laid on the ground."""
    import check
    n = 31; m = (n - 1) * U + 1; t = np.arange(m) / (m - 1); s0 = 24; k = source.Take("128_11", "cmu", s0, 262, mirror=True)
    src = c.firm([0, .17, .36, .52, .64, 1.0], np.array([24, 62, 104, 138, 166, 214.]) - s0)(t); when = lambda f: float(np.interp(f - s0, src, t)); lo = np.floor(src).astype(int); fr = src - lo; e3 = lambda x, a, b_: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b_ - a), 0, 1))
    at = lambda x: x[lo] * (1 - fr).reshape((-1,) + (1,) * (x.ndim - 1)) + x[lo + 1] * fr.reshape((-1,) + (1,) * (x.ndim - 1)); rat = lambda R: c.mat(at(c.quat(c.smooth_rot(R, 1.5))))
    # place: the left foot lands where it stands in the idle pose; the drift to the side is taken out
    end = np.array([0., -3.70]); land = k.leg["Left"]["ankle"][172 - s0:200 - s0].mean(0); o = np.array([STAND.footL[0], end[1] + STAND.footL[1], 0]) - land * [1, 1, 0]; side = k.hips[0, 0] + o[0]; drift = np.stack([side * (1 - c.ease(t, .1, .75)), 0 * t, 0 * t], 1); W = lambda x: at(x) + o - drift
    rise = e3(t, .64, 1.0); start = 1 - c.ease(t, -.04, .17); foot_h = J[IDX["LeftFoot"]][2] - .09; up = foot_h * np.maximum(1 - c.ease(t, .10, .32), c.ease(t, .54, .72)) + .05 * start; hips = W(k.hips) + np.stack([0 * t, 0 * t, J[IDX["Hips"]][2] - J[IDX["LeftUpperLeg"]][2] + up], 1)
    root = np.stack([0 * t, curve(t, [(0, 0), (.10, -.34), (.26, -1.06), (.50, -2.34), (.70, -3.12), (.86, -3.54), (1, end[1])], "firm")], 1); r3 = np.concatenate([root, 0 * t[:, None]], 1)
    B = Body(m); low = Pose(hips=(.030, .002, .990), hip=(5., 6., -2.6), chest=(-3., 11., .4), head=(-9., 5., 1.)); one = lambda v: np.repeat(ypr(*v), m, 0)
    B.hipsR, B.chest, B.head = c.mix(rat(k.hipsR), one(low.hip), rise), c.mix(c.mix(rat(k.chest), one((-10, 30, 0)), start * .8), one(low.chest), rise), c.mix(c.mix(rat(k.headR), one((-6, 14, 0)), start * .8), one(low.head), rise); B.poke[:] = 6 + 4 * rise
    B.hips = (hips - r3) * (1 - rise[:, None]) + np.array(low.hips) * rise[:, None]
    # the captured man goes over with long legs, a judo fall. She makes herself small: back round, chin on the chest, knees drawn up as soon as each foot is off the ground
    ball = c.ease(t, .10, .30) * (1 - c.ease(t, .50, .68)); B.hipsR, B.chest, B.head = B.hipsR @ c.rot(X, -14 * ball), B.chest @ c.rot(X, 16 * ball), B.head @ c.rot(X, 14 * ball)
    fold = np.degrees(c.log(T_(B.hipsR) @ B.chest)[:, 0])  # how far the back is bent: the knees stop a hand's breadth in front of the chest, there is room for the arms between
    small = dict(Right=c.ease(t, .11, .33) * (1 - c.ease(t, .49, .67)), Left=c.ease(t, .215, .39) * (1 - c.ease(t, .46, .62)))
    # arms: the left one from the capture, the right one drawn in and held off in front of the chest
    R, P = B.build_torso(); arms = {}
    for a, sx in c.SIDES: q = k.arm[a]; A = P[:, IDX[a + "UpperArm"]]; K = A + unit(at(q["up"])) * c.LEN[a + "UpperArm"]; E = K + unit(at(q["lo"])) * c.LEN[a + "LowerArm"]; arms[a] = (A + c.smooth(E - A, 4), c.smooth(unit(K - (A + E) / 2), 4))
    w = np.maximum(e3(t, .66, .97), 1 - e3(t, -.02, .15))[:, None]; pole = unit(unit(arms["Left"][1]) * (1 - w) + unit(np.array(BOOK["pole"])) * w); arm(B, "Left", arms["Left"][0], pole, flex=8, dev=3, pron=20); off = np.concatenate([.03 * (1 - w), -.04 * (1 - w), .06 * (1 - w)], 1); lay_on_book(B, w[:, 0], off)
    cto = keys(t, (0, (-.44, -.20, 1.13)), (.14, (-.30, -.37, 1.26)), (.30, (-.25, -.40, 1.56)), (.44, (-.27, -.40, 1.62)), (.60, (-.32, -.43, 1.58)), (.74, (-.42, -.38, 1.42)), (.88, (-.49, -.24, 1.18)), (1.0, (-.47, -.18, 1.11))); cpole = keys(t, (0, (-.70, .60, -.30)), (.18, (-.60, .0, -.80)), (.40, (-.25, -.10, -1.)), (.62, (-.30, -.10, -.95)), (.80, (-.70, .40, -.50)), (1., (-.62, .74, -.25)), kind="firm")
    cpole = cpole + (e3(t, .45, .60) * (1 - e3(t, .60, .78)))[:, None] * [-.55, .05, .05]  # elbow out of the way while the right knee comes past
    arm(B, "Right", np.array(WET["to"]) + [0, -.03, -.06], WET["pole"], flex=keys(t, (0, -8), (.25, 14), (.55, 22), (.75, -6), (1, -8), kind="firm"), dev=4, pron=keys(t, (0, 28), (.25, 50), (.6, 50), (1, 28), kind="firm")); B.arm["Right"] |= dict(cto=cto, cpole=cpole, cw=1 - c.ease(t, .84, 1.0))
    hands(B, right=keys(t, (0, OPEN), (.2, (24, 34, 42, 48)), (.6, (14, 24, 32, 38)), (1, OPEN), kind="firm"), left=keys(t, (0, REST), (.2, (12, 14, 16, 18)), (.6, (14, 18, 22, 26)), (1, REST), kind="firm"))
    # feet
    con = np.zeros((m, 4), bool); T = t[-1]; ls = k.leg["Left"]["ankle"][42 - s0:64 - s0].mean(0) + o; rs = k.leg["Right"]["ankle"][:12].mean(0) + o; dx = lambda q: float(np.interp(q, t, drift[:, 0])); tq = k.leg["Right"]["toe"][172 - s0:190 - s0].mean(0) + o
    plan = dict(Left=[dict(t0=when(38), t1=when(74), xy=(ls[0] - dx(.12), ls[1]), yaw=0, pitch=[(0, 14), (when(38), 10), (when(45), 0), (when(56), 0), (when(66), -26), (when(74), -62)]), dict(t0=when(166), t1=T, xy=(STAND.footL[0], end[1] + STAND.footL[1]), yaw=2, pitch=[(when(160), 10), (when(166), 8), (when(174), 0), (T, 0)])],
                Right=[dict(t0=0, t1=when(50), xy=(rs[0] - dx(.02), rs[1]), yaw=0, pitch=[(0, -12), (when(40), -34), (when(50), -62)]), dict(t0=when(173), t1=when(191), xy=(-.13, tq[1] + .10), yaw=-14, pitch=[(when(173), -52), (when(182), -60), (when(191), -66)]), dict(t0=.965, t1=T, xy=(STAND.footR[0], end[1] + STAND.footR[1]), yaw=-13, pitch=[(.9, 5), (.965, 4), (T, 0)], step=.075)])
    def legs():
        """captured leg on the hips as they are now, planted where the plan says"""
        for i, (a, sx) in enumerate(c.SIDES):
            q = k.leg[a]; A = B.hips + r3 + ap(B.hipsR, J[IDX[a + "UpperLeg"]] - J[IDX["Hips"]]); shin = unit(at(q["shin"])); th, sh = tucked(B.hipsR, unit(at(q["thigh"])), shin, small[a], sx, np.clip((130 if a == "Left" else 135) - fold, 55, 118), 122); K = th * c.LEN[a + "UpperLeg"]; E = K + sh * c.LEN[a + "LowerLeg"]; with_ = np.cross(shin, sh); with_ = c.exp(unit(with_ + 1e-9) * np.arctan2(np.linalg.norm(with_, axis=1), (shin * sh).sum(1))[:, None]); Rf = c.smooth_rot(k.r(a + "Foot"), 1.5); w = slice(172 - s0, 200 - s0) if a == "Left" else slice(0, 10); R0 = Rf[w][len(Rf[w]) // 2]
            f, cc = gait.steps(a, t, A + E, with_ @ c.mat(at(c.quat(Rf @ R0.T))), plan[a]); f["pole"] = unit(c.smooth(knee_round(unit(K - E / 2), E, f["to"] - A, np.array(STAND["knee" + a[0]]), c.ease(t, .60, .95), t > .58), 6)); f["to"] = f["to"] - r3; B.foot[a] = f; con[:, 2 * i:2 * i + 2] = cc
    # lay the body on the ground: between the shoulder touching (t1) and the foot taking over (t2) it neither sinks in nor hovers; she goes down and comes up in one swing before and after
    # The left hand is down before the feet have left the ground: its outer edge stands on one spot until the shoulder has taken over.
    down = c.ease(t, .145, .200) * (1 - c.ease(t, .275, .37)); lies = c.ease(t, .145, .200) * (1 - c.ease(t, .37, .45)); spot = np.array([-.17, -1.47]); parts = dict(hand=("LeftHand",) + tuple("Left" + f for f in c.FINGERS), fore=("LeftLowerArm",), upper=("LeftUpperArm",)); HL = B.arm["Left"]["to"]; HL[:, :2] += (spot - root - HL[:, :2]) * down[:, None]; B.arm["Left"]["pole"] = unit(B.arm["Left"]["pole"] + (c.ease(t, .20, .29) * (1 - c.ease(t, .35, .43)))[:, None] * [.25, 0, .85])
    i0, i1, i2, i3 = [int(round(x * (m - 1))) for x in (.05, .30, .50, .70)]; lift = {"Left": np.zeros(m), "Right": np.zeros(m)}; z0 = B.hips[:, 2].copy(); low_by = np.zeros(m)
    for turn in range(8):
        legs()
        for a, _ in c.SIDES: B.foot[a]["to"][:, 2] += lift[a]
        B.build(); miss = gait.knees_up(B, .065); R, P = B.build(); q = check.lows(R, P, 6); a_ = check.lows(R, P, 2, parts); g = np.min([q[b_] for b_ in ("trunk", "head", "legL", "legR")] + [a_["upper"] - .006 + .012 * lies, a_["fore"] - .006 + .10 * lies], 0); want = low_by + .024 - g;  # a coat of thick wool lies between her and the ground, most of it round the shoulder
        s = c.smooth(want, U * .8); v = np.gradient(s); new = np.zeros(m); new[i1:i2] = want[i1:i2]
        new[i0:i1] = gait.hermite(np.linspace(0, 1, i1 - i0, endpoint=False), 0, 0, s[i1], v[i1 + U] * (i1 - i0))[:, 0]; new[i2:i3] = gait.hermite(np.linspace(0, 1, i3 - i2, endpoint=False), s[i2], v[i2 - U] * (i3 - i2), 0, 0)[:, 0]; old = low_by; low_by = c.smooth(np.maximum(c.smooth(np.maximum(new, want), U * .7), want), U * .25); B.hips[:, 2] = z0 + low_by; h = B.arm["Left"]["to"]; h[:, 2] += (low_by - old) * (1 - w[:, 0]) * (1 - down); h[:, 2] = np.maximum(h[:, 2], .045) * (1 - down) + (h[:, 2] + .003 - a_["hand"]) * down
        for a, s in c.SIDES: low_ = np.maximum(.007 - q["shoe" + a[0]], 0) * ~(con[:, 0 if s > 0 else 2] | con[:, 1 if s > 0 else 3]); lift[a] += 1.3 * c.smooth(np.max([np.roll(low_, k_) for k_ in (-3, -1, 0, 1, 3)], 0) * ~(con[:, 0 if s > 0 else 2] | con[:, 1 if s > 0 else 3]), 1.5)
        print("floor", {b_: (round(float(v.min()), 3), int(v.argmin() / U)) for b_, v in q.items()})
    for _ in range(3): R, P = B.build(); B.arm["Left"]["to"][:, 2] += (.003 - check.lows(R, P, 1, parts)["hand"]) * down
    lay_on_book(B, w[:, 0], off)  # once more, the hips have been lifted since
    # the travel follows the hips
    w_ = B.hips[:, 1] + root[:, 1]; new = c.smooth(np.concatenate([w_[0] + (w_[1] - w_[0]) * np.arange(-40, 0), w_, np.full(40, w_[-1])]), 3 * U)[40:-40]; new = new - new[0]; new = new * end[1] / new[-1]; d = (new - root[:, 1])[:, None] * np.array([0, 1, 0]); root[:, 1] = new; B.hips -= d
    B.foot["Left"]["to"] -= d; B.foot["Right"]["to"] -= d; B.arm["Left"]["to"] -= d
    B.arm["Left"]["to"] += curve(t, [(0, (.010, -.030, .080)), (.0667, (0, -.095, 0)), (.125, (0, 0, 0)), (1, (0, 0, 0))]) * (t < .125)[:, None]  # up and over the lifted thigh, not through it
    print("left hand out of the coat", b.keep_out(B, "Left", frames=np.ones(m))); B.build(); save("roll", B, root, con, False); return B


# restless ------------------------------------------------------------------------------------------------------------------------------
def grip(Q, axis, palm, deep=.042, along=.068, tilt=(-4.5, -1.7, -6.5)):
    """left hand closed round a forearm: Q point on its middle line, axis toward the wrist, palm = way the palm looks; the numbers are fitted to the skin of the arm. Returns wrist place and hand rotation"""
    x = unit(axis); z = unit(palm - x * (palm * x).sum(-1, keepdims=True)); H = np.stack([x, np.cross(z, x), z], -1) @ exp(np.radians(tilt)); return Q - H[..., 2] * deep - H[..., 1] * along, H @ c.F[IDX["LeftHand"]].T


def idle_restless():
    """Hand-made. She looks round too fast, the fingers of the right hand try themselves one by one, the left hand takes the arm and puts it back."""
    n = 193; m = (n - 1) * U + 1; t = np.arange(m) / U / FPS; T = t[-1]; P = STAND; p = Pose(P); hp = np.array(P.hips); add = lambda k, *q, kind="soft": np.array(P[k]) + keys(t, *q, kind=kind); o3 = (0, 0, 0); air = .5 - .5 * np.cos(2 * np.pi * np.clip(t - 4.4, 0, 2) / 2)
    p.hips = add("hips", (0, o3), (.50, (.001, 0, .001)), (.72, (.007, .006, .004)), (1.30, (.006, .004, .002)), (2.1, (0, -.004, -.002)), (3.2, (-.004, -.012, -.006)), (4.0, (-.012, -.010, -.008)), (4.7, (-.006, -.004, -.004)), (5.5, (.002, 0, 0)), (T, o3)); p.hip = add("hip", (0, o3), (.50, o3), (.78, (7, 0, 0)), (1.4, (6, 0, 0)), (2.2, (-1, .5, 0)), (3.3, (-7, 1, 0)), (4.2, (-12, 1, .4)), (4.5, (-12, 1, .3)), (5.1, (-4, 0, 0)), (5.8, (0, 0, 0)), (T, o3))
    p.chest = add("chest", (0, o3), (.52, o3), (.76, (23, -2, -1)), (1.45, (19, -1, 0)), (2.2, (-3, 2, 0)), (3.2, (-15, 5, 0)), (4.1, (-26, 6, 1)), (4.45, (-27, 6, 1)), (5.05, (-9, 2, 0)), (5.7, (1, -.5, 0)), (T, o3)); p.head = add("head", (0, o3), (.53, o3), (.60, (12, 0, 0)), (.77, (75, -2, 1)), (.85, (78, -3, 1)), (.96, (76, -2, 1)), (1.45, (74, 0, 1)), (1.60, (71, 0, 1)), (2.05, (4, 6, 0)), (2.35, (-14, 13, -1)), (3.3, (-20, 15, -2)), (4.3, (-20, 14, -2)), (4.9, (-8, 6, 0)), (5.5, (2, -1, 0)), (T, o3), kind="firm")
    p.eyes = keys(t, (0, (0, 0)), (.44, (0, 0)), (.50, (24, 0)), (.74, (16, 0)), (.95, (6, -2)), (1.12, (6, -2)), (1.16, (-6, 2)), (1.36, (-6, 2)), (1.40, (8, 0)), (1.60, (8, 0)), (1.70, (-22, 4)), (2.0, (-20, 8)), (2.3, (-12, 14)), (4.4, (-12, 14)), (4.9, (0, 4)), (T, (0, 0)), kind="firm"); p.poke = keys(t, (0, 10), (.55, 10), (.76, 5), (1.5, 6), (2.3, 13), (4.4, 13), (5.4, 9), (T, 10), kind="firm")
    p.clavL = add("clavL", (0, (0, 0)), (.6, (0, 0)), (.80, (4, -2)), (1.6, (3, 0)), (2.4, (0, 2)), (3.3, (1, 14)), (4.2, (0, 17)), (4.9, (0, 4)), (T, (0, 0))); p.clavR = add("clavR", (0, (0, 0)), (.6, (0, 0)), (.82, (1, 7)), (1.6, (1, 5)), (2.4, (1, 2)), (3.4, (1, 5)), (4.3, (0, -2)), (T, (0, 0)))
    W = np.array(P.Rto); p.Rto = keys(t, (0, W), (.58, W), (.80, W + [-.020, -.010, .045]), (1.25, W + [-.012, -.005, .030]), (1.75, W + [.02, -.05, .035]), (2.3, (-.375, -.300, 1.160)), (2.9, (-.350, -.325, 1.175)), (3.35, (-.335, -.335, 1.170)), (3.75, (-.340, -.325, 1.150)), (4.30, (-.405, -.255, 1.108)), (4.60, (-.430, -.215, 1.086)), (4.9, (-.446, -.180, 1.082)), (5.6, W + [0, 0, .002]), (T, W))
    p.Rpole = keys(t, (0, P.Rpole), (1.7, P.Rpole), (2.6, (-.80, .55, -.25)), (4.2, (-.80, .55, -.25)), (5.2, P.Rpole), (T, P.Rpole), kind="firm"); p.Rflex = keys(t, (0, P.Rflex), (.6, P.Rflex), (.82, -22), (1.5, -12), (2.4, 2), (3.2, 4), (3.8, -4), (4.7, -10), (T, P.Rflex), kind="firm"); p.Rpron = keys(t, (0, P.Rpron), (1.7, P.Rpron), (2.5, 6), (3.3, 8), (4.6, 26), (T, P.Rpron), kind="firm"); p.Rdev = keys(t, (0, P.Rdev), (2.5, -4), (3.5, -2), (T, P.Rdev), kind="firm")
    # the fingers, one after the other, twice; the second time the grip stops them
    f = []
    for i in range(4):
        a, d = 2.02 + .15 * i, OPEN[i]; f.append(keys(t, (0, d), (.6, d), (.78, d - 8 - 2 * i), (1.5, d - 2), (a - .1, d), (a + .20, 74 + 3 * i), (a + .46, 4), (a + .80, 10), (a + 1.02, 58 + 3 * i), (a + 1.24, 20 + 3 * i), (3.9 + .02 * i, 30 + 4 * i), (4.8, d + 6), (5.6, d), (T, d), kind="firm"))
    p.fingR = np.stack(f, 1); p.thumbR = keys(t, (0, P.thumbR), (1.9, P.thumbR), (2.15, (30, 14)), (2.5, (6, 0)), (2.9, (24, 12)), (3.4, (14, 6)), (T, P.thumbR), kind="firm"); p.spread = keys(t, (0, 5), (.6, 5), (.8, 13), (1.6, 7), (2.2, 3), (3.5, 4), (T, 5), kind="firm")
    # the left hand: off the book, round in front of the coat, closes above the wrist bone, goes with the arm, lets go
    B = stand(m, p); R, Q = B.build(); w, el = Q[:, IDX["RightHand"]], Q[:, IDX["RightLowerArm"]]; ax = unit(w - el); G, Gh = grip(w - ax * .066, ax, np.tile(np.array([-.42, .10, -.90]), (m, 1)))
    hold = keys(t, (0, 0), (2.50, 0), (3.28, 1), (T, 1), kind="firm"); bow = np.sin(np.pi * hold ** .80); rest = on_book(B.hips, B.hipsR); near = c.ease(t, 3.05, 3.38) * (1 - c.ease(t, 4.42, 4.66)); let, home = c.ease(t, 4.40, 4.76)[:, None], c.ease(t, 5.12, 5.58)[:, None]
    to = rest * (1 - hold[:, None]) + G * hold[:, None] + np.stack([.035 * bow, -.185 * bow, .070 * bow], 1) + np.array([.42, -.10, .90]) * (.050 * (1 - near) * hold * (t < 4))[:, None]
    back = keys(t, (0, (-.24, -.33, 1.22)), (4.40, (-.24, -.33, 1.22)), (4.64, (-.17, -.42, 1.235)), (4.88, (.00, -.435, 1.225)), (5.10, (.175, -.370, 1.190)), (5.32, (.258, -.190, 1.150)), (5.55, BOOK["to"]), (T, BOOK["to"])); to = (to * (1 - let) + back * let) * (1 - home) + rest * home
    pole = unit(keys(t, (0, P.Lpole), (2.5, P.Lpole), (3.25, (.46, -.70, -.55)), (4.9, (.46, -.70, -.55)), (5.6, P.Lpole), (T, P.Lpole))); turn = np.minimum(c.ease(t, 2.52, 3.22), 1 - c.ease(t, 4.60, 5.45))
    B.arm["Left"] = dict(to=to, pole=pole, soft=.985, hand=c.mix(B.hipsR @ ON_BOOK_R, Gh, turn)); B.build(); print("left hand out of the coat", b.keep_out(B, "Left", frames=(1 - near) * (t < 4.2)))
    fl = keys(t, (0, P.fingL), (2.5, P.fingL), (2.9, (18, 22, 26, 30)), (3.18, (14, 16, 20, 24)), (3.42, (56, 60, 53, 51)), (3.60, (60, 64, 57, 55)), (4.36, (60, 64, 57, 55)), (4.62, (22, 24, 26, 30)), (5.45, P.fingL), (T, P.fingL), kind="firm"); th0 = P.thumbL + (0,); th = keys(t, (0, th0), (2.6, th0), (3.1, (4, -14, -10)), (3.46, (38, -23, -16)), (4.36, (38, -23, -16)), (4.60, (4, -14, -10)), (5.45, th0), (T, th0), kind="firm")
    B.fing["Left"] = curl("Left", fl, 1., th); B.build(); save("idle_restless", B, np.zeros((m, 2)), planted(m), False); return B


# cast ----------------------------------------------------------------------------------------------------------------------------------
def keys(t, *k, kind="soft"): return curve(t, [(a, v) for a, v in k], kind)


def cast():
    """Hand-made. She writes in the air: elbow first, two short strokes across, one long downstroke that ends the word and points where it goes."""
    n = 44; m = (n - 1) * U + 1; t = np.arange(m) / U / FPS; P = STAND; p = Pose(P); W = np.array(P.Rto); T = t[-1]; o3 = (0, 0, 0)
    # wrist: up, stroke, back, stroke, back over the head, down and away from her; the short strokes come from the forearm, the elbow stays almost where it is
    p.Rto = keys(t, (0, W), (.10, (-.505, -.120, 1.155)), (.22, (-.500, -.190, 1.400)), (.312, (-.481, -.305, 1.595)), (.412, (-.270, -.410, 1.587)), (.512, (-.389, -.474, 1.476)), (.61, (-.187, -.418, 1.483)), (.707, (-.234, -.296, 1.710)), (.785, (-.275, -.375, 1.700)), (.86, (-.300, -.590, 1.440)), (.92, (-.330, -.610, 1.200)), (.97, (-.365, -.560, 1.075)), (1.06, (-.440, -.360, 1.000)), (1.22, (-.475, -.175, 1.060)), (T, W))
    p.Rpole = keys(t, (0, P.Rpole), (.12, (-.92, .38, .05)), (.24, (-.98, .10, .02)), (.43, (-.98, .21, .22)), (.52, (-.98, .46, .53)), (.62, (-.98, -.51, .06)), (.73, (-.97, -.43, -.06)), (.80, (-.97, -.05, -.20)), (.90, (-.94, .25, -.05)), (1.05, (-.72, .70, -.20)), (T, P.Rpole), kind="firm")
    p.Rflex = keys(t, (0, P.Rflex), (.12, 14), (.24, 32), (.33, -4), (.43, 14), (.52, -8), (.62, 16), (.72, -10), (.80, -30), (.89, -10), (.95, 24), (1.06, 10), (1.22, -14), (T, P.Rflex), kind="firm")
    p.Rdev = keys(t, (0, P.Rdev), (.28, 0), (.34, -14), (.44, 12), (.52, -14), (.62, 12), (.75, -6), (.95, 4), (T, P.Rdev), kind="firm"); p.Rpron = keys(t, (0, P.Rpron), (.30, 62), (.75, 62), (.95, 40), (T, P.Rpron), kind="firm")
    pen, wide = np.array([4., 58., 72., 78.]), np.array([-6., 2., 4., 6.]); p.fingR = keys(t, (0, OPEN), (.16, (14, 34, 44, 50)), (.32, pen), (.86, pen), (1.04, wide), (1.18, (2., 6., 9., 12.)), (T, OPEN), kind="firm"); p.thumbR = keys(t, (0, P.thumbR), (.30, (28., 16.)), (.86, (28., 16.)), (1.03, (2., -4.)), (T, P.thumbR), kind="firm"); p.spread = keys(t, (0, 5.), (.3, 1.), (.87, 1.), (1.01, 14.), (T, 5.), kind="firm")
    # body: weight back for the word, forward with the last stroke
    hp = np.array(P.hips); p.hips = keys(t, (0, hp), (.18, hp + [.012, .016, -.004]), (.45, hp + [.004, -.002, -.006]), (.70, hp + [.006, .022, .000]), (.86, hp + [-.022, -.040, -.026]), (.97, hp + [-.028, -.060, -.034]), (1.22, hp + [.000, -.012, -.008]), (T, hp))
    p.hip = np.array(P.hip) + keys(t, (0, o3), (.16, (-5, 0, 0)), (.40, (1, 0, 0)), (.67, (-5, -1, 0)), (.82, (8, 2, .5)), (.95, (11, 4, 1)), (1.20, (2, 0, 0)), (T, o3)); p.chest = np.array(P.chest) + keys(t, (0, o3), (.20, (-13, -2, 1)), (.43, (2, 1, -1)), (.52, (-4, 0, 0)), (.62, (5, 2, -1)), (.73, (-10, -6, 1.5)), (.88, (15, 9, -2)), (.97, (21, 15, -3)), (1.22, (3, 2, 0)), (T, o3))
    p.head = np.array(P.head) + keys(t, (0, o3), (.20, (-7, -1, 0)), (.43, (4, -3, 0)), (.52, (0, -3, 0)), (.62, (6, -1, 0)), (.74, (2, -6, 0)), (.93, (6, 6, 0)), (1.17, (3, 2, 0)), (T, o3)); p.clavR = np.array(P.clavR) + keys(t, (0, (0, 0)), (.24, (0, 3)), (.43, (2, 5)), (.52, (2, 2)), (.62, (2, 5)), (.74, (7, -2)), (.92, (-4, 12)), (1.1, (-2, 4)), (T, (0, 0))); p.eyes = keys(t, (0, (0, 0)), (.2, (-6, 3)), (.7, (2, -3)), (.95, (0, -4)), (T, (0, 0)), kind="firm")
    # the left hand comes off the book to keep the balance and is back on it when the weight comes forward
    p.press = keys(t, (0, o3), (.14, (.004, -.010, .014)), (.34, (.055, -.045, .055)), (.70, (.065, -.035, .060)), (.98, (.002, -.006, .006)), (1.05, (.000, -.004, .000)), (1.24, (.000, -.001, .000)), (T, o3)); p.fingL = np.array(P.fingL) + keys(t, (0, 0), (.3, 9), (.75, 9), (.97, -4), (1.10, -1), (T, 0))[:, None]
    B = stand(m, p); save("cast", B, np.zeros((m, 2)), planted(m), False, {"release": .95}); return B


# strike --------------------------------------------------------------------------------------------------------------------------------
def way(phi, el):
    """direction of the chain: phi from straight ahead round to her left, el above the horizontal, degrees"""
    p, q = np.radians(phi), np.radians(el); return np.array([np.cos(q) * np.sin(p), -np.cos(q) * np.cos(p), np.sin(q)])


def carry(d, M0, M1, t, a, z):
    """frames whose Z runs along d, turned as little as possible from M0 on; the leftover twist against M1 is taken out between the times a and z"""
    n = len(d); M = np.empty((n, 3, 3)); prev, f = M0[:, 2], M0.copy()
    for i in range(n):
        w = np.cross(prev, d[i]); s, k = np.linalg.norm(w), prev @ d[i]; f = (c.exp(w / max(s, 1e-9) * np.arctan2(s, k)) @ f) if s > 1e-9 else f; M[i] = f; prev = d[i]
    x = M1[:, 0] - d[-1] * (M1[:, 0] @ d[-1]); tw = np.arctan2(np.cross(M[-1][:, 0], x) @ d[-1], M[-1][:, 0] @ x); return c.exp(d * (tw * c.ease(t, a, z))[:, None]) @ M


def strike():
    """Hand-made. Hips, trunk, shoulder, arm; the book goes round flat from her left to her right, pulls her half a step and is caught."""
    n = 37; m = (n - 1) * U + 1; t = np.arange(m) / U / FPS; T = t[-1]; P = STAND; p = Pose(P); hp = np.array(P.hips); go = np.array([0., -.34]); g3 = np.append(go, 0)
    root = go * keys(t, (0, 0), (.22, .02), (.40, .36), (.56, .66), (.76, .95), (.95, 1), (T, 1), kind="firm")[:, None]; r3 = np.concatenate([root, 0 * root[:, :1]], 1)
    H = keys(t, (0, hp), (.16, hp + [.030, .040, -.022]), (.28, hp + [.018, .022, -.044]), (.42, hp + [-.026, -.115, -.064]), (.54, hp + [-.056, -.215, -.070]), (.68, hp + g3 + [-.092, -.050, -.052]), (.80, hp + g3 + [-.082, -.075, -.048]), (.98, hp + g3 + [-.010, -.014, -.016]), (T, hp + g3)); p.hips = H - r3
    o3 = (0, 0, 0); p.hip = np.array(P.hip) + keys(t, (0, o3), (.16, (17, 1, 0)), (.26, (12, 2, -1)), (.38, (-14, 3, -3)), (.52, (-34, 3, -1)), (.68, (-42, 6, 2)), (.86, (-22, 4, 1)), (1.04, (-3, 0, 0)), (T, o3))
    p.chest = np.array(P.chest) + keys(t, (0, o3), (.20, (33, 4, 1)), (.31, (40, 5, -2)), (.42, (14, 2, -9)), (.54, (-30, -1, -5)), (.68, (-62, 13, 3)), (.80, (-52, 18, 5)), (1.02, (-9, 4, 1)), (T, o3)); p.head = np.array(P.head) + keys(t, (0, o3), (.18, (8, 2, 0)), (.34, (7, 5, -2)), (.54, (-4, 4, -2)), (.72, (-30, 9, 1)), (.92, (-16, 6, 0)), (1.08, (-1, 1, 0)), (T, o3))
    # left hand: closes on the chain, draws the book back, is drawn round by the trunk, brakes, brings it home. World places, travel in it
    p.book = 1 - c.ease(t, .0, .20); Lw = keys(t, (0, BOOK["to"]), (.054, (.264, -.137, 1.124)), (.091, (.289, -.081, 1.135)), (.19, (.40, .055, 1.140)), (.28, (.555, .19, 1.16)), (.38, (.610, .09, 1.15)), (.46, (.49, -.33, 1.12)), (.53, (.18, -.66, 1.10)), (.60, (-.13, -.77, 1.10)), (.68, (-.33, -.71, 1.12)), (.78, (-.36, -.66, 1.12)), (.88, (-.14, -.70, 1.18)), (.97, (.150, -.685, 1.212)), (1.05, (.304, -.593, 1.187)), (1.11, (.324, -.509, 1.135)), (T, np.array(BOOK["to"]) + g3)); p.Lto = Lw - r3
    p.Lpole = keys(t, (0, P.Lpole), (.20, (.50, .85, .05)), (.36, (.55, .75, -.25)), (.46, (.80, .30, -.45)), (.60, (.75, -.25, -.55)), (.78, (.70, -.40, -.50)), (.96, (.80, .10, -.45)), (T, P.Lpole), kind="firm"); p.Lflex = keys(t, (0, P.Lflex), (.12, 16), (.28, -4), (.42, -22), (.56, 6), (.70, 26), (.92, 14), (T, P.Lflex), kind="firm"); p.Lpron = keys(t, (0, P.Lpron), (.12, 18), (.34, 25), (.56, 18), (.80, 20), (1.05, 18), (T, P.Lpron), kind="firm"); p.Ldev = keys(t, (0, P.Ldev), (.14, -6), (.34, -10), (.54, 8), (.70, 14), (.98, 0), (T, P.Ldev), kind="firm")
    grab = (72, 78, 80, 80); p.fingL = keys(t, (0, P.fingL), (.035, (12, 14, 16, 18)), (.075, (16, 18, 20, 22)), (.185, grab), (.975, grab), (1.09, (10, 12, 14, 16)), (T, P.fingL), kind="firm"); p.thumbL = keys(t, (0, P.thumbL), (.07, P.thumbL), (.18, (38, 22)), (.975, (38, 22)), (1.09, (6, 2)), (T, P.thumbL), kind="firm")
    p.clavL = np.array(P.clavL) + keys(t, (0, (0, 0)), (.24, (3, -9)), (.36, (3, -8)), (.50, (1, 8)), (.64, (0, 17)), (.84, (1, 10)), (1.06, (0, 1)), (T, (0, 0)))
    W = np.array(P.Rto); p.Rto = keys(t, (0, W), (.20, W + [.05, -.08, .02]), (.38, W + [.01, -.10, .05]), (.55, W + [-.10, .10, .12]), (.70, W + [-.06, .24, .13]), (.88, W + [-.05, .14, .06]), (1.05, W + [-.01, .02, 0]), (T, W)); p.Rflex = P.Rflex + keys(t, (0, 0), (.30, 12), (.52, -10), (.72, -18), (.95, 8), (T, 0)); p.fingR = keys(t, (0, OPEN), (.5, (2, 8, 14, 18)), (.8, (6, 14, 22, 28)), (T, OPEN), kind="firm"); p.spread = keys(t, (0, 5), (.5, 12), (T, 5), kind="firm")
    p.eyes = keys(t, (0, (0, 0)), (.18, (-8, 0)), (.5, (0, 0)), (.75, (10, 2)), (1.0, (6, 4)), (T, (0, 0)), kind="firm")
    B = stand(m, p); con = np.zeros((m, 4), bool); A = np.array(STAND.footL), np.array(STAND.footR); free = lambda a: (np.repeat(J[IDX[a + "Foot"]][None], m, 0), np.repeat(np.eye(3)[None], m, 0))
    # feet: the right one opens the way, the left one is pulled after
    plan = dict(Left=[dict(t0=0, t1=.60, xy=A[0], yaw=2, pitch=[(0, 0), (.33, 0), (.46, -20), (.60, -52)]), dict(t0=.80, t1=T, xy=A[0] + go, yaw=2, pitch=[(.80, 9), (.88, 0), (T, 0)], step=.060)], Right=[dict(t0=0, t1=.21, xy=A[1], yaw=-13, pitch=[(0, 0), (.12, 0), (.21, -26)]), dict(t0=.40, t1=T, xy=A[1] + go, yaw=-13, pitch=[(.40, 12), (.47, 0), (T, 0)], step=.050)])
    for i, (a, _) in enumerate(c.SIDES): f, con[:, 2 * i:2 * i + 2] = gait.steps(a, t, *free(a), plan[a]); f["to"] -= r3; f["pole"] = B.foot[a]["pole"]; B.foot[a] = f
    print("sink", gait.sink(B, con, .995, 6, False).round(4)); print("left hand out of the coat", b.keep_out(B, "Left"), "right", b.keep_out(B, "Right"))
    R, Q = B.build(); fist = Q[:, IDX["LeftMiddleProximal"]] * .55 + Q[:, IDX["LeftHand"]] * .45 + ap(R[:, IDX["LeftHand"]] @ c.F[IDX["LeftHand"]], np.array([0, 0, .025])) + r3
    # the book: hangs, is drawn out behind her, trails the hand, overtakes it at the hit, falls and swings home in front of her legs
    rest = B.hips + r3 + ap(B.hipsR, FOLIO - J[IDX["Hips"]]); r0 = np.linalg.norm(rest[0] - fist[0]); d0, d1 = unit(rest[0] - fist[0]), unit(rest[-1] - fist[-1])
    d = unit(keys(t, (0, d0), (.09, d0), (.18, way(105, -62)), (.27, way(132, -34)), (.35, way(148, -15)), (.42, way(128, -7)), (.48, way(92, -4)), (.535, way(42, -3)), (.58, way(-6, -3)), (.635, way(-56, -5)), (.71, way(-98, -13)), (.80, way(-118, -33)), (.88, way(-108, -58)), (.96, way(-80, -68)), (1.04, way(-50, -72)), (1.13, d1), (T, d1)))
    reach = keys(t, (0, r0), (.10, r0 + .02), (.32, .43), (.86, .43), (1.00, .38), (1.13, r0), (T, r0), kind="firm")[:, None]; w = np.maximum(1 - c.ease(t, .06, .18), c.ease(t, 1.02, 1.16))[:, None]; mid = (fist + d * reach) * (1 - w) + rest * w
    # the last bit is drawn as seen from the hips: out round the leg and home, slower and slower
    h3 = B.hips + r3; home = FOLIO - J[IDX["Hips"]]; o = ap(np.swapaxes(B.hipsR, 1, 2), mid - h3) - home; o2 = keys(t, *[(q, o[int(round(q / t[1]))]) for q in (0, .60, .68, .76, .84, .88, .92)], (.99, (-.170, -.352, -.040)), (1.05, (-.015, -.275, -.040)), (1.105, (.034, -.130, -.018)), (1.16, (.012, -.028, -.003)), (T, o3))
    k = c.ease(t, .84, .92)[:, None]; mid = mid * (1 - k) + (h3 + ap(B.hipsR, o2 + home)) * k; d = unit(d * (1 - k) + unit(mid - fist) * k); v = np.linalg.norm(np.gradient(mid, axis=0), axis=1) / t[1]
    z = unit(c.smooth(-d * (1 - w) + B.hipsR[:, :, 2] * w, 1.5)); M = carry(z, B.hipsR[0], B.hipsR[-1], t, .70, 1.10); M = c.mix(M, B.hipsR, np.maximum(1 - c.ease(t, .04, .16), c.ease(t, .90, 1.18))); hit = float(t[(v * (t < .75)).argmax()])
    # the hand meets the book while it is still coming in and rides home on it
    q = B.arm["Left"]; on, free = c.ease(t, 1.06, 1.175), q["hand"]; q["to"] = q["to"] * (1 - on[:, None]) + (mid - r3 + ap(M, ON_BOOK - FOLIO)) * on[:, None] + 4 * (on * (1 - on))[:, None] * np.array([0, 0, .014]); q["hand"] = lambda Rl, K: c.mix(free(Rl, K), M @ ON_BOOK_R, on); B.build()
    for q in (.2, .3, .4, .45, .5, .55, .6, .65, .7, .8, .9, 1.0, 1.1): i = int(round(q / t[1])); print("  %.2f book %s  %.1f m/s  hand %s" % (q, np.round(mid[i] - np.append((B.hips + r3)[i, :2], 0), 2), v[i], np.round(fist[i] - np.append((B.hips + r3)[i, :2], 0), 2)))
    print("book fastest %.1f m/s at %.2f s, height %.2f" % (v[t < .75].max(), hit, mid[(v * (t < .75)).argmax(), 2])); save("strike", B, root, con, False, {"hit": round(hit, 3), "grip": .115, "let": 1.03}, folio_R=M, folio_P=mid - r3); return B


def main(names):
    for k in names: globals()[k]()


if __name__ == "__main__": main(sys.argv[1:] or ["idle", "idle_restless", "walk", "run", "roll", "cast", "strike"])
