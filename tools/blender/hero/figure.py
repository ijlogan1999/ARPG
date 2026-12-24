"""Dresses a posed body from a design description. Normal Python; the cloth runs in Blender (drape.py).

figure.build(name, spec) -> hero/work/fig/<name>.npz with every part as V, F, colour, thickness.
"""
import os, subprocess, sys, time
import numpy as np
from scipy.spatial import cKDTree
import rig, tailor as T, coat as C, boots
from sculpt import smoothstep, spline
BL = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
HERE = os.path.dirname(os.path.abspath(__file__)); FIG = os.path.join(T.WORK, "fig"); os.makedirs(FIG, exist_ok=True)
REST = {}
FIT = None  # (M, J, Tp): carries what was drafted on the drafting body to a class's own bone lengths; None = same body


def rest(level="L2"):
    if level not in REST:
        b, J, Tp = T.load_body(level=level); REST[level] = (b, J, Tp)
    return REST[level]


POSES = {
    "a": dict(),
    # weight on the left leg under the book, right arm carried away from the coat like a surgeon's
    "lucid": dict(root=(.014, .0, -.014), G={
        "Hips": [(rig.Y, -3), (rig.Z, 7)], "Spine": [(rig.Y, 2.5), (rig.X, 1)], "Chest": [(rig.Y, 2.5), (rig.Z, -3)], "UpperChest": [(rig.Y, -.5), (rig.Z, -5), (rig.X, 3)],
        "Neck": [(rig.X, 7), (rig.Z, -5)], "Head": [(rig.X, 1), (rig.Z, -10), (rig.Y, -3)], "LeftShoulder": [(rig.Y, 4)], "RightShoulder": [(rig.Y, 2)]},
        arms={"Left": dict(to=(.292, -.060, 1.066), elbow=(.38, .95, 0), twist=-10, hand=[("x", 14)]),
              "Right": dict(to=(-.352, -.190, 1.050), elbow=(-.42, .90, -.1), twist=34, hand=[("x", -8)])},
        feet={"Left": (.0, .025, 6), "Right": (-.030, -.105, -16)}, hands={"Left": (30, 34, 36, 40, 14), "Right": (2, 20, 30, 38, 10)}),
    "still": dict(root=(.0, .0, -.008), G={"Hips": [(rig.Z, 3)], "Neck": [(rig.X, 6)], "Head": [(rig.X, 2), (rig.Z, -5)], "UpperChest": [(rig.X, 2)], "LeftShoulder": [(rig.Y, 3)], "RightShoulder": [(rig.Y, -3)]},
        arms={"Left": dict(to=(.285, -.03, .955), elbow=(.4, .9, 0), twist=-5, hand=[("x", 5)]), "Right": dict(to=(-.290, -.07, .955), elbow=(-.4, .9, 0), twist=5, hand=[("x", 5)])},
        feet={"Left": (-.005, .02, 5), "Right": (.0, -.06, -10)}, hands={"Left": (20, 24, 28, 32, 10), "Right": (16, 22, 28, 34, 10)}),
}


def under(V, N, W, names, J, torso=.010, pad=.020, arm=.006, wide=.0):  # pad and wide may differ (left, right)
    """Collider for the coat: skin plus shirt, waistcoat and the coat's own shoulder pads."""
    w = lambda *p: sum(W[:, k] for k, n in enumerate(names) if any(q in n for q in p))
    tr, ar = w("Hips", "Spine", "Chest", "Shoulder"), w("UpperArm", "LowerArm"); off = torso * tr + arm * ar + .012 * w("UpperLeg", "LowerLeg")
    V = V + N * off[:, None]
    pads, wides = pad if isinstance(pad, tuple) else (pad, pad), wide if isinstance(wide, tuple) else (wide, wide)
    for s, S in ((1, "Left"), (-1, "Right")):
        pad, wide = pads[s < 0], wides[s < 0]; c = J[S + "UpperArm"] + np.array([.018 * s, 0, .040]); d = np.linalg.norm((V - c) / [1.25, 1.2, .9], axis=1); k = np.clip(1 - d / (.085 + wide * .5), 0, 1); k = k * k * (3 - 2 * k)
        V = V + k[:, None] * (np.array([.55 * s, 0, .85]) * pad + np.array([s * wide, 0, 0]))
    return V


def fingers(L, side, curl, spread=0.0, thumb=10):
    """curl: degrees for index..little"""
    for k, f in enumerate(("Index", "Middle", "Ring", "Little")):
        c = curl[k]
        L[side + f + "Proximal"] = [("x", c * .8)]; L[side + f + "Intermediate"] = [("x", c * 1.1)]; L[side + f + "Distal"] = [("x", c * .7)]
    L[side + "ThumbProximal"] = [("x", thumb * .5)]; L[side + "ThumbIntermediate"] = [("x", thumb)]; L[side + "ThumbDistal"] = [("x", thumb)]
    return L


def fit(length):
    """Give the body its own bone lengths ({bone: factor along the bone}, sides together) without touching what was drafted for it."""
    global FIT
    if not length: FIT = None; return
    b, J, Tp = rest("L1"); s = {k: (1, length.get(k, length.get(k.replace("Left", "").replace("Right", ""), 1.0)), 1) for k in rig.BONES}; M, J1, T1 = rig.pose(scale=s, J=J, T=Tp); dz = np.array([0, 0, J["LeftFoot"][2] - J1["LeftFoot"][2]])
    FIT = ({k: (A, t + dz) for k, (A, t) in M.items()}, {k: q + dz for k, q in J1.items()}, {k: q + dz for k, q in T1.items()})


def posed(pose="lucid", level="L2"):
    b, J, Tp = rest(level); P = POSES[pose] if isinstance(pose, str) else pose
    L = dict(P.get("L") or {})
    for side, c in (P.get("hands") or {}).items(): fingers(L, side, c[:4], thumb=c[4])
    M0, J1, T1 = FIT or (None, J, Tp); M, J2, T2 = rig.stand(J1, T1, P.get("G"), L, P.get("root", (0, 0, 0)), P.get("feet"), arms=P.get("arms"))
    if M0: M = {k: (M[k][0] @ M0[k][0], M[k][0] @ M0[k][1] + M[k][1]) for k in M}
    V = rig.skin(b.V, b.W, M, b.names)
    return T.Body(V, b.F, b.W, b.names, J2), J2, T2, M


OWN = (("LeftSleeve", ("LeftUpperArm", "LeftLowerArm", "LeftHand", "LeftShoulder")), ("RightSleeve", ("RightUpperArm", "RightLowerArm", "RightHand", "RightShoulder")), ("LeftLeg", ("LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "Hips")), ("RightLeg", ("RightUpperLeg", "RightLowerLeg", "RightFoot", "Hips")))


def follow(X, M, k=8, smooth=None, legs=1.0, g=None):
    """Carry points drafted in the rest pose into the pose with the weights of the nearest skin."""
    b = rest()[0]; sh = X.shape; q = X.reshape(-1, 3); d, i = b.t.query(q, k=k); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True)
    W = (b.W[i] * w[..., None]).sum(1)
    for n, pre in OWN if g is not None else ():  # a sleeve listens to its own arm only, a trouser leg to its own leg
        if n in g.panels:
            u = np.nonzero(b.bone(pre) > .55)[0]; j = g.panels[n]["id"].ravel(); d1, i1 = cKDTree(b.V[u]).query(q[j], k=k); w1 = 1 / (d1 + .004) ** 2; w1 /= w1.sum(1, keepdims=True); W[j] = (b.W[u[i1]] * w1[..., None]).sum(1)
    if legs < 1:  # skirts hang from the hips, they do not walk with the legs
        l = [i for i, n in enumerate(b.names) if any(q in n for q in ("UpperLeg", "LowerLeg", "Foot", "Toes"))]; W = W.copy(); m = W[:, l].sum(1); W[:, l] *= legs; W[:, b.names.index("Hips")] += m * (1 - legs)
    if smooth is not None: W = smooth(W)
    return rig.skin(q, W, M, b.names).reshape(sh)


def grid_smooth(g, it=30):
    """Weight smoothing over the garment's own grid, across seams."""
    from scipy.sparse import coo_matrix, diags
    D = g.pack(); F = D["F"]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]] + ([D["sew"]] * 3 if len(D["sew"]) else []))
    n = g.n; A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A = (A + A.T).tocsr(); A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    def f(W):
        for _ in range(it): W = .4 * W + .6 * (A @ W)
        return W
    return f


def blender(script, *a):
    r = subprocess.run([BL, "-b", "--factory-startup", "-noaudio", "-P", os.path.join(HERE, script), "--", *map(str, a)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    if "Traceback" in out or "Error:" in out: print(out[-3000:])
    return out


FINE = {}  # garment name prefix -> cloth settings: after the coarse drape the same garment goes on hanging with four times the quads


skirt = lambda lo, hi, z0=.98: (lambda n, X: lo + (hi - lo) * smoothstep((z0 - X[..., 2]) / .10))
def body_(torso, sleeve, low, z0=.98, cuff=.90, **own):
    """Soft goals of the fine pass: how strongly torso, sleeves and skirt keep the shape of the coarse cloth (the solver uses the fourth power). Sleeves are held at the wrist, or they creep up the arm."""
    def f(n, X):
        if "Sleeve" in n: t = np.linspace(0, 1, X.shape[0])[:, None]; return np.broadcast_to(sleeve + (cuff - sleeve) * smoothstep((t - .80) / .16), X.shape[:2])
        return torso + (own.get(n, low) - torso) * smoothstep((z0 - X[..., 2]) / .10)
    return f


FINEST = {"h_coat_": dict(frames=26, quality=9, bend=.16, hold=body_(.56, .30, .52, 1.09, RightFront=.82)), "h_trousers_": dict(frames=22, quality=7, bend=.012, hold=skirt(.0, .30, .60)), "p_shirt_": dict(frames=24, quality=7, bend=.008, hold=body_(.36, .28, .36)),
          "p_trousers_": dict(frames=22, quality=7, bend=.014, hold=skirt(.0, .30, .60)), "j_coat_": dict(frames=26, quality=9, bend=.050, hold=body_(.40, .30, .50, 1.0))}


def refine(g, hold=lambda n, X: 0.0):
    """The garment on a grid twice as fine: same corners, same seams (with the points in between), same pins. hold(panel, X): how strongly the coarse shape is kept."""
    G = T.Garment(g.name + "_f"); c2f = np.zeros(g.n, int); w = np.zeros(g.n); pan = np.zeros(g.n, int); rc = np.zeros((g.n, 2), int)
    for i, q in g.pin.values(): w[i] = np.maximum(w[i], q)
    for k, (n, p) in enumerate(g.panels.items()):
        nv, nu = p["id"].shape; X, P = (up2(np.asarray(p[q], float)) for q in "XP"); i = np.arange(G.n, G.n + X.shape[0] * X.shape[1]).reshape(X.shape[:2]); G.panels[n] = dict(X=X, P=P, ease=p["ease"], id=i, mask=None); G.n += i.size
        c2f[p["id"]] = i[::2, ::2]; pan[p["id"]] = k; rc[p["id"]] = np.stack(np.mgrid[:nv, :nu], -1); wp = up2(w[p["id"]][..., None], 1)[..., 0]; h = np.broadcast_to(hold(n, X), wp.shape); G.pin[n] = (i.ravel(), np.round(np.maximum(np.clip(wp, 0, 1), h), 2).ravel())
    for s in g.sews:
        a, b = s[:, 0], s[:, 1]; L = [np.stack([c2f[a], c2f[b]], 1)]; o = [np.arange(len(a)) * 2]; near = lambda q: (pan[q[1:]] == pan[q[:-1]]) & (np.abs(rc[q[1:]] - rc[q[:-1]]).sum(1) <= 1); m = near(a) & near(b); L.append(np.stack([(c2f[a[1:]] + c2f[a[:-1]]) // 2, (c2f[b[1:]] + c2f[b[:-1]]) // 2], 1)[m]); o.append(np.arange(len(m))[m] * 2 + 1); G.sews.append(np.concatenate(L)[np.argsort(np.concatenate(o), kind="stable")])  # in order along the seam, so that it can be refined again
    G.ids = {k: None for k in getattr(g, "ids", {})}; return G


def up2(a, order=3):
    """Twice as many rows and columns through the same points."""
    from scipy.ndimage import map_coordinates
    nv, nu, m = a.shape; a = np.concatenate([2 * a[:1] - a[1:2], a, 2 * a[-1:] - a[-2:-1]]); a = np.concatenate([2 * a[:, :1] - a[:, 1:2], a, 2 * a[:, -1:] - a[:, -2:-1]], 1); q = np.meshgrid(np.arange(2 * nv - 1) / 2 + 1, np.arange(2 * nu - 1) / 2 + 1, indexing="ij")
    return np.stack([map_coordinates(a[..., k], q, order=order, mode="nearest") for k in range(m)], -1)


def drape(name, g, M, colliders, legs=1.0, start=None, flat=None, **kw):
    """drape_ and, where FINE asks for it, a second pass with four times the quads. g.fine = (fine garment, its points, the coarse points it started from)."""
    D, V = drape_(name, g, M, colliders, legs, start, flat, **kw); k = next((q for q in FINE if name.startswith(q)), None)
    if k is None or start is not None: return D, V
    c = dict(FINE[k]); G = refine(g, c.pop("hold", lambda n, X: 0.0)); S = np.zeros((G.n, 3))
    for n, p in g.panels.items(): S[G.panels[n]["id"]] = up2(V[p["id"]])
    _D, V2 = drape_(name + "_fine", G, M, [q[:2] for q in colliders], legs, S, G.pack()["R"], **{**kw, **c}); W = V.copy()
    for n, p in g.panels.items(): W[p["id"]] = V2[G.panels[n]["id"][::2, ::2]]
    g.fine = (G, V2, W.copy()); return D, W


def drape_(name, g, M, colliders, legs=1.0, start=None, flat=None, **kw):
    """Simulate a drafted garment in the pose M. Returns the packed garment and the final points."""
    if FIT and flat is None:  # the pattern is cut for the body that wears it
        X1 = follow(g.pack()["X"], FIT[0], smooth=grid_smooth(g), g=g)
        for p in g.panels.values(): p["P"] = T.flatten(X1[p["id"]]) * [p["ease"][0], p["ease"][1]]
    D = g.pack(); X = follow(D["X"], M, smooth=grid_smooth(g), legs=legs, g=g) if M is not None else D["X"]; X = X if start is None else start; D["X"] = X; D["R"] = D["R"] if flat is None else flat
    for i, (V, F, *V0) in enumerate(colliders):
        D[f"C{i}_V"], D[f"C{i}_F"] = V, F
        if V0: D[f"C{i}_V0"] = V0[0]
    if colliders and len(colliders[0]) > 2:  # dress the body at rest, then let it step into the pose
        X0 = np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()]); D["X0"] = X0 if FIT is None else follow(X0, FIT[0], smooth=grid_smooth(g), g=g)
    a, b = os.path.join(FIG, name + "_in.npz"), os.path.join(FIG, name + "_out.npz")
    import hashlib  # the same cloth in the same pose is not simulated twice
    hs = hashlib.md5(repr(sorted(kw.items())).encode())
    for k in sorted(D): hs.update(k.encode()); hs.update(np.round(D[k], 5).tobytes() if D[k].dtype.kind == "f" else np.asarray(D[k]).tobytes())
    tag = os.path.join(FIG, name + "_tag.txt")
    same = lambda: os.path.exists(b) and os.path.exists(tag) and open(tag).read() == hs.hexdigest(); lock = os.path.join(FIG, name + ".lock")
    if same(): return D, np.load(b)["V"]
    while True:  # two scripts that need the same garment at once: the second one waits and takes the result of the first
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except FileExistsError:
            if time.time() - os.path.getmtime(lock) > 600: os.remove(lock); continue
            time.sleep(.5)
    if same(): os.remove(lock); return D, np.load(b)["V"]
    np.savez(a, **D)
    if os.path.exists(tag): os.remove(tag)
    out = blender("drape.py", a, b, *[f"{k}={v}" for k, v in kw.items()])
    print(name, [l for l in out.splitlines() if "DRAPE" in l][-1:], flush=True); open(tag, "w").write(hs.hexdigest()); os.remove(lock)
    return D, np.load(b)["V"]


def finer(g, V, G, k=2):
    """Coarse result V of garment g on the k times finer grid of the same garment G: smooth surface through the same corners."""
    from scipy.ndimage import map_coordinates
    X = np.zeros((G.n, V.shape[1]))
    for n, p in G.panels.items():
        a = V[g.panels[n]["id"]]; nv, nu = p["id"].shape; assert (nv - 1, nu - 1) == ((a.shape[0] - 1) * k, (a.shape[1] - 1) * k), (n, a.shape, p["id"].shape)
        a = np.concatenate([2 * a[:1] - a[1:2], a, 2 * a[-1:] - a[-2:-1]]); a = np.concatenate([2 * a[:, :1] - a[:, 1:2], a, 2 * a[:, -1:] - a[:, -2:-1]], 1); i, j = np.meshgrid(np.arange(nv) / k + 1, np.arange(nu) / k + 1, indexing="ij")
        for c in range(V.shape[1]): X[p["id"], c] = map_coordinates(a[..., c], [i, j], order=3, mode="nearest")
    return X


def outward(D, V, g, J2):
    """Turn the faces of every panel so that they look away from the body (or from the arm, for sleeves)."""
    F = D["F"].copy(); p0 = np.append(D["pstart"], 1 << 40); own = np.searchsorted(p0, F[:, 0], "right") - 1; c = V[F].mean(1); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    for k, name in enumerate(g.panels):
        m = own == k
        if "Sleeve" in name or "Leg" in name: q = V[g.panels[name]["id"]].mean(1); o = c[m] - q[cKDTree(q).query(c[m])[1]]
        else: o = (c[m] - J2["Spine"]) * [1, 1, 0]
        if (n[m] * o).sum() < 0: F[m] = F[m][:, ::-1]
    return F


def despike(D, V, far=.0100, n=60):
    """A point of the cloth that was caught and pulled out of its neighbours goes back among them."""
    from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components
    F, sw, m = np.asarray(D["F"]), np.asarray(D["sew"]), len(V); lab = connected_components(csr_matrix((np.ones(len(sw)), (sw[:, 0], sw[:, 1])), (m, m)), directed=False)[1]; k = lab.max() + 1; cnt = np.bincount(lab, minlength=k)[:, None]; Q = np.stack([np.bincount(lab, V[:, j], k) for j in range(3)], 1) / cnt
    E = lab[np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])]; A = csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (k, k)); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]; hit = np.zeros(k, bool); e_, c_ = np.unique(np.sort(E, 1), axis=0, return_counts=True); rim = np.ones(k, bool); rim[np.unique(E)] = False; rim[np.unique(e_[c_ == 1])] = True
    for i in range(n):
        L = A @ Q / dg - Q; b = (np.linalg.norm(L, axis=1) > far) & ~rim
        if not b.any(): break
        hit |= b; b = (A @ b.astype(float) > 0) | b; Q[b] += .6 * L[b]
    if hit.any(): print("despike: %d points" % hit.sum()); w = hit[lab] | ((A @ hit.astype(float)) > 0)[lab]; V = np.where(w[:, None], Q[lab], V)
    return V


def weld(D, V):
    """One mesh without the sewing: seam points averaged and merged."""
    n = len(V); p = np.arange(n)
    def find(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for a, b in D["sew"]:
        a, b = find(a), find(b)
        if a != b: p[max(a, b)] = min(a, b)
    r = np.array([find(i) for i in range(n)]); used = np.zeros(n, bool); used[D["F"].ravel()] = True
    keep = np.unique(r[used]); m = np.full(n, -1); m[keep] = np.arange(len(keep))
    W = np.zeros((n, 3)); c = np.zeros(n); np.add.at(W, r[used], V[used]); np.add.at(c, r[used], 1)
    return W[keep] / c[keep, None], m[r[D["F"]]]


class Parts(dict):
    def paint(s, name, rgb=None, glow=None, rough=None):
        """Per vertex colour (sRGB 0..1), glow strength and roughness for concept renders."""
        s.__dict__.setdefault("vc", {})[name] = (rgb, glow, rough)

    def inside(s, name, color):
        """Second colour for the inner side of a thick sheet."""
        s.__dict__.setdefault("ins", {})[name] = color

    def put(s, name, V, F, color, thick=0.0, sub=0, rough=.8, metal=0.0, smooth=1):
        s[name] = (np.asarray(V, np.float32), F, color, thick, sub, rough, metal, smooth)

    def save(s, path):
        for n in s: V = s[n][0]; assert np.isfinite(V).all() and np.linalg.norm(V, axis=1).min() > .01, (n, "has points nobody placed")
        o = {"names": np.array(list(s))}
        for k, (V, F, c, t, sub, r, m, sm) in s.items():
            F = list(F) if not isinstance(F, np.ndarray) else F
            if isinstance(F, np.ndarray): o[k + "|F"], o[k + "|S"] = F.reshape(-1), np.full(len(F), F.shape[1])
            else: o[k + "|F"], o[k + "|S"] = np.concatenate([np.asarray(f) for f in F]), np.array([len(f) for f in F])
            c3 = s.__dict__.get("vc", {}).get(k)
            if c3:
                for q, a in zip(("VC", "VE", "VR"), c3):
                    if a is not None: o[k + "|" + q] = np.asarray(a, np.float32)
            if k in s.__dict__.get("mar", {}): o[k + "|VM"] = np.asarray(s.mar[k], np.float32)
            if k in s.__dict__.get("ins", {}): o[k + "|I"] = np.array(s.ins[k])
            o[k + "|V"] = V; o[k + "|P"] = np.array([t, sub, r, m, sm], float); o[k + "|C"] = np.array(c)
        np.savez(path, **o)


def tube(P, r, n=8, closed=False):
    """Round tube along points P with radius r (number or array)."""
    P = np.asarray(P, float); m = len(P); t = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t[0], [0.3, .2, 1.0]); a /= np.linalg.norm(a); A = []
    for q in t:
        a = a - q * (a @ q); a /= np.linalg.norm(a); A.append(a)
    A = np.array(A); B = np.cross(t, A); th = np.linspace(0, 2 * np.pi, n, endpoint=False); r = np.broadcast_to(r, (m,))
    V = (P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * A[:, None] + np.sin(th)[None, :, None] * B[:, None])).reshape(-1, 3)
    F = []
    for k in range(m if closed else m - 1):
        i = np.arange(n); j = (i + 1) % n; k2 = (k + 1) % m; F.append(np.stack([k * n + i, k * n + j, k2 * n + j, k2 * n + i], 1))
    F = np.concatenate(F)
    if not closed: return V, [*F.tolist(), list(range(n))[::-1], list(range((m - 1) * n, m * n))]
    return V, F


def join(L):
    V, F, n = [], [], 0
    for v, f in L:
        V.append(v); F += [[int(i) + n for i in q] for q in f]; n += len(v)
    return np.concatenate(V), F


def chain(P, link=.030, wire=.0032, wide=.62):
    """Oval links along a path; every second link is turned by 90 degrees."""
    P = np.asarray(P, float); L = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); step = link - 2.6 * wire
    n = max(2, int(L[-1] / step)); out = []; prev = np.array([0, 0, 1.0])
    for k in range(n):
        s = (k + .5) * L[-1] / n; c = np.array([np.interp(s, L, P[:, a]) for a in range(3)]); e = np.array([np.interp(min(s + .004, L[-1]), L, P[:, a]) - np.interp(max(s - .004, 0), L, P[:, a]) for a in range(3)]); e /= np.linalg.norm(e)
        a = prev - e * (prev @ e); a /= np.linalg.norm(a); prev = a; b = np.cross(e, a)
        if k % 2: a, b = b, -a
        th = np.linspace(0, 2 * np.pi, 16, endpoint=False); hl, hw = link / 2 - wire, link * wide / 2 - wire
        x = np.clip(np.cos(th) * 1.25, -1, 1) * hl; y = np.sin(th) * hw
        out.append(tube(c + x[:, None] * e + y[:, None] * a, wire, 6, True))
    return join(out)


def box(size, r=.006, n=4):
    """Rounded box centred at the origin."""
    x, y, z = np.asarray(size) / 2; r = min(r, x * .99, y * .99, z * .99); V, F = [], []
    th = np.linspace(0, np.pi / 2, n + 1)
    ring = []
    for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for t in th: a = t + q * np.pi / 2; ring.append((sx * (x - r) + r * np.cos(a), sy * (y - r) + r * np.sin(a), sx * (x - r), sy * (y - r)))
    ring = np.array(ring); m = len(ring); L = []
    for t in th[::-1]: L.append(np.stack([ring[:, 2] + (ring[:, 0] - ring[:, 2]) * np.cos(t), ring[:, 3] + (ring[:, 1] - ring[:, 3]) * np.cos(t), np.full(m, -(z - r) - r * np.sin(t))], 1))
    for t in th: L.append(np.stack([ring[:, 2] + (ring[:, 0] - ring[:, 2]) * np.cos(t), ring[:, 3] + (ring[:, 1] - ring[:, 3]) * np.cos(t), np.full(m, (z - r) + r * np.sin(t))], 1))
    V = np.concatenate(L); i = np.arange(m); j = (i + 1) % m
    for k in range(len(L) - 1): F += np.stack([k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i], 1).tolist()
    F += [list(range(m))[::-1], list(range((len(L) - 1) * m, len(L) * m))]
    return V, F


def place(V, R, t):
    return np.asarray(V) @ np.asarray(R).T + np.asarray(t)
