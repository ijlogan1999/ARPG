"""blender -b -P tang.py -- [Skin Coat ...]   tangents of the light meshes the way every engine makes them, and how open the dense meshes are to the air.

-> hero/work/game/tang_<sheet>.npz: T tangent and sign for every corner of the light mesh, AO for every point of the dense one
Every wearable is darkened only by itself and by her body, because it may be worn with anything else.
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
G = os.path.join(hl.WORK, "game"); BODY = ("head", "arm", "lhand", "nib", "tendons", "armstitch")
COATSET = ("coat", "lapelLeft", "lapelRight", "turnback", "gusset", "bands", "lacing", "buttons", "bthreads", "cuff", "flapRight", "flapbRight", "flapLeft", "flapbLeft", "epauletteLeft", "epbLeft", "epauletteRight", "epbRight", "stand", "whip", "welt", "waistcoat", "wbuttons", "shirt", "scollar", "lcuff", "lcuffb", "sbuttons", "rsleeve", "garter", "boardL", "shoeL", "shoepinL", "boardR", "calfR", "turnL", "turnR", "stumps", "spine", "stubs")
FOLIO = ("pages", "leaf", "slips", "wrap", "whipping", "frog", "frogrivets", "frogstrap", "cuffbuttons", "bookchain", "swag"); BELT = ("belt", "belttail", "buckle", "prongs", "keeper", "chainring", "deeloop0", "deeloop1", "cross", "crossend0", "crossend1", "dees", "studs")
# item: (its parts, does her body darken it, how far the shade reaches)
ITEMS = [(BODY, False, .060), (COATSET, True, .100), (FOLIO, False, .060), (BELT, False, .030), (("glove", "glovebutton"), False, .040), (("LeftBoot", "LeftSole0", "LeftSole1", "LeftLaces", "RightBoot", "RightSole0", "RightSole1", "RightLaces", "trousers"), False, .080)]
PLAIN = [(("LeftBoot", "LeftSole0", "LeftSole1", "RightBoot", "RightSole0", "RightSole1", "LeftSock", "RightSock"), False, .060)]
TWEED = [(("satchel", "satflap", "satstrap-1", "satstrap1", "satbuckle-1", "satbuckle1", "satband", "satrings", "sattab1", "sattab-1"), False, .050), (("LeftOxford", "LeftOxTongue", "LeftOxSole0", "LeftOxSole1", "LeftOxLaces", "RightOxford", "RightOxTongue", "RightOxSole0", "RightOxSole1", "RightOxLaces", "LeftSock", "RightSock"), False, .050)]


FRONT = ("jacket.RightFront", "jacket.LeftFront", 1.12)  # what the first lies under the second only while she stands stiff, below this height: the jacket's fronts part under the last button


def hi(D, k): return D[k + "|HV"], D[k + "|HF"]


def ao(sheet):
    S = np.load(os.path.join(G, "sheet_%s.npz" % sheet)); names = [str(n) for n in S["names"]]; P = S["HP"]; V, F = S["HV"], S["HF"]; Fp = P[F[:, 0]]; out = np.ones(len(V), np.float32); src = dict(Skin="under", Arm="under", Plain="under", Tweed="tweed").get(sheet, "a"); D = np.load(os.path.join(G, "parts_%s.npz" % src)); B = D if src == "under" else np.load(os.path.join(G, "parts_under.npz")); fig = np.load(os.path.join(hl.WORK, "fig", "hero_under.npz")); items = ITEMS if sheet in ("Skin", "Arm") or src == "a" else PLAIN if sheet == "Plain" else TWEED; used = {n for it in items for n in it[0]}
    rest = [n for n in [str(q) for q in D["parts"]] if n not in used and n not in BODY]; items = items + ([(tuple(rest), True, .080)] if rest and src != "a" else [])
    isl = np.array([str(q) for q in S["isl"]])[S["HI"]]; jobs = [(*q, None) for q in items] + ([(*q, FRONT) for q in items if "jacket" in q[0]] if sheet == "Tweed" else [])
    for parts, withbody, dist, without in jobs:
        mine = [j for j, n in enumerate(names) if n in parts]
        if not mine: continue
        hl.reset(); f = np.isin(Fp, mine) & (True if without is None else ~np.isin(isl[F[:, 0]], (without[1], without[1] + ":in"))); u = np.unique(F[f]); m = np.full(len(V), -1); m[u] = np.arange(len(u)); ob = hl.fast_mesh("me", V[u], m[F[f]], None, None, True); ob.data.normals_split_custom_set_from_vertices(S["HN"][u].astype(float).tolist())
        occ = [hi(D, n) for n in parts if n not in names and n + "|HV" in D] + ([hi(B, n) for n in BODY] if withbody else []) + ([(fig["eye%s_V" % s], None) for s in ("Left", "Right")] if 0 else [])
        if occ: n = np.cumsum([0] + [len(v) for v, _ in occ]); hl.fast_mesh("occ", np.concatenate([v for v, _ in occ]), np.concatenate([q + o for (_v, q), o in zip(occ, n)]), None, None, False)
        sc = bpy.context.scene; hl.gpu(96, (64, 64)); sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = dist; mt = bpy.data.materials.new("m"); mt.use_nodes = True; ob.data.materials.clear(); ob.data.materials.append(mt); at = ob.data.color_attributes.new("AO", "FLOAT_COLOR", "POINT"); ob.data.color_attributes.active_color = at; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob; sc.render.bake.target = "VERTEX_COLORS"; bpy.ops.object.bake(type="AO"); c = np.zeros(len(u) * 4, np.float32); ob.data.color_attributes["AO"].data.foreach_get("color", c); new = c.reshape(-1, 4)[:, 0]
        if without is None: out[u] = new
        else: w = (isl[u] == without[0]) * np.clip((without[2] - V[u, 2]) / .03, 0, 1); out[u] += np.maximum(new - out[u], 0) * w  # laid bare in every step: no black where the other half lay
        print("  ao", sheet, parts[0], len(u), "mean %.2f" % out[u].mean(), flush=True)
    return out


def tangents(sheet):
    S = np.load(os.path.join(G, "sheet_%s.npz" % sheet)); hl.reset(); F = S["LF"]; ob = hl.fast_mesh("lo", S["LV"], F, S["LT"][F].reshape(-1, 2), None, True); me = ob.data; me.normals_split_custom_set_from_vertices(S["LN"].astype(float).tolist()); me.calc_tangents(); n = len(me.loops); t = np.zeros(n * 3, np.float32); s = np.zeros(n, np.float32); q = np.zeros(n * 3, np.float32); me.loops.foreach_get("tangent", t); me.loops.foreach_get("bitangent_sign", s); me.loops.foreach_get("normal", q); assert n == 3 * len(F); return np.column_stack([t.reshape(-1, 3), s]).reshape(-1, 3, 4), q.reshape(-1, 3, 3)


for a in hl.args() or ("Skin", "Arm", "Coat", "Kit", "Book", "Plain", "Tweed"):
    t0 = time.time(); T, N = tangents(a); A = ao(a); np.savez(os.path.join(G, "tang_%s.npz" % a), T=T, N=N, AO=A); print("TANG", a, T.shape, "%.0fs" % (time.time() - t0), flush=True)
