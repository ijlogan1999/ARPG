"""python t_var.py <name> : one variant of the coat, simulated in its own folder so that several can run side by side"""
import sys, os, shutil, glob, time
import numpy as np, figure as f
n = sys.argv[1]; A = f.FIG; B = os.path.join(os.path.dirname(A), "figv_" + n); os.makedirs(B, exist_ok=True)
for p in glob.glob(os.path.join(A, "h_waist_a*")) + glob.glob(os.path.join(A, "h_trousers_a*")): shutil.copy(p, B)
f.FIG = B
import hero
H = hero.Hero; C = H.COAT; I = np.interp
OLD = dict(hem=(lambda a: np.where(a < 95, .100 + .260 * (np.clip(a, 0, 95) / 95) ** .95, .36 + .15 * (a - 95) / 85), C["hem"][1]), flare=(lambda a: I(a, [0, 35, 80, 180], [.006, .018, .13, .09]), lambda a: I(a, [0, 90, 100, 130, 180], [.0, .04, .05, .035, .03])), seat=.0135, bfolds=((.0080, .026), (.0100, .030)), canvas=0.0)
LAP0 = staticmethod(lambda z: (np.full_like(z, 95.0), I(z, [.30, 1.05, 1.12, 1.16], [184, 186, 184, 180])))
if n == "old": C.update(OLD); C["taper"] = (LAP0.__func__, C["taper"][1])
if n == "oldhem": C.update(OLD); C["hem"] = (lambda a: np.where(a < 95, .100 + .175 * (np.clip(a, 0, 95) / 95) ** .95, .275 + .235 * (a - 95) / 85), C["hem"][1])
if n == "nocanvas": C["canvas"] = 0.0
if n == "canvas2": C["canvas"] = .75
if n == "frames": H.COATFR = 110
h = H("a"); t = time.time()
for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "coat", "collar", "stubs", "book", "hair", "cull", "wbcull"): getattr(h, k)()
h.P.save(os.path.join(A, "var_%s.npz" % n)); print(n, "%.1f" % (time.time() - t))
