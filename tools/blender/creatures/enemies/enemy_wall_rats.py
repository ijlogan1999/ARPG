"""Wall-Rats (enemy_wall_rats) - 0.3 m swarm unit + the crack in the wall they come out of.

Wet, half bald, ribs showing. Wrong: the tail has too many joints, and the front feet are small human hands.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import bpy
import numpy as np
from crlib import core, rig, pipeline, quad, mats, flesh
from crlib.quad import P

EID = "enemy_wall_rats"


def skeleton():
    spine = [P(0, 0.1, 0.065), P(0, 0.02, 0.075), P(0, -0.06, 0.07)]
    head = [P(0, -0.1, 0.07), P(0, -0.19, 0.045)]
    tail = [P(0.012 * math.sin(k * 0.7), 0.12 + 0.03 * k, 0.05 - 0.004 * k + 0.012 * math.sin(k * 0.9)) for k in range(1, 13)]
    legs = {}
    for side, sx in (("l", 1), ("r", -1)):
        legs["f" + side] = [P(0.025 * sx, -0.06, 0.05), P(0.035 * sx, -0.07, 0.02), P(0.035 * sx, -0.085, 0.004)]
        legs["b" + side] = [P(0.03 * sx, 0.08, 0.05), P(0.045 * sx, 0.1, 0.02), P(0.045 * sx, 0.075, 0.004)]
    return dict(spine=spine, neck=[P(0, -0.1, 0.07)], head=head, tail=tail, legs=legs)


def body(L):
    b = flesh.Vol((-.085, -.235, -.004), (.085, .165, .135), .0021)
    b.tube([P(0, .125, .050), P(0, .085, .062), P(0, .035, .070), P(0, -.02, .066), P(0, -.07, .062), P(0, -.105, .064)], [(.018, .020), (.037, .040), (.036, .042), (.028, .034), (.027, .032), (.021, .024)], k=.012)
    b.tube([P(0, -.095, .066), P(0, -.130, .068), P(0, -.160, .058), P(0, -.186, .047), P(0, -.195, .044)], [(.020, .021), (.024, .022), (.0175, .0165), (.0098, .0100), (.0062, .006)], k=.010)
    b.tube([P(0, -.150, .046), P(0, -.185, .034)], [(.009, .006), (.004, .003)], k=.004); b.ball(P(0, -.197, .045), (.0050, .0045, .0040), .002)
    for s in (1, -1):
        b.ball(P(.0155 * s, -.150, .069), (.0062, .0070, .0055), .003, cut=True); b.tube([P(.013 * s, -.112, .084), P(.021 * s, -.106, .099), P(.025 * s, -.104, .108)], [(.0085, .0060), (.0118, .0030), (.0065, .0020)], k=.008, x=(1, .3, 0))
        for k in range(6): b.ridge([P(.012 * s, .040 - k * .017, .099), P(.033 * s, .036 - k * .017, .076), P(.026 * s, .030 - k * .017, .045)], .0036, .0022)
        f = L["legs"]["fl" if s > 0 else "fr"]; h = L["legs"]["bl" if s > 0 else "br"]
        b.tube([P(.022 * s, -.062, .066), P(.031 * s, -.056, .042), P(.035 * s, -.070, .021), P(.035 * s, -.083, .008)], [.015, .0095, .0058, .0046], k=.008)
        b.tube([P(.022 * s, .075, .068), P(.036 * s, .064, .046), P(.044 * s, .092, .024), P(.045 * s, .098, .009)], [(.020, .028), (.014, .019), (.0066, .0066), (.0050, .0050)], k=.010); b.tube([P(.045 * s, .100, .007), P(.046 * s, .075, .005), P(.048 * s, .060, .003)], [(.0052, .0046), (.0065, .0036), (.0030, .0022)], k=.004)
        for t in (-1, 0, 1): b.tube([P((.047 + .005 * t) * s, .068, .0040), P((.047 + .009 * t) * s, .050, .0016)], [.0030, .0014], k=.002)
        w = P(.035 * s, -.088, .005); b.ball(w, (.0075, .0080, .0042), .003)
        for q in range(4): an = math.radians(-34 + 21 * q); d = P(math.sin(an) * s, -math.cos(an), 0); b.tube([w + d * .005, w + d * .013 + P(0, 0, .0022), w + d * (.021 - .002 * abs(q - 1.4)) - P(0, 0, .0026)], [.0027, .0023, .0016], k=.0014)
        b.tube([w, w + P(-.008 * s, -.004, .001), w + P(-.012 * s, -.010, -.002)], [.0030, .0025, .0017], k=.002)
    return b.mesh()


def coat(V, N, cav):
    q = V * (1.6, .28, 1.6); hair = flesh.noise(q, 260, 3, 3); c = np.repeat(flesh.hexc("#4A4036")[None], len(V), 0) * (.62 + .80 * hair)[:, None]; back = np.clip((V[:, 2] - .070) / .03, 0, 1); c = flesh.mix(c, flesh.hexc("#26221F"), .60 * back * (V[:, 1] < .12))
    skin = flesh.mix(np.repeat(flesh.hexc("#8F7C70")[None], len(V), 0), flesh.hexc("#6E4C46"), np.clip(flesh.noise(V, 60, 5) * 1.6 - .5, 0, 1)); hand = np.clip((.016 - V[:, 2]) / .006, 0, 1); ear = np.clip((V[:, 2] - .096) / .006, 0, 1) * (V[:, 1] < -.09); nose = np.clip((-V[:, 1] - .190) / .004, 0, 1)
    mange = np.clip((flesh.noise(V, 26, 9) - .60) * 7, 0, .75) * (np.abs(V[:, 0]) > .012); k = np.maximum.reduce([hand, ear, nose, .85 * mange]); c = flesh.mix(c, np.clip(skin * (1 + .12 * cav[:, None]), 0, 1), k); c = flesh.mix(c, flesh.hexc("#1E1A18"), .45 * np.clip(-cav * .5, 0, 1))
    return np.clip(c, .11, .8), np.clip(.93 - .10 * hair - .22 * k, .5, .95), np.zeros(len(V)), np.zeros((len(V), 3))


def fur(V, N): return (.0016 * (flesh.noise(V * (1.6, .28, 1.6), 260, 3, 3) - .5) + .0024 * np.clip(flesh.noise(V * (1.3, .5, 1.3), 95, 13, 2) - .48, 0, 1)) * np.clip((V[:, 2] - .012) / .01, 0, 1)


def crack():
    """Plaster burst outwards from behind: a raised, broken rim, laths, darkness, and what fell down. The wall is y = 0 and solid behind."""
    rng = np.random.default_rng(31); g = .0045; nx, nz = 260, 190; x, z = np.meshgrid((np.arange(nx) - nx / 2) * g, np.arange(nz) * g, indexing="ij"); X, Z = x.ravel(), z.ravel(); O = np.zeros(len(X)); c = P(0, .33); a = np.arctan2(Z - c[1], X); r = np.hypot(X / 1.35, Z - c[1])
    ring = lambda k, seed: flesh.noise(np.stack([np.cos(a) * k, np.sin(a) * k, O], 1), 1., seed) - .5
    hole = .135 + .13 * ring(1.7, 2) + .07 * ring(6, 3); rim = hole + .085 + .11 * ring(2.2, 5) + .05 * ring(9, 6); e = flesh.cells(np.stack([X, Z, O], 1), 8, 4); chip = np.clip(e / .05, 0, 1); inn = r < hole; mid = (r >= hole) & (r < rim); u = np.clip((rim - r) / np.maximum(rim - hole, .02), 0, 1)
    grain = flesh.noise(np.stack([X, Z, O], 1), 30, 7) - .5; h = np.where(inn, .004, np.where(mid, .007 + .017 * u ** 1.6 * (.35 + 1.2 * flesh.noise(np.stack([X, Z, O], 1), 7, 8)) - .0060 * (1 - chip) + .004 * grain, 0.)); thin = np.exp(-(e / .025) ** 2) * (r < rim + .13) * (r >= rim); lay = np.zeros(len(X), bool); lz = []
    for k, zz in enumerate((.20, .27, .34, .41, .48)):  # laths, some snapped
        m = (np.abs(Z - zz - .02 * X * (-1) ** k) < .0145) & inn
        if k in (1, 3): m &= np.abs(X - (.05 if k == 1 else -.07)) > .045 + .02 * flesh.noise(np.stack([O, Z, O], 1), 160, k)
        lay |= m
    h = np.where(lay, .014 + .003 * grain, h); m = h > .003; idx = np.arange(nx * nz).reshape(nx, nz); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); F = F[m[F].any(1)]; used, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 4); V = np.stack([X, -h, Z], 1)[used]; inn, lay, u, chip, r_, h_ = (q[used] for q in (inn, lay, u, chip, r, h)); V[h_ <= .003, 1] = .002

    def col(V, N, cav):
        n = flesh.noise(V, 24, 3); c = np.repeat(flesh.hexc("#8F8A7E")[None], len(V), 0) * (.75 + .45 * n)[:, None]; broken = np.clip((np.abs(N[:, 1]) < .75) * 1., 0, 1); c = flesh.mix(c, flesh.hexc("#B5AD9A"), .65 * broken); c = flesh.mix(c, flesh.hexc("#4C443A"), .45 * (1 - chip)); c = flesh.mix(c, flesh.hexc("#5A4A36"), .55 * np.clip((flesh.noise(V, 6, 9) - .5) * 5, 0, 1)); c[inn] = flesh.hexc("#1D1B1A"); w = flesh.hexc("#6B553C") * (.55 + .8 * flesh.noise(V[lay] * (.08, 1, 1), 300, 4))[:, None]; c[lay] = w; return np.clip(c, .1, .8), np.where(inn & ~lay, 1., .9), np.zeros(len(V)), np.zeros((len(V), 3))
    parts = [flesh.part("rim", V, F, col, 1300)]; vs, fs, n = [], [], 0
    for k in range(16):  # what fell
        s = rng.uniform(.012, .042); q = P(rng.normal(0, .19), -.03 - abs(rng.normal(0, .07)), s * .30); v = flesh.Vol(q - .06, q + .06, .0055); R = np.linalg.qr(np.eye(3) + rng.normal(0, .35, (3, 3)))[0]; v.ball(q, (s, s * .8, s * .45), .004, rot=R); d = rng.normal(size=3); [v.ball(q + e_ * s * 2.35, s * 1.75, .0008, cut=True) for e_ in (lambda A: A / np.linalg.norm(A, axis=1)[:, None])(np.vstack([d[None], rng.normal(size=(5, 3))]))]; a_, b_ = v.mesh()
        if len(a_) > 20: a_[:, 2] -= a_[:, 2].min(); vs.append(a_); fs.append(b_ + n); n += len(a_)
    parts.append(flesh.part("fallen", np.concatenate(vs), np.concatenate(fs), flesh.plain("#9A9382", .95, dirt=.6), 640, share=.8))
    hair = [([P(px, -.03, pz), P(px + rng.uniform(-.03, .03), -.055, pz - .03), P(px + rng.uniform(-.05, .05), -.060, pz - rng.uniform(.05, .10))], .0016, .0006) for px, pz in ((rng.uniform(-.2, .2), rng.uniform(.25, .52)) for _ in range(18))]; parts.append(flesh.part("horsehair", *flesh.wires(hair, 3), flesh.plain("#3A3028", .8), 9999, share=.5))
    ob = flesh.bake(EID, parts, None, "RatCrack", 1024, cage=.012); ob.vertex_groups.clear(); ob.name = ob.data.name = EID + "_crack_spawner"; sp = bpy.data.objects.new("spawn_point", None); sp.location = (0, .05, .25); core.link(sp); sp.parent = ob; path = os.path.join(pipeline.ART_DIR, EID, EID + "_crack_spawner.fbx"); bpy.context.view_layer.update(); pipeline.export_fbx(path, [ob, sp])
    s = bpy.context.scene; cd = bpy.data.cameras.new("c"); cd.lens = 60; cam = bpy.data.objects.new("c", cd); core.link(cam); s.camera = cam; cam.location = (.9, -1.6, 1.25); from mathutils import Vector; cam.rotation_euler = (Vector(cam.location) - Vector((0, 0, .25))).to_track_quat("Z", "Y").to_euler(); L = bpy.data.lights.new("s", "SUN"); L.energy = 4; lo = bpy.data.objects.new("s", L); lo.rotation_euler = (.7, 0, .6); core.link(lo)
    for co in ([(-1, 0, 0), (1, 0, 0), (1, 0, 2), (-1, 0, 2)], [(-1, 0, 0), (1, 0, 0), (1, -2, 0), (-1, -2, 0)]): core.link(bpy.data.objects.new("w", flesh.raw(co, [(0, 1, 2, 3)])))
    s.cycles.samples = 48; s.render.resolution_x, s.render.resolution_y = 960, 760; s.render.filepath = os.path.join(pipeline.REPO, "hero", "work", "t", "v9_" + EID + ".png"); s.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True)
    return {"file": pipeline.rel(path), "tris": core.tri_count(ob), "rig": "none (static prop)", "sockets": ["spawn_point (empty, rats emerge along -Y)"], "materials": [mats.mat_name("RatCrack")], "notes": "Mount flush on a wall: local -Y = out of the wall, origin at floor level."}


def build():
    core.reset_scene(); prop = crack(); core.reset_scene(); L = skeleton(); arm = rig.make_armature(quad.quad_specs(L)); parts = [flesh.part("skin", *body(L), coat, 1500, wrinkle=fur)]
    t = [P(0, .118, .052)] + L["tail"]; e = []; R = []
    for k in range(len(t) - 1): r = .0062 * (1 - .058 * k); e += [t[k], (t[k] + t[k + 1]) / 2]; R += [r * (1.20 + 1.1 * math.exp(-k * 1.6)), r * (.92 + .5 * math.exp(-k * 1.6))]
    b = flesh.Vol((-.03, .09, -.01), (.03, .50, .075), .0018); b.tube(e + [t[-1]], R + [.0014], k=.002, n=60); parts.append(flesh.part("tail", *b.mesh(), flesh.plain("#86685C", .55, dirt=.7, f=90), 260, share=.9))
    b = flesh.Vol((-.03, -.17, .055), (.03, -.13, .085), .0011); [b.ball(P(.0152 * s, -.149, .0690), .0046, .001) for s in (1, -1)]; parts.append(flesh.part("eyes", *b.mesh(), flesh.plain("#1D1B1B", .12, dirt=.05), 60, share=.8))
    allb = quad.bones(arm, "pelvis", "spine", "neck", "head", "jaw", "leg_"); pose = [("tail_03", (0, 0, 1), 25), ("tail_06", (0, 0, 1), -35), ("tail_09", (0, 0, 1), 30), ("head", (0, 0, 1), 15)]
    f = flesh.finish(EID, parts, arm, "Rat", size=1024, group_bones=dict(skin=allb, tail=quad.bones(arm, "tail", "pelvis"), eyes=["head"]), rigid=("eyes",), power=6., smooth=2, pose=pose, cage=.0045, views=((45, 50), (90, 8), (30, 18, (0, -.13, .06), .55), (210, 35)), extra={"props": [prop]},
        notes="One rat of the swarm (crlib/flesh.py). Rig: root, pelvis, spine_01..02, neck_01, head, jaw, tail_01..12, leg_{fl,fr,bl,br}_01..02. The front paws are small human hands.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
