"""python zones.py   -> hero/work/zones/<Zone>_LOD0.npz: everything that can be put on or taken off by itself.

The parts of the texture sheets, sorted by item and by what they are made of. V N F, UV0 (the sheet), UV1 (metres on the cloth, for the weave), mat and mats (<Sheet>_<Kind>),
part and parts (where a triangle comes from). isl and isls: the piece of the layout a point belongs to. weights.py adds W and bones.
"""
import os, sys, fnmatch, numpy as np
WORK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work")); G = os.path.join(WORK, "game"); OUT = os.path.join(WORK, "zones")
BRACES = ("brace*",)
ZONES = dict(
    Body_Head=("Skin", ("head",)), Body_ArmR=("Arm", ("arm", "nib", "tendons", "armstitch")), Body_HandL=("Arm", ("lhand",)),
    Plain_Shirt=("Plain", ("pshirt", "scollar", "lcuff", "lcuffb", "sbuttons", "rsleeve", "garter") + BRACES), Plain_Trousers=("Plain", ("ptrousers", "turnup*", "waistband")), Plain_Shoes=("Plain", ("*Boot", "*Sole?", "*Sock", "*Laces")),
    Bound_Coat=("Coat", ("*",)), Bound_Covers=("Book", ("board?", "shoeL", "shoepinL", "calfR", "turn?", "stumps", "spine", "stubs")), Bound_Under=("Kit", ("waistcoat", "wbuttons", "shirt", "scollar", "lcuff", "lcuffb", "sbuttons", "rsleeve", "garter")),
    Bound_Glove=("Kit", ("glove", "glovebutton")), Bound_Boots=("Kit", ("*Boot", "*Sole?", "*Laces", "trousers")), Bound_Belt=("Kit", ("belt", "belttail", "buckle", "prongs", "keeper", "chainring", "deeloop?", "cross", "crossend?", "dees", "studs")),
    Bound_Folio=("Book", ("pages", "leaf", "slips", "wrap", "whipping", "frog", "frogrivets", "frogstrap", "cuffbuttons", "bookchain", "swag")),
    Tweed_Jacket=("Tweed", ("jacket", "jlapel*", "jcollar", "jbutton*", "jpocket*", "jflap*", "jbreast", "pen", "penclip", "jelbow", "jlining", "jthreads", "jtuck*", "jturn", "jseam", "tie", "tieloop*", "tieknot")),
    Tweed_Under=("Tweed", ("jshirt", "scollar", "rsleeve", "lcuff", "lcuffb", "sbuttons")), Tweed_Oxfords=("Tweed", ("*Oxford", "*Ox*", "*Sock")), Tweed_Satchel=("Tweed", ("sat*",)))
LOOKS = dict(a=("Body_Head", "Body_ArmR", "Bound_Coat", "Bound_Covers", "Bound_Under", "Bound_Glove", "Bound_Boots", "Bound_Belt", "Bound_Folio"), under=("Body_Head", "Body_ArmR", "Body_HandL", "Plain_Shirt", "Plain_Trousers", "Plain_Shoes"),
             tweed=("Body_Head", "Body_ArmR", "Body_HandL", "Tweed_Jacket", "Tweed_Under", "Plain_Trousers", "Tweed_Oxfords", "Tweed_Satchel"))
# what a part is made of, first match counts
KIND = dict(
    Skin=(("Skin", ("*",)),), Arm=(("Skin", ("lhand",)), ("Hue", ("tendons",)), ("Vellum", ("*",))),
    Coat=(("Calf", ("bands",)), ("Metal", ("buttons", "flapb*", "epb*", "lacing", "whip", "bthreads")), ("Wool", ("*",))),
    Kit=(("Metal", ("buckle", "prongs", "chainring", "dees", "studs", "wbuttons", "lcuffb", "sbuttons", "garter", "glovebutton", "*Laces")), ("Wool", ("waistcoat",)), ("Twill", ("trousers",)), ("Linen", ("shirt", "scollar", "lcuff", "rsleeve")), ("Suede", ("glove",)), ("Leather", ("*",))),
    Book=(("Metal", ("shoe*", "frogrivets", "cuffbuttons", "bookchain", "swag", "stumps", "whipping")), ("Paper", ("stubs", "pages", "slips", "leaf")), ("Wool", ("wrap",)), ("Leather", ("frog", "frogstrap")), ("Calf", ("*",))),
    Plain=(("Metal", ("bracebutton*", "lcuffb", "sbuttons", "garter", "*Laces")), ("Linen", ("pshirt", "scollar", "lcuff", "rsleeve")), ("Twill", ("ptrousers", "turnup*", "waistband")), ("Leather", ("*Boot", "*Sole?", "bracetab*")), ("Knit", ("*",))),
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
    Q = np.array([ring, [.055, -.070, ring[2] + .010], [.055, -.045, 1.44], [.015, -.045, 1.44], [.015, -.045, 1.10]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; return np.stack([np.interp(d, L, Q[:, k]) for k in range(3)], -1)


def payout(D):
    """The links that lie in the chest: copies of those that hang out, turned by a quarter from one to the next like them."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    un = lambda v: v / np.linalg.norm(v); V, F = D["V"].astype(float), D["F"]; f = np.nonzero(np.array([str(p) == "swag" for p in D["parts"]])[D["part"]])[0]; w = D["weld"]; e = np.concatenate([F[f][:, :2], F[f][:, 1:]]); g = connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), (w.max() + 1,) * 2), False)[1][w]; own = np.unique(F[f]); c = rope(V[own])[0]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; links = []
    for q in np.unique(g[own]):
        u = own[g[own] == q]; x = V[u].mean(0); s = L[int(np.linalg.norm(c - x, axis=1).argmin())]; _a, ev = np.linalg.eigh(np.cov((V[u] - x).T)); links.append((s, u, x, np.stack([ev[:, 2], ev[:, 1], np.cross(ev[:, 2], ev[:, 1])], 1)))
    links.sort(key=lambda q: q[0]); m = len(links); s = np.array([(V[u] - V[links[0][1]].mean(0)).mean(0) for _s, u, _x, _e in links]); pitch = np.median(np.linalg.norm(np.diff(s, axis=0), axis=1)); add = {k: [D[k]] for k in ("V", "N", "UV0", "UV1", "weld", "isl")}; Fs, Ms, Ps = [F], [D["mat"]], [D["part"]]; n, wn = len(V), int(w.max()) + 1; k = 0; d = pitch * .5
    while d < CHAIN - L[-1]:
        _s, u, x, E = links[(m - 1 - k) % m if m % 2 else k % m]; t = un(park(c[0], d + .004) - park(c[0], d - .004)); r = un(np.cross(t, [.3, 1, .2])); r = r if k % 2 else np.cross(t, r); T = np.stack([t, r, np.cross(t, r)], 1) @ E.T; at = np.full(len(V), -1); at[u] = np.arange(len(u)); q = f[(at[F[f][:, 0]] >= 0)]
        for a, v in (("V", (V[u] - x) @ T.T + park(c[0], d)), ("N", D["N"][u] @ T.T), ("UV0", D["UV0"][u]), ("UV1", D["UV1"][u]), ("weld", np.unique(w[u], return_inverse=True)[1] + wn), ("isl", D["isl"][u])): add[a].append(v)
        Fs.append(at[F[q]] + n); Ms.append(D["mat"][q]); Ps.append(D["part"][q]); n += len(u); wn += len(u); d += pitch; k += 1
    D.update({a: np.concatenate(v).astype(D[a].dtype) for a, v in add.items()}); F, M, P = (np.concatenate(v) for v in (Fs, Ms, Ps)); o = np.argsort(M, kind="stable"); D.update(F=F[o].astype(np.int32), mat=M[o].astype(np.int32), part=P[o].astype(np.int32)); print("chain: %d links hang out, %d lie behind the ring, %.0f mm apart" % (m, k, 1e3 * pitch)); return D


def zone(name):
    """One zone as arrays; its points are split wherever the layout or the normal breaks."""
    sh, pats = ZONES[name]; S = sheet(sh); names = [str(n) for n in S["names"]]; on = np.array([hit(n, pats) for n in names]); P = S["LP"][S["LF"][:, 0]]; f = np.nonzero(on[P])[0]; F = S["LF"][f]; u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3)
    kinds = [kind(sh, n) for n in names]; mats = sorted({kinds[p] for p in np.unique(P[f])}); mat = np.array([mats.index(kinds[p]) for p in P[f]], np.int32); o = np.argsort(mat, kind="stable")
    D = dict(V=S["LV"][u], N=S["LN"][u], F=F[o].astype(np.int32), UV0=S["LT"][u], UV1=(S["LT"][u] * float(S["cell"]) * 512 / S["dens"][S["LI"][u]][:, None]).astype(np.float32), weld=np.unique(S["LW"][u], return_inverse=True)[1].astype(np.int32), mat=mat[o], mats=np.array(["%s_%s" % (sh, m) for m in mats]), part=P[f][o].astype(np.int32), parts=np.array(names), isl=S["LI"][u].astype(np.int32), isls=S["isl"]); return payout(D) if name == "Bound_Folio" else D


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); n = {}
    for z in sys.argv[1:] or ZONES: q = zone(z); n[z] = len(q["F"]); np.savez(os.path.join(OUT, z + "_LOD0.npz"), **q); print("%-15s %6d triangles %6d points  %s" % (z, n[z], len(q["V"]), " ".join(q["mats"])))
    for k, L in LOOKS.items(): print(k, sum(n.get(z, 0) for z in L), "triangles without hair and eyes")
    for s in {ZONES[z][0] for z in n}:  # nothing may be forgotten, nothing may be worn twice
        c = {str(p): sum(hit(str(p), ZONES[z][1]) for z in ZONES if ZONES[z][0] == s) for p in sheet(s)["names"]}; bad = {p: q for p, q in c.items() if q != 1}; print(s, "every part in one zone" if not bad else "WRONG %s" % bad)
