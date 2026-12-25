"""The five finger glove as numbers: points in the hand frame of a right hand (skeleton.py), 17 bones (0 cuff, 1 hand, then index, middle, ring, little, thumb with three joints each), weights,
the pose from finger angles, and what it may touch: rim, covers of the spokes, blades of the paddles, handbrake lever. The game does the same sums (game/car/visual/glove_rig.gd, glove.gdshader).
Angles in radians, per finger: spread (about the axis out of the back), then the three hinges; the thumb: spread, twist about itself, then root, knuckle, end joint."""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
from paths import REPO
B = os.path.join(REPO, "build", "glove"); RIM, TUBE, STAND, CX = .159, .0165, .031, -.37; ROLL = math.radians(50)       # how far the nail of the thumb looks away from the fingers in the open glove (measured on its cross sections, fit.py NAIL)
nrm = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
def qaxis(a, t): return np.r_[a * math.sin(t / 2), math.cos(t / 2)]
def qmul(a, b): ax, ay, az, aw = a; bx, by, bz, bw = b; return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])
def qrot(q, v): u = q[:3]; return v + 2 * np.cross(u, np.cross(u, v) + q[3] * v)
def qmat(m):
    from scipy.spatial.transform import Rotation as R; return R.from_matrix(m).as_quat()
def dual(q, t): return .5 * qmul(np.r_[t, 0.0], q)
import numba as nb
@nb.njit(cache=True, fastmath=True)
def _mul(a, b): return np.array([a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]])
@nb.njit(cache=True, fastmath=True)
def _rot(q, v):
    x, y, z_ = q[1] * v[2] - q[2] * v[1] + q[3] * v[0], q[2] * v[0] - q[0] * v[2] + q[3] * v[1], q[0] * v[1] - q[1] * v[0] + q[3] * v[2]; return np.array([v[0] + 2 * (q[1] * z_ - q[2] * y), v[1] + 2 * (q[2] * x - q[0] * z_), v[2] + 2 * (q[0] * y - q[1] * x)])
@nb.njit(cache=True, fastmath=True)
def _ax(a, t): s = math.sin(t / 2); return np.array([a[0] * s, a[1] * s, a[2] * s, math.cos(t / 2)])
@nb.njit(cache=True, fastmath=True)
def _pose(J, H, up, d, q, only, R, T):
    R[:] = 0; R[:, 3] = 1; T[:] = 0
    for f in range(5):
        if only >= 0 and f != only: continue
        r = np.array([0., 0., 0., 1.]); t = np.zeros(3)
        for j in range(3):
            l = _ax(H[f, j], q[f, 2 + j])
            if j == 0: l = _mul(_ax(up[f], q[f, 0]), _mul(l, _ax(d[f, 0], q[f, 1])))
            r2 = _mul(r, l); t = _rot(r, J[f, j]) + t - _rot(r2, J[f, j]); r = r2; R[2 + 3 * f + j] = r; T[2 + 3 * f + j] = t
@nb.njit(cache=True, fastmath=True)
def _skin(P, I, V, R, T, X):
    D = np.zeros((17, 4))
    for b in range(17): D[b] = _mul(np.array([T[b, 0], T[b, 1], T[b, 2], 0.]), R[b]) * .5
    for i in range(len(P)):
        q0 = q1 = q2 = q3 = d0 = d1 = d2 = d3 = 0.; m = R[I[i, 0]]
        for k in range(4):
            w = V[i, k]
            if w <= 0: continue
            b = I[i, k]; r = R[b]
            if r[0] * m[0] + r[1] * m[1] + r[2] * m[2] + r[3] * m[3] < 0: w = -w
            q0 += w * r[0]; q1 += w * r[1]; q2 += w * r[2]; q3 += w * r[3]; e = D[b]; d0 += w * e[0]; d1 += w * e[1]; d2 += w * e[2]; d3 += w * e[3]
        l = 1 / math.sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3); q0 *= l; q1 *= l; q2 *= l; q3 *= l; d0 *= l; d1 *= l; d2 *= l; d3 *= l; vx, vy, vz = P[i, 0], P[i, 1], P[i, 2]
        x = q1 * vz - q2 * vy + q3 * vx; y = q2 * vx - q0 * vz + q3 * vy; z_ = q0 * vy - q1 * vx + q3 * vz; X[i, 0] = vx + 2 * (q1 * z_ - q2 * y) + 2 * (q3 * d0 - d3 * q0 + q1 * d2 - q2 * d1); X[i, 1] = vy + 2 * (q2 * x - q0 * z_) + 2 * (q3 * d1 - d3 * q1 + q2 * d0 - q0 * d2); X[i, 2] = vz + 2 * (q0 * y - q1 * x) + 2 * (q3 * d2 - d3 * q2 + q0 * d1 - q1 * d0)
def pack(W): I = np.argsort(-W, 1)[:, :4]; return I.astype(np.int64), np.take_along_axis(W, I, 1).copy()
def fast(P, IV, R, T): X = np.empty_like(P); _skin(P, IV[0], IV[1], R, T, X); return X
class Glove:
    def __init__(s):
        k = np.load(os.path.join(B, "skeleton.npz")); s.J = k["J"]; s.d = nrm(np.diff(s.J, axis=1)); z = np.array([0, 0, 1.0]); s.N = k["N"]; s.hinge = np.zeros((5, 3, 3)); s.up = np.zeros((5, 3))
        for f in range(5):
            for j in range(3):
                n = s.N[f] if f < 4 else nrm(math.cos(ROLL) * (z - s.d[4, j] * s.d[4, j, 2]) + math.sin(ROLL) * nrm(np.array([-s.d[4, j, 1], s.d[4, j, 0], 0]))); a = np.cross(n, s.d[f, j]); s.hinge[f, j] = nrm(a)
            s.up[f] = s.N[f] if f < 4 else nrm(np.cross(s.d[4, 0], s.hinge[4, 0]))
    def pose(s, q, cuff=None):
        """q[5][5]: angles (spread, twist, three hinges) -> 17 rotations (quaternions) and shifts in the hand frame; cuff: rotation of the cuff against the hand about the wrist"""
        R = [np.array([0, 0, 0, 1.0]) if cuff is None else cuff, np.array([0, 0, 0, 1.0])]; T = [np.zeros(3), np.zeros(3)]
        for f in range(5):
            r = R[1]; t = T[1]
            for j in range(3):
                l = qaxis(s.hinge[f, j], q[f, 2 + j])
                if j == 0: l = qmul(qaxis(s.up[f], q[f, 0]), qmul(l, qaxis(s.d[f, 0], q[f, 1])))
                p = s.J[f, j]; r2 = qmul(r, l); t = qrot(r, p) + t - qrot(r2, p); r = r2; R.append(r); T.append(t)
        return np.array(R), np.array(T)
    def quick(s, q, only=-1, cuff=None):
        R, T = np.empty((17, 4)), np.empty((17, 3)); _pose(s.J, s.hinge, s.up, s.d, np.asarray(q, float), only, R, T)
        if cuff is not None: R[0] = cuff
        return R, T
    def joints(s, q): R, T = s.pose(q); return np.array([[qrot(R[2 + 3 * f + min(j, 2)], s.J[f, j]) + T[2 + 3 * f + min(j, 2)] for j in range(4)] for f in range(5)])
def skin(P, W, R, T, N=None):
    """dual quaternion skinning, all points with all bones"""
    b = W.argmax(1); sg = np.sign(R @ R.T); sg[sg == 0] = 1; w = W * sg[b]; q = w @ R; D = np.array([dual(a, t) for a, t in zip(R, T)]); d = w @ D; l = np.linalg.norm(q, axis=1, keepdims=True); q /= l; d /= l; u, qw = q[:, :3], q[:, 3:]; rot = lambda v: v + 2 * np.cross(u, np.cross(u, v) + qw * v); t = 2 * (qw * d[:, :3] - d[:, 3:] * u + np.cross(u, d[:, :3])); X = rot(P) + t; return X if N is None else (X, rot(N))
def weights(P, F, g):
    """who moves which point: along every finger one hinge after the other, half as wide as the finger is thick; between neighbours the nearer one, soft only below the webs"""
    n = len(P); W = np.zeros((n, 17)); J, d = g.J, g.d; x, y = P[:, 0], P[:, 1]; hand = smooth((x + .062) / .062); W[:, 0] = 1 - hand; W[:, 1] = hand; D = np.zeros((n, 4)); A = np.zeros((n, 4))
    for f in range(4):
        e = nrm(np.r_[(J[f, 3] - J[f, 0])[:2], 0]); r = P - J[f, 0]; s = r @ e; L = np.array([J[f, k] @ e - J[f, 0] @ e for k in range(4)]); c = np.stack([np.interp(s, L, J[f][:, k]) for k in range(3)], 1); lo = s < 0; c[lo] = J[f, 0] + s[lo, None] * e; q = P - c; D[:, f] = np.abs(q[:, 1] * e[0] - q[:, 0] * e[1]); A[:, f] = s
    share = np.exp(-(D - D.min(1, keepdims=True)) / .0022); share /= share.sum(1, keepdims=True); share *= smooth((.031 - D) / .009)
    for f in range(4):
        L = [0, *np.cumsum(np.linalg.norm(np.diff(J[f], axis=0), axis=1))]; h = (.013, .0095, .0085); side = np.clip(P[:, 2] - J[f, 0, 2], -.02, .02); m = [smooth((A[:, f] - L[j] + (.004 if j == 0 else 0) + h[j]) / (2 * h[j])) for j in range(3)]; k = share[:, f] * W[:, 1] * m[0]
        W[:, 2 + 3 * f] += k * (1 - m[1]); W[:, 3 + 3 * f] += k * m[1] * (1 - m[2]); W[:, 4 + 3 * f] += k * m[1] * m[2]; W[:, 1] -= 0
    fin = W[:, 2:14].sum(1); base = hand - fin; e = d[4]; r = P - J[4, 0]; s = r @ e[0]; dist = np.linalg.norm(r - np.clip(s, 0, .2)[:, None] * e[0], axis=1); L1 = np.linalg.norm(J[4, 1] - J[4, 0]); r1 = P - J[4, 1]; s1 = r1 @ nrm(J[4, 3] - J[4, 1]); u = nrm(np.array([-1.0, 1.25, 0])); out = (P - (J[4, 1] + J[1, 0]) / 2) @ u              # thumb: its ball moves with it, less and less towards the middle of the palm
    line = nrm(J[4, 3, :2] - J[4, 1, :2]); past = (P[:, :2] - J[4, 1, :2]) @ line; off = np.abs((P[:, 0] - J[4, 1, 0]) * line[1] - (P[:, 1] - J[4, 1, 1]) * line[0]); is_th = (past > -.004) & (off < .024) & (P[:, 1] > J[0, 0, 1] + .012)
    ball = smooth((s + .010) / .030) * smooth((.036 - dist) / .022) * smooth((y - .002) / .026); k = np.where(is_th, np.maximum(ball, smooth((past + .012) / .016)), ball); k = np.minimum(k, 1) * hand; k = np.where(fin > .5, 0, k); th = k
    m1 = smooth((s1 + .010) / .020); m2 = smooth((s1 - np.linalg.norm(J[4, 2] - J[4, 1]) + .009) / .018); W[:, 2:14] *= (1 - th)[:, None]; W[:, 14] = th * (1 - m1); W[:, 15] = th * m1 * (1 - m2); W[:, 16] = th * m1 * m2; W[:, 1] = np.maximum(hand - W[:, 2:].sum(1), 0); W /= W.sum(1, keepdims=True)
    from scipy.sparse import coo_matrix
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); M = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); M.data[:] = 1; deg = np.maximum(np.asarray(M.sum(1)), 1)
    for _ in range(6): W = .5 * W + .5 * (M @ W) / deg
    # the web between thumb and index finger belongs to both and to the hand: it hands over from one to the other on its whole breadth. With a border as sharp as at a joint it folded over itself when the thumb came to the finger, and stood like a wall when it went away
    web = smooth((.028 - np.linalg.norm((P - [.070, .045, -.010]) * [1, 1, .8], axis=1)) / .018)[:, None]
    for _ in range(40): W = W + .8 * web * ((M @ W) / deg - W)
    k = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, k, 0, 1); W[W < .004] = 0; return W / W.sum(1, keepdims=True)
def calm(P, F, J):
    """the rolls the sculpt has at the finger joints and round the wrist belong to thick cloth: thin knit lies tight there. Waves shorter than some triangles go (Taubin, nothing shrinks), most of all at the wrist"""
    from scipy.sparse import coo_matrix
    n = len(P); E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); M = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); M.data[:] = 1; deg = np.maximum(np.asarray(M.sum(1)), 1); hem = P[:, 0].min()
    k = .55 + .45 * smooth((.030 - P[:, 0]) / .030); k *= smooth((P[:, 0] - hem - .006) / .010); C = np.sort(E, 1); _, i, c = np.unique(C[:, 0] * n + C[:, 1], return_index=True, return_counts=True); k[C[i[c == 1]].ravel()] = 0; X = P.copy()          # the free border of the lining stays
    for i in range(18):
        for f in (.50, -.52): X = X + (f * k)[:, None] * ((M @ X) / deg - X)
    # the step over the back of the middle and the end joint (2.4 mm high on the index finger) is a fold of the sculpt's thick cloth: bent, it stood over the finger like the edge of a cap. Drawn tight between the bones, half a millimetre of knuckle left; the crease stays in the picture of the normals
    up = np.load(os.path.join(B, "skeleton.npz"))["N"]; whose = np.argmin([np.min([np.linalg.norm(X - J[f, j] - np.clip((X - J[f, j]) @ (J[f, j + 1] - J[f, j]) / ((J[f, j + 1] - J[f, j]) ** 2).sum(), 0, 1)[:, None] * (J[f, j + 1] - J[f, j]), axis=1) for j in range(3)], 0) for f in range(5)], 0)
    for f in range(4):
        for j, w in ((1, .0115), (2, .0095)):
            d = nrm(J[f, j + 1] - J[f, j - 1]); o = up[f] - d * (up[f] @ d); o = nrm(o); e = np.cross(d, o); q = X - J[f, j]; s = q @ d; y, z_ = q @ e, q @ o; r = np.hypot(y, z_); ph = np.arctan2(y, z_); fin = np.nonzero((whose == f) & (np.abs(s) < w + .006) & (r < .018) & (np.abs(ph) < 2.0))[0]; ends = []
            for lo, hi in ((-w - .005, -w + .0005), (w - .0005, w + .005)): m = fin[(s[fin] > lo) & (s[fin] < hi)]; K = np.exp(-.5 * ((ph[fin][:, None] - ph[m]) / .22) ** 2); ends.append([(K @ v[m]) / K.sum(1) for v in (r, s)])
            (r0, s0), (r1, s1) = ends; t = np.clip((s[fin] - s0) / (s1 - s0), 0, 1); want = r0 + (r1 - r0) * t + .0005 * np.exp(-(s[fin] / .005) ** 2); k = smooth((w - np.abs(s[fin])) / .0035) * smooth((1.9 - np.abs(ph[fin])) / .5); g_ = 1 + k * (want / r[fin] - 1); X[fin] += (e[None] * y[fin, None] + o[None] * z_[fin, None]) * (g_ - 1)[:, None]
    return X
# ---------------------------------------------------------------- what is there, in the frame of the wheel (x right, y up, z to the driver)
def tube(q): return np.hypot(np.hypot(q[..., 0], q[..., 1]) - RIM, q[..., 2]) - TUBE
BOXES = [((.1235, 0, -.0084), (.0255, .031, .0121)), ((-.1235, 0, -.0084), (.0255, .031, .0121)), ((0, -.1310, -.0083), (.021, .0190, .0117))]; ROUND = .003
def box(q, c, h, r=ROUND): d = np.abs(q - np.array(c)) - np.array(h) + r; return np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0) - r
def covers(q): return np.min([box(q, c, h) for c, h in BOXES], 0)
def turn(q, a):
    """points of the frame of the wheel at rest seen from the wheel turned clockwise by a (radians)"""
    c, s = math.cos(a), math.sin(a); return np.stack([c * q[..., 0] - s * q[..., 1], s * q[..., 0] + c * q[..., 1], q[..., 2]], -1)
HG = np.array([.0565, .007, -.055]); BLADE = ((.1112, .0919, -.0548), (.0325, .0120, .0034)); PULL = math.radians(14)
def blade(q, t, right=True):
    """distance to the outer part of a paddle pulled by t"""
    p = q if right else q * [-1, 1, 1]; p = p - HG; a = PULL * t; c, s = math.cos(a), math.sin(a); p = np.stack([c * p[..., 0] + s * p[..., 2], p[..., 1], -s * p[..., 0] + c * p[..., 2]], -1) + HG; return box(p, *BLADE, r=.0015)
def load():
    z = np.load(os.path.join(B, "points.npz")); return z
if __name__ == "__main__":
    from skeleton import hand
    from fit import fit
    z = np.load(os.path.join(B, "low.npz")); P = fit()(hand(z["v"])); F = z["tri"][:, ::-1]; g = Glove(); Q = calm(P, F, g.J); print("calmed by mm", np.percentile(np.linalg.norm(Q - P, axis=1) * 1000, [50, 95, 100]).round(2)); P = Q; W = weights(P, F, g); np.savez(os.path.join(B, "points.npz"), P=P, F=F, W=W); print("points", len(P), "bones per point", np.bincount((W > 0).sum(1))); lab = W.argmax(1); print("points of every bone", np.bincount(lab, minlength=17))
