"""The two designs that lost, drawn with the same care: hero parts under the coats of designs.py.  python variants.py slung gown"""
import sys, os
import numpy as np
import designs as D, figure as f, tailor as T
from hero import *


def shirt_sleeve(h, S, t1=.94):
    b, J = h.b, h.J; A, E, W = J[S + "UpperArm"], J[S + "LowerArm"], J[S + "Hand"]; sel = b.bone((S + "UpperArm", S + "LowerArm", S + "Shoulder", S + "Hand")) > .4; limb = T.Limb(b, [A, E, W], sel); ph = np.linspace(0, 2 * np.pi, 49)[:-1]; X = []
    for t in np.linspace(.03, t1, 54): o = .012 + .010 * np.sin(np.pi * np.clip(t / t1, 0, 1)) ** .6 + .004 * np.sin(ph * 3 + t * 21) * np.exp(-((t - .5) / .16) ** 2) + .0022 * np.sin(ph * 5 + t * 45); o = o * (1 - .6 * smoothstep((t - t1 + .07) / .03)); X.append(limb.p(ph, np.full(48, t), o))
    X = np.array(X); i = np.arange(len(X) * 48).reshape(-1, 48); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); h.put("ls" + S, X.reshape(-1, 3), F, LINEN, 0, 1, .8)


def make(name):
    h = Hero("lucid"); h.J2 = h.J2
    for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "hair"): getattr(h, k)()
    P = getattr(D, name)()
    for k in ("body", "trousers", "waistcoat", "hair", "LeftBoot", "RightBoot") + tuple(q for q in P if "Sole" in q): P.pop(k, None)
    for k, v in P.items(): h.P[k] = v
    W, F = np.asarray(P["coat"][0], float), P["coat"][1]; n = noise(W, .2, 41); z = W[:, 2]; mud = smoothstep((.42 + .10 * n - z) / .30)
    base = hexc("#232427") if name == "slung" else hexc("#26242a"); rgb = np.tile(base, (len(W), 1)) * (1 + .10 * n)[:, None]; rgb = rgb * (1 - .6 * mud[:, None]) + hexc("#4b4134") * .6 * mud[:, None]; h.P.paint("coat", rgb); h.P.inside("coat", "#46442f" if name == "slung" else "#40211b")
    if name == "slung": shirt_sleeve(h, "Left")
    h.W, h.F = W, F; h.J2 = f.posed("lucid")[1]
    h.cull(); h.P.save(os.path.join(f.FIG, "v_" + name + ".npz")); print(name, len(h.P))


if __name__ == "__main__":
    for n in sys.argv[1:]: make(n)
