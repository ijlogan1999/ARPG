"""python outlines.py <picture prefix> [<prefix> ...] <out.jpg>   the outlines of several moments of a clip over each other (pictures of pose_shot.py film=1 without a floor): shows how much of a slow movement one can see"""
import glob, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

C = [(30, 60, 160), (40, 130, 190), (60, 170, 130), (150, 170, 50), (220, 150, 40), (210, 80, 50), (150, 40, 90)]
rows = []
for p in sys.argv[1:-1]:
    f = sorted(glob.glob(p + "_[0-9]*.png"))[:len(C)]; o = None
    for c, q in zip(C, f):
        a = np.asarray(Image.open(q).convert("RGB")).astype(int); m = nd.binary_opening(np.abs(a - a[2, 2]).sum(2) > 14); m = nd.zoom(m.astype(float), 2, order=1) > .5; e = m & ~nd.binary_erosion(m, iterations=2)
        if o is None: o = np.full(m.shape + (3,), 244, np.uint8)
        o[e] = c
    rows.append(o)
i = Image.fromarray(np.concatenate(rows, 1)); d = ImageDraw.Draw(i)
for k, c in enumerate(C): d.rectangle((12, 12 + 22 * k, 30, 26 + 22 * k), fill=c); d.text((38, 12 + 22 * k), "%d s" % k, fill=(20, 20, 20))
i.save(sys.argv[-1], quality=92); print(sys.argv[-1][-24:], i.size)
