"""python masks.py TEX TARGET   -> TARGET/T_Hero_<Sheet>_MaskMap.png from TEX/<Sheet>_M.png

The painted occlusion goes down to nothing where one layer lies on another. In the game that is a black hole beside every edge, because the edge of the upper layer moves and is
never where it was baked; so there is always a rest of light. Only what is newer than its copy is written.
"""
import os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
REST = dict(Skin=.12, Arm=.12, Book=.25, Coat=.34, Kit=.34, Plain=.34, Tweed=.34)


def one(s):
    a, b = os.path.join(sys.argv[1], s + "_M.png"), os.path.join(sys.argv[2], "T_Hero_%s_MaskMap.png" % s)
    if os.path.exists(b) and os.path.getmtime(b) > max(os.path.getmtime(a), os.path.getmtime(os.path.abspath(__file__))): return s + " as before"
    q = np.array(Image.open(a).convert("RGBA")); q[..., 1] = (255 * REST[s] + (1 - REST[s]) * q[..., 1] + .5).astype(np.uint8); Image.fromarray(q).save(b, compress_level=4); return s


if __name__ == "__main__":
    with Pool(4) as p: print("masks:", ", ".join(p.map(one, REST)))
