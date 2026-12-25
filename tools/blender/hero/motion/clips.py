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
BOOK = dict(to=(.318, .016, 1.070), pole=(.50, .86, 0.), flex=2.4, dev=-11.3, pron=-23.7)  # the left hand when it is near the book but not on it
CLOSED = -2.5  # the glove's fingers lie side by side, not spread like a cut-out
OPEN, LAID, BESIDE = (8., 16., 24., 30.), (5.1, 7.4, 5.2, 6.8), (6., -24., -30.)  # fingers of the free right hand; of the left one flat on the cover, its thumb beside it
FOLIO = c.FOLIO  # middle of the finished book where it hangs in the rest pose
ON_BOOK, ON_BOOK_R = np.array([.2990, .0223, 1.0638]), b.hand_frame("Left", (-.0226, -.5062, -.8621), (-.9481, .2844, -.1422))  # palm and fingers flat on the outer cover, fitted to the finished mesh of glove and book


def on_book(hips, hipsR): return hips + ap(hipsR, ON_BOOK - J[IDX["Hips"]])


def arm(B, side, to, pole, flex=0., dev=0., pron=0., soft=.985):
    n = B.n; to, pole = np.broadcast_to(np.asarray(to, float), (n, 3)).copy(), np.broadcast_to(np.asarray(pole, float), (n, 3)).copy()
    B.arm[side] = dict(to=to, pole=pole, soft=soft, hand=lambda Rl, K: hand_from_arm(side, Rl, flex, dev, pron))


def hands(B, right=OPEN, left=LAID, spread=5., rthumb=(12., 4.), lthumb=BESIDE, lspread=CLOSED):
    B.fing["Right"] = curl("Right", right, spread, rthumb); B.fing["Left"] = curl("Left", left, lspread, lthumb)


def period_t(n): return np.arange(n) / n


# standing ------------------------------------------------------------------------------------------------------------------------------
class Pose(dict):
    """named controls of the standing figure; every value may be a number, a vector or a curve over the frames"""
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__

    def __add__(s, o): return Pose({**s, **o})


STAND = Pose(hips=(.030, .014, 1.0375), hip=(7., 0., -2.8), chest=(-1., 1.5, .4), head=(-9., 3.0, 1.0), poke=10., bow=0., clavL=(-1., 0.), clavR=(-.5, 0.),
             footL=(.108, .070), yawL=2., footR=(-.137, -.040), yawR=-13., kneeL=(.16, -1., 0.), kneeR=(-.30, -1., 0.),
             **{"R" + k: v for k, v in WET.items()}, **{"L" + k: v for k, v in BOOK.items()}, fingR=OPEN, fingL=LAID, spread=5., thumbR=(12., 4.), thumbL=BESIDE, eyes=(0., 0.), jaw=0., book=1., press=(0., 0., 0.))


def lay_on_book(B, w=1., press=(0., 0., 0.)):
    """left hand on the outer cover, w = how much; it goes with the hips like the book does"""
    q = B.arm["Left"]; w = np.broadcast_to(np.asarray(w, float), (B.n,)); free = q["hand"]; q["to"] = q["to"] * (1 - w[:, None]) + (on_book(B.hips, B.hipsR) + ap(B.hipsR, np.broadcast_to(np.asarray(press, float), (B.n, 3)))) * w[:, None]; q["hand"] = lambda Rl, K: c.mix(free(Rl, K), B.hipsR @ ON_BOOK_R, w)


def stand(n, p=STAND):
    """both feet planted in p's places; lift/pitch of the feet may be curves"""
    B = Body(n); f = lambda v, d: np.broadcast_to(np.asarray(v, float), (n, d)).copy(); B.hips = f(p.hips, 3); h, t, k = f(p.hip, 3), f(p.chest, 3), f(p.head, 3); B.hipsR, B.chest, B.head = ypr(*h.T), ypr(*t.T), ypr(*k.T)
    B.poke = np.broadcast_to(np.asarray(p.poke, float), (n,)).copy(); B.bow = np.broadcast_to(np.asarray(p.get("bow", 0.), float), (n,)).copy(); B.clav = {"Left": f(p.clavL, 2), "Right": f(p.clavR, 2)}
    for a in "LR":
        s = "Left" if a == "L" else "Right"; A, R, toe = b.foot_flat(s, f(p["foot" + a], 2), p["yaw" + a], p.get("pitch" + a, 0.), p.get("lift" + a, 0.)); B.foot[s] = dict(to=A, R=R, toe=toe, pole=unit(ap(c.rot(Z, h[:, 0] * .5), f(p["knee" + a], 3))), soft=.997)
        arm(B, s, p[a + "to"], p[a + "pole"], p[a + "flex"], p[a + "dev"], p[a + "pron"])
    lay_on_book(B, p.book, p.press)
    hands(B, f(p.fingR, 4), f(p.fingL, 4), p.spread, f(p.thumbR, 2), f(p.thumbL, 3)); B.eyes = f(p.eyes, 2); B.jaw = np.broadcast_to(np.asarray(p.jaw, float), (n,)).copy(); return B


def planted(n): return np.ones((n, 4), bool)


def idle():
    """Hand-made on the sway of a person standing still (100STYLE Neutral_ID). Twice in a round the book drags her left side down, slowly; she notices and takes it back, hips first, with a breath. The ribs come after the hips and tilt against them, so the head stays where it is; the right hand comes last."""
    n = 216; m = n * U; t = np.arange(m) / m; T = n / FPS; s = t * T; a0, _ = source.style_cut("Neutral", "ID"); k = source.Take("Neutral_ID", "style100", a0 + 60, a0 + 60 + int(T * 60) + 2, turn=0); per = lambda x: source.fourier(source.period(x, 0, len(x) - 1, 480), m, 7); lim = lambda x, r: r * np.tanh((x - x.mean(0)) / r)
    sway = lim(per(k.hips), [.007, .006, .002]) * .8; hip = lim(per(b.angles(k.hipsR)), 1.2) * .5; ch = lim(per(b.angles(k.chest)), 1.5) * .3; hd = lim(per(b.angles(k.headR)), 2.5) * .45; loop = lambda *q: curve(s, q, "firm", T)
    drag = lambda late: curve(s - late, [(0, 0), (.9, .16), (2.0, .62), (2.95, 1), (3.08, 1), (3.42, -.16), (3.80, 0), (4.5, .12), (5.4, .50), (6.15, .74), (6.27, .74), (6.60, -.12), (7.0, 0)], "firm", T)
    air = loop((0, .55), (1.4, .02), (2.6, 0), (3.55, 1.2), (3.80, 1.15), (5.3, .02), (5.7, 0), (6.65, 1.0), (6.90, .95)); lift = np.roll(air, int(.06 * FPS * U)); d0, d1, d2 = drag(0), drag(.15), drag(.18); hitch = loop((0, 0), (3.12, 0), (3.50, 1), (3.95, 0), (6.32, 0), (6.68, .7), (7.10, 0)); z = np.zeros(m); P = STAND; p = Pose(P); on = lambda x, *q: np.array(x) + np.stack(np.broadcast_arrays(*q), 1)
    p.hips = on(P.hips, .045 * d0, .006 * d0, -.0065 * d0 + .0025 * air) + sway; p.hip = on(P.hip, 1.8 * d0, .15 * air, -3.8 * d0) + hip; p.chest = on(P.chest, -1.2 * d1, 1.0 * d1 - 2.6 * air, 5.2 * d1) + ch; p.bow = 9.0 * drag(.07)
    look = loop((0, 0), (1.25, 0), (1.62, -11), (2.65, -9), (3.15, 1), (4.5, 1), (4.84, 10), (5.85, 8.5), (6.35, 0)); nod = loop((0, 0), (1.25, 0), (1.66, 5), (2.65, 4.5), (3.2, -2), (3.8, 0), (4.5, 0), (4.88, -2.5), (5.85, -2), (6.4, 0)); p.head = on(P.head, look, nod + .35 * air, -.5 * d1) + hd  # down to the hand that is not hers, then to a sound
    p.clavL = on(P.clavL, 4.6 * lift - 3.4 * d2 + 4.0 * hitch, .5 * lift + 1.5 * d2); p.clavR = on(P.clavR, 4.8 * lift, .8 * lift)
    f = np.stack([curve(t, [(0, 0), (.10 + .03 * i, .6), (.35 + .02 * i, 0), (.60 + .035 * i, 1), (.78 + .02 * i, .1)], "firm", 1.0) for i in range(4)], 1); p.fingR = np.array(P.fingR) + f * [7, 12, 14, 13]; p.press = np.stack([z, -.0015 * hitch, .004 * hitch], 1)
    p.eyes = np.stack([loop((0, 0), (1.16, 0), (1.22, -12), (2.60, -7), (2.66, 3), (4.38, 2), (4.44, 13), (5.2, 6), (5.26, 10), (5.8, 8), (5.86, 0)), loop((0, 0), (1.16, 0), (1.22, 9), (2.60, 8), (2.66, 0), (4.38, 0), (4.44, -2), (5.8, 1), (5.86, 0))], 1)
    still = lambda v: v - v[0]
    for q, v in p.items():  # frame 0 is the standing pose itself: the one-shots start and end there
        if isinstance(v, np.ndarray) and len(v) == m: p[q] = still(v) + np.asarray(STAND[q])
    # the right arm hangs on its shoulder by a slow spring and comes a quarter of a second late
    B = stand(m, p); Q = B.build_torso()[1][:, IDX["RightUpperArm"]]; go = Q - Q[0]; lag = spring(go, .95, .55, 1 / FPS / U, True); drift = c.noise(m, .35, 5, T / m, True, 3) * [.012, .012, .008]
    arm(B, "Right", np.array(P.Rto) + still(lag * [1, 1, 1.15] + drift), P.Rpole, flex=P.Rflex + still(420 * (go - lag)[:, 2] + 1.5 * np.roll(air, int(.08 * m))), dev=P.Rdev, pron=P.Rpron + still(1.5 * np.roll(air, int(.08 * m)))); save("idle", B, np.zeros((m, 2)), planted(m), True); return B


# walk ----------------------------------------------------------------------------------------------------------------------------------
STEP = [(0, 15), (.05, 8), (.105, 0), (.35, 0), (.43, -5), (.50, -14), (.56, -28), (.61, -45), (.66, -57), (.73, -50), (.81, -26), (.90, 1), (.96, 12)]


def walk():
    """CMU 07_08, a slow walk with a long stride. A full glass: bounce made small, head level, right arm carried, left hand by the book."""
    N, stride = 35, 1.54; m = N * U; S = gait.Stride("07_08", 25, 170, 98, m, a=2); ph = period_t(m); w = 2 * np.pi * ph; B = Body(m)
    osc = S.hips * [.62, .55, 0]; osc[:, 2] = -.0085 * np.cos(2 * (w - .10)); B.hips = J[IDX["Hips"]] + osc + [.004, .0, -.037]  # height: a plain wave, lowest just after the heel comes down
    A = S.hipsA - S.hipsA.mean(0); B.hipsR = ypr(A[:, 0] * .95, 2.0 + A[:, 1] * .6, A[:, 2] * .55 - .6)
    C = S.chest - S.chest.mean(0); B.chest = ypr(C[:, 0] * .45, 1.5 + C[:, 1] * .35, C[:, 2] * .35 + .4); H = S.head - S.head.mean(0); B.head = ypr(H[:, 0] * .25 - 1, 2.5 + H[:, 1] * .15, H[:, 2] * .2); B.poke[:] = 10
    give = curve(ph, [(0, .10), (.09, .85), (.14, 1), (.26, .55), (.38, 0), (.47, -.12), (.54, 0), (.62, .22), (.75, 0), (.92, -.1)], "firm", 1.0); late = lambda x, f: np.roll(x, int(round(f * U))); B.hips[:, 2] -= .0125 * give; B.hipsR = B.hipsR @ c.rot(Y, 2.0 * give); B.chest = B.chest @ c.rot(Y, 2.6 * late(give, .7)); B.clav["Left"] = np.stack([-1 - 4.0 * late(give, 1.2), 1.5 * late(give, 1.2)], 1)  # the weight of the book: her left side gives when that foot takes her, and is back when the other one passes
    con = gait.feet(B, S, stride, 0, .61, osc[:, 1], line=.060, out=.012, yaw=3.0, pitch=STEP, lift=.92); print("sink", gait.sink(B, con, .995, 14).round(4), "raised", B.low); h_ = B.hips[:, 2]; B.hips[:, 2] = h_.min() + (h_ - h_.min()) * .70  # what the long step takes from her height she does not take back in full: a tired knee stays bent, the head stays level
    gait.reach_limit(B, con, .992)
    for a, sx in c.SIDES: B.foot[a]["pole"] = unit(ap(ypr(A[:, 0] * .4), np.array([sx * .10, -1., 0])))
    # right arm: hangs on the trunk by a slow spring, so it comes late and does not swing
    up = B.hips[:, 2] - B.hips[:, 2].mean(); base = np.array([-.455, -.250, 1.075]); body = np.stack([osc[:, 0] * .5, osc[:, 1] * .3, up * .9], 1); lag = spring(body, 1.6, .55, 1 / FPS / U, True); arm(B, "Right", base + lag, WET["pole"], flex=-8 + 160 * (body - lag)[:, 2], dev=4, pron=30)
    arm(B, "Left", BOOK["to"], BOOK["pole"]); lay_on_book(B)
    hands(B); root = np.stack([0 * ph, -stride * ph], 1); save("walk", B, root, con, True); return B


# run -----------------------------------------------------------------------------------------------------------------------------------
STRIDE = [(0, 8), (.07, 9), (.11, 0), (.20, 0), (.28, -22), (.36, -50), (.41, -60), (.53, -44), (.64, -38), (.74, -56), (.82, -36), (.90, -8), (.96, 5)]


def run():
    """CMU 16_45 without the athlete: low heels, upright, right arm held out, left hand on the book. The shoulders turn against the hips and come late, the book drags the left one down at every landing."""
    N, stride = 20, 2.80; m = N * U; S = gait.Stride("16_45", 48, 131, 90, m, a=2, keep=.25); ph = period_t(m); w = 2 * np.pi * ph; B = Body(m); late = lambda x, f: np.roll(x, int(round(f * U)), 0); loop = lambda *q: curve(ph, q, "firm", 1.0)
    osc = S.hips * [.8, .8, .80]; B.hips = J[IDX["Hips"]] + osc + [.004, .0, -.055]; give = loop((0, 0), (.08, .1), (.19, 1), (.33, .3), (.46, -.15), (.58, 0), (.69, .35), (.82, 0)); dip = loop((.07, 0), (.20, 1), (.38, -.35), (.57, 0), (.70, .9), (.88, -.35))
    A = S.hipsA - S.hipsA.mean(0); B.hipsR = ypr(-A[:, 0], 6.0 + A[:, 1] * .7, A[:, 2] * .7 - .8 + 1.0 * give); B.hips[:, 2] -= .003 * give
    C = S.chest - S.chest.mean(0); B.chest = ypr(late(C[:, 0], 1.5) * .62, 7.5 + C[:, 1] * .7 + 1.2 * late(dip, 1), C[:, 2] * .5 + .4 + 3.0 * late(give, .5)); H = S.head - S.head.mean(0); B.head = ypr(H[:, 0] * .3 - 1, 4 + H[:, 1] * .4, H[:, 2] * .3); B.poke[:] = 11
    B.clav["Left"] = np.stack([-1 - 4.5 * late(give, 1), 2 * late(give, 1)], 1); B.clav["Right"] = np.stack([-.5 - 2.5 * late(dip, .5), 0 * ph], 1)
    con = gait.feet(B, S, stride, .07, .36, osc[:, 1], line=.050, out=.020, yaw=2.0, pitch=STRIDE, lift=.74, flat=(.11, .21), clear=.03, carry=.07); print("sink", gait.sink(B, con, .985, 3).round(4), "raised", B.low); gait.reach_limit(B, con, trail=[(0, .985), (.05, .985), (.13, .977), (.20, .958), (.27, .925), (.34, .880), (.41, .83), (.48, .80), (.56, .985), (1, .985)])
    for a, sx in c.SIDES: B.foot[a]["pole"] = unit(ap(ypr(A[:, 0] * .4), np.array([sx * .10, -1., 0])))
    # the right arm is carried by its shoulder and does not swing; at every landing it sinks, the wrist after it, the fingers last
    Q = B.build_torso()[1][:, IDX["RightUpperArm"]]; go = Q - Q.mean(0); arm(B, "Right", np.array([-.500, -.215, 1.140]) + go * [.8, .5, 1] - np.stack([0 * ph, 0 * ph, .018 * late(dip, 1.)], 1), (-.70, .68, -.22), flex=-7 + 11 * late(dip, 2.5), dev=4, pron=34)
    arm(B, "Left", BOOK["to"], BOOK["pole"]); thigh = 1 - ease(np.abs((ph - .89 + .5) % 1 - .5), 0, .27); lay_on_book(B, 1., np.stack([.004 * thigh, 0 * ph, .003 * thigh], 1))  # the left thigh comes up under the book
    hands(B, right=np.array([14., 24., 32., 38.]) + np.stack([late(dip, 3.) * q for q in (6, 8, 9, 9)], 1)); root = np.stack([0 * ph, -stride * ph], 1); save("run", B, root, con, True); return B


# roll ----------------------------------------------------------------------------------------------------------------------------------
def tucked(H, thigh, shin, w, sx, hip, knee, out=(12, 4)):
    """draws a leg up to the body: angles of hip and knee go from the captured ones to (hip, knee) by the share w; H = frame of the hips"""
    ang = lambda d: np.degrees(np.arctan2(-d[:, 1], -d[:, 2])); side = lambda d: np.degrees(np.arcsin(np.clip(d[:, 0], -1, 1)))
    way = lambda p, x: (lambda p, x: np.stack([np.sin(x), -np.sin(p) * np.cos(x), -np.cos(p) * np.cos(x)], 1))(np.radians(p), np.radians(x))
    a, b_ = ap(T_(H), thigh), ap(T_(H), shin); p = (ang(a) + 90) % 360 - 90; k = (p - ang(b_) + 60) % 360 - 60; to = lambda x, y: x + (y - x) * w
    p, k = to(p, hip), to(k, knee); return ap(H, way(p, to(side(a), sx * out[0]))), ap(H, way(p - k, to(side(b_), sx * out[1])))


def roll():
    """CMU 128_11 mirrored, so that she goes over the left shoulder; faster down than up; right arm hand-made, held up out of the dirt; body laid on the ground. She comes up through a narrow lunge, the trunk upright first, and then stands a moment until the coat has fallen."""
    import check
    n = 36; m = (n - 1) * U + 1; one_s = FPS * U; t = np.arange(m) / one_s; s0 = 24; k = source.Take("128_11", "cmu", s0, 262, mirror=True)
    src = c.firm([0, .17, .36, .52, .64, 1.0], np.array([24, 62, 104, 138, 166, 214.]) - s0)(np.minimum(t, 1)); when = lambda f: float(np.interp(f - s0, src, t)); lo = np.floor(src).astype(int); fr = src - lo; e3 = lambda x, a, b_: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b_ - a), 0, 1))
    at = lambda x: x[lo] * (1 - fr).reshape((-1,) + (1,) * (x.ndim - 1)) + x[lo + 1] * fr.reshape((-1,) + (1,) * (x.ndim - 1)); rat = lambda R: c.mat(at(c.quat(c.smooth_rot(R, 1.5))))
    # place: the left foot lands where it stands in the idle pose; the drift to the side is taken out
    end = np.array([0., -3.70]); land = k.leg["Left"]["ankle"][172 - s0:200 - s0].mean(0); o = np.array([STAND.footL[0], end[1] + STAND.footL[1], 0]) - land * [1, 1, 0]; side = k.hips[0, 0] + o[0]; drift = np.stack([side * (1 - c.ease(t, .1, .75)), 0 * t, 0 * t], 1); W = lambda x: at(x) + o - drift
    rise, square, last = e3(t, .64, 1.0), e3(t, .49, .76), e3(t, .95, t[-1])[:, None]; start = 1 - c.ease(t, -.04, .17); foot_h = J[IDX["LeftFoot"]][2] - .09; up = foot_h * np.maximum(1 - c.ease(t, .10, .32), c.ease(t, .54, .72)) + .05 * start; hips = W(k.hips) + np.stack([0 * t, 0 * t, J[IDX["Hips"]][2] - J[IDX["LeftUpperLeg"]][2] + up], 1)
    root = np.stack([0 * t, curve(t, [(0, 0), (.10, -.34), (.26, -1.06), (.50, -2.34), (.70, -3.12), (.86, -3.54), (1, end[1])], "firm")], 1); r3 = np.concatenate([root, 0 * t[:, None]], 1)
    B = Body(m); low = Pose(hips=(.030, .002, .990), hip=(5., 6., -2.6), chest=(-3., 11., .4), head=(-9., 5., 1.)); one = lambda v: np.repeat(ypr(*v), m, 0); low = Pose({q: np.array(v) * (1 - last * .85) + np.array(STAND[q]) * last * .85 for q, v in low.items()}); low_ = lambda q: ypr(*low[q].T)
    B.hipsR, B.chest, B.head = c.mix(rat(k.hipsR), low_("hip"), square), c.mix(c.mix(rat(k.chest), one((-10, 30, 0)), start * .8), low_("chest"), square), c.mix(c.mix(rat(k.headR), one((-6, 14, 0)), start * .8), low_("head"), square); B.poke[:] = 6 + 4 * rise
    B.hips = (hips - r3) * (1 - rise[:, None]) + low.hips * rise[:, None]; B.hips[:, 0] += (.06 - B.hips[:, 0]) * e3(t, .46, .74) * (1 - rise); lunge = keys(t, (0, .27), (.60, .27), (.66, .462), (.70, .500), (.735, .525), (.78, .60), (.86, .84), (.94, .97), (1.0, .99), kind="firm"); B.hips[:, 2] += (lunge - B.hips[:, 2]) * e3(t, .60, .70) * (t < 1)
    # the captured man goes over with long legs, a judo fall. She makes herself small: back round, chin on the chest, knees drawn up as soon as each foot is off the ground
    ball = c.ease(t, .10, .30) * (1 - c.ease(t, .50, .68)); B.hipsR, B.chest, B.head = B.hipsR @ c.rot(X, -14 * ball), B.chest @ c.rot(X, 16 * ball), B.head @ c.rot(X, 14 * ball)
    fold = np.degrees(c.log(T_(B.hipsR) @ B.chest)[:, 0])  # how far the back is bent: the knees stop a hand's breadth in front of the chest, there is room for the arms between
    small = dict(Right=c.ease(t, .11, .33) * (1 - c.ease(t, .49, .67)), Left=c.ease(t, .215, .39) * (1 - c.ease(t, .46, .62)))
    # arms: the left one from the capture, the right one drawn in and held off in front of the chest
    R, P = B.build_torso(); arms = {}
    for a, sx in c.SIDES: q = k.arm[a]; A = P[:, IDX[a + "UpperArm"]]; K = A + unit(at(q["up"])) * c.LEN[a + "UpperArm"]; E = K + unit(at(q["lo"])) * c.LEN[a + "LowerArm"]; arms[a] = (A + c.smooth(E - A, 4), c.smooth(unit(K - (A + E) / 2), 4))
    w = np.maximum(e3(t, .58, .82), 1 - e3(t, -.02, .15))[:, None]; pole = unit(unit(arms["Left"][1]) * (1 - w) + unit(np.array(BOOK["pole"])) * w); arm(B, "Left", arms["Left"][0], pole, flex=8, dev=3, pron=20); off = np.concatenate([.03 * (1 - w), -.04 * (1 - w), .06 * (1 - w)], 1); lay_on_book(B, w[:, 0], off)
    cto = keys(t, (0, (-.44, -.20, 1.13)), (.14, (-.30, -.37, 1.26)), (.30, (-.25, -.40, 1.56)), (.44, (-.27, -.40, 1.66)), (.56, (-.31, -.36, 1.74)), (.66, (-.36, -.38, 1.62)), (.76, (-.43, -.36, 1.38)), (.88, (-.49, -.24, 1.18)), (1.0, (-.47, -.18, 1.11))); cpole = keys(t, (0, (-.70, .60, -.30)), (.18, (-.60, .0, -.80)), (.36, (-.25, -.10, -1.)), (.47, (-.75, -.45, -.35)), (.62, (-.85, -.30, -.20)), (.80, (-.70, .40, -.50)), (1., (-.62, .74, -.25)), kind="firm")
    cpole = cpole + (e3(t, .45, .60) * (1 - e3(t, .60, .78)))[:, None] * [-.55, .05, .05]  # elbow out of the way while the right knee comes past
    arm(B, "Right", np.array(WET["to"]) + [0, -.03, -.06], WET["pole"], flex=keys(t, (0, -8), (.25, 14), (.55, 22), (.75, -6), (1, -8), kind="firm"), dev=4, pron=keys(t, (0, 28), (.25, 50), (.6, 50), (1, 28), kind="firm")); B.arm["Right"] |= dict(cto=cto, cpole=cpole, cw=1 - c.ease(t, .84, 1.0))
    hands(B, right=keys(t, (0, OPEN), (.2, (24, 34, 42, 48)), (.6, (14, 24, 32, 38)), (1, OPEN), kind="firm"), left=keys(t, (0, LAID), (.2, (12, 14, 16, 18)), (.6, (14, 18, 22, 26)), (1, LAID), kind="firm"), lthumb=keys(t, (0, BESIDE), (.2, (16, 10, 0)), (.7, (16, 10, 0)), (1, BESIDE), kind="firm"))
    # feet
    con = np.zeros((m, 4), bool); T = t[-1]; ls = k.leg["Left"]["ankle"][42 - s0:64 - s0].mean(0) + o; rs = k.leg["Right"]["ankle"][:12].mean(0) + o; dx = lambda q: float(np.interp(q, t, drift[:, 0])); tq = k.leg["Right"]["toe"][172 - s0:190 - s0].mean(0) + o
    plan = dict(Left=[dict(t0=when(38), t1=when(74), xy=(ls[0] - dx(.12), ls[1]), yaw=0, pitch=[(0, 14), (when(38), 10), (when(45), 0), (when(56), 0), (when(66), -26), (when(74), -62)]), dict(t0=when(166), t1=T, xy=(STAND.footL[0], end[1] + STAND.footL[1]), yaw=2, pitch=[(when(160), 10), (when(166), 8), (when(174), 0), (T, 0)])],
                Right=[dict(t0=0, t1=when(50), xy=(rs[0] - dx(.02), rs[1]), yaw=0, pitch=[(0, -12), (when(40), -34), (when(50), -62)]), dict(t0=.735, t1=.80, xy=(-.025, end[1] + .82), yaw=-4, pitch=[(.735, -57), (.80, -66)]), dict(t0=1.02, t1=T, xy=(STAND.footR[0], end[1] + STAND.footR[1]), yaw=-13, pitch=[(.98, 6), (1.02, 5), (1.07, 0), (T, 0)], step=.10)])
    def folded(A, th, sh, f):
        """the right leg while she comes round: it folds and lies down on its outer side, the shin crosswise in front of her seat; as the hips rise over the knee the shin swings round behind her"""
        Lt, Ls = c.LEN["RightUpperLeg"], c.LEN["RightLowerLeg"]; to, fro = c.ease(t, .44, .54)[:, None], c.ease(t, .665, .735)[:, None]; knee = np.array([-.165, end[1] + .29, .072])
        u = unit(th * (1 - to) + unit(keys(t, (.44, (-.60, -.30, .74)), (.50, (-.72, -.50, .48)), (.56, (-.78, -.62, .03)), (.60, (-.72, -.62, -.30)), (.66, (-.50, -.56, -.66)))) * to); g = c.ease(t, .575, .645)[:, None]; K = A + unit(u * (1 - g) + unit(knee - A) * g) * Lt
        v = unit(sh * (1 - to) + unit(keys(t, (.44, (.80, -.55, -.24)), (.52, (.93, -.30, -.12)), (.585, (.98, .10, -.05)), (.63, (.80, .58, .0)), (.66, (.60, .80, .06)), (.70, (.38, .90, .24)), (.74, (.24, .90, .36)))) * to); E = K + v * Ls
        ax = unit(np.cross(u, v)); Rs = np.stack([ax, np.cross(-v, ax), -v], -1) @ c.rot(X, np.full(m, 24.)); inn = to * (1 - fro); r = c.log(T_(f["R"]) @ Rs); f["R"] = f["R"] @ c.exp(r * inn); f["to"] = f["to"] * (1 - inn) + E * inn; f["toe"] = f["toe"] * (1 - inn[:, 0]); return unit(K - (A + f["to"]) / 2), inn
    def legs():
        """captured leg on the hips as they are now, planted where the plan says"""
        for i, (a, sx) in enumerate(c.SIDES):
            q = k.leg[a]; A = B.hips + r3 + ap(B.hipsR, J[IDX[a + "UpperLeg"]] - J[IDX["Hips"]]); shin = unit(at(q["shin"])); th, sh = tucked(B.hipsR, unit(at(q["thigh"])), shin, small[a], sx, np.clip((130 if a == "Left" else 135) - fold, 55, 118), 122); K = th * c.LEN[a + "UpperLeg"]; E = K + sh * c.LEN[a + "LowerLeg"]; with_ = np.cross(shin, sh); with_ = c.exp(unit(with_ + 1e-9) * np.arctan2(np.linalg.norm(with_, axis=1), (shin * sh).sum(1))[:, None]); Rf = c.smooth_rot(k.r(a + "Foot"), 1.5); w = slice(172 - s0, 200 - s0) if a == "Left" else slice(0, 10); R0 = Rf[w][len(Rf[w]) // 2]
            f, cc = gait.steps(a, t, A + E, with_ @ c.mat(at(c.quat(Rf @ R0.T))), plan[a]); d_ = unit(f["to"] - A); bend = unit(np.stack([0 * t + sx * .16, d_[:, 2], -d_[:, 1]], 1)); e_ = c.ease(t, .46, .60)[:, None]; side_ = unit(unit(K - E / 2) * (1 - e_) + bend * e_)
            if a == "Right": way, inn = folded(A, th, sh, f); side_ = unit(side_ * (1 - inn) + way * inn)
            f["pole"] = unit(c.smooth(side_, 2)); f["to"] = f["to"] - r3; B.foot[a] = f; con[:, 2 * i:2 * i + 2] = cc
    # lay the body on the ground: between the shoulder touching (t1) and the foot taking over (t2) it neither sinks in nor hovers; she goes down and comes up in one swing before and after
    # The left hand is down before the feet have left the ground: its outer edge stands on one spot until the shoulder has taken over.
    down = c.ease(t, .145, .200) * (1 - c.ease(t, .275, .37)); lies = c.ease(t, .145, .200) * (1 - c.ease(t, .37, .45)); spot = np.array([-.17, -1.47]); parts = dict(hand=("LeftHand",) + tuple("Left" + f for f in c.FINGERS), fore=("LeftLowerArm",), upper=("LeftUpperArm",)); HL = B.arm["Left"]["to"]; HL[:, :2] += (spot - root - HL[:, :2]) * down[:, None]; B.arm["Left"]["pole"] = unit(B.arm["Left"]["pole"] + (c.ease(t, .20, .29) * (1 - c.ease(t, .35, .43)))[:, None] * [.25, 0, .85])
    i0, i1, i2, i3 = [int(round(x * one_s)) for x in (.05, .30, .50, .70)]; lift = {"Left": np.zeros(m), "Right": np.zeros(m)}; z0 = B.hips[:, 2].copy(); low_by = np.zeros(m)
    for turn in range(8):
        legs()
        for a, _ in c.SIDES: B.foot[a]["to"][:, 2] += lift[a]
        B.build(); miss = gait.knees_up(B, .065); R, P = B.build(); q = check.lows(R, P, 6); a_ = check.lows(R, P, 2, parts); g = np.min([q[b_] for b_ in ("trunk", "head", "legL")] + [q["legR"] + .06 * c.ease(t, .54, .60)] + [a_["upper"] - .006 + .012 * lies, a_["fore"] - .006 + .10 * lies], 0); want = low_by + .024 - g;  # a coat of thick wool lies between her and the ground, most of it round the shoulder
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
    n = 190; m = (n - 1) * U + 1; t = np.arange(m) / U / FPS; q = c.smooth(np.interp(t, [0, 1.55, 2.05, 4.35, 5.05, 5.65, 6.15, t[-1]], [0, 1.55, 1.70, 4.00, 4.30, 5.00, 5.80, 6.40]), 5); q[0], q[-1] = 0, 6.4  # she looks away longer than she wants to, and holds the arm longer than she needs to
    T = 6.4; P = STAND; p = Pose(P); hp = np.array(P.hips); add = lambda k, *v, kind="soft": np.array(P[k]) + keys(q, *v, kind=kind); o3 = (0, 0, 0); air = .5 - .5 * np.cos(2 * np.pi * np.clip(q - 4.4, 0, 2) / 2)
    p.hips = add("hips", (0, o3), (.44, (-.002, 0, .001)), (.74, (.022, .008, -.003)), (1.40, (.024, .006, -.005)), (1.62, (.021, .004, -.004)), (2.2, (-.002, -.004, -.002)), (3.2, (-.004, -.012, -.006)), (4.0, (-.012, -.010, -.008)), (4.7, (-.006, -.004, -.004)), (5.5, (.002, 0, 0)), (T, o3)); p.hip = add("hip", (0, o3), (.45, o3), (.74, (13, .5, 1.6)), (1.4, (12, .5, 1.8)), (1.62, (10.5, .5, 1.4)), (2.25, (-1, .5, 0)), (3.3, (-7, 1, 0)), (4.2, (-12, 1, .4)), (4.5, (-12, 1, .3)), (5.1, (-4, 0, 0)), (5.8, (0, 0, 0)), (T, o3))
    p.chest = add("chest", (0, o3), (.50, o3), (.77, (28, -2, -1)), (1.45, (25, -1, 0)), (1.62, (22, 0, 0)), (2.25, (-3, 2, 0)), (3.2, (-15, 5, 0)), (4.1, (-26, 6, 1)), (4.45, (-27, 6, 1)), (5.05, (-9, 2, 0)), (5.7, (1, -.5, 0)), (T, o3)); p.head = add("head", (0, o3), (.53, o3), (.60, (12, 0, 0)), (.77, (75, -2, 1)), (.85, (78, -3, 1)), (.96, (76, -2, 1)), (1.45, (74, 0, 1)), (1.60, (71, 0, 1)), (2.05, (4, 6, 0)), (2.35, (-14, 13, -1)), (3.3, (-20, 15, -2)), (4.3, (-20, 14, -2)), (4.9, (-8, 6, 0)), (5.5, (2, -1, 0)), (T, o3), kind="firm")
    p.eyes = keys(q, (0, (0, 0)), (.44, (0, 0)), (.50, (24, 0)), (.74, (16, 0)), (.95, (6, -2)), (1.12, (6, -2)), (1.16, (-6, 2)), (1.36, (-6, 2)), (1.40, (8, 0)), (1.60, (8, 0)), (1.70, (-22, 4)), (2.0, (-20, 8)), (2.3, (-12, 14)), (4.4, (-12, 14)), (4.9, (0, 4)), (T, (0, 0)), kind="firm"); p.poke = keys(q, (0, 10), (.55, 10), (.76, 5), (1.5, 6), (2.3, 13), (4.4, 13), (5.4, 9), (T, 10), kind="firm")
    p.clavL = add("clavL", (0, (0, 0)), (.6, (0, 0)), (.80, (4, -2)), (1.6, (3, 0)), (2.4, (0, 2)), (3.3, (1, 14)), (4.2, (0, 17)), (4.9, (0, 4)), (T, (0, 0))); p.clavR = add("clavR", (0, (0, 0)), (.6, (0, 0)), (.82, (1, 7)), (1.6, (1, 5)), (2.4, (1, 2)), (3.4, (1, 5)), (4.3, (0, -2)), (T, (0, 0)))
    W = np.array(P.Rto); p.Rto = keys(q, (0, W), (.58, W), (.80, W + [-.020, -.010, .045]), (1.25, W + [-.012, -.005, .030]), (1.75, W + [.02, -.05, .035]), (2.2, (-.440, -.265, 1.165)), (2.6, (-.520, -.250, 1.255)), (2.9, (-.520, -.265, 1.290)), (3.28, (-.375, -.330, 1.215)), (3.55, (-.340, -.330, 1.155)), (3.80, (-.340, -.325, 1.145)), (3.86, (-.382, -.318, 1.182)), (3.95, (-.342, -.324, 1.142)), (4.10, (-.352, -.314, 1.136)), (4.14, (-.392, -.300, 1.168)), (4.20, (-.372, -.292, 1.124)), (4.34, (-.405, -.255, 1.108)), (4.60, (-.430, -.215, 1.086)), (4.9, (-.446, -.180, 1.082)), (5.6, W + [0, 0, .002]), (T, W))
    p.Rpole = keys(q, (0, P.Rpole), (1.7, P.Rpole), (2.6, (-.80, .55, -.25)), (4.2, (-.80, .55, -.25)), (5.2, P.Rpole), (T, P.Rpole), kind="firm"); p.Rflex = keys(q, (0, P.Rflex), (.6, P.Rflex), (.82, -22), (1.5, -12), (2.4, 2), (3.2, 4), (3.8, -4), (4.7, -10), (T, P.Rflex), kind="firm"); p.Rpron = keys(q, (0, P.Rpron), (1.7, P.Rpron), (2.5, 6), (3.3, 8), (4.6, 26), (T, P.Rpron), kind="firm"); p.Rdev = keys(q, (0, P.Rdev), (2.5, -4), (3.5, -2), (T, P.Rdev), kind="firm")
    # the fingers, one after the other, twice: the first time behind her back, so to speak, while she still looks away; the second time the grip stops them
    f = []
    for i in range(4): a, d = 1.50 + .15 * i, OPEN[i]; f.append(keys(t, (0, d), (.6, d), (.78, d - 8 - 2 * i), (a - .1, d), (a + .20, 74 + 3 * i), (a + .46, 4), (a + .95, 12), (a + 1.30, 56 + 3 * i), (a + 1.62, 22 + 3 * i), (4.4 + .02 * i, 30 + 4 * i), (5.35, d + 6), (5.95, d), (t[-1], d), kind="firm"))
    p.fingR = np.stack(f, 1); p.thumbR = keys(t, (0, P.thumbR), (1.4, P.thumbR), (1.68, (30, 14)), (2.05, (6, 0)), (2.7, (24, 12)), (3.6, (14, 6)), (5.9, P.thumbR), (t[-1], P.thumbR), kind="firm"); p.spread = keys(q, (0, 5), (.6, 5), (.8, 13), (1.6, 7), (2.2, 3), (3.5, 4), (T, 5), kind="firm")
    # the left hand: off the book, round in front of the coat, closes above the wrist bone, goes with the arm, lets go
    B = stand(m, p); R, Q = B.build(); w, el = Q[:, IDX["RightHand"]], Q[:, IDX["RightLowerArm"]]; ax = unit(w - el); G, Gh = grip(w - ax * .066, ax, np.tile(np.array([-.42, .10, -.90]), (m, 1)))
    hold = keys(q, (0, 0), (2.50, 0), (3.28, 1), (T, 1), kind="firm"); bow = np.sin(np.pi * hold ** .80); rest = on_book(B.hips, B.hipsR); near = c.ease(q, 3.05, 3.38) * (1 - c.ease(q, 4.42, 4.66)); let, home = c.ease(q, 4.40, 4.76)[:, None], c.ease(q, 5.12, 5.58)[:, None]
    to = rest * (1 - hold[:, None]) + G * hold[:, None] + np.stack([.035 * bow, -.185 * bow, .070 * bow], 1) + np.array([.42, -.10, .90]) * (.050 * (1 - near) * hold * (q < 4))[:, None]
    back = keys(q, (0, (-.24, -.33, 1.22)), (4.40, (-.24, -.33, 1.22)), (4.58, (-.225, -.365, 1.215)), (4.76, (-.200, -.370, 1.212)), (4.93, (-.055, -.345, 1.195)), (5.10, (.105, -.300, 1.170)), (5.27, (.240, -.205, 1.130)), (5.42, (.302, -.080, 1.095)), (5.58, BOOK["to"]), (T, BOOK["to"])); to = (to * (1 - let) + back * let) * (1 - home) + rest * home
    pole = unit(keys(q, (0, P.Lpole), (2.5, P.Lpole), (3.25, (.46, -.70, -.55)), (4.72, (.46, -.70, -.55)), (4.98, (.80, -.10, -.60)), (5.25, (.72, .55, -.42)), (5.6, P.Lpole), (T, P.Lpole))); turn = np.minimum(c.ease(q, 2.52, 3.22), 1 - c.ease(q, 4.60, 5.45))
    B.arm["Left"] = dict(to=to, pole=pole, soft=.985, hand=c.mix(B.hipsR @ ON_BOOK_R, Gh, turn)); B.build(); print("left hand out of the coat", b.keep_out(B, "Left", frames=(1 - near) * (q < 4.2)))
    fl = keys(q, (0, P.fingL), (2.5, P.fingL), (2.9, (18, 22, 26, 30)), (3.18, (14, 16, 20, 24)), (3.42, (56, 60, 53, 51)), (3.60, (60, 64, 57, 55)), (4.36, (60, 64, 57, 55)), (4.62, (22, 24, 26, 30)), (5.45, P.fingL), (T, P.fingL), kind="firm"); th0 = P.thumbL; th = keys(q, (0, th0), (2.6, th0), (3.1, (4, -14, -10)), (3.46, (38, -23, -16)), (4.36, (38, -23, -16)), (4.60, (4, -14, -10)), (5.45, th0), (T, th0), kind="firm")
    B.fing["Left"] = curl("Left", fl, CLOSED, th); B.build(); save("idle_restless", B, np.zeros((m, 2)), planted(m), False); return B


# cast ----------------------------------------------------------------------------------------------------------------------------------
def keys(t, *k, kind="soft"): return curve(t, [(a, v) for a, v in k], kind)


def cast():
    """Hand-made. The finger draws one long stroke in the air, outward, and the hand goes on from it behind the shoulder, the weight with it. Hips, chest and arm come forward one after the other, the left heel leaves the ground; the word leaves from the stretched hand, which stays out a moment and then falls: fingers, wrist, elbow."""
    n = 50; m = (n - 1) * U + 1; t = np.arange(m) / U / FPS; P = STAND; p = Pose(P); W = np.array(P.Rto); T = t[-1]; o3 = (0, 0, 0); hp = np.array(P.hips)
    p.Rto = keys(t, (0, W), (.10, (-.430, -.215, 1.130)), (.20, (-.255, -.330, 1.215)), (.29, (-.085, -.375, 1.270)), (.34, (-.105, -.390, 1.275)), (.43, (-.320, -.400, 1.255)), (.52, (-.505, -.270, 1.265)), (.61, (-.575, -.050, 1.330)), (.70, (-.540, .165, 1.455)), (.765, (-.505, .225, 1.485)), (.81, (-.510, .200, 1.490)), (.855, (-.470, -.060, 1.540)), (.895, (-.330, -.520, 1.530)), (.925, (-.235, -.780, 1.440)), (.95, (-.216, -.825, 1.405)), (.99, (-.232, -.752, 1.432)), (1.05, (-.228, -.765, 1.400)), (1.12, (-.240, -.745, 1.345)), (1.23, (-.305, -.590, 1.120)), (1.36, (-.415, -.300, .985)), (1.50, (-.462, -.165, 1.055)), (T, W))
    p.Rpole = keys(t, (0, P.Rpole), (.12, (-.85, .45, -.25)), (.24, (-.88, .30, -.42)), (.38, (-.86, .34, -.40)), (.50, (-.72, .55, -.44)), (.61, (-.52, .76, -.40)), (.74, (-.38, .86, -.34)), (.82, (-.40, .85, -.36)), (.88, (-.80, .35, -.48)), (.94, (-.76, .10, -.64)), (1.10, (-.72, .12, -.68)), (1.30, (-.72, .60, -.30)), (T, P.Rpole), kind="firm")
    p.Rflex = keys(t, (0, P.Rflex), (.12, 10), (.27, 22), (.36, 14), (.48, -6), (.58, -14), (.70, 6), (.79, 20), (.86, 26), (.91, 2), (.94, -10), (1.10, -5), (1.21, 30), (1.34, 20), (1.49, -10), (T, P.Rflex), kind="firm"); p.Rdev = keys(t, (0, P.Rdev), (.24, 4), (.34, 12), (.46, -12), (.58, -8), (.74, 0), (.93, 2), (T, P.Rdev), kind="firm"); p.Rpron = keys(t, (0, P.Rpron), (.27, 62), (.52, 62), (.72, 48), (.82, 44), (.93, 70), (1.10, 70), (1.36, 40), (T, P.Rpron), kind="firm")
    pen, wide = np.array([2., 60., 74., 80.]), np.array([-6., 2., 4., 6.]); p.fingR = keys(t, (0, OPEN), (.13, (12, 34, 44, 50)), (.26, pen), (.86, pen), (.955, wide), (1.05, wide), (1.18, (16., 28., 36., 42.)), (1.40, (10., 20., 28., 34.)), (T, OPEN), kind="firm"); p.thumbR = keys(t, (0, P.thumbR), (.26, (28., 16.)), (.86, (28., 16.)), (.955, (2., -4.)), (1.06, (2., -4.)), (1.2, (16., 8.)), (T, P.thumbR), kind="firm"); p.spread = keys(t, (0, 5.), (.26, 1.), (.86, 1.), (.955, 15.), (1.06, 14.), (1.2, 4.), (T, 5.), kind="firm")
    # body: back over the rear foot for the word, over the front foot before the arm goes
    p.hips = keys(t, (0, hp), (.16, hp + [.006, .004, -.003]), (.32, hp + [.012, .010, -.006]), (.50, hp + [.012, .026, -.010]), (.67, hp + [.014, .044, -.016]), (.74, hp + [.004, .016, -.026]), (.81, hp + [-.024, -.050, -.044]), (.89, hp + [-.042, -.100, -.058]), (.95, hp + [-.046, -.112, -.062]), (1.10, hp + [-.044, -.104, -.058]), (1.32, hp + [-.014, -.034, -.020]), (1.52, hp + [.001, .001, -.001]), (T, hp))
    p.hip = np.array(P.hip) + keys(t, (0, o3), (.14, (-1, 0, 0)), (.30, (7, 0, 0)), (.48, (-3, -1, 0)), (.68, (-17, -2, 0)), (.76, (-5, 0, 0)), (.84, (13, 2, .5)), (.91, (19, 3, 1)), (1.10, (17, 3, 1)), (1.33, (4, 1, 0)), (T, o3))
    p.chest = np.array(P.chest) + keys(t, (0, o3), (.13, (-2, 0, 0)), (.31, (15, 3, -1)), (.45, (4, 1, 0)), (.60, (-20, -4, 2)), (.74, (-35, -7, 3)), (.81, (-32, -6, 3)), (.89, (10, 4, -2)), (.95, (26, 7, -3)), (1.0, (20, 4, -4)), (1.12, (21, 7, -4)), (1.35, (6, 4, -1)), (T, o3))
    p.head = np.array(P.head) + keys(t, (0, o3), (.16, (3, 1, 0)), (.32, (9, -1, 0)), (.50, (-6, -1, 0)), (.64, (2, -2, 0)), (.74, (6, -4, 0)), (.82, (6, -3, 0)), (.94, (5, 4, 0)), (1.0, (4, 1, 0)), (1.14, (4, 5, 0)), (1.35, (3, 4, 0)), (T, o3)); p.clavR = np.array(P.clavR) + keys(t, (0, (0, 0)), (.22, (0, 6)), (.33, (1, 10)), (.48, (1, 2)), (.62, (0, -9)), (.75, (1, -17)), (.82, (1, -16)), (.93, (-2, 14)), (1.0, (-5, 9)), (1.12, (-6, 11)), (1.33, (-5, 3)), (T, (0, 0))); p.clavL = np.array(P.clavL) + keys(t, (0, (0, 0)), (.74, (0, 5)), (.93, (1, -6)), (1.1, (1, -5)), (T, (0, 0)))
    p.eyes = keys(t, (0, (0, 0)), (.18, (4, 2)), (.32, (6, 2)), (.50, (-10, 2)), (.62, (-4, 0)), (.74, (-3, 0)), (.95, (0, -4)), (T, (0, 0)), kind="firm"); p.jaw = keys(t, (0, 0), (.80, 0), (.90, 4), (.99, 5), (1.12, 2), (1.3, 0), (T, 0), kind="firm"); p.press = keys(t, (0, o3), (.74, (0, .010, .004)), (.93, (0, -.006, 0)), (T, o3))  # the left hand holds the book down meanwhile
    p.pitchL = keys(t, (0, 0), (.80, 0), (.87, -10), (.95, -19), (1.10, -18), (1.24, -8), (1.38, 0), (T, 0), kind="firm")
    B = stand(m, p); con = planted(m); con[:, 0] = p.pitchL > -.3; print("sink", gait.sink(B, con, .995, 6, False).round(4), "right hand out of the coat", b.keep_out(B, "Right")); save("cast", B, np.zeros((m, 2)), con, False, {"release": .95}); return B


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
    """Hand-made. Hips, trunk, shoulder, arm; the book goes round flat from her left to her right and the chain pulls the shoulder on. Then the book drops, and she swings it home across her legs: hips first, chest, the book last. It knocks against the thigh."""
    n = 47; m = (n - 1) * U + 1; t = np.arange(m) / U / FPS; T = t[-1]; P = STAND; p = Pose(P); hp = np.array(P.hips); go = np.array([0., -.34]); g3 = np.append(go, 0); o3 = (0, 0, 0)
    q_ = lambda x: float(np.interp(x, [0, .12, .30, .58, .71], [0, .06, .22, .495, .625])) + max(x - .71, 0)  # the blow itself was drawn slower than it is played
    root = go * keys(t, (0, 0), (q_(.22), .02), (q_(.40), .36), (q_(.56), .66), (q_(.76), .95), (.83, 1), (T, 1), kind="firm")[:, None]; r3 = np.concatenate([root, 0 * root[:, :1]], 1)
    H = keys(t, (0, hp), (q_(.16), hp + [.030, .040, -.022]), (q_(.28), hp + [.018, .022, -.044]), (q_(.42), hp + [-.026, -.115, -.064]), (q_(.54), hp + [-.056, -.215, -.070]), (q_(.68), hp + g3 + [-.092, -.052, -.052]), (.70, hp + g3 + [-.100, -.082, -.052]), (.82, hp + g3 + [-.086, -.082, -.048]), (1.0, hp + g3 + [-.040, -.038, -.030]), (1.18, hp + g3 + [.012, -.004, -.012]), (1.34, hp + g3 + [.020, .006, -.008]), (1.41, hp + g3 + [.008, .004, -.014]), (T, hp + g3)); p.hips = H - r3
    p.hip = np.array(P.hip) + keys(t, (0, o3), (q_(.16), (17, 1, 0)), (q_(.26), (12, 2, -1)), (q_(.38), (-14, 3, -3)), (q_(.52), (-34, 3, -1)), (q_(.68), (-42, 6, 2)), (.74, (-44, 7, 2)), (.86, (-30, 6, 2)), (1.0, (-10, 3, 1)), (1.14, (3, 1, 0)), (1.28, (4, 0, 0)), (1.40, (1, 0, 1)), (T, o3))
    p.chest = np.array(P.chest) + keys(t, (0, o3), (q_(.20), (33, 4, 1)), (q_(.31), (40, 5, -2)), (q_(.42), (14, 2, -9)), (q_(.54), (-30, -1, -5)), (q_(.68), (-54, 12, 3)), (.72, (-60, 15, 4)), (.82, (-57, 18, 6)), (.97, (-37, 16, 5)), (1.12, (-13, 9, 3)), (1.26, (3, 4, 1)), (1.40, (2, 2, 2)), (T, o3)); p.head = np.array(P.head) + keys(t, (0, o3), (q_(.18), (8, 2, 0)), (q_(.34), (7, 5, -2)), (q_(.54), (-4, 4, -2)), (q_(.72), (-13, 9, 0)), (.82, (-11, 9, 0)), (1.0, (-3, 7, 0)), (1.2, (2, 4, 0)), (T, o3))
    # left hand: off the cover, closes on the chain, draws the book back, is drawn round by the trunk, is pulled on by the book, brings it home. World places, travel in it
    p.book = 1 - c.ease(t, .0, .10); Lw = keys(t, (0, ON_BOOK), (.035, (.322, -.004, 1.110)), (.065, (.322, -.006, 1.135)), (q_(.19), (.40, .055, 1.140)), (q_(.28), (.555, .19, 1.16)), (q_(.38), (.610, .09, 1.15)), (q_(.46), (.49, -.33, 1.12)), (q_(.53), (.18, -.66, 1.10)), (q_(.60), (-.13, -.77, 1.10)), (q_(.68), (-.33, -.71, 1.12)), (.66, (-.41, -.68, 1.11)), (.76, (-.46, -.65, 1.09)), (.88, (-.41, -.69, 1.10)), (1.0, (-.24, -.76, 1.14)), (1.10, (-.02, -.79, 1.18)), (1.20, (.20, -.69, 1.20)), (1.28, (.315, -.52, 1.17)), (1.37, (.330, -.38, 1.11)), (T, np.array(BOOK["to"]) + g3)); p.Lto = Lw - r3
    p.Lpole = keys(t, (0, P.Lpole), (q_(.20), (.50, .85, .05)), (q_(.36), (.55, .75, -.25)), (q_(.46), (.80, .30, -.45)), (q_(.60), (.75, -.25, -.55)), (.74, (.70, -.40, -.50)), (.92, (.72, -.25, -.50)), (1.12, (.80, .10, -.45)), (1.32, (.62, .72, -.10)), (T, P.Lpole), kind="firm"); p.Lflex = keys(t, (0, P.Lflex), (.07, 14), (q_(.28), -4), (q_(.42), -22), (q_(.56), 6), (q_(.70), 26), (.82, 28), (1.02, 14), (1.22, 12), (T, P.Lflex), kind="firm"); p.Lpron = keys(t, (0, P.Lpron), (.08, 10), (q_(.34), 25), (q_(.56), 18), (.72, 20), (1.18, 18), (T, P.Lpron), kind="firm"); p.Ldev = keys(t, (0, P.Ldev), (.08, -6), (q_(.34), -10), (q_(.54), 8), (q_(.70), 14), (.86, 14), (1.12, 0), (T, P.Ldev), kind="firm")
    grab = (72, 78, 80, 80); p.fingL = keys(t, (0, P.fingL), (.03, (10, 12, 14, 16)), (.055, (16, 18, 20, 22)), (.125, grab), (1.24, grab), (1.35, (10, 12, 14, 16)), (T, P.fingL), kind="firm"); p.thumbL = keys(t, (0, P.thumbL), (.05, (14, 6, -8)), (.12, (38, 22, 0)), (1.24, (38, 22, 0)), (1.35, (6, -6, -14)), (T, P.thumbL), kind="firm")
    p.clavL = np.array(P.clavL) + keys(t, (0, (0, 0)), (q_(.24), (3, -9)), (q_(.36), (3, -8)), (q_(.50), (1, 8)), (q_(.64), (0, 17)), (.74, (-1, 23)), (.84, (0, 20)), (1.0, (1, 11)), (1.2, (1, 2)), (1.40, (-3, 0)), (T, (0, 0)))
    W = np.array(P.Rto); p.Rto = keys(t, (0, W), (q_(.20), W + [.05, -.08, .02]), (q_(.38), W + [.01, -.10, .05]), (q_(.55), W + [-.12, .00, .06]), (q_(.70), W + [-.13, .24, .00]), (.73, W + [-.10, .37, -.03]), (.84, W + [-.08, .41, -.05]), (.94, W + [-.08, .33, -.05]), (1.08, W + [-.07, .15, -.02]), (1.24, W + [-.03, .02, 0]), (T, W)); p.Rpole = keys(t, (0, P.Rpole), (q_(.38), P.Rpole), (q_(.55), (-.35, .55, -.75)), (.72, (.30, .02, -.95)), (.92, (.35, .30, -.88)), (1.04, (.25, .80, -.55)), (1.16, (-.25, .92, -.30)), (1.32, P.Rpole), (T, P.Rpole), kind="firm"); p.Rflex = P.Rflex + keys(t, (0, 0), (q_(.30), 12), (q_(.52), -10), (.66, -18), (.95, 8), (1.3, 3), (T, 0)); p.fingR = keys(t, (0, OPEN), (q_(.5), (2, 8, 14, 18)), (.75, (6, 14, 22, 28)), (T, OPEN), kind="firm"); p.spread = keys(t, (0, 5), (q_(.5), 12), (T, 5), kind="firm")
    p.eyes = keys(t, (0, (0, 0)), (q_(.18), (-8, 0)), (q_(.5), (0, 0)), (.68, (8, 2)), (1.0, (6, 6)), (1.3, (4, 6)), (T, (0, 0)), kind="firm"); p.jaw = keys(t, (0, 0), (q_(.38), 0), (q_(.50), 3), (q_(.60), 4), (.90, 2), (1.15, 0), (T, 0), kind="firm")  # the breath goes out with the blow
    B = stand(m, p); con = np.zeros((m, 4), bool); A = np.array(STAND.footL), np.array(STAND.footR); free = lambda a: (np.repeat(J[IDX[a + "Foot"]][None], m, 0), np.repeat(np.eye(3)[None], m, 0))
    # feet: the right one opens the way, the left one is pulled after
    plan = dict(Left=[dict(t0=0, t1=q_(.60), xy=A[0], yaw=2, pitch=[(0, 0), (q_(.33), 0), (q_(.46), -20), (q_(.60), -52)]), dict(t0=.70, t1=T, xy=A[0] + go, yaw=2, pitch=[(.70, 9), (.78, 0), (T, 0)], step=.060)], Right=[dict(t0=0, t1=q_(.21), xy=A[1], yaw=-13, pitch=[(0, 0), (q_(.12), 0), (q_(.21), -26)]), dict(t0=q_(.40), t1=T, xy=A[1] + go, yaw=-13, pitch=[(q_(.40), 12), (q_(.47), 0), (T, 0)], step=.050)])
    for i, (a, _) in enumerate(c.SIDES): f, con[:, 2 * i:2 * i + 2] = gait.steps(a, t, *free(a), plan[a]); f["to"] -= r3; f["pole"] = B.foot[a]["pole"]; B.foot[a] = f
    print("sink", gait.sink(B, con, .995, 6, False).round(4)); print("left hand out of the coat", b.keep_out(B, "Left"), "right", b.keep_out(B, "Right"))
    R, Q = B.build(); fist = Q[:, IDX["LeftMiddleProximal"]] * .55 + Q[:, IDX["LeftHand"]] * .45 + ap(R[:, IDX["LeftHand"]] @ c.F[IDX["LeftHand"]], np.array([0, 0, .025])) + r3
    # the book: hangs, is drawn out behind her, trails the hand, overtakes it at the hit, pulls at the end of its way, drops
    rest = B.hips + r3 + ap(B.hipsR, FOLIO - J[IDX["Hips"]]); r0 = np.linalg.norm(rest[0] - fist[0]); d0 = unit(rest[0] - fist[0])
    d = unit(keys(t, (0, d0), (q_(.09), d0), (q_(.18), way(105, -62)), (q_(.27), way(132, -34)), (q_(.35), way(148, -15)), (q_(.42), way(128, -7)), (q_(.48), way(92, -4)), (q_(.535), way(42, -3)), (q_(.58), way(-6, -3)), (q_(.635), way(-56, -5)), (q_(.71), way(-98, -10)), (.68, way(-116, -20)), (.76, way(-124, -36)), (.84, way(-122, -57)), (.92, way(-111, -74)), (1.0, way(-90, -80)), (T, way(-90, -80))))
    reach = keys(t, (0, r0), (q_(.10), r0 + .02), (q_(.32), .43), (T, .43), kind="firm")[:, None]; w = (1 - c.ease(t, q_(.06), q_(.18)))[:, None]; mid = (fist + d * reach) * (1 - w) + rest * w
    # the way home is drawn as seen from the hips: hangs beside the right thigh, passes in front of both legs, swings out on the left, knocks and lies still
    h3 = B.hips + r3; home = FOLIO - J[IDX["Hips"]]; o = ap(np.swapaxes(B.hipsR, 1, 2), mid - h3) - home; o2 = keys(t, *[(q, o[int(round(q / t[1]))]) for q in (0, .60, .70, .78, .84, .88)], (.98, (-.545, -.330, -.150)), (1.07, (-.345, -.420, -.115)), (1.155, (-.105, -.365, -.075)), (1.23, (.050, -.205, -.022)), (1.29, (.074, -.070, .010)), (1.345, (.034, -.012, .004)), (1.385, (-.003, .000, .000)), (1.435, (.017, .001, .002)), (1.49, (.001, 0, 0)), (T, o3))
    k = c.ease(t, .80, .88)[:, None]; mid = mid * (1 - k) + (h3 + ap(B.hipsR, o2 + home)) * k; d = unit(d * (1 - k) + unit(mid - fist) * k); v = np.linalg.norm(np.gradient(mid, axis=0), axis=1) / t[1]; w = np.maximum(w, c.ease(t, 1.26, 1.39)[:, None])
    z = unit(c.smooth(-d * (1 - w) + B.hipsR[:, :, 2] * w, 1.5)); M = carry(z, B.hipsR[0], B.hipsR[-1], t, .70, 1.28)
    # while it flies it stands on its back with the pages up: from the camera of the game the pale edge is all that tells a book from a stone
    y9 = -unit(np.array([0, 0, 1.0]) - z * z[:, 2:]); M = c.mix(M, np.stack([np.cross(y9, z), y9, z], -1), c.ease(t, q_(.20), q_(.40)) * (1 - c.ease(t, .66, .86)))
    M = c.mix(M, B.hipsR, np.maximum(1 - c.ease(t, q_(.04), q_(.16)), c.ease(t, 1.08, 1.40))); hit = float(t[(v * (t < .66)).argmax()]); side = (mid - h3)[:, 0]; front = float(t[np.nonzero((side[:-1] > 0) & (side[1:] <= 0) & (t[1:] < .7))[0][0]])
    # the hand meets the book while it is still coming in and rides home on it
    q = B.arm["Left"]; on, free = c.ease(t, 1.25, 1.40), q["hand"]; q["to"] = q["to"] * (1 - on[:, None]) + (mid - r3 + ap(M, ON_BOOK - FOLIO)) * on[:, None] + 4 * (on * (1 - on))[:, None] * np.array([.012, 0, .014]); q["hand"] = lambda Rl, K: c.mix(free(Rl, K), M @ ON_BOOK_R, on); B.build()
    for q in (.1, .2, .3, .4, .45, .5, .55, .6, .7, .8, .9, 1.0, 1.1, 1.2, 1.3, 1.4): i = int(round(q / t[1])); print("  %.2f book %s  %.1f m/s  hand %s  chain %.2f" % (q, np.round(mid[i] - np.append((B.hips + r3)[i, :2], 0), 2), v[i], np.round(fist[i] - np.append((B.hips + r3)[i, :2], 0), 2), np.linalg.norm(mid[i] - fist[i])))
    print("book fastest %.1f m/s at %.2f s, in front of her at %.2f s, height %.2f" % (v[t < .66].max(), hit, front, mid[(v * (t < .66)).argmax(), 2])); save("strike", B, root, con, False, {"hit": round(front, 3), "grip": .07, "let": 1.25}, folio_R=M, folio_P=mid - r3); return B


def main(names):
    for k in names: globals()[k]()


if __name__ == "__main__": main(sys.argv[1:] or ["idle", "idle_restless", "walk", "run", "roll", "cast", "strike"])
