"""fam_props2.py - the props that were primitive shapes, made again from boards, staves, cast iron, carved stone and straw. Same ids, sizes and sockets as before."""
import math
from mathutils import Vector
from common import fbm3, rot, T
from kit import piece
from joinery import board, cask, hewn, lid, own, rope, skin, slab, tufts
FAM = "Props"; TAU = 6.283185
circ = lambda R, z, n, a0=0.: [(math.cos(a0 + TAU * i / n) * R, math.sin(a0 + TAU * i / n) * R, z) for i in range(n + 1)]


# ------------------------------------------------------------------ wood
@piece("PR_Barrel", FAM, snap=2, tags=["breakable"], note="oak barrel 0.65 dia x 0.9 m, sixteen staves, four hoops")
def _(mb): cask(mb)


@piece("PR_Barrel_Salt", FAM, snap=2, tags=["breakable", "quest_prop"], note="open salt barrel, heaped crust")
def _(mb):
    cask(mb, open_top=True); mb.ico((0, 0, .80), .212, "salt_crust", subdiv=3, scale=(1, 1, .62), displace=.28, dscale=1.6, seed=4, flatten_below=-.3); r = mb.rng
    for i in range(9): a = r.uniform(0, TAU); q = r.uniform(.24, .30); mb.ico((math.cos(a) * q, math.sin(a) * q, .895 - r.uniform(0, .05)), r.uniform(.018, .042), "salt_crust", subdiv=1, scale=(1, 1, r.uniform(.6, 1.5)), displace=.5, seed=i)


def crate(mb, s, n=5, lite=False):
    r = mb.rng; b = .075 * (s ** .5); t = .022; w = (s - .01) / n; k = 0 if lite else .12; h = s / 2; mb.boxmm((-h + .035, -h + .035, .03), (h - .035, h - .035, s - .04), "wood_dark")
    for face in range(4):
        with mb.at(rot(0, 0, 90 * face)):
            for i in range(n): d = r.uniform(-.004, .004); board(mb, (-h + .02, -h + .028 + d, w * (i + .5) + .005), (h - .02, -h + .028 + d, w * (i + .5) + .005 + r.uniform(-.004, .004)), w - r.uniform(.004, .014), t, (0, -1, 0), worn=0)
            for x in (-1, 1): board(mb, (x * (h - b / 2), -h + .007, 0), (x * (h - b / 2), -h + .007, s), b, t, (0, -1, 0), worn=k)
            for z in (b / 2, s - b / 2): board(mb, (-h + b, -h + .007, z), (h - b, -h + .007, z), b, t * .9, (0, -1, 0), worn=k)
            if face % 2 == 0: e = b * 1.2; board(mb, (-h + e, -h + .008, e), (h - e, -h + .008, s - e), b * .95, t * .8, (0, -1, 0), worn=k)
    for i in range(n): d = r.uniform(-.004, .003); board(mb, (-h + w * (i + .5) + .005, -h + .01, s - .012 + d), (-h + w * (i + .5) + .005, h - .01, s - .012 + d), w - r.uniform(.004, .012), t, (0, 0, 1), worn=k)
    for y in (-1, 1): board(mb, (-h + .02, y * (h - b * 1.4), s + .008), (h - .02, y * (h - b * 1.4), s + .008), b * .9, t * .8, (0, 0, 1), worn=k)


@piece("PR_Crate_1m", FAM, snap=2, tags=["breakable", "cover"])
def _(mb): crate(mb, 1.0, 6)


@piece("PR_Crate_Small", FAM, snap=2, tags=["breakable"], note="0.6 m crate")
def _(mb): crate(mb, .6, 4)


@piece("PR_Crate_Stack", FAM, snap=2, tags=["cover"], note="three 1 m crates + one small, stacked")
def _(mb):
    for p, a, s, n in (((-.52, 0, 0), 3, 1., 5), ((.52, .05, 0), -4, 1., 5), ((0, 0, 1.012), 12, 1., 5), ((.4, -.9, 0), 30, .6, 4)):
        with mb.at(T(*p) @ rot(0, 0, a)): crate(mb, s, n, lite=True)


def fish(mb, p, L, a, roll):
    with mb.at(T(*p) @ rot(0, 0, a) @ rot(roll, 0, 0)):
        rows = []
        for t, w, h in ((0, .004, .006), (.08, .06, .07), (.28, .085, .125), (.55, .065, .10), (.82, .018, .032), (.90, .012, .05), (1.0, .003, .13)):
            z = .012 * math.sin(t * 5); rows.append([(L * (t - .5), math.cos(TAU * j / 8) * h * L * .9, z + math.sin(TAU * j / 8) * w * L) for j in range(8)])
        mb.loft(rows, "fish_scale", close_sections=True, cap=True)


@piece("PR_FishBox", FAM, snap=2, note="open fish box 0.8 x 0.5 x 0.25 m, salted herring")
def _(mb):
    r = mb.rng
    for i in range(3): board(mb, (-.39, -.163 + .163 * i, .012), (.39, -.163 + .163 * i, .012), .158, .02)
    for s in (-1, 1):
        for z in (.068, .188): board(mb, (-.40, s * .24, z), (.40, s * .24, z + r.uniform(-.004, .004)), .113, .018, (0, -1, 0))
        board(mb, (s * .385, -.23, .068), (s * .385, .23, .068), .113, .026, (1, 0, 0)); board(mb, (s * .385, -.23, .188), (s * .385, .23, .188), .113, .026, (1, 0, 0)); board(mb, (s * .355, -.22, .02), (s * .355, -.22, .235), .035, .03, (0, 1, 0)); board(mb, (s * .355, .22, .02), (s * .355, .22, .235), .035, .03, (0, 1, 0))
    mb.ico((0, 0, .08), .2, "salt_crust", subdiv=2, scale=(1.75, 1.05, .45), displace=.3, seed=8)
    for i in range(13): fish(mb, (r.uniform(-.17, .17), -.17 + .34 * (i % 7) / 6 + r.uniform(-.02, .02), .155 + .028 * (i // 7) + r.uniform(0, .014)), r.uniform(.24, .32), r.choice([0, 180]) + r.uniform(-24, 24), r.uniform(-25, 25))


@piece("PR_Chest_Strongbox", FAM, snap=2, tags=["chest", "interactable"], note="iron-bound strongbox 0.9 x 0.55 x 0.6 m; lid hinge socket")
def _(mb):
    r = mb.rng; hx, hy, H = .45, .265, .37; mb.boxmm((-hx + .02, -hy + .02, .02), (hx - .02, hy - .02, H + .05), "wood_dark")
    for s in (-1, 1):
        for i in range(3): board(mb, (-hx, s * (hy - .012), .065 + .122 * i), (hx, s * (hy - .012), .065 + .122 * i), .118, .024, (0, -1, 0)); board(mb, (s * (hx - .012), -hy + .01, .065 + .122 * i), (s * (hx - .012), hy - .01, .065 + .122 * i), .118, .024, (1, 0, 0))
    n = 7; A = lambda i: math.pi * (i / n); P = lambda a, q=0.: ((hy + q) * math.cos(a), H + .02 + (.215 + q) * math.sin(a))
    for i in range(n): (y0, z0), (y1, z1) = P(A(i)), P(A(i + 1)); m = Vector((0, (y0 + y1) / 2, (z0 + z1) / 2)); d = Vector((0, y1 - y0, z1 - z0)); board(mb, m + Vector((-hx, 0, 0)), m + Vector((hx, 0, 0)), d.length - .003, .024, Vector((0, d.z, -d.y)) * (1 if d.z * m.y - d.y > 0 else -1))
    for s in (-1, 1): mb.loft([[(s * (hx - .004), 0, H)] * 17, [(s * (hx - .004), *P(math.pi * k / 16, -.012)) for k in range(17)]], "wood_dark")
    for x in (-.36, 0., .36):
        for w, q, u in ((.034, .013, 0.),): mb.loft([[(x - w, *P(math.pi * k / 16, q)), (x - w, *P(math.pi * k / 16, q + .007)), (x + w, *P(math.pi * k / 16, q + .007)), (x + w, *P(math.pi * k / 16, q))] for k in range(17)], "iron_painted_black", close_sections=True, cap=True)
        for s in (-1, 1):
            mb.boxmm((x - .034, min(s * hy, s * (hy + .008)), 0), (x + .034, max(s * hy, s * (hy + .008)), H), "iron_painted_black")
            for z in (.05, .18, .31): mb.sphere((x, s * (hy + .009), z), .011, "iron_rusted", seg=6, rings=4)
        for k in (3, 6, 10, 13): y, z = P(math.pi * k / 16, .021); mb.sphere((x, y, z), .011, "iron_rusted", seg=6, rings=4)
    for z in (H - .012, H + .030):
        mb.boxmm((-hx - .008, -hy - .010, z - .013), (hx + .008, -hy + .004, z + .013), "iron_painted_black"); mb.boxmm((-hx - .008, hy - .004, z - .013), (hx + .008, hy + .010, z + .013), "iron_painted_black")
        for s in (-1, 1): mb.boxmm((min(s * hx, s * (hx + .008)), -hy, z - .013), (max(s * hx, s * (hx + .008)), hy, z + .013), "iron_painted_black")
    with mb.at(T(0, -hy - .012, H - .045) @ rot(90, 0, 0)): mb.lathe([(0, .016), (.045, .014), (.066, .008), (.072, -.004)], "brass_tarnished", seg=18); mb.cyl((0, .008, .012), .011, .008, "coal", seg=8); mb.boxmm((-.005, -.024, .012), (.005, .008, .020), "coal")
    mb.boxmm((-.022, -hy - .026, H - .02), (.022, -hy - .008, H + .075), "iron_painted_black")
    for s in (-1, 1): rope(mb, [(s * (hx + .012 + .035 * math.sin(math.pi * k / 8)), -.09 + .18 * k / 8, .27 - .05 * math.sin(math.pi * k / 8)) for k in range(9)], .011)
    mb.socket("socket_lid_hinge", (0, .27, .4))


# ------------------------------------------------------------------ iron
@piece("PR_Drum_Kerosene", FAM, snap=2, tags=["explodable"], note="55-gal steel drum 0.58 x 0.88 m, dented")
def _(mb):
    prof = [(.27, .012), (.295, 0), (.297, .018), (.288, .03), (.288, .27), (.300, .285), (.300, .305), (.288, .32), (.288, .56), (.300, .575), (.300, .595), (.288, .61), (.288, .85), (.297, .862), (.297, .88), (.284, .882), (.278, .862), (0, .858)]; rows = []; n = 24
    for q, z in prof[:-1]:
        row = []
        for i in range(n):
            a = TAU * i / n; d = .055 * math.exp(-((a - 4.4) / .42) ** 2 - ((z - .44) / .16) ** 2) + .035 * math.exp(-((a - 1.2) / .3) ** 2 - ((z - .75) / .09) ** 2); row.append((math.cos(a) * (q - d), math.sin(a) * (q - d), z))
        rows.append(row)
    mb.loft(rows, "iron_rusted", close_sections=True, cap=True); mb.lathe([(.034, .855), (.034, .874), (.026, .878), (0, .878)], "brass_tarnished", seg=10, base=(.16, .06, 0)); mb.lathe([(.020, .855), (.020, .868), (0, .870)], "iron_rusted", seg=8, base=(-.17, -.05, 0))


@piece("PR_Bollard", FAM, snap=2, note="cast-iron mooring bollard 0.6 m, three turns of hawser")
def _(mb):
    mb.lathe([(.31, 0), (.31, .035), (.295, .05), (.215, .058), (.185, .085), (.158, .15), (.146, .28), (.150, .38), (.178, .435), (.238, .468), (.252, .50), (.246, .535), (.200, .572), (.10, .592), (0, .597)], "iron_rusted", seg=22)
    for k in range(6): a = TAU * k / 6 + .3; mb.cyl((math.cos(a) * .262, math.sin(a) * .262, .045), .026, .022, "iron_rusted", seg=6)
    P = [(math.cos(TAU * i / 16) * (.183 + .006 * math.sin(i * .7)), math.sin(TAU * i / 16) * (.183 + .006 * math.sin(i * .7)), .165 + .062 * i / 16 + .006 * math.sin(i * 1.1)) for i in range(16 * 3 + 5)]; x, y, z = P[-1]
    rope(mb, P + [(x - .08, y + .10, z - .03), (x - .19, y + .20, z - .16), (x - .27, y + .27, .06), (x - .36, y + .30, .035), (x - .47, y + .27, .035)], .031)


@piece("PR_FireHydrant", FAM, snap=2, note="1920s cast-iron hydrant 0.8 m")
def _(mb):
    m = "iron_painted_black"; mb.lathe([(.165, 0), (.165, .035), (.15, .045), (.112, .06), (.105, .10), (.102, .50), (.112, .515), (.142, .525), (.146, .555), (.142, .575), (.118, .582), (.112, .62), (.088, .685), (.05, .725), (.035, .735), (.035, .775), (0, .778)], m, seg=20)
    for k in range(8): a = TAU * k / 8; mb.cyl((math.cos(a) * .130, math.sin(a) * .130, .57), .013, .018, m, seg=6); mb.cyl((math.cos(a) * .142, math.sin(a) * .142, .035), .014, .018, m, seg=6)
    for a, q, L in ((0, .052, .165), (180, .052, .165), (-90, .068, .175)):
        with mb.at(T(0, 0, .40) @ rot(0, 0, a) @ rot(0, 90, 0)): mb.lathe([(q, .06), (q, L - .035), (q + .014, L - .030), (q + .014, L), (q * .8, L + .012), (.018, L + .014), (.018, L + .036), (0, L + .036)], "brass_tarnished" if a != -90 else m, seg=12)
    rope(mb, [(.10 + .09 * k / 7, .04, .47 - .10 * math.sin(math.pi * k / 7) - .07 * k / 7) for k in range(8)], .005, "iron_rusted", seg=4)


@piece("PR_HitchingPost", FAM, snap=2, note="cast-iron hitching post 1.1 m, ring through an acorn head")
def _(mb):
    m = "iron_painted_black"; mb.lathe([(.10, 0), (.10, .03), (.075, .045), (.068, .10), (.048, .135), (.044, .55), (.040, .88), (.058, .90), (.062, .915), (.052, .93), (.046, .95), (.072, .985), (.078, 1.02), (.062, 1.065), (.028, 1.095), (.012, 1.115), (0, 1.118)], m, seg=14)
    for k in range(7): a = TAU * k / 7; mb.cyl_between((math.cos(a) * .046, math.sin(a) * .046, .16), (math.cos(a) * .042, math.sin(a) * .042, .86), .007, m, seg=4)
    rope(mb, [(.082 + .012 * math.cos(t), math.sin(TAU * k / 14) * .055, .955 + math.cos(TAU * k / 14) * .055) for k in range(15) for t in [TAU * k / 14]], .008, "iron_rusted", seg=5)


@piece("PR_Brazier", FAM, snap=2, tags=["light_fire_1700K"], note="iron tripod brazier 1.1 m; socket_fire at the coals")
def _(mb):
    r = mb.rng; m = "iron_rusted"
    for k in range(3): a = TAU * k / 3; q = lambda R, z: (math.cos(a) * R, math.sin(a) * R, z); mb.tube([q(.52, .015), q(.47, .02), q(.40, .30), q(.33, .62), q(.40, .90), q(.45, 1.02)], [.022, .024, .021, .021, .020, .016], m, seg=6)
    mb.tube(circ(.375, .42, 18), .010, m, seg=5, caps=False); mb.lathe([(0, .74), (.12, .745), (.26, .79), (.36, .87), (.415, .98), (.440, 1.05), (.452, 1.056), (.448, 1.066), (.425, 1.062), (.40, 1.0), (.33, .90), (0, .85)], m, seg=22)
    for i in range(34): a = r.uniform(0, TAU); d = .33 * math.sqrt(r.random()); hot = d < .24 and i % 3 != 0; mb.ico((math.cos(a) * d, math.sin(a) * d, .945 + .085 * (1 - d / .33) + r.uniform(-.015, .015)), r.uniform(.036, .062), "ember" if hot and i % 2 else "coal", subdiv=1, scale=(1, r.uniform(.7, 1), r.uniform(.6, .9)), displace=.5, seed=i)
    mb.ico((0, 0, .93), .33, "coal", subdiv=2, scale=(1, 1, .22), displace=.3, seed=6); mb.socket("socket_fire", (0, 0, 1.05))


# ------------------------------------------------------------------ rope
@piece("PR_RopeCoil", FAM, snap=2, note="coiled hawser 0.8 m, its end thrown over")
def _(mb):
    P = []; n = 15; R = [(.36, .032), (.295, .032), (.232, .032), (.345, .088), (.282, .088), (.345, .142), (.29, .142)]; r = mb.rng
    for k, (q, z) in enumerate(R):
        for i in range(n): t = i / n; f = min(1, max(0, (t - .8) / .2)); q2, z2 = R[min(k + 1, len(R) - 1)]; a = TAU * t + .2 * k; e = q + (q2 - q) * f + r.uniform(-.006, .006); P.append((math.cos(TAU * t) * e, math.sin(TAU * t) * e * .97, z + (z2 - z) * f + .006 * math.sin(i * 1.9 + k)))
    x, y, z = P[-1]; rope(mb, P + [(x + .03, y + .10, z + .035), (.18, .06, .20), (.03, .10, .205), (-.16, .14, .20), (-.31, .20, .185), (-.42, .26, .10), (-.47, .30, .035), (-.55, .30, .032), (-.62, .24, .032)], .031)


# ------------------------------------------------------------------ churchyard
G = "stone_worn"
arch = lambda w, h, n=8: [(-w, -.12), (w, -.12), (w, h)] + [(w * math.cos(math.pi * k / n), h + w * math.sin(math.pi * k / n)) for k in range(1, n)] + [(-w, h)]


def mound(mb, seed, s=(1.35, 1., .14)): mb.ico((0, -.42, -.01), .38, "mud", subdiv=3, scale=s, displace=.35, dscale=1.8, seed=seed, flatten_below=0.)


@piece("PR_Gravestone_Rounded", FAM, snap=2, note="slate headstone 0.6 x 1.0 m, round top, a sunk field for the name")
def _(mb):
    with mb.at(rot(-4, 0, 3)):
        slab(mb, [(-.30, -.12), (.30, -.12), (.30, .70), (.245, .74)] + [(.225 * math.cos(math.pi * k / 8), .78 + .24 * math.sin(math.pi * k / 8)) for k in range(9)] + [(-.245, .74), (-.30, .70)], .085, G, 2, panel=.045)
        for z, w in ((.60, .13), (.52, .16), (.44, .11), (.30, .15), (.23, .09)): mb.boxmm((-w, -.033, z), (w, -.0295, z + .016), "coal")  # what is left of the lettering
    mound(mb, 2)


@piece("PR_Gravestone_Cross", FAM, snap=2, note="granite ringed cross 1.4 m on a plinth")
def _(mb):
    hewn(mb, (.32, .22), (.29, .19), -.06, .16, G, 3, cell=.09, bevel=.03, chips=.05); hewn(mb, (.23, .15), (.19, .12), .14, .32, G, 4, cell=.07, bevel=.025, chips=.04)
    with mb.at(rot(2, 1.5, 0)):
        a, b, c = .062, .085, .30; slab(mb, [(-b, .26), (b, .26), (a, .88), (a, .94), (c, .915), (c + .01, 1.105), (a, 1.08), (a, 1.14), (b, 1.40), (-b, 1.40), (-a, 1.14), (-a, 1.08), (-c - .01, 1.105), (-c, .915), (-a, .94), (-a, .88)], .13, G, 7, step=.08)
        mb.tube([(math.cos(TAU * k / 20) * .205, 0, 1.01 + math.sin(TAU * k / 20) * .205) for k in range(21)], .033, G, seg=6, caps=False)


@piece("PR_Gravestone_Obelisk", FAM, snap=2, note="family obelisk 2.4 m")
def _(mb):
    hewn(mb, .46, .44, -.06, .20, G, 11, bevel=.04, chips=.09); hewn(mb, .34, .33, .18, .30, G, 12, bevel=.03, chips=.05); hewn(mb, .285, .28, .28, .74, G, 13, bevel=.03, rough=.012, chips=.06); hewn(mb, .335, .31, .72, .82, G, 14, bevel=.03, chips=.06)
    hewn(mb, .225, .135, .80, 2.20, G, 15, turn=.02, rough=.014, bevel=.035, chips=.08); hewn(mb, .14, .02, 2.185, 2.38, G, 16, turn=.02, cell=.06, rough=.008, bevel=.02, chips=.02); mb.boxmm((-.19, -.289, .38), (.19, -.27, .66), "rock_wet")


@piece("PR_Gravestone_Leaning", FAM, snap=2, note="broken, leaning slab with a fallen top piece")
def _(mb):
    with mb.at(rot(14, 0, -6)): slab(mb, [(-.31, -.14), (.31, -.14), (.31, .50), (.22, .55), (.13, .66), (.04, .60), (-.06, .59), (-.15, .70), (-.24, .67), (-.31, .74)], .095, G, 5, step=.06)
    with mb.at(T(.30, -.62, .055) @ rot(-83, 0, 28)): slab(mb, [(-.27, .02), (-.16, -.03), (-.05, .08), (.08, .06), (.18, -.02), (.29, -.05)] + [(.29 * math.cos(math.pi * k / 7), .16 + .24 * math.sin(math.pi * k / 7)) for k in range(8)], .095, G, 9, step=.06)
    for i, (x, y, s) in enumerate(((-.12, -.42, .05), (-.02, -.30, .035), (.52, -.36, .045), (.05, -.78, .03))): mb.ico((x, y, s * .4), s, G, subdiv=1, scale=(1.2, .9, .7), displace=.5, seed=i)
    mound(mb, 5, (1.2, .8, .10))


@piece("PR_Gravestone_Ledger", FAM, snap=2, note="table tomb 2.0 x 1.0 x 0.8 m")
def _(mb):
    hewn(mb, (1.02, .52), (1.0, .50), -.05, .10, G, 21, cell=.17, bevel=.03, chips=.08); hewn(mb, (.86, .37), (.86, .37), .08, .62, G, 22, cell=.18, bevel=.025, rough=.012, chips=.04); hewn(mb, (1.05, .55), (1.02, .52), .66, .80, G, 24, turn=.015, cell=.15, bevel=.035, rough=.014, chips=.13); hewn(mb, (.95, .45), (.98, .48), .60, .68, G, 23, cell=.3, bevel=.02, chips=.04)
    for x in (-1, 1):
        for y in (-1, 1): mb.lathe([(.082, .09), (.082, .13), (.060, .15), (.068, .30), (.052, .50), (.062, .55), (.082, .57), (.082, .62)], G, seg=12, base=(x * .89, y * .40, 0))
    for x in (-.45, .45): mb.boxmm((x - .30, -.386, .18), (x + .30, -.36, .54), "rock_wet")


# ------------------------------------------------------------------ farm
@piece("PR_Haystack", FAM, cls="prop", snap=4, note="weathered rick 3.6 m dia x 2.8 m with stack pole, straw rope and stones to hold it")
def _(mb):
    r = mb.rng; n = 26; H = 2.72; S = lambda t: 1.62 * (1 + .13 * math.sin(math.pi * min(t / .42, 1))) * (1 - t ** 2.5) ** .72 + .05
    def at(a, t): d = S(t) * (1 + .11 * fbm3((math.cos(a), math.sin(a), t * 2.4), 1.4, 3, (2, 2, 2)) + .035 * fbm3((math.cos(a) * 3, math.sin(a) * 3, t * 9), 1.6, 2, (5, 1, 2))); return Vector((math.cos(a) * d + .12 * t, math.sin(a) * d, H * t))
    lv = 15; rows = [[at(TAU * i / n, k / lv) for i in range(n)] for k in range(lv + 1)]; s = [0]
    for k in range(lv): s.append(s[-1] + (rows[k + 1][0] - rows[k][0]).length)
    skin(mb, rows, [[(3 * i / n * 1.8, s[k] / 2) for i in range(n + 1)] for k in range(lv + 1)], "hay"); mb.tube([(.10, 0, 2.3), (.13, .01, 3.0), (.12, .03, 3.35)], [.05, .045, .035], "bark", seg=7)
    tufts(mb, [(p, (p.x, p.y, .1)) for a, t in [(r.uniform(0, TAU), r.random() ** 1.6 * .93) for _ in range(170)] for p in [at(a, t)]], .24, w=.016)
    for k in range(5):
        a = TAU * k / 5 + .4; P = [at(a + .10 * math.sin(t * 6), t) * 1.0 for t in [.99 - .78 * j / 9 for j in range(10)]]; P = [p + Vector((p.x, p.y, .25)).normalized() * .02 for p in P]; e = P[-1]; rope(mb, P + [e + Vector((math.cos(a) * .05, math.sin(a) * .05, -.16))], .018); mb.ico(e + Vector((math.cos(a) * .06, math.sin(a) * .06, -.24)), .10, "rock_wet", subdiv=2, scale=(1, .9, 1.2), displace=.4, seed=k)


@piece("PR_HayBale", FAM, snap=2, tags=["cover"], note="tied square bale 1.0 x 0.5 x 0.4 m")
def _(mb):
    r = mb.rng; hewn(mb, (.50, .25), (.485, .24), 0, .405, "hay", 31, cell=.065, rough=.034, bevel=.06, chips=.03)
    for x in (-.24, .23): rope(mb, [(x + .008 * math.sin(k), .243 * max(-1, min(1, 1.35 * math.cos(TAU * k / 20))), .203 + .200 * max(-1, min(1, 1.35 * math.sin(TAU * k / 20)))) for k in range(21)], .009, seg=4, caps=False)
    q = []
    for _ in range(120): f = r.randrange(5); a, b = r.uniform(-.95, .95), r.uniform(-.9, .9); q.append((((a * .49, b * .24, .40), (0, 0, 1)), ((a * .49, -.24, .2 + b * .19), (0, -1, 0)), ((a * .49, .24, .2 + b * .19), (0, 1, 0)), ((-.49, a * .24, .2 + b * .19), (-1, 0, 0)), ((.49, a * .24, .2 + b * .19), (1, 0, 0)))[f])
    tufts(mb, q, .085, w=.005)


def pumpkin(mb, c, R, seed=0., lv=11):
    r = mb.rng; ribs = r.choice([9, 10, 11]); n = ribs * (4 if lv > 8 else 3); sq = r.uniform(.66, .84); lx, ly = r.uniform(-.10, .10), r.uniform(-.10, .10); rows = []; uvs = []
    for k in range(lv + 1):
        t = k / lv; a = math.pi * (t - .5); q = max(math.cos(a), 0) ** .82 * R * 1.12 + .004; z = R * sq * (math.sin(a) + 1); z -= R * .20 * math.exp(-((t - 1) / .10) ** 2); row = []
        for i in range(n): b = TAU * i / n; g = abs(math.cos(ribs * b / 2)) ** .55; d = q * (.875 + .125 * g) * (1 + .07 * fbm3((math.cos(b), math.sin(b), seed * 3 + t), 1.2, 2)); row.append((c[0] + math.cos(b) * d + lx * z, c[1] + math.sin(b) * d + ly * z, c[2] + z * (1 + .05 * math.cos(b + seed)) - .01))
        rows.append(row); uvs.append([(ribs * i / n / 10 + seed * .37, t) for i in range(n + 1)])
    skin(mb, rows, uvs, "pumpkin"); z = c[2] + R * sq * 1.80; x, y = c[0] + lx * z, c[1] + ly * z; d = r.uniform(0, TAU); e = lambda s: s * R * .30
    mb.tube([(x, y, z - R * .06), (x, y, z + R * .10), (x + math.cos(d) * e(.35), y + math.sin(d) * e(.35), z + R * .24), (x + math.cos(d) * e(1), y + math.sin(d) * e(1), z + R * .33)], [R * .15, R * .085, R * .065, R * .085], "bark", seg=6)


@piece("PR_Pumpkin", FAM, snap=2, note="single field pumpkin 0.45 m")
def _(mb): pumpkin(mb, (0, 0, 0), .235, 1.)


@piece("PR_Pumpkin_Patch", FAM, snap=2, note="six pumpkins on a dead vine, 2 m patch")
def _(mb):
    r = mb.rng; P = []
    for x, y, R in ((-.62, -.42, .25), (.08, -.66, .17), (.68, -.18, .22), (-.12, .10, .28), (.55, .62, .16), (-.66, .58, .20)): pumpkin(mb, (x, y, 0), R, r.uniform(0, 9), 7); P.append((x, y, R))
    for i in range(len(P) - 1):
        (x, y, a), (u, v, b) = P[i], P[i + 1]; w = [(x + (u - x) * t + .13 * math.sin(t * 9 + i), y + (v - y) * t + .13 * math.cos(t * 7 + i), .018 + .03 * abs(math.sin(t * 11))) for t in [k / 9 for k in range(10)]]; mb.tube(w, [.014 - .0008 * k for k in range(10)], "bark", seg=4)
        for q in w[1:-1:2]:  # leaves gone to paper
            s = r.uniform(.07, .12); d = r.uniform(0, TAU); R_ = [(q[0] + math.cos(d + TAU * k / 7) * s * (1 if k % 2 else .62), q[1] + math.sin(d + TAU * k / 7) * s * (1 if k % 2 else .62), q[2] + .03 + r.uniform(-.02, .05)) for k in range(7)]
            for k in range(7): mb.quad([(q[0], q[1], q[2] + .035), R_[k], R_[(k + 1) % 7]], "burlap")


@piece("PR_Scarecrow_Frame", FAM, snap=2, tags=["spawner_scarecrow"], note="post and crossbar with sack head, coat and hat; socket_spawn at the base")
def _(mb):
    r = mb.rng; mb.tube([(0, 0, -.1), (.015, 0, .7), (-.01, .01, 1.5), (.01, 0, 2.2)], [.062, .055, .05, .045], "bark", seg=8); mb.tube([(-.98, .03, 1.70), (-.4, .02, 1.80), (.3, .03, 1.79), (.96, .01, 1.66)], [.032, .038, .038, .028], "bark", seg=7); rope(mb, [(.075 * math.cos(1.9 * k), .075 * math.sin(1.9 * k), 1.72 + .0125 * k) for k in range(12)], .014)
    rows = []; n = 20; lv = 9  # the coat: hangs from the bar, open in front, ragged below
    for k in range(lv + 1):
        t = k / lv; z = 1.86 - .92 * t; wx = .27 - .05 * math.sin(math.pi * t) + .06 * t; wy = .11 + .06 * t; row = []
        for i in range(n):
            a = math.radians(-90 + 14 + 332 * i / (n - 1)); f = 1 + .10 * math.sin(a * 5 + t * 2) * t + .05 * fbm3((a, t * 3, 1), 1.5, 2); e = (.10 * abs(fbm3((a * 2.2, 7, 3), 2.3, 2)) + .05 * math.sin(i * 2.4)) if k == lv else 0; s = 1 - .55 * max(0, .16 - t) / .16; row.append((math.cos(a) * wx * f * s, math.sin(a) * wy * f * s, z + e - .05 * abs(math.cos(a)) * (1 - t)))
        rows.append(row)
    mb.loft(rows, "wool_coat")
    for s in (-1, 1):
        rows = []
        for k in range(8):
            t = k / 7; x = s * (.17 + .66 * t); z = 1.80 - .10 * t - .03 * math.sin(math.pi * t); w = .095 - .012 * t; row = []
            for i in range(10): a = TAU * i / 10; dr = 1.5 if math.sin(a) < 0 else .75; row.append((x + (.05 * math.sin(i * 2.7) if k == 7 else 0), .02 + math.cos(a) * w * .75, z + math.sin(a) * w * dr * (1 + .12 * math.sin(t * 16 + a))))
            rows.append(row)
        mb.loft(rows if s > 0 else [q[::-1] for q in rows], "wool_coat", close_sections=True); tufts(mb, [((s * .86, .02 + r.uniform(-.04, .04), 1.66 + r.uniform(-.05, .05)), (s * 2, 0, -.6)) for _ in range(16)], .20, w=.007)
    tufts(mb, [((r.uniform(-.2, .2), r.uniform(-.1, .1), 1.0), (0, 0, -2)) for _ in range(26)], .24, w=.008); tufts(mb, [((r.uniform(-.08, .08), r.uniform(-.08, .08), 1.98), (0, -.4, -1)) for _ in range(12)], .13, w=.006)
    mb.ico((.012, -.02, 2.15), .165, "burlap", subdiv=3, scale=(.95, .92, 1.18), displace=.22, dscale=1.6, seed=3); rope(mb, circ(.088, 1.985, 12), .013, caps=False)
    for x in (-.055, .065): mb.sphere((x, -.158, 2.17), .024, "coal", seg=8, rings=5, scale=(1, .5, 1.1))
    mb.tube([(-.07, -.150, 2.085), (-.02, -.166, 2.070), (.04, -.164, 2.074), (.08, -.146, 2.095)], .006, "coal", seg=4)
    with mb.at(T(.012, -.01, 2.27) @ rot(-7, 5, 0)): mb.loft([[(math.cos(TAU * i / 20) * q * (1 + .04 * math.sin(3 * TAU * i / 20)), math.sin(TAU * i / 20) * q, z + (.028 * math.sin(2 * TAU * i / 20 + 1) if q > .2 else 0)) for i in range(20)] for q, z in ((.13, -.01), (.315, -.018), (.318, -.006), (.158, .012), (.142, .05), (.135, .15), (.105, .188), (.05, .168))], "wool_coat", close_sections=True, cap=True)
    mb.socket("socket_spawn", (0, -.6, 0))
