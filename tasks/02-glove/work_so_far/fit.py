"""Real sizes: the model out of the picture is slimmer in the fingers, longer in them and higher in the hand than a man's hand in a thin glove. One smooth map of the open hand puts that right: every finger has
its length, breadth and height at four places, the hand its breadth and height; points, normals and tangents go through it, joints too.
Bare hand: Hsiao and others 2015 (855 men, hand opened: length 197.6, palm 96.0, thumb 24.4, fingers 22.7 22.4 21.7 19.8 mm broad and 75.8 83.8 79.6 65.2 long); height of the fingers 0.86 of the breadth at the
middle joint, 0.74 at the end joint, thickness of the hand 29 mm. The glove adds 1.3 mm of cloth and seam on every side, 1.1 on back and palm.
python tools/car/glove/fit.py     prints the sizes before and after"""
import os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator as PI
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
from paths import REPO
B = os.path.join(REPO, "build", "glove"); nrm = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
BROAD = np.array([22.7, 22.4, 21.7, 19.8, 24.4]); TOP = np.array([[.93, .90], [1.0, .86], [.88, .74], [.81, .66]]); CLOTH = np.array([2.6, 2.2])          # middle of the first bone, middle joint, end joint, half way to the tip: breadth, height
NAIL = np.array([-.54, .54, .64])           # way the nail of the thumb looks in the open hand: up and away from the fingers by 50 degrees. The sculpt's own thumb is thinnest there (135 .. 150 degrees from the side of the fingers); the first fit had it thin across the nail
LONG = np.array([.90, .89, .89, .92, .95]); PALM, LOW, HIGH = .0980, -.0143, .0320                  # lengths against the picture; breadth over the knuckles; where the palm touches the rim, thickness over the knuckles
# the arch of the palm: a closing hand bends at the roots of its outer metacarpals, little finger most (0 at the middle finger, some 5 .. 10 degrees ring, 15 .. 30 little finger at the end of their way), and rolls with it, so that bent fingers run
# together towards the root of the thumb. The picture shows a hand pressed flat; half of the way is put into the glove for good: index, middle, ring, little finger, degrees
ARCH, TURN = np.array([2.0, 0.0, 3.0, 7.0]), np.array([-2.0, 0.0, 4.0, 10.0]); ROOTS, HEADS, FOOT = np.array([10, 1, -9, -17]) / 1000, np.array([22.3, .2, -23.2, -42.7]) / 1000, .020          # y of the metacarpals at both ends, where their joints lie
def arch(P, g):
    """P: points of the open hand, g[n, 5]: how much each finger owns them, the rest belongs to the hand"""
    def move(b, r, y): b, r = np.radians(b), np.radians(r); d = P[:, 0] - FOOT; x = .5 * (d + np.sqrt(d * d + .008 ** 2)); k = r * smooth((P[:, 0] - .010) / .050); q = P[:, 1] - y; return np.stack([P[:, 0] - (1 - np.cos(b)) * x, y + np.cos(k) * q - np.sin(k) * P[:, 2], np.sin(k) * q + np.cos(k) * P[:, 2] - np.sin(b) * x], 1) - P
    t = np.clip((P[:, 0] - FOOT) / .068, 0, 1)[:, None]; Y = ROOTS + (HEADS - ROOTS) * t; k = np.zeros(len(P))          # place between the metacarpals, 0 index .. 3 little finger
    for f in range(3): k = np.where(P[:, 1] < Y[:, f], f + np.clip((Y[:, f] - P[:, 1]) / (Y[:, f] - Y[:, f + 1]), 0, 1), k)
    o = move(PI(range(4), ARCH)(k), PI(range(4), TURN)(k), P[:, 1]) * (1 - g.sum(1, keepdims=True))
    for f in range(4): o += move(ARCH[f], TURN[f], HEADS[f]) * g[:, f:f + 1]
    return P + o
class Fit:
    def __init__(s, V, J):
        """V: points of the open hand as the picture has them, J: joints in it (skeleton.py)"""
        s.J = J; s.e = nrm(np.array([J[f, 3] - J[f, 0 if f < 4 else 1] for f in range(5)])); s.n = np.array([nrm(z - e * (z @ e)) for e, z in zip(s.e, [np.array([0, 0, 1.0])] * 4 + [NAIL])]); s.u = np.cross(s.n, s.e); s.o = np.array([J[f, 0 if f < 4 else 1] for f in range(5)])
        s.L = [np.array([(J[f, k] - s.o[f]) @ s.e[f] for k in (range(4) if f < 4 else range(1, 4))]) for f in range(5)]; s.b, s.h = [], []; own = s.near(V)[0]; s.raw = np.zeros((5, 4, 2)); s.want = np.zeros((5, 4, 2))
        for f in range(5):
            L = s.L[f]; at = [(L[0] + L[1]) * .55, L[1], L[2], L[2] + .55 * (L[3] - L[2])] if f < 4 else [L[0] + .40 * (L[1] - L[0]), L[1] * .75 + .25 * L[0], L[1], L[1] + .55 * (L[2] - L[1])]; r = V - s.o[f]; m = own == f
            for k, a in enumerate(at): q = r[m & (np.abs(r @ s.e[f] - a) < .0035)]; s.raw[f, k] = np.ptp(np.percentile(np.c_[q @ s.u[f], q @ s.n[f]], [1.5, 98.5], axis=0), axis=0)
            s.want[f] = ((BROAD[f] * TOP if f < 4 else BROAD[f] * np.array([[1.10, 1.02], [1.02, .92], [1.0, .82], [.90, .68]])) + CLOTH) / 1000; k = s.want[f] / s.raw[f]; s.b.append(PI(at, k[:, 0], extrapolate=False)); s.h.append(PI(at, k[:, 1], extrapolate=False)); s.b[-1].ends = s.h[-1].ends = (at[0], at[-1])
        q = V[(np.abs(V[:, 0] - J[1, 0, 0] + .004) < .003) & (own != 4)]; q = q[(q[:, 1] < J[0, 0, 1] + .030)]; s.wide = np.ptp(np.percentile(q[:, 1], [.5, 99.5])); s.thick = np.ptp(np.percentile(q[:, 2], [1, 99])); p = V[(np.abs(V[:, 0] - .078) < .004) & (np.abs(V[:, 1]) < .006), 2]; s.low = p.min(); s.kz = HIGH / s.thick; s.ky = PALM / s.wide; s.J2 = s(J.reshape(-1, 3), np.repeat(np.arange(5), 4), joint=np.tile(np.arange(4), 5)).reshape(5, 4, 3)
    def near(s, P):
        """nearest finger, distances to all"""
        D = np.zeros((len(P), 5))
        for f in range(5): r = P - s.o[f]; a = np.clip(r @ s.e[f], 0, s.L[f][-1] - .006); c = np.stack([np.interp(a, s.L[f], (s.J[f] if f < 4 else s.J[f, 1:])[:, k]) for k in range(3)], 1); D[:, f] = np.linalg.norm((P - c) * [1, 1, .6 if f < 4 else 1], axis=1)
        return D.argmin(1), D
    def hand(s, P):
        k = 1 + (s.ky - 1) * smooth((P[:, 0] - .005) / .065); return np.stack([P[:, 0], P[:, 1] * k, LOW + (P[:, 2] - s.low) * s.kz], 1)
    def finger(s, f, P):
        J = s.J[f] if f < 4 else s.J[f, 1:]; r = P - s.o[f]; a = r @ s.e[f]; c = np.stack([np.interp(a, s.L[f], J[:, k]) for k in range(3)], 1); lo, hi = a < 0, a > s.L[f][-1]; c[lo] = J[0] + a[lo, None] * s.e[f]; c[hi] = J[-1] + (a[hi] - s.L[f][-1])[:, None] * s.e[f]
        q = P - c; b = s.b[f](np.clip(a, *s.b[f].ends)); h = s.h[f](np.clip(a, *s.h[f].ends)); return s.hand(s.o[f][None])[0] + LONG[f] * (c - s.o[f]) + (q @ s.u[f] * b)[:, None] * s.u[f] + (q @ s.n[f] * h)[:, None] * s.n[f] + (q @ s.e[f])[:, None] * LONG[f] * s.e[f]
    def __call__(s, P, f=None, joint=None):
        """f: whose points they are, if known"""
        H = s.hand(P); own, D = s.near(P); w = np.exp(-(D - D.min(1, keepdims=True)) / .0015); w /= w.sum(1, keepdims=True)
        if f is not None: w = np.eye(5)[f]
        o = np.zeros_like(P); t = np.zeros(len(P)); G_ = np.zeros((len(P), 5))
        for k in range(5):
            a = (P - s.o[k]) @ s.e[k]; g = w[:, k] * smooth((a - (.002 if k < 4 else -.012)) / (.022 if k < 4 else .024)) * (1 if f is not None else smooth((.030 - D[:, k]) / .008))
            if joint is not None: g = g * 0 + w[:, k] * ((joint > (0 if k < 4 else 1)) * 1.0)
            m = g > 0
            if m.any(): o[m] += g[m, None] * s.finger(k, P[m]); t += g; G_[:, k] = g
        return arch(o + H * (1 - t)[:, None], G_)
    def turn(s, v, p, kind, h=2e-4):
        """directions at points p of the open hand: tangents go with the map, normals with its inverse"""
        A = np.stack([(s(p + h * e) - s(p - h * e)) / (2 * h) for e in np.eye(3)], 2); w = np.einsum("nij,nj->ni", A, v) if kind == "t" else np.linalg.solve(A.transpose(0, 2, 1), v[..., None])[..., 0]; return nrm(w)
def fit():
    from skeleton import hand
    k = np.load(os.path.join(B, "skeleton.npz")); return Fit(hand(np.load(os.path.join(B, "raw_a", "raw.npz"))["v"]), k["raw"])
if __name__ == "__main__":
    F = fit(); np.set_printoptions(precision=1, suppress=True)
    for f, n in enumerate(["index", "middle", "ring", "little", "thumb"]): print("%-7s in the picture" % n, " ".join("%.1f x %.1f" % tuple(a * 1000) for a in F.raw[f]), " now", " ".join("%.1f x %.1f" % tuple(a * 1000) for a in F.want[f]))
    print("hand over the knuckles in the picture %.0f x %.0f, now %.0f x %.0f" % (F.wide * 1000, F.thick * 1000, PALM * 1000, HIGH * 1000))
