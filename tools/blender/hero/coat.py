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
         sleeve=(1.0, 1.0), sleeve_ease=.030, cuff_ease=.034, sleeves=True, vent=None, neck=(.078, .018, 1.518), folds=(6.5, .0085, .036), fold_phase=(0.0, 0.0), side_slit=0.0, sweep=(0.0, 0.0), vopen=(None, None), zbreak=1.180, ease_free=.035, st=(.205, .012, 1.480), short=(None, None), split=None, spread=0.0):
    pair = lambda f, d: f if isinstance(f, tuple) else (f or (lambda a: np.full_like(a, d)),) * 2
    hem, flare = pair(hem, .30), pair(flare, .12)  # functions of the angle from the front, 0..180 degrees, (left, right)
    g = T.Garment("coat"); ids = {}; arms = {}
    o = J["LeftUpperArm"][2] - 1.438; zch, zh, zwaist, zbreak = zch + o, zh + o, zwaist + o, zbreak + o; neck = (neck[0], neck[1], neck[2] + o)  # heights were drafted barefoot
    nfold, a0, a1 = folds; zk = zk or zwaist - .035; vent = split + o if split else min(vent, zk + .001) if vent else zk + .001
    for s, S in ((1, "Left"), (-1, "Right")):
        ov = overlap[0] if s > 0 else overlap[1]
        lay = .011 if s > 0 else 0.0  # the left front lies over the right one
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
        def lower(th, off0, front=False):
            """th: angles of the row (cols,), returns (nl + 1, cols, 3)"""
            q = 0 if s > 0 else 1; ang = np.clip(s * np.degrees(th), 0, 180)
            h = hem[q](ang); fl = flare[q](ang); n1 = max(4, int(round((zch - zk) / .0145))); n2 = nl - n1  # rows are level down to zk so that seams meet
            if front and short[q]:  # a front cut off at the hip: (rows below the belt, height at the front edge, exponent); its side seam keeps the rows of the back
                m, hf, ex = short[q]; hs = zk - (zk - hem[q](np.array([95.0]))[0]) * m / n2; n2 = m; h = hs + (hf - hs) * (1 - np.clip(ang / 95, 0, 1)) ** ex
            z = np.concatenate([zch + (zk - zch) * np.linspace(0, 1, n1 + 1)[:, None] * np.ones(len(th)), zk + (h - zk)[None] * np.linspace(0, 1, n2 + 1)[1:, None]])
            th = np.broadcast_to(th, z.shape)
            if front and vopen[q] is not None:  # the fronts part above the break point: room for lapels
                k = np.linspace(1, 0, z.shape[1])[None]; th = th + s * k * (ov + vopen[q]) / rf * smoothstep((z - zbreak) / (zch - zbreak)) ** 1.2
            if front and sweep[q]:  # below the belt the front edge runs back toward the side, so the leg shows
                k = np.linspace(1, 0, z.shape[1])[None]; th = th + s * DEG * sweep[q] * k ** 1.2 * np.maximum(zwaist - z, 0) / 1.0
            if not front and spread:  # the back opens like a book
                k = np.linspace(1, 0, z.shape[1])[None]; th = th - s * DEG * spread * k * smoothstep((split + o - z) / .55)
            r0 = trunk.r(th, np.maximum(z, zh)); c = trunk.c(np.maximum(z, zh))
            e = interp(z, [zh, zwaist - .012, zwaist + .012, zwaist + .11, zch], [ease_hip, ease_waist, ease_waist, ease_above, off0]) if belt else interp(z, [zh, zwaist, zch], [ease_hip, max(ease_waist, ease_free), off0])
            down = np.maximum(zh - z, 0) / .80  # flare is a slope: a short front hangs as straight as a long one
            r = r0 + e + np.where(z < zh, ease_hip - e, 0) + fl[None] * down ** 1.15
            if nfold:  # seeded pleats: fine at the belt, wide organ pipes at the hem
                amp = np.where(z > zwaist, a0 * np.exp(-((z - zwaist) / .06) ** 2), lerp(a0, a1, np.maximum(zwaist - z, 0) / .95))
                tw = th + .05 * np.sin(3.1 * th + 1.3) + .03 * np.sin(7.7 * th)  # no two pleats alike
                r = r + amp * np.cos(nfold * 2 * tw + fold_phase[0 if s > 0 else 1])
            return np.stack([c[..., 0] + r * np.sin(th), c[..., 1] - r * np.cos(th), z], -1)

        th0 = -s * ov / rf
        tf = lerp(th0, s * ths, np.linspace(0, 1, nf + 1)); low = lower(tf, d + .004, True)
        low[..., 1] -= lay * np.clip(1 - np.abs(tf) / .8, 0, 1)[None]
        # neckline: from the neck point to the front edge on the chest line, neck_open lowers and opens it
        FE = low[0, 0]
        mid = mirror((.058 + neck_open * .02, -.062, 1.455 + o), s)
        NL = body.push(spline([NP, mid, lerp(mid, FE, .5) + [0, -.012, 0], FE], 60), d); NL[0], NL[-1] = NP, FE
        NL = resample(NL, va + 1)
        up = coons(SH, low[0], NL, AF); up[1:-1, 1:-1] = body.push(up, d)[1:-1, 1:-1]
        X = np.concatenate([up, low[1:]])
        ids[S + "F"] = g.add(S + "Front", X)
        # back
        tb = lerp(s * np.pi, s * ths, np.linspace(0, 1, nb + 1)); low = lower(tb, d + .004); low[..., 1] += s * .005 * np.exp(-np.abs(s * np.pi - tb) / .12)[None] * smoothstep((zk + .02 - low[..., 2]) / .05)  # the left tail lies over the right one
        CN = body.drop(np.array([[0, .058, 1.500 + o]]), d + .004)[0]
        CBt = body.push(spline([CN, (0, .085, 1.42 + o), low[0, 0]], 60), d); CBt[:, 0] = 0; CBt = resample(CBt, va + 1); CBt[-1] = low[0, 0]
        NB = body.push(spline([CN, mirror((.045, .046, 1.512 + o), s), NP], 30), d); NB[0], NB[-1] = CN, NP
        nk = max(3, nb // 3)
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
            limb = T.Limb(body, [J[S + "UpperArm"], J[S + "LowerArm"], J[S + "Hand"]], sel)
            loop = np.concatenate([AB[::-1], AF[1:]])  # underarm, back, top, front, underarm
            nc = len(loop); ph = s * (np.pi / 2 + 2 * np.pi * np.linspace(0, 1, nc))
            m = max(4, int(round(ns * min(sl, 1.05)))); t = np.linspace(0, 1, m + 1) * sl
            tau = lin(t, [0, .25, 1.0], [.10, .30, .97])
            off = lin(t, [0, .3, .7, 1.0], [d + .01, sleeve_ease, sleeve_ease * .9, cuff_ease])
            ring = limb.p(ph[None], tau[:, None], off[:, None])
            w = smoothstep(t / .30)[:, None, None]
            X = (1 - w) * loop[None] + w * ring
            ids[S + "S"] = g.add(S + "Sleeve", X)
            q = ids[S + "S"]
            g.sew(q[0], np.concatenate([b[:va + 1, -1][::-1], f[1:va + 1, -1]])); g.sew(q[:, 0], q[:, -1])
    a, b = ids["LeftB"], ids["RightB"]
    zc = np.minimum(g.panels["LeftBack"]["X"][:, 0, 2], g.panels["RightBack"]["X"][:, 0, 2]); k = int((zc > vent - .002).sum())
    g.sew(a[:k, 0], b[:k, 0])
    g.ids = ids; g.va = va
    pin = np.concatenate([ids[S + "F"][0, :3] for S in ("Left", "Right")] + [ids[S + "B"][0, :ids[S + "nk"] + 2] for S in ("Left", "Right")])
    g.pin["neck"] = (pin, 1.0)
    for S in ("Left", "Right"):  # a padded shoulder does not slide: seam, sleeve head and the upper armhole stay where the tailor put them
        f_, b_ = ids[S + "F"], ids[S + "B"]; g.pin[S + "sh"] = (np.concatenate([f_[0], b_[0]]), 1.0); m = max(3, va // 3); g.pin[S + "ah"] = (np.concatenate([f_[1:m, -4:].ravel(), b_[1:m, -4:].ravel()]), .85)
        if sleeves: q = ids[S + "S"]; k = q.shape[1]; g.pin[S + "sl"] = (q[:3, k // 4 + 1:-(k // 4) - 1].ravel(), .85)
    if belt:
        for S in ("LeftFront", "RightFront", "LeftBack", "RightBack"):  # the belt holds the gathered cloth
            p = g.panels[S]; z = p["X"][..., 2]; w = (np.abs(z - zwaist) < .016) * 1.0
            g.pin[S] = (p["id"].ravel(), w.ravel())
    return g
