"""blender -b --factory-startup -noaudio -P set.py   -> Assets/Art/HeroStage/Stage_{Ground,Walls,Things,Lamp,Far}.fbx

The wet corner behind the cannery. Everything is written in Unity's axes (x right, y up, z away, metres) and turned into Blender's at the end.
UV0 is in metres, so that every stone has one scale; vertex colour: R wet, G silt or damp, B unused.
"""
import bpy, bmesh, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import export_model as X
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "Assets", "Art", "HeroStage")); rng = np.random.default_rng(11)
Z = 5.2       # the cannery stands at z = 5.2 and looks towards -z
XW = 5.6      # the yard wall stands at x = 5.6 and looks towards -x
# middle x, z, half length, half width, turn in degrees
PUDDLES = ((-2.2, 2.1, 2.1, 1.1, 35), (-1.0, 1.1, 1.0, .5, -20), (2.2, -1.7, 1.5, .8, -30), (1.1, -2.5, 1.1, .45, 15), (-4.9, -2.6, 2.4, 1.2, 60), (-3.6, -3.9, 1.3, .7, 10), (3.4, 3.65, .85, .7, 40), (2.7, -6.0, 2.3, 1.2, 20), (4.2, -4.9, 1.2, .8, 70), (-8.4, 2.4, 2.1, 1.1, -15), (-1.3, -7.0, 2.4, 1.1, -35), (-11, -4, 2.6, 1.6, 25), (-6.2, 4.2, 1.5, .45, 3), (.6, 4.1, 1.1, .4, -4), (4.4, .1, .9, .5, 80))
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def noise(x, y, seed=0, octaves=3):
    """Soft value noise, about -1..1."""
    r = np.random.default_rng(seed); G = r.uniform(-1, 1, (64, 64)); s, a, tot = 0, 1.0, 0
    for _ in range(octaves): i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); q = lambda u, v: G[u % 64, v % 64]; s = s + a * ((q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g); tot += a; a *= .5; x, y = x * 2.03 + 7, y * 2.03 + 3
    return s / tot


class Piece:
    """Collects polygons of one object: corner points, UV per corner, material, colour per point."""
    def __init__(s, name): s.name, s.V, s.F, s.U, s.M, s.C, s.mats, s.smooth = name, [], [], [], [], [], [], []
    def mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, V, F, U, m, C=None, smooth=False):
        """V (n,3), F lists of numbers, U a list of (k,2) per face. Seen from outside the corners run against the clock when x, y, z are read as a right-handed frame."""
        n = len(s.V); V = np.asarray(V, float); s.V += V.tolist(); s.C += (np.zeros((len(V), 3)) if C is None else np.asarray(C, float)).tolist(); k = s.mat(m)
        for f, u in zip(F, U): s.F.append([n + int(i) for i in f]); s.U.append(np.asarray(u, float)); s.M.append(k); s.smooth.append(smooth)
    def grid(s, P, U, m, C=None, smooth=True, flip=False):
        """P (a,b,3), U (a,b,2)."""
        a, b = P.shape[:2]; q = np.arange(a * b).reshape(a, b); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); F = F[:, ::-1] if flip else F; W = U.reshape(-1, 2); s.add(P.reshape(-1, 3), F, W[F], m, None if C is None else C.reshape(-1, 3), smooth)
    def box(s, c, size, m, R=None, bevel=.004, along=None, C=None, shift=None, rough=0.0):
        """Block with chamfered edges. along: axis of the grain (0..2), laid along v. rough: moves the corners a little."""
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1); z = np.asarray(size, float)
        for v in b.verts: v.co = [v.co[k] * z[k] + (rng.normal(0, rough) if rough else 0) for k in range(3)]
        if bevel: bmesh.ops.bevel(b, geom=list(b.edges), offset=min(bevel, z.min() * .3), segments=1, affect="EDGES", profile=.5)
        b.normal_update(); V = np.array([v.co for v in b.verts]); F, U = [], []; o = rng.uniform(0, 3, 2) if shift is None else shift
        for f in b.faces:
            n = np.abs(np.array(f.normal)); k = int(n.argmax()); a = [i for i in range(3) if i != k]
            if along is not None and a[0] == along: a = a[::-1]
            elif along is None and a[0] == 1: a = a[::-1]   # on upright faces v goes up
            F.append([v.index for v in f.verts]); U.append(V[F[-1]][:, a] + o)
        b.free(); R = np.eye(3) if R is None else R; s.add(V @ R.T + np.asarray(c, float), F, U, m, None if C is None else np.tile(C, (len(V), 1)))
    def lathe(s, axis0, prof, m, n=24, way=(0, 1, 0), scale=1.0):
        """Turned body: prof = (r, h) from below upwards, h along way."""
        w = np.asarray(way, float) / np.linalg.norm(way); a = np.cross(w, [0, 0, 1.0] if abs(w[2]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(w, a); t = np.linspace(0, 2 * np.pi, n + 1); prof = np.asarray(prof, float); P = np.asarray(axis0, float) + prof[:, None, 1:2] * w + prof[:, None, 0:1] * (np.cos(t)[None, :, None] * a + np.sin(t)[None, :, None] * b); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); U = np.stack(np.meshgrid(ln, t * prof[:, 0].max(), indexing="ij"), -1)[..., ::-1] * scale; s.grid(P, U, m, flip=False)
    def tube(s, path, r, m, n=10):
        """Round bar along a path."""
        P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); a = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); t = np.linspace(0, 2 * np.pi, n + 1); rows = []; r = np.broadcast_to(r, len(P))
        for p, d, q in zip(P, T, r): a = a - d * (a @ d); a /= np.linalg.norm(a); b = np.cross(d, a); rows.append(p + q * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b))
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s.grid(np.array(rows), np.stack(np.meshgrid(ln, t * r.max(), indexing="ij"), -1)[..., ::-1], m)
    def object(s):
        V = np.array(s.V); me = bpy.data.meshes.new(s.name); me.from_pydata(np.stack([-V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], [f[::-1] for f in s.F])
        for m in s.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        u = me.uv_layers.new(name="UV0"); u.data.foreach_set("uv", np.concatenate([q[::-1] for q in s.U]).astype(np.float32).ravel()); me.polygons.foreach_set("material_index", np.array(s.M, np.int32)); me.polygons.foreach_set("use_smooth", np.array(s.smooth, bool)); c = me.color_attributes.new("Col", "BYTE_COLOR", "POINT"); c.data.foreach_set("color", np.concatenate([np.array(s.C), np.ones((len(V), 1))], 1).astype(np.float32).ravel()); me.update(); o = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(o); return o


def turn(axis, deg): a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array(dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[axis], float)


# ------------------------------------------------------------------------------------------------ ground
def dip(x, z):
    """0..1: how deep the ground lies here."""
    x, z = x + .30 * noise(x * .9, z * .9, 61) + .10 * noise(x * 3.1, z * 3.1, 62), z + .30 * noise(x * .9, z * .9, 63) + .10 * noise(x * 3.1, z * 3.1, 64); d = 0
    for a, b, l, w, g in PUDDLES: c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); u, v = (x - a) * c + (z - b) * s, (z - b) * c - (x - a) * s; d = np.maximum(d, np.exp(-((u / l) ** 2 + (v / w) ** 2) ** 1.3))
    d = np.maximum(d, .75 * np.exp(-((z - 4.55) / .22) ** 2) * (x < 3.2)); return step(.28, .80, d + .22 * noise(x * .8, z * .8, 5) + .12 * noise(x * 2.7, z * 2.7, 6))


def ground():
    p = Piece("Ground"); e = np.concatenate([np.arange(-26, -12, 1.0), np.arange(-12, 9, .25), np.arange(9, 24.1, 1.0)]); x, z = np.meshgrid(e, e, indexing="ij"); d = dip(x, z); y = -.015 - .046 * d + .006 * noise(x * .5, z * .5, 8); y -= np.maximum(0, np.hypot(x, z) - 14) * .01
    wall = np.minimum(np.abs(z - Z), np.abs(x - XW)); silt = np.clip(.42 * step(.9, .1, wall) + .62 * step(.1, .75, noise(x * .33, z * .33, 21) + .25 * noise(x * 1.7, z * 1.7, 4)) + .35 * d, 0, 1); C = np.stack([d, silt, np.zeros_like(d)], -1); p.grid(np.stack([x, y, z], -1), np.stack([x, z], -1), "Stage_Ground", C, flip=True); return p.object()


def puddles(n=2048, size=40.0):
    """Colour and cover of the water as one picture of the yard, size x size metres round the middle."""
    a = (np.arange(n) + .5) / n * size - size / 2; x, z = np.meshgrid(a, a); d = dip(x, z); r = noise(x * 2.1, z * 2.1, 12) + .5 * noise(x * 9, z * 9, 13); cover = np.clip(step(.02, .30, d + .07 * r) * (.48 + .22 * step(.3, 1, d)), 0, 1)
    scum = step(.35, .8, noise(x * 1.1, z * 1.1, 40) + .35 * r) * .5; c = np.array([.0095, .0090, .0078]) * (1 - scum[..., None]) + np.array([.024, .023, .018]) * scum[..., None]; im = bpy.data.images.new("puddles", n, n, alpha=True); im.alpha_mode = "CHANNEL_PACKED"; s = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    im.pixels.foreach_set(np.concatenate([s, cover[..., None]], -1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, "Textures", "T_Stage_Puddle_BaseColor.png"); im.file_format = "PNG"; im.save()


def sky(n=1024):
    """The night sky as a wide picture (middle = Unity +Z, up is up), in nits: slate clouds, broken high up where the puddles of the game's camera see them."""
    el, az = np.meshgrid((np.arange(n) + .5) / n * np.pi - np.pi / 2, (np.arange(2 * n) + .5) / n * np.pi - np.pi, indexing="ij"); up = np.sin(el); d = np.stack([np.cos(el) * np.sin(az), up, np.cos(el) * np.cos(az)], -1); k = 1 / (np.maximum(up, 0) + .16); x, z = d[..., 0] * k, d[..., 2] * k
    x, z = x + .22 * noise(x * 1.7 + 9, z * 1.7, 71, 4), z + .22 * noise(x * 1.7, z * 1.7 + 4, 72, 4); big = noise(x * 1.15 + 3, z * 1.15 + 8, 73, 6); small = noise(x * 4.2, z * 4.2, 74, 5); m = np.array([math.cos(.92) * math.sin(1.0), math.sin(.92), math.cos(.92) * math.cos(1.0)]); near = np.exp(-(np.degrees(np.arccos(np.clip(d @ m, -1, 1))) / 38) ** 2)
    hole = step(.02, .42, big + .30 * small + .10 * near); body = 1.35 + .75 * step(-.7, .5, big + .5 * small); L = body + hole * (1.1 + 9.5 * near); haze = np.exp(-np.maximum(up, 0) / .10); L = L * (1 - haze) + 1.75 * haze; L = np.where(up < 0, .62 + (1.75 - .62) * np.exp(up / .05), L)
    thin = (hole * near)[..., None]; c = np.array([.93, .97, 1.01]) * (1 - thin) + np.array([.97, .99, 1.0]) * thin; im = bpy.data.images.new("sky", 2 * n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(np.concatenate([c * L[..., None], np.ones_like(L)[..., None]], -1).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, "Textures", "T_Stage_Sky.exr"); r = bpy.context.scene.render.image_settings; r.file_format = "OPEN_EXR"; r.color_mode = "RGB"; r.color_depth = "16"; r.exr_codec = "ZIP"; bpy.context.scene.view_settings.view_transform = "Raw"; im.save_render(im.filepath_raw); w = np.cos(el) * (up > 0); print("SKY mean of the upper half %.2f nits, brightest %.1f" % ((L * w).sum() / w.sum(), L.max()), flush=True)


# ------------------------------------------------------------------------------------------------ walls
def damp(a, h, seed):
    """Vertex colour of a wall: R wet from below and in runs from above, G lime or soot patches."""
    low = step(1.35, .15, h + .45 * noise(a * .7, h * .5, seed)); runs = step(.25, .8, noise(a * 1.9, h * .10, seed + 1)) * step(.5, 6, h) * .85; return np.stack([np.clip(low + runs, 0, 1), step(.35, .8, noise(a * .35, h * .35, seed + 2)), np.zeros_like(h)], -1)


def wall(p, xs, H, holes, m, to3, seed, rows=.5, flip=False):
    """Upright face with openings. xs: places along the wall; holes: list of (x0, x1, low(x), high(x)); to3(a, h) -> points."""
    def strip(a0, a1, lo, hi):
        n = max(2, int(round((max(hi(a0) - lo(a0), hi(a1) - lo(a1))) / rows)) + 1); t = np.linspace(0, 1, n); A = np.stack([np.full(n, a0), np.full(n, a1)]); Hh = np.stack([lo(a0) + (hi(a0) - lo(a0)) * t, lo(a1) + (hi(a1) - lo(a1)) * t]); p.grid(to3(A, Hh), np.stack([A, Hh], -1), m, damp(A, Hh, seed), flip=flip)
    for a0, a1 in zip(xs[:-1], xs[1:]):
        c = (a0 + a1) / 2; h = next((q for q in holes if q[0] < c < q[1]), None)
        if h is None: strip(a0, a1, lambda a: 0, lambda a: H); continue
        if h[2](c) > .01: strip(a0, a1, lambda a: 0, h[2])
        strip(a0, a1, h[3], lambda a: H)


def walls():
    p = Piece("Walls"); H = 8.6; ax, aw, spring = -3.3, 1.35, 2.05; arc = lambda a: spring + math.sqrt(max(0, aw * aw - (a - ax) ** 2)) * .92; wins = [(-8.2, .55), (-11.6, .55)]
    holes = [(ax - aw, ax + aw, lambda a: 0, arc)] + [(w - b, w + b, lambda a: 3.3, lambda a: 4.75) for w, b in wins]
    xs = sorted(set(np.round(np.concatenate([np.arange(-20, XW, .5), [XW], ax + aw * np.cos(np.linspace(0, np.pi, 25))] + [np.array([w - b, w, w + b]) for w, b in wins]), 4).tolist())); xs = [a for a in xs if not any(abs(a - q) < .05 and a != q for h in holes for q in (round(h[0], 4), round(h[1], 4)))]
    wall(p, xs, H, holes, "Stage_Wall", lambda A, Hh: np.stack([A, Hh, np.full_like(A, Z)], -1), 31, flip=True)
    # the arch: reveal, brick rings, filling of other bricks set back, a stone at the foot
    t = np.linspace(0, np.pi, 25); edge = [(ax + aw, 0)] + [(ax + aw * math.cos(q), spring + aw * .92 * math.sin(q)) for q in t] + [(ax - aw, 0)]; E = np.array(edge); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]); dz = np.array([0, .17]); P = np.stack([np.stack([E[:, 0], E[:, 1], np.full(len(E), Z + d)], -1) for d in dz]); U = np.stack([np.stack([ln, np.full(len(E), d)], -1) for d in dz]); p.grid(P, U, "Stage_Wall", np.tile([.55, 0, 0], (2, len(E), 1)), smooth=False)
    a = ax - (aw - .002) * np.cos(np.linspace(0, np.pi, 33)); lo = np.zeros(33); hi = np.array([arc(q) for q in a]) + .05; a[0] -= .06; a[-1] += .06; s = np.linspace(0, 1, 9); A = np.repeat(a[:, None], 9, 1); Hh = lo[:, None] + (hi - lo)[:, None] * s; bulge = -.028 * np.exp(-((A - ax - .2) / .7) ** 2 - ((Hh - 1.3) / .8) ** 2); p.grid(np.stack([A, Hh, Z + .15 + bulge], -1), np.stack([A + .37, Hh + .19], -1), "Stage_Fill", damp(A, Hh, 77), flip=True)
    for ring, r0 in ((0, .02), (1, .145)):
        n = int(round(np.pi * (aw + r0 + .06) / .078))
        for k in range(n):
            q = np.pi * (k + .5) / n; r = aw + r0 + .056; c = (ax + r * math.cos(q), spring + r * .94 * math.sin(q), Z - .012 + rng.normal(0, .004)); p.box(c, (.112, .066, .09), "Stage_Brick", turn("z", math.degrees(q) + rng.normal(0, 1.2)), .005, C=(.35 + .3 * rng.random(), 0, 0), rough=.0015)
    for sgn in (-1, 1): p.box((ax + sgn * (aw + .10), .32, Z - .03), (.30, .64, .16), "Stage_Stone", None, .02, C=(.9, 0, 0), rough=.004); p.box((ax + sgn * (aw + .10), spring - .06, Z - .035), (.28, .15, .17), "Stage_Stone", None, .012, C=(.4, 0, 0), rough=.003)
    p.box((ax, .05, Z - .02), (2 * aw - .1, .10, .42), "Stage_Stone", None, .02, C=(1, 0, 0), rough=.004)
    # barred windows
    for w, b in wins:
        for sgn in (-1, 1): p.box((w + sgn * (b + .0), 4.02, Z + .09), (.03, 1.45, .20), "Stage_Brick", None, 0, C=(.4, 0, 0))
        p.box((w, 3.25, Z - .05), (2 * b + .3, .12, .30), "Stage_Stone", None, .012, C=(.5, 0, 0), rough=.003); p.box((w, 4.86, Z - .015), (2 * b + .36, .22, .20), "Stage_Stone", None, .012, C=(.3, 0, 0), rough=.003); p.box((w, 4.02, Z + .20), (2 * b, 1.46, .02), "Stage_Glass", None, 0)
        for k in range(5): p.tube([(w - b + .11 + k * .22, h, Z + .035) for h in (3.3, 4.0, 4.76)], .011, "Stage_Iron", 8)
        for h in (3.7, 4.35): p.box((w, h, Z + .035), (2 * b, .035, .012), "Stage_Iron", None, .002)
        for k in (0, 1, 2): p.box((w - b + k * b, 4.02, Z + .185), (.035, 1.46, .03), "Stage_Iron", None, .003)
    # foot of the wall, string course, gutter
    x = -20.0
    while x < XW - .1:
        l = min(rng.uniform(.62, 1.15), XW - x)
        if not (ax - aw - .28 < x + l / 2 < ax + aw + .28): p.box((x + l / 2, .16, Z - .055 + rng.normal(0, .006)), (l - .012, .34 + rng.normal(0, .008), .13), "Stage_Stone", None, .016, C=(.95, .2 * rng.random(), 0), rough=.004)
        x += l
    p.box((-7.2, 5.95, Z - .045), (25.6, .11, .11), "Stage_Stone", None, .02, C=(.5, 0, 0)); p.box((-7.2, 8.62, Z - .16), (25.6, .16, .36), "Stage_Stone", None, .02, C=(.6, 0, 0)); p.tube([(q, 8.50 - .002 * (q + 20), Z - .40) for q in np.linspace(-20, XW, 12)], .075, "Stage_Iron", 12)
    # yard wall with piers, coping and a gate of boards
    gz, gw = -4.3, 1.45; T = 3.05; zs = sorted(set(np.round(np.concatenate([np.arange(-18, Z, .5), [Z, gz - gw, gz + gw]]), 4).tolist())); zs = [q for q in zs if not any(abs(q - w) < .05 and q != w for w in (gz - gw, gz + gw))]
    def to3(A, Hh): return np.stack([np.full_like(A, XW), Hh, -A], -1)
    wall(p, sorted(-q for q in zs), T, [(-gz - gw, -gz + gw, lambda a: 0, lambda a: T)], "Stage_Wall", to3, 55, flip=True)
    for z0, z1 in ((-18, gz - gw), (gz + gw, Z)):
        z = z0
        while z < z1 - .05: l = min(rng.uniform(.7, 1.0), z1 - z); p.box((XW + .11, T + .05 + rng.normal(0, .005), z + l / 2), (.42, .11, l - .01), "Stage_Stone", turn("x", rng.normal(0, .4)), .02, C=(.7, .3 * rng.random(), 0), rough=.004); z += l
        z = z0
        while z < z1 - .05: l = min(rng.uniform(.6, 1.05), z1 - z); p.box((XW - .05, .15, z + l / 2), (.12, .31, l - .012), "Stage_Stone", None, .016, C=(.95, .3 * rng.random(), 0), rough=.004); z += l
    back = np.array([[XW + .24, 0, Z], [XW + .24, T, Z], [XW + .24, T, -18], [XW + .24, 0, -18]]); p.add(back, [[3, 2, 1, 0]], [back[::-1][:, [2, 1]]], "Stage_Wall")
    for z in (gz - gw - .25, gz + gw + .25, 1.6, -9.6, -14):
        for k in range(1): p.box((XW - .02, 1.60, z), (.46, 3.20, .50), "Stage_Wall1", None, .006, C=(.55, .2, 0), shift=(0, 0))
        p.box((XW - .02, 3.27, z), (.60, .14, .64), "Stage_Stone", None, .025, C=(.7, .2, 0), rough=.004); p.box((XW - .02, 3.38, z), (.42, .10, .46), "Stage_Stone", None, .03, C=(.7, .2, 0), rough=.004)
    for sgn in (-1, 1):
        n = 7; w = gw / n
        for k in range(n): h = 2.62 + rng.normal(0, .012); p.box((XW + .10 + rng.normal(0, .003), h / 2 + .05, gz + sgn * (w * (k + .5) + .008)), (.035, h, w - .008), "Stage_Wood", turn("x", rng.normal(0, .15)), .003, along=1, C=(.4, 0, 0))
        for h in (.42, 2.18): p.box((XW + .065, h, gz + sgn * gw / 2), (.035, .16, gw - .08), "Stage_Wood", None, .004, along=2, C=(.4, 0, 0)); p.box((XW + .042, h, gz + sgn * (gw - .42)), (.012, .055, .80), "Stage_Iron", None, .003); [p.lathe((XW + .036, h, gz + sgn * (gw - .12 - .19 * q)), ((.0, -.006), (.012, -.005), (.014, .0)), "Stage_Iron", 8, (1, 0, 0)) for q in range(4)]
    p.box((XW + .04, 1.30, gz), (.05, .07, .52), "Stage_Iron", None, .006)
    return p.object()


# ------------------------------------------------------------------------------------------------ things
SOLID = []     # what she cannot walk through, as upright blocks: Stage_Solids.json


def solid(name, c, length, width, R=None, round=False):
    """length lies along the x axis of R. The angle is Unity's, about y."""
    a = np.array([1.0, 0, 0]) if R is None else R @ np.array([1.0, 0, 0]); SOLID.append(dict(name=name, x=float(c[0]), z=float(c[2]), length=length, width=width, yaw=math.degrees(math.atan2(-a[2], a[0])), round=round))


def crate(p, c, yaw, tilt=0, L=.78, W=.46, H=.21, seed=0):
    """Open fish box: slats round a floor, corner posts."""
    R = turn("y", yaw) @ turn("z", tilt); a = math.radians(abs(tilt)); solid("Crate", c, L * math.cos(a) + H * math.sin(a), W, turn("y", yaw)); c = np.asarray(c, float); w = lambda q: c + R @ np.asarray(q, float); t = .014; sl = (H - .012) / 2; col = (.45 + .3 * rng.random(), 0, 0)
    for k in range(2):
        y = .006 + sl * (k + .5)
        for sg in (-1, 1): p.box(w((0, y, sg * (W / 2 - t / 2))), (L + rng.normal(0, .004), sl - .010, t), "Stage_Wood", R @ turn("z", rng.normal(0, .5)), .002, along=0, C=col); p.box(w((sg * (L / 2 - t / 2), y, 0)), (t, sl - .010, W - 2 * t), "Stage_Wood", R @ turn("x", rng.normal(0, .5)), .002, along=2, C=col)
    for k in range(4): p.box(w((0, .010, (k - 1.5) * (W - .03) / 4)), (L - .03, .012, (W - .03) / 4 - .008), "Stage_Wood", R, .002, along=0, C=col)
    for a in (-1, 1):
        for b in (-1, 1): p.box(w((a * (L / 2 - .035), H / 2, b * (W / 2 - .034))), (.036, H - .01, .036), "Stage_Wood", R, .003, along=1, C=col)


def barrel(p, c, r=.29, h=.86, tilt=None):
    y = np.linspace(0, 1, 11); prof = [(r * (.82 + .18 * math.sin(np.pi * q)), q * h) for q in y]; n = 20; R = np.eye(3) if tilt is None else tilt; c = np.asarray(c, float); a = R @ np.array([0, h, 0]); solid("Barrel", c, 2 * r, 2 * r, None, True) if tilt is None else solid("Barrel", c + a / 2, h, 2 * r, np.stack([a / h, a, a], 1))
    for k in range(n):
        a = np.linspace(2 * np.pi * k / n + .008, 2 * np.pi * (k + 1) / n - .008, 3); P = np.array([[(q * math.cos(s), hh, q * math.sin(s)) for s in a] for q, hh in prof]); u = rng.uniform(0, 3); U = np.array([[(u + (s - a[0]) * r, hh + u) for s in a] for q, hh in prof]); p.grid(P @ R.T + c, U, "Stage_Wood", np.tile([.5 + .2 * rng.random(), 0, 0], (11, 3, 1)), flip=False)
    for q in (.07, .27, .73, .93): i = r * (.82 + .18 * math.sin(np.pi * q)) + .004; ring = [(i - .003, q * h - .022), (i + .002, q * h - .021), (i + .003, q * h + .021), (i - .003, q * h + .022)]; t = np.linspace(0, 2 * np.pi, 41); P = np.array([[(a * math.cos(s), hh, a * math.sin(s)) for s in t] for a, hh in ring]); p.grid(P @ R.T + c, np.array([[(s * i, hh) for s in t] for a, hh in ring]), "Stage_Rust", flip=False)
    t = np.linspace(0, 2 * np.pi, 25); rr = r * .80; top = np.array([(rr * math.cos(s), h - .03, rr * math.sin(s)) for s in t[:-1]]); p.add(top @ R.T + c, [list(range(24))[::-1]], [top[::-1][:, [0, 2]]], "Stage_Wood", np.tile([.8, 0, 0], (24, 1)))


def things():
    p = Piece("Things"); solid("Downpipe", (3.55, 0, Z - .17), .16, .46); solid("Planks", (1.55, 0, Z - .34), .80, .68)
    # downpipe with hopper, brackets and a shoe that lets the water out over the cobbles
    x, z = 3.55, Z - .16; p.tube([(x, y, z) for y in np.linspace(.30, 7.7, 16)], .055, "Stage_Iron", 14); p.tube([(x, .31, z), (x, .22, z - .015), (x, .15, z - .07), (x, .11, z - .15)], .056, "Stage_Iron", 14)
    for y in (.95, 2.9, 4.85, 6.8): p.tube([(x, y - .05, z), (x, y + .05, z)], .068, "Stage_Iron", 14); p.box((x, y + .10, Z - .06), (.26, .045, .012), "Stage_Iron", None, .003); p.box((x - .10, y + .10, Z - .03), (.03, .03, .08), "Stage_Iron", None, .003); p.box((x + .10, y + .10, Z - .03), (.03, .03, .08), "Stage_Iron", None, .003)
    p.box((x, 7.86, Z - .17), (.34, .30, .28), "Stage_Iron", None, .02); p.tube([(x, 7.98, z), (x, 8.25, z - .06), (x, 8.45, Z - .38)], .05, "Stage_Iron", 12)
    # drain
    gx, gz = 3.45, 3.75
    for k in range(9): p.box((gx - .24 + k * .06, -.004, gz), (.022, .03, .50), "Stage_Iron", None, .004)
    for s in (-1, 1): p.box((gx, -.004, gz + s * .27), (.60, .034, .05), "Stage_Iron", None, .005); p.box((gx + s * .28, -.004, gz), (.05, .034, .56), "Stage_Iron", None, .005)
    p.box((gx, -.10, gz), (.56, .01, .56), "Stage_Black", None, 0)
    # fish boxes against the yard wall
    for c, yaw, tilt in (((4.95, 0, 2.55), 88, 0), ((4.93, .212, 2.58), 95, 0), ((4.98, .424, 2.50), 84, 1), ((4.93, 0, 3.45), 91, 0), ((4.96, .212, 3.42), 86, 0), ((4.25, 0, 2.95), 62, 0), ((4.86, .636, 2.62), 99, 0), ((-5.55, 0, 4.72), 4, 0), ((-5.50, .212, 4.70), -3, 0), ((3.9, 0, -1.9), 25, 0)): crate(p, c, yaw, tilt)
    crate(p, (4.35, .175, 1.72), 40, 26); crate(p, (-6.35, .19, 4.70), 80, 62)
    barrel(p, (4.90, 0, 4.52)); barrel(p, (4.25, 0, 4.66), .27, .80); barrel(p, (4.95, 0, -8.0)); barrel(p, (-9.7, .27, 4.55), .28, .84, turn("z", 90) @ turn("y", 20))
    # planks leaning on the wall, rope over the barrel, bollards at the edge of the yard
    for x0, l, lean, deg, d in ((1.30, 2.35, 11.5, 4.5, 0), (1.44, 2.90, 9.0, -1.5, .035), (1.66, 2.55, 10.5, 1.0, 0), (1.79, 2.05, 13.0, -6.0, .03)): c = math.cos(math.radians(lean)); p.box((x0, l * c / 2 + .01, Z - .10 - l * math.sin(math.radians(lean)) / 2 - d), (.155, l, .028), "Stage_Wood", turn("z", deg) @ turn("x", lean), .003, along=1, C=(.6, 0, 0))
    t = np.linspace(0, 2 * np.pi * 9, 420); k = t / t[-1]; r = np.where(k < .55, .225 - .15 * k / .55, .085 + .125 * (k - .55) / .45); p.tube([(4.25 + (b + .006 * math.sin(3 * q)) * math.cos(q), .795 + (.012 if s < .55 else .042) + .003 * math.sin(5 * q), 4.66 + (b + .006 * math.cos(2 * q)) * math.sin(q)) for q, b, s in zip(t, r, k)], .0145, "Stage_Rope", 8)
    for c in ((-9.5, -6.5), (-4.4, -9.8), (1.4, -12.2)): solid("Bollard", (c[0], 0, c[1]), .40, .40, None, True); p.lathe((c[0], -.05, c[1]), ((.20, 0), (.20, .05), (.135, .10), (.115, .50), (.13, .56), (.18, .60), (.185, .66), (.14, .72), (.0, .745)), "Stage_Iron", 20)
    return p.object()


def lamp():
    """Gas lantern on a bracket. Panes, bars and mantle are a piece of their own and throw no shadow: so near the flame a bar would darken half the yard; the light sits at (-1.05, 3.24, Z - .82)."""
    p = Piece("Lamp"); f = Piece("Flame"); x, z, y0 = -1.05, Z - .82, 3.02; p.box((x, 3.62, Z - .02), (.11, .62, .035), "Stage_Iron", None, .008); p.tube([(x, 3.72, Z - .03), (x, 3.745, Z - .35), (x, 3.74, z - .01)], .016, "Stage_Iron", 10); q = np.linspace(0, 1, 18); p.tube([(x, 3.36 + .34 * math.sin(s * np.pi / 2) ** 1.4, Z - .04 - .56 * s ** 1.15) for s in q], .012, "Stage_Iron", 8); t = np.linspace(0, 1, 26); p.tube([(x, 3.55 + .085 * (1 - s) * math.sin(9 * s + .6), Z - .19 + .085 * (1 - s) * math.cos(9 * s + .6)) for s in t], .008, "Stage_Iron", 6)
    top, low, h = .155, .095, .40
    for a in (45, 135, 225, 315): c = math.radians(a); d = np.array([math.cos(c), 0, math.sin(c)]); f.tube([np.array([x, y0, z]) + d * low * 1.35, np.array([x, y0 + h, z]) + d * top * 1.35], .0075, "Stage_LampFrame", 6)
    for a in range(4):
        c, s = math.cos(a * np.pi / 2), math.sin(a * np.pi / 2); n = np.array([c, 0, s]); b = np.array([-s, 0, c]); o = np.array([x, 0, z]); Q = [o + n * low * .93 - b * low * .93 + [0, y0, 0], o + n * top * .93 - b * top * .93 + [0, y0 + h, 0], o + n * top * .93 + b * top * .93 + [0, y0 + h, 0], o + n * low * .93 + b * low * .93 + [0, y0, 0]]; f.add(Q, [[0, 1, 2, 3]], [[(0, 0), (0, 1), (1, 1), (1, 0)]], "Stage_LampGlass")
        for yy, r in ((y0, low), (y0 + h, top)): f.box(o + n * r * .95 + [0, yy, 0], (.014, .016, 2 * r) if a % 2 == 0 else (2 * r, .016, .014), "Stage_LampFrame", None, .002)
    p.lathe((x, y0 + h, z), ((.185, 0), (.18, .02), (.115, .09), (.075, .12), (.075, .16), (.095, .165), (.06, .205), (.018, .22), (.012, .27), (.0, .275)), "Stage_Iron", 24); f.lathe((x, y0 - .06, z), ((.0, 0), (.02, .005), (.05, .03), (.10, .058), (.10, .064), (.0, .066)), "Stage_Iron", 20); p.tube([(x, y0, z), (x, y0 + .16, z)], .007, "Stage_Iron", 8); f.lathe((x, y0 + .16, z), ((.0, 0), (.016, .006), (.024, .04), (.022, .085), (.012, .115), (.0, .12)), "Stage_Mantle", 14)
    return p.object(), f.object()


def far():
    """What stands in the fog beyond the yard: sheds, a chimney, masts. Only their outlines are ever seen."""
    p = Piece("Far")
    # the roof of the cannery behind its parapet, with vents and a stove pipe; the game's camera sees it when she stands at the wall
    c, k = math.cos(math.radians(30)), math.sin(math.radians(30)); roof = lambda x, s, up=0.0: np.array([x, 8.2 + s * k + up * c, Z + .1 + s * c - up * k]); a = np.linspace(-20, XW + .3, 14); s = np.linspace(0, 8.0, 6)
    p.grid(np.array([[roof(q, w) for w in s] for q in a]), np.array([[(q, w) for w in s] for q in a]), "Stage_Boards", smooth=False, flip=True)
    for q in (2.6, -3.4, -9.6): p.box(roof(q, 3.4, .30), (1.1, .60, 1.5), "Stage_Boards", turn("x", -30), .01); p.box(roof(q, 3.4, .64), (1.3, .07, 1.7), "Stage_Iron", turn("x", -30), .01)
    p.tube([roof(.3, 1.9, -.2), roof(.3, 1.9) + [0, .7, 0], roof(.3, 1.9) + [0, 1.5, 0]], .13, "Stage_Iron", 14); p.lathe(tuple(roof(.3, 1.9) + [0, 1.5, 0]), ((.13, 0), (.13, .10), (.27, .12), (.0, .30)), "Stage_Iron", 16)
    def shed(cx, cz, w, d, h, yaw, roof, panes=5):
        R = turn("y", yaw); o = np.array([cx, 0, cz]); f = lambda q: R @ np.asarray(q, float) + o; a, b = w / 2, d / 2; sl = math.hypot(b, roof); lean = math.degrees(math.atan2(roof, b))
        P = np.array([(-a, -1, -b), (a, -1, -b), (a, -1, b), (-a, -1, b), (-a, h, -b), (a, h, -b), (a, h, b), (-a, h, b), (-a, h + roof, 0), (a, h + roof, 0)], float)
        F = [[0, 4, 5, 1], [2, 6, 7, 3], [1, 5, 9, 6, 2], [3, 7, 8, 4, 0]]; p.add([f(q) for q in P], F, [P[q][:, [0, 1] if n < 2 else [2, 1]] for n, q in enumerate(F)], "Stage_Boards")
        for s in (-1, 1):       # roof with eaves; on both long sides small panes and a door, in the gables a hatch
            up = np.array([0, roof, -s * b]) / sl; p.box(f(np.array([0, h + roof / 2, s * b / 2]) - up * .22 + np.array([0, b, s * roof]) / sl * .05), (w + .8, .09, sl + .44), "Stage_Boards", R @ turn("x", s * lean), .01)
            for k in range(panes):
                x = (k + .5) / panes * w - a
                if k == panes // 2: p.box(f((x, 1.2, s * (b + .02))), (2.0, 2.5, .09), "Stage_Wood", R, .01); p.box(f((x, 2.52, s * (b + .04))), (2.3, .16, .14), "Stage_Boards", R, .01); p.box(f((x, 1.2, s * (b + .075))), (.05, 2.5, .02), "Stage_Black", R, 0); continue
                p.box(f((x, h - 1.5, s * (b + .02))), (1.02, 1.12, .10), "Stage_Boards", R, .01); p.box(f((x, h - 1.5, s * (b + .035))), (.86, .96, .10), "Stage_Glass", R, 0)
                for z in (-.15, .15): p.box(f((x + z, h - 1.5, s * (b + .05))), (.035, .96, .09), "Stage_Boards", R, 0)
                p.box(f((x, h - 1.5, s * (b + .05))), (.86, .035, .09), "Stage_Boards", R, 0)
            p.box(f((s * (a + .02), h + .15, 0)), (.08, 1.3, 1.1), "Stage_Wood", R, .01)
            for z in (-1, 1): p.box(f((s * a, h / 2, z * b)), (.18, h + .1, .18), "Stage_Boards", R, .01)
    shed(-19, -13, 14, 8, 4.6, 38, 2.6); shed(-9, -22, 12, 8, 5.4, 12, 2.4); shed(7, -21, 11, 7, 4.4, -20, 2.2); shed(-23, 1, 9, 9, 5.0, 85, 2.6); shed(13, -7, 9, 7, 4.2, 88, 2.2); shed(14, 7, 10, 8, 5.8, 80, 2.6)
    p.lathe((-15.5, 0, -19), ((.9, 0), (.78, 7), (.66, 12), (.75, 12.2), (.75, 12.8), (.6, 12.9)), "Stage_Boards", 16)
    for cx, cz, h in ((1.5, -25, 15), (-2.0, -26, 12.5), (18, -14, 14)): p.tube([(cx, 0, cz), (cx, h / 2, cz), (cx, h, cz)], (.16, .13, .06), "Stage_Boards", 8); p.tube([(cx - 2.6, h * .72, cz), (cx, h * .73, cz), (cx + 2.6, h * .72, cz)], .06, "Stage_Boards", 6); [p.tube([(cx + s * 2.2, 0, cz + .6), (cx, h * .95, cz)], .018, "Stage_Boards", 4) for s in (-1, 1)]
    return p.object()


if __name__ == "__main__":
    X.fresh()
    puddles(); sky()
    pieces = ground(), walls(), things(), *lamp(), far()
    with open(os.path.join(OUT, "Stage_Solids.json"), "w", newline="\n") as f: json.dump(dict(solids=SOLID), f, indent=1)
    for o in pieces:
        path = os.path.join(OUT, "Stage_%s.fbx" % o.name)
        for q in bpy.data.objects: q.select_set(q == o)
        bpy.context.view_layer.objects.active = o; os.makedirs(OUT, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", global_scale=1.0, apply_unit_scale=False, axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=False, use_tspace=False, path_mode="STRIP", colors_type="LINEAR", bake_anim=False)
        print("SET %-8s %6d polygons, %s" % (o.name, len(o.data.polygons), [m.name for m in o.data.materials]), flush=True)
