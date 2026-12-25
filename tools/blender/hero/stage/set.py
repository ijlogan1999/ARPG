"""blender -b --factory-startup -noaudio -P set.py   -> Assets/Art/HeroStage/Stage_{Ground,Walls,Things,Lamp,Flame,Far}.fbx, Stage_Solids.json; SET_OUT: another folder

The wet corner behind the cannery. Everything is written in Unity's axes (x right, y up, z away, metres) and turned into Blender's at the end.
UV0 is in metres, so that every stone has one scale; vertex colour: R wet, G silt or damp, B unused.
"""
import bpy, bmesh, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import export_model as X
OUT = os.path.abspath(os.environ.get("SET_OUT") or os.path.join(HERE, "..", "..", "..", "..", "Assets", "Art", "HeroStage")); rng = np.random.default_rng(11)
Z = 5.2       # the cannery stands at z = 5.2 and looks towards -z
XW = 5.6      # the yard wall stands at x = 5.6 and looks towards -x
FACES = ((391, 30), (569, 30), (279, 128), (458, 128), (637, 128), (212, 223), (389, 223), (562, 223), (300, 318), (478, 320), (650, 318), (386, 415), (564, 415), (134, 512), (311, 512), (490, 513), (667, 513), (213, 607), (392, 607), (569, 607), (120, 703), (462, 703), (639, 703), (194, 798), (367, 798), (127, 895), (480, 893), (200, 988), (395, 990), (556, 990))
# middle x, z, half length, half width, turn in degrees
PUDDLES = ((2.5, -2.0, 1.35, .8, -38), (1.0, -2.7, 1.0, .5, 20), (.7, -1.75, .34, .24, 10), (-4.9, -2.6, 2.4, 1.2, 60), (-3.6, -3.9, 1.3, .7, 10), (3.4, 3.65, .85, .7, 40), (2.7, -6.0, 2.3, 1.2, 20), (4.2, -4.9, 1.2, .8, 70), (-8.4, 2.4, 2.1, 1.1, -15), (-1.3, -7.0, 2.4, 1.1, -35), (-11, -4, 2.6, 1.6, 25), (-6.2, 4.2, 1.5, .45, 3), (.6, 4.1, 1.1, .4, -4), (4.4, .1, .9, .5, 80))
# the sheds beyond the yard: middle x, z, length, depth, turn in degrees
SHEDS = ((-19, -13, 14, 8, 38), (-23, 1, 9, 9, 85), (-9, -22, 12, 8, 12), (7, -21, 11, 7, -20), (13, -7, 9, 7, 88), (14, 7, 10, 8, 80))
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
    def box(s, c, size, m, R=None, bevel=.004, along=None, C=None, shift=None, rough=0.0, chips=0):
        """Block with chamfered edges. along: axis of the grain (0..2), laid along v. rough: moves the corners a little. chips: corners knocked off on the side of -z."""
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1); z = np.asarray(size, float)
        for v in b.verts: v.co = [v.co[k] * z[k] + (rng.normal(0, rough) if rough else 0) for k in range(3)]
        if bevel: bmesh.ops.bevel(b, geom=list(b.edges), offset=min(bevel, z.min() * .3), segments=1, affect="EDGES", profile=.5)
        for _ in range(chips):
            g = np.append(np.random.default_rng(len(s.V) + _).choice([-1, 1], 2), -1); d = np.random.default_rng(len(s.V) + 9 + _).uniform(.3, 1, 3) * (.016, .012, .016)
            for v in b.verts:
                if np.linalg.norm(np.array(v.co) - g * z / 2) < bevel * 2 + .004: v.co = np.array(v.co) - g * d
        b.normal_update(); V = np.array([v.co for v in b.verts]); F, U = [], []; o = rng.uniform(0, 3, 2) if shift is None else shift
        for f in b.faces:
            n = np.abs(np.array(f.normal)); k = int(n.argmax()); a = [i for i in range(3) if i != k]
            if along is not None and a[0] == along: a = a[::-1]
            elif along is None and a[0] == 1: a = a[::-1]   # on upright faces v goes up
            F.append([v.index for v in f.verts]); U.append(V[F[-1]][:, a] + o)
        b.free(); R = np.eye(3) if R is None else R; s.add(V @ R.T + np.asarray(c, float), F, U, m, None if C is None else np.tile(C, (len(V), 1)))
    def lathe(s, axis0, prof, m, n=24, way=(0, 1, 0), scale=1.0):
        """Turned body: prof = (r, h) from below upwards, h along way."""
        w = np.asarray(way, float) / np.linalg.norm(way); a = np.cross(w, [0, 0, 1.0] if abs(w[2]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(w, a); t = np.linspace(0, 2 * np.pi, n + 1); prof = np.asarray(prof, float); P = np.asarray(axis0, float) + prof[:, None, 1:2] * w + prof[:, None, 0:1] * (np.cos(t)[None, :, None] * a + np.sin(t)[None, :, None] * b); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); U = np.stack(np.meshgrid(ln, t * prof[:, 0].max(), indexing="ij"), -1)[..., ::-1] * scale; s.grid(P, U, m, flip=True)
    def tube(s, path, r, m, n=10):
        """Round bar along a path."""
        P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); a = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); t = np.linspace(0, 2 * np.pi, n + 1); rows = []; r = np.broadcast_to(r, len(P))
        for p, d, q in zip(P, T, r): a = a - d * (a @ d); a /= np.linalg.norm(a); b = np.cross(d, a); rows.append(p + q * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b))
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s.grid(np.array(rows), np.stack(np.meshgrid(ln, t * r.max(), indexing="ij"), -1)[..., ::-1], m, flip=True)
    def object(s):
        V = np.array(s.V); me = bpy.data.meshes.new(s.name); me.from_pydata(np.stack([-V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], [f[::-1] for f in s.F])
        for m in s.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        u = me.uv_layers.new(name="UV0"); u.data.foreach_set("uv", np.concatenate([q[::-1] for q in s.U]).astype(np.float32).ravel()); me.polygons.foreach_set("material_index", np.array(s.M, np.int32)); me.polygons.foreach_set("use_smooth", np.array(s.smooth, bool)); c = me.color_attributes.new("Col", "BYTE_COLOR", "POINT"); c.data.foreach_set("color", np.concatenate([np.array(s.C), np.ones((len(V), 1))], 1).astype(np.float32).ravel()); me.update(); o = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(o); return o


def turn(axis, deg): a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array(dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[axis], float)


# ------------------------------------------------------------------------------------------------ ground
def dip(x, z, rim=.28):
    """0..1: how deep the ground lies here. A smaller rim reaches further out."""
    x, z = x + .30 * noise(x * .9, z * .9, 61) + .10 * noise(x * 3.1, z * 3.1, 62), z + .30 * noise(x * .9, z * .9, 63) + .10 * noise(x * 3.1, z * 3.1, 64); d = 0
    for a, b, l, w, g in PUDDLES: c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); u, v = (x - a) * c + (z - b) * s, (z - b) * c - (x - a) * s; d = 1 - (1 - d) * (1 - np.exp(-((u / l) ** 2 + (v / w) ** 2) ** 1.3))
    d = np.maximum(d, .75 * np.exp(-((z - 4.55) / .22) ** 2) * (x < 3.2)); return step(rim, .80, d + .22 * noise(x * .8, z * .8, 5) + .12 * noise(x * 2.7, z * 2.7, 6))


def ground():
    p = Piece("Ground"); e = np.concatenate([np.arange(-26, -12, 1.0), np.arange(-12, 9, .25), np.arange(9, 24.1, 1.0)]); x, z = np.meshgrid(e, e, indexing="ij"); d = dip(x, z); y = -.015 - .046 * d + .006 * noise(x * .5, z * .5, 8); y -= np.maximum(0, np.hypot(x, z) - 14) * .01
    wall = np.minimum(np.abs(z - Z), np.abs(x - XW)); foot = np.full(x.shape, 9.0)
    for a, b, w, l, g in SHEDS: c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); u, v = np.abs((x - a) * c - (z - b) * s) - w / 2, np.abs((x - a) * s + (z - b) * c) - l / 2; foot = np.minimum(foot, np.hypot(np.maximum(u, 0), np.maximum(v, 0)))
    silt = .52 * np.clip(.80 * step(1.7, .3, foot + .5 * noise(x * .7, z * .7, 23)) + .60 * step(.9, .1, wall) + .80 * step(.1, .75, noise(x * .33, z * .33, 21) + .25 * noise(x * 1.7, z * 1.7, 4)) + .25 * d, 0, 1);  # about half at most: it fills the joints and never lies over the stones. Whole stones under it were soft brown blots beside sharp ones
    C = np.stack([d, silt, np.zeros_like(d)], -1); p.grid(np.stack([x, y, z], -1), np.stack([x, z], -1), "Stage_Ground", C, flip=True); return p.object()


def twice(q):
    """The same smooth picture with twice as many points each way."""
    for ax in (0, 1): p = np.concatenate([np.take(q, [0], ax), q, np.take(q, [-1], ax)], ax); k = q.shape[ax]; q = np.stack([.75 * q + .25 * np.take(p, np.arange(0, k), ax), .75 * q + .25 * np.take(p, np.arange(2, k + 2), ax)], ax + 1).reshape((2 * k, -1) if ax == 0 else (q.shape[0], 2 * k))
    return q


def puddles(n=2048, size=40.0):
    """Two pictures of the yard, size x size metres round the middle. Puddle: colour and cover of the water, clear at the rim and murkier the deeper it is. Depth: how deep it stands, white is 4.6 cm (HeroGround lets her stand in it)."""
    a = (np.arange(n) + .5) / n * size - size / 2; x, z = np.meshgrid(a, a); d = dip(x, z); r = noise(x * 2.1, z * 2.1, 12) + .5 * noise(x * 9, z * 9, 13)
    # at the rim the water stands in the joints first and the stones rise out of it, so the line follows the stones (Ground(): they are 2 m a tile and 3 cm high)
    d, r = twice(d), twice(r); n *= 2; im = bpy.data.images.load(os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "Assets", "Art", "HeroStage", "Textures", "T_Stage_Cobble_Height.png"))); im.colorspace_settings.name = "Non-Color"; m = im.size[0]; h = np.empty(m * m * 4, np.float32); im.pixels.foreach_get(h); f = m // 256; h = h[::4].reshape(256, f, 256, f).mean((1, 3)); i = (np.arange(n) + .5) / n * size / 2 * 256 - .5; i0 = np.floor(i).astype(int); g = (i - i0).astype(np.float32); q = lambda u, v: h[np.ix_(u % 256, v % 256)]; g1, g2 = g[:, None], g[None]; h = (q(i0, i0) * (1 - g2) + q(i0, i0 + 1) * g2) * (1 - g1) + (q(i0 + 1, i0) * (1 - g2) + q(i0 + 1, i0 + 1) * g2) * g1
    deep = twice(sum(np.exp(-((x - a) ** 2 + (z - b) ** 2) / l ** 2) for a, b, l, w, _g in PUDDLES if w > .95)); e = twice(dip(x, z, .06)); over = -.021 + (.036 + .014 * np.minimum(1, deep)) * e + .0012 * r - .030 * (h - .5); cover = np.clip(.14 + .12 * over / .003, 0, .24 + .16 * step(.08, .85, d) + .26 * step(.0002, .0014, over) * step(.0085, .0035, over)) * (e > .02)  # darkest where it begins: the stones there are soaked and nothing mirrors yet
    scum = step(.35, .8, twice(noise(x * 1.1, z * 1.1, 40)) + .35 * r) * .5; c = np.array([.0145, .0140, .0125]) * (1 - scum[..., None]) + np.array([.026, .0245, .021]) * scum[..., None]; im = bpy.data.images.new("puddles", n, n, alpha=True); im.alpha_mode = "CHANNEL_PACKED"; s = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    im.pixels.foreach_set(np.concatenate([s, cover[..., None]], -1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, "Textures", "T_Stage_Puddle_BaseColor.png"); im.file_format = "PNG"; im.save()
    m = n // 4; g = d.reshape(m, 4, m, 4).mean((1, 3)); im = bpy.data.images.new("depth", m, m); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.stack([g, g, g, 1 + 0 * g], -1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, "Textures", "T_Stage_Depth.png"); im.file_format = "PNG"; im.save()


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
    # its ring: two courses of the wall's own bricks set on edge in mortar, sooty and chipped. FACES: middles of clean stretchers in the scan of the wall
    q = np.linspace(0, np.pi, 25); c, s = np.cos(q), np.sin(q); L = np.pi * aw / 24; rows = [(aw, .92, 0), (aw, .92, .044), (aw + .13, .935, .047), (aw + .268, .945, .044), (aw + .274, .945, 0)]; P = np.stack([np.stack([ax + a * c, spring + a * f * s, Z - d + (.003 * noise(c * 9, s * 9 + a, 41) if d else 0 * c)], -1) for a, f, d in rows], 1); U = np.stack([np.stack([np.arange(25) * L, np.full(25, v)], -1) for v in (0, .044, .174, .312, .356)], 1); p.grid(P, U, "Stage_Stone", smooth=False)
    own = np.random.default_rng(29); kept = rng.bit_generator.state
    for r0 in (.024, .148):
        n = int(round(np.pi * (aw + r0 + .056) / .0605))
        for k in range(n):
            a = np.pi * (k + .5) / n; r = aw + r0 + .056; f = FACES[own.integers(len(FACES))]; soot = .30 + .55 * math.sin(a) ** 2 * (r0 < .1) + own.uniform(-.1, .35); p.box((ax + r * math.cos(a), spring + r * .94 * math.sin(a), Z - .012 + own.normal(0, .0035)), (.114, .050 + own.normal(0, .0012), .09), "Stage_Wall1", turn("z", math.degrees(a) + own.normal(0, 1.4)), own.uniform(.003, .007), C=(min(soot, 1), .55 * (own.random() < .22), 0), shift=(f[0] * .0012207 + own.normal(0, .010), 2.5 - f[1] * .0012207), rough=.0014, chips=int(own.choice([0, 0, 1, 1, 2])))
    rng.bit_generator.state = kept      # the draws of the ring that stood here first, so that foot stones and coping stay as they were
    for r0 in (.02, .145):
        for k in range(int(round(np.pi * (aw + r0 + .06) / .078))): rng.normal(size=2); rng.random(); rng.normal(size=24); rng.uniform(0, 3, 2)
    for sgn in (-1, 1): p.box((ax + sgn * (aw + .10), .32, Z - .03), (.30, .64, .16), "Stage_Stone", None, .02, C=(.9, 0, 0), rough=.004); p.box((ax + sgn * (aw + .10), spring - .06, Z - .035), (.28, .15, .17), "Stage_Stone", None, .012, C=(.4, 0, 0), rough=.003)
    p.box((ax, .05, Z - .02), (2 * aw - .1, .10, .42), "Stage_Stone", None, .02, C=(1, 0, 0), rough=.004)
    # barred windows
    for w, b in wins:
        for sgn in (-1, 1): p.box((w + sgn * (b + .0), 4.02, Z + .09), (.03, 1.45, .20), "Stage_Brick", None, 0, C=(.4, 0, 0))
        p.box((w, 3.25, Z - .05), (2 * b + .3, .12, .30), "Stage_Stone", None, .012, C=(.5, 0, 0), rough=.003); p.box((w, 4.86, Z - .015), (2 * b + .36, .22, .20), "Stage_Stone", None, .012, C=(.3, 0, 0), rough=.003); p.box((w, 4.02, Z + .20), (2 * b, 1.46, .02), "Stage_Glass", None, 0)
        for h in (3.275, 4.775): p.box((w, h, Z + .13), (2 * b + .04, .05, .16), "Stage_Brick", None, 0, shift=(0, 0))      # between stone and glass, so that no sky shines in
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
    own = np.random.default_rng(17); clean = [.447, .673, .897, 1.12, 1.57]; last = 0      # middles of the planks without pale knots in the scan; nails at .60 and 1.41 m meet a ledge
    for sgn in (-1, 1):
        n = 7; w = gw / n
        for k in range(n): h = 2.62 + own.normal(0, .012); last = own.choice([q for q in clean if q != last]); up = own.choice([(.42, .60), (.42, 1.41), (2.18, .60), (2.18, 1.41)]); p.box((XW + .10 + own.normal(0, .003), h / 2 + .05, gz + sgn * (w * (k + .5) + .004)), (.035, h, w - .006), "Stage_Wood", turn("x", own.normal(0, .15)), .003, along=1, C=(.4, 0, 0), shift=(last, h / 2 + .05 - up[0] + up[1]))
        for h in (.42, 2.18): p.box((XW + .065, h, gz + sgn * gw / 2), (.035, .16, gw - .08), "Stage_Wood", None, .004, along=2, C=(.4, 0, 0), shift=(own.choice(clean), own.uniform(0, 2))); p.box((XW + .042, h, gz + sgn * (gw - .42)), (.012, .055, .80), "Stage_Iron", None, .003); [p.lathe((XW + .036, h, gz + sgn * (gw - .12 - .19 * q)), ((.0, -.006), (.012, -.005), (.014, .0)), "Stage_Iron", 8, (1, 0, 0)) for q in range(4)]
    p.box((XW + .04, 1.30, gz), (.05, .07, .52), "Stage_Iron", None, .006); p.box((XW + .068, 1.355, gz + .004), (.028, 2.60, .076), "Stage_Wood", None, .004, along=1, C=(.4, 0, 0), shift=(.673, 1.1)); p.box((XW + .124, 1.26, gz), (.010, 2.60, 2 * gw - .02), "Stage_Wood", None, 0, along=1, C=(.6, 0, 0), shift=(.3, .2))      # cover strip over the gap, and felted boards behind, so that no light comes through
    sign(p); wire(p)
    rng.bit_generator.state = dict(bit_generator="PCG64", state=dict(state=196831426691689328393960115514804673584, inc=7937318808080196428804369945471644491), has_uint32=0, uinteger=0)      # crates and barrels stay as they were before arch and gate were mended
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
    for j, q in enumerate((.07, .27, .73, .93)):      # iron, black with age; rust only where the water stands, along the lower edge
        i = r * (.82 + .18 * math.sin(np.pi * q)) + .004; t = np.linspace(0, 2 * np.pi, 41); ring = ((i - .003, -.022, 1), (i + .002, -.021, 1), (i + .0026, -.007, .52), (i + .003, .021, .0), (i - .003, .022, .15)); P = np.array([[(a * math.cos(s), q * h + d, a * math.sin(s)) for s in t] for a, d, _ in ring])
        w = np.array([[np.clip(k + .30 * noise(math.cos(s) * 2.1 + c[0], math.sin(s) * 2.1 + j * 3.7, 41) * (k > 0), 0, 1) for s in t] for _, _, k in ring]); p.grid(P @ R.T + c, np.array([[(s * i, q * h + d) for s in t] for _, d, _ in ring]), "Stage_OldIron", np.stack([w, 0 * w, 0 * w], -1), flip=False)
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
    # the port comes in: lobster pots and a net thrown down along the yard wall, boxes of salt fish under the switch and by the crates; the dice go on afterwards as if nothing had been
    state = rng.bit_generator.state; pot(p, (5.07, -.02, .80), 91); pot(p, (5.04, -.02, -.10), 86); pot(p, (5.08, .385, .37), 98); coil(p, (4.50, -.01, .02), .19, 4); solid("Lobster pots", (5.06, 0, .35), 1.75, .56, turn("y", 90)); heap(p, (4.88, -.02, -1.22), 1.20, .92, .40, 70); solid("Net", (4.90, 0, -1.22), .92, .92, None, True)
    fishbox(p, (3.02, -.02, 4.54), 94, 31); fishbox(p, (-7.25, -.02, 4.64), -4, 32); fishbox(p, (-7.31, .272, 4.67), 9, 33); solid("Fish box", (3.02, 0, 4.54), .82, .52, turn("y", 94)); solid("Fish boxes", (-7.28, 0, 4.65), .86, .56, turn("y", 2)); solid("Switch box", (3.30, 0, 5.08), .28, .24); rng.bit_generator.state = state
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
    o = np.array([x, 0, z]) + [0, 0, .012]; p.add([o + [-low * .95, y0, low], o + [low * .95, y0, low], o + [top * .95, y0 + h, top], o + [-top * .95, y0 + h, top]], [[0, 1, 2, 3]], [[(0, 0), (.2, 0), (.2, .4), (0, .4)]], "Stage_Iron")  # the side to the wall is tin: it throws the light into the yard and spares the bricks (HeroSet.Shade)
    return p.object(), f.object()


# ------------------------------------------------------------------------------------------------ the sheds of the port
VG = lambda row, s: 4 * (1 - (row * 128 + 104 - 92 * np.asarray(s, float)) / 2048)     # place on one of the 16 boards of shed_textures.py, 0 its lower edge, 1 its upper


class Face:
    """One plane of a building: a runs to the right as somebody sees it who stands before it, h up, out towards him."""
    def __init__(s, p, o, n, up=(0, 1, 0), seed=0): s.p, s.o, s.seed, s.rows = p, np.asarray(o, float), seed, None; s.n = np.asarray(n, float) / np.linalg.norm(n); s.up = np.asarray(up, float) / np.linalg.norm(up); s.r = np.cross(s.n, s.up); s.R = np.stack([-s.r, s.up, s.n], 1); s.rng = np.random.default_rng(seed)
    def at(s, a, h, out=0.0): a, h, out = np.broadcast_arrays(np.asarray(a, float), np.asarray(h, float), np.asarray(out, float)); return s.o + a[..., None] * s.r + h[..., None] * s.up + out[..., None] * s.n
    def dirt(s, a, h):
        """R wet: up to a tide line and in runs from the eaves; G mud, thrown up some 40 cm."""
        a, h = np.asarray(a, float) + s.seed, np.asarray(h, float); low = step(1.25, .55, h + .30 * noise(a * .8, h * .6, s.seed)); runs = step(.22, .80, noise(a * 1.5, h * .10, s.seed + 1)) * step(.4, 3.0, h); mud = step(.86, .30, h + .24 * noise(a * 2.1, h * 1.4, s.seed + 2)); return np.stack([np.clip(.80 * low + .72 * runs, 0, 1), .92 * mud, np.zeros_like(h)], -1)
    def quads(s, Q, U, m, dirt=False):
        """Q (n,4,3): a, h, out of the corners below left, below right, above right, above left."""
        Q, U = np.asarray(Q, float).reshape(-1, 4, 3), np.asarray(U, float).reshape(-1, 4, 2); q = Q.reshape(-1, 3); s.p.add(s.at(q[:, 0], q[:, 1], q[:, 2]), np.arange(len(q)).reshape(-1, 4)[:, [0, 3, 2, 1]], U[:, [0, 3, 2, 1]], m, s.dirt(q[:, 0], q[:, 1]) if dirt else None)
    def flat(s, a0, a1, h0, h1, out, m, uv=None, dirt=False): s.quads([[(a0, h0, out), (a1, h0, out), (a1, h1, out), (a0, h1, out)]], [[(a0, h0), (a1, h0), (a1, h1), (a0, h1)] if uv is None else [(uv[0], uv[2]), (uv[1], uv[2]), (uv[1], uv[3]), (uv[0], uv[3])]], m, dirt)
    def box(s, a, h, out, size, m, deg=0, bevel=0, along=None): s.p.box(s.at(a, h, out), size, m, s.R @ turn("z", -deg), bevel, along)
    def stick(s, a, h, out, la, lh, lo, m, deg=0.0, back=False):
        """One sawn timber, its grain along the longer side; deg: turned against the clock; back: it is seen from behind as well."""
        q = np.array([(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], float) - .5; V = q * (la, lh, lo); c, d = math.cos(math.radians(deg)), math.sin(math.radians(deg)); A = a + V[:, 0] * c - V[:, 1] * d; H = h + V[:, 0] * d + V[:, 1] * c; row, du, long = int(s.rng.integers(16)), .4 * int(s.rng.integers(10)), la >= lh
        t, w = (V[:, 0], q[:, 1]) if long else (V[:, 1], q[:, 0]); uv = np.stack([t + du, VG(row, .06 + .86 * (w + .5))], -1); side = np.stack([t + du, VG(row, -.02 - .16 * (q[:, 2] + .5))], -1); F = ((4, 6, 7, 5), (0, 2, 6, 4), (5, 7, 3, 1), (6, 2, 3, 7), (0, 4, 5, 1), (1, 3, 2, 0))[:6 if back else 5]; s.p.add(s.at(A, H, out + V[:, 2]), F, [(uv if k in (0, 5) else side)[list(f)] for k, f in enumerate(F)], m, s.dirt(A, H + s.o[1]) if s.up[1] > .99 else np.tile([.35, .15, 0], (8, 1)))
    def recess(s, a0, a1, h0, h1, o0, o1, m, back=None):
        """The four inner sides of an opening, from o0 back to o1."""
        d = abs(o1 - o0); U = [(0, h0), (d, h0), (d, h1), (0, h1)]; W = [(a0, 0), (a0, d), (a1, d), (a1, 0)]
        s.quads([[(a0, h0, o0), (a0, h0, o1), (a0, h1, o1), (a0, h1, o0)], [(a1, h0, o1), (a1, h0, o0), (a1, h1, o0), (a1, h1, o1)], [(a0, h1, o1), (a1, h1, o1), (a1, h1, o0), (a0, h1, o0)], [(a0, h0, o1), (a0, h0, o0), (a1, h0, o0), (a1, h0, o1)][::1]], [U, U, W, W], m)
        if back: s.flat(a0, a1, h0, h1, o1, back)


def spans(f, lim, holes, h0, h1): 
    """What is left of a course between h0 and h1 beside the openings."""
    a, b = lim(h0); S = [(a, b)]
    for x0, x1, y0, y1 in holes:
        if y0 < (h0 + h1) / 2 < y1: S = [w for s0, s1 in S for w in ((s0, min(s1, x0)), (max(s0, x1), s1)) if w[1] - w[0] > .02]
    return S


def sheet(f, lim, h0, h1, eave, holes, m, out):
    """Felt behind the boards."""
    e = sorted({h0, h1, *([eave] if h0 < eave < h1 else []), *(q for x in holes for q in x[2:] if h0 < q < h1)}); Q, U = [], []
    for b, t in zip(e[:-1], e[1:]):
        for s0, s1 in spans(f, lim, holes, b + 1e-6, t - 1e-6): l, r = lim(t - 1e-6); r = max(l, r); q = [(s0, b), (s1, b), (min(max(s1, l), r), t), (min(max(s0, l), r), t)]; Q.append([(*w, out) for w in q]); U.append(q)
    f.quads(Q, U, m)


def clap(f, lim, h0, h1, holes, m, e=.16, miss=.012, lean=.020):
    """Clapboards, each a board of its own; one here and there is gone or broken off."""
    r = f.rng; n = max(1, int(round((h1 - h0) / e))); e = (h1 - h0) / n; Q, U = [], []; f.rows = (h0, e, lean)
    for k in range(n):
        b, t = h0 + k * e, h0 + (k + 1) * e; l, g = lim(t - 1e-6)
        if g < l: l = g = (l + g) / 2
        for s0, s1 in spans(f, lim, holes, b + 1e-6, t - 1e-6):
            x = s0
            while x < s1 - .01:
                y = x + r.uniform(2.0, 4.2); y = s1 if s1 - y < .7 else y; row, du, j, fall = int(r.integers(16)), .4 * int(r.integers(10)), lean + r.normal(0, .0022), 0.0; q = r.random(); z = y
                if q < miss and y - x < 3.4: x = y; continue
                if q < 2 * miss: z = x + (y - x) * r.uniform(.35, .7)
                elif q < 2.8 * miss: fall = r.uniform(.03, .07)
                c = np.linspace(x + .0015, z - .0015, max(1, int((z - x) / 1.3)) + 1); d = -fall * (c - x) / (z - x); T = np.clip(c, l, g)
                for i in range(len(c) - 1): a0, a1, d0, d1 = c[i], c[i + 1], d[i], d[i + 1]; Q += [[(a0, b + d0, j), (a1, b + d1, j), (T[i + 1], t + d1, .004), (T[i], t + d0, .004)], [(a0, b + d0, 0), (a1, b + d1, 0), (a1, b + d1, j), (a0, b + d0, j)]]; v0, v1, v2 = VG(row, 0), VG(row, 1), VG(row, -.13); U += [[(a0 + du, v0), (a1 + du, v0), (T[i + 1] + du, v1), (T[i] + du, v1)], [(a0 + du, v2), (a1 + du, v2), (a1 + du, v0), (a0 + du, v0)]]
                x = y
    f.quads(Q, U, m, True)


def batten(f, lim, h0, h1, holes, m, w=.21):
    """Upright boards with laths over the joints."""
    half = lim(h0)[1]; e = sorted({-half, half, *(q for x in holes for q in x[:2])}); r = f.rng; Q, U = [], []; top = lambda a: next((h for h in np.arange(h1, h0, -.02) if lim(h)[1] >= abs(a) - .02), h0); f.rows = None
    for x0, x1 in zip(e[:-1], e[1:]):
        n = max(1, int(round((x1 - x0) / w))); xs = np.linspace(x0, x1, n + 1)
        for a0, a1 in zip(xs[:-1], xs[1:]):
            c = (a0 + a1) / 2; row, du, o = int(r.integers(16)), .4 * int(r.integers(10)), .012 + r.normal(0, .003); cut = sorted([q[2:] for q in holes if q[0] < c < q[1]]); y = h0 - r.uniform(0, .06)
            for lo, hi in [*cut, (None, None)]:
                t0, t1 = (top(a0), top(a1)) if lo is None else (lo, lo)
                if min(t0, t1) - y > .03:
                    hs = np.linspace(0, 1, 4 if y < 1 else 2)
                    for g0, g1 in zip(hs[:-1], hs[1:]): z = [y + (t0 - y) * g0, y + (t1 - y) * g0, y + (t1 - y) * g1, y + (t0 - y) * g1]; Q.append([(a0 + .003, z[0], o), (a1 - .003, z[1], o), (a1 - .003, z[2], o), (a0 + .003, z[3], o)]); U.append([(z[0] + du, VG(row, .06)), (z[1] + du, VG(row, .94)), (z[2] + du, VG(row, .94)), (z[3] + du, VG(row, .06))])
                    if r.random() > .05: f.stick(a0, (y + min(t0, t1)) / 2, o + .012, .055, min(t0, t1) - y - .01, .024, m)
                y = hi
    f.quads(Q, U, m, True)


def window(f, a, h, w, hh, trim, state="", cols=3, rows=4):
    """Two sashes far back in the wall. state: letters b = panes broken out, n = one pasted over, x = boarded up."""
    r = f.rng; a0, a1, h0, h1 = a - w / 2, a + w / 2, h, h + hh; f.recess(a0, a1, h0, h1, .03, -.13, trim); d = -.075
    for x in (a0 - .055, a1 + .055): f.stick(x, h + hh / 2 - .01, .026, .11, hh + .10, .034, trim)
    f.stick(a, h1 + .075, .034, w + .30, .15, .05, trim); f.stick(a, h1 + .165, .055, w + .36, .035, .10, trim); f.stick(a, h0 - .035, .050, w + .32, .07, .15, trim); f.stick(a, h0 - .10, .022, w + .18, .07, .03, trim)
    for x in (a0 + .025, a1 - .025): f.stick(x, h + hh / 2, d, .05, hh, .05, trim)
    for y, t in ((h0 + .035, .07), (h1 - .025, .05), (h + hh / 2, .05)): f.stick(a, y, d + (.012 if y > h + hh / 2 - .01 else 0), w, t, .045, trim)
    cw, ch = w / cols, hh / rows; broken = set(r.choice(cols * rows, max(1, int(cols * rows * (.42 if "bb" in state else .2))), replace=False).tolist()) if "b" in state else set()
    for k in range(1, cols): f.stick(a0 + k * cw, h + hh / 2, d - .004, .024, hh, .026, trim)
    for k in range(1, rows):
        if k * 2 != rows: f.stick(a, h0 + k * ch, d - .004, w, .024, .026, trim)
    if broken or "x" in state: f.recess(a0, a1, h0, h1, d - .03, -.75, "Stage_Black", "Stage_Black")
    for k in range(cols * rows):
        i, j = k % cols, k // cols; x0, y0 = a0 + i * cw, h0 + j * ch; q = 8 if "n" in state and k == cols + 1 else int(r.choice([0, 1, 2, 3, 4, 6, 7, 9, 10, 11, 12, 13, 14, 15])); u0, v0 = q % 4 / 4 + .004, 1 - (q // 4 + 1) / 4 + .004; t = r.normal(0, .0045, 3); P = np.array([(x0, y0), (x0 + cw, y0), (x0 + cw, y0 + ch), (x0, y0 + ch)]); o = d - .016 + np.array([-t[0] - t[1], t[0] - t[1], t[0] + t[1], -t[0] + t[1]]); uv = np.array([(u0, v0), (u0 + .242, v0), (u0 + .242, v0 + .242), (u0, v0 + .242)])
        if k not in broken: f.quads([np.column_stack([P, o])], [uv], "Stage_Pane"); continue
        for g in range(4):      # what still sits in the putty
            if r.random() < .30: continue
            b, c = P[g], P[(g + 1) % 4]; m = P.mean(0); s0, s1 = r.uniform(0, .25), r.uniform(.6, 1); tip = (b + c) / 2 + (m - (b + c) / 2) * r.uniform(.25, .95) + (c - b) * r.uniform(-.25, .25); A, B = b + (c - b) * s0, b + (c - b) * s1; T = np.array([A, B, tip]); f.p.add(f.at(T[:, 0], T[:, 1], d - .016), [[0, 2, 1]], [((T - P[0]) / (cw, ch) * .242 + (u0, v0))[[0, 2, 1]]], "Stage_Pane")
    if "x" in state:
        for k in range(int(hh / .24)): f.stick(a + r.normal(0, .05), h0 + .13 + k * .245, .055, w + r.uniform(.16, .34), .19, .024, "Stage_ShedGrey", r.normal(0, 3.2))


def door(f, a, w, hh, h0, kind, m, slot):
    """kind: slide (on an iron track, slot metres open), swing (two leaves with strap hinges), hatch (the same up in the gable)."""
    a0, a1, h1 = a - w / 2, a + w / 2, h0 + hh; f.recess(a0, a1, h0, h1, .0, -1.2, "Stage_Black", "Stage_Black"); r = f.rng; n = max(2, int(round(w / .205))); b = w / n
    trim = m if kind != "hatch" else "Stage_ShedGrey"
    if kind == "slide":
        c = a - slot; o = .085; f.stick(a, h1 + .12, .035, w + .5, .24, .07, "Stage_ShedGrey"); L = w * 1.9 + .2; f.box(a - w * .45, h1 + .16, .115, (L, .07, .014), "Stage_ShedIron"); [f.box(a - w * .45 + q * (L / 2 - .02), h1 + .16, .105, (.05, .13, .05), "Stage_ShedIron") for q in (-1, 1)]
        for k in range(n): f.stick(c - w / 2 - .05 + (k + .5) * (w + .10) / n, h0 + hh / 2 + r.normal(0, .008), o, (w + .10) / n - .006, hh + .02, .032, m)
        for y in (.22, hh * .52, hh - .22): f.stick(c, h0 + y, o + .030, w + .04, .17, .030, m)
        for y0, y1 in ((.22, hh * .52),): q = math.degrees(math.atan2(y1 - y0 - .17, w)); f.stick(c, h0 + (y0 + y1) / 2, o + .026, math.hypot(w, y1 - y0 - .17) - .14, .13, .026, m, q)
        for x in (-.36 * w, .36 * w): f.box(c + x, h0 + hh + .02, o + .052, (.065, .50, .012), "Stage_ShedIron"); f.p.lathe(f.at(c + x, h1 + .235, .075), ((.0, 0), (.075, .002), (.085, .012), (.075, .03), (.03, .05), (.0, .052)), "Stage_ShedIron", 10, f.n)
        f.box(c + w / 2 - .12, h0 + 1.15, o + .055, (.05, .34, .03), "Stage_ShedIron"); f.box(a1 + .10, h0 + 1.15, .05, (.10, .16, .05), "Stage_ShedIron"); return c
    for x in (a0 - .07, a1 + .07): f.stick(x, h0 + hh / 2, .030, .14, hh + .02, .05, trim)
    f.stick(a, h1 + .09, .036, w + .34, .18, .06, trim)
    for sgn in (-1, 1):
        ajar = slot if sgn > 0 else 0.0; c = a + sgn * w / 4; k0 = 0 if sgn < 0 else n // 2 + n % 2
        for k in range(k0, k0 + n // 2 + (n % 2) * (sgn < 0)): x = a0 + (k + .5) * b; f.stick(x, h0 + hh / 2 - .01 + r.normal(0, .006), .006 + ajar * .4 * abs(x - (a + sgn * w / 2)) / w, b - .007, hh - .03, .03, m)
        for y in (.16, .84):
            if ajar: continue
            f.stick(c, h0 + hh * y, .030, w / 2 - .06, .15, .026, m); f.box(a + sgn * (w / 4 + .06), h0 + hh * y, .050, (w * .40, .055, .010), "Stage_ShedIron"); f.box(a + sgn * (w / 2 - .01), h0 + hh * y, .052, (.05, .15, .022), "Stage_ShedIron")
    f.box(a, h0 + hh * .46, .055, (.34, .06, .02), "Stage_ShedIron"); f.box(a + .05, h0 + hh * .46 - .08, .062, (.07, .09, .03), "Stage_ShedIron"); return a


def mark(f, a0, a1, h0, h1, uv, over=.0035):
    """Paint or dirt out of the picture Marks, laid on the boards course by course."""
    u0, u1, v0, v1 = uv
    if f.rows is None: f.flat(a0, a1, h0, h1, .030, "Stage_Marks", uv); return
    b, e, lean = f.rows; Q, U = [], []; V = lambda y: v0 + (v1 - v0) * (y - h0) / (h1 - h0)
    for k in range(int((h0 - b) // e), int((h1 - b) // e) + 1):
        y0, y1 = max(h0, b + k * e), min(h1, b + (k + 1) * e); o = lambda y: lean + .0025 + over - (lean - .004) * (y - b - k * e) / e
        if y1 - y0 > .004: Q.append([(a0, y0, o(y0)), (a1, y0, o(y0)), (a1, y1, o(y1)), (a0, y1, o(y1))]); U.append([(u0, V(y0)), (u1, V(y0)), (u1, V(y1)), (u0, V(y1))])
    f.quads(Q, U, "Stage_Marks")


def run(f, a, h, w, l, cell): mark(f, a - w / 2, a + w / 2, h - l, h, (cell / 8 + .002, (cell + 1) / 8 - .002, .252, .498))


def footing(f, half, holes, top, deep=.09):
    """Rubble plinth in one or two courses, open at the doors."""
    S = [(-half - deep, half + deep)]
    for x0, x1, y0, y1 in holes:
        if y0 < top: S = [w for s0, s1 in S for w in ((s0, min(s1, x0)), (max(s0, x1), s1)) if w[1] - w[0] > .05]; f.p.box(f.at((x0 + x1) / 2, y0 / 2 - .20, .10), (x1 - x0, y0 + .40, .50), "Stage_Footing", f.R, .02, None, (.6, .4, 0), None, .004)
    for y0, y1 in ((-.42, top * .52), (top * .52, top)):
        for s0, s1 in S:
            x = s0
            while x < s1 - .03: l = f.rng.uniform(.45, 1.15); l = s1 - x if s1 - x - l < .3 else l; c = f.at(x + l / 2, (y0 + y1) / 2, deep / 2 - .02 + f.rng.normal(0, .006)); f.p.box(c, (l - .012, y1 - y0 - .010, deep + .06), "Stage_Footing", f.R, .018, None, tuple((f.dirt(x, y1 * .75) * (.8, .55, 0)).tolist()), None, .004); x += l


def roof(p, R, o, w, d, h, rise, m, sag, seed, felt, trim, ov=.34, eave=.42):
    """Two old slopes that have sunk between the gables. Returns the two eaves as rows of points."""
    b = d / 2; sl = math.hypot(b, rise); L = sl + eave; W = w / 2 + ov; edges = []; A, H = np.meshgrid(np.linspace(-W, W, 13), np.concatenate([[0, -.2], np.linspace(-1, -L, 6)]), indexing="ij"); r = np.random.default_rng(seed)
    dip = lambda a, q: -sag * (1 - (np.asarray(a) / W) ** 2) * (1 + .5 * np.sin(q / L * np.pi)) - .02 * noise(np.asarray(a) * .8 + seed, np.asarray(q, float) * 1.1, seed) * (np.asarray(q) < -.1)
    for s in (1, -1):
        n = R @ np.array([0, b, s * rise]) / sl; f = Face(p, o + R @ np.array([0, h + rise + .07, 0]), n, R @ np.array([0, rise, -s * b]) / sl, seed + s); y = np.array([0, 1.0, 0]); D = dip(A * s, H); P = f.at(A, H) + D[..., None] * y; U = np.stack([A + 2.3 * seed, H + 1.7 * seed], -1); wet = np.clip(.55 * step(.0, .8, noise(A * .8 + seed, H * .16, seed + 3)) + .3 * step(-L * .6, -L, H), 0, 1); moss = np.clip(.58 * step(.15, .9, noise(A * .55, H * .6 + seed, seed + 5)) + .35 * step(-L + .7, -L, H), 0, .8); C = np.stack([wet, moss, 0 * wet], -1)
        p.grid(P, U, m, C, smooth=True); p.grid(P - .07 * f.n, U, "Stage_ShedGrey", C * 0, smooth=False, flip=True); E = P[:, -1]; edges.append(E); u = A[:, 0]; F = np.stack([E + .012 * f.n, E - .16 * y], 1); row = np.stack([np.stack([u, np.full(len(u), VG(3, .95))], -1), np.stack([u, np.full(len(u), VG(3, .1))], -1)], 1); p.grid(F, row, trim, smooth=False)
        for k, i in ((0, 0), (-1, 1)):
            G = np.stack([P[k] + .015 * f.n, P[k] - .19 * y], 1); row = np.stack([np.stack([H[k], np.full(8, VG(6, .95))], -1), np.stack([H[k], np.full(8, VG(6, .1))], -1)], 1); [p.grid(G, row, trim, smooth=False, flip=g) for g in (False, True)]
        cap = np.stack([P[:, 0] + .03 * y, f.at(A[:, 0], np.full(13, -.17), .028) + D[:, 0][:, None] * y], 1); p.grid(cap, np.stack([np.stack([u, np.full(13, VG(9, .95))], -1), np.stack([u, np.full(13, VG(9, .05))], -1)], 1), "Stage_ShedGrey", smooth=False)
        if felt:
            for a in np.arange(-W + .06, W, (2 * W - .12) / round(2 * W / 1.15)): q = np.linspace(-.18, -L + .03, 5); q0, q1 = q[:-1], q[1:]; [f.stick(a + r.normal(0, .01), (t0 + t1) / 2, .012 + float(dip(a * s, (t0 + t1) / 2)) * b / sl, .05, t0 - t1 + .01, .022, "Stage_ShedTar", 0) for t0, t1 in zip(q0, q1) if r.random() > .07]
        f.drop = lambda a, q, s=s: float(dip(a * s, q)) * b / sl; f.L = L; edges.append(f)
    return edges[0], edges[2], edges[1], edges[3]


def patch(f, a, h, w, l, m, laths=True):
    """A mended place on a roof."""
    n = 3; A, H = np.meshgrid(np.linspace(a - w / 2, a + w / 2, 4), np.linspace(h, h - l, n), indexing="ij"); O = np.array([[f.drop(x, y) for y in H[0]] for x in A[:, 0]]) + .022; P = f.at(A, H, O); f.p.grid(P, np.stack([A + 1.3, H + .7], -1), m, np.tile([.25, .1, 0], (4, n, 1)), smooth=False)
    if laths: [f.stick(x, h - l / 2, f.drop(x, h - l / 2) + .035, .05, l + .06, .024, "Stage_ShedGrey", f.rng.normal(0, 1)) for x in (a - w / 2, a, a + w / 2)]; f.stick(a, h - l, f.drop(a, h - l) + .038, w + .1, .05, .024, "Stage_ShedGrey", f.rng.normal(0, .6))


def shed(p, cx, cz, w, d, h, yaw, rise, skin, trim, cover, seed, e=.16, turned=False, base=.40, sag=.12, gutters=(), look=("front", "left", "right"), wins={}, doors={}, felt=False, piles=False, wall=None, miss=.012):
    """A building. wins: side -> (a, sill, width, height, state), doors: side -> (a, width, height, kind, slot). The front looks along its own +z, the back is a plain sheet."""
    R = turn("y", yaw); o = np.array([cx, 0, cz], float); F = {}; ends = ("front", "back") if turned else ("left", "right")
    for k, (name, n, far_, wide) in enumerate((("front", (0, 0, 1), d / 2, w), ("back", (0, 0, -1), d / 2, w), ("right", (1, 0, 0), w / 2, d), ("left", (-1, 0, 0), w / 2, d))):
        n = np.array(n, float); f = F[name] = Face(p, o + R @ (n * far_), R @ n, seed=seed * 10 + k); half = f.half = wide / 2; top = f.top = h + rise if name in ends else h - max(0, 1.15 * sag - .04); f.eave = h      # the roof has sunk between the gables, and the wall ends under it
        lim = (lambda half: lambda y: (-half, half) if y <= h else (-half * (1 - (y - h) / rise), half * (1 - (y - h) / rise)))(half) if name in ends else (lambda half: lambda y: (-half, half))(half)
        W, D = wins.get(name, ()), doors.get(name, ()); low = .12 if not piles else base; holes = [(a - v / 2, a + v / 2, y, y + t) for a, y, v, t, _ in W] + [(q[0] - q[1] / 2, q[0] + q[1] / 2, q[5] if len(q) > 5 else low, (q[5] if len(q) > 5 else low) + q[2]) for q in D]; f.holes = holes
        if name not in look: sheet(f, lim, 0, top, h, [], skin, 0); continue
        sheet(f, lim, base - .1, top, h, holes, "Stage_RoofPaper", -.012); (batten if wall == "batten" else clap)(f, lim, base, top, holes, skin, *(() if wall == "batten" else (e, miss))) if wall != "shingle" else shingles(f, lim, base, top, h, holes, skin)
        for x in (-1, 1): f.stick(x * (half - .055 + .02), (base + h) / 2 - .02, .030, .15, h - base + .04, .036, trim)
        for s0, s1 in spans(f, lambda y: (-half - .03, half + .03), holes, base - .1, base): f.stick((s0 + s1) / 2, base - .02, .030, s1 - s0, .10, .07, trim)
        if piles: [p.box(f.at(x, base / 2 - .35, -.10), (.24, base + .7, .24), "Stage_Footing", f.R, .02, 1, (.95, .6, 0), None, .008) for x in np.linspace(-half + .15, half - .15, int(wide / 1.8) + 1)]; f.flat(-half + .55, half - .55, -.3, base, -.55, "Stage_Black")
        else: footing(f, half, holes, base)
        for a, y, v, t, state in W: window(f, a, y, v, t, trim if "g" not in state else "Stage_ShedGrey", state, 2 if v < .8 else 3, 4 if t > 1.0 else 2)
        for q in D: f.leaf = door(f, q[0], q[1], q[2], q[5] if len(q) > 5 else low, q[3], q[6] if len(q) > 6 else "Stage_ShedGrey", q[4])
    e0, e1, f0, f1 = roof(p, R @ turn("y", 90) if turned else R, o, d if turned else w, w if turned else d, h, rise, cover, sag, seed, felt, trim); F["slope"], F["slope2"] = f0, f1
    for name in gutters:        # an iron gutter that has sunk, and the pipe at its lower end
        f = F[name]; E = e0 if (e0.mean(0) - o) @ f.n > 0 else e1; k = len(E); t = np.linspace(-1, 1, k); G = E + f.n * .075 + np.array([0, 1.0, 0]) * (-.055 - .02 * t[:, None]); p.tube(G, .062, "Stage_ShedIron", 8); a = f.half - .16; g = min((G[0], G[-1]), key=lambda q: abs((q - f.o) @ f.r - a)); gh = g[1]; q0 = f.at(a, gh - .10, (g - f.o) @ f.n); p.tube([q0 + [0, .08, 0], q0 - [0, .10, 0], f.at(a, gh - .55, .10), f.at(a, gh - .75, .085), f.at(a, h * .5, .085), f.at(a, .55, .085), f.at(a, .28, .11), f.at(a, .16, .24)], .042, "Stage_ShedIron", 8)
        for y in (.9, h * .5, gh - 1.0): f.box(a, y, .065, (.15, .04, .11), "Stage_ShedIron")
        for q in np.linspace(-f.half + .4, f.half - .4, int(f.half * 1.4)): i = np.interp(q, *(lambda z: (np.sort(z), G[np.argsort(z), 1]))((G - f.o) @ f.r)); f.box(q, i - .01, (G[0] - f.o) @ f.n, (.025, .135, .135), "Stage_ShedIron")
    return F


def shingles(f, lim, h0, h1, eave, holes, m):
    """A wall of cedar shingles: flat, the courses are in the picture; narrow strips, so that dirt can lie on it."""
    f.rows = None; e = [h0, h0 + .3, h0 + .7, h0 + 1.3]; e = sorted({*e, eave, h1, *(q for x in holes for q in x[2:]), *np.arange(h0 + 2, h1, .8).tolist()}); Q, U = [], []
    for b, t in zip(e[:-1], e[1:]):
        for s0, s1 in spans(f, lim, holes, b + 1e-6, t - 1e-6):
            l, r = lim(t - 1e-6); n = max(1, int((s1 - s0) / .9)); c = np.linspace(s0, s1, n + 1); T = np.clip(c, l, max(l, r)); y = b - (.03 if b == h0 else 0)
            for i in range(n): q = [(c[i], y), (c[i + 1], y), (T[i + 1], t), (T[i], t)]; Q.append([(*v, .012) for v in q]); U.append(q)
    f.quads(Q, U, m, True)


low = lambda v: np.asarray(v, float) - [0, .03 + .01 * max(0, math.hypot(v[0], v[2]) - 14), 0]       # down onto the paving, which falls away from the yard


def pot(p, c, yaw, L=.82, W=.54, H=.40):
    """Lobster pot: laths over three bows, a net at both ends."""
    R = turn("y", yaw); c = np.asarray(c, float); f = Face(p, c, R @ np.array([0, 0, 1.0]), seed=int(abs(c[0] * 97 + c[1] * 31 + c[2] * 7)) + 5); t = np.linspace(0, np.pi, 7); bow = lambda x, k=1.0: np.array([c + R @ np.array([x, .03 + H * k * math.sin(q) ** .8, W / 2 * k * math.cos(q)]) for q in t])
    for x in (-L / 2, 0, L / 2): p.tube(bow(x), .014, "Stage_Wood", 4)
    for q in np.linspace(.12, np.pi - .12, 9): n = np.array([0, math.sin(q), math.cos(q)]); s = c + R @ np.array([0, .03 + (H + .012) * math.sin(q) ** .8, (W / 2 + .012) * math.cos(q)]); g = Face(p, s, R @ n, R @ np.array([0, n[2], -n[1]]), seed=int(q * 50) + f.seed); g.stick(0, 0, 0, L + .03, .036, .012, "Stage_Wood", g.rng.normal(0, .8), True)
    for z in (-W / 2 + .03, 0, W / 2 - .03): p.box(c + R @ np.array([0, .015, z]), (L, .03, .05), "Stage_Wood", R, 0, 0)
    for x in (-L / 2, L / 2): B = bow(x, .97); q = np.vstack([B, c + R @ np.array([x, .03, 0])]); u = np.column_stack([np.cos(t) * W / 2, np.sin(t) * H]); u = np.vstack([u, [0, 0]]); p.add(q, [[i, i + 1, 7] for i in range(6)] + [[i + 1, i, 7] for i in range(6)], [u[[i, i + 1, 7]] for i in range(6)] + [u[[i + 1, i, 7]] for i in range(6)], "Stage_Net")


def coil(p, c, r=.30, turns=5, n=(0, 1, 0), thick=.017):
    """Rope laid down in rings, or hung on a peg when n points out of a wall."""
    n = np.asarray(n, float); a = np.cross(n, [0, 1.0, 0] if abs(n[1]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a); q = np.linspace(0, 2 * np.pi * turns, turns * 14); g = np.random.default_rng(int(abs(c[0] * 53 + c[2] * 11))); k = q / (2 * np.pi); rr = r + .02 * np.sin(k * 2.4) + .012 * np.sin(q * .37); up = thick * (1 + 1.5 * (k % 3)); s = 1.25 if abs(n[1]) < .9 else 1.0; p.tube(np.asarray(c, float) + (rr * np.cos(q))[:, None] * a + (rr * np.sin(q) * s)[:, None] * b + up[:, None] * n, thick, "Stage_ShedRope", 5)


def net(f, a0, a1, h, drop, out=.17, seed=3, swags=3):
    """A net looped up over the pegs of a spar to dry: gathered into hanks at the pegs, thin between them, where its roped edge with the corks sags."""
    r = np.random.default_rng(seed); w = (a1 - a0) / swags; f.p.tube([f.at(a0 - .25, h + .03, out), f.at((a0 + a1) / 2, h, out), f.at(a1 + .3, h + .02, out)], .04, "Stage_Wood", 6); [f.box(a0 + k * w, h - .02, out / 2, (.05, .08, out + .10), "Stage_ShedIron") for k in range(swags + 1)]; long = [drop * r.uniform(.72, 1.0) for _ in range(swags + 1)]; belly = [r.uniform(.42, .58) for _ in range(swags)]
    X, T = np.meshgrid(np.linspace(0, swags, swags * 16 + 1), np.linspace(0, 1, 8), indexing="ij"); k = np.minimum(X.astype(int), swags - 1); x = X - k; near = np.abs(2 * x - 1); lo = np.take(long, k) * (1 - x) + np.take(long, k + 1) * x; foot = lo * (1 - np.take(belly, k) * near ** 2); top = .10 * (1 - near ** 2) * drop * .5; pull = .5 + (x - .5) * (1 + .55 * near ** 2 * T); A = a0 + (k + np.clip(pull, -.05, 1.05)) * w; fold = (.02 + .06 * T) * np.sin(X * 2 * np.pi * 4.5 + 1.5 * noise(X * 3, X * 0, seed)); P = f.at(A, h + .05 - top - (foot - top) * T, out + .05 + fold); U = np.stack([X * w * 1.5, -T * foot], -1); [f.p.grid(P, U, "Stage_Net", smooth=True, flip=g) for g in (False, True)]
    f.p.tube(P[::2, -1], .016, "Stage_ShedRope", 5); f.p.tube(P[::2, 0], .016, "Stage_ShedRope", 5)
    for j in range(swags + 1):      # the hanks
        for g in range(5): l = long[j] * r.uniform(.45, .68); t = np.linspace(0, 1, 7); f.p.tube(f.at(a0 + j * w + (g - 2) * .05 + .05 * np.sin(t * 5 + g * 2) * t, h + .07 - l * t, out + .05 + .02 * (g % 2) + .02 * np.sin(t * 7 + g)), .013 + .028 * np.sin(np.pi * np.clip(t * .85 + .1, 0, 1)) * r.uniform(.6, 1), "Stage_ShedRope", 5)
    for i in range(3, len(P) - 2, 5): f.p.lathe(P[i, -1] - .05 * f.r, ((.0, 0), (.034, .006), (.042, .05), (.034, .094), (.0, .10)), "Stage_Wood", 6, f.r)


def fishbox(p, c, yaw, seed, L=.80, W=.50, H=.27):
    """Box of salt fish with its lid nailed on: raw boards, stencilled on the lid and in front."""
    R = turn("y", yaw); c = np.asarray(c, float)
    for k, (n, d, l) in enumerate((((0, 0, -1), (0, 0, -W / 2), L), ((0, 0, 1), (0, 0, W / 2), L), ((-1, 0, 0), (-L / 2 + .022, 0, 0), W - .02), ((1, 0, 0), (L / 2 - .022, 0, 0), W - .02))):
        f = Face(p, c + R @ np.array(d), R @ np.array(n, float), seed=seed * 7 + k)
        for i in range(2): f.stick(f.rng.normal(0, .003), H * (i + .5) / 2, 0, l, H / 2 - .005, .018, "Stage_ShedGrey", f.rng.normal(0, .25))
        if k == 0: f.flat(-.31, .31, .092, .150, .0125, "Stage_Marks", (.402, .989, .1772, .2370)); [f.stick(x, H / 2, .015, .045, H - .03, .014, "Stage_ShedGrey", 0) for x in (-L / 2 + .03, L / 2 - .03)]
        if k > 1: f.flat(-.055, .055, .165, .195, .0125, "Stage_Black")
    f = Face(p, c + [0, H + .009, 0], (0, 1, 0), R @ np.array([0, 0, 1.0]), seed * 7 + 5); first = len(p.C)
    for i in (-1, 0, 1): f.stick(f.rng.normal(0, .004), i * W / 3, 0, L + .024, W / 3 - .006, .018, "Stage_ShedGrey", f.rng.normal(0, .3))
    for x in (-L / 2 + .05, L / 2 - .05): f.stick(x, 0, .016, .05, W - .03, .016, "Stage_ShedGrey", f.rng.normal(0, .6))
    p.C[first:] = [[.80, .12, 0]] * (len(p.C) - first); f.flat(-.29, .29, -.185, .185, .0125, "Stage_Marks", (0, .375, .002, .248))      # the rain stands on the lid


def heap(p, c, L, W, H, yaw, seed=5):
    """A net thrown down in folds, its head rope with the corks lying over it."""
    R = turn("y", yaw); c = np.asarray(c, float)
    def at(A, Q, up=0.0):
        m = 1 + .13 * np.sin(2 * A + seed) + .08 * np.sin(3 * A + 2.1 * seed) + .05 * np.sin(7 * A + seed); x, z = L / 2 * m * Q * np.cos(A), W / 2 * m * Q * np.sin(A); w = noise(x * 2.3, z * 2.3, seed + 1); fold = lambda k, q: np.clip(2.8 * np.abs(noise(x * k + 1.3 * w, z * k - 1.3 * w, q)), 0, 1) ** .7
        f = fold(3.0, seed + 2); y = (H * np.clip(1 - np.minimum(Q, 1) ** 3.2, 0, 1) ** .75 * (.66 + .62 * noise(x * 1.9 + 9, z * 1.9, seed)) + .105 * f + .035 * fold(7.5, seed + 3)) * np.clip((1.03 - Q) * 6, 0, 1); return np.stack([x, np.maximum(y, .006) + up, z], -1), f
    A, Q = np.meshgrid(np.linspace(0, 2 * np.pi, 73), np.linspace(0, 1, 19) ** .85); P, f = at(A, Q); lay = lambda P: np.stack([P[..., 0] + .5 * P[..., 1], P[..., 2] + .6 * P[..., 1]], -1); C = np.stack([np.clip(.92 - .75 * f, 0, 1), .8 * step(.78, 1.0, Q), 0 * Q], -1); p.grid(P @ R.T + c, lay(P), "Stage_Heap", C, flip=True)
    A, Q = np.meshgrid(np.linspace(0, 2 * np.pi, 41), (.90, 1.02, 1.24)); P = at(A, Q, .010)[0]; p.grid(P @ R.T + c, lay(P), "Stage_Net", flip=True); t = np.linspace(0, 1, 60); q = at(3.5 + 4.6 * t, 1.12 - 1.02 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) ** .7 + .10 * np.sin(9 * t), .016)[0] @ R.T + c; q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; p.tube(q, .0095, "Stage_Rope", 6)
    for i in range(3, 58, 4): d = q[i + 1] - q[i - 1]; p.lathe(q[i] + [0, .012, 0], ((.0, -.047), (.030, -.040), (.037, 0), (.030, .040), (.0, .047)), "Stage_Wood", 9, d)


def sign(p):
    """The firm's name in enamel over the arch: domed sheet on two iron bars, one corner bent off the wall, rust running down the brick."""
    k = math.radians(-.8); f = Face(p, (-3.30, 4.80, Z), (0, 0, -1), (math.sin(k), math.cos(k), 0), 9); a, h = (np.concatenate([[-w], np.linspace(-w, w, n), [w]]) for w, n in ((1.15, 17), (.37, 7))); A, H = np.meshgrid(a, h); rim = (np.abs(np.arange(len(a)) - (len(a) - 1) / 2) > len(a) / 2 - 1)[None] | (np.abs(np.arange(len(h)) - (len(h) - 1) / 2) > len(h) / 2 - 1)[:, None]
    out = .046 + .012 * (1 - (A / 1.15) ** 2) * (1 - (H / .37) ** 2) + .075 * np.clip((-A / 1.15 - H / .37 - 1.40) / .60, 0, 1) ** 1.6 - .020 * rim; p.grid(f.at(A, H, out), np.stack([(A + 1.15) / 2.3, (H + .37) / .74], -1), "Stage_Sign")
    for x in (-1.05, 0, 1.05): f.p.box(f.at(x, 0, .015), (.045, .86, .026), "Stage_OldIron", f.R, .003, 1, (.45, 0, 0), (0, 0)); [p.lathe(f.at(x, y, .043), ((.013, 0), (.013, .005), (.008, .010), (.0, .011)), "Stage_OldIron", 8, (0, 0, -1)) for y in (-.285, .285) if (x, y) != (-1.05, -.285)]
    for x, w, l, c in ((-1.05, .20, .66, 1), (.02, .13, .42, 0), (1.05, .16, .55, 2)): f.flat(x - w / 2, x + w / 2, -.36 - l, -.36, .004, "Stage_Marks", (c / 8 + .002, (c + 1) / 8 - .002, .252, .498))


def wire(p):
    """Electric light came late to the cannery: a wire on porcelain under the string course, down an iron pipe to the switch."""
    own = np.random.default_rng(23); xs = 2.90 - np.arange(14) * 1.86 + own.normal(0, .07, 14); xs[0] = 2.90; ys = 5.52 + own.normal(0, .012, 14); zi, zw = Z - .135, Z - .135 - .044; path = []
    for x, y in zip(xs, ys):
        p.box((x, y - .055, Z - .004), (.050, .13, .008), "Stage_OldIron", None, 0, 1, (.35, 0, 0), (0, 0)); p.tube([(x, y - .085, Z - .004), (x, y - .088, Z - .10), (x, y - .078, zi + .008), (x, y - .055, zi), (x, y - .01, zi)], .0095, "Stage_OldIron", 6)
        p.lathe((x, y - .045, zi), ((.024, .010), (.046, .0), (.050, .012), (.044, .036), (.031, .046), (.030, .058), (.044, .070), (.040, .094), (.0, .104)), "Stage_Porcelain", 10)
    for i in range(13): u = np.linspace(0, 1, 11)[:-1]; s = .085 + .06 * own.random(); path += [(xs[i] + (xs[i + 1] - xs[i]) * q, ys[i] + (ys[i + 1] - ys[i]) * q + .007 - 4 * s * q * (1 - q), zw) for q in u]
    X = 3.30; path = [(X - .012, 5.265, Z - .20), (X - .016, 5.225, Z - .222), (X - .05, 5.205, Z - .222), (X - .16, 5.26, Z - .205), (X - .29, 5.41, Z - .19)] + path + [(xs[-1], ys[-1] + .007, zw)]; p.tube(path, .0098, "Stage_Cable", 5)
    g = .0225; b = Z - .046; pipe = np.array([(X, 5.27, Z - .205), (X, 5.315, Z - .195), (X, 5.345, Z - .16), (X, 5.355, Z - .115), (X, 5.335, Z - .070), (X, 5.29, b - .004), (X, 5.23, b), (X, 3.4, b), (X, 1.70, b)]); p.tube(pipe, g, "Stage_Iron", 12); p.tube([(X, 1.36, b), (X, .90, b), (X, .84, b + .004), (X, .805, b + .020), (X, .795, Z + .01)], g, "Stage_Iron", 12)
    p.lathe((X, 5.275, Z - .205), ((.0, .0), (.030, .0), (.036, -.0), (.036, .034), (.026, .046)), "Stage_OldIron", 12, (0, 1, 0))
    for y in (4.72, 3.02): p.lathe((X, y, b), ((.021, -.036), (.0305, -.034), (.0315, .034), (.021, .036)), "Stage_OldIron", 12)
    for y in (5.08, 3.85, 2.45, 1.18, 1.85): p.lathe((X, y, b), ((.022, -.014), (.0265, -.013), (.0265, .013), (.022, .014)), "Stage_OldIron", 12); [p.box((X + q * .050, y, Z - .006), (.050, .027, .012), "Stage_OldIron", None, .002, 0, (.55, 0, 0), (0, 0)) for q in (-1, 1)]
    p.box((X, 1.53, Z - .062), (.25, .34, .115), "Stage_Iron", None, .012); p.box((X, 1.53, Z - .127), (.272, .362, .018), "Stage_OldIron", None, .006, 1, (.22, 0, 0), (.3, .2)); p.box((X, 1.53, Z - .138), (.20, .29, .010), "Stage_OldIron", None, .005, 1, (.10, 0, 0), (.7, .9))
    for y in (1.42, 1.64): p.tube([(X - .137, y - .03, Z - .125), (X - .137, y + .03, Z - .125)], .010, "Stage_OldIron", 7)
    p.tube([(X + .125, 1.56, Z - .070), (X + .150, 1.56, Z - .070)], .017, "Stage_OldIron", 9); p.tube([(X + .150, 1.55, Z - .070), (X + .155, 1.62, Z - .085), (X + .157, 1.69, Z - .110)], .009, "Stage_OldIron", 7); p.lathe((X + .157, 1.685, Z - .108), ((.0, -.004), (.014, .002), (.016, .016), (.010, .030), (.0, .033)), "Stage_Cable", 9)


def schooner(p, c, yaw, L, B, masts, seed, near=True):
    """A fishing vessel laid up for the winter. s runs from her stern forwards, y up, t across; masts: (s, height of the crosstrees, of the masthead, of the topmast or 0, length of the boom)."""
    g = np.random.default_rng(seed); R = turn("y", yaw) @ turn("x", g.uniform(.6, 1.2)); c = np.asarray(c, float); c = c - R @ np.zeros(3); W = lambda s, y, t: c + np.stack(np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float), np.asarray(t, float)), -1) @ R.T; ramp = lambda x: np.clip(x, 0, 1)
    half = lambda s: B / 2 * np.maximum(np.where(s < .45 * L, 1 - .40 * ramp((.45 - s / L) / .45) ** 2.2, 1 - ramp((s / L - .45) / .55) ** 2.4), .012); rail = lambda s: 1.32 + .42 * ramp((.40 - s / L) / .40) ** 2 + 1.35 * ramp((s / L - .40) / .60) ** 2; line = lambda a, b, r, m="Stage_Cable", n=4: p.tube(W(*np.array([a, b], float).T), r, m, n)
    S = L * np.linspace(0, 1, 25 if near else 11); skin = lambda d, o=0.0: (S - d * .45 * ramp((S / L - .72) / .28) ** 1.5 + d * .5 * ramp((.18 - S / L) / .18), rail(S) - d, half(S) * np.interp(d, (0, .6, 1.2, 2.2, 3.0), (.975, 1, .985, .90, .70)) + o); wet = lambda P, v=.45: np.tile([v, 0, 0], (*P.shape[:2], 1))
    def sheet(rows, m, v, flip, smooth=True): P = np.stack(rows); p.grid(P, np.stack(np.broadcast_arrays(S[None] + .4 * int(g.integers(10)), np.asarray(v, float)[:, None]), -1), m, wet(P), smooth, flip)
    for e in (-1, 1):
        put = lambda q: W(q[0], q[1], e * q[2]); D = (0, .16, .32, .48, .64, .78, 1.0, 1.25, 1.6, 2.1, 2.7)
        for i in range(len(D) - 1): i != 4 and sheet([put(skin(D[i + 1])), put(skin(D[i]))], "Stage_ShedTar", VG(int(g.integers(16)), (0, 1)), e > 0)
        if near: sheet([put(skin(.165, .006)), put(skin(.115, .006))], "Stage_TrimBone", VG(int(g.integers(16)), (.2, .5)), e > 0)
        sheet([put(skin(.78)), put(skin(.77, .055)), put(skin(.65, .055)), put(skin(.64))], "Stage_ShedTar", VG(int(g.integers(16)), (0, .1, .9, 1)), e > 0, False); y, b = rail(S), half(S); sheet([W(S, y - .01, e * (b + .06)), W(S, y + .065, e * (b + .06)), W(S, y + .065, e * np.maximum(b - .17, 0)), W(S, y - .01, e * np.maximum(b - .17, 0))], "Stage_ShedGrey", VG(int(g.integers(16)), (0, .2, .8, 1)), e > 0, False)
        sheet([W(S, y - .64, e * np.maximum(b - .12, 0)), W(S, y, e * np.maximum(b - .12, 0))], "Stage_ShedGrey", (0, .64), e < 0)
    P = np.stack([W(S, rail(S) - .62, -half(S)), W(S, rail(S) - .62, half(S))]); p.grid(P, np.stack([np.stack([S, k * half(S)], -1) for k in (-1, 1)]), "Stage_ShedGrey", wet(P)); P = np.stack([W(*(np.full(2, q[0]) for q in skin(d)[:2]), skin(d)[2][0] * np.array([-1, 1])) for d in (2.7, 1.6, .78, 0)]); p.grid(P, np.stack([np.stack([skin(d)[2][0] * np.array([-1, 1]), np.full(2, -d)], -1) for d in (2.7, 1.6, .78, 0)]), "Stage_ShedTar", wet(P), False, True)
    p.tube(W(*np.array([(L - 1.6, rail(L) - .22, 0), (L + 1.5, rail(L) + .25, 0), (L + 4.9, rail(L) + .85, 0)]).T), (.17, .15, .08), "Stage_Wood", 9); heads = []
    for j, (s0, hounds, head, top, lb) in enumerate(masts):
        m = lambda y, a=0.0, t=0.0: (s0 - .034 * (y - .5) + a, y, t); y = np.array([.4, 2.4, hounds * .6, hounds - .35, hounds, hounds + .06, head]); p.tube(W(*np.array([m(v) for v in y]).T), (.17, .178, .160, .142, .138, .098, .088), "Stage_Wood", 10); heads.append((m(hounds + .1), m(head - .1)))
        for t in (-.15, .15): p.box(W(*m(hounds, .10, t)), (1.0, .13, .075), "Stage_Wood", R, .012, 0, shift=(j, .3))
        for a in (-.26, .30): q = np.linspace(-1.05, 1.05, 7); p.tube(W(m(hounds)[0] + a - .10 * q ** 2, hounds + .10, q), .042, "Stage_Wood", 6)
        p.box(W(*m(head - .10, .13)), (.50, .11, .20), "Stage_Iron", R, .02)
        if top: p.tube(W(*np.array([m(v, .27) for v in (hounds - .12, head, (head + top) / 2, top)]).T), (.085, .085, .070, .036), "Stage_Wood", 8); p.lathe(W(*m(top, .27)), ((.036, 0), (.07, .02), (.07, .05), (.0, .08)), "Stage_Wood", 8, R @ np.array([0, 1.0, 0])); [line(m(top - .2, .27), (m(hounds)[0] - .3, hounds + .1, e * 1.0), .011) for e in (-1, 1)]
        for e in (-1, 1):      # four shrouds on deadeyes, the ratlines of tarred line
            foot = np.array([(s0 - .12 - .50 * i, rail(s0 - .12 - .50 * i) - .05, e * (half(s0 - .12 - .50 * i) + .10)) for i in range(4)]); up = np.array([m(hounds + .05, -.05 * i, e * .13) for i in range(4)])
            for a, b in zip(foot, up): line(a, b, .018, n=5)
            if near: n = np.linalg.norm(up - foot, axis=1)[:, None]; [p.lathe(W(*(a + (b - a) * k / l)), ((.0, -.04), (.078, -.02), (.078, .02), (.0, .04)), "Stage_Cable", 7, R @ np.array([0, 0, 1.0])) for k in (.24, .74) for a, b, l in zip(foot, up, n)]; [line(a + (b - a) * .28 / l, a + (b - a) * .70 / l, .034, n=5) for a, b, l in zip(foot, up, n)]; f = foot + (up - foot) * .92 / n; line(f[0] + (f[0] - f[3]) * .05, f[3] - (f[0] - f[3]) * .05, .020, n=5)
            for h in np.arange(1.30 if near else 5.8, hounds - 2.2, .41): k = (h + g.normal(0, .02)) / (hounds - rail(s0)); q = foot + (up - foot) * k; q[1:3, 1] -= .012; p.tube(W(*q.T), .0095, "Stage_Cable", 3)
        if near:
            yb = 2.42 + .10 * j; a, b = np.array(m(yb, -.30)), np.array(m(yb + .42, -lb)); p.tube(W(*np.array([a + (b - a) * k for k in (0, .5, 1.06)]).T), (.105, .115, .070), "Stage_Wood", 9); furl(p, W, a, a + (b - a) * .90, seed * 10 + j)
            u, v = np.array(m(yb + .80, -.22)), a + (b - a) * .84 + [0, .56, 0]; p.tube(W(*np.array([u, (u + v) / 2, v]).T), (.085, .080, .050), "Stage_Wood", 8); line(m(hounds + .25, -.12), u + (v - u) * .02, .014); [line(m(head - .1 - .35 * i, -.10), u + (v - u) * k, .012) for i, k in enumerate(((.80, .48), (.50, .25))[j])]; j or [line(m(hounds + .1, -.1, e * .12), b + [.4, .06, e * .06], .010) for e in (-1, 1)]      # no lines to the end of the fore boom: they would run into the head of whoever is portrayed before the gap
            for i in range(5): t = np.linspace(0, 2 * np.pi, 11); y = yb + .92 + .07 * i; p.tube(W(m(y)[0] + .215 * np.cos(t), y + .02 * np.cos(t + i), .215 * np.sin(t)), .021, "Stage_Wood", 3)
    line(heads[0][1], heads[1][1], .014); line(heads[1][0], (L + 1.4, rail(L) + .30, 0), .017); line(heads[1][1], (L + 4.7, rail(L) + .86, 0), .015); masts[0][3] and line((masts[0][0] - .4, masts[0][3] - .6, 0), heads[1][1], .010)
    if not near: return
    # galley house behind the foremast, with stove pipe and one port light; dories nested on deck
    s1, w, h, y = masts[1][0] - 3.4, 2.5, 1.02, float(rail(masts[1][0] - 3.4)) - .62; p.box(W(s1, y + h / 2, 0), (3.1, h, w), "Stage_ShedGrey", R, .02, shift=(1.2, .7)); p.box(W(s1, y + h + .035, 0), (3.36, .075, w + .24), "Stage_RoofPaper", R, .02, shift=(.4, .9)); p.tube(W(*np.array([(s1 + .75, y + h, .55), (s1 + .75, y + h + .50, .55), (s1 + .74, y + h + .66, .55)]).T), (.075, .075, .072), "Stage_ShedIron", 10); p.lathe(W(s1 + .74, y + h + .64, .55), ((.072, 0), (.125, .02), (.115, .05), (.03, .13), (.0, .135)), "Stage_ShedIron", 10, R @ np.array([0, 1.0, 0]))
    for a in (-.85, .55): p.box(W(s1 + a, y + h * .70, w / 2 + .012), (.40, .24, .03), "Stage_Black", R, .01); p.box(W(s1 + a, y + h * .70 + .145, w / 2 + .02), (.48, .05, .05), "Stage_TrimBone", R, .008, shift=(.4, .3)); p.box(W(s1 + a, y + h * .70 - .145, w / 2 + .02), (.48, .05, .05), "Stage_TrimBone", R, .008, shift=(.8, .55))
    for t, n in ((.95, 3), (-.95, 2)):
        for k in range(n): dory(p, lambda s, y, z: W(s, y, z), (masts[0][0] + 3.6 + g.normal(0, .05), float(rail(12.0)) - .60 + .19 * k, t), k == n - 1)


def dory(p, W, c, top, l=4.9, w=1.42, h=.54):
    q = np.linspace(-1, 1, 13); b = w / 2 * (1 - np.abs(q) ** 2.4); y = h + .30 * np.abs(q) ** 2.2; low = .07 * q ** 2; U = lambda P, v: np.stack(np.broadcast_arrays(q[None] * l / 2, np.asarray(v)[:, None]), -1); wet = np.tile([.5, 0, 0], (3, 13, 1)); f = np.array([.52, .80, 1.0]); H = np.array([0, .52, 1.0]); s = q * l / 2
    for e in (-1, 1):
        P = np.stack([W(c[0] + s * (.90 + .10 * v), c[1] + low + (y - low) * v, c[2] + e * b * k) for k, v in zip(f, H)]); p.grid(P, U(P, VG(4, (0, .5, 1))), "Stage_ShedPaint", wet, flip=e > 0); p.tube(W(c[0] + s, c[1] + y, c[2] + e * (b + .012)), .025, "Stage_ShedGrey", 3)
        if top: P = np.stack([W(c[0] + s * (.88 + .10 * v), c[1] + .03 + low + (y - low) * v, c[2] + e * np.maximum(b * k - .03, 0)) for k, v in zip(f, H)]); p.grid(P, U(P, VG(9, (0, .5, 1))), "Stage_ShedGrey", wet, flip=e < 0)


def furl(p, W, a, b, seed):
    """A sail bundled on its boom a-b: thick at the mast, thin at the end, long folds with creases between them, pressed in where it is lashed."""
    g = np.random.default_rng(seed); l = np.linalg.norm(b - a); u = np.linspace(0, l, int(l * 6.4)); tie = np.arange(.55, l - .2, 1.05); tie = tie + g.normal(0, .13, len(tie)); t = np.linspace(0, 2 * np.pi, 14); T, Q = np.meshgrid(t, u); pinch = np.exp(-((Q[..., None] - tie) / .13) ** 2).max(-1); end = np.clip(np.minimum(Q + .06, l - Q + .02) / .30, 0, 1) ** .5; size = (.37 - .13 * Q / l) * end; w = lambda k, i: 1.7 * noise(Q * k, 0 * Q + 4 * i, seed + i)
    k = size * (1 + .10 * noise(Q * 1.0, 0 * Q, seed)) * (1 - .13 * pinch) * (.80 + .22 * np.abs(np.sin(1.5 * T + w(.55, 1))) + .13 * np.abs(np.sin(2.5 * T + w(.8, 2))) + .10 * noise(Q * 1.6 + np.cos(T), np.sin(T) + 7, seed + 3)); sag = .07 * (1 - pinch) * np.clip(-np.sin(T), 0, 1) * end * (1 + noise(Q * 1.2, 0 * Q + 9, seed + 4)); f = Q / l; at = lambda f, y, z: W(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f + y, a[2] + (b[2] - a[2]) * f + z); mid = .06 + size
    P = at(f, mid + k * np.sin(T) - sag, .66 * k * np.cos(T)); n = np.cross(P[21, 3] - P[20, 3], P[20, 4] - P[20, 3]); p.grid(P, np.stack([Q, T * .3], -1), "Stage_Sail", flip=bool(n @ (P[20, 3] - P[20, :-1].mean(0)) < 0))
    for v in tie: i = int(np.argmin(np.abs(u - v))); p.tube(at(np.full(11, v / l), mid[i, 0] + (k[i, 0] * .98 + .02) * np.sin(t[:11] / t[10] * 2 * np.pi), (.68 * k[i, 0] + .02) * np.cos(t[:11] / t[10] * 2 * np.pi)), .014, "Stage_ShedRope", 3)


def far():
    """What stands in the fog beyond the yard: the sheds of a port that still works a little, a chimney, masts."""
    p = Piece("Far"); kept = len(SOLID)
    # the roof of the cannery behind its parapet, with vents and a stove pipe; the game's camera sees it when she stands at the wall
    c, k = math.cos(math.radians(30)), math.sin(math.radians(30)); top = lambda x, s, up=0.0: np.array([x, 8.2 + s * k + up * c, Z + .1 + s * c - up * k]); a = np.linspace(-20, XW + .3, 27); s = np.linspace(0, 8.0, 9); A, S = np.meshgrid(a, s, indexing="ij")
    p.grid(np.array([[top(q, w) for w in s] for q in a]), np.stack([A, S], -1), "Stage_RoofPaper", np.stack([.6 * step(0, .8, noise(A * .8, S * .2, 91)), .5 * step(.2, .9, noise(A * .5, S * .6, 92)), 0 * A], -1), smooth=False, flip=True); g = Face(p, top(-7, 0), [0, c, -k], [0, k, c], 77)
    for q in np.arange(-12.9, 12.9, 1.18): g.stick(q, 4.0, .012, .05, 8.0, .022, "Stage_ShedTar")
    for q in (2.6, -3.4, -9.6): p.box(top(q, 3.4, .30), (1.1, .60, 1.5), "Stage_ShedGrey", turn("x", -30), .01, 0); p.box(top(q, 3.4, .64), (1.3, .07, 1.7), "Stage_Iron", turn("x", -30), .01)
    p.tube([top(.3, 1.9, -.2), top(.3, 1.9) + [0, .7, 0], top(.3, 1.9) + [0, 1.5, 0]], .13, "Stage_Iron", 14); p.lathe(tuple(top(.3, 1.9) + [0, 1.5, 0]), ((.13, 0), (.13, .10), (.27, .12), (.0, .30)), "Stage_Iron", 16)
    paint, tar, bare, cedar = ("Stage_Shed" + q for q in ("Paint", "Tar", "Grey", "Shingle")); slate, brown, bone = ("Stage_Trim" + q for q in ("Slate", "Brown", "Bone")); wood, felt = "Stage_RoofShingle", "Stage_RoofPaper"
    # 1: the packing shed of Coffin & Sons, once bone white; the name across the front, the ice door half open
    F = shed(p, -19, -13, 14, 8, 4.6, 38, 2.6, paint, slate, wood, 11, e=.155, sag=.20, gutters=("front",), wins=dict(front=[(1.35, 1.20, 1.15, 1.50, ""), (4.25, 1.20, 1.15, 1.50, "b"), (-5.35, 1.20, 1.15, 1.50, "x")], right=[(-1.7, 1.25, 1.1, 1.4, ""), (1.7, 1.25, 1.1, 1.4, "n"), (0, 4.7, .75, .95, "b")], left=[(0, 4.7, .75, .95, "")]), doors=dict(front=[(-2.2, 2.5, 2.75, "slide", .75)]), miss=.016); f = F["front"]
    mark(f, -4.3, 4.3, 2.99, 4.166, (0, 1, .8633, 1)); f.flat(f.leaf - .72, f.leaf + .72, 1.72, 2.25, .1035, "Stage_Marks", (.636, .808, .767, .830))
    for x, y, w, l, q in ((-4.2, 3.0, .5, .8, 0), (-1.1, 3.0, .45, .7, 2), (.75, 1.13, .4, .6, 1), (1.98, 1.13, .35, .7, 3), (4.8, 1.13, .45, .65, 0), (3.6, 1.13, .3, .5, 2), (6.3, 4.45, 1.0, 2.6, 5), (3.0, 4.45, 1.2, 1.9, 4), (-6.2, 4.45, .9, 2.2, 4)): run(f, x, y, w, l, q)
    patch(F["slope"], 1.6, -2.2, 2.3, 1.25, cedar, False); patch(F["slope"], -4.6, -3.0, 1.2, 1.1, bare, False)
    q = f.at(2.8, 0, .55); yaw = 38; [pot(p, low(f.at(2.45 + x, y, .50 + z)), yaw + t) for x, y, z, t in ((0, 0, 0, 4), (.95, 0, .05, -5), (1.90, 0, -.03, 2), (.42, .44, 0, -3), (1.36, .44, .04, 6), (.9, .88, .02, 88))]; coil(p, low(f.at(-6.4, .02, .60)), .33, 5); coil(p, f.at(-6.55, 1.75, .06), .21, 4, f.n, .014)
    # a ventilator with louvres on its ridge
    o = np.array([-19, 7.0, -13.0]) + turn("y", 38) @ np.array([2.2, 0, 0]); R = turn("y", 38); p.box(o + [0, .35, 0], (1.3, 1.1, 1.3), bare, R, .01)
    for n in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)): g = Face(p, o + R @ (np.array(n, float) * .66), R @ np.array(n, float), seed=5); [g.stick(0, .22 + .13 * j, .02, 1.05, .10, .05, slate) for j in range(5)]; [g.stick(x, .48, .03, .13, .86, .06, slate) for x in (-.6, .6)]
    V = np.array([(-.95, .90, -.95), (.95, .90, -.95), (.95, .90, .95), (-.95, .90, .95), (0, 1.55, 0)]) @ R.T + o; p.add(V, [[1, 0, 4], [2, 1, 4], [3, 2, 4], [0, 3, 4], [0, 1, 2, 3]], [[(0, 0), (1.9, 0), (.95, 1.2)]] * 4 + [[(0, 0), (1.9, 0), (1.9, 1.9), (0, 1.9)]], wood)
    # 2: the net loft, tarred, its gable to the yard: beam and block over the hatch
    F = shed(p, -23, 1, 9, 9, 5.0, 85, 2.6, tar, bone, felt, 23, e=.18, turned=True, sag=.10, felt=True, wins=dict(front=[(-2.75, 1.25, 1.05, 1.35, "x"), (-2.35, 4.05, .95, 1.20, "b"), (2.45, 4.05, .95, 1.20, "")], left=[(-2, 1.4, 1.05, 1.35, ""), (2, 1.4, 1.05, 1.35, "b")], right=[(0, 1.4, 1.05, 1.35, "")]), doors=dict(front=[(1.35, 2.5, 2.65, "swing", 0), (0, 1.5, 1.85, "hatch", .5, 4.15)]), gutters=("left",)); f = F["front"]; tip = 7.0
    p.box(f.at(0, tip - .22, .55), (.20, .24, 2.3), bare, f.R, .012, 2); f.box(0, tip - .22, 1.64, (.22, .05, .06), "Stage_ShedIron"); b = f.at(0, tip - .62, 1.45); p.tube([f.at(0, tip - .33, 1.45), f.at(0, tip - .50, 1.45)], .014, "Stage_ShedIron", 6); [p.lathe(b + f.r * x, ((.0, -.03), (.13, -.03), (.13, .03), (.0, .03)), "Stage_Wood", 10, f.r) for x in (-.05, .05)]; p.tube([b + f.n * .10, f.at(.03, 4.2, 1.52), f.at(.06, 2.6, 1.40), f.at(.2, 1.15, .30), f.at(.25, 1.0, .08)], .014, "Stage_ShedRope", 5); p.tube([b - f.n * .10, f.at(-.02, 4.6, 1.36), f.at(-.03, 3.4, 1.35)], .014, "Stage_ShedRope", 5); p.tube([f.at(-.03, 3.4, 1.35), f.at(-.03, 3.27, 1.35), f.at(.05, 3.17, 1.35), f.at(.12, 3.25, 1.35)], .016, "Stage_ShedIron", 6)
    g = Face(p, f.at(0, 6.32, 0), f.n * math.cos(math.radians(65)) + f.up * math.sin(math.radians(65)), f.up * math.cos(math.radians(65)) - f.n * math.sin(math.radians(65)), 7); [g.stick((j - 3.5) * .27, -.28, .02, .26, .62, .025, bare, 0, True) for j in range(8)]; [f.stick(j * .85, 6.08, .24, .07, .07, .50, bare) for j in (-1, 1)]
    for x, y, w, l, q in ((.30, 2.45, .3, .7, 1), (2.45, 2.45, .3, .8, 2), (.0, 6.6, .5, .5, 3), (-1.95, 3.98, .4, .9, 0), (2.9, 3.98, .4, 1.0, 1), (-3.9, 4.9, .8, 1.8, 5)): run(f, x, y, w, l, q)
    mark(f, 1.62, 1.98, 1.35, 1.95, (6 / 8 + .01, 7 / 8 - .01, .255, .492), .055); crates = [(-3.45, 0, .62, 3, 0), (-3.42, .212, .60, -4, 0), (-3.50, .424, .64, 6, 0), (-2.55, 0, .66, -7, 0), (-2.50, .212, .62, 2, 0)]
    for x, y, z, t, b in crates: crate(p, low(f.at(x, y, z)), 85 + t, b)
    coil(p, f.at(3.7, 1.8, .06), .23, 5, f.n, .015)
    # 3: the fish house, cedar shingles gone silver; nets hung on its front
    F = shed(p, -9, -22, 12, 8, 5.4, 12, 2.4, cedar, brown, wood, 37, sag=.14, wall="shingle", gutters=("front",), wins=dict(front=[(-4.3, 3.65, 1.05, 1.25, ""), (-1.5, 3.65, 1.05, 1.25, "b"), (1.4, 3.65, 1.05, 1.25, ""), (4.3, 3.65, 1.05, 1.25, "x"), (-.9, 1.25, 1.05, 1.35, ""), (4.4, 1.25, 1.05, 1.35, "n")], right=[(0, 1.3, 1.05, 1.35, "")], left=[(0, 1.3, 1.05, 1.35, ""), (0, 3.7, 1.05, 1.25, "b")]), doors=dict(front=[(1.55, 1.5, 2.2, "swing", 0)])); f = F["front"]
    net(f, -5.15, -2.25, 3.05, 2.2); mark(f, .05, 3.40, 2.72, 3.29, (.053, .418, .767, .830)); [run(f, *q) for q in ((-4.75, 3.55, .4, .9, 0), (-1.0, 3.55, .4, 1.0, 2), (4.0, 3.5, .5, .8, 1), (5.6, 5.2, .8, 2.4, 4), (-5.7, 5.2, .7, 2.0, 5), (.2, 5.2, 1.0, 1.4, 4))]; [pot(p, low(f.at(3.0 + x, y, .55)), 12 + t) for x, y, t in ((0, 0, 3), (.95, 0, -4), (.5, .44, 5))]
    # 4: a shack on piles over the mud, upright boards, felt on the roof, its door left open
    F = shed(p, 7, -21, 11, 7, 4.4, -20, 2.2, bare, slate, felt, 41, base=.60, sag=.22, felt=True, wall="batten", piles=True, wins=dict(front=[(3.55, 1.75, 1.05, 1.25, "bb"), (-3.9, 1.75, 1.05, 1.25, "")], right=[(0, 1.75, 1.05, 1.25, "")], left=[(0, 1.75, 1.05, 1.25, "x")]), doors=dict(front=[(-.4, 2.3, 2.5, "slide", 1.15)])); f = F["front"]
    for j in range(8): f.stick(-1.35 + .27 * j, .40, .85, .25, .05, 1.75, bare)
    for x in (-1.3, .6): p.box(f.at(x, .10, 1.45), (.18, .6, .18), "Stage_Footing", f.R, .02, 1, (.95, .7, 0)); p.box(f.at(x, .33, .85), (.10, .14, 1.7), bare, f.R, 0, 2)
    [pot(p, low(f.at(1.9 + x, y, .75 + z)), -20 + t) for x, y, z, t in ((0, 0, 0, 3), (.92, 0, .04, -6), (.45, .44, 0, 4), (.5, .88, .0, -80))]; coil(p, f.at(2.35, 2.2, .06), .24, 5, f.n); [run(f, *q) for q in ((3.1, 1.6, .35, .7, 1), (4.0, 1.6, .4, .8, 0), (5.1, 4.3, .7, 1.9, 5), (-1.6, 3.0, .5, .9, 2))]
    # 5 and 6 across the lane: seen from above by the camera of the game
    F = shed(p, 13, -7, 9, 7, 4.2, 88, 2.2, bare, bone, wood, 53, e=.17, sag=.16, look=("back", "left", "right"), gutters=("back",), wins=dict(back=[(-2.9, 1.25, 1.05, 1.35, "x"), (2.9, 1.25, 1.05, 1.35, "b")], right=[(-1.6, 1.25, 1.0, 1.3, ""), (1.6, 1.25, 1.0, 1.3, ""), (0, 4.35, .75, .9, "b")]), doors=dict(back=[(0, 1.9, 2.5, "swing", 0)])); f = F["back"]; [run(f, *q) for q in ((-3.2, 1.15, .4, .6, 1), (3.3, 1.15, .4, .7, 0), (4.1, 4.0, .7, 1.9, 5), (1.5, 4.0, .8, 1.4, 4))]
    patch(F["slope2"], -1.9, -1.4, 2.4, 1.0, cedar, False); patch(F["slope2"], 2.6, -2.9, 1.1, 1.0, bare, False); [crate(p, low(f.at(1.75 + x, y, .62)), 88 + t, 0) for x, y, t in ((0, 0, 86), (0, .212, 95), (.02, .424, 80), (.62, 0, 92))]; coil(p, low(f.at(-1.75, .02, .75)), .34, 6); [pot(p, low(f.at(-3.4 + x, y, .6)), 88 + t) for x, y, t in ((0, 0, 2), (0, .44, -5), (.9, 0, 6))]
    F = shed(p, 14, 7, 10, 8, 5.8, 80, 2.6, tar, brown, felt, 67, e=.18, sag=.12, felt=True, look=("back", "left", "right"), gutters=("back",), wins=dict(back=[(-3.4, 1.35, 1.05, 1.35, ""), (3.4, 1.35, 1.05, 1.35, "b"), (-3.4, 3.9, 1.0, 1.15, ""), (0, 3.9, 1.0, 1.15, "x"), (3.4, 3.9, 1.0, 1.15, "")], right=[(-2.2, 1.35, 1.05, 1.35, "x"), (2.2, 1.35, 1.05, 1.35, "")]), doors=dict(back=[(.2, 2.4, 2.7, "slide", .3)], right=[(0, 1.4, 1.75, "hatch", 0, 4.3)])); f = F["back"]; [run(f, *q) for q in ((-3.0, 3.8, .4, .9, 1), (3.0, 3.8, .4, 1.0, 0), (1.9, 3.0, .5, .9, 2), (4.5, 5.6, .8, 2.2, 4))]; patch(F["slope2"], 1.4, -1.6, 2.2, 1.4, bare, False)
    p.lathe((-15.5, 0, -19), ((.95, -.2), (.95, 1.2), (.84, 1.3), (.70, 7), (.60, 12), (.70, 12.15), (.74, 12.5), (.66, 12.9), (.45, 12.9), (.45, 12.2)), "Stage_Wall1", 16); [p.lathe((-15.5, y, -19), ((r + .012, -.04), (r + .02, -.035), (r + .02, .035), (r + .012, .04)), "Stage_ShedIron", 16) for y, r in ((3.5, .795), (6.0, .735), (8.6, .67), (10.8, .625))]
    # two schooners at the quay: the near one between the shack and the fish house, her masts to both sides of whoever stands before the gap; the other lies outside her, only her spars rise over the roof
    schooner(p, (-13.0, -.12, -30.3), 1.0, 27.5, 5.1, ((8.6, 12.6, 14.0, 19.8, 9.6), (18.3, 11.3, 12.9, 0, 6.2)), 3); schooner(p, (-6.4, -.12, -37.6), 176, 27.0, 5.0, ((8.2, 14.2, 15.8, 21.5, 9), (17.6, 13.4, 14.8, 19.5, 7)), 8, False)
    for x, l in ((-.6, 5.3), (4.75, 5.2)): p.box((x, .02, -25.80), (l, .30, .30), "Stage_ShedGrey", turn("y", .3 * l - 1.5), .02, None, (.6, .25, 0), (.4 * int(l * 3), .1), .006)
    # her line to the nearest bollard: three turns round its waist, then low over the stones and up to the rail
    e = np.array([1.4, -.05, -12.2]); a = np.linspace(0, 2 * np.pi * 2.75, 56); d = np.array([-1.35, 1.36, -27.85]); k0 = math.atan2(d[2] - e[2], d[0] - e[0]) + math.pi / 2; q = np.stack([e[0] + .143 * np.cos(k0 - a[::-1]), e[1] + .20 + .20 * a / a[-1] + .012 * np.sin(3 * a), e[2] + .143 * np.sin(k0 - a[::-1])], -1); u = np.linspace(0, 1, 34)[1:, None]; w = q[-1] + (d - q[-1]) * u; w[:, 1] -= 1.7 * u[:, 0] * (1 - u[:, 0]); w[:, 1] = np.maximum(w[:, 1], [low((x, y, z))[1] + .03 - y for x, y, z in w]); p.tube(np.vstack([q, w]), .020, "Stage_ShedRope", 6)
    del SOLID[kept:]; return p.object()      # nobody walks here, so nothing of it is solid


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
