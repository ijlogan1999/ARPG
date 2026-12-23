"""Twelve silhouettes for the Occult Scholar, all from the same body, tailor and prop kit."""
import sys, os, time
import numpy as np
import rig, figure as f, tailor as T, coat as C, boots, hair as H
from figure import Parts, tube, chain, box, place, join, follow
from sculpt import smoothstep, spline
from tailor import interp, lin
DEG = np.pi / 180
INK, WOOL, SKIN, CALF, BONE, BRASS, SLATE, TOB = "#17181a", "#1f2124", "#9c8878", "#4a261c", "#b9ad92", "#8a7440", "#3a4147", "#4a382a"
HUE = "#b8ff2e"


def blades(front, side, back, sharp=1.0):
    """Hem heights over the angle from the front: a blade tip at the front edge and at the back edge, rising to the side seam."""
    return lambda a: np.where(a < 95, front + (side - front) * (np.clip(a, 0, 95) / 95) ** sharp, back + (side - back) * (np.clip(180 - a, 0, 85) / 85) ** sharp)


def two(left, right):
    return (left, right)


def flat(v):
    return lambda a: np.full_like(a, v)


def legs(P, body, J2, T2, M, boot=True, col=SLATE, top=.44):
    b = f.rest()[0]; leg = b.bone(("Hips", "UpperLeg", "LowerLeg", "Spine")); m = (leg > .5) & (b.V[:, 2] > top - .06) & (b.V[:, 2] < 1.20)
    Vt = b.V + b.N * (.010 + .010 * smoothstep((b.V[:, 2] - top) / .25))[:, None]
    F = b.F[m[b.F].all(1)]; u = np.unique(F); k = np.full(len(m), -1); k[u] = np.arange(len(u))
    P.put("trousers", follow(Vt[u], M), k[F], col)
    if boot:
        for s in ("Left", "Right"):
            B = boots.Boot(b, f.rest()[1], f.rest()[2], s); G = B.grid(36, 70); P.put(s + "Boot", follow(G.reshape(-1, 3), M), T.grid_faces(71, 37), "#2a1c15", .002, 0, .45)
            for i, (V, F, n) in enumerate(boots.sole(B)):
                P.put(f"{s}Sole{i}", follow(V, M), F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)


def skin(P, body, hide=()):
    P.put("body", body.V, body.F, SKIN, 0, 0, .5)


def torso(P, M, col=TOB):
    b = f.rest()[0]; w = b.bone(("Hips", "Spine", "Chest", "Shoulder")); m = (w > .5) & (b.V[:, 2] > 1.05) & (b.V[:, 2] < 1.555 - .9 * np.maximum(np.abs(b.V[:, 0]) - .02, 0) * 0); F = b.F[m[b.F].all(1)]
    u = np.unique(F); k = np.full(len(m), -1); k[u] = np.arange(len(u)); V = b.V + b.N * .011; P.put("waistcoat", follow(V[u], M), k[F], col, 0, 0, .8)


def hair(P, M, seed=3, n=760, col="#2b2622", **kw):
    """Greasy clumps along combed guides."""
    b, J, _t = f.rest(); G, r = H.guides(b, J, n, seed, **kw); w = .0022 + .0034 * r; L = []
    for q, k in zip(G, w): L.append(tube(q, k * np.interp(np.linspace(0, 1, len(q)), [0, .2, .7, 1], [.8, 1, .75, .12]), 5))
    Vh, F = join(L); P.put("hair", follow(Vh, M), F, col, 0, 0, .45)


def bones(M, name, X):
    A, t = M[name]; return np.asarray(X) @ A.T + t


BREAK = ([0, .10, .16, .34, .40, .58, .66, .84, .90, 1], [.80, .795, .74, .70, .60, .555, .47, .43, .36, .34])  # where the right cover broke when she fell on it


def board_shape(w, h, broken=False, th=.0052, warp=.010, nu=26, nv=30):
    """A book cover as a closed slab: x from the spine, y up. Warped by damp; the broken one has lost its outer corner."""
    u = np.linspace(0, 1, nu + 1); top = np.full(nu + 1, h)
    if broken: top = h * np.interp(u, *BREAK)
    X = np.stack([np.stack([w * u, top * v, warp * ((u - .5) ** 2 * 1.2 + (v - .5) ** 2 * .8 + .5 * u * v)], 1) for v in np.linspace(0, 1, nv + 1)])
    A = X + [0, 0, th / 2]; B = X - [0, 0, th / 2]; m = (nv + 1) * (nu + 1); V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)]); F0 = T.grid_faces(nv + 1, nu + 1); i = np.arange(m).reshape(nv + 1, nu + 1)
    rim = np.concatenate([i[0, :-1], i[:-1, -1], i[-1, :0:-1], i[:0:-1, 0]]); r2 = np.roll(rim, -1); return V, np.concatenate([F0[:, ::-1], F0 + m, np.stack([rim, r2, r2 + m, rim + m], 1)])


def boards(P, M, left=.290, right=.235, width=.205, open_=43, lean=1, rise=17, base=(0, .088, 1.552), col=CALF):
    """The folio's two covers as a collar: spine at the nape, boards standing behind the head like an open book.
    open_: angle of each board from straight sideways toward the front. lean: how far the tops fall back. rise: outer corners tip up."""
    for s, h in ((1, left), (-1, right)):
        V, F = board_shape(width, h, s < 0); V = V + [.012, 0, 0]
        a = open_ * DEG; ex = np.array([s * np.cos(a), -np.sin(a), 0]); ez = np.array([0, 0, 1.0]); out = np.array([s * np.sin(a), np.cos(a), 0]); R = np.stack([ex, ez, out], 1)
        if s < 0: F = F[:, ::-1]
        R = rig.rot(np.cross(out, ez), -lean) @ rig.rot(np.cross(ex, ez), rise) @ R
        P.put("board" + "LR"[s < 0], bones(M, "UpperChest", place(V, R, base)), F, col, 0, 0, .5, 0, 0)
    h = min(left, right); q = np.array([0, np.sin(lean * DEG), np.cos(lean * DEG)]); sp = np.array(base) + q * np.linspace(-.02, h * .97, 12)[:, None]
    V, F = tube(sp, .012, 12); P.put("spine", bones(M, "UpperChest", V), F, "#3b1e16", 0, 0, .5)


def folio(P, c, R, size=(.255, .335, .085), col=WOOL):
    """Book block with overhanging wrapped covers. local x = spine to fore edge, y = up, z = thickness"""
    x, y, z = size; V, F = box((x - .012, y - .016, z - .012), .004, 3); P.put("pages", place(V, R, c), F, BONE, 0, 0, .9, 0, 0)
    for k, s in enumerate((1, -1)):
        V, F = box((x, y, .007), .003, 3); P.put(f"cover{k}", place(V + [0, 0, s * (z / 2 - .003)], R, c), F, col, 0, 0, .85, 0, 0)
    V, F = box((.010, y, z), .004, 3); P.put("back", place(V + [-x / 2, 0, 0], R, c), F, col, 0, 0, .85, 0, 0)
    L = []
    for t in (-.24, .24):
        a, b, r = x / 2 + .006, z / 2 + .006, .008; Q = [(-a, t * y, -b), (0, t * y, -b - .001), (a, t * y, -b), (a, t * y, 0), (a, t * y, b), (0, t * y, b + .001), (-a, t * y, b), (-a, t * y, 0), (-a, t * y, -b)]
        L.append(chain(T.resample(np.array(Q, float), 60), .026, .0030))
    for t in (-.12,):
        a, b = y / 2 + .006, z / 2 + .006; Q = [(t * x, -a, -b), (t * x, 0, -b), (t * x, a, -b), (t * x, a, b), (t * x, 0, b), (t * x, -a, b), (t * x, -a, -b)]
        L.append(chain(T.resample(np.array(Q, float), 60), .026, .0030))
    V, F = join(L); P.put("bookchain", place(V, R, c), F, "#4b443a", 0, 0, .4, .9)


def side_folio(P, body, J2, coatV, tilt=8, z=.855, out=.004, **kw):
    """Hang the folio on the left hip, outside whatever cloth is there."""
    size = kw.get("size", (.255, .335, .085)); m = (np.abs(coatV[:, 2] - z) < .14) & (np.abs(coatV[:, 1] - J2["LeftUpperLeg"][1]) < .13) & (coatV[:, 0] > 0)
    y0 = J2["LeftUpperLeg"][1] + .01; edge = lambda zz: (lambda k: np.quantile(coatV[k, 0], .96) if k.any() else .19)((np.abs(coatV[:, 2] - zz) < .03) & (np.abs(coatV[:, 1] - y0) < .11) & (coatV[:, 0] > 0))
    x1, x2 = edge(z + .12), edge(z - .12); lay = np.degrees(np.arctan2(x2 - x1, .24)); x = max((x1 + x2) / 2, x1 - .01, .15); c = np.array([x + out + size[2] / 2 + .004, y0, z])
    R = np.stack([[0, -1.0, 0], [0, 0, 1.0], [-1.0, 0, 0]], 1) @ np.eye(3)
    R = np.stack([np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0])], 1); R = rig.rot([1, 0, 0], tilt) @ rig.rot([0, 1, 0], -np.clip(lay, -4, 22)) @ R
    folio(P, c, R, **kw); top = c + R @ np.array([0, size[1] / 2, 0]); return c, R, top


def strap(P, name, pts, w, th=.004, col="#33211a", body=None, off=.006, up=None):
    """Flat strap lying on a surface."""
    Q = spline(pts, 60)
    if body is not None:
        for _ in range(3):
            Q = body.push(Q, off, 2)
            for _i in range(4): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
        _e, N, _c = body.dist(Q, 12)
    else: N = np.broadcast_to(np.asarray(up, float), Q.shape).copy()
    for _ in range(6): N[1:-1] = .25 * N[:-2] + .5 * N[1:-1] + .25 * N[2:]
    t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; B = np.cross(N, t); B /= np.linalg.norm(B, axis=1)[:, None]; N = np.cross(t, B)
    e = min(.0012, w * .08); R = np.stack([Q + B * a * w + N * h for a, h in ((-.5, -.0008), (-.5, th - e), (-.5 + e / w, th), (.5 - e / w, th), (.5, th - e), (.5, -.0008))], 1); m = len(Q); V = R.reshape(-1, 3); q = (m - 1) * 6; F = np.concatenate([T.grid_faces(m, 6)[:, ::-1], [[q, q + 1, q + 4, q + 5], [q + 1, q + 2, q + 3, q + 4], [5, 4, 1, 0], [4, 3, 2, 1]]])
    P.put(name, V, F, col, 0, 0, .92 if col == WOOL else .5, 0, 1); return Q


def belt_loop(g, V, zwaist=1.135):
    """The coat's own belt line after the simulation, as a closed loop from her right front round the back to the left front."""
    z0 = zwaist + f.rest()[1]["LeftUpperArm"][2] - 1.438; out = []
    for S, rev in (("LeftFront", 0), ("LeftBack", 1), ("RightBack", 0), ("RightFront", 1)):
        p = g.panels[S]; k = np.abs(p["X"][..., 2].mean(1) - z0).argmin(); q = V[p["id"][k]]; out.append(q[::-1] if rev else q)
    out[0] = out[0][5:]; out[3] = out[3][:-3]; return np.concatenate(out)


def band(P, name, loop, w, off=.004, th=.0045, col="#33211a", n=140, slope=0.0):
    """Belt round a closed loop: upright band with thickness, slightly wavy like leather under load."""
    L = T.resample(np.vstack([loop, loop[:1]]), n + 1)[:-1]
    for _ in range(8): L = .25 * np.roll(L, 1, 0) + .5 * L + .25 * np.roll(L, -1, 0)
    c = L.mean(0); o = L - c; o[:, 2] = 0; t = np.roll(L, -1, 0) - np.roll(L, 1, 0); o = np.cross(t, [0, 0, 1.0]); o /= np.linalg.norm(o, axis=1)[:, None]; o *= np.sign(((L - c) * o).sum(1).mean()); up = np.array([0, 0, 1.0]) + o * slope; R = []
    for a, b in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): R.append(L + o * (off + b * th) + up * (a * w * (1 if b == 0 else .94)))
    V = np.stack(R, 1).reshape(-1, 3); i = np.arange(n)[:, None] * 4; j = (np.arange(n)[:, None] + 1) % n * 4; k = np.arange(4)[None]; k2 = (k + 1) % 4; F = np.stack([i + k, i + k2, j + k2, j + k], -1).reshape(-1, 4); P.put(name, V, F, col, 0, 0, .5, 0, 0); return L + o * (off + th), o


def coat_part(P, name, g, M, body, col=WOOL, thick=.0035, **kw):
    b1, J1, _t, M1 = f.posed(CUR, "L1"); r = f.rest("L1"); U = f.under(r[0].V, r[0].N, r[0].W, r[0].names, r[1], **UNDER)
    o = dict(frames=56, quality=6, cquality=3); o.update(kw)
    D, V = f.drape(name, g, M, [(rig.skin(U, r[0].W, M1, r[0].names), b1.F)], **o); D["F"] = f.outward(D, V, g, J1); W, F = f.weld(D, V); P.put("coat", W, F, col, thick, 1, .9); return D, V, W


def ring_collar(P, D, V, g, height, lean, col=WOOL, back=1.0, M=None, wave=0.0):
    """Turned up collar standing on the neckline of the simulated coat."""
    L, Rr = g.ids["LeftB"][0], g.ids["RightB"][0]; k = g.ids["Leftnk"]; fl, fr = g.ids["LeftF"], g.ids["RightF"]; va = g.va
    q = int(va * .75); loop = np.concatenate([V[fl[:q, 0]][::-1], V[L[:k + 1]][::-1][1:], V[Rr[1:k + 1]], V[fr[1:q, 0]]]); loop = T.resample(loop, 60)
    for _ in range(4): loop[1:-1] = .25 * loop[:-2] + .5 * loop[1:-1] + .25 * loop[2:]
    c = loop.mean(0); o = loop - c; o[:, 2] = 0; o /= np.linalg.norm(o, axis=1)[:, None]; u = np.linspace(-1, 1, 60)
    h = height * (1 - .35 * np.abs(u) ** 3 * (2 - back)); rows = []
    for t in np.linspace(0, 1, 10):
        rows.append(loop + o * (lean * t ** 1.3 + .012 * np.sin(np.pi * t))[..., None] * 1.0 + np.array([0, 0, 1.0]) * (h * t)[:, None])
    X = np.stack(rows); P.put("collar", X.reshape(-1, 3), T.grid_faces(10, 60), col, .005, 1, .9)


CUR = "lucid"; UNDER = {}


def setup(pose="lucid"):
    global CUR; CUR = pose; body, J2, T2, M = f.posed(pose); P = Parts(); skin(P, body); legs(P, body, J2, T2, M); torso(P, M); hair(P, M); b = f.rest()[0]; return P, body, J2, T2, M, b, T.Trunk(b), f.rest()[1]


PAD = dict(wide=.030, pad=.024)


def bound():
    """1 Bound. She wears the covers of the book as a collar, and the book wears the sleeve she cut off."""
    P, body, J2, T2, M, b, tr, J = setup()
    g = C.coat(b, tr, J, hem=two(blades(.07, .30, .06), blades(.82, .56, .16, .8)), flare=two(flat(.075), flat(.045)), sleeve=(1.0, .34), overlap=(.05, .02), neck_open=1.0, sweep=(34, 20), folds=(6.5, .0085, .030), wide=.052, pad=.036, cuff_ease=.040, ease_waist=.024, ease_above=.030)
    D, V, W = coat_part(P, "s_bound", g, M, body); boards(P, M); side_folio(P, body, J2, W, tilt=9); harness(P, g, V, W, J2); return P


def harness(P, g, V, W, J2):
    """Officer's belt and cross strap: over the right shoulder, down to the book on the left hip."""
    L, o = band(P, "belt", belt_loop(g, V), .046); S = T.Body(W, P["coat"][1]); r, l = J2["RightUpperArm"], J2["LeftUpperLeg"]
    hip = L[np.argmin(np.linalg.norm(L[:, :2] - [l[0] + .06, l[1] - .06], axis=1))]; hb = L[np.argmin(np.linalg.norm(L[:, :2] - [l[0] + .02, l[1] + .10], axis=1))]
    strap(P, "cross", [hip, (.045, -.13, 1.27), (-.060, -.11, 1.42), (r[0] + .070, r[1] - .035, r[2] + .055), (r[0] + .078, r[1] + .040, r[2] + .040), (r[0] + .095, r[1] + .10, r[2] - .06), (-.01, .13, 1.32), hb], .030, body=S, off=.005)


def column():
    """2 Column. Ankle length, narrow, collar up to the cheekbones: a closed umbrella."""
    P, body, J2, T2, M, b, tr, J = setup("still")
    g = C.coat(b, tr, J, hem=flat(.055), flare=flat(.02), folds=(4, .003, .008), belt=False, overlap=(.07, .07), vent=.8, zk=.8, wide=.006, pad=.010)
    D, V, W = coat_part(P, "s_column", g, M, body); ring_collar(P, D, V, g, .215, .060); side_folio(P, body, J2, W); return P


def slung():
    """3 Slung. The coat hangs from the shoulders with empty sleeves, because the arm can no longer bear cloth."""
    P, body, J2, T2, M, b, tr, J = setup()
    ra, Jr, Tr, Mr = f.posed("still"); wt = T.Trunk(armless(ra)); g = C.coat(ra, wt, Jr, hem=two(blades(.12, .25, .10), blades(.30, .30, .14)), flare=flat(.16), folds=(7, .012, .045), belt=False, overlap=(-.075, -.115), sleeves=False, side=88, vent=.9, zk=.9, wide=.045, pad=.03)
    global UNDER; D, V, W = coat_part(P, "s_slung", g, None, body); ring_collar(P, D, V, g, .11, .06)
    for s, S in ((1, "Left"), (-1, "Right")): sleeve_empty(P, ra, Jr, s, V, g)
    side_folio(P, body, J2, W * [0, 1, 1] + [.17, 0, 0]); return P


def armless(body):
    """Slices through torso and upper arms together, for things worn over the arms."""
    q = T.Body(body.V, body.F, body.W, body.names, body.J); q.bone = lambda pre: np.zeros(len(body.V)) if "Hand" in pre else body.bone(pre) if False else np.zeros(len(body.V)); return q


def sleeve_empty(P, ra, Jr, s, V, g):
    f0 = V[g.ids[("Left" if s > 0 else "Right") + "F"][g.va, -1]]; top = f0 + np.array([.012 * s, 0, .02]); n = 9
    path = np.array([[top[0] + .02 * s * np.sin(t * 2), top[1] - .015 + .03 * t, top[2] - .70 * t] for t in np.linspace(0, 1, 22)]); r = lin(np.linspace(0, 1, 22), [0, .1, .5, 1], [.052, .058, .050, .056])
    Vt, F = tube(path, r, 18); c = np.repeat(path, 18, 0); q = Vt - c; Vt = c + q * np.array([.42, 1.15, 1]); th = np.arange(len(Vt)) % 18; Vt[:, 0] += .006 * np.sin(Vt[:, 2] * 40 + th)
    P.put("esl" + ("L" if s > 0 else "R"), Vt, F, WOOL, 0, 1, .9)


def gown():
    """4 Gown. The doctoral gown she was never given back: yoke, bell sleeves with points, one torn off."""
    P, body, J2, T2, M, b, tr, J = setup()
    g = C.coat(b, tr, J, hem=two(blades(.16, .16, .10), blades(.26, .22, .14)), flare=flat(.20), folds=(8, .014, .055), belt=False, overlap=(-.05, -.05), sleeve=(.92, .30), sleeve_ease=.055, cuff_ease=.150, vent=.7, zk=.7, wide=.018, pad=.02)
    D, V, W = coat_part(P, "s_gown", g, M, body); ring_collar(P, D, V, g, .05, .035); side_folio(P, body, J2, W * [0, 1, 1] + [.19, 0, 0]); return P


def halved():
    """5 Halved. One side to the ground, one side cut off at the belt: two people in one coat."""
    P, body, J2, T2, M, b, tr, J = setup()
    g = C.coat(b, tr, J, hem=two(blades(.06, .10, .04), flat(.98)), flare=two(flat(.10), flat(.05)), sweep=(22, 0), overlap=(.05, .03), sleeve=(1.05, .55), neck_open=.6, **PAD)
    D, V, W = coat_part(P, "s_halved", g, M, body); ring_collar(P, D, V, g, .125, .075); side_folio(P, body, J2, W); return P


def frame():
    """6 Frame. The folio rides on her back in a book cradle that stands above the shoulder."""
    P, body, J2, T2, M, b, tr, J = setup("still")
    g = C.coat(b, tr, J, hem=blades(.42, .50, .40), flare=flat(.10), sleeve=(1.0, .34), overlap=(.07, .05), **PAD)
    D, V, W = coat_part(P, "s_frame", g, M, body); ring_collar(P, D, V, g, .09, .05)
    Q = Parts(); folio(Q, np.array([.02, .255, 1.36]), rig.rot([0, 1, 0], 9) @ np.stack([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]], 1), size=(.36, .46, .12))
    for k, q in Q.items(): P[k] = q
    L = [tube(np.array([[x, .185, .98], [x * 1.05, .19, 1.35], [x * 1.15, .20, 1.80 if x > 0 else 1.70]]), .011, 8) for x in (.17, -.17)] + [tube(np.array([[-.18, .19, z], [.18, .19, z]]), .009, 8) for z in (1.02, 1.30, 1.62)]
    v, F = join(L); P.put("cradle", v, F, "#4a3526", 0, 0, .7)
    for s in (1, -1): strap(P, f"str{s}", [(s * .10, .13, 1.52), (s * .115, .0, 1.575), (s * .13, -.12, 1.45), (s * .15, -.08, 1.25), (s * .16, .06, 1.15)], .04, body=T.Body(W, P["coat"][1]) if P["coat"][1].shape[1] == 4 else body, off=.006)
    return P


def apron():
    """7 Apron. Bookbinder's leather apron over shirt and waistcoat, the coat tied round the hips."""
    P, body, J2, T2, M, b, tr, J = setup()
    g = C.coat(b, tr, J, hem=blades(.36, .62, .60), flare=flat(.05), folds=(3, .003, .012), overlap=(.06, .06), sleeve=(.42, .42), sleeve_ease=.022, cuff_ease=.022, wide=.0, pad=.004, neck_open=.3)
    D, V, W = coat_part(P, "s_apron", g, M, body, TOB); ring_collar(P, D, V, g, .045, .012, BONE); side_folio(P, body, J2, W); return P


def inverness():
    """8 Inverness. Shoulder cape over a long coat."""
    P, body, J2, T2, M, b, tr, J = setup("still")
    g = C.coat(b, tr, J, hem=flat(.26), flare=flat(.11), belt=False, overlap=(.05, .05), vent=.8, zk=.8, wide=.02, pad=.02)
    D, V, W = coat_part(P, "s_inv", g, M, body); ra, Jr, Tr, Mr = f.posed("still"); wt = T.Trunk(armless(ra))
    c = C.coat(ra, wt, Jr, d=.040, hem=flat(.93), flare=flat(.20), folds=(8, .010, .08), belt=False, overlap=(.02, .02), sleeves=False, side=88, zk=1.25, vent=1.25, nl=30, wide=.05, pad=.034)
    D2 = c.pack(); V2 = D2["X"]; W2, F2 = f.weld(D2, V2); P.put("cape", W2, F2, WOOL, .0035, 1, .9); ring_collar(P, D, V, g, .07, .03)
    side_folio(P, body, J2, W); return P


def veil():
    """9 Veil. A mourning veil over head and shoulders: what is under it need not be seen."""
    P, body, J2, T2, M, b, tr, J = setup()
    g = C.coat(b, tr, J, hem=blades(.14, .22, .10), flare=flat(.12), sleeve=(1.0, .34), overlap=(.07, .05), **PAD)
    D, V, W = coat_part(P, "s_veil", g, M, body); h = J2["Head"] + [0, -.035, .165]; n, m = 72, 46
    th = np.linspace(-np.pi, np.pi, n + 1); X = np.stack([h + np.stack([(.004 + r) * np.sin(th), -(.004 + r) * np.cos(th), np.full(n + 1, z)], 1) for r, z in zip(np.interp(np.linspace(0, 1, m), [0, .16, .3, 1], [0, .10, .14, .36]) , np.interp(np.linspace(0, 1, m), [0, .16, .3, 1], [.012, -.004, -.08, -.52]))])
    k = np.linspace(0, 1, m)[:, None]; X[..., :2] = h[:2] + (X[..., :2] - h[:2]) * (1 + .22 * smoothstep((k - .15) / .5) * np.cos(11 * th)[None])[..., None]; q = T.Garment("veil"); R = np.stack([np.stack([r * np.sin(th), -r * np.cos(th)], 1) for r in np.linspace(.004, .66, m)]); i = q.add("v", X, P=R, wide=None); q.sew(i[:, 0], i[:, -1]); q.pin["t"] = (i[:3].ravel(), 1.0)
    hc = P["hair"]; D2, V2 = f.drape("s_veil2", q, None, [(W, P["coat"][1]), (f.posed(CUR, "L1")[0].V, f.rest("L1")[0].F)], frames=60, bend=.002, gsm=.12, air=.05); W2, F2 = f.weld(D2, V2); P.put("veil", W2, F2, INK, .001, 1, .9)
    side_folio(P, body, J2, W); return P


def tails():
    """10 Tails. Morning coat cut away to two long blades behind: what she wore to her own disputation."""
    P, body, J2, T2, M, b, tr, J = setup()
    hem = lambda a: np.interp(a, [0, 25, 60, 95, 140, 180], [1.10, 1.02, .72, .42, .20, .07]); hr = lambda a: np.interp(a, [0, 25, 60, 95, 140, 180], [1.12, 1.06, .84, .60, .34, .20])
    g = C.coat(b, tr, J, hem=two(hem, hr), flare=flat(.10), folds=(5, .006, .030), overlap=(.03, .03), sleeve=(1.0, .34), neck_open=1.0, wide=.022, pad=.024)
    D, V, W = coat_part(P, "s_tails", g, M, body); ring_collar(P, D, V, g, .10, .07); side_folio(P, body, J2, W); return P


def duster():
    """11 Duster. Wide hat and riding coat. Rejected on sight: that is the Gunfighter."""
    P, body, J2, T2, M, b, tr, J = setup("still")
    g = C.coat(b, tr, J, hem=blades(.18, .24, .14), flare=flat(.16), belt=False, overlap=(-.03, -.03), vent=.85, zk=.85, wide=.02, pad=.018)
    D, V, W = coat_part(P, "s_duster", g, M, body); ring_collar(P, D, V, g, .06, .05); A = M["Head"]; J0 = J["Head"]; th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    prof = [(.0, .215), (.05, .213), (.082, .200), (.096, .160), (.100, .100), (.107, .092), (.225, .070), (.232, .074), (.225, .078), (.107, .099)]
    X = np.stack([np.stack([r * np.sin(th) * .92, -r * np.cos(th) * 1.05 - .035, z + .03 * np.sin(th) ** 2 * (r > .15)], 1) for r, z in prof]) + J0
    F = np.concatenate([np.stack([k * 48 + np.arange(48), k * 48 + (np.arange(48) + 1) % 48, (k + 1) * 48 + (np.arange(48) + 1) % 48, (k + 1) * 48 + np.arange(48)], 1) for k in range(len(prof) - 1)])
    P.put("hat", bones(M, "Head", X.reshape(-1, 3)), F, INK, 0, 1, .9); side_folio(P, body, J2, W); return P


def shawl():
    """12 Shawl. Hunched under a blanket: tired, but not dangerous."""
    P, body, J2, T2, M, b, tr, J = setup("still")
    g = C.coat(b, tr, J, hem=flat(.36), flare=flat(.07), belt=False, overlap=(.05, .05), vent=.7, zk=.7, wide=.0, pad=.005, folds=(4, .004, .02))
    D, V, W = coat_part(P, "s_shawl", g, M, body); ra, Jr, Tr, Mr = f.posed("still"); wt = T.Trunk(armless(ra))
    c = C.coat(ra, wt, Jr, d=.032, hem=two(blades(.86, 1.05, .74), blades(1.0, 1.08, .74)), flare=flat(.16), folds=(6, .010, .11), belt=False, overlap=(.10, .10), sleeves=False, side=88, zk=1.27, vent=0, nl=34, wide=.02, pad=.012, neck=(.062, .018, 1.535))
    D2 = c.pack(); V2 = D2["X"]; W2, F2 = f.weld(D2, V2); P.put("cape", W2, F2, TOB, .005, 1, .9); ring_collar(P, D2, V2, c, .09, .05, TOB)
    side_folio(P, body, J2, W); return P


ALL = [bound, column, slung, gown, halved, frame, apron, inverness, veil, tails, duster, shawl]
if __name__ == "__main__":
    names = sys.argv[1:] or [q.__name__ for q in ALL]
    for n in names:
        t = time.time(); P = globals()[n](); P.save(os.path.join(f.FIG, n + ".npz")); print(n, "%.1fs" % (time.time() - t), flush=True)
