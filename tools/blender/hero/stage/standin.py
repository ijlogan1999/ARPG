"""python standin.py [zones chains clips textures]   -> hero/work/stage/standin/ and the hero's Textures folder

Stand-ins with the names and the structure of the real delivery, so that every part of the Unity stage can be tested before it arrives:
  zones/<Zone>_LOD0.npz   the light meshes of the sheets that exist so far, sorted into zones, with made-up weights for everything that hangs
  chains.json             extra bones for the hanging things, same fields as skeleton.json
  anim/<clip>.npz         seven short made-up clips in the format of hero/work/anim
  textures                flat colours on the baked normals and openness, 2K
Nothing here is meant to stay. The formats are described in README.md.
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import rig
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..")); WORK = os.path.join(ROOT, "hero", "work"); OUT = os.path.join(WORK, "stage", "standin")
TEX = os.path.join(ROOT, "Assets", "Art", "Characters", "occult_scholar_hero", "Textures")
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# part of a sheet -> (zone, kind). The first name that the part begins with counts.
BUTTON = ("buttons", "wbuttons", "cuffbuttons", "bracebutton")
WHERE = dict(
    Skin=[("head", "Body_Head", "Skin")],
    Arm=[("arm", "Body_ArmR", "Vellum"), ("lhand", "Body_HandL", "Skin"), ("nib", "Body_ArmR", "Horn"), ("tendons", "Body_ArmR", "Skin")],
    Coat=[("bands", "Bound_Coat", "Calf"), ("lacing", "Bound_Coat", "Linen"), ("bthreads", "Bound_Coat", "Linen"), ("whip", "Bound_Coat", "Linen"), ("buttons", "Bound_Coat", "Metal"), ("epb", "Bound_Coat", "Metal"), ("flapb", "Bound_Coat", "Metal"), ("", "Bound_Coat", "Wool")],
    Kit=[("wbuttons", "Bound_Under", "Horn"), ("waistcoat", "Bound_Under", "Wool"), ("trousers", "Bound_Under", "Twill"), ("shirt", "Bound_Under", "Linen"), ("scollar", "Bound_Under", "Linen"), ("rsleeve", "Bound_Under", "Linen"), ("garter", "Bound_Under", "Metal"), ("glovebutton", "Bound_Glove", "Horn"), ("glove", "Bound_Glove", "Suede"), ("LeftLaces", "Bound_Boots", "Linen"), ("RightLaces", "Bound_Boots", "Linen"), ("Left", "Bound_Boots", "Leather"), ("Right", "Bound_Boots", "Leather"),
         ("belt", "Bound_Belt", "Leather"), ("keeper", "Bound_Belt", "Leather"), ("deeloop", "Bound_Belt", "Leather"), ("cross", "Bound_Belt", "Leather"), ("", "Bound_Belt", "Metal")],
    Book=[("shoe", "Bound_Covers", "Metal"), ("stubs", "Bound_Covers", "Paper"), ("board", "Bound_Covers", "Calf"), ("calf", "Bound_Covers", "Calf"), ("spine", "Bound_Covers", "Calf"), ("stumps", "Bound_Covers", "Leather"), ("pages", "Bound_Folio", "Paper"), ("slips", "Bound_Folio", "Paper"), ("leaf", "Bound_Folio", "Paper"), ("wrap", "Bound_Folio", "Wool"), ("whipping", "Bound_Folio", "Linen"), ("frog", "Bound_Folio", "Leather"), ("", "Bound_Folio", "Metal")],
    Plain=[("ptrousers", "Plain_Trousers", "Twill"), ("turnup", "Plain_Trousers", "Twill"), ("waistband", "Plain_Trousers", "Twill"), ("LeftSock", "Plain_Shoes", "Knit"), ("RightSock", "Plain_Shoes", "Knit"), ("Left", "Plain_Shoes", "Leather"), ("Right", "Plain_Shoes", "Leather"), ("garter", "Plain_Shirt", "Metal"), ("bracebutton", "Plain_Shirt", "Horn"), ("brace", "Plain_Shirt", "Leather"), ("", "Plain_Shirt", "Linen")],
    Tweed=[("sat", "Tweed_Satchel", "Canvas"), ("LeftSock", "Tweed_Oxfords", "Knit"), ("RightSock", "Tweed_Oxfords", "Knit"), ("LeftOxLaces", "Tweed_Oxfords", "Linen"), ("RightOxLaces", "Tweed_Oxfords", "Linen"), ("Left", "Tweed_Oxfords", "Leather"), ("Right", "Tweed_Oxfords", "Leather"), ("tie", "Tweed_Under", "Knit"), ("jshirt", "Tweed_Under", "Linen"), ("scollar", "Tweed_Under", "Linen"), ("rsleeve", "Tweed_Under", "Linen"),
           ("jelbow", "Tweed_Jacket", "Leather"), ("jbutton", "Tweed_Jacket", "Horn"), ("pen", "Tweed_Jacket", "Metal"), ("jlining", "Tweed_Jacket", "Lining"), ("", "Tweed_Jacket", "Tweed")])
# kind -> colour, roughness, metal
LOOK = dict(Wool=("#26282b", .82, 0), Lining=("#3c3f2c", .78, 0), Linen=("#b3a688", .78, 0), Tweed=("#4d4133", .88, 0), Knit=("#3a3632", .9, 0), Leather=("#45301f", .45, 0), Suede=("#6a675f", .85, 0), Metal=("#8a7440", .38, 1), Paper=("#b9ad92", .85, 0), Horn=("#2f2722", .35, 0), Skin=("#a28b79", .48, 0), Vellum=("#c6b68d", .38, 0), Hue=("#1c1c1c", .4, 0))
SHADE = dict(trousers="#3a4147", ptrousers="#3a4147", waistband="#3a4147", turnup="#3a4147", waistcoat="#4a382a", turnback="#4a5038", cuff="#4a5038", board="#4a261c", calf="#4a261c", tendons="#5a3a34", satchel="#5d5240")


def skeleton(): return json.load(open(os.path.join(WORK, "rig", "skeleton.json")))
def place(sheet, part): return next((z, k) for p, z, k in WHERE[sheet] if part.startswith(p))


# ------------------------------------------------------------------------------------------------ bones of the hanging things
def bone(n, p, h, t, x=(1, 0, 0)):
    y = un(np.asarray(t, float) - h); x = np.asarray(x, float); x = un(x - y * (x @ y)); return dict(name=n, parent=p, head=np.round(h, 5).tolist(), tail=np.round(t, 5).tolist(), frame=np.stack([x, y, np.cross(x, y)], 1).round(6).tolist())


COAT = (("Coat_F", 8), ("Coat_LF", 45), ("Coat_L", 90), ("Coat_LB", 135), ("Coat_B", 175), ("Coat_RB", 215)); LEVELS = (.98, .79, .60, .42)


def chains():
    D = np.load(os.path.join(WORK, "game", "sheet_Coat.npz")); V = D["LV"][D["LP"] == list(D["names"]).index("coat")].astype(float); phi = np.degrees(np.arctan2(V[:, 0], .012 - V[:, 1])) % 360; B = []
    for n, a in COAT:
        near = np.abs((phi - a + 180) % 360 - 180) < 16; low = V[near, 2].min(); z = [q for q in LEVELS if q > low + .06] + [low]; P = []
        for q in z:
            m = near & (np.abs(V[:, 2] - q) < .05); r = np.hypot(V[m, 0], V[m, 1] - .012).mean(); P.append(np.array([np.sin(np.radians(a)) * r, .012 - np.cos(np.radians(a)) * r, q]))
        out = np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0]); hinge = np.cross([0, 0, 1.0], out)
        for i in range(len(P) - 1): B.append(bone("%s_%d" % (n, i + 1), "Hips" if i == 0 else "%s_%d" % (n, i), P[i], P[i + 1], hinge))
    B += [bone("Folio_1", "Hips", (.170, -.004, 1.150), (.200, -.004, 1.020)), bone("Folio_2", "Folio_1", (.200, -.004, 1.020), (.235, -.004, .730))]
    s = [(.066, -.121, 1.125), (.085, -.150, 1.010), (.120, -.172, .925), (.190, -.150, .905)]; B += [bone("Swag_%d" % (i + 1), "Hips" if i == 0 else "Swag_%d" % i, s[i], s[i + 1]) for i in range(3)]
    B += [bone("Satchel_1", "Hips", (-.215, -.005, 1.070), (-.240, -.005, .815))]
    json.dump(B, open(os.path.join(OUT, "chains.json"), "w"), indent=1); print("chains", [b["name"] for b in B]); return B


# ------------------------------------------------------------------------------------------------ zones
def spheres():
    """Two eyes: the ball with the iris, over it a clear shell with the cornea, and a thin wet line along the lower lid."""
    out = []; n, m = 20, 28
    for s, c in (("Left", np.array([.0320, -.1219, 1.7486])), ("Right", np.array([-.0320, -.1219, 1.7486]))):  # EYE in head.py
        for kind, r, bulge in (("Eye", .01165, 0.0), ("Cornea", .01182, .0011)):
            a = np.linspace(0, np.pi * .55, n); b = np.linspace(0, 2 * np.pi, m); A, Bq = np.meshgrid(a, b, indexing="ij"); d = np.stack([np.sin(A) * np.cos(Bq), -np.cos(A), np.sin(A) * np.sin(Bq)], -1); rr = r + bulge * np.exp(-(A / .42) ** 2 * 1.2); V = c + d * rr[..., None]
            if kind == "Eye": V[..., 1] += .0006 * np.exp(-(A / .40) ** 4)
            q = np.arange(n * m).reshape(n, m); F = np.concatenate([np.stack([q[:-1, :-1], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 3), np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:]], -1).reshape(-1, 3)]); uv = .5 + .5 * (A / (np.pi * .55))[..., None] * np.stack([np.cos(Bq), np.sin(Bq)], -1); out.append((V.reshape(-1, 3), F, d.reshape(-1, 3), uv.reshape(-1, 2), "Skin_" + kind, s + "Eye"))
    return out


def hair(head):
    """Cards combed over the skull. head: (V, N) of the head mesh."""
    V, N = head; r = np.random.default_rng(3); J = np.array([0, -.02812, 1.69215]); q = V - J; top = q[:, 2] > np.where(q[:, 1] < -.04, .108, np.where(q[:, 1] < .02, .055, -.005)); top &= ~((np.abs(q[:, 0]) > .058) & (np.abs(q[:, 1] - .012) < .026) & (q[:, 2] < .062)); S = V[top]; NS = N[top]
    from scipy.spatial import cKDTree
    t = cKDTree(V); i = r.choice(len(S), 420); vs, ns, us, fs = [], [], [], []; k = 0
    for j in i:
        p = S[j] + r.normal(0, .002, 3); s = 1.0 if p[0] > .030 else -1.0; w = r.uniform(.006, .012); lift = r.uniform(.003, .010); u0 = r.integers(0, 8) / 8; L = []
        for z in range(7):
            d, a = t.query(p, k=5); n = un(N[a].mean(0)); h = p - J; up = step(.09, .15, h[2]); fr = step(-.02, -.07, h[1]) * (h[0] < .04); dr = un(np.array([s * .9, .4, -.1]) * up + np.array([s * .1, .55, -.85]) * (1 - up)); dr = un(dr * (1 - fr) + np.array([-.95, -.05, -.25]) * fr); dr = un(dr - n * (dr @ n)); base = V[a].mean(0); L.append((base + n * (lift * np.sin(np.pi * min(1, .25 + z / 7)) + .002), n, un(np.cross(dr, n)))); p = base + dr * r.uniform(.013, .017)
        for z, (p, n, x) in enumerate(L): e = w * (1 - .5 * (z / 6) ** 2); vs += [p - x * e / 2, p + x * e / 2]; ns += [n, n]; us += [(u0 + .004, z / 6), (u0 + .121, z / 6)]
        for z in range(6): a = k + 2 * z; fs += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        k += 14
    return np.array(vs), np.array(fs), np.array(ns), np.array(us)


def zones(B):
    from scipy.spatial import cKDTree
    A = np.load(os.path.join(WORK, "rig", "actor.npz")); body = [str(b) for b in A["bones"]]; names = body + [b["name"] for b in B]; ix = {n: i for i, n in enumerate(names)}; tree = cKDTree(A["V"]); H = {b["name"]: (np.array(b["head"]), np.array(b["tail"])) for b in B}; Z = {}
    def skin(V):
        d, i = tree.query(V, k=4, workers=-1); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); W = np.zeros((len(V), len(names)), np.float32); W[:, :len(body)] = np.einsum("nk,nkb->nb", w, A["W"][i]); return W
    def rigid(V, b): W = np.zeros((len(V), len(names)), np.float32); W[:, ix[b]] = 1; return W
    def along(V, ch):
        """Weights along one chain by height."""
        z = np.array([H[c][0][2] for c in ch] + [H[ch[-1]][1][2]]); mid = (z[:-1] + z[1:]) / 2; mid[0] = z[0]; g = np.array([np.interp(-V[:, 2], -mid, np.eye(len(ch))[k]) for k in range(len(ch))]).T; return g
    def coat(V):
        W = skin(V); phi = np.degrees(np.arctan2(V[:, 0], .012 - V[:, 1])) % 360; ang = np.array([a for _n, a in COAT], float); w = np.array([np.interp((phi - a + 180) % 360 - 180, [-45, 0, 45], [0, 1, 0]) for a in ang]).T; w[:, 0] += (phi > 300) * 1.0; w[:, 5] += ((phi > 215) & (phi <= 300)) * 1.0; w /= np.maximum(w.sum(1, keepdims=True), 1e-6); C = np.zeros_like(W)
        for k, (n, _a) in enumerate(COAT): ch = [c for c in H if c.rsplit("_", 1)[0] == n]; C[:, [ix[c] for c in ch]] += (along(V, ch) * w[:, k:k + 1]).astype(np.float32)
        t = step(1.03, .90, V[:, 2])[:, None] * (np.abs(V[:, 0]) < .30)[:, None]; low = np.array([n.endswith(("Hand", "Proximal", "Intermediate", "Distal", "LowerArm")) for n in names]); arm = W[:, low].sum(1, keepdims=True); t = t * (arm < .4); return W * (1 - t) + C * t
    for s in WHERE:
        D = np.load(os.path.join(WORK, "game", "sheet_%s.npz" % s)); parts = [str(k) for k in D["names"]]; isl = [str(k) for k in D["isl"]]; pf = D["LP"][D["LF"][:, 0]]
        for j, part in enumerate(parts):
            f = pf == j
            if part == "armstitch": z, kd = "Body_ArmR", "Linen"
            else: z, kd = place(s, part)
            F = D["LF"][f]
            if not len(F): continue
            u = np.unique(F); m = np.full(len(D["LV"]), -1); m[u] = np.arange(len(u)); V, N, T, I = (D[k][u] for k in ("LV", "LN", "LT", "LI")); V = V.astype(float); mt = np.full(len(F), 0); mats = ["%s_%s" % (s, kd)]; UV1 = D["LU"][u] / np.maximum(D["dens"][I], 1e-3)[:, None]
            inner = np.array([":in" in isl[q] for q in range(len(isl))])[I[m[F[:, 0]]]]
            if kd == "Wool" and inner.any(): mats.append(s + "_Lining"); mt[inner] = 1
            if part == "arm":  # the floor of the three holes
                J = {b["name"]: np.array(b["head"]) for b in skeleton()}; e, w = J["RightLowerArm"], J["RightHand"]; ax = un(w - e); ln = np.linalg.norm(w - e); a = np.array([0, -1.0, 0]); a = un(a - ax * (a @ ax)); bx = np.cross(ax, a); c = V[m[F]].mean(1); t = (c - e) @ ax / ln; r = c - e - ax * (t * ln)[:, None]; rr = np.linalg.norm(r, axis=1); ph = np.arctan2(r @ bx, r @ a); hole = np.zeros(len(F), bool)
                for t0, p0, la, lb, tilt in ((.68, .55, .0335, .0145, 12), (.40, .14, .0225, .0112, -14), (.545, -1.10, .0145, .0088, 8)):
                    du = (t - t0) * ln; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * .030; q = np.radians(tilt); x, y = du * np.cos(q) + dv * np.sin(q), -du * np.sin(q) + dv * np.cos(q); ring = ((x / la) ** 2 + (y / lb) ** 2 < 4) & ((x / la) ** 2 + (y / lb) ** 2 > 1.7) & (np.abs(ph - p0) < 1); hole |= ((x / la) ** 2 + (y / lb) ** 2 < .9) & (rr < np.median(rr[ring]) - .0035)
                mats.append("Arm_Hue"); mt[hole] = 1; print("hue faces", int(hole.sum()))
            if part == "coat" or part in ("turnback", "gusset", "flapLeft", "flapbLeft", "flapRight", "flapbRight"): W = coat(V)
            elif part in ("pages", "slips", "leaf", "wrap", "bookchain", "cuffbuttons", "whipping"): W = rigid(V, "Folio_2")
            elif part in ("frogstrap",): W = rigid(V, "Folio_1")
            elif part == "swag": W = np.zeros((len(V), len(names)), np.float32); W[:, [ix["Swag_%d" % k] for k in (1, 2, 3)]] = along(V, ["Swag_1", "Swag_2", "Swag_3"])
            elif part.startswith("sat") and part != "satband": W = rigid(V, "Satchel_1")
            elif z == "Bound_Covers": W = rigid(V, "UpperChest")
            else: W = skin(V)
            Z.setdefault(z, []).append((V, m[F], N, T, UV1, W, mt, mats))
    h = Z["Body_Head"][0]; V, F, N, U = hair((h[0], h[2])); W = rigid(V, "Head"); Z["Body_Hair"] = [(V, F, N, U, U * .1, W, np.zeros(len(F), int), ["Skin_Hair"])]
    Z["Body_Eyes"] = [(V, F, N, U, U * .02, rigid(V, b), np.zeros(len(F), int), [mt]) for V, F, N, U, mt, b in spheres()]
    os.makedirs(os.path.join(OUT, "zones"), exist_ok=True)
    for z, L in Z.items():  # a part that lies inside out is turned as a whole
        for k, (V, F, N, *rest) in enumerate(L):
            if (np.einsum("ij,ij->i", np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), N[F].sum(1)) < 0).mean() > .5: L[k] = (V, F[:, [0, 2, 1]], N, *rest); print("  turned a part of", z)
    for z, L in Z.items():
        mats = sorted({m for p in L for m in p[7]}); n = 0; o = {k: [] for k in ("V", "F", "N", "UV0", "UV1", "W", "mat")}
        for V, F, N, T, U1, W, mt, mm in L:
            for k, a in (("V", V), ("F", F + n), ("N", N), ("UV0", T), ("UV1", U1), ("W", W), ("mat", np.array([mats.index(q) for q in mm])[mt])): o[k].append(a)
            n += len(V)
        o = {k: np.concatenate(v) for k, v in o.items()}; W = o["W"]; used = np.nonzero(W.max(0) > .004)[0]; W = W[:, used]; W /= W.sum(1, keepdims=True)
        np.savez(os.path.join(OUT, "zones", z + "_LOD0.npz"), V=o["V"].astype(np.float32), F=o["F"].astype(np.int32), N=o["N"].astype(np.float32), UV0=o["UV0"].astype(np.float32), UV1=o["UV1"].astype(np.float32), W=W.astype(np.float32), bones=np.array([names[k] for k in used]), mat=o["mat"].astype(np.int32), mats=np.array(mats)); print("%-16s %6d points %6d triangles %s" % (z, len(o["V"]), len(o["F"]), mats))


# ------------------------------------------------------------------------------------------------ clips
def clips():
    S = skeleton(); J = {b["name"]: np.array(b["head"]) for b in S}; T = {k: np.array(next(b["tail"] for b in S if b["name"] == k)) for k in rig.TIPS}; X, Y, Zz = np.eye(3); fps = 30; os.makedirs(os.path.join(OUT, "anim"), exist_ok=True)
    def write(name, n, loop, pose, travel=lambda t: 0.0, events=None):
        R, hp, rt = [], [], []
        for i in range(n):
            t = i / n if loop else i / (n - 1); G, L, root, feet = pose(t); G = dict(G); G.setdefault("RightUpperArm", [(Y, 8), (X, -6)]); G.setdefault("LeftUpperArm", [(Y, 14)]); G.setdefault("Neck", [(X, 6)]); M, NJ, _ = rig.stand(J, T, G=G, L=L, root=root, feet=feet, flat=feet.get("flat", True)) if feet is not None else rig.pose(G=G, L=L, root=root, J=J, T=T); R.append([M[b][0] for b in rig.BONES]); hp.append(NJ["Hips"]); rt.append((0, -travel(t)))
        np.savez(os.path.join(OUT, "anim", name + ".npz"), fps=fps, bones=np.array(rig.BONES), R=np.array(R, np.float32), hips=np.array(hp, np.float32), root=np.array(rt, np.float32), loop=loop, contact=np.zeros((n, 4), bool), events=json.dumps(events or {})); print("clip", name, n)
    s = lambda t, k=1, o=0: np.sin(2 * np.pi * (t * k + o))
    write("idle", 120, True, lambda t: ({"Chest": [(X, 1.0 * s(t))], "Hips": [(Y, 1.5)]}, {}, (.012, 0, -.012 - .004 * s(t)), {}))
    write("idle_restless", 150, False, lambda t: ({"Head": [(Zz, 55 * step(.1, .2, t) * step(.8, .6, t))], "Chest": [(Zz, 12 * step(.12, .3, t) * step(.85, .6, t)), (X, 1.0 * s(t))], "Hips": [(Y, 1.5)]}, {}, (.012, 0, -.012 - .004 * s(t)), {}))
    def gait(v, sec, stance, lift, lean, drop, bounce):
        half = v * sec * stance / 2
        def foot(u):
            if u < stance: return -half + 2 * half * u / stance, 0.0, 0.0
            q = (u - stance) / (1 - stance); return half - 2 * half * step(0, 1, q), lift * np.sin(np.pi * q), 40 * np.sin(np.pi * min(1, q * 1.4)) * (q < .72)
        def pose(t):
            l, a, p = foot(t % 1); r, b, q = foot((t + .5) % 1); return {"Hips": [(X, lean), (Zz, 5 * s(t, 1, .25))], "Chest": [(Zz, -9 * s(t, 1, .25))], "LeftUpperArm": [(Y, 12), (X, 14 * s(t, 1, .25))], "Head": [(X, -lean * .8)]}, {}, (0, 0, -drop + bounce * s(t, 2, .1)), dict(Left=(0, l, 0), Right=(0, r, 0), LeftLift=a, RightLift=b, LeftPitch=p, RightPitch=q)
        return pose
    write("walk", 34, True, gait(1.25, 34 / 30, .60, .07, 3, .045, .012), lambda t: 1.25 * 34 / 30 * t)
    write("run", 21, True, gait(4.1, 21 / 30, .36, .22, 13, .09, .03), lambda t: 4.1 * .7 * t)
    def roll(t): a = 360 * step(.08, .86, t); k = step(0, .22, t) * step(1, .74, t); return {"Hips": [(X, a)], "Spine": [(X, 30 * k)], "Chest": [(X, 30 * k)], "Neck": [(X, 35 * k)], "LeftUpperLeg": [(X, -110 * k)], "RightUpperLeg": [(X, -105 * k)], "LeftLowerLeg": [(X, 125 * k)], "RightLowerLeg": [(X, 120 * k)], "LeftUpperArm": [(X, -60 * k), (Y, 10)], "RightUpperArm": [(X, -55 * k), (Y, 5)]}, {}, (0, 0, -.62 * k), None
    write("roll", 27, False, roll, lambda t: 3.7 * step(-.05, 1.0, t))
    def cast(t): k = step(0, .35, t) * step(1, .75, t); d = step(.42, .55, t); return {"RightUpperArm": [(X, -95 * k + 45 * d * k), (Zz, -25 * k)], "RightLowerArm": [(X, -50 * k + 40 * d * k)], "Chest": [(Zz, 14 * k - 20 * d * k)], "Hips": [(Zz, 6 * k)]}, {}, (0, 0, -.02 * k), {}
    write("cast", 39, False, cast, events={"release": .72})
    def strike(t): k = step(0, .3, t) * step(1, .8, t); d = step(.32, .55, t); return {"Hips": [(Zz, (25 - 50 * d) * k)], "Chest": [(Zz, (30 - 70 * d) * k)], "LeftUpperArm": [(X, -70 * k), (Zz, (40 - 95 * d) * k)], "LeftLowerArm": [(X, -15 * k)]}, {}, (0, -.10 * k, -.05 * k), dict(Right=(0, -.12 * k, 0))
    write("strike", 32, False, strike, events={"hit": .46})


# ------------------------------------------------------------------------------------------------ textures
def textures(n=2048):
    from PIL import Image
    os.makedirs(TEX, exist_ok=True); hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255; r = np.random.default_rng(1)
    def png(name, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(os.path.join(TEX, name + ".png"), compress_level=2)
    from scipy.ndimage import zoom
    for s in WHERE:
        f = os.path.join(WORK, "game", "bake_" + s); D = np.load(os.path.join(WORK, "game", "sheet_%s.npz" % s)); isl = [str(k) for k in D["isl"]]; q = 4096 // n; L = lambda k: np.array(np.load(os.path.join(f, k + ".npy"), mmap_mode="r")[q // 2::q, q // 2::q]); i = L("id").astype(int); ao = np.where(i > 0, L("ao"), 1).astype(np.float32); C = np.zeros((len(isl) + 1, 3), np.float32) + .3; P = np.zeros((len(isl) + 1, 3), np.float32); P[:, 0] = .6
        for k, nm in enumerate(isl):
            part = nm.split(".")[0].split(":")[0]
            try: z, kd = ("", "Linen") if part == "armstitch" else place(s, part)
            except StopIteration: continue
            kd = "Lining" if kd == "Wool" and ":in" in nm else kd; c, ro, me = LOOK[kd]; c = next((v for a, v in SHADE.items() if part.startswith(a) and kd not in ("Metal", "Linen", "Lining")), c); C[k + 1] = hx(c); P[k + 1] = ro, me, float(kd in ("Wool", "Lining", "Linen", "Tweed", "Knit", "Suede", "Leather"))
        cloud = sum(zoom(r.normal(size=(m, m)).astype(np.float32), n / m, order=1) * a for m, a in ((8, .5), (32, .35), (128, .25))); col = C[i] * (1 + .10 * cloud)[..., None] * (.55 + .45 * ao)[..., None]; N = np.where((i > 0)[..., None], L("nrm"), np.array([0, 0, 1], np.float16)).astype(np.float32); p = P[i]
        png("T_Hero_%s_BaseColor" % s, np.maximum(col, .11)); png("T_Hero_%s_Normal" % s, N * .5 + .5); png("T_Hero_%s_MaskMap" % s, np.stack([p[..., 1], ao, p[..., 2], np.clip(1 - p[..., 0] + .05 * cloud, 0, 1)], -1)); print("textures", s, flush=True)
    # hair: eight cards side by side, root below; eyes: a disc seen from the front
    m = 512; x = np.arange(m) / m; y = np.arange(m)[:, None] / m; a = np.zeros((m, m), np.float32); v = np.zeros((m, m), np.float32)
    for c in range(8):
        for _ in range(46): x0 = (c + r.uniform(.10, .90)) / 8; bend = r.normal(0, .006); end = r.uniform(.6, 1.0); w = r.uniform(.0012, .0028) * (1 - .6 * y / end); d = np.exp(-((x[None] - x0 - bend * y ** 2) / w) ** 2) * (y < end); a = np.maximum(a, d); v = np.where(d > .4, r.uniform(.7, 1.35), v)
    v = np.where(v == 0, 1, v); png("T_Hero_Hair_BaseColor", np.concatenate([hx("#2a2422")[None, None] * v[..., None], np.clip(a * 1.3, 0, 1)[..., None]], -1))
    m = 512; g = (np.arange(m) + .5) / m * 2 - 1; q = np.hypot(g[None], g[:, None]) * .55 * np.pi; th = np.arctan2(g[:, None], g[None]); fib = .5 + .5 * np.sin(th * 60 + 4 * np.sin(th * 7)); iris = step(.50, .46, q); pup = step(.17, .15, q); rim = np.exp(-((q - .47) / .05) ** 2); sc = hx("#c9bda9") * (1 - .25 * step(.6, 1.6, q))[..., None]; ic = hx("#5b6660") * (.75 + .5 * fib * step(.15, .4, q))[..., None]; c = sc * (1 - iris[..., None]) + ic * iris[..., None]; c = c * (1 - .7 * rim)[..., None] * (1 - pup)[..., None] + .01; png("T_Hero_Eye_BaseColor", c)
    # weaves in the format of HDRP: R brightness, G normal y, B smoothness, A normal x
    m = 512; u = np.arange(m) / m * 2 * np.pi; ux, uy = u[None], u[:, None]; base = lambda h, k: (np.gradient(np.pad(h, 1, mode="wrap"), axis=1)[1:-1, 1:-1] * -k, np.gradient(np.pad(h, 1, mode="wrap"), axis=0)[1:-1, 1:-1] * -k); fuzz = np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(m, m))) * np.exp(-(np.hypot(np.fft.fftfreq(m)[None], np.fft.fftfreq(m)[:, None]) * m / 60) ** 2))); fuzz /= fuzz.std()
    W = dict(Wool=.5 * fuzz, Lining=np.sin(ux * 40 + uy * 40) + .2 * fuzz, Linen=np.where((np.floor(ux / np.pi * 20) + np.floor(uy / np.pi * 20)) % 2 < 1, np.abs(np.sin(ux * 20)), np.abs(np.sin(uy * 20))) * 2 + .25 * fuzz, Tweed=np.sin(ux * 24 + 24 * np.abs(((uy / np.pi * 4) % 2) - 1) * np.pi / 4) + .3 * fuzz, Knit=np.sin(ux * 16) * np.cos(uy * 24 + 2 * np.abs(np.sin(ux * 8))) * 1.4 + .2 * fuzz, Leather=.35 * fuzz, Suede=.4 * fuzz)
    for k, h in W.items(): gx, gy = base(h, .9); h = (h - h.mean()) / h.std(); png("T_Detail_" + k, np.stack([.5 + .06 * h, np.clip(gy, -1, 1) * .5 + .5, np.full_like(h, .5), np.clip(gx, -1, 1) * .5 + .5], -1))


if __name__ == "__main__":
    a = sys.argv[1:] or ["chains", "zones", "clips", "textures"]; os.makedirs(OUT, exist_ok=True); B = chains() if {"chains", "zones"} & set(a) else None
    if "zones" in a: zones(B)
    if "clips" in a: clips()
    if "textures" in a: textures()
