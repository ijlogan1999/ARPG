"""Her and everything on her at any moment of a clip or in a test pose. Plain numpy, works inside Blender.

    s = Stage()
    F = s.play("walk", [0, .1, .2])            # one entry per time: {bone: (A, t)}, point' = A @ point + t; what hangs has moved since the start of the clip
    F = s.still(G={"LeftUpperArm": [("Y", -120)]})   # a test pose, everything hangs still
    V, N = skin(zone, F[0])

Coat, covers, book, chain and satchel move by the same rules as HeroSprings.cs: joints on springs, small implicit steps, capsules for the legs, a floor. Lengths in metres, seconds.
"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "motion")]
WORK = os.path.normpath(os.path.join(HERE, "../../../hero/work")); ZON, RIG = os.path.join(WORK, "zones"), os.path.join(WORK, "rig")
import rig
G9 = np.array([0, 0, -9.81]); STEP = 1 / 120; AIR = 1.5; MAXBEND = np.radians(80)
# first bone of a chain begins with: swings per second, damping (1 = no swing back), pull of the ground, radius of the cloth
PRESS = (1.3, .4)  # a hand on the book: so much stiffer and calmer it hangs
SPRING = dict(Coat=(1.5, .55, .6, .034), Folio=(1.9, .45, .5, .030), Satchel=(1.8, .45, .5, .040), Cover=(4.5, .35, .15, .010), Hair=(2.8, .40, .2, .004))
HEAVY = dict(Folio=(.2, (24, 26)), Satchel=(.2, (34,)))  # drag of the air instead of AIR, and how many degrees each joint swings at most: the nearer it comes to that, the harder it gets
HOLD = dict(Coat=.7, Hair=.5)  # how much a joint wants to its own place at the body, the rest follows the joint above it
LEAD = dict(Coat_F=(2.0, .3), Coat_LF=(2.0, .3), Coat_L=(2.0, .3), Coat_RB=(1.0, .2), Coat_RS=(1.0, .2))  # lead type in the left hem of the coat: the lower half of these chains hangs by its own weight as well (g) and swings so much calmer. The torn right tail is only wet wool
HINGE = dict(Cover=(-14, 165))  # covers turn about their seam only: degrees forward and back
OVER = ("Coat",)  # cloth that stays on the side of a leg on which it lay at rest: the leg pushes it ahead and never comes through
SHORT = dict(tweed=("Tweed_Jacket", 1.7))  # the skirt of a jacket is a third as long as the coat's and swings so many times quicker
CURL = (50, 45, 20)  # degrees from joint to joint in the air; free (up to 105) as soon as it hangs within 45 - 20 degrees of straight down
WIDE = 1.6  # so many times wider than it is counts a leg there, so that it does not slip between two chains
# Round the body from the right half of the vent to the edge of the left one. Neighbours in one cloth are tied to each other (how firmly), the others only have cloth between them in the jacket (0).
ROUND = ("Coat_RB_1", "Coat_RS_1", "Coat_RH_1", "Coat_RF_1", "Coat_RG_1", "Coat_F_1", "Coat_LF_1", "Coat_L_1", "Coat_LS_1", "Coat_LB_1", "Coat_B_1", "Coat_E_1"); TIE = (.6, 0, .6, .6, None, .6, .6, .6, .6, .6, .6)  # share the neighbour goes along; 0: two edges side by side, not sewn together; None: they lie on each other
LINKS = [(a, b, q, k % 2) for k, (a, b, q) in enumerate(zip(ROUND, ROUND[1:], TIE)) if q]  # last: every second pair is worked out at once, for those share no chain
NEAR = [(a, b, k % 2) for k, (a, b, q) in enumerate(zip(ROUND, ROUND[1:], TIE)) if q == 0]
BETWEEN = (.25, .5, .75)  # places between two linked chains that keep off the legs as well
LEVEL = .4  # how far cloth keeps hanging straight down when the hips tip, instead of going with them like a board; not any more when she is upside down
FAST, SUDDEN = 5, 260  # nothing that hangs moves faster beside her body than this (m/s), and no faster does it change its way (m/s2): a push that wants more takes some frames, instead of a jump
TRAIL = 1.0  # when the hips turn fast, as in the roll, cloth may stay behind in the world by this share of their speed; else the limit above would fling it round with them
KNEEL = .95  # with the waist lower than this she kneels or rolls: cloth on the ground stays under a leg that comes over it
LIMP = 1.02  # and with it lower than this, wool that a leg pushes goes where the leg puts it but takes no speed from the push: it is not flung about while she gets up
WEIGHT = 1.0  # then it also falls by its own weight (g), for down is no longer where her hips have it
SLIP = .3  # cloth beside a leg that comes forward is taken along by it, or slips off sideways if that is so much shorter than the way ahead
SOFT = .05  # over this distance the push changes from the thigh to the shin
CAPS = None
# What hangs at her hip as a box lies outside the cloth: leg, cloth, box, in this order. A point of its inner side and the way out of it (bind pose), its edges (y before and behind, z low and high), how many degrees it turns about its own length at most,
# how thick the cloth between leg and box is, and how near cloth comes to the inner side. The leg pushes the box out and turns it, the box keeps the cloth in.
LOOP, SPIN, SWAY, LIFT = .5, .0065, .04, np.radians(35)  # how easily a push moves the loop it hangs from, turns it, swings it; so far beyond its swing the loop is lifted
BOX = dict(Folio=dict(at=(.148, -.003, .884), out=(1, -.395, .11), y=(-.135, .125), z=(.725, 1.05), turn=40, cloth=.020, gap=.008), Satchel=dict(at=(-.174, -.004, .893), out=(-1, -.065, -.09), y=(-.145, .135), z=(.805, 1.0), turn=16, cloth=.016, gap=.006))


def un(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def turn(a, d):
    """Rotations about axes a (n,3) by d radians."""
    a = un(np.atleast_2d(a)); d = np.atleast_1d(d); K = np.zeros((len(a), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -a[:, 2], a[:, 1], a[:, 2], -a[:, 0], -a[:, 1], a[:, 0]; return np.eye(3) + np.sin(d)[:, None, None] * K + (1 - np.cos(d))[:, None, None] * K @ K


def fromto(a, b):
    """Shortest turn that takes a to b, for many."""
    a, b = un(a), un(b); v = np.cross(a, b); s = np.linalg.norm(v, axis=1); c = (a * b).sum(1); ax = np.where(s[:, None] > 1e-9, v, np.array([1.0, 0, 0])); return turn(ax, np.arctan2(s, c))


def roll(R, u):
    """Angle by which R turns about the axis u (swing taken out)."""
    q = np.array([1 + R[0, 0] + R[1, 1] + R[2, 2], R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); a = 2 * np.arctan2(q[1:] @ u, q[0]) if q[0] > 1e-6 else np.pi; return (a + np.pi) % (2 * np.pi) - np.pi


def capsules(S, actor=None):
    """One capsule per part of a leg, as wide as the leg is (stage/hero_json.py hands the same ones to the game)."""
    A = np.load(actor or os.path.join(RIG, "actor.npz")); names = [str(b) for b in A["bones"]]; C = []
    def add(b, lo, hi, scale=.94, part=.5):
        s = S[b]; h, t, F = np.array(s["head"]), np.array(s["tail"]), np.array(s["frame"]); ln = np.linalg.norm(t - h); q = (A["V"][A["W"][:, names.index(b)] > part] - h) @ F; w = .06 if b != "Hips" else 1; cut = [np.percentile(q[np.abs(q[:, 1] - k * ln) < w * ln][:, [0, 2]], (2, 98), 0) for k in np.linspace(max(lo, .06), min(hi, .94), 7)]; c = np.array([(k[0] + k[1]) / 2 for k in cut]); r = float(np.mean([(k[1] - k[0]) / 2 for k in cut])) * scale; c0, c1 = c[:3].mean(0), c[-3:].mean(0); C.append((b, h + F @ [c0[0], lo * ln, c0[1]], h + F @ [c1[0], hi * ln, c1[1]], r))  # the middle of its outline, not of its points: those lie closer in front
    for s in ("Left", "Right"): add(s + "UpperLeg", .05, .95); add(s + "LowerLeg", .02, .85)
    add("Hips", .0, .9, .62, .4)
    for s in ("Left", "Right"): a, b = np.array(S[s + "Foot"]["head"]), np.array(S[s + "Toes"]["head"]); f = un((b - a) * [1, 1, 0]); C.append((s + "Foot", a * [1, 1, 0] - f * .035 + [0, 0, .060], b * [1, 1, 0] + f * .010 + [0, 0, .036], .036))  # the hem hangs over the heel
    return C


# Corrective shapes (shapes.py): the joints and their key poses. arm: degrees up from hanging straight down, degrees from sideways to the front; hip: degrees forward, degrees outward; elbow, knee: degrees about the bone's own x axis.
JOINTS = dict(arm=("UpperChest", "UpperArm", dict(A=(95, 0), B=(130, 8), C=(163, 20), F=(90, 90), D=(115, 48), V=(60, -55), W=(70, -90), X=(55, 105))), elbow=("UpperArm", "LowerArm", dict(E=70, J=100, G=130)), hip=("Hips", "UpperLeg", dict(H=(85, 5), I=(98, 26))), wrist=("LowerArm", "Hand", dict(P=55, Q=-55)), jaw=("Head", "Jaw", dict(O=16)), neck=("UpperChest", "Neck", dict(U=-24)), knee=("UpperLeg", "LowerLeg", dict(K=-70, N=-125)))


def aim(up, front, sg):
    """Direction of an upper arm in the space of the upper chest. sg: 1 left, -1 right."""
    a, b = np.radians(up), np.radians(front); return np.array([sg * np.sin(a) * np.cos(b), -np.sin(a) * np.sin(b), -np.cos(a)])


def way(S, joint, key, s, sg):
    """Direction of a bone in a key pose, in the axes of the bind pose."""
    if joint == "arm": return aim(*key, sg)
    b = S[s + JOINTS[joint][1]]; d = un(np.array(b["tail"]) - b["head"])
    if joint == "hip": return turn(np.array([0, 0, 1.0]), sg * np.radians(key[1]))[0] @ turn(np.array([1.0, 0, 0]), -np.radians(key[0]))[0] @ d
    return turn(np.array(b["frame"])[:, 0], np.radians(key))[0] @ d


DRIVES = []
MIDDLE = ("jaw", "neck")  # joints that are there only once


def drives():
    """What switches the shapes on: the direction of a bone seen from its parent. Each entry: parent, bone, names of the shapes, directions (the first is the bind pose), and the matrix that turns angles to these directions into shares."""
    if not DRIVES:
        S = {b["name"]: b for b in json.load(open(os.path.join(RIG, "skeleton.json")))}
        for joint, (parent, bone, keys) in JOINTS.items():
            for s, sg in (("Left", 1), ("Right", -1)) if joint not in MIDDLE else (("", 1),):
                D = np.array([un(np.array(S[s + bone]["tail"]) - S[s + bone]["head"])] + [way(S, joint, k, s, sg) for k in keys.values()]); A = np.arccos(np.clip(D @ D.T, -1, 1)); n = len(D)
                DRIVES.append((parent if parent + "" in S else s + parent, s + bone, ["%s_%s" % (k, s[0] if s else "M") for k in keys], D, np.linalg.inv(np.block([[A, np.ones((n, 1))], [np.ones((1, n)), np.zeros((1, 1))]]))))
    return DRIVES


def drive(M):
    """How much of every corrective shape a frame needs: {name: share}. Between the key poses the shares go over into each other in straight lines (radial basis functions with the angle itself as kernel)."""
    o = {}
    for parent, bone, names, D, I in drives():
        d = M[parent][0].T @ (M[bone][0] @ D[0]); w = np.r_[np.arccos(np.clip(D @ d, -1, 1)), 1] @ I
        for k, q in zip(names, w[1:]): o[k] = float(np.clip(q, 0, 1))
    return o


class Springs:
    def __init__(s, S, chains, caps, links=(), spring=SPRING, floor=0.0, worn=(), quick=1.0):
        """S: bones by name; chains: lists of bone names from the body to the end; worn: bones of the boxes that hang at her hip."""
        s.S, s.chains, s.floor = S, chains, floor; n = len(chains); m = max(len(c) for c in chains); s.n, s.m = n, m; z = lambda *k: np.zeros((n, m) + k); s.has, s.H, s.D, s.L, s.om, s.da, s.gr, s.ra = np.zeros((n, m), bool), z(3), z(3), z(), z(), z(), z(), z(); s.parent = [S[c[0]]["parent"] for c in chains]; s.hinge = np.zeros(n, bool); s.hold = np.array([HOLD.get(c[0].split("_")[0], 0.0) for c in chains]); s.ax = np.zeros((n, 3)); s.lim = np.zeros((n, 2)); hv = [HEAVY.get(c[0].split("_")[0]) for c in chains]; s.air = np.array([v[0] if v else AIR for v in hv]); s.most = np.array([[np.radians(v[1][min(j, len(v[1]) - 1)]) if v else 0.0 for j in range(m)] for v in hv]); s.corner = [np.array(S[c[0]]["corners"]) - S[c[0]]["head"] if "corners" in S[c[0]] and s.hinge[q] else None for q, c in enumerate(chains)]; s.tips = {(q, j): np.array(S[b]["corners"]) - S[b]["head"] for q, c in enumerate(chains) for j, b in enumerate(c) if "corners" in S[b] and not s.hinge[q]}
        for i, c in enumerate(chains):
            k, d, g, r = spring[c[0].split("_")[0]]; h = c[0].split("_")[0] in HINGE; s.hinge[i] = h
            if h: s.ax[i] = np.array(S[c[0]]["frame"])[:, 0]; s.lim[i] = np.radians(HINGE[c[0].split("_")[0]])
            for j, b in enumerate(c): a, t = np.array(S[b]["head"]), np.array(S[b]["tail"]); s.has[i, j] = True; s.H[i, j], s.L[i, j], s.D[i, j] = a, np.linalg.norm(t - a), un(t - a); s.om[i, j], s.da[i, j], s.gr[i, j], s.ra[i, j] = 2 * np.pi * k * (quick if c[0].split("_")[0] in OVER else 1), d, g, r
        s.lead, s.slack = z(), G9 - s.D * (s.D @ G9)[..., None]
        for i, c in enumerate(chains):
            g, d = LEAD.get(c[0].rsplit("_", 1)[0], (0, 0)) if quick == 1 else (0, 0)  # a jacket has no lead
            for j in range(len(c) // 2, len(c)): s.lead[i, j] = g; s.da[i, j] += d
        s.cb = [c[0] for c in caps]; s.ca, s.ce, s.cr = np.array([c[1] for c in caps]), np.array([c[2] for c in caps]), np.array([c[3] for c in caps]); T = s.H + s.D * s.L[..., None]; mid = s.H + s.D * s.L[..., None] / 2; s.clear = np.zeros((n, m, len(caps)))
        for k in range(len(caps)): d = np.minimum(s._far(T, s.ca[k], s.ce[k]), s._far(mid, s.ca[k], s.ce[k])); s.clear[..., k] = np.minimum(s.cr[k] + s.ra, d - .001)
        c0 = np.array(S["Hips"]["head"]) if "Hips" in S else np.zeros(3); s.O = un((s.H[:, 0] - c0) * [1, 1, 0]); s.keep = np.zeros((2, n, m, len(caps))); ov = np.array([c[0].split("_")[0] in OVER for c in chains]); s.cloth = ov
        for w_, P_ in enumerate((T, mid)):
            for k in range(len(caps)): v = P_ - s._near(P_, s.ca[k], s.ce[k]); so = np.einsum("nmi,ni->nm", v, s.O); l = s._aside(v - so[..., None] * s.O[:, None], s.ca[k], s.ce[k]); g = s._wall(l, s.clear[..., k]); s.keep[w_, ..., k] = np.where(ov[:, None] & s.has & (so > .005) & ("Foot" not in s.cb[k]), np.clip((so - .001) / np.maximum(g, 1e-6), 0, 1), 0)
        ix = {c[0]: i for i, c in enumerate(chains)}; s.lnk = [(ix[a], ix[b], k) for a, b, _q, k in links if a in ix and b in ix]; s.links = [(ix[a], ix[b], j, np.linalg.norm(T[ix[a], j] - T[ix[b], j]), q) for a, b, q, _k in links if a in ix and b in ix for j in range(min(len(chains[ix[a]]), len(chains[ix[b]])))]; s.on = False
        s.press = np.zeros(n); s.first = [c[0].split("_")[0] for c in chains]  # how much a hand holds a chain still
        s.side = np.repeat(np.arange(n)[:, None], 2, 1); s.mid = mid; s.lk = []
        for odd in (0, 1):  # links that share no chain are handled at once
            K = [(a, b, j) for a, b, j, _r, _q in s.links if ov[a] and ov[b] and s._odd(a, b) == odd] + [(ix[a], ix[b], j) for a, b, o in NEAR if o == odd and a in ix and b in ix for j in range(min(len(chains[ix[a]]), len(chains[ix[b]])))]
            if not K: continue
            a, b, j = np.array(K).T; P = np.stack([(1 - f) * Q[a, j] + f * Q[b, j] for Q in (T, mid) for f in BETWEEN], 1); O = np.stack([un((1 - f) * s.O[a] + f * s.O[b]) for _ in (0, 1) for f in BETWEEN], 1); c, e = np.zeros(P.shape[:2] + (len(caps),)), np.zeros(P.shape[:2] + (len(caps),))
            for k in range(len(caps)): c[..., k] = np.minimum(s.cr[k] + s.ra[a, j][:, None], s._far(P, s.ca[k], s.ce[k]) - .001); v = P - s._near(P, s.ca[k], s.ce[k]); so = (v * O).sum(2); g = s._wall(s._aside(v - so[..., None] * O, s.ca[k], s.ce[k]), c[..., k]); e[..., k] = np.where((so > .005) & ("Foot" not in s.cb[k]), np.clip((so - .001) / np.maximum(g, 1e-6), 0, 1), 0)
            s.lk.append((a, b, j, O, c, e))
        s.box = []; s.tw, s.give, s.fa = np.zeros(n), np.zeros(n), np.zeros((n, m))
        for q, c in enumerate(chains):
            B = BOX.get(c[0].split("_")[0])
            if B is None or c[-1] not in worn: continue
            j = len(c) - 1; s.give[q] = LIFT if j else 0; p0, o = np.array(B["at"], float), un(np.array(B["out"], float)); y, z = (g.ravel() for g in np.meshgrid(np.linspace(*B["y"], 5), np.linspace(*B["z"], 5))); P = np.stack([p0[0] - (o[1] * (y - p0[1]) + o[2] * (z - p0[2])) / o[0], y, z], 1); s.box.append(dict(i=q, j=j, P=P - s.H[q, j], at=p0 - s.H[q, j], out=o, y=np.array(B["y"]) - s.H[q, j, 1], z=np.array(B["z"]) - s.H[q, j, 2], turn=np.radians(B["turn"]), gap=B["gap"], clear=np.stack([np.minimum(s.cr[k] + B["cloth"], s._far(P, s.ca[k], s.ce[k]) - .001) for k in range(len(caps))], 1)))
        for x in s.box:  # how near cloth lies to its inner side at rest: it may stay there
            d = lambda Q: (Q - s.H[x["i"], x["j"]] - x["at"]) @ x["out"]; x["end"], x["mid"] = np.maximum(d(T), -x["gap"]), np.maximum(d(mid), -x["gap"]); x["lk"] = [np.maximum(np.stack([d((1 - f) * Q[a, j] + f * Q[b, j]) for Q in (T, mid) for f in BETWEEN], 1), -x["gap"]) for a, b, j, _O, _c, _e in s.lk]
        for a, b, _s, _k in links:
            if a in ix and b in ix: s.side[ix[a], 1], s.side[ix[b], 0] = ix[b], ix[a]

    @staticmethod
    def _outward(o, b):
        """A thigh lifted past the horizontal faces the belly. The cloth on it is pushed up along the body then, never into it. o: side of the leg, b: outward from the body."""
        return un(o - b * np.minimum((o * b).sum(-1, keepdims=True), 0))

    def _mate(s, C, k):
        """The other half of the same leg."""
        b = s.cb[k]; o = b.replace("UpperLeg", "LowerLeg") if "UpperLeg" in b else b.replace("LowerLeg", "UpperLeg"); return C[s.cb.index(o)] if o != b and o in s.cb else None

    def _odd(s, a, b): return [x for x in s.lnk if x[0] == a and x[1] == b][0][2]

    @staticmethod
    def _near(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1); return a + d * t[..., None]
    @staticmethod
    def _far(p, a, b): return np.linalg.norm(p - Springs._near(p, a, b), axis=-1)

    @staticmethod
    def _aside(v, a, b):
        """How far aside of a leg: past its ends the full way counts, a leg is wider than it is only sideways. Otherwise the bent shin pulls the cloth down that lies on the thigh."""
        u = (b - a) / max(np.linalg.norm(b - a), 1e-9); x = v @ u; return np.sqrt(np.maximum((v * v).sum(-1) - x * x, 0) + (WIDE * x) ** 2)

    @staticmethod
    def _wall(l, clear): return clear * np.sqrt(np.maximum(1 - (l / np.maximum(WIDE * clear, 1e-6)) ** 2, 0))

    def settle(s, P):
        R = np.stack([P[b][0] for b in s.parent]); t = np.stack([P[b][1] for b in s.parent]); s.R0, s.t0 = R, t; s.capR = np.stack([P[b][0] for b in s.cb]); s.At = np.einsum("nij,nmj->nmi", R, s.H + s.D * s.L[..., None]) + t[:, None]; s.Tg = s.At.copy(); s.V = np.zeros_like(s.At); s.go = np.zeros_like(s.At); s.Rp, s.tp = R, t; s.now = np.repeat(R[:, None], s.m, 1); s.tw[:] = 0; s.cap0 = s._caps(P); s.on = True

    def _caps(s, P): return np.stack([np.stack([P[b][0] @ a + P[b][1], P[b][0] @ e + P[b][1]]) for b, a, e in zip(s.cb, s.ca, s.ce)])

    def tick(s, P, dt):
        """Moves everything on by dt towards the pose P = {bone: (A, t)}."""
        if not s.on: s.settle(P); return
        R1 = np.stack([P[b][0] for b in s.parent]); t1 = np.stack([P[b][1] for b in s.parent]); c1 = s._caps(P); s.capR = np.stack([P[b][0] for b in s.cb]); k = max(1, int(np.ceil(dt / STEP - 1e-6))); h = dt / k; dR = np.einsum("nji,njk->nik", s.R0, R1); an = np.array([np.linalg.norm([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) for q in dR]); ax = np.array([[q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]] for q in dR]); an = np.arctan2(an, np.trace(dR, axis1=1, axis2=2) - 1); ax = np.where(np.abs(an)[:, None] > 1e-7, ax, [1.0, 0, 0])
        for q in range(1, k + 1): f = q / k; s._step(s.R0 @ turn(ax, an * f), s.t0 * (1 - f) + t1 * f, s.cap0 * (1 - f) + c1 * f, h)
        s.R0, s.t0, s.cap0 = R1, t1, c1

    def _tips(s, i, j, T, head, at):
        """Lifts the end of a joint until no corner of the cloth it carries lies in the floor."""
        for k, c in enumerate(i):
            Q = s.tips.get((c, j))
            if Q is None or min(at[k, 2], head[c, 2]) > s.floor + .35: continue
            A = fromto((T[c] @ s.D[c, j])[None], (at[k] - head[c])[None])[0] @ T[c]; A = turn(at[k] - head[c], s.fa[c, j])[0] @ A; low = head[c, 2] + (Q @ A.T)[:, 2].min(); at[k, 2] += max(s.floor + .003 - low, 0)

    def _ground(s, i, T, head, an):
        """The ground folds a cover over: the nearest angle at which none of its corners lies in the floor, or the one at which it lies least deep."""
        for k, c in enumerate(i):
            if s.corner[c] is None: continue
            a, P = T[k] @ s.ax[c], s.corner[c] @ T[k].T; up = a[2] * (P @ a); A, B = P[:, 2] - up, np.cross(a, P)[:, 2]; low = lambda g: head[k][2] + (A * np.cos(g)[:, None] + B * np.sin(g)[:, None] + up).min(1)
            if low(an[k:k + 1])[0] >= s.floor + .002: continue
            g = np.linspace(s.lim[c, 0], s.lim[c, 1], 61); z = low(g); ok = z >= s.floor + .002; an[k] = g[ok][np.abs(g[ok] - an[k]).argmin()] if ok.any() else g[z.argmax()]
        return an

    def hold_still(s, on):
        """on: {box: 0..1}, a hand lies on what hangs there"""
        s.press = np.array([max([v for k, v in on.items() if k.split("_")[0] == f], default=0.0) for f in s.first])

    def _curl(s, i, w, head, j):
        """How far heavy wool bends from one joint to the next: it may always hang straight down, also from a lifted knee, and it may lie flat on the ground, but it does not roll up like a ribbon in the air."""
        L = s.L[i, j]; near = (1.7 * L - head[:, 2] + s.floor) / (.6 * L); hang = (CURL[1] - np.degrees(np.arccos(np.clip(-w[:, 2], -1, 1)))) / CURL[2]; g = np.clip(np.maximum(near, hang), 0, 1); return np.radians(CURL[0] + (105 - CURL[0]) * g * g * (3 - 2 * g))

    def _bend(s, i, T, at, head, j):
        """Keeps the length, the cone round the resting direction, and for covers the hinge."""
        rest = np.einsum("nij,nj->ni", T, s.D[i, j]); w = at - head; h = s.hinge[i]
        if h.any(): a = np.einsum("nij,nj->ni", T, s.ax[i]); w = np.where(h[:, None], w - a * (w * a).sum(1, keepdims=True), w); an = np.arctan2((np.cross(rest, w) * a).sum(1), (rest * w).sum(1)); an = s._ground(i, T, head, np.clip(an, s.lim[i, 0], s.lim[i, 1])); wh = np.einsum("nij,nj->ni", turn(a, an), rest); w = np.where(h[:, None], wh, w)
        w = un(np.where(np.linalg.norm(w, axis=1, keepdims=True) > 1e-7, w, rest)); c = (rest * w).sum(1); p = un(w - rest * c[:, None]); most = np.where(s.cloth[i], s._curl(i, w, head, j) if j else MAXBEND + np.radians(40) * np.clip(1.5 * (p * np.einsum("nij,nj->ni", T, s.O[i])).sum(1), 0, 1), np.where(s.most[i, j] > 0, s.most[i, j], MAXBEND)); most = most + (s.give[i] if j == 0 else 0); far = (c < np.cos(most)) & ~h  # a skirt may rise over a lifted thigh, but not fold through the body
        if far.any(): w = np.where(far[:, None], rest * np.cos(most)[:, None] + p * np.sin(most)[:, None], w)
        return head + w * s.L[i, j][:, None]

    def _step(s, R, t, C, h):
        pull = G9 - np.einsum("nij,j->ni", R, G9); up = R[:, :, 2]; tip = np.arctan2(np.linalg.norm(up[:, :2], axis=1), up[:, 2]); lev = LEVEL * (1 - np.clip((tip - 1.05) / 1.05, 0, 1) ** 2 * (3 - 2 * np.clip((tip - 1.05) / 1.05, 0, 1))); Rl = np.where(s.cloth[:, None, None], turn(np.stack([up[:, 1], -up[:, 0], 0 * tip + 1e-9], 1), lev * tip) @ R, R); T = R.copy(); head = np.einsum("nij,nj->ni", R, s.H[:, 0]) + t; start = s.At.copy(); hit = np.zeros((s.n, s.m), bool)
        s.under, s.limp = [np.where(s.cloth, np.clip((z_ - head[:, 2]) / w_, 0, 1), 0) for z_, w_ in ((KNEEL, .2), (LIMP, .1))]
        for j in range(s.m):
            i = np.nonzero(s.has[:, j])[0]; Ti = T[i]; own = np.einsum("nij,nj->ni", Rl[i], s.D[i, j]); q_ = s.hold[i][:, None]; tg = head[i] + un(np.einsum("nij,nj->ni", Ti, s.D[i, j]) * (1 - q_) + own * q_) * s.L[i, j][:, None]; carried = (tg - s.Tg[i, j]) / h; s.Tg[i, j] = tg; om = s.om[i, j] * (1 + PRESS[0] * s.press[i]); k = om[:, None] ** 2; d = 2 * (s.da[i, j] + PRESS[1] * s.press[i])[:, None] * om[:, None]; air = s.air[i][:, None]; mo = s.most[i, j]
            if (mo > 0).any(): u0, u1 = un(tg - head[i]), un(s.At[i, j] - head[i]); far = np.clip(np.arccos(np.clip((u0 * u1).sum(1), -1, 1)) / np.where(mo > 0, mo, 9.0) * 2 - 1, 0, 1); far = 1 + 8 * far * far * (3 - 2 * far); k = k * far[:, None]; d = d * np.sqrt(far)[:, None]
            s.V[i, j] = (s.V[i, j] + h * (k * (tg - s.At[i, j]) + d * carried + s.gr[i, j][:, None] * pull[i] + (WEIGHT * s.limp[i])[:, None] * G9 + s.lead[i, j][:, None] * (G9 - np.einsum("nij,nj->ni", Rl[i], s.slack[i, j])))) / (1 + h * (d + air) + h * h * k); at = s._bend(i, Ti, s.At[i, j] + s.V[i, j] * h, head[i], j); s.At[i, j] = at; T[i] = fromto(np.einsum("nij,nj->ni", Ti, s.D[i, j]), at - head[i]) @ Ti; head[i] = at
        tw0 = s.tw.copy(); s.tw *= np.exp(-8 * h); free = np.linalg.norm(s.At - start, axis=2) / h
        for _ in range(2):
            for x in s.box: s._box(x, R, t, C)
            for a, b, j, r, q in s.links:
                w = s.At[b, j] - s.At[a, j]; n = np.linalg.norm(w); g = min(max(n, r * .8), r * 1.15)
                if n > 1e-5 and abs(n - g) > 1e-7: w = w * (.5 * q * (n - g) / n); s.At[a, j] += w; s.At[b, j] -= w
            T = R.copy(); head = np.einsum("nij,nj->ni", R, s.H[:, 0]) + t; at0 = s.At.copy(); s._between(R, head, C); hit |= np.abs(s.At - at0).max(2) > 1e-4
            for j in range(s.m):
                i = np.nonzero(s.has[:, j])[0]; at = s.At[i, j].copy(); was = at.copy()
                for k in range(len(s.cr)):
                    o = s._outward(s.O[i] @ s.capR[k].T, np.einsum("nij,nj->ni", R[i], s.O[i])); mt = s._mate(C, k); at = s._push(at, C[k], s.clear[i, j, k], o, s.keep[0, i, j, k], mt, s.under[i]); mid = (head[i] + at) / 2; at = at + (s._push(mid, C[k], s.clear[i, j, k], o, s.keep[1, i, j, k], mt, s.under[i]) - mid) * 1.6
                hit[i, j] |= np.abs(at - was).max(1) > 1e-4; at[:, 2] = np.maximum(at[:, 2], s.floor + np.minimum(s.ra[i, j], .012)); s._tips(i, j, T, head, at); at = s._bend(i, T[i], at, head[i], j); s.At[i, j] = at; T[i] = fromto(np.einsum("nij,nj->ni", T[i], s.D[i, j]), at - head[i]) @ T[i]; s.now[i, j] = T[i]; head[i] = at
        s.tw = tw0 + np.clip(s.tw - tw0, -7 * h, 7 * h)
        a = np.einsum("nji,nmj->nmi", s.Rp, start - s.tp[:, None]); b = np.einsum("nji,nmj->nmi", R, s.At - t[:, None]); go = b - a; sw = np.linalg.norm(np.einsum("nij,nmj->nmi", R - s.Rp, a), axis=2, keepdims=True) / h * np.where(s.cloth[:, None, None], TRAIL, 0); dv = go - s.go; n = np.linalg.norm(dv, axis=2, keepdims=True); go = s.go + dv * np.minimum(1, SUDDEN * (1 + sw / FAST) * h * h / np.maximum(n, 1e-12)); n = np.linalg.norm(go, axis=2, keepdims=True); go = go * np.minimum(1, (FAST + sw) * h / np.maximum(n, 1e-12)); b = a + go
        X = np.einsum("nij,nmj->nmi", R, b) + t[:, None]; T = R.copy(); head = np.einsum("nij,nj->ni", R, s.H[:, 0]) + t
        for j in range(s.m): i = np.nonzero(s.has[:, j])[0]; at = X[i, j]; at[:, 2] = np.maximum(at[:, 2], s.floor + np.minimum(s.ra[i, j], .012)); s._tips(i, j, T, head, at); at = s._bend(i, T[i], at, head[i], j); s.At[i, j] = at; T[i] = fromto(np.einsum("nij,nj->ni", T[i], s.D[i, j]), at - head[i]) @ T[i]; s.now[i, j] = T[i]; head[i] = at
        s.go = np.einsum("nji,nmj->nmi", R, s.At - t[:, None]) - a; s.Rp, s.tp = R, t
        if s.tips and s.At[s.has & s.cloth[:, None], 2].min() < s.floor + .3: s.fa = s.faces(R, t)[1]
        else: s.fa[:] = 0
        v = (s.At - start) / h; n = np.linalg.norm(v, axis=2); s.V = v * np.minimum(np.minimum(1, 14 / np.maximum(n, 1e-9)), 1 - s.limp[:, None] * hit * (1 - np.minimum(1, free / np.maximum(n, 1e-9))))[..., None]

    def _box(s, x, R, t, C):
        """A box at the hip: the legs push its inner side out and turn it about its length, then it holds the cloth between itself and the leg."""
        i, j = x["i"], x["j"]; root = R[i] @ s.H[i, 0] + t[i]; T0 = R[i][None]; head = s.At[i, 0] if j else root; up = fromto((R[i] @ s.D[i, 0])[None], (head - root)[None])[0] @ R[i] if j else R[i]; A = fromto((up @ s.D[i, j])[None], (s.At[i, j] - head)[None])[0] @ up; o_ = R[i] @ s.O[i]
        for _ in range(6):
            B = turn(A @ s.D[i, j], s.tw[i])[0] @ A; p = head + x["P"] @ B.T; far, best = 1e-4, None
            for k in range(len(s.cr)):
                if s.cb[k] == "Hips" or "Foot" in s.cb[k]: continue
                o = s._outward(s.capR[k] @ s.O[i], o_); w = p - s._near(p, C[k][0], C[k][1]); so = w @ o; c = x["clear"][:, k]; l2 = ((w - so[:, None] * o) ** 2).sum(1); g = np.sqrt(np.maximum(c * c - l2, 0)) - so; g = np.where(l2 < c * c, g, 0); q = g.argmax()
                if g[q] > far: far, best = g[q], (p[q], o * g[q])
            if best is None: break
            r = best[0] - head; o = best[1] / far; u = A @ s.D[i, j]; c = np.cross(r, o); cu = c @ u; cs = c - u * cu; lam = far / (LOOP * (j > 0) + cu * cu / SPIN + cs @ cs / SWAY); s.tw[i] = np.clip(s.tw[i] + cu * lam / SPIN, -x["turn"], x["turn"]); at = s.At[i, j] + np.cross(cs * (lam / SWAY), s.At[i, j] - head)
            if j: new = s._bend(np.array([i]), T0, (head + o * (lam * LOOP))[None], root[None], 0)[0]; at = at + new - head; head = new; s.At[i, 0] = head; up = fromto((R[i] @ s.D[i, 0])[None], (head - root)[None])[0] @ R[i]; s.now[i, 0] = up
            at = s._bend(np.array([i]), up[None], at[None], head[None], j)[0]; s.At[i, j] = at; A = fromto((up @ s.D[i, j])[None], (at - head)[None])[0] @ up; s.now[i, j] = A
        B = turn(A @ s.D[i, j], s.tw[i])[0] @ A; out, on = B @ x["out"], B[:, 1]
        def hold(p, most):
            """Cloth goes back behind the inner side, or round the front or the hind edge if that is nearer."""
            q = (p - head) @ B; d = (q - x["at"]) @ x["out"]; e = np.maximum(np.maximum(x["y"][0] - q[..., 1], q[..., 1] - x["y"][1]), np.maximum(x["z"][0] - q[..., 2], q[..., 2] - x["z"][1])); w = np.clip(1 - e / .04, 0, 1) * (d < .22); deep, fr, bk = np.maximum(d - most, 0), np.maximum(q[..., 1] - x["y"][0] + .04, 0), np.maximum(x["y"][1] + .04 - q[..., 1], 0); ed = np.minimum(fr, bk); inn = deep <= ed; return np.where(deep > 0, w, 0)[..., None] * np.where(inn[..., None], -deep[..., None] * out, np.where(fr < bk, -fr, bk)[..., None] * on)
        ho = s.has & s.cloth[:, None]; hd = np.concatenate([(np.einsum("nij,nj->ni", R, s.H[:, 0]) + t)[:, None], s.At[:, :-1]], 1); g, g2 = hold(s.At, x["end"]), 1.6 * hold((s.At + hd) / 2, x["mid"]); g = np.where(((g2 ** 2).sum(-1) > (g ** 2).sum(-1))[..., None], g2, g); s.At = s.At + np.where(ho[..., None], g, 0)
        f = np.array(BETWEEN * 2); half = np.repeat([1.0, 1.6], len(BETWEEN)); w = half / ((1 - f) ** 2 + f ** 2)
        for (a, b, jj, _O, _c, _e), most in zip(s.lk, x["lk"]):
            ha, hb = (np.where(jj[:, None] > 0, s.At[q, jj - 1], hd[q, 0]) for q in (a, b)); n = len(BETWEEN); r = np.arange(len(a)); Aa, Bb = s.At[a, jj], s.At[b, jj]; F = f[None, :, None]; Pa = np.concatenate([np.repeat(Aa[:, None], n, 1), np.repeat((Aa + ha)[:, None] / 2, n, 1)], 1); Pb = np.concatenate([np.repeat(Bb[:, None], n, 1), np.repeat((Bb + hb)[:, None] / 2, n, 1)], 1); d = hold(Pa * (1 - F) + Pb * F, most); q = (d ** 2).sum(2).argmax(1); g = d[r, q] * w[q][:, None]; s.At[a, jj] += g * (1 - f[q])[:, None]; s.At[b, jj] += g * f[q][:, None]
        T = R.copy(); hh = hd[:, 0].copy()  # lengths and cones again
        for jj in range(s.m): q = np.nonzero(ho[:, jj])[0]; at = s._bend(q, T[q], s.At[q, jj], hh[q], jj); s.At[q, jj] = at; T[q] = fromto(np.einsum("nij,nj->ni", T[q], s.D[q, jj]), at - hh[q]) @ T[q]; s.now[q, jj] = T[q]; hh[q] = at

    def _between(s, R, base, C):
        """The cloth between two linked chains keeps off the legs too: of the points between them the one that lies deepest moves both chains. Without it a lifted thigh comes up between them."""
        f = np.array(BETWEEN * 2); half = np.repeat([1.0, 1.6], len(BETWEEN)); w = half / ((1 - f) ** 2 + f ** 2)
        for a, b, j, O, c, e in s.lk:
            ha, hb = (np.where(j[:, None] > 0, s.At[i, j - 1], base[i]) for i in (a, b)); n = len(BETWEEN); r = np.arange(len(a))
            for k in range(len(s.cr)):
                A, B = s.At[a, j], s.At[b, j]; F = f[None, :, None]; Pa = np.concatenate([np.repeat(A[:, None], n, 1), np.repeat((A + ha)[:, None] / 2, n, 1)], 1); Pb = np.concatenate([np.repeat(B[:, None], n, 1), np.repeat((B + hb)[:, None] / 2, n, 1)], 1); P = Pa * (1 - F) + Pb * F; o = s._outward(O @ s.capR[k].T, np.einsum("nij,nqj->nqi", R[a], O))
                d = s._push(P.reshape(-1, 3), C[k], c[..., k].ravel(), o.reshape(-1, 3), e[..., k].ravel(), s._mate(C, k), np.repeat(s.under[a], P.shape[1])).reshape(P.shape) - P; q = np.linalg.norm(d, axis=2).argmax(1); g = d[r, q] * w[q][:, None]; s.At[a, j] += g * (1 - f[q])[:, None]; s.At[b, j] += g * f[q][:, None]

    @staticmethod
    def _push(p, c, clear, o, keep, mate=None, under=0.0):
        """Out of a leg: the shortest way, or for cloth with a side (keep > 0) towards that side o of the leg. Of thigh and shin only the nearer one does that: the cloth on the thigh of a bent leg lies behind the shin, and belongs there."""
        q = Springs._near(p, c[0], c[1]); w = p - q; d = np.linalg.norm(w, axis=1); m = (d < clear) & (d > 1e-5) & (keep <= 0); so = (w * o).sum(1); v = w - so[:, None] * o; g = keep * Springs._wall(Springs._aside(v, c[0], c[1]), clear)
        near = 1.0 if mate is None else np.clip((Springs._far(p, mate[0], mate[1]) - d) / SOFT + .5, 0, 1); u = un(c[1] - c[0]); x = v @ u; e = v - x[:, None] * u; ln = np.linalg.norm(e, axis=1); fw = g - so; asd = np.where(ln > 1e-4, np.sqrt(np.maximum((WIDE * clear) ** 2 - (WIDE * x) ** 2, 0)) - ln, 9.0); k = np.clip((asd - SLIP * fw) / .02 + .5, 0, 1)  # what hangs beside the leg and is brushed by it slips off sideways
        rest = under * np.clip((.75 - np.abs(u[2])) / .25, 0, 1) * np.clip((q[:, 2] - p[:, 2]) / .02, 0, 1) * np.clip((.35 - q[:, 2]) / .1, 0, 1)  # she kneels on it: it stays under the leg
        return p + (1 - np.reshape(rest, (-1, 1))) * (np.where(m[:, None], q + w * (clear / np.maximum(d, 1e-9))[:, None], np.where(((keep > 0) & (g > 0) & (so < g))[:, None], p + (o * (k * fw)[:, None] + e / np.maximum(ln, 1e-9)[:, None] * ((1 - k) * np.minimum(asd, 1.0))[:, None]) * np.reshape(near, (-1, 1)), p)) - p)

    def faces(s, R=None, t=None):
        """Angle by which every joint turns about its own length, so that it faces as the cloth between its neighbours does. Without it a skirt that is spread wide or pushed into a deep fold keeps the light and the thickness of its resting shape."""
        a = np.zeros((s.n, s.m)); R, t = (s.R0, s.t0) if R is None else (R, t); head = np.concatenate([(np.einsum("nij,nj->ni", R, s.H[:, 0]) + t)[:, None], s.At[:, :-1]], 1); mid = (head + s.At) / 2; u = un(s.At - head)
        for i, j in zip(*np.nonzero(s.has)):
            p, q = (k if s.has[k, j] else i for k in s.side[i])
            if p == q: a[i, j] = s._flat(i, j, u[i, j], mid[i, j, 2], a[i, j - 1]) if s.cloth[i] and j else s.tw[i] if any(x["i"] == i and x["j"] == j for x in s.box) else 0; continue
            r, v = s.now[i, j] @ (s.mid[q, j] - s.mid[p, j]), mid[q, j] - mid[p, j]; w = np.linalg.norm(v); r, v = r - u[i, j] * (r @ u[i, j]), v - u[i, j] * (v @ u[i, j]); a[i, j] = s._flat(i, j, u[i, j], mid[i, j, 2], np.clip(np.linalg.norm(v) / max(w, 1e-6) * 2.5 - .5, 0, 1) * np.arctan2(u[i, j] @ np.cross(r, v), r @ v))
        return u, a

    def _flat(s, i, j, u, z, a):
        """Cloth that lies on the ground lies flat: its outside is up when it trails away from her, down when it is tucked under her."""
        if not s.cloth[i]: return a
        w = (np.clip((s.floor + .20 - z) / .10, 0, 1) * np.clip((.8 - abs(u[2])) / .4, 0, 1)); w = w * w * (3 - 2 * w)
        if w <= 0: return a
        n = s.now[i, j] @ s.O[i]; n = n - u * (n @ u); up = np.array([0, 0, 1.0]) - u * u[2]; o = s.R0[i] @ s.O[i]; up = up * (1 if u @ (o * [1, 1, 0]) > -.2 else -1); b = np.arctan2(u @ np.cross(n, up), n @ up); return a + w * ((b - a + np.pi) % (2 * np.pi) - np.pi)

    def bones(s):
        """{bone: (A, t)} of all chains."""
        o = {}; u, a = s.faces()
        for i, c in enumerate(s.chains):
            head = s.R0[i] @ s.H[i, 0] + s.t0[i]
            for j, b in enumerate(c): A = turn(u[i, j], a[i, j])[0] @ s.now[i, j]; o[b] = (A, head - A @ s.H[i, j]); head = s.At[i, j]
        return o


class Stage:
    HANG = dict(upper=(.20, .10, -.97), lower=(.10, -.30, -.95), hand=(10, 5, 30), fingers=((12, 18, 24, 30), 3, (10., 4., 0.)), swing=.8)  # the left arm when no book is worn: ways of upper and lower arm, hand (flex, dev, pron), fingers
    SHARE = .6  # of the roll that the twist bones take
    YOKE = ("Left", "Yoke_L", 1, 1.0), ("Right", "Yoke_R", -1, 1.1)
    GIVE = 1.0  # how far the bone between trunk and arm draws in when the arm goes to the front

    # Her arm keeps off what hangs at her hip: which arm, which bone, the outer side of the box (distance from her middle, how much it grows to the back), its edges, all in the bind pose.
    OFF = ("Left", "Folio_2", 1, .285, .25, (-.147, .140), (.712, 1.07)), ("Right", "Satchel_1", -1, .264, .04, (-.154, .146), (.794, 1.02))
    WEARS = dict(a=("Folio_2",), tweed=("Satchel_1",), under=())

    def __init__(s, chains=("chains.json",), hair=True, look="a"):
        s.arm = None; s.worn, s.quick = s.WEARS.get(look, ()), SHORT[look][1] if look in SHORT else 1.0
        s.B = json.load(open(os.path.join(RIG, "skeleton.json"))); ex = [b for c in chains for b in json.load(open(os.path.join(RIG, c)))]; h = os.path.join(WORK, "hair", "hair_bones.json")
        if hair and os.path.exists(h): ex += json.load(open(h))
        s.S = {b["name"]: b for b in s.B + ex}; g = {}
        for b in ex:
            if not b["name"].startswith(("Swag", "Yoke")) and not b["name"].endswith("_Half"): g.setdefault(b["name"] if b["name"].startswith("Cover") else b["name"].rsplit("_", 1)[0], []).append(b["name"])
        s.chains = list(g.values()); s.swag = [b["name"] for b in ex if b["name"].startswith("Swag")]; s.links = LINKS; s.caps = capsules(s.S); s.J = {n: np.array(b["head"]) for n, b in s.S.items()}; s.T = {n: np.array(b["tail"]) for n, b in s.S.items()}; s.free = s._hanging()

    def _twist(s, M):
        for S in ("Left", "Right"):
            for b, src, base, sg in ((S + "LowerArm", S + "Hand", S + "LowerArm", 1), (S + "UpperArm", S + "UpperArm", S + "Shoulder", -1)):
                u = un(s.T[b] - s.J[b]); a = roll(M[base][0].T @ M[src][0], u); A = M[b][0] @ turn(u, sg * s.SHARE * a)[0]; M[b + "_Twist"] = (A, M[b][0] @ s.J[b] + M[b][1] - A @ s.J[b])
            if S + "UpperArm_Half" in s.J:  # half of the arm's swing; A is still the upper arm without most of its roll
                b, C = S + "UpperArm", M[S + "Shoulder"][0]; r = C.T @ A; w = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]); a = np.arctan2(np.linalg.norm(w) / 2, (np.trace(r) - 1) / 2); H = C @ turn(un(w), a / 2)[0] if a > 1e-6 else C
                H = H * (1 - s.GIVE * (1 - (un(w)[1] ** 2 if a > 1e-6 else 1)) * (1 - np.cos(a / 2))); M[b + "_Half"] = (H, M[b][0] @ s.J[b] + M[b][1] - H @ s.J[b])  # raised sideways it keeps its size; held out to the front it draws in, or the armpit opens to a hole
        C, c = M["UpperChest"]  # a collarbone that comes up pushes the book cover on its side shut behind the head, and the collar it is sewn to with it
        for S, b, sg, k in s.YOKE:
            if b not in s.J: continue
            d = un(s.J[S + "UpperArm"] - s.J[S + "Shoulder"]); e = max(np.degrees(np.arcsin(np.clip((C.T @ M[S + "Shoulder"][0] @ d)[2], -1, 1)) - np.arcsin(d[2])), 0); F = np.array(s.S[b]["frame"]); A = C @ turn(F[:, 2], np.radians(sg * k * (e + e * e / 120)))[0]; M[b] = (A, C @ s.J[b] + c - A @ s.J[b])
        return M

    def _touch(s, S):
        """Balls along forearm and hand: bone, middle, radius."""
        J, T = s.J, s.T; e, h = J[S + "LowerArm"], J[S + "Hand"]; o = [(S + "LowerArm", e + (h - e) * .72, .054), (S + "Hand", h, .040), (S + "Hand", (h + J[S + "MiddleProximal"]) / 2, .034)]
        for f in ("Index", "Middle", "Ring", "Little"): o += [(S + f + "Proximal", J[S + f + "Proximal"], .020), (S + f + "Intermediate", J[S + f + "Intermediate"], .014), (S + f + "Distal", J[S + f + "Distal"], .012), (S + f + "Distal", T[S + f + "Distal"], .010)]
        return o + [(S + "ThumbIntermediate", J[S + "ThumbIntermediate"], .018), (S + "ThumbDistal", J[S + "ThumbDistal"], .014), (S + "ThumbDistal", T[S + "ThumbDistal"], .011)]

    def _near_box(s, M, S, box, sg, far, lean, ys, zs, at=None):
        """For every ball of an arm: its place in the world, how deep it is in the box, and how much it is beside it (1) or past its edges (0). at: another place of the box than the one in M."""
        A, t = at or M[box]
        for b, p, r in s._touch(S):
            w = M[b][0] @ p + M[b][1]; q = (w - t) @ A; k = 1.0
            for v, (lo, hi), m in ((q[1], ys, .07), (q[2], zs, .06)):
                for d in (v - (lo - r - m), hi + r + m - v): e = min(max(d / m, 0), 1); k *= e * e * (3 - 2 * e)
            yield b, w, far + lean * q[1] + r - sg * q[0], k

    def _on(s, M, worn=None):
        """0..1 for every box: how much the clip lays the hand on it. Box where it hangs when she stands still."""
        o = {}
        for S, box, *r in s.OFF:
            if box in (worn or s.worn) and box in s.J: o[box] = max((min(max(g / .012, 0), 1) ** 2 * (3 - 2 * min(max(g / .012, 0), 1)) * k for b, _w, g, k in s._near_box(M, S, box, *r, at=M["Hips"]) if "Arm" not in b), default=0.0)
        return o

    def _apart(s, M, share=1.0):
        """The hand keeps to the box at her hip as the clip has it when the box hangs still: the whole arm is pushed out when the box swings against it, and follows it back when the hand lies on it. share: 0 while a clip leads the hand to it."""
        for S, box, sg, *r in s.OFF:
            if box not in s.worn or box not in M: continue
            c = M[S + "UpperArm"][0] @ s.J[S + "UpperArm"] + M[S + "UpperArm"][1]; out = M[box][0] @ np.array([sg, 0, 0.0]); most, axis = -9.0, None
            for (b, w, g, k), (_b, _w, g0, _k) in zip(s._near_box(M, S, box, sg, *r), s._near_box(M, S, box, sg, *r, at=M["Hips"])):
                go = g - max(g0, 0); l = w - c; x = np.cross(l, out); n = np.linalg.norm(x); go = go * (k if go > 0 else 1) / max(n, .3 * np.linalg.norm(l))
                if go > most: most, axis = go, x / n
            most = min(most, np.radians(30)) * share if most > 0 else max(most, -.06) * share * s._on(M).get(box, 0)
            if abs(most) < 1e-4: continue
            Q, H = turn(axis, most)[0], turn(axis, most / 2)[0]
            for b in M:
                if b.startswith(S) and any(k in b[len(S):] for k in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")): q = H if b.endswith("_Half") else Q; a, d = M[b]; M[b] = (q @ a, c + q @ (d - c))
        return M

    def _swag(s, M, grip=0.0):
        """The chain from belt to book, the same rules as HeroRopes.cs: it keeps its length, runs out of the ring when the book flies away and goes through the fist while she holds it. What lies behind the ring is shrunk to nothing."""
        if not s.swag: return M
        P = np.array([s.J[b] for b in s.swag] + [s.T[s.swag[-1]]]); n = len(P) - 1; way = np.r_[np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)[::-1])[::-1], 0]; first = sum(1 for b in s.swag if s.S[b].get("park")); shown = way[first]; R, t = M["Hips"]; ring = R @ P[first] + t; end = M["Folio_2"][0] @ P[-1] + M["Folio_2"][1]; h = s.J["LeftHand"]; k = h * .45 + s.J["LeftMiddleProximal"] * .55 + np.array(s.S["LeftHand"]["frame"]) @ [0, 0, .025]; fist = M["LeftHand"][0] @ k + M["LeftHand"][1]
        far, tf, rest = np.linalg.norm(ring - end), np.linalg.norm(end - fist), np.linalg.norm(fist - ring); free = max(shown, far * 1.004); g = grip * grip * (3 - 2 * grip); length = free * (1 - g) + max(shown, tf + rest * 1.05) * g; st = max(1, length / way[0]); calm = (1 - g) * np.clip(1 - abs(far - np.linalg.norm(P[first] - P[-1])) / .12, 0, 1); inn = un(np.array([M["root"][0] if "root" in M else 0, M["root"][1] if "root" in M else 0, ring[2]]) - ring)
        q = way * st; X = np.empty((n + 1, 3)); vis = q <= length + 1e-9; X[~vis] = ring + inn * (q[~vis] - length)[:, None]; a = hang(end, ring, free, at=np.minimum(q[vis], free))
        if g > 0: u = q[vis]; b = end + (fist - end) * np.clip(u / max(tf, 1e-4), 0, 1)[:, None]; o = u > tf; b[o] = hang(fist, ring, max(length - tf, rest * 1.004), at=u[o] - tf); a = a * (1 - g) + b * g
        off = np.zeros((n + 1, 3)); r0 = way <= shown + 1e-6; off[r0] = P[r0] - hang(P[-1], P[first], shown, at=way[r0]); X[vis] = a + (off @ R.T)[vis] * calm
        for i, b in enumerate(s.swag):
            A = fromto((R @ un(P[i + 1] - P[i]))[None], (X[i + 1] - X[i])[None])[0] @ R
            if q[i + 1] > length + .03: A = A * .001
            M[b] = (A, X[i] - A @ P[i])
        return M

    def _loose(s, M, on, swing):
        """The left arm without a book at her hip: as far as the clip lays the hand on the book (on), it hangs from the shoulder instead and swings with the right leg (swing: degrees forward)."""
        F = s.free; C = M["UpperChest"][0]; up = un(C[:, 2] + np.array([0, 0, 1.0])); x = un(C[:, 0] - up * (C[:, 0] @ up)); B = np.stack([x, np.cross(up, x), up], 1) @ turn(np.array([1.0, 0, 0]), -np.radians(swing))[0]; el = turn(F["bend"], np.radians(.6 * max(swing, 0)))[0]
        way = lambda A, G: A @ turn(*(lambda w: (un(w[0]) if w[1] > 1e-6 else np.array([1.0, 0, 0]), on * w[1]))(s._axis(A.T @ G)))[0]; at = M["LeftUpperArm"][0] @ s.J["LeftUpperArm"] + M["LeftUpperArm"][1]; old = {b: M[b][0] for b in M if b.startswith("Left")}; new = {}
        def put(b, A, p): new[b] = A; M[b] = (A, p - A @ s.J[b])
        U = B @ F["LeftUpperArm"]; put("LeftUpperArm", way(old["LeftUpperArm"], U), at); e = M["LeftUpperArm"][0] @ s.J["LeftLowerArm"] + M["LeftUpperArm"][1]; put("LeftLowerArm", way(old["LeftLowerArm"], U @ F["LeftLowerArm"] @ el), e); w = M["LeftLowerArm"][0] @ s.J["LeftHand"] + M["LeftLowerArm"][1]
        put("LeftHand", way(old["LeftHand"], U @ F["LeftLowerArm"] @ el @ F["LeftHand"]), w)
        for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
            up_ = "LeftHand"
            for k in ("Proximal", "Intermediate", "Distal"): b = "Left" + f + k; p = M[up_][0] @ s.J[b] + M[up_][1]; put(b, new[up_] @ way(old[up_].T @ old[b], F[b]), p); up_ = b

    @staticmethod
    def _axis(r): w = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]); n = np.linalg.norm(w); return w, np.arctan2(n / 2, (np.trace(r) - 1) / 2)

    def _hanging(s):
        """Rotations of the hanging left arm: the upper arm in the upright frame of the chest, everything else in that of the bone before it."""
        import importlib.util as u; q = u.spec_from_file_location("motion_body", os.path.join(HERE, "motion", "body.py")); b = u.module_from_spec(q); q.loader.exec_module(b)  # there is another body.py beside this file
        d = lambda a, e: un(s.J[e] - s.J[a]); U = fromto(d("LeftUpperArm", "LeftLowerArm")[None], un(np.array(s.HANG["upper"], float))[None])[0]; L = fromto((U @ d("LeftLowerArm", "LeftHand"))[None], un(np.array(s.HANG["lower"], float))[None])[0] @ U; H = b.hand_from_arm("Left", np.eye(3), *s.HANG["hand"]).reshape(3, 3); F = dict(LeftUpperArm=U, LeftLowerArm=U.T @ L, LeftHand=H, bend=b.F[b.IDX["LeftLowerArm"]][:, 0])
        F.update({k: v.reshape(3, 3) for k, v in b.curl("Left", *s.HANG["fingers"]).items()}); return F

    def _stride(s, M):
        """How far the right leg is in front of the left one, half of it, in degrees."""
        a = {S: M["Hips"][0].T @ M[S + "UpperLeg"][0] @ un(s.J[S + "LowerLeg"] - s.J[S + "UpperLeg"]) for S in ("Left", "Right")}; f = {S: np.degrees(np.arctan2(-v[1], -v[2])) for S, v in a.items()}; return float(np.clip(s.HANG["swing"] * (f["Right"] - f["Left"]) / 2, -30, 30))

    def _frame(s, p):
        """Bones of the body from a Posed of motion/clip.py."""
        import clip
        M = {n: (p.R[i], p.P[i] + p.root - p.R[i] @ clip.J[i]) for i, n in enumerate(clip.NAMES) if not n.endswith("_Twist") and n != "Root"}
        if "Folio_2" not in s.worn and "Folio_2" in s.J:
            h = 1 / 60; on, sw = s._on(M, ("Folio_2",))["Folio_2"], s._stride(M); s.arm = (on, sw) if s.arm is None else (s.arm[0] + (on - s.arm[0]) * (1 - np.exp(-h / .05)), s.arm[1] + (sw - s.arm[1]) * (1 - np.exp(-h / .07)))
            if s.arm[0] > 1e-3: s._loose(M, *s.arm)
        return s._twist(M)

    def play(s, name, times, fps=60, rounds=2, before=1.0):
        """Frames of a clip at the given times (seconds from its start). A loop has run some rounds before, a single clip comes out of standing still."""
        import clip
        w = clip.load(name); sp = Springs(s.S, s.chains, s.caps, s.links, worn=s.worn, quick=s.quick); out = {}; s.arm = None; t0 = -rounds * w.seconds if w.loop else -before; n = int(round((max(times) - t0) * fps)) + 1; tt = sorted(times); k = 0; dt = 1 / fps; sp.floor = 0
        for i in range(n + 1):
            t = t0 + i * dt; q = w.at(t) if w.loop else w.at(max(t, 0)); M = s._frame(q); lead = 1.0 if q.folio is None or t < 0 else float(np.clip(max(1 - t / .1, (t - w.seconds) / .15 + 1), 0, 1)); sp.hold_still({k_: v * lead for k_, v in s._on(M).items()}); sp.tick(M, dt)
            while k < len(tt) and tt[k] <= t + dt / 2:
                N = dict(M); N.update(sp.bones())
                if q.folio is not None and t >= 0: s._flying(N, q)
                s._apart(N, lead)
                ev = w.events; gr = float(np.clip((t - ev["grip"]) / .07, 0, 1) * np.clip((ev["let"] - t) / .07, 0, 1)) if "grip" in ev else 0.0; N["root"] = q.root; out[tt[k]] = s._swag(N, gr); k += 1
        return [out[t] for t in times]

    def _flying(s, N, q):
        R, P = q.folio; m = np.array([.226, 0, .868]); A0, t0 = N["Folio_2"]; far = np.linalg.norm((P + q.root) - (A0 @ m + t0)); f = 1.0; N["Folio_2"] = (R, P + q.root - R @ m); h = s.J["Folio_1"]; a = N["Hips"][0] @ h + N["Hips"][1]; e = R @ s.T["Folio_1"] + N["Folio_2"][1]; A = fromto((N["Hips"][0] @ un(s.T["Folio_1"] - h))[None], (e - a)[None])[0] @ N["Hips"][0]
        w = min(max((far - .02) / .08, 0), 1); u, _s, v = np.linalg.svd(A * (1 - w) + N["Hips"][0] * w); A = u @ v; N["Folio_1"] = (A, a - A @ h)  # the loop stays at the belt, empty, when she tears the book out of it

    def still(s, G=None, L=None, root=(0, 0, 0), feet=None, arms=None, seconds=1.6, ramp=.9):
        """The body in one pose. It moves there from rest within ramp seconds, so that a leg pushes the cloth ahead of it as it does in the game, and the cloth then has some time to come to rest."""
        J = {k: s.J[k] for k in rig.BONES}; T = {k: s.T[k] for k in rig.TIPS}; ax = dict(X=rig.X, Y=rig.Y, Z=rig.Z)
        def at(k):
            g, l = ({n: [(ax.get(a, a) if isinstance(a, str) and q else a, d * k) for a, d in v] for n, v in (Q or {}).items()} for Q, q in ((G, 1), (L, 0))); r = tuple(np.asarray(root, float) * k); f = {n: tuple(np.asarray(v, float) * k) if np.ndim(v) else v * k for n, v in (feet or {}).items()}
            return s._twist(dict((rig.stand(J, T, g, l, r, f, arms=arms) if feet is not None else rig.pose(G=g, L=l, root=r, J=J, T=T))[0]))
        M = at(1.0); sp = Springs(s.S, s.chains, s.caps, s.links, worn=s.worn, quick=s.quick); low = min((M[S + "Toes"][0] @ (s.T[S + "Toes"] - [0, 0, s.T[S + "Toes"][2]]) + M[S + "Toes"][1])[2] for S in ("Left", "Right")); sp.floor = min(0, low); sp.settle(at(0.0)); n = int(ramp * 60)
        for q in range(1, n): k = q / n; sp.tick(at(k * k * (3 - 2 * k)), 1 / 60)
        for _ in range(int(seconds * 60)): sp.tick(M, 1 / 60)
        N = s._apart({**M, **sp.bones()}); N["root"] = np.zeros(3); return s._swag(N)


def hang(a, b, L, n=0, g=(0, 0, -1.0), at=None):
    """n points of a chain of length L hanging between a and b, or the points at given distances from a."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = -un(np.asarray(g, float)); d = b - a; v = d @ u; hv = d - u * v; H = np.linalg.norm(hv); L = max(L, np.linalg.norm(d) * 1.0005)
    if H < 1e-4: hv = np.array([1e-4, 0, 0]); H = 1e-4
    e = hv / H; k = np.sqrt(L * L - v * v) / H; lo, hi = 1e-4, 60.0
    for _ in range(70):
        m = (lo + hi) / 2
        if np.sinh(min(m, 300)) / m < k: lo = m
        else: hi = m
    z = (lo + hi) / 2; c = H / (2 * z); x0 = H / 2 - c * np.arctanh(np.clip(v / L, -1 + 1e-12, 1 - 1e-12)); sa = np.linspace(0, L, n) if at is None else np.asarray(at, float); s0 = c * np.sinh(-x0 / c); x = x0 + c * np.arcsinh((sa + s0) / c); y = c * np.cosh((x - x0) / c) - c * np.cosh(x0 / c); return a + e * x[:, None] + u * y[:, None]


def skin(D, M, keys=("V", "N")):
    """Points and normals of a zone (arrays V, N, W, bones) in a frame."""
    V, W, B = np.asarray(D["V"], float), D["W"], [str(b) for b in D["bones"]]; o = np.zeros_like(V); N = np.zeros_like(V); n0 = np.asarray(D["N"], float)
    for k, w in drive(M).items():
        if w > .004 and "shape_" + k in D: V = V + w * D["shape_" + k]; n0 = n0 + w * D["nshape_" + k]
    for k, b in enumerate(B):
        i = np.nonzero(W[:, k] > 1e-5)[0]
        if len(i): A, t = M[b]; w = W[i, k, None]; o[i] += w * (V[i] @ A.T + t); N[i] += w * (n0[i] @ A.T)
    return o, un(N)
