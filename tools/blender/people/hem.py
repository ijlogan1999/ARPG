"""Bones for what hangs below the hips.  blender -b -P hem.py -- <id>   (after game.py, without baking again)

A ring of bones round the hem of coat, skirt and apron, one row for a jacket, two for a long skirt. The game moves each of them where the legs would have
taken the cloth, and lets it trail behind on a spring (Assets/Scripts/Game/Animation/Hem.cs). <id>_hem.txt says which bones the cloth followed at each place.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hero"))
import numpy as np
HANGING = ("coat", "skirt", "apron", "aband", "chasuble", "pillar", "stole", "orphrey"); RING = 8; LEAST = .18  # shorter than that nothing swings


def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def weights(o):
    G = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(G)))
    for v in o.data.vertices:
        for q in v.groups: W[v.index, q.group] = q.weight
    X = np.empty(len(W) * 3, np.float32); o.data.vertices.foreach_get("co", X); return G, W, X.reshape(-1, 3).astype(float)


def add(D, low, far, ao, k, out, ident):
    import bpy
    from mathutils import Vector, kdtree
    names = [str(n) for n in D["names"]]; hang = [n for n in names if n in HANGING]; note = os.path.join(out, ident + "_hem.txt")
    if os.path.exists(note): os.remove(note)
    if not hang: print("HEM", ident, "nothing hangs", flush=True); return False
    P, on = [], []
    for n in names:
        for key in (n + "|V", n + "|LV"):
            if key in D: v = np.asarray(D[key], float) * k; P.append(v); on.append(np.full(len(v), n in hang))
    P, on = np.concatenate(P), np.concatenate(on); t = kdtree.KDTree(len(P)); [t.insert(p, i) for i, p in enumerate(P)]; t.balance()
    J = {b.name: np.array(b.head_local) for b in ao.data.bones}; hip = J["Hips"]; top = hip[2] - .04 * k; parts = {}
    for o in (low, far):
        G, W, X = weights(o); arm = [i for i, g in enumerate(G) if any(q in g for q in ("Shoulder", "Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]
        m = (X[:, 2] < top) & (W[:, arm].sum(1) < .1); m[m] = [on[t.find(x)[1]] for x in X[m]]; parts[o.name] = (G, W, X, m)
    G, W, X, m = parts[low.name]
    if m.sum() < 40: print("HEM", ident, "nothing hangs", flush=True); return False
    end = np.percentile(X[m][:, 2], 2); drop = top - end
    if drop < LEAST * k: print("HEM", ident, "too short: %.2f" % drop, flush=True); return False
    rows = top - drop * np.array([.45, .95] if drop > .40 * k else [.80]); step = 2 * np.pi / RING; ang = lambda x: np.arctan2(x[:, 0] - hip[0], -(x[:, 1] - hip[1])); c = (np.arange(RING) + .5) * step
    Y, th, bones, text = X[m], ang(X[m]), [], []
    for r, z in enumerate(rows):
        for i, a in enumerate(c):
            d = np.angle(np.exp(1j * (th - a))); w = np.exp(-(d / (.45 * step)) ** 2 - ((Y[:, 2] - z) / (.12 * drop + .02)) ** 2) + 1e-12; w /= w.sum(); p = w @ Y
            f = w @ W[m]; j = np.argsort(-f)[:4]; f = f[j] / f[j].sum(); bones.append(("Hem%d_%d" % (r, i), p)); text.append(" ".join(["Hem%d_%d" % (r, i)] + ["%s:%.4f" % (G[q], v) for q, v in zip(j, f) if v > .005]))
    bpy.ops.object.select_all(action="DESELECT"); ao.select_set(True); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT")
    for n, p in bones: e = ao.data.edit_bones.new(n); e.head = Vector(p); e.tail = Vector(p) - Vector((0, 0, .06 * k)); e.parent = ao.data.edit_bones["Hips"]
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in (low, far):
        G, W, X, m = parts[o.name]; i = np.nonzero(m)[0]; x = X[i]; s = smooth((top - x[:, 2]) / (min(.22 * k, .7 * drop))); H = np.zeros((len(x), len(bones)))
        u = (ang(x) - c[0]) / step; a0 = np.floor(u).astype(int); fa = u - a0; fr = np.zeros(len(x)) if len(rows) == 1 else np.clip((rows[0] - x[:, 2]) / (rows[0] - rows[1]), 0, 1)
        for da, wa in ((0, 1 - fa), (1, fa)):
            for r, wr in ((0, 1 - fr), (1, fr)):
                if r < len(rows): np.add.at(H, (np.arange(len(x)), r * RING + (a0 + da) % RING), s * wa * wr)
        A = np.concatenate([W[i] * (1 - s)[:, None], H], 1); cut = np.sort(A, 1)[:, -4][:, None]; A[A < cut] = 0; A /= A.sum(1, keepdims=True); g = list(o.vertex_groups) + [o.vertex_groups.new(name=n) for n, _ in bones]
        for q, v in enumerate(i):
            for j in np.nonzero(A[q] > 0)[0]: g[j].add([int(v)], float(A[q, j]), "REPLACE")
            for j in np.nonzero((A[q, :W.shape[1]] <= 0) & (W[v] > 0))[0]: g[j].remove([int(v)])
    open(note, "w", newline="\n").write("\n".join(text) + "\n"); print("HEM", ident, "+".join(hang), "%d bones, %d points, %.2f m" % (len(bones), int(parts[low.name][3].sum()), drop), flush=True); return True


def export(ident, out, ao, *skins):
    import bpy
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in (ao, *skins)]; bpy.context.view_layer.objects.active = ao
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, ident + ".fbx"), use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, use_tspace=False, mesh_smooth_type="FACE", axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL", use_armature_deform_only=False)


if __name__ == "__main__":
    import hl, bpy
    for ident in hl.args():
        D = np.load(os.path.join(hl.WORK, "people", ident + ".npz")); out = os.path.join(hl.REPO, "Assets", "Art", "People", ident); bpy.ops.wm.open_mainfile(filepath=os.path.join(hl.WORK, "people", ident + ".blend"))
        ao, low, far = bpy.data.objects["Armature"], bpy.data.objects[ident + "_LOD0"], bpy.data.objects[ident + "_LOD1"]; k = max(v.co.z for v in low.data.vertices) and float(ao.data.bones["Hips"].head_local[2]) / float(D["J"][[str(b) for b in D["bones"]].index("Hips")][2])
        add(D, low, far, ao, k, out, ident) and export(ident, out, ao, low, far)
