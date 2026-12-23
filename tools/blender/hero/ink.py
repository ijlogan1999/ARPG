"""Turns render passes into ink and wash: a few flat washes with hard drying edges, ink lines where parts and creases meet."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from sculpt import smoothstep


def load(prefix):
    f = lambda k: np.asarray(Image.open(f"{prefix}_{k}.png").convert("RGBA")).astype(np.float32) / 255; return f("c"), f("nd"), f("id")


def ink(prefix, line=1.0, wash=6, seed=0, bright=1.15, crease=1.0):
    """Returns RGB picture on white and its alpha."""
    c, n, i = load(prefix); a = c[..., 3]; h, w = a.shape; k = h / 1400; r = np.random.default_rng(seed); g = lambda s: nd.gaussian_filter(r.normal(0, 1, (h, w)), s) * s * 2.2
    dx, dy = lambda x: np.abs(x - np.roll(x, 1, 1)), lambda x: np.abs(x - np.roll(x, 1, 0))
    idm = np.maximum(dx(i[..., :3]), dy(i[..., :3])).max(-1) > .02; dep = np.maximum(dx(n[..., 2]), dy(n[..., 2])); nn = nd.gaussian_filter(n[..., :2], (.8 * k, .8 * k, 0)); cr = np.maximum(dx(nn), dy(nn)).sum(-1)
    al = nd.binary_dilation(np.maximum(dx(a), dy(a)) > .4, iterations=max(1, int(1.3 * k * line)))
    out = idm & (a > .5); out = nd.binary_dilation(out, iterations=int(.6 * k * line)) if int(.6 * k * line) else out; press = .72 + .28 * np.clip(g(14 * k), -1, 1)
    L = np.zeros((h, w)); L = np.maximum(L, smoothstep((cr * (1 / k) - .028) / .09) * .6 * crease * press); L = np.maximum(L, smoothstep((dep - .006) / .012) * .85); L = np.maximum(L, out * .80 * press); L = np.maximum(L, al * 1.0); L = nd.gaussian_filter(L * nd.binary_dilation(a > .3, iterations=max(2, int(2 * k))), .55 * k)
    rgb = c[..., :3]; rgb = nd.median_filter(rgb, (max(3, int(5 * k)) | 1, max(3, int(5 * k)) | 1, 1)); lum = rgb @ [.3, .59, .11]; lum = nd.gaussian_filter(lum * (a > .02), 1.2 * k) / np.maximum(nd.gaussian_filter((a > .02).astype(float), 1.2 * k), .05)
    lum0 = lum; tone = np.clip(lum * bright, 0, 1) ** .62; v = tone * wash + .05 * g(3 * k); fl = np.floor(v); fr = v - fl; q = (fl + smoothstep((fr - .5) / .30 + .5)) / wash; edge = np.exp(-((fr - .60) / .07) ** 2) * smoothstep((tone - .22) / .15)  # pigment gathers where a wash dries
    q = np.clip(q, .02, 1); mix = .45 * smoothstep((tone - .15) / .25); q = (mix * q + (1 - mix) * tone) ** (1 / .62); gain = (q / np.maximum(lum0, .012))[..., None]; col = np.clip(rgb * np.clip(gain, .3, 6), 0, 1); m = col.mean(-1, keepdims=True); col = m + (col - m) * 1.12; col = .055 + col * .97
    gr = np.clip(1 + .030 * g(.7) + .018 * g(9 * k), .85, 1.12)[..., None]; col = col * gr * (1 - .10 * edge[..., None]); inkc = np.array([.085, .078, .075]); col = col * (1 - L[..., None]) + inkc * L[..., None]; aa = np.clip(np.maximum(a, L), 0, 1)
    return np.clip(col, 0, 1), aa


def lay(base, prefix, xy, scale=1.0, shadow=None, fade=None, **kw):
    """Draw an inked figure onto a PIL sheet. shadow: (cx, cy, rx, ry) in sheet pixels. fade: rows where the wash runs out."""
    col, a = ink(prefix, **kw); h, w = a.shape; im = Image.fromarray((np.dstack([col, a]) * 255).astype(np.uint8)); im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS); q = np.asarray(im).astype(np.float32) / 255; B = np.asarray(base).astype(np.float32) / 255; x, y = xy
    if shadow:
        yy, xx = np.mgrid[0:B.shape[0], 0:B.shape[1]]; cx, cy, rx, ry = shadow; r = np.random.default_rng(3); no = nd.zoom(r.normal(0, 1, (B.shape[0] // 24 + 2, B.shape[1] // 24 + 2)), 24, order=1)[:B.shape[0], :B.shape[1]]; d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) + .10 * no; s = smoothstep((1.05 - d) / .55) * .42; B = B * (1 - s[..., None]) + np.array([.20, .19, .19]) * s[..., None]
    y0, x0 = max(y, 0), max(x, 0); y1, x1 = min(y + q.shape[0], B.shape[0]), min(x + q.shape[1], B.shape[1]); q = q[y0 - y:y1 - y, x0 - x:x1 - x]; al = q[..., 3:]
    if fade: al = al * smoothstep((fade[1] - np.arange(y0, y1)) / (fade[1] - fade[0]))[:, None, None]
    P = B[y0:y1, x0:x1]; tone = P / np.maximum(np.array([217, 210, 194]) / 255, .01); B[y0:y1, x0:x1] = P * (1 - al) + np.clip(q[..., :3] * (.35 + .65 * tone), 0, 1) * al; return Image.fromarray((np.clip(B, 0, 1) * 255).astype(np.uint8))
