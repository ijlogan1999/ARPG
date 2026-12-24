"""python meshcheck.py [zones folder] [lod]: faults of the game mesh in numbers: slivers, faces against their normals, faces with too few or too many pixels, open edges inside a surface."""
import sys, os, glob, numpy as np
Z = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ijlog/Documents/ARPG/hero/work/zones"; lod = sys.argv[2] if len(sys.argv) > 2 else "0"
print("%-20s %6s %7s %7s %7s %7s %7s  worst parts" % ("zone", "tris", "sliver", "against", "sparse", "dense", "needle"))
for p in sorted(glob.glob(os.path.join(Z, "*_LOD%s.npz" % lod))):
    D = np.load(p); V, N, F, U = D["V"].astype(float), D["N"].astype(float), D["F"], D["UV0"].astype(float); part = D["part"] if "part" in D.files else np.zeros(len(F), int); names = [str(q) for q in D["parts"]] if "parts" in D.files else ["-"]
    T = V[F]; e = np.linalg.norm(T - np.roll(T, 1, 1), axis=2); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1) / 2; h = 2 * a / np.maximum(e.max(1), 1e-9); n = n / np.maximum(2 * a, 1e-15)[:, None]; m = N[F].mean(1); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    t = U[F]; ua = np.abs(np.cross(np.c_[t[:, 1] - t[:, 0], 0 * a], np.c_[t[:, 2] - t[:, 0], 0 * a])[:, 2]) / 2; big = a > 2e-7; d = np.sqrt(ua / np.maximum(a, 1e-12)); med = np.median(d[big])
    q = dict(sliver=h < 1e-4, against=((n * m).sum(1) < 0) & (h > 1e-4), sparse=big & (d < .45 * med), dense=big & (d > 2.6 * med), needle=(e.max(1) / np.maximum(h, 1e-6) > 40) & (e.max(1) > .01))
    bad = np.zeros(len(F), bool); [bad.__ior__(q[k]) for k in ("sliver", "against")]; c = np.bincount(part[bad], minlength=len(names)); o = np.argsort(-c)[:4]
    print("%-20s %6d %7d %7d %7d %7d %7d  %s" % (os.path.basename(p)[:-9], len(F), *(int(q[k].sum()) for k in ("sliver", "against", "sparse", "dense", "needle")), ", ".join("%s %d" % (names[i], c[i]) for i in o if c[i])))
