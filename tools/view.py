"""python tools/view.py model.glb [out.jpg]     the model from eight sides with its size in mm: look at it before you hand it over"""
import os, sys
import numpy as np, cv2, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "photofit")); from raster import paint
def shade(X, tri):
    n = np.cross(X[tri[:, 1]] - X[tri[:, 0]], X[tri[:, 2]] - X[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; n *= np.where(n[:, 2:] > 0, -1, 1); l = np.array([-.45, -.65, -.61]); return (np.clip(.28 + .75 * np.clip(n @ l, 0, 1), 0, 1)[:, None] * [205, 210, 215]).astype(np.uint8)
def sheet(path, out):
    m = trimesh.load(path, force="mesh", process=False); V = m.vertices - m.bounds.mean(0); S = 480; k = S * .82 / np.linalg.norm(np.ptp(V, axis=0)); rows = []
    for name, yaw, pitch in [("front", 0, 0), ("right", 90, 0), ("back", 180, 0), ("left", 270, 0), ("3/4", 40, 20), ("3/4 back", 220, 20), ("top", 0, 89), ("bottom", 0, -89)]:
        a, b = np.radians([yaw, pitch]); R = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]) @ np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        X = V @ R.T * [1, -1, -1]; im = paint((S, S), X[:, :2] * k + S / 2, X[:, 2] + 100, m.faces, shade(X, m.faces)); im = im[0] if isinstance(im, tuple) else im
        im = np.ascontiguousarray(im.astype(np.uint8)); im = im if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2BGR); cv2.putText(im, name, (10, 26), 0, .7, (60, 200, 255), 2); rows.append(im)
    s = np.vstack([np.hstack(rows[:4]), np.hstack(rows[4:])]); cv2.putText(s, "%s  %s mm  %d triangles" % (os.path.basename(path), " x ".join("%.0f" % (1000 * x) for x in m.extents), len(m.faces)), (10, s.shape[0] - 14), 0, .8, (255, 255, 255), 2); cv2.imwrite(out, s, [1, 90]); print(out)
if __name__ == "__main__": sheet(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(sys.argv[1])[0] + "_view.jpg")
