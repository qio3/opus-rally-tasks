"""small picture of triangles without any program: draw(P, F, colour per triangle or bone colours, view matrix rows (right, up, towards the eye), centre, metres per picture)"""
import numpy as np, numba as nb
@nb.njit(cache=True)
def _fill(S, F, C, im, zb):
    h, w = zb.shape
    for t in range(len(F)):
        a, b, c = S[F[t, 0]], S[F[t, 1]], S[F[t, 2]]; ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(ar) < 1e-9: continue
        x0 = max(int(min(a[0], b[0], c[0])), 0); x1 = min(int(max(a[0], b[0], c[0])) + 1, w - 1); y0 = max(int(min(a[1], b[1], c[1])), 0); y1 = min(int(max(a[1], b[1], c[1])) + 1, h - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / ar; v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / ar; k = 1 - u - v
                if u < 0 or v < 0 or k < 0: continue
                z = u * a[2] + v * b[2] + k * c[2]
                if z > zb[y, x]:
                    zb[y, x] = z
                    for q in range(3): im[y, x, q] = C[t, q]
def draw(parts, view, centre, size, px=600):
    view = np.asarray(view, float); im = np.full((px, px, 3), 45., np.float64); zb = np.full((px, px), -1e9)
    for P, F, col in parts:
        S = (P - centre) @ view.T; q = np.stack([px / 2 + S[:, 0] / size * px, px / 2 - S[:, 1] / size * px, S[:, 2]], 1); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; l = .30 + .55 * np.clip(n @ (view[2] * .8 + view[1] * .6), 0, 1) + .15 * np.clip(n @ view[2], 0, 1); col = np.asarray(col, float); col = np.broadcast_to(col, (len(F), 3)) if col.ndim == 1 else col[F[:, 0]]; _fill(q, F.astype(np.int64), col * l[:, None], im, zb)
    return np.clip(im, 0, 255).astype(np.uint8)
COL = np.array([[90, 90, 90], [150, 150, 150], [60, 60, 255], [60, 140, 255], [60, 220, 255], [60, 255, 60], [140, 255, 140], [200, 255, 200], [255, 160, 60], [255, 200, 130], [255, 230, 190], [220, 60, 220], [240, 130, 240], [250, 200, 250], [40, 200, 200], [90, 160, 60], [200, 120, 120]], float)
def torus(R=.159, r=.0165, a0=-60, a1=60, n=80, m=20):
    a = np.radians(np.linspace(a0, a1, n)); b = np.linspace(0, 2 * np.pi, m, endpoint=False); A, B_ = np.meshgrid(a, b, indexing="ij"); P = np.stack([(R + r * np.cos(B_)) * np.sin(A), (R + r * np.cos(B_)) * np.cos(A), r * np.sin(B_)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); k = lambda i, j: i * m + j % m; F = np.concatenate([np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1)], -1).reshape(-1, 3), np.stack([k(i, j), k(i + 1, j + 1), k(i, j + 1)], -1).reshape(-1, 3)]); return P, F
