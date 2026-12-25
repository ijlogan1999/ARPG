"""The hair sheet, drawn strand by strand: 13 cards side by side, each from the root (top, v = 1) to the tip (v = 0), and one column of small
cards for brows and lashes.

python atlas.py      -> hero/work/hair/tex/T_Hair_{BaseColor,Normal,Data,AO}.png
BaseColor: colour + alpha. Normal: OpenGL, x across the card, y toward the root. Data: R root to tip, G random per strand, B depth, A alpha.
AO: dark at the root and between the ropes; HDRP's hair graph reads it as its AO map.
"""
import os, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "hero", "work", "hair")); TEX = os.path.join(OUT, "tex")
N = 2048; PAD = 5
LOW = 4  # so many rows of the drawing become one of the file. A card has three times as many rows as columns to the millimetre, and the game's hair shader picks the smaller picture by the denser way: strands of a sixth of a millimetre ran together to ribs of one and a half
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
ss = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
DARK, WARM, GREY, WHITE = hx("#302d2a"), hx("#3b3733"), hx("#7c7b79"), hx("#c2c1be")

# name: width in pixels, width in metres, share of grey strands, how it is made
CARDS = dict(
    under_a=(272, .026, 0.10, dict(old=0.95, n=560, clumps=5, ropes=10, pinch=.90, short=.24, opaque=1)),
    under_b=(256, .025, 0.16, dict(old=0.95, n=520, clumps=4, ropes=10, pinch=.90, short=.30, opaque=1)),
    under_c=(224, .021, 0.10, dict(old=0.95, n=330, clumps=5, ropes=9, pinch=.34, short=.42)),
    mid_a=(200, .0170, 0.25, dict(old=1.00, n=243, clumps=3, ropes=17, pinch=.88, short=.50, enter=.46, fold=.97, wide=2.9, opaque=2)),
    mid_b=(184, .0155, 0.33, dict(old=1.00, n=221, clumps=3, ropes=17, pinch=.88, short=.50, enter=.46, fold=.97, wide=2.9, opaque=2)),
    mid_g=(176, .0150, 0.41, dict(n=206, clumps=3, ropes=17, pinch=.88, short=.46, enter=.44, fold=1.00, wide=2.9, opaque=2, old=1.04)),
    lock_a=(116, .0095, 0.25, dict(old=1.00, n=95, clumps=2, ropes=13, pinch=.74, short=.52, enter=.50, fold=.94, wide=2.9, opaque=2)),
    lock_b=(108, .0090, 0.33, dict(old=1.00, n=85, clumps=2, ropes=13, pinch=.74, short=.52, enter=.50, fold=.94, wide=2.9, opaque=2)),
    lock_g=(100, .0085, 0.41, dict(n=79, clumps=1, ropes=15, pinch=.74, short=.46, enter=.46, fold=1.00, wide=2.9, opaque=2, old=1.04)),
    thin_a=(80, .0065, 0.24, dict(old=1.00, n=26, clumps=1, pinch=.30, short=.35, wide=2.5, ropes=4, enter=.40)),
    thin_g=(68, .0058, 0.62, dict(old=1.00, n=17, clumps=1, pinch=.40, short=.35, wide=2.5, ropes=3, enter=.40)),
    fly=(48, .0085, .60, dict(n=3)),
    baby=(52, .0060, .90, dict(n=(8, 6, 4, 2), wide=1.7, lo=.25, white=0, light=1.0)))  # baby0 stands in the hair line, baby3 farthest out
PARTS = dict(fly=2, baby=4)  # these columns hold several short cards one above the other: fly0, fly1, baby0 ...
FULL = {k: 1 - o.get("enter", .30) for k, (_w, _m, _g, o) in CARDS.items()}  # v at which all strands of a column have left the skin
SMALL = 164  # the last column: two rows of 12 cells for brows and lashes
CELLS = [("brow", k) for k in range(8)] + [("lash", k) for k in range(10)] + [("lower", k) for k in range(6)]


def layout():
    """u0, u1 of every card and u0, u1, v0, v1 of every small cell, inside the empty margin."""
    x = 0; L = {}
    for k, (w, *_r) in CARDS.items(): L[k] = ((x + PAD - 2) / N, (x + w - PAD + 2) / N, 0.0, 1.0); x += w
    assert x + SMALL == N, x + SMALL
    for k, n in PARTS.items():
        for j in range(n): L["%s%d" % (k, j)] = (*L[k][:2], 1 - (j + 1) / n + 3 / N, 1 - j / n - 3 / N)
    for i, (k, j) in enumerate(CELLS): a, b = x + (i % 2) * SMALL // 2, N - (i // 2) * (N // 12); L["%s%d" % (k, j)] = ((a + 2) / N, (a + SMALL // 2 - 2) / N, (b - N // 12 + 2) / N, (b - 2) / N)
    return L


class Sheet:
    """A strip of the sheet; strands are laid over each other from the lowest to the highest."""
    X = 2  # twice as many pixels across, the coverage itself is exact

    def __init__(s, w, h):
        s.w, s.h = w * s.X, h; s.a = np.zeros((h, s.w), np.float32); s.c = np.zeros((h, s.w, 3), np.float32); s.n = np.zeros((h, s.w, 3), np.float32); s.d = np.zeros((h, s.w, 3), np.float32)

    def strand(s, x, w, t0, t1, col, rnd, z, tilt=0.0, blunt=0.0):
        """x(row), w(row) in sheet pixels; t0, t1 first and last row as shares; col(t) -> (rows, 3)."""
        r0, r1 = int(t0 * s.h), max(int(t1 * s.h), int(t0 * s.h) + 4); r = np.arange(r0, min(r1, s.h)); x, w = x[r] * s.X, w[r] * s.X; t = (r - r0) / max(r1 - r0 - 1, 1); sl = np.gradient(x) / s.X; w = w * np.sqrt(1 + sl * sl)
        k = np.arange(int(np.ceil(w.max())) + 3); i = np.floor(x - w / 2 - .5).astype(int)[:, None] + k; m = (i >= 0) & (i < s.w); i = np.clip(i, 0, s.w - 1); left, right = np.maximum(i, (x - w / 2)[:, None]), np.minimum(i + 1, (x + w / 2)[:, None])
        a = np.clip(right - left, 0, 1) * m; a *= np.clip(w, 0, 1)[:, None] ** .5 if w.min() < 1 else 1; a = a.astype(np.float32); q = np.clip((i + .5 - x[:, None]) / np.maximum(w[:, None] / 2, .5), -1, 1); R = r[:, None]
        c = col(t)[:, None, :] * (1 - .34 * q[..., None] ** 2); nx = .80 * q + tilt; ny = np.broadcast_to((-sl * .55 * q.T).T * 0 + (sl * nx.T * .5).T, q.shape); nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, .12, 1)); A = a[..., None]
        s.c[R, i] = s.c[R, i] * (1 - A) + c * A; s.n[R, i] = s.n[R, i] * (1 - A) + np.stack([nx, ny, nz], -1) * A; s.d[R, i] = s.d[R, i] * (1 - A) + np.stack([np.broadcast_to(t[:, None], q.shape), np.full(q.shape, rnd), np.full(q.shape, z)], -1) * A; s.a[R, i] = s.a[R, i] * (1 - a) + a

    def done(s):
        f = lambda q: q.reshape(s.h, s.w // s.X, s.X, -1).mean(2); return f(s.a), f(s.c), f(s.n), f(s.d)


def color(r, grey, z, root=1.04, tone=1.0, old=0):
    """Colour along one strand: dark and a little uneven, dry and browner to the tip, darker where it lies deep and near the root."""
    if r.random() < grey:  # a hair that went grey: from the root on, unevenly, and only the few centimetres that have grown since. Further out it is as dark as the others
        b = DARK + (GREY + (WHITE - GREY) * r.uniform(0, 1) ** 1.4 - DARK) * (r.uniform(.88, 1.10) * old if old else r.uniform(.55, 1)); d = DARK + (WARM - DARK) * r.uniform(0, .7); t0, t1 = (r.uniform(.70, 1.0) if old else r.uniform(.22, .40)), r.uniform(.12, .30); f, p, k = r.uniform(5, 14), r.uniform(0, 6.28), r.uniform(.06, .20); b, d = b * r.uniform(.90, 1.05) * tone, d * tone; deep = (.90 + .10 * z) if old else (.66 + .34 * z)
        return lambda t: np.maximum((d + (b - d) * ((1 - ss((t - t0) / t1)) * (1 - k + k * np.sin(f * t * 6.28 + p)))[:, None]) * (1.04 - .04 * ss(t / .24))[:, None] * deep, .110)
    else: b = DARK + (WARM - DARK) * r.uniform(0, .7) ** 1.5; b = b * r.uniform(.92, 1.08) * tone; tip = b * 1.08 + (WARM - DARK) * r.uniform(.1, 1.1)
    deep = .80 + .20 * z
    return lambda t: np.maximum((b + (tip - b) * ss((t - .45) / .5)[:, None]) * (root + (1 - root) * ss(t / .22))[:, None] * deep, .110)  # nothing darker than #1C1C1C


def card(w, h, r, grey, n=200, clumps=3, pinch=.25, short=.3, wide=2.25, opaque=0, bend=.35, ropes=6, enter=.30, old=0, fold=.34):
    """One card. Unwashed hair: strands stick together in ropes, ropes gather into clumps, clumps end at different lengths. enter: ropes and strands begin one after the other over this share, so a card
    may start in the middle of the head; cards at the parting begin below it (cards.py, v0)."""
    S = Sheet(w, h); t = np.arange(h) / h; lo, hi = PAD + 1.5, w - PAD - 1.5; mid, half = (lo + hi) / 2, (hi - lo) / 2; U = lambda a, b, *k: r.uniform(a, b, k); H = []
    g = (np.arange(clumps) + .5) / clumps * 2 - 1 + U(-.25, .25, clumps) / clumps; go, gl, gz, gp, gg, gt = U(-1, 1, clumps), 1 - short * U(0, .45, clumps), U(.35, 1, clumps), U(0, 6.28, clumps), U(.4, 1.6, clumps), U(.90, 1.10, clumps)
    m = max(int(ropes), 1); c = np.concatenate([g[k] + ((np.arange(m) + U(.2, .8, m)) / m * 2 - 1) * 1.04 / clumps for k in range(clumps)]); ck = np.repeat(np.arange(clumps), m); M = len(c); cz, ct, ca, cf, cp, ce = U(0, 1, M), U(.86, 1.14, M), U(.006, .028, M), U(.3, 1.0, M), U(0, 6.28, M), 1 - short * U(0, .55, M) ** 1.3; cg = r.normal(0, 1, M); cs = U(0, 1, M)
    fold = 1 - (1 - fold) * ss((t - .02) / .55)
    for i in range(n):
        x0 = np.clip((i + r.random()) / n * 2 - 1, -1, 1); j = int(np.argmin(np.abs(c - x0) + np.abs(r.normal(0, .10 / clumps, M)))); k = ck[j]; stray = r.random() < (.30 if n > 30 else .22); o = x0 - c[j]; gather = 1 - (1 - (pinch if not stray else 1.05)) * ss((t - .03) / .92) ** .85
        way = g[k] * (1 - .10 * ss(t)) + .16 * go[k] * t ** 1.6 / clumps ** .5 + .04 * np.sin(t * 4.4 * gg[k] + gp[k]) * t; rope = (c[j] - g[k]) * gather + ca[j] * np.sin(6.28 * cf[j] * t + cp[j]) * t ** .6 * ss(t / .5) / clumps ** .3
        x = way + rope + o * (fold if not stray else 1 + .3 * t) + (bend * (1.0 if stray else .10)) * r.normal(0, .42) * t ** 1.9 + (r.uniform(.008, .045) if n > 30 else r.uniform(.002, .010)) * np.sin(t * r.uniform(5, 16) + r.uniform(0, 6.28)) * (.02 + 1.2 * t * ss(t / .5)); x = mid + half * np.where(np.abs(x) < .86, x, np.sign(x) * (.86 + .14 * np.tanh((np.abs(x) - .86) / .14)))
        end = np.clip(gl[k] * ce[j] * (1 - .35 * short * r.uniform(0, 1) ** 1.5) + r.normal(0, .012), .12, .995); start = enter * (.70 * cs[j] + .30 * r.random()); z = np.clip(.20 * gz[k] + .12 * cz[j] + .38 * r.random() + .30 * (1 - min(abs(o) * M * .9, 1)) * r.uniform(.6, 1), 0, 1); w0 = wide * r.uniform(.42, 1.25); cut = r.random() < .30
        u = np.clip((t - start) / (end - start), 0, 1); W = w0 * (.25 + .75 * ss(u / .07)) * (1 - (.60 if cut else .88) * ss((u - (.80 if cut else .42)) / (.20 if cut else .58))); gk = np.clip(grey + (.02 * cg[j] if .1 < grey < .97 else 0), 0, 1); H.append((z, x, W, start, end, color(r, gk, z, tone=1 + .4 * (gt[k] * ct[j] - 1), old=old), r.random(), .30 * np.clip(o * M * .8, -1, 1) + .10 * np.clip((c[j] - g[k]) * clumps, -1, 1)))
    if opaque:  # what lies below in a dense card: no light comes through its upper two thirds. In the cards above it (2) gaps between the strands were seen as dark grooves
        m = int(w * .75)
        for i in range(m): x0 = (i + .5) / m * 2 - 1; e = r.uniform(.60, .82) if opaque == 1 else r.uniform(.30, .74) * (1 - .35 * x0 * x0); H.append((-.1, mid + half * (.985 if opaque == 1 else .93) * x0 * (1 - .05 * t) + .8 * np.sin(t * 9 + i), np.full(h, 2.9) * (1 - .8 * ss((t - e + .2) / .2)), enter * (.30 + .70 * r.random()), e, color(r, grey * (.85 if opaque == 1 else .95), .3 if opaque == 1 else .6, old=old), r.random(), 0))
    for z, x, W, a, b, c_, rnd, tl in sorted(H, key=lambda q: q[0]): S.strand(x, W, a, b, c_, rnd, max(z, 0), tl)
    return even(S.done())


def even(q, wide=2.6, share=.92):
    """Single hairs differ, bundles of half a millimetre do not (D690: shrunk to the size of a portrait they were regular grooves): what is lighter or darker over more than a few hairs is taken back toward the mean of its row. Otherwise every bundle reads as a carved rib."""
    a, c, n, d = q; k = np.exp(-.5 * (np.arange(-15, 16) / wide) ** 2); blur = lambda m: sum(g * np.roll(m, i - 15, 1) for i, g in enumerate(k)) / k.sum(); L, A = c.mean(2), a[..., 0]; near = blur(L) / np.maximum(blur(A), 1e-3); row = L.sum(1) / np.maximum(A.sum(1), 1e-3); K = np.exp(-.5 * (np.arange(-60, 61) / 25) ** 2); row = np.convolve(np.pad(row, 60, mode="edge"), K / K.sum(), "valid")
    return a, c * (np.clip(row[:, None] / np.maximum(near, 1e-3), .5, 2) ** share)[..., None], n, d


def single(w, h, r, grey, n=3, wide=2.5, lo=.5, white=1, light=.7):
    """A few hairs that have nothing to do with each other: they begin, cross and end where they like. white: that many of them are grey for certain."""
    S = Sheet(w, h); t = np.arange(h) / h; m = w / 2
    for i in range(n):
        a, b, c, f, p = r.uniform(-.8, .8) if not white else r.uniform(-.45, .45), r.uniform(-1, 1), r.uniform(-.8, .8), r.uniform(.5, 1.2), r.uniform(0, 6.28); x = a * (1 - t) + b * t ** 1.5 * .8 + c * .35 * np.sin(6.28 * f * t + p) * t; x = m + (m - PAD - 2) * np.tanh(x * 1.15)
        t0 = 0 if white else r.uniform(0, .40); e = min(t0 + (1 - (1 - lo) * i / max(n - 1, 1)) * r.uniform(.60, .99), .985) if not white else (1 - (1 - lo) * i / max(n - 1, 1)) * r.uniform(.93, .99); u = np.clip((t - t0) / (e - t0), 0, 1); x = x if white else np.clip(x + m * r.normal(0, .55) * (u * (1 - u) * 2 - u ** 2), PAD, w - PAD); S.strand(x, wide * r.uniform(.8, 1.1) * (1 - .8 * ss((u - .3) / .7)) * (1 if white else .3 + .7 * ss(u / .3)), t0, e, color(r, 1.0 if i < white else grey, .8, light), r.random(), .5)
    return S.done()


def cell(kind, w, h, r, j=0):
    """Small cards. brow: a few fine hairs, each with its own root, the last two are one single hair. lash: three to five that fan out and thin to nothing. lower: one to three."""
    S = Sheet(w, h); t = np.arange(h) / h; n = dict(brow=r.integers(2, 5) if j < 6 else 1, lash=r.integers(2, 5), lower=r.integers(1, 4))[kind]
    for i in range(n):
        x0 = ((i + r.uniform(.2, .8)) / n * 2 - 1) * dict(brow=.55, lash=.62, lower=.6)[kind]; lean = dict(brow=r.normal(0, .20), lash=.26 * x0 + r.normal(.02, .07), lower=.34 * x0 + r.normal(0, .12))[kind]; arc = dict(brow=r.normal(.05, .10) * (1 if j < 6 else 3), lash=r.normal(.03, .06), lower=r.normal(0, .08))[kind]
        x = w / 2 + w / 2 * np.clip(x0 + lean * t + arc * t * t, -.93, .93); t0 = r.uniform(0, .45) if kind == "brow" and n > 1 else 0; e = min(t0 + r.uniform(.46, .62), .985) if t0 else r.uniform(*dict(brow=(.62, .98), lash=(.60, .98), lower=(.45, .95))[kind]); w0 = dict(brow=4.0, lash=6.4, lower=4.2)[kind] * r.uniform(.8, 1.15); u = np.clip((t - t0) / (e - t0), 0, 1); W = w0 * (.6 + .4 * ss(u / .1)) * (1 - .85 * ss((u - .25) / .75)); z = r.random()
        S.strand(x, W, t0, e, color(r, dict(brow=.06, lash=.03, lower=.05)[kind], z, dict(brow=.72, lash=.55, lower=1.2)[kind]), r.random(), z)
    return S.done()


def spread(c, a, levels=7):
    """Colour under the empty pixels, so that small mips do not get a dark or light seam."""
    P = [(c * a[..., None], a)]
    for _ in range(levels): q, b = P[-1]; f = lambda m: (m[0::2, 0::2] + m[1::2, 0::2] + m[0::2, 1::2] + m[1::2, 1::2]) / 4; P.append((f(q), f(b)))
    out = P[-1][0] / np.maximum(P[-1][1], 1e-6)[..., None]
    for q, b in P[-2::-1]: up = out.repeat(2, 0).repeat(2, 1); k = np.clip(b, 0, 1)[..., None]; out = np.where(k > 1e-4, q / np.maximum(k, 1e-6), 0) * np.minimum(k * 4, 1) + up * (1 - np.minimum(k * 4, 1))
    return out


def build(seed=11):
    t0 = time.time(); a, c, n, d = np.zeros((N, N), np.float32), np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32); x = 0
    def put(x, y, q): h, w = q[0].shape[:2]; s = np.s_[y:y + h, x:x + w]; k = np.maximum(q[0], 1e-6); a[s] = q[0][..., 0]; c[s], n[s], d[s] = q[1] / k, q[2] / k, q[3] / k
    for i, (k, (w, _m, g, o)) in enumerate(CARDS.items()): m = PARTS.get(k, 1); [put(x, j * (N // m), (single if k in PARTS else card)(w, N // m, np.random.default_rng(seed + i + 50 * j), g, **{**o, "n": o["n"][j] if isinstance(o["n"], tuple) else o["n"]})) for j in range(m)]; x += w
    for i, (k, j) in enumerate(CELLS): put(x + (i % 2) * SMALL // 2, (i // 2) * (N // 12), cell(k, SMALL // 2, N // 12, np.random.default_rng(seed + 100 + i), j))
    c, d = spread(c, a), spread(d, a); n = spread(n, a) + [0, 0, 1e-3]; n = n + np.array([0, 0, 1]) * (1 - np.minimum(a * 4, 1))[..., None] * .5; m = np.maximum(a, 1e-4)[..., None]; low = lambda v: v.reshape(N // LOW, LOW, N, -1).mean(1); c, n, d, a = low(c * m) / low(m), low(n * m) / low(m), low(d * m) / low(m), low(a)[..., 0]; n /= np.linalg.norm(n, axis=-1, keepdims=True); os.makedirs(TEX, exist_ok=True); q8 = lambda v: (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(np.dstack([q8(c), q8(a)])).save(os.path.join(TEX, "T_Hair_BaseColor.png"), compress_level=4); Image.fromarray(q8(n * .5 + .5)).save(os.path.join(TEX, "T_Hair_Normal.png"), compress_level=4); Image.fromarray(np.dstack([q8(d), q8(a)])).save(os.path.join(TEX, "T_Hair_Data.png"), compress_level=4); Image.fromarray(q8((.96 + .04 * ss(d[..., 0] / .30)) * (.92 + .08 * ss(d[..., 2] * 1.5)))).convert("RGB").save(os.path.join(TEX, "T_Hair_AO.png"), compress_level=4)
    print("atlas %.1fs" % (time.time() - t0), flush=True); return a


def coverage(a, cut=.5):
    """How much of every card is left after the alpha test, at full size and at 1/2 ... 1/16, without help from the importer."""
    x = 0
    for k, (w, *_r) in CARDS.items():
        q = a[:, x:x + w - w % 16]; q = q[:, :q.shape[1] // 16 * 16]; x += w; row = []
        for m in (1, 2, 4, 8, 16): b = q[:q.shape[0] // m * m, :].reshape(q.shape[0] // m, m, q.shape[1] // m, m).mean((1, 3)); row.append((b > cut).mean())
        print("%-8s mean alpha %.2f  over %.1f at 1, 1/2, 1/4, 1/8, 1/16: %s" % (k, q.mean(), cut, "  ".join("%.2f" % v for v in row)))


if __name__ == "__main__": coverage(build())
