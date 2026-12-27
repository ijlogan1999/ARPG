"""The weapons in the hand: sculpted as distance fields, one baked sheet each. Outside Unity: blender -b -P build.py -- [ids]

Frame of the hand socket: origin = the middle of the grip in the closed fist, +Y along the barrel, +Z the thumb side, +X the back
of the hand. The hands were fitted to these sizes: keep the grips where they are.
"""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "creatures"))
import bpy
import numpy as np
from mathutils import Vector
from crlib import core, flesh, mats, pipeline, textures
from crlib.quad import P

TEX = os.path.join(pipeline.REPO, "Assets", "Art", "Textures", "Weapons"); OUT = os.path.join(pipeline.REPO, "Assets", "Art", "Weapons"); DRY = os.environ.get("WP_DRY"); TEX = DRY or TEX  # WP_DRY=folder: pictures only, nothing in Assets
os.makedirs(TEX, exist_ok=True); hexc, mix, noise = flesh.hexc, flesh.mix, flesh.noise
_paths = textures.tex_paths
textures.tex_paths = lambda n: {k: os.path.join(TEX, "T_%s_%s.png" % (n, k)) for k in ("BaseColor", "Normal", "MaskMap")} if n.startswith("WP_") else _paths(n)


class Hard(flesh.Vol):
    """Worked metal and wood: boxes, turned pieces, sawn outlines. r = how far the edges are broken."""
    def _put(s, lo, hi, f, k, cut):
        m = 4 * s.c + 2 * k; sl, X = s.box(np.asarray(lo) - m, np.asarray(hi) + m); s.put(sl, f(X), k, cut); return s

    def block(s, c, h, r=.0008, rot=None, k=.0006, cut=False):
        c, h = np.asarray(c, float), np.asarray(h, float); R = np.eye(3) if rot is None else rx(rot); e = np.abs(R) @ h
        def f(X): q = np.abs((X - c) @ R) - (h - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
        return s._put(c - e, c + e, f, k, cut)

    def turn(s, a, b, r0, r1=None, r=.0006, k=.0006, cut=False):
        a, b = np.asarray(a, float), np.asarray(b, float); r1 = r0 if r1 is None else r1; L = np.linalg.norm(b - a); d = (b - a) / L; m = max(r0, r1)
        def f(X): D = X - a; h = D @ d; q = np.sqrt(np.maximum((D ** 2).sum(-1) - h ** 2, 0)); u = q - (r0 + (r1 - r0) * np.clip(h / L, 0, 1)) + r; v = np.abs(h - L / 2) - L / 2 + r; return np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) + np.minimum(np.maximum(u, v), 0) - r
        return s._put(np.minimum(a, b) - m, np.maximum(a, b) + m, f, k, cut)

    def sawn(s, yz, hx, r=.0012, soft=0, x=0., k=.0008, cut=False):
        """An outline in the y-z plane, hx thick to each side. soft: rounds of corner cutting."""
        Q = np.array(yz, float)
        for _ in range(soft): N = np.roll(Q, -1, 0); Q = np.stack([.75 * Q + .25 * N, .25 * Q + .75 * N], 1).reshape(-1, 2)
        def f(X):
            sh = X.shape[:-1]; Y = X[0, :, :, 1:].reshape(-1, 2); d = np.full(len(Y), 1e9); inside = np.zeros(len(Y), bool)
            for i in range(len(Q)):
                a, b = Q[i], Q[(i + 1) % len(Q)]; e = b - a; t = np.clip((Y - a) @ e / max(e @ e, 1e-15), 0, 1); d = np.minimum(d, np.linalg.norm(Y - a - t[:, None] * e, axis=1)); c = (a[1] > Y[:, 1]) != (b[1] > Y[:, 1]); inside ^= c & (Y[:, 0] < a[0] + (Y[:, 1] - a[1]) * e[0] / (e[1] if e[1] else 1e-15))
            u = (np.where(inside, -d, d) + r).reshape(1, sh[1], sh[2]); v = np.abs(X[..., 0] - x) - hx + r; return np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) + np.minimum(np.maximum(u, v), 0) - r
        return s._put((x - hx, *Q.min(0)), (x + hx, *Q.max(0)), f, k, cut)

    def ring(s, c, R, r, axis=0, k=.0006, sy=1., cut=False):
        c = np.asarray(c, float); o = [i for i in range(3) if i != axis]
        def f(X): D = X - c; q = np.hypot(D[..., o[0]] / sy, D[..., o[1]]) - R; return np.hypot(q, D[..., axis]) - r
        m = np.full(3, (R + r) * max(1, sy)); return s._put(c - m, c + m, f, k, cut)


def rx(deg): a = math.radians(deg); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def steel(dark="#4B4E54", worn="#A29C90", rust=.35, seed=3, rough=.34):
    """Blued once, worn bright on the edges and where a hand goes, brown in the corners."""
    def f(V, N, cav):
        n = len(V); a = noise(V, 55, seed); c = np.repeat(hexc(dark)[None], n, 0) * (.72 + .5 * a)[:, None]; edge = np.clip(cav * .55 - .35, 0, 1) * np.clip((noise(V, 90, seed + 1) - .30) * 3, 0, 1); c = mix(c, hexc(worn), .85 * edge); scr = np.clip((noise(V * (1, .12, 1), 700, seed + 2) - .70) * 8, 0, 1) * (a > .45); c = mix(c, hexc(worn), .30 * scr)
        ru = np.clip((noise(V, 34, seed + 4) - (1 - rust) * .82) * 7, 0, 1) * .8 + np.clip(-cav * .30, 0, .55); ru = np.clip(ru * (1 - edge), 0, 1); c = mix(c, hexc("#4E3424"), ru); return np.clip(c, .11, .8), np.clip(rough + .22 * (a - .5) + .45 * ru - .08 * edge, .12, 1), np.clip(1 - .85 * ru, 0, 1), np.zeros((n, 3))
    return f


def brass(seed=5, green=.35):
    def f(V, N, cav):
        n = len(V); a = noise(V, 60, seed); c = np.repeat(hexc("#8A7440")[None], n, 0) * (.68 + .5 * a)[:, None]; e = np.clip(cav * .5 - .2, 0, 1); c = mix(c, hexc("#C3A566"), .75 * e); t = np.clip(-cav * .40, 0, .8); c = mix(c, hexc("#3A2F20"), t); g = np.clip((noise(V, 40, seed + 1) - (1 - green) * .85) * 7, 0, 1) * (1 - e); c = mix(c, hexc("#4F6A5C"), .55 * g); return np.clip(c, .11, .8), np.clip(.36 + .25 * (a - .5) + .35 * np.maximum(t, g), .15, 1), np.clip(1 - .7 * np.maximum(t, g), 0, 1), np.zeros((n, 3))
    return f


def walnut(along=(1, .07, 1), seed=7, base="#5B3D27"):
    """Oiled wood, dark with hands, the grain running with the piece."""
    def f(V, N, cav):
        n = len(V); Q = V * along + .006 * (noise(V, 30, seed)[:, None] - .5); g = noise(Q, 420, seed + 1, 3); r = .5 + .5 * np.sin((noise(Q, 60, seed + 2) * 9 + Q[:, 0] * 90) * 3.0); c = np.repeat(hexc(base)[None], n, 0) * (.55 + .45 * g + .30 * r)[:, None]; c = mix(c, hexc("#2A1D15"), .55 * np.clip((noise(V, 22, seed + 3) - .48) * 4, 0, 1)); c = mix(c, hexc("#21180F"), np.clip(-cav * .35, 0, .7)); c = mix(c, hexc("#8D6A48"), .55 * np.clip(cav * .45 - .3, 0, 1)); return np.clip(c, .11, .8), np.clip(.46 + .30 * (g - .5) + .12 * noise(V, 18, 2), .2, .9), np.zeros(n), np.zeros((n, 3))
    return f


def hide(base="#40302A", seed=9):
    def f(V, N, cav):
        n = len(V); k = np.clip(flesh.cells(V, 260, seed) / .30, 0, 1); a = noise(V, 26, seed); c = np.repeat(hexc(base)[None], n, 0) * (.62 + .30 * k + .38 * a)[:, None]; rub = np.clip(cav * .45 - .15, 0, 1) * np.clip((noise(V, 70, seed + 1) - .3) * 3, 0, 1); c = mix(c, hexc("#8A6A4C"), .75 * rub); c = mix(c, hexc("#1E1917"), np.clip(-cav * .3, 0, .6)); return np.clip(c, .11, .8), np.clip(.58 + .25 * (a - .5) + .15 * rub, .3, .95), np.zeros(n), np.zeros((n, 3))
    return f


def part(name, b, colour, budget, wrinkle=None, share=1.): return flesh.part(name, *b.mesh(), colour, budget, wrinkle, share)


def revolver():
    """A constable's .38 that has been in the sea: grips from another gun, one screw missing."""
    b = Hard((-.028, -.056, -.056), (.028, .170, .088), .00085)
    b.sawn([(-.036, .046), (-.030, .070), (-.012, .0765), (.056, .0765), (.058, .0535), (.060, .034), (.046, .0305), (.010, .030), (.000, .016), (-.012, -.030), (-.036, -.030), (-.028, .010)], .0098, .0022, 1)  # frame
    b.block((0, .031, .0535), (.024, .0235, .0165), .001, cut=True); b.turn((0, .056, .0625), (0, .160, .0625), .0082, .0072); b.turn((0, .1555, .0625), (0, .1600, .0625), .0084); b.turn((0, .135, .0625), (0, .170, .0625), .0046, cut=True)
    b.block((0, .105, .0715), (.0024, .049, .0020), .0006); b.sawn([(.138, .072), (.154, .072), (.1535, .0815), (.149, .0815)], .0014, .0004); b.block((0, -.004, .0775), (.0020, .012, .0016), .0005, cut=True)
    b.turn((0, .056, .0475), (0, .118, .0475), .0034); b.turn((0, .118, .0475), (0, .127, .0475), .0050, .0044); b.block((0, .122, .0535), (.0030, .0030, .0060), .001)
    b.sawn([(-.020, .066), (-.026, .0785), (-.0385, .0815), (-.0400, .0775), (-.0335, .0735), (-.033, .062)], .0030, .0010, 1); [b.block((0, -.0365 + .0022 * i, .0818 - .0007 * i), (.005, .0005, .0008), .0002, cut=True) for i in range(3)]
    b.ring((0, .0225, .0165), .0175, .0031, 0, sy=1.10, k=.004); b.sawn([(.014, .032), (.022, .032), (.0215, .020), (.0255, .0075), (.0225, .0070), (.0165, .018)], .0026, .0010, 1)
    for x in (1, -1): [b.turn((.0092 * x, y, z), (.0108 * x, y, z), .0026, r=.0005) for y, z in ((.004, .040), (.052, .040), (-.022, .052))]; [b.block((.0110 * x, y, z), (.0009, .0030, .0004), .0001, cut=True) for y, z in ((.004, .040), (.052, .040), (-.022, .052))]
    c = Hard((-.026, .004, .030), (.026, .058, .077), .0008); c.turn((0, .0095, .0535), (0, .0530, .0535), .0200, r=.0012); c.turn((0, .005, .0535), (0, .057, .0535), .0045)
    for i in range(6):
        a = math.radians(60 * i + 30); u, w = .0212 * math.sin(a), .0212 * math.cos(a); c.turn((u, .024, .0535 + w), (u, .060, .0535 + w), .0052, cut=True); c.ball((u, .024, .0535 + w), .0052, .0006, cut=True); a += math.radians(30); u, w = .0126 * math.sin(a), .0126 * math.cos(a); c.turn((u, .046, .0535 + w), (u, .060, .0535 + w), .0045, cut=True); c.block((.0196 * math.sin(a), .0135, .0535 + .0196 * math.cos(a)), (.0016, .0028, .0016), .0004, cut=True)
    g = Hard((-.024, -.062, -.060), (.024, .020, .052), .00085); g.sawn([(-.032, .040), (-.022, .044), (-.004, .034), (.004, .018), (-.002, .000), (-.004, -.020), (-.014, -.040), (-.026, -.047), (-.043, -.044), (-.045, -.032), (-.038, -.012), (-.033, .012), (-.036, .030)], .0132, .0080, 2)
    for x in (1, -1): g.turn((.0122 * x, -.020, .008), (.0160 * x, -.020, .008), .0036, cut=True)
    def chk(V, N): u, v = (V[:, 1] + V[:, 2]) / .0026, (V[:, 1] - V[:, 2]) / .0026; m = np.clip((np.abs(N[:, 0]) - .75) * 8, 0, 1) * np.clip((.030 - V[:, 2]) * 300, 0, 1) * np.clip((V[:, 2] + .044) * 300, 0, 1); return -.00055 * m * np.maximum(np.exp(-((u % 1 - .5) / .16) ** 2), np.exp(-((v % 1 - .5) / .16) ** 2))
    return [part("frame", b, steel(), 3300), part("cylinder", c, steel("#565960", rust=.25, seed=11), 1500), part("grips", g, walnut((1, 1, .08)), 900, chk, 1.2)]


def shotgun():
    """A coach gun cut down by its owner: engraved locks, a split stock bound with wire."""
    b = Hard((-.034, -.050, .000), (.034, .530, .092), .00145)
    for x in (-.0127, .0127): b.turn((x, .055, .055), (x, .520, .055), .0146, .0116); b.turn((x, .500, .055), (x, .530, .055), .0088, cut=True)
    b.sawn([(.060, .062), (.060, .0672), (.512, .0655), (.512, .058)], .0032, .0008); b.sawn([(.300, .046), (.512, .048), (.512, .052), (.300, .052)], .0060, .0010); b.ball((0, .508, .0690), .0024, .001)
    b.sawn([(-.036, .040), (-.030, .066), (-.006, .0745), (.060, .0705), (.064, .040), (.050, .029), (.004, .026), (-.022, .028)], .0215, .0045, 1); b.block((0, .0610, .056), (.030, .0006, .020), .0002, cut=True)
    for x in (1, -1):
        b.sawn([(-.058, .040), (-.040, .054), (.030, .056), (.034, .036), (-.030, .032)], .0022, .0009, 1, x=.0215 * x); b.sawn([(-.012, .050), (-.014, .072), (-.030, .0885), (-.040, .0870), (-.026, .072), (-.024, .050)], .0034, .0012, 1, x=.0160 * x); b.turn((.020 * x, -.018, .055), (.0262 * x, -.018, .055), .0048, r=.001); [b.turn((.022 * x, y, .045), (.0246 * x, y, .045), .0024, r=.0004) for y in (-.044, .022)]
    b.sawn([(-.050, .064), (.004, .0760), (.006, .0785), (-.050, .0675)], .0050, .0012); b.ring((0, .018, .010), .0225, .0034, 0, sy=1.35, k=.004); [b.sawn([(y, .030), (y + .008, .030), (y + .006, .014), (y + .009, .004), (y + .005, .004), (y, .016)], .0022, .0009, 1) for y in (.004, .024)]
    f = Hard((-.034, .080, .012), (.034, .322, .066), .0014); f.tube([P(0, .092, .044), P(0, .150, .037), P(0, .230, .036), P(0, .300, .043), P(0, .314, .048)], [(.022, .013), (.0265, .021), (.0265, .021), (.022, .014), (.012, .007)], k=.002); [f.turn((x, .07, .055), (x, .33, .055), .0142, cut=True) for x in (-.0127, .0127)]
    s = Hard((-.034, -.336, -.062), (.034, .020, .078), .0016); s.tube([P(0, .006, .046), P(0, -.016, .028), P(0, -.034, .004), P(0, -.062, -.012), P(0, -.110, -.006), P(0, -.200, .002), P(0, -.308, .000)], [(.0200, .018), (.0168, .019), (.0160, .0185), (.0165, .0205), (.0188, .029), (.0220, .045), (.0225, .058)], k=.003); s.ridge([P(.0225, -.300, .015), P(.0215, -.230, .020), P(.0195, -.160, .022)], .0011, -.0035)
    s.block((0, -.330, .0), (.05, .019, .1), cut=True, rot=4); p = Hard((-.034, -.340, -.070), (.034, -.292, .078), .0014); p.sawn([(-.3105, .0585), (-.3225, .0580), (-.3290, .0400), (-.3255, .0000), (-.3300, -.040), (-.3270, -.0580), (-.3150, -.0580)], .0225, .006, 1)
    w = [[P((.0212, .0232)[i] * math.cos(t), y0 + .0016 * t / 6.283, (-.0005, .0025)[i] + (.0380, .0465)[i] * math.sin(t)) for t in np.linspace(0, 6.283 * 6, 97)] for i, y0 in enumerate((-.158, -.205))]; V, F = flesh.wires([(q, .0011, .0011) for q in w], 4)
    def scroll(V, N): m = np.clip((np.abs(N[:, 0]) - .8) * 8, 0, 1) * (V[:, 1] > -.05) * (V[:, 1] < .032) * (V[:, 2] < .054); a = np.sin(1500 * V[:, 1] + 5 * np.sin(420 * V[:, 2])) * np.sin(1100 * V[:, 2] + 4 * np.sin(380 * V[:, 1])); return -.0005 * m * np.exp(-(a / .16) ** 2)
    return [part("metal", b, steel("#55534F", rust=.24, seed=13), 4200, scroll), part("forend", f, walnut(), 700), part("stock", s, walnut(seed=17), 1300), part("pad", p, hide(), 400), flesh.part("wire", V, F, steel("#6A655C", rust=.6), 99999, share=.7)]


def tommy():
    """A gangster's typewriter, bought from the wrong people: the drum is dented, the wood is black with hands."""
    b = Hard((-.034, -.020, .010), (.034, .536, .100), .00145)
    b.sawn([(-.036, .040), (-.030, .080), (.222, .080), (.228, .040), (.150, .037), (.090, .037), (.060, .034), (-.010, .034)], .0185, .0022); b.block((0, .090, .083), (.0055, .072, .006), .0008, cut=True); b.turn((0, .118, .072), (0, .118, .092), .0065, .0055); b.block((0, .118, .0925), (.0011, .008, .003), .0002, cut=True); b.block((.0190, .090, .066), (.004, .028, .0075), .001, cut=True)
    b.sawn([(-.018, .080), (-.004, .080), (-.006, .093), (-.016, .093)], .0075, .001); b.block((0, -.011, .092), (.0016, .010, .0035), .0003, cut=True); b.block((-.0190, .020, .050), (.0016, .010, .0022), .0008); b.turn((-.018, .028, .058), (-.0225, .028, .058), .0050, r=.001)
    b.turn((0, .222, .062), (0, .235, .062), .0165); b.turn((0, .230, .062), (0, .480, .062), .0128, .0095); [b.turn((0, .246 + i * .0200, .062), (0, .2525 + i * .0200, .062), .0186 - .0003 * i, r=.0010) for i in range(7)]; b.turn((0, .376, .062), (0, .462, .062), .0118)
    b.turn((0, .462, .062), (0, .528, .062), .0145, .0140); b.turn((0, .515, .062), (0, .536, .062), .0065, cut=True); [b.block((0, .478 + i * .011, .0775), (.0062, .0026, .006), .0006, cut=True) for i in range(4)]; b.sawn([(.500, .074), (.516, .074), (.513, .0865), (.508, .0865)], .0016, .0004)
    b.ring((0, .040, .0165), .0205, .0036, 0, sy=1.30, k=.004); b.sawn([(.034, .036), (.043, .036), (.042, .022), (.046, .0085), (.042, .0080), (.036, .020)], .0028, .001, 1); [b.turn((x, y, z), (x * 1.075, y, z), .0028, r=.0004) for x in (.0182, -.0182) for y, z in ((-.018, .062), (.060, .046), (.205, .060))]
    b.block((0, .120, .036), (.0215, .034, .016), .003); [b.block((.0225 * x, .120, .030), (.0020, .026, .012), .0008) for x in (1, -1)]; b.block((0, .163, .030), (.010, .008, .014), .002)  # the well the drum slides into, and its catch
    b.block((0, .300, .0445), (.0060, .100, .0050), .0010); b.block((0, .392, .0480), (.0075, .008, .010), .0015)  # the rail that carries the front grip
    b.sawn([(-.036, .046), (-.012, .046), (-.026, .004), (-.034, -.046), (-.041, -.046), (-.038, .004)], .0070, .0012)  # the frame inside the rear grip
    d = Hard((-.046, .040, -.080), (.046, .200, .044), .0013); d.turn((-.0330, .120, -.013), (.0330, .120, -.013), .0610, r=.0035); [(d.turn((.0305 * x, .120, -.013), (.0352 * x, .120, -.013), .0520, r=.001), d.turn((.0335 * x, .120, -.013), (.0375 * x, .120, -.013), .0170, r=.0012), [d.block((.0352 * x, .120 + .036 * math.cos(a), -.013 + .036 * math.sin(a)), (.0012, .0012, .0012), .0003) for a in np.arange(8) * math.pi / 4], [d.ridge([P(.0352 * x, .120 + .022 * math.cos(a), -.013 + .022 * math.sin(a)), P(.0352 * x, .120 + .046 * math.cos(a), -.013 + .046 * math.sin(a))], .0026, .0016) for a in np.arange(6) * math.pi / 3 + .3]) for x in (1, -1)]; d.turn((.036, .120, -.013), (.0425, .120, -.013), .0058, r=.001); d.block((.0425, .120, -.013), (.0014, .0085, .0026), .0006); d.block((0, .120, .040), (.0170, .022, .012), .002); d.lump(P(-.034, .150, -.040), (.012, .016, .013), -.0045)
    g = Hard((-.026, -.046, -.062), (.026, .384, .056), .0013); g.sawn([(-.038, .046), (.012, .044), (.008, .014), (-.004, -.048), (-.030, -.054), (-.040, -.042), (-.028, .004), (-.040, .030)], .0150, .0070, 2)
    g.sawn([(.206, .050), (.372, .050), (.376, .040), (.360, .022), (.300, .012), (.240, .008), (.206, .014)], .0190, .0085, 2); g.turn((0, .20, .062), (0, .40, .062), .0170, cut=True); [g.ridge([P(.0195 * x, .222, z), P(.0195 * x, .350, z + .006)], .0014, -.0022) for x in (1, -1) for z in (.022, .031)]
    s = Hard((-.030, -.350, -.030), (.030, -.026, .092), .0016); s.tube([P(0, -.030, .052), P(0, -.075, .044), P(0, -.150, .036), P(0, -.240, .032), P(0, -.334, .028)], [(.0145, .017), (.0150, .018), (.0175, .027), (.0195, .038), (.0190, .046)], k=.003); s.block((0, -.350, .028), (.05, .0165, .1), cut=True); p = Hard((-.030, -.348, -.030), (.030, -.310, .092), .0013); p.sawn([(-.3320, .0730), (-.3400, .0715), (-.3425, .028), (-.3400, -.0180), (-.3320, -.0180)], .0192, .0022)
    return [part("metal", b, steel("#46494F", rust=.22, seed=19), 5200), part("drum", d, steel("#404247", rust=.34, seed=23), 2000), part("grips", g, walnut((1, 1, .08), seed=29, base="#4C3323"), 1000), part("stock", s, walnut(seed=31, base="#4C3323"), 700), part("plate", p, steel(rust=.5, seed=37), 200)]


def tome():
    """The hero's kind of book: broken boards, five bands on the spine, one clasp left, and a chain it was torn from."""
    c = Hard((-.052, -.050, -.180), (.052, .272, .180), .0019)
    for x in (1, -1): c.block((.0345 * x, .127, 0), (.0042, .130, .160), .0022)
    c.tube([P(0, .002, -.160), P(0, .002, 0), P(0, .002, .160)], [(.0385, .022)] * 3, k=.004); c.block((0, .140, 0), (.0305, .130, .175), .001, cut=True); [c.ring((0, .004, z), .0300, .0050, 2, k=.004) for z in (-.110, -.055, 0, .055, .110)]; c.block((0, .160, 0), (.0305, .150, .175), .001, cut=True)
    [c.ball(P(x * .036, .262, z), (.012, .018, .020), .003, cut=True) for x, z in ((1, .166), (-1, -.166))]
    for x in (1, -1):
        for q in (((.045, -.140), (.045, .140)), ((.045, .140), (.232, .140)), ((.232, .140), (.232, -.140)), ((.232, -.140), (.045, -.140))): c.ridge([P(.0387 * x, *q[0]), P(.0387 * x, *q[1])], .0020, -.0022, fade=False)
    pg = Hard((-.040, -.004, -.165), (.040, .256, .165), .0019); pg.block((0, .124, 0), (.0300, .122, .152), .002); pg.ball(P(0, .250, 0), (.050, .010, .30), .004, cut=True)
    def leaves(V, N): e = np.clip(1 - np.abs(N[:, 0]), 0, 1); return .0011 * e * (noise(np.stack([V[:, 0], V[:, 1] * .01, V[:, 2] * .01], 1), 900, 3, 2) - .5) + .0018 * e * (noise(np.stack([V[:, 0], V[:, 1] * .2, V[:, 2] * .2], 1), 160, 5) - .5)
    def paper(V, N, cav): n = len(V); ln = noise(np.stack([V[:, 0], V[:, 1] * .01, V[:, 2] * .01], 1), 900, 3, 2); c = np.repeat(hexc("#A8987A")[None], n, 0) * (.55 + .75 * ln)[:, None]; w = np.clip((noise(V, 13, 8) - .5) * 5, 0, 1); c = mix(c, hexc("#4A3B2C"), .55 * w); return np.clip(c, .11, .8), np.full(n, .92), np.zeros(n), np.zeros((n, 3))
    m = Hard((-.050, .180, -.180), (.050, .282, .180), .0018)
    for x in (1, -1):
        for z in (1, -1):
            if (x, z) in ((1, 1), (-1, -1)): continue
            m.block((.0392 * x, .240, .143 * z), (.0016, .0205, .0205), .0006); m.block((.0385 * x, .2595, .143 * z), (.0052, .0016, .0205), .0006); m.block((.0385 * x, .240, .1625 * z), (.0052, .0205, .0016), .0006); m.ball(P(.0405 * x, .236, .139 * z), (.0035, .0070, .0070), .002)
    m.block((.0402, .236, 0), (.0016, .026, .0115), .0006); m.block((0, .2640, 0), (.0415, .0016, .0100), .0006); m.block((-.0402, .250, 0), (.0016, .014, .0100), .0006); m.ball(P(.0415, .222, 0), .0050, .002)
    ch = Hard((-.030, -.112, -.196), (.030, .018, -.150), .0014)
    for i in range(5): y = -.002 - i * .0205; ch.ring((0, y, -.172), .0105, .0026, 2 if i % 2 else 0, sy=1.25 if i % 2 == 0 else 1.) if i < 4 else [ch.sawn([(y - .016, -.186), (y + .010, -.187), (y + .012, -.160), (y - .010, -.158), (y - .018, -.170)], .0026, .0008), ch.turn((-.01, y + .004, -.172), (.01, y + .004, -.172), .0050, cut=True), ch.turn((-.01, y - .011, -.166), (.01, y - .011, -.166), .0024, cut=True)]
    s = Hard((.026, .060, -.120), (.046, .215, .120), .0011); cut = [P(.0372, .078, -.092), P(.0372, .104, -.050), P(.0372, .112, -.012), P(.0372, .140, .014), P(.0372, .146, .060), P(.0372, .176, .100)]  # somebody tried to cut the book in two; it healed open
    c.tube([v + P(.003, 0, 0) for v in cut], [(.0040, .0012), (.0060, .0034), (.0060, .0046), (.0060, .0040), (.0060, .0050), (.0040, .0010)], k=.0035, cut=True); [c.ridge([v + P(.0015, dy, -dy * .5) for v in cut], .0032, .0014) for dy in (-.0075, .0075)]
    s.tube([v - P(.0030, 0, 0) for v in cut], [(.0012, .0010), (.0016, .0030), (.0016, .0042), (.0016, .0036), (.0016, .0046), (.0012, .0010)], k=.0005)
    def glyph(V, N, cav): n = len(V); k = .35 + .65 * noise(V, 60, 4); t = np.clip((V[:, 1] - .10) / .08, 0, 1); g = mix(np.repeat(hexc("#B8FF2E")[None], n, 0), hexc("#7B3CFF"), t); return mix(np.repeat(hexc("#2B2C2A")[None], n, 0), g, .45 * k), np.full(n, .4), np.zeros(n), g * (.55 * k)[:, None]
    return [part("boards", c, hide(), 2600), part("leaves", pg, paper, 300, leaves), part("fittings", m, brass(), 1500), part("chain", ch, steel("#54504A", rust=.6, seed=41), 1100, share=.7), part("sign", s, glyph, 900, share=1.1)]


def knuckles():
    """Cast in somebody's cellar: sand marks, uneven rings, four blunt studs, one knocked flat."""
    Z = (.0325, .0108, -.0112, -.0322); b = Hard((-.034, -.022, -.054), (.018, .066, .056), .0007)
    b.sawn([(.0145, -.0405), (.0150, .0410), (.0260, .0470), (.0400, .0450), (.0465, .0370), (.0445, .0215), (.0480, .0105), (.0450, .0), (.0480, -.0110), (.0445, -.0215), (.0465, -.0365), (.0400, -.0440), (.0260, -.0465)], .0050, .0016, x=-.003)
    b.sawn([(-.013, -.034), (.000, -.037), (.004, -.018), (.0035, .002), (.004, .022), (.000, .040), (-.013, .037), (-.0155, .018), (-.0150, -.014)], .0062, .0026, 1, x=-.021)  # the bar in the palm
    for z in (.0335, -.0330): b.sawn([(-.006, z * .86 - .0045), (.020, z - .0050), (.020, z + .0050), (-.006, z * .86 + .0045)], .0036, .0010, x=-.0125, k=.003)
    for i, z in enumerate(Z):
        b.turn((-.02, .0305, z), (.02, .0305, z), .0096, r=.0002, k=.0012, cut=True); b.block((-.003, .0505 if i != 2 else .0480, z), (.0046, .0068 if i != 2 else .0034, .0062), .0010, rot=(0, 5, 0, -4)[i], k=.0012)
    b.block((.0026, .0195, .0005), (.0012, .0016, .0095), .0003, cut=True); b.block((.0026, .0195, -.0115), (.0012, .0032, .0010), .0002, cut=True)  # the maker filed his name off
    return [part("cast", b, brass(green=.25, seed=43), 3200, lambda V, N: .00022 * (noise(V, 420, 3, 2) - .5) - .0004 * np.clip((noise(V, 170, 6) - .78) * 9, 0, 1))]


def sceptre():
    """A reliquary on a church broom handle: worn silver-brass cage, and in the glass something that was no saint."""
    w = Hard((-.024, -.024, -.130), (.024, .024, .366), .0012); w.tube([P(0, 0, -.122), P(.001, 0, -.02), P(0, .001, .12), P(-.001, 0, .25), P(0, 0, .358)], [.0140, .0132, .0140, .0128, .0140], k=.001)
    m = Hard((-.052, -.052, -.160), (.052, .052, .540), .0012); m.turn((0, 0, -.128), (0, 0, -.112), .0185, .0165); m.ball(P(0, 0, -.136), (.0200, .0200, .0165), .002); m.ball(P(0, 0, -.1525), .0060, .002)
    for z in (.060, .320): m.turn((0, 0, z), (0, 0, z + .020), .0182, r=.002); m.ring((0, 0, z), .0182, .0024, 2); m.ring((0, 0, z + .020), .0182, .0024, 2)
    m.turn((0, 0, .340), (0, 0, .362), .0170, .0330, r=.0015); m.ring((0, 0, .364), .0335, .0038, 2); [m.ball(P(.0365 * math.cos(a), .0365 * math.sin(a), .364), .0034, .001) for a in np.arange(12) * math.pi / 6]
    for k in range(4):
        a = k * math.pi / 2 + .4; q = lambda r, z, t=0: P(r * math.cos(a + t), r * math.sin(a + t), z); e = [q(.0315, .364), q(.0425, .395, .06), q(.0455, .430, .0), q(.0350, .470, -.06), q(.0130, .498)]; bent = k == 2; e[2] = q(.0520, .432, .22) if bent else e[2]; m.tube(e, [.0034, .0030, .0036, .0030, .0036], k=.0015, n=28); m.ball(e[2], .0056, .002); m.tube([q(.0445, .430), q(.0500, .440, .10), q(.0470, .450, .16)], [.0022, .0018, .0010], k=.001)
    m.ring((0, 0, .4650), .0372, .0020, 2); m.turn((0, 0, .494), (0, 0, .504), .0165, .0120, r=.0015); m.tube([P(0, 0, .500), P(0, 0, .516), P(0, 0, .538)], [.0085, .0058, .0016], k=.002); m.block((0, 0, .522), (.0125, .0024, .0024), .001)
    g = Hard((-.040, -.040, .358), (.040, .040, .502), .0014); g.tube([P(0, 0, .366), P(0, 0, .395), P(0, 0, .430), P(0, 0, .462), P(0, 0, .494)], [.0200, .0285, .0310, .0265, .0120], k=.003, n=26)
    def vial(V, N, cav):
        n = len(V); f = np.array([0, 0, .428]); q = (V - f) / (.020, .030, .034); fing = np.zeros(n)
        for s, l in ((-1.5, .020), (-.5, .030), (.5, .027), (1.5, .017)): u = np.arctan2(V[:, 1], V[:, 0]) * .026; x = u - s * .0085 - .0012 * np.sin(V[:, 2] * 260 + s); fing = np.maximum(fing, np.exp(-(x / .0031) ** 2) * np.clip((V[:, 2] - .398) * 200, 0, 1) * np.clip((.418 + l * 1.35 - V[:, 2]) * 260, 0, 1))
        fing = np.maximum(fing, np.exp(-((np.arctan2(V[:, 1], V[:, 0]) * .026) / .017) ** 4) * np.clip((.408 - V[:, 2]) * 260, 0, 1)); t = np.clip(noise(V, 34, 5) * 1.8 - .4, 0, 1); gl = mix(np.repeat(hexc("#B8FF2E")[None], n, 0), hexc("#7B3CFF"), t); k = (.28 + .72 * noise(V, 60, 6)) * (1 - .93 * fing); return mix(np.repeat(hexc("#2E3330")[None], n, 0), gl, .35 * k), np.full(n, .10), np.zeros(n), gl * (.62 * k)[:, None]
    r = Hard((-.032, -.032, -.064), (.032, .032, .054), .0011); rng = np.random.default_rng(3)
    links = 15
    for i in range(links):  # a rosary of iron wound below and above the fist
        a = i * .80; z = (-.056 + .0016 * i) if i < 8 else (.034 + .0016 * (i - 8)); c = P(.0165 * math.cos(a), .0165 * math.sin(a), z); t = P(-math.sin(a), math.cos(a), .10); n_ = P(math.cos(a), math.sin(a), 0) if i % 2 else P(0, 0, 1.); u = np.cross(t, n_); u /= np.linalg.norm(u); r.tube([c + t * .0082 * math.cos(v) + u * .0050 * math.sin(v) for v in np.linspace(0, 6.283, 13)], [.0018] * 13, k=.0004, n=25)
    return [part("shaft", w, walnut((1, 1, .06), seed=47, base="#4A3324"), 500), part("cage", m, brass(green=.45, seed=53), 4300), part("vial", g, vial, 700, share=1.2), part("chain", r, steel("#5A4C40", rust=.75, seed=59), 2200, share=.8)]


def dagger():
    """Ground down out of a flensing knife: too long for the guard, one edge whetted hollow, the grip bound in net twine, a sounding lead for a pommel."""
    b = Hard((-.007, -.024, .040), (.007, .024, .320), .00055); Z0, Z1 = .052, .306
    def f(X):
        z = X[..., 2]; t = np.clip((z - Z0) / (Z1 - Z0), 0, 1); w = np.interp(t, [0, .06, .12, .40, .70, .90, 1], [.0115, .0125, .0158, .0140, .0112, .0062, .0004]); hol = .0022 * np.exp(-((t - .36) / .13) ** 2)
        y = X[..., 1] - .0035 * np.sin(t * 2.4) * t; hw = np.where(y > 0, w - hol, w); th = np.interp(t, [0, .15, .8, 1], [.0033, .0030, .0021, .0008]); a, c = np.abs(X[..., 0]) / th, np.abs(y) / hw; d = (a + c - 1) * th * hw / np.hypot(th, hw)
        return np.maximum(d, np.maximum(Z0 - z, z - Z1))
    b._put((-.004, -.018, Z0), (.004, .022, Z1), f, .0004, False); b.block((0, 0, .056), (.0034, .0100, .010), .0008)
    for z, y, r in ((.1720, .0172, .0024), (.2150, -.0128, .0019), (.2210, -.0126, .0013)): b.turn((-.01, y, z), (.01, y, z), r, r=.0002, k=.0004, cut=True)  # bone struck here
    def etch(V, N): z = V[:, 2]; m = np.clip((z - .078) * 300, 0, 1) * np.clip((.232 - z) * 300, 0, 1) * np.clip((np.abs(N[:, 0]) - .7) * 9, 0, 1); q = np.abs(V[:, 1] - .0024 * np.sin(z * 210) - .0015 * np.sin(z * 90)); return -.00042 * m * np.exp(-(q / .0007) ** 2) - .0003 * m * np.exp(-((q - .0036) / .0005) ** 2)
    iron = steel("#565A5E", "#B4AFA4", rust=.20, seed=61, rough=.32)
    def whet(V, N, cav):  # the edges see a stone every night, the flats never do
        c, ro, me, em = iron(V, N, cav); t = np.clip((V[:, 2] - Z0) / (Z1 - Z0), 0, 1); w = np.interp(t, [0, .06, .12, .40, .70, .90, 1], [.0115, .0125, .0158, .0140, .0112, .0062, .0004]); y = np.abs(V[:, 1] - .0035 * np.sin(t * 2.4) * t); e = np.clip((y / np.maximum(w, .001) - .62) * 7, 0, 1) * np.clip((t - .10) * 14, 0, 1) * (.65 + .35 * noise(V * (1, 1, .3), 160, 63))
        return mix(c, hexc("#A7A59D"), .8 * e), ro + (.24 - ro) * .8 * e, np.maximum(me, e), em
    g = Hard((-.020, -.056, -.092), (.020, .056, .072), .0008); g.sawn([(-.044, .0505), (-.040, .0455), (-.016, .0470), (.016, .0470), (.027, .0450), (.0305, .0500), (.0265, .0555), (.014, .0580), (-.016, .0580), (-.036, .0600), (-.044, .0560)], .0052, .0016, 1)
    g.ball(P(0, -.0430, .0545), (.0066, .0066, .0066), .002); g.block((0, 0, .0525), (.0085, .0165, .0066), .0022, k=.002); g.turn((0, 0, .040), (0, 0, .0465), .0132, .0150, r=.0014); g.ring((0, 0, .0415), .0128, .0016, 2)  # one arm of the guard is gone
    l = Hard((-.022, -.022, -.100), (.022, .022, -.040), .0008); l.turn((0, 0, -.0560), (0, 0, -.0500), .0130, .0120, r=.0014); l.tube([P(0, 0, -.054), P(.0004, 0, -.063), P(0, .0005, -.074), P(0, 0, -.083)], [.0118, .0158, .0150, .0085], k=.002); l.ring((0, 0, -.0885), .0056, .0019, 0)
    h = Hard((-.020, -.020, -.058), (.020, .020, .048), .0006); h.tube([P(0, 0, -.052), P(0, 0, -.030), P(0, 0, .0), P(0, 0, .026), P(0, 0, .042)], [.0112, .0122, .0130, .0120, .0114], k=.001)
    def lay(V, N): z = V[:, 2] + .0011 * np.arctan2(V[:, 1], V[:, 0]) / math.pi; m = np.clip((.0375 - np.abs(z + .005)) * 900, 0, 1); return .0011 * m * np.abs(np.sin(z / .0022 * math.pi)) ** .7 + .00025 * m * np.sin(z * 900 + 14 * np.arctan2(V[:, 1], V[:, 0]))
    def twine(V, N, cav):
        n = len(V); a = noise(V, 60, 5); c = np.repeat(hexc("#5E4D38")[None], n, 0) * (.55 + .55 * a)[:, None]; c = mix(c, hexc("#1E1917"), np.clip(-cav * .5, 0, .8)); c = mix(c, hexc("#2C1512"), .75 * np.clip((noise(V, 24, 8) + (V[:, 2] - .01) * 9 - .55) * 5, 0, 1)); return np.clip(c, .11, .8), np.clip(.82 - .2 * np.clip(cav, 0, 1), .3, 1), np.zeros(n), np.zeros((n, 3))
    return [part("blade", b, whet, 1500, etch, share=1.6), part("guard", g, brass(green=.45, seed=67), 1300), part("lead", l, steel("#5A5C5E", "#8C8A84", rust=.12, seed=71, rough=.55), 800), part("grip", h, twine, 1200, lay, share=1.2)]


WEAPONS = {"WP_Revolver_Service": revolver, "WP_Shotgun_Coach": shotgun, "WP_TommyGun_M1928": tommy, "WP_Tome_Grimoire": tome, "WP_BrassKnuckles": knuckles, "WP_Relic_Sceptre": sceptre, "WP_Ritual_Dagger": dagger}


def picture(low, name):
    s = bpy.context.scene; X = np.array([v.co[:] for v in low.data.vertices]); c = (X.min(0) + X.max(0)) / 2; e = np.linalg.norm(np.ptp(X, axis=0)); w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (.22, .24, .27, 1); s.world = w
    for r, en, co in (((50, 0, 30), 3.6, (1, .92, .82)), ((60, 0, 210), 2., (.62, .72, .9))): L = bpy.data.lights.new("s", "SUN"); L.energy = en; L.color = co; L.angle = .15; o = bpy.data.objects.new("s", L); o.rotation_euler = [math.radians(a) for a in r]; core.link(o)
    cd = bpy.data.cameras.new("c"); cd.lens = 85; cd.clip_start = .01; cam = bpy.data.objects.new("c", cd); core.link(cam); s.camera = cam; s.cycles.samples = 64; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = 960, 760; s.view_settings.view_transform = "AgX"; s.view_settings.exposure = .4; s.render.image_settings.file_format = "PNG"
    for i, d in enumerate(((1, .12, .25), (-.75, .75, .55))): d = Vector(d).normalized(); cam.location = Vector(c) + d * e * 2.45; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); s.render.filepath = os.path.join(pipeline.REPO, "hero", "work", "t", "w%d_%s.png" % (i, name)); bpy.ops.render.render(write_still=True)


def build(name, export=True):
    core.reset_scene(); os.makedirs(TEX, exist_ok=True); mats.MATS[name] = dict(set=name, tint="#FFFFFF", sheet=True, name="M_" + name, hdrp="Lit; own sheet"); parts = WEAPONS[name](); low = flesh.bake(name, parts, None, name, 2048 if name in ("WP_Shotgun_Coach", "WP_TommyGun_M1928") else 1024, cage=.0022); low.vertex_groups.clear(); low.name = low.data.name = name; bpy.context.view_layer.update(); core.set_active(low); picture(low, name)
    tex = {k: "Assets/Art/Textures/Weapons/T_%s_%s.png" % (name, k) for k in ("BaseColor", "Normal", "MaskMap", "Emissive")}; glow = any(p["col"][3].any() for p in parts); X = np.array([v.co[:] for v in low.data.vertices]); bpy.context.view_layer.update(); DRY or pipeline.export_fbx(os.path.join(OUT, name + ".fbx"), [low])
    json.dump(dict(id=name, tris=core.tri_count(low), bounds_min=X.min(0).round(3).tolist(), bounds_max=X.max(0).round(3).tolist(), materials=["M_" + name], material=dict(name="M_" + name, family="Weapon", palette_hex="#FFFFFF", tint_linear=[1, 1, 1], base_color=tex["BaseColor"], normal=tex["Normal"], mask_map=tex["MaskMap"], emissive_map=tex["Emissive"] if glow else None, smoothness_override=None, metallic_override=None, emission_hex=None, emission_ev100=None, hdrp_shader="HDRP/Lit")), open(os.path.join(pipeline.REPO, "hero", "work", "t", "wp_%s.json" % name), "w")); print("WEAPON", name, core.tri_count(low), "%.0f s" % (flesh.time.time() - flesh.T0), flush=True)


if __name__ == "__main__":
    for n in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else WEAPONS): build(n)
