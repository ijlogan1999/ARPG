"""Greatcoat drafted from parameters. Used for the silhouettes, the concepts and the final garment."""
import numpy as np
import tailor as T
from tailor import interp, lin, resample, coons, lerp
from sculpt import smoothstep, spline

DEG = np.pi / 180


def mirror(P, s):
    return np.asarray(P, float) * [s, 1, 1]


def coat(body, trunk, J, *, d=.020, pad=.012, wide=.018, zch=1.30, side=95, va=20, nl=74, zk=None, nf=26, nb=20, ns=46,
         overlap=(.07, .07), neck_open=.0, hem=None, flare=None, ease_waist=.016, ease_hip=.040, ease_above=.040, zh=.96, zwaist=1.135, belt=True,
         sleeve=(1.0, 1.0), sleeve_ease=.030, cuff_ease=.034, sleeves=True, vent=None, neck=(.078, .018, 1.518), folds=(6.5, .0085, .036), fold_phase=(0.0, 0.0), side_slit=0.0, sweep=(0.0, 0.0), vopen=(None, None), zbreak=1.180, ease_free=.035, st=(.205, .012, 1.480), short=(None, None), throat=None, split=None, spread=0.0, fine=1, gape=None, taper=(None, None), fexp=1.15, seat=0.0, bfolds=(None, None), stiff=.45, facing=0.0, canvas=0.0, scut=(None, None), sopen=(0, 0), roll=False, cut=(None, None), over=.011, cuffr=None, skirt=None):
    st2 = st if isinstance(st[0], tuple) else (st, st); pd2 = pad if isinstance(pad, tuple) else (pad, pad); wd2 = wide if isinstance(wide, tuple) else (wide, wide)
    pair = lambda f, d: f if isinstance(f, tuple) else (f or (lambda a: np.full_like(a, d)),) * 2
    hem, flare = pair(hem, .30), pair(flare, .12)  # functions of the angle from the front, 0..180 degrees, (left, right)
    g = T.Garment("coat"); ids = {}; arms = {}
    o = J["LeftUpperArm"][2] - 1.438; zch, zh, zwaist, zbreak = zch + o, zh + o, zwaist + o, zbreak + o; neck = (neck[0], neck[1], neck[2] + o)  # heights were drafted barefoot
    nk0 = max(3, nb // 3); va, nl, nf, nb = va * fine, nl * fine, nf * fine, nb * fine  # fine=2: every quad becomes four, corners stay where they were
    nfold, a0, a1 = folds; zk = zk or zwaist - .035; vent = split + o if split else min(vent, zk + .001) if vent else zk + .001
    for s, S in ((1, "Left"), (-1, "Right")):
        ov = overlap[0] if s > 0 else overlap[1]
        lay = over if s > 0 else 0.0  # the left front lies over the right one
        st, pad, wide = (q[0 if s > 0 else 1] for q in (st2, pd2, wd2))
        NP = body.drop(mirror([neck], s), d + .004)[0]
        ST = body.drop(mirror([(st[0], st[1], st[2] + o)], s), d + pad)[0] + [s * wide, 0, 0]
        ths = side * DEG
        UP = trunk.p(s * ths, zch, d + .004)
        AF = body.push(spline([ST, mirror((.205 + wide * .7, -.036, 1.440 + o), s), mirror((.183, -.062, 1.375 + o), s), UP], 60), d)
        AB = body.push(spline([ST, mirror((.212 + wide * .7, .064, 1.440 + o), s), mirror((.190, .080, 1.370 + o), s), UP], 60), d)
        AF[0], AF[-1], AB[0], AB[-1] = ST, UP, ST, UP
        AF, AB = resample(AF, va + 1), resample(AB, va + 1)
        SH = body.push(np.stack([lerp(NP, ST, t) for t in np.linspace(0, 1, nf + 1)]), d); SH[0], SH[-1] = NP, ST

        rf = trunk.r(0.0, zch) + d
        # rows below the chest line
        def drop_(h, n):  # heights below the belt: down to the vent all halves share the same rows, so the back seam closes without gathers
            h = np.atleast_1d(np.asarray(h, float)); t = np.arange(1, n + 1)[:, None]; zs_ = (split or 9) + o
            if zs_ > zk - .06: return (h - zk)[None] * t / n
            ns = fine * int(round((zk - zs_) / .0135)); hi = h > zs_ - .05; return np.where(hi[None], (h - zk)[None] * t / n, np.where(t <= ns, (zs_ - zk) * t / ns, (zs_ - zk) + (h - zs_)[None] * (t - ns) / (n - ns)))

        def lower(th, off0, front=False):
            """th: angles of the row (cols,), returns (nl + 1, cols, 3)"""
            q = 0 if s > 0 else 1; ang = np.clip(s * np.degrees(th), 0, 180)
            h = hem[q](ang); fl = flare[q](ang); n1 = fine * max(4, int(round((zch - zk) / .0145))); n2 = nl - n1  # rows are level down to zk so that seams meet
            if front and short[q]:  # a front cut off at the hip: (rows below the belt, height at the front edge, exponent); its side seam keeps the rows of the back
                m, hf, ex, *bite = short[q]; m *= fine; hs = zk + drop_(hem[q](np.array([95.0])), n2)[m - 1, 0]; n2 = m; h = hs + (hf - hs) * (1 - np.clip(ang / 95, 0, 1)) ** ex + (bite[0](ang) if bite else 0)
            if front and cut[q]: h = h + cut[q][2] * np.clip((np.linspace(1, 0, len(th)) - .70) / .30, 0, 1) ** 2.2  # the corner of a cut-away front is round
            z = np.concatenate([zch + (zk - zch) * np.linspace(0, 1, n1 + 1)[:, None] * np.ones(len(th)), zk + (drop_(h, n2) if not (front and short[q]) else (h - zk)[None] * np.linspace(0, 1, n2 + 1)[1:, None])])
            th = np.broadcast_to(th, z.shape)
            if front and vopen[q] is not None:  # the fronts part above the break point: room for lapels
                k = np.linspace(1, 0, z.shape[1])[None]; th = th + s * k * (ov + vopen[q]) / rf * (np.clip((z - zbreak) / (zch - zbreak), 0, 1) if roll else smoothstep((z - zbreak) / (zch - zbreak)) ** 1.2)
            if front and sweep[q]:  # below the belt the front edge runs back toward the side, so the leg shows
                k = np.linspace(1, 0, z.shape[1])[None]; th = th + s * DEG * sweep[q] * k ** 1.2 * np.maximum(zwaist - z, 0) / 1.0
            if front and cut[q]:  # below the last button the front runs away in a curve
                k = np.linspace(1, 0, z.shape[1])[None]; th = th + s * k ** 1.7 * cut[q][1] / rf * np.clip((cut[q][0] - z) / (cut[q][0] - (h.min())), 0, 1) ** 1.9
            if not front and taper[q] is not None:  # a tail that narrows to a blade: its free edge leaves the side seam and runs in to the centre back
                tp = taper[q](z); out_, in_ = tp if isinstance(tp, tuple) else (tp, 180.0); k = (180 - s * np.degrees(th)) / (180 - side); th = s * DEG * (in_ + (out_ - in_) * k)  # out_, in_: angles of its two edges
            if not front and spread:  # the back opens like a book
                k = np.linspace(1, 0, z.shape[1])[None]; th = th - s * DEG * spread * k * smoothstep((split + o - z) / .55)
            r0 = trunk.r(th, np.maximum(z, zh)); c = trunk.c(np.maximum(z, zh))
            e = interp(z, [zh, zwaist - .012, zwaist + .012, zwaist + .11, zch], [ease_hip, ease_waist, ease_waist, ease_above, off0]) if belt else interp(z, [zh, zwaist, zch], [ease_hip, max(ease_waist, ease_free if not isinstance(ease_free, tuple) else ease_free[0]), off0])
            if isinstance(ease_free, tuple) and q: a_ = np.abs(np.degrees(th)); e = e + (ease_free[1] - ease_free[0]) * smoothstep((a_ - 18) / 34) * (1 - smoothstep((a_ - 146) / 28)) * np.exp(-((z - zwaist + .03) / .13) ** 2)  # one side was never taken in
            down = np.maximum(zh - z, 0) / .80  # flare is a slope: a short front hangs as straight as a long one
            r = r0 + e + np.where(z < zh, ease_hip - e, 0) + fl[None] * down ** (fexp[q] if isinstance(fexp, tuple) else fexp)
            if seat: r = r + seat * smoothstep((zwaist - .060 - z) / .16) * (1 if not front else smoothstep((np.abs(np.degrees(th)) - 45) / 45))  # the skirt is gathered into the belt and clears the seat
            if nfold:  # seeded pleats: fine at the belt, wide organ pipes at the hem
                amp = np.where(z > zwaist, a0 * np.exp(-((z - zwaist) / .06) ** 2), lerp(a0, a1, np.maximum(zwaist - z, 0) / .95))
                if not front and bfolds[q]: amp = np.where(z > zwaist, amp, lerp(bfolds[q][0], bfolds[q][1], np.maximum(zwaist - z, 0) / .95) * smoothstep((zwaist - .095 - z) / .13))  # sewn down for a hand's breadth, open from the seat
                if front and facing: amp = amp * smoothstep((np.abs(np.degrees(th)) - 8) / 26)  # the faced front edge lies flat
                tw = th + .05 * np.sin(3.1 * th + 1.3) + .03 * np.sin(7.7 * th)  # no two pleats alike
                r = r + amp * np.cos(nfold * 2 * tw + fold_phase[0 if s > 0 else 1])
            X = np.stack([c[..., 0] + r * np.sin(th), c[..., 1] - r * np.cos(th), z], -1)
            if skirt: Y, k = skirt(q, np.degrees(s * th), z, trunk); X = X + (Y - X) * k[..., None]  # the skirt is cut for the folds it is going to hang in
            return X

        th0 = -s * ov / rf
        tf = lerp(th0, s * ths, np.linspace(0, 1, nf + 1)); low = lower(tf, d + .004, True)
        low[..., 1] -= lay * np.clip(1 - np.abs(tf) / .8, 0, 1)[None]
        # neckline: from the neck point to the front edge on the chest line, neck_open lowers and opens it
        FE = low[0, 0]
        mid = mirror((.058 + neck_open * .02, -.062, 1.455 + o), s)
        NL = body.push(spline([NP, mid, lerp(mid, FE, .5) + [0, -.012, 0], FE], 60), d); NL[0], NL[-1] = NP, FE
        NL = resample(NL, va + 1)
        if throat:  # closed to the neck: along the neck to the pit of the throat, then straight down the middle
            t0 = body.drop(np.array([[-s * .010, -.080, throat + o]]), d)[0]; t0[0] = FE[0]; a_ = body.drop(spline([NP, lerp(NP, t0, .5) + [s * .020, -.030, -.004], t0], 30), d); a_[0], a_[-1] = NP, t0; b_ = body.push(np.stack([lerp(t0, FE, t) for t in np.linspace(0, 1, 30)]), d); b_[:, 0] = FE[0]; b_[-1] = FE
            n_ = int(round(va * .42)); g.nt = n_; NL = np.concatenate([resample(a_, n_ + 1), resample(b_, va - n_ + 1)[1:]])
        up = coons(SH, low[0], NL, AF); up[1:-1, 1:-1] = body.push(up, d)[1:-1, 1:-1]
        X = np.concatenate([up, low[1:]])
        ids[S + "F"] = g.add(S + "Front", X)
        # back
        tb = lerp(s * np.pi, s * ths, np.linspace(0, 1, nb + 1)); low = lower(tb, d + .004); low[..., 1] += s * .005 * np.exp(-np.abs(s * np.pi - tb) / .12)[None] * smoothstep((zk + .02 - low[..., 2]) / .05)  # the left tail lies over the right one
        CN = body.drop(np.array([[0, .058, 1.500 + o]]), d + .004)[0]
        if gape:  # half width of the open back seam over the height
            low[:, :nb // 2 + 1, 0] += s * gape(low[:, 0, 2] - o)[:, None] * np.linspace(1, 0, nb // 2 + 1)[None] ** 1.5
        CBt = body.push(spline([CN, (0, .085, 1.42 + o), low[0, 0] * [0, 1, 1]], 60), d); CBt[:, 0] = s * gape(CBt[:, 2] - o) if gape else 0; CBt = resample(CBt, va + 1); CBt[-1] = low[0, 0]
        NB = body.push(spline([CN, mirror((.045, .046, 1.512 + o), s), NP], 30), d); NB[0], NB[-1] = CN, NP
        nk = nk0 * fine
        TOP = np.concatenate([resample(NB, nk + 1), resample(SH, nb - nk + 1)[1:]])
        up = coons(TOP, low[0], CBt, AB); up[1:-1, 1:-1] = body.push(up, d)[1:-1, 1:-1]
        ids[S + "B"] = g.add(S + "Back", np.concatenate([up, low[1:]])); ids[S + "nk"] = nk
        # seams: side, shoulder (the back shoulder has fewer columns: match by position)
        f, b = ids[S + "F"], ids[S + "B"]
        ks = va + int((g.panels[S + "Front"]["X"][va:, -1, 2] > side_slit).sum()) if side_slit else None
        ks = min(len(f), len(b), ks or 10 ** 6); g.sew(f[va:ks, -1], b[va:ks, -1])
        ft = f[0]; bt = b[0, nk:]
        # map every front shoulder vertex to the nearest back one by arc length
        fa = np.linspace(0, 1, len(ft)); ba = np.linspace(0, 1, len(bt)); j = np.abs(fa[:, None] - ba[None]).argmin(1)
        g.sew(ft, bt[j])
        arms[S] = (AF, AB)
        if sleeves:
            sl = sleeve[0] if s > 0 else sleeve[1]
            sel = body.bone((S + "UpperArm", S + "LowerArm", S + "Hand", S + "Shoulder")) > .4
            jt = [J[S + "UpperArm"], J[S + "LowerArm"], J[S + "Hand"]]; ll = np.linalg.norm(jt[1] - jt[0]) + np.linalg.norm(jt[2] - jt[1]); more = 1.0
            if sl > 1.03: jt = jt + [J[S + "MiddleProximal"]]; more = ll / (ll + np.linalg.norm(jt[3] - jt[2]))  # a sleeve that covers part of the hand
            limb = T.Limb(body, jt, sel)
            loop = np.concatenate([AB[::-1], AF[1:]])  # underarm, back, top, front, underarm
            nc = len(loop); ph = s * (np.pi / 2 + 2 * np.pi * np.linspace(0, 1, nc))
            m = fine * max(4, int(round(ns * min(sl, 1.05)))); t = np.linspace(0, 1, m + 1) * sl
            tau = (lin(t, [0, .25, 1.0], [.10, .30, .97]) + .893 * np.maximum(t - 1, 0)) * more
            off = lin(t, [0, .3, .7, 1.0], [d + .01, sleeve_ease, sleeve_ease * .9, cuff_ease])
            ring = limb.p(ph[None], tau[:, None] + (scut[0 if s > 0 else 1](ph)[None] * smoothstep((t / sl - .45) / .55)[:, None] if scut[0 if s > 0 else 1] else 0), off[:, None])
            if cuffr and s > 0:  # a plain tube from the elbow on: the cloth does not know the shape of the wrist
                c_ = ring.mean(1, keepdims=True); v_ = ring - c_; r_ = np.linalg.norm(v_, axis=2, keepdims=True); k_ = smoothstep((t - .30) / .35)[:, None, None]; k_ = np.broadcast_to(k_, r_.shape); m_ = np.interp(t, [0, .55, sl], [r_[int(m * .55 / sl)].mean(), r_[int(m * .55 / sl)].mean(), cuffr])[:, None, None]; ring = c_ + v_ / r_ * (r_ * (1 - k_) + m_ * k_)
            w = smoothstep(t / .30)[:, None, None]
            X = (1 - w) * loop[None] + w * ring
            ids[S + "S"] = g.add(S + "Sleeve", X)
            q = ids[S + "S"]
            g.sew(q[0], np.concatenate([b[:va + 1, -1][::-1], f[1:va + 1, -1]])); so = sopen[0 if s > 0 else 1] * fine; g.sew(q[:len(q) - so, 0], q[:len(q) - so, -1])
    a, b = ids["LeftB"], ids["RightB"]
    zc = np.minimum(g.panels["LeftBack"]["X"][:, 0, 2], g.panels["RightBack"]["X"][:, 0, 2]); k = int((zc > vent - .002).sum())
    zb = g.panels["LeftBack"]["X"][:k, 0, 2] - o; op = gape(zb) > .002 if gape else np.zeros(k, bool); g.gape = op
    zl, zr_ = (g.panels[S + "Back"]["X"][:, 0, 2] for S in ("Left", "Right")); top_ = np.arange(k) <= va + int(round((zch - zk) / .0145)) * fine; g.sew(a[:k, 0][~op & top_], b[:k, 0][~op & top_])
    lo_ = np.nonzero(~top_ & ~op)[0]  # below the belt the rows of the two halves have different heights: match by height
    if len(lo_): g.sew(a[lo_, 0], b[np.abs(zr_[None] - zl[lo_][:, None]).argmin(1), 0])
    if gape: g.pin["gape"] = (np.concatenate([a[:k, :2 * fine + 1][op].ravel(), b[:k, :2 * fine + 1][op].ravel()]), 1.0)  # the lacing holds the edges where they are
    g.ids = ids; g.va = va
    pin = np.concatenate([ids[S + "F"][0, :2 * fine + 1] for S in ("Left", "Right")] + [ids[S + "B"][0, :ids[S + "nk"] + fine + 1] for S in ("Left", "Right")])
    g.pin["neck"] = (pin, 1.0)
    if throat: g.pin["throat"] = (np.concatenate([ids[S + "F"][:g.nt + 1, :1 + fine].ravel() for S in ("Left", "Right")]), 1.0)
    for S in ("Left", "Right"):  # a padded shoulder does not slide: seam, sleeve head and the upper armhole stay where the tailor put them
        f_, b_ = ids[S + "F"], ids[S + "B"]; g.pin[S + "sh"] = (np.concatenate([f_[0], b_[0]]), 1.0); m = fine * (max(3, va // fine // 3) - 1) + 1; w = 3 * fine + 1; g.pin[S + "ah"] = (np.concatenate([f_[1:m, -w:].ravel(), b_[1:m, -w:].ravel()]), .85)
        if sleeves: q = ids[S + "S"]; k = q.shape[1]; g.pin[S + "sl"] = (q[:2 * fine + 1, k // 4 + 1:-(k // 4) - 1].ravel(), .85)
    for q_, S in ((0, "Left"), (1, "Right")):  # the cut edge of a blade was interfaced and stitched stiff: it keeps its line, the cloth between belt and edge hangs
        if taper[q_] is not None and stiff and q_:
            p = g.panels[S + "Back"]; z = p["X"][..., 2]; nu_ = z.shape[1] - 1; col = np.arange(nu_ + 1)[None] / nu_; w = stiff * (smoothstep((.86 - z) / .12) * np.maximum(smoothstep((col - .88) / .10), smoothstep((.12 - col) / .10) * smoothstep((.80 - z) / .12)) + smoothstep((np.arange(len(z))[:, None] - (len(z) - 1 - 7 * fine)) / (4 * fine))); g.pin[S + "tail"] = (p["id"].ravel(), np.round(np.clip(w, 0, stiff), 2).ravel())
    if facing: p = g.panels["LeftFront"]; z = p["X"][..., 2]; col = np.arange(z.shape[1])[None] / fine; g.pin["facing"] = (p["id"].ravel(), np.round(facing * smoothstep((3.6 - col) / 2.4) * smoothstep((zwaist - .05 - z) / .08), 2).ravel())  # canvas and a facing behind the front edge
    if canvas:  # and canvas in both chests, up to the shoulder: the lapels are pressed on it and never crumple
        for S in ("Left", "Right"): p = g.panels[S + "Front"]; z = p["X"][..., 2]; col = np.arange(z.shape[1])[None] / fine; g.pin[S + "canvas"] = (p["id"].ravel(), np.round(canvas * smoothstep((13.5 - col) / 5) * smoothstep((z - zwaist - .015) / .03), 2).ravel())
    if belt:
        for S in ("LeftFront", "RightFront", "LeftBack", "RightBack"):  # the belt holds the gathered cloth
            p = g.panels[S]; z = p["X"][..., 2]; w = (np.abs(z - zwaist) < .016) * 1.0
            g.pin[S] = (p["id"].ravel(), w.ravel())
    return g
