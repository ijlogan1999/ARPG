"""Quick look at the head patch without Blender: python headview.py <npz> <out.png> [yaw,yaw,...] with a 1 cm grid."""
import sys, numpy as np
from PIL import Image, ImageDraw
def view(V, N, yaw, c, w, px, pitch=0, light=(-.45, .55, .70)):
    a, p = np.radians(yaw), np.radians(pitch); right = np.array([np.cos(a), np.sin(a), 0]); back = np.array([-np.sin(a), np.cos(a), 0]); up = np.array([0, 0, 1.0]); fwd = back * np.cos(p) - up * np.sin(p) * 1.0; up2 = np.cross(right, fwd); up2 *= np.sign(up2[2]); q = V - c; x, y, d = q @ right, q @ up2, q @ fwd; s = px / w; ix, iy = (x * s + px / 2), (px / 2 - y * s); face = N @ fwd < .15
    im = np.full((px, px), np.inf); sh = np.zeros((px, px, 3)) + .45; L = np.array(light); L = L / np.linalg.norm(L); l3 = right * L[0] + up2 * L[1] - fwd * L[2]; col = .16 + .84 * np.clip(N @ l3, 0, 1) ** .9
    o = np.argsort(-d); o = o[face[o]]
    for ox in (0, 1, -1):
        for oy in (0, 1, -1):
            jx, jy = (ix[o] + ox * .8).astype(int), (iy[o] + oy * .8).astype(int); k = (jx >= 0) & (jx < px) & (jy >= 0) & (jy < px); np.minimum.at(im, (jy[k], jx[k]), d[o][k])
    for ox in (0, 1, -1):
        for oy in (0, 1, -1):
            jx, jy = (ix[o] + ox * .8).astype(int), (iy[o] + oy * .8).astype(int); k = (jx >= 0) & (jx < px) & (jy >= 0) & (jy < px); kk = np.nonzero(k)[0]; near = d[o][kk] < im[jy[kk], jx[kk]] + .0012; sh[jy[kk][near], jx[kk][near]] = col[o][kk][near][:, None]
    img = Image.fromarray((np.clip(sh, 0, 1) * 255).astype(np.uint8)); D = ImageDraw.Draw(img); h0 = c @ right; step = .01
    for g in np.arange(np.ceil((h0 - w / 2) / step) * step, h0 + w / 2, step): X = (g - h0) * s + px / 2; D.line([(X, 0), (X, px)], fill=(90, 120, 190) if abs(g / .05 - round(g / .05)) < 1e-3 else (70, 75, 90), width=1); D.text((X + 1, 2 if round(g / step) % 2 else 12), "%d" % round(g * 1000), fill=(250, 220, 120))
    if abs(pitch) < 1:
        for g in np.arange(np.ceil((c[2] - w / 2) / step) * step, c[2] + w / 2, step): Y = px / 2 - (g - c[2]) * s; D.line([(0, Y), (px, Y)], fill=(90, 120, 190) if abs(g / .05 - round(g / .05)) < 1e-3 else (70, 75, 90), width=1); D.text((2, Y + 1), "%d" % round(g * 1000), fill=(250, 220, 120))
    return img
def load(p):
    D = np.load(p); V, F = D["V"].astype(float), D["F"]; n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V); [np.add.at(N, F[:, k], n) for k in range(4)]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    M = np.concatenate([V, V[F].mean(1)] + [(V[F[:, k]] + V[F[:, (k + 1) % 4]]) / 2 for k in range(4)]); NN = np.concatenate([N, N[F].mean(1)] + [(N[F[:, k]] + N[F[:, (k + 1) % 4]]) / 2 for k in range(4)]); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-12)[:, None]; return M, NN
if __name__ == "__main__":
    M, N = load(sys.argv[1]); ys = [float(q) for q in (sys.argv[3] if len(sys.argv) > 3 else "90,-90,45,-45").split(",")]; c = np.array([0, -.055, 1.665]); w, px = .20, 760
    ims = [view(M, N, y, c, w, px, 0) for y in ys]; o = Image.new("RGB", (px * len(ims), px))
    for i, m in enumerate(ims): o.paste(m, (i * px, 0))
    o = o.resize((min(o.width, 1990), int(o.height * min(o.width, 1990) / o.width)), Image.LANCZOS); o.save(sys.argv[2]); print(o.size)
