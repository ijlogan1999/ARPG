"""SET_OUT=FOLDER python -I shed_textures.py SCANS   -> SET_OUT/Textures/T_Stage_{Grey,Paint,Tar,Shingle,TarPaper,Pane,Sign,Heap}_{BaseColor,MaskMap,Normal}.png, T_Stage_{Marks,Net}_BaseColor.png

Surfaces of the sheds beyond the yard. SCANS holds the Poly Haven scans wood_planks_grey and wood_peeling_paint_weathered (2K, folders as set_textures.py wants them).
Grey, Paint, Tar: 4 x 4 m, 16 boards one above the other, grain along u, each without joints and different from the rest; set.py lays every board of a wall on
one of them (ROW, FOOT, FACE below), moved along by whole NAILs, so that nails stand in lines and nothing repeats. Shingle 8 x 8 m, TarPaper 4 x 4 m.
Pane: 4 x 4 single panes. Marks: colour and cover of paint and dirt on the boards, top half the company name, below eight runs and bills, last quarter the stencils of the fish
boxes. Net: colour and cover, 1 x 1 m. Sign: the enamel sign over the arch, 2.3 x .74 m. Heap: a net thrown on a heap, 1 x 1 m.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from set_textures import lin, srgb, hx, grey, file, blur, OUT
N = 2048; ROW, FOOT, FACE, NAIL = 128, 104, 92, 205     # pixels: one row, its lower edge, the visible height of a board, a nail every 40 cm
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)


def field(lx, ly, seed, fall=1.5, n=N):
    """Noise that tiles, mean 0, deviation 1. lx, ly: size of its biggest lumps in pixels."""
    fx, fy = np.fft.fftfreq(n) * lx, np.fft.fftfreq(n) * ly; a = (1 + fx[None] ** 2 + fy[:, None] ** 2) ** -fall; f = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(n, n))) * a).real; return ((f - f.mean()) / f.std()).astype(np.float32)


def save(name, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, "T_Stage_%s.png" % name), compress_level=6)


FLOOR = dict(Grey=.0262, Paint=.0329, Tar=.0167, Shingle=.0357, TarPaper=.0191)      # so light that the darkest tint of look_set.py leaves nothing darker than #1C1C1C


def write(name, c, h, smooth, ao, size, metal=0.0):
    """c linear, h in metres, size of the tile in metres, or its width and height."""
    px, py = np.broadcast_to(size, 2) / h.shape[::-1]; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * py); v = np.stack([-gx, gy, np.ones_like(h)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True)
    c = np.clip(c, .0025, .62); c = c * np.maximum(1, FLOOR.get(name, 0) / (c @ np.float32([.2126, .7152, .0722])))[..., None]; save(name + "_BaseColor", srgb(c)); save(name + "_Normal", v * .5 + .5); save(name + "_MaskMap", np.stack([np.broadcast_to(np.float32(metal), h.shape), np.clip(ao, 0, 1), np.full_like(h, .5), np.clip(smooth, 0, 1)], -1))
    print("%-9s mean %s smooth %.2f" % (name, np.round(srgb(c.reshape(-1, 3).mean(0)) * 255).astype(int).tolist(), float(np.mean(smooth))), flush=True)


def lay(src, seg, over, starts, reach, seed):
    """16 rows of one board each out of pieces of src (grain along x): seg long, faded into each other over 'over' pixels."""
    r = np.random.default_rng(seed); k = int(round(N / (seg - over))); out = np.zeros((N, N, src.shape[2]), np.float32)
    for row in range(16):
        acc = np.zeros((ROW, N, src.shape[2]), np.float32); W = np.zeros(N, np.float32)
        for j in range(k):
            y, x = int(r.choice(starts)) + int(r.integers(-6, 7)), int(r.integers(reach[0], reach[1] + 1)); q = src[np.arange(y, y + ROW) % src.shape[0]][:, np.arange(x, x + seg) % src.shape[1]]
            if r.random() < .5: q = q[:, ::-1]
            if r.random() < .5: q = q[::-1]
            w = np.clip(np.minimum(np.arange(seg) + .5, seg - np.arange(seg) - .5) / over, 0, 1).astype(np.float32); i = (int(j * N / k) + np.arange(seg)) % N; acc[:, i] += q * w[None, :, None]; W[i] += w
        out[row * ROW:(row + 1) * ROW] = acc / np.maximum(W, 1e-4)[None, :, None]
    return out


def boards(scans):
    """The three states of the clapboards."""
    d = os.path.join(scans, "wood_planks_grey"); fit = lambda im, n: np.asarray(im.resize((n, n), Image.LANCZOS), np.float32); n = 768        # 1.5 m at 512 pixels per metre
    c = lin(fit(Image.open(file(d, "diff")).convert("RGB"), n) / 255); h = np.asarray(Image.fromarray(grey(file(d, "disp"))).resize((n, n), Image.LANCZOS)); h = h - blur(h, 14); h /= np.abs(h).std() * 3; l = c.mean(-1); c *= ((l.mean() / np.maximum(blur(l, 60), 1e-3)) ** .7)[..., None]
    src = np.concatenate([c, h[..., None]], -1).transpose(1, 0, 2); wood = lay(src, 600, 90, [int(k * n / 5 + 13) for k in range(5)], (170, 220), 3); W, H = wood[..., :3], wood[..., 3]; W = W / W.reshape(-1, 3).mean(0); W = W.mean(-1, keepdims=True) * .6 + W * .4   # the scan has mauve and blue planks
    d = os.path.join(scans, "wood_peeling_paint_weathered"); m = 410; q = fit(Image.open(file(d, "diff")).convert("RGB"), m) / 255; q = (q[..., 0] - q[..., 2]) / (q.sum(-1) + .05); q = step(np.percentile(q, 30), np.percentile(q, 92), q)[..., None]; peel = lay(q, 390, 70, list(range(0, 280, 7)), (0, 400), 5)[..., 0]
    y = (np.arange(N) % ROW).astype(np.float32)[:, None] * np.ones((1, N), np.float32); x = np.arange(N)[None] * np.ones((N, 1)); up = (FOOT - y) / FACE            # 0 at the lower edge of the board, 1 at the upper
    r = np.random.default_rng(8); row = lambda lo, hi, k=1: np.repeat(r.uniform(lo, hi, (16, k)), ROW, 0).astype(np.float32); big, mid, fine = field(420, 90, 11), field(150, 26, 12), field(60, 3.2, 13, 1.1); tone = row(.84, 1.16)
    under = 1 - .42 * step(.80, 1.0, up) * (up < 1.04); drip = step(.4, 2.2, field(5, 260, 14, 1.2)) * step(1.05, .2, up)                                              # shade below the board above, runs
    # nails: a dark head near the lower edge, its rust runs over the edge and on down the next board
    u = (x - NAIL / 2) % NAIL - 0; u = np.minimum(u, NAIL - u); no = ((x - 0) // NAIL).astype(int) % 10; live = r.random((16, 11)); nr = np.repeat(np.arange(16), ROW)[:, None]; bleed = np.where(live[nr, no] > .45, live[nr, no], 0).astype(np.float32); above = np.where(live[(nr - 1) % 16, no] > .45, live[(nr - 1) % 16, no], 0).astype(np.float32)
    head = np.exp(-((u ** 2 + (y - (FOOT - 13)) ** 2) / 5.5)); wob = u + 1.2 * field(9, 40, 15); run = np.exp(-(wob / 2.6) ** 2) * (bleed * step(FOOT - 14, FOOT - 8, y) + above * step(.15, 1.05, up) * .9); rust = np.clip(run, 0, 1)
    crack = step(1.75, 2.5, field(170, 2.2, 16, 1.0)) * step(-.4, .8, field(300, 40, 17)); rustc = hx("#4a3020")
    # bare: silver where the sun was, brown in the grain, green-black at the wet lower edge
    c0 = W ** 1.15 * hx("#5a5852") * tone[:, :1, None]; c0 = mix(c0, W * hx("#4a4034"), step(.2, 1.6, big) * .6); c0 = c0 * (1 - .55 * crack)[..., None]; c0 = mix(c0, hx("#2d2c26") * W, step(.28, -.02, up + .10 * mid) * .55); c0 = mix(c0, rustc, rust * .55) * under[..., None] * (1 - .6 * head[..., None]); hb = .00045 * H - .0011 * crack - .0006 * head
    write("Grey", c0, hb, .30 + .10 * step(-1, 1, mid) - .10 * crack + .10 * drip, under * (1 - .5 * crack), 4.0)
    # bone white, coming off along the grain, most of all at the lower edge and round the nails
    p = .56 * peel + .30 * step(-1.6, 1.6, fine) + .14 * step(-1.6, 1.6, mid); lost = p + .17 * big + row(-.12, .16) + .22 * step(.30, 0, up) + .30 * np.exp(-(u / 9) ** 2) * step(.45, .05, up); bare = step(.545, .60, lost); edge = np.clip(blur(bare, 1.6) - bare, 0, 1) * 1.6
    paint = hx("#7d7769") * (1 + .10 * field(700, 200, 18) + .05 * fine)[..., None] * (1 + .5 * (tone - 1))[:, :1, None]; dirt = np.clip(.42 * step(.2, 1.9, field(16, 220, 19, 1.1)) + .45 * step(.5, 1.0, up) + .35 * step(.2, 0, up), 0, .8); paint = mix(paint, hx("#4f493e"), dirt); paint = mix(paint, rustc, rust * .7)
    c1 = mix(paint, W ** 1.1 * hx("#5a554c") * tone[:, :1, None], bare); c1 = c1 * (1 - .55 * edge)[..., None] * under[..., None] * (1 - .6 * head[..., None]) * (1 - .4 * crack)[..., None]
    write("Paint", c1, .0004 * H * bare + .00045 * (1 - bare) + .00006 * fine - .0008 * crack - .0006 * head, .30 + .16 * (1 - bare) - .10 * dirt, under * (1 - .4 * edge), 4.0)
    # tar: brown-black, thick runs, worn to the wood on the ridges
    worn = step(.70, .92, .46 * peel + .40 * step(-1.6, 1.6, fine) + .15 * big + row(-.10, .20) + .16 * step(.12, 0, up)); thick = step(.3, 1.7, field(8, 150, 20, 1.2)) * (1 - worn); c2 = mix(hx("#302e29") * (1 + .16 * mid + .08 * big)[..., None], hx("#3d3932"), step(.2, 1.8, field(600, 260, 21)) * .8); c2 = mix(c2, W * hx("#4a443c"), worn * .85); c2 = mix(c2, hx("#282520"), thick * .6); c2 = mix(c2, rustc, rust * .45) * (.62 + .38 * under)[..., None]
    write("Tar", np.maximum(c2, .0135), .00035 * H * (.45 + .55 * worn) + .0005 * thick - .0007 * crack - .0004 * head, .36 + .16 * thick - .14 * worn + .05 * mid, under * (1 - .3 * crack), 4.0)


def shingle():
    """Cedar shingles, 64 courses of 12.5 cm, from 8 to 20 cm wide."""
    r = np.random.default_rng(31); k = 32; c = np.zeros((N, N, 3), np.float32); h = np.zeros((N, N), np.float32); ao = np.ones((N, N), np.float32); grain = field(2.0, 70, 32, 1.0); soft = field(300, 300, 33); y = np.arange(k, dtype=np.float32)[:, None]
    for q in range(N // k):
        x = int(r.integers(0, 40)); first = x; T = np.zeros((k, N), np.float32); G = np.zeros((k, N), np.float32); E = np.zeros(N, np.float32); D = np.zeros(N, np.float32); Hue = np.zeros(N, np.float32)
        while x < N + first - 8:
            w = min(int(r.integers(20, 52)), N + first - x); w = w if N + first - x - w > 16 else N + first - x; i = np.arange(x, x + w) % N; gone = r.random() < .012; T[:, i] = r.normal(1, .13) if not gone else .45; E[i] = r.integers(0, 3) + (3 if r.random() < .06 else 0); D[i] = -.006 if gone else r.normal(0, .0012); Hue[i] = r.normal(0, 1); G[:, i[0]] = G[:, i[-1]] = 1; x += w
        edge = k - 2 - E[None]; low = step(-1.2, 1.2, y - edge); s = slice(q * k, (q + 1) * k); c[s] = (T * (1 - .55 * G) * (1 - .72 * low) * (1 - .30 * step(5, 0, y)))[..., None] * (1 + np.stack([.035 * Hue, 0 * Hue, -.045 * Hue], -1)[None]); h[s] = (.009 * y / k + D[None]) * (1 - low) - .004 * G; ao[s] = (1 - .7 * G) * (1 - .75 * low) * (1 - .45 * step(6, 0, y))
    c *= (1 + .11 * grain + .09 * soft)[..., None]; c = c * hx("#5d5a53"); moss = step(.5, 1.6, field(120, 60, 34) + .4 * field(9, 9, 35)) * .55; c = mix(c, hx("#3f4034") * (.8 + .2 * ao)[..., None], moss); write("Shingle", c, h + .0006 * grain + .002 * moss * (1 + .3 * field(4, 4, 36)), .30 + .06 * soft - .10 * moss, ao, 8.0)


def paper():
    """Tarred felt in rolls one metre wide, lapped and tarred at the laps."""
    n = 1024; g = field(2.2, 2.2, 41, 1.0, n); big = field(260, 200, 42, 1.5, n); wr = field(26, 190, 43, 1.7, n); run = field(5, 260, 44, 1.2, n); y = (np.arange(n) % 256).astype(np.float32)[:, None] * np.ones((1, n)); lap = y + 2.2 * field(60, 60, 45, 1.5, n); tar = step(22, 14, np.abs(lap - 214) + 5 * field(24, 24, 46, 1.3, n)); under = np.exp(-np.clip(y - 224, 0, 99) / 7) * (y >= 224)
    c = hx("#3c3a35") * (1 + .09 * g + .15 * big)[..., None]; c = mix(c, hx("#4f4b43"), step(.4, 1.9, big + .5 * wr) * .45); c = mix(c, hx("#2a2927"), step(.4, 2.0, run) * .5); c = mix(c, hx("#2a2824"), tar * .6) * (1 - .35 * under)[..., None]; bump = step(.5, 1.9, wr); write("TarPaper", np.maximum(c, .0135), .00035 * g + .004 * bump + .0035 * (y < 224) + .0015 * tar, .26 + .26 * tar + .10 * step(.5, 2, run) + .04 * big, 1 - .5 * under, 4.0)


def pane():
    """Sixteen old panes: black, wavy, dirty from the edge in; three cracked, one pasted over with newspaper, two limed."""
    n, k = 1024, 256; r = np.random.default_rng(51); y, x = np.mgrid[0:n, 0:n].astype(np.float32); u, v = (x % k) / k, (y % k) / k; cell = (y // k * 4 + x // k).astype(int); a, b, s = field(90, 90, 52, 1.5, n), field(14, 14, 53, 1.2, n), field(5, 200, 54, 1.2, n); rim = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); heavy = r.uniform(.4, 1.0, 16); heavy[[5, 11]] = 1.5
    dirt = np.clip(step(.24, .0, rim + .05 * a + .03 * b) * .55 + step(.55, 1, v + .06 * a) * .35 + step(.6, 2.2, s) * .35, 0, 1) * heavy[cell]; dirt = np.clip(dirt, 0, .92); c = mix(np.broadcast_to(hx("#0b0c0d"), (n, n, 3)), hx("#4a483f"), dirt * .62); sm = .94 - .55 * dirt; im = Image.new("L", (n, n)); d = ImageDraw.Draw(im)
    for i in (2, 7, 13):
        ox, oy = i % 4 * k, i // 4 * k; p = np.array([ox + r.uniform(60, 200), oy + r.uniform(60, 200)])
        for q in np.linspace(0, 2 * np.pi, 7)[:-1] + r.uniform(-.4, .4, 6):
            o = p.copy(); t = q
            for _ in range(12):
                z = o + 26 * np.array([np.cos(t), np.sin(t)]); w = np.clip(z, [ox + 1, oy + 1], [ox + k - 2, oy + k - 2]); d.line([*o, *w], fill=255, width=2); o = z; t += r.normal(0, .16)
                if (w != z).any(): break
    line = np.asarray(im, np.float32) / 255; c = mix(c, hx("#6d6a60"), line * .5); news = (cell == 8) * (v > .12 + .05 * a); text = ((v * 40 % 1) > .55) * (b > -.6) * ((u * 3 % 1) > .06); c = mix(c, mix(np.broadcast_to(hx("#514c3f"), (n, n, 3)) * (1 + .08 * a[..., None]), hx("#3c382f"), text * .6), news * .85); write("Pane", c, .00042 * a + .00003 * b - .0005 * line, np.where(news, .30, sm), np.ones((n, n), np.float32), 1.2)


LETTERS = dict(C=(.78, [[(1, .24), (1, .16), (.8, 0), (.2, 0), (0, .16), (0, .84), (.2, 1), (.8, 1), (1, .84), (1, .76)]]), O=(.80, [[(.2, 0), (.8, 0), (1, .16), (1, .84), (.8, 1), (.2, 1), (0, .84), (0, .16), (.2, 0), (.5, 0)]]), F=(.70, [[(1, 0), (0, 0), (0, 1)], [(0, .48), (.8, .48)]]), I=(0, [[(0, 0), (0, 1)]]), N=(.82, [[(0, 1), (0, 0), (1, 1), (1, 0)]]),
    S=(.76, [[(1, .22), (1, .16), (.8, 0), (.2, 0), (0, .16), (0, .34), (.2, .47), (.8, .53), (1, .66), (1, .84), (.8, 1), (.2, 1), (0, .84), (0, .78)]]), H=(.80, [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]]), A=(.80, [[(0, 1), (0, .2), (.22, 0), (.78, 0), (1, .2), (1, 1)], [(0, .6), (1, .6)]]), L=(.68, [[(0, 0), (0, 1), (1, 1)]]), T=(.74, [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]]), E=(.70, [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .48), (.8, .48)]]))
LETTERS["&"] = (.86, [[(1, 1), (.16, .30), (.16, .13), (.32, 0), (.58, 0), (.72, .13), (.72, .28), (.04, .66), (.04, .87), (.22, 1), (.62, 1), (1, .62)]])


def words(d, s, x0, x1, y, h, w, cut=0):
    """Block letters of a sign painter, spread from x0 to x1, h high, stroke w. cut: the bridges of a stencil."""
    wide = [LETTERS[c][0] * .6 * h if c != " " else .12 * h for c in s]; gap = (x1 - x0 - w - sum(wide)) / (len(s) - 1); x = x0 + w / 2
    for c, b in zip(s, wide):
        for line in ([] if c == " " else LETTERS[c][1]): q = [(x + p * b, y + w / 2 + t * (h - w)) for p, t in line]; d.line(q, fill=255, width=int(w), joint="curve"); [d.rectangle([a - w / 2, e - w / 2, a + w / 2, e + w / 2], fill=255) for a, e in (q[0], q[-1])] if c not in "&N" else None
        if cut and c in "COSA&": d.rectangle([x + b / 2 - cut / 2, y - 2, x + b / 2 + cut / 2, y + h + 2], fill=0)
        x += b + gap


def marks():
    """Top half: the name on the wall, 10 x 2.5 m. Below: 0..3 rust, 4, 5 damp, 6 a torn bill, 7 a wide rust curtain, each 256 x 512."""
    n, m = 2048, 512; im = Image.new("L", (n * 2, n * 2)); d = ImageDraw.Draw(im); words(d, "COFFIN & SONS", 60, 4036, 60, 440, 80); words(d, "SALT FISH", 230, 1700, 720, 210, 40); words(d, "ICE", 2650, 3270, 720, 210, 40); L = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255; x = np.arange(n)[None] / n; y = np.arange(n)[:, None] / n
    # the paint goes with the grain; a third of it is gone, most where the gutter leaked
    age = .30 * field(120, 9, 61) + .34 * field(44, 3, 62, 1.1) + .52 * field(520, 300, 63) + .9 * np.exp(-((x - .80) / .10) ** 2) + .5 * np.exp(-((x - .27) / .05) ** 2) - .12; keep = step(.62, .30, age); C = np.zeros((n, n, 4), np.float32); C[..., :3] = hx("#2b2622") * (1 + .12 * field(200, 60, 64))[..., None]; C[..., 3] = np.where(y < .5, L * keep * .86, 0)
    r = np.random.default_rng(65); X, Y = np.arange(256)[None] / 256, np.arange(512)[:, None] / 512; e = np.minimum(X, 1 - X); f1, f2, f3 = (field(a, b, q, 1.2)[:512, :2048] for a, b, q in ((7, 420, 66), (30, 300, 67), (3, 90, 68)))
    for i in range(8):
        s = slice(i * 256, (i + 1) * 256); a, b, g = f1[:, s], f2[:, s], f3[:, s]; col = hx(("#4b3222", "#523722", "#432c20", "#4b3222", "#211f1c", "#232320", "#625b4b", "#47301f")[i])
        if i == 6:
            X2, Y2 = X + .012 * b, Y + .010 * a; cover = step(.08, .10, X2) * step(.92, .90, X2) * step(.05, .06, Y2) * step(.93, .92, Y2 + .22 * step(.4, .95, X) * (.6 + .2 * b)); ink = ((Y * 26 % 1) > .5) * (g > -.7) * (X > .18) * (X < .82) * (Y > .30) + (np.abs(Y - .18) < .045) * (np.abs(X - .5) < .28) * ((X * 9 % 1) > .22); c = mix(np.broadcast_to(col, (512, 256, 3)) * (1 + .10 * b[..., None]), hx("#3a352c"), np.clip(ink, 0, 1).astype(np.float32) * .7); A = cover * .95
        else:
            wide = {4: .34, 5: .42, 7: .46}.get(i, .10 + .05 * (i % 3)); mid = np.exp(-(np.abs(X - .5) / wide) ** (2 if i < 4 else 6)); long = np.clip(1 - Y / (.65 + .30 * step(-1, 1.5, b)), 0, 1); A = mid * long ** (.8 if i < 4 else .55) * step(-.9 if i < 4 else -.2, 1.5, a + .35 * g) * (.85 if i in (4, 5) else .92) * step(0, .03, e) * step(0, .015, Y); c = np.broadcast_to(col, (512, 256, 3)) * (1 + .14 * g[..., None])
        C[1024:1536, s, :3], C[1024:1536, s, 3] = c, A
    C = C[:1536]; out = np.concatenate([srgb(np.maximum(C[..., :3], .0025)), C[..., 3:]], -1); full = np.zeros((n, n, 4), np.float32); full[:1536] = out; full[1536:, :, :3] = srgb(hx("#847c69") * (1 + .10 * field(200, 12, 69)[:512, :, None]))
    # stencils: SALT over FISH for a lid, .56 x .36 m, and the firm for the side, .66 x .10 m
    im = Image.new("L", (n * 2, 1024)); d = ImageDraw.Draw(im); words(d, "SALT", 40, 1520, 30, 440, 100, 44); words(d, "FISH", 60, 1500, 550, 440, 100, 44); words(d, "COFFIN & SONS", 1660, 4040, 60, 230, 44, 20); w = np.asarray(im.resize((n, 512), Image.LANCZOS), np.float32) / 255; full[1536:, :, 3] = w * step(.80, .15, .42 * field(150, 7, 74)[:512] + .42 * field(260, 160, 75)[:512]) * .84; save("Marks_BaseColor", full)
    n = 1024; k = 24; y, x = np.mgrid[0:n, 0:n].astype(np.float32); x, y = x + 5 * field(120, 120, 71, 1.5, n), y + 5 * field(120, 120, 72, 1.5, n); a, b = ((x + y) / n * k) % 1, ((x - y) / n * k) % 1; t = .055; near = lambda q: np.minimum(q, 1 - q); twine = np.maximum(step(t + .03, t - .02, near(a)), step(t + .03, t - .02, near(b))); knot = step(.17, .11, np.hypot(near(a), near(b))); al = np.clip(np.maximum(twine, knot), 0, 1); c = hx("#3a342a") * (1 + .16 * field(6, 6, 73, 1.1, n) + .1 * knot)[..., None]; save("Net_BaseColor", np.concatenate([srgb(np.maximum(c, .0025)), al[..., None]], -1)); print("Net cover %.2f" % al.mean())


def yard():
    """Sign: slate enamel with bone letters, knocked off at rim, screws and where stones have hit it, rust round every wound and in runs below. Heap: four nets over each other."""
    w, h = 2.3, .74; nx, ny = 2048, 512; X, Y = np.meshgrid((np.arange(nx) + .5) / nx * w, (np.arange(ny) + .5) / ny * h); f = lambda a, b, q, e=1.3: field(a, b, q, e)[:ny]; im = Image.new("L", (nx * 2, ny * 4)); d = ImageDraw.Draw(im); m = nx * 2 / w     # drawn with square pixels
    words(d, "COFFIN & SONS", .14 * m, 2.16 * m, .115 * m, .238 * m, .042 * m); words(d, "SALT FISH & ICE", .40 * m, 1.90 * m, .475 * m, .140 * m, .028 * m); e = .042 * m; d.rectangle([e, e, w * m - e, h * m - e], outline=255, width=int(.011 * m)); L = np.asarray(im.crop((0, 0, nx * 2, int(h * m))).resize((nx, ny), Image.LANCZOS), np.float32) / 255
    r = np.random.default_rng(81); n1, n2, n3, n4 = f(90, 90, 82), f(26, 26, 83), f(8, 260, 84), f(300, 120, 85); hurt = np.full((ny, nx), -1.0, np.float32); run = np.zeros((ny, nx), np.float32)
    wounds = [(x, y, r.uniform(.028, .050)) for x in (.10, 1.15, 2.20) for y in (.085, .655)] + [(0, .74, .21), (2.3, .0, .15), (2.3, .74, .11), (.62, .0, .085), (1.72, .74, .12), (0, .20, .060), (1.35, .0, .045)] + [(.83, .40, .062), (1.62, .24, .050), (1.98, .47, .034), (.44, .55, .026)]
    for x, y, q in wounds: g = 1 - np.hypot(X - x, (Y - y) * 1.1) / (q * (1 + .28 * n1 + .16 * n2)).clip(.2 * q); hurt = np.maximum(hurt, g); below = Y - y; l = r.uniform(3.5, 7) * q + .05; run = np.maximum(run, np.exp(-((X - x + .004 * n1) / (q * .72)) ** 2) * step(-.2 * q, .3 * q, below) * np.clip(1 - below / l, 0, 1) ** .8 * step(-1.0, 1.1, n3))
    bare = step(.0, .05, hurt); halo = step(-.75, .02, hurt + .10 * n2) * (1 - bare); dirt = np.clip(.45 * step(.2, 2.0, n4) + .5 * step(.10, .0, np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))) + .22 * step(.0, 1.8, n3), 0, 1)
    c = mix(hx("#353f45") * (1 + .05 * n4)[..., None], hx("#b4aa92") * (1 + .04 * n1)[..., None], L); c = mix(c, hx("#4b463a"), dirt * .42); stain = np.clip(.85 * run + .60 * halo, 0, 1); c = mix(c, hx("#4d3f32"), stain * .82); rust = mix(hx("#352e29") * (1 + .10 * n2)[..., None], hx("#4b382a") * (1 + .12 * n1)[..., None], step(-.4, 1.2, n2 + .4 * n1)); c = mix(c, rust, bare)
    write("Sign", np.maximum(c, .0125), .0007 * (1 - bare) + .00012 * L * (1 - bare) + .00016 * n2 * bare + .0012 * f(420, 300, 86), np.clip(.80 - .30 * dirt - .34 * stain, 0, 1) * (1 - bare) + .22 * bare, 1 - .35 * halo * (1 - bare) * .5, (w, h))
    n = 1024; y, x = np.mgrid[0:n, 0:n].astype(np.float32); c = np.broadcast_to(hx("#25221d"), (n, n, 3)).copy(); hh = np.zeros((n, n), np.float32); ao = np.full((n, n), .30, np.float32); near = lambda q: np.minimum(q % 1, 1 - q % 1)
    for i, (k, tone) in enumerate((("#2f2b25", 19), ("#37322a", 22), ("#423c32", 17), ("#50493b", 20))):
        u = x + 24 * field(300, 300, 90 + i, 1.7, n) + 4 * field(60, 60, 95 + i, 1.4, n); v = y + 24 * field(300, 300, 100 + i, 1.7, n) + 4 * field(60, 60, 105 + i, 1.4, n); a, b = near((u + v) / n * tone), near((u - v) / n * tone); t = np.maximum(step(.100, .045, a), step(.100, .045, b)); t = np.maximum(t, step(.24, .15, np.hypot(a, b))) * step(-1.5, -.7, field(200, 200, 110 + i, 1.5, n)); c = mix(c, hx(k) * (1 + .10 * field(5, 5, 115 + i, 1.1, n))[..., None], t); ao = np.where(t > .4, .45 + .17 * i, ao * (1 - .10 * t)); hh = np.maximum(hh, t * (.0035 * (i + 1)))
    write("Heap", np.maximum(c, .0125), hh, .34 + .12 * field(120, 120, 120, 1.4, n).clip(-1, 1), ao, 1.0)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); want = sys.argv[2:] or ("boards", "shingle", "paper", "pane", "marks", "yard")
    for w in want: boards(sys.argv[1]) if w == "boards" else globals()[w]()
