"""Joints of the new glove, taken from its seams and from the middle of its fingers. Hand frame of a right hand: x from the wrist to the knuckles, y to the thumb, z out of the back, metres, wrist at 0.
python tools/car/glove/skeleton.py     -> build/glove/skeleton.npz and a picture of the joints over the points"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
from paths import REPO
B = os.path.join(REPO, "build", "glove"); S = .3257; PX = 1861.0; WRIST = (1885 - 1215) / PX; MIDX = 692.0; MIDY = (617 - MIDX) / PX; LIFT = 0.0      # metres per unit; places are read off the picture the model was made from (2560 pixels wide)
def hand(v): return np.stack([(v[:, 2] - WRIST) * S, (v[:, 1] - MIDY) * S, (v[:, 0] - LIFT) * S], 1)
def px(x, y): return np.array([((1885 - y) / PX - WRIST) * S, ((x - MIDX) / PX - MIDY) * S])
# knuckle, middle joint, end joint, tip in the picture: index, middle, ring, little, thumb (its three joints are the root at the wrist, the knuckle and the one below the nail)
JOINTS = {"index": [(745, 700), (806, 435), (843, 280), (870, 110)], "middle": [(618, 690), (622, 395), (622, 215), (621, 28)], "ring": [(484, 712), (445, 450), (420, 275), (398, 106)], "little": [(372, 775), (285, 570), (238, 460), (190, 330)], "thumb": [(790, 1090), (935, 900), (1060, 745), (1213, 622)]}
NAMES = ["index", "middle", "ring", "little", "thumb"]
def anatomy(J):
    """the joints lie where bones turn, not where the cloth creases or in the middle of the cloth. J: joints in the middle of the fingers of the fitted glove -> joints, way out of the back for every finger (docs/gloves.md, "The hand under the glove").
    Knuckles: half of the first bone is inside the palm, behind the web (web at x = 108 mm, bone 45 .. 48 mm), so 3.5 mm nearer to the wrist. The middle of the bone's head lies nearer to the back: 2.5, 1.5, 1.0 mm above the middle.
    Thumb: bones of .251, .196 of the length of the hand (49, 37 mm); its saddle joint on the trapezium, 17 mm in front of the wrist on the thumb's side"""
    from fit import TURN
    J = J.copy(); r = np.radians(TURN); N = np.vstack([np.stack([np.zeros(4), -np.sin(r), np.cos(r)], 1), [0, 0, 1]])
    for f in range(4): d = J[f, 1] - J[f, 0]; J[f, 0] -= d / np.linalg.norm(d) * .0035; J[f, :3] += N[f] * np.array([[.0025], [.0015], [.0010]])
    d = J[4, 2] - J[4, 1]; J[4, 1] -= d / np.linalg.norm(d) * .0030; J[4, 0] = (.0170, .0265, -.0150); return J, N
if __name__ == "__main__":
    import cv2
    V = hand(np.load(os.path.join(B, "raw_a", "raw.npz"))["v"]); print("box mm", (V.min(0) * 1000).round(), (V.max(0) * 1000).round()); J = np.zeros((5, 4, 3)); rad = np.zeros((5, 4))
    for f, n in enumerate(NAMES):
        p = np.array([px(*q) for q in JOINTS[n]])
        for j in range(4):
            d = p[min(j + 1, 3)] - p[max(j - 1, 0)]; d /= np.linalg.norm(d); e = np.array([-d[1], d[0]]); c = p[j] - (d * .012 if j == 3 else 0); q = V[:, :2] - c; s, t = q @ d, q @ e; lim = .017 if not (j == 0 and f < 4) else .009; m = (np.abs(s) < .004) & (np.abs(t) < lim)
            if f == 4 and j < 2: m &= V[:, 2] < .012
            z = V[m, 2]; tt = t[m]; zc = (np.percentile(z, 2) + np.percentile(z, 98)) / 2; tc = (np.percentile(tt, 2) + np.percentile(tt, 98)) / 2 if j > 0 else 0; J[f, j] = np.r_[p[j] + e * tc, zc]; rad[f, j] = (np.percentile(z, 98) - np.percentile(z, 2)) / 2
            if f == 4 and j == 0: J[f, j, 2] = -.012
        print(n, (J[f] * 1000).round(1).tolist(), "lengths", (np.linalg.norm(np.diff(J[f], axis=0), axis=1) * 1000).round(1), "half thickness", (rad[f] * 1000).round(1))
    from fit import Fit
    F = Fit(V, J); raw = J; V = F(V); J, N = anatomy(F.J2)                               # to the sizes of a real hand in a thin glove
    q = V[(np.abs(V[:, 0] - .078) < .004) & (np.abs(V[:, 1]) < .006), 2]; w = V[np.abs(V[:, 0]) < .004]; print("palm under the rim z mm", (q.min() * 1000).round(1), "back", (q.max() * 1000).round(1), "wrist y, z", (w[:, 1:].min(0) * 1000).round(1), (w[:, 1:].max(0) * 1000).round(1))
    np.savez(os.path.join(B, "skeleton.npz"), J=J, N=N, rad=rad, raw=raw); im = np.full((1100, 1800, 3), 30, np.uint8)
    for k, (a, b, ox, oy) in enumerate(((1, 0, 500, 800), (2, 0, 1300, 800))):
        q = (np.stack([ox + V[::3, a] * 3000 * (1 if k == 0 else 1), oy - V[::3, b] * 3000], 1)).astype(int); ok = (q[:, 0] > 0) & (q[:, 0] < 1800) & (q[:, 1] > 0) & (q[:, 1] < 1100); im[q[ok, 1], q[ok, 0]] = 130
        for f in range(5): pts = [(int(ox + J[f, j, a] * 3000), int(oy - J[f, j, b] * 3000)) for j in range(4)]; [cv2.line(im, pts[j], pts[j + 1], (0, 200, 255), 2) for j in range(3)]; [cv2.circle(im, p_, 7, (0, 0, 255), 2) for p_ in pts]
    cv2.imwrite(os.path.join(B, "skeleton.jpg"), im)
