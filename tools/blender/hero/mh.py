"""CC0 MakeHuman base mesh (hm08) and its shape targets, read as plain data.

Only data files of the MPFB package are read; none of its code runs. Works in Blender's Python and in a
normal Python. Output is in metres, Blender axes: the figure faces -Y, its left is +X, Z is up.
"""
import gzip, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(REPO, "hero", "work")
SRC = os.environ.get("HERO_MPFB", os.path.join(WORK, "src", "mpfb", "data"))
N_BODY = 13380


def to_blender(v):
    v = np.asarray(v, float)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1) * 0.1


class Base:
    def __init__(self, src=SRC):
        self.src = src
        vs, uvs, faces, fuv, fgrp, groups = [], [], [], [], [], []
        g = -1
        with open(os.path.join(src, "3dobjs", "base.obj"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("v "):
                    vs.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("vt "):
                    uvs.append([float(x) for x in line.split()[1:3]])
                elif line.startswith("g "):
                    name = line.split()[1]
                    if name not in groups:
                        groups.append(name)
                    g = groups.index(name)
                elif line.startswith("f "):
                    a = [p.split("/") for p in line.split()[1:]]
                    faces.append([int(p[0]) - 1 for p in a])
                    fuv.append([int(p[1]) - 1 for p in a] if len(a[0]) > 1 and a[0][1] else [0] * len(a))
                    fgrp.append(g)
        self.v0 = np.array(vs)
        self.uv = np.array(uvs)
        self.faces, self.fuv, self.fgrp, self.groups = faces, fuv, np.array(fgrp), groups
        self._cache = {}
        self.index = {}
        for root, _, files in os.walk(os.path.join(src, "targets")):
            for fn in files:
                if fn.endswith(".target.gz"):
                    self.index[fn[:-10]] = os.path.join(root, fn)

    def group_faces(self, name):
        gi = self.groups.index(name)
        return [i for i in range(len(self.faces)) if self.fgrp[i] == gi]

    def group_verts(self, name):
        return np.unique(np.concatenate([self.faces[i] for i in self.group_faces(name)]))

    def target(self, name):
        if name not in self._cache:
            idx, d = [], []
            with gzip.open(self.index[name], "rt", encoding="utf-8") as f:
                for line in f:
                    p = line.split()
                    if len(p) == 4 and p[0].isdigit():
                        idx.append(int(p[0])); d.append([float(x) for x in p[1:]])
            self._cache[name] = (np.array(idx, int), np.array(d, float).reshape(-1, 3))
        return self._cache[name]

    def macro(self, gender=0.0, age=0.5, muscle=0.5, weight=0.5, height=0.5, proportions=0.5, race=(0, 0, 1)):
        """gender 0 woman, 1 man; age 0.5 = 25 years, 1.0 = 90 years. race = african, asian, caucasian shares."""
        G = {"female": 1 - gender, "male": gender}
        old = max(0.0, (age - 0.5) * 2)
        A = {"young": 1 - old, "old": old}
        def tri(x, lo, mid, hi):
            return {lo: max(0, 1 - 2 * x), mid: 1 - abs(2 * x - 1), hi: max(0, 2 * x - 1)}
        M = tri(muscle, "minmuscle", "averagemuscle", "maxmuscle")
        W = tri(weight, "minweight", "averageweight", "maxweight")
        out = {}
        def add(n, w):
            if w > 1e-6 and n in self.index:
                out[n] = out.get(n, 0) + w
        for g, gw in G.items():
            for a, aw in A.items():
                for r, rw in zip(("african", "asian", "caucasian"), race):
                    add(f"{r}-{g}-{a}", gw * aw * rw)
                for m, mw in M.items():
                    for w, ww in W.items():
                        k = gw * aw * mw * ww
                        add(f"universal-{g}-{a}-{m}-{w}", k)
                        hs = height * 2 - 1
                        add(f"{g}-{a}-{m}-{w}-{'maxheight' if hs > 0 else 'minheight'}", k * abs(hs))
                        ps = proportions * 2 - 1
                        add(f"{g}-{a}-{m}-{w}-{'idealproportions' if ps > 0 else 'uncommonproportions'}", k * abs(ps))
        return out

    def build(self, macro, detail):
        v = self.v0.copy()
        for n, w in list(self.macro(**macro).items()) + list(detail.items()):
            if n not in self.index:
                raise KeyError(n)
            i, d = self.target(n)
            v[i] += d * w
        return to_blender(v)

    def joint(self, v, name):
        return v[self.group_verts("joint-" + name)].mean(0)
