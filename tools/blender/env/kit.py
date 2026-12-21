"""kit.py - piece registry shared by all family scripts.

A piece is a function f(mb) that fills a MeshBuilder. Register with @piece(...).
LOD policy per class (ART_DIRECTION §8.1):
  prop / large_prop : LOD0, LOD1 = 40 % (decimate collapse)
  tile              : LOD0, LOD1 = 50 %
  module / building : LOD0, LOD1 = 50 %, LOD2 = convex-hull box impostor (~15 % or less)
"""

REGISTRY = []

LOD_POLICY = {
    "prop": [1.0, 0.4],
    "large_prop": [1.0, 0.4],
    "tile": [1.0, 0.5],
    "module": [1.0, 0.5, "hull"],
    "building": [1.0, 0.5, "hull"],
}

PIVOTS = {
    "wall": "bottom-centre of the outer face; outer face looks Unity +Z (Blender -Y); thickness extends -Z",
    "tile": "centre of the tile's top surface (y = 0 is the walkable level)",
    "bottom_centre": "bottom-centre of the footprint on the ground (y = 0)",
    "corner": "the corner grid vertex where the two faces meet (y = 0)",
    "edge": "bottom-centre of the piece's front edge; front looks Unity +Z",
}


def piece(pid, family, cls="prop", snap=2, pivot="bottom_centre", tags=(), note=""):
    def deco(fn):
        REGISTRY.append(dict(id=pid, family=family, cls=cls, snap=snap, pivot=pivot, tags=list(tags),
                             note=note, fn=fn))
        return fn
    return deco


def by_family(fam):
    return [p for p in REGISTRY if p["family"] == fam]
