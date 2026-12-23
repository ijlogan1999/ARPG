"""The Occult Scholar, built part by part. Everything is drafted on her rest pose and carried or simulated into the wanted pose.

python hero.py <pose> [out name]      -> hero/work/fig/<name>.npz
"""
import sys, os, time
import numpy as np
from scipy.spatial import cKDTree, ConvexHull
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components as sp_cc
import rig, figure as f, tailor as T, coat as C, boots, hair as H
from figure import Parts, tube, chain, box, place, join, follow
from sculpt import smoothstep, spline, fall
from tailor import interp, lin, resample
from designs import BREAK, two, flat, blades, board_shape, strap, band, belt_loop, bones, folio, INK, WOOL, SKIN, CALF, BONE, BRASS, SLATE, TOB
DEG = np.pi / 180
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
OLIVE, VELLUM, GLOVE, LEATHER, LINEN, IRON, THREAD = "#3a3a2b", "#c6b792", "#5c5b57", "#33211a", "#b5a888", "#4b443a", "#a89a78"


def noise(P, scale, seed=0, octaves=3):
    """Cheap smooth 3D value noise in -1..1."""
    r = np.random.default_rng(seed); out = np.zeros(len(P)); amp = 1.0; tot = 0
    for o in range(octaves):
        k = r.normal(0, 1, (10, 3)); k /= np.linalg.norm(k, axis=1)[:, None]; w = 2 * np.pi / (scale / 2 ** o) * r.uniform(.6, 1.4, 10); ph = r.uniform(0, 6.28, 10)
        out += amp * np.sin((P @ k.T) * w + ph).sum(1) / 3.2; tot += amp; amp *= .55
    return np.clip(out / tot, -1, 1)


class Hero:
    def __init__(s, pose="lucid"):
        s.b, s.J, s.Tp = f.rest(); s.pose = pose; s.body, s.J2, s.T2, s.M = f.posed(pose); s.P = Parts(); s.tr = T.Trunk(s.b)
        r = f.rest("L1"); s.b1 = f.posed(pose, "L1")[0]; s.M1 = s.M; s.r1 = r
        s.drafts = []; s.o = s.J["LeftUpperArm"][2] - 1.438  # heights in coat.py were drafted barefoot

    # ---------------------------------------------------------------- helpers
    def put(s, name, X, F, *a, smooth=None):
        s.P.put(name, follow(np.asarray(X, float), s.M, smooth=smooth) if s.pose != "a" else X, F, *a)

    def under(s, **kw):
        r = s.r1; U = f.under(r[0].V, r[0].N, r[0].W, r[0].names, r[1], **kw); return rig.skin(U, r[0].W, s.M, r[0].names), s.b1.F

    def mannequin(s, level):
        """Her rest body blown up until shirt, waistcoat, trousers and the coat's shoulder pads are inside. The coat is drafted and hung on this."""
        b, J, _t = f.rest(level); U = f.under(b.V, b.N, b.W, b.names, J, torso=.006, pad=s.PADS, arm=.007, wide=(.034, .031)); q = T.Body(U, b.F, b.W, b.names, J); t = T.cKDTree(np.concatenate(s.drafts)); P = t.data; d, i = t.query(U, k=24, distance_upper_bound=.045); ok = np.isfinite(d); D = P[np.where(ok, i, 0)] - U[:, None]
        h = (D * q.N[:, None]).sum(2); lat = np.linalg.norm(D - h[..., None] * q.N[:, None], axis=2); h = np.where(ok & (lat < .016), h, -1).max(1) + .0055; far = b.bone(("Hand", "LowerArm", "Head", "Neck", "Foot", "Toes", "Thumb", "Index", "Middle", "Ring", "Little")) > .3; h = np.where(far, 0, np.clip(h, 0, .030)); from sculpt import Mesh
        m = Mesh(U, b.F); h = np.maximum(m.diffuse(h, 14 if level == "L1" else 40), 0); return T.Body(U + q.N * h[:, None], b.F, b.W, b.names, J)

    def surface(s, *names):
        V, F, n = [], [], 0
        for k in names:
            v, q = s.P[k][0], np.asarray(s.P[k][1]); nn = T.Body(v, q).N; o = v - s.J2["Chest"]; o[:, 2] = 0
            if (nn * o).sum() < 0: q = q[:, ::-1]
            V.append(v); F.append(q + n); n += len(v)
        return T.Body(np.concatenate(V), np.concatenate(F))

    HOLES = ((.70, .55, .036, .0135, 12), (.40, .10, .026, .0105, -14), (.56, -1.15, .019, .008, 8)); WRITE = 0.0; CORDS = 5; STRAPS = ("Left", "Right"); LOOSE = 1.0; WLONG = 0.0; WOPEN = (.030, .034)

    # ---------------------------------------------------------------- body
    def skin(s):
        """Face and neck, the bare left wrist, and the arm that has turned to vellum. Built on the finest level of the body."""
        b, J = f.rest("L3")[0], s.J; V = b.V.copy(); n = len(V); rgb = np.tile(hexc("#a28b79"), (n, 1)); q = noise(V, .05, 1); rgb *= (1 + .05 * q)[:, None]
        arm = b.bone(("RightUpperArm", "RightLowerArm", "RightHand", "RightThumb", "RightIndex", "RightMiddle", "RightRing", "RightLittle"))
        e, w = J["RightLowerArm"], J["RightHand"]; ax = w - e; L = np.linalg.norm(ax); ax /= L; t = (V - e) @ ax / L
        a = arm > .5; up = (J["RightUpperArm"] - e); up /= np.linalg.norm(up); tu = (V - e) @ up  # distance above the elbow along the upper arm
        edge = .075 + .010 * noise(V, .03, 5); v = a * smoothstep((edge - np.where(t > 0, -1.0, tu)) / .012)
        vel = hexc(VELLUM) * (1 + .05 * noise(V, .025, 9)[:, None]) * (1 - .10 * smoothstep(noise(V, .012, 3) - .3)[:, None]); rgb = rgb * (1 - v[:, None]) + vel * v[:, None]
        tide = a * np.exp(-((np.where(t > 0, -1.0, tu) - edge) / .006) ** 2); rgb = rgb * (1 - .75 * tide[:, None]) + hexc("#5a3b22") * .75 * tide[:, None]
        sc = H.scalp(b, J) * .8; rgb = rgb * (1 - sc[:, None]) + hexc("#4b4139") * sc[:, None]
        ink = np.zeros(n)  # ink on the fingertips
        for k, a0 in (("Index", 1.0), ("Middle", .8), ("Thumb", .7), ("Ring", .35)):
            d = J["Right" + k + "Distal"]; tip = s.Tp["Right" + k + "Distal"]; m = b.bone(("Right" + k,)); u = (V - d) @ (tip - d) / ((tip - d) @ (tip - d)); ink = np.maximum(ink, m * a0 * smoothstep((u + .55 + .3 * noise(V, .015, 11)) / .9))
        rgb = rgb * (1 - .88 * ink[:, None]) + hexc("#231f22") * .88 * ink[:, None]
        V = s.nib(b, V)
        # three holes, the way they open in stretched parchment: steep walls, a rolled rim, the skin pulled toward them
        s.holes = []; A = np.array([0, -1.0, 0]); A -= ax * (A @ ax); A /= np.linalg.norm(A); B = np.cross(ax, A); glow = np.zeros(n); C0 = e + ax * (t * L)[:, None]; rad = V - C0; r = np.linalg.norm(rad, axis=1); ph = np.arctan2(rad @ B, rad @ A); dep = np.zeros(n)
        for hi, (t0, p0, la, lb, tilt) in enumerate(s.HOLES):
            du = (t - t0) * L; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * r; c, si = np.cos(tilt * DEG), np.sin(tilt * DEG); x, y = du * c + dv * si, -du * si + dv * c; an = np.arctan2(y / lb, x / la); wob = 1 + .055 * np.sin(3 * an + hi * 2) + .035 * np.sin(5 * an + 1 + hi); k = np.sqrt((x / la) ** 2 + (y / lb) ** 2 + 1e-9) / wob; k = np.where(a & (t > 0), k, 9); d = (k - 1) * np.sqrt(x * x + y * y) / np.maximum(k, .05); d = np.where(k < .3, -.01, d)
            out = np.maximum(d, 0); dep += -.0082 * smoothstep((-d + .0002) / .0021) * (k < 1.2) + .0026 * np.exp(-((d - .0016) / .0015) ** 2) - .0010 * np.exp(-((d - .0068) / .0030) ** 2) + .00075 * np.cos(an * 11 + hi) * np.exp(-((d - .0070) / .0055) ** 2) * (d > .001)
            glow = np.maximum(glow, smoothstep((-d - .0020) / .0012) * (k < 1)); rim = np.exp(-((d - .0016) / .0022) ** 2); rgb = rgb * (1 - .45 * rim[:, None]) + hexc("#8b6a3f") * .45 * rim[:, None]; rgb *= (1 - .85 * smoothstep((-d) / .0016) * (k < 1.05))[:, None]; s.holes.append((t0, p0, la, lb, tilt))
        V += b.N * dep[:, None]
        if s.WRITE:  # her own hand, mirrored, shows through from the inside
            ln = np.exp(-(((ph * .034 / .0066) % 1 - .5) / .20) ** 2); wd = smoothstep((noise(np.stack([t * L * 6, np.floor(ph * .034 / .0066) * .37, ph * 0], 1), .085, 61) + .25) / .2); wr = v * ln * wd * s.WRITE * (glow < .1); rgb = rgb * (1 - .72 * wr[:, None]) + hexc("#2b2320") * .72 * wr[:, None]
        s.glove(rgb); el, wl = J["LeftLowerArm"], J["LeftHand"]; Ll = np.linalg.norm(wl - el); tl = (V - el) @ (wl - el) / Ll; wrist = (b.bone(("LeftLowerArm", "LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle")) > .5) & (tl > Ll - .16) & (tl < Ll + .010)
        keep = (b.bone(("Head", "Neck", "Jaw", "Eye", "UpperChest", "Shoulder")) > .3) & (V[:, 2] > 1.36) | (arm > .3) | wrist
        F = b.F[keep[b.F].all(1)]; u = np.unique(F); m = np.full(n, -1); m[u] = np.arange(len(u)); X = rig.skin(V, b.W, s.M, b.names)[u]; s.bodyidx = u
        s.P.put("body", X, m[F], SKIN, 0, 0, .5); s.P.paint("body", rgb[u], glow[u] * 9.0, np.where(v > .5, .38, .5)[u]); s.armframe = (e, ax, L, A, B)
        # tendons deep in the holes, stitches that keep the edges from running
        Ld, Lt = [], []; b2 = s.b; rn = np.random.default_rng(21)
        def at(tt, pp, rr):
            tt, pp = np.broadcast_arrays(np.asarray(tt, float), np.asarray(pp, float)); c0 = e + ax * (tt * L)[..., None]; dirn = np.cos(pp)[..., None] * A + np.sin(pp)[..., None] * B; p = c0 + dirn * .03
            for _ in range(3):
                dd, nn, _c = b2.dist(p); p = p + dirn * (rr - dd)[..., None]
            return p
        for hi, (t0, p0, la, lb, tilt) in enumerate(s.holes):
            rr = .030; tl = np.tan(tilt * DEG)
            for o, rt, h0 in ((-.62, .0013, -.0052), (-.18, .0025, -.0062), (.30, .0017, -.0056), (.66, .0010, -.0048)):
                u_ = np.linspace(-1.05, 1.05, 14); Ld.append(tube(at(t0 + u_ * la / L, p0 + (o * lb + u_ * la * tl * .7 + .0012 * np.sin(u_ * 3 + o * 5)) / rr, h0 + .0007 * np.sin(u_ * 4 + o * 9)), rt * lb / .0135 * (1 + .12 * np.sin(u_ * 5 + o * 7)), 8))
            m_ = 9 if lb > .012 else 7
            for q in np.linspace(0, 2 * np.pi, m_, endpoint=False) + .35 + rn.uniform(-.16, .16, m_):
                c, si = np.cos(tilt * DEG), np.sin(tilt * DEG); pts = []; l1 = rn.uniform(.0036, .0062); sk = rn.uniform(-.10, .10); R0 = np.hypot(la * np.cos(q), lb * np.sin(q)); nx = np.array([np.cos(q) / la, np.sin(q) / lb]); nx /= np.linalg.norm(nx)
                for d in (-.0014, .0002, .0017, .0034, l1): x, y = np.array([la * np.cos(q + sk * d / .005), lb * np.sin(q + sk * d / .005)]) + nx * d; pts.append((t0 + (x * c - y * si) / L, p0 + (x * si + y * c) / rr))
                pts = np.array(pts); Lt.append(tube(spline(np.stack([at(pts[i, 0], pts[i, 1], h) for i, h in enumerate((-.0014, .0022, .0031, .0012, -.0006))]), 10), .00050 * rn.uniform(.85, 1.2), 5))
        v_, F_ = join(Ld); s.put("tendons", v_, F_, "#8d7f6a", 0, 0, .35); v_, F_ = join(Lt); s.put("armstitch", v_, F_, "#2c2622", 0, 0, .6)

    def glove(s, rgb):
        """Grey handling glove from the reading room: her own hand a size larger, cut straight above the wrist, with a hemmed cuff."""
        b, J = s.b, s.J; e, w = J["LeftLowerArm"], J["LeftHand"]; L = np.linalg.norm(w - e); ax = (w - e) / L; t = (b.V - e) @ ax; arm = b.bone(("LeftLowerArm", "LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle")) > .5; cut = L - .012
        from sculpt import Mesh
        F = b.F[(arm & (t > cut))[b.F].all(1)]; u = np.unique(F); m = np.full(len(b.V), -1); m[u] = np.arange(len(u)); F = m[F]; N = b.N[u]; X = Mesh(b.V[u], F); X.V += N * .0016; tipw = np.zeros(len(u))
        for k in ("Thumb", "Index", "Middle", "Ring", "Little"): d, tp = J[f"Left{k}Distal"], s.Tp[f"Left{k}Distal"]; tipw = np.maximum(tipw, smoothstep(((b.V[u] - d) @ (tp - d) / ((tp - d) @ (tp - d)) + .15) / .5) * (b.bone((f"Left{k}Distal",))[u] > .3))
        X.smooth(.25 + .75 * tipw, 14); X = X.V + X.normals() * .0008
        ed = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); E, c = np.unique(ed, axis=0, return_counts=True); E = E[c == 1]; nb = {}
        for a, q in E: nb.setdefault(a, []).append(q); nb.setdefault(q, []).append(a)
        lp = [E[0, 0]]; prev = -1
        while True:
            nx = [q for q in nb[lp[-1]] if q != prev]; prev = lp[-1]
            if nx[0] == lp[0] and len(lp) > 2: break
            lp.append(nx[0])
        lp = np.array(lp); X[lp] += ax * (cut - (X[lp] - e) @ ax)[:, None]; c0 = X[lp].mean(0); o = X[lp] - c0; o -= ax * (o @ ax)[:, None]; r = np.linalg.norm(o, axis=1); o /= r[:, None]; ph = np.unwrap(np.arctan2(o @ np.cross(ax, [0, 0, 1.0]), o @ np.cross(ax, np.cross(ax, [0, 0, 1.0])))); ph = ph * np.sign(ph[-1] - ph[0]); n = len(lp); R = [lp]; V = [X]; k = len(X)
        for h, a in ((.008, .0012), (.018, .0034), (.029, .0062), (.0315, .0078), (.0330, .0074), (.0325, .0058), (.028, .0046)): V.append(X[lp] - ax * h + o * (a + .0010 * np.sin(ph * 3 + h * 90) * h / .03)[:, None]); R.append(np.arange(k, k + n)); k += n
        Q = [F]; a0 = F[np.nonzero((F == lp[0]).any(1) & (F == lp[1]).any(1))[0][0]].tolist(); same = a0[(a0.index(lp[0]) + 1) % 4] == lp[1]
        for a, q in zip(R[:-1], R[1:]): p = np.stack([a, np.roll(a, -1), np.roll(q, -1), q], 1); Q.append(p[:, ::-1] if same else p)
        V = np.concatenate(V); s.put("glove", V, np.concatenate(Q), GLOVE, 0, 1, .8)

    # ---------------------------------------------------------------- under the coat
    def trousers(s, frames=40):
        b, J = s.b, s.J; g = T.Garment("trousers"); V = b.V; zc = V[(np.abs(V[:, 0]) < .004) & (b.bone(("Hips", "UpperLeg")) > .5)][:, 2].min(); s.zc = zc; ids = {}
        nl, nc = 64, 46; zs = np.concatenate([np.linspace(1.235, zc + .012, 22), np.linspace(zc - .004, .405, nl - 21)]); u = np.linspace(0, 1, nc + 1)
        for q, S in ((1, "Left"), (-1, "Right")):
            sel = (b.bone((S + "UpperLeg", S + "LowerLeg", S + "Foot")) + .5 * b.bone(("Hips",)) > .45) & (V[:, 0] * q > -.004); VV = V[sel]; X = []
            def ring(z):
                m = np.abs(VV[:, 2] - z) < .006; P = VV[m][:, :2]; c = (P.min(0) + P.max(0)) / 2; return c, T.hull_radius(P, c)
            zz = np.arange(.38, zc + .001, .012); C0, R0 = zip(*[ring(z) for z in zz]); C0, R0 = np.array(C0), np.array(R0); R0 = np.concatenate([R0, R0[:, :1]], 1)
            for z in zs:
                zq = min(z, zc - .004); i = np.clip((zq - zz[0]) / .012, 0, len(zz) - 1.001); k = int(i); w = i - k; c = C0[k] * (1 - w) + C0[k + 1] * w; R = R0[k] * (1 - w) + R0[k + 1] * w
                off = lin(z, [.40, .47, .56, .70, .93, 1.10, 1.24], np.array([.010, .016, .018, .026, .022, .014, .009]) * np.array([1, s.LOOSE, s.LOOSE, s.LOOSE, s.LOOSE, 1, 1])); ph = q * (-np.pi / 2 + 2 * np.pi * u); th = (ph + np.pi) % (2 * np.pi) - np.pi
                r = np.interp(th, np.append(T.TH, np.pi), R) + off * np.where(np.abs(ph) > np.pi * 1.0, 1, 1); leg = np.stack([c[0] + r * np.sin(ph), c[1] - r * np.cos(ph), np.full(nc + 1, z)], 1)
                if z > zc:
                    tr = s.tr.p(q * np.pi * u, z, off); w = smoothstep((z - zc) / .125); p = leg * (1 - w) + tr * w; p[[0, -1], 0] = 0
                else: p = leg
                X.append(p)
            X = np.array(X); X = b.push(X, .007); X[zs > zc, 0, 0] = 0; X[zs > zc, -1, 0] = 0; ids[S] = g.add(S + "Leg", X, long=1.055)
            low = zs <= zc; g.sew(ids[S][low, 0], ids[S][low, -1])
        up = zs > zc - .001
        for e in (0, -1): g.sew(ids["Left"][up, e], ids["Right"][up, e])
        for S in ids:
            g.pin[S] = (np.concatenate([ids[S][:2].ravel(), ids[S][-3:].ravel()]), 1.0)
        D, V = f.drape("h_trousers_" + s.pose, g, s.M, [(s.b1.V, s.b1.F)], frames=frames, quality=6, bend=.04, gsm=.32); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); s.gt = g; g.ids = ids; V = s.blouse(V) if s.pose == "a" else V; D["F"] = f.outward(D, V, g, s.J2); W, F = f.weld(D, V); s.P.put("trousers", W, F, "#383a3a", .0016, 1, .9)

    def boots(s):
        for S in ("Left", "Right"):
            B = boots.Boot(s.b, s.J, s.Tp, S); G = B.grid(44, 100); X, Fb = closed(G); s.put(S + "Boot", X, Fb, "#2a1c15", .002, 1, .42)
            for i, (V, F, n) in enumerate(boots.sole(B)): s.put(f"{S}Sole{i}", V, F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)
            v0 = .555; L = []; rows = np.linspace(v0 - .16, .975, 13)
            for k, v in enumerate(rows):  # laces: straight bars, hooks above the ankle
                q = np.linspace(-.085, .085, 9); L.append(tube(B.p(q, np.full(9, v) + .004 * np.sin(q * 30), .0035), .0016, 5))
                if k < len(rows) - 1:
                    q2 = np.linspace(-.085, .085, 9) * (1 if k % 2 else -1); L.append(tube(B.p(q2, np.linspace(v, rows[k + 1], 9), .0028), .0015, 5))
            v, F = join(L); s.put(S + "Laces", v, F, "#1c1815" if S == "Left" else "#8d7c5c", 0, 0, .7)
            # tongue gap and facings as slim ridges
            for k in (-1, 1):
                pts = B.p(np.full(24, k * .105), np.linspace(v0 - .19, 1.0, 24), .0010); s.put(f"{S}Facing{k}", *tube(pts, .0016, 5), "#1f1510", 0, 0, .5)

    def waistcoat(s):
        b, J = s.b, s.J; hem = lambda a: np.interp(a, [0, 10, 40, 95, 180], [1.120, 1.100, 1.140, 1.155, 1.155]) - s.WLONG
        g = C.coat(b, s.tr, J, d=.0080, pad=.001, wide=-.050, hem=hem, flare=flat(.02), folds=(0, 0, 0), belt=False, overlap=(.012, .012), sleeves=False, vent=1.0, zk=1.215, zh=1.05, zwaist=1.135, nl=20, ease_hip=.012, ease_waist=.004, ease_free=.008, vopen=s.WOPEN, zbreak=1.292, neck_open=.0)
        D, V = f.drape("h_waist_" + s.pose, g, s.M, [(s.b1.V, s.b1.F)], frames=24, quality=6, bend=.05, gsm=.35); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); D["F"] = f.outward(D, V, g, s.J2); W, F = f.weld(D, V); s.waistF = F; s.P.put("waistcoat", W, F, TOB, .0028, 1, .85); s.gw, s.Vw = g, V
        L = []
        G = V[g.ids["LeftF"]]
        for z in np.linspace(1.350, 1.190, 5):
            r = np.abs(g.panels["LeftFront"]["X"][:, 0, 2] - z).argmin(); p = G[r, 1]; n = T.Body(W, F).dist(p[None])[1][0]; L.append(button(p + n * .003, n, .0075))
        v, F2 = join(L); s.P.put("wbuttons", v, F2, "#3a2f24", 0, 0, .4)

    def shirt(s):
        """Linen: what shows between the lapels, the soft collar, and the rolled right sleeve."""
        b, J = s.b, s.J; V, N = b.V, b.N; m = (N[:, 1] < -.15) & (V[:, 1] < .0) & (V[:, 2] > 1.15) & (V[:, 2] < 1.62) & (np.abs(V[:, 0]) < .16) & (b.bone(("Arm", "Hand", "Head", "Jaw")) < .4); P2, y2 = V[m][:, [0, 2]], V[m][:, 1]; tf = cKDTree(P2); L = []
        def front(x, z):
            d, i = tf.query(np.stack([x, z], -1).reshape(-1, 2), k=20); y = y2[i]; w = (y < y.min(1, keepdims=True) + .008) / (d + .002) ** 2; return ((y * w).sum(1) / w.sum(1)).reshape(x.shape)
        nz, nx = 64, 22; c = np.linspace(0, 1, nx); v = np.linspace(0, 1, nz)[:, None]
        for q in (1, -1):  # two fronts and a placket, open at the throat, the collar stud hangs from its hole
            top = 1.538 + .30 * np.maximum(c * .105 - .012, 0) ; zz = 1.215 + (top - 1.215) * v; sl = .0015 + .024 * smoothstep((zz - 1.425) / .115) - .009 * (1 - smoothstep((zz - 1.40) / .05)); sl = sl - .013 * (1 - smoothstep((zz - 1.418) / .012)); xx = q * (sl + (.134 - sl) * c ** 1.1) + .004; k = c[None] * .105; plc = .0013 * smoothstep((.026 - k) / .002); X = np.stack([xx, np.zeros_like(xx), zz], -1); wr = .0024 * noise((X * [1, 1, .30]).reshape(-1, 3), .034, 21 + q).reshape(xx.shape) * smoothstep(k / .03); y = front(xx, zz)
            for _ in range(6): y[1:-1, 1:-1] = .2 * (y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:] + y[1:-1, 1:-1])
            X[..., 1] = y - (.0060 + (.0016 if q > 0 else 0) + plc + wr); L.append((X.reshape(-1, 3), (T.grid_faces(nz, nx) if q < 0 else T.grid_faces(nz, nx)[:, ::-1]).tolist()))
        vs, Fs = join(L); s.put("shirt", vs, np.array(Fs), LINEN, .001, 0, .8)
        # collar: a stand round the neck and two soft leaves, one tired
        n = 72; ph = np.linspace(-1, 1, n); th = ph * 158 * DEG; R = []; neck = (b.bone(("Neck", "Head", "UpperChest", "Shoulder")) > .5)
        base = []
        for a in th:  # around the neck, back = 0
            z = 1.560 - .034 * (1 - np.cos(a)) / 2 * 1.55; c = np.array([0, lerp1(z, 1.50, 1.60, .000, -.022), z]); d = np.array([np.sin(a), np.cos(a), 0]); q = V[neck & (np.abs(V[:, 2] - z) < .008)] - c; h = q @ d; side = np.abs(q @ np.array([d[1], -d[0], 0])) < .010; base.append(c + d * (min(h[side].max() if side.any() else .06, .075) + .004))
        base = np.array(base); 
        for _ in range(6): base[1:-1] = .25 * base[:-2] + .5 * base[1:-1] + .25 * base[2:]
        o = np.stack([np.sin(th), np.cos(th), np.zeros(n)], 1); up = np.array([0, 0, 1.0]); f1 = np.abs(ph); bk_ = smoothstep((f1 - .40) / .28); leaf = (.040 + .028 * f1 ** 3) * (.20 + .80 * bk_); rows = [base - up * .006, base + up * .012, base + up * .030 + o * .0015, base + up * .036 + o * .0045]
        tip = np.sign(ph)[:, None] * np.array([1.0, 0, 0]) * (f1 ** 6)[:, None] * .022
        for t in (.25, .5, .75, 1.0): rows.append(base + up * (.035 - leaf * t * (.92 if t < 1 else .95))[:, None] + o * (.0065 + (.012 * t ** .8 + .004 * np.sin(ph * 5 + 1) * t) * (.2 + .8 * bk_))[:, None] + tip * t - np.array([0, .010, 0]) * (f1 ** 5 * t)[:, None])
        X = np.array(rows); s.put("scollar", X.reshape(-1, 3), T.grid_faces(len(rows), n), LINEN, .0016, 1, .75)
        s.rsleeve()

    # ---------------------------------------------------------------- the coat
    IRON = (((.182, .085, 1.385), .050, 40), ((-.182, .060, 1.375), .040, 30))
    SAG, TIGHT, CROSS = .026, .010, .004
    TAIL = staticmethod(lambda z: np.interp(z, [.10, .20, .30, .42, .555, .565], [160, 158, 150, 132, 99, 95]))  # hard corner above the knee, from there a straight cut in to the point
    GAPE = staticmethod(lambda z: .0165 * smoothstep((1.470 - z) / .045) * smoothstep((z - 1.168) / .045))
    COAT = dict(d=.0075, hem=(blades(.105, .36, .115, 1.1), lambda a: np.where(a < 94, .90 - .345 * a / 95, .105 + .085 * (180 - a) / 85)), flare=(lambda a: np.interp(a, [0, 35, 80, 180], [-.02, .010, .115, .105]), lambda a: np.interp(a, [0, 90, 100, 130, 180], [.018, .08, .125, .105, .075])), sleeve=(1.0, .13), overlap=(.055, .030), neck_open=.35, vopen=(.052, .046), zbreak=1.165,
                sweep=(15, 26), short=(None, (26, 1.000, 1.3)), folds=(6.5, .0070, .022), wide=(.013, .008), pad=.001, st=((.236, .012, 1.480), (.229, .012, 1.508)), cuff_ease=.030, ease_waist=.007, ease_above=.014, ease_hip=.003, sleeve_ease=.022, gape=GAPE, taper=(None, TAIL))

    CLOTH = dict(bend=.12, gsm=.65)
    FINE = 0; FINEKW = dict(frames=36, quality=9, bend=.030)

    def coat(s, frames=75, **kw):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); a = {**s.COAT, **kw}; col = [(rig.skin(m1.V, m1.W, s.M, m1.names), m1.F)]; t2 = T.Trunk(m2); g = C.coat(m2, t2, s.J, **a); D, V = f.drape("h_coat_" + s.pose, g, s.M, col, legs=.15, frames=frames, quality=8, **s.CLOTH); D["F"] = f.outward(D, V, g, s.J2)
        if s.FINE:  # the same coat with four times as many quads goes on hanging from where the first one stopped: small folds
            G = C.coat(m2, t2, s.J, fine=2, **a); FL = f.finer(g, D["R"], G); D2, V2 = f.drape("h_coatf_" + s.pose, G, s.M, col, legs=.15, start=f.finer(g, V, G), flat=FL, **s.FINEKW); D2["F"] = f.outward(D2, V2, G, s.J2); V = V.copy()
            for n, p in g.panels.items(): V[p["id"]] = V2[G.panels[n]["id"][::2, ::2]]
        s.g, s.D = g, D; V = s.relax(s.armhole(V), s.IRON if s.pose == "a" else ()); lay = s.cinch(V); s.V = lay(V); W, F = f.weld(D, s.V)
        if s.FINE: s.G2, s.D2, s.V2 = G, D2, lay(V2)
        s.P.put("coat", W, F, WOOL, .0038, 1, .9); s.P.inside("coat", "#46442f"); s.W, s.F = W, F; s.dye(); s.lapels(); s.turnback(); s.belt(); s.back(); s.buttons(); s.cuff(); s.flaps()

    def dye(s):
        W = s.W; b = T.Body(W, s.F); z = W[:, 2]; n1, n2 = noise(W, .22, 41), noise(W, .05, 42); rgb = np.tile(hexc("#232427"), (len(W), 1)) * (1 + .10 * n1 + .06 * n2)[:, None]
        fade = smoothstep((b.N[:, 2] - .25) / .5) * smoothstep((z - 1.38) / .12); rgb = rgb * (1 - .45 * fade[:, None]) + hexc("#45433a") * .45 * fade[:, None]
        seam = np.zeros(len(W)); t = T.cKDTree(np.concatenate([s.V[s.D["sew"][:, 0]]])); d, _i = t.query(W); seam = np.exp(-(d / .010) ** 2) * (.6 + .4 * n2); rgb = rgb * (1 - .55 * seam[:, None]) + hexc("#4c4b36") * .55 * seam[:, None]
        mud = smoothstep((.42 + .12 * n1 + .05 * n2 - z) / .34); rgb = rgb * (1 - .62 * mud[:, None]) + hexc("#4b4134") * .62 * mud[:, None]; salt = np.exp(-((z - (.44 + .11 * n1 + .03 * n2)) / .012) ** 2); rgb = rgb * (1 - .30 * salt[:, None]) + hexc("#8d8674") * .30 * salt[:, None]; s.P.paint("coat", np.clip(rgb, 0, 1))

    def panel(s, name):
        """Grid of a simulated panel and its outward normals."""
        X = s.V[s.g.panels[name]["id"]]; du, dv = np.gradient(X, axis=1), np.gradient(X, axis=0); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
        c = X.mean((0, 1)); o = X - c * [0, 0, 1] - [0, 0, 0]; o[..., 2] = 0
        if (n * o).sum() < 0: n = -n
        return X, n

    def on(s, X, N, row, arc, h):
        """Point on a panel: fractional row, distance along the row from its first edge, height above the cloth."""
        row = np.clip(row, 0, len(X) - 1.001); i = int(row); w = row - i; A = X[i] * (1 - w) + X[i + 1] * w; n = N[i] * (1 - w) + N[i + 1] * w; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))); p = np.array([np.interp(arc, l, A[:, k]) for k in range(3)]); q = np.array([np.interp(arc, l, n[:, k]) for k in range(3)]); return p + q / np.linalg.norm(q) * h

    def lapels(s):
        va = s.g.va
        for S, wmax, peak, r1 in (("Left", .118, 3.6, va + 8), ("Right", .098, 2.6, va + 7)):
            X, N = s.panel(S + "Front"); r0 = 2.0; nt, ns = 30, 12; G = np.zeros((nt + 1, ns + 1, 3))
            for i, t in enumerate(np.linspace(0, 1, nt + 1)):
                w = wmax * np.interp(t, [0, .10, .22, .5, .8, 1], [.62, .92, 1.0, .74, .32, .012]); up = -peak * np.interp(t, [0, .10, .22, .4], [1.0, .75, .2, 0])
                for j, u in enumerate(np.linspace(0, 1, ns + 1)): G[i, j] = s.on(X, N, r0 + t * (r1 - r0) + up * u ** 1.3, u * w, .0045 + .0085 * np.sin(np.pi * min(u * 3.2 + .12, 1)) * np.exp(-u * 3.0) + .0028 * u + .0015 * np.sin(t * 9 + u * 4))
            s.P.put("lapel" + S, G.reshape(-1, 3), T.grid_faces(nt + 1, ns + 1), WOOL, .0042, 1, .9)

    BW, BT, PADS, BOARD = .047, .0042, (.020, .037), .0140

    def cinch(s, V, n=200):
        """Lay the belt's inner face round the coat: tight at the waist, hanging lower on her left where the book pulls.
        Returns a function that presses cloth inside it, with a soft bulge above and below."""
        loop = belt_loop(s.g, V); L = resample(np.vstack([loop, loop[:1]]), n + 1)[:-1]
        for _ in range(14): L = .25 * np.roll(L, 1, 0) + .5 * L + .25 * np.roll(L, -1, 0)
        c = L.mean(0); a = np.arctan2(L[:, 1] - c[1], L[:, 0] - c[0]); L[:, 2] = c[2] + .006 - s.SAG * (.5 + .5 * np.cos(a + .10)) ** 1.6
        t = np.roll(L, -1, 0) - np.roll(L, 1, 0); o = np.cross(t, [0, 0, 1.0]); o /= np.linalg.norm(o, axis=1)[:, None]; o *= np.sign(((L - c) * o).sum(1).mean()); kt = cKDTree(L[:, :2])
        def frame(P): _d, i = kt.query(P[:, :2]); return i, (P - L[i])[:, 2], ((P - L[i]) * o[i]).sum(1)
        u = np.unique(s.D["F"]); u = u[np.abs(V[u, 2] - c[2]) < .12]; i, z, h = frame(V[u]); m = (np.abs(h) < .045) & (np.abs(z) < s.BW / 2 + .004); E = np.full(n, np.nan)
        for k in range(n):
            q = m & (np.minimum((i - k) % n, (k - i) % n) <= 2)
            if q.any(): E[k] = np.quantile(h[q], .70)
        E = np.interp(np.arange(n), np.nonzero(np.isfinite(E))[0], E[np.isfinite(E)])
        for _ in range(30): E = .25 * np.roll(E, 1) + .5 * E + .25 * np.roll(E, -1)
        E = E - s.TIGHT; P = L + o * (E - .0005)[:, None]; H_ = P[ConvexHull(P[:, :2]).vertices]; area = lambda Q: np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - Q[:, 1] * np.roll(Q[:, 0], -1))  # a belt under tension runs straight over every hollow
        if area(H_) * area(P) < 0: H_ = H_[::-1]
        L = resample(np.vstack([H_, H_[:1]]), n + 1)[:-1]; L = np.roll(L, -int(np.argmin(np.linalg.norm(L[:, :2] - P[0, :2], axis=1))), 0)
        for _ in range(12): L = .25 * np.roll(L, 1, 0) + .5 * L + .25 * np.roll(L, -1, 0)
        a = np.arctan2(L[:, 1] - c[1], L[:, 0] - c[0]); L[:, 2] = c[2] + .006 - s.SAG * (.5 + .5 * np.cos(a + .10)) ** 1.6
        t = np.roll(L, -1, 0) - np.roll(L, 1, 0); o = np.cross(t, [0, 0, 1.0]); o /= np.linalg.norm(o, axis=1)[:, None]; o *= np.sign(((L - c) * o).sum(1).mean()); kt = cKDTree(L[:, :2]); E = np.zeros(n); s.L, s.oL = L, o
        def lay(V):
            V = V.copy(); u = np.nonzero(np.abs(V[:, 2] - c[2]) < .14)[0]; i, z, h = frame(V[u]); ok = np.abs(h) < .055; z = np.abs(z); k = 1 - smoothstep((z - s.BW / 2 - .001) / .034); k2 = 1 - smoothstep((z - s.BW / 2 - .001) / .014); q = np.maximum(h - E[i], 0); V[u] -= o[i] * np.where(ok, q * k + .0035 * k2 * (q > 0), 0)[:, None]; return V
        return lay

    def belt(s):
        """Officer's belt with a two-pronged buckle, tail through the keeper, two dees for the cross strap and a ring for the chain."""
        w, th = s.BW, s.BT; L, o = s.L, s.oL; n = len(L); s.Larc = np.append(0, np.cumsum(np.linalg.norm(np.roll(L, -1, 0) - L, axis=1))); i = np.argmin(np.linalg.norm(L[:, :2] - [-.012, L[:, 1].min()], axis=1)); s.q0 = s.Larc[i]
        wv = .0006 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 9 + 1); X = np.stack([L + o * (h + wv * (h > 0))[:, None] + np.array([0, 0, 1.0]) * a * w for a, h in ((-.5, np.full(n, -.0012)), (-.5, np.full(n, th - .0012)), (-.5 + .022, np.full(n, th)), (0, np.full(n, th + .0003)), (.5 - .022, np.full(n, th)), (.5, np.full(n, th - .0012)), (.5, np.full(n, -.0012)))], 1); i = np.arange(n * 7).reshape(n, 7); s.P.put("belt", X.reshape(-1, 3), np.stack([i[:, :-1], i[:, 1:], np.roll(i, -1, 0)[:, 1:], np.roll(i, -1, 0)[:, :-1]], -1).reshape(-1, 4), LEATHER, 0, 0, .5)
        up = np.array([0, 0, 1.0]); nrm = lambda q: (lambda d: d / np.linalg.norm(d, axis=-1, keepdims=True))(s.bp(q, 0, 1.0) - s.bp(q, 0, 0.0)); r = .0030; hb = .031; wa = .029
        # tail: comes from under the far bar, over the hinge bar, along the belt, pointed end
        q = np.linspace(-.030, .152, 60); h = th + .0002 + (2 * r + .0006) * np.exp(-((q - wa) / .0085) ** 2) + th * smoothstep((q - wa + .012) / .012) - .0040 * (1 - smoothstep((q + .030) / .012)); W = (w - .006) * np.sqrt(np.clip(1 - np.clip((q - .124) / .0285, 0, 1) ** 2.2, .002, 1)); s.ribbon("belttail", s.bp(q, 0, h - th), nrm(q), W, th, up=up)
        # frame, two prongs, holes
        ang = np.linspace(0, 2 * np.pi, 49)[:-1]; sq = lambda c_: np.sign(c_) * np.abs(c_) ** .28; fq, fa = wa * sq(np.cos(ang)), hb * sq(np.sin(ang)); fh = np.where(fq > 0, th + r, 2 * th + r * .2 + .0020 * (1 - np.abs(fa) / hb)); s.P.put("buckle", *tube(s.bp(fq, fa, fh), r, 8, True), BRASS, 0, 0, .35, 1.0, 1); Lp, Lh = [], []
        for a in (-.0115, .0115):
            q = np.linspace(.019, -wa - .0042, 12); Lp.append(tube(s.bp(q, np.full(12, a), np.interp(q, [-wa - .004, -wa, -.02, .010, .019], [2 * th + 2 * r + .0010, 2 * th + 2 * r + .0016, 2 * th + r + .0018, 2 * th - .0002, th + .001])), np.interp(np.arange(12), [0, 9, 11], [.0023, .0021, .0014]), 8))
            for q1 in (.044, .069, .094, .119):
                if abs(q1 - .081) < .010: continue
                c, nn = s.bp(q1, a, 2 * th + .0004), nrm(np.array(q1)); t = np.cross(up, nn); e = np.linspace(0, 2 * np.pi, 13)[:-1]; Lh.append((np.concatenate([c + (np.cos(e)[:, None] * t + np.sin(e)[:, None] * up) * .0021]), [list(range(12))]))
        v, F = join(Lp); s.P.put("prongs", v, F, BRASS, 0, 0, .35, 1.0); v, F = join(Lh); s.P.put("beltholes", v, F, "#0a0807", 0, 0, .9)
        def loop(name, q1, wd, h1, th1=.0026, wrap=.0035):  # a leather keeper round belt and tail
            y = np.array([-w / 2 - wrap, -w / 2 - wrap, -w / 2 - wrap * .4, -w / 4, w / 4, w / 2 + wrap * .4, w / 2 + wrap, w / 2 + wrap]); hh = np.array([-.002, h1 * .5, h1, h1 + .0004, h1 + .0004, h1, h1 * .5, -.002]); y, hh = (np.interp(np.linspace(0, 7, 29), np.arange(8), q) for q in (y, hh)); P = s.bp(np.full(29, q1), y, hh); d = np.gradient(P, axis=0); t = np.cross(up, nrm(np.array(q1))); N = np.cross(d, t); N *= np.sign((N * (P - s.bp(q1, 0, -.03))).sum(1))[:, None]; s.ribbon(name, P, N / np.linalg.norm(N, axis=1)[:, None], wd, th1, up=t); return t
        loop("keeper", .081, .014, 2 * th + .0004); c = s.bp(.081, -w / 2 - .0125, th + .0030); t, nn = np.cross(up, nrm(np.array(.081))), nrm(np.array(.081)); e = np.linspace(0, 2 * np.pi, 25)[:-1]; s.P.put("chainring", *tube(c + np.cos(e)[:, None] * t * .0105 + np.sin(e)[:, None] * (up * .0100 + nn * .0016), .0019, 6, True), BRASS, 0, 0, .35, 1.0); s.ring = c - up * .0085
        # cross strap: dee before the hip, over the chest, under the right shoulder flap, down the back, dee behind the hip
        lh = s.J2["LeftUpperLeg"]; s.qh = s.qat(lh[0] + .12, lh[1] - .006); s.hip = s.bp(s.qh, 0, th); S = s.surface("coat", "lapelRight", "lapelLeft"); ra = s.J2["RightUpperArm"]; ends = []
        for k, q1 in enumerate((s.qh - .072, s.qh + .074)):
            ends.append((q1, loop("deeloop%d" % k, q1, .021, th + .0004)))
        A0, B0 = s.bp(ends[0][0], w / 2 + .016, th + .004), s.bp(ends[1][0], w / 2 + .016, th + .004); sh = np.array([ra[0] + s.CROSS, ra[1] + .002, ra[2] + .070])
        Q = spline([A0, (.035, -.150, 1.330), (-.060, -.130, 1.440), sh + [.004, -.050, -.012], sh, sh + [.002, .055, -.018], (-.075, .115, 1.40), (.045, .115, 1.285), B0], 90)
        SF = s.surface("coat", "lapelRight", "lapelLeft", "waistcoat", "shirt"); iz = int(np.argmax(Q[:, 2])); fr_ = np.arange(len(Q)) < iz - 4  # taut across the chest, lying on the back
        for it in range(14):
            for _i in range(10 if it < 10 else 2): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
            Q = np.where(fr_[:, None], SF.push(Q, .0034, 1), Q); q_ = S.drop(Q, .0014, 1); Q[2:-2] = np.where(fr_[2:-2, None], Q[2:-2], q_[2:-2])
            a_ = Q[:iz + 1], Q[iz:]; Q = np.concatenate([resample(a_[0], iz + 1), resample(a_[1], len(Q) - iz)[1:]]); Q[iz] = Q[iz] * [0, 1, 1] + sh * [1, 0, 0]
        Q = resample(Q, 110); SL = s.surface("lapelRight", "lapelLeft")
        for _ in range(6):
            e, n_, c_ = SL.dist(Q, 8); near = (SL.t.query(Q)[0] < .022) & (np.arange(len(Q)) < 66); h_ = np.where(near, np.clip(.0048 - e, 0, .014), 0)
            for _i in range(3): h_[1:-1] = np.maximum(h_[1:-1], .25 * h_[:-2] + .5 * h_[1:-1] + .25 * h_[2:])
            Q[2:-2] += (n_ * h_[:, None])[2:-2]
        Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]; _e, N, _c = S.dist(Q, 24); N[0], N[-1] = nrm(np.array(ends[0][0])), nrm(np.array(ends[1][0]))
        for _ in range(8): N[1:-1] = .25 * N[:-2] + .5 * N[1:-1] + .25 * N[2:]
        N /= np.linalg.norm(N, axis=1)[:, None]; s.ribbon("cross", Q, N, .031, .0036); s.crossQ, s.crossN = Q, N; Ld, Ls = [], []
        for k, (q1, t) in enumerate(ends):  # brass dee held by the loop, strap end folded over it and closed with a stud
            P0, d = (Q[0], Q[6] - Q[0]) if k == 0 else (Q[-1], Q[-7] - Q[-1]); d = d / np.linalg.norm(d); n0 = N[0] if k == 0 else N[-1]; b = np.cross(n0, d); b /= np.linalg.norm(b); base = s.bp(q1, w / 2 + .0035, th + .0032); e = np.linspace(0, np.pi, 15); D = [base + b * .0165 * np.cos(x) + (P0 - base + d * .004) * np.sin(x) for x in e] + [base + b * x for x in np.linspace(-.0165, .0165, 8)[1:-1]]; Ld.append(tube(np.array(D), .0019, 6, True))
            m = np.arange(1, 13) if k == 0 else np.arange(len(Q) - 2, len(Q) - 14, -1); s.ribbon("crossend%d" % k, Q[m] + N[m] * .0036, N[m], .029 * np.sqrt(np.clip(1 - (np.arange(12) / 11.2) ** 4, .05, 1)), .0034); j = m[7]; Ls.append(button(Q[j] + N[j] * .0070, N[j], .0058))
        v, F = join(Ld); s.P.put("dees", v, F, BRASS, 0, 0, .35, 1.0); v, F = join(Ls); s.P.put("studs", v, F, BRASS, 0, 0, .35, 1.0); s.L0 = s.L; s.L = s.L + o * th

    def back(s):
        """The back seam stands open over an olive gusset and is laced across five cords, like the spine of a book."""
        XL, NL = s.panel("LeftBack"); XR, NR = s.panel("RightBack"); z = s.g.panels["LeftBack"]["X"][:, 0, 2]; op = np.nonzero(s.g.gape)[0]; r0, r1 = op[0] - 1, op[-1] + 1; zs = np.linspace(z[r0 + 1] - .012, z[r1 - 1] + .010, 5); R = [np.interp(-q, -z, np.arange(len(z))) for q in zs]
        G = np.array([[s.on(XL, NL, r, .016, -.0050), s.on(XL, NL, r, .003, -.0046), s.on(XL, NL, r, .0, -.0040) * .7 + s.on(XR, NR, r, .0, -.0040) * .3, s.on(XL, NL, r, .0, -.0036) * .5 + s.on(XR, NR, r, .0, -.0036) * .5, s.on(XR, NR, r, .0, -.0040) * .7 + s.on(XL, NL, r, .0, -.0040) * .3, s.on(XR, NR, r, .003, -.0046), s.on(XR, NR, r, .016, -.0050)] for r in np.linspace(r0, r1, 40)]); s.P.put("gusset", G.reshape(-1, 3), T.grid_faces(40, 7), OLIVE, .0010, 1, .9); s.gussetG = G
        Lb, Lt = [], []; hw = [np.linalg.norm(s.on(XL, NL, r, 0, 0) - s.on(XR, NR, r, 0, 0)) / 2 for r in R]
        for k, r in enumerate(R):  # each cord lies in the gap and runs on under the cloth, which rides over it
            wd = .058 - .004 * k; a = np.linspace(1, 0, 14); dip = lambda q: np.interp(q, [0, .10, .25, 1], [-.0012, -.0010, -.0022, -.0098]); pts = np.array([s.on(XR, NR, r, q * wd, dip(q)) for q in a] + [s.on(XL, NL, r, q * wd, dip(q)) for q in a[::-1]]); Lb.append(tube(pts, .0062, 10))
        v, F = join(Lb); s.P.put("bands", v, F, WOOL, 0, 0, .9); E = .0115
        for k in range(min(len(R), s.CORDS) - 1):  # the lace goes down through one edge and up through the other
            d = (R[k + 1] - R[k]) * .20
            for q in (0, 1):
                A, NA, B, NB = (XR, NR, XL, NL) if q else (XL, NL, XR, NR); p0, p1 = s.on(A, NA, R[k] + d, E, .0012), s.on(B, NB, R[k + 1] - d, E, .0012); m = lambda t, h: s.on(A, NA, R[k] + d + (R[k + 1] - R[k] - 2 * d) * t, 0, h) * (1 - t) + s.on(B, NB, R[k] + d + (R[k + 1] - R[k] - 2 * d) * t, 0, h) * t; Lt.append(tube(spline([s.on(A, NA, R[k] + d, E + .001, -.0030), p0 + (m(.05, .0032) - p0) * .3, m(.10, .0032), m(.5, .0030 + .0030 * q), m(.90, .0032), p1 + (m(.95, .0032) - p1) * .3, s.on(B, NB, R[k + 1] - d, E + .001, -.0030)], 18), .0019, 6))
            for A, NA in ((XL, NL), (XR, NR)): Lt.append(tube(spline([s.on(A, NA, R[k + 1] - d, E, -.0030), s.on(A, NA, R[k + 1] - d * .7, E, .0022), s.on(A, NA, R[k + 1], E * .8, .0080), s.on(A, NA, R[k + 1] + d * .7, E, .0022), s.on(A, NA, R[k + 1] + d, E, -.0030)], 12), .0019, 6))
        for q, (A, NA) in ((-1, (XL, NL)), (1, (XR, NR))):  # knotted below the last cord, ends hang over the belt
            p = s.on(A, NA, R[-1] + 1.1, 0, .0045); c = (s.on(XL, NL, R[-1] + 1.0, 0, .0050) + s.on(XR, NR, R[-1] + 1.0, 0, .0050)) / 2; Lt.append(tube(spline([s.on(A, NA, R[-1] + .4, E, -.0030), s.on(A, NA, R[-1] + .7, E * .6, .0040), c + [0, .002, 0], c + [.010 * -q, .009, -.022], c + [.016 * -q, .010, -.058 - .010 * q], c + [.012 * -q, .008, -.092 - .022 * q]], 24), .0019, 6))
        v, F = join(Lt); s.P.put("lacing", v, F, THREAD, 0, 0, .7)

    def buttons(s):
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; L = []
        for zz, arc, rad in ((1.262, .046, .0135), (1.262, .150, .0135), (1.120, .050, .0135), (1.115, .154, .0110), (1.000, .052, .0135)):
            r = np.interp(-zz, -z, np.arange(len(z))); p, q = s.on(X, N, r, arc, .0025), s.on(X, N, r, arc, .02); n = (q - p) / np.linalg.norm(q - p); L.append(button(p, n, rad))
        v, F = join(L); s.P.put("buttons", v, F, BRASS, 0, 0, .4, 1.0)

    def cuff(s):
        """Left sleeve turned back twice: olive inside, because the dye never reached it."""
        q = s.g.panels["LeftSleeve"]["id"]; X = s.V[q[:, :-1]]; m = len(X) - 1; w = 7; ring = X[m - w:m + 1]; c = ring.mean(1, keepdims=True); o = ring - c; r = np.linalg.norm(o, axis=2, keepdims=True); o = o / r; R = [ring[-1] - o[-1] * .001]
        for i in range(w + 1): R.append(ring[w - i] + o[w - i] * (.0062 + .0052 * (i / w) ** 1.2))
        R = np.array(R); n = R.shape[1]; i = np.arange(len(R) * n).reshape(-1, n); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); s.P.put("cuff", R.reshape(-1, 3), F, OLIVE, .0040, 1, .9)

    def flaps(s):
        """Pocket flaps and shoulder straps: what says army greatcoat even in the dark."""
        for S, z0, a0, w, drop in (("Right", 1.050, .150, .138, .016), ("Left", 1.050, .175, .150, .026)):
            X, N = s.panel(S + "Front"); z = s.g.panels[S + "Front"]["X"][:, 0, 2]; nu, nv = 16, 7; G = np.zeros((nv + 1, nu + 1, 3)); prof = []
            for i, v in enumerate(np.linspace(0, 1, nv + 1)):
                for j, u in enumerate(np.linspace(0, 1, nu + 1)):
                    zz = z0 - drop * u - (.062 + .006 * np.sin(np.pi * u)) * v; a_ = a0 + w * u
                    if i == 0: prof.append(np.array([s.on(X, N, k_, a_, 0)[2] for k_ in range(s.g.va, len(X))]))
                    G[i, j] = s.on(X, N, s.g.va + np.interp(-zz, -prof[j], np.arange(len(prof[j]))), a_, .0040 + .0040 * v)
            s.P.put("flap" + S, G.reshape(-1, 3), T.grid_faces(nv + 1, nu + 1), WOOL, .0040, 1, .9); p = G[-2, nu // 2]; n = np.cross(G[-2, nu // 2 + 1] - p, G[-3, nu // 2] - p); n *= np.sign(n @ (p - s.J2["Hips"]) ); n /= np.linalg.norm(n)
            s.P.put("flapb" + S, *button(p + n * .003, n, .0105), "#2b241c" if S == "Right" else BRASS, 0, 0, .4, 0.0 if S == "Right" else 1.0)
        S_ = s.surface("coat"); C_ = s.surface("coat", "cross")
        for S in s.STRAPS:  # along the shoulder seam, sewn into the sleeve head, buttoned near the collar
            q = resample(s.V[s.g.ids[S + "F"][0]][::-1], 60); B = C_ if S == "Right" else S_; nt, nw = 22, 8; G = np.zeros((nt + 1, nw + 1, 3)); ln = .118
            for a, t in enumerate(np.linspace(0, 1, nt + 1)):
                k = min(t * ln / (np.linalg.norm(q[1] - q[0]) * 59) * 59, 58.0); m = int(k); c = q[m] * (1 - k + m) + q[m + 1] * (k - m); d = q[m + 1] - q[m]; side = np.cross(d, [0, 0, 1.0]); side /= np.linalg.norm(side); w = .0225 - .0035 * t; u = np.linspace(-1, 1, nw + 1); G[a] = c + side * (u * w)[:, None] - d / np.linalg.norm(d) * (.013 * np.abs(u) ** 1.3 * smoothstep((t - .80) / .2))[:, None]
            G = B.drop(G, .0036, 5); e, n, _c = B.dist(G)
            for _ in range(5): G[1:-1, 1:-1] = .2 * (G[1:-1, 1:-1] + G[2:, 1:-1] + G[:-2, 1:-1] + G[1:-1, 2:] + G[1:-1, :-2]); G[1:-1, 0], G[1:-1, -1] = .25 * G[:-2, 0] + .5 * G[1:-1, 0] + .25 * G[2:, 0], .25 * G[:-2, -1] + .5 * G[1:-1, -1] + .25 * G[2:, -1]
            G[0] -= n[0] * .0030; s.P.put("epaulette" + S, G.reshape(-1, 3), T.grid_faces(nt + 1, nw + 1), WOOL, .0024, 1, .9); p = G[-5, nw // 2]; nn = np.cross(G[-4, nw // 2] - G[-6, nw // 2], G[-5, nw // 2 + 1] - G[-5, nw // 2 - 1]); nn *= np.sign(nn[2]); nn /= np.linalg.norm(nn); s.P.put("epb" + S, *button(p + nn * .0016, nn, .0092), BRASS, 0, 0, .4, 1.0)

    # ---------------------------------------------------------------- covers, book, chain, hair
    def collar(s, **kw):
        k = dict(h=.268, width=.200, open_=(26, 34), lean=7, rise=(-22, -24), base=(0, .112, 1.576), gap=.034, hs=.136, lift=.024); k.update(kw); s.boards_(**k)

    def boards_(s, h, width, open_, lean, rise, base, gap, hs, lift):
        """Her collar: the two covers of the folio and its hollow spine, sewn to what is left of the coat collar."""
        s.cover = {}; s.bk = dict(h=h, width=width, open_=open_, lean=lean, rise=rise, base=base, gap=gap, hs=hs); th = s.BOARD; ht = th / 2
        for q in (1, -1):
            V, F = board_shape(width, h, q < 0, th); a = open_[q < 0] * DEG; ex = np.array([q * np.cos(a), -np.sin(a), 0]); ez = np.array([0, 0, 1.0]); out = np.array([q * np.sin(a), np.cos(a), 0]); R = np.stack([ex, ez, out], 1)
            if q < 0: F = F[:, ::-1]
            m = len(V) // 2
            R = rig.rot(np.array([1.0, 0, 0]), -lean) @ rig.rot(np.cross(ex, ez), rise[q < 0]) @ R; S = "LR"[q < 0]; bs = np.array(base) + [q * (gap + .006), 0, lift]; at = lambda P, R=R, bs=bs: bones(s.M, "UpperChest", place(P, R, bs)); s.cover[S] = at; s.P.put("board" + S, at(V), F, CALF, 0, 0, .5, 0, 0)
            rgb = np.tile(hexc("#38231b"), (len(V), 1)); nn = noise(V, .06, 31 + q); rgb *= (1 + .18 * nn)[:, None]; u, v = V[:, 0] / width, V[:, 1] / h; top = np.interp(u, *BREAK) if q < 0 else np.ones(len(u)); ed = np.minimum(np.minimum((1 - u) * width, v * h), (top - v) * h); wear = smoothstep((.007 + .003 * nn - ed) / .006); rgb = rgb * (1 - .6 * wear[:, None]) + hexc("#79593b") * .6 * wear[:, None]
            if q < 0: tear = smoothstep((.006 - (top - v) * h) / .003) * (u > .0); rgb = rgb * (1 - tear[:, None]) + hexc("#8f7f62") * tear[:, None]  # the break shows the oak
            full = np.minimum(np.minimum((1 - u) * width, u * width + .02), np.minimum(v, 1 - v) * h); fr = np.maximum(np.exp(-((full - .021) / .0022) ** 2), .7 * np.exp(-((full - .030) / .0014) ** 2)) * (np.arange(len(V)) < m); inner = np.arange(len(V)) >= m; mar = marble(V[:, :2]); rgb = np.where(inner[:, None], mar * (1 - .5 * wear[:, None]), rgb * (1 - .6 * fr[:, None]) + hexc("#7d6a42") * .6 * fr[:, None]); s.P.paint("board" + S, rgb)
            # brass shoes on the outer corners, where they still exist: one folded sheet each
            Lm = []; warp = lambda x, y: .010 * ((x / width - .5) ** 2 * 1.2 + (y / h - .5) ** 2 * .8 + .5 * x / width * y / h)
            for cy in ((0, 1) if q > 0 else (0,)):
                c0 = np.array([width, h * cy]); dx, dy = np.array([-1.0, 0]), np.array([0, 1.0 - 2 * cy]); t = .040; g = .0010; pr = [c0 - dx * g - dy * g, c0 - dy * g + dx * t, c0 + dx * t * .56 + dy * t * .44 + (dx + dy) * -.0035, c0 + dx * t * .44 + dy * t * .56 + (dx + dy) * -.0035, c0 - dx * g + dy * t]; top_ = np.array([[*p, ht + .0011 + warp(*p)] for p in pr]); bot = np.array([[*p, -ht - .0011 + warp(*p)] for p in pr]); V5 = np.concatenate([top_, bot]); sg = (1 - 2 * cy) * q > 0; f5 = [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5], [1, 0, 5, 6], [0, 4, 9, 5]]; Lm.append((V5, f5 if sg else [x[::-1] for x in f5]))
            v_, F_ = join(Lm); s.P.put("shoe" + S, at(v_), F_, BRASS, 0, 0, .42, 1.0, 0)
        # spine: hollow back with five raised bands
        up = np.array([0, np.sin(lean * DEG), np.cos(lean * DEG)]); nv, nu = 90, 25; v = np.linspace(-.02, 1, nv); u = np.linspace(-1, 1, nu); tz = 1 - .16 * smoothstep((u + .5) / 1.1) + .035 * np.sin(u * 9) * np.abs(u) + .02 * np.sin(u * 23 + 1); bd = sum(np.exp(-((v - c) / (.017 * h / hs)) ** 4) for c in (.20, .52, .84)); G = np.zeros((nv, nu, 3)); bw = np.array([0, np.cos(lean * DEG), -np.sin(lean * DEG)])
        for k in range(nv): bulge = ht * .4 + .019 * (1 - np.abs(u) ** 2.2) + .0052 * bd[k] * (1 - .35 * np.abs(u) ** 3); G[k] = np.stack([u * (gap + .008), 0 * u, 0 * u], 1) + bulge[:, None] * bw + up[None] * (hs * v[k] * np.where(v[k] > 0, 1 + (tz - 1) * max(v[k], 0) ** 2, 1))[:, None]
        V = G.reshape(-1, 3) + base; s.spineG = bones(s.M, "UpperChest", V).reshape(nv, nu, 3); s.P.put("spine", s.spineG.reshape(-1, 3), T.grid_faces(nv, nu)[:, ::-1], "#2e1c16", .003, 1, .5); b_ = np.repeat(bd, nu); uu = np.tile(np.abs(u), nv); rgb = hexc("#38231b") * (1 + .15 * noise(V, .04, 77))[:, None]; hi = b_ * (1 - uu ** 2) * .55; rgb = rgb * (1 - hi[:, None]) + hexc("#79593b") * hi[:, None]; lab = smoothstep((np.repeat(v, nu) - .955) / .03) * 1.2; rgb = rgb * (1 - .45 * lab[:, None]) + hexc("#6b5a45") * .45 * lab[:, None]; s.P.paint("spine", rgb)
        s.stand_(ht)

    def stubs(s, base=(0, .112, 1.576), h=.144, lean=7):
        """What stays in a binding when the text block is cut out: a fan of narrow stubs along the spine, right behind her neck."""
        r = np.random.default_rng(12); L = []; up = np.array([0, np.sin(lean * DEG), np.cos(lean * DEG)])
        for a in np.linspace(-36, 36, 13) + r.normal(0, 1.5, 13):
            w0 = r.uniform(.018, .040) ; d = np.array([np.sin(a * DEG), -np.cos(a * DEG) * .55 - .10, 0]); d /= np.linalg.norm(d); nv, nu = 26, 5; v = np.linspace(.02, 1, nv); hh = h * r.uniform(.90, .99); edge = w0 * (1 + .20 * np.sin(v * r.uniform(5, 14) + r.uniform(0, 6)) + .12 * np.sin(v * 41 + a) + .3 * (r.random(nv) < .08))
            X = np.stack([np.array(base) + [0, -.012, 0] + up * (hh * v)[:, None] + d * (edge * u)[:, None] + np.array([0, 0, 0]) for u in np.linspace(0, 1, nu)], 1); c = np.cross(d, up); X += c * (.004 * np.sin(v * 3 + a)[:, None] * np.linspace(0, 1, nu)[None] ** 2)[..., None]; L.append((X.reshape(-1, 3), T.grid_faces(nv, nu).tolist()))
        v, F = join(L); s.P.put("stubs", bones(s.M, "UpperChest", v), np.array(F), BONE, .0007, 0, .9); s.P.paint("stubs", hexc(BONE) * (.78 + .16 * noise(v, .03, 3) - .25 * smoothstep((base[2] + .05 - v[:, 2]) / .05))[:, None])

    def book(s, z=.835, tilt=5, size=(.212, .276, .080), swag=True):
        """A girdle book, the way monks carried them: no boards (she wears those), the block wrapped in the sleeve cut off her coat,
        gathered above it, whipped with cord and hung in a leather frog on the belt. The cuff with its buttons opens above the whipping."""
        W = s.W; X, Y, Z = size; y0 = s.J2["LeftUpperLeg"][1] - .006; e = lambda zz: np.quantile(W[(np.abs(W[:, 2] - zz) < .03) & (np.abs(W[:, 1] - y0) < .11) & (W[:, 0] > 0)][:, 0], .97); x1, x2 = e(z + .12), e(z - .12); lay = np.degrees(np.arctan2(x2 - x1, .24)); x = max((x1 + x2) / 2, x1 - .01) + Z / 2 + .014
        R0 = np.stack([np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0])], 1); R = rig.rot([1, 0, 0], tilt) @ rig.rot([0, 1, 0], -np.clip(lay, -4, 18)) @ R0; c = np.array([x, y0, z]); w = lambda p: c + np.asarray(p) @ R.T; s.bookR, s.bookc, s.bsize = R, c, size
        L = s.L; bp = s.bp(s.qh); bn = s.bp(s.qh, 0, 1.0) - bp; bn /= np.linalg.norm(bn); t0 = np.cross([0, 0, 1.0], bn); zn = bp[2] - .084; q = W[(np.abs(W[:, 2] - zn) < .016) & (np.abs((W - bp) @ t0) < .045) & ((W - bp) @ bn > -.06) & ((W - bp) @ bn < .045)]; hh = max(((q - bp) @ bn).max() + .0025, .0012); nk = bp + bn * (hh + .0036 + .0200); nk[2] = zn; NK = (nk - c) @ R  # the neck of the sack in book space, tight against the hip
        th = lambda q: Z * (.90 + .20 * (q / X + .5))  # damp has swollen the fore edge
        # page block: bottom, hollow fore edge, top
        nu, per = 60, []; cr = .004
        P2 = resample(np.array([[-X / 2 + .004, -Y / 2, 0], [X / 2 - .010, -Y / 2, 0], [X / 2 - .006, -Y / 2 + cr, 0], [X / 2 - .006, Y / 2 - cr, 0], [X / 2 - .010, Y / 2, 0], [-X / 2 + .004, Y / 2, 0]]), 90); u = np.linspace(-.5, .5, nu + 1); rr = np.random.default_rng(4); pg = np.convolve(rr.normal(0, 1, nu + 9), np.ones(3) / 3, "same")[4:-4]; G = np.zeros((90, nu + 1, 3))
        for a, p in enumerate(P2):
            f1 = np.clip((p[0] / X + .5), 0, 1) ** 6; sag = .0035 * np.sin(p[1] * 21 + 1) * f1; G[a] = np.stack([p[0] - .010 * f1 * np.cos(np.pi * u) + .0016 * pg * f1, p[1] + .0012 * pg * (1 - f1) * np.sign(p[1]), u * (th(p[0]) - .004) + sag], 1)
        s.P.put("pages", w(G.reshape(-1, 3)), T.grid_faces(90, nu + 1), BONE, 0, 0, .9); line = np.tile(.80 + .20 * np.clip(np.convolve(rr.normal(0, 1.2, nu + 5), np.ones(2) / 2, "same")[2:-2], -1, 1), 90); V = G.reshape(-1, 3); s.P.paint("pages", hexc(BONE) * (line * (1 - .35 * smoothstep(noise(V, .09, 6) - .1)))[:, None])
        # paper slips, her place marks
        L2 = []
        for k in range(11):
            onTop = k % 4 == 3; zz = rr.uniform(-.40, .40) * Z; wd = rr.uniform(.010, .018); ln = rr.uniform(.012, .034); t = np.linspace(-.02, ln, 7); cu = rr.uniform(-1, 1) * 9
            if onTop: y1 = rr.uniform(-.05, .09); q = np.stack([np.stack([np.full(7, y1 + b * wd), Y / 2 + t, zz + cu * np.maximum(t, 0) ** 2], 1) for b in (-.5, .5)], 1)
            else: y1 = rr.uniform(-.44, .44) * Y; q = np.stack([np.stack([X / 2 - .010 + t, y1 + b * wd - 6 * np.maximum(t, 0) ** 2, zz + cu * np.maximum(t, 0) ** 2], 1) for b in (-.5, .5)], 1)
            L2.append((q.reshape(-1, 3), T.grid_faces(7, 2).tolist()))
        v, F = join(L2); s.P.put("slips", w(v), np.array(F), "#c9b98f", .0006, 0, .9)
        # the wrap: one piece of wool from the outer fore edge round the spine to the inner one, gathered at the neck
        nc, nb, ng = 96, 16, 22; cc = np.linspace(0, 1, nc); rows = []; o = .0045; zf, zs = th(X / 2) / 2 + o, th(-X / 2) / 2 + o
        base = [np.array([X / 2 + .012 - (X + .012) * q, -(zf + (zs - zf) * q), 0]) for q in np.linspace(0, 1, 30)] + [np.array([-X / 2 - .020 * np.sin(q), -zs * np.cos(q), 0]) for q in np.linspace(0, np.pi, 16)[1:-1]] + [np.array([-X / 2 + (X + .012) * q, zs + (zf - zs) * q, 0]) for q in np.linspace(0, 1, 30)]
        B = resample(np.array(base), nc)[:, :2]; tg = np.gradient(B, axis=0); nn = np.stack([tg[:, 1], -tg[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]; nn *= np.sign((nn * (B - B.mean(0))).sum()); ang = np.pi * (1 - 2 * cc)  # 0 front? the slit faces the fore edge
        KN = np.stack([.0175 * np.cos(ang * .97), -.0150 * np.sin(ang * .97)], 1); pl = np.cos(2 * np.pi * (8.5 * cc + .22 * np.sin(2 * np.pi * cc * 2 + 1))); wr = noise(np.stack([B[:, 0], cc * 0, B[:, 1]], 1), .07, 5)
        for t in np.linspace(0, 1, nb + 1): y = -Y / 2 - .012 + (Y + .016) * t; rows.append(np.stack([B[:, 0] + nn[:, 0] * (.0022 * np.sin(cc * 40 + t * 5) * t ** 2 + .0014 * wr) + .003 * np.sin(t * 17) * (np.abs(cc - .5) > .49), np.full(nc, y) + .004 * np.sin(cc * 55) * (t < .02), B[:, 1] + nn[:, 1] * (.0022 * np.sin(cc * 40 + t * 5) * t ** 2 + .0014 * wr)], 1))
        y1 = Y / 2 + .004; B2 = resample(np.array([[X / 2 + .012, -.003 - (zf - .003) * q, 0] for q in np.linspace(0, 1, 12)] + [list(p) for p in base] + [[X / 2 + .012, zf - (zf - .003) * q, 0] for q in np.linspace(0, 1, 12)]), nc)[:, :2]  # above the block the two edges meet
        for t in np.linspace(0, 1, ng + 1)[1:]:  # drawn tight from the corners of the block to the neck
            cl = smoothstep(t / .28); k = t ** .92; Bt = B * (1 - cl) + B2 * cl; A = Bt * (1 - k) + KN * k; amp = .0050 * np.sin(np.pi * np.clip(t * .88, 0, 1)) ** 1.3 + .0013 * t; q = A + (nn * (1 - k) + KN / .0165 * k) * (amp * pl)[:, None]; m = NK * [k, 0, k]; rows.append(np.stack([q[:, 0] + m[0], np.full(nc, y1 + (NK[1] - y1) * t) - .004 * np.sin(np.pi * t) + .003 * amp / .005 * pl * (1 - t), q[:, 1] + m[2]], 1))
        outv = (bn @ R); outv /= np.linalg.norm(outv); tv = np.array([outv[2], -outv[0]]); ov = np.array([outv[0], outv[2]]); r0 = np.stack([np.cos(ang), -np.sin(ang)], 1); r0 = r0 @ (np.outer(ov, ov) * .88 + np.outer(tv, tv) * 1.12); rim = nb + 1 + ng + 9
        for dy, rad, am in ((.006, .0166, .0013), (.012, .0166, .0013), (.018, .0176, .0016), (.026, .0240, .0028), (.036, .0325, .0030), (.048, .0395, .0024), (.060, .0435, .0016), (.0715, .0455, .0012), (.0750, .0468, .0010), (.0762, .0495, .0010), (.0750, .0522, .0010), (.0705, .0540, .0010), (.058, .0555, .0012), (.045, .0562, .0014), (.033, .0560, .0016), (.0290, .0550, .0016), (.0285, .0520, .0016)):  # the cuff opens above the cord: turned back like the one on her left arm
            g = max(dy - .018, 0) / .058; q = r0 * (rad + am * pl + .0012 * np.sin(ang * 2 + dy * 40) * g)[:, None]; ctr = NK + np.array([0, dy, 0]) + outv * (.033 * g ** 1.15); rows.append(np.stack([ctr[0] + q[:, 0], ctr[1] - .30 * (q @ ov) * g, ctr[2] + q[:, 1]], 1))
        cu = np.array(rows[nb + 1 + ng:]); P = w(cu.reshape(-1, 3)); d = (P - bp) @ bn; P += bn * np.maximum(np.where(P[:, 2] > bp[2] - .034, .0075, hh + .002) - d, 0)[:, None]; cu = ((P - c) @ R).reshape(cu.shape); rows[nb + 1 + ng:] = list(cu)
        RW = np.array(rows); s.wrap = RW; nr = len(RW); s.P.put("wrap", w(RW.reshape(-1, 3)), T.grid_faces(nr, nc)[:, ::-1], WOOL, .0038, 1, .9); vv = w(RW.reshape(-1, 3)); rgb = np.tile(hexc("#232427"), (len(vv), 1)) * (1 + .12 * noise(vv, .05, 44))[:, None]; tt = np.repeat(np.arange(nr), nc); cf = (tt >= rim) * 1.0; s.P.inside("wrap", "#46442f"); rgb = rgb * (1 - .8 * cf[:, None]) + hexc(OLIVE) * .8 * cf[:, None]; e1 = np.tile(np.exp(-((np.minimum(cc, 1 - cc)) / .012) ** 2), nr); s.P.paint("wrap", rgb * (1 - .5 * e1[:, None]) + hexc("#4c4b36") * .5 * e1[:, None])
        # cord whipping, leather frog, buttons
        rg = np.linspace(0, 2 * np.pi, 25)[:-1]; Lw = []
        for k in range(7): Lw.append(tube(w(np.stack([NK[0] + .0207 * np.cos(rg) + .0006 * np.sin(rg * 3 + k), np.full(24, NK[1] - .027 + .0043 * k) + .0010 * np.sin(rg + k), NK[2] + .0186 * np.sin(rg)], 1)), .0021, 6, True))
        v, F = join([(a, np.asarray(b).tolist()) for a, b in Lw]); s.P.put("whipping", v, np.array(F), THREAD, 0, 0, .7)
        nkw = w(NK); s.nk = nkw; bw_ = s.BW; e = bp[2] - bw_ / 2 - nkw[2]; ph_ = [(bw_ / 2 - .006, -s.BT - .0014), (bw_ / 2 + .0015, -s.BT - .0014), (bw_ / 2 + .0046, -s.BT * .6), (bw_ / 2 + .0046, .0002), (bw_ / 2 + .0008, .0014), (0, .0012), (-bw_ / 2, .0012), (-bw_ / 2 - .3 * e, .0012 + .25 * (hh - .0012)), (-bw_ / 2 - .7 * e, .0012 + .72 * (hh - .0012)), (-bw_ / 2 - e, hh), (-bw_ / 2 - e - .020, hh + .0003), (-bw_ / 2 - e - .041, hh + .0004)]
        Q = spline(np.array([bp + [0, 0, a] + bn * h for a, h in ph_]), 60); z_ = Q[:, 2] - bp[2]; wd = np.interp(-z_, [-.03, bw_ / 2, bw_ / 2 + .5 * e, bw_ / 2 + e - .006, bw_ / 2 + e + .026, bw_ / 2 + e + .036, bw_ / 2 + e + .041], [.072, .069, .050, .042, .040, .031, .010]); s.ribbon("frog", Q, bn, wd, .0036, up=t0)
        for nm, a0, a1, rr_, wq in (("frogstrap", -104, 104, .0216, .0145), ("frogtab", -8, 34, .0248, .0125)): a = np.linspace(a0, a1, 24) * DEG; C_ = nkw + np.array([0, 0, .0095]) + bn * (np.cos(a) * rr_)[:, None] + t0 * (np.sin(a) * rr_ * 1.05)[:, None]; N_ = bn * np.cos(a)[:, None] + t0 * np.sin(a)[:, None]; wq = wq * np.sqrt(np.clip(1 - np.clip((np.arange(24) - 18) / 5.3, 0, 1) ** 2.4, .05, 1)) if nm == "frogtab" else wq; s.ribbon(nm, C_, N_, wq, .0028, up=[0, 0, 1.0])
        a = 24 * DEG; N_ = bn * np.cos(a) + t0 * np.sin(a); s.P.put("frogstud", *button(nkw + np.array([0, 0, .0095]) + bn * np.cos(a) * .0276 + t0 * np.sin(a) * .0290, N_, .0050), BRASS, 0, 0, .35, 1.0)
        Lb = []; ci = nb + 1 + ng + 12; cn = w(RW[ci].mean(0)); fr_ = np.array([0, -1.0, 0])
        for q in (.35, 1.05):  # the two sleeve buttons, now on the side that shows
            dr = np.cos(q) * bn + np.sin(q) * (t0 if t0 @ fr_ > 0 else -t0); c0 = np.argmax((w(RW[ci]) - cn) @ dr); p = w(RW[ci, c0]); n = p - cn; n[2] = 0; Lb.append(button(p + n / np.linalg.norm(n) * .0022, n, .0092))
        v, F = join(Lb); s.P.put("cuffbuttons", v, F, BRASS, 0, 0, .4, 1.0)
        # library chain: two turns round the block, the rest goes to the front of the belt
        Lc = []; s.turns = []
        for y in (-.078, .070):
            q = np.stack([B[:, 0] + nn[:, 0] * .0085, np.full(nc, y), B[:, 1] + nn[:, 1] * .0085], 1); fr = np.array([[X / 2 + .0135, y - .004, -zf * .5], [X / 2 + .0125, y - .006, 0], [X / 2 + .0135, y - .004, zf * .5]]); path = resample(np.vstack([q, fr[::-1], q[:1]]), 160); s.turns.append(path); Lc.append(chain(path, .028, .0031))
        v, F = join(Lc); s.P.put("bookchain", w(v), F, IRON, 0, 0, .4, .9)
        if swag:
            a = s.ring; b2 = w([X / 2 + .016, .064, -.010]); m = (a + b2) / 2 + [.0, -.045, -.105]; s.P.put("swag", *chain(resample(spline([a, m, b2], 60), 80), .028, .0032), IRON, 0, 0, .4, .9)

    def cull(s):
        """Take away what nobody can see: lower layers under the coat, so nothing can poke through."""
        t = T.Body(s.W, s.F); e = np.sort(np.concatenate([s.F[:, [0, 1]], s.F[:, [1, 2]], s.F[:, [2, 3]], s.F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); edge = np.zeros(len(s.W), bool); edge[np.unique(E[n == 1])] = True
        rim_ = edge.copy()
        for _ in range(3): edge[np.unique(E[edge[E].any(1)])] = True  # two centimetres of every lower layer stay under the edges
        def behind(V, N, C, off=.0090, reach=.085, step=.006):  # walk outward along the normal: how far away is the cover (9 = there is none)
            t = cKDTree(C); g = np.full(len(V), 9.0); near = np.nonzero(t.query(V, distance_upper_bound=reach + .02, workers=-1)[0] < 9)[0]
            for h in np.arange(-.030, reach, step):
                q = near[g[near] > 8]; d, i = t.query(V[q] + N[q] * h, distance_upper_bound=off, workers=-1); ok = np.isfinite(d); g[q[ok]] = ((C[i[ok]] - V[q[ok]]) * N[q[ok]]).sum(1)
            return g
        def inner(k):
            V, F = np.asarray(s.P[k][0], float), np.asarray(s.P[k][1]); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); m = np.ones(len(V), bool); m[np.unique(E[n == 1])] = False; return V[m]
        q = s.F[~edge[s.F].any(1)]; dense = lambda V, q: np.concatenate([V[np.unique(q)], V[q].mean(1)] + [(V[q[:, k]] + V[q[:, (k + 1) % 4]]) / 2 for k in range(2)]); Cv, Ca = dense(s.W, q), dense(s.W, s.F); s.Wv, s.Sv = inner("waistcoat"), inner("shirt")
        def islands(F, vis, few=80):  # a visible speck in the middle of a hidden part is a gap in the test, not a gap in the coat
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
            e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = e[vis[e].all(1)]; n = len(vis); _k, l = cc(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False); return vis & (np.bincount(l)[l] >= few)
        for k in ("waistcoat", "shirt", "trousers", "body"):
            V, F, *a = s.P[k]; V = np.asarray(V, float); F = np.asarray(F); N = T.Body(V, F).N; N = N * (np.sign((N * ((V - s.J2["Chest"]) * [1, 1, 0])).sum()) if k == "shirt" else 1); gap = behind(V, N, Cv); g0 = gap.copy()
            if k == "body": g1 = behind(V, N, np.concatenate([s.Sv, s.Wv])); g1 = np.where(V[:, 2] < 1.545 + s.J2["Neck"][2] - s.J["Neck"][2], g1, 9); gap = np.minimum(gap, g1); far = (np.linalg.norm(V - s.J2["RightHand"], axis=1) > .30) & (np.linalg.norm(V - s.J2["LeftHand"], axis=1) > .16); gap = np.where(far, gap, 9)
            if k == "shirt": gap = np.minimum(gap, behind(V, N, s.Wv))
            if k == "shirt": sh_need = np.maximum(.0048 - behind(V, N, s.Wv), 0)
            if k == "trousers": gap = np.where(V[:, 2] > 1.10, gap, 9)
            gap = np.where((k == "body") & (np.abs(V[:, 0] - s.J2["Neck"][0]) < .034) & (V[:, 1] < s.J2["Neck"][1] - .03) & (V[:, 2] > s.J2["Neck"][2] - .175), 9, gap); hid = ~islands(F, gap >= 8); d = cKDTree(V[~hid]).query(V)[0] if (~hid).any() else np.zeros(len(V)); go = hid & (d > dict(waistcoat=.040, shirt=.034, body=.010).get(k, .016)); need = np.where(hid & ~go, np.maximum(.0065 - gap, 0), 0); need = np.maximum(need, np.where(~go, np.maximum(.0060 - behind(V, N, Ca), 0), 0)) if k in ("waistcoat", "shirt", "trousers") else need; need = np.maximum(need, np.where(~go, sh_need, 0)) if k == "shirt" else need; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); q = need.copy()
            for _ in range(6):
                z = np.zeros(len(V)); c = np.zeros(len(V)); np.add.at(z, e[:, 0], q[e[:, 1]]); np.add.at(z, e[:, 1], q[e[:, 0]]); np.add.at(c, e.ravel(), 1); q = np.where(hid | (need > 0), np.maximum(need, .5 * q + .5 * z / np.maximum(c, 1)), .5 * z / np.maximum(c, 1) * .6)
            V = V - N * q[:, None]
            if k != "body":
                if k == "shirt":
                    wc = T.Body(np.asarray(s.P["waistcoat"][0], float), np.asarray(s.P["waistcoat"][1]))
                    for _ in range(4): e_, n_, c_ = wc.dist(V, 5); bad = (e_ > -.0052) & (e_ < .030) & (np.linalg.norm(V - c_ - n_ * e_[:, None], axis=1) < .010); V = V - n_ * (np.where(bad, e_ + .0056, 0))[:, None]
                for _ in range(3): e_, n_, c_ = t.dist(V, 4); d_, i_ = t.t.query(V); bad = (e_ > -.0050) & (e_ < .030) & (np.linalg.norm(V - c_ - n_ * e_[:, None], axis=1) < .008) & ~rim_[i_]; V = V - n_ * (np.where(bad, e_ + .0055, 0))[:, None]
            F = F[~go[F].all(1)]; u = np.unique(F); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.P[k] = (V[u].astype(np.float32), m[F], *a); vc = s.P.__dict__.get("vc", {})
            if k in vc: vc[k] = tuple(None if q_ is None else q_[u] for q_ in vc[k])

    def wbcull(s):
        V, F, *a = s.P["wbuttons"]; t = cKDTree(s.W); n = 140; keep = [k for k in range(len(V) // n) if t.query(V[k * n:(k + 1) * n].mean(0))[0] > .022]; L = [(V[k * n:(k + 1) * n], [[i - k * n for i in f_] for f_ in F if k * n <= f_[0] < (k + 1) * n]) for k in keep]
        if L: v, q = join(L); s.P["wbuttons"] = (v.astype(np.float32), q, *a)
        else: del s.P["wbuttons"]

    def hair(s, n=900, seed=3, **kw):
        G, r = H.guides(s.b, s.J, n, seed, **kw); w = .0020 + .0034 * r; L = []
        for q, k in zip(G, w): L.append(tube(q, k * np.interp(np.linspace(0, 1, len(q)), [0, .2, .7, 1], [.8, 1, .75, .12]), 5))
        v, F = join(L); s.put("hair", v, F, "#26211e", 0, 0, .62); m = len(v); z = np.repeat(np.array([q[0, 2] for q in G]), [len(q) * 5 for q in G]); x = np.repeat(np.array([abs(q[0, 0]) for q in G]), [len(q) * 5 for q in G]); gr = smoothstep((x - .052) / .02) * smoothstep((1.80 - z) / .05); rr = np.repeat(r, [len(q) * 5 for q in G]); g = np.clip(gr * .9 * (rr > .35) + .5 * (rr > .93), 0, 1); s.P.paint("hair", hexc("#26211e") * (1 - g[:, None]) + hexc("#77716a") * g[:, None])

    def eyes(s):
        for S, q in (("Left", 1), ("Right", -1)):
            c = np.array([.0320 * q, -.1181, 1.7486]); V, F = uvsphere(.01165); V = V + c; s.put("eye" + S, V, F, "#c9c2b6", 0, 0, .15)
            d = (V - c); d /= np.linalg.norm(d, axis=1)[:, None]; k = np.degrees(np.arccos(np.clip(-d[:, 1], -1, 1))); rgb = np.tile(hexc("#978c80"), (len(V), 1)); iris = smoothstep((30 - k) / 3); pup = smoothstep(((13 if q > 0 else 7) - k) / 2.5); rgb = rgb * (1 - iris[:, None]) + hexc("#3d463f") * iris[:, None]; rgb = rgb * (1 - pup[:, None]) + .01 * pup[:, None]; s.P.paint("eye" + S, rgb)

    def bp(s, q, a=0.0, h=0.0):
        """Point on the belt: q metres along it from the middle of the front (toward her left), a from its middle line up, h away from the coat."""
        q, a, h = np.broadcast_arrays(*(np.asarray(x, float) for x in (q, a, h))); n = len(s.L); l = s.Larc; x = np.mod(q + s.q0, l[-1]); P = np.stack([np.interp(x, l, np.append(s.L[:, k], s.L[0, k])) for k in range(3)], -1); O = np.stack([np.interp(x, l, np.append(s.oL[:, k], s.oL[0, k])) for k in range(3)], -1); O /= np.linalg.norm(O, axis=-1, keepdims=True)
        return P + O * h[..., None] + np.array([0, 0, 1.0]) * a[..., None]

    def qat(s, x, y):
        """Belt position nearest to a point seen from above."""
        i = np.argmin(np.linalg.norm(s.L[:, :2] - [x, y], axis=1)); q = s.Larc[i] - s.q0; L = s.Larc[-1]; return (q + L / 2) % L - L / 2

    def ribbon(s, name, C, N, w, th, col=LEATHER, rough=.5, up=None, **k):
        """Flat strip with soft edges along the points C: N is its outward side, w its width (number or per point)."""
        C, N = np.asarray(C, float), np.asarray(N, float); m = len(C); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.broadcast_to(N, C.shape); B = np.cross(N, t) if up is None else np.broadcast_to(np.asarray(up, float), C.shape); B = B - t * (B * t).sum(1)[:, None]; B /= np.linalg.norm(B, axis=1)[:, None]; N2 = np.cross(t, B); N2 *= np.sign((N2 * N).sum(1))[:, None]; w = np.broadcast_to(np.asarray(w, float), (m,)); e = np.minimum(.0012, w * .12)
        S = ((-.5, 0, 0.0), (-.5, 0, 1.0 - .0011 / th), (-.5, 1, 1.0), (.5, -1, 1.0), (.5, 0, 1.0 - .0011 / th), (.5, 0, 0.0)); R = np.stack([C + B * (a * w + b * e)[:, None] + N2 * (h * th) for a, b, h in S], 1); V = R.reshape(-1, 3); q = (m - 1) * 6; F = T.grid_faces(m, 6); flip = np.sign((np.cross(B[0], t[0]) @ N2[0])); F = F if flip > 0 else F[:, ::-1]; F = np.concatenate([F, np.stack([np.arange(m - 1) * 6 + 5, np.arange(1, m) * 6 + 5, np.arange(1, m) * 6, np.arange(m - 1) * 6], 1)[:, :: (1 if flip > 0 else -1)], [[0, 1, 4, 5], [1, 2, 3, 4], [q + 5, q + 4, q + 1, q], [q + 4, q + 3, q + 2, q + 1]]])
        if name: s.P.put(name, V, F, col, 0, 0, rough, 0, 1)
        return V, F

    def rsleeve(s):
        """The shirt's right sleeve: runs up into the armhole, rolled flat above the elbow, the roll pinched by a brass garter."""
        b, J = s.b, s.J; A = J["RightUpperArm"]; E = J["RightLowerArm"]; sel = b.bone(("RightUpperArm", "RightLowerArm", "RightShoulder")) > .4; limb = T.Limb(b, [A, E, J["RightHand"]], sel); nu = 72; ph = np.linspace(0, 2 * np.pi, nu + 1)[:-1]
        P = ((.000, .0060, .3, 0), (.030, .0090, .6, 0), (.060, .0102, .9, 0), (.090, .0112, 1, 0), (.120, .0122, 1, 0), (.150, .0132, 1, 0), (.180, .0142, 1, 0), (.205, .0150, 1, 0), (.230, .0152, 1, 0), (.252, .0146, 1, 0), (.270, .0132, 1, 0), (.281, .0118, .8, 0),
             (.2815, .0150, .3, 1), (.2830, .0176, .3, 1), (.287, .0186, .35, 1), (.300, .0186, .4, 1), (.318, .0176, .5, 1), (.333, .0152, .4, 1), (.341, .0140, .2, 1), (.349, .0152, .4, 1), (.364, .0178, .5, 1), (.382, .0190, .4, 1), (.397, .0190, .35, 1), (.4015, .0182, .3, 1), (.4025, .0164, .3, 1), (.410, .0162, .3, 1), (.4170, .0156, .3, 1), (.4195, .0138, .3, 1), (.4180, .0112, .2, 1), (.408, .0080, .1, 1), (.392, .0050, 0, 1)); X = []
        for t0, o0, k, bd in P:
            fold = (.0022 * np.sin(ph * 5 + t0 * 38 + 1.2 * np.sin(ph * 2)) + .0016 * np.sin(ph * 9 - t0 * 55 + 2) + .0008 * np.sin(ph * 17 + t0 * 20)) if not bd else (.0010 * np.sin(ph * 4 + t0 * 30) + .0007 * np.sin(ph * 11 + t0 * 70 + 1)); X.append(limb.p(ph, t0 + (.0055 * np.sin(ph + 2.2) + .0020 * np.sin(ph * 3 + 1)) * min(t0 / .2, 1), np.maximum(o0 + fold * k, .003)))
        X = np.array(X); i = np.arange(len(X) * nu).reshape(-1, nu); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); s.put("rsleeve", X.reshape(-1, 3), F, LINEN, 0, 1, .8); X = np.asarray(s.P["rsleeve"][0], float); N = T.Body(X, F).N; c = follow(limb.ax[(np.array([p[0] for p in P]) * 79).astype(int)][:, None] * np.ones((1, nu, 1)), s.M).reshape(-1, 3) if s.pose != "a" else np.repeat(limb.ax[(np.array([p[0] for p in P]) * 79).astype(int)], nu, 0)
        if (N * (X - c)).sum() < 0: s.P["rsleeve"] = (s.P["rsleeve"][0], F[:, ::-1], *s.P["rsleeve"][2:])
        t = .341; g = np.linspace(0, 2 * np.pi, 97)[:-1]; r = limb.p(g, np.full(96, t) + .0055 * np.sin(g + 2.2) + .0020 * np.sin(g * 3 + 1), .0162 + .0004 * np.sin(g * 24)); v, F = tube(r, .0024, 8, True); s.put("garter", v, F, BRASS, 0, 0, .35, 1.0)

    def armhole(s, V):
        """The cut edge of the right armhole falls onto the linen."""
        q = s.g.ids["RightS"]; B = T.Body(np.asarray(s.P["rsleeve"][0], float), s.P["rsleeve"][1]); V = V.copy(); m = len(q) - 1
        R_ = np.asarray(s.P["rsleeve"][0], float).reshape(-1, 72, 3)[2:12]; B2 = T.Body(R_.reshape(-1, 3), T.grid_faces(10, 72)); B2.N *= np.sign((B2.N * (B2.V - np.repeat(R_.mean(1), 72, 0))).sum())  # the coat goes round the linen, also under the arm
        ids = np.concatenate([s.g.ids["RightF"][3:s.g.va + 9, -12:].ravel(), s.g.ids["RightB"][3:s.g.va + 9, -12:].ravel()])
        for _ in range(3): e, n, _c = B2.dist(V[ids], 4); d = B2.t.query(V[ids])[0]; V[ids] += n * (np.where((e < .0050) & (e > -.040) & (d < .045), .0050 - e, 0))[:, None]
        for r in range(1, m + 1): e, n, _c = B.dist(V[q[r]]); V[q[r]] -= n * (np.clip(e - (.0042 + .010 * (1 - r / m) ** 2), -.03, .05) * smoothstep(r / m * 1.3))[:, None]
        u = np.linspace(0, 1, q.shape[1]); wj = smoothstep((np.minimum(u, 1 - u) - .10) / .16)
        for r in range(1, m + 1): V[q[r]] = V[q[0]] * (1 - wj[:, None]) + V[q[r]] * wj[:, None]
        rr = np.random.default_rng(5); e = V[q[m, :-1]]; ax = s.J2["RightLowerArm"] - s.J2["RightUpperArm"]; ax /= np.linalg.norm(ax); k = np.convolve(np.tile(rr.normal(0, 1, len(e)), 3), np.ones(3) / 3, "same")[len(e):2 * len(e)]; V[q[m, :-1]] += ax * (.0045 * k * wj[:-1])[:, None]; V[q[m, -1]] = V[q[m, 0]]; return V

    def blouse(s, W):
        """Trouser legs tucked into the boots: the cloth bags over the boot top."""
        g = s.gt
        for S, q in (("Left", 1), ("Right", -1)):
            i = g.ids[S]; z = g.panels[S + "Leg"]["X"][:, 0, 2]; row = np.nonzero(z < .60)[0]; c0 = s.J[S + "LowerLeg"]; ph = np.linspace(0, 2 * np.pi, i.shape[1])
            top = .492; zz = z[row]; k = (zz - zz[-1]) / (zz[0] - zz[-1]); u = 1 - k  # 0 at .60, 1 at the end
            X = W[i[row]]; c = X[:, :-1].mean(1, keepdims=True); o = X - c; r = np.linalg.norm(o[..., :2], axis=2, keepdims=True); o = o * [1, 1, 0] / r
            nz = .0045 * np.sin(ph * 5 + q) + .0035 * np.sin(ph * 8 + 2 * q + 1) + .0020 * np.sin(ph * 13 + 1); low = top - .030 + .0075 * np.sin(ph + 1.1 * q) + .0050 * np.sin(ph * 3 + q)
            for a, t in enumerate(u):
                h = .60 + (low - .60) * min(t / .82, 1); bag = .017 * smoothstep((t - .18) / .45) * (1 - smoothstep((t - .80) / .20)); tuck = smoothstep((t - .82) / .18); rad = r[0, :, 0] * (1 - t) + (r[-1, :, 0]) * t; P = c[0] * (1 - t) + c[-1] * t + o[a] * ((rad + bag * (1 + nz / .009 * .55) + nz * .5 * smoothstep(t / .3) * (1 - tuck)) - tuck * .010)[:, None]; P[:, 2] = h + tuck * .010 + (.004 * np.sin(ph * 4 + q + a * .5)) * smoothstep(t / .3) * (1 - tuck); w = smoothstep(t / .12); W[i[row[a]]] = X[a] * (1 - w) + P * w
        return W

    def turnback(s):
        """The front corner of the long side is folded back and hooked, as soldiers did it on the march: olive shows."""
        X, N = s.panel("LeftFront"); zr = s.g.panels["LeftFront"]["X"][:, 0, 2]; r0 = np.interp(-.66, -zr, np.arange(len(zr))); r1 = len(zr) - 1.02; nt, nu = 26, 10; G = np.zeros((nt + 1, nu + 1, 3))
        for a, t in enumerate(np.linspace(0, 1, nt + 1)):
            w = .150 * t ** 1.15 + .0004
            for j, u in enumerate(np.linspace(0, 1, nu + 1)): G[a, j] = s.on(X, N, r0 + (r1 - r0) * (t - .22 * t * u ** 1.0), u * w - .0015, .0042 + .0060 * np.sin(np.pi * min(u * 2.6 + .10, 1)) * np.exp(-u * 2.6) * min(t * 4, 1) + .0018 * u + .0012 * np.sin(t * 8 + u * 3) * t)
        s.P.put("turnback", G.reshape(-1, 3), T.grid_faces(nt + 1, nu + 1), OLIVE, .0038, 1, .9); p = G[-5, nu - 1]; n = np.cross(G[-5, nu] - G[-5, nu - 2], G[-4, nu - 1] - G[-6, nu - 1]); n *= np.sign(n @ (p - s.J2["LeftLowerLeg"])); n /= np.linalg.norm(n); s.P.put("tbbutton", *button(p + n * .0022, n, .0100), BRASS, 0, 0, .4, 1.0)

    def stand_(s, ht):
        """What is left of the coat collar: one strip round the nape, rising onto the outside of both covers, whip-stitched through board and cloth."""
        L_, R_ = s.g.ids["LeftB"][0], s.g.ids["RightB"][0]; k = s.g.ids["Leftnk"]; fl, fr = s.g.ids["LeftF"], s.g.ids["RightF"]; n = 97; m = n // 2; reach = .128
        half = lambda f_, b_: resample(np.concatenate([s.V[b_[:k + 1]], s.V[f_[1:6, 0]]]), m + 1)  # from the nape to the front edge
        hl_, hr = half(fl, L_), half(fr, R_); c0 = (hl_[0] + hr[0]) / 2; hl_[0] = hr[0] = c0; loop = np.concatenate([hl_[::-1], hr[1:]])
        for _ in range(6): loop[1:-1] = .25 * loop[:-2] + .5 * loop[1:-1] + .25 * loop[2:]
        cen = np.array([0, loop[:, 1].mean() * .3, 0]); o = (loop - cen) * [1, 1, 0]; o /= np.linalg.norm(o, axis=1)[:, None]; w = np.linspace(-1, 1, n); aw = np.abs(w); wb = .60; ed = .024; sp = s.spineG; jr = int((.0157 / s.bk["hs"] + .02) / 1.02 * 89)
        def rim(x, q):  # a point x metres along the lower edge of the open book, on its outside
            x = np.asarray(x, float); xs = np.array([.0]); sg = s.bk["gap"] + .006; b = s.cover["L" if q > 0 else "R"](np.stack([np.maximum(x - sg, 0), np.full(len(x), ed), np.full(len(x), ht + .0032)], 1)); c = np.array([sp[jr, 12 + q * min(12, int(round(12 * min(v / sg, 1))))] for v in x]) + (sp[jr, 12] - sp[jr].mean(0)) / np.linalg.norm(sp[jr, 12] - sp[jr].mean(0)) * .0045; t = smoothstep((x - sg + .010) / .020)[:, None]; return c * (1 - t) + b * t
        up = np.array([0, 0, 1.0]); T_ = np.zeros((n, 3))
        for q in (1, -1):
            i = np.nonzero(w * -q >= -1e-9)[0]; a = aw[i]; x = a / wb * (reach + s.bk["gap"]); on = rim(np.minimum(x, reach + s.bk["gap"]), q); free = loop[i] + up * (.006 + .026 * (1 - smoothstep((a - wb) / (1 - wb) * 1.15)))[:, None] + o[i] * (.012 + .012 * (1 - a))[:, None]; k_ = smoothstep((a - wb + .02) / .16)[:, None]; T_[i] = on * (1 - k_) + free * k_
        for _ in range(5): T_[1:-1] = .25 * T_[:-2] + .5 * T_[1:-1] + .25 * T_[2:]
        rows = []; ts = np.linspace(0, 1, 13)
        mid_ = (1 - smoothstep((aw - .16) / .22))[:, None]; hx, vz = np.array([1.0, 1.0, 0]), up  # under the spine it first runs out, then up
        for t in ts: bow = np.sin(np.pi * t); gh, gv = t * (1 - mid_) + min(t / .62, 1) ** .9 * mid_, t * (1 - mid_) + max((t - .30) / .70, 0) ** 1.1 * mid_; rows.append(loop + (T_ - loop) * hx * gh + (T_ - loop) * vz * gv + o * (.0045 * (1 - t) + .0060 * bow * (1 - mid_) + .0030 * bow * mid_) - up * (.0050 * bow + .004 * (1 - t)))
        X = np.array(rows); s.standX = X; s.P.put("stand", X.reshape(-1, 3), T.grid_faces(len(ts), n), WOOL, .0040, 1, .9); s.P.inside("stand", "#46442f"); Lt = []; r = np.random.default_rng(9)
        for q in (1, -1):
            for x in np.linspace(.012, reach - .004, 11) + r.normal(0, .0012, 11):
                a, b = x + r.uniform(-.0015, .0015), x + .0035 + r.uniform(-.0015, .0015); f_ = s.cover["L" if q > 0 else "R"]; p = f_(np.array([[a, ed - .008, ht + .0050], [a, ed - .007, ht + .0070], [(a + b) / 2, ed + .001, ht + .0076], [b, ed + .0065, ht + .0030], [b, ed + .0078, ht - .0020]])); Lt.append(tube(spline(p, 10), .0010, 5))
        v_, F_ = join(Lt); s.P.put("whip", v_, F_, THREAD, 0, 0, .7)

    def nib(s, b, V):
        """The right index finger has split like the nib of a pen: drawn out, pointed, slit down the nail."""
        J, T2 = s.J, s.Tp; d, tip = J["RightIndexDistal"], T2["RightIndexDistal"]; R = rig.frames(J, T2)["RightIndexDistal"]; y = R[:, 1]; dors = -R[:, 2]; x = R[:, 0]; l = np.linalg.norm(tip - d); m = b.bone(("RightIndexDistal",)); q = V - d; u = q @ y / l; g = smoothstep((m - .25) / .5)
        k = 1 - .62 * smoothstep((u - .30) / .72) ** 1.2; lx = q @ x; lz = q @ dors; kz = 1 - .50 * smoothstep((u - .40) / .65); V2 = V + g[:, None] * ((lx * (k - 1))[:, None] * x + (lz * (kz - 1))[:, None] * dors + (.0085 * smoothstep((u - .45) / .6))[:, None] * y)
        slit = np.exp(-((lx * k) / .00055) ** 2) * smoothstep((u - .42) / .15) * g; V2 -= dors * (slit * .0016 * np.sign(lz + .0005))[:, None]; sp = smoothstep((u - .80) / .25) * g; return V2 + x * (np.sign(lx) * sp * .0007)[:, None]

    def relax(s, V, seeds):
        """Iron out single folds that have run into themselves: (centre, radius, passes)."""
        F = np.asarray(s.D["F"]); sw = np.asarray(s.D["sew"]); n = len(V); lab = sp_cc(csr_matrix((np.ones(len(sw)), (sw[:, 0], sw[:, 1])), (n, n)), directed=False)[1]; m = lab.max() + 1; cnt = np.bincount(lab, minlength=m)[:, None]
        E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E = lab[E]; A = csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)); A.data[:] = 1; dg = np.asarray(A.sum(1)).ravel()[:, None]
        for c, r, it in seeds:
            Q = np.stack([np.bincount(lab, V[:, k], m) for k in range(3)], 1) / cnt; w = fall(np.linalg.norm(Q - np.array(c), axis=1), r)[:, None] ** .5
            for _ in range(it): Q += w * .6 * (A @ Q / dg - Q)
            on = w[lab, 0] > 0; V = np.where(on[:, None], Q[lab], V)
        return V


def lerp1(x, a, b, u, v):
    t = np.clip((x - a) / (b - a), 0, 1); return u + (v - u) * t


def closed(G):
    """Grid whose first and last column are the same line and whose first row is a point: one welded skin."""
    nv, nu, _ = G.shape; i = np.arange(nv * nu).reshape(nv, nu); i[:, -1] = i[:, 0]; i[0] = i[0, 0]; F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); u, k = np.unique(F, return_inverse=True); F = k.reshape(-1, 4); f0 = T.grid_faces(nv, nu); out = []
    for q in (F if (f0[0] == [0, 1, nu + 1, nu]).all() else F[:, ::-1]): p = list(dict.fromkeys(q.tolist())); out.append(p)
    return G.reshape(-1, 3)[u], out


def uvsphere(r, n=32, m=20):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); ph = np.linspace(.02, np.pi - .02, m); V = np.stack([np.stack([r * np.sin(p) * np.cos(th), -np.full(n, r * np.cos(p)), r * np.sin(p) * np.sin(th)], 1) for p in ph]).reshape(-1, 3); i = np.arange(m * n).reshape(m, n)
    return V, np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)


def button(p, n, r):
    """Domed button seen along n."""
    n = n / np.linalg.norm(n); a = np.cross(n, [.3, .2, 1.0]); a /= np.linalg.norm(a); b = np.cross(n, a); th = np.linspace(0, 2 * np.pi, 20, endpoint=False); c = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b; R = [(.92, 0), (1.0, .10), (1.0, .20), (.90, .27), (.80, .24), (.55, .34), (.15, .40)]; V = np.concatenate([p + c * r * k + n * r * h for k, h in R]); F = []
    for k in range(len(R) - 1):
        i = np.arange(20); j = (i + 1) % 20; F += np.stack([k * 20 + i, k * 20 + j, (k + 1) * 20 + j, (k + 1) * 20 + i], 1).tolist()
    return V, F + [list(range((len(R) - 1) * 20, len(R) * 20))]


def frame_ring(c, a, b, n, wa, wb, r):
    """Rectangular wire frame, for buckles and slides."""
    P = np.array([c + a * x * wa + b * y * wb + n * .0015 * (1 - abs(y)) for x, y in ((-1, -1), (0, -1.03), (1, -1), (1.03, 0), (1, 1), (0, 1.03), (-1, 1), (-1.03, 0))]); Q = resample(np.vstack([P, P[:1]]), 49)[:-1]; return tube(Q, r, 6, True)


def marble(P):
    """Combed endpaper: slate, oxblood, bone, all of it old."""
    x, y = P[:, 0], P[:, 1]; k = y * 190 + 2.6 * np.sin(x * 210 + 2 * np.sin(y * 60)) + 1.4 * np.sin(x * 87 + 1); t = (k / 5) % 1; c = np.array([hexc(q) for q in ("#4a2a22", "#5d5341", "#2f363b", "#6f6550", "#3b2f25")]); i = (t * 5).astype(int) % 5; return c[i] * .85


def anchors(h):
    """Points in space for the numbers on the turnaround."""
    J, T2 = h.J2, f.posed(h.pose)[2]; e, ax, L, A, B = h.armframe; w = lambda *p: h.bookc + h.bookR @ np.array(p); c = lambda k, *p: h.cover[k](np.array([p]))[0]; X, Y, Z = h.bsize; m = lambda k: np.asarray(h.P[k][0]).mean(0); hem = lambda q: h.W[np.argmin(h.W @ q)]
    hole = follow((e + ax * .55 * L + A * .03)[None], h.M)[0]; XB, NB = h.panel("RightBack"); XL, NL = h.panel("LeftFront")
    return dict(boardL=c("L", .15, .20, 0), boardR=c("R", .12, .15, 0), spine=h.spineG[45, 12], brow=J["RightEye"] + [0, -.02, .004], nose=J["Head"] + [0, -.13, .03], ep=m("epauletteRight"), cross=m("cross"), garter=m("garter"), hole=hole, tide=follow((e - ax * .02 + A * .03)[None], h.M)[0], nib=T2["RightIndexDistal"], buckle=m("buckle"), flap=m("flapRight"), knee=J["LeftLowerLeg"], kneeR=J["RightLowerLeg"], lace=m("RightLaces"), laceL=m("LeftLaces"), neck=h.nk, pages=w(X / 2, -.03, 0), chain=m("swag"), glove=J["LeftMiddleProximal"], hem=XL[-3, 6], hemB=h.panel("LeftBack")[0][-3, 6], tail=XB[-4, 5], lacing=m("lacing"), cut=XB[60, -1], cuff=m("cuff"), whip=m("whip"), waist=m("waistcoat"), boot=J["RightFoot"], wrap=w(0, -.02, -Z / 2 - .006), rsleeve=m("rsleeve"), sleeveL=J["LeftLowerArm"])


def build(pose="lucid"):
    h = Hero(pose); t = time.time()
    for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "coat", "collar", "stubs", "book", "hair", "cull", "wbcull"):
        getattr(h, k)(); print("%-10s %.1fs" % (k, time.time() - t), flush=True)
    return h


if __name__ == "__main__":
    if "fine" in sys.argv: Hero.FINE = 1; sys.argv.remove("fine")
    pose = sys.argv[1] if len(sys.argv) > 1 else "lucid"; h = build(pose); n = sys.argv[2] if len(sys.argv) > 2 else "hero_" + pose; h.P.save(os.path.join(f.FIG, n + ".npz")); np.savez(os.path.join(f.FIG, n + "_anchors.npz"), **anchors(h))
