"""Runs Blender's cloth on a packed garment. blender -b -P drape.py -- in.npz out.npz [key=value ...]

in.npz: X start shape, R flat pattern (rest shape), F quads, sew pairs, pin, shrink, used, C*_V / C*_F colliders.
"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np

DEF = dict(frames=60, quality=8, cquality=3, gsm=0.55, tension=40, compression=40, shear=12, bend=0.06, damp=12, bdamp=0.5, air=0.12,
           dist=0.003, friction=18, selfc=1, sdist=0.003, sfric=8, sewf=0, shrink=0.0, pinstiff=1.0, cthick=0.003, wind=0.0, windx=0.0, windy=-1.0, every=0, move=24, gravity=1.0, timescale=1.0)


def run(inp, out, **kw):
    P = dict(DEF); P.update(kw)
    D = np.load(inp); hl.reset(); sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, int(P["frames"]); sc.render.fps = 25
    sc.gravity = (0, 0, -9.81 * P["gravity"])
    used = D["used"]; m = np.full(len(used), -1); m[used] = np.arange(used.sum())
    X, R, F, sew = D["X"][used], D["R"][used], m[D["F"]], m[D["sew"]]
    walk = "X0" in D; X0 = D["X0"][used] if walk else X  # X0: cloth on the body at rest; body and pins then move into the pose, the cloth follows
    o = hl.fast_mesh("cloth", X0, F)
    if len(sew):
        me = o.data; e0 = len(me.edges); me.edges.add(len(sew)); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E)
        E[e0 * 2:] = sew.reshape(-1); me.edges.foreach_set("vertices", E); me.update()
    o.shape_key_add(name="Basis"); k = o.shape_key_add(name="rest")
    k.data.foreach_set("co", np.concatenate([R, np.zeros((len(R), 1))], 1).astype(np.float32).reshape(-1)); k.value = 0
    def travel(ob, V1):
        if ob.data.shape_keys is None: ob.shape_key_add(name="Basis")
        q = ob.shape_key_add(name="pose"); q.data.foreach_set("co", np.asarray(V1, np.float32).reshape(-1)); q.value = 0; q.keyframe_insert("value", frame=2); q.value = 1; q.keyframe_insert("value", frame=int(P["move"]))
    if walk: travel(o, X)
    for n in ("pin", "shrink"):
        g = o.vertex_groups.new(name=n); w = D[n][used]
        for v in np.unique(w):
            if v > 0: g.add(np.nonzero(w == v)[0].tolist(), float(v), "REPLACE")
    i = 0
    while f"C{i}_V" in D:
        c = hl.fast_mesh(f"col{i}", D[f"C{i}_V0"] if walk else D[f"C{i}_V"], D[f"C{i}_F"])
        if walk: travel(c, D[f"C{i}_V"])
        c.modifiers.new("c", "COLLISION")
        c.collision.thickness_outer = P["cthick"]; c.collision.cloth_friction = P["friction"]; c.collision.damping = 0.2; i += 1
    md = o.modifiers.new("cloth", "CLOTH"); s, cs = md.settings, md.collision_settings
    a = np.linalg.norm(np.cross(R[F[:, 2]] - R[F[:, 0]], R[F[:, 3]] - R[F[:, 1]]).reshape(-1, 1), axis=1).sum() / 2
    s.mass = P["gsm"] * a / len(X)
    s.quality = int(P["quality"]); s.time_scale = P["timescale"]
    s.tension_stiffness = s.tension_stiffness_max = P["tension"]; s.compression_stiffness = s.compression_stiffness_max = P["compression"]
    s.shear_stiffness = s.shear_stiffness_max = P["shear"]; s.bending_stiffness = s.bending_stiffness_max = P["bend"]
    s.tension_damping = s.compression_damping = P["damp"]; s.shear_damping = P["damp"]; s.bending_damping = P["bdamp"]; s.air_damping = P["air"]
    s.bending_model = "ANGULAR"; s.rest_shape_key = o.data.shape_keys.key_blocks["rest"]
    s.vertex_group_mass = "pin"; s.pin_stiffness = P["pinstiff"]
    if P["shrink"]:
        s.vertex_group_shrink = "shrink"; s.shrink_min = 0.0; s.shrink_max = P["shrink"]
    if len(sew):
        s.use_sewing_springs = True; s.sewing_force_max = P["sewf"]
    cs.use_collision = True; cs.distance_min = P["dist"]; cs.collision_quality = int(P["cquality"]); cs.friction = P["friction"]
    cs.use_self_collision = bool(P["selfc"]); cs.self_distance_min = P["sdist"]; cs.self_friction = P["sfric"]
    md.point_cache.frame_start, md.point_cache.frame_end = 1, int(P["frames"])
    if P["wind"]:
        bpy.ops.object.effector_add(type="WIND"); w = bpy.context.object; w.field.strength = P["wind"]
        from mathutils import Vector
        w.rotation_euler = Vector((P["windx"], P["windy"], 0.1)).to_track_quat("Z", "Y").to_euler()
    t0 = time.time(); keep = []; last = None
    for f in range(1, int(P["frames"]) + 1):
        sc.frame_set(f)
        if f == int(P["frames"]) or f % 10 == 0 or (P["every"] and f % int(P["every"]) == 0):
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.data
            v = np.empty(len(X) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
            if last is not None: print("frame %d  moved %.4f m  max %.3f" % (f, np.linalg.norm(v - last, axis=1).mean(), np.linalg.norm(v - last, axis=1).max()), flush=True)
            last = v
            if P["every"] and f % int(P["every"]) == 0: keep.append(v.copy())
    e1 = o.data.edges; n = len(e1); E = np.empty(n * 2, np.int32); e1.foreach_get("vertices", E); E = E.reshape(-1, 2)[: n - len(sew)]
    l0, l1 = np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1), np.linalg.norm(last[E[:, 0]] - last[E[:, 1]], axis=1)
    st = l1 / np.maximum(l0, 1e-6) - 1
    gap = np.linalg.norm(last[sew[:, 0]] - last[sew[:, 1]], axis=1) if len(sew) else np.zeros(1)
    print("DRAPE verts %d mass/vert %.2e  %.1fs  stretch mean %.3f p99 %.3f min %.3f  seam gap mean %.4f max %.4f" % (len(X), s.mass, time.time() - t0, np.abs(st).mean(), np.quantile(st, .99), np.quantile(st, .01), gap.mean(), gap.max()), flush=True)
    full = D["X"].copy(); full[used] = last
    np.savez(out, V=full.astype(np.float32), frames=np.array(keep) if keep else np.zeros(0), strain=st)


if __name__ == "__main__":
    a = hl.args(); kw = {}
    for q in a[2:]:
        k, v = q.split("="); kw[k] = float(v)
    run(a[0], a[1], **kw)
