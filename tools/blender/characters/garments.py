"""garments.py - period clothing & kit as SDF programs over the body.

Every garment is a list of parts (Model, material name, voxel size).  Most
fitted pieces are the body inflated by a few cm and clipped by half-spaces,
so they follow the anatomy exactly; skirts, coat tails, hat brims and props
are explicit shapes.  The garment meshes are skinned by weight transfer from
the body (rigid for hats/props, Hips-blended for skirts and coat tails).
"""
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np

from sdf import (Model, Sphere, Ellipsoid, RoundCone, Capsule, Box, Plane, EllipticCone, Torus,
                 Offset, cut, VWedge)


@dataclass
class Garment:
    name: str
    parts: List[Tuple[Model, str, float]]
    tris: int = 3000
    weights: tuple = ("transfer",)       # ("transfer",) | ("rigid", bone) | ("skirt", top_z, bottom_z, alpha)
    covers: float = 0.0                  # body faces within this distance (along normal) are deleted
    symmetric: bool = True
    smooth: int = 2
    xform: Optional[object] = None       # 4x4 numpy matrix applied after meshing
    layer: int = 0                       # draw/stack order (info only)
    mesh_fn: Optional[object] = None     # callable -> ready-made object (hard-surface kit)


class Ctx:
    def __init__(self, lm, body, body_obj=None):
        self.lm, self.body, self.body_obj = lm, body, body_obj
        self.s = lm.s
        self.hs = lm.s * lm.base["head_scale"]
        self._sections = {}

    def P(self, k, side="L"):
        return self.lm.p(k, side)

    def H(self, x, y, z):
        return self.lm.p("head") + np.array([x, y, z]) * self.hs

    def z(self, k):
        return float(self.lm.p(k)[2])

    def section(self, z, xmax=0.30):
        """Torso/legs cross-section of the body mesh at height z: (cx, cy, rx, ry)."""
        key = round(z, 4)
        if key in self._sections:
            return self._sections[key]
        v = self.body_verts
        sel = v[(np.abs(v[:, 2] - z) < 0.012) & (np.abs(v[:, 0]) < xmax * self.s)]
        lo, hi = sel.min(0), sel.max(0)
        out = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2)
        self._sections[key] = out
        return out

    # ---------------------------------------------------------------- cuts
    def wrists(self, inset=0.015):
        wx = abs(self.P("wrist")[0]) - inset * self.s
        return [Plane((1, 0, 0), wx), Plane((-1, 0, 0), wx)]

    def elbows(self, extra=0.03):
        ex = abs(self.P("elbow")[0]) + extra * self.s
        return [Plane((1, 0, 0), ex), Plane((-1, 0, 0), ex)]

    def armholes(self, extra=0.0):
        sx = abs(self.P("shoulder")[0]) + extra * self.s
        return [Plane((1, 0, 0), sx), Plane((-1, 0, 0), sx)]

    def neckline(self, front_drop=0.04, back=0.0, lift=0.0, offset=0.02, extra=0.008):
        """Region to SUBTRACT for a neck opening: a vertical column around the
        neck above a collar plane (lower at the front), plus everything above
        the chin.  (A plain plane would also shave the tops of the shoulders.)"""
        s = self.s
        nz = self.z("neck") + lift * s
        p0 = np.array([0, -0.08, nz - front_drop * s])
        p1 = np.array([0, 0.08, nz + 0.03 * s - back * s])
        d = p1 - p0
        n = np.array([0, -d[2], d[1]])
        n = n / np.linalg.norm(n)
        if n[2] > 0:
            n = -n
        nr = self.lm.r(self.lm.base["neck_r"]) + offset * s + extra * s
        col = Model("neckcol")
        c = self.P("neck") + np.array([0, -0.005, 0]) * s
        col.add(RoundCone(c - np.array([0, 0, 0.12]) * s, c + np.array([0, 0, 0.14]) * s, nr, nr * 1.05))
        col.inter(cut(p0, n))
        hole = Model("neckhole")
        hole.add(col)
        # everything from just under the (inflated) chin upwards
        hole.add(cut((0, 0, self.z("head") - 0.058 * self.hs), (0, 0, -1)))
        return hole

    def above(self, z):
        return cut((0, 0, z), (0, 0, -1))

    def below(self, z):
        return cut((0, 0, z), (0, 0, 1))


def shell(ctx, offset, cuts, adds=(), subs=(), k_add=0.02):
    m = Model("shell")
    m.add(Offset(ctx.body, offset * ctx.s))
    for c in cuts:
        if isinstance(c, Model):
            m.sub(c)
        else:
            m.inter(c)
    for p, k in adds:
        m.add(p, k)
    for p, k in subs:
        m.sub(p, k)
    return m


def tube(rings, t, z_lo, z_hi, subs=()):
    """Open elliptical tube (skirt / coat tail). rings: [(z,cx,cy,rx,ry)]."""
    r = sorted(rings)
    r = [(r[0][0] - 0.2,) + tuple(r[0][1:])] + r + [(r[-1][0] + 0.2,) + tuple(r[-1][1:])]
    m = Model("tube")
    m.add(EllipticCone(r))
    m.shell(t)
    m.inter(cut((0, 0, z_hi), (0, 0, 1)))
    m.inter(cut((0, 0, z_lo), (0, 0, -1)))
    for p, k in subs:
        m.sub(p, k)
    return m


def skirt_rings(ctx, z_top, z_bot, offset, flare, n=6, front_open=0.0, y_shift=0.0):
    cx, cy, rx, ry = ctx.section(z_top)
    rings = []
    for i in range(n):
        f = i / (n - 1)
        z = z_top + (z_bot - z_top) * f
        if i > 0 and z > ctx.z("hip_joint") - 0.05:
            _, cy2, rx2, ry2 = ctx.section(z)
            rx, ry, cy = max(rx, rx2), max(ry, ry2), cy2
        g = offset + flare * f ** 1.3
        rings.append((z, 0.0, cy + y_shift * f, rx + g, ry + g * 0.9))
    return rings


# ====================================================================== pieces
def trousers(ctx, mat, offset=0.012, top=None, bottom=None, h=0.004, tris=3000, baggy=0.0, name="Trousers"):
    top = top if top is not None else ctx.z("hips") + 0.07 * ctx.s
    bottom = bottom if bottom is not None else ctx.z("ankle") + 0.05 * ctx.s
    adds = []
    if baggy:
        for side in "LR":
            kn = ctx.P("knee", side)
            hj = ctx.P("hip_joint", side)
            adds.append((RoundCone(hj + (kn - hj) * 0.2, kn + np.array([0, 0, -0.15]) * ctx.s, 0.085 * ctx.s + baggy, 0.06 * ctx.s + baggy * 0.8), 0.03))
    m = shell(ctx, offset, [ctx.below(top), ctx.above(bottom)], adds=adds)
    if baggy:
        m.inter(ctx.below(top))
        m.inter(ctx.above(bottom))
    return Garment(name, [(m, mat, h)], tris=tris, covers=offset + 0.02, layer=1)


def shirt(ctx, mat, offset=0.008, hem=None, sleeves="wrist", h=0.004, tris=3000, name="Shirt", neck_lift=0.0,
          front_drop=0.03, cover=True):
    hem = hem if hem is not None else ctx.z("hips") + 0.02 * ctx.s
    cuts = [ctx.neckline(front_drop, lift=neck_lift, offset=offset), ctx.above(hem)]
    cuts += ctx.wrists(0.02) if sleeves == "wrist" else ctx.elbows(-0.02) if sleeves == "elbow" else ctx.armholes(0.01)
    m = shell(ctx, offset, cuts)
    return Garment(name, [(m, mat, h)], tris=tris, covers=(offset + 0.02) if cover else 0.0, layer=2)


def vest(ctx, mat, offset=0.016, hem=None, h=0.004, tris=1800, v_depth=0.12, name="Vest"):
    hem = hem if hem is not None else ctx.z("hips") + 0.02 * ctx.s
    cuts = [ctx.neckline(0.02, lift=-0.01, offset=offset), ctx.above(hem)] + ctx.armholes(-0.005)
    s = ctx.s
    uc = ctx.P("upper_chest")
    # V neck
    zt = ctx.z("neck") + 0.05 * s
    zb = zt - (0.16 + v_depth) * s
    subs = [(VWedge(zb, zt, 0.004 * s, 0.085 * s / max(zt - zb, 0.05), 0.0), 0.01)]
    m = shell(ctx, offset, cuts, subs=subs)
    return Garment(name, [(m, mat, h)], tris=tris, covers=0.0, layer=3)


def coat(ctx, mat, offset=0.024, hem_z=0.32, flare=0.10, open_front=0.05, sleeves=True, collar=0.0,
         lapels=False, h=0.0045, tris=8000, name="Coat", shoulder_pad=0.0, slit_from=None, cape=0.0,
         collar_mat=None, back_vent=True, reveal=None, v_bottom=None):
    s = ctx.s
    crotch = ctx.z("hip_joint") - 0.02 * s
    torso_cuts = [ctx.neckline(0.06 if open_front else 0.02, lift=0.005, offset=offset), ctx.above(crotch)]
    torso_cuts += ctx.wrists(0.025) if sleeves else ctx.armholes(0.012)
    adds = []
    if shoulder_pad:
        for side in "LR":
            sh = ctx.P("shoulder", side)
            sx = 1 if side == "L" else -1
            adds.append((Ellipsoid(sh + np.array([sx * -0.02, 0.0, 0.05]) * s, np.array([0.09, 0.075, 0.035]) * s + shoulder_pad), 0.04))
    subs = []
    uc = ctx.P("upper_chest")
    if open_front:
        # lapel V from the collar down to the button point, then open again below the waist
        zb = v_bottom if v_bottom is not None else ctx.z("spine") + 0.02 * s
        zt = ctx.z("neck") + 0.05 * s
        subs.append((VWedge(zb, zt, 0.004 * s, open_front * 2.2 * s / max(zt - zb, 0.1), 0.0), 0.01))
        subs.append((VWedge(crotch - 0.05, zb - 0.06 * s, open_front * 0.9 * s, -0.25, 0.0), 0.01))
    torso = shell(ctx, offset, torso_cuts, adds=adds, subs=subs)
    m = Model(name)
    m.add(torso)
    # skirt / tails
    z_top = ctx.z("hips") + 0.06 * s
    rings = skirt_rings(ctx, z_top, hem_z, offset * s + 0.004, flare * s, y_shift=0.02 * s)
    tsubs = []
    if open_front:
        sf = slit_from if slit_from is not None else z_top
        tsubs.append((Box(np.array([0, -0.35, (sf + hem_z) / 2 - 0.1]), np.array([open_front * s, 0.2, (sf - hem_z) / 2 + 0.1]), rot=(0, 0, 0)), 0.01))
        # widening opening towards the hem
        tsubs.append((RoundCone(np.array([0, -0.3, hem_z - 0.05]), np.array([0, -0.3, sf]), open_front * 2.2 * s, open_front * 0.4 * s), 0.02))
    if reveal:
        # gunslinger cut: the front panel on one side swept back to show the holster
        rx = 1 if reveal == "L" else -1
        tsubs.append((Box(np.array([rx * 0.17 * s, -0.17 * s, (z_top + hem_z) / 2 - 0.07]), np.array([0.10 * s, 0.17 * s, (z_top - hem_z) / 2 + 0.03]),
                          rot=(0, rx * 12, rx * -20)), 0.02))
    if back_vent:
        tsubs.append((Box(np.array([0, 0.3, hem_z + 0.12 * s]), np.array([0.012 * s, 0.2, 0.14 * s])), 0.005))
    tails = tube(rings, 0.0065 * s, hem_z, z_top + 0.02 * s, subs=tsubs)
    m.add(tails, 0.025 * s)
    parts = [(m, mat, h)]
    if collar:
        nz = ctx.z("neck")
        c = Model("collar")
        nr = ctx.lm.r(ctx.lm.base["neck_r"])
        c.add(EllipticCone([(nz - 0.06 * s, 0, 0.012 * s, nr + 0.05 * s, nr + 0.045 * s), (nz + collar * s, 0, 0.022 * s, nr + 0.035 * s + collar * 0.25, nr + 0.03 * s + collar * 0.25)]))
        c.shell(0.006 * s)
        c.inter(ctx.above(nz - 0.05 * s))
        c.inter(cut((0, 0, nz + collar * s - 0.01 * s), (0, 0, 1)))
        if open_front:
            c.sub(Box(np.array([0, -0.12, nz]), np.array([0.025 * s, 0.06, 0.2])), 0.01)
        parts.append((c, collar_mat or mat, 0.0035))
    if cape:
        # trench storm-cape over the shoulders (wedge silhouette)
        cp = Model("cape")
        uz = ctx.z("upper_chest")
        cp.add(Offset(ctx.body, offset * s + 0.018 * s))
        cp.inter(ctx.below(ctx.z("neck") + 0.03 * s))
        cp.inter(ctx.above(uz - cape * s))
        sx = abs(ctx.P("shoulder")[0]) + 0.10 * s
        cp.inter(Plane((1, 0, 0), sx))
        cp.inter(Plane((-1, 0, 0), sx))
        cp.sub(Offset(ctx.body, offset * s + 0.006 * s), 0.0)
        if open_front:
            cp.sub(Box(uc + np.array([0, -0.18, -0.02]) * s, np.array([0.07, 0.09, 0.2]) * s), 0.03)
        parts.append((cp, mat, 0.0035))
    if lapels and open_front:
        lp = Model("lapels")
        zt = ctx.z("neck") - 0.01 * s
        zb = (v_bottom if v_bottom is not None else ctx.z("spine") + 0.02 * s) + 0.02 * s
        for side in (1, -1):
            fy_t = ctx.section(zt - 0.06 * s)[1] - ctx.section(zt - 0.06 * s)[3] - offset * s
            fy_b = ctx.section(zb)[1] - ctx.section(zb)[3] - offset * s
            a = np.array([side * (open_front * 2.2 + 0.03) * s, fy_t - 0.002, zt - 0.05 * s])
            b = np.array([side * 0.012 * s, fy_b - 0.002, zb])
            lp.add(RoundCone(a, b, 0.026 * s, 0.006 * s, squash=((0, 1, 0), 0.18)), 0.006)
        lp.sub(Offset(ctx.body, offset * s - 0.004), 0.0)
        parts.append((lp, collar_mat or mat, 0.0025))
    return Garment(name, parts, tris=tris, weights=("skirt", z_top - 0.03 * s, hem_z, 0.42), covers=offset * s + 0.025,
                   layer=5, smooth=2, symmetric=not reveal)


def skirt(ctx, mat, hem_z, flare=0.08, z_top=None, offset=0.012, h=0.004, tris=2500, name="Skirt", bodice=None):
    s = ctx.s
    z_top = z_top if z_top is not None else ctx.z("hips") + 0.04 * s
    m = Model(name)
    rings = skirt_rings(ctx, z_top, hem_z, offset * s, flare * s, y_shift=0.01 * s)
    m.add(tube(rings, 0.0065 * s, hem_z, z_top + 0.03 * s))
    # waistband / hips solid so the top is closed onto the body
    m.add(shell(ctx, offset + 0.003, [ctx.below(z_top + 0.03 * s), ctx.above(ctx.z("hip_joint") - 0.02 * s)] + ctx.armholes(-0.06)), 0.02 * s)
    return Garment(name, [(m, mat, h)], tris=tris, weights=("skirt", z_top - 0.02 * s, hem_z, 0.6), covers=offset * s + 0.03, layer=4)


def boots(ctx, mat, top=None, offset=0.012, h=0.0035, tris=1800, name="Boots", heel=0.0, sole_mat=None, cuff=0.0):
    s = ctx.s
    top = top if top is not None else ctx.z("knee") - 0.16 * s
    m = Model(name)
    m.add(Offset(ctx.body, offset * s))
    m.inter(ctx.below(top))
    m.inter(ctx.above(-0.001))
    for side in "LR":
        an, ba, to = ctx.P("ankle", side), ctx.P("ball", side), ctx.P("toe", side)
        # squarer, chunkier toe box and a stacked heel
        m.add(Ellipsoid(to + np.array([0, 0.012, 0.014]) * s, np.array([0.050, 0.045, 0.028]) * s), 0.015 * s)
        if heel:
            m.add(Box(np.array([an[0], an[1] + 0.02 * s, heel / 2]), np.array([0.034 * s, 0.035 * s, heel / 2]), round=0.006), 0.01)
        if cuff:
            kn = ctx.P("knee", side)
            m.add(RoundCone(np.array([kn[0], kn[1] + 0.015, top - 0.03 * s]), np.array([kn[0], kn[1] + 0.015, top + 0.005]), 0.055 * s + cuff, 0.06 * s + cuff), 0.01)
    m.inter(ctx.above(-0.001))
    return Garment(name, [(m, mat, h)], tris=tris, covers=offset * s + 0.02, layer=6)


def belt(ctx, mat, z=None, width=0.045, offset=0.03, h=0.003, tris=900, buckle_mat=None, name="Belt"):
    s = ctx.s
    z = z if z is not None else ctx.z("hips") + 0.06 * s
    m = Model(name)
    m.add(Offset(ctx.body, offset * s))
    m.inter(ctx.below(z + width / 2 * s))
    m.inter(ctx.above(z - width / 2 * s))
    parts = [(m, mat, h)]
    if buckle_mat:
        cx, cy, rx, ry = ctx.section(z)
        b = Model("buckle").add(Box(np.array([0, cy - ry - offset * s - 0.004, z]), np.array([0.028, 0.006, 0.024]) * s, round=0.003))
        parts.append((b, buckle_mat, 0.0025))
    return Garment(name, parts, tris=tris, covers=0.0, layer=7)


def hair(ctx, mat, style="short", h=0.003, tris=1800, color_name="Hair", max_z=None):
    H, hs = ctx.H, ctx.hs
    m = Model("hair")
    head_only = Model("head")
    head_only.add(Ellipsoid(H(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * hs))
    for sx in (1, -1):
        head_only.add(Ellipsoid(H(sx * 0.072, 0.004, 0.072), np.array([0.009, 0.019, 0.026]) * hs), 0.008 * hs)
    hairline = cut(H(0, -0.09, 0.150), (0, -0.62, -0.78))
    if style == "short":
        m.add(Offset(head_only, 0.007 * hs))
        m.inter(hairline)
        m.inter(cut(H(0, 0.0, 0.055), (0, 0.25, -1)))
        m.sub(Ellipsoid(H(0, -0.06, 0.06), np.array([0.07, 0.07, 0.07]) * hs), 0.01)
    elif style == "crop":
        m.add(Offset(head_only, 0.0035 * hs))
        m.inter(cut(H(0, -0.09, 0.165), (0, -0.62, -0.78)))
        m.inter(cut(H(0, 0.0, 0.06), (0, 0.25, -1)))
        m.sub(Ellipsoid(H(0, -0.06, 0.06), np.array([0.07, 0.07, 0.07]) * hs), 0.01)
    elif style in ("bun", "bun_high", "bun_low"):
        m.add(Offset(head_only, 0.010 * hs))
        m.inter(cut(H(0, -0.09, 0.145), (0, -0.55, -0.83)))
        m.inter(cut(H(0, 0.0, 0.05), (0, 0.3, -1)))
        m.sub(Ellipsoid(H(0, -0.065, 0.06), np.array([0.072, 0.07, 0.065]) * hs), 0.01)
        pos = {"bun": (0, 0.095, 0.145), "bun_high": (0, 0.05, 0.215), "bun_low": (0, 0.10, 0.07)}[style]
        m.add(Ellipsoid(H(*pos), np.array([0.042, 0.038, 0.036]) * hs), 0.02 * hs)
    elif style == "bob":
        m.add(Offset(head_only, 0.016 * hs))
        m.add(Ellipsoid(H(0, 0.02, 0.06), np.array([0.090, 0.095, 0.06]) * hs), 0.03 * hs)
        m.inter(cut(H(0, -0.09, 0.138), (0, -0.5, -0.87)))
        m.inter(ctx.above(H(0, 0, 0.025)[2]))
        m.sub(Ellipsoid(H(0, -0.075, 0.055), np.array([0.066, 0.06, 0.07]) * hs), 0.01)
    if max_z is not None:  # under a hat: keep only what shows below the brim
        m.inter(ctx.below(H(0, 0, max_z)[2]))
    return Garment(color_name, [(m, mat, h)], tris=tris, weights=("rigid", "Head"), covers=0.012, layer=8)


def hat_brimmed(ctx, mat, brim=0.17, crown_h=0.12, crown_r=0.085, brim_z=0.120, band_mat=None, pinch=True,
                tilt=0.0, name="Hat", h=0.0025, tris=1800, brim_down=0.0, brim_back=1.0):
    """Fedora / slouch / field hat: oval crown with a centre crease and front
    pinches, flat (or turned-down) brim, optional band."""
    H, hs = ctx.H, ctx.hs
    m = Model(name)
    yc = H(0, 0.006, 0)[1]
    z0 = H(0, 0, brim_z)[2]
    z1 = z0 + crown_h * hs
    rx0, ry0 = crown_r * 0.86 * hs, crown_r * 1.04 * hs
    m.add(EllipticCone([(z0 - 0.01, 0, yc, rx0, ry0), (z1, 0, yc, rx0 * 0.86, ry0 * 0.88)]))
    m.inter(cut((0, 0, z1 - 0.002), (0, 0, 1)), 0.022 * hs)
    if pinch:
        m.sub(Ellipsoid(np.array([0, yc + 0.006, z1 + 0.006 * hs]), np.array([0.020, 0.066, 0.030]) * hs), 0.010 * hs)
        for sx in (1, -1):
            m.sub(Ellipsoid(np.array([sx * rx0 * 0.98, yc - ry0 * 0.60, z1 - 0.018 * hs]), np.array([0.020, 0.030, 0.040]) * hs, rot=(0, 0, sx * 30)), 0.008 * hs)
    rb = brim * hs
    if brim_down:
        rings = [(z0 - brim_down * hs - 0.004, 0, yc, rb, rb * 1.06), (z0 + 0.002, 0, yc, rx0 * 1.02, ry0 * 1.02)]
        b = Model("brim").add(EllipticCone(rings)).shell(0.0045 * hs)
        b.inter(ctx.above(z0 - brim_down * hs - 0.006))
        b.inter(ctx.below(z0 + 0.002))
    else:
        b = Model("brim").add(EllipticCone([(z0 - 0.006, 0, yc, rb, rb * 1.06), (z0 + 0.006, 0, yc, rb, rb * 1.06)]))
        # snap brim: gently up at the back and sides
        b.add(EllipticCone([(z0, 0, yc, rb * 0.98, rb * 1.04), (z0 + 0.012, 0, yc, rb * 1.0, rb * 1.06)]), 0.0)
        b.sub(EllipticCone([(z0 + 0.003, 0, yc + 0.03 * hs, rb * 0.85, rb * 0.92), (z0 + 0.03, 0, yc + 0.03 * hs, rb * 0.95, rb)]), 0.004)
    m.add(b, 0.01 * hs)
    parts = [(m, mat, h)]
    if band_mat:
        band = Model("band").add(EllipticCone([(z0 + 0.003, 0, yc, rx0 + 0.003, ry0 + 0.003), (z0 + 0.028 * hs, 0, yc, rx0 * 0.97 + 0.003, ry0 * 0.97 + 0.003)]))
        band.sub(EllipticCone([(z0 - 0.02, 0, yc, rx0 - 0.004, ry0 - 0.004), (z0 + 0.05, 0, yc, rx0 - 0.004, ry0 - 0.004)]))
        parts.append((band, band_mat, 0.002))
    xf = None
    if tilt:
        import math
        a = math.radians(tilt)
        R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        piv = H(0, 0, 0.1)
        M = np.eye(4)
        M[:3, :3] = R
        M[:3, 3] = piv - R @ piv
        xf = M
    return Garment(name, parts, tris=tris, weights=("rigid", "Head"), covers=0.0, xform=xf, layer=9, smooth=1)


def shawl(ctx, mat, offset=0.03, drop=0.20, h=0.0035, tris=1800, name="Shawl"):
    s = ctx.s
    m = Model(name)
    m.add(Offset(ctx.body, offset * s))
    m.inter(ctx.above(ctx.z("upper_chest") - drop * s))
    reach = abs(ctx.P("shoulder")[0]) + 0.13 * s
    m.inter(Plane((1, 0, 0), reach))
    m.inter(Plane((-1, 0, 0), reach))
    # pointed back
    m.add(Model("point").add(Offset(ctx.body, offset * s)).inter(cut((0, 0.0, 0), (0, -1, 0)))
          .inter(VWedge(ctx.z("upper_chest") - (drop + 0.14) * s, ctx.z("upper_chest"), 0.0, 0.9, 1.0, y_min=0.0)), 0.0)
    m.sub(ctx.neckline(0.03, offset=offset))
    m.sub(Offset(ctx.body, (offset - 0.010) * s))
    return Garment(name, [(m, mat, h)], tris=tris, covers=0.0, layer=7)


def cap_knit(ctx, mat, h=0.003, tris=1500, name="Cap"):
    H, hs = ctx.H, ctx.hs
    head = Model("h").add(Ellipsoid(H(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * hs))
    m = Model(name)
    m.add(Offset(head, 0.012 * hs))
    m.inter(cut(H(0, -0.09, 0.128), (0, -0.45, -0.89)))
    cuff = Model("cuff").add(Offset(head, 0.020 * hs))
    cuff.inter(cut(H(0, -0.09, 0.128), (0, -0.45, -0.89)))
    cuff.inter(cut(H(0, -0.09, 0.168), (0, 0.45, 0.89)))
    m.add(cuff, 0.004)
    m.add(Ellipsoid(H(0, 0.01, 0.205), np.array([0.065, 0.075, 0.04]) * hs), 0.03 * hs)
    return Garment(name, [(m, mat, h)], tris=tris, weights=("rigid", "Head"), covers=0.01, layer=9)


def cloche(ctx, mat, band_mat=None, h=0.003, tris=1600, name="Hat"):
    H, hs = ctx.H, ctx.hs
    head = Model("h").add(Ellipsoid(H(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * hs))
    m = Model(name)
    m.add(Offset(head, 0.020 * hs))
    m.add(Ellipsoid(H(0, 0.01, 0.06), np.array([0.095, 0.105, 0.07]) * hs), 0.03 * hs)
    m.inter(cut(H(0, -0.09, 0.118), (0, -0.25, -0.97)))
    m.sub(Offset(head, 0.004 * hs), 0.004)
    m.sub(Ellipsoid(H(0, -0.06, 0.03), np.array([0.08, 0.07, 0.07]) * hs), 0.02 * hs)
    parts = [(m, mat, h)]
    if band_mat:
        b = Model("band").add(Offset(head, 0.024 * hs))
        b.inter(cut(H(0, -0.09, 0.132), (0, -0.25, -0.97)))
        b.inter(cut(H(0, -0.09, 0.150), (0, 0.25, 0.97)))
        parts.append((b, band_mat, 0.0025))
    return Garment(name, parts, tris=tris, weights=("rigid", "Head"), covers=0.01, layer=9)


def flat_cap(ctx, mat, h=0.003, tris=1400, name="Hat"):
    H, hs = ctx.H, ctx.hs
    head = Model("h").add(Ellipsoid(H(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * hs))
    m = Model(name)
    m.add(Offset(head, 0.012 * hs))
    m.add(Ellipsoid(H(0, -0.005, 0.185), np.array([0.092, 0.11, 0.035]) * hs, rot=(-8, 0, 0)), 0.03 * hs)
    m.inter(cut(H(0, -0.09, 0.128), (0, -0.35, -0.94)))
    m.add(Ellipsoid(H(0, -0.10, 0.135), np.array([0.07, 0.045, 0.008]) * hs, rot=(12, 0, 0)), 0.01 * hs)  # peak
    return Garment(name, [(m, mat, h)], tris=tris, weights=("rigid", "Head"), covers=0.01, layer=9)


def souwester(ctx, mat, h=0.003, tris=1600, name="Hat"):
    H, hs = ctx.H, ctx.hs
    head = Model("h").add(Ellipsoid(H(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * hs))
    m = Model(name)
    m.add(Offset(head, 0.016 * hs))
    m.inter(cut(H(0, -0.09, 0.115), (0, -0.2, -0.98)))
    rings = [(H(0, 0, 0.04)[2], 0, 0.035 * hs, 0.15 * hs, 0.19 * hs), (H(0, 0, 0.115)[2], 0, 0.01 * hs, 0.085 * hs, 0.10 * hs)]
    b = Model("brim").add(EllipticCone(rings)).shell(0.0035 * hs)
    b.inter(ctx.above(H(0, 0, 0.045)[2]))
    b.inter(ctx.below(H(0, 0, 0.112)[2]))
    b.inter(cut(H(0, -0.10, 0.11), (0, -0.4, 0.9)))  # shorter at the front
    m.add(b, 0.01 * hs)
    return Garment(name, [(m, mat, h)], tris=tris, weights=("rigid", "Head"), covers=0.01, layer=9)


def scarf(ctx, mat, tail_side=1, tail_len=0.45, h=0.0035, tris=1600):
    s = ctx.s
    nz = ctx.z("neck")
    nr = ctx.lm.r(ctx.lm.base["neck_r"])
    m = Model("Scarf")
    m.add(Torus(np.array([0, 0.008, nz - 0.005 * s]), nr + 0.022 * s, 0.024 * s, rot=(-12, 0, 0), sy=1.1), 0.0)
    m.add(Torus(np.array([0, 0.004, nz + 0.03 * s]), nr + 0.012 * s, 0.018 * s, rot=(-8, 0, 0), sy=1.1), 0.02 * s)
    uc = ctx.P("upper_chest")
    a = np.array([tail_side * 0.05 * s, -0.11 * s * ctx.lm.build, nz - 0.03 * s])
    b = np.array([tail_side * 0.09 * s, -0.13 * s * ctx.lm.build, nz - tail_len * s])
    m.add(RoundCone(a, b, 0.030 * s, 0.028 * s, squash=((0, 1, 0), 0.3)), 0.02 * s)
    a2 = np.array([-tail_side * 0.03 * s, 0.10 * s, nz - 0.03 * s])
    b2 = np.array([-tail_side * 0.06 * s, 0.13 * s, nz - tail_len * 0.8 * s])
    m.add(RoundCone(a2, b2, 0.028 * s, 0.026 * s, squash=((0, 1, 0), 0.3)), 0.02 * s)
    m.sub(Offset(ctx.body, 0.004), 0.0)
    return Garment("Scarf", [(m, mat, h)], tris=tris, weights=("transfer",), covers=0.0, layer=10)


def apron(ctx, mat, hem_z, bib=True, h=0.0035, tris=1200, offset=0.03):
    s = ctx.s
    z_top = ctx.z("hips") + 0.08 * s
    m = Model("Apron")
    rings = skirt_rings(ctx, z_top, hem_z, offset * s, 0.05 * s)
    t = tube(rings, 0.004 * s, hem_z, z_top)
    t.inter(cut((0, -0.02, 0), (0, 1, 0)))
    t.inter(Plane((1, 0, 0), 0.20 * s))
    t.inter(Plane((-1, 0, 0), 0.20 * s))
    m.add(t)
    if bib:
        bb = Model("bib").add(Offset(ctx.body, (offset + 0.004) * s))
        bb.inter(ctx.below(ctx.z("upper_chest") + 0.02 * s))
        bb.inter(ctx.above(z_top - 0.02))
        bb.inter(Plane((1, 0, 0), 0.11 * s))
        bb.inter(Plane((-1, 0, 0), 0.11 * s))
        bb.inter(cut((0, -0.04, 0), (0, 1, 0)))
        bb.sub(Offset(ctx.body, (offset - 0.004) * s))
        m.add(bb, 0.01)
    return Garment("Apron", [(m, mat, h)], tris=tris, weights=("skirt", z_top - 0.03, hem_z, 0.45), covers=0.0, layer=6)


def strap(ctx, mat, from_shoulder="L", width=0.035, offset=0.035, h=0.003, tris=900, name="Strap", z_off=0.0):
    """Diagonal strap/bandolier across the torso (shoulder -> opposite hip)."""
    s = ctx.s
    sx = 1 if from_shoulder == "L" else -1
    p0 = ctx.P("shoulder", from_shoulder) + np.array([-sx * 0.06, 0, 0.06]) * s
    p1 = ctx.P("hip_joint", "R" if from_shoulder == "L" else "L") + np.array([-sx * 0.10, 0, 0.12 + z_off]) * s
    d = p1 - p0
    n = np.cross(d, np.array([0, 1.0, 0]))
    n /= np.linalg.norm(n)
    c = (p0 + p1) / 2
    m = Model(name)
    m.add(Offset(ctx.body, offset * s))
    m.inter(cut(c + n * width / 2 * s, n))
    m.inter(cut(c - n * width / 2 * s, -n))
    m.inter(ctx.below(ctx.z("neck") + 0.04 * s))
    m.inter(ctx.above(ctx.z("hips") - 0.02 * s))
    m.inter(Plane((1, 0, 0), abs(ctx.P("shoulder")[0]) + 0.03 * s))
    m.inter(Plane((-1, 0, 0), abs(ctx.P("shoulder")[0]) + 0.03 * s))
    m.sub(Offset(ctx.body, (offset - 0.008) * s))
    return Garment(name, [(m, mat, h)], tris=tris, covers=0.0, symmetric=False, layer=11)


def bandages(ctx, mat, sides="LR", offset=0.014, bulk=0.0, h=0.003, tris=2400, name="Wraps"):
    s = ctx.s
    m = Model(name)
    for side in sides:
        sx = 1 if side == "L" else -1
        el, wr = ctx.P("elbow", side), ctx.P("wrist", side)
        hp = ctx.lm.hand_points(side)
        arm = Model("arm")
        arm.add(Offset(ctx.body, offset * s))
        x0 = abs(el[0]) - 0.03 * s
        x1 = abs(hp["Middle"][0][0]) + 0.005 * s
        if sx > 0:
            arm.inter(Plane((-1, 0, 0), -x0))
            arm.inter(Plane((1, 0, 0), x1))
        else:
            arm.inter(Plane((1, 0, 0), -x0))
            arm.inter(Plane((-1, 0, 0), x1))
        arm.inter(ctx.above(ctx.z("wrist") - 0.09 * s))
        if bulk:
            arm.add(RoundCone(el + np.array([sx * 0.03, 0, 0]) * s, wr, 0.050 * s + bulk, 0.036 * s + bulk * 0.8, squash=((0, 0, 1), 0.85)), 0.02 * s)
        # wrap ridges: tilted rings along the forearm
        n = 9
        for i in range(n):
            t = (i + 0.5) / n
            c = el + (wr - el) * t * 1.02 + np.array([sx * 0.0, 0, 0])
            rad = (0.047 * (1 - t) + 0.034 * t) * s + bulk * (1 - 0.2 * t) + offset * s
            arm.add(Torus(c, rad, 0.0045 * s, rot=(0, 90 + sx * 14, 0), sy=0.86), 0.006 * s)
        m.add(arm)
    return Garment(name, [(m, mat, h)], tris=tris, covers=offset * s + 0.02 + bulk, symmetric=(sides == "LR"), layer=6)


def chain_links(points, link_r=0.011, wire=0.0028, twist=90.0):
    """Chain of torus links following a polyline."""
    m = Model("chain")
    pts = [np.asarray(p, dtype=float) for p in points]
    import math
    path = []
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b - a)
        n = max(1, int(L / (link_r * 1.6)))
        for i in range(n):
            path.append((a + (b - a) * (i + 0.5) / n, (b - a) / L))
    for i, (c, d) in enumerate(path):
        # orient the ring so its long axis follows d
        yaw = math.degrees(math.atan2(d[1], d[0]))
        pitch = math.degrees(math.asin(np.clip(d[2], -1, 1)))
        rot = (90.0 if i % 2 else 0.0, -pitch, yaw)
        m.add(Torus(c, link_r * 0.65, wire, rot=rot, sy=0.6), 0.0)
    return m
