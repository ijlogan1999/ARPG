"""python look2d.py <sheet> [x0 y0 x1 y1 in 0..1] -> hero/work/t/tex_<sheet>.png   colour beside shaded relief"""
import sys, os, numpy as np
from PIL import Image
import tailor as T
n = sys.argv[1]; d = os.path.join(T.WORK, "tex", n); C, N, M = (np.asarray(Image.open(d + k).convert("RGBA"), np.float32) / 255 for k in ("_C.png", "_N.png", "_M.png")); b = [float(q) for q in sys.argv[2:6]] or [0, 0, 1, 1]; h = len(C); r = (slice(int(b[1] * h), int(b[3] * h)), slice(int(b[0] * h), int(b[2] * h))); C, N, M = C[r][..., :3], N[r][..., :3] * 2 - 1, M[r]
l = np.array([-.5, .6, .62]); l /= np.linalg.norm(l); s = np.clip(N @ l, 0, 1); H = l + [0, 0, 1]; H /= np.linalg.norm(H); g = np.clip(N @ H, 0, 1) ** (4 + 90 * M[..., 3:4][..., 0] ** 3) * M[..., 3] * .5; g = g * M[..., 1]
a = (.62 * s * M[..., 1] + g)[..., None].repeat(3, 2); c = C ** 2.2 * (.25 + 1.0 * (s * M[..., 1])[..., None]) * 1.4 + (g * .35)[..., None]; o = np.concatenate([np.clip(c, 0, 1) ** (1 / 2.2), np.clip(a, 0, 1)], 1 if C.shape[1] <= C.shape[0] * 1.4 else 0); i = Image.fromarray((o * 255).astype(np.uint8)); m = 1960 / max(i.size); i = i.resize((int(i.width * m), int(i.height * m)), Image.LANCZOS) if m < 1 else i; i.save(os.path.join(T.WORK, "t", "tex_%s.png" % n)); print(i.size)
