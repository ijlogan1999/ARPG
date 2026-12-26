"""Two oil paintings for the museum on one sheet: a wreck coast at dusk, and the benefactor whose bust stands in the hall.

python tools/blender/env/paintings.py <picture of the man, grey ground> <out folder>      writes T_paintings_BaseColor.png"""
import sys, os
import numpy as np
from PIL import Image
S = 512; rng = np.random.default_rng(4); y, x = np.mgrid[0:S, 0:S] / S


def fb(px, py, seed):
    r = np.random.default_rng(seed); return sum(np.asarray(Image.fromarray(r.random((py * k + 1, px * k + 1)).astype(np.float32)).resize((S, S), 3)) / k for k in (1, 2, 4, 8)) / 1.875


def brush(a, r=4):
    """Kuwahara: each spot takes the calmest of the four corners round it, which looks like strokes."""
    p = np.pad(a, ((2 * r, 2 * r), (2 * r, 2 * r), (0, 0)), mode="edge"); c = lambda q: np.pad(q.cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0))); A, B = c(p), c(p ** 2); w = r + 1
    box = lambda Q: (Q[w:, w:] - Q[:-w, w:] - Q[w:, :-w] + Q[:-w, :-w]) / w ** 2
    m, v = box(A), box(B); v = (v - m ** 2).sum(2); best = np.full((S, S), 1e9); out = np.zeros_like(a)
    for dy, dx in ((r, r), (r, 2 * r), (2 * r, r), (2 * r, 2 * r)): q, u = v[dy:dy + S, dx:dx + S], m[dy:dy + S, dx:dx + S]; k = q < best; best[k] = q[k]; out[k] = u[k]
    return out


def varnish(a, seed):
    g = fb(6, 6, seed); a = a * np.array([1.0, .90, .70]) * (.72 + .35 * g)[..., None]; e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)); a = a * (.55 + .45 * np.clip(e / .16, 0, 1))[..., None]
    n = fb(26, 26, seed + 1); crack = np.exp(-((n - .5) / .006) ** 2); a = a * (1 - .30 * crack[..., None]); s = fb(90, 20, seed + 2) - .5; return np.clip(a * (1 + .22 * s[..., None]), 26, 205)


def sea():
    c = np.zeros((S, S, 3)); h = .56; cl = fb(4, 9, 11); sky = np.array([92, 98, 98]) * (1 - y / h)[..., None] + np.array([176, 150, 104]) * (y / h)[..., None]; k = np.clip((cl - .46) * 5, 0, 1)[..., None]; sky = sky * (1 - .72 * k) + np.array([52, 56, 60]) * .72 * k
    w = fb(10, 60, 13); wa = np.array([50, 66, 66]) * (.7 + .7 * w)[..., None]; f = np.clip((fb(14, 44, 17) - .60) * 9, 0, 1) * np.clip((y - h) / .3, .1, 1); wa = wa * (1 - f[..., None]) + np.array([170, 168, 150]) * f[..., None]; gl = np.exp(-((x - .34) / .07) ** 2) * (w > .5) * .6; wa = wa * (1 - gl[..., None]) + np.array([190, 160, 110]) * gl[..., None]
    c = np.where((y < h)[..., None], sky, wa); edge = .50 - .13 * np.clip((x - .60) / .4, 0, 1) ** .6 + .03 * (fb(12, 12, 19) - .5); rock = (y > edge) & (y < .66 + .05 * fb(9, 3, 21)) & (x > .58); c[rock] = (np.array([44, 42, 38]) * (.6 + .9 * fb(16, 16, 23))[..., None])[rock]
    t = (np.abs(x - .80) < .016 + .012 * (y - .16) / .25) & (y > .17) & (y < .42); c[t] = (np.array([168, 156, 128]) * (.55 + .45 * (x < .80))[..., None])[t]; c[(np.abs(x - .80) < .014) & (y > .135) & (y <= .17)] = (226, 186, 110); c[(np.abs(x - .80) < .020) & (y > .118) & (y <= .137)] = (40, 38, 36)
    for a, b, l in ((.24, .60, .13), (.31, .585, .10)):  # masts of a ship that did not make it
        q = np.abs((x - a) - (y - b) * -.42) < .0035; c[q & (y < b) & (y > b - l)] = (36, 34, 32)
    c[(np.abs(y - .600 - .10 * (x - .26)) < .014 * np.clip(1 - ((x - .27) / .085) ** 2, 0, 1) ** .5)] = (34, 30, 28); return c


man = Image.open(sys.argv[1]).convert("RGB"); W, H = man.size; a = np.asarray(man.crop((int(W * .10), int(H * .12), int(W * .90), int(H * .92))).resize((S, S), 3), float); grey = np.median(a[:40, :40].reshape(-1, 3), 0); d = np.abs(a - grey).sum(2); m = np.clip((np.asarray(Image.fromarray(d.astype(np.float32)).resize((S // 2, S // 2), 2).resize((S, S), 2)) - 10) / 16, 0, 1)[..., None]
dark = np.array([46, 40, 32]) * (.6 + 1.1 * np.exp(-(((x - .30) / .4) ** 2 + ((y - .4) / .4) ** 2)) * fb(5, 5, 31))[..., None]; a = (a * .86 * (1.18 - .75 * x)[..., None]) * m + dark * (1 - m)
im = np.concatenate([varnish(brush(sea(), 3), 41), varnish(brush(brush(a, 4), 3), 51)], 1); Image.fromarray(im.astype(np.uint8)).save(os.path.join(sys.argv[2], "T_paintings_BaseColor.png"), optimize=True)
