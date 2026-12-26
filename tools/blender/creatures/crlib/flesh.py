"""Creatures modelled as one body instead of joined shapes: distance fields -> dense mesh -> light mesh with one baked sheet.

    b = Vol(lo, hi, cell); b.tube(points, radii, k=.03); b.ridge(...); b.dent(...); part = b.part("hide", colour)
colour(V, N, cav) -> (rgb 0..1 sRGB, rough, metal, glow rgb). bake(eid, parts, arm, ...) makes both meshes, the sheet and the weights.
"""
import math, os, time
import bpy, openvdb
import numpy as np
from . import core, mats, pipeline, rig, textures

T0 = time.time()


def P(*a): return np.array(a, float)


def hexc(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def noise(X, f=1.0, seed=0, oct=4, gain=.5):
    """Value noise, 0..1, on points X (n, 3)."""
    X = np.asarray(X, float) * f + seed * 17.31 + 500.; out = np.zeros(len(X)); tot = 0; a = 1.
    for o in range(oct):
        i = np.floor(X).astype(np.int64); t = X - i; t = t * t * (3 - 2 * t); v = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    h = ((i[:, 0] + dx) * 73856093) ^ ((i[:, 1] + dy) * 19349663) ^ ((i[:, 2] + dz) * 83492791) ^ (seed * 2654435 + o * 977); h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff; h = (h ^ (h >> 16)) & 0xffff
                    v = v + h / 65535. * (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
        out += v * a; tot += a; a *= gain; X = X * 2.03
    return out / tot


def cells(X, f, seed=0):
    """Distance to the border between the two nearest random points: cracks where it is near 0."""
    X = np.asarray(X, float) * f + 300.; i = np.floor(X).astype(np.int64); d1 = np.full(len(X), 9.); d2 = d1.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + (dx, dy, dz); h = (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791) ^ seed * 977; q = []
                for m in (1, 2, 3): g = (h ^ (h >> 13)) * (1274126177 + m * 2) & 0x7fffffff; q.append((g ^ (g >> 15)) % 1000 / 1000.)
                d = np.linalg.norm(c + np.stack(q, 1) - X, axis=1); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return d2 - d1


def curve(points, n):
    """n points on a smooth line through the given ones, evenly by index."""
    X = np.array([np.asarray(p, float) for p in points]); m = len(X)
    if m < 3: return X[0] + (X[-1] - X[0]) * np.linspace(0, 1, n)[:, None]
    X = np.r_[[2 * X[0] - X[1]], X, [2 * X[-1] - X[-2]]]; u = np.linspace(0, m - 1, n); i = np.minimum(u.astype(int), m - 2); t = (u - i)[:, None]; a, b, c, d = X[i], X[i + 1], X[i + 2], X[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def mix(a, b, k): return a * (1 - k)[:, None] + np.asarray(b) * k[:, None]


class Vol:
    def __init__(s, lo, hi, cell):
        s.lo, s.c = np.asarray(lo, float), cell; s.n = np.ceil((np.asarray(hi) - s.lo) / cell).astype(int) + 1; s.f = np.full(s.n, 1., np.float32)

    def box(s, lo, hi):
        a = np.clip(np.floor((lo - s.lo) / s.c).astype(int), 0, s.n); b = np.clip(np.ceil((hi - s.lo) / s.c).astype(int) + 1, 0, s.n); sl = tuple(slice(i, j) for i, j in zip(a, b))
        g = np.meshgrid(*[s.lo[k] + s.c * np.arange(a[k], b[k]) for k in range(3)], indexing="ij"); return sl, np.stack(g, -1).astype(np.float32)

    def put(s, sl, d, k, cut=False):
        f = s.f[sl]; d = d.astype(np.float32)
        if cut: d = -d; h = np.clip(.5 + .5 * (d - f) / k, 0, 1); s.f[sl] = f * (1 - h) + d * h + k * h * (1 - h)
        else: h = np.clip(.5 + .5 * (f - d) / k, 0, 1); s.f[sl] = f * (1 - h) + d * h - k * h * (1 - h)

    def _line(s, X, Q):
        """Distance to a polyline and the place along it (0..1)."""
        best = np.full(X.shape[:-1], 1e9, np.float32); at = np.zeros_like(best); n = len(Q) - 1
        for i in range(n):
            a, e = Q[i], Q[i + 1] - Q[i]; t = np.clip(((X - a) @ e) / max(e @ e, 1e-12), 0, 1); d = ((X - a - t[..., None] * e) ** 2).sum(-1); m = d < best; best[m] = d[m]; at[m] = ((i + t) / n)[m]
        return np.sqrt(best), at

    def tube(s, points, radii, k=.03, x=(1, 0, 0), cut=False, n=None):
        """radii: one number or (across along x, the other way) for each point."""
        n = n or max(2, 5 * (len(points) - 1) + 1); Q = curve(points, n); R = np.array([(r, r) if np.isscalar(r) else r for r in radii], float); u = np.linspace(0, 1, len(R)); w = np.linspace(0, 1, n); R = np.stack([np.interp(w, u, R[:, j]) for j in (0, 1)], 1); m = R.max() + 2 * k + s.c * 3
        sl, X = s.box(Q.min(0) - m, Q.max(0) + m); best = np.full(X.shape[:-1], 1e9, np.float32); x = np.asarray(x, float)
        for i in range(n - 1):
            a, e = Q[i], Q[i + 1] - Q[i]; L = np.linalg.norm(e); e = e / L; bx = x - (x @ e) * e; bx /= np.linalg.norm(bx); by = np.cross(e, bx); D = X - a; h = D @ e; t = np.clip(h / L, 0, 1); r = R[i] + (R[i + 1] - R[i]) * t[..., None]; o = h - t * L
            q = np.sqrt((D @ bx / r[..., 0]) ** 2 + (D @ by / r[..., 1]) ** 2 + (o / r.min(-1)) ** 2); best = np.minimum(best, (q - 1) * r.min(-1))
        s.put(sl, best, k, cut); return s

    def ball(s, c, r, k=.03, rot=None, cut=False):
        c, r = np.asarray(c, float), np.asarray(r, float) * np.ones(3); m = r.max() + 2 * k + s.c * 3; sl, X = s.box(c - m, c + m); D = X - c
        if rot is not None: D = D @ np.array(rot)
        q = np.linalg.norm(D / r, axis=-1); g = np.linalg.norm(D / r ** 2, axis=-1); s.put(sl, q * (q - 1) / np.maximum(g, 1e-6), k, cut); return s

    def ridge(s, points, r, h, n=None, fade=True):
        """Raise (h > 0) or groove (h < 0) the skin along a line, softly out at both ends."""
        Q = curve(points, n or max(2, 6 * (len(points) - 1) + 1)); sl, X = s.box(Q.min(0) - 3 * r, Q.max(0) + 3 * r); d, t = s._line(X, Q); w = np.minimum(1, np.minimum(t, 1 - t) * 5 + .15) if fade else 1.; s.f[sl] -= (h * w * np.exp(-(d / r) ** 2)).astype(np.float32); return s

    def lump(s, c, r, h):
        c = np.asarray(c, float); r = np.asarray(r, float) * np.ones(3); sl, X = s.box(c - 3 * r, c + 3 * r); s.f[sl] -= (h * np.exp(-(((X - c) / r) ** 2).sum(-1))).astype(np.float32); return s

    def mesh(s, rough=0., f=8., seed=1):
        if rough: X = np.stack(np.meshgrid(*[s.lo[k] + s.c * np.arange(s.n[k]) for k in range(3)], indexing="ij"), -1).reshape(-1, 3); m = np.abs(s.f.ravel()) < 4 * s.c + rough; g = s.f.ravel(); g[m] -= ((noise(X[m], f, seed) - .5) * 2 * rough).astype(np.float32); s.f = g.reshape(s.n)
        g = openvdb.FloatGrid(1.); g.copyFromArray(np.clip(s.f, -1, 1)); V, F = g.convertToQuads(0.); V = V.astype(float) * s.c + s.lo; return V, F[:, ::-1].astype(int)


def raw(V, F):
    me = bpy.data.meshes.new("m"); me.from_pydata(np.asarray(V).tolist(), [], [list(map(int, f)) for f in F]); me.update(); return me


def normals(me): a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", a); return a.reshape(-1, 3).astype(float)


def soft(V, F, it):
    E = np.unique(np.sort(np.concatenate([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])]), 1), axis=0); n = np.bincount(E.ravel(), minlength=len(V))[:, None].clip(1)
    for _ in range(it): A = np.zeros_like(V); np.add.at(A, E[:, 0], V[E[:, 1]]); np.add.at(A, E[:, 1], V[E[:, 0]]); V = .4 * V + .6 * A / n
    return V


def part(name, V, F, colour, budget, wrinkle=None, share=1.):
    """wrinkle(V, N) -> metres outwards, only on the dense mesh (it ends in the normal map)."""
    F = np.asarray(F); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: F = F[:, ::-1]
    N = normals(raw(V, F)); H = V + N * wrinkle(V, N)[:, None] if wrinkle else V; cav = np.einsum("ij,ij->i", H - soft(H, F, 6), N);  # below 0 in hollows, above 0 on edges
    s = np.std(cav) + 1e-9; return dict(name=name, V=V, H=H, F=F, N=N, col=colour(V, N, np.clip(cav / s, -3, 3)), budget=budget, share=share)


def _lin(c): c = np.clip(c, 0, 1); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def _attr(me, n, c): a = me.color_attributes.new(n, "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel())


def _mat():
    m = bpy.data.materials.new("high"); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Emission Strength"].default_value = 1.
    for n, i in (("C", "Base Color"), ("E", "Emission Color"), ("R", "Roughness")): a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = n; t.links.new(a.outputs["Color" if n != "R" else "Fac"], b.inputs[i])
    return m


def bake(eid, parts, arm, key, size=2048, **kw):
    """Returns the manifest entry. key: name in the material list (T_Cr_<key>_*)."""
    for q in ("vertices",): pass
    hi, lo = [], []; hm = _mat()
    for ip, p in enumerate(parts):  # each part is baked far from the others, so that no ray meets a neighbour
        off = np.array([20. * ip, 0, 0]); me = raw(p["H"] + off, p["F"]); p.get("flat") or me.shade_smooth(); c, r, m, e = p["col"]; n = len(p["H"]); one = np.ones(n)
        for k, v in (("C", _lin(c)), ("E", _lin(e)), ("R", np.repeat((r * one)[:, None], 3, 1)), ("M", np.repeat((m * one)[:, None], 3, 1))): _attr(me, k, v)
        h = bpy.data.objects.new("H_" + p["name"], me); core.link(h); me.materials.append(hm); hi.append(h)
        l = bpy.data.objects.new("L_" + p["name"], raw(p["V"] + off, p.get("LF", p["F"]))); core.link(l); p.get("flat") or l.data.shade_smooth(); t = core.tri_count(l)
        if t > p["budget"]: d = l.modifiers.new("d", "DECIMATE"); d.ratio = p["budget"] / t; d.use_collapse_triangulate = True; core.apply_modifiers(l)
        l.vertex_groups.new(name="__grp_" + p["name"]).add(list(range(len(l.data.vertices))), 1., "REPLACE")
        bpy.context.view_layer.update(); core.set_active(l); l.data.uv_layers.new(name="UVMap"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0., area_weight=.3, scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT")
        l.data.calc_loop_triangles(); U = np.empty(len(l.data.loops) * 2, np.float32); l.data.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2); T = np.array([t.loops[:] for t in l.data.loop_triangles]); u = U[T]; e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2; a3 = sum(t.area for t in l.data.loop_triangles); U *= math.sqrt(a3 / a2) * p["share"]; l.data.uv_layers[0].data.foreach_set("uv", U.ravel()); lo.append(l)
        print("PART", p["name"], t, "->", core.tri_count(l), "%.0f s" % (time.time() - T0), flush=True)
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in lo]; bpy.context.view_layer.objects.active = lo[0]
    if len(lo) > 1: bpy.ops.object.join()
    low = bpy.context.view_layer.objects.active; low.name = low.data.name = eid + kw.get("tag", "") + "_LOD0"; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=3 / size, shape_method="CONVEX"); bpy.ops.object.mode_set(mode="OBJECT")
    s = bpy.context.scene; s.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences
    try: pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]; s.cycles.device = "GPU"
    except Exception: s.cycles.device = "CPU"
    m = bpy.data.materials.new("bake"); m.use_nodes = True; low.data.materials.clear(); low.data.materials.append(m); im = m.node_tree.nodes.new("ShaderNodeTexImage"); m.node_tree.nodes.active = im; bk = s.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = kw.get("cage", .015); bk.max_ray_distance = 2.5 * kw.get("cage", .015); bk.margin = 8; R = {}
    bpy.ops.object.select_all(action="DESELECT"); [h.select_set(True) for h in hi]; low.select_set(True); bpy.context.view_layer.objects.active = low; hb = hm.node_tree
    glow = any(p["col"][3].any() for p in parts)
    for n, ty, data in (("Normal", "NORMAL", True), ("BaseColor", "DIFFUSE", False), ("rough", "ROUGHNESS", True), ("ao", "AO", True), ("Emissive", "EMIT", False), ("metal", "EMIT", True)):
        if n == "Emissive" and not glow: continue
        if n == "metal": [setattr(x, "attribute_name", "M") for x in hb.nodes if x.type == "ATTRIBUTE" and x.attribute_name == "E"]
        i = bpy.data.images.new(n, size, size, alpha=False); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; im.image = i; s.cycles.samples = 64 if ty == "AO" else 16; bpy.ops.object.bake(type=ty, **(dict(pass_filter={"COLOR"}) if ty == "DIFFUSE" else {})); R[n] = i
    tp = textures.tex_paths(key); grab = lambda i: (lambda a: (i.pixels.foreach_get(a), a.reshape(size, size, 4))[1])(np.empty(size * size * 4, np.float32))
    for n in ("Normal", "BaseColor", "Emissive"):
        if n in R: R[n].filepath_raw = tp["BaseColor"].replace("BaseColor", n); R[n].file_format = "PNG"; R[n].save()
    a = np.ones((size, size, 4), np.float32); a[..., 0] = grab(R["metal"])[..., 0]; a[..., 1] = .28 + .72 * grab(R["ao"])[..., 0]; a[..., 2] = 0; a[..., 3] = 1 - grab(R["rough"])[..., 0]; mk = bpy.data.images.new("mask", size, size, alpha=True); mk.colorspace_settings.name = "Non-Color"; mk.alpha_mode = "CHANNEL_PACKED"; mk.pixels.foreach_set(a.ravel()); mk.filepath_raw = tp["MaskMap"]; mk.file_format = "PNG"; mk.save()
    for h in hi: bpy.data.objects.remove(h)
    X = np.empty(len(low.data.vertices) * 3, np.float32); low.data.vertices.foreach_get("co", X); X[0::3] -= 20. * np.round(X[0::3] / 20.); low.data.vertices.foreach_set("co", X); low.data.update()
    low.data.materials.clear(); g = mats.get(key); low.data.materials.append(g); print("BAKED %.0f s" % (time.time() - T0), flush=True)
    if glow and not any(x.name == "glow" for x in g.node_tree.nodes): x = g.node_tree.nodes.new("ShaderNodeTexImage"); x.name = "glow"; x.image = R["Emissive"]; q = g.node_tree.nodes["Principled BSDF"]; g.node_tree.links.new(x.outputs["Color"], q.inputs["Emission Color"]); q.inputs["Emission Strength"].default_value = 4.
    return low


def finish(eid, parts, arm, key, *, group_bones, rigid=(), notes="", tag="", rig_type="custom_quadruped", pose=None, join=(), size=2048, lod=.5, power=4., smooth=8, views=((45, 50), (90, 6), (0, 10), (200, 25)), extra=None, **kw):
    """Bake, weights, lighter mesh, FBX, picture, manifest entry."""
    from mathutils import Vector
    low = bake(eid, parts, arm, key, size, tag=tag, **kw); name = eid + tag
    if join:  # parts with a material of their own
        core.set_active(low); [o.select_set(True) for o in join]; bpy.ops.object.join()
    rig.skin(low, arm, group_bones=group_bones, rigid_groups=rigid, power=power, smooth_iters=smooth); rig.strip_helper_groups(low)
    l1 = pipeline.make_lod(low, lod, name + "_LOD1"); [rig.bind(o, arm) for o in (low, l1)]; arm.name = arm.data.name = "Armature"; fbx = os.path.join(pipeline.ART_DIR, eid, name + ".fbx"); pipeline.export_fbx(fbx, [arm, low, l1]); rest = pipeline.measure([low]); l1.hide_render = True
    if pose: rig.apply_pose(arm, pose); bpy.context.view_layer.update()
    s = bpy.context.scene; X = pipeline.eval_points([low]); c = (X.min(0) + X.max(0)) / 2; ext = np.linalg.norm(X.max(0) - X.min(0)); w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (.16, .18, .21, 1); s.world = w
    g = raw([(-9, -9, X[:, 2].min()), (9, -9, X[:, 2].min()), (9, 9, X[:, 2].min()), (-9, 9, X[:, 2].min())], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", g); core.link(go); gm = bpy.data.materials.new("g"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.06, .06, .055, 1); g.materials.append(gm)
    for r, e, co in (((48, 0, 20), 3.4, (1, .92, .82)), ((62, 0, 200), 2.0, (.62, .72, .9))): L = bpy.data.lights.new("s", "SUN"); L.energy = e; L.color = co; L.angle = .1; lo_ = bpy.data.objects.new("s", L); lo_.rotation_euler = [math.radians(a) for a in r]; core.link(lo_)
    cd = bpy.data.cameras.new("c"); cd.lens = 70; cam = bpy.data.objects.new("c", cd); core.link(cam); s.camera = cam; s.cycles.samples = 48; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = 960, 760; s.view_settings.view_transform = "AgX"; s.view_settings.exposure = .5; out = os.path.join(pipeline.REPO, "hero", "work", "t"); os.makedirs(out, exist_ok=True); tiles = []
    for i, v in enumerate(views):
        yaw, pitch = math.radians(v[0]), math.radians(v[1]); d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))); t = Vector(v[2]) if len(v) > 2 else Vector(c); cam.location = t + d * (v[3] if len(v) > 3 else ext * 1.9); cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); go.hide_render = v[1] < 0; s.render.filepath = os.path.join(out, "v%d_%s.png" % (i, name)); s.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(s.render.filepath, check_existing=False); a = np.empty(960 * 760 * 4, np.float32); im.pixels.foreach_get(a); tiles.append(a.reshape(760, 960, 4))
    while len(tiles) % 2: tiles.append(np.zeros_like(tiles[0]))
    sh = np.concatenate([np.concatenate(tiles[i:i + 2], 1) for i in range(0, len(tiles), 2)][::-1], 0); im = bpy.data.images.new("sheet", sh.shape[1], sh.shape[0]); im.pixels.foreach_set(sh.ravel()); im.filepath_raw = os.path.join(out, "cr_%s.png" % name); im.file_format = "PNG"; im.save()
    ed = pipeline.enemy_data(eid); f = {"enemy_id": eid, "name": ed.get("name", eid), "file": pipeline.rel(fbx), "variant": tag.strip("_") or "base", "spec_size_m": ed.get("size_m"), "spec_size_note": ed.get("size_note", ""), "measured_rest": rest, "tris": {"LOD0": core.tri_count(low), "LOD1": core.tri_count(l1)}, "lod_meshes": [low.name, l1.name], "rig": rig_type, "bones": len(arm.data.bones), "deform_bones": sum(b.use_deform for b in arm.data.bones), "sockets": pipeline.sockets(arm), "materials": [m.name for m in low.data.materials], "shape_keys": [], "notes": notes}; f.update(extra or {}); print("CREATURE", name, f["tris"], "%.0f s" % (time.time() - T0), flush=True); return f


def save(eid, frags):
    """The entry of this creature in its own file and in the manifest; the clips and everybody else stay as they are."""
    import json
    pipeline.save_fragments(eid, frags); path = os.path.join(pipeline.ART_DIR, "creature_manifest.json"); m = json.load(open(path, encoding="utf8"))
    for i, c in enumerate(m["creatures"]):
        if c["enemy_id"] == eid:
            old = {v["variant"]: v for v in c["variants"]}
            for v in frags: v.update({k: old[v["variant"]][k] for k in ("clips", "props") if v["variant"] in old and k in old[v["variant"]] and k not in v})
            m["creatures"][i] = {"enemy_id": eid, "variants": frags}
    used = {n for c in m["creatures"] for v in c["variants"] for q in [v] + v.get("props", []) for n in q.get("materials", [])}; m["materials"] = {k: v for k, v in sorted(mats.describe_all().items()) if v["name"] in used}
    with open(path, "w", encoding="utf8", newline="\n") as f: json.dump(m, f, indent=2); f.write("\n")


def wires(lines, sides=4):
    """Thin things (hair, roots, wire) straight as a mesh: [(points, radius at the start, radius at the end)]."""
    V, F = [], []
    for Q, r0, r1 in lines:
        Q = np.asarray(Q, float); n = len(Q); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t, (.31, .87, .37)); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(t, u); o = len(V) * sides
        for i in range(n): V.append(Q[i] + (r0 + (r1 - r0) * i / (n - 1)) * np.stack([u[i] * math.cos(a) + w[i] * math.sin(a) for a in np.arange(sides) * 2 * math.pi / sides]))
        F += [[o + i * sides + j, o + i * sides + (j + 1) % sides, o + (i + 1) * sides + (j + 1) % sides, o + (i + 1) * sides + j] for i in range(n - 1) for j in range(sides)]
    return np.concatenate(V), np.array(F)


def plain(rgb, rough, metal=0., dirt=.5, f=30., seed=2):
    """One stuff, a little dirty, darker in its hollows."""
    def colour(V, N, cav): n = noise(V, f, seed); return np.clip(hexc(rgb) * (1 - dirt * .5 + dirt * n)[:, None] * np.clip(1 + .16 * cav, .5, 1.3)[:, None], .11, .85), np.clip(rough + .3 * (n - .5), .1, 1), np.full(len(V), metal), np.zeros((len(V), 3))
    return colour


def face(pid="npc_ozias_pell", w=.078, lo=1.585, hi=1.765):
    """The front of a sculpted head: (V, quads, how far out towards the rim 0..1, eye centres). x across, -y out of the face, z up, middle at 0."""
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_%s.npz" % pid)
    if not os.path.exists(cache):
        D = np.load(os.path.join(pipeline.REPO, "hero", "work", "people", pid + ".npz")); V = D["body|V"]; F = np.split(D["body|F"], np.cumsum(D["body|S"])[:-1]); m = V[:, 2] > 1.5; yc = V[m][:, 1].min(); zc = (lo + hi) / 2; e = np.hypot(V[:, 0] / w, (V[:, 2] - zc) / ((hi - lo) / 2)); k = (e < 1) & (V[:, 1] < yc + .11) & m
        F = np.array([f for f in F if len(f) == 4 and k[f].all()]); u, i = np.unique(F, return_inverse=True); E = np.array([D[q + "|V"].mean(0) for q in ("eyeLeft", "eyeRight")]); o = np.array([0, yc, zc]); np.savez_compressed(cache, V=(V[u] - o).astype(np.float32), F=i.reshape(F.shape).astype(np.int32), e=e[u].astype(np.float32), E=E - o)
    D = np.load(cache); X = D["V"].astype(float); h = .0012; hz = (hi - lo) / 2; nx, nz = int(w / h), int(hz / h); Y = np.full((2 * nx + 1, 2 * nz + 1), np.inf)
    i = np.clip(np.rint(X[:, 0] / h).astype(int) + nx, 0, 2 * nx); j = np.clip(np.rint(X[:, 2] / h).astype(int) + nz, 0, 2 * nz); np.minimum.at(Y, (i, j), X[:, 1])  # only the outermost skin counts: no inside of the mouth or the eyes

    def mean(Q):
        P_ = np.pad(Q, 1, constant_values=np.nan); return np.nanmean(np.stack([P_[1 + a:P_.shape[0] - 1 + a, 1 + b:P_.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]), 0)
    Y[np.isinf(Y)] = np.nan
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore", RuntimeWarning)
        while np.isnan(Y).any(): Y = np.where(np.isnan(Y), mean(Y), Y)
        S = Y
        for _ in range(14): S = mean(S)
        Y = np.minimum(Y, S + .0045); Y = mean(Y)  # openings end as shallow folds
    gx, gz = np.meshgrid((np.arange(2 * nx + 1) - nx) * h, (np.arange(2 * nz + 1) - nz) * h, indexing="ij"); V = np.stack([gx, Y, gz], -1).reshape(-1, 3); e = np.hypot(V[:, 0] / w, V[:, 2] / hz); m = 2 * nz + 1
    a = (np.arange(2 * nx)[:, None] * m + np.arange(2 * nz)).ravel(); F = np.stack([a, a + m, a + m + 1, a + 1], 1); F = F[(e[F] < 1).all(1)]; u, k = np.unique(F, return_inverse=True); return V[u], k.reshape(F.shape), e[u], D["E"]


def folded(name, V, F, n, colour, share=1., sub=4):
    """The body as if folded from sheets: n flat triangles, and a dense copy that knows how far each spot is from its fold.
    colour(V, N, edge 0..1 from fold to middle, facet number) -> as usual."""
    o = bpy.data.objects.new("f", raw(V, F)); core.link(o)
    if n: d = o.modifiers.new("d", "DECIMATE"); d.ratio = n / core.tri_count(o); d.use_collapse_triangulate = True; core.apply_modifiers(o)
    me = o.data; me.calc_loop_triangles()
    X = np.array([v.co[:] for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles]); bpy.data.objects.remove(o); a, b, c = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]
    if n and np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: T = T[:, ::-1]  # n None: sheets that are flat already
    N = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; k = 2 ** sub; ij = [(i, j) for i in range(k + 1) for j in range(k + 1 - i)]; at = {q: m for m, q in enumerate(ij)}; B = np.array([(k - i - j, i, j) for i, j in ij]) / k
    G = [(at[i, j], at[i + 1, j], at[i, j + 1]) for i in range(k) for j in range(k - i)] + [(at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]) for i in range(k - 1) for j in range(k - 1 - i)]
    H = np.einsum("bk,tkx->tbx", B, X[T]).reshape(-1, 3); m = len(B); HF = (np.array(G)[None] + (np.arange(len(T)) * m)[:, None, None]).reshape(-1, 3); L = np.linalg.norm(N * 0 + np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1); h = np.stack([L / (np.linalg.norm(X[T[:, (q + 1) % 3]] - X[T[:, (q + 2) % 3]], axis=1) + 1e-9) for q in range(3)], 1); e = (B[None] * h[:, None]).min(2).ravel()  # metres to the nearest fold
    return dict(name=name, V=X, LF=T, H=H, F=HF, col=colour(H, np.repeat(N, m, 0), e, np.repeat(np.arange(len(T)), m)), budget=10 ** 9, share=share, flat=True)
