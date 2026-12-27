"""People of the game: a body with its own proportions and face, dressed with the hero's patterns.  python person.py townsman [...]

Everything is drafted and draped in the neutral pose of the game model.  -> hero/work/people/<id>.npz (high model, for look and bake)
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "hero"))
import plain as Pl, classes as K, figure as f, tailor as T, rig
from hero import *
from designs import two, flat, blades
from sculpt import smoothstep
from who import WHO
OUT = os.path.join(T.WORK, "people"); os.makedirs(OUT, exist_ok=True)


def head_ring(b, J, z, th, off):
    """Points round the skull at height z above the head joint, th 0 = front."""
    c = J["Head"]; V = b.V[(np.abs(b.V[:, 2] - c[2] - z) < .006) & (b.bone(("Head",)) > .5)]; m = V[:, :2].mean(0)
    # ears are no part of the ring
    V = V[np.abs(V[:, 0]) < .082]; r = T.hull_radius(V[:, :2] - m, np.zeros(2)); r = np.interp(np.angle(np.exp(1j * th)), np.append(T.TH, np.pi), np.append(r, r[0])) + off
    return np.stack([m[0] + r * np.sin(th), m[1] - r * np.cos(th), np.full(len(th), c[2] + z)], 1)


def pressed(g, V, k=.90, up=15, down=30, sig=4.5):
    """Cloth held up by both armpits falls into a swag below the chest that reads as muscles. An iron takes it out: the columns of front and back are evened out from the shoulder blades to the waist."""
    V = V.copy()
    for n, p in g.panels.items():
        if not n.endswith(("Front", "Back")): continue
        i = p["id"]; X = V[i]; r = np.arange(len(i)); q = np.exp(-.5 * ((r[:, None] - r[None]) / sig) ** 2); q /= q.sum(1, keepdims=True); Y = np.einsum("ab,bcd->acd", q, X); c = np.arange(i.shape[1]); h = np.exp(-.5 * ((c[:, None] - c[None]) / 1.6) ** 2); h /= h.sum(1, keepdims=True); Y = np.einsum("ab,cbd->cad", h, Y)
        w = smoothstep((r - (g.va - up)) / 7) * smoothstep((g.va + down - r) / 14); e = np.where(r[:, None] <= g.va, smoothstep((len(c) - 1 - c[None]) / 6), 1 - .0 * c[None]); w = (w[:, None] * e * k)[..., None]; Z = X * (1 - w) + Y * w; Z[:, 0, 0] = X[:, 0, 0] * (1 - w[:, 0, 0]) + Y[:, 0, 0] * w[:, 0, 0]; V[i] = Z
    s = np.concatenate([np.asarray(q).reshape(-1, 2) for q in g.sews]); m = V[s].mean(1); near = np.linalg.norm(V[s[:, 0]] - V[s[:, 1]], axis=1) < .05; V[s[near, 0]] = V[s[near, 1]] = m[near]
    # below the last button the right front lies under the left one, a finger's breadth further in: two sheets in one place cut through each other once the body moves
    a, b = g.panels["LeftFront"]["id"], g.panels["RightFront"]["id"]; o = np.nonzero(np.linalg.norm(V[a[:, 0]] - V[b[:, 0]], axis=1) < 1e-5)[0].max(); mid = np.array([0, V[:, 1].mean(), 0]); r = np.arange(len(b)); low = np.repeat(smoothstep((r - o) / 5)[:, None], b.shape[1], 1).ravel(); R = b.ravel(); L = a[max(o - 2, 0):].ravel(); T3 = T.cKDTree(V[L] * [1, .25, 1]); d, i = T3.query(V[R] * [1, .25, 1]); u = V[R] - mid; u[:, 2] = 0; u /= np.linalg.norm(u, axis=1)[:, None]; clear = ((V[L[i]] - V[R]) * u).sum(1); V[R] -= u * (np.clip(.024 - clear, 0, .07) * low * (d < .028))[:, None]
    for _ in range(3):  # and without a step where the overlap ends
        X = V[b]; Y = X.copy(); Y[1:-1, 1:-1] = .5 * X[1:-1, 1:-1] + .125 * (X[2:, 1:-1] + X[:-2, 1:-1] + X[1:-1, 2:] + X[1:-1, :-2]); V[b] = X + (Y - X) * smoothstep((r - o - 1) / 5)[:, None, None]
    # a worn jacket has no padding: the shoulder slopes from the neck and the head of the sleeve sinks into it
    x, z = np.abs(V[:, 0]), V[:, 2]; top = z[(x > .16) & (x < .20)].max(); w = smoothstep((x - .085) / .11) * smoothstep((z - top + .115) / .10); V[:, 2] -= .034 * w; V[:, 0] -= np.sign(V[:, 0]) * .014 * w * smoothstep((x - .15) / .05)
    return V


def outward(V, F):
    """Closed pieces (eyes, soles, caps, combed hair) with their outer side out; inside out they get no daylight in the game."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    V = np.asarray(V, float); F = [tuple(int(q) for q in t) for t in F]; T_ = np.array([(t[0], t[i], t[i + 1]) for t in F for i in range(1, len(t) - 1)]); E = np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]); n, c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V),) * 2)); num = np.maximum(np.bincount(c, minlength=n), 1); m = np.stack([np.bincount(c, V[:, i], n) / num for i in range(3)], 1); k = c[T_[:, 0]]; X = V[T_] - m[k][:, None]
    vol = np.bincount(k, np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])) / 6, n); A = np.bincount(k, np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) / 2, n); u, ct = np.unique(np.sort(E, 1) @ [len(V), 1], return_counts=True); ce = c[u // len(V)]; free = np.bincount(ce[ct == 1], minlength=n) < .12 * np.maximum(np.bincount(ce, minlength=n), 1); turn = free & (vol < -.004 * A ** 1.5); return [t[::-1] if turn[c[t[0]]] else t for t in F]


# how a man's trousers are cut: width at the shoe, ironed crease, turn-up
LEGS = dict(npc_hollis_marsh=(.96, .006, 0), npc_abijah_lowe=(1.02, 0, 0), npc_eben_coffin=(1.04, 0, 0), npc_dutch_calloway=(.90, .007, 0), npc_silas_penhallow=(.94, .006, .0055), npc_ozias_pell=(1.16, 0, 0), npc_townsfolk_male=(1.08, 0, .006), npc_amos_tilley=(1.0, .005, 0), zealot=(1.12, 0, 0), gunfighter=(.92, 0, 0))
# where the upper front of a closed coat ends, metres from the middle
LIPS = dict(npc_miriam_coffin=.08, npc_hollis_marsh=.03, npc_tom_greeley=.02, npc_abijah_lowe=.05, npc_eben_coffin=0, npc_ada_thessaly=.03, npc_winifred_oakes=.16, npc_townsfolk_female=.12, npc_ruth_ingersoll=.16, npc_constance_wainwright=.12, npc_adelaide_voss=.13, npc_delphine_rook=.08, npc_ozias_pell=.04)  # how red the lips are
MOUTH = dict(npc_miriam_coffin=(.0034, 1.10), npc_ada_thessaly=(.0150, .92), npc_winifred_oakes=(.0050, 1.06), npc_townsfolk_female=(.0056, 1.08), npc_ruth_ingersoll=(.0050, 1.04), npc_constance_wainwright=(.0036, 1.12), npc_adelaide_voss=(.0040, 1.10), npc_delphine_rook=(.0030, 1.10))  # lips set back by so many metres, so much of their width
CLEAN = dict(npc_miriam_coffin=.80, npc_tom_greeley=.40, npc_hollis_marsh=.60, zealot=.95, npc_ada_thessaly=.28, npc_winifred_oakes=.55, npc_constance_wainwright=.65, npc_adelaide_voss=.70, npc_ruth_ingersoll=.65, npc_townsfolk_female=.75, npc_delphine_rook=.75)  # how much weather the skin has seen: a child almost none
LIDS = dict(npc_miriam_coffin=1.0, npc_hollis_marsh=.55, npc_tom_greeley=.45, npc_abijah_lowe=.90, npc_eben_coffin=.95, npc_ada_thessaly=.45, npc_amos_tilley=1.0, npc_silas_penhallow=.35, npc_ozias_pell=.80, npc_dutch_calloway=.90, npc_townsfolk_male=.65, npc_townsfolk_female=.95, npc_delphine_rook=1.0, npc_constance_wainwright=.90, npc_winifred_oakes=.65, npc_adelaide_voss=.85, npc_ruth_ingersoll=.80, gunfighter=1.0, zealot=.75)  # how far the upper lid hangs
UNEVEN = dict(npc_miriam_coffin=(.014, 3.1), npc_hollis_marsh=(.010, 1.4), npc_eben_coffin=(.018, 5.2), npc_adelaide_voss=(.016, 1.1), npc_constance_wainwright=(.012, 3.9), npc_winifred_oakes=(.014, 2.4), npc_ozias_pell=(.013, .6), npc_silas_penhallow=(.011, 4.4), npc_townsfolk_male=(.014, 2.0))  # how much and where a hem hangs lower
FRONTS = dict(npc_miriam_coffin=.018, npc_hollis_marsh=.018, npc_abijah_lowe=.050, npc_eben_coffin=.024, npc_delphine_rook=.018, npc_ruth_ingersoll=.060, npc_amos_tilley=.050, npc_townsfolk_male=.026, npc_dutch_calloway=.022, npc_silas_penhallow=.017, npc_ozias_pell=.018)


class Person(Pl.Plain, K.Man):
    """Spec: prop (bones), len, sk (skin), face (list of (centre, radius, push, squash)), clothes."""
    BELT, SHOE = .016, .150; LOW = .024

    def __init__(s, spec):
        s.spec = spec; f.REST.clear(); f.FIT = None; K.make_body(spec["prop"], s.shape, spec.get("mix", (1.0, 1.0, 1.0))); f.fit(spec["len"]); f.POSES["person_a"] = dict(hands=spec["hands"]) if "hands" in spec else f.POSES["a"]; s.SK = spec["skin"]
        for k, v in spec.get("cut", {}).items(): setattr(s, k, v)
        Hero.__init__(s, "person_a"); s.tag = spec["id"]

    def shape(s, m, J):
        h = J["Head"]; s.features(m, J, WHO.get(s.spec["id"], {}), len(s.spec["id"]))
        for c, r, d, q in s.spec["face"]:
            for sx in ((1, -1) if c[0] else (1,)): m.inflate(h + np.array(c) * [sx, 1, 1], r, d, q)
        if s.spec["id"] in MOUTH:  # one line from ear to chin; skin and the inside of the mouth move together, so nothing comes through
            a_ = .0095 if s.spec["id"] in ("npc_townsfolk_female", "npc_ruth_ingersoll", "npc_constance_wainwright", "npc_winifred_oakes") else .0055; q = m.V - h
            for sx in (1, -1): w = np.exp(-(((q[:, 0] * sx - .054) / .026) ** 2 + ((q[:, 1] + .070) / .034) ** 2 + ((q[:, 2] + .022) / .026) ** 2)) * smoothstep((q[:, 0] * sx - .020) / .016); m.V[:, 0] -= sx * a_ * w
        return m.V

    # from the middle between the eyes, metres: sideways, up; width, depth, sides
    LINES = [([(.0165, -.044), (.0255, -.058), (.0345, -.088)], .0017, .0016, (1, -1)), ([(.0290, -.099), (.0315, -.110), (.0310, -.120)], .0015, .0010, (1, -1)), ([(.0170, -.0135), (.0300, -.0215), (.0450, -.0150)], .0013, .0009, (1, -1)), ([(.0200, -.0190), (.0310, -.0285), (.0430, -.0245)], .0014, .0007, (1, -1)),
             ([(.0500, .0010), (.0600, .0065)], .0010, .0006, (1, -1)), ([(.0500, -.0025), (.0620, -.0030)], .0010, .0006, (1, -1)), ([(.0490, -.0065), (.0590, -.0120)], .0010, .0006, (1, -1)), ([(.0055, .0120), (.0070, .0210), (.0060, .0310)], .0012, .0009, (1, -1)),
             ([(-.034, .0410), (-.012, .0385), (.010, .0405), (.036, .0420)], .0014, .0006, (1,)), ([(-.038, .0520), (-.010, .0505), (.014, .0515), (.036, .0530)], .0014, .0007, (1,)), ([(-.030, .0640), (.004, .0625), (.031, .0645)], .0014, .0005, (1,))]

    def features(s, m, J, who, seed):
        """Bones, flesh and age of one face (faces.py), a little different left and right. The lids stay on the eyeball."""
        if not who: return
        D = np.load(os.path.join(T.WORK, "people", "faces.npz")); H = D["H"]; q = m.V[H] - J["Head"]; d = np.zeros((len(H), 3)); side = np.tanh(q[:, 0] / .012)[:, None]; r = np.random.default_rng(seed + len(who) * 7 + int(1000 * sum(who.values())))
        for k, v in who.items(): d += 0 if k == "age" else D[k] * v * (1 + (0 if k.startswith(("old", "head")) else r.uniform(-.22, .22)) * side)
        lid = np.minimum(*[np.linalg.norm((m.V[H] - (J[S + "Eye"] + [0, -.011, 0])) / [.019, .024, .011], axis=1) for S in ("Left", "Right")]); d *= (.12 + .88 * smoothstep((lid - .75) / .9))[:, None]
        age = who.get("age", 0); eye = (J["LeftEye"] + J["RightEye"]) / 2; e = (m.V[H] - eye) * [1, 1, 1]; front = smoothstep((.035 - e[:, 1]) / .03); cut = np.zeros(len(H))
        for pts, wide, deep, sides in s.LINES:  # the lines an older face has, deeper and shallower along their way
            P = spline([np.array([x, 0, z]) for x, z in pts], 160)[:, [0, 2]]
            for sx in sides:
                Q = P * [sx, 1] + r.normal(0, .0009, 2); g_, i = T.cKDTree(Q).query(e[:, [0, 2]]); u = i / (len(Q) - 1); cut += r.uniform(.6, 1.15) * deep * np.sin(np.pi * np.clip(u, .04, .96)) ** .6 * (np.exp(-(g_ / wide) ** 2) - .35 * np.exp(-((g_ - 2.0 * wide) / wide) ** 2))
        m.V[H] += d
        if s.spec["id"] in MOUTH:  # the base pushes the lips of every woman forward like a snout
            by, wide = MOUTH[s.spec["id"]]; ada_ = "ada_" in s.spec["id"]; lip_ = -.007 if ada_ else -.018; up_ = .018 if ada_ else .015; low_ = .021; q_ = m.V[H] - J["Head"]; w_ = np.exp(-(q_[:, 0] / .030) ** 2 - ((q_[:, 2] - lip_) / np.where(q_[:, 2] > lip_, up_, low_)) ** 2) * smoothstep((-.075 - q_[:, 1]) / .03); q_[:, 1] += by * w_; q_[:, 0] *= 1 - (1 - wide) * w_; m.V[H] = q_ + J["Head"]
        for S, sd in (("Left", 1), ("Right", .82)):  # nobody in this town stares: the lid slides down over the eyeball, a little more on one side
            c = J[S + "Eye"]; Q = m.V[H] - c; l = np.linalg.norm(Q, axis=1); w = np.exp(-(Q[:, 0] / .017) ** 2 - ((Q[:, 2] - .0060) / .0058) ** 2) * (Q[:, 1] < -.003); Q[:, 2] -= .0056 * LIDS.get(s.spec["id"], 0) * sd * w; Q *= (l / np.maximum(np.linalg.norm(Q, axis=1), 1e-6))[:, None]; m.V[H] = c + Q
        N = m.normals()[H]; m.V[H] -= N * (cut * front * max(age - .12, 0) * 1.25)[:, None]

    def mark(s, V, rgb, glow, rough):  # weather: red nose, cheeks and ears, grey round the eyes
        q = V - s.J["Head"]; hd = s.b.bone(("Head", "Jaw")) > .4
        bl = lambda c, r: np.exp(-(((q - c) / r) ** 2).sum(1))
        red = (.8 * bl([0, -.125, .030], .020) + .5 * (bl([.045, -.085, .015], .026) + bl([-.045, -.085, .015], .026)) + .5 * (bl([.080, .0, .035], .025) + bl([-.080, .0, .035], .025))) * hd
        dark = (bl([.033, -.10, .045], .013) + bl([-.033, -.10, .045], .013)) * hd
        beard = smoothstep((-.030 - q[:, 2]) / .022) * smoothstep((-.030 - q[:, 1]) / .04) * hd * smoothstep((q[:, 2] + .150) / .03) * s.spec.get("stubble", 0); rgb = rgb * (1 - beard[:, None] * (.42 + .10 * noise(V, .004, 5)[:, None]) * np.array([1, .95, .82]))
        paw = np.clip(s.b.bone(("Hand", "Thumb", "Index", "Middle", "Ring", "Little")), 0, 1)[:, None] * (.8 + .2 * noise(V, .02, 77)[:, None]); rgb = rgb * (1 - paw * np.array([.12, .24, .26]))  # hands that work out of doors
        lip = bl([0, -.125, -.0195], [.021, .030, .0070]) * hd; chin = bl([0, -.110, -.050], .020) * hd; brow = bl([0, -.110, .085], [.050, .040, .022]) * hd
        rim = np.zeros(len(V))
        for S in ("Left", "Right"): r_ = np.linalg.norm((V - s.J[S + "Eye"] - [0, -.011, 0]) / [.0185, .024, .0100], axis=1); rim = np.maximum(rim, np.exp(-((r_ - 1.0) / .20) ** 2)) * 1.0
        blood = np.clip(.5 + .9 * noise(V, .011, 41) + .5 * noise(V, .0045, 42), 0, 1.4) * hd  # skin is never one colour: blood under it, sallow at temple and brow, darker where the lids meet
        cl_ = CLEAN.get(s.spec["id"], 1); blood = blood * cl_; dark = dark * cl_; red = red * (.3 + .7 * cl_); rim = rim * (.45 + .55 * cl_)
        rgb = rgb * (1 - (.30 * red * (.6 + .6 * blood) + .10 * blood + .20 * chin * blood)[:, None] * np.array([.18, 1, 1.05])) * (1 - .40 * dark[:, None] * np.array([.95, 1, .95]))
        rgb = rgb * (1 - .46 * (rim * hd)[:, None] * np.array([1, 1, .96])) * (1 - LIPS.get(s.spec["id"], .10) * lip[:, None] * np.array([.35, 1, .95])) * (1 - .10 * brow[:, None] * np.array([.3, .6, 1.4]))
        spot = smoothstep((noise(V, .0036, 43) - .55) / .12) * smoothstep((noise(V, .05, 44) + .1) / .4) * hd; rgb = rgb * (1 - .20 * cl_ * spot[:, None] * np.array([.7, 1, 1.1]))
        if rough is not None: rough = np.clip(rough + hd * (.07 - .20 * np.clip(bl([0, -.125, .030], .022) + .7 * brow + .8 * lip, 0, 1) + .06 * noise(V, .006, 45)), .28, .95)
        return V, np.clip(rgb, 0, 1), glow, rough

    def jacket(s, col, inside, hem=.80, closed=True, last=-.02, collar=True, openat=0, cloth=None, **kw):
        """closed: buttoned to the neck, with a turn-down collar. Otherwise open over the chest, with lapels."""
        s.COAT = dict(dict(d=.0085, hem=hem if isinstance(hem, tuple) or callable(hem) else two(flat(hem), flat(hem)), flare=two(flat(.05), flat(.05)), sleeve=(1.05, 1.05), **(dict(overlap=(.0, .0), throat=1.462) if closed else dict(overlap=(.055, .045), neck_open=.35, vopen=(.045, .040), zbreak=1.225)), folds=(5.5, .002, .006), wide=.0, pad=.004, st=s.ST,
                      cuff_ease=.026, ease_waist=.030, ease_above=.026, ease_hip=.034, ease_free=.032, sleeve_ease=.024, belt=False, vent=.93, nl=40), **kw)
        draft = K.C.coat
        def buttoned(*a, **k):  # the fronts meet in the middle and are held from the throat to the last button
            g = draft(*a, **k); x, y = (g.ids[S + "F"][:, 0] for S in ("Left", "Right")); z = g.panels["LeftFront"]["X"][:, 0, 2]; n = int((z > s.J["Hips"][2] + last).sum()); g.sew(x[g.nt + openat:n], y[g.nt + openat:n])
            for S in ("Left", "Right"): S + "S" in g.ids and g.pin.__setitem__(S + "cuff", (g.ids[S + "S"][-3:].ravel(), .9))  # a buttoned cuff does not creep up the arm
            return g
        def held(*a, **k):  # an open coat lies on the chest where it was put on, it does not slide off the shoulders
            g = draft(*a, **k); z = g.panels["LeftFront"]["X"][:, 0, 2]; q = z > 1.14
            for S in ("Left", "Right"): g.pin[S + "front"] = (g.ids[S + "F"][q][:, :5].ravel(), .85)
            return g
        K.C.coat = buttoned if closed else held; hang = f.drape  # cloth: how heavy and stiff it is
        def ironed(n, g, *a, **k): D, V = hang(n, g, *a, **{**k, **(cloth or {})}); return D, pressed(g, V) if closed else V
        f.drape = ironed
        try: K.Man.coat_(s, col, inside, frames=70)
        finally: K.C.coat = draft; f.drape = hang
        s.P.pop("rsleeve", None); closed or s.lapels()
        for k in () if closed else ("lapelLeft", "lapelRight"): V, F, _c, *r = s.P[k]; F = np.asarray(F); q = np.asarray(V)[F[:, :3]]; F = F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; s.P[k] = (V, F, col, *r); s.P.paint(k, None)
        if closed and collar: s.collar_of("ccollar", s.g, s.V, col, stand=.034, leaf=.062, point=.020)
        s.relax_shoulder("coat")
        if kw.get("sleeves") is False: return
        q = [s.Vs[s.gs.panels[k]["id"][:int(len(s.gs.panels[k]["id"]) * .92)]].reshape(-1, 3) for k in s.gs.panels if "Sleeve" in k]; W, F, *r = s.P["pshirt"]; far = T.cKDTree(np.concatenate(q)).query(W)[0] > .0015; s.P["pshirt"] = (W, [t for t in F if far[list(t)].any()], *r)

    def collar_on(s, stand=.022, leaf=.040, point=.034, cross=-.30, **kw): super().collar_on(stand=stand, leaf=leaf, point=point, cross=cross, **kw)  # the points spread, they do not cross

    def rims(s, k, it=30, low=1.10):
        """The cut edge round an armhole or a neck is a bound edge, one even line."""
        V, F, *r = s.P[k]; V0 = np.asarray(V, float); _u, first, same = np.unique(np.round(V0 / .0006).astype(int), axis=0, return_index=True, return_inverse=True); same = same.ravel(); V = V0[first].copy(); F0, F = F, [tuple(int(same[a]) for a in t) for t in F]; cnt = {}  # both sides of a seam are one edge
        [cnt.__setitem__(q, cnt.get(q, 0) + 1) for t in F for q in [tuple(sorted((int(t[i]), int(t[(i + 1) % len(t)])))) for i in range(len(t))]]; e = np.array([q for q, c in cnt.items() if c == 1 and q[0] != q[1]])
        e = e[(V[e, 2] > low).all(1)]; n = np.bincount(e.ravel(), minlength=len(V)); m = (n == 2)[:, None] * .5
        for j in range(it): a = np.zeros_like(V); [np.add.at(a, e[:, x], V[e[:, 1 - x]]) for x in (0, 1)]; V += m * (1 if j % 2 == 0 else -.96) * (a / np.maximum(n, 1)[:, None] - V)
        moved = np.linalg.norm(V - V0[first], axis=1) > 1e-7; s.P[k] = (np.where(moved[same][:, None], V[same], V0).astype(np.float32), F0, *r)

    def covered(s):
        """Loose strands only where no hat, cap or kerchief lies on the head."""
        if "wisps" not in s.P or not any(k in s.P for k in ("hat", "cap", "scarf")): return
        V, F, *r = s.P["wisps"]; q = np.asarray(V, float) - s.J2["Head"]; ok = q[:, 2] < (.030 if "scarf" not in s.P else -9); F = [t for t in F if ok[list(t)].all()]
        if F: s.P["wisps"] = (V, F, *r)
        else: s.P.pop("wisps"); s.P.vc.pop("wisps", None)

    def collar_of(s, name, g, V, col, **kw):
        """The soft turn-down collar of the shirt, sewn to the neckline of another garment."""
        keep, old = (s.gs, s.Vs), s.P.pop("scollar", None); s.gs, s.Vs = g, V; s.collar_on(**kw); V, F, _c, *r = s.P.pop("scollar"); s.P.put(name, V, F, col, *r); s.gs, s.Vs = keep
        if old: s.P["scollar"] = old

    def under_cap(s, z0=.078, tilt=9, low=-.004):
        """Hair shows only below the band."""
        A, t = s.M["Head"]; V, F, *r = s.P["hair"]; q = (V - t) @ np.linalg.inv(A).T - s.J["Head"]; q = q @ rig.rot(rig.X, tilt); out = q[:, 2] < z0 - low; s.P["hair"] = (V, [t for t in F if (out[list(t)].any() if low < 0 else out[list(t)].all())], *r)
        V, F, *r = s.P["body"]; q = ((V - t) @ np.linalg.inv(A).T - s.J["Head"]) @ rig.rot(rig.X, tilt); s.P["body"] = (V, [t for t in F if (q[list(t), 2] < z0 + .010).any()], *r)  # nor does the skull

    def boots(s):
        """Work boots: round toe, low heel, dull greased leather."""
        old = K.boots.Boot.BLUNT if hasattr(K, "boots") else 0; import boots as B; B.Boot.BLUNT = 1.0
        try: super().boots()
        finally: B.Boot.BLUNT = 0.0
        for S in ("Left", "Right"): V, F, c, th, sub, ro, *r = s.P[S + "Boot"]; s.P[S + "Boot"] = (V, F, "#2a211a", th, sub, .66, *r)

    def trousers(s, *a, **k):
        """Heavy cloth, pressed: long calm lines from hip to shoe with a few broad folds instead of a wobble all the way down."""
        hang = f.drape; f.drape = lambda n, g, *a, **q: hang(n, g, *a, **{**q, "bend": .5, "gsm": .5})
        try: super().trousers(*a, **k)
        finally: f.drape = hang
        import scipy.sparse as sp
        V, F, *r = s.P["ptrousers"]; V = np.asarray(V, float); E = np.concatenate([np.stack([t, np.roll(t, -1)], 1) for t in map(np.asarray, F)]); E = np.concatenate([E, E[:, ::-1]]); A = sp.csr_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V),) * 2); A.data[:] = 1; A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; X = V.copy()
        for _ in range(90): X = X + .5 * (A @ X - X); X = X - .515 * (A @ X - X)
        w = .8 * smoothstep((1.02 - V[:, 2]) / .12) * smoothstep((V[:, 2] - V[:, 2].min() - .012) / .03); V = V + (X - V) * w[:, None]
        for S, sg in (("Left", 1), ("Right", -1)):  # the pressed crease in front and behind, and one break where the leg meets the shoe
            m = np.nonzero((V[:, 0] * sg > 0) & (V[:, 2] < .92))[0]; z = V[m, 2]; h = np.linspace(z.min(), z.max(), 34); c = np.array([(lambda q: (q.min(0) + q.max(0)) / 2)(V[m][np.abs(z - t) < .02][:, :2]) for t in h]); d = V[m, :2] - np.stack([np.interp(z, h, c[:, k]) for k in (0, 1)], 1); th = np.arctan2(d[:, 0], -d[:, 1]); rr = np.linalg.norm(d, axis=1)[:, None]; low = z - z.min()
            up = smoothstep((.92 - z) / .14); fr = np.exp(-(th / .30) ** 2); bk = np.exp(-((np.pi - np.abs(th)) / .32) ** 2); side = np.exp(-((np.abs(th) - .85) / .45) ** 2); br = np.exp(-((low - .075 - .02 * np.cos(th)) / .016) ** 2) * (.5 + .5 * np.cos(th)); kn = np.exp(-((z - .53 - .03 * np.sin(th * 2 + sg)) / .022) ** 2) * (.5 - .5 * np.cos(th))
            V[m, :2] += d / rr * ((.0075 * fr + .0050 * bk - .0035 * side) * up - .017 * br - .010 * kn)[:, None]
        s.P["ptrousers"] = (V.astype(np.float32), F, *r)

    def scalp(s, r=.013, col="#1c1712"):
        """Under short hair the skin is dark with it: no bare gaps between the strands."""
        V = np.asarray(s.P["body"][0], float); H = np.asarray(s.P["hair"][0], float); d = T.cKDTree(H).query(V)[0]; w = smoothstep((r - d) / .007) * (V[:, 2] > s.J2["Head"][2] - .02); vc = s.P.vc["body"]; s.P.paint("body", vc[0] * (1 - .88 * w[:, None]) + hexc(col) * .88 * w[:, None], vc[1], np.maximum(vc[2], .8 * w) if vc[2] is not None else None)

    def on_shin(s, k=.85):
        """Cloth hangs plumb from a leg that stands astride. When the leg comes in, such a hem swings past the shoe, so below the knee the tube is set round the shin."""
        V, F, *r = s.P["ptrousers"]; V = np.asarray(V, float).copy()
        for S, sg in (("Left", 1), ("Right", -1)):
            a, b = s.J2[S + "LowerLeg"], s.J2[S + "Foot"]; m = (V[:, 0] * sg > 0) & (V[:, 2] < a[2] + .06); z = V[m, 2]; h = np.linspace(z.min(), z.max(), 30); c = np.array([(lambda q: (q.min(0) + q.max(0)) / 2)(V[m][np.abs(z - t) < .025][:, :2]) for t in h]); t = (h - b[2]) / (a[2] - b[2])
            x = b[None, :2] + (a - b)[None, :2] * t[:, None]; d = (x - c) * [1, .6]; d[:, 1] -= .004; w = smoothstep((a[2] + .06 - z) / .20) * k; V[m, 0] += np.interp(z, h, d[:, 0]) * w; V[m, 1] += np.interp(z, h, d[:, 1]) * w
        s.P["ptrousers"] = (V.astype(np.float32), F, *r); s.straight()

    def straight(s, hw=.070, hip=.88):
        """Wool hangs from the fullest place of the hip straight down to the shoe; it does not follow thigh, knee and calf. The leg is laid out anew on the rows and columns it was sewn from, so the hem is whole; it goes round the shoe and lies higher on the instep than at the heel."""
        V, F, *r = s.P["ptrousers"]; V = np.asarray(V, float).copy(); mid = s.J2["Hips"][0]; hw = max(hw, s.TR[1] + .012); W0 = np.asarray(f.weld(s.Dt, s.Vt)[0], float); assert len(W0) == len(V), "trousers were cut after sewing"; near = T.cKDTree(W0); V0 = V.copy()
        for S, sg in (("Left", 1), ("Right", -1)):
            G = near.query(np.asarray(s.Vt, float)[s.gt.ids[S]])[1]; zr = V0[G][:, :, 2]; r0 = int(np.argmax(zr.mean(1) < hip)); X = V0[G[r0:]]; n, nc = X.shape[:2]; h = X[:, :, 2].mean(1); c = (X[:, :, :2].min(1) + X[:, :, :2].max(1)) / 2; o = np.argsort(h); h, c = h[o], c[o]
            low = np.array([np.interp(.20, h, c[:, k]) for k in (0, 1)]); top = np.array([np.interp(hip - .03, h, c[:, k]) for k in (0, 1)]); k = np.clip((h - .16) / (hip - .20), 0, 1)[:, None]; c = c + .55 * (low * (1 - k) + top * k - c) * smoothstep((h - .14) / .08)[:, None]
            th = (sg * (-np.pi / 2 + 2 * np.pi * np.linspace(0, 1, nc)) + np.pi) % (2 * np.pi) - np.pi; b = np.linspace(-np.pi, np.pi, 49); q0 = X[min(2, n - 1), :, :2]; d0 = q0 - (q0.min(0) + q0.max(0)) / 2; t0 = np.arctan2(d0[:, 0], -d0[:, 1]); o = np.argsort(t0); R = np.interp(th, t0[o], np.linalg.norm(d0, axis=1)[o], period=2 * np.pi); R = np.minimum(R, np.median(R) * 1.25)
            for _ in range(3): R[:-1] = .25 * np.roll(R[:-1], 1) + .5 * R[:-1] + .25 * np.roll(R[:-1], -1); R[-1] = R[0]
            f0 = np.clip(np.cos(th), 0, 1); hem = .082 + .044 * f0 ** 1.5 + .003 * np.sin(th * 2 + sg); t = np.linspace(0, 1, n)[:, None]; Z = X[0, :, 2] * (1 - t) + hem * t; TH = np.broadcast_to(th, Z.shape); u = np.clip((Z - .10) / (hip - .14), 0, 1); q = .35 * smoothstep(u) + .65 * u
            wide, crease, turnup = LEGS.get(s.spec['id'], (1.0, 0, 0)); rn = (R * .985 * q + hw * wide * (1 - q)) * (1 + .055 * np.exp(-(TH / .24) ** 2) + .045 * np.exp(-((np.pi - np.abs(TH)) / .26) ** 2) - .025 * np.exp(-((np.abs(TH) - .8) / .4) ** 2)); rn = rn - .015 * np.exp(-((Z - hem - .070 - .030 * np.sin(TH + .7 * sg)) / .016) ** 2) * smoothstep(np.cos(TH) + .2) + .0110 * np.exp(-((Z - .52) / .060) ** 2) * ((1 - np.abs(np.sin((Z - .50) / .034 + 2.6 * np.abs(TH) + sg * .5 * np.sin(TH)))) ** 1.5 - .40) * (.35 + .65 * smoothstep((np.abs(TH) - .5) / .8)) - .004 * np.exp(-((Z - .53 - .03 * np.sin(TH * 2 + sg)) / .024) ** 2) * (.5 - .5 * np.cos(TH))
            rn = rn + crease * np.exp(-(TH / .13) ** 2) * smoothstep((Z - .16) / .10) + turnup * smoothstep((hem + .052 - Z) / .006)  # an ironed crease; a turn-up stands off the leg
            C = np.stack([np.interp(Z, h, c[:, a]) for a in (0, 1)], 2)
            if S + "Boot" in s.P:  # clear of the shoe all round, and nobody sees the shaft under the cloth
                Bv, Bf, *br = s.P[S + "Boot"]; B = np.asarray(Bv, float); need = np.zeros_like(rn)
                for a in np.arange(.084, .30, .012):
                    q_ = B[np.abs(B[:, 2] - a) < .010]
                    if len(q_) < 8: continue
                    e = q_[:, :2] - [np.interp(a, h, c[:, k]) for k in (0, 1)]; te = np.arctan2(e[:, 0], -e[:, 1]); re = np.linalg.norm(e, axis=1); H = np.array([re[np.abs((te - x + np.pi) % (2 * np.pi) - np.pi) < .20].max(initial=0) for x in b]); up = Z - a; need = np.maximum(need, np.interp(TH, b, H) * np.exp(-(up / np.where(up > 0, .055, .010)) ** 2))
                need = np.minimum(need + .009, .118) * (need > .02)
                for _ in range(4): need[:, :-1] = np.maximum(need[:, :-1], .25 * np.roll(need[:, :-1], 1, 1) + .5 * need[:, :-1] + .25 * np.roll(need[:, :-1], -1, 1)); need[:, -1] = need[:, 0]
                rn = np.maximum(rn, need); s.P[S + "Boot"] = (Bv, [x for x in Bf if B[np.asarray(x), 2].min() < .205], *br)
            Y = np.stack([C[..., 0] + rn * np.sin(TH), C[..., 1] - rn * np.cos(TH), Z], 2); Y[..., 0] = mid + sg * np.maximum(sg * (Y[..., 0] - mid), .006); w = smoothstep((X[0, :, 2] - Z) / .10)[..., None]; V[G[r0:, :]] = X * (1 - w) + Y * w; V[G[r0:, -1]] = V[G[r0:, 0]]
        e = np.unique(np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in F]), 1), axis=0); n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1)[:, None]; w = smoothstep((hip + .03 - V[:, 2]) / .05) * smoothstep((V[:, 2] - .66) / .08)
        for _ in range(10): a = np.zeros_like(V); [np.add.at(a, e[:, q], V[e[:, 1 - q]]) for q in (0, 1)]; V += .45 * w[:, None] * (a / n - V)
        for S, sg in (("Left", 1), ("Right", -1)):  # the knee has worn a bag into the cloth, folds pull from the hollow behind it, and it gathers on the shoe
            m = np.nonzero((V[:, 0] * sg > 0) & (V[:, 2] < .86))[0]; z = V[m, 2]; h = np.linspace(z.min(), z.max(), 34); c = np.array([(lambda q: (q.min(0) + q.max(0)) / 2)(V[m][np.abs(z - t) < .025][:, :2]) for t in h]); d = V[m, :2] - np.stack([np.interp(z, h, c[:, k]) for k in (0, 1)], 1); th = np.arctan2(d[:, 0], -d[:, 1]); rr = np.linalg.norm(d, axis=1)[:, None]; low = z - z.min(); back = np.clip(-np.cos(th), 0, 1); wob = .5 * noise(V[m], .09, 71)
            out = .013 * np.exp(-((z - .575) / .055) ** 2) * np.clip(np.cos(th), 0, 1) ** 1.5 + .0065 * np.sin((z + .055 * np.cos(th - sg * .5)) * 2 * np.pi / .062 + sg + 2 * wob) * (.25 + .75 * back) * np.exp(-((z - .50) / .085) ** 2) + .0060 * np.sin((z + .030 * np.sin(th + sg)) * 2 * np.pi / .052 + 2 * wob) * np.exp(-((low - .095) / .048) ** 2) * smoothstep((low - .015) / .03)
            V[m, :2] += d / rr * out[:, None]
        s.P["ptrousers"] = (V.astype(np.float32), F, *r)

    def tuck(s, under, over, gap=.022, by=.014):
        """What lies close below other cloth goes in a little, so that it does not come through when the body moves."""
        V, F, *r = s.P[under]; V = np.asarray(V, float); N = T.Body(V, np.array([t if len(t) == 4 else (*t, t[-1]) for t in F])).N; X = np.asarray(s.P[over][0], float); d, i = T.cKDTree(X).query(V); s.P[under] = ((V - N * (by * smoothstep((gap * 1.6 - d) / gap) * smoothstep((V[:, 2] - X[:, 2].min() + .01) / .04))[:, None]).astype(np.float32), F, *r)

    def rumple(s, k, by=.0045):
        """A turned-up collar of worn cloth: it buckles, one point hangs lower, its edge is not a clean curve."""
        V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); n = 60; X = V.reshape(-1, n, 3); m = len(X); u = np.linspace(-1, 1, n)[None]; t = np.linspace(0, 1, m)[:, None]; c = X[0].mean(0); o = X - c; o[..., 2] = 0; o /= np.maximum(np.linalg.norm(o, axis=2), 1e-6)[..., None]
        w = by * t * (np.sin(u * 7.3 + 1) + .7 * np.sin(u * 15 + 2.2 * t + .4) + .5 * np.sin(u * 27 + 3)); X = X + o * w[..., None]; X[0] += o[0] * .003 - [0, 0, .016]; X[..., 2] += t * (.004 * np.sin(u * 11 + 2) - .012 * smoothstep((u - .72) / .25) - .004 * np.sin(np.pi * u) ** 2); s.P[k] = (X.reshape(-1, 3).astype(np.float32), F, *r)

    def beneath(s, under, over, gap=.0035, reach=.030, edge=.010):
        """Whatever of the lower cloth has come out through the upper one goes back in under it, right up to the edge."""
        V, F, *r = s.P[under]; V = np.asarray(V, float).copy(); X, G = np.asarray(s.P[over][0], float), s.P[over][1]; b = T.Body(X, np.array([t if len(t) == 4 else (*t, t[-1]) for t in G])); e = np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in G]), 1); e = e[e[:, 0] != e[:, 1]]; u, c = np.unique(e, axis=0, return_counts=True); rim = T.cKDTree(X[np.unique(u[c == 1])])
        N = b.N * np.sign((b.N * (X - np.stack([np.full(len(X), s.J2["Chest"][0]), np.full(len(X), s.J2["Chest"][1]), X[:, 2]], 1))).sum(1).mean())
        for _ in range(3): d, i = b.t.query(V, k=4); h = ((V[:, None] - X[i]) * N[i]).sum(2).mean(1); near = (d[:, 0] < reach) & (rim.query(V)[0] > edge); n = N[i].mean(1); V -= n / np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None] * (np.where(near, np.clip(h + gap, 0, reach), 0))[:, None]
        s.P[under] = (V.astype(np.float32), F, *r)

    def coatbuttons(s, zs, arc=.016, r=.0115, col="#1a1714", loose=2):
        """Horn buttons down the left front, each sitting on the cloth as it hangs; one hangs by a thread."""
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; L = []
        for i, zz in enumerate(zs): row = np.interp(-zz, -z, np.arange(len(z))); p, q = s.on(X, N, row, arc, 0), s.on(X, N, row, arc, .02); n = q - p; n = n / np.linalg.norm(n); n = (n if n[1] < 0 else -n) + [0, -1.2, 0]; p = p + n / np.linalg.norm(n) * (.0045 if i < 3 else .0065); n = n + [0, 0, -.35 * (i == loose)]; L.append(button(p, n / np.linalg.norm(n), r))
        s.P.put("buttons", *f.join(L), col, 0, 0, .35)

    def pocket(s, name, side, z, a0, a1, h, col, drop=.006):
        """A patch sewn on the front: hem on top, a little sag in the middle, one corner lower than the other."""
        X, N = s.panel(side + "Front"); zs = s.g.panels[side + "Front"]["X"][:, 0, 2]; G = []
        for t in np.linspace(0, 1, 12):
            G.append([s.on(X, N, np.interp(-(z - h * t - drop * u * (1 - t)), -zs, np.arange(len(zs))), a0 + (a1 - a0) * u, .0045 + .0025 * np.sin(np.pi * u) * (1 - t) ** 2 + .0014 * (t < .16)) for u in np.linspace(0, 1, 12)])
        G = np.array(G, float).reshape(-1, 3); F = T.grid_faces(12, 12); F = F if side == "Left" else F[:, ::-1]; s.P.put(name, G, F, col, .0024, 1, .9)

    def cap(s, col="#3a3833", tilt=9, z0=.080, prof=None, soft=1):
        """A flat cap: band, soft crown pulled forward over a stiff peak."""
        J, b = s.J, s.b; n = 72; th = np.linspace(-np.pi, np.pi, n, endpoint=False); base = head_ring(b, J, z0, th, .004); c = base.mean(0); o = base - c; o[:, 2] = 0; r = np.linalg.norm(o, axis=1)[:, None]; o /= r; R = []
        fr = .5 + .5 * np.cos(th)  # 1 in front
        for up, out in prof or ((-.004, .0), (.012, .003), (.028, .010), (.042, .016), (.053, .015), (.063, .006), (.071, -.010), (.077, -.032), (.080, -.058), (.082, -.085)):
            w = (.004 * np.sin(5 * th + 1.1) * smoothstep(up / .03) + .003 * np.sin(9 * th + 2.0) * smoothstep(up / .04)) * soft; rr = np.maximum(r[:, 0] + out + w + .010 * soft * fr * smoothstep((up - .02) / .03) * (out > 0), .004)
            R.append(c + o * rr[:, None] + np.stack([0 * th, 0 * th, up + .010 * (1 - fr) * smoothstep(up / .03) - .010 * fr * smoothstep((up - .03) / .02)], 1))
        R = np.array(R); X = R.reshape(-1, 3); F = T.grid_faces(len(R), n); i = np.arange(len(R) * n).reshape(len(R), n); F = np.concatenate([F, np.stack([i[:-1, -1], i[1:, -1], i[1:, 0], i[:-1, 0]], 1)]); X = np.concatenate([X, [R[-1].mean(0)]]); top = [(i[-1, k], len(X) - 1, i[-1, (k + 1) % n]) for k in range(n)]
        a = np.radians(np.linspace(-52, 52, 25)); P = []
        for t in np.linspace(0, 1, 7):
            q = np.stack([np.interp(a, th, base[:, k]) for k in range(3)], 1); d = q - c; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1)[:, None]; reach = .046 * np.cos(a / np.radians(52) * np.pi / 2) ** .6; P.append(q + d * (reach * t + .002)[:, None] + np.stack([0 * a, 0 * a, .004 - .016 * t ** 1.4 - .010 * (a / .9) ** 2 * t], 1))
        P = np.array(P); Rt = rig.rot(rig.X, tilt); go = lambda x: rig.skin((x - c) @ Rt.T + c, np.tile(np.eye(len(b.names))[b.names.index("Head")], (len(x), 1)), s.M, b.names)
        s.P.put("cap", go(X), [*map(tuple, F), *top], col, .0022, 1, .92); s.P.put("peak", go(P.reshape(-1, 3)), T.grid_faces(7, 25), col, .0034, 1, .85)

    def dress(s): s.spec["dress"](s); return s

    def inside(s, k, cuff=.085, low=1.0, neck=.075):
        """What a closed jacket covers for good goes: the arms down to the cuff and the trunk above the height low, but for the neck."""
        V, F, *r = s.P[k]; V = np.asarray(V, float); J = s.J2; B = s.body.V if hasattr(s.body, "V") else np.asarray(s.body); n = list(s.b.names); W = np.asarray(s.b.W)[T.cKDTree(B).query(V)[1]]; gone = np.zeros(len(V), bool); hand = np.zeros(len(V), bool)
        for S in ("Left", "Right"):
            a = W[:, [n.index(S + q) for q in ("UpperArm", "LowerArm")]].sum(1); d = J[S + "LowerArm"] - J[S + "Hand"]; t = (V - J[S + "Hand"]) @ (d / np.linalg.norm(d)); near = np.linalg.norm(V - J[S + "Hand"], axis=1) < .30; hand |= near & (t < cuff); gone |= (a > .5) & (t > cuff) | (V[:, 0] * (1 if S == "Left" else -1) > .092) & (V[:, 2] > J[S + "UpperArm"][2] - .16)
        gone |= (V[:, 2] > low) & (V[:, 2] < J["Neck"][2] - neck) & ~hand; F = [t for t in F if not gone[list(t)].all()]; s.P[k] = (V.astype(np.float32), F, *r)

    def hide(s, under, over, margin=.030, reach=.050):
        """What lies under other cloth goes, but for a margin along the edges of that cloth."""
        margin = max(margin, .062) if under == "body" else margin  # skin goes well in under a neckline
        V, F, *r = s.P[under]; V = np.asarray(V, float); N = T.Body(V, np.array([t if len(t) == 4 else (*t, t[-1]) for t in F])).N; gone = np.zeros(len(V), bool)
        for o in over:
            X, G = np.asarray(s.P[o][0], float), s.P[o][1]; d, i = T.cKDTree(X).query(V); e = np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in G]), 1); u, c = np.unique(e, axis=0, return_counts=True); rim = X[np.unique(u[c == 1])]
            gone |= (d < reach) & (((X[i] - V) * N).sum(1) > .6 * d) & ((T.cKDTree(rim).query(V)[0] > margin) if len(rim) else True)
        if under == "body": gone &= V[:, 2] < s.J2["Neck"][2] + s.spec.get("bare", .02)  # the neck stays whole inside the collar
        if under == "body": gone &= np.minimum(*[np.linalg.norm(V - s.J2[S + "Hand"], axis=1) for S in ("Left", "Right")]) > .13  # and so do the wrists in the sleeves
        F = [t for t in F if not gone[list(t)].all()]; u = np.unique(np.concatenate([np.asarray(t) for t in F])); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.P[under] = (V[u].astype(np.float32), [tuple(m[list(t)]) for t in F], *r); vc = s.P.__dict__.get("vc", {})
        if under in vc: vc[under] = tuple(None if a is None else np.asarray(a)[u] for a in vc[under])

    def cloth_weights(s, k, V, F, W, B, names):
        """A hand that hangs beside the hip must not hold the coat: sleeves follow the arm, everything else the trunk and the legs; the seam between them is evened out."""
        arm = [i for i, n in enumerate(names) if any(q in n for q in ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]; far = [i for i in arm if "UpperArm" not in names[i]]; a = W[:, arm].sum(1); V = np.asarray(V, float); g = {"pshirt": ("gs", "Vs")}.get(k, ("g", "V")); sl = np.zeros(len(V), bool)
        if k in ("coat", "pshirt", "shells") or k.startswith("pocket"): G, X = getattr(s, g[0]), getattr(s, g[1]); on = np.zeros(len(X), bool); [on.__setitem__(p["id"][p["id"] >= 0], True) for n, p in G.panels.items() if "Sleeve" in n]; sl = on[T.cKDTree(X).query(V)[1]]
        out = np.zeros((len(V), W.shape[1]), np.float32)
        for m, pool in ((sl, a > .15), (~sl, (W[:, far].sum(1) < .3) if k == "shawl" else a < .5)):
            if m.any(): j = np.nonzero(pool)[0]; d, i = T.cKDTree(B[j]).query(V[m], k=12); q = 1 / (d + .004) ** 2; out[m] = (W[j[i]] * (q / q.sum(1, keepdims=True))[..., None]).sum(1)
        if sl.any():  # a wide sleeve beside a stout body follows its arm, and the farther down the arm, the more
            for S in ("Left", "Right"):
                o, l = s.J2[S + "UpperArm"], s.J2[S + "LowerArm"] - s.J2[S + "UpperArm"]; m = np.nonzero(sl & (V[:, 0] * np.sign(o[0]) > 0))[0]; need = smoothstep(((V[m] - o) @ l / (l @ l) - .12) / .38); mine = [i for i in arm if names[i].startswith(S)]; have = out[np.ix_(m, mine)].sum(1); w = np.maximum(have, need); A = out[np.ix_(m, mine)]; bare = have < 1e-3; A[bare] = 0; A[bare, mine.index(names.index(S + "UpperArm"))] = 1; A = A / A.sum(1, keepdims=True); R_ = out[m].copy(); R_[:, mine] = 0; t_ = R_.sum(1, keepdims=True); R_ = np.where(t_ > 1e-6, R_ / np.maximum(t_, 1e-6), 0); w = np.where(t_[:, 0] > 1e-6, w, 1); R_ *= (1 - w)[:, None]; R_[:, mine] = A * w[:, None]; out[m] = R_
        if k == "shawl":  # what lies over the arm goes down with the arm
            for S in ("Left", "Right"):
                i_ = names.index(S + "UpperArm"); x_ = V[:, 0] * np.sign(s.J2[S + "UpperArm"][0]) - abs(s.J2[S + "UpperArm"][0]); w_ = .45 * smoothstep((x_ + .015) / .075) * (V[:, 1] < s.J2[S + "UpperArm"][1] + .01); out *= (1 - w_)[:, None]; out[:, i_] += w_
        if k == "ptrousers":  # the hem hangs from the shin, it does not turn with the shoe
            for S in ("Left", "Right"): c = [names.index(S + q) for q in ("Foot", "Toes")]; out[:, names.index(S + "LowerLeg")] += out[:, c].sum(1); out[:, c] = 0
        out[np.ix_(~sl, far)] = 0; e = np.unique(np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in F]), 1), axis=0); near = T.cKDTree(V[sl]).query(V)[0] < .07 if sl.any() else np.zeros(len(V), bool)
        if k in ("coat", "pshirt"): top = np.minimum(*[np.linalg.norm(V - s.J2[S + "UpperArm"], axis=1) for S in ("Left", "Right")]) < .12; near = near | top
        for _ in range({"shells": 0, "ptrousers": 45, "coat": getattr(s, "SKIRT", 30), "apron": 60, "shawl": 7}.get(k, 14)): acc = np.zeros_like(out); n = np.zeros(len(V)); [(np.add.at(acc, e[:, x], out[e[:, 1 - x]]), np.add.at(n, e[:, x], 1)) for x in (0, 1)]; out = np.where((near | (~sl))[:, None] & (n > 0)[:, None], .5 * out + .5 * acc / np.maximum(n, 1)[:, None], out)
        return s.own_leg(V, e, out, names) if k == "ptrousers" else out

    def part_legs(s, k="ptrousers", gap=.006):
        """Heavy thighs press the cloth of one leg into the other; here each leg gets its own side of the middle back, and the cloth there lies smooth."""
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); used = np.unique(np.concatenate([np.asarray(t) for t in F])); e = np.unique(np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in F]), 1), axis=0); mid = s.J2["Hips"][0]
        foot = [used[(V[used, 0] - mid) * g > 0] for g in (1, -1)]; foot = [i[np.argmin(V[i, 2])] for i in foot]; lo, hi = V[used, 2].min(), V[used, 2].max(); side = np.zeros(len(V))
        for _ in range(12):
            z = (lo + hi) / 2; q = V[:, 2] < z; b = e[q[e].all(1)]; _n, c = connected_components(coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(len(V), len(V))), directed=False)
            if c[foot[0]] != c[foot[1]] and q[foot].all(): lo = z; side = np.where(c == c[foot[0]], 1, np.where(c == c[foot[1]], -1, 0))
            else: hi = z
        x = V[:, 0] - mid; near = smoothstep((.075 - np.abs(x)) / .03) * smoothstep((V[:, 2] - lo + .24) / .06) * smoothstep((lo + .09 - V[:, 2]) / .04); n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1)[:, None]
        for _ in range(25):
            a = np.zeros_like(V); [np.add.at(a, e[:, i], V[e[:, 1 - i]]) for i in (0, 1)]; V += .5 * near[:, None] * (a / n - V)
            for g in (1, -1): m = (side == g) & (V[:, 2] < lo - .015); V[m, 0] = mid + g * np.maximum(g * (V[m, 0] - mid), gap)
        s.P[k] = (V.astype(np.float32), F, *r)

    def own_leg(s, V, e, W, names):
        """Where the thighs touch, the cloth of one leg would half follow the other and be dragged into the gap. Below the crotch it follows its own leg only."""
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        mid = s.J2["Hips"][0]; foot = [np.nonzero((V[:, 0] - mid) * g > 0)[0] for g in (1, -1)]; foot = [i[np.argmin(V[i, 2])] for i in foot]; lo, hi = V[:, 2].min(), V[:, 2].max(); side = None
        for _ in range(12):  # the highest cut at which the two legs are apart
            z = (lo + hi) / 2; q = V[:, 2] < z; k = e[q[e].all(1)]; _n, c = connected_components(coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), shape=(len(V), len(V))), directed=False)
            if c[foot[0]] != c[foot[1]] and q[foot].all(): lo = z; side = np.where(c == c[foot[0]], 1, np.where(c == c[foot[1]], -1, 0))
            else: hi = z
        if side is None: return W
        side = np.where(side == 0, np.sign(V[:, 0] - mid), side); z = V[:, 2]; s.crotch = lo; W = W.copy(); hip = names.index("Hips"); legs = [names.index(a + q) for a in ("Left", "Right") for q in ("UpperLeg", "LowerLeg")]
        gone = smoothstep((lo + .10 - z) / .10); mine = smoothstep((lo - z) / .14)  # what the other leg held goes to the hips at the crotch and to the own leg further down
        for g, own, other in ((1, "Left", "Right"), (-1, "Right", "Left")):
            m = side == g
            for q in ("UpperLeg", "LowerLeg"): i, j = names.index(own + q), names.index(other + q); d = W[m, j] * gone[m]; W[m, i] += d * mine[m]; W[m, hip] += d * (1 - mine[m]); W[m, j] -= d
        c = .85 * np.exp(-((V[:, 0] - mid) / .040) ** 2) * smoothstep((z - lo + .07) / .07) * smoothstep((lo + .16 - z) / .06); d = W[:, legs].sum(1) * c; W[:, legs] *= (1 - c)[:, None]; W[:, hip] += d  # the crotch itself stays with the hips
        print("crotch", round(float(lo), 3)); return W

    def clear_neck(s, k, by=.0045):
        """A neck wider than the hero's swallows the sides of a collar: whatever lies inside the skin there comes out."""
        if k not in s.P: return
        V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); B = s.body.V if hasattr(s.body, "V") else np.asarray(s.body); n, h = s.J2["Neck"], s.J2["Head"]; ax = lambda z: n[:2] + (h - n)[:2] * ((z - n[2]) / (h - n)[2])[:, None]
        key = lambda X: (lambda d: (np.concatenate([d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None] * .06, X[:, 2:]], 1), np.linalg.norm(d, axis=1)))(X[:, :2] - ax(X[:, 2]))
        B = B[(B[:, 2] > n[2] - .05) & (B[:, 2] < h[2]) & (np.abs(B[:, 0]) < .11)]; kb, rb = key(B); kv, rv = key(V); d, i = T.cKDTree(kb).query(kv, k=4); need = rb[i].mean(1) + by; m = (d[:, 0] < .02) & (V[:, 2] > n[2] - .035)
        out = np.where(m, np.maximum(need - rv, 0), 0); V[:, :2] += (V[:, :2] - ax(V[:, 2])) / np.maximum(rv, 1e-6)[:, None] * np.minimum(out, .03)[:, None]; s.P[k] = (V.astype(np.float32), F, *r)

    def relax_shoulder(s, k, it=30):
        """The sleeve is set into the armhole with the arm held out; the ridge and the groove round it are evened out, or the sleeve looks plugged on when the arm hangs."""
        if k not in s.P: return
        V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); e = np.unique(np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in F]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1)[:, None]; m = np.zeros(len(V))
        cnt = {}; [cnt.__setitem__(q, cnt.get(q, 0) + 1) for t in F for q in [tuple(sorted((int(t[i]), int(t[(i + 1) % len(t)])))) for i in range(len(t))]]; rim = np.unique([q for q, c in cnt.items() if c == 1 and q[0] != q[1]]); free = (np.bincount(e.ravel(), minlength=len(V)) > 0) * 1.0; free[rim.astype(int)] = 0
        for S in ("Left", "Right"): m = np.maximum(m, smoothstep((.185 - np.linalg.norm(V - s.J2[S + "UpperArm"], axis=1)) / .07))
        m = (m * free)[:, None]
        for _ in range(it): a = np.zeros_like(V); [np.add.at(a, e[:, x], V[e[:, 1 - x]]) for x in (0, 1)]; V += .5 * m * (a / n - V)
        B = s.body if hasattr(s.body, "dist") else None
        if B is not None: q = m[:, 0] > .01; d, N, _c = B.dist(V[q]); V[q] += N * np.maximum(.010 - d, 0)[:, None]
        s.P[k] = (V.astype(np.float32), F, *r)

    def unknot(s, k, turns=40, least=.28):
        """Where the draped cloth has folded over itself in a small knot (mostly in the crook of the arm) its inner side shows as a dark mark; there it is smoothed until every face looks the way its surroundings look."""
        V, F, *r = s.P[k]; V0 = np.asarray(V, float); _u, first, same = np.unique(np.round(V0 / .0006).astype(int), axis=0, return_index=True, return_inverse=True); same = same.ravel(); X = V0[first].copy(); Q = np.array([[same[a] for a in (t if len(t) == 4 else (*t, t[-1]))] for t in F])
        e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); e = np.sort(e[e[:, 0] != e[:, 1]], 1); e, c = np.unique(e, axis=0, return_counts=True); n = np.maximum(np.bincount(e.ravel(), minlength=len(X)), 1)[:, None]; free = np.ones(len(X), bool); free[np.unique(e[c == 1])] = False
        def mean(A): o = np.zeros_like(A); [np.add.at(o, e[:, x], A[e[:, 1 - x]]) for x in (0, 1)]; return o / n
        found = 0
        for _ in range(turns):
            fn = np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]]); N = np.zeros_like(X); [np.add.at(N, Q[:, x], fn) for x in range(4)]
            for _i in range(7): N = .4 * N + .6 * mean(N)
            g = N[Q].sum(1); bad = (fn * g).sum(1) < least * np.linalg.norm(fn, axis=1) * np.linalg.norm(g, axis=1); found = found or int(bad.sum())
            if not bad.any(): break
            m = np.zeros(len(X)); m[np.unique(Q[bad])] = 1
            for _i in range(3): m = np.maximum(m, .85 * np.minimum(mean(m[:, None])[:, 0] * 4, 1))
            m = (m * free)[:, None]
            for _i in range(8): X += .6 * m * (mean(X) - X)
        found and print("unknot", k, found, "->", int(bad.sum())); moved = np.linalg.norm(X - V0[first], axis=1) > 1e-7; s.P[k] = (np.where(moved[same][:, None], X[same], V0).astype(np.float32), F, *r)

    def wet_eyes(s):
        """A pupil, a paler ring in the iris and the small light every living or wet eye carries, a little up and to one side."""
        fw = s.M["Head"][0] @ np.array([0, -1.0, 0]); up = s.M["Head"][0] @ np.array([0, 0, 1.0]); sd = np.cross(up, fw)
        mix = lambda rgb, c, k: rgb * (1 - k[:, None]) + hexc(c) * k[:, None]
        for k in ("eyeLeft", "eyeRight"):
            if k not in s.P or k not in s.P.vc: continue
            V = np.asarray(s.P[k][0], float); c = (V.max(0) + V.min(0)) / 2; q = V - c; q /= np.linalg.norm(q, axis=1)[:, None]; ang = lambda a: np.degrees(np.arccos(np.clip(q @ (a / np.linalg.norm(a)), -1, 1))); rgb, gl, ro = (list(s.P.vc[k]) + [None, None])[:3]; rgb = np.asarray(rgb, float).copy(); a0 = ang(fw)
            if gl is None: rgb = rgb * (1 + .9 * np.exp(-((a0 - 19) / 6) ** 2))[:, None]; rgb = mix(rgb, "#0c0c0d", smoothstep((12 - a0) / 3)); rgb = rgb * (1 - .30 * np.exp(-((a0 - 25) / 4) ** 2))[:, None]; rgb = mix(rgb, "#8f867a", .7 * smoothstep((a0 - 31) / 4))
            rgb = rgb * (1 - .60 * smoothstep((q @ up - .16) / .22))[:, None]; rgb = mix(rgb, "#c9c3b5", .75 * smoothstep((6.0 - ang(fw + .16 * up + .17 * sd)) / 2.5)); s.P.paint(k, np.clip(rgb, 0, 1), gl, ro)

    def big_eyes(s, by=1.24, reach=.040):
        """A child's eyes are nearly as large as they will ever be, in a smaller face."""
        V, F, *r = s.P["body"]; V = np.asarray(V, float).copy()
        for k in ("eyeLeft", "eyeRight"):
            E, G, *q = s.P[k]; E = np.asarray(E, float); c = (E.max(0) + E.min(0)) / 2; d = np.linalg.norm(V - c, axis=1); w = 1 - smoothstep((d - .016) / (reach - .016)); V = c + (V - c) * (1 + (by - 1) * w)[:, None]; s.P[k] = ((c + (E - c) * by).astype(np.float32), G, *q)
        s.P["body"] = (V.astype(np.float32), F, *r)

    def hemline(s):
        """No hem hangs level on somebody who works in it."""
        if s.spec["id"] not in UNEVEN or "coat" not in s.P: return
        by, ph = UNEVEN[s.spec["id"]]; V, F, *r = s.P["coat"]; V = np.asarray(V, float).copy(); on = np.abs(V[:, 0]) < .30; lo = V[on, 2].min(); t = np.clip((lo + .17 - V[:, 2]) / .17, 0, 1) ** 1.5 * on; a = np.arctan2(V[:, 0], -V[:, 1]); V[:, 2] += t * (by * np.sin(a + ph) + .4 * by * np.sin(3 * a + 2 * ph)); s.P["coat"] = (V.astype(np.float32), F, *r)

    def placket(s, by=.0065):
        """A closed coat or bodice is two pieces of cloth: one front lies over the other, its edge stands up; the buttons sit on the upper one."""
        x0 = FRONTS.get(s.spec["id"])
        if x0 is None or "coat" not in s.P: return
        V, F, *r = s.P["coat"]; V = np.asarray(V, float).copy(); mid = s.J2["Neck"][0]; y = s.J2["Spine"][1]; low, high = s.J2["Hips"][2] - .02, s.J2["Neck"][2] - .06
        def lift(X): e = x0 + .030 * smoothstep((X[:, 2] - high + .10) / .12); u = X[:, 0] - mid; return by * smoothstep((e - u) / .008) * np.exp(-(np.clip(e - u, 0, 1) / .10) ** 2) * (X[:, 1] < y - .03) * smoothstep((X[:, 2] - low + .10) / .06)
        V[:, 1] -= lift(V); s.P["coat"] = (V.astype(np.float32), F, *r)
        if "buttons" in s.P: B, G, *q = s.P["buttons"]; B = np.asarray(B, float).copy(); B[:, 1] -= by * .9; s.P["buttons"] = (B.astype(np.float32), G, *q)

    def creases(s, by=.0115):
        """Folds of a worn sleeve: a fan of sharp ones in the crook of the arm, longer ones across the outside, cloth pushed together above the cuff. Left and right differ."""
        def ridge(x): return (1 - np.abs(np.sin(x))) ** 1.6 - .42
        for k in ("coat", "pshirt"):
            if k not in s.P: continue
            V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); quads = np.array([t if len(t) == 4 else (*t, t[-1]) for t in F]); N = T.Body(V, quads).N; bare = k == "pshirt" and not ("coat" in s.P and np.abs(np.asarray(s.P["coat"][0], float)[:, 0]).max() > abs(s.J2["LeftLowerArm"][0])); shade_ = np.ones(len(V))  # shirt sleeves with no coat over them carry the whole arm: deeper folds, and grey where they are handled
            for S, sd in (("Left", 1.0), ("Right", -1.0)):
                a, w, u0 = s.J2[S + "LowerArm"], s.J2[S + "Hand"], s.J2[S + "UpperArm"]; u = w - a; l = np.linalg.norm(u); u = u / l; X = V - a; t = X @ u; R = X - t[:, None] * u; rad = np.linalg.norm(R, axis=1); on = smoothstep((.135 - rad) / .02) * (V[:, 0] * sd > abs(u0[0]) + .03)
                fr = np.array([0, -1.0, 0]) - u * -u[1]; fr /= np.linalg.norm(fr); si = np.cross(u, fr); th = np.arctan2(R @ si, R @ fr); inner = .5 + .5 * np.cos(th); wob = noise(V, .06, 90 + (sd > 0)); el = np.exp(-(t / .062) ** 2); cu = np.exp(-((t - l * .80) / .050) ** 2)
                h = el * inner * ridge(t / .0145 + 1.3 * np.abs(np.sin(th)) * np.sign(t) + 1.6 * wob) + .55 * el * (1 - inner) * ridge(t / .021 + .9 * th + 1.8 * wob) + .60 * cu * ridge(t / .0135 + 1.1 * np.sin(th + sd) + 1.5 * wob) + .16 * np.exp(-((t + .13) / .06) ** 2) * ridge(t / .030 + 1.2 * th + 1.5 * wob); 
                if bare:
                    arm_ = smoothstep((t + .30) / .05) * smoothstep((-.02 - t) / .05); pit = np.exp(-((t + .235) / .045) ** 2); h = 1.25 * h + arm_ * (.85 * ridge(t / .078 + 1.15 * th * sd + .7 * wob) + .10 * ridge(t / .030 - .7 * th + 1.2 * wob)) + .55 * pit * inner * ridge(th * 3.2 + t / .05 + 1.4 * wob)
                    shade_ *= 1 - on * np.clip(.30 * np.clip(-h, 0, 1) + .20 * el * (1 - inner * .6) + .26 * smoothstep((t - l * .66) / .07) * (.8 + .5 * wob), 0, .55)
                V += N * (by * h * on)[:, None]
            s.P[k] = (V.astype(np.float32), F, *r)
            if bare: c_ = s.P.vc.get(k); c_ = np.tile(hexc(s.P[k][2]), (len(V), 1)) if c_ is None or c_[0] is None else np.asarray(c_[0], float); s.P.paint(k, np.clip(c_ * shade_[:, None] * (1 - np.array([0, .03, .10]) * (1 - shade_[:, None]) * 2), 0, 1))

    def clear_sleeves(s, keep=.30):
        """Inside a long sleeve the arm (and a shirt under a coat) ends a hand's breadth above the cuff. A forearm that reaches the elbow comes through the crook of the sleeve as soon as the arm bends."""
        def at(k, p, u, l): V, F = np.asarray(s.P[k][0], float), s.P[k][1]; c = np.array([V[list(t)].mean(0) for t in F]); X = c - p; t = X @ u / l; return t, np.linalg.norm(X - (X @ u)[:, None] * u, axis=1), X
        for under, over in (("body", ("coat", "pshirt")), ("pshirt", ("coat",))):
            if under not in s.P: continue
            drop = np.zeros(len(s.P[under][1]), bool)
            for S in ("Left", "Right"):
                a, w = s.J2[S + "LowerArm"], s.J2[S + "Hand"]; u = w - a; l = np.linalg.norm(u); u = u / l; side = np.cross(u, [0, 1.0, 0]); side /= np.linalg.norm(side); up = np.cross(side, u); bins = np.arange(-.5, 1.3, .08); full = np.zeros(len(bins), bool)
                for k in over:
                    if k not in s.P or k == under: continue
                    t, r, X = at(k, a, u, l); th = np.arctan2(X @ side, X @ up)
                    for i, b in enumerate(bins): m = (t > b) & (t < b + .08) & (r < .13); full[i] |= len(np.unique(((th[m] + np.pi) / (np.pi / 4)).astype(int) % 8)) == 8
                if not full[np.abs(bins) < .2].all(): continue
                i = int(np.argmin(np.abs(bins))); end = i
                while end < len(bins) and full[end]: end += 1
                t, r, _X = at(under, a, u, l); drop |= (r < .11) & (t > -.6) & (t < bins[min(end, len(bins) - 1)] - keep)
            if drop.any(): V, F, *r = s.P[under]; s.P[under] = (V, [q for q, d in zip(F, drop) if not d], *r); print("sleeves cleared:", under, int(drop.sum()), "faces")

    def save(s):
        "ada" in s.spec["id"] and s.big_eyes(); s.wet_eyes(); s.relax_shoulder("pshirt", 12); s.covered(); [s.rims(k) for k in ("coat", "waistcoat") if k in s.P]; [s.unknot(k) for k in ("coat", "waistcoat", "pshirt") if k in s.P]
        if "coat" in s.P and "pshirt" in s.P: s.beneath("pshirt", "coat", edge=.004)
        for k in [q for q in s.P if q.startswith("lapel")]:  # a lapel lies on its coat; a point that has flown off comes back
            V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); X = np.asarray(s.P["coat"][0], float); d, i = T.cKDTree(X).query(V); far = d > .06; V[far] = X[i[far]] + [0, -.004, 0]; s.P[k] = (V.astype(np.float32), F, *r); far.any() and print(k, far.sum(), "points brought back")
        s.placket(); s.hemline(); s.creases(); s.clear_sleeves()
        s.clear_neck("pshirt", .003); s.clear_neck("scollar", .006)
        """The parts, the bones and for every part the weights of the body under it."""
        for k in s.P:
            if k not in ("ccollar", "scollar", "mask"): V, F, *r = s.P[k]; s.P[k] = (V, outward(V, F), *r)  # the collars are turned in game.py
        p = os.path.join(OUT, s.spec["id"] + ".npz"); s.P.save(p); D = dict(np.load(p)); W = np.asarray(s.b.W, np.float32); B = s.body.V if hasattr(s.body, "V") else np.asarray(s.body); t = T.cKDTree(B); names = list(s.b.names); one = lambda n, k: np.tile(np.eye(len(names), dtype=np.float32)[names.index(k)], (n, 1))
        light = s.__dict__.get("light", {})  # simple shapes for parts that fall apart when triangles are taken away
        if "hair" in light:  # under a hat or a kerchief the light hair goes where the full hair has gone
            V, F = light["hair"]; H = np.asarray(s.P["hair"][0], float); u = np.unique(np.concatenate([np.asarray(t) for t in s.P["hair"][1]])); c = np.array([np.asarray(V)[list(t)].mean(0) for t in F]); d = T.cKDTree(H[u]).query(c)[0]; light["hair"] = (V, [t for t, q in zip(F, d) if q < .008])
        for k, (V, F) in light.items(): D[k + "|LV"] = np.asarray(V, np.float32); D[k + "|LF"] = np.concatenate([np.asarray(t) for t in F]); D[k + "|LS"] = np.array([len(t) for t in F])
        for k, V, F in [(k, p[0], p[1]) for k, p in s.P.items()] + [(k + "|L", *p) for k, p in light.items()]:
            if k in s.__dict__.get("tied", {}): w = np.zeros((len(V), len(names)), np.float32); [w.__setitem__((slice(None), names.index(q)), a) for q, a in s.tied[k].items()]
            elif k in s.__dict__.get("rigid", {}): w = one(len(V), s.rigid[k])
            elif k.split("|")[0] in ("cap", "peak", "wisps", "bun", "hair", "scarf", "knot", "hat", "ribbon", "moustache", "mask", "stitches", "beard") or k.startswith("eye"): w = one(len(V), "Head")
            elif k.startswith("gaff") or k.endswith(("_R", "_L")): w = one(len(V), "LeftHand" if k.endswith("_L") else "RightHand")
            elif k.split("|")[0] in ("pocketL", "pocketR", "coat", "pshirt", "ptrousers", "shells", "rope", "skirt", "tie", "stole", "bib", "tag", "flower", "chain", "orphrey", "cork", "lid", "anchorchain", "lead", "chasuble", "pillar", "amice", "strap", "satchel", "satchelstraps", "braids", "ribbonL", "ribbonR", "belt", "buckle", "keys", "apron", "aband", "shawl", "stockings", "ccollar", "lapelLeft", "lapelRight", "waistcoat", "vbuttons", "lace", "rounds", "collar", "buttons"): w = s.cloth_weights(k, V, F, W, B, names)
            else: d, i = t.query(np.asarray(V, float), k=12); q = 1 / (d + .004) ** 2; w = (W[i] * (q / q.sum(1, keepdims=True))[..., None]).sum(1)
            if k.startswith(("LeftBoot", "LeftSole", "RightBoot", "RightSole")): S = k[:4] if k[0] == "L" else k[:5]; toe = names.index(S + "Toes"); z = w[:, toe].copy(); w = w * 0; w[:, toe] = np.clip(z, 0, 1); w[:, names.index(S + "Foot")] = 1 - w[:, toe]
            D[k + "|W"] = (w / w.sum(1, keepdims=True)).astype(np.float32)
        for k, (on, base) in s.__dict__.get("stuck", {}).items():  # what stands on a cloth goes with the place it stands on, all of it alike
            if k in s.P and on in s.P: D[k + "|W"] = D[on + "|W"][T.cKDTree(np.asarray(s.P[on][0], float)).query(base)[1]]
        D.update(bones=np.array(names), J=np.array([s.J2[n] for n in names]), Tn=np.array(list(s.T2)), T=np.array([s.T2[n] for n in s.T2]), height=np.float32(s.spec["height"]), fixed=np.array(s.spec.get("fixed", []), dtype=str)); hasattr(s, "crotch") and D.update(crotch=np.float32(s.crotch)); np.savez_compressed(p, **D); return p


def townsman(s):
    s.skin(); s.eyes(); s.boots(); s.shirt(); s.trousers(); s.on_shin(); s.jacket("#42484a", "#4a4336", last=-.215, cloth=dict(bend=.5, gsm=.6, bdamp=1.0, frames=50), d=.012, pad=.0015, ease_above=.020, ease_waist=.026, sleeve_ease=.009, sleeve=(1.03, 1.03)); s.coatbuttons((1.40, 1.32, 1.24, 1.16)); s.pocket("pocketL", "Left", 1.085, .075, .205, .135, "#3f4547"); s.pocket("pocketR", "Right", 1.080, .080, .205, .135, "#474d4c", -.008); s.cap("#2d2b28", tilt=3, z0=.086); V, F, _c, *r = s.P["ptrousers"]; s.P["ptrousers"] = (V, F, "#51452f", *r)
    s.P["pshirt"] = (*s.P["pshirt"][:2], "#8d8468", *s.P["pshirt"][3:]); s.P.pop("scollar"); s.short("#2a2521", seed=8, cap=5)
    s.tuck("ptrousers", "coat"); s.inside("pshirt"); s.inside("body"); s.hide("pshirt", ["coat"], .035); s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .05)


SPEC = dict(
    npc_townsfolk_male=dict(id="npc_townsfolk_male", height=1.76, skin="#a5836d", stubble=1.0, prop={"Spine": (1.05, 1, 1.12), "Hips": (1.03, 1, 1.05), "Head": (1.02, 1.0, 1.02), "UpperArm": (.96, 1.06, .96), "LowerArm": (1.0, 1.05, 1.0), "Hand": (1.06, 1.05, 1.06), "UpperLeg": (.93, 1.06, .95)},
        len={"UpperLeg": .98, "LowerLeg": .97, "Spine": .98, "Chest": .98, "Neck": .78}, cut=dict(ST=(.180, .012, 1.484), HEM=.070, OPEN=0, DEEP=True, SH=dict(Pl.Plain.SH, st=(.174, .012, 1.480), neck=(.064, .012, 1.530), throat=1.497, ease_above=.018, sleeve_ease=.011), TR=(.66, .054), FALL=.86),
        face=[((0, -.128, .028), .017, .004, (1.2, 1, .9)), ((.050, -.075, -.018), .030, .004, (1, 1, 1)), ((.0, -.105, -.060), .026, .003, (1.2, 1, .8)), ((.034, -.104, .068), .016, .003, (1.4, 1, .6))], dress=townsman))

def spec(i):
    import man as Mn, woman as Wo
    if i in SPEC: return Mn.Fellow, SPEC[i]
    if i in Wo.SPEC: return Wo.Woman, Wo.SPEC[i]
    if i in Mn.SPEC: return Mn.Fellow, Mn.SPEC[i]
    import folk as Fk
    if i in Fk.SPEC: return Fk.SPEC[i]
    import foes as Fo
    if i in Fo.SPEC: return Fo.SPEC[i]
    import farm as Fm
    if i in Fm.SPEC: return Fm.SPEC[i]
    import players as Py
    if i in Py.SPEC: return Py.SPEC[i]
    import drowned as D
    base = SPEC["npc_townsfolk_male"]; return D.Drowned, {"enemy_tidebound_dockhand": dict(base, id=i, height=1.85, skin="#9a9c86", dress=D.dockhand, bare=-.055, hands={"Right": (100, 103, 106, 108, 44), "Left": (16, 24, 30, 38, 10)}, fixed=["Right" + a + b for a in ("Thumb", "Index", "Middle", "Ring", "Little") for b in ("Proximal", "Intermediate", "Distal")], prop={**base["prop"], "LowerArm": (1.10, 1.06, 1.10), "Hand": (1.12, 1.06, 1.12)},
        face=[((.030, -.112, .044), .015, -.005, (1.2, 1, .9)), ((.046, -.078, -.020), .026, -.005, (1, 1, 1.2)), ((.0, -.100, -.070), .030, .005, (1.4, 1, .8)), ((.036, -.102, .070), .016, .004, (1.4, 1, .6)), ((.050, -.090, .018), .016, .003, (1, 1, .8))])}[i]


if __name__ == "__main__":
    sys.modules["person"] = sys.modules["__main__"]
    for i in sys.argv[1:]:
        old = os.path.join(OUT, i + ".npz"); os.path.exists(old) and os.remove(old)  # a failed build must not leave the last one to be looked at
        cls, sp = spec(i); h = cls(sp).dress(); print(h.save(), {k: len(v[0]) for k, v in h.P.items()}, flush=True)
