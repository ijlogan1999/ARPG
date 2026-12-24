"""Fewer triangles, the same outline: points are pulled into a neighbour, cheapest first (quadric error), and never across a seam of the layout.

simplify(V, F, W, U, N, target, tol): V points (split at seams), F triangles, W number of the place of every point (points on a seam share it), U layout, N normals.
Only points that exist are used again, so layout, normals and weights of what is left stay exactly right. Returns the new triangles (numbers of old points).
rimw: how much more an open edge counts than the surface (a sleeve must still meet its glove from far away). lock: points that stay. maxlen: longest edge allowed at every point (joints need short ones to bend). tol: how far the surface may move (metres), uvtol: how far an edge of the layout may move (units of U).
"""
import heapq, json, os, sys, numpy as np


def simplify(V, F, W, U=None, N=None, target=0, tol=.0005, uvtol=1e9, lock=None, flat=.25, maxlen=None, rimw=1.0, loose=None):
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
    lo = np.ones(m)
    if loose is not None: lo[:] = 1e9; np.minimum.at(lo, W, np.asarray(loose, float)); lo = np.where(lo > 1e8, 1.0, lo) ** 2  # how many times the tolerance a point may take
    ml = (ml ** 2).tolist(); NN = None if N is None else np.asarray(N, float).tolist()

    def cost(u, v): q = Q[u] + Q[v]; return max(float(h[v] @ q @ h[v]), 0) / max(Wt[u] + Wt[v], 1e-18) / lo[u]

    def push(u):
        if kind[u] == 2: return
        for v in nbr(u):
            if kind[u] == 1 and (u, v) not in rim: continue
            w = cost(u, v)
            if w <= tol2: heapq.heappush(heap, (w + 1e-14 * ((P[u] - P[v]) ** 2).sum() * 1e2, u, v, ver[u], ver[v]))
    for u in range(m): push(u)

    def norm(a, b, c): ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]; return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx

    def against(n, l, t): return max(.40 * l - min(n[0] * NN[z][0] + n[1] * NN[z][1] + n[2] * NN[z][2] for z in t), 0.0)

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
        black = 0.0
        for i in () if flip else inc[u] - both:
            t = fl[i]; A = [Pl[z] for z in t]; B = [Pl[v] if z == u else Pl[z] for z in t]; n0, n1 = norm(*A), norm(*B); l0 = (n0[0] ** 2 + n0[1] ** 2 + n0[2] ** 2) ** .5; l1 = (n1[0] ** 2 + n1[1] ** 2 + n1[2] ** 2) ** .5
            if l1 < 1e-12 or n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2] < flat * l0 * l1: flip = True; break
            if NN is not None: black += against(n1, l1, [to.get(z, z) for z in Fl[i]]) - against(n0, l0, Fl[i])
            lm = max(sum((B[p_][j] - B[q_][j]) ** 2 for j in range(3)) for p_, q_ in ((0, 1), (1, 2), (2, 0)))
            if l1 < .06 * lm and l1 / max(lm, 1e-18) < l0 / max(max(sum((A[p_][j] - A[q_][j]) ** 2 for j in range(3)) for p_, q_ in ((0, 1), (1, 2), (2, 0))), 1e-18): flip = True; break  # no needles
            if U is not None:
                T = [to.get(z, z) for z in Fl[i]]; a_, b_, c_ = (U[z] for z in Fl[i]); s0 = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0]); a_, b_, c_ = (U[z] for z in T); s1 = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0])
                if s0 * s1 <= 0: flip = True; break
        if not flip and black > 0:  # triangles against the directions of their own corners are black slits in the picture: a step may not make more of them than it takes away
            for i in both: n0 = norm(*(Pl[z] for z in fl[i])); black -= against(n0, (n0[0] ** 2 + n0[1] ** 2 + n0[2] ** 2) ** .5, Fl[i])
            flip = black > 1e-10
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


def apart(a, b, c, d):
    """Distance between the lines a-b and c-d as far as they are drawn."""
    u, v, w = b - a, d - c, a - c; A, B, C, D, E = u @ u, u @ v, v @ v, u @ w, v @ w; q = A * C - B * B; s = min(max((B * E - C * D) / q, 0.0), 1.0) if q > 1e-24 else 0.0; t = min(max((B * s + E) / max(C, 1e-24), 0.0), 1.0); s = min(max((B * t - D) / max(A, 1e-24), 0.0), 1.0); return float(np.linalg.norm(w + s * u - t * v))


def settle(V, F, N, U, skip=None, passes=6, low=.15, want=.30, gap=.0004):
    """Turns thin triangles that lie against their neighbours (a black slit in the picture) by swapping the edge they share with the neighbour. The surface may move by gap at most, otherwise the folded rim of a cuff or a collar would be cut off. V, N, U per point of F; faces of skip stay. Returns F and how many were bad before and after."""
    F = np.array(F, int); V, N, U = np.asarray(V, float), np.asarray(N, float), np.asarray(U, float); skip = np.zeros(len(F), bool) if skip is None else skip; Fl = [tuple(t) for t in F.tolist()]
    def dot(t): a, b, c = V[t[0]], V[t[1]], V[t[2]]; n = np.cross(b - a, c - a); m = N[list(t)].sum(0); return float(n @ m) / max(float(np.linalg.norm(n) * np.linalg.norm(m)), 1e-18)
    def lay(t): a, b, c = U[t[0]], U[t[1]], U[t[2]]; return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); m = N[F].sum(1); d = (n * m).sum(1) / np.maximum(np.linalg.norm(n, axis=1) * np.linalg.norm(m, axis=1), 1e-18); own = {}
    for i, t in enumerate(Fl):
        for q in range(3): own.setdefault((t[q], t[(q + 1) % 3]), []).append(i)
    todo = [i for i in np.nonzero((d < low) & ~skip)[0].tolist()]; n0 = len(todo); D = d.tolist()
    for _p in range(passes):
        done = 0
        for i in todo:
            if D[i] >= low: continue
            t, best = Fl[i], None
            for q in range(3):
                p0, p1, p2 = t[q], t[(q + 1) % 3], t[(q + 2) % 3]; o = [j for j in own.get((p1, p0), []) if j != i]
                if len(o) != 1 or skip[o[0]] or len(own[(p0, p1)]) != 1: continue
                j = o[0]; p3 = next(z for z in Fl[j] if z not in (p0, p1)); A, B = (p0, p3, p2), (p3, p1, p2)
                if p3 == p2 or (p2, p3) in own or (p3, p2) in own: continue
                s = lay(Fl[j]); da, db = dot(A), dot(B)
                if lay(A) * s <= 0 or lay(B) * s <= 0 or min(da, db) < want or apart(V[p0], V[p1], V[p2], V[p3]) > gap: continue
                if best is None or min(da, db) > best[0]: best = (min(da, db), j, A, B, da, db)
            if best is None: continue
            _w, j, A, B, da, db = best
            for k in (i, j):
                for q in range(3): own[(Fl[k][q], Fl[k][(q + 1) % 3])].remove(k)
            for k, T, w in ((i, A, da), (j, B, db)):
                Fl[k] = T; D[k] = w
                for q in range(3): own.setdefault((T[q], T[(q + 1) % 3]), []).append(k)
            own = own if done % 64 else {k: v for k, v in own.items() if v}; done += 1
        if not done: break
    return np.array(Fl, np.int32), n0, sum(1 for i in todo if D[i] < low)


def balance(V, F, N, W, P, on, limit=55.0, gain=4.0):
    """Directions of the points (of those that are on) in the middle of all faces round them. In a tight fold (lid, armpit) the fine model has a direction that belongs to one side only; the other side then turns black further than the relief can make good. Only for skin and glove: on straps and cuffs the narrow rim would get its light from the broad face. Returns N and how many places changed."""
    V, N = np.asarray(V, float), np.asarray(N, float).copy(); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); l = np.linalg.norm(n, axis=1); e = np.sqrt(np.max([((a - b) ** 2).sum(1), ((b - c) ** 2).sum(1), ((c - a) ** 2).sum(1)], 0)); ok = l > 5e-5 * e; n /= np.maximum(l, 1e-18)[:, None]
    g = np.unique(np.column_stack([np.asarray(W), np.asarray(P), np.round(N * 25)]).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); G = np.concatenate([g[F[ok, k]] for k in range(3)]); f = np.tile(np.nonzero(ok)[0], 3); o = np.argsort(G, kind="stable"); G, f = G[o], f[o]; st = np.searchsorted(G, np.arange(g.max() + 2)); first = np.unique(g, return_index=True)[1]; M = N[first] / np.maximum(np.linalg.norm(N[first], axis=1, keepdims=True), 1e-12); w = np.full(len(M), 1.0); np.minimum.at(w, G, (n[f] * M[G]).sum(1)); worst = np.degrees(np.arccos(np.clip(w, -1, 1))); k = 0
    for j in np.nonzero((worst > limit) & on[first])[0]:
        q = n[np.unique(f[st[j]:st[j + 1]])]; m = q.sum(0) + M[j]; m /= max(np.linalg.norm(m), 1e-12)
        for i in range(1, 80): m = m + (q[np.argmin(q @ m)] - m) / (i + 2); m /= max(np.linalg.norm(m), 1e-12)
        if np.degrees(np.arccos(np.clip((q @ m).min(), -1, 1))) < worst[j] - gain: M[j] = m; k += 1; N[g == j] = m
    return N.astype(np.float32), k


def spare(V, F, W, U, skip):
    """True for thin faces without any place in the layout that lie on top of others: they can go without leaving a hole."""
    w = np.asarray(W)[F]; k = lambda i, j: np.sort(np.stack([w[:, i], w[:, j]], 1), 1) @ [1 << 32, 1]; e = np.stack([k(0, 1), k(1, 2), k(2, 0)], 1); _u, inv, cn = np.unique(e, return_inverse=True, return_counts=True); many = (cn[inv].reshape(-1, 3) > 2).sum(1); a, b, c = (np.asarray(U, float)[F[:, q]] for q in range(3)); ar = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])); return (many >= 2) & (ar < 2e-9) & ~skip


# ------------------------------------------------------------------------------------------------ the light meshes of a sheet
TOL = dict(head=.00014, arm=.0002, lhand=.0002, glove=.0003, coat=.00056, jacket=.0004, pshirt=.00024, jshirt=.0004, shirt=.0005, waistcoat=.0004, trousers=.0004, ptrousers=.00024, LeftBoot=.0004, RightBoot=.0004, LeftOxford=.0004, RightOxford=.0004, wrap=.0006, scollar=.0003, rsleeve=.0004,
           LeftSole0=.0003, RightSole0=.0003, LeftSole1=.0003, RightSole1=.0003, LeftOxSole0=.0003, RightOxSole0=.0003, LeftOxSole1=.0003, RightOxSole1=.0003, satchel=.0005, lapelLeft=.0004, lapelRight=.0004, jlapelLeft=.0004, jlapelRight=.0004, jcollar=.0004, cuff=.0004, stand=.0004, turnback=.0005, jpocketLeft=.0004, spine=.0004, turnupLeft=.0004, turnupRight=.0004, waistband=.0003, jturn=.0003, boardL=.0004, boardR=.0004)
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")
# joint: (how far round it, longest edge there)
BEND = dict(Hand=(.060, .0095), LowerArm=(.075, .016), UpperArm=(.085, .022), Shoulder=(.05, .03), LowerLeg=(.10, .022), UpperLeg=(.12, .028), Foot=(.065, .017), Toes=(.045, .016), Neck=(.07, .018), Head=(.05, .018), Jaw=(.03, .010))


def lengths(P, skeleton):
    """Longest edge allowed at every point."""
    import re; o = np.full(len(P), .060)
    for b in skeleton:
        n = re.sub("^(Left|Right)", "", b["name"]); k = (.011, .0052) if n.startswith(FINGERS) else BEND.get(n)
        if k: d = np.linalg.norm(P - np.array(b["head"]), axis=1); o = np.minimum(o, k[1] + np.clip((d - k[0]) / k[0], 0, 1) * (.060 - k[1]))
    at = {b["name"]: np.array(b["head"]) for b in skeleton}
    for S in ("Left", "Right"): d = np.linalg.norm(P - .5 * (at[S + "ThumbIntermediate"] + at[S + "IndexProximal"]), axis=1); o = np.minimum(o, .0048 + np.clip((d - .020) / .015, 0, 1) * .055)  # the web of the thumb folds up in a fist
    return o


def sewn(V, F, W, P, X):
    """Weld numbers in which two open edges of one part that lie on the same points are one seam. As long as they were two, each side was made lighter for itself and fine slits opened between them (cheek, forearm, glove, sleeve)."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    W = np.unique(W, return_inverse=True)[1].ravel().astype(np.int64); q = np.unique(np.round(np.asarray(V, float) * 1e6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); f = F[~X]; a, b = f[:, [0, 1, 2]].ravel(), f[:, [1, 2, 0]].ravel()
    def groups(k): _u, inv, cn = np.unique(k, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); return inv, cn[inv]
    o = (groups(np.sort(np.stack([W[a], W[b]], 1), 1))[1] == 1) & (q[a] != q[b]); a, b = a[o], b[o]; g, cn = groups(np.column_stack([np.sort(np.stack([q[a], q[b]], 1), 1), P[a]])); o = cn == 2; a, b, g = a[o], b[o], g[o]; o = np.argsort(g, kind="stable"); a, b = a[o].reshape(-1, 2), b[o].reshape(-1, 2)
    if not len(a): return W, 0
    s = q[a[:, 0]] == q[a[:, 1]]; i, j = np.concatenate([a[:, 0], b[:, 0]]), np.concatenate([np.where(s, a[:, 1], b[:, 1]), np.where(s, b[:, 1], a[:, 1])]); n = int(W.max()) + 1; return connected_components(coo_matrix((np.ones(len(i)), (W[i], W[j])), (n, n)), False)[1][W].astype(np.int64), len(a)


def slim(path, skeleton, px=4096):
    """sheet_<name>.npz: the light mesh with as few triangles as its shape and its joints need."""
    D = dict(np.load(path)); F, P = D["LF"], D["LP"][D["LF"][:, 0]]; names = [str(n) for n in D["names"]]; out, X = [], []; inner = np.array([str(k).endswith(":in") for k in D["isl"]])[D["LI"]]; ml = lengths(D["LV"], skeleton) * np.where(inner, 1.5, 1.0); D["LW"], n1 = sewn(D["LV"], F, D["LW"], D["LP"], D["LX"]); said = ["seams closed along %d edges" % n1]
    for j, n in enumerate(names):
        i = P == j; f, x = F[i], D["LX"][i]
        if n in TOL and len(f):
            lock = None; mq = ml
            if n.startswith("board"):  # the fibres of a torn cover end in a row of points close below the break, not in slivers across the whole board
                from scipy.spatial import cKDTree
                b = np.nonzero(np.array([str(k) for k in D["isl"]])[D["LI"]] == n + ":break")[0]; q = np.unique(f); mq = ml.copy(); mq[q] = np.minimum(mq[q] if mq[q].max() > 0 else 1.0, .013 + 1.3 * cKDTree(D["LV"][b]).query(D["LV"][q])[0])
            if x.any(): from scipy.spatial import cKDTree; q = np.unique(f); d = cKDTree(D["LV"][np.unique(f[x])]).query(D["LV"][q])[0]; lock = q[d < 1e-6]
            g = f[~x]; r = simplify(D["LV"], g, D["LW"], D["LT"].astype(float), D["LN"], 0, TOL[n], .8 / px, lock, .25, mq, loose=np.where(inner, 2.6, 1.0)); said.append("%s %d>%d" % (n, len(g), len(r))); f = np.concatenate([r, f[x]]); x = np.concatenate([np.zeros(len(r), bool), x[x]])
        out.append(f); X.append(x)
    F = np.concatenate(out); X = [np.concatenate(X)]; dead = spare(D["LV"], F, D["LW"], D["LT"], X[0]); F, X = F[~dead], [X[0][~dead]]; F, b0, b1 = settle(D["LV"], F, D["LN"], D["LT"], X[0]); said.append("| slivers %d, now %d, %d taken out" % (b0, b1, dead.sum())); u, inv = np.unique(F, return_inverse=True); n0 = len(D["LF"])
    for k in ("LT", "LV", "LN", "LU", "LI", "LW", "LP"): D[k] = D[k][u]
    D["LF"] = inv.reshape(-1, 3).astype(np.int32); D["LN"], k = balance(D["LV"], D["LF"], D["LN"], D["LW"], D["LP"], np.isin(D["LP"], [j for j, n in enumerate(names) if n in ("head", "arm", "lhand", "glove")])); said.append("%d directions balanced" % k); D["LX"] = np.concatenate(X); np.savez(path, **D); print("SLIM %-6s %6d > %6d  %s" % (os.path.basename(path)[6:-4], n0, len(F), ", ".join(said)))


if __name__ == "__main__":
    W_ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work")); S = json.load(open(os.path.join(W_, "rig", "skeleton.json"))); S = S if isinstance(S, list) else S["bones"]
    for a in sys.argv[1:]: slim(os.path.join(W_, "game", "sheet_%s.npz" % a), S)
