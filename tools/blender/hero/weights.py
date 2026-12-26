"""python weights.py [Zone...]   -> hero/work/rig/chains.json (bones of everything that hangs or folds) and W, bones in every hero/work/zones/<Zone>_LOD?.npz

Skin takes the weights of her body, point by point. Cloth takes them from the skin under it and evens them out along the cloth; a sleeve listens to its own arm only, a trouser leg to its own leg.
Buttons, buckles and other small things move stiffly with the spot they are sewn to. The coat hangs from the hips on nine chains of bones; covers, book, book chain and satchel have bones of their own.
Twist bones: UpperArm_Twist stays behind the roll of the upper arm at the shoulder, LowerArm_Twist goes along with the hand at the wrist.
UpperArm_Half (in chains.json) turns half as far as the upper arm: skin and cloth round the armhole go over from the trunk to it and from it to the arm, so that nothing collapses under a raised arm.
"""
import os, sys, json, glob, re, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu
from scipy.sparse.csgraph import connected_components
import rig, figure as f, tailor as T
from zones import rope, park, CHAIN
from headw import headweights, lips
WORK = os.path.normpath(T.WORK); ZON, RIG, GAME = (os.path.join(WORK, k) for k in ("zones", "rig", "game")); C0 = np.array([0, .012])
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
ang = lambda V: np.degrees(np.arctan2(V[:, 0], C0[1] - V[:, 1]))  # 0 in front of her, 90 on her left side, 180 behind
near = lambda a, b: np.abs((a - b + 180) % 360 - 180)

# ------------------------------------------------------------------------------------------------ bones
# chain of the coat: angle, panels it carries, heights of its joints (the last one is the hem, measured)
COAT = dict(Coat_F=(-9, "Left"), Coat_LF=(27, "Left"), Coat_L=(62, "Left"), Coat_LS=(98, "Left"), Coat_LB=(133, "Left"), Coat_B=(166, "Left"), Coat_E=(190, "Left"), Coat_RB=(-152, "RightBack"), Coat_RS=(-114, "RightBack"), Coat_RH=(-81, "RightFront"), Coat_RF=(-48, "RightFront"), Coat_RG=(-12, "RightFront"))
LEGS, HANGJ, FRONTJ = 1.0, (1.06, .92), (17, 38); LEVELS = (1.11, .86, .60, .36); HANG = (1.145, 1.05); SHORT = dict(leg=0.0, turn=(1.16, 1.09), hang=(1.06, .92), front=(17, 38), back=(-135, -105)); SEWNTO = (.93, .99); SEAT = dict(share=.75, z=(.97, 1.07), side=(40, 65))  # above the first height the coat goes with the body, below the second one with its chains. They turn just below the belt: a thigh that comes up high must lift the cloth from there


def bone(n, p, h, t, x=(1, 0, 0)):
    h, t = np.asarray(h, float), np.asarray(t, float); y = un(t - h); x = np.asarray(x, float); x = un(x - y * (x @ y)); return dict(name=n, parent=p, head=h.round(5).tolist(), tail=t.round(5).tolist(), frame=np.stack([x, y, np.cross(x, y)], 1).round(6).tolist())


def sheet(name, full=True):
    p = os.path.join(GAME, "full", "sheet_%s.npz" % name); return np.load(p if full and os.path.exists(p) else os.path.join(GAME, "sheet_%s.npz" % name))


def chains():
    D = sheet("Coat"); isl = np.array([str(k) for k in D["isl"]]); I = isl[D["LI"]]; B = []
    for n, (a, own) in COAT.items():
        V = D["LV"][[k.startswith("coat." + own) and "Sleeve" not in k for k in I]].astype(float); m = near(ang(V), a) < 11; low = V[m, 2].min() if n not in ("Coat_RH", "Coat_RF", "Coat_RG") else .80; z = ([q for q in LEVELS if q > low + .07] or [low + .10]) + [low]; P = []
        for q in z: w = np.exp(-((V[:, 2] - q) / .02) ** 2 - (near(ang(V), a) / 7) ** 2) + 1e-12; r = (np.hypot(V[:, 0], V[:, 1] - C0[1]) * w).sum() / w.sum(); P.append([np.sin(np.radians(a)) * r, C0[1] - np.cos(np.radians(a)) * r, q])
        out = np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0]); B += [bone("%s_%d" % (n, i + 1), "Hips" if i == 0 else "%s_%d" % (n, i), P[i], P[i + 1], np.cross([0, 0, 1.0], out)) for i in range(len(P) - 1)]
    D = sheet("Book"); isl = [str(k) for k in D["names"]]; part = lambda n: D["LV"][D["LP"] == isl.index(n)].astype(float)
    ways = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c])
    for n, p, more in (("Cover_L", "boardL", ()), ("Cover_R", "boardR", ("spine",)), ("Cover_M", "stubs", ())):  # they fold over the seam that holds them on the collar
        V = part(p); lo = V[V[:, 2] < V[:, 2].min() + .05].mean(0); hi = V[V[:, 2] > V[:, 2].max() - .05].mean(0); q = np.array([lo[0] * .75, lo[1], 1.582 if n != "Cover_M" else 1.595]); b = bone(n, "UpperChest", q, [q[0] + (hi[0] - lo[0]) * .5, hi[1], hi[2]]); B += [dict(b, name="Yoke" + n[5:]), dict(b, parent="Yoke" + n[5:])] if n != "Cover_M" else [b]; V = np.concatenate([V, *(part(k) for k in more)]); B[-1]["corners"] = V[sorted({int((V @ w).argmax()) for w in ways})].round(4).tolist()  # what must not dip into the ground
    B += [bone("Folio_1", "Hips", (.150, -.004, 1.150), (.203, -.004, 1.082)), bone("Folio_2", "Folio_1", (.203, -.004, 1.082), (.226, -.004, .735))]
    c, r = rope(part("swag")); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); n = 6; seg = L[-1] / n; m = int(np.ceil((CHAIN - L[-1]) / seg)); q = np.stack([np.interp(np.linspace(0, L[-1], n + 1), L, c[:, k]) for k in range(3)], 1); q = np.concatenate([park(c[0], seg * np.arange(m, 0, -1)), q]); B += [dict(bone("Swag_%d" % (i + 1), "Hips" if i == 0 else "Swag_%d" % i, q[i], q[i + 1], (0, 1, 0)), **({"park": True} if i < m else {})) for i in range(n + m)]; print("chain: %.2f m hang out on %d bones, %d bones behind the ring" % (L[-1], n, m))
    B += [bone("Satchel_1", "Hips", (-.216, -.006, 1.075), (-.240, -.004, .806))]
    K = {b["name"]: b for b in json.load(open(os.path.join(RIG, "skeleton.json")))}; B += [dict(K[S + "UpperArm"], name=S + "UpperArm_Half") for S in ("Left", "Right")]
    os.makedirs(RIG, exist_ok=True); json.dump(B, open(os.path.join(RIG, "chains.json"), "w"), indent=1); return B


# ------------------------------------------------------------------------------------------------ weights of the body
def wrists(b, J):
    """The wrist bends within three centimetres and the heel of the hand stays stiff. The heat alone lets it bend over five, like a hose."""
    V, W, n = np.asarray(b.V, float), np.array(b.W, float), list(b.names)
    for S in ("Left", "Right"):
        a = n.index(S + "LowerArm"); H = [i for i, q in enumerate(n) if q.startswith(S) and any(k in q for k in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]; h = J[S + "Hand"]; w = W[:, H].sum(1); t = w + W[:, a]; x = w / np.maximum(t, 1e-9); m = (np.linalg.norm(V - h, axis=1) < .12) & (w > 1e-6); y = x[m] + (step(.12, .88, x[m]) - x[m]); k = t[m] * y / w[m]; W[np.ix_(m, H)] *= k[:, None]; W[m, a] = t[m] * (1 - y)
    return W


class Skin:
    def __init__(s):
        s.b3, s.J, s.Tp = f.rest("L3"); s.b3.W = headweights(s.b3); s.b3.W = wrists(s.b3, s.J); s.b = f.rest("L2")[0]; s.b.W = wrists(s.b, s.J); s.names = list(s.b.names); g = lambda *k: [i for i, n in enumerate(s.names) if any(q in n for q in k)]; W = s.b.W; s.arm = {S: W[:, [i for i in g("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little") if s.names[i].startswith(S)]].sum(1) for S in ("Left", "Right")}; s.leg = {S: W[:, [i for i in g("UpperLeg", "LowerLeg", "Foot", "Toes") if s.names[i].startswith(S)]].sum(1) for S in ("Left", "Right")}
        s.sets = dict(all=np.ones(len(s.b.V), bool), LeftArm=s.arm["Left"] > .30, RightArm=s.arm["Right"] > .30, trunk=(s.arm["Left"] < .55) & (s.arm["Right"] < .55), LeftLeg=(s.leg["Right"] < .02) & (s.arm["Left"] + s.arm["Right"] < .01), RightLeg=(s.leg["Left"] < .02) & (s.arm["Left"] + s.arm["Right"] < .01)); s.t = {}; s.i3 = None

    def at(s, V, own="all", k=10):
        """Weights of the skin nearest to a point, softly."""
        if own not in s.t: u = np.nonzero(s.sets[own])[0]; s.t[own] = (cKDTree(s.b.V[u]), u)
        t, u = s.t[own]; d, i = t.query(V, k=k, workers=-1); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); return np.einsum("nk,nkb->nb", w, s.b.W[u[i]])

    def exact(s, V):
        """Weights of points that belong to the body itself."""
        if s.i3 is None: s.i3 = cKDTree(s.b3.V)
        d, i = s.i3.query(V, workers=-1); return np.asarray(s.b3.W[i], float), d


class Cloth:
    """One piece of cloth as a surface: evens weights out along it and gives them on to what is sewn to it."""
    def __init__(s, V, F, weld, panel=None):
        w = np.unique(weld, return_inverse=True)[1]; m = w.max() + 1; s.w, s.V = w, np.zeros((m, 3)); s.V[w] = V; G = w[F]; ok = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 2] != G[:, 0]); s.F = G[ok]; s.panel = None if panel is None else np.asarray(panel)[F[:, 0]][ok]; x = s.V[s.F]; s.M = np.zeros(m); ar = np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1) / 2
        for k in range(3): np.add.at(s.M, s.F[:, k], ar / 3)
        r, c, v = [], [], []
        for k in range(3):
            a, b, o = s.F[:, k], s.F[:, (k + 1) % 3], s.F[:, (k + 2) % 3]; p, q = s.V[a] - s.V[o], s.V[b] - s.V[o]; ct = np.clip((p * q).sum(1) / np.maximum(np.linalg.norm(np.cross(p, q), axis=1), 1e-12), .05, 8) / 2; r += [a, b]; c += [b, a]; v += [ct, ct]
        A = coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), (m, m)).tocsr(); s.L = diags(np.asarray(A.sum(1)).ravel()) - A; s.M = np.maximum(s.M, s.M[s.M > 0].min() if (s.M > 0).any() else 1e-9); s.t = cKDTree(s.V[s.F].mean(1))

    def even(s, W, r):
        """Heat that flows about r metres."""
        W = np.asarray(W, float)
        if len(W) != len(s.V): X = np.zeros((len(s.V), W.shape[1])); n = np.bincount(s.w, minlength=len(s.V))[:, None]; np.add.at(X, s.w, W); W = X / np.maximum(n, 1)
        u = np.nonzero(W.max(0) > 1e-4)[0]; lu = splu((diags(s.M) + r * r / 2 * s.L).tocsc()); o = np.zeros_like(W); o[:, u] = lu.solve(s.M[:, None] * W[:, u]); o = np.clip(o, 0, None); s.W = o / np.maximum(o.sum(1, keepdims=True), 1e-9); return s.W

    def give(s, P, k=14, panel=None):
        """Weights of the cloth where it is nearest to the points P. panel: of which panel each point is a part; where two panels lie on each other a lining must not listen to the wrong one."""
        if panel is not None and s.panel is not None:
            o = np.zeros((len(P), s.W.shape[1]))
            for q in np.unique(panel): m = panel == q; j = np.nonzero(s.panel == q)[0]; o[m] = s.near(P[m], k, j if len(j) else np.arange(len(s.F)))
            return o
        return s.near(P, k, np.arange(len(s.F)))

    def near(s, P, k, own):
        if not len(P): return np.zeros((0, s.W.shape[1]))
        d, i = cKDTree(s.V[s.F[own]].mean(1)).query(P, k=min(k, len(own)), workers=-1); i = own[i].reshape(len(P), -1); best = np.full(len(P), 1e9); T_, B_ = np.zeros(len(P), int), np.zeros((len(P), 3))
        for j in range(i.shape[1]): f_ = s.F[i[:, j]]; bc, q = closest(P, *(s.V[f_[:, z]] for z in range(3))); e = ((q - P) ** 2).sum(1); m = e < best; best[m] = e[m]; T_[m] = i[m, j]; B_[m] = bc[m]
        return np.einsum("nk,nkb->nb", B_, s.W[s.F[T_]])


def closest(p, a, b, c):
    """Nearest point of a triangle, as shares of its corners."""
    ab, ac, n = b - a, c - a, None; d = lambda x, y: (x * y).sum(1); d00, d01, d11 = d(ab, ab), d(ab, ac), d(ac, ac); q = p - a; d20, d21 = d(q, ab), d(q, ac); den = np.maximum(d00 * d11 - d01 * d01, 1e-18); v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; B = np.stack([1 - v - w, v, w], 1); inside = (B >= 0).all(1); best = np.where(inside, 0, 1e9); P = [a, b, c]
    for i in range(3):
        j = (i + 1) % 3; e = P[j] - P[i]; t = np.clip(d(p - P[i], e) / np.maximum(d(e, e), 1e-18), 0, 1); x = P[i] + e * t[:, None]; D = d(x - p, x - p) + 1e-12; m = ~inside & (D < best); best = np.where(m, D, best); z = np.zeros((len(p), 3)); z[:, i] = 1 - t; z[:, j] = t; B[m] = z[m]
    return B, B[:, :1] * a + B[:, 1:2] * b + B[:, 2:] * c


# ------------------------------------------------------------------------------------------------ zones
# zone: the pieces of cloth it is made of, how far weights are evened out along them; everything else is sewn to the nearest of them
MAIN = dict(Plain_Shirt=dict(pshirt=.022, lcuff=.012, scollar=.02, rsleeve=.012), Plain_Trousers=dict(ptrousers=.022), Plain_Waist=dict(ptrousers=.022), Plain_Hips=dict(ptrousers=.022), Bound_Under=dict(waistcoat=.03, shirt=.022, lcuff=.012, scollar=.02, rsleeve=.012, trousers=.022), Bound_Coat=dict(coat=.030), Tweed_Jacket=dict(jacket=.028), Tweed_Under=dict(jshirt=.022, lcuff=.012, scollar=.02, rsleeve=.012),
            Bound_Boots=dict(LeftBoot=.018, RightBoot=.018, trousers=.022), Plain_Shoes=dict(LeftBoot=.014, RightBoot=.014, LeftSock=.012, RightSock=.012), Tweed_Oxfords=dict(LeftOxford=.014, RightOxford=.014, LeftSock=.012, RightSock=.012), Bound_Belt=dict(belt=.05, cross=.05), Tweed_Satchel=dict(satband=.04))
STIFF = ("button", "buckle", "prongs", "dees", "studs", "rivets", "keeper", "eyelet", "pen", "chainring", "satrings", "pin", "tieknot", "facing", "deeloop")  # these keep their shape


def whose(part, isl):
    S = "Left" if "Left" in isl or part.startswith("lcuff") or part == "jturn" else "Right"
    if "Sleeve" in isl or part in ("lcuff", "lcuffb", "rsleeve", "cuff", "jturn", "jseam", "garter"): return S + "Arm"
    if part in ("trousers", "ptrousers") or part.endswith(("Boot", "Sock", "Oxford")) or "Sole" in part: return S + "Leg"
    return "trunk"


def pieces(F, n):
    e = np.concatenate([F[:, :2], F[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1]


class Rig:
    def __init__(s):
        s.B = json.load(open(os.path.join(RIG, "skeleton.json"))) + chains(); s.skin = Skin(); s.names = s.skin.names + [b["name"] for b in s.B if b["name"] not in s.skin.names and b["name"] != "Root"]; s.ix = {n: i for i, n in enumerate(s.names)}; s.S = {b["name"]: b for b in s.B}; s.cloth = {}

    def wide(s, W): o = np.zeros((len(W), len(s.names))); o[:, :W.shape[1]] = W; return o
    def only(s, n, b): o = np.zeros((n, len(s.names))); o[:, s.ix[b]] = 1; return o

    def noleg(s, W, share=1.0):
        """What hangs from the waist does not walk with the legs."""
        W = W.copy()
        for n, i in s.ix.items():
            if any(q in n for q in ("UpperLeg", "LowerLeg", "Foot", "Toes")): W[:, s.ix["Hips"]] += W[:, i] * share; W[:, i] = W[:, i] * (1 - share)
        return W

    def skirt(s, V, isl):
        """Shares of the coat's chains."""
        o = np.zeros((len(V), len(s.names))); a = ang(V); panel = np.array(["RightBack" if "RightBack" in k else "RightFront" if "RightFront" in k else "Left" for k in isl])
        for p in ("Left", "RightBack", "RightFront"):
            m = panel == p; C = [(n, q[0]) for n, q in COAT.items() if q[1] == p]; x = a[m].copy(); x[x < (-90 if p == "Left" else -400)] += 360
            if p == "RightBack": x[x > 0] -= 360
            A = np.array([q for _n, q in C], float); o_ = np.argsort(A); C = [C[k] for k in o_]; A = A[o_]
            for k, (n, _a) in enumerate(C):
                w = np.interp(x, A, np.eye(len(A))[k]) if len(A) > 1 else np.ones(m.sum()); ch = [b for b in s.names if b.rsplit("_", 1)[0] == n]; z = np.array([s.S[b]["head"][2] for b in ch] + [s.S[ch[-1]]["tail"][2]]); mid = (z[:-1] + z[1:]) / 2; mid[0] = z[0] - .02; mid = np.minimum.accumulate(mid)
                for j, b in enumerate(ch): o[m, s.ix[b]] += w * (np.interp(-V[m, 2], -mid, np.eye(len(ch))[j]) if len(ch) > 1 else 1)
            if p == "RightBack":  # down to the hem of the short front the two are sewn together: there the back goes over into the chain on the hip
                lo, hi = COAT["Coat_RS"][0], COAT["Coat_RH"][0]; g = np.clip((x - lo) / (hi - lo), 0, 1) * step(*SEWNTO, V[m, 2]); q = o[m] * (1 - g[:, None]); q[:, s.ix["Coat_RH_1"]] += g; o[m] = q
        return o

    def raw(s, zone, part, V, isl):
        """First weights of a piece of cloth, before they are evened out."""
        W = np.zeros((len(V), len(s.skin.names))); own = np.array([whose(part, k) for k in isl])
        for o in np.unique(own): m = own == o; W[m] = s.skin.at(V[m], o)
        W = s.wide(W); short = step(*SHORT["front"], -ang(V)) * step(*SHORT["back"], ang(V))
        if part in ("coat", "waistcoat", "jacket", "belt", "pshirt", "shirt", "jshirt", "satband", "cross"): W = s.noleg(W, 1 - LEGS * step(1.17, 1.10, V[:, 2]) * step(*FRONTJ, np.abs(ang(V))) if part == "jacket" else 1 - SHORT["leg"] * step(*SHORT["turn"], V[:, 2]) * short if part == "coat" else 1.0)  # the jacket has no belt: where it lies on the hip it goes with the thigh, or a deep crouch comes through it. The same for the short right side of the coat
        if zone in ("Bound_Under", "Bound_Boots") and part == "trousers": W = s.noleg(W, SEAT["share"] * step(*SEAT["z"], V[:, 2]) * step(*SEAT["side"], np.abs(ang(V))))  # under the belted coat the hip of the trousers stays with the hips: a raised thigh would bulge through the skirt right below the belt
        if zone in ("Bound_Coat", "Bound_Under") and part in ("coat", "waistcoat", "shirt"):  # over the shoulder blades it hangs from the yoke, under the book covers, and does not ride up with the arm
            k = step(.285, .195, np.abs(V[:, 0])) * step(1.30, 1.42, V[:, 2]) * step(.03, .07, V[:, 1]) * np.array([.15 if "RightSleeve" in q else 1.0 for q in isl])  # the stump of the cut-off sleeve goes with the arm, or its torn edge stands up in spikes behind a raised arm
            for n, i in s.ix.items():
                if "UpperArm" in n or "Shoulder" in n: g = W[:, i] * k * (1.0 if "UpperArm" in n else .88); W[:, i] -= g; W[:, s.ix["UpperChest"]] += g
        if part in ("coat", "jacket"): hang = step(*HANGJ, V[:, 2]) if part == "jacket" else step(*HANG, V[:, 2]) if not SHORT["leg"] else step(*HANG, V[:, 2]) * (1 - short) + step(*SHORT["hang"], V[:, 2]) * short; t = (hang * np.array(["Sleeve" not in k for k in isl]))[:, None]; W = W * (1 - t) + s.skirt(V, isl) * t
        return W

    def sleeves(s, c, W, isl, reach=.030):
        """A sleeve belongs to the arm from three centimetres below the armhole on, measured along the cloth: the underside of the short right one hangs beside the ribs, and the nearest skin there is half trunk."""
        from scipy.sparse.csgraph import dijkstra
        sl = np.array(["Sleeve" in k for k in isl]); n = len(c.V); a, b = (np.bincount(c.w[m], minlength=n) > 0 for m in (sl, ~sl)); e = np.unique(np.sort(np.concatenate([c.F[:, [0, 1]], c.F[:, [1, 2]], c.F[:, [2, 0]]]), 1), axis=0); ln = np.linalg.norm(c.V[e[:, 0]] - c.V[e[:, 1]], axis=1); d = dijkstra(coo_matrix((ln, (e[:, 0], e[:, 1])), (n, n)).tocsr(), False, np.nonzero(a & b)[0], min_only=True); W = W.copy()
        for S in ("Left", "Right"):
            m = np.array([S + "Sleeve" in k for k in isl]); t = step(.003, reach, d[c.w[m]])[:, None]; w = W[m]; i = [s.ix[S + "UpperArm"], s.ix[S + "LowerArm"]]; o = np.zeros_like(w); o[:, i] = w[:, i]; o[:, i[1]] += w[:, [k for n_, k in s.ix.items() if n_.startswith(S) and any(f_ in n_ for f_ in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]].sum(1); q = o.sum(1, keepdims=True); W[m] = w * (1 - t) + np.where(q > .05, o / np.maximum(q, 1e-6), np.eye(len(s.names))[i[0]]) * t
        return W

    def joined(s, c, W, to, reach=.045):
        """Weights of a sleeve that is sewn to a shirt: at its upper edge those of the shirt, from reach on its own, measured along the cloth: under the arm its lower part hangs beside the ribs."""
        from scipy.sparse.csgraph import dijkstra
        n = len(c.V); e = np.sort(np.concatenate([c.F[:, [0, 1]], c.F[:, [1, 2]], c.F[:, [2, 0]]]), 1); e, k = np.unique(e, axis=0, return_counts=True); rim = e[k == 1]; g = connected_components(coo_matrix((np.ones(len(rim)), (rim[:, 0], rim[:, 1])), (n, n)), False)[1]; u = np.unique(rim); top = u[g[u] == g[u[c.V[u, 2].argmax()]]]
        ln = np.linalg.norm(c.V[e[:, 0]] - c.V[e[:, 1]], axis=1); d = dijkstra(coo_matrix((ln, (e[:, 0], e[:, 1])), (n, n)).tocsr(), False, top, min_only=True)[c.w]; t = step(reach, .010, d)[:, None]; return W * (1 - t) + to.give(c.V[c.w]) * t

    def zone(s, z, D, full=None):
        V, F, P = D["V"].astype(float), D["F"], D["part"]; parts = [str(k) for k in D["parts"]]; isls = np.array([str(k) for k in D["isls"]]); I = isls[D["isl"]]; pv = np.zeros(len(V), int); pv[F.ravel()] = np.repeat(P, 3); W = np.full((len(V), len(s.names)), np.nan); name = np.array(parts)[pv]
        if z in ("Body_Head", "Body_ArmR", "Body_HandL"):
            q, d = s.skin.exact(V); q = lips(V, F, q, s.skin.names) if z == "Body_Head" else q; W[:] = s.wide(q); print("   skin off by %.2f mm at most, mean %.3f" % (1e3 * d.max(), 1e3 * d.mean()))
        elif z == "Bound_Glove": m = name == "glove"; W[:] = s.wide(s.skin.exact(V)[0])
        elif z == "Bound_Covers":
            for p, b in (("boardL", "Cover_L"), ("shoe", "Cover_L"), ("turnL", "Cover_L"), ("boardR", "Cover_R"), ("calfR", "Cover_R"), ("turnR", "Cover_R"), ("spine", "Cover_R"), ("stumps", "Cover_M"), ("stubs", "Cover_M")):
                m = np.char.startswith(name.astype(str), p); t = step(1.572, 1.600, V[m, 2])[:, None]; W[m] = s.only(m.sum(), b) * t + s.only(m.sum(), b.replace("Cover", "Yoke") if b != "Cover_M" else "UpperChest") * (1 - t)
                if p == "spine": k = .8 * step(-.050, .008, V[m, 0])[:, None]; W[m] = W[m] * (1 - k) + s.only(m.sum(), "Cover_M") * k  # its torn end still hangs on the cords: when the right cover shuts it bends there and does not swing over the collar
        elif z == "Bound_Folio":
            W[:] = s.only(len(V), "Folio_2"); m = name == "frog"; t = step(1.150, 1.095, V[m, 2])[:, None]; W[m] = s.only(m.sum(), "Hips") * (1 - t) + s.only(m.sum(), "Folio_1") * t; m = name == "frogrivets"; W[m] = s.only(m.sum(), "Folio_1") * .5 + s.only(m.sum(), "Hips") * .5
            m = name == "swag"; c = [b for b in s.names if b.startswith("Swag_")]; H = np.array([s.S[b]["head"] for b in c] + [s.S[c[-1]]["tail"]]); g = pieces(F, len(V)); w = np.zeros((m.sum(), len(s.names))); vm = np.nonzero(m)[0]
            for q in np.unique(g[m]): u = np.nonzero(g[vm] == q)[0]; x = V[vm[u]].mean(0); d = np.array([np.linalg.norm(x - (H[k] + (H[k + 1] - H[k]) * np.clip((x - H[k]) @ (H[k + 1] - H[k]) / ((H[k + 1] - H[k]) @ (H[k + 1] - H[k])), 0, 1))) for k in range(len(c))]); w[u, s.ix[c[int(d.argmin())]]] = 1
            W[m] = w
        else:
            S = sheet(str(D["mats"][0]).split("_")[0]); names = [str(k) for k in S["names"]]; si = np.array([str(k) for k in S["isl"]])[S["LI"]]; C = []
            for p, r in MAIN[z].items():
                fm = S["LP"][S["LF"][:, 0]] == names.index(p)
                if not fm.any(): continue
                u, inv = np.unique(S["LF"][fm], return_inverse=True); X = S["LV"][u].astype(float); base = lambda q: np.array([k.split(":")[0] for k in q]); c = Cloth(X, inv.reshape(-1, 3), S["LW"][u], base(si[u])); R_ = s.raw(z, p, X, si[u]); R_ = s.joined(c, R_, dict(C)["shirt"]) if z == "Bound_Under" and p == "rsleeve" else R_; c.even(s.sleeves(c, R_, si[u]) if p == "jacket" else R_, r); C.append((p, c)); s.cloth[z, p] = c; m = name == p; W[m] = c.give(V[m], panel=base(I[m]))
            todo = np.isnan(W[:, 0]); g = pieces(F, len(V))
            if todo.any():
                X = V[todo]; best = np.full(len(X), 1e9); w = np.zeros((len(X), len(s.names)))
                for p, c in C: d = c.t.query(X)[0]; m = d < best; best[m] = d[m]; w[m] = c.give(X[m])
                W[todo] = w
                if z == "Tweed_Jacket":  # hem, lining and threads of a sleeve hang on the sleeve, however near the ribs are
                    for p_, q_ in (("jseam", "Right"), ("jlining", "Right"), ("jthreads", "Right"), ("jturn", "Left"), ("jelbow", "Left")): m = name == p_; W[m] = dict(C)["jacket"].give(V[m], panel=np.full(m.sum(), "jacket.%sSleeve" % q_))
                    # the tie lies on the middle of the shirt and keeps its width: at every height it moves like the skin in the middle of the chest; only above the knot each half of the loop goes over to its own side of the collar
                    m = np.char.startswith(name.astype(str), "tie"); X = V[m]; h = np.linspace(X[:, 2].min(), X[:, 2].max(), 48); y = np.array([X[np.abs(X[:, 2] - q) < .015, 1].mean() for q in h]); mid = s.wide(s.skin.at(np.column_stack([np.full(48, -.007), y, h]), "trunk")); mid = np.stack([np.convolve(np.pad(c, 3, mode="edge"), np.ones(7) / 7, "valid") for c in mid.T], 1); mid = np.stack([np.interp(X[:, 2], h, c) for c in mid.T], 1); t = (step(1.470, 1.525, X[:, 2]) * np.char.startswith(name[m].astype(str), "tieloop"))[:, None]; W[m] = mid * (1 - t) + s.wide(s.skin.at(X, "trunk")) * t
                for p in parts:
                    if any(q in p for q in STIFF):
                        for q in np.unique(g[name == p]): m = g == q; W[m] = W[m].mean(0)
            if z == "Plain_Shirt":  # its tail goes with the trousers it is tucked into
                fm = S["LP"][S["LF"][:, 0]] == names.index("ptrousers"); u, inv = np.unique(S["LF"][fm], return_inverse=True); X = S["LV"][u].astype(float); c = Cloth(X, inv.reshape(-1, 3), S["LW"][u], base(si[u])); c.even(s.raw("Plain_Hips", "ptrousers", X, si[u]), MAIN["Plain_Hips"]["ptrousers"]); m = np.nonzero((name == "pshirt") & ~np.char.endswith(I.astype(str), "Sleeve") & (V[:, 2] < 1.202))[0]; t = step(1.202, 1.182, V[m, 2])[:, None]; W[m] = W[m] * (1 - t) + c.give(V[m]) * t
            if z == "Bound_Coat":  # the upper edge of the old collar goes with the covers sewn to it, the lower one with the coat
                from scipy.spatial import cKDTree; m, q = np.nonzero(name == "stand")[0], np.nonzero(name == "whip")[0]; X = V[m]; lo, hi = (np.array([f(X[np.abs(X[:, 0] - x) < .02, 2]) for x in X[:, 0]]) for f in (np.min, np.max)); t = step(.015, .08, np.abs(X[:, 0])) * step(.10, .70, (X[:, 2] - lo) / np.maximum(hi - lo, 1e-4)); u = t[cKDTree(X).query(V[q])[1]]
                for k in np.unique(g[q]): u[g[q] == k] = u[g[q] == k].mean()
                for i, k in ((m, t), (q, u)): W[i] *= 1 - k[:, None]; W[i, np.where(V[i, 0] > 0, s.ix["Yoke_L"], s.ix["Yoke_R"])] += k
            if z in ("Bound_Boots", "Plain_Shoes", "Tweed_Oxfords"):  # a sole bends across the ball of the foot, evenly through its thickness
                m = np.array(["Sole" in k for k in name])
                for S_ in ("Left", "Right"):
                    k = m & np.char.startswith(name.astype(str), S_); toe, foot = s.S[S_ + "Toes"], s.S[S_ + "Foot"]; h = np.array(toe["head"]); d = un((np.array(toe["tail"]) - h) * [1, 1, 0]); t = step(-.022, .026, (V[k] - h) @ d)[:, None]; W[k] = s.only(k.sum(), S_ + "Foot") * (1 - t) + s.only(k.sum(), S_ + "Toes") * t
            if z == "Tweed_Satchel":
                m = ~np.isin(name, ("satband",)); W[m] = s.only(m.sum(), "Satchel_1"); m = ~m; t = step(1.20, 1.07, V[m, 2])[:, None]; W[m] = W[m] * (1 - t) + s.only(m.sum(), "Satchel_1") * t
        return s.half(s.twist(V, W))

    def twist(s, V, W):
        for S in ("Left", "Right"):
            for b in ("UpperArm", "LowerArm"):
                q = s.S[S + b]; h, e = np.array(q["head"]), np.array(q["tail"]); u = (V - h) @ (e - h) / ((e - h) @ (e - h)); t = step(.68, .02, u) if b == "UpperArm" else step(.24, .96, u); i, k = s.ix[S + b], s.ix[S + b + "_Twist"]; w = W[:, i].copy(); W[:, k] += w * t; W[:, i] = w * (1 - t)
        return W


    def half(s, W):
        """Between trunk and upper arm lies a bone that turns half as far: what hung half on each hangs on it."""
        for S in ("Left", "Right"):
            a, t = [s.ix[S + "UpperArm"], s.ix[S + "UpperArm_Twist"]], [s.ix[n] for n in (S + "Shoulder", "UpperChest", "Chest", "Spine", "Hips", "Neck", "Head")]; wa, wt = W[:, a].sum(1), W[:, t].sum(1); q = wa + wt; m = np.nonzero((wa > 1e-6) & (wt > 1e-6))[0]; k = (wa[m] / q[m])[:, None]; h = 1 - np.abs(2 * k - 1)
            W[np.ix_(m, a)] *= 1 - h / 2 / k; W[np.ix_(m, t)] *= 1 - h / 2 / (1 - k); W[m, s.ix[S + "UpperArm_Half"]] += q[m] * h[:, 0]
        return W


def knuckles(D, W, names, B, a=.010, b=.013):
    """Finger roots. The heat weights rise over five centimetres, so a fist pulled half the palm along; here the hand ends and the finger begins within 2.3 cm round the joint. What lies to the side of a finger (web of the thumb) keeps its share."""
    V, W = np.asarray(D["V"], float), W.copy(); ss = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))
    for S in ("Left", "Right"):
        if S + "Hand" not in names: continue
        h = names.index(S + "Hand"); ix = [[names.index(S + f + k) for k in ("Proximal", "Intermediate", "Distal")] for f in ("Index", "Middle", "Ring", "Little")]; wf = np.stack([W[:, i].sum(1) for i in ix], 1); Q = wf.sum(1); m = np.nonzero(Q > .004)[0]
        if not len(m): continue
        wf, Q, M = wf[m], Q[m], Q[m] + W[m, h]; g, c = np.zeros(wf.shape), np.zeros(wf.shape); x0 = np.array(B[S + "IndexProximal"]["head"], float) - np.array(B[S + "LittleProximal"]["head"], float); x0 /= np.linalg.norm(x0)
        for j, f in enumerate(("Index", "Middle", "Ring", "Little")):
            p, e = (np.array(B[S + f + k]["head"], float) for k in ("Proximal", "Intermediate")); e = (e - p) / np.linalg.norm(e - p); d = V[m] - p; t = d @ e; r = np.linalg.norm(d - t[:, None] * e, axis=1); g[:, j] = ss((t + a) / (a + b)); c[:, j] = 1 - ss((r - .016) / .010)
            if f == "Index": c[:, j] *= 1 - ss((d @ x0 - .010) / .008)
            c[:, j] = 1 - (1 - c[:, j]) * ss((t + .002) / .012)  # behind the knuckle everything is palm
        q0 = Q / M; q = (wf * g).sum(1) / Q; k = (wf * c).sum(1) / Q; q = q * k + q0 * (1 - k); W[m, h] = M * (1 - q)
        for i in ix: W[np.ix_(m, i)] *= (M * q / Q)[:, None]
    return W


def web(D, W, names, S="Left", a=.85, b=.40, thr=.10, turns=8):
    """Glove: the leather between thumb and index finger hangs more on the hand than on the two fingers, or it turns inside out in a fist."""
    from scipy.sparse import coo_matrix; i, t, t2, h = (names.index(S + k) for k in ("IndexProximal", "ThumbProximal", "ThumbIntermediate", "Hand")); W = W.copy(); k = np.clip(np.minimum(W[:, i], W[:, t] + W[:, t2]) / thr, 0, 1); k = k * k * (3 - 2 * k); m1, m2 = W[:, i] * k * a, W[:, t] * k * b; W[:, i] -= m1; W[:, t] -= m2; W[:, h] += m1 + m2
    w, F = D["weld"], D["F"]; n = w.max() + 1; e = np.concatenate([w[F[:, [0, 1]]], w[F[:, [1, 2]]], w[F[:, [2, 0]]]]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; c = np.maximum(np.asarray(A.sum(1)).ravel(), 1); U = np.zeros((n, W.shape[1])); U[w] = W; q = np.zeros(n); np.maximum.at(q, w, k)
    for _ in range(2): q = np.maximum(q, (A @ q) / c)
    for _ in range(turns): U += (.6 * q)[:, None] * ((A @ U) / c[:, None] - U)
    return U[w]


def limit(W, n=4):
    """Four bones for a point. What the fifth has is taken from all, so that a bone fades out before it is dropped: cut off hard, neighbours with different bones stand up like teeth."""
    W = np.where(W < .006, 0, W); c = np.partition(W, -n - 1, axis=1)[:, -n - 1][:, None]; W = np.maximum(W - c, 0); return W / W.sum(1, keepdims=True)



def vent(D, W, reach=.17):
    """The slit in the back opens from a point: at its top both halves of the skirt hang on the same joints, a hand and a half below each on its own."""
    V, I = D["V"].astype(float), np.array([str(k) for k in D["isls"]])[D["isl"]]; a, b = (np.isin(I, ("coat." + n, "coat." + n + ":in")) for n in ("LeftBack", "RightBack")); weld = np.unique(D["weld"], return_inverse=True)[1].ravel(); s = np.isin(weld, np.intersect1d(weld[I == "coat.LeftBack"], weld[I == "coat.RightBack"])); top = V[np.nonzero(s)[0][V[s, 2].argmin()]]
    on = (a | b) & (np.abs(V[:, 0] - top[0]) < .13) & (V[:, 2] < top[2] + .08) & (V[:, 2] > top[2] - reach); z = V[:, 2]; T = np.zeros((on.sum(), W.shape[1]))
    for h in (a, b): i = np.nonzero(h & (np.abs(V[:, 0] - top[0]) < .07) & (z < top[2] + .12) & (z > top[2] - reach - .05))[0]; g = np.exp(-((z[on][:, None] - z[i]) / .018) ** 2) + 1e-9; T += .5 * (g / g.sum(1, keepdims=True)) @ W[i]
    k = (step(top[2] - reach, top[2] - .01, z[on]) * step(top[2] + .08, top[2] + .02, z[on]) * step(.13, .06, np.abs(V[on, 0] - top[0])))[:, None]; W = W.copy(); W[on] = W[on] * (1 - k) + T * k; print("vent opens from", top.round(3), int(on.sum()), "points"); return W


def buttoned(D, W):
    """Below the belt the right front lies under the left one and is buttoned to it: where they overlap both go with the same joints, or one rubs through the other."""
    from scipy.spatial import cKDTree
    V, I = D["V"].astype(float), np.array([str(k) for k in D["isls"]])[D["isl"]]; a, b = (np.nonzero(np.isin(I, ("coat." + n, "coat." + n + ":in")))[0] for n in ("RightFront", "LeftFront")); k = step(-.062, -.030, V[a, 0]) * step(1.15, 1.10, V[a, 2]) * (V[a, 1] < 0); a, k = a[k > 0], k[k > 0][:, None]
    d, i = cKDTree(V[b][:, [0, 2]]).query(V[a][:, [0, 2]], k=6); g = 1 / (d + .002); T = np.einsum("ij,ijk->ik", g / g.sum(1, keepdims=True), W[b[i]]); W = W.copy(); W[a] = W[a] * (1 - k) + T * k; print("buttoned front:", len(a), "points"); return W


def hems(D):
    """Corners of the cloth that the joints of the coat carry, so that no tip of the hem dips into the ground between two chains."""
    p = os.path.join(RIG, "chains.json"); B = json.load(open(p)); V, W, N = D["V"].astype(float), D["W"], [str(b) for b in D["bones"]]; ways = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c])
    for b in B:
        if not b["name"].startswith("Coat") or b["name"].endswith("_1") and b["tail"][2] < .9: continue
        P = V[W[:, N.index(b["name"])] > .38] if b["name"] in N else V[:0]
        if len(P): b["corners"] = P[sorted({int((P @ w).argmax()) for w in ways})].round(4).tolist()
    json.dump(B, open(p, "w"), indent=1); print("corners of the hem on", sum("corners" in b and b["name"].startswith("Coat") for b in B), "joints")


if __name__ == "__main__":
    R = Rig(); print("bones", len(R.names), "of them extra:", len([b for b in R.names if b.startswith(("Coat", "Cover", "Folio", "Swag", "Satchel"))]))
    for p in sorted(glob.glob(os.path.join(ZON, "*_LOD0.npz"))):  # lighter levels and the pieces of fit.py take theirs from these
        z = os.path.basename(p).split("_LOD")[0]
        if (sys.argv[1:] and z not in sys.argv[1:]) or z == "Bound_Hipstrap" or re.search("_[PTCB]$", z): continue
        D = dict(np.load(p))
        if "part" not in D: continue  # hair and eyes bring their own
        W = R.zone(z, D); W = knuckles(D, W, R.names, R.S); assert np.isfinite(W).all(), z; W = web(D, W, R.names) if z == "Bound_Glove" else buttoned(D, vent(D, W)) if z == "Bound_Coat" else W; W = limit(W); u = np.nonzero(W.max(0) > 0)[0]; D["W"], D["bones"] = W[:, u].astype(np.float32), np.array([R.names[k] for k in u]); np.savez(p, **D); print("%-20s %6d points, %2d bones" % (os.path.basename(p), len(W), len(u)), flush=True)
        if z == "Bound_Coat": hems(D)
