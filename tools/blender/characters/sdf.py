"""sdf.py - tiny signed-distance-field modeller + surface-nets mesher (numpy only).

Why: headless Blender has no sculpting, and metaballs are hard to control.
Bodies and garments are written as smooth CSG of analytic primitives
(round cones, ellipsoids, boxes), evaluated on a voxel grid and meshed with
naive surface nets.  Everything is deterministic and needs only numpy, so the
same scripts run on the cloud bpy module and on a desktop Blender.

Conventions: metres, Z up, character faces -Y, character's left = +X.
"""
import math
import numpy as np

F = np.float32
BIG = F(10.0)


# ----------------------------------------------------------------- math utils
def v3(p):
    return np.asarray(p, dtype=np.float64)


def rot_matrix(rx=0.0, ry=0.0, rz=0.0):
    """XYZ euler (degrees) -> 3x3 matrix (local -> world)."""
    rx, ry, rz = (math.radians(a) for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def _grid(xs, ys, zs):
    return xs[:, None, None], ys[None, :, None], zs[None, None, :]


# ----------------------------------------------------------------- primitives
class Prim:
    def bbox(self):
        raise NotImplementedError

    def eval(self, xs, ys, zs):
        raise NotImplementedError


class Sphere(Prim):
    def __init__(self, c, r):
        self.c, self.r = v3(c), float(r)

    def bbox(self):
        return self.c - self.r, self.c + self.r

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs - self.c[0], ys - self.c[1], zs - self.c[2])
        return np.sqrt(X * X + Y * Y + Z * Z) - F(self.r)


class Ellipsoid(Prim):
    """Approximate (IQ) ellipsoid distance; good enough near the surface."""

    def __init__(self, c, r, rot=None):
        self.c, self.r = v3(c), v3(r)
        self.R = None if rot is None else rot_matrix(*rot)

    def bbox(self):
        m = self.r.max() if self.R is not None else None
        e = np.full(3, m) if m is not None else self.r
        return self.c - e, self.c + e

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs - self.c[0], ys - self.c[1], zs - self.c[2])
        if self.R is not None:
            Rt = self.R.T.astype(F)
            X, Y, Z = (Rt[0, 0] * X + Rt[0, 1] * Y + Rt[0, 2] * Z,
                       Rt[1, 0] * X + Rt[1, 1] * Y + Rt[1, 2] * Z,
                       Rt[2, 0] * X + Rt[2, 1] * Y + Rt[2, 2] * Z)
        rx, ry, rz = (F(a) for a in self.r)
        k0 = np.sqrt((X / rx) ** 2 + (Y / ry) ** 2 + (Z / rz) ** 2)
        k1 = np.sqrt((X / (rx * rx)) ** 2 + (Y / (ry * ry)) ** 2 + (Z / (rz * rz)) ** 2)
        return k0 * (k0 - 1.0) / np.maximum(k1, F(1e-6))


class RoundCone(Prim):
    """Exact distance to a capsule with radius r1 at a and r2 at b (IQ)."""

    def __init__(self, a, b, r1, r2=None, squash=None):
        self.a, self.b = v3(a), v3(b)
        self.r1 = float(r1)
        self.r2 = float(r1 if r2 is None else r2)
        if abs(self.r1 - self.r2) >= np.linalg.norm(self.b - self.a):
            self.r2 = self.r1 - math.copysign(np.linalg.norm(self.b - self.a) * 0.99, self.r1 - self.r2)
        # squash: (axis_vector, factor) scales the field perpendicular to the cone
        self.squash = squash

    def bbox(self):
        r = max(self.r1, self.r2)
        if self.squash is not None:
            r = r / min(self.squash[1], 1.0)
        return np.minimum(self.a, self.b) - r, np.maximum(self.a, self.b) + r

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs - self.a[0], ys - self.a[1], zs - self.a[2])
        ba = (self.b - self.a)
        if self.squash is not None:
            ax = v3(self.squash[0])
            ax = ax / np.linalg.norm(ax)
            s = self.squash[1]
            # stretch space along ax by 1/s  => shape flattened along ax by s
            d = (X * ax[0] + Y * ax[1] + Z * ax[2]) * F(1.0 / s - 1.0)
            X, Y, Z = X + d * F(ax[0]), Y + d * F(ax[1]), Z + d * F(ax[2])
        l2 = float(ba @ ba)
        rr = self.r1 - self.r2
        a2 = l2 - rr * rr
        il2 = 1.0 / l2
        y = X * F(ba[0]) + Y * F(ba[1]) + Z * F(ba[2])
        z = y - F(l2)
        qx, qy, qz = X * F(l2) - F(ba[0]) * y, Y * F(l2) - F(ba[1]) * y, Z * F(l2) - F(ba[2]) * y
        x2 = qx * qx + qy * qy + qz * qz
        y2 = y * y * F(l2)
        z2 = z * z * F(l2)
        k = math.copysign(1.0, rr) * rr * rr * x2
        d1 = np.sqrt(x2 + z2) * F(il2) - F(self.r2)
        d2 = np.sqrt(x2 + y2) * F(il2) - F(self.r1)
        d3 = (np.sqrt(np.maximum(x2 * F(a2 * il2), 0)) + y * F(rr)) * F(il2) - F(self.r1)
        out = np.where(np.sign(z) * F(a2) * z2 > k, d1, np.where(np.sign(y) * F(a2) * y2 < k, d2, d3))
        return out.astype(F)


def Capsule(a, b, r):
    return RoundCone(a, b, r, r)


class Box(Prim):
    def __init__(self, c, half, rot=None, round=0.0):
        self.c, self.h = v3(c), v3(half)
        self.R = None if rot is None else rot_matrix(*rot)
        self.round = float(round)

    def bbox(self):
        e = np.full(3, np.linalg.norm(self.h)) if self.R is not None else self.h
        return self.c - e, self.c + e

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs - self.c[0], ys - self.c[1], zs - self.c[2])
        if self.R is not None:
            Rt = self.R.T.astype(F)
            X, Y, Z = (Rt[0, 0] * X + Rt[0, 1] * Y + Rt[0, 2] * Z,
                       Rt[1, 0] * X + Rt[1, 1] * Y + Rt[1, 2] * Z,
                       Rt[2, 0] * X + Rt[2, 1] * Y + Rt[2, 2] * Z)
        r = F(self.round)
        qx = np.abs(X) - F(self.h[0]) + r
        qy = np.abs(Y) - F(self.h[1]) + r
        qz = np.abs(Z) - F(self.h[2]) + r
        out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
        out = out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
        return out.astype(F)


class Plane(Prim):
    """Half space: negative where dot(n, p) < offset  (i.e. 'below' the plane)."""

    def __init__(self, n, offset):
        n = v3(n)
        self.n = n / np.linalg.norm(n)
        self.o = float(offset)

    def bbox(self):
        return np.full(3, -1e3), np.full(3, 1e3)

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs, ys, zs)
        return (X * F(self.n[0]) + Y * F(self.n[1]) + Z * F(self.n[2]) - F(self.o)).astype(F)


class EllipticCone(Prim):
    """Vertical tube whose elliptical cross-section is interpolated between
    rings [(z, cx, cy, rx, ry), ...] (z ascending).  Solid: negative inside.
    Approximate distance (scaled radial) - fine for skirts and coat tails."""

    def __init__(self, rings):
        self.rings = np.array(sorted(rings), dtype=np.float64)

    def bbox(self):
        r = self.rings
        lo = np.array([np.min(r[:, 1] - r[:, 3]), np.min(r[:, 2] - r[:, 4]), r[0, 0]])
        hi = np.array([np.max(r[:, 1] + r[:, 3]), np.max(r[:, 2] + r[:, 4]), r[-1, 0]])
        return lo, hi

    def eval(self, xs, ys, zs):
        r = self.rings
        zc = np.clip(zs, r[0, 0], r[-1, 0])
        cx = np.interp(zc, r[:, 0], r[:, 1]).astype(F)[None, None, :]
        cy = np.interp(zc, r[:, 0], r[:, 2]).astype(F)[None, None, :]
        rx = np.interp(zc, r[:, 0], r[:, 3]).astype(F)[None, None, :]
        ry = np.interp(zc, r[:, 0], r[:, 4]).astype(F)[None, None, :]
        X, Y, Z = _grid(xs, ys, zs)
        dx, dy = (X - cx) / rx, (Y - cy) / ry
        rad = np.sqrt(dx * dx + dy * dy)
        rmin = np.minimum(rx, ry)
        d = (rad - 1.0) * rmin
        dz = np.maximum(F(r[0, 0]) - Z, Z - F(r[-1, 0]))
        return np.maximum(d, dz).astype(F)


class Torus(Prim):
    """Torus in its local XY plane (axis = local Z), major radius R, tube r.
    sy scales the ring in local Y (elliptical rings for straps/links)."""

    def __init__(self, c, R, r, rot=None, sy=1.0):
        self.c, self.R, self.rr, self.sy = v3(c), float(R), float(r), float(sy)
        self.Rm = None if rot is None else rot_matrix(*rot)

    def bbox(self):
        e = self.R * max(1.0, self.sy) + self.rr
        return self.c - e, self.c + e

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs - self.c[0], ys - self.c[1], zs - self.c[2])
        if self.Rm is not None:
            Rt = self.Rm.T.astype(F)
            X, Y, Z = (Rt[0, 0] * X + Rt[0, 1] * Y + Rt[0, 2] * Z,
                       Rt[1, 0] * X + Rt[1, 1] * Y + Rt[1, 2] * Z,
                       Rt[2, 0] * X + Rt[2, 1] * Y + Rt[2, 2] * Z)
        q = np.sqrt(X * X + (Y / F(self.sy)) ** 2) - F(self.R)
        return (np.sqrt(q * q + Z * Z) - F(self.rr)).astype(F)


class VWedge(Prim):
    """V-shaped opening: |x| < w0 + slope * (z - z0) for z0 < z < z1 and y < y_max
    (slope > 0: widening upwards, slope < 0: widening downwards)."""

    def __init__(self, z0, z1, w0, slope, y_max, y_min=-1.0):
        self.z0, self.z1, self.w0, self.k, self.ym, self.yn = z0, z1, w0, slope, y_max, y_min

    def bbox(self):
        w = max(self.w0, self.w0 + self.k * (self.z1 - self.z0)) + 0.01
        return np.array([-w, self.yn, self.z0]), np.array([w, self.ym, self.z1])

    def eval(self, xs, ys, zs):
        X, Y, Z = _grid(xs, ys, zs)
        nrm = F(1.0 / np.sqrt(1 + self.k * self.k))
        a = (np.abs(X) - F(self.w0) - F(self.k) * (Z - F(self.z0))) * nrm
        b = np.maximum(F(self.z0) - Z, Z - F(self.z1))
        c = np.maximum(Y - F(self.ym), F(self.yn) - Y)
        return np.maximum(np.maximum(a, b), c).astype(F)


class Offset(Prim):
    """Another model, inflated by t (t>0 grows)."""

    def __init__(self, model, t):
        self.m, self.t = model, float(t)

    def bbox(self):
        a, b = self.m.bbox()
        return a - self.t, b + self.t

    def eval(self, xs, ys, zs):
        return self.m.eval(xs, ys, zs) - F(self.t)


def cut(point, normal):
    """Half-space keeping the side *against* the normal through point."""
    n = v3(normal)
    n = n / np.linalg.norm(n)
    return Plane(n, float(n @ v3(point)))


# ----------------------------------------------------------------- model
class Model(Prim):
    """Ordered CSG program. ops: ('add'|'sub'|'inter', prim, k) or ('offset', r) / ('shell', t)."""

    def __init__(self, name="model"):
        self.name = name
        self.ops = []

    def add(self, prim, k=0.0):
        self.ops.append(("add", prim, float(k)))
        return self

    def sub(self, prim, k=0.0):
        self.ops.append(("sub", prim, float(k)))
        return self

    def inter(self, prim, k=0.0):
        self.ops.append(("inter", prim, float(k)))
        return self

    def offset(self, r):
        self.ops.append(("offset", float(r)))
        return self

    def shell(self, t):
        self.ops.append(("shell", float(t)))
        return self

    def bbox(self):
        """Conservative bounds, evaluated in op order (an intersection only
        clips what was added before it)."""
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for op in self.ops:
            if op[0] == "add":
                a, b = op[1].bbox()
                lo, hi = np.minimum(lo, a - op[2]), np.maximum(hi, b + op[2])
            elif op[0] == "inter" and not isinstance(op[1], Plane):
                a, b = op[1].bbox()
                lo, hi = np.maximum(lo, a - op[2]), np.minimum(hi, b + op[2])
            elif op[0] == "offset":
                lo, hi = lo - max(op[1], 0.0), hi + max(op[1], 0.0)
            elif op[0] == "shell":
                lo, hi = lo - op[1], hi + op[1]
        return lo, hi

    def eval(self, xs, ys, zs):
        d = np.full((len(xs), len(ys), len(zs)), BIG, dtype=F)
        for op in self.ops:
            kind = op[0]
            if kind in ("add", "sub"):
                prim, k = op[1], op[2]
                a, b = prim.bbox()
                pad = k + 2.0 * _step(xs, ys, zs)
                sx = _range(xs, a[0] - pad, b[0] + pad)
                sy = _range(ys, a[1] - pad, b[1] + pad)
                sz = _range(zs, a[2] - pad, b[2] + pad)
                if sx is None or sy is None or sz is None:
                    continue
                p = prim.eval(xs[sx], ys[sy], zs[sz])
                blk = d[sx, sy, sz]
                if kind == "add":
                    d[sx, sy, sz] = smin(blk, p, k)
                else:
                    d[sx, sy, sz] = smax(blk, -p, k)
            elif kind == "inter":
                prim, k = op[1], op[2]
                d = smax(d, np.broadcast_to(prim.eval(xs, ys, zs), d.shape), k).astype(F)
            elif kind == "offset":
                d -= F(op[1])
            elif kind == "shell":
                d = np.abs(d) - F(op[1])
        return d


def _step(xs, ys, zs):
    st = 0.0
    for a in (xs, ys, zs):
        if len(a) > 1:
            st = max(st, float(a[1] - a[0]))
    return st


def _range(axis, lo, hi):
    i0 = int(np.searchsorted(axis, lo, side="left"))
    i1 = int(np.searchsorted(axis, hi, side="right"))
    if i1 <= i0:
        return None
    return slice(i0, i1)


# ----------------------------------------------------------------- mesher
def make_axes(lo, hi, h, symmetric_x=True):
    lo, hi = v3(lo) - 2 * h, v3(hi) + 2 * h
    axes = []
    for i in range(3):
        if i == 0 and symmetric_x:
            m = max(abs(lo[0]), abs(hi[0]))
            n = int(math.ceil(m / h))
            # grid points at (j + 0.5) * h so x = 0 is never sampled (mirror-exact)
            ax = (np.arange(-n, n) + 0.5) * h
        else:
            n = int(math.ceil((hi[i] - lo[i]) / h)) + 1
            ax = lo[i] + np.arange(n) * h
        axes.append(ax.astype(np.float64))
    return axes


def surface_nets(d, xs, ys, zs):
    """Naive surface nets. d: (nx,ny,nz) float field (negative inside).
    Returns verts (N,3) float64, quads (M,4) int (outward winding)."""
    d = d.astype(np.float32)
    # force a positive border so the surface is closed
    d[0, :, :] = np.maximum(d[0, :, :], 1e-3)
    d[-1, :, :] = np.maximum(d[-1, :, :], 1e-3)
    d[:, 0, :] = np.maximum(d[:, 0, :], 1e-3)
    d[:, -1, :] = np.maximum(d[:, -1, :], 1e-3)
    d[:, :, 0] = np.maximum(d[:, :, 0], 1e-3)
    d[:, :, -1] = np.maximum(d[:, :, -1], 1e-3)
    nx, ny, nz = d.shape
    inside = d < 0
    # active cells: corners not all equal
    c = (inside[:-1, :-1, :-1].astype(np.uint8) + inside[1:, :-1, :-1] + inside[:-1, 1:, :-1] + inside[:-1, :-1, 1:]
         + inside[1:, 1:, :-1] + inside[1:, :-1, 1:] + inside[:-1, 1:, 1:] + inside[1:, 1:, 1:])
    act = (c > 0) & (c < 8)
    ci, cj, ck = np.nonzero(act)
    n_act = len(ci)
    cflat = (ci.astype(np.int64) * (ny - 1) + cj) * (nz - 1) + ck  # sorted (C order)
    # corner values
    corners = {}
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1):
                corners[(a, b, e)] = d[ci + a, cj + b, ck + e].astype(np.float64)
    acc = np.zeros((n_act, 3))
    cnt = np.zeros(n_act)
    edges = []
    for b in (0, 1):
        for e in (0, 1):
            edges.append(((0, b, e), (1, b, e)))
            edges.append(((b, 0, e), (b, 1, e)))
            edges.append(((b, e, 0), (b, e, 1)))
    for p0, p1 in edges:
        d0, d1 = corners[p0], corners[p1]
        m = (d0 < 0) != (d1 < 0)
        t = np.where(m, d0 / np.where(m, d0 - d1, 1.0), 0.0)
        for ax in range(3):
            acc[:, ax] += np.where(m, p0[ax] + t * (p1[ax] - p0[ax]), 0.0)
        cnt += m
    loc = acc / np.maximum(cnt, 1)[:, None]
    h = np.array([xs[1] - xs[0], ys[1] - ys[0], zs[1] - zs[0]])
    verts = np.stack([xs[ci], ys[cj], zs[ck]], axis=1) + loc * h

    def cell_id(i, j, k):
        f = (i.astype(np.int64) * (ny - 1) + j) * (nz - 1) + k
        idx = np.searchsorted(cflat, f)
        return idx

    quads = []
    # x-edges between (i,j,k) and (i+1,j,k), j,k in [1, n-2]
    s0 = inside[:-1, 1:-1, 1:-1]
    s1 = inside[1:, 1:-1, 1:-1]
    ei, ej, ek = np.nonzero(s0 != s1)
    if len(ei):
        ej, ek = ej + 1, ek + 1
        q = np.stack([cell_id(ei, ej - 1, ek - 1), cell_id(ei, ej, ek - 1), cell_id(ei, ej, ek), cell_id(ei, ej - 1, ek)], 1)
        flip = ~inside[ei, ej, ek]
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    # y-edges: plane (z, x)
    s0 = inside[1:-1, :-1, 1:-1]
    s1 = inside[1:-1, 1:, 1:-1]
    ei, ej, ek = np.nonzero(s0 != s1)
    if len(ei):
        ei, ek = ei + 1, ek + 1
        q = np.stack([cell_id(ei - 1, ej, ek - 1), cell_id(ei - 1, ej, ek), cell_id(ei, ej, ek), cell_id(ei, ej, ek - 1)], 1)
        flip = ~inside[ei, ej, ek]
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    # z-edges: plane (x, y)
    s0 = inside[1:-1, 1:-1, :-1]
    s1 = inside[1:-1, 1:-1, 1:]
    ei, ej, ek = np.nonzero(s0 != s1)
    if len(ei):
        ei, ej = ei + 1, ej + 1
        q = np.stack([cell_id(ei - 1, ej - 1, ek), cell_id(ei, ej - 1, ek), cell_id(ei, ej, ek), cell_id(ei - 1, ej, ek)], 1)
        flip = ~inside[ei, ej, ek]
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    quads = np.concatenate(quads, 0) if quads else np.zeros((0, 4), np.int64)
    return verts, quads


def _eval_chunked(model, xs, ys, zs):
    d = np.empty((len(xs), len(ys), len(zs)), dtype=F)
    step = max(4, int(6e6 // (len(xs) * len(ys))))
    for z0 in range(0, len(zs), step):
        z1 = min(len(zs), z0 + step)
        d[:, :, z0:z1] = model.eval(xs, ys, zs[z0:z1])
    return d


def tight_bbox(model, h_coarse=0.02, bbox=None):
    lo, hi = model.bbox() if bbox is None else bbox
    lo, hi = np.maximum(lo, [-1.2, -0.8, -0.2]), np.minimum(hi, [1.2, 0.8, 2.3])
    xs, ys, zs = make_axes(lo, hi, h_coarse, False)
    d = _eval_chunked(model, xs, ys, zs)
    ii = np.nonzero(d < h_coarse)
    if len(ii[0]) == 0:
        return None
    lo = np.array([xs[ii[0].min()], ys[ii[1].min()], zs[ii[2].min()]]) - h_coarse
    hi = np.array([xs[ii[0].max()], ys[ii[1].max()], zs[ii[2].max()]]) + h_coarse
    return lo, hi


def mesh_model(model, h=0.005, bbox=None, symmetric_x=True, auto_bbox=True):
    if auto_bbox:
        bb = tight_bbox(model, max(h * 4, 0.012), bbox)
        if bb is None:
            return np.zeros((0, 3)), np.zeros((0, 4), np.int64)
        lo, hi = bb
    else:
        lo, hi = model.bbox() if bbox is None else bbox
    xs, ys, zs = make_axes(lo, hi, h, symmetric_x)
    d = _eval_chunked(model, xs, ys, zs)
    return surface_nets(d, xs, ys, zs)
