"""Figures for the stone carver: takes a finished person, sits them down, melts everything into one block and keeps a light mesh.

blender -b --factory-startup -P tools/blender/env/sculpt.py      writes tools/blender/env/figures.npz (read by fam_statues.py)
Needs hero/work/people/<id>.npz (tools/blender/people/person.py)."""
import os, bpy, bmesh, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..")); OUT = {}


def parts(pid, names):
    D = np.load(os.path.join(ROOT, "hero", "work", "people", pid + ".npz")); V, F, W, n = [], [], [], 0
    for k in names:
        if k + "|V" not in D.files: print("no", k); continue
        v = np.asarray(D[k + "|V"], float); s = D[k + "|S"]; f = np.split(np.asarray(D[k + "|F"]), np.cumsum(s)[:-1]); V.append(v); W.append(D[k + "|W"]); F += [[int(a) + n for a in t] for t in f]; n += len(v)
    return np.concatenate(V), F, np.concatenate(W), [str(b) for b in D["bones"]], D["J"]


CHILD = {"UpperLeg": ("UpperLeg", "LowerLeg", "Foot", "Toes"), "LowerLeg": ("LowerLeg", "Foot", "Toes"), "UpperArm": ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"), "LowerArm": ("LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"), "Head": ("Head", "Jaw", "Eye")}


def pose(V, W, B, J, turns):
    """turns: (bone, degrees about x, y, z) from the trunk outwards."""
    M = [Matrix.Identity(4) for _ in B]
    for b, x, y, z in turns:
        S = "Left" if b.startswith("Left") else "Right" if b.startswith("Right") else ""; i = B.index(b); o = M[i] @ Vector(J[i]); R = Matrix.Translation(o) @ (Matrix.Rotation(np.radians(z), 4, "Z") @ Matrix.Rotation(np.radians(y), 4, "Y") @ Matrix.Rotation(np.radians(x), 4, "X")) @ Matrix.Translation(-o)
        for j, q in enumerate(B):
            if (q.startswith(S) if S else True) and any(q[len(S):].startswith(c) or (not S and c in q) for c in CHILD[b[len(S):]]): M[j] = R @ M[j]
    A = np.array([np.array(m) for m in M]); return np.einsum("ni,ijk,nk->nj", W, A, np.c_[V, np.ones(len(V))])[:, :3]


def carve(name, V, F, voxel, tris, smooth=2, cut=None, grow=0.):
    """One closed skin over everything, then as few triangles as still show the folds. cut(x, y): the height below which the block ends."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    def do(kind, **kw): m = o.modifiers.new(kind, kind); [setattr(m, k, v) for k, v in kw.items()]; bpy.ops.object.modifier_apply(modifier=m.name)
    do("SOLIDIFY", thickness=.016, offset=-1); do("REMESH", mode="VOXEL", voxel_size=voxel); do("SMOOTH", factor=.5, iterations=smooth)
    if cut:
        n = len(o.data.vertices); X = np.empty(n * 3); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); h = cut(X[:, 0], X[:, 1]); X[:, 2] -= h; o.data.vertices.foreach_set("co", X.ravel()); bm = bmesh.new(); bm.from_mesh(o.data); g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
        n = len(o.data.vertices); X = np.empty(n * 3); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); X[:, 2] += cut(X[:, 0], X[:, 1]); o.data.vertices.foreach_set("co", X.ravel())
    bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); best = []  # only the outer skin: what the remesher left inside goes
    for v in bm.verts:
        if v in seen: continue
        st, isl = [v], []; seen.add(v)
        while st: a = st.pop(); isl.append(a); [(seen.add(b), st.append(b)) for e in a.link_edges for b in (e.other_vert(a),) if b not in seen]
        best.append(isl)
    best.sort(key=len, reverse=True); bmesh.ops.delete(bm, geom=[v for i in best[1:] if len(i) < .04 * len(best[0]) for v in i], context="VERTS"); bm.to_mesh(o.data); bm.free()
    k = sum(len(p.vertices) - 2 for p in o.data.polygons); do("DECIMATE", ratio=min(1, tris / k)); o.data.calc_loop_triangles(); X = np.array([v.co for v in o.data.vertices], np.float32); T = np.array([t.vertices for t in o.data.loop_triangles], np.int32); OUT[name + "|V"], OUT[name + "|F"] = X, T; print("CARVED", name, k, len(T), X.min(0), X.max(0)); o.select_set(False)


V, F, W, B, J = parts("npc_silas_penhallow", ("body", "eyeLeft", "eyeRight", "hair", "moustache", "pshirt", "scollar", "tie", "coat"))
V = pose(V, W, B, J, [("Head", 0, 0, -9)])
arm = np.abs(V[:, 0]) > .215; F = [t for t in F if not arm[t].any()]  # the arms end at the shoulder, as a bust does
c = J[B.index("Neck")]; carve("bust", V, F, .0042, 5200, 2, lambda x, y: c[2] - .235 + 1.9 * x ** 2 + .9 * (y - c[1]) ** 2)
V, F, W, B, J = parts("enemy_elite_wreck_captain", ("body", "eyeLeft", "eyeRight", "hair", "beard", "coat", "ptrousers", "LeftBoot", "RightBoot", "LeftSole0", "LeftSole1", "RightSole0", "RightSole1"))
h = J[B.index("Head")]; n = len(V); a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 24, endpoint=False), np.linspace(.05, np.pi - .05, 14)); V = np.r_[V, np.c_[(np.cos(a) * np.sin(b)).ravel() * .078, (np.sin(a) * np.sin(b)).ravel() * .100, np.cos(b).ravel() * .098] + h + [0, -.004, .088]]; W = np.r_[W, np.tile(np.eye(len(B))[B.index("Head")], (24 * 14, 1))]  # the skull he had lost under his cap
F += [[n + i * 24 + j, n + i * 24 + (j + 1) % 24, n + (i + 1) * 24 + (j + 1) % 24, n + (i + 1) * 24 + j] for i in range(13) for j in range(24)]
V = pose(V, W, B, J, [("LeftUpperLeg", -84, 0, 5), ("RightUpperLeg", -84, 0, -5), ("LeftLowerLeg", 86, 0, 0), ("RightLowerLeg", 86, 0, 0), ("LeftUpperArm", -14, 11, 0), ("RightUpperArm", -14, -11, 0), ("LeftLowerArm", -62, 0, 0), ("RightLowerArm", -62, 0, 0), ("Head", 7, 0, 0)])
carve("king", V, F, .0085, 8200, 3)
np.savez_compressed(os.path.join(HERE, "figures.npz"), **OUT)
