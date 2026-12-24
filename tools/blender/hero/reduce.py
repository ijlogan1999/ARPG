"""Fewer triangles, the same outline: points are pulled into a neighbour, cheapest first (quadric error), and never across a seam of the layout.

simplify(V, F, W, U, N, target, tol): V points (split at seams), F triangles, W number of the place of every point (points on a seam share it), U layout, N normals.
Only points that exist are used again, so layout, normals and weights of what is left stay exactly right. Returns the new triangles (numbers of old points).
rimw: how much more an open edge counts than the surface (a sleeve must still meet its glove from far away). lock: points that stay. maxlen: longest edge allowed at every point (joints need short ones to bend). tol: how far the surface may move (metres), uvtol: how far an edge of the layout may move (units of U).
"""
import heapq, json, os, sys, numpy as np


def simplify(V, F, W, U=None, N=None, target=0, tol=.0005, uvtol=1e9, lock=None, flat=.25, maxlen=None, rimw=1.0):
    V = np.asarray(V, float); F = np.asarray(F, int); W = np.unique(W, return_inverse=True)[1]; m = W.max() + 1; P = np.zeros((m, 3)); P[W] = V; f = W[F]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0]); F, f = F[ok], f[ok]; nf = len(F)
    # what kind of place a point is: 0 free, 1 on an open edge or a seam (moves along it only), 2 stays
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = len(V); k = np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1]); _u, inv, cn = np.unique(k, return_inverse=True, return_counts=True); single = cn[inv] == 1; se = e[single]
    ew = np.sort(W[e], 1); kw = ew[:, 0] * m + ew[:, 1]; _u, iw, cw = np.unique(kw, return_inverse=True, return_counts=True); many = cw[iw] > 2; kind = np.zeros(m, int); sw = np.unique(np.sort(W[se], 1), axis=0); deg = np.bincount(sw.ravel(), minlength=m); kind[deg > 0] = 1; kind[(deg != 2) & (deg > 0)] = 2; kind[W[e[many]].ravel()] = 2
    copies = [set() for _ in range(m)]
    for a in np.unique(F).tolist(): copies[W[a]].add(a)
    if lock is not None: kind[W[lock]] = 2
    c = np.array([len(q) for q in copies]); kind[(kind == 0) & (c > 1)] = 2; kind[c > 2] = 2; rim = {(a, b) for a, b in sw.tolist()} | {(b, a) for a, b in sw.tolist()}
    # quadrics: ten numbers a point, and their weight
    x = P[f]; nn = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]); ar = np.linalg.norm(nn, axis=1); nn /= np.maximum(ar, 1e-18)[:, None]; d = -(nn * x[:, 0]).sum(1); q4 = np.concatenate([nn, d[:, None]], 1); Q = np.zeros((m, 4, 4)); Wt = np.zeros(m); K = q4[:, :, None] * q4[:, None] * ar[:, None, None] / 2
    for j in range(3): np.add.at(Q, f[:, j], K); np.add.at(Wt, f[:, j], ar / 2)
    a, b = W[e[single, 0]], W[e[single, 1]]; own = np.tile(np.arange(nf), 3)[single]; t = P[b] - P[a]; ln = np.linalg.norm(t, axis=1); p = np.cross(t, nn[own]); p /= np.maximum(np.linalg.norm(p, axis=1), 1e-18)[:, None]; q4 = np.concatenate([p, -(p * P[a]).sum(1)[:, None]], 1); K = q4[:, :, None] * q4[:, None] * (ln ** 2 * np.where(cw[iw][single] == 1, rimw, 1.0))[:, None, None]
    for j in (a, b): np.add.at(Q, j, K)
    Fl = F.tolist(); fl = f.tolist(); alive = [True] * nf; inc = [set() for _ in range(m)]
    for i, t in enumerate(fl):
        for z in t: inc[z].add(i)
    Pl = P.tolist(); ver = [0] * m; gone = [False] * m; heap = []; left = nf; nbr = lambda u: {z for i in inc[u] for z in fl[i]} - {u}; h = np.append(P, np.ones((m, 1)), 1); tol2 = tol ** 2; ml = np.full(m, 1e9)
    if maxlen is not None: np.minimum.at(ml, W, np.asarray(maxlen, float))
    ml = (ml ** 2).tolist()

    def cost(u, v): q = Q[u] + Q[v]; return max(float(h[v] @ q @ h[v]), 0) / max(Wt[u] + Wt[v], 1e-18)

    def push(u):
        if kind[u] == 2: return
        for v in nbr(u):
            if kind[u] == 1 and (u, v) not in rim: continue
            w = cost(u, v)
            if w <= tol2: heapq.heappush(heap, (w + 1e-14 * ((P[u] - P[v]) ** 2).sum() * 1e2, u, v, ver[u], ver[v]))
    for u in range(m): push(u)

    def norm(a, b, c): ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]; return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx

    while heap and left > target:
        w, u, v, a, b = heapq.heappop(heap)
        if gone[u] or gone[v] or ver[u] != a or ver[v] != b: continue
        both = inc[u] & inc[v]; common = nbr(u) & nbr(v)
        if len(common) != len(both) or not both: continue  # would pinch the surface
        to = {}
        for i in both:
            t = Fl[i]; cu = next(z for z in t if W[z] == u); cv = next(z for z in t if W[z] == v)
            if to.setdefault(cu, cv) != cv: to = None; break
        if to is None or len(to) != len(copies[u]): continue
        if kind[u] == 1 and U is not None:  # the edge of the layout must stay a straight line there
            o = [z for z in nbr(u) if (u, z) in rim and z != v]
            if len(o) != 1: continue
            bad = False
            for i in inc[u]:
                t = Fl[i]; tw = fl[i]
                if o[0] in tw: cu = t[tw.index(u)]; co = t[tw.index(o[0])]; A, B, C = U[co], U[to[cu]], U[cu]; dx = B - A; l = np.hypot(*dx); bad |= l < 1e-9 or abs(dx[0] * (C[1] - A[1]) - dx[1] * (C[0] - A[0])) / l > uvtol
            if bad: continue
        flip = any(sum((Pl[v][j] - Pl[z][j]) ** 2 for j in range(3)) > min(ml[v], ml[z]) for z in nbr(u) - nbr(v) if z != v) if maxlen is not None else False
        for i in () if flip else inc[u] - both:
            t = fl[i]; A = [Pl[z] for z in t]; B = [Pl[v] if z == u else Pl[z] for z in t]; n0, n1 = norm(*A), norm(*B); l0 = (n0[0] ** 2 + n0[1] ** 2 + n0[2] ** 2) ** .5; l1 = (n1[0] ** 2 + n1[1] ** 2 + n1[2] ** 2) ** .5
            if l1 < 1e-12 or n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2] < flat * l0 * l1: flip = True; break
            lm = max(sum((B[p_][j] - B[q_][j]) ** 2 for j in range(3)) for p_, q_ in ((0, 1), (1, 2), (2, 0)))
            if l1 < .06 * lm and l1 / max(lm, 1e-18) < l0 / max(max(sum((A[p_][j] - A[q_][j]) ** 2 for j in range(3)) for p_, q_ in ((0, 1), (1, 2), (2, 0))), 1e-18): flip = True; break  # no needles
            if U is not None:
                T = [to.get(z, z) for z in Fl[i]]; a_, b_, c_ = (U[z] for z in Fl[i]); s0 = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0]); a_, b_, c_ = (U[z] for z in T); s1 = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0])
                if s0 * s1 <= 0: flip = True; break
        if flip: continue
        for i in both: alive[i] = False; left -= 1
        for i in both:
            for z in fl[i]: inc[z].discard(i)
        old = [z for z in nbr(u) if z != v]
        for i in inc[u]: Fl[i] = [to.get(z, z) for z in Fl[i]]; fl[i] = [v if z == u else z for z in fl[i]]; inc[v].add(i)
        for z in old:
            if (u, z) in rim: rim.discard((u, z)); rim.discard((z, u)); rim.add((v, z)); rim.add((z, v))
        rim.discard((u, v)); rim.discard((v, u)); inc[u] = set(); gone[u] = True; Q[v] += Q[u]; Wt[v] += Wt[u]; ver[v] += 1
        push(v)
        for z in nbr(v):
            if kind[z] != 2 and not (kind[z] == 1 and (z, v) not in rim):
                w = cost(z, v)
                if w <= tol2: heapq.heappush(heap, (w, z, v, ver[z], ver[v]))
    return np.array([t for t, a in zip(Fl, alive) if a], np.int32).reshape(-1, 3)


# ------------------------------------------------------------------------------------------------ the light meshes of a sheet
TOL = dict(head=.00014, arm=.0002, lhand=.0002, glove=.0003, coat=.0005, jacket=.0004, pshirt=.0004, jshirt=.0004, shirt=.0005, waistcoat=.0004, trousers=.0004, ptrousers=.0004, LeftBoot=.0004, RightBoot=.0004, LeftOxford=.0004, RightOxford=.0004, wrap=.0006, scollar=.0003, rsleeve=.0004,
           LeftSole0=.0003, RightSole0=.0003, LeftSole1=.0003, RightSole1=.0003, LeftOxSole0=.0003, RightOxSole0=.0003, LeftOxSole1=.0003, RightOxSole1=.0003, satchel=.0005, lapelLeft=.0004, lapelRight=.0004, jlapelLeft=.0004, jlapelRight=.0004, jcollar=.0004, cuff=.0004, stand=.0004, turnback=.0005, jpocketLeft=.0004, spine=.0004, turnupLeft=.0004, turnupRight=.0004, waistband=.0003, jturn=.0003)
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")
# joint: (how far round it, longest edge there)
BEND = dict(Hand=(.045, .013), LowerArm=(.075, .016), UpperArm=(.085, .022), Shoulder=(.05, .03), LowerLeg=(.10, .022), UpperLeg=(.12, .028), Foot=(.065, .017), Toes=(.045, .016), Neck=(.07, .018), Head=(.05, .018), Jaw=(.03, .010))


def lengths(P, skeleton):
    """Longest edge allowed at every point."""
    import re; o = np.full(len(P), .060)
    for b in skeleton:
        n = re.sub("^(Left|Right)", "", b["name"]); k = (.011, .0052) if n.startswith(FINGERS) else BEND.get(n)
        if k: d = np.linalg.norm(P - np.array(b["head"]), axis=1); o = np.minimum(o, k[1] + np.clip((d - k[0]) / k[0], 0, 1) * (.060 - k[1]))
    return o


def slim(path, skeleton, px=4096):
    """sheet_<name>.npz: the light mesh with as few triangles as its shape and its joints need."""
    D = dict(np.load(path)); F, P = D["LF"], D["LP"][D["LF"][:, 0]]; names = [str(n) for n in D["names"]]; out, X = [], []; ml = lengths(D["LV"], skeleton); said = []
    for j, n in enumerate(names):
        i = P == j; f, x = F[i], D["LX"][i]
        if n in TOL and len(f):
            lock = None
            if x.any(): from scipy.spatial import cKDTree; q = np.unique(f); d = cKDTree(D["LV"][np.unique(f[x])]).query(D["LV"][q])[0]; lock = q[d < 1e-6]
            g = f[~x]; r = simplify(D["LV"], g, D["LW"], D["LT"].astype(float), None, 0, TOL[n], .8 / px, lock, .25, ml); said.append("%s %d>%d" % (n, len(g), len(r))); f = np.concatenate([r, f[x]]); x = np.concatenate([np.zeros(len(r), bool), x[x]])
        out.append(f); X.append(x)
    F = np.concatenate(out); u, inv = np.unique(F, return_inverse=True); n0 = len(D["LF"])
    for k in ("LT", "LV", "LN", "LU", "LI", "LW", "LP"): D[k] = D[k][u]
    D["LF"] = inv.reshape(-1, 3).astype(np.int32); D["LX"] = np.concatenate(X); np.savez(path, **D); print("SLIM %-6s %6d > %6d  %s" % (os.path.basename(path)[6:-4], n0, len(F), ", ".join(said)))


if __name__ == "__main__":
    W_ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work")); S = json.load(open(os.path.join(W_, "rig", "skeleton.json"))); S = S if isinstance(S, list) else S["bones"]
    for a in sys.argv[1:]: slim(os.path.join(W_, "game", "sheet_%s.npz" % a), S)
