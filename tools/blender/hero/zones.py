"""python zones.py   -> hero/work/zones/<Zone>_LOD0.npz: everything that can be put on or taken off by itself.

The parts of the texture sheets, sorted by item and by what they are made of. V N F, UV0 (the sheet), UV1 (metres on the cloth, for the weave), mat and mats (<Sheet>_<Kind>),
part and parts (where a triangle comes from). isl and isls: the piece of the layout a point belongs to. weights.py adds W and bones.
"""
import os, sys, fnmatch, numpy as np
WORK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work")); G = os.path.join(WORK, "game"); OUT = os.path.join(WORK, "zones")
BRACES = ("brace*",)
ZONES = dict(
    Body_Head=("Skin", ("head",)), Body_ArmR=("Arm", ("arm", "nib", "tendons", "armstitch")), Body_HandL=("Arm", ("lhand",)),
    Plain_Shirt=("Plain", ("pshirt", "scollar", "lcuff", "lcuffb", "sbuttons", "rsleeve", "garter") + BRACES), Plain_Waist=("Plain", ("ptrousers", "waistband", "bandend")), Plain_Hips=("Plain", ("ptrousers",)), Plain_Trousers=("Plain", ("ptrousers", "turnup*")), Plain_Shoes=("Plain", ("*Boot", "*Sole?", "*Sock", "*Laces")),
    Bound_Coat=("Coat", ("*",)), Bound_Covers=("Book", ("board?", "shoeL", "shoepinL", "calfR", "turn?", "stumps", "spine", "stubs")), Bound_Under=("Kit", ("waistcoat", "wbuttons", "shirt", "scollar", "lcuff", "lcuffb", "sbuttons", "rsleeve", "garter", "trousers")),
    Bound_Glove=("Kit", ("glove", "glovebutton")), Bound_Boots=("Kit", ("*Boot", "*Sole?", "*Laces", "trousers")), Bound_Belt=("Kit", ("belt", "belttail", "buckle", "prongs", "keeper", "chainring", "deeloop?", "cross", "crossend?", "dees", "studs")),
    Bound_Folio=("Book", ("pages", "leaf", "slips", "wrap", "whipping", "frog", "frogrivets", "frogstrap", "cuffbuttons", "bookchain", "swag")),
    Tweed_Jacket=("Tweed", ("jacket", "jlapel*", "jcollar", "jbutton*", "jpocket*", "jflap*", "jbreast", "pen", "penclip", "jelbow", "jlining", "jthreads", "jtuck*", "jturn", "jseam", "tie", "tieloop*", "tieknot")),
    Tweed_Under=("Tweed", ("jshirt", "scollar", "rsleeve", "lcuff", "lcuffb", "sbuttons")), Tweed_Oxfords=("Tweed", ("*Oxford", "*Ox*", "*Sock")), Tweed_Satchel=("Tweed", ("sat*",)))
LOOKS = dict(a=("Body_Head", "Body_ArmR", "Bound_Coat", "Bound_Covers", "Bound_Under", "Bound_Glove", "Bound_Boots", "Bound_Belt", "Bound_Folio"), under=("Body_Head", "Body_ArmR", "Body_HandL", "Plain_Shirt", "Plain_Waist", "Plain_Hips", "Plain_Trousers", "Plain_Shoes"),
             tweed=("Body_Head", "Body_ArmR", "Body_HandL", "Tweed_Jacket", "Tweed_Under", "Plain_Hips", "Plain_Trousers", "Tweed_Oxfords", "Tweed_Satchel"))
# Trousers come in three pieces, so that coat, jacket, boots and shoes go together in every mix: the waist (hidden by coat and jacket), the hips (the coat brings its own; they show when a knee comes up and lifts the cloth) and the legs (another pair when they are tucked into the boots).
# part, height of the cut, side that stays, from which height and how far it lies inside its neighbour; every piece reaches a finger's breadth under the next one
CUTS = dict(Plain_Waist=(("ptrousers", 1.100, 1),), Plain_Hips=(("ptrousers", .920, 1), ("ptrousers", 1.114, -1, 1.084, .0002)), Plain_Trousers=(("ptrousers", .935, -1, .905, .0002),), Bound_Boots=(("trousers", .998, -1, .925, .0015),), Bound_Under=(("trousers", .920, 1),))
# what a part is made of, first match counts
KIND = dict(
    Skin=(("Skin", ("*",)),), Arm=(("Skin", ("lhand",)), ("Hue", ("tendons",)), ("Vellum", ("*",))),
    Coat=(("Calf", ("bands",)), ("Metal", ("buttons", "flapb*", "epb*", "lacing", "whip", "bthreads")), ("Wool", ("*",))),
    Kit=(("Metal", ("buckle", "prongs", "chainring", "dees", "studs", "wbuttons", "lcuffb", "sbuttons", "garter", "glovebutton", "*Laces")), ("Wool", ("waistcoat",)), ("Twill", ("trousers",)), ("Linen", ("shirt", "scollar", "lcuff", "rsleeve")), ("Suede", ("glove",)), ("Leather", ("*",))),
    Book=(("Metal", ("shoe*", "frogrivets", "cuffbuttons", "bookchain", "swag", "stumps", "whipping")), ("Paper", ("stubs", "pages", "slips", "leaf")), ("Wool", ("wrap",)), ("Leather", ("frog", "frogstrap")), ("Calf", ("*",))),
    Plain=(("Metal", ("bracebutton*", "lcuffb", "sbuttons", "garter", "*Laces")), ("Linen", ("pshirt", "scollar", "lcuff", "rsleeve")), ("Twill", ("ptrousers", "turnup*", "waistband", "bandend")), ("Leather", ("*Boot", "*Sole?", "bracetab*")), ("Knit", ("*",))),
    Tweed=(("Metal", ("jbutton*", "pen", "penclip", "jthreads", "jtuckst", "lcuffb", "sbuttons", "satbuckle*", "satrings", "*OxLaces")), ("Tweed", ("jacket", "jlapel*", "jcollar", "jpocket*", "jflap*", "jbreast", "jtuck", "jseam")), ("Lining", ("jlining", "jturn")), ("Linen", ("jshirt", "scollar", "rsleeve", "lcuff")), ("Knit", ("tie*", "*Sock")), ("Canvas", ("satchel",)), ("Leather", ("*",))))
hit = lambda n, pats: any(fnmatch.fnmatchcase(n, p) for p in pats)
kind = lambda sheet, part: next(k for k, p in KIND[sheet] if hit(part, p))
_S = {}


def sheet(name):
    if name not in _S: D = np.load(os.path.join(G, "sheet_%s.npz" % name)); _S[name] = {k: D[k] for k in ("LT", "LV", "LN", "LI", "LF", "LP", "LW", "names", "cell", "dens", "isl")}
    return _S[name]


CHAIN = 1.05  # metres of chain between belt and book; what does not hang out at rest lies folded inside her chest and runs out when she swings the book


def rope(V):
    """Middle line of a hanging chain, from the belt to the book."""
    a = V[V[:, 2].argmax()]; o = np.argsort(((V - a) ** 2).sum(1)); P = [V[o[:60]].mean(0)]; left = np.ones(len(V), bool)
    for _ in range(200):  # walk along it
        d = np.linalg.norm(V - P[-1], axis=1); left &= d > .012; m = left & (d < .034)
        if not m.any(): break
        P.append(V[m].mean(0))
    return np.array(P), .006


def park(ring, d):
    """Place of the chain d metres behind the ring: into the waist, up the chest and down again."""
    Q = np.array([ring, [.055, -.070, ring[2] + .010], [.055, -.045, 1.44], [.015, -.045, 1.44], [.015, -.045, .96]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; return np.stack([np.interp(d, L, Q[:, k]) for k in range(3)], -1)


def lean(D, w):
    """Five links of the lighter chain round the book: they serve for the part that only shows for an instant."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    V, F = D["V"].astype(float), D["F"]; f = np.nonzero(np.array([str(p) == "bookchain" for p in D["parts"]])[D["part"]])[0]; e = np.concatenate([F[f][:, :2], F[f][:, 1:]]); g = connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), (w.max() + 1,) * 2), False)[1][w]; own = np.unique(F[f]); out = []
    for q in np.unique(g[own])[:5]: u = own[g[own] == q]; x = V[u].mean(0); _a, ev = np.linalg.eigh(np.cov((V[u] - x).T)); out.append((0, u, x, np.stack([ev[:, 2], ev[:, 1], np.cross(ev[:, 2], ev[:, 1])], 1)))
    return out


def payout(D):
    """The links that lie in the chest: copies of those that hang out, turned by a quarter from one to the next like them."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    un = lambda v: v / np.linalg.norm(v); V, F = D["V"].astype(float), D["F"]; f = np.nonzero(np.array([str(p) == "swag" for p in D["parts"]])[D["part"]])[0]; w = D["weld"]; e = np.concatenate([F[f][:, :2], F[f][:, 1:]]); g = connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), (w.max() + 1,) * 2), False)[1][w]; own = np.unique(F[f]); c = rope(V[own])[0]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; links = []
    for q in np.unique(g[own]):
        u = own[g[own] == q]; x = V[u].mean(0); s = L[int(np.linalg.norm(c - x, axis=1).argmin())]; _a, ev = np.linalg.eigh(np.cov((V[u] - x).T)); links.append((s, u, x, np.stack([ev[:, 2], ev[:, 1], np.cross(ev[:, 2], ev[:, 1])], 1)))
    links.sort(key=lambda q: q[0]); m = len(links); spare = [q for q in lean(D, w) if len(q[1])] or links; js = int(np.nonzero(np.array([str(p) == "swag" for p in D["parts"]]))[0][0]); s = np.array([(V[u] - V[links[0][1]].mean(0)).mean(0) for _s, u, _x, _e in links]); pitch = np.median(np.linalg.norm(np.diff(s, axis=0), axis=1)); add = {k: [D[k]] for k in ("V", "N", "UV0", "UV1", "weld", "isl")}; Fs, Ms, Ps = [F], [D["mat"]], [D["part"]]; n, wn = len(V), int(w.max()) + 1; k = 0; d = pitch * .5
    while d < CHAIN - L[-1]:
        _s, u, x, E = spare[k % len(spare)]; t = un(park(c[0], d + .004) - park(c[0], d - .004)); r = un(np.cross(t, [.3, 1, .2])); r = r if k % 2 else np.cross(t, r); T = np.stack([t, r, np.cross(t, r)], 1) @ E.T; at = np.full(len(V), -1); at[u] = np.arange(len(u)); q = np.nonzero(at[F[:, 0]] >= 0)[0]
        for a, v in (("V", (V[u] - x) @ T.T + park(c[0], d)), ("N", D["N"][u] @ T.T), ("UV0", D["UV0"][u]), ("UV1", D["UV1"][u]), ("weld", np.unique(w[u], return_inverse=True)[1] + wn), ("isl", D["isl"][u])): add[a].append(v)
        Fs.append(at[F[q]] + n); Ms.append(D["mat"][q]); Ps.append(np.full(len(q), js, D["part"].dtype)); n += len(u); wn += len(u); d += pitch; k += 1
    D.update({a: np.concatenate(v).astype(D[a].dtype) for a, v in add.items()}); F, M, P = (np.concatenate(v) for v in (Fs, Ms, Ps)); o = np.argsort(M, kind="stable"); D.update(F=F[o].astype(np.int32), mat=M[o].astype(np.int32), part=P[o].astype(np.int32)); print("chain: %d links hang out, %d lie behind the ring, %.0f mm apart" % (m, k, 1e3 * pitch)); return D


def inset(D, d=.0055, over=.030):
    """The lining stays a finger's breadth of air behind the cloth, except along the hems: two layers three millimetres apart come through one another as soon as the skirt bends."""
    from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix
    inn = np.array([str(q).endswith(":in") for q in D["isls"]])[D["isl"]]; F = D["F"][inn[D["F"]].all(1)]
    if not len(F): return D
    V = D["V"].astype(float); u = np.unique(F); k = np.unique(np.round(V[u] * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); w = np.full(len(V), -1); w[u] = k; m = k.max() + 1; E = np.sort(np.concatenate([w[F[:, [0, 1]]], w[F[:, [1, 2]]], w[F[:, [2, 0]]]]), 1); E, c = np.unique(E, axis=0, return_counts=True); P = np.zeros((m, 3)); P[k] = V[u]; N = np.zeros((m, 3)); np.add.at(N, k, D["N"][u])
    A = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)).tocsr(); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for _ in range(3): N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); N = .5 * N + .5 * (A @ N) / dg
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); rim = np.unique(E[c == 1]); a, b = P[E[c == 1][:, 0]], P[E[c == 1][:, 1]]; R = np.concatenate([a * (1 - t) + b * t for t in np.linspace(0, 1, 9)]); q = np.clip(cKDTree(R).query(P)[0] / over, 0, 1); q = q * q * (3 - 2 * q); q[rim] = 0; V[u] += (N * (d * q)[:, None])[k]; D["V"] = V.astype(D["V"].dtype); print("lining: %d points stand up to %.1f mm further in" % (len(u), 1e3 * d * q.max())); return D


def cut(D, part, z, side, z0=0.0, amt=0.0):
    """What lies above (side 1) or below (-1) the height z of one part; faces on the line are divided."""
    V, F = D["V"].astype(float), D["F"]; own = np.array([str(p) == part for p in D["parts"]])[D["part"]]; s = side * (V[:, 2] - z); keep = np.nonzero(~own | (s[F] >= 0).all(1))[0]; mix = np.nonzero(own & (s[F] >= 0).any(1) & (s[F] < 0).any(1))[0]; new, pts, tri, src = {}, [], [], []; w = D["weld"]; wn = {}
    def mid(i, j):
        if (i, j) not in new: new[i, j] = new[j, i] = len(V) + len(pts); pts.append((i, j, s[i] / (s[i] - s[j])))
        return new[i, j]
    for f in mix:
        a = F[f]; q = []
        for k in range(3):
            i, j = int(a[k]), int(a[(k + 1) % 3])
            if s[i] >= 0: q.append(i)
            if (s[i] >= 0) != (s[j] >= 0): q.append(mid(i, j))
        for k in range(1, len(q) - 1): tri.append((q[0], q[k], q[k + 1])); src.append(f)
    if pts:
        i, j, t = (np.array(q) for q in zip(*pts)); i, j = i.astype(int), j.astype(int); t = t[:, None]
        for k in ("V", "N", "UV0", "UV1"): x = D[k][i] * (1 - t) + D[k][j] * t; x = x / np.linalg.norm(x, axis=1, keepdims=True) if k == "N" else x; D[k] = np.concatenate([D[k], x.astype(D[k].dtype)])
        e = np.sort(np.stack([w[i], w[j]], 1), 1); D["weld"] = np.r_[w, w.max() + 1 + np.unique(e, axis=0, return_inverse=True)[1].ravel()].astype(w.dtype); D["isl"] = np.r_[D["isl"], D["isl"][i]].astype(D["isl"].dtype)
    F = np.concatenate([F[keep], np.array(tri, F.dtype).reshape(-1, 3)]); g = np.r_[keep, np.array(src, int)]; o = np.argsort(D["mat"][g], kind="stable"); F, g = F[o], g[o]; u, inv = np.unique(F, return_inverse=True); D.update(F=inv.reshape(-1, 3).astype(np.int32), mat=D["mat"][g], part=D["part"][g])
    for k in ("V", "N", "UV0", "UV1", "isl"): D[k] = D[k][u]
    D["weld"] = np.unique(D["weld"][u], return_inverse=True)[1].ravel().astype(np.int32)
    if side < 0: own = np.zeros(len(u), bool); own[np.unique(D["F"][np.array([str(p) == part for p in D["parts"]])[D["part"]]])] = True; q = np.clip((D["V"][:, 2] - z0) / .020, 0, 1) * own; D["V"] = (D["V"] - D["N"] * (amt * q * q * (3 - 2 * q))[:, None]).astype(np.float32)  # what goes on under the coat lies a little inside the seat of the plain trousers
    return D


def hidden(D):
    """Leaves out the skin that lies deep under every shirt: nobody ever sees it, and with raised arms it would come through the cloth."""
    from scipy.spatial import cKDTree
    c = D["V"][D["F"]].mean(1); far = np.zeros(len(c))
    for s in ("Plain", "Kit", "Tweed"): S = sheet(s); k = [str(n) for n in S["names"]].index("scollar"); far = np.maximum(far, cKDTree(S["LV"][np.unique(S["LF"][S["LP"][S["LF"][:, 0]] == k])]).query(c)[0])
    m = (c[:, 2] > 1.565) | (far < .045) | ((np.abs(c[:, 0]) < .080) & (c[:, 1] < -.03) & (c[:, 2] > 1.34)); u, inv = np.unique(D["F"][m], return_inverse=True)
    return {**D, "F": inv.reshape(-1, 3).astype(np.int32), **{k: D[k][m] for k in ("mat", "part")}, **{k: D[k][u] for k in ("V", "N", "UV0", "UV1", "isl")}, "weld": np.unique(D["weld"][u], return_inverse=True)[1].astype(np.int32)}


TOPS = dict(Bound_Coat=("coat", ("lapelLeft", "lapelRight", "turnback", "cuff", "flap", "epaulette")), Tweed_Jacket=("jacket", ("jlapelLeft", "jlapelRight", "jcollar", "jflap", "jpocket", "jturn", "jelbow", "jbreast")))


def bury(D, low, tops, edge=.014, reach=.025):
    """The cloth right under a lapel, a flap, a turned corner is left out: nobody sees it, and where a bent coat folds sharply it would come through what lies on it. The lighter versions still start from all faces (F0), their coarser flaps would show the gap."""
    from scipy.spatial import cKDTree
    names = [str(q) for q in D["parts"]]; inn = np.array([str(q).endswith(":in") for q in D["isls"]])[D["isl"]]; V, F, P = D["V"].astype(float), D["F"], D["part"]; out = ~inn[F].any(1); lo = np.nonzero(out & (P == names.index(low)))[0]; go = np.zeros(len(F), bool)
    for t in tops:
        for k in [i for i, q in enumerate(names) if q.startswith(t)]:
            j = np.nonzero(out & (P == k))[0]
            if len(j) < 8: continue
            T = V[F[j]]; W = D["weld"][F[j]]; E = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1); X = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _u, inv, c = np.unique(E, axis=0, return_inverse=True, return_counts=True); X = X[c[inv.ravel()] == 1]
            if not len(X): continue
            rim = cKDTree(np.concatenate([X[:, 0] * (1 - s) + X[:, 1] * s for s in np.linspace(0, 1, 7)])); ca = lo[cKDTree(T.mean(1)).query(V[F[lo]].mean(1))[0] < .10]
            if not len(ca): continue
            A = V[F[ca]]; n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); B = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]]); Q = np.einsum("bk,fkc->fbc", B, A).reshape(-1, 3); d = np.repeat(n, len(B), 0); ok = np.zeros(len(Q), bool); e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
            for a in range(0, len(Q), 2000):
                q, w = Q[a:a + 2000], d[a:a + 2000]; h = np.cross(w[:, None], e2[None]); det = (e1[None] * h).sum(2); det = np.where(np.abs(det) < 1e-14, np.nan, det); s = q[:, None] - T[None, :, 0]; u = (s * h).sum(2) / det; g = np.cross(s, e1[None]); v = (w[:, None] * g).sum(2) / det; r = (e2[None] * g).sum(2) / det
                with np.errstate(invalid="ignore"): hit = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6) & (r > -.003) & (r < reach)
                i = hit.argmax(1); on = hit.any(1); x = q + w * np.where(on, r[np.arange(len(q)), i], 0)[:, None]; ok[a:a + 2000] = on & (rim.query(x)[0] > edge)
            go[ca[ok.reshape(-1, len(B)).all(1)]] = True
    D.update(F0=F, mat0=D["mat"], part0=P, F=F[~go], mat=D["mat"][~go], part=P[~go]); print("buried: %d faces of %s under its flaps and lapels" % (go.sum(), low)); return D


def zone(name):
    """One zone as arrays; its points are split wherever the layout or the normal breaks."""
    sh, pats = ZONES[name]; S = sheet(sh); names = [str(n) for n in S["names"]]; on = np.array([hit(n, pats) for n in names]); P = S["LP"][S["LF"][:, 0]]; f = np.nonzero(on[P])[0]; F = S["LF"][f]; u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3)
    kinds = [kind(sh, n) for n in names]; mats = sorted({kinds[p] for p in np.unique(P[f])}); mat = np.array([mats.index(kinds[p]) for p in P[f]], np.int32); o = np.argsort(mat, kind="stable")
    D = dict(V=S["LV"][u], N=S["LN"][u], F=F[o].astype(np.int32), UV0=S["LT"][u], UV1=(S["LT"][u] * float(S["cell"]) * 512 / S["dens"][S["LI"][u]][:, None]).astype(np.float32), weld=np.unique(S["LW"][u], return_inverse=True)[1].astype(np.int32), mat=mat[o], mats=np.array(["%s_%s" % (sh, m) for m in mats]), part=P[f][o].astype(np.int32), parts=np.array(names), isl=S["LI"][u].astype(np.int32), isls=S["isl"]); D = hidden(D) if name == "Body_Head" else inset(D) if name == "Bound_Coat" else D
    for c in CUTS.get(name, ()): D = cut(D, *c)
    D = bury(D, *TOPS[name]) if name in TOPS else D; return payout(D) if name == "Bound_Folio" else D


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); n = {}
    for z in sys.argv[1:] or ZONES: q = zone(z); n[z] = len(q["F"]); np.savez(os.path.join(OUT, z + "_LOD0.npz"), **q); print("%-15s %6d triangles %6d points  %s" % (z, n[z], len(q["V"]), " ".join(q["mats"])))
    for k, L in LOOKS.items(): print(k, sum(n.get(z, 0) for z in L), "triangles without hair and eyes")
    for s in {ZONES[z][0] for z in n}:  # nothing may be forgotten, nothing may be worn twice
        c = {str(p): sum(hit(str(p), ZONES[z][1]) for z in ZONES if ZONES[z][0] == s) for p in sheet(s)["names"]}; bad = {p: q for p, q in c.items() if q != dict(ptrousers=3, trousers=2).get(p, 1)}; print(s, "every part in one zone" if not bad else "WRONG %s" % bad)
