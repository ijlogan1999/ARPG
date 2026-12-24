"""blender -b --factory-startup -noaudio -P pose_shot.py -- out.png look=a mode=clay res=480 cols=4 [light=neutral] [skip=Name,Name] "clip=walk t=0,.25,.5" | "test=overhead" ... views="x,y,z,width,yaw,pitch;..."

An assembled look (hero/work/fig/low_<look>.blend) in moments of a clip or in test poses, one row for every view. The camera travels with her. Test poses are written in tests.py.
film=1 writes every picture as a file of its own (out_0000.png ...) for ffmpeg. floor=1.1 puts a round floor of that radius under her feet, so that one sees whether they stand.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, json, math, numpy as np
from mathutils import Vector
import posed, tests


class Dressed:
    """The objects of a look, bound to the zones' weights."""
    def __init__(s, look, clay=False, skip=()):
        with bpy.data.libraries.load(os.path.join(hl.WORK, "fig", "low_%s.blend" % look)) as (A, B): B.collections = ["HERO"]
        col = B.collections[0]; bpy.context.scene.collection.children.link(col); s.obs = []; H = dict(np.load(os.path.join(hl.WORK, "hair", "hair.npz"), allow_pickle=True))
        for m in bpy.data.materials:
            if clay and m.node_tree and "CLAY" in m.node_tree.nodes: m.node_tree.nodes["CLAY"].outputs[0].default_value = 1
        for o in list(col.objects):
            if o.name.startswith(tuple(skip)) and skip: o.hide_render = True; continue
            if o.type != "MESH": s.hue = (o, np.array(o.location)); continue  # the place of the violet lamp
            if o.name.startswith("Hair_"):
                k = o.name[5:]; n = len(o.data.vertices); W = H.get(k + "|W"); V = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
                if W is None or len(W) != n: W, B_ = np.ones((n, 1)), ["Head"]
                else: B_ = [str(b) for b in H[k + "|B"]]
                Nn = H[k + "|N"] if len(H.get(k + "|N", ())) == n else np.zeros((n, 3)) + [0, 0, 1]; D = dict(V=V, N=Nn, W=W, bones=B_)
            else: D = dict(np.load(os.path.join(posed.ZON, o.name + "_LOD0.npz"))); assert len(D["V"]) == len(o.data.vertices), (o.name, "weights are of another mesh")
            s.obs.append((o, D))

    def move(s, M):
        if getattr(s, "hue", None): R, t = M["RightLowerArm"]; s.hue[0].location = R @ s.hue[1] + t
        for o, D in s.obs:
            V, N = posed.skin(D, M); me = o.data; me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N.tolist()); me.update()


def disc(r):
    """A round grey floor under her feet."""
    a = np.linspace(0, 2 * np.pi, 97)[:-1]; me = bpy.data.meshes.new("Floor"); me.from_pydata([(r * math.cos(q), r * math.sin(q), 0) for q in a], [], [list(range(96))]); o = bpy.data.objects.new("Floor", me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("Floor"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.20, .20, .205, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0; me.materials.append(m); return o


if __name__ == "__main__":
    a = hl.args(); out = a[0]; K = dict(q.split("=", 1) for q in a[1:] if "=" in q and " " not in q and not q.startswith(("clip=", "test="))); jobs = [q for q in a[1:] if q.startswith(("clip=", "test="))]; hl.reset(); st = posed.Stage(look=K.get("look", "a")); D = Dressed(K.get("look", "a"), K.get("mode", "clay") == "clay", tuple(q for q in K.get("skip", "").split(",") if q)); r = int(K.get("res", 480)); hl.gpu(int(K.get("spp", 32)), (r, r)); views = [list(map(float, v.split(","))) for v in K.get("views", "0,0,.94,2.1,30,6").split(";")]; F = []
    for q in jobs:
        w = dict(z.split("=", 1) for z in q.split())
        if "clip" in w: F += st.play(w["clip"], [float(t) for t in w["t"].split(",")] if "," in w["t"] or ":" not in w["t"] else np.arange(*[float(t) for t in w["t"].split(":")]).tolist())
        else: F += [tests.pose(st, n) for n in w["test"].split(",")]
    names = [[w["clip"] if "clip" in w else "", t] for q in jobs for w in [dict(z.split("=", 1) for z in q.split())] for t in (w["t"] if "clip" in w else w["test"]).split(",")]; rows = [[] for _ in views]; film = K.get("film") == "1"; ground = disc(float(K["floor"])) if "floor" in K else None
    for i, M in enumerate(F):
        D.move(M); c = Vector((M["root"][0], M["root"][1], 0)) + (Vector((0, 0, 0)))
        if ground: ground.location = c
        for j, (x, y, z, w, yaw, p) in enumerate(views): t = Vector((x, y, z)) + c; hl.lights(K.get("light", "neutral"), t, max(w, .5)); hl.orbit(t, w / (2 * math.tan(math.radians(11))), yaw, p, 22); rows[j].append(hl.render(out.replace(".png", "_%d_%04d.png" % (j, i))))
    if not film: n = min(len(F), int(K.get("cols", 8))); ps = [p for q in rows for p in q]; hl.sheet(ps, out, n); [os.remove(p) for p in ps]; json.dump(dict(cols=n, names=names * len(views)), open(out.replace(".png", ".json"), "w"))  # what stands in which panel, for run/label.py
