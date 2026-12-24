"""python t_collar.py: a few heights and angles of the covers on the same coat, for comparison"""
import sys, os, copy, time
import numpy as np, hero, figure as f
h = hero.Hero("a"); t = time.time()
for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "coat"): getattr(h, k)()
print("base %.1f" % (time.time() - t)); keys = list(h.P)
V = {"A": dict(ztop=1.742, rise=(-29, -28), lean=5, open_=(42, 46)), "B": dict(ztop=1.73, rise=(-26, -25), lean=4, open_=(50, 52)), "C": dict(ztop=1.745, rise=(-34, -32), lean=5, open_=(36, 40))}
for n, kw in V.items():
    h.collar(**kw); h.stubs(); h.hair() if n == "A" else None; h.P.save(os.path.join(f.FIG, "col_%s.npz" % n))
