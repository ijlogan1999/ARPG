"""Old orchard apple trees: short twisted trunk, wide elbowed limbs, water shoots, twig cards with the last ash-grey leaves.

python trees.py            draws T_twigs (the cards) and T_knotted_net into Assets/Art/Textures/Environment
fam_props.py               calls tree(mb, seed, hue) for PR_AppleTree_*; the mesh comes with its own UVs, normals and LODs
"""
import math, os, sys
import numpy as np

unit = lambda a: a / max(np.linalg.norm(a), 1e-9)
UP = np.array([0., 0, 1])
BARK_M = 1.0  # metres one repeat of the bark covers


# ------------------------------------------------------------------ twig cards
def texture(out):
    from PIL import Image, ImageDraw
    S = 2048; K = S // 2; rng = np.random.default_rng(5)
    col = Image.new("RGB", (S, S), "#3f372f"); alp = Image.new("L", (S, S), 0)
    dc, da = ImageDraw.Draw(col), ImageDraw.Draw(alp)
    leaves = []

    def stroke(a, b, w, tone):
        n = np.array([-(b - a)[1], (b - a)[0]]); n = n / max(np.linalg.norm(n), 1e-6); n = n if n[0] < 0 else -n
        c = np.array([96, 86, 75]) * tone
        for sh, ww, off in ((.62, 1, 0), (1.0, .62, .14), (1.32, .26, .24)):
            p, q = a + n * w * off, b + n * w * off; dc.line([tuple(p), tuple(q)], fill=tuple(int(v) for v in np.clip(c * sh, 28, 216)), width=max(1, round(w * ww)))
        da.line([tuple(a), tuple(b)], fill=255, width=max(3, round(w)))
        r = max(1.5, w / 2); da.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=255); dc.ellipse([b[0] - r * .8, b[1] - r * .8, b[0] + r * .8, b[1] + r * .8], fill=tuple(int(v) for v in c * .9))

    def inside(p, box): return box[0] + 14 < p[0] < box[2] - 14 and box[1] + 14 < p[1] < box[3] - 6

    def twig(p, ang, L, w, lv, box, leafy):
        n = max(4, int(L / 26)); a = ang; tone = rng.uniform(.8, 1.15)
        for i in range(n):
            a += rng.normal(0, .17); a += .05 * (-math.pi / 2 - a)  # towards the light
            q = p + np.array([math.cos(a), math.sin(a)]) * L / n
            if not inside(q, box): return
            ww = w * (1 - .7 * i / n); stroke(p, q, max(ww, 3.4), tone); p = q
            if lv < 3 and i > 0 and rng.random() < (.50, .42, .24)[lv]:
                side = rng.choice([-1, 1]); twig(p.copy(), a + side * rng.uniform(.45, 1.05), L * rng.uniform(.38, .62) * (1 - .35 * i / n), max(ww * .62, 3.4), lv + 1, box, leafy)
            if lv > 0 and rng.random() < .35:  # a spur
                s = a + rng.choice([-1, 1]) * 1.1; stroke(p, p + np.array([math.cos(s), math.sin(s)]) * rng.uniform(9, 20), 6, tone)
            if leafy and lv > 0 and rng.random() < leafy: leaves.append((p.copy(), rng.uniform(.25, .9) * math.pi if rng.random() < .8 else rng.uniform(-3, 3), box))
    for k, leafy in enumerate((0, 0, .018, .05)):
        x, y = (k % 2) * K, (k // 2) * K; box = (x, y, x + K, y + K)
        for f, ang, L in ((.5, -1.57, .92), (.5, -1.95, .74), (.5, -1.16, .78)): twig(np.array([x + K * f, y + K - 8.]), ang + rng.normal(0, .06), K * L, 21, 0, box, leafy)
    for p, a, box in leaves:
        L, W = rng.uniform(38, 66), rng.uniform(13, 24); d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); bend = rng.normal(0, 9)
        t = np.linspace(0, 1, 11); prof = np.sin(np.pi * t ** .8) * W * (1 + .12 * np.sin(t * 19 + rng.uniform(0, 6)))
        mid = p + d * (t * L)[:, None] + n * (bend * t * t)[:, None]
        half = [np.concatenate([mid, (mid + n * (s * prof)[:, None])[::-1]]) for s in (1, -.8)]
        if not all(inside(q, box) for h in half for q in h): continue
        c = np.array([[112, 108, 90], [98, 88, 70], [124, 116, 100], [86, 72, 56]][rng.integers(4)]) * rng.uniform(.85, 1.1)
        for h, s in zip(half, (1.08, .74)): dc.polygon([tuple(q) for q in h], fill=tuple(int(v) for v in c * s)); da.polygon([tuple(q) for q in h], fill=255)
        dc.line([tuple(q) for q in mid], fill=tuple(int(v) for v in c * .6), width=2)
    A = np.asarray(alp.resize((1024, 1024), Image.LANCZOS), float) / 255; C = np.asarray(col, float) / 255; M = (np.asarray(alp, float) > 0)[..., None]
    num, den = C * M, M.astype(float); full = C * M; have = M.copy()  # colour carried out past the edge, so far mips stay clean
    for r in (4, 16, 64, 256):
        def b(z):
            for _ in (0, 1): q = np.cumsum(np.pad(z, ((r + 1, r), (0, 0))), 0); z = ((q[2 * r + 1:] - q[:-2 * r - 1]) / (2 * r + 1)).T
            return z
        d = b(den[..., 0]); g = np.stack([b(num[..., i]) for i in range(3)], -1) / np.maximum(d, 1e-6)[..., None]; new = (d > 1e-4)[..., None] & ~have; full = np.where(new, g, full); have |= new
    full = np.where(have, full, np.array([63, 55, 47]) / 255)
    c = np.stack([np.asarray(Image.fromarray(full[..., i].astype(np.float32)).resize((1024, 1024), Image.BOX)) for i in range(3)], -1)
    Image.fromarray((np.clip(np.dstack([c, A]), 0, 1) * 255).round().astype(np.uint8)).save(os.path.join(out, "T_twigs_BaseColor.png"), optimize=True)
    print("twig cards, covered:", [round(float((A[y:y + 512, x:x + 512] > .4).mean()), 3) for y in (0, 512) for x in (0, 512)])


def net(out):
    """2 m of knotted net that repeats: 40 meshes of 5 cm, no two strands quite alike."""
    from PIL import Image, ImageDraw
    S, n = 2048, 40; rng = np.random.default_rng(9); a = Image.new("L", (S, S), 0); c = Image.new("RGB", (S, S), "#2d2923"); da, dc = ImageDraw.Draw(a), ImageDraw.Draw(c)
    g = S / n; J = rng.normal(0, .13, (n, n, 2)) * g; K = lambda i, j: np.array([i + .5 * (j % 2), j]) * g + J[i % n, j % n]
    for j in range(-1, n + 1):
        for i in range(-1, n + 1):
            p = K(i, j)
            for q in (K(i, j + 1), K(i + (1 if j % 2 else -1), j + 1)):
                m = (p + q) / 2 + [0, rng.uniform(0, .10) * g]; col = tuple(int(v) for v in np.array([82, 74, 60]) * rng.uniform(.66, 1.08))
                for d in (da, dc): d.line([tuple(p), tuple(m), tuple(q)], fill=255 if d is da else col, width=7, joint="curve")
            r = 6.5; [d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255 if d is da else (66, 59, 48)) for d in (da, dc)]
    im = Image.merge("RGBA", (*c.resize((1024, 1024), Image.LANCZOS).split(), a.resize((1024, 1024), Image.LANCZOS))); im.save(os.path.join(out, "T_knotted_net_BaseColor.png"), optimize=True)
    h = np.asarray(im.getchannel("A").resize((1024, 1024)), float) / 255; k = lambda q: (q + np.roll(q, 1, 0) + np.roll(q, -1, 0) + np.roll(q, 1, 1) + np.roll(q, -1, 1)) / 5; h = k(k(h)); N = np.dstack([(np.roll(h, 1, 1) - np.roll(h, -1, 1)) * 1.6, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 1.6, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True); M = np.dstack([h * 0, .35 + .65 * h, h * 0 + 1, .06 + .10 * h])
    Image.fromarray(((N * .5 + .5) * 255).round().astype(np.uint8)).save(os.path.join(out, "T_knotted_net_Normal.png")); Image.fromarray((M * 255).round().astype(np.uint8)).save(os.path.join(out, "T_knotted_net_MaskMap.png"))


def rope(out):
    """One turn of three-strand rope; u runs round it, v along it."""
    from PIL import Image
    S = 256; y, x = np.mgrid[0:S, 0:S] / S; rng = np.random.default_rng(3); ph = (3 * x + y) % 1; h = np.sqrt(np.clip(1 - (2 * ph - 1) ** 2, 0, 1)); f = np.sin(2 * math.pi * (3 * x * 9 + y * 9 - 6 * x)) * .5 + .5; n = rng.random((S, S)); n = (n + np.roll(n, 1, 0) + np.roll(n, (1, 1), (0, 1)) + np.roll(n, (2, 1), (0, 1))) / 4
    c = np.array([126, 108, 80]) / 255 * ((.34 + .66 * h) * (.86 + .14 * f) * (.75 + .5 * n))[..., None]; H = h * .8 + f * .08; gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 9, (np.roll(H, 1, 0) - np.roll(H, -1, 0)) * 9; N = np.dstack([-gx, -gy, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray((np.clip(c, .11, .85) * 255).astype(np.uint8)).save(os.path.join(out, "T_rope_BaseColor.png")); Image.fromarray(((N * .5 + .5) * 255).round().astype(np.uint8)).save(os.path.join(out, "T_rope_Normal.png"))


def pumpkin(out):
    """Ten ribs of a pumpkin that lay in a wet field all autumn: pale scars, grey bloom, rot from below."""
    from PIL import Image
    S = 512; y, x = np.mgrid[0:S, 0:S] / S; rng = np.random.default_rng(8)
    def fb(px, py): return sum(np.asarray(Image.fromarray(np.pad(g, ((0, 1), (0, 1)), mode="wrap").astype(np.float32)).resize((S + S // (px * k), S + S // (py * k)), 3))[:S, :S] / k for k in (1, 2, 4, 8) for g in [rng.random((py * k, px * k))]) / 1.875
    t = 1 - y; rib = np.abs(np.cos(math.pi * 10 * x)); a, b, d = fb(10, 3), fb(8, 8), fb(40, 6)
    c = np.array([150, 88, 38]) * (.62 + .38 * (1 - rib))[..., None] * (.70 + .6 * d)[..., None]; k = np.clip((a - .52) * 5, 0, 1)[..., None]; c = c * (1 - .55 * k) + np.array([142, 124, 88]) * .55 * k
    k = np.clip((b - .60) * 9, 0, 1)[..., None]; c = c * (1 - .6 * k) + np.array([92, 88, 74]) * .6 * k; k = np.clip((.30 + .35 * (b - .5) - t) * 5, 0, 1)[..., None]; c = c * (1 - .75 * k) + np.array([52, 38, 28]) * .75 * k; k = np.clip((t - .93) * 14, 0, 1)[..., None]; c = c * (1 - .7 * k) + np.array([84, 74, 46]) * .7 * k
    Image.fromarray(np.clip(c, 28, 216).astype(np.uint8)).save(os.path.join(out, "T_pumpkin_BaseColor.png"), optimize=True)


# ------------------------------------------------------------------ the tree
class Tree:
    def __init__(s, seed, hue=False):
        s.r = np.random.default_rng(seed); s.hue = hue; s.limbs = []; s.cards = []; s.fruit = []; s.veins = []; r = s.r
        lean = r.uniform(-.28, .28, 2); H = r.uniform(1.25, 1.6); n = 13; t = np.linspace(0, 1, n); ph = r.uniform(0, 6)
        P = np.stack([lean[0] * t * H + .17 * np.sin(t * 5 + ph) * t, lean[1] * t * H + .17 * np.cos(t * 4.4 + ph) * t, -.25 + t * (H + .25)], 1)
        z = P[:, 2]; R = .185 + .17 * np.exp(-np.maximum(z + .05, 0) / .17) + .05 * np.maximum(t - .7, 0) / .3
        s.limbs.append(dict(P=P, R=R, lv=0, ph=ph, tw=r.choice([-1, 1]) * r.uniform(1.2, 2.0)))
        top = P[-1]; k = r.integers(4, 6); a0 = r.uniform(0, 6.28); stub = r.integers(k)
        for i in range(k):
            a = a0 + 6.283 * i / k + r.normal(0, .22); start = P[-1 - (i % 3)] * 1.0; d = unit(np.array([math.cos(a), math.sin(a), r.uniform(.35, .85)]))
            if i == stub: s.grow(start, d, r.uniform(.5, .75), .12, .085, 1, broken=True)
            else: s.grow(start, d, r.uniform(2.1, 2.9), r.uniform(.105, .135), .034, 1)
        d = unit(np.array([lean[0], lean[1], 1.2])); s.grow(top, d, r.uniform(1.5, 1.9), .10, .03, 1)
        s.centre = np.mean([c[0] for c in s.cards], 0) if s.cards else top + UP

    def grow(s, p, d, L, r0, r1, lv, broken=False):
        r = s.r; step = (.0, .24, .20, .17)[lv]; n = max(3, round(L / step)); P = [p.copy()]; D = [d]; a0 = d.copy()
        for i in range(n):
            t = i / n; kink = (.0, .27, .30, .22)[lv]
            if lv == 1: d = d + UP * (.16 * math.sin(t * 5.2) - .20 * max(t - .72, 0) / .28)  # out, up, and the tip sinks
            if lv == 1 and i in (n // 3, 2 * n // 3): kink = .55  # an elbow where it was pruned
            d = unit(d + r.normal(0, 1, 3) * kink * .62 + a0 * .10); P.append(P[-1] + d * L / n); D.append(d)
        P = np.array(P); t = np.linspace(0, 1, n + 1); P[:, 2] = np.maximum(P[:, 2], 1.0 if lv == 1 else 1.75) if lv else P[:, 2]
        R = r1 + (r0 - r1) * (1 - t) ** .85 + r0 * .38 * np.exp(-t * L / (r0 * 1.6)); R *= 1 + r.normal(0, .07, n + 1) * (t > 0)
        s.limbs.append(dict(P=P, R=R, lv=lv, ph=r.uniform(0, 6), tw=r.normal(0, .5), broken=broken))
        if broken: return
        if lv < 3:
            m = (0, r.integers(5, 7), r.integers(3, 5))[lv]
            for j in range(m):
                t = .28 + .70 * (j + r.uniform(.1, .9)) / m; i = min(int(t * n), n - 1); side = unit(np.cross(D[i], r.normal(0, 1, 3)))
                shoot = lv == 1 and r.random() < .30  # water shoots stand straight up
                q = unit(UP + r.normal(0, .15, 3)) if shoot else unit(D[i] * .7 + side * r.uniform(.6, 1.0) + UP * .30)
                s.grow(P[i], q, L * r.uniform(.30, .46) * (1 - .3 * t), R[i] * .55, max(R[i] * .16, .007), lv + 1)
        if lv >= 2:
            for i in ([n] if lv == 3 else [n, max(1, n // 2)]): r.random() < .62 and s.card(P[i], D[i])
            if r.random() < (.16 if not s.hue else .30): s.fruit.append(P[-1] - UP * .07)

    def card(s, p, d):
        r = s.r; q = unit(d + UP * .15 + r.normal(0, .25, 3)); w = r.uniform(.62, .95); s.cards.append((p - q * .05, q, unit(np.cross(q, r.normal(0, 1, 3))), w, r.choice(4, p=(.5, .5, 0, 0) if s.hue else (.26, .26, .30, .18))))

    # -- mesh: lists of (V, F, UV per corner, N per corner or None, material)
    def tube(s, l, lod):
        P, R, lv = l["P"], l["R"], l["lv"]; k = ((14, 8, 5, 3), (7, 5, 3, 0))[lod][lv]
        if not k: return None
        if lod and lv: keep = np.unique(np.round(np.linspace(0, len(P) - 1, max(3, len(P) // 2))).astype(int)); P, R = P[keep], R[keep]
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); a = unit(np.cross(T[0], [.3, .9, .1])); V = []; UV = []
        s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; rep = max(1, round(2 * math.pi * np.median(R) / BARK_M * 2)) / 2; u0 = s.r.uniform(0, 1) if lv else 0
        for i in range(len(P)):
            a = unit(a - T[i] * (a @ T[i])); b = np.cross(T[i], a); th = np.arange(k + 1) / k * 2 * math.pi; tw = l["tw"] * s_[i]
            q = np.ones(k + 1)
            if lv == 0: f = math.exp(-max(P[i, 2], 0) / .30); q = 1 + (.17 + .30 * f) * np.cos(4 * (th - tw) + l["ph"]) * (.6 + .4 * np.cos(th + l["ph"])) + .05 * np.cos(7 * (th - tw * 1.3))
            elif lv == 1: q = 1 + .09 * np.cos(3 * (th - tw) + l["ph"])
            q[-1] = q[0]; V.append(P[i] + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * (R[i] * q)[:, None]); UV.append(np.stack([u0 + th / (2 * math.pi) * rep, np.full(k + 1, s_[i] / BARK_M)], 1))
        n = len(P); end = P[-1] + T[-1] * R[-1] * (.25 if l.get("broken") else 1.2); V = np.array(V)
        if l.get("broken"): V[-1] += T[-1] * (np.r_[s.r.uniform(-.5, 1.6, k), 0] * R[-1])[:, None]; V[-1, -1] = V[-1, 0]
        F = []; C = []
        idx = lambda i, j: i * k + j % k
        for i in range(n - 1):
            for j in range(k): F.append((idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j))); C.append([UV[i][j], UV[i][j + 1], UV[i + 1][j + 1], UV[i + 1][j]])
        for j in range(k): F.append((idx(n - 1, j), idx(n - 1, j + 1), n * k)); C.append([UV[-1][j], UV[-1][j + 1], (UV[-1][j] + UV[-1][j + 1]) / 2 + [0, R[-1] / BARK_M]])
        return np.vstack([V[:, :-1].reshape(-1, 3), end[None]]), F, C, None, "bark"

    def quads(s, lod):
        V, F, C, N = [], [], [], []
        for n, (p, q, side, w, k) in enumerate(s.cards):
            for x in range(1 if lod or n % 3 else 2):
                a = side if x == 0 else np.cross(q, side); f = np.cross(a, q); m = len(V); h = w * 1.05; ww = w * (.5 if not lod else .55)
                V += [p - a * ww, p + a * ww, p + a * ww + q * h + f * .06, p - a * ww + q * h + f * .06]; F.append((m, m + 1, m + 2, m + 3))
                u, v = (k % 2) * .5, .5 - (k // 2) * .5; C.append([(u + .002, v + .002), (u + .498, v + .002), (u + .498, v + .498), (u + .002, v + .498)]); N.append([unit(unit(y - s.centre) + UP * .7) for y in V[-4:]])
        return np.array(V), F, C, N, "foliage_ash"

    def vein(s, j, lod):
        """The Colour runs in the seams of the bark: a flat bead that follows the twist of the trunk into one limb."""
        l = s.limbs[0]; P, R = l["P"], l["R"]; T = np.gradient(P, axis=0); a = unit(np.cross(unit(T[0]), [.3, .9, .1])); X = []; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for i in range(len(P)):
            t = unit(T[i]); a = unit(a - t * (a @ t)); b = np.cross(t, a); th = l["tw"] * s_[i] + (math.pi * (1 + 2 * j) - l["ph"]) / 4 + .10 * math.sin(i * 1.7 + j)
            f = math.exp(-max(P[i, 2], 0) / .30); q = 1 + (.17 + .30 * f) * math.cos(4 * (th - l["tw"] * s_[i]) + l["ph"]) * (.6 + .4 * math.cos(th + l["ph"])) + .05 * math.cos(7 * (th - l["tw"] * s_[i] * 1.3))
            X.append(P[i] + (math.cos(th) * a + math.sin(th) * b) * R[i] * q * .985)
        X = np.array(X[1:]); w = .013 * np.sin(np.linspace(.25, 1, len(X)) * math.pi * .93) ** .7 * (1 + .4 * np.sin(np.arange(len(X)) * 2.1 + j))
        o = s.tube(dict(P=X, R=w, lv=3, tw=0, ph=0), 0); return (*o[:4], "hue_emissive")

    def parts(s, lod):
        o = [x for x in (s.tube(l, lod) for l in s.limbs) if x]; o.append(s.quads(lod))
        for n_, p in enumerate(s.fruit):
            k, rr = (6, 4) if not lod else (4, 2); th = np.arange(k) / k * 2 * math.pi; V = [p + UP * .05]; r = .042 if not s.hue else .05
            for i in range(1, rr): z = math.cos(math.pi * i / rr); V += [p + r * np.array([math.sin(math.pi * i / rr) * math.cos(t), math.sin(math.pi * i / rr) * math.sin(t), z * .9]) for t in th]
            V.append(p - UP * r * .85); F = [(0, 1 + j, 1 + (j + 1) % k) for j in range(k)]
            for i in range(rr - 2): F += [(1 + i * k + j, 1 + (i + 1) * k + j, 1 + (i + 1) * k + (j + 1) % k, 1 + i * k + (j + 1) % k) for j in range(k)]
            b = 1 + (rr - 2) * k; F += [(b + j, len(V) - 1, b + (j + 1) % k) for j in range(k)]; o.append((np.array(V), F, [[(.1 * c, .1 * f_) for c in range(len(f))] for f_, f in enumerate(F)], None, "hue_emissive" if s.hue and n_ % 5 < 2 else "apple_withered"))
        if s.hue: o += [s.vein(j, lod) for j in (0, 1, 3)]
        return o


def tree(mb, seed, hue=False):
    t = Tree(seed, hue)

    def lods(pid, get_material):
        import bpy
        out = []
        for lod in (0, 1):
            t.r = np.random.default_rng(seed + 99); ps = t.parts(lod); me = bpy.data.meshes.new(f"{pid}_LOD{lod}"); V = []; F = []; U = []; M = []; N = []; n = 0
            for v, f, c, nn, m in ps:
                V.append(v); F += [tuple(n + i for i in q) for q in f]; n += len(v); M += [mb.mi(m)] * len(f); U += [x for q in c for x in q]; N += [x for q in (nn or [[None] * len(q) for q in f]) for x in q]
            me.from_pydata(np.vstack(V).tolist(), [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(U, np.float32).ravel()); me.polygons.foreach_set("material_index", M); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
            for m in mb.mat_ids: me.materials.append(get_material(m))
            own = [tuple(x.vector) for x in me.corner_normals]; me.normals_split_custom_set([own[i] if x is None else tuple(x) for i, x in enumerate(N)])
            o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); out.append(o)
        return out
    mb.lods = lods


if __name__ == "__main__":
    where = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Assets", "Art", "Textures", "Environment")
    texture(where); net(where); rope(where); pumpkin(where)
