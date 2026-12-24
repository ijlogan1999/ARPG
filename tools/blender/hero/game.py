"""From the builders' parts to game meshes. Every part gets a light mesh (LOD0) and a dense one (HI) that share one flat layout in metres.

python game.py a|under|tweed ...   -> hero/work/game/parts_<set>.npz     (needs head.py, hero.py and unwrap.npz to be up to date)

A sheet of cloth is a middle surface with a thickness: outside, a rounded edge along everything that is a real edge, and an inside only where it can
be seen. Straps are sheets too. Threads, wires and links are tubes; identical ones share one place in the texture.
"""
import sys, os, time
import numpy as np
from scipy.spatial import cKDTree
import rig, tailor as T, figure as f, hero, boots
from sculpt import smoothstep
OUT = os.path.join(T.WORK, "game"); os.makedirs(OUT, exist_ok=True)
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

# ------------------------------------------------------------------------------------------------ what the builders knew about their shapes
RIB, CLO, LAST = {}, {}, []
_ribbon, _closed, _put = hero.Hero.ribbon, hero.closed, f.Parts.put


def ribbon(s, name, C, N, w, th, *a, up=None, **k):
    V, F = _ribbon(s, None, C, N, w, th, *a, up=up, **k); RIB[id(V)] = (V, np.array(C, float), np.broadcast_to(np.asarray(N, float), np.shape(C)).copy(), np.broadcast_to(np.asarray(w, float), (len(C),)).copy(), th, up)
    if name: s.P.put(name, V, F, k.get("col", a[0] if a else hero.LEATHER), 0, 0, k.get("rough", a[1] if len(a) > 1 else .5), 0, 1)
    return V, F


def closed(G):
    X, F = _closed(G); CLO[id(X)] = (X, G.copy()); return X, F


def put(s, name, V, *a, **k):
    r = s.__dict__.setdefault("shape", {}); r.pop(name, None)
    if id(V) in RIB: r[name] = ("ribbon", *RIB[id(V)][1:])
    if id(V) in CLO: r[name] = ("closed", CLO[id(V)][1])
    return _put(s, name, V, *a, **k)


hero.Hero.ribbon, hero.closed, f.Parts.put = ribbon, closed, put
import gear
gear.closed = closed
import plain
plain.closed = closed


# ------------------------------------------------------------------------------------------------ meshes
class Mesh:
    """Triangles or quads with own vertices for every corner in the layout: V points, N normals, U layout in metres, I island, W same number = same point."""
    def __init__(s): s.p = {k: [] for k in "VNUIWF"}; s.n = 0; s.w = 0

    def add(s, V, N, U, I, F, W=None):
        V = np.asarray(V, float); n = len(V); W = np.arange(n) if W is None else np.asarray(W); I = np.broadcast_to(I, (n,)); F = np.asarray(F)
        F = np.concatenate([F, F[:, 2:3]], 1) if F.shape[1] == 3 else F; i0 = s.n; w0 = s.w
        for k, a in zip("VNUIWF", (V, N, U, I, W + w0, F + i0)): s.p[k].append(np.asarray(a))
        s.n += n; s.w += int(W.max()) + 1 if n else 0; return i0

    def done(s):
        if not s.n: return None
        d = {k: np.concatenate(v) for k, v in s.p.items()}; d["F"] = tris(d["V"], d["F"]); u = np.unique(d["F"]); m = np.full(len(d["V"]), -1); m[u] = np.arange(len(u))
        for k in "VNUIW": d[k] = d[k][u]
        d["F"] = m[d["F"]]; return d


def tris(V, Q):
    """Quads cut along the shorter diagonal."""
    t = Q[:, 2] == Q[:, 3]; a = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1) <= np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1); L = [Q[t][:, :3], Q[~t & a][:, [0, 1, 2]], Q[~t & a][:, [0, 2, 3]], Q[~t & ~a][:, [0, 1, 3]], Q[~t & ~a][:, [1, 2, 3]]]; F = np.concatenate(L)
    A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); return F[A > 1e-13]


def normals(V, F, W):
    """Area weighted normals, the same on both sides of a seam."""
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3 if F.shape[1] > 3 else 0]] - V[F[:, 1]]) if F.shape[1] > 3 else np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.zeros((W.max() + 1, 3))
    for k in range(F.shape[1]): np.add.at(A, W[F[:, k]], n)
    return un(A)[W]


def edges(F, W):
    """All face edges (a, b) in face order, and how many faces share each of them."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); fi = np.tile(np.arange(len(F)), 4); k = np.sort(W[E], 1); ok = k[:, 0] != k[:, 1]; _u, inv, c = np.unique(k, axis=0, return_inverse=True, return_counts=True); return E, fi, np.where(ok, c[inv.ravel()], 9)


class Sheet:
    """Middle surface: V, layout U, islands I, quads F (looking outward), welds W, thickness t, edge radius b; keep: faces that are really there."""
    def __init__(s, V, U, I, F, W, t, b=None, keep=None, rim=True):
        s.V, s.U, s.I, s.F, s.W, s.t, s.b = V, U, I, F, W, t, t / 2 if b is None else min(b, t / 2); s.N = normals(V, F, W); s.keep = np.ones(len(F), bool) if keep is None else keep; s.rim = rim
        s.E, s.Ef, s.Ec = edges(F, W)

    def profile(s, hi):
        """Edge seen from the side: (outward, height, angle of the normal, length so far)."""
        h, b = s.t / 2, s.b
        if s.t < 1e-6: return None
        if hi: n = 5 if b < h * .98 else 8; A = np.linspace(0, np.pi / 2, n); L = [(b * np.sin(a), h - b + b * np.cos(a), a) for a in A]; L += [(x, -y, np.pi - a) for x, y, a in L[::-1]]; L = L if b < h * .98 else L[:n] + L[n + 1:]
        elif b < h * .98: L = [(0, h, 0), (b, h - b, np.pi / 2), (b, b - h, np.pi / 2), (0, -h, np.pi)]
        elif s.t > .0026: L = [(0, h, 0), (b, 0, np.pi / 2), (0, -h, np.pi)]
        else: L = [(0, h, 0), (0, -h, 1.9)]  # the light edge of thin cloth looks sideways, never backward: it stays as bright as the cloth
        L = np.array(L); d = np.append(0, np.cumsum(np.linalg.norm(np.diff(L[:, :2], axis=0), axis=1))); d = d * (np.pi / 2 if len(L) == 2 else 1.0); return np.column_stack([L, d])

    def build(s, M, hi=False, inner=None, inI=None, only=None):
        """Outside and edges into M; inner: mask of the faces whose inside is built too, on the islands inI (mirrored layout)."""
        F = s.F[s.keep if only is None else s.keep & only]; P = s.V + s.N * (s.t / 2); R = s.profile(hi) if s.rim else None; e = s.E[(s.Ec == 1) & s.keep[s.Ef]]; ef = s.Ef[(s.Ec == 1) & s.keep[s.Ef]]
        nW = s.W.max() + 1; vs, ns, us, is_, ws, fs = [P], [s.N], [s.U], [s.I], [s.W], [F]
        if R is not None and len(e):
            a, b = e.T; d = s.V[b] - s.V[a]; o = un(np.cross(d, s.N[a] + s.N[b])); O = np.zeros((nW, 3)); np.add.at(O, s.W[a], o); np.add.at(O, s.W[b], o); O = un(O); du = un(s.U[b] - s.U[a]); pu = np.stack([du[:, 1], -du[:, 0]], 1); c = s.U[s.F[ef]].mean(1) - s.U[a]; pu *= -np.sign((pu * c).sum(1))[:, None]
            Q = np.zeros((len(s.V), 2)); np.add.at(Q, a, pu); np.add.at(Q, b, pu); Q = un(Q); mt = np.ones(len(s.V)); q = np.maximum((Q[a] * pu).sum(1), .5); np.maximum.at(mt, a, 1 / q); np.maximum.at(mt, b, 1 / q); r = np.unique(e); k = np.full(len(s.V), -1); k[r] = np.arange(len(r)); prev = lambda i, z: i if z == 0 else len(s.V) + (z - 1) * len(r) + k[i]
            for z in range(1, len(R)):
                x, y, an, l = R[z]; w = s.W[r]; vs.append(s.V[r] + O[w] * x + s.N[r] * y); ns.append(un(O[w] * np.sin(an) + s.N[r] * np.cos(an)) if an < 3.1 else -s.N[r]); us.append(s.U[r] + Q[r] * (mt[r] * l)[:, None]); is_.append(s.I[r]); ws.append(w + nW * z); fs.append(np.stack([prev(b, z - 1), prev(a, z - 1), prev(a, z), prev(b, z)], 1))
        M.add(np.concatenate(vs), np.concatenate(ns), np.concatenate(us), np.concatenate(is_), np.concatenate(fs), np.concatenate(ws))
        if inner is not None:
            G = s.F[s.keep & inner][:, [0, 3, 2, 1]]; w = np.zeros(nW, bool); w[s.W[e]] = True; deep = 0 if hi else np.where(w[s.W], 0, max(.0022 - s.t, .0008))[:, None]  # cut along the same diagonals as the outside, and away from the edges a little deeper, so that neither side comes through the other
            if len(G): M.add(s.V - s.N * (s.t / 2 + deep), -s.N, s.U * [-1, 1], inI[s.I], G, s.W)


def up(a, cr=False, cc=False):
    """Twice the rows and columns through the same points; cr, cc: rows, columns are closed rings."""
    from scipy.ndimage import map_coordinates
    nr, nc = a.shape[:2]; p = 3; a = np.concatenate([a[-p:], a, a[:p + 1]]) if cr else np.concatenate([2 * a[:1] - a[p:0:-1], a, 2 * a[-1:] - a[-2:-p - 2:-1]]) if nr > p + 1 else np.concatenate([2 * a[:1] - a[1:2]] * 1 + [a] + [2 * a[-1:] - a[-2:-1]])
    o0 = p if (cr or nr > p + 1) else 1; a = np.concatenate([a[:, -p:], a, a[:, :p + 1]], 1) if cc else np.concatenate([2 * a[:, :1] - a[:, p:0:-1], a, 2 * a[:, -1:] - a[:, -2:-p - 2:-1]], 1) if nc > p + 1 else np.concatenate([2 * a[:, :1] - a[:, 1:2], a, 2 * a[:, -1:] - a[:, -2:-1]], 1); o1 = p if (cc or nc > p + 1) else 1
    q = np.meshgrid(np.arange(2 * nr if cr else 2 * nr - 1) / 2 + o0, np.arange(2 * nc if cc else 2 * nc - 1) / 2 + o1, indexing="ij"); return np.stack([map_coordinates(a[..., k], q, order=3, mode="nearest") for k in range(a.shape[2])], -1)


def bitten(E, Q, out, seed):
    """A cut edge as shears leave it: the points of the edge move along it so that two of them stand close together wherever the shears were set again. E: points, Q: the same points on the flat cloth."""
    from hero import bites
    l = np.append(0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))); k, a, b = bites(l[-1], seed); n = len(E); k = k[k < l[-1] - .012]; k = k[:n // 2] if len(k) > n // 2 else k; T_, h = [0.0], [a[0]]
    for j in range(1, len(k)): T_ += [k[j] - .0005, k[j] + .0005]; h += [b[j - 1], a[j]]
    T_.append(l[-1]); h.append(a[0]); i = []
    for t in T_: i.append(max(int(np.abs(l - t).argmin()), i[-1] + 1 if i else 0))
    for j in range(len(i)): i[j] = min(i[j], n - len(i) + j)
    i[0], i[-1] = 0, n - 1; s = np.interp(np.arange(n), i, T_); d = np.interp(np.arange(n), i, h); at = lambda A: np.stack([np.interp(s, l, A[:, c]) for c in range(A.shape[1])], 1); return at(E) + np.asarray(out, float) * d[:, None], at(Q)


def calm(X, cr=False, cc=False):
    """The points of a grid taken onto the smooth surface that Catmull-Clark makes of it: what every review picture shows. Edges only move along themselves."""
    X = np.array(X, float)
    for ax, ring in ((0, cr), (1, cc)):
        A = X if ax == 0 else X.transpose(1, 0, 2)
        if len(A) < 3: continue
        B = (np.roll(A, 1, 0) + 4 * A + np.roll(A, -1, 0)) / 6
        if not ring: B[0], B[-1] = A[0], A[-1]
        X = B if ax == 0 else B.transpose(1, 0, 2)
    return X


def thin(X, tol, lo=2, closed=False):
    """Which rows of a grid are needed so that straight lines between them stay within tol of all the others."""
    n = len(X); A = X.reshape(n, -1, X.shape[-1]); keep = {0, n - 1} if not closed else {0, n // 3, 2 * n // 3}
    B = np.concatenate([A, A[:1]]) if closed else A; m = len(B); k = sorted(keep | ({m - 1})); out = set(k)
    st = list(zip(k[:-1], k[1:]))
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        l = np.append(0, np.cumsum(np.linalg.norm(np.diff(B[a:b + 1], axis=0), axis=2).mean(1))); t = (l / max(l[-1], 1e-12))[1:-1, None, None]; e = np.linalg.norm(B[a + 1:b] - (B[a] * (1 - t) + B[b] * t), axis=2).max(1); j = int(e.argmax())
        if e[j] > tol: j = a + 1 + j; out.add(j); st += [(a, j), (j, b)]
    o = np.array(sorted(out))
    while len(o) < lo + 1 and len(o) < m: g = np.diff(o); j = int(g.argmax()); o = np.sort(np.append(o, (o[j] + o[j + 1]) // 2)) if g[j] > 1 else o; lo = lo if g[j] > 1 else 0
    return o[:-1] if closed else o


def components(F, n):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    a = np.concatenate([[q[0]] * (len(q) - 1) for q in F]) if not isinstance(F, np.ndarray) else np.repeat(F[:, 0], F.shape[1] - 1); b = np.concatenate([list(q[1:]) for q in F]) if not isinstance(F, np.ndarray) else F[:, 1:].ravel(); return cc(coo_matrix((np.ones(len(a)), (a, b)), (n, n)), False)


def grids(V, F):
    """Split a joined part into its pieces and find the grid each of them was made from: (index grid, rows closed, columns closed, other faces)."""
    n = len(V); k, l = components(F, n); F = [list(map(int, q)) for q in F]; own = [[] for _ in range(k)]
    for q in F: own[l[q[0]]].append(q)
    out = []
    for c in range(k):
        i = np.nonzero(l == c)[0]; b, m = i[0], len(i); Q = np.array([q for q in own[c] if len(q) == 4]) - b
        if m != i[-1] - b + 1 or not len(Q): out.append((i, None, None, own[c])); continue
        d = np.abs(Q - np.roll(Q, -1, 1)).ravel(); u, cn = np.unique(d, return_counts=True); ok = (u > 1) & (m % np.maximum(u, 1) == 0); nc = int(u[ok][cn[ok].argmax()]) if ok.any() else 0
        if not nc or m // nc < 2: out.append((i, None, None, own[c])); continue
        nr = m // nc; g = np.arange(m).reshape(nr, nc); has = lambda x: x in u and cn[u == x][0] > 1; cc_ = nc > 2 and has(nc - 1); cr_ = nr > 2 and has((nr - 1) * nc)
        A = np.concatenate([g, g[:1]]) if cr_ else g; A = np.concatenate([A, A[:, :1]], 1) if cc_ else A; q0 = {tuple(sorted(q)) for q in T.grid_faces(*A.shape) @ np.zeros((4, 4), int)} if 0 else {tuple(sorted(A.ravel()[q])) for q in T.grid_faces(*A.shape)}; rest = [q for q in own[c] if tuple(sorted(np.array(q) - b)) not in q0]; out.append((g + b, cr_, cc_, rest))
    return out


def arcs(X, closed=False):
    X = np.concatenate([X, X[:1]]) if closed else X; return np.append(0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1)))


# ------------------------------------------------------------------------------------------------ one set of parts
class Kit:
    def __init__(s, body): s.lo, s.hi, s.parts, s.isl, s.edge, s.decal, s.body = {}, {}, [], [], [], {}, body

    def island(s, name, dens=1.0): s.isl.append((name, float(dens))); return len(s.isl) - 1

    def border(s, I, U, kind):
        """Remember the outline of a pattern piece: kind per edge, 0 a real edge, 1 sewn to another piece, 2 only cut for the layout."""
        nr, nc = U.shape[:2]; S = ((U[0], kind[0]), (U[:, -1], kind[1]), (U[-1], kind[2]), (U[:, 0], kind[3]))
        for k, (p, q) in enumerate(S): l = arcs(p); s.edge.append(np.column_stack([np.full(len(p), I), p, l, np.broadcast_to(q, (len(p),)), np.full(len(p), k), np.full(len(p), l[-1])]))

    def close(s, name, L, H): s.parts.append(name); s.lo[name], s.hi[name] = L.done(), H.done()

    def sums(s): return {k: len(s.lo[k]["F"]) for k in s.parts}

    def outward(s, V, F):
        """+1 if the faces look away from the body."""
        n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); c = V[F].mean(1); d, i = s.body.t.query(c); o = c - s.body.V[i]; o = np.where((d < .004)[:, None], s.body.N[i], o); return 1 if (n * o).sum() >= 0 else -1

    def grid(s, name, X, t, L, H, tol=.0007, b=None, cc=False, ups=2, both=False, rim=True, dens=1.0, sign=None, rows=None, cols=None, P=None, I=None, keep=None, inner=None, idens=.5, lo=(2, 2), probe=None):
        """A single sheet given as a grid. cc: the columns close to a ring (cut open for the layout)."""
        X = np.asarray(X, float); X0 = np.concatenate([X, X[:, :1]], 1) if cc else X; P = T.flatten(X0) if P is None else P; I = s.island(name, dens) if I is None else I; F0 = T.grid_faces(*X0.shape[:2]); sg = sign or s.outward(X0.reshape(-1, 3), F0 if probe is None else F0.reshape(X0.shape[0] - 1, -1, 4)[slice(*probe)].reshape(-1, 4)); R = thin(X, tol, lo[0]) if rows is None else rows; C = thin(X.transpose(1, 0, 2), tol, lo[1], cc) if cols is None else cols; C = np.append(C, X.shape[1]) if cc else C; A, Pa = X, P
        for _ in range(ups): A = up(A, False, cc); Pa = up(Pa)
        A = np.concatenate([A, A[:, :1]], 1) if cc else A; Pa = Pa[:, :A.shape[1]]; k2 = 2 ** ups; J = s.island(name + ":in", dens * idens) if both or inner is not None else None
        def make(Y, Q, M, hi, kp):
            nr, nc = Y.shape[:2]; W = np.arange(nr * nc).reshape(nr, nc)
            if cc: W[:, -1] = W[:, 0]
            F = T.grid_faces(nr, nc); F = F if sg > 0 else F[:, ::-1]; Z = Sheet(Y.reshape(-1, 3), Q.reshape(-1, 2), np.full(nr * nc, I), F, W.ravel(), t, b, kp, rim); inn = None if J is None else (np.ones(len(F), bool) if both else inner(Z.V[F].mean(1))); Z.build(M, hi, inn, None if J is None else np.full(I + 1, J))
        kl = kh = None
        if keep is not None: kh = np.repeat(np.repeat(keep, k2, 0), k2, 1).ravel(); kl = np.array([[keep[a:b_, c:d].any() for c, d in zip(C[:-1], C[1:])] for a, b_ in zip(R[:-1], R[1:])]).ravel()
        make(X0[np.ix_(R, C)], P[np.ix_(R, C)], L, False, kl); make(A, Pa, H, True, kh); e = 2 if cc else 0; s.border(I, Pa, (0, e, 0, e)); return I

    def tube(s, name, X, cr, cc, caps, L, H, tol=.0004, ring=6, rows=None, ups=1, dens=1.0, I=None, cap=True, base=0.0, make_hi=True, V=None):
        """Something round: X (rows along it, columns round it)."""
        X = np.asarray(X, float); nr, nc = X.shape[:2]; cen = X.mean(1); l = arcs(cen, cr); circ = np.median([arcs(r, cc)[-1] for r in X]); new = I is None; I = s.island(name, dens) if new else I; a = arcs(X[nr // 2], cc); a = a / a[-1] * circ
        F0 = T.grid_faces(nr, nc + 1); X1 = np.concatenate([X, X[:, :1]], 1); o = (X1 - cen[:, None]).reshape(-1, 3); n = np.cross(X1.reshape(-1, 3)[F0[:, 2]] - X1.reshape(-1, 3)[F0[:, 0]], X1.reshape(-1, 3)[F0[:, 3]] - X1.reshape(-1, 3)[F0[:, 1]]); sg = 1 if (n * o[F0].mean(1)).sum() > 0 else -1
        def put_(Y, u, v, M):
            nr_, nc_ = Y.shape[:2]; W = np.arange(nr_ * nc_).reshape(nr_, nc_);
            if cc: W = np.concatenate([W, W[:, :1]], 1); Y = np.concatenate([Y, Y[:, :1]], 1)
            if cr: W = np.concatenate([W, W[:1]]); Y = np.concatenate([Y, Y[:1]])
            F = T.grid_faces(*W.shape); F = F if sg > 0 else F[:, ::-1]; W = W.ravel(); Y = Y.reshape(-1, 3); U = np.stack(np.meshgrid(u, -v - base), -1).reshape(-1, 2); M.add(Y, normals(Y, F, W), U, I, F, W)
        R = (thin(X, tol, 1, cr) if rows is None else np.unique(np.round(np.linspace(0, nr if cr else nr - 1, rows + (1 if cr else 0))).astype(int))[: rows if cr else None]); C = np.unique(np.round(np.arange(min(ring, nc)) * nc / min(ring, nc)).astype(int)) if cc else np.arange(nc); put_(X[np.ix_(R, C)], np.append(a[C], circ) if cc else a[C], np.append(l[R], l[-1]) if cr else l[R], L)
        A = X
        for _ in range(ups): A = up(A, cr, cc)
        if make_hi and new:
            m = 2 ** ups; ih = np.arange(A.shape[1] + (1 if cc else 0)) / m; vh = np.arange(A.shape[0] + (1 if cr else 0)) / m; put_(A, np.interp(ih, np.arange(len(a)), a), np.interp(vh, np.arange(len(l)), l), H)
        if cap and not cr:
            for e, q in ((0, X[0]), (-1, X[-1])): s.disc(name + ":cap", q, un(cen[e] - cen[1 if e == 0 else -2]), L, H, ring if cc else nc, dens)
        return I

    def disc(s, name, q, n, L, H, ring, dens=1.0):
        """Flat end of something."""
        c = q.mean(0); a = un(q[0] - c); a = un(a - n * (a @ n)); b = np.cross(n, a); I = s.island(name, dens)
        for M, k in ((L, min(ring, len(q))), (H, len(q))):
            p = q[np.unique(np.round(np.arange(k) * len(q) / k).astype(int))]; m = len(p); V = np.concatenate([p, [c]]); U = np.stack([(V - c) @ a, (V - c) @ b], 1); i = np.arange(m); F = np.stack([i, np.roll(i, -1), np.full(m, m)], 1); ar = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).sum(0) @ n; M.add(V, np.tile(n, (m + 1, 1)), U, I, F if ar > 0 else F[:, ::-1])

    def lathe(s, name, X, L, H, I=None, rings=4, ring=10, dens=1.0):
        """A button: X rings from the back to the middle of the face, laid out like a target."""
        nr, nc = X.shape[:2]; top = X[-1].mean(0); ax = un(np.cross(X[1, 5] - X[1, 0], X[1, 10 % nc] - X[1, 0])); ax *= np.sign(ax @ (top - X[0].mean(0))); rad = np.linalg.norm(X - X.mean(1, keepdims=True), axis=2).mean(1); hgt = (X.mean(1) - top) @ ax; pr = np.stack([rad, hgt], 1); l = arcs(np.concatenate([[[0, 0]], pr[::-1]]))[1:][::-1]; new = I is None; I = s.island(name, dens) if new else I
        def put_(R, C, M):
            Y = X[np.ix_(R, C)]; m, k = Y.shape[:2]; th = 2 * np.pi * np.asarray(C) / nc; U = np.concatenate([(l[R][:, None, None] * np.stack([np.cos(th), np.sin(th)], 1)[None]).reshape(-1, 2), [[0, 0]]]); V = np.concatenate([Y.reshape(-1, 3), [top + ax * .0002]]); i = np.arange(m * k).reshape(m, k); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); F = np.concatenate([F, np.stack([i[-1], np.roll(i[-1], -1), np.full(k, m * k), np.full(k, m * k)], 1)]); W = np.arange(len(V)); n = np.cross(V[F[0, 2]] - V[F[0, 0]], V[F[0, 3]] - V[F[0, 1]]); F = F if n @ (V[F[0]].mean(0) - X.mean((0, 1))) > 0 else F[:, ::-1]; F = np.where(F[:, :1] == F[:, 1:2], np.roll(F, -1, 1), F); M.add(V, normals(V, F, W), U, I, F, W)
        put_(np.unique(np.round(np.linspace(1, nr - 2, rings)).astype(int)), np.unique(np.round(np.arange(ring) * nc / ring).astype(int)), L)
        if new: put_(np.arange(nr), np.arange(nc), H)
        return I

    def prism(s, name, X, L, H, dens=1.0, tol=.0006, skip=(), flat=.60, lowrings=None):
        """A slab with a drawn outline (soles, heels, bags): the walls as a strip, top and bottom as they are."""
        nr, nc = X.shape[:2]; ax = un(np.cross(X[0, nc // 3] - X[0, 0], X[0, 2 * nc // 3] - X[0, 0])); cen = X.mean((0, 1)); C = thin(X.transpose(1, 0, 2), tol, 6, True); X1 = np.concatenate([X, X[:, :1]], 1); st = []
        for k in range(nr - 1): n = un(np.cross(X1[k, 1:] - X1[k, :-1], X[k + 1] - X[k])); st.append(np.abs(n @ ax).mean() > flat)
        grp, k = [], 0
        while k < nr - 1:
            j = k
            while j + 1 < nr - 1 and st[j + 1] == st[k]: j += 1
            grp.append((k, j + 1, st[k])); k = j + 1
        a = un(X[0, 0] - X[0].mean(0)); a = un(a - ax * (a @ ax)); b = np.cross(ax, a)
        for M, cs, hi in ((L, C, 0), (H, np.arange(nc), 1)):
            c1 = np.append(cs, nc); Wg = np.arange(nr * (len(cs))).reshape(nr, -1); Wg = np.concatenate([Wg, Wg[:, :1]], 1); allV, allF, allU, allI, allW, n0 = [], [], [], [], [], 0
            for gi, (r0, r1, fl) in enumerate(grp):
                if gi in skip: continue
                key = "%s:%d" % (name, gi); I = next((k for k, q in enumerate(s.isl) if q[0] == key), None); I = s.island(key, dens) if I is None else I; rows = np.arange(r0, r1 + 1); rows = rows if hi or lowrings is None else np.array([r for r in rows if r in lowrings or r in (r0, r1)]); Y = X1[np.ix_(rows, c1)]; W = Wg[rows]; m, k = Y.shape[:2]; F = T.grid_faces(m, k); V = Y.reshape(-1, 3); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
                sg = 1 if (n * (V[F].mean(1) - cen)).sum() > 0 else -1; F = F if sg > 0 else F[:, ::-1]; W = W.ravel()
                if fl:
                    U = np.stack([(V - cen) @ a, (V - cen) @ b], 1); e = 0 if r0 == 0 else m - 1 if r1 == nr - 1 else None
                    if e is not None: V = np.concatenate([V, [Y[e, :-1].mean(0)]]); U = np.concatenate([U, [[(V[-1] - cen) @ a, (V[-1] - cen) @ b]]]); W = np.append(W, 10 ** 6 + gi); i = np.arange(k - 1) + e * k; Q = np.stack([i, i + 1, np.full(k - 1, len(V) - 1), np.full(k - 1, len(V) - 1)], 1); nn = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]]).sum(0); Q = Q if nn @ (V[-1] - cen) > 0 else Q[:, [1, 0, 2, 3]]; F = np.concatenate([F, Q])
                else: u = arcs(Y.mean(0)); v = arcs(Y.mean(1)) * 0 + np.append(0, np.cumsum(np.linalg.norm(np.diff(Y, axis=0), axis=2).mean(1))); U = np.stack(np.meshgrid(u, -v), -1).reshape(-1, 2)
                allV.append(V); allU.append(U); allI.append(np.full(len(V), I)); allW.append(W); allF.append(F + n0); n0 += len(V)
            V, F, W = np.concatenate(allV), np.concatenate(allF), np.unique(np.concatenate(allW), return_inverse=True)[1]; M.add(V, normals(V, F, W), np.concatenate(allU), np.concatenate(allI), F, W)

    def garment(s, name, g, V, D, t, L, H, cul=None, step=1, inner=None, rim=True, dens=1.0, idens=.42, welded=None, faces=None, alias=None, soft=None, cuts=None):
        """A simulated garment. V: its final points before welding (or welded: after), cul: what cull() left of it, faces: the welded faces that exist, alias: uses the layout of that part."""
        n4 = int(max(D["F"].max(), 0)) + 2; key = lambda q: (np.sort(q, 1).astype(np.int64) @ np.array([1, n4, n4 ** 2, n4 ** 3], np.int64)); isl = lambda n: next(k for k, z in enumerate(s.isl) if z[0] == n)
        wm = weldmap(D, len(V)); X = V.copy(); ok = wm >= 0
        if welded is not None: X[ok] = welded[wm[ok]]
        if cul is not None: X[ok] = cul[2][wm[ok]]
        else:
            if welded is None: w = np.zeros((wm.max() + 1, 3)); c = np.zeros(wm.max() + 1); np.add.at(w, wm[ok], V[ok]); np.add.at(c, wm[ok], 1); X[ok] = (w / c[:, None])[wm[ok]]
        for p in g.panels.values(): X[p["id"]] = calm(X[p["id"]])
        X = mean(X, wm); lin = lambda a: np.stack([np.interp(np.arange(2 * len(a) - 1) / 2, np.arange(len(a)), a[:, k]) for k in range(a.shape[1])], 1); cut = {}
        for n, (out, seed) in (cuts or {}).items(): p = g.panels[n]; i = p["id"][-1]; cut[n] = bitten(X[i], np.asarray(p["P"][-1], float), out, seed)
        Gf, V2, W0 = g.fine; Gh = f.refine(Gf); Xf = np.zeros((Gf.n, 3)); Xh = np.zeros((Gh.n, 3))
        for n, p in g.panels.items():
            i = Gf.panels[n]["id"]; Xf[i] = V2[i] + f.up2(X[p["id"]] - W0[p["id"]])
            if soft:  # heavy cloth: only the broad part of what the fine pass found
                base = f.up2(X[p["id"]]); d = Xf[i] - base
                for _ in range(soft[1]): d[1:-1] = .25 * d[:-2] + .5 * d[1:-1] + .25 * d[2:]; d[:, 1:-1] = .25 * d[:, :-2] + .5 * d[:, 1:-1] + .25 * d[:, 2:]
                Xf[i] = base + soft[0] * d
        for n, (E, Q) in cut.items(): X[g.panels[n]["id"][-1]] = E; g.panels[n]["P"][-1] = Q; Xf[Gf.panels[n]["id"][-1]] = lin(E); Gf.panels[n]["P"][-1] = lin(Q); Gh.panels[n]["P"][-1] = lin(lin(Q))
        wf = weldmap(Gf.pack(), Gf.n); Xf = mean(Xf, wf)
        for n in g.panels: Xh[Gh.panels[n]["id"]] = f.up2(Xf[Gf.panels[n]["id"]])
        for n, (E, Q) in cut.items(): Xh[Gh.panels[n]["id"][-1]] = lin(lin(E))
        Dh = Gh.pack(); wh = weldmap(Dh, Gh.n); Xh = mean(Xh, wh); own = np.zeros(len(V), int); Il = np.zeros(len(V), int); Ih = np.zeros(Gh.n, int); Ul, Uh = np.zeros((len(V), 2)), np.zeros((Gh.n, 2)); Fl, Fh, Kl, Kh, side = [], [], [], [], []; F0 = D["F"]; st = {n: p["id"][0, 0] for n, p in g.panels.items()}; J = {}
        for n, p in g.panels.items():
            i, h = p["id"], Gh.panels[n]["id"]; I = s.island(name + "." + n, dens) if alias is None else isl(alias + "." + n); Il[i] = I; Ih[h] = I; Ul[i] = p["P"]; Uh[h] = Gh.panels[n]["P"]; nr, nc = i.shape; m = F0[(F0 >= i[0, 0]).all(1) & (F0 <= i[-1, -1]).all(1)]; g0 = T.grid_faces(nr, nc) + i[0, 0]; flip = len(m) > 0 and m[0].tolist() in [np.roll(q, k).tolist() for q in g0[(np.sort(g0, 1) == np.sort(m[0])).all(1)][:, ::-1] for k in range(4)]; there = np.isin(key(g0), key(m)).reshape(nr - 1, nc - 1)
            R = np.unique(np.append(np.arange(0, nr, step), nr - 1)); C = np.unique(np.append(np.arange(0, nc, step), nc - 1)); kp = there.copy()
            if cul is not None: go = np.append(cul[1], True)[wm[i]]; kp &= ~(go[:-1, :-1] & go[1:, :-1] & go[1:, 1:] & go[:-1, 1:])
            if faces is not None: kp &= np.isin(key(wm[g0] + 1), key(np.asarray(faces) + 1)).reshape(nr - 1, nc - 1)
            a = i[np.ix_(R, C)]; q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); Fl.append(q[:, ::-1] if flip else q); Kl.append(np.array([[kp[r0:r1, c0:c1].any() for c0, c1 in zip(C[:-1], C[1:])] for r0, r1 in zip(R[:-1], R[1:])]).ravel()); q = np.stack([h[:-1, :-1], h[1:, :-1], h[1:, 1:], h[:-1, 1:]], -1).reshape(-1, 4); Fh.append(q[:, ::-1] if flip else q); Kh.append(np.repeat(np.repeat(kp, 4, 0), 4, 1).ravel()); side.append((I, h))
        Fl, Fh, Kl, Kh = map(np.concatenate, (Fl, Fh, Kl, Kh)); wl = np.unique(wm, return_inverse=True)[1]; wH = np.unique(wh, return_inverse=True)[1]
        inI = np.full(len(s.isl) + len(g.panels) + 1, -1)
        if inner is not None:
            for n in g.panels: q = next(k for k, z in enumerate(s.isl) if z[0] == name + "." + n); inI[q] = s.island(name + "." + n + ":in", dens * idens)
        A = Sheet(X, Ul, Il, Fl, wl, t, keep=Kl, rim=rim); B = Sheet(Xh, Uh, Ih, Fh, wH, t, keep=Kh, rim=rim); inn = lambda Z: None if inner is None else inner(Z.V[Z.F].mean(1)); A.build(L, False, None if inner is None else np.zeros(len(Fl), bool), inI)
        if alias is not None: return
        B.build(H, True, inn(B), inI)
        if inner is not None:  # the inside of the light mesh is twice as coarse, but whole along the edges, and lies deep enough not to come through
            F2, Y = [], X - A.N * (t / 2); lim = np.zeros(len(X)); rimv = np.zeros(len(X), bool)
            for n, p in g.panels.items():
                i = p["id"]; nr, nc = i.shape; R = np.unique(np.append(np.arange(0, nr, 2), nr - 1)); C = np.unique(np.append(np.arange(0, nc, 2), nc - 1)); q0 = Fl[(Fl[:, 0] >= i[0, 0]) & (Fl[:, 0] <= i[-1, -1])][0]; r_, c_ = divmod(q0 - i[0, 0], nc); fl = c_[0] > c_[2]
                for v in (i[0], i[-1], i[:, 0], i[:, -1]): rimv[v] = True
                G = Y[i]; N = A.N[i]; B2 = np.zeros_like(G)
                for k in range(3): from scipy.interpolate import RegularGridInterpolator as RG; B2[..., k] = RG((R, C), G[np.ix_(R, C)][..., k])(np.stack(np.meshgrid(np.arange(nr), np.arange(nc), indexing="ij"), -1))
                e = np.maximum(((B2 - G) * N).sum(2) + .0020, 0); e[0] = e[-1] = e[:, 0] = e[:, -1] = 0
                for a, r in enumerate(R):
                    for b_, c in enumerate(C): r0, r1, c0, c1 = max(r - 2, 0), min(r + 3, nr), max(c - 2, 0), min(c + 3, nc); lim[i[r, c]] = e[r0:r1, c0:c1].max()
                for r0, r1 in zip(R[:-1], R[1:]):
                    for c0, c1 in zip(C[:-1], C[1:]):
                        P = [i[r0, c0]] + ([i[r0 + 1, 0]] if c0 == 0 and r1 - r0 == 2 else []) + [i[r1, c0]] + ([i[-1, c0 + 1]] if r1 == nr - 1 and c1 - c0 == 2 else []) + [i[r1, c1]] + ([i[r0 + 1, -1]] if c1 == nc - 1 and r1 - r0 == 2 else []) + [i[r0, c1]] + ([i[0, c0 + 1]] if r0 == 0 and c1 - c0 == 2 else []); P = P[::-1] if fl else P; s0 = next((k for k in range(len(P)) if not rimv[P[k]]), 0); P = P[s0:] + P[:s0]
                        for k in range(1, len(P) - 1): F2.append((P[0], P[k], P[k + 1]))
            F2 = np.array(F2); m = inner(X[F2].mean(1)); Y = Y - A.N * np.where(rimv, 0, lim)[:, None]; L.add(Y, -A.N, Ul * [-1, 1], inI[Il], F2[m][:, ::-1], wl)
        E, _f, c = edges(Fh, wH); k = np.sort(E, 1); kind = {}
        for (a, b), q in zip(k[c != 9], c[c != 9]): kind[(a, b)] = q
        for I, h in side:
            z = lambda l: np.array([(lambda q: 0 if q == 1 else 1)(kind.get((min(a, b), max(a, b)), 1)) for a, b in zip(l[:-1], l[1:])] + [0]); kk = []
            for l in (h[0], h[:, -1], h[-1], h[:, 0]): q = z(l); q[-1] = q[-2]; kk.append(q)
            s.border(I, Uh[h], kk)


def mean(X, w):
    ok = w >= 0; A = np.zeros((w.max() + 1, X.shape[1])); c = np.zeros(w.max() + 1); np.add.at(A, w[ok], X[ok]); np.add.at(c, w[ok], 1); Y = X.copy(); Y[ok] = (A / np.maximum(c, 1)[:, None])[w[ok]]; return Y


def weldmap(D, n):
    """Garment point -> number of the welded point, exactly as figure.weld does it (-1: not used)."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    q = D["sew"]; _k, l = cc(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (n, n)), False); r = np.full(l.max() + 1, n); np.minimum.at(r, l, np.arange(n)); r = r[l]; used = np.zeros(n, bool); used[D["F"].ravel()] = True; keep = np.unique(r[used]); m = np.full(n, -1); m[keep] = np.arange(len(keep)); return np.where(used, m[r], -1)


# ------------------------------------------------------------------------------------------------ which part is what
THREAD = ("lacing", "whip", "armstitch", "jthreads", "jtuckst", "LeftLaces", "RightLaces", "LeftOxLaces", "RightOxLaces", "bthreads")
DECAL = dict(pleatlow="coat", pleathigh="coat", beltholes="belttail", LeftEyelets="LeftBoot", RightEyelets="RightBoot", gloveslit="glove", LeftOxEyelets="LeftOxford", RightOxEyelets="RightOxford", satrivets="satband", jholes="jacket")
DECAL.update({"%sFacing%d" % (S, k): S + "Boot" for S in ("Left", "Right") for k in (-1, 1)})
SKIP = ("hair", "brow", "eyeLeft", "eyeRight", "body", "glove", "lhand")
low = lambda c: c[:, 2] < 1.055


def convert(P, K, only=None, SPEC={}):
    """Everything that is a grid, a tube or a strap."""
    shape = P.__dict__.get("shape", {})
    for k in list(P):
        if k in K.parts or k in SKIP or (only and k not in only): continue
        V, F, col, t, sub, *_r = P[k]; V = np.asarray(V, float); q = dict(SPEC.get(k, SPEC.get(k.rstrip("0123456789"), {}))); L, H = Mesh(), Mesh()
        if k in DECAL: K.decal[k] = (V, F, DECAL[k]); continue
        sh = shape.get(k)
        if sh and sh[0] == "ribbon":
            _n, C, N, w, th, up_ = sh; tg = un(np.gradient(C, axis=0)); B = un(np.cross(N, tg)) if up_ is None else np.broadcast_to(np.asarray(up_, float), C.shape); B = un(B - tg * (B * tg).sum(1)[:, None]); N2 = np.cross(tg, B); N2 *= np.sign((N2 * N).sum(1))[:, None]; x = np.linspace(-.5, .5, 5); X = C[:, None] + B[:, None] * (x[None, :, None] * w[:, None, None]) + (N2 * th / 2)[:, None]; F0 = T.grid_faces(*X.shape[:2]); n = np.cross(X.reshape(-1, 3)[F0[:, 2]] - X.reshape(-1, 3)[F0[:, 0]], X.reshape(-1, 3)[F0[:, 3]] - X.reshape(-1, 3)[F0[:, 1]]); sg = 1 if (n * np.repeat(N2[:-1], 4, 0)).sum() > 0 else -1
            K.grid(k, X, th, L, H, b=q.pop("b", min(.0011, th / 2)), sign=sg, cols=np.array([0, 4]), ups=q.pop("ups", 1), **{**dict(tol=.0006, both=k in ("satband",)), **q}); K.close(k, L, H); continue
        if sh and sh[0] == "closed":
            G = sh[1]; r = q.pop("split", int(np.argmin(np.abs(np.linspace(0, 1, len(G)) - .52)))); C = thin(G[:, :-1].transpose(1, 0, 2), q.get("tol", .0011), 8, True); C = np.append(C, G.shape[1] - 1)
            for a, b in ((0, r), (r, len(G) - 1)): Y = G[a:b + 1]; R = thin(Y, q.get("tol", .0011), 4); boot(K, k, Y, t, L, H, R, C, a == 0, b == len(G) - 1, q.get("dens", 1.0))
            K.close(k, L, H); continue
        if k in P.__dict__.get("sheet", {}):
            if np.ndim(P.__dict__["sheet"][k][1]) == 3: split_board(K, k, *P.__dict__["sheet"][k], L, H); K.close(k, L, H); continue
            X, th, b, sg = P.__dict__["sheet"][k]; K.grid(k, X, th, L, H, b=b, sign=sg, both=True, idens=1.0, **{**dict(tol=.0009, ups=1), **q}); g_ = grids(V, F)
            for i, cr, cc, rest in g_:
                if len(i) == 6: wedge(K, k, V[i], [[int(np.nonzero(i == a)[0][0]) for a in z] for z in rest], L, H)
            K.close(k, L, H); continue
        if k == "nib": nib(K, k, V, L, H); K.close(k, L, H); continue
        g_ = grids(V, F); first = None; ow = q.pop("own", 0)
        for i, cr, cc, rest in g_:
            if cr is None: print("  no grid:", k, len(i)); wedge(K, k, V[i], [[int(np.nonzero(i == a)[0][0]) for a in z] for z in rest], L, H); continue
            X = V[i]; nr, nc = i.shape; kind = q.get("kind")
            if kind is None: kind = "thread" if k in THREAD else "lathe" if cc and nr == 7 and nc == 20 else "sheet" if (t > 0 or not (cc and (rest or cr))) else "tube"
            if kind == "lathe": first = K.lathe(k, X, L, H, first if q.get("share", 1) else None, **{a: q[a] for a in ("rings", "ring", "dens") if a in q})
            elif kind == "thread":
                if first is None: j = max(range(len(g_)), key=lambda z: g_[z][0].shape[0] if g_[z][1] is not None else 0); Lx = Mesh(); first = K.tube(k, V[g_[j][0]], False, True, [], Lx, H, ring=q.get("ring", 3), rows=2, cap=False, dens=q.get("dens", 1.0))
                K.tube(k, X, cr, cc, [], L, H, ring=q.get("ring", 3), rows=min(q["rows"], nr) if q.get("rows", 5) else None, tol=q.get("tol", .0005), cap=False, I=first) if "rows" in q else K.tube(k, X, cr, cc, [], L, H, ring=q.get("ring", 3), rows=min(5, nr), cap=False, I=first)
            elif kind == "tube":
                if q.get("share") and first is not None: K.tube(k, X, cr, cc, rest, L, H, I=first, cap=False, **{a: q[a] for a in ("tol", "ring", "rows") if a in q})
                else: first = K.tube(k, X, cr, cc, rest, L, H, cap=q.get("cap", bool(rest)), **{a: q[a] for a in ("tol", "ring", "rows", "ups", "dens") if a in q})
            elif kind == "prism": K.prism(k, X, L, H, **{a: q[a] for a in ("tol", "skip", "dens", "flat", "lowrings") if a in q})
            else:
                if cr: X = X.transpose(1, 0, 2); cr, cc = cc, cr
                if sub: X = calm(X, False, cc)
                if ow or q.get("sign"): a_ = i[0, 0]; w_ = next(z for z in F if set(map(int, z)) == {int(i[0, 0]), int(i[1, 0]), int(i[1, 1]), int(i[0, 1])}); w_ = [int(z) for z in w_]; q["sign"] = 1 if w_[(w_.index(int(a_)) + 1) % 4] == int(T.grid_faces(nr, nc)[0][(list(T.grid_faces(nr, nc)[0]).index(0) + 1) % 4] + a_) else -1; q["sign"] *= -1 if ow < 0 else 1  # the builder's own winding, or with -1 the other way round
                cut = q.pop("cut", None); q.pop("kind", None)
                if cut is None: K.grid(k, X, t, L, H, cc=cc, **q); continue
                c_ = cut % nr; sg = K.outward(X.reshape(-1, 3), T.grid_faces(nr, nc)); K.grid(k, X[:c_ + 1], t, L, H, cc=cc, sign=sg, **q); K.grid(k + ":cuff", X[c_:], t, L, H, cc=cc, sign=-sg, **q)  # turned back on itself: what is seen there is the other side of the cloth
        K.close(k, L, H)


def nib(K, k, V, L, H, n=8):
    """The pen nib: two leaves of horn, thin, seen from both sides."""
    m = len(V) // 2
    for v in (V[:m], V[m:]): A, B = v[:m // 2].reshape(-1, n, 3), v[m // 2:].reshape(-1, n, 3); X = (A + B) / 2; F = T.grid_faces(*X.shape[:2]); Y = X.reshape(-1, 3); s = np.sign((np.cross(Y[F[:, 2]] - Y[F[:, 0]], Y[F[:, 3]] - Y[F[:, 1]]).sum(0)) @ (A - B).reshape(-1, 3).mean(0)); K.grid(k, X, .0006, L, H, b=.0003, sign=int(s), both=True, tol=.00022, ups=1, dens=2.0, idens=1.0)


def split_board(K, k, GO, GI, GM, q, L, H, tol=.0009):
    """A board that broke: two faces of different height, the torn end between them, and the three sawn sides."""
    B = np.concatenate([GO, GI], 2).reshape(*GO.shape[:2], 2, 3); R = np.arange(len(GO)); C = thin(B.transpose(1, 0, 2, 3), tol, 4); o = GO.reshape(-1, 3).mean(0) - GI.reshape(-1, 3).mean(0); c = (GO.reshape(-1, 3).mean(0) + GI.reshape(-1, 3).mean(0)) / 2
    def face(name, X, rows, cols, away, dens=1.0):
        F = T.grid_faces(*X.shape[:2]); V = X.reshape(-1, 3); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); s = 1 if (n.sum(0) @ away if away is not None else (n * (V[F].mean(1) - c)).sum()) > 0 else -1; K.grid(name, X, 0.0, L, H, sign=s, rim=False, ups=0, rows=rows, cols=cols, dens=dens)
    face(k, GO, R, C, o); face(k + ":inside", GI, R, C, -o); face(k + ":break", np.stack([GO[-1], GM, GI[-1]]), np.arange(3), C, GM.mean(0) - GO[0].mean(0)); face(k + ":saw", np.stack([GO[0], GI[0]]), np.arange(2), C, GO[0].mean(0) - GM.mean(0)); face(k + ":end0", np.stack([GO[:, 0], GI[:, 0]]), np.arange(2), R, GO[:, 0].mean(0) - c); face(k + ":end1", np.stack([GO[:, -1], GI[:, -1]]), np.arange(2), R, GO[:, -1].mean(0) - c)


def boot(K, name, Y, t, L, H, R, C, tip, top, dens):
    """Half of a boot: the foot up to the instep, or the shaft. Cut open along the back."""
    I = K.island(name + (":foot" if tip else ":shaft"), dens); P = T.flatten(Y); A, Pa = Y, P
    for _ in range(1): A = up(A[:, :-1], False, True); A = np.concatenate([A, A[:, :1]], 1); Pa = up(Pa)
    for M, Z, Q, hi in ((L, Y[np.ix_(R, C)], P[np.ix_(R, C)], False), (H, A, Pa, True)):
        nr, nc = Z.shape[:2]; W = np.arange(nr * nc).reshape(nr, nc); W[:, -1] = W[:, 0]
        if tip: W[0] = W[0, 0]
        F = T.grid_faces(nr, nc); V = Z.reshape(-1, 3); c = np.repeat(Z.mean(1), nc, 0); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); F = F if (n * (V - c)[F].mean(1)).sum() > 0 else F[:, ::-1]; F = F[W.ravel()[F[:, 0]] != W.ravel()[F[:, 2]]]; S = Sheet(V, Q.reshape(-1, 2), np.full(nr * nc, I), F, W.ravel(), t if top else 0.0, rim=top)
        if top:  # only the top edge is an edge; the other end goes on in the other half
            e = S.E; lowr = (e // nc == 0).all(1); S.Ec = np.where(lowr, 2, S.Ec)
        else: S.V = S.V + S.N * t / 2
        S.build(M, hi)
    K.border(I, Pa, (2, 2, 0 if top else 2, 2))


def wedge(K, name, V, faces, L, H):
    """A few flat faces with hard corners."""
    c = V.mean(0)
    for q in faces:
        p = V[q]; n = un(np.cross(p[1] - p[0], p[2] - p[0])); n = n if n @ (p.mean(0) - c) > 0 else -n; a = un(p[1] - p[0]); b = np.cross(n, a); U = np.stack([(p - p[0]) @ a, (p - p[0]) @ b], 1); I = K.island(name + ":w", 1.0); m = len(q); F = np.stack([np.zeros(m - 2, int), np.arange(1, m - 1), np.arange(2, m)], 1); F = F if np.cross(p[1] - p[0], p[2] - p[0]) @ n > 0 else F[:, ::-1]
        for M in (L, H): M.add(p, np.tile(n, (m, 1)), U, I, F)


def save(K, name):
    o = dict(parts=np.array(K.parts), isl=np.array([i[0] for i in K.isl]), dens=np.array([i[1] for i in K.isl]), edge=np.concatenate(K.edge).astype(np.float32) if K.edge else np.zeros((0, 7), np.float32), decal=np.array(list(K.decal)), host=np.array([q[2] for q in K.decal.values()])); nl = nh = 0
    for k, (V, F, _h) in K.decal.items(): o[k + "|DV"] = np.asarray(V, np.float32); o[k + "|DF"] = tri_any(F)
    for k in K.parts:
        for q, D in (("L", K.lo[k]), ("H", K.hi[k])):
            if D is None: continue
            for a in "VNU": o[f"{k}|{q}{a}"] = D[a].astype(np.float32)
            for a in "IWF": o[f"{k}|{q}{a}"] = D[a].astype(np.int32)
            if "X" in D: o[f"{k}|{q}X"] = D["X"]
        nl += len(K.lo[k]["F"]); nh += len(K.hi[k]["F"]) if K.hi[k] else 0
    np.savez(os.path.join(OUT, name + ".npz"), **o); print(name, "parts", len(K.parts), "islands", len(K.isl), "LOD0", nl, "HI", nh)


def tri_any(F):
    return np.array([[q[0], q[i], q[i + 1]] for q in F for i in range(1, len(q) - 1)], np.int32)


if __name__ == "__main__":
    from gamespec import run
    for a in sys.argv[1:]: run(a)
