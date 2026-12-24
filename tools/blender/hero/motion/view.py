"""blender -b --factory-startup -noaudio -P view.py -- clip.npz out_prefix job...   quick pictures of a clip on the stand-in (Workbench)

jobs: sheet:<view>:<frames>:<columns>:<pixels>   frames = count or a list 3,5,8 or a range 4-20    views: front side left back game top, or yaw/pitch/width/height
      film:<view>:<pixels>                       all frames as mp4 (loops are shown twice)
The book and the covers are the finished ones from hero/work/game/parts_a.npz.
environment: NOPROPS=1 without them, BOXES=1 with the plain boxes of the brief instead,
             COAT=1 also with the finished coat, belt and glove cuff, bound to the nearest point of shirt and trousers (skirt stiff on the hips: only to see where hands go)
"""
import sys, os, math, json, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import bpy, numpy as np
import hl, core as c
from core import IDX, ap

VIEW = {"front": (-35, 6, 2.35, 1.0), "front2": (35, 6, 2.35, 1.0), "face": (0, 4, 2.35, 1.0), "side": (-90, 3, 2.35, 1.0), "left": (90, 3, 2.35, 1.0), "back": (160, 8, 2.35, 1.0), "game": (-45, 50, 2.5, .95), "game2": (45, 50, 2.5, .95), "game3": (135, 50, 2.5, .95), "top": (0, 89, 2.4, .9)}
COL = {"head": (.78, .62, .52), "arm": (.86, .78, .55), "lhand": (.45, .46, .48), "pshirt": (.72, .69, .62), "rsleeve": (.72, .69, .62), "scollar": (.72, .69, .62), "ptrousers": (.23, .27, .31), "nib": (.1, .1, .1), "tendons": (.4, .8, .1)}


class Actor:
    def __init__(s, clip):
        a = np.load(c.WORK + "/rig/actor.npz", allow_pickle=True); s.V, s.F, W = a["V"].astype(float), a["F"], a["W"].astype(float); names = [str(b) for b in a["bones"]]; d = clip; s.d = d
        bones = [str(b) for b in d["bones"]]; s.R, s.hips, s.root, s.fps = d["R"], d["hips"], d["root"], float(d["fps"]); full = np.repeat(np.eye(3)[None, None], len(s.R), 0).repeat(len(c.NAMES), 1)
        for k, b in enumerate(bones): full[:, IDX[b]] = s.R[:, k]
        s.R = full; s.P = c.fk(full, s.hips); w = np.zeros((len(s.V), len(c.NAMES)))
        for k, b in enumerate(names): w[:, IDX[b]] = W[:, k]
        for side in ("Left", "Right"):  # share the forearm between the bone and its twist bone
            lo, tw = IDX[side + "LowerArm"], IDX[side + "LowerArm_Twist"]; t = ((s.V - c.J[lo]) @ c.F[lo][:, 1]) / c.LEN[side + "LowerArm"]; k = np.clip((t - .25) / .6, 0, 1); w[:, tw] = w[:, lo] * k; w[:, lo] *= 1 - k
        s.F2 = None
        if "COAT" in os.environ: w = s.dress(w, a)
        s.W = w; s.use = [i for i in range(len(c.NAMES)) if w[:, i].max() > 1e-4]; part, parts = a["part"], [str(p) for p in a["parts"]]; s.col = np.concatenate([np.array([COL.get(p, (.16, .13, .11) if "Boot" in p or "Sole" in p else (.3, .24, .2)) for p in parts])[part], np.tile([.33, .30, .26], (len(s.V) - len(part), 1))])

    def dress(s, w, a):
        """adds the light meshes of the coat to the actor; weights from the nearest point of what is under it"""
        d = np.load(c.WORK + "/game/parts_a.npz", allow_pickle=True); parts = [str(p) for p in a["parts"]]; k = np.nonzero(np.isin(a["part"], [i for i, p in enumerate(parts) if p in ("pshirt", "ptrousers", "rsleeve")]))[0][::3]; n = len(s.V); F = [np.asarray(s.F).reshape(-1, np.asarray(s.F).shape[-1])]; s.coat0 = n
        for p in ("coat", "lapelLeft", "lapelRight", "stand", "belt", "belttail", "buckle", "epauletteLeft", "epauletteRight", "flapLeft", "flapRight", "buttons"):
            v = d[p + "|LV"].astype(float); near = np.concatenate([k[((v[i:i + 256, None] - s.V[k][None]) ** 2).sum(-1).argmin(1)] for i in range(0, len(v), 256)]); q = w[near].copy(); h = np.zeros(w.shape[1]); h[IDX["Hips"]] = 1; low = np.clip((1.04 - v[:, 2]) / .10, 0, 1)[:, None] * (np.abs(v[:, :1]) < .36); q = q * (1 - low) + h * low
            t = d[p + "|LF"]; F.append(np.concatenate([t, t[:, -1:]], 1) + n if t.shape[1] < F[0].shape[1] else t + n); s.V = np.concatenate([s.V, v]); w = np.concatenate([w, q]); n += len(v)
        s.F = np.concatenate(F); return w

    def verts(s, f):
        out = np.zeros_like(s.V)
        for i in s.use:
            w = s.W[:, i]; k = np.nonzero(w > 1e-5)[0]; out[k] += w[k, None] * ((s.V[k] - c.J[i]) @ s.R[f, i].T + s.P[f, i])
        return out + np.append(s.root[f], 0)


def box(name, half, color):
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * half; f = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    o = hl.fast_mesh(name, v, f, smooth=False); o.color = (*color, 1); return o


BOXES = None if "NOPROPS" in os.environ else "BOXES" in os.environ or not os.path.exists(c.WORK + "/game/parts_a.npz")
REAL = {"book": ("pages", "slips", "leaf", "wrap", "cuffbuttons", "bookchain"), "strap": ("whipping", "frog", "frogstrap", "swag"), "covers": ("boardL", "boardR", "shoeL", "calfR", "calfT", "stumps", "spine", "stubs", "pastedown", "wear", "bareR")}


def real(names, color):
    """finished parts as they hang in the rest pose, light meshes, one object"""
    d = np.load(c.WORK + "/game/parts_a.npz", allow_pickle=True); V, F, n = [], [], 0
    for p in names:
        if p + "|LV" in d.files: V.append(d[p + "|LV"].astype(float)); F.append(d[p + "|LF"] + n); n += len(V[-1])
    o = hl.fast_mesh(names[0], np.concatenate(V), np.concatenate(F)); o.color = (*color, 1); return o


def main():
    A = hl.args(); path, pre, jobs = A[0], A[1], A[2:]; d = np.load(path, allow_pickle=True); s = hl.reset(); a = Actor(d); n = len(a.R)
    me = hl.fast_mesh("actor", a.V, a.F); cl = me.data.color_attributes.new("c", "FLOAT_COLOR", "POINT"); cl.data.foreach_set("color", np.concatenate([a.col, np.ones((len(a.col), 1))], 1).astype(np.float32).reshape(-1)); me.data.attributes.active_color = cl
    if BOXES is False: book, covers = real(REAL["book"], (.36, .20, .12)), [real(REAL["covers"], (.36, .20, .12)), real(REAL["strap"], (.36, .20, .12)), box("line", (.004, .004, .5), (.30, .14, .09))]
    elif BOXES:
        book = box("folio", (.06, .13, .17), (.30, .14, .09)); covers = [box("cover%d" % k, (.012, .085, .09), (.30, .14, .09)) for k in (0, 1)]
    else: book, covers = None, []
    # ground: checks of half a metre that stay where they are while she travels
    q, dark = [], []; y0, y1 = a.root[:, 1].min() - 4, a.root[:, 1].max() + 4
    for i in range(int(-8), 8):
        for k in range(int(math.floor(y0 * 2)), int(math.ceil(y1 * 2))):
            dark.append((i + k) % 2); q.append([(i * .5, k * .5), (i * .5 + .5, k * .5), (i * .5 + .5, k * .5 + .5), (i * .5, k * .5 + .5)])
    q = np.array(q); g = hl.fast_mesh("ground", np.concatenate([q.reshape(-1, 2), np.full((len(q) * 4, 1), -.002)], 1), np.arange(len(q) * 4).reshape(-1, 4), smooth=False); tone = np.where(np.repeat(np.array(dark), 4)[:, None] > 0, [.15, .157, .17, 1.0], [.26, .27, .29, 1.0])
    s.render.engine = "BLENDER_WORKBENCH"; sh = s.display.shading; sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = "WORLD"; sh.background_type = "WORLD"; s.world = bpy.data.worlds.new("w"); s.world.color = (.22, .23, .25); sh.shadow_intensity = .35
    s.display.shadow_focus = .4; s.display.light_direction = (-.4, .45, .8); s.view_settings.view_transform = "Standard"; s.render.film_transparent = False; s.display.render_aa = "8"; me.color = (1, 1, 1, 1); sh.color_type = "VERTEX"
    for o in [g, book] + covers:
        if o is None: continue
        ca = o.data.color_attributes.new("c", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", (tone.astype(np.float32).reshape(-1) if o is g else np.tile(np.array(o.color, np.float32), len(o.data.vertices)))); o.data.attributes.active_color = ca
    cd = bpy.data.cameras.new("cam"); cam = hl.link(bpy.data.objects.new("cam", cd)); s.camera = cam; cd.sensor_fit = "VERTICAL"; cd.clip_end = 100
    from mathutils import Vector, Matrix

    def put(f, view, px):
        v = a.verts(f); me.data.vertices.foreach_set("co", v.astype(np.float32).reshape(-1)); me.data.update(); r = np.append(a.root[f], 0)
        if book:
            H, U = a.R[f, IDX["Hips"]], a.R[f, IDX["UpperChest"]]
            if not BOXES:
                rest = lambda R, P, j: Matrix(np.block([[R, (P + r - R @ j)[:, None]], [np.zeros((1, 3)), 1]]).tolist()); covers[0].matrix_world = rest(U, a.P[f, IDX["UpperChest"]], c.J[IDX["UpperChest"]])
                home = rest(H, a.P[f, IDX["Hips"]], c.J[IDX["Hips"]]); covers[1].matrix_world = home; covers[2].hide_render = True; book.matrix_world = home
                if "folio_P" in d.files:  # the strike: the book flies, a rod stands for the chain between fist and book
                    G, p = d["folio_R"][f].astype(float), d["folio_P"][f].astype(float); book.matrix_world = rest(G, p, c.FOLIO); h = IDX["LeftHand"]; A = a.P[f, IDX["LeftMiddleProximal"]] * .55 + a.P[f, h] * .45 + a.R[f, h] @ c.F[h] @ np.array([0, 0, .025]) + r; e = p + G @ c.BOOK_R @ np.array([0, .15, 0]) + r - A
                    if np.linalg.norm(p - (a.P[f, IDX["Hips"]] + H @ (c.FOLIO - c.J[IDX["Hips"]]))) > .03: covers[2].hide_render = False; covers[2].matrix_world = Matrix.Translation((A + e / 2).tolist()) @ Vector(e.tolist()).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, float(np.linalg.norm(e)), 1))
            elif "folio_P" in d.files: M = Matrix(np.block([[d["folio_R"][f], (d["folio_P"][f] + d["folio_R"][f] @ (np.array([.29, 0, .86]) - c.FOLIO) + r)[:, None]], [np.zeros((1, 3)), 1]]).tolist())
            else: p = a.P[f, IDX["Hips"]] + H @ (np.array([.29, 0, .86]) - c.J[IDX["Hips"]]) + r; M = Matrix(np.block([[H, p[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]).tolist())
            if BOXES: book.matrix_world = M
            for k, o in enumerate(covers if BOXES else []):
                sx = 1 - 2 * k; ca, sa = math.cos(sx * .55), math.sin(sx * .55); Q = U @ np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]); p = a.P[f, IDX["UpperChest"]] + U @ (np.array([sx * .185, .035, 1.67]) - c.J[IDX["UpperChest"]]) + r; o.matrix_world = Matrix(np.block([[Q, p[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]).tolist())
        yaw, pit, hgt, cz = VIEW[view] if view in VIEW else tuple(map(float, view.split("/"))); dist = 17.0; y, p = math.radians(yaw), math.radians(pit); t = Vector((r[0], r[1], cz)); dv = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        cam.location = t + dv * dist; cam.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler(); cd.angle = 2 * math.atan(hgt / 2 / dist); s.render.resolution_x, s.render.resolution_y = px

    tmp = pre + "_tmp"; os.makedirs(tmp, exist_ok=True); s.render.image_settings.file_format = "PNG"; s.render.image_settings.compression = 15
    for job in jobs:
        k, view, *o = job.split(":")
        if k == "sheet":
            q = o[0]; fr = [int(i) for i in q.split(",")] if "," in q else (list(range(int(q.split("-")[0]), int(q.split("-")[1]) + 1)) if "-" in q else [int(round(i)) for i in (np.arange(int(q)) * n / int(q) if bool(d["loop"]) else np.linspace(0, n - 1, int(q)))])
            cols, h = int(o[1]), int(o[2]); w = int(h * float(o[3])) if len(o) > 3 else int(h * .8); ps = []
            for f in fr: put(f % n, view, (w, h)); s.render.filepath = "%s/%s_%03d.png" % (tmp, view.replace("/", "_"), f); bpy.ops.render.render(write_still=True); ps.append((s.render.filepath, f))
            json.dump(dict(files=ps, cols=cols, out="%s_%s%s.png" % (pre, view.replace("/", "_"), ("_" + o[4]) if len(o) > 4 else ""), fps=a.fps), open(tmp + "/" + "sheet_%s_%s.json" % (view.replace("/", "_"), o[0].replace(",", "_")[:20]), "w"))
        else:
            h = int(o[0]); w = int(h * float(o[1])) if len(o) > 1 else h; reps = 2 if bool(d["loop"]) and len(a.R) < 90 else 1; w -= w % 2; h -= h % 2; fd = tmp + "/film_" + view.replace("/", "_"); os.makedirs(fd, exist_ok=True); per = a.root[-1] + (a.root[-1] - a.root[-2]) if n > 1 else 0 * a.root[0]
            for r in range(reps):
                keep = a.root.copy(); a.root = keep + r * per
                for f in range(n): put(f, view, (w, h)); s.render.filepath = "%s/%04d.png" % (fd, r * n + f); bpy.ops.render.render(write_still=True)
                a.root = keep
            json.dump(dict(dir=fd, out="%s_%s.mp4" % (pre, view.replace("/", "_")), fps=a.fps), open(tmp + "/film_%s.json" % view.replace("/", "_"), "w"))


main()
