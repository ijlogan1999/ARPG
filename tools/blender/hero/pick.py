"""python pick.py "x,y,z,width,yaw,pitch" px,py [px,py ...] [look=a]: which part of the game mesh stands at a point of a picture of shot.sh (points in 0..1 across and down one panel)."""
import sys, numpy as np
from zones import LOOKS
Z = "C:/Users/ijlog/Documents/ARPG/hero/work/zones/"; A = [q for q in sys.argv[1:] if "=" not in q]; look = ([q[5:] for q in sys.argv if q.startswith("look=")] + ["a"])[0]
x, y, z, w, yaw, p = map(float, A[0].split(",")); yaw, p = np.radians([yaw, p]); d = np.array([np.sin(yaw) * np.cos(p), -np.cos(yaw) * np.cos(p), np.sin(p)]); r = np.array([np.cos(yaw), np.sin(yaw), 0]); u = np.cross(d, r); u *= np.sign(u[2])
for a in A[1:]:
    px, py = map(float, a.split(",")); o = np.array([x, y, z]) + r * (px - .5) * w - u * (py - .5) * w + d * 3; hits = []
    for zn in LOOKS[look]:
        D = np.load(Z + zn + "_LOD0.npz"); V, F = D["V"].astype(float), D["F"]; T = V[F]; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(-d, e2); q = (e1 * h).sum(1); ok = np.abs(q) > 1e-14; f = np.where(ok, 1 / np.where(ok, q, 1), 0); s = o - T[:, 0]; b = f * (s * h).sum(1); k = np.cross(s, e1); c = f * (k @ -d); t = f * (e2 * k).sum(1); m = ok & (b >= 0) & (c >= 0) & (b + c <= 1) & (t > 0)
        for i in np.nonzero(m)[0]: hits.append((t[i], zn, i, V[F[i]].round(4).tolist(), D["UV0"][F[i]].round(4).tolist(), str(D["parts"][D["part"][i]]) if "part" in D.files else "", str(D["isls"][D["isl"][F[i][0]]]) if "isls" in D.files else ""))
    print("at", a); [print("  %.4f %s face %d part %s island %s\n     %s\n     uv %s" % (t, zn, i, pt, il, v, uv)) for t, zn, i, v, uv, pt, il in sorted(hits)[:3]]
