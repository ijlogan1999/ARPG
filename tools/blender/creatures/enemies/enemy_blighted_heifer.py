"""Blighted Heifer (enemy_blighted_heifer) - 1.5 m at shoulder, 2.6 m long, custom quadruped rig.

A dairy cow that went on standing after it should have lain down: hooks, pins and every rib show, the flank is sunk,
the coat has come away in patches and the hide under it is cracked like old paint. The left flank has split; between
the ribs something burns that is not fire. The mouth will not close over too many teeth, and they are human molars.
The hocks bend the wrong way. The brass bell on its rotting collar never rings.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, quad, flesh
from crlib.quad import P

EID = "enemy_blighted_heifer"
D, U = P(0, -.640, -.768), P(0, -.768, .640)  # along the head, and up out of the forehead


def skeleton():
    spine = [P(0, 0.95, 1.30), P(0, 0.5, 1.25), P(0, 0.0, 1.27), P(0, -0.45, 1.36), P(0, -0.7, 1.40)]
    neck = [P(0, -0.98, 1.2), P(0, -1.18, 0.98)]
    head = [P(0, -1.2, 0.98), P(0, -1.5, 0.62)]
    tail = [P(0, 1.12, 1.25), P(0, 1.2, 0.95), P(0, 1.22, 0.65), P(0, 1.22, 0.4)]
    legs = {}
    for side, sx in (("l", 1), ("r", -1)):
        x = 0.17 * sx
        legs["f" + side] = [P(x, -0.62, 1.22), P(x * 1.05, -0.56, 0.86), P(x, -0.6, 0.46), P(x, -0.6, 0.13), P(x, -0.66, 0.0)]
        x = 0.19 * sx
        legs["b" + side] = [P(x, 0.9, 1.18), P(x, 0.72, 0.84), P(x, 0.62, 0.48), P(x, 0.8, 0.13), P(x, 0.76, 0.0)]
    return dict(spine=spine, neck=neck, head=head, tail=tail, legs=legs)


def h(u, v, x=0.): return P(x, -1.2, .98) + D * u * .375 + U * v


WOUND = P(.25, .16, 1.04)


def hide(L):
    b = flesh.Vol((-.42, -1.66, -.02), (.42, 1.36, 1.62), .0085)
    b.tube([P(0, 1.10, 1.23), P(0, .92, 1.21), P(0, .60, 1.14), P(0, .2, 1.07), P(0, -.25, 1.06), P(0, -.60, 1.14), P(0, -.86, 1.21)], [(.10, .10), (.175, .165), (.165, .225), (.235, .325), (.235, .345), (.185, .315), (.10, .20)], k=.03)
    b.tube([P(0, -.62, 1.24), P(0, -.80, 1.24), P(0, -.98, 1.17), P(0, -1.12, 1.05), P(0, -1.19, .97)], [(.13, .22), (.098, .185), (.078, .145), (.072, .120), (.075, .105)], k=.07)
    b.tube([P(0, -.66, .86), P(0, -.84, .93), P(0, -1.0, .98)], [(.020, .07), (.014, .06), (.012, .03)], k=.05)  # dewlap
    # head
    b.tube([h(-.10, .01), h(.10, .02), h(.30, .012), h(.55, -.005), h(.80, -.012), h(1.0, -.018)], [(.088, .080), (.108, .100), (.106, .098), (.088, .086), (.092, .080), (.104, .076)], k=.03)
    b.ball(h(1.02, -.012), (.104, .044, .064), .03); b.ridge([h(1.06, .035, -.07), h(1.10, .042), h(1.06, .035, .07)], .012, .008); b.ridge([h(1.15, .02), h(1.15, -.03), h(1.12, -.06)], .007, -.009)
    b.tube([h(-.02, -.09), h(.25, -.125), h(.60, -.128), h(.92, -.122)], [(.074, .066), (.070, .054), (.062, .040), (.064, .032)], k=.02)
    b.tube([h(.50, -.075), h(.75, -.077), h(1.12, -.080)], [(.10, .010), (.10, .017), (.10, .022)], k=.012, cut=True)  # it will not close
    for s in (1, -1):
        b.ball(h(.27, .030, .093 * s), (.026, .036, .034), .025); b.ball(h(.33, .008, .118 * s), (.022, .025, .021), .010, cut=True); b.ridge([h(.26, .018, .110 * s), h(.33, .036, .118 * s), h(.42, .014, .108 * s)], .009, .012); b.ridge([h(.26, .002, .110 * s), h(.33, -.020, .116 * s), h(.42, .006, .108 * s)], .008, .009); b.ridge([h(.20, .052, .072 * s), h(.30, .054, .096 * s), h(.42, .020, .080 * s)], .012, .010)
        b.ridge([h(.36, -.035, .085 * s), h(.55, -.030, .066 * s), h(.75, -.020, .056 * s)], .014, .009); b.lump(h(.52, .012, .066 * s), (.03, .035, .03), -.012); b.ball(h(1.09, .012, .056 * s), (.020, .026, .017), .007, cut=True); b.ridge([h(1.02, .030, .040 * s), h(1.06, .040, .066 * s), h(1.10, .020, .088 * s), h(1.10, -.012, .080 * s)], .008, .009)  # nostrils that stand open
        ear = [h(-.04, .015, .085 * s), h(-.06, -.005, .150 * s), h(.02, -.035, .215 * s), h(.10, -.055, .245 * s)]; b.tube(ear, [(.022, .020), (.040, .013), (.036, .010), (.008, .006)], k=.015, x=(0, -.6, -.8)); b.tube([q + D * 0 + P(0, -.018, .004) for q in ear[1:3]], [(.026, .010), (.020, .008)], k=.008, x=(0, -.6, -.8), cut=True)
        # haunch: hook, pin, thigh; the hollow in front of it
        b.tube([P(.02 * s, .86, 1.32), P(.09 * s, .80, 1.31), P(.152 * s, .745, 1.285)], [.055, .055, .046], k=.07); b.ball(P(.095 * s, 1.10, 1.285), (.035, .045, .035), .04); b.lump(P(.20 * s, .50, 1.24), (.10, .13, .09), -.040); b.lump(P(.10 * s, .97, 1.31), (.05, .07, .05), -.020)
        l = L["legs"]["b" + ("l" if s > 0 else "r")]; x = l[0][0]
        b.tube([P(.13 * s, .92, 1.20), P(.165 * s, .85, 1.05), P(x, .74, .87), P(x, .67, .68), P(x, .625, .50)], [(.085, .150), (.082, .150), (.062, .100), (.040, .060), (.034, .046)], k=.05); b.ball(P(x, .60, .475), (.036, .046, .052), .025); b.tube([P(x, .625, .47), P(x, .71, .30), P(x, .79, .15)], [(.024, .030), (.021, .025), (.027, .032)], k=.02); b.ridge([P(x, .72, .56), P(x, .70, .44), P(x, .76, .28)], .012, .009); b.ball(P(x, .80, .125), (.032, .037, .034), .02); b.tube([P(x, .80, .12), P(x, .775, .055)], [(.029, .032), (.036, .042)], k=.02); b.ridge([P(x + .05 * s, .84, 1.12), P(x + .035 * s, .74, .92), P(x + .01 * s, .65, .66)], .022, -.012)
        # shoulder, foreleg
        l = L["legs"]["f" + ("l" if s > 0 else "r")]; x = l[0][0]
        b.tube([P(.105 * s, -.52, 1.36), P(.155 * s, -.60, 1.18), P(.165 * s, -.64, 1.02), P(x * 1.03, -.56, .86)], [(.040, .10), (.055, .13), (.060, .115), (.052, .078)], k=.05); b.ridge([P(.115 * s, -.47, 1.40), P(.185 * s, -.55, 1.22), P(.215 * s, -.66, 1.05)], .024, .018); b.ridge([P(.15 * s, -.39, 1.36), P(.215 * s, -.44, 1.18), P(.225 * s, -.50, 1.00)], .030, -.016)
        b.tube([P(x * 1.04, -.565, .86), P(x, -.585, .66), P(x, -.60, .48)], [(.050, .070), (.036, .048), (.031, .036)], k=.03); b.ball(P(x, -.607, .455), (.036, .040, .048), .02); b.tube([P(x, -.60, .45), P(x, -.60, .28), P(x, -.60, .15)], [(.025, .029), (.021, .025), (.026, .031)], k=.015); b.ridge([P(x, -.565, .42), P(x, -.572, .28), P(x, -.565, .16)], .010, .007); b.ball(P(x, -.60, .130), (.031, .036, .032), .02); b.tube([P(x, -.60, .12), P(x, -.625, .055)], [(.028, .031), (.035, .041)], k=.02)
        for k in range(11):  # ribs
            y = -.36 + k * .085; w = .235 * (1 - .10 * abs(k - 4) / 5); b.ridge([P(.05 * s, y - .02, 1.385), P((w - .03) * s, y, 1.27), P((w + .01) * s, y + .035, 1.06), P((w - .035) * s, y + .06, .86), P(.10 * s, y + .02, .76)], .018, .015 - .0007 * k)
        b.ball(P(.045 * s, .60, .850), (.020, .022, .040), .02); b.ridge([P(.07 * s, -.80, 1.12), P(.06 * s, -1.0, 1.04), P(.055 * s, -1.14, .92)], .020, -.014); b.ridge([P(.09 * s, -.74, 1.33), P(.065 * s, -.95, 1.23), P(.06 * s, -1.12, 1.10)], .022, .010)
    for k in range(19):  # the ridge of the back
        y = 1.06 - k * .097 + .012 * math.sin(k * 2.7); z = np.interp(y, [-.70, -.45, 0, .5, .95, 1.1], [1.462, 1.412, 1.388, 1.366, 1.366, 1.325]); b.ball(P(0, y, z), (.014 + .003 * math.sin(k * 1.9), .026, .022 + .006 * math.sin(k * 4.1)), .03)
    b.ball(P(0, .60, .905), (.085, .11, .055), .04)
    for x, y in ((.05, .54), (-.05, .55)): b.tube([P(x, y, .87), P(x * 1.1, y, .81)], [.016, .010], k=.015)
    # the split: hide gone, the ribs still there
    b.ball(WOUND + P(.03, -.03, .015), (.17, .130, .095), .012, cut=True); b.ball(WOUND + P(.03, .10, -.035), (.16, .115, .060), .010, cut=True); b.ball(WOUND + P(.03, -.12, -.050), (.15, .085, .040), .010, cut=True); b.ball(WOUND + P(.03, .03, .090), (.15, .050, .055), .010, cut=True)
    for k in range(5): y = -.02 + k * .085; b.tube([P(.09, y - .01, 1.24), P(.180, y, 1.16), P(.212, y + .022, 1.04), P(.185, y + .045, .92), P(.10, y + .04, .84)], [(.012, .017)] * 5, k=.008, x=(0, 1, 0))
    b.ridge([WOUND + P(.0, .205 * math.cos(a) * (1 + .10 * math.sin(3 * a)), .130 * math.sin(a) * (1 + .14 * math.sin(4 * a + 1))) for a in np.linspace(0, 2 * math.pi, 25)], .016, .012, n=60, fade=False)
    V, F = b.mesh(.004, 9., 3); wd = lambda V: np.linalg.norm((V - WOUND) / (.20, .20, .13), axis=1) - .75 * (flesh.noise(V, 9., 5) - .5)

    def bald(V): return np.clip((flesh.noise(V, 3.2, 7) + .25 * np.exp(-(wd(V) - 1) ** 2 * 3) * (V[:, 0] > 0) + .10 * np.clip((.55 - V[:, 2]) / .5, 0, 1) - .60 + .05 * (flesh.noise(V * (1, .25, .6), 70., 44, 2) - .5)) * 14, 0, 1)

    def tight(V): return np.clip((flesh.noise(V, 4.2, 41) - .47) * 7, 0, 1)  # it cracks where it has to stretch, not everywhere

    def net(V): q = 1 + .9 * (flesh.noise(V, 2.6, 42) - .5); return flesh.cells(V * (1, .8, .65) + .075 * np.stack([flesh.noise(V, 7, 50 + i) - .5 for i in range(3)], 1), 14., 3) * q

    def wrinkle(V, N):
        c = net(V); fine = flesh.cells(V, 38., 4); k = bald(V); inside = np.clip((1 - wd(V)) * 8, 0, 1) * (V[:, 0] > .02); hair = flesh.noise(V * (1, .22, .55), 150., 6, 2) - .5
        bend = tight(V); return (1 - inside) * (k * bend * (-.0040 * np.exp(-(c / .07) ** 2) - .0014 * np.exp(-(fine / .10) ** 2)) + (1 - k) * (.0022 * hair + .0016)) + inside * .002 * (flesh.noise(V, 50, 8) - .5)

    def colour(V, N, cav):
        n = len(V); coat = np.repeat(flesh.hexc("#7D7463")[None], n, 0) * (.80 + .40 * flesh.noise(V * (1, .3, .6), 60., 11, 3))[:, None]
        spot = np.clip((flesh.noise(V + P(.3, .1, 0), 2.1, 23, 3) - .485 + .055 * (flesh.noise(V * (1, .22, .55), 85., 45, 2) - .5) + .05 * (flesh.noise(V, 11., 46, 2) - .5)) * 60, 0, 1); coat = flesh.mix(coat, flesh.hexc("#3B332B") * (.8 + .4 * flesh.noise(V, 40, 12))[:, None], spot)  # the pattern she was known by
        skin = np.repeat(flesh.hexc("#8C8172")[None], n, 0) * (.78 + .4 * flesh.noise(V, 7., 13))[:, None]; skin = flesh.mix(skin, flesh.hexc("#7C5F55"), .5 * np.clip((flesh.noise(V, 5, 31) - .5) * 6, 0, 1)); crack = np.exp(-(net(V) / (.02 + .07 * flesh.noise(V, 6, 43))) ** 2) * tight(V); skin = flesh.mix(skin, flesh.hexc("#332722"), .75 * crack)
        k = bald(V); c = flesh.mix(coat, skin, k); u = (V - P(0, -1.2, .98)) @ D / .375; head = V[:, 1] < -1.12
        c = flesh.mix(c, flesh.hexc("#4A3B36"), np.clip((u - .86) * 9, 0, 1) * head * .85)  # wet muzzle
        q = np.clip((.70 - V[:, 2]) / .55, 0, 1) * (.35 + .75 * flesh.noise(V, 8, 14)); c = flesh.mix(c, flesh.hexc("#2F2A22"), np.clip(q, 0, .85))  # field mud
        c = c * np.clip(1 + .10 * cav, .62, 1.22)[:, None]; w = wd(V); left = V[:, 0] > .02; inside = np.clip((1 - w) * 7, 0, 1) * left; rim = np.exp(-((w - 1.05) / .13) ** 2) * left
        c = flesh.mix(c, flesh.hexc("#5A2F29"), .75 * rim); deep = np.clip((.185 - V[:, 0]) / .05, 0, 1); meat = flesh.mix(np.repeat(flesh.hexc("#8C7F68")[None], n, 0), flesh.hexc("#3C1F1E"), deep); c = flesh.mix(c, meat * (.7 + .6 * flesh.noise(V, 25, 15))[:, None], inside)
        mouth = head * np.clip(1 - np.abs((V - P(0, -1.2, .98)) @ U + .078) / .022, 0, 1) * (u > .48); c = flesh.mix(c, flesh.hexc("#43201F"), np.clip(mouth * 1.6, 0, 1)); socket = head * np.exp(-(np.linalg.norm(np.abs(V) * (1, 0, 0) + V * (0, 1, 1) - h(.33, .006, .117), axis=1) / .024) ** 2); c = flesh.mix(c, flesh.hexc("#241C1A"), socket)
        g = inside * np.clip((.150 - V[:, 0]) / .05, 0, 1) * np.clip((flesh.noise(V, 13, 16) - .50) * 7, 0, 1); glow = flesh.hexc("#B8FF2E") * (g * .22 * np.clip((.11 - V[:, 0]) / .04, 0, 1))[:, None]; seep = inside * (1 - deep) * .01 + rim * crack * .06; glow = glow + flesh.hexc("#B8FF2E") * seep[:, None]
        r = .86 - .22 * k - .30 * np.clip((u - .9) * 9, 0, 1) * head - .40 * inside; return np.clip(c, .11, .85), r, np.zeros(n), glow
    return flesh.part("hide", V, F, colour, 11000, wrinkle, 1.)


plain = flesh.plain


def build():
    core.reset_scene(); L = skeleton(); arm = rig.make_armature(quad.quad_specs(L)); parts = [hide(L)]
    b = flesh.Vol((-.29, -.78, -.01), (.29, .92, .12), .006)
    for k, l in L["legs"].items():
        y = (-.645 if k[0] == "f" else .755); x = l[0][0]
        for s in (-1, 1): b.tube([P(x + .019 * s, y + .035, .070), P(x + .021 * s, y - .005, .036), P(x + .020 * s, y - .045, .016)], [(.020, .040), (.022, .046), (.018, .026)], k=.008); b.ball(P(x + .018 * s, y + .062, .085), (.010, .010, .014), .006)
    b.f = np.maximum(b.f, (.0 - (b.lo[2] + b.c * np.arange(b.n[2])))[None, None, :].astype(np.float32)); parts.append(flesh.part("hooves", *b.mesh(.002, 40), plain("#3A332C", .6), 1100, share=.8))
    b = flesh.Vol((-.24, -1.62, .55), (.24, -1.05, 1.30), .0036)
    b.tube([h(-.10, .065, .060), h(-.18, .085, .115), h(-.30, .125, .150), h(-.40, .185, .140)], [.023, .019, .013, .003], k=.005); b.tube([h(-.10, .065, -.060), h(-.17, .082, -.112), h(-.23, .100, -.135)], [.023, .019, .016], k=.005)
    parts.append(flesh.part("horns", *b.mesh(.0015, 60), plain("#7E735E", .55, seed=5), 500, share=.9))
    b = flesh.Vol((-.09, -1.58, .52), (.09, -1.20, .92), .0024); r = np.random.default_rng(3)
    for up in (0, 1):
        for i in range(13):  # rows of molars, crowded, far too far forward
            u = .54 + i * .040; a = np.clip((u - .86) / .17, 0, 1); x = .061 * (1 - .45 * a ** 2) - .004
            for s in (1, -1):
                if r.random() < .24: continue
                v = (-.063 if up else -.098) + r.uniform(-.008, .006); c = h(u + r.uniform(-.004, .004), v, x * s); b.tube([c + U * (.012 if up else -.012), c + U * (-.003 if up else .003)], np.array([(.0078, .0068), (.0088, .0080)]) * r.uniform(.75, 1.2), k=.002); [b.ball(c + U * (-.007 if up else .007) + D * dx + P(dy, 0, 0), .0042, .003) for dx in (-.004, .004) for dy in (-.0042, .0042)]
    gum = flesh.Vol((-.12, -1.58, .52), (.12, -1.20, .92), .003)
    for s in (1, -1):
        for v in (-.052, -.110): gum.tube([h(u, v + .004 * math.sin(u * 23), (.061 * (1 - .45 * np.clip((u - .86) / .17, 0, 1) ** 2) - .004) * s) for u in np.linspace(.50, 1.03, 9)], [(.0115, .0100)] * 9, k=.004)
    parts.append(flesh.part("gums", *gum.mesh(.002, 60), plain("#5E3431", .35, seed=12, f=50), 700, share=.8))
    parts.append(flesh.part("molars", *b.mesh(), plain("#A2906B", .35, seed=9, f=60), 2000, share=1.))
    b = flesh.Vol((-.13, -1.38, .82), (.13, -1.24, .94), .003); [b.ball(h(.33, .008, .109 * s), .0225, .002) for s in (1, -1)]
    parts.append(flesh.part("eyes", *b.mesh(), plain("#2E2521", .08, dirt=.3), 260, share=.8))
    # tail
    b = flesh.Vol((-.09, 1.02, .16), (.09, 1.36, 1.36), .006); t = L["tail"]; b.tube([P(0, 1.08, 1.29), t[0] + P(0, .02, 0), t[1], t[2], t[3]], [.032, .024, .017, .013, .011], k=.02)
    for i in range(9): a = i * .7; b.tube([t[3] + P(.006 * math.cos(a), .006 * math.sin(a), .05), t[3] + P(.022 * math.cos(a), .022 * math.sin(a), -.05), t[3] + P(.018 * math.cos(a + .5), .02 * math.sin(a + .5), -.16 - .012 * (i % 4))], [.009, .011, .003], k=.006)
    parts.append(flesh.part("tail", *b.mesh(.002, 30), plain("#6E6557", .9), 700, lambda V, N: .0015 * (flesh.noise(V * (1, 1, .15), 200, 4, 2) - .5), .8))
    # collar and the bell
    c0 = P(0, -.985, 1.135); e1, e2 = P(1, 0, 0), P(0, .62, .785); b = flesh.Vol((-.15, -1.19, .89), (.15, -.78, 1.37), .004); n = P(0, .785, -.62)
    ring = [c0 + e1 * .112 * math.cos(a) + e2 * .186 * math.sin(a) + n * .008 * math.sin(3 * a) for a in np.linspace(0, 2 * math.pi, 33)]; b.tube(ring, [(.021, .0055)] * 33, k=.004, x=n, n=65); b.ball(ring[24] + n * .0, (.010, .022, .022), .004)
    parts.append(flesh.part("collar", *b.mesh(.002, 45), plain("#3E2D20", .8), 900, lambda V, N: -.002 * np.exp(-(flesh.cells(V, 45, 2) / .1) ** 2), .8))
    bc = ring[24] + P(0, -.012, -.020); b = flesh.Vol(bc - (.09, .09, .16), bc + (.09, .09, .05), .0032); b.tube([bc + P(0, 0, .0), bc + P(0, 0, -.018), bc + P(0, 0, -.075), bc + P(0, 0, -.118)], [(.012, .008), (.034, .024), (.046, .034), (.060, .046)], k=.004); b.tube([bc + P(0, 0, -.045), bc + P(0, 0, -.14)], [(.036, .024), (.056, .042)], k=.003, cut=True); b.f = np.maximum(b.f, (bc[2] - .118 - (b.lo[2] + b.c * np.arange(b.n[2])))[None, None, :].astype(np.float32)); b.tube([bc + P(-.012, 0, .0), bc + P(-.010, 0, .022), bc + P(.010, 0, .022), bc + P(.012, 0, .0)], [.0055] * 4, k=.003)
    parts.append(flesh.part("bell", *b.mesh(.0012, 50), plain("#7C683A", .45, .85, 1.0, 45), 700, share=.9))
    legs = quad.bones(arm, "leg_"); gb = dict(hide=quad.bones(arm, "pelvis", "spine", "neck", "head", "jaw") + legs, hooves=legs, horns=["head"], molars=["head", "jaw"], gums=["head", "jaw"], eyes=["head"], tail=quad.bones(arm, "tail", "pelvis"), collar=quad.bones(arm, "neck"), bell=quad.bones(arm, "neck"))
    f = flesh.finish(EID, parts, arm, "Heifer", group_bones=gb, rigid=("horns", "eyes", "bell", "hooves"), views=((45, 50), (90, 8), (35, 12, (0, -1.25, .95), 3.0), (215, 25), (75, 20, tuple(WOUND), 2.6), (-60, 30)),
        pose=[("neck_01", (1, 0, 0), 10), ("head", (1, 0, 0), -12), ("tail_02", (1, 0, 0), 15), ("leg_fl_01", (1, 0, 0), 12), ("leg_fl_02", (1, 0, 0), -20), ("leg_br_01", (1, 0, 0), -10)],
        notes="One sculpted body (crlib/flesh.py), one sheet with its own glow map. Quadruped rig: root, pelvis, spine_01..04, neck_01..02, head, jaw, tail_01..04, leg_{fl,fr,bl,br}_01..04. The hind hocks bend forward (the wrong way) in the bind pose itself. The bell has no clapper.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
