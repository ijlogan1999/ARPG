"""python zones.py   -> hero/work/zones/<Zone>_LOD0.npz: everything that can be put on or taken off by itself.

The parts of the texture sheets, sorted by item and by what they are made of. V N F, UV0 (the sheet), UV1 (metres on the cloth, for the weave), mat and mats (<Sheet>_<Kind>),
part and parts (where a triangle comes from). isl and isls: the piece of the layout a point belongs to. weights.py adds W and bones.
"""
import os, sys, time, fnmatch, numpy as np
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
CUTS = dict(Plain_Waist=(("ptrousers", 1.100, 1),), Plain_Hips=(("ptrousers", .920, 1), ("ptrousers", 1.114, -1, 1.100, .00003)), Plain_Trousers=(("ptrousers", .935, -1, .920, .00003),), Bound_Boots=(("trousers", .998, -1, .925, .0015),), Bound_Under=(("trousers", .920, 1),))
# what a part is made of, first match counts
KIND = dict(
    Skin=(("Skin", ("*",)),), Arm=(("Skin", ("lhand",)), ("Vellum", ("*",))),
    Coat=(("Calf", ("bands",)), ("Metal", ("buttons", "flapb*", "epb*", "lacing", "whip", "bthreads")), ("Wool", ("*",))),
    Kit=(("Metal", ("buckle", "prongs", "chainring", "dees", "studs", "wbuttons", "lcuffb", "sbuttons", "garter", "glovebutton", "*Laces")), ("Twill", ("trousers", "waistcoat")), ("Linen", ("shirt", "scollar", "lcuff", "rsleeve")), ("Suede", ("glove",)), ("Strap", ("belt", "belttail", "keeper", "cross*", "deeloop*")), ("Leather", ("*",))),
    Book=(("Metal", ("shoe*", "frogrivets", "cuffbuttons", "bookchain", "swag", "stumps", "whipping")), ("Paper", ("stubs", "pages", "slips", "leaf")), ("Wool", ("wrap",)), ("Strap", ("frog", "frogstrap")), ("Calf", ("*",))),
    Plain=(("Metal", ("bracebutton*", "lcuffb", "sbuttons", "garter", "*Laces")), ("Linen", ("pshirt", "scollar", "lcuff", "rsleeve")), ("Twill", ("ptrousers", "turnup*", "waistband", "bandend")), ("Leather", ("*Boot", "*Sole?", "bracetab*")), ("Knit", ("*",))),
    Tweed=(("Metal", ("jbutton*", "pen", "penclip", "jthreads", "jtuckst", "lcuffb", "sbuttons", "satbuckle*", "satrings", "*OxLaces")), ("Tweed", ("jacket", "jlapel*", "jcollar", "jpocket*", "jflap*", "jbreast", "jtuck", "jseam", "jturn")), ("Lining", ("jlining",)), ("Linen", ("jshirt", "scollar", "rsleeve", "lcuff")), ("Knit", ("tie*", "*Sock")), ("Canvas", ("satchel",)), ("Strap", ("satstrap*", "satband", "sattab*")), ("Leather", ("*",))))
hit = lambda n, pats: any(fnmatch.fnmatchcase(n, p) for p in pats)
kind = lambda sheet, part: next(k for k, p in KIND[sheet] if hit(part, p))
_S = {}


def sheet(name):
    if name not in _S: D = np.load(os.path.join(G, "sheet_%s.npz" % name)); _S[name] = {k: D[k] for k in ("LT", "LV", "LN", "LI", "LF", "LP", "LW", "LX", "names", "cell", "dens", "isl")}
    return _S[name]


CHAIN = 1.05  # metres of chain between belt and book; what does not hang out at rest lies folded inside her chest and runs out when she swings the book


def rope(V):
    """Middle line of a hanging chain, from the belt to the book."""
    a = V[V[:, 2].argmax()]; o = np.argsort(((V - a) ** 2).sum(1)); P = [V[o[:60]].mean(0)]; left = np.ones(len(V), bool)
    for _ in range(200):  # walk along it
        d = np.linalg.norm(V - P[-1], axis=1); left &= d > .012; m = left & (d < .034)
        if not m.any() or (len(P) > 2 and (V[m].mean(0) - P[-1]) @ (P[-1] - P[-2]) <= 0): break  # the end: what is left there are the sides of links it has passed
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


def afloat(D, high=.0036):
    """A link of the chain round the book that has sunk into the cloth is lifted until it lies on it. It may be pressed in to half its width, not vanish."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
    V, F, w = D["V"].astype(float), D["F"], D["weld"]; P = np.array([str(p) for p in D["parts"]])[D["part"]]; f = P == "bookchain"; e = np.concatenate([F[f][:, :2], F[f][:, 1:]]); g = connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), (w.max() + 1,) * 2), False)[1][w]; own = np.unique(F[f])
    q = F[P == "wrap"]; n = np.cross(V[q[:, 1]] - V[q[:, 0]], V[q[:, 2]] - V[q[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; r = np.random.default_rng(0); S = np.concatenate([np.einsum("ij,ijk->ik", r.dirichlet((1, 1, 1), len(q)), V[q]) for _ in range(12)]); S_n = np.tile(n, (12, 1)); T = cKDTree(S); k = 0
    for c in np.unique(g[own]):
        u = own[g[own] == c]; d, i = T.query(V[u])
        if d.min() > .004: continue
        m = np.median(S_n[i], 0); m /= np.linalg.norm(m); top = ((V[u] - S[i]) * S_n[i]).sum(1).max()
        if top < high: V[u] += m * (high - top); k += 1
    print("chain round the book: %d links lifted out of the cloth" % k); D["V"] = V.astype(D["V"].dtype); return D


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


def thin(D, part="trousers", d=.005):
    """Where the book presses the coat against her thigh there is no air left between the two: the trouser leg gives way there by half a centimetre. The coat always covers it."""
    on = np.zeros(len(D["V"]), bool); on[np.unique(D["F"][[str(D["parts"][p]) == part for p in D["part"]]])] = True; x, y, z = D["V"].astype(float).T; s = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
    g = on * s(.105, .130, x) * s(-.085, -.050, y) * s(.075, .040, y) * s(.72, .79, z) * s(1.03, .98, z); D["V"] = (D["V"] - D["N"] * (d * g)[:, None]).astype(D["V"].dtype); print("thinner: %d points" % (g > .01).sum()); return D


def unfold(D, part="trousers", at=(0.0, -.085, .937), r=(.034, .060, .052), turns=3, back=.5):
    """The draped trousers have a pinched fold at the fork, turned over on itself: from the front one looks through it. The cloth there is smoothed a little and gets a back side, so that it is a crease and not a hole."""
    V, w = D["V"].astype(float), D["weld"]; F = D["F"][D["part"] == [str(p) for p in D["parts"]].index(part)]; m = w.max() + 1; one = np.zeros(m, int); one[w] = np.arange(len(w)); X = V[one]; e = np.unique(np.sort(np.concatenate([w[F[:, [0, 1]]], w[F[:, [1, 2]]], w[F[:, [2, 0]]]]), 1), axis=0); deg = np.maximum(np.bincount(e.ravel(), minlength=m), 1)[:, None]
    k = np.clip(1.6 * (1 - np.linalg.norm((X - at) / r, axis=1)), 0, 1)[:, None]; k *= np.isin(np.arange(m), w[F]) [:, None]
    def normals(X): a = np.cross(X[w[F[:, 1]]] - X[w[F[:, 0]]], X[w[F[:, 2]]] - X[w[F[:, 0]]]); q = np.zeros((m, 3)); [np.add.at(q, w[F[:, i]], a) for i in range(3)]; return q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)
    for i in range(2 * turns): q = np.zeros((m, 3)); np.add.at(q, e[:, 0], X[e[:, 1]]); np.add.at(q, e[:, 1], X[e[:, 0]]); X = X + (.6, -back)[i % 2] * k * (q / deg - X)  # one step smooths, the other gives the volume back
    N = normals(X); on = (k[:, 0] > 0)[w]; s = np.sign((N[w][on] * D["N"][on]).sum(1).mean()); h = k[w][on]; n = D["N"][on] * (1 - h) + s * N[w][on] * h; D["V"] = D["V"].copy(); D["N"] = D["N"].copy(); D["V"][on] = X[w][on]; D["N"][on] = n / np.linalg.norm(n, axis=1, keepdims=True)
    f = np.nonzero((D["part"] == [str(p) for p in D["parts"]].index(part)) & (np.linalg.norm((D["V"][D["F"]].mean(1) - at) / r, axis=1) < 1.25))[0]; G = D["F"][f]; u, inv = np.unique(G, return_inverse=True); c = len(D["V"]); G = c + inv.reshape(-1, 3)[:, ::-1]
    for q in [q for q in D if q != "weld" and D[q].ndim and len(D[q]) == c]: D[q] = np.concatenate([D[q], -D[q][u] if q == "N" else D[q][u]])
    D["weld"] = np.r_[D["weld"], m + np.unique(w[u], return_inverse=True)[1].ravel()].astype(D["weld"].dtype); F = np.concatenate([D["F"], G.astype(D["F"].dtype)]); g = np.r_[np.arange(len(D["F"])), f]; o = np.argsort(D["mat"][g], kind="stable"); D.update(F=F[o], mat=D["mat"][g][o], part=D["part"][g][o]); return D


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


def rolled(D, isl="turnback:in", d=.022):
    """Inside the roll of a turned-back front edge the cloth needs no inner side: nobody can look in, and in a wide stride it would stand out past the edge as a black line."""
    k = [str(n) for n in D["isls"]].index(isl); on = D["isl"][D["F"][:, 0]] == k; x = D["UV1"][:, 0] - D["UV1"][D["isl"] == k, 0].max(); m = ~(on & (x[D["F"]].max(1) > -d)); u, inv = np.unique(D["F"][m], return_inverse=True); print("inside the rolled edge: %d faces left out" % (~m).sum())
    return {**D, "F": inv.reshape(-1, 3).astype(np.int32), **{k: D[k][m] for k in ("mat", "part")}, **{k: D[k][u] for k in ("V", "N", "UV0", "UV1", "isl")}, "weld": np.unique(D["weld"][u], return_inverse=True)[1].astype(np.int32)}


TOPS = dict(Bound_Coat=("coat", ("lapelLeft", "lapelRight", "turnback", "cuff", "flap", "epaulette")), Tweed_Jacket=("jacket", ("jlapelLeft", "jlapelRight", "jcollar", "jflap", "jpocket", "jturn", "jelbow", "jbreast")))


def slimmer(D, isl="lapelLeft", share=.66):
    """The left lapel ends on the chest. At its full width its corner stood on the edge of the shoulder, and coat and sleeve read as a vest over a separate arm. Every point moves within the lapel's own surface toward the fold, at the top along the seam of the collar."""
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    from scipy.spatial import cKDTree
    names = np.array([str(q) for q in D["isls"]])[D["isl"]]; m, inn = np.nonzero(names == isl)[0], np.nonzero(names == isl + ":in")[0]; U, V = D["UV1"][m].astype(float), D["V"].astype(float); u, v = U.T; X = V[m]; u0 = np.interp(v, (1.08, 1.17, 1.26, 1.34, 1.42, 1.60), (1.42, 1.428, 1.45, 1.44, 1.415, 1.41)); st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    n = u0 + (u - u0) * (1 - (1 - share) * st(1.25, 1.41, v)); n = np.where(u > u0, n, u); seam = 1.461 + .73 * (u - 1.41); w = np.clip((v - 1.38) / np.maximum(seam - 1.38, 1e-4), 0, 1); q = np.column_stack([n, v - .73 * (u - n) * w])
    a = LinearNDInterpolator(U, X)(q); b = NearestNDInterpolator(U, X)(q); d = np.where(np.isfinite(a), a, b) - X; i = cKDTree(X).query(V[inn])[1]; V[m] += d; V[inn] += d[i]; D["V"] = V.astype(D["V"].dtype); U1 = D["UV1"].copy(); U1[m] = q; D["UV1"] = U1; print("left lapel: corner moved %.0f mm, %d points outside its pattern" % (1e3 * np.linalg.norm(d, axis=1).max(), (~np.isfinite(a[:, 0])).sum())); return D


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


def tuck(D, low, top, gap, above):
    """Pushes the part `low` in where it would show through the part `top` that lies on it: every spot of it stays `gap` below the outer side of `top`, as far as that lies higher than `above`."""
    from scipy.spatial import cKDTree  # not at the top: Blender reads this file too, and has no scipy
    P = [str(p) for p in D["parts"]]; V = D["V"].astype(float); fl, ft = (D["F"][D["part"] == P.index(k)] for k in (low, top)); r = np.random.default_rng(7); c = V[np.unique(fl)].mean(0); n = np.cross(V[ft[:, 1]] - V[ft[:, 0]], V[ft[:, 2]] - V[ft[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; ft, n = ft[(n * (V[ft].mean(1) - c)).sum(1) > 0], n[(n * (V[ft].mean(1) - c)).sum(1) > 0]
    k = (V[ft][:, :, 2] > above).all(1); ft, n = ft[k], n[k]; w = r.dirichlet([1, 1, 1], (len(ft), 14)); S = np.einsum("fkj,fjx->fkx", w, V[ft]).reshape(-1, 3); N = np.repeat(n, 14, 0); t = cKDTree(S); q = np.concatenate([np.eye(3)[None].repeat(len(fl), 0), r.dirichlet([1, 1, 1], (len(fl), 60))], 1); weld = D["weld"]; most = 0.0
    for _ in range(12):
        X = np.einsum("fkj,fjx->fkx", q, V[fl]); d, i = t.query(X.reshape(-1, 3), distance_upper_bound=.016); on = np.isfinite(d); i = np.where(on, i, 0); e = X.reshape(-1, 3) - S[i]; h = (e * N[i]).sum(1); side = np.linalg.norm(e - N[i] * h[:, None], axis=1); too = np.where(on & (side < .0035), np.maximum(h + gap, 0), 0).reshape(X.shape[:2]); most = max(most, too.max())
        if too.max() < .0002: break
        k = too.argmax(1); f = np.arange(len(fl)); push = -N[i].reshape(*X.shape)[f, k] * too[f, k][:, None]; g = q[f, k]; mv, ct = np.zeros((weld.max() + 1, 3)), np.zeros(weld.max() + 1); s = g / np.maximum((g * g).sum(1), .34)[:, None]
        for j in range(3): np.add.at(mv, weld[fl[:, j]], push * s[:, j:j + 1] * (too[f, k] > 0)[:, None]); np.add.at(ct, weld[fl[:, j]], (too[f, k] > 0) * 1.0)
        u = np.unique(fl); V[u] += (mv / np.maximum(ct, 1)[:, None])[weld[u]]
    print("%s stood up to %.1f mm above the inner side of %s, now %.1f" % (low, most * 1000, top, too.max() * 1000), flush=True); D["V"] = V.astype(D["V"].dtype); return D


def core(D, sides=12, t=(.24, .33, .42, .50, .58, .66, .75, .86)):
    """The changed arm is hollow. A dark wall lies inside, seen only from within, so that no hole lets the light of the other side through. Its colour is a dark spot of the arm's own sheet."""
    from PIL import Image; import skin
    P = [str(p) for p in D["parts"]]; J = skin.joints(); e, w = J["RightLowerArm"].astype(float), J["RightHand"].astype(float); L = np.linalg.norm(w - e); ax = (w - e) / L; a = np.cross(ax, [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(ax, a); V = D["V"].astype(float); f = D["F"][D["part"] == P.index("arm")]; i = np.unique(f); X = []; na = sides * 8; A, B_, C = (V[f[:, k]] for k in range(3)); e1, e2 = B_ - A, C - A; s = ((A + B_ + C) / 3 - e) @ ax / L
    ts = np.linspace(t[0] - .04, t[-1] + .04, 60); g = np.arange(na) * 2 * np.pi / na; d = a * np.cos(g)[:, None] + b * np.sin(g)[:, None]; R = np.full((len(ts), na), np.nan)
    for j, q in enumerate(ts):  # the skin is what a line from the middle outward meets last; where it meets nothing there is a hole
        m = np.abs(s - q) < .07; p = np.cross(d[:, None], e2[m][None]); det = (e1[m][None] * p).sum(-1); det = np.where(np.abs(det) < 1e-14, 1e-14, det); t0 = (e + ax * q * L - A[m])[None]; u = (t0 * p).sum(-1) / det; k = np.cross(t0, e1[m][None]); v = (d[:, None] * k).sum(-1) / det; h = (e2[m][None] * k).sum(-1) / det; h = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (h > 0), h, -1).max(1); R[j] = np.where(h > .010, h, np.nan)
    for j in range(len(ts)): ok = np.isfinite(R[j]) & (R[j] > .80 * np.nanmedian(R[j])); k = np.nonzero(ok)[0]; R[j] = np.interp(np.arange(na), np.concatenate([k - na, k, k + na]), np.tile(R[j][k], 3))
    for q in t:
        w_ = R[np.abs(ts - q) < .05].min(0); X += [e + ax * q * L + d[j * 8] * (np.take(w_, np.arange(j * 8 - 5, j * 8 + 6), mode="wrap").min() * .91 - .0006) for j in range(sides)]
    X = np.array(X); n = len(t); k = np.arange(n * sides).reshape(n, sides); o = np.roll(k, -1, 1); F = np.concatenate([np.stack([k[:-1], o[:-1], o[1:]], -1).reshape(-1, 3), np.stack([k[:-1], o[1:], k[1:]], -1).reshape(-1, 3)]); mid = e + ax * ((X - e) @ ax)[:, None]; N = mid - X; N /= np.linalg.norm(N, axis=1)[:, None]; fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); F = F if (fn * N[F[:, 0]]).sum() > 0 else F[:, ::-1]
    for k in range(40):  # the painter may be writing the sheet at this moment
        try: im, hue = (np.asarray(Image.open(os.path.join(WORK, "tex", "Arm_%s.png" % q)).convert("RGB")).astype(float) for q in "CE"); break
        except (OSError, SyntaxError): time.sleep(5)
    h = im.shape[0]; m = h // 16; B = lambda q: q[:m * 16, :m * 16].reshape(m, 16, m, 16, 3); c, sd, hu = B(im).mean((1, 3)), B(im).std((1, 3)).max(-1), np.maximum(B(hue)[..., 0], B(hue)[..., 2]).max((1, 3)); G = im.mean(-1); cost = np.abs(c - [56, 42, 35]).sum(-1) + 3 * sd + (hu > 0) * 999; y0, x0 = np.unravel_index(cost.argmin(), cost.shape); print("dark wall inside the arm: colour %s, spread %.1f" % (c[y0, x0].round(), sd[y0, x0]))
    U = np.stack([(x0 * 16 + 4 + 8 * np.tile(np.arange(sides), n) / sides) / h, 1 - (y0 * 16 + 4 + 8 * np.repeat(np.arange(n), sides) / n) / h], 1); v0 = len(V); isl = int(D["isl"][i[0]])
    D.update(V=np.concatenate([D["V"], X.astype(D["V"].dtype)]), N=np.concatenate([D["N"], N.astype(D["N"].dtype)]), F=np.concatenate([D["F"], (F + v0).astype(D["F"].dtype)]), UV0=np.concatenate([D["UV0"], U.astype(D["UV0"].dtype)]), UV1=np.concatenate([D["UV1"], (U * .5).astype(D["UV1"].dtype)]), weld=np.concatenate([D["weld"], D["weld"].max() + 1 + np.arange(len(X), dtype=D["weld"].dtype)]), isl=np.concatenate([D["isl"], np.full(len(X), isl, D["isl"].dtype)]), mat=np.concatenate([D["mat"], np.full(len(F), [str(q) for q in D["mats"]].index("Arm_Vellum"), D["mat"].dtype)]), part=np.concatenate([D["part"], np.full(len(F), P.index("arm"), D["part"].dtype)])); return D


def torso(D, sides=12, levels=(1.00, 1.09, 1.18, 1.27, 1.345, 1.405, 1.455), inset=.014):
    """Under the clothes there is nothing. A dark form of her own shape, a finger's breadth below the skin, stops the eye where a torn armhole gapes round a raised arm; without it one sees the yard through her chest."""
    from PIL import Image; import figure as f
    b = f.rest("L3")[0]; n = list(b.names); V3 = np.asarray(b.V, float); far = np.asarray(b.W)[:, [i for i, k in enumerate(n) if any(q in k for q in ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]].sum(1); m = (far < .35) & (np.abs(V3[:, 0]) < .25) & (V3[:, 2] > levels[0] - .03) & (V3[:, 2] < levels[-1] + .03); V3 = V3[m]; g = np.arange(sides) * 2 * np.pi / sides; X = []
    for z in levels:
        q = V3[np.abs(V3[:, 2] - z) < .012]; c = np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2]); a, r = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]), np.hypot(q[:, 0] - c[0], q[:, 1] - c[1])
        e = [r[np.abs((a - w + np.pi) % (2 * np.pi) - np.pi) < .10] for w in g]; k = np.array([np.percentile(q, 25) if len(q) > 3 else np.nan for q in e]); i = np.nonzero(np.isfinite(k))[0]; k = np.interp(np.arange(sides), np.concatenate([i - sides, i, i + sides]), np.tile(k[i], 3))  # where an arm begins there is no skin
        X += [[c[0] + (k_ - inset) * np.cos(w), c[1] + (k_ - inset) * np.sin(w), z] for w, k_ in zip(g, k)]
    X = np.array(X + [[0, X[-1][1] * 0 + np.mean([p[1] for p in X[-sides:]]), levels[-1] + .045]]); k = np.arange(len(levels) * sides).reshape(-1, sides); o = np.roll(k, -1, 1); F = np.concatenate([np.stack([k[:-1], o[:-1], o[1:]], -1).reshape(-1, 3), np.stack([k[:-1], o[1:], k[1:]], -1).reshape(-1, 3), np.stack([k[-1], o[-1], np.full(sides, len(X) - 1)], -1)])
    fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); N = np.zeros_like(X); [np.add.at(N, F[:, j], fn) for j in range(3)]; N /= np.linalg.norm(N, axis=1)[:, None]; mid = X - [0, X[:, 1].mean(), 0]; assert (N[:, :2] * mid[:, :2]).sum() > 0
    im, hue = (np.asarray(Image.open(os.path.join(WORK, "tex", "Skin_%s.png" % q)).convert("RGB")).astype(float) for q in "CE"); h = im.shape[0]; m = h // 16; B = lambda q: q[:m * 16, :m * 16].reshape(m, 16, m, 16, 3); c, sd, hu = B(im).mean((1, 3)), B(im).std((1, 3)).max(-1), B(hue).max((1, 3, 4)); cost = np.abs(c - [40, 32, 28]).sum(-1) + 3 * sd + (hu > 60) * 60; y0, x0 = np.unravel_index(cost.argmin(), cost.shape); print("dark form inside the clothes: %d triangles, colour %s, spread %.1f, thin %d" % (len(F), c[y0, x0].round(), sd[y0, x0], hu[y0, x0]))
    U = np.stack([(x0 * 16 + 4 + 8 * (np.arange(len(X)) % sides) / sides) / h, 1 - (y0 * 16 + 4 + 8 * (np.arange(len(X)) // sides) / (len(levels) + 1)) / h], 1); v0, P = len(D["V"]), [str(p) for p in D["parts"]]; i = int(D["isl"][D["F"][D["part"] == P.index("head")][0, 0]]); w = D["weld"].max() + 1 + np.arange(len(X))
    new = dict(V=X, N=N, F=F + v0, UV0=U, UV1=U * .5, weld=w, isl=np.full(len(X), i), mat=np.full(len(F), D["mat"][D["part"] == P.index("head")][0]), part=np.full(len(F), P.index("head"))); return {**D, **{k: np.concatenate([D[k], np.asarray(q).astype(D[k].dtype)]) for k, q in new.items()}}


def sunk(D, deep=.008, near=.014, reach=.024):
    """Skin that a shirt covers in every look goes a little deeper, the more the further it is from what one sees of it. It lay a millimetre under the linen and came through as soon as a shoulder moved."""
    from scipy.spatial import cKDTree
    V, N = D["V"].astype(float), D["N"].astype(float); skin = np.zeros(len(V), bool); skin[D["F"][D["part"] == [str(p) for p in D["parts"]].index("head")]] = True; hid = skin.copy(); r = np.random.default_rng(5)
    for z, p in (("Bound_Under", "shirt"), ("Plain_Shirt", "pshirt"), ("Tweed_Under", "jshirt")):
        C = zone(z); f = C["F"][C["part"] == [str(q) for q in C["parts"]].index(p)]; X = C["V"].astype(float); A, B, E = (X[f[:, k]] for k in range(3)); k = np.repeat(np.arange(len(f)), np.maximum(np.ceil(np.linalg.norm(np.cross(B - A, E - A), axis=1) / 2 / .003 ** 2), 1).astype(int)); a, b = np.sqrt(r.random(len(k))), r.random(len(k)); S = A[k] * (1 - a)[:, None] + B[k] * (a * (1 - b))[:, None] + E[k] * (a * b)[:, None]
        T = cKDTree(S); ok = np.zeros(len(V), bool)
        for q in (-.003, 0., .003, .006, .009, .012): ok |= T.query(V + N * q)[0] < .0035
        hid &= ok & (T.query(V)[0] < near)
    open_ = skin & ~hid & (V[:, 2] > 1.0); d = cKDTree(V[open_]).query(V)[0]; s = deep * np.clip((d - .004) / reach, 0, 1) ** 2 * (3 - 2 * np.clip((d - .004) / reach, 0, 1)) * hid; D["V"] = (V - N * s[:, None]).astype(D["V"].dtype); print("skin under the shirt: %d of %d points hidden, %d deeper than 3 mm" % (hid.sum(), skin.sum(), (s > .003).sum())); return D


def covered(D, room=.050):
    """The waistcoat is there only where the open coat shows it, and a hand's breadth further. The rest lay unseen under the front of the coat and came through it beside the armhole as soon as she drew the left arm back."""
    S = sheet("Coat"); nm = np.array([str(q) for q in S["isl"]])[S["LI"]]; V = S["LV"]; zs = np.linspace(1.28, 1.58, 16); e = []
    for n, sg in (("Left", 1), ("Right", -1)): X = V[(np.char.startswith(nm, "coat.%sFront" % n) | np.char.startswith(nm, "lapel" + n)) & (V[:, 1] < .02)]; e.append([(sg * X[np.abs(X[:, 2] - z) < .02, 0]).min() for z in zs])
    c = D["V"][D["F"]].mean(1); lim = np.where(c[:, 0] > 0, np.interp(c[:, 2], zs, e[0]), np.interp(c[:, 2], zs, e[1])) + room; own = D["part"] == [str(p) for p in D["parts"]].index("waistcoat"); m = ~own | (c[:, 2] > 1.50) | ((np.abs(c[:, 0]) < lim) & (c[:, 1] < 0) & (c[:, 2] > 1.25)); u, inv = np.unique(D["F"][m], return_inverse=True); print("waistcoat: %d of %d faces lie deep under the coat and are left out" % ((~m).sum(), own.sum()))
    return {**D, "F": inv.reshape(-1, 3).astype(np.int32), **{k: D[k][m] for k in ("mat", "part")}, **{k: D[k][u] for k in ("V", "N", "UV0", "UV1", "isl")}, "weld": np.unique(D["weld"][u], return_inverse=True)[1].astype(np.int32)}


def shining(D, twin):
    """The bottom of the three holes becomes a material of its own, the one that shines; the painted sheet says how strongly. twin: faces that lie on others and look the other way. They get a hair's breadth of room, or whoever draws them has to guess which of the two is meant."""
    import skin, hero
    if twin.any(): c = np.unique(D["F"][twin]); D["V"] = D["V"].copy(); D["V"][c] += (D["N"][c] * .00015).astype(D["V"].dtype)
    m = D["V"][D["F"]].mean(1).astype(np.float32); t, r, ph, _up, (_e, _ax, L, _a, _b) = skin.limb(m, "Right"); on = np.zeros(len(m), bool)
    for hi in range(len(hero.Hero.HOLES)): on |= (skin.athole(hero, hi, t, r, ph, L)[3] < .80) & (t > .1) & (t < .95)
    on &= D["part"] == [str(p) for p in D["parts"]].index("arm"); mats = [str(q) for q in D["mats"]] + ["Arm_Hue"]; mat = np.where(on, len(mats) - 1, D["mat"]).astype(D["mat"].dtype); o = np.argsort(mat, kind="stable"); D.update(mats=np.array(mats), mat=mat[o], F=D["F"][o], part=D["part"][o]); print("holes of the arm: %d faces shine, %d have a twin" % (on.sum(), twin.sum())); return D


def turned(D, seed=31):
    """All buttons of a kind share one drawing on the sheet. Here each one turns on its thread: first upright, then by its own angle; and some of the six in front wear the drawing of a smaller one that is rubbed differently."""
    P = [str(p) for p in D["parts"]]; r = np.random.default_rng(seed); own = lambda n: next((i for i, k in enumerate(D["isls"]) if str(k) == n), None); box = {}
    for n in ("buttons", "flapbLeft", "epbLeft", "epbRight", "cuffbuttons", "jbutton1"):
        if n in P and (D["part"] == P.index(n)).any(): u = D["UV0"][np.unique(D["F"][D["part"] == P.index(n)])]; box[n] = ((u.min(0) + u.max(0)) / 2, float((u.max(0) - u.min(0)).max()) / 2)
    U = D["UV0"] = D["UV0"].copy(); I = D["isl"] = D["isl"].copy()
    for n, (c, h) in box.items():
        F = D["F"][D["part"] == P.index(n)]; w = D["weld"]; k = np.arange(w.max() + 1)
        for _ in range(60): m = k[w[F]].min(1); [np.minimum.at(k, w[F[:, j]], m) for j in range(3)]
        lab = k[w]; got = sorted(np.unique(lab[F]), key=lambda j: -D["V"][lab == j][:, 2].mean())
        for j, g in enumerate(got):
            i = np.unique(F[lab[F[:, 0]] == g]); q = U[i] - c; V = D["V"][i] - D["V"][i].mean(0); t = np.cross(D["V"][F[:, 1]] - D["V"][F[:, 0]], D["V"][F[:, 2]] - D["V"][F[:, 0]])[lab[F[:, 0]] == g].sum(0); t = t / np.linalg.norm(t); up = np.array([0, 0, 1.]) if abs(t[2]) < .8 else np.array([-np.sign(D["V"][i][:, 0].mean()), 0, 0]); up = up - t * (up @ t); A = np.linalg.lstsq(q, V, rcond=None)[0]; e = np.linalg.lstsq(A.T, up / np.linalg.norm(up), rcond=None)[0]; a = np.arctan2(e[0], e[1]) + np.radians(r.uniform(-38, 38)); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
            to = {1: "flapbLeft", 4: "epbRight"}.get(j, n) if n == "buttons" else n; to = to if to in box else n; U[i] = (box[to][0] + (q @ R) * (box[to][1] / h)).astype(U.dtype); I[i] = own(to) if own(to) is not None else I[i]
    return D


def papered(D):
    """The marbled paper inside the covers is paper and not leather: where she is small in the picture the game makes it lighter (HeroFar), or head and covers run together to a three-cornered hat."""
    names, mats = [str(q) for q in D["parts"]], [str(q) for q in D["mats"]]; on = np.isin(D["part"], [names.index(p) for p in ("boardL", "boardR")]); V, F, mat = D["V"], D["F"], D["mat"].copy(); t = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); i = D["isl"][F[:, 0]]
    for k in np.unique(i[on]):
        s = on & (i == k)
        if t[s].sum(0)[1] < -.9 * np.linalg.norm(t[s], axis=1).sum(): mat[s] = mats.index("Book_Paper")
    o = np.argsort(mat, kind="stable"); print("covers: %d faces of marbled paper" % (mat != D["mat"]).sum()); D.update(F=F[o], mat=mat[o], part=D["part"][o]); return D


def zone(name):
    """One zone as arrays; its points are split wherever the layout or the normal breaks."""
    sh, pats = ZONES[name]; S = sheet(sh); names = [str(n) for n in S["names"]]; on = np.array([hit(n, pats) for n in names]); P = S["LP"][S["LF"][:, 0]]; f = np.nonzero(on[P])[0]; F = S["LF"][f]; u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3)
    kinds = [kind(sh, n) for n in names]; mats = sorted({kinds[p] for p in np.unique(P[f])}); mat = np.array([mats.index(kinds[p]) for p in P[f]], np.int32)
    back = np.array([str(q).endswith(":in") for q in S["isl"]])[S["LI"][S["LF"][f][:, 0]]] & np.isin([kinds[p] for p in P[f]], ("Wool", "Tweed"))  # cloth is drawn from both sides, but its inner copy only from the inside: where the two rub through each other in a raised shoulder it must not show outside
    if back.any(): mats.append("Inner"); mat[back] = len(mats) - 1
    o = np.argsort(mat, kind="stable")
    D = dict(V=S["LV"][u], N=S["LN"][u], F=F[o].astype(np.int32), UV0=S["LT"][u], UV1=(S["LT"][u] * float(S["cell"]) * 512 / S["dens"][S["LI"][u]][:, None]).astype(np.float32), weld=np.unique(S["LW"][u], return_inverse=True)[1].astype(np.int32), mat=mat[o], mats=np.array(["%s_%s" % (sh, m) for m in mats]), part=P[f][o].astype(np.int32), parts=np.array(names), isl=S["LI"][u].astype(np.int32), isls=S["isl"]); D = torso(sunk(hidden(D))) if name == "Body_Head" else inset(D) if name == "Bound_Coat" else D; D = turned(D) if name in ("Bound_Coat", "Bound_Folio", "Tweed_Jacket") else tuck(D, "satchel", "satflap", .0036, .955) if name == "Tweed_Satchel" else core(shining(D, S["LX"][f][o])) if name == "Body_ArmR" else D
    for c in CUTS.get(name, ()): D = cut(D, *c)
    if name in ("Bound_Boots", "Bound_Under"): D = thin(D)
    if name == "Bound_Boots": D = unfold(D)
    if name == "Bound_Under": D = covered(D)
    if name == "Bound_Coat": D = rolled(D)
    if name == "Bound_Covers": D = papered(D)
    D = slimmer(D) if name == "Bound_Coat" else D; D = bury(D, *TOPS[name]) if name in TOPS else D; return payout(afloat(D)) if name == "Bound_Folio" else D


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); n = {}
    for z in sys.argv[1:] or ZONES: q = zone(z); n[z] = len(q["F"]); np.savez(os.path.join(OUT, z + "_LOD0.npz"), **q); print("%-15s %6d triangles %6d points  %s" % (z, n[z], len(q["V"]), " ".join(q["mats"])))
    for k, L in LOOKS.items(): print(k, sum(n.get(z, 0) for z in L), "triangles without hair and eyes")
    for s in {ZONES[z][0] for z in n}:  # nothing may be forgotten, nothing may be worn twice
        c = {str(p): sum(hit(str(p), ZONES[z][1]) for z in ZONES if ZONES[z][0] == s) for p in sheet(s)["names"]}; bad = {p: q for p, q in c.items() if q != dict(ptrousers=3, trousers=2).get(p, 1)}; print(s, "every part in one zone" if not bad else "WRONG %s" % bad)
