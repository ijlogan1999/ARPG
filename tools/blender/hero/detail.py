"""python detail.py   -> hero/work/tex/D_<kind>.png: small tiles that repeat over the cloth and carry the weave.

Packed the way HDRP wants a detail map: R colour (0.5 = unchanged), G normal y, B smoothness (0.5 = unchanged), A normal x. Sources: Poly Haven scans (CC0) and
patterns made here. SIZE says how many metres one tile covers.
"""
import os, sys, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gauss, zoom
import tailor as T
PH = os.environ.get("PH", r"C:/Users/ijlog/AppData/Local/Temp/claude/s/358667208288/scratchpad/dl/ph"); OUT = os.path.join(T.WORK, "tex"); N = 1024
SCAN = dict(Wool=("caban", .22, 1.0, .9), Linen=("rough_linen", .20, .9, .8), Twill=("terlenka", .13, 1.0, .9), Leather=("brown_leather", .28, .9, .7), Suede=("leather_white", .16, .7, .6), Canvas=("hessian_380", .16, 1.0, .9), Calf=("leather_red_02", .22, .8, .6))
SIZE = {k: v[1] for k, v in SCAN.items()}; SIZE.update(Tweed=.096, Skin=.032, Vellum=.050)


def load(i, k):
    for e in ("jpg", "png"):
        f = os.path.join(PH, i, k + "." + e)
        if os.path.exists(f): im = Image.open(f); a = np.asarray(im, np.float32); a = a / (65535 if a.max() > 255 else 255); a = a if a.ndim == 3 else a[..., None].repeat(3, 2); return a[..., :3]


def small(a): k = a.shape[0] // N; return a[:N * k, :N * k].reshape(N, k, N, k, -1).mean((1, 3)) if k > 1 else a


def pack(kind, over, nx, ny, sm): A = np.stack([over, ny * .5 + .5, sm, nx * .5 + .5], -1); Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, "D_%s.png" % kind), compress_level=3)


def flat(L, s): return L / np.maximum(gauss(L, s, mode="wrap"), 1e-3)


def scan(kind):
    i, size, c, b = SCAN[kind]; d = load(i, "diff"); d = small(load(i, "ao") if d is None else d); n, r = small(load(i, "nor")), small(load(i, "rough")); L = d @ [.3, .59, .11]; o = np.clip(.5 * flat(L, 90) ** c, .15, .85); q = n * 2 - 1; q[..., 2] = np.maximum(q[..., 2], .2); nx, ny = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]; nx, ny = nx - gauss(nx, 90, mode="wrap"), ny - gauss(ny, 90, mode="wrap")
    dp = load(i, "disp")
    if dp is not None: h = small(dp)[..., 0]; gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, 1, 0) - np.roll(h, -1, 0); print(kind, i, "normal agrees with height: x %.2f y %.2f" % (-np.corrcoef(nx.ravel(), gx.ravel())[0, 1], -np.corrcoef(ny.ravel(), gy.ravel())[0, 1]), "strength %.2f" % np.hypot(nx, ny).std())
    pack(kind, o, np.clip(nx * b, -1, 1), np.clip(ny * b, -1, 1), np.clip(.5 - (r[..., 0] - gauss(r[..., 0], 90, mode="wrap")) * 1.5, .2, .8))


def wrapnoise(n, lo, hi, seed): r = np.random.default_rng(seed); k = np.fft.fftfreq(n) * n; q = np.hypot(k[:, None], k[None]); a = np.exp(-((np.log(np.maximum(q, .5)) - np.log(np.sqrt(lo * hi))) / np.log(hi / lo) * 2) ** 2); v = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * a).real; return v / v.std()


def from_height(kind, h, over, sm, size, gain=1.0): m = size / N; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * m), (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * m); pack(kind, over, np.clip(-gx * gain, -1, 1), np.clip(-gy * gain, -1, 1), sm)


def tweed():
    from tex import herring
    s = SIZE["Tweed"]; y, x = np.meshgrid((N - .5 - np.arange(N)) / N * s, (np.arange(N) + .5) / N * s, indexing="ij"); rib, col = herring(x, y); f = wrapnoise(N, 60, 400, 1); fuzz = wrapnoise(N, 8, 60, 2); k = np.floor(x / .008) % 2; along = np.where(k == 0, x + y * 1.0, x - y * 1.0); yarn = .5 + .5 * np.sin(2 * np.pi * along / .0012); h = .00030 * rib * (.6 + .4 * yarn) + .00006 * f + .00005 * fuzz
    from_height("Tweed", h, np.clip(.5 + .10 * (yarn - .5) + .07 * f + .05 * fuzz, .15, .85), np.clip(.5 + .05 * f, 0, 1), s, .9)


def skin():
    """Pores and the fine net of lines between them, three centimetres a side."""
    s = SIZE["Skin"]; r = np.random.default_rng(3); n = 30; g = np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing="ij"), -1).reshape(-1, 2); P = ((g + .5 + (r.random((n * n, 2)) - .5) * .95) / n) % 1; from scipy.spatial import cKDTree; t = cKDTree(P, boxsize=1); yy, xx = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing="ij"); d, i = t.query(np.stack([yy, xx], -1).reshape(-1, 2), k=3); d = d.reshape(N, N, 3) * n; i = i.reshape(N, N, 3); size = r.uniform(.5, 1.0, n * n)[i[..., 0]]; pore = np.exp(-(d[..., 0] / (.20 * size)) ** 2) * size; net = np.exp(-((d[..., 1] - d[..., 0]) / .09) ** 2); f = wrapnoise(N, 40, 220, 5); h = -.00006 * pore - .000022 * net + .000008 * f
    from_height("Skin", h, np.clip(.5 - .10 * pore - .03 * net + .02 * f, 0, 1), np.clip(.5 + .06 * net * 0 - .10 * pore + .06 * f, 0, 1), s, 1.6)


def vellum():
    """Parchment: tiny follicle dots in rows, and the nap of the knife that scraped it."""
    s = SIZE["Vellum"]; r = np.random.default_rng(4); n = 26; g = np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing="ij"), -1).reshape(-1, 2).astype(float); g[:, 1] += (g[:, 0] % 2) * .5; P = ((g + .5 + (r.random((n * n, 2)) - .5) * .7) / n) % 1; from scipy.spatial import cKDTree; t = cKDTree(P, boxsize=1); yy, xx = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing="ij"); d, i = t.query(np.stack([yy, xx], -1).reshape(-1, 2)); d = d.reshape(N, N) * n; on = (r.random(n * n) > .45)[i.reshape(N, N)]; dot = np.exp(-(d / .11) ** 2) * on; a = wrapnoise(N, 20, 120, 6); k = np.fft.fftfreq(N) * N; q = np.fft.ifft2(np.fft.fft2(np.random.default_rng(8).normal(size=(N, N))) * np.exp(-(k[:, None] / 6) ** 2 - ((np.abs(k[None]) - 110) / 60) ** 2)).real; q /= q.std(); h = -.00004 * dot + .000014 * a + .000008 * q
    from_height("Vellum", h, np.clip(.5 - .16 * dot + .03 * a, 0, 1), np.clip(.5 + .05 * a - .05 * dot, 0, 1), s, 1.3)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in SCAN: scan(k)
    tweed(); skin(); vellum(); json.dump(SIZE, open(os.path.join(OUT, "detail.json"), "w")); ims = [np.asarray(Image.open(os.path.join(OUT, "D_%s.png" % k)))[:480, :480] for k in SIZE]; Image.fromarray(np.concatenate([np.concatenate([np.stack([a[..., 0]] * 3, -1), np.stack([a[..., 3], a[..., 1], np.full(a.shape[:2], 255, np.uint8)], -1)], 0) for a in ims], 1)).save(os.path.join(T.WORK, "t", "detail.png"))
