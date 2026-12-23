"""Twelve silhouettes for the Occult Scholar, all from the same body, tailor and prop kit."""
import sys, os, time
import numpy as np
import rig, figure as f, tailor as T, coat as C, boots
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


def hair(P, M, seed=3, n=420, length=(.045, .11), sweep=(0, .9, -.2), col="#2b2622", scalp=.0):
    """Clumps of greasy hair, combed back by hand."""
    b = f.rest()[0]; J = f.rest()[1]; rng = np.random.default_rng(seed); h = J["Head"]
    V, N = b.V, b.N; z = V[:, 2] - h[2]; y = V[:, 1] - h[1]; x = np.abs(V[:, 0])
    line = .098 - .055 * smoothstep((y + .045) / .05) - .085 * smoothstep((y - .005) / .05)  # hairline: high in front, low at the nape
    m = (z > line) & (b.bone(("Head", "Neck")) > .5) & ~((x > .072) & (z < .03))
    i = np.nonzero(m)[0]; i = rng.choice(i, n); L = []
    for k in i:
        p, nn = V[k], N[k]; d = np.array(sweep) + [np.sign(p[0]) * .35, 0, 0] + rng.normal(0, .22, 3); d -= nn * (d @ nn) * .75; d /= np.linalg.norm(d)
        l = rng.uniform(*length) * (1 if y[k] < .03 else .7); q = [p - nn * .004]
        for s in np.linspace(0, 1, 7)[1:]:
            c = p + d * l * s + nn * (.012 * np.sin(np.pi * min(s * 1.1, 1)) + .004) + np.array([0, 0, -.35]) * l * s * s; q.append(c)
        q = np.array(q)
        e = b.push(q, .003, 2); e[0] = q[0]; w = rng.uniform(.0035, .0075); L.append(tube(e, w * np.array([.9, 1, 1, .95, .8, .55, .12]), 5))
    Vh, F = join(L); P.put("hair", follow(Vh, M), F, col, 0, 0, .45)


def bones(M, name, X):
    A, t = M[name]; return np.asarray(X) @ A.T + t


def boards(P, M, left=.262, right=.212, width=.170, open_=62, lean=14, base=(0, .108, 1.545), col=CALF):
    """The folio's two covers as a collar: spine at the nape, boards standing beside the head like an open book."""
    out = []
    for s, h in ((1, left), (-1, right)):
        V, F = box((width, h, .0055), .0022, 3)
        V = V + [width / 2 + .012, h / 2, 0]  # x away from the spine, y up
        a = (90 - open_) * DEG; ex = np.array([s * np.cos(a), -np.sin(a), 0]); ez = np.array([0, 0, 1.0]); n = np.cross(ex, ez) * s
        R = np.stack([ex, ez, n], 1); R = rig.rot(np.array([s * np.sin(a), np.cos(a), 0]) * 0 + [ex[0], ex[1], 0], -s * lean * s) @ R
        W = place(V, R, base); P.put("board" + "LR"[s < 0], bones(M, "UpperChest", W), F, col, 0, 0, .5, 0, 0)
    sp = np.array([[0, .008, .0], [0, .010, .5], [0, .012, 1.0]]) * [1, 1, max(left, right) * .98] + base
    V, F = tube(sp, .014, 12); V = base + (V - base) * [1.4, .6, 1]; P.put("spine", bones(M, "UpperChest", V), F, "#3b1e16", 0, 0, .5)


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


def side_folio(P, body, J2, coatV, tilt=8, z=.90, out=.012, **kw):
    """Hang the folio on the left hip, outside whatever cloth is there."""
    size = kw.get("size", (.255, .335, .085)); m = (np.abs(coatV[:, 2] - z) < .14) & (np.abs(coatV[:, 1] - J2["LeftUpperLeg"][1]) < .13) & (coatV[:, 0] > 0)
    x = np.quantile(coatV[m, 0], .97) if m.any() else .20; c = np.array([x + out + size[2] / 2, J2["LeftUpperLeg"][1] + .01, z])
    R = np.stack([[0, -1.0, 0], [0, 0, 1.0], [-1.0, 0, 0]], 1) @ np.eye(3)
    R = np.stack([np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0])], 1); R = rig.rot([1, 0, 0], tilt) @ rig.rot([0, 1, 0], -5) @ R
    folio(P, c, R, **kw); top = c + R @ np.array([0, size[1] / 2, 0]); return c, R, top


def strap(P, name, pts, w, th=.004, col="#33211a", body=None, off=.006, up=None):
    """Flat strap lying on a surface."""
    Q = spline(pts, 60)
    if body is not None:
        for _ in range(3):
            Q = body.push(Q, off, 2)
            for _i in range(4): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
        _e, N, _c = body.dist(Q, 12)
    else: N = np.broadcast_to(np.asarray(up, float), Q.shape)
    for _ in range(6): N[1:-1] = .25 * N[:-2] + .5 * N[1:-1] + .25 * N[2:]
    t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; B = np.cross(N, t); B /= np.linalg.norm(B, axis=1)[:, None]; N = np.cross(t, B)
    R = np.stack([Q + B * w / 2, Q + B * w / 2 + N * th, Q - B * w / 2 + N * th, Q - B * w / 2], 1); m = len(Q); V = R.reshape(-1, 3); F = []
    for k in range(m - 1): F += [[k * 4 + i, k * 4 + (i + 1) % 4, (k + 1) * 4 + (i + 1) % 4, (k + 1) * 4 + i] for i in range(4)]
    P.put(name, V, F + [[3, 2, 1, 0], [(m - 1) * 4 + i for i in range(4)]], col, 0, 0, .5, 0, 0); return Q


def coat_part(P, name, g, M, body, col=WOOL, thick=.0035, **kw):
    b1 = f.posed(CUR, "L1")[0]; o = dict(frames=60, bend=.03, shrink=.20, quality=6, cquality=3); o.update(kw)
    D, V = f.drape(name, g, M, [(b1.V, b1.F)], **o); W, F = f.weld(D, V); P.put("coat", W, F, col, thick, 1, .9); return D, V, W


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


CUR = "lucid"


def setup(pose="lucid"):
    global CUR; CUR = pose; body, J2, T2, M = f.posed(pose); P = Parts(); skin(P, body); legs(P, body, J2, T2, M); hair(P, M); b = f.rest()[0]; return P, body, J2, T2, M, b, T.Trunk(b), f.rest()[1]


def bound():
    """1 Bound: she wears the covers of the book as a collar and the book wears her sleeve"""
    P, body, J2, T2, M, b, tr, J = setup()
    g = C.coat(b, tr, J, hem=two(blades(.13, .33, .10), blades(.80, .50, .20, .8)), flare=two(flat(.13), flat(.09)), sleeve=(1.0, .34), wide=.028, pad=.022, overlap=(.05, .02), neck_open=1.0, vent=.92)
    D, V, W = coat_part(P, "s_bound", g, M, body); boards(P, M); side_folio(P, body, J2, W); return P


ALL = [bound]
if __name__ == "__main__":
    names = sys.argv[1:] or [q.__name__ for q in ALL]
    for n in names:
        t = time.time(); P = globals()[n](); P.save(os.path.join(f.FIG, n + ".npz")); print(n, "%.1fs" % (time.time() - t), flush=True)
