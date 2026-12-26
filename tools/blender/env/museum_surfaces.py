"""The museum's own surfaces, 2 m to a sheet, each whole and ruined: slab marble, damask wallpaper, parquet, knotted carpets, velvet.

python tools/blender/env/museum_surfaces.py [names]      (after textures.py and scans.py, which write simpler versions of some)"""
import os, sys
import numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Assets", "Art", "Textures", "Environment")
S = 1024; y, x = (np.mgrid[0:S, 0:S] + .5) / S; hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (b - a) * (np.asarray(t)[..., None] if np.ndim(t) == 2 else t)


def fb(fx, fy, seed, octs=5, u=None, v=None):
    """Tiling noise, 0..1, mean .5; u, v: where to read it (in sheets)."""
    r = np.random.default_rng(seed); u, v = x if u is None else u, y if v is None else v; o = 0; n = 0
    for k in range(octs):
        a, b = fx << k, fy << k
        if max(a, b) > S // 2: break
        g = r.random((b, a)); p, q = (u % 1) * a, (v % 1) * b; i, j = p.astype(int), q.astype(int); s, t = p - i, q - j; s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t); i, j = i % a, j % b; I, J = (i + 1) % a, (j + 1) % b
        o = o + ((g[j, i] * (1 - s) + g[j, I] * s) * (1 - t) + (g[J, i] * (1 - s) + g[J, I] * s) * t) / 2 ** k; n += 1 / 2 ** k
    return np.clip((o / n - .5) * 1.5 + .5, 0, 1)


def soft(h, px):
    f = np.fft.fft2(h); k = np.fft.fftfreq(S); return np.fft.ifft2(f * np.exp(-2 * (np.pi * px) ** 2 * (k[:, None] ** 2 + k[None] ** 2))).real


def cracks(n, seed, warp=.02):
    """Distance (in sheets) to the edges of a tiling net of n x n cells."""
    r = np.random.default_rng(seed); P = r.random((n, n, 2)); u, v = x + warp * (fb(7, 7, seed + 1) - .5), y + warp * (fb(7, 7, seed + 2) - .5); i, j = np.floor(u * n).astype(int), np.floor(v * n).astype(int); D = []
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): p = P[(j + b) % n, (i + a) % n]; D.append(np.hypot(i + a + p[..., 0] - u * n, j + b + p[..., 1] - v * n))
    D = np.sort(D, 0); return (D[1] - D[0]) / n


def write(name, c, h, rough, ao=None):
    """h in metres on 2 m."""
    d = S / 2.; n = np.dstack([(np.roll(h, 1, 1) - np.roll(h, -1, 1)) * d / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * d / 2, np.ones((S, S))]); n /= np.linalg.norm(n, axis=2, keepdims=True); ao = np.clip(1 + (h - soft(h, 6)) * 160, .35, 1) if ao is None else ao
    c = np.clip(c * (.65 + .35 * ao)[..., None], hexc("#1C1C1C") * .85, hexc("#D8CDB4")); f = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(os.path.join(OUT, "T_%s_%s.png" % (name, k)), optimize=True)
    f(c, "BaseColor"); f(n / 2 + .5, "Normal"); f(np.dstack([np.zeros((S, S)), ao, np.ones((S, S)), 1 - np.broadcast_to(rough, (S, S))]), "MaskMap"); print(name, (c.mean((0, 1)) * 255).round())


def marble(ruin):
    n = 2; i, j = (x * n).astype(int), (y * n).astype(int); r = np.random.default_rng(5); off = r.random((n, n, 2)); tone = r.random((n, n))[j, i]; black = (i + j) % 2 == 1; fx, fy = x * n - i, y * n - j; e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
    turn = (r.random((n, n)) > .5)[j, i]; u, v = np.where(turn, y, x) + off[j, i, 0], np.where(turn, x, y) + off[j, i, 1]; w = fb(3, 3, 11, 5, u, v); vein = lambda f, s, t: np.exp(-(np.abs(fb(f, f, s, 5, u + .10 * w, v - .07 * w) - .5) / t) ** 1.1)
    pale = hexc("#857D6C") * (.90 + .14 * w + .06 * tone)[..., None]; pale = mix(pale, hexc("#6F6B63"), .55 * vein(4, 21, .012) * st(.35, .6, w)); pale = mix(pale, hexc("#8C7B5E"), .30 * vein(7, 23, .010)); dark = hexc("#454542") * (.85 + .3 * w + .12 * tone)[..., None]; dark = mix(dark, hexc("#8D8878"), .60 * vein(5, 25, .006) * st(.45, .65, w)); dark = mix(dark, hexc("#5B5A56"), .30 * vein(8, 27, .008))
    c = np.where(black[..., None], dark, pale); joint = st(.0022, .0008, e); wear = fb(3, 3, 31); h = -.0018 * joint + .0003 * fb(9, 9, 33) - .0006 * st(.006, .002, e) + .0004 * tone; ro = .20 + .16 * wear + .5 * joint; c = mix(c, hexc("#4A443B"), .85 * joint)
    if ruin:
        g = fb(4, 4, 41, 6); near = st(.16, .0, e); dirt = np.clip(.34 * st(.35, .75, g) + .30 * near * g + .10, 0, 1); c = mix(c, hexc("#57503F"), .30); c = mix(c, hexc("#3B342B"), dirt * .85); d = cracks(5, 43, .06); on = st(.50, .62, fb(2, 2, 45, 3)); cr = st(.0022, .0004, d) * on; fine = st(.0010, .0002, cracks(17, 47, .05)) * st(.58, .70, fb(3, 3, 49, 3)); chip = st(.030, .012, e + .022 * fb(24, 24, 51, 3)) * st(.55, .7, fb(5, 5, 53, 3))
        c = mix(c, hexc("#26221D"), np.clip(cr + .6 * fine, 0, 1) * .9); c = mix(c, hexc("#5C5344"), chip * .8); h = h - .0022 * cr - .0008 * fine - .0025 * chip + (r.random((n, n))[j, i] - .5) * .0015; ro = np.clip(ro + .30 + .35 * dirt - .30 * st(.60, .75, fb(3, 3, 55)), .15, .95)
    write("museum_marble" + ("_ruined" if ruin else ""), c, h, ro)


def damask():
    """One motif 1/4 sheet wide and 1/2 high, every other column half a drop lower: a poppy head in a frame of leaves. 1 = printed."""
    k = (x * 4).astype(int); u = (x * 4 - k - .5) * 2; v = ((y * 2 + .5 * (k % 2)) % 1 - .5) * 2; a = np.abs(u); m = np.zeros((S, S), bool)
    og = .80 * np.cos(v * np.pi / 2) ** .7 + .06; m |= np.abs(a - og) < .045; m |= (np.abs(a - og) < .11 + .05 * np.cos(v * 22)) & (np.cos(v * 22) > .35)
    q = np.hypot(u / .30, (v + .14) / .24); m |= q < 1; t = np.arctan2(v + .14, u); r = np.hypot(u, (v + .14) * 1.15); m |= (r < .40 + .10 * np.abs(np.cos(3.5 * t))) & (r > .335); m &= ~((q < .72) & (q > .60)); m &= ~((a < .018) & (q < .6)); m |= (np.abs(u) < .09) & (v < -.36) & (v > -.52)
    m |= (a < .026) & (v > .1) & (v < .86); 
    for s, l in ((.30, .34), (.52, .28), (.70, .18)): p, w = a - .5 * l, v - s + (a) * .55; m |= (np.abs(w) < .055 * np.sqrt(np.clip(1 - ((a - l * .55) / (l * .55)) ** 2, 0, 1)) * 1.4)
    m |= (np.hypot(a - .13, v + .60) < .05) | (np.hypot(a, v + .72) < .06); return np.clip(soft(m.astype(float), 1.3), 0, 1)


def paper(ruin):
    m = damask(); w = fb(6, 6, 61); fib = fb(90, 90, 63, 3); c = mix(hexc("#46594C") * (.93 + .12 * w)[..., None], hexc("#5D6F58"), .85 * m); c = c * (.95 + .10 * fib)[..., None]; h = .0004 * m + .0001 * fib; ro = .74 - .10 * m
    if ruin:
        t = fb(3, 2, 71, 6); run = fb(20, 1, 73, 3); c = mix(c, c.mean((0, 1)) * .95, .30); sick = st(.45, .80, .7 * run + .3 * t); c = mix(c, hexc("#33322A"), .55 * sick); tide = fb(2, 2, 75, 6); c = mix(c, hexc("#5B4E38"), .38 * st(.52, .60, tide)); c = mix(c, hexc("#3A2F22"), .55 * np.exp(-((tide - .525) / .010) ** 2))
        seam = np.abs(((x * 4 + .5) % 1) - .5) / 4  # paper hangs in strips and lets go at the seams
        f = .62 * fb(4, 3, 77, 6) + .38 * np.exp(-(seam / .045) ** 2) * (.35 + .65 * fb(4, 2, 79, 3)); gone = st(.665, .672, f); lip = st(.625, .665, f) * (1 - gone); pl = mix(hexc("#6A6251") * (.80 + .4 * fb(8, 8, 81))[..., None], hexc("#40392E"), .5 * sick); pl = mix(pl, hexc("#33291E"), .8 * st(.0012, .0003, cracks(9, 83)))
        c = mix(c, hexc("#8D8468"), .30 * lip ** 2); c = mix(c, pl, gone); mould = st(.66, .80, fb(22, 22, 85, 4)) * st(.45, .65, t); c = mix(c, hexc("#24251F"), .55 * mould); h = h * (1 - gone) + .0022 * (1 - gone) + .005 * lip ** 2 + .0006 * fb(30, 30, 87) * gone + .0008 * fb(5, 9, 89) * (1 - gone); ro = np.clip(.82 - .22 * sick, 0, 1)
    write("museum_paint" + ("_ruined" if ruin else ""), c, h, ro)


def parquet(ruin):
    """Oak squares of half a metre, four staves each, laid against each other: large enough to be read from the height of the game's camera."""
    n = 4; k = 4; i, j = (x * n).astype(int), (y * n).astype(int); fx, fy = x * n - i, y * n - j; lie = (i + j) % 2 == 0; a, l = np.where(lie, fy, fx), np.where(lie, fx, fy); q = np.minimum((a * k).astype(int), k - 1); fa = a * k - q
    r = np.random.default_rng(201); num = r.random((n, n, k, 4)); own = num[j, i, q]; e = np.minimum(np.minimum(fa, 1 - fa) / k, np.minimum(l, 1 - l)) * (2 / n)  # metres to the edge of the stave
    u, v = l / n * .5 + own[..., 0], a / n + own[..., 1]; bend = .012 * (fb(3, 6, 203, 4, u, v) - .5); grain = fb(5, 90, 205, 3, u, v + bend); ring = .5 + .5 * np.sin(2 * np.pi * (v + bend * 3) * 46); pore = st(.66, .84, fb(26, 256, 207, 2, u, v))
    c = mix(hexc("#5F4A35") * np.ones((S, S, 1)), hexc("#7A6046"), .55 * own[..., 2] + .20 * grain); c = c * (.92 + .10 * lie + .10 * (grain - .5) + .05 * (ring - .5) - .16 * pore)[..., None]; joint = st(.0042, .0014, e); edge = st(.012, .003, e); wear = fb(2, 2, 209, 4)
    h = -.0016 * joint - .0004 * edge + .00012 * grain - .00010 * pore + .0004 * own[..., 3]; ro = .30 + .14 * wear + .10 * pore + .4 * joint; c = mix(c, hexc("#2C231B"), np.clip(.88 * joint + .16 * edge, 0, 1))
    if ruin:
        lum = c.mean(2, keepdims=True); c = mix(c, lum * np.array([1.04, .98, .88]), .60) * .80; damp = fb(2, 2, 211, 6); c = c * (1 - .16 * st(.45, .7, damp))[..., None]; lift = num[j, i, q, 3]; dull = st(.35, .8, fb(6, 6, 213, 5)); c = mix(c, hexc("#5A5346"), .22 * dull)
        gone = np.zeros((n, n, k)); gone = gone[j, i, q] * st(.0005, .002, e); c = mix(c, hexc("#25201B") * (.8 + .4 * fb(40, 40, 215, 3))[..., None], .94 * gone); split = st(.012, .0, np.abs(fa - .5 - .12 * (fb(4, 4, 217) - .5))) * (own[..., 1] > .78); c = mix(c, hexc("#25201B"), .7 * split)
        h = h + .0022 * (lift - .5) - .008 * gone - .001 * split + .0003 * dull; ro = np.clip(ro + .28 - .25 * st(.5, .7, damp), .25, .95)
    write("museum_parquet" + ("_ruined" if ruin else ""), c, h, ro)


WOOL = [hexc(h) for h in ("#5A2220", "#26292F", "#A08C66", "#6E4A2C", "#3F4A40")]  # madder, ink, bone, tobacco, moss


def knots(idx, seed, ruin, name):
    """Colour numbers on a grid of knots -> wool: every row dyed a little differently, pile that leans, worn where people walked."""
    n = idx.shape[0]; i, j = (x * n).astype(int), (y * n).astype(int); r = np.random.default_rng(seed); c = np.array(WOOL)[idx[j, i]]; abrash = np.repeat(np.repeat(r.random((n // 8, 1)), 8, 0), n, 1)[j, i]; one = r.random((n, n))[j, i]; fx, fy = x * n - i - .5, y * n - j - .5; pile = np.exp(-(fx * fx + fy * fy) * 3.2); wear = fb(3, 3, seed + 1, 5)
    c = c * (.84 + .16 * abrash + .22 * (one - .5) + .10 * pile)[..., None]; c = mix(c, hexc("#6E5F49"), .32 * st(.5, .85, wear)); h = .0022 * pile + .001 * one + .003 * fb(9, 9, seed + 2); ro = np.full((S, S), .93)
    if ruin: t = fb(10, 10, seed + 3, 5); wet = st(.45, .72, t); c = mix(c, c.mean(2, keepdims=True) * np.array([1.05, .98, .86]), .42); c = c * (.80 - .16 * wet)[..., None]; c = mix(c, hexc("#4D4536"), .40 * st(.45, .85, fb(12, 12, seed + 4, 5))); bald = st(.70, .82, fb(16, 16, seed + 5, 4)); c = mix(c, hexc("#6B5D45") * (.7 + .4 * pile)[..., None], .60 * bald); h = h * (1 - .8 * bald); ro = np.clip(.95 - .35 * wet, 0, 1)
    write(name + ("_ruined" if ruin else ""), c, h, ro)


def carpet(ruin):
    n = 256; J, I = np.mgrid[0:n, 0:n]; r8 = lambda k: (I % k - k / 2 + .5, J % k - k / 2 + .5)
    # field: madder ground, eight-lobed guls half a drop apart, small stars between, a thin lattice
    f = np.zeros((n, n), int)
    for ox, oy, big in ((0, 0, 1), (32, 32, 1), (32, 0, 0), (0, 32, 0)):
        a, b = (I - ox + 32) % 64 - 31.5, (J - oy + 32) % 64 - 31.5; A, B = np.abs(a), np.abs(b); o = np.maximum(np.maximum(A, B), (A + B) * .70)
        if big: f[o < 19] = 1; f[o < 17] = 2; f[o < 16] = 3; f[(o < 14)] = 1; f[(o < 12) & ((A < 2) | (B < 2) | (np.abs(A - B) < 1.6))] = 2; f[o < 5] = 0; f[o < 2.5] = 2; f[(A + B > 21) & (A + B < 24) & (o < 19) & (np.abs(A - B) < 9)] = 2
        else: f[(A + B < 9)] = 1; f[(A + B < 7) & ((A < 1.6) | (B < 1.6))] = 2; f[A + B < 2.5] = 0
    p = np.abs((I + J) % 64 - 31.5) , np.abs((I - J) % 64 - 31.5); lat = ((np.minimum(*p) < 1.0) & (f == 0)); f[lat & ((I // 2 + J // 2) % 2 == 0)] = 4
    knots(f, 111, ruin, "carpet_field")
    # border: rosettes in squares of 25 cm, the same whichever way the band runs
    a, b = r8(32); A, B = np.abs(a), np.abs(b); R = np.hypot(a, b); t = np.arctan2(b, a); g = np.full((n, n), 1); g[(np.maximum(A, B) > 14.6)] = 2; g[(np.maximum(A, B) > 13.2) & (np.maximum(A, B) < 14.6)] = 0; g[(A > 8.5) & (B > 8.5) & (np.abs(A - B) < 2.6) & (np.maximum(A, B) < 13)] = 4; g[R < 8.6 + 2.0 * np.cos(4 * t)] = 0; g[R < 6.2 + 1.4 * np.cos(4 * t)] = 2; g[R < 4.2] = 3; g[R < 2.0] = 1
    knots(g, 121, ruin, "carpet_border")


def velvet():
    n = fb(5, 5, 131, 6); fine = fb(170, 170, 133, 2); c = hexc("#54211E") * (.72 + .50 * n)[..., None]; c = mix(c, hexc("#80503F"), .45 * st(.58, .80, fb(8, 5, 135, 5))); c = mix(c, hexc("#3A2A20"), .5 * st(.60, .75, fb(4, 4, 137, 5))); write("velvet_red", c * (.92 + .14 * fine)[..., None], .0003 * fine + .0015 * n, .92)


ALL = {"marble": lambda: (marble(0), marble(1)), "paper": lambda: (paper(0), paper(1)), "parquet": lambda: (parquet(0), parquet(1)), "carpet": lambda: (carpet(0), carpet(1)), "velvet": velvet}
if __name__ == "__main__":
    for k in sys.argv[1:] or ALL: ALL[k]()
