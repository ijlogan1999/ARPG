"""Seven texture sheets: which part lies on which, and where every piece of its layout goes.

python pack.py [Skin Arm Coat ...]   -> hero/work/game/sheet_<name>.npz: light mesh, dense mesh, place of every point in the sheet

Pieces are laid out as they were cut: the thread of the cloth stays upright, small hard things may lie any way round. The packer knows the real
outline of a piece, not its box, and tries every place on the sheet.
"""
import sys, os, time
import numpy as np
import tailor as T
OUT = os.path.join(T.WORK, "game"); GRID = 512

BODY = ("head", "arm", "lhand", "nib", "tendons", "armstitch")
COAT = ("coat", "lapelLeft", "lapelRight", "turnback", "gusset", "bands", "lacing", "buttons", "bthreads", "cuff", "flapRight", "flapbRight", "flapLeft", "flapbLeft", "epauletteLeft", "epbLeft", "epauletteRight", "epbRight", "stand", "whip", "welt")
KIT = ("waistcoat", "wbuttons", "shirt", "scollar", "lcuff", "lcuffb", "sbuttons", "rsleeve", "garter", "trousers", "belt", "belttail", "buckle", "prongs", "keeper", "chainring", "deeloop0", "deeloop1", "cross", "crossend0", "crossend1", "dees", "studs", "glove", "glovebutton", "LeftBoot", "LeftSole0", "LeftSole1", "LeftLaces", "RightBoot", "RightSole0", "RightSole1", "RightLaces")
BOOK = ("boardL", "shoeL", "shoepinL", "boardR", "calfR", "turnL", "turnR", "stumps", "spine", "stubs", "pages", "slips", "leaf", "wrap", "whipping", "frog", "frogrivets", "frogstrap", "cuffbuttons", "bookchain", "swag")
SHEETS = dict(Skin=("under", ("head",)), Arm=("under", ("arm", "lhand", "nib", "tendons", "armstitch")), Coat=("a", COAT), Kit=("a", KIT), Book=("a", BOOK), Plain=("under", None), Tweed=("tweed", None))
SIZE = dict(Skin=4096, Arm=4096, Coat=4096, Kit=4096, Book=4096, Plain=4096, Tweed=4096)
CLOTH = ("coat", "lapel", "turnback", "gusset", "cuff", "flap", "epaulette", "stand", "welt", "waistcoat", "shirt", "scollar", "lcuff", "rsleeve", "trousers", "pshirt", "ptrousers", "turnup", "waistband", "bandend", "jacket", "jlapel", "jcollar", "jpocket", "jflap", "jbreast", "jtuck", "jturn", "jseam", "jshirt", "jlining", "wrap", "LeftSock", "RightSock", "satchel")
# how fine a piece is drawn compared with the rest of its sheet
DENS = dict(LeftSole0=.55, LeftSole1=.7, RightSole0=.55, RightSole1=.7, LeftOxSole0=.55, RightOxSole0=.55, LeftOxSole1=.7, RightOxSole1=.7, buckle=1.5, prongs=1.4, buttons=1.7, wbuttons=1.7, sbuttons=1.7, lcuffb=1.7, cuffbuttons=1.7, bookchain=1.6, swag=1.6, dees=1.4, studs=1.6, frogrivets=1.6, jbuttons=1.7, jbutton1=1.7, glovebutton=1.6, chainring=1.4, shoepinL=1.6, epbLeft=1.5, epbRight=1.5, flapbLeft=1.5, flapbRight=1.5, satchel=.85, satrings=1.3, pen=1.8, penclip=1.8, trousers=.9, bthreads=1.5, nib=1.6)


def load(sheet):
    """All parts of a sheet behind each other. L, H: V N U I W F and part number per point P; U in metres times how fine it is drawn."""
    a, names = SHEETS[sheet]; D = np.load(os.path.join(OUT, "parts_%s.npz" % a)); parts = [str(k) for k in D["parts"]]; names = [k for k in parts if (k in names if names else k not in BODY)]; o = {}
    for q in "LH":
        S = {k: [] for k in "VNUIWFPX"}; n = w = 0
        for j, k in enumerate(names):
            if f"{k}|{q}V" not in D: continue
            V, F = D[f"{k}|{q}V"], D[f"{k}|{q}F"]; I = D[f"{k}|{q}I"]; dn = DENS.get(k, 1.0) * D["dens"][I]; W = D[f"{k}|{q}W"]; S["V"].append(V); S["N"].append(D[f"{k}|{q}N"]); S["U"].append(D[f"{k}|{q}U"] * dn[:, None]); S["I"].append(I); S["W"].append(W + w); S["F"].append(F + n); S["P"].append(np.full(len(V), j)); S["X"].append(D[f"{k}|{q}X"] if f"{k}|{q}X" in D else np.zeros(len(F), bool)); n += len(V); w += int(W.max()) + 1
        o[q] = {k: np.concatenate(v) for k, v in S.items()}
    e = D["edge"]; e = e[np.isin(e[:, 0], np.unique(o["H"]["I"]))]; return names, o["L"], o["H"], e, D["isl"], D["dens"], D


def dots(U, F, step):
    """Points all over the triangles, not further apart than step."""
    A, B, C = U[F[:, 0]], U[F[:, 1]], U[F[:, 2]]; m = np.ceil(np.maximum.reduce([np.linalg.norm(A - B, axis=1), np.linalg.norm(B - C, axis=1), np.linalg.norm(C - A, axis=1)]) / step).astype(int) + 1; o = [U[np.unique(F)]]
    for k in np.unique(m):
        if k < 2: continue
        i = np.nonzero(m == k)[0]; g = np.array([(a / k, b / k) for a in range(k + 1) for b in range(k + 1 - a)]); o.append((A[i][:, None] * (1 - g.sum(1))[None, :, None] + B[i][:, None] * g[None, :, :1] + C[i][:, None] * g[None, :, 1:]).reshape(-1, 2))
    return np.concatenate(o)


def turn(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s], [s, c]])


def upright(P, chord=None):
    """Angle that puts a piece straight: along its thread if that is known, else along its smallest box."""
    if chord is not None and np.linalg.norm(chord) > 1e-6: return np.pi / 2 - np.arctan2(chord[1], chord[0])
    from scipy.spatial import ConvexHull
    try: h = P[ConvexHull(P).vertices]
    except Exception: return 0.0
    e = np.roll(h, -1, 0) - h; best = (1e9, 0.0)
    for a in np.unique(np.round(np.arctan2(e[:, 1], e[:, 0]) % (np.pi / 2), 4)): q = h @ turn(-a).T; w = np.ptp(q, axis=0); best = min(best, (w[0] * w[1], -a))
    return best[1]


def place(pieces, cell, order):
    """pieces: [(points, turns allowed)]; cell: metres per cell. Returns (turn, x, y) in cells for each, or None if they do not fit."""
    from scipy.ndimage import binary_dilation
    n = GRID; occ = np.zeros((n, n), np.float32); occ[:1] = occ[-1:] = 1; occ[:, :1] = occ[:, -1:] = 1; res = [None] * len(pieces); fo = None; top = 0
    for j in order:
        P, turns = pieces[j]; best = None; fo = np.fft.rfft2(occ)
        for k in turns:
            q = P @ turn(k * np.pi / 2).T / cell; q0 = q.min(0); c = np.floor(q - q0).astype(int); w, h = c.max(0) + 1; M = np.zeros((h + 2, w + 2), bool); M[c[:, 1] + 1, c[:, 0] + 1] = True; D = binary_dilation(M, np.ones((3, 3), bool))
            if h + 2 > n - 2 or w + 2 > n - 2: continue
            f = np.zeros((n, n), np.float32); f[:h + 2, :w + 2] = D; hit = np.fft.irfft2(fo * np.conj(np.fft.rfft2(f)), (n, n))[: n - h - 1, : n - w - 1] > .5; free = np.argwhere(~hit)
            if not len(free): continue
            s = np.maximum(free[:, 0] + h, top) * 4.0 + free[:, 0] + free[:, 1] * .6; i = int(s.argmin()); cand = (s[i], k, free[i, 1] + 1, free[i, 0] + 1, M, q0)
            if best is None or cand[0] < best[0]: best = cand
        if best is None: return None
        _s, k, x, y, M, q0 = best; occ[y - 1:y - 1 + M.shape[0], x - 1:x - 1 + M.shape[1]] += M; occ = np.minimum(occ, 1); top = max(top, y + M.shape[0]); res[j] = (k, x - q0[0], y - q0[1])
    return res, float((occ[1:-1, 1:-1] > 0).mean())


def pack(sheet):
    t0 = time.time(); names, L, H, edge, isl, dens, D = load(sheet); ids = np.unique(H["I"]); pieces = []; step = .004; ang = {}
    for z in ids:
        h = H["I"][H["F"][:, 0]] == z; l = (L["I"][L["F"][:, 0]] == z) & ~L["X"]; P = np.concatenate([dots(H["U"], H["F"][h], step), dots(L["U"], L["F"][l], step)]); nm = str(isl[z]); base = nm.split(".")[0].split(":")[0]; cloth = any(base.startswith(c) for c in CLOTH); e = edge[edge[:, 0] == z]; e3 = e[e[:, 5] == 3]; a = upright(P, (e3[-1, 1:3] - e3[0, 1:3]) if cloth and len(e3) > 1 and ":in" not in nm else None)
        if cloth and ":in" in nm:  # the lining is cut like the piece it lies in, seen from the other side
            z0 = next((k for k, q in enumerate(isl) if str(q) == nm.replace(":in", "")), None); e3 = edge[(edge[:, 0] == z0) & (edge[:, 5] == 3)]; a = upright(P, (e3[-1, 1:3] - e3[0, 1:3]) * [-1, 1]) if len(e3) > 1 else a
        ang[z] = a; q = P @ turn(a).T; key = np.unique(np.floor(q / .002).astype(np.int64), axis=0); pieces.append(((key + .5) * .002, (0, 2) if cloth else (0, .5, 1, 1.5) if base == "arm" else (0, 1, 2, 3)))
    area = np.array([len(p) * .002 ** 2 for p, _ in pieces]); order = np.argsort(-np.array([np.ptp(p, axis=0).max() * .3 + np.sqrt(a) for (p, _), a in zip(pieces, area)])); cell = np.sqrt(area.sum() / .80) / GRID
    for _try in range(30):
        r = place(pieces, cell, order)
        if r: break
        cell *= 1.025
    res, fill = r; n = GRID; o = {}; M = {z: (turn(k * np.pi / 2) @ turn(ang[z]) / cell / n, np.array([x, y]) / n) for z, (k, x, y) in zip(ids, res)}
    for q, S in (("L", L), ("H", H)):
        A = np.zeros((int(ids.max()) + 1, 2, 2)); b = np.zeros((int(ids.max()) + 1, 2))
        for z, (m, t) in M.items(): A[z], b[z] = m, t
        o[q + "T"] = (np.einsum("nij,nj->ni", A[S["I"]], S["U"]) + b[S["I"]]).astype(np.float32)
        for k in "VNUIWFPX": o[q + k] = S[k]
    dn = np.array([DENS.get(str(isl[int(z)]).split(".")[0].split(":")[0], 1.0) * dens[int(z)] for z in edge[:, 0]]) if len(edge) else np.zeros(0); e = edge.copy(); e[:, 1:3] *= dn[:, None]; e[:, 1:3] = np.einsum("nij,nj->ni", A[e[:, 0].astype(int)], e[:, 1:3]) + b[e[:, 0].astype(int)] if len(e) else e[:, 1:3]
    px = SIZE[sheet] / (cell * n) / 1000; o.update(names=np.array(names), isl=isl, edge=e.astype(np.float32), A=A, b=b, cell=cell, px=px, dens=np.array([DENS.get(str(q).split(".")[0].split(":")[0], 1.0) * d for q, d in zip(isl, dens)]))
    for k in D.files:
        if k in ("decal", "host") or "|D" in k: o[k] = D[k]
    np.savez(os.path.join(OUT, "sheet_%s.npz" % sheet), **o); print("%-6s %3d pieces, %.0f%% filled, %.2f px per mm, LOD0 %d, HI %d, %.0fs" % (sheet, len(ids), fill * 100, px, len(L["F"]), len(H["F"]), time.time() - t0), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:] or SHEETS: pack(a)
