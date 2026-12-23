import numpy as np, sys, os
import tailor as T, coat as C, figure as f
from designs import blades, two
b, J, Tp = f.rest(); tr = T.Trunk(b); b1, J1, T1 = f.rest("L1")
low = dict(va=10, nl=32, nf=13, nb=10, ns=23)
hem = two(blades(.13, .33, .10), blades(.80, .50, .20, .8))
V = dict(
  s0=dict(hem=hem, flare=lambda th: np.full_like(th, .12), sleeve=(1.0, .34), overlap=(.05, .02), neck_open=1.0, vent=.92),
  s1=dict(hem=hem, flare=lambda th: np.full_like(th, .12), sleeve=(1.0, .34), overlap=(.05, .02), neck_open=1.0, vent=.92, folds=(0, 0, 0)),
  s2=dict(hem=hem, flare=lambda th: np.full_like(th, .12), sleeve=(1.0, .34), overlap=(.05, .02), neck_open=1.0, vent=.92, belt=False),
  s3=dict(flare=lambda th: np.full_like(th, .12), vent=.92, overlap=(-.02, -.02)))
for k, v in V.items():
    g = C.coat(b, tr, J, wide=.030, pad=.024, **low, **v); D = g.pack(); D["C0_V"], D["C0_F"] = f.under(b1.V, b1.N, b1.W, b1.names, J1), b1.F
    D["mark"] = np.array([g.ids["RightB"][-1, 0], g.ids["LeftB"][-1, 0], g.ids["RightF"][-1, 0], g.ids["LeftF"][-1, 0], g.ids["RightF"][-1, -1], g.ids["LeftF"][-1, -1]])
    np.savez(os.path.join(T.WORK, "t", f"{k}_in.npz"), **D)
