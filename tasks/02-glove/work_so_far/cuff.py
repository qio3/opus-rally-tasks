"""The cuff of the glove as real ones have it (docs/gloves.md, "Wrist and cuff"): a knitted tube that lies on the wrist and over the cuff of the suit. The picture shows it on a bare arm, too slim for the sleeve
inside it and 117 mm long. Here: 69 x 51 mm at the wrist, 77 x 62 mm at the hem, 96 mm long. Points, normals and tangents of the hand frame go through one smooth map; nothing before the wrist moves.
python tools/car/glove/cuff.py     prints the widths before and after"""
import os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator as PI
from scipy.ndimage import gaussian_filter1d
X_ = np.arange(-.1170, .0101, .0025)
# place along the arm before -> after: the plain part behind the wrist grows a little shorter
ALONG = PI([-.1250, -.1172, -.0480, -.0200, .0060, .0200], [-.1035, -.0960, -.0455, -.0195, .0060, .0200])
# after: place, half width to the thumb, half height to the back, middle of both (mm): a wrist of 62 x 42 with the knitted cuff of the suit on it and the glove over both
# the hem is an elastic edge: it draws the tube in by 2 mm and lies on the sleeve, which comes out wider behind it (skin.gdshader). As wide as the tube it stood off on the side the arm bends away from, a sharp corner like a funnel
FORM = np.array([[-.0999, 36.2, 28.6, 0.4, -0.6], [-.0945, 36.9, 29.2, 0.4, -0.6], [-.0860, 38.1, 30.3, 0.5, -0.8], [-.0700, 37.8, 29.8, 0.8, -1.0], [-.0480, 36.0, 27.6, 1.2, -1.2], [-.0300, 34.8, 26.0, 1.4, -1.2], [-.0180, 34.4, 25.4, 1.4, -1.2]])
def hull(P):
    """half widths and middles of the open glove along the arm, smooth: the folds of the gathered wrist stay in the points"""
    o = []
    for x in X_: q = P[np.abs(P[:, 0] - x) < .005]; lo, hi = np.percentile(q[:, 1:], 1, axis=0), np.percentile(q[:, 1:], 99, axis=0); o.append(np.r_[(hi - lo) / 2, (hi + lo) / 2])
    return gaussian_filter1d(np.array(o), 2.0, axis=0, mode="nearest")
def bend(P):
    """functions of the place x: new place, scale and shift across"""
    H = hull(P); x2 = ALONG(X_); T = np.array([PI(FORM[:, 0], FORM[:, k] / 1000)(np.clip(x2, FORM[0, 0], FORM[-1, 0])) for k in (1, 2, 3, 4)]).T; k = np.clip((.004 - X_) / .020, 0, 1); k = (k * k * (3 - 2 * k))[:, None]; s = 1 + k * (T[:, :2] / H[:, :2] - 1); m = H[:, 2:] + k * (T[:, 2:] - H[:, 2:]); return PI(X_, s), PI(X_, m - H[:, 2:] * s)
def shape(P, *dirs):
    """points (hand frame, open glove) and, if given, pairs (normals or tangents, their points, kind)"""
    s, m = bend(P); lo, hi = X_[0], X_[-1]
    def move(p): x = np.clip(p[:, 0], lo, hi); q = p.copy(); on = p[:, 0] < hi; q[on, 1:] = (p[:, 1:] * s(x) + m(x))[on]; q[on, 0] = ALONG(np.maximum(p[on, 0], -.125)); return q
    out = [move(P)]
    for v, p, kind in dirs:
        x = np.clip(p[:, 0], lo, hi); on = p[:, 0] < hi; a = ALONG.derivative()(np.maximum(p[:, 0], -.125)); S = s(x); D = p[:, 1:] * s.derivative()(x) + m.derivative()(x); w = v.copy()
        if kind == "n": t = v[:, 1:] / S; w = np.c_[(v[:, 0] - (t * D).sum(1)) / a, t]       # normals go with the inverse of the map
        else: w = np.c_[v[:, 0] * a, v[:, 1:] * S + v[:, :1] * D]
        w = np.where(on[:, None], w, v); out.append(w / np.linalg.norm(w, axis=1, keepdims=True))
    return out[0] if len(out) == 1 else out
if __name__ == "__main__":
    HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
    from paths import REPO
    P = np.load(os.path.join(REPO, "build", "glove", "points.npz"))["P"]; Q = shape(P); print("points moved", int((np.linalg.norm(Q - P, axis=1) > 1e-6).sum()), "of", len(P), "edge at", Q[:, 0].min().round(4))
    for n, A in (("before", P), ("after", Q)): print(n, " ".join("%d:%.0fx%.0f" % (x * 1000, *np.ptp(A[np.abs(A[:, 0] - x) < .004][:, 1:], axis=0) * 1000) for x in np.arange(-.125, .031, .01) if (np.abs(A[:, 0] - x) < .004).sum() > 5))
