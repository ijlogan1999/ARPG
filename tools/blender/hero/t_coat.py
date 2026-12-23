import numpy as np, sys, os, time
import tailor as T, coat as C, figure as f
from designs import blades, two, flat
kind = sys.argv[1]; pose = sys.argv[2] if len(sys.argv) > 2 else "a"
b, J, Tp = f.rest(); tr = T.Trunk(b)
sp = dict(plain=dict(vent=.80, zk=.80), bound=dict(hem=two(blades(.13, .33, .10), blades(.80, .50, .20, .8)), flare=two(flat(.13), flat(.09)), sleeve=(1.0, .34), overlap=(.05, .02), neck_open=1.0))[kind]
g = C.coat(b, tr, J, wide=.030, pad=.024, **sp)
D = g.pack(); b1, J1, T1 = f.rest("L1"); D["C0_V"], D["C0_F"] = f.under(b1.V, b1.N, b1.W, b1.names, J1), b1.F
np.savez(os.path.join(T.WORK, "t", f"coat_{kind}_in.npz"), **D)
print({n: [round(x, 3) for x in T.strain(p["X"], p["P"])] for n, p in g.panels.items()})
