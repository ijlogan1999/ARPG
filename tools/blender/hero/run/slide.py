"""python slide.py <csv>: how far a foot slides while it stands on the ground"""
import sys, csv, numpy as np
R = [r for r in csv.reader(open(sys.argv[1]), delimiter=";") if r]; H = R[0]; X = [r for r in R[1:] if len(r) == len(H)]
c = lambda n: np.array([float(r[H.index(n)]) for r in X]); t, v = c("time"), c("speed")
for s in ("Left", "Right"):
    P = np.stack([c(s + "Toes_" + a) for a in "xyz"], 1); Q = np.stack([c(s + "Foot_" + a) for a in "xyz"], 1); low = P[:, 1] < .036; d = np.r_[0, np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1)]; i = 0; tot = 0; print(s, "lowest toe %.4f ankle %.4f" % (P[:, 1].min(), Q[:, 1].min()))
    while i < len(t):
        if low[i]:
            j = i
            while j + 1 < len(t) and low[j + 1]: j += 1
            if j - i > 2: sl = d[i + 1:j + 1]; print("   stands %.2f to %.2f s  speed %.1f..%.1f  slides %.1f cm, fastest %.2f m/s" % (t[i], t[j], v[i:j + 1].min(), v[i:j + 1].max(), 100 * sl.sum(), sl.max() / (t[1] - t[0])))
            i = j + 1
        else: i += 1
if "Coat_B_4_x" in H:
    F = np.stack([c("Coat_B_4_" + a) for a in "xyz"], 1); L = np.stack([c("Coat_L_4_" + a) for a in "xyz"], 1); o = np.stack([c("x"), 0 * t, c("z")], 1); st = v < .01
    for n, K in (("back", F), ("left", L)): q = (K - o)[st]; print("coat", n, "standing: mean", q.mean(0).round(3), "spread", q.std(0).round(3))
