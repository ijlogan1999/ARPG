"""What lies under the skin of her arms and hands: two bones with a groove between them, a bony wrist, knuckles, tendons, veins, palm masses, joints.

Works on the finest level of the body, called at the end of head.py. The right arm (the changed one) is dried out, so there everything shows more.
"""
import numpy as np
from scipy.spatial import cKDTree
import rig
from sculpt import smoothstep, spline, fall
FING = ("Index", "Middle", "Ring", "Little")


class Limb:
    """Arm and hand cut out of the body: points P, normals N, a height h that is added along the normals at the end."""

    def __init__(s, V, F, W, names, J, T, side):
        s.side, s.J, s.T = side, J, T; k = [i for i, n in enumerate(names) if n.startswith(side) and any(q in n for q in ("UpperArm", "LowerArm", "Hand", "Thumb", *FING))]; s.w = W[:, k].sum(1); s.i = np.nonzero(s.w > .02)[0]; s.V = V; s.names = names; s.W = W[s.i]
        a, b, c, d = (V[F[:, q]] for q in range(4)); n = np.cross(c - a, d - b); N = np.zeros_like(V); [np.add.at(N, F[:, q], n) for q in range(4)]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        s.P, s.N = V[s.i], N[s.i]; s.h = np.zeros(len(s.i)); s.t = cKDTree(s.P); s.fr = rig.frames(J, T); s.e, s.wr = J[side + "LowerArm"], J[side + "Hand"]; s.L = np.linalg.norm(s.wr - s.e); s.ax = (s.wr - s.e) / s.L; s.A = np.array([0, -1.0, 0]); s.A -= s.ax * (s.A @ s.ax); s.A /= np.linalg.norm(s.A); s.B = np.cross(s.ax, s.A) * (1 if side == "Right" else -1)
        s.u = (s.P - s.e) @ s.ax / s.L; r = s.P - s.e - s.ax * (s.u * s.L)[:, None]; s.ph = np.degrees(np.arctan2(r @ s.B, r @ s.A)); s.r = np.linalg.norm(r, axis=1)  # angle round the forearm: 0 thumb side, 93 back, 180 little finger side, -87 palm side
        s.fore = s.W[:, [names.index(side + q) for q in ("LowerArm", "UpperArm", "Hand")]].sum(1)

    def ang(s, a): return (s.ph - a + 180) % 360 - 180

    def bump(s, c, r, h, scale=(1, 1, 1), axes=None, face=None, p=1.0):
        q = s.P - np.asarray(c); q = q if axes is None else q @ np.asarray(axes).T; w = fall(np.linalg.norm(q / np.asarray(scale), axis=1), r, p); w = w if face is None else w * smoothstep((s.N @ face + .10) / .45); s.h += h * w

    def line(s, pts, w, h, face=None, ends=.5, bank=0.0, n=40, power=2):
        """Ridge (h > 0) or crease (h < 0) along a curve laid on the skin."""
        P = spline(np.asarray(pts, float), n)
        for _ in range(3): P = s.P[s.t.query(P)[1]]; P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
        P = spline(P[:: max(1, n // 12)], n * 2); d, i = cKDTree(P).query(s.P, distance_upper_bound=max(w * 4, .004)); ok = np.isfinite(d); u = np.where(ok, i, 0) / (len(P) - 1); f = np.where(ok, np.exp(-(np.where(ok, d, 1) / w) ** power) - bank * np.exp(-((np.where(ok, d, 1) - 2 * w) / (.8 * w)) ** 2), 0) * np.sin(np.pi * np.clip(u, 0, 1)) ** ends; f = f if face is None else f * smoothstep((s.N @ face + .05) / .4); s.h += h * f

    def on(s, a, t):
        """Point on the forearm at angle a and fraction t."""
        k = np.nonzero((np.abs(s.u - t) < .02) & (np.abs(s.ang(a)) < 14) & (s.fore > .5))[0]; k = k[np.argsort(np.abs(s.u[k] - t) * s.L + np.abs(np.radians(s.ang(a)[k])) * .03)[:6]]; return s.P[k].mean(0)

    # ------------------------------------------------------------ parts
    def forearm(s, k):
        u, m = s.u, smoothstep((s.fore - .5) / .4); lin = lambda a, b: smoothstep((u - a) / (b - a)); lo = lin(.10, .30) * (1 - lin(.97, 1.03))
        ula = lambda t: np.interp(t, [0, .3, 1], [180, 164, 146]); a0 = ula(u); r = np.maximum(s.r, .012); arc = np.radians((s.ph - a0 + 180) % 360 - 180) * r  # metres from the ulna's edge, + towards the little finger side
        s.h += m * k * .0021 * np.exp(-(arc / .0062) ** 2) * lin(-.02, .10) * (1 - lin(.90, 1.0))                                            # edge of the ulna, right under the skin from elbow to wrist
        s.h -= m * k * .0030 * np.exp(-((arc + .0135) / .0070) ** 2) * lin(.12, .34) * (1 - lin(.86, .98)) + m * k * .0012 * np.exp(-((arc - .0130) / .0075) ** 2) * lin(.15, .4) * (1 - lin(.8, .95))  # the groove beside it
        rad = np.radians(s.ang(40)) * r; s.h += m * k * .0012 * np.exp(-(rad / .0080) ** 2) * lin(.55, .75) * (1 - lin(.93, 1.0)); s.h -= m * k * .0016 * np.exp(-((rad - .018) / .008) ** 2) * lin(.45, .7) * (1 - lin(.9, 1.0))
        s.h -= m * k * .0022 * lo * (.35 + .65 * np.exp(-((u - .62) / .22) ** 2))                                                                                                            # nothing but tendon in the lower half
        s.h += m * .0024 * np.exp(-((u - .17) / .10) ** 2) * np.exp(-(s.ang(35) / 38) ** 2) + m * .0014 * np.exp(-((u - .20) / .11) ** 2) * np.exp(-(s.ang(-75) / 40) ** 2)                      # what is left of the muscle below the elbow
        s.line([s.on(62, .18), s.on(70, .35), s.on(80, .55), s.on(86, .75)], .0024, -.0011 * k); s.line([s.on(18, .22), s.on(20, .40), s.on(16, .62)], .0024, -.0008 * k)
        bk = -s.fr[s.side + "LowerArm"][:, 2]; s.bump(s.e + bk * .026 - s.ax * .006, .021, .0050 * k ** .5, (.9, 1, 1.25)); s.bump(s.e + bk * .020 + s.ax * .030, .018, -.0016 * k); lat = s.fr[s.side + "LowerArm"][:, 0]
        for q in (1, -1): s.bump(s.e + lat * q * .031 + bk * .006 - s.ax * .012, .016, .0024); s.line([s.e + bk * .032 + lat * q * .004 - s.ax * .012, s.e + bk * .027 + lat * q * .017 - s.ax * .004, s.e + bk * .010 + lat * q * .026 + s.ax * .006], .0040, -.0015 * k)
        H = s.fr[s.side + "Hand"]; dors, y = -H[:, 2], H[:, 1]; uln = s.J[s.side + "LittleProximal"] - s.J[s.side + "IndexProximal"]; uln = uln - y * (uln @ y); uln /= np.linalg.norm(uln)
        s.bump(s.wr + uln * .019 + dors * .012 - s.ax * .012, .0135, .0046 * k ** .5); s.bump(s.wr - uln * .021 + dors * .004 - s.ax * .006, .0140, .0026 * k ** .5); s.bump(s.wr + dors * .017 + uln * .003 - s.ax * .002, .015, -.0018 * k)  # head of the ulna, end of the radius, the dip between them
        for q, h in ((.0055, .0017), (-.0015, .0021)): s.line([s.on(-87, .70) - uln * q, s.wr - dors * .020 - uln * q - s.ax * .030, s.wr - dors * .020 - uln * q - s.ax * .004], .0021, h * k, -dors, .4)                                                             # two cords on the inside of the wrist
        for o, a in ((.0, 1.0), (.0052, .6), (-.0085, .5)): s.line([s.wr - dors * .018 + uln * .018 + s.ax * o, s.wr - dors * .021 + s.ax * (o + .001), s.wr - dors * .017 - uln * .018 + s.ax * (o - .002)], .0010, -.0008 * a, -dors, .4)
        for pts, h in (((s.on(20, .30), s.on(52, .46), s.on(48, .64), s.on(66, .84)), .0011), ((s.on(-60, .28), s.on(-88, .44), s.on(-70, .62), s.on(-52, .80)), .0010), ((s.on(110, .42), s.on(84, .58), s.on(66, .70)), .0008)): s.line(pts, .0017, h * k)     # veins

    def elbow(s, k):
        """Round 8 said: from the front the bare arm is a tube. The boniest spot of a gaunt arm: a knob towards the body, a hollow with one tendon in the crook, then the only muscle that is left, then nothing but bone down to the wrist."""
        u, d, m = s.u, lambda a: np.cos(np.radians(a)) * s.A + np.sin(np.radians(a)) * s.B, smoothstep((s.w[s.i] - .5) / .4); g = lambda a, w: np.exp(-(s.ang(a) / w) ** 2); on = lambda c, w: np.exp(-((u - c) / w) ** 2)
        s.h -= m * k * .0036 * on(-.01, .085) * (1 - .8 * g(180, 40))                                                     # the joint itself is narrow
        s.h += m * k * (.0046 * on(.185, .100) * g(62, 52) + .0050 * on(.165, .095) * g(-82, 50)) - m * k * .0030 * smoothstep((u - .34) / .14) * (1 - smoothstep((u - .86) / .10)) * (g(75, 60) + g(-80, 60))  # thickest five centimetres below, then thin
        s.bump(s.e + d(-104) * .033 - s.ax * .014, .0270, .0074 * k, (1, 1, 1), p=1.3); s.bump(s.e + d(-96) * .034 + s.ax * .0100, .0150, -.0020 * k); s.bump(s.e + d(84) * .031 - s.ax * .010, .0165, .0046 * k)  # inner knob, dip below it, outer knob
        s.bump(s.e + d(-12) * .036 + s.ax * .004, .0300, -.0052 * k, (1, 1, 1)); s.line([s.e + d(-16) * .036 - s.ax * .052, s.e + d(-14) * .035 - s.ax * .020, s.e + d(-10) * .034 + s.ax * .010, s.e + d(-2) * .034 + s.ax * .030], .0046, .0034 * k, ends=.9)  # hollow of the crook, tendon across it
        s.line([s.e + d(-40) * .036 - s.ax * .030, s.e + d(-22) * .035 + s.ax * .012, s.e + d(8) * .034 + s.ax * .052], .0016, .0011 * k)  # the vein doctors look for

    def hand(s, k):
        S = s.side; J, T, H = s.J, s.T, s.fr[S + "Hand"]; palm, y = H[:, 2], H[:, 1]; dors = -palm; kn = {f: J[S + f + "Proximal"] for f in FING}; uln = kn["Little"] - kn["Index"]; uln = uln - y * (uln @ y); uln /= np.linalg.norm(uln); wr = s.wr
        th0, th1 = J[S + "ThumbProximal"], J[S + "ThumbIntermediate"]
        s.bump(th0 * .42 + th1 * .58 + palm * .012 + uln * .004, .0270, .0056, (1, 1, 1)); s.bump(wr * .55 + kn["Little"] * .45 + palm * .014 + uln * .005, .0250, .0042, (1, 1, 1.25)); s.bump(wr * .40 + kn["Middle"] * .60 + palm * .016, .0230, -.0036)                       # ball of the thumb, edge of the hand, hollow between
        for f, o in zip(FING, (.0, .0, .0, .0)): s.bump(kn[f] + palm * .013 + y * .004, .0105, .0019, face=palm)
        for a, b in zip(FING[:-1], FING[1:]): s.bump((kn[a] + kn[b]) / 2 + palm * .014 + y * .006, .0070, -.0014, face=palm)
        i, m_, r_, l = (kn[f] for f in FING)
        for pts, d in (((i - uln * .012 + palm * .012 - y * .006, i * .6 + wr * .4 + palm * .018 + uln * .006, wr * .62 + m_ * .38 + palm * .018 + uln * .002, wr + palm * .018 - uln * .001 + y * .010), .0013), ((i - uln * .012 + palm * .012 - y * .006, m_ * .72 + wr * .28 + palm * .018, l * .62 + wr * .38 + palm * .018 + uln * .006), .0010), ((l + uln * .012 + palm * .010 - y * .010, r_ + palm * .018 - y * .014, m_ + palm * .018 - y * .008, i * .5 + m_ * .5 + palm * .016 + y * .004), .0011), ((wr * .85 + m_ * .15 + palm * .018, m_ * .5 + wr * .5 + palm * .018 + uln * .003, m_ + palm * .018 - y * .012), .0005)): s.line(pts, .0010, -d, palm, .35, .30)
        for f, a in zip(FING, (1.0, 1.1, .9, .8)):  # back of the hand: cords to the knuckles, hollows between them
            q = kn[f]; o_ = FING.index(f) - 1.5; s.line([wr + dors * .018 + y * .014 - uln * .0050 + uln * .0046 * o_, wr * .5 + q * .5 + dors * .016 - uln * .0022, q + dors * .014 - y * .004], .0021, .0014 * k * a, dors, .45); s.bump(q + dors * .011, .0098, .0020 * k * a, face=dors)
        for a, b in zip(FING[:-1], FING[1:]): c = (kn[a] + kn[b]) / 2; s.bump(c * .72 + wr * .28 + dors * .014, .0145, -.0019 * k, (1, 1, 1), face=dors); s.bump(c + dors * .010 + y * .002, .0068, -.0016 * k, face=dors)
        for pts, h in (((wr + dors * .018 + uln * .016 + y * .010, (kn["Ring"] + kn["Little"]) * .30 + wr * .40 + dors * .017 + uln * .006, (kn["Ring"] + kn["Little"]) * .43 + wr * .14 + dors * .016), .0011), ((wr + dors * .016 - uln * .016 + y * .020, kn["Index"] * .5 + wr * .5 + dors * .014 - uln * .010, (kn["Index"] + kn["Middle"]) * .43 + wr * .14 + dors * .016), .0010)): s.line(pts, .0015, h * k, dors, .4)

    def fingers(s, k):
        S = s.side; J, T = s.J, s.T
        for f in ("Thumb",) + FING:
            c = [J[S + f + "Proximal"], J[S + f + "Intermediate"], J[S + f + "Distal"], T[S + f + "Distal"]]; seg = ("Proximal", "Intermediate", "Distal"); own = s.W[:, [s.names.index(S + f + q) for q in seg]].sum(1); own = smoothstep((own - .35) / .4); th = f == "Thumb"
            for n_, q in enumerate(seg):
                R = s.fr[S + f + q]; palm, y, x = R[:, 2], R[:, 1], R[:, 0]; a, b = c[n_], c[n_ + 1]; ln = np.linalg.norm(b - a); v = (s.P - a) @ y; mine = own * s.W[:, s.names.index(S + f + q)]; fp, fd = smoothstep((s.N @ palm + .1) / .6), smoothstep((-(s.N @ palm) + .1) / .6); side = np.abs(s.N @ x)
                if not (th and n_ == 0): s.h += mine * fp * .0011 * np.sin(np.pi * np.clip((v / ln - .12) / (.80 if n_ < 2 else .90), 0, 1)) ** .7 * (1.25 if n_ == 2 else 1)  # pads
                s.h -= mine * side * .0008 * k * np.sin(np.pi * np.clip(v / ln, 0, 1))                                                                                          # thin between the joints
                if n_ > 0:
                    g = lambda o, w: np.exp(-((((s.P - a) @ y) - o) / w) ** 2) * own; big = {1: 1.0, 2: .7}[n_]
                    s.h += g(0, .0052) * (.0009 * side + .0012 * fd * big) * k; s.h -= g(-.0004, .0008) * fp * .0013 + g(.0016, .0006) * fp * .0005 * big                             # joint, crease under it
                    for o, d in ((-.0034, .6), (-.0012, 1.0), (.0011, .9), (.0032, .5)): s.h -= g(o + .0004 * np.sin((s.P @ x) * 900 + o * 4000), .00055) * fd * .00055 * d * big * k      # wrinkles on top of it
                elif not th: g = np.exp(-(((s.P - a) @ y - ln * .40) / .0009) ** 2) * own; s.h -= g * fp * .0012; s.h -= np.exp(-(((s.P - a) @ y - ln * .47) / .0008) ** 2) * own * fp * .0005  # where the finger leaves the palm

    def done(s, soft=2):
        s.V[s.i] += s.N * (s.h * smoothstep((s.w[s.i] - .02) / .3))[:, None]; return s.V


def arms(V, F, W, names, J, T):
    for S, k in (("Right", 1.0), ("Left", .55)):
        m = Limb(V, F, W, names, J, T, S); m.forearm(k); m.elbow(k ** 1.6); m.hand(.55 + .45 * k); m.fingers(.6 + .4 * k); V = m.done()
    return V
