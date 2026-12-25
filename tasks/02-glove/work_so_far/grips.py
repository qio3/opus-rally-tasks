"""The hand closed round the rim, for every place on it and every turn of the wheel under it, round the lever, and the index finger at the paddles.
python tools/car/glove/grips.py palm fists spokes lever blades     -> build/glove/*.npz
The frame is the anatomy of a hand (docs/gloves.md, "The hand under the glove"): four fingers solved together, each bent as its neighbours are and lying beside them, end joint coupled to the middle joint, the thumb with
its saddle joint. The points of the glove against rim, covers, blades and lever only decide inside that frame."""
import os, sys, math, time
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import glove as G
from paths import REPO, FILM
B = G.B; U = np.arange(-85, 131, 5); rad, deg = np.radians, np.degrees
z = np.load(os.path.join(B, "points.npz")); P, F, W = z["P"], z["F"], z["W"]; g = G.Glove(); LAB = W.argmax(1); MM = 1000.0; IV = G.pack(W)
SEL = [np.nonzero(W[:, 2 + 3 * f:5 + 3 * f].sum(1) > .55)[0][::2] for f in range(5)]; PART = [LAB[k] - 2 - 3 * f for f, k in enumerate(SEL)]
R_ = np.array([[.0125, .0126, .0113, .0104], [.0125, .01245, .0110, .0102], [.0120, .0120, .0107, .0098], [.0112, .0108, .0096, .0088], [.0150, .0138, .0120, .0107]])       # half breadth of the gloved fingers at their joints (fit.py)
# ---------------------------------------------------------------- the anatomy, degrees
CUP = np.array([[54, 79], [62, 79], [59, 82], [52, 66]])                   # knuckle and middle joint of index .. little finger round a bar of 33 mm: between the measured hands round 10 mm (66 106, 76 105, 77 111, 64 93) and 60 mm (40 48, 46 48, 39 49, 35 33), X-ray pictures of ten men, 2019
END = .62                                                                  # end joint = this much of the middle joint: .58 round 10 mm, .80 round 60 mm there; 2/3 in models of the hand
MOST = np.array([[-20, 90], [0, 110], [0, 80]])                            # knuckle, middle joint, end joint
CLOSED = np.array([-8.0, 0.0, 3.5, 12.0])                                  # spread of the bent fingers against the open hand (there they lie apart by 12, 7, 14 degrees): side by side; a straight finger may be moved by 20 more, a bent one hardly
THUMB = dict(a=20.0, b=34.0, root=(5, 48, -5, 52), knuckle=(0, 50), end=(-10, 70))          # first metacarpal in the grip: angle to the metacarpals in the palm, out of the palm; ranges of the saddle joint in both; its knuckle and end joint
def pronation(a, b): return 50.0 + .65 * b + .35 * (31.0 - a)              # how far the nail looks away from the back of the hand: 50 in the open hand of the sculpt, 66 at rest (WebXR hand: a 36, b 28), 90 .. 100 in full opposition: the saddle joint turns the thumb as it swings, nobody can do it alone
class Frames:
    """hand frames of the game's arm (hand_rig.py) u degrees up the side of the rim; the frame of the wheel at rest"""
    def __init__(s):
        import json
        d = json.load(open(os.path.join(REPO, "assets", "car", "hands.json"))); s.arm = np.array(d["arm"]); s.seat = np.array(d["seat"]) / 1000; s.W = np.array(d["wheel"]).reshape(3, 3); s.C = np.array(d["wheel_c"]); s.palm = np.array(d["palm"]); s.clock = d["clock"]
    def at(s, u):
        """rotation and place of the hand frame in the frame of the wheel, for a hand that holds with some effort: there the movements turn it a little (hands.json moves: hold, pull)"""
        x = np.clip((u + 85) / 5, 0, len(s.arm) - 1.001); i = int(x); a = s.arm[i] * (1 - (x - i)) + s.arm[i + 1] * (x - i); k = s.seat[i] * (1 - (x - i)) + s.seat[i + 1] * (x - i); p = rad(s.clock - u); er = np.array([math.sin(p), math.cos(p), 0]); up = np.array([-math.cos(p), math.sin(p), 0]); z = np.array([0, 0, 1.0]); b, c = rad(a[0] + 1.4), rad(a[1] - .85); n = math.cos(b) * er + math.sin(b) * z; d = math.cos(c) * (math.sin(b) * er - math.cos(b) * z) + math.sin(c) * up; H = np.stack([d, np.cross(n, d), n], 1); return H, er * G.RIM + n * (G.STAND + k[1]) - H @ (s.palm - k[0] * np.array([math.cos(c), -math.sin(c), 0]))
FR = Frames(); nb = G.nb
# ---------------------------------------------------------------- what the hand may touch: S = [kind, ...] with the frame of the hand H, w
@nb.njit(cache=True, fastmath=True)
def _gap(X, H, w, S, D):
    """distance of points of the hand frame to: 0 rim; 1 rim, covers and paddles (S: turn of the wheel, pull right, left); 2 round bar (S: radius, a point on it, its direction); 3 rim and the covers as if they were everywhere (S: off, lift)"""
    kind = int(S[0]); a = S[1]; tr, tl = S[2], S[3]; cr, sr, cl, sl = math.cos(.2443461 * tr), math.sin(.2443461 * tr), math.cos(.2443461 * tl), math.sin(.2443461 * tl); c, s = math.cos(a), math.sin(a)
    for i in range(len(X)):
        x = H[0, 0] * X[i, 0] + H[0, 1] * X[i, 1] + H[0, 2] * X[i, 2] + w[0]; y = H[1, 0] * X[i, 0] + H[1, 1] * X[i, 1] + H[1, 2] * X[i, 2] + w[1]; z = H[2, 0] * X[i, 0] + H[2, 1] * X[i, 1] + H[2, 2] * X[i, 2] + w[2]
        if kind == 2:
            x -= S[2]; y -= S[3]; z -= S[4]; l = x * S[5] + y * S[6] + z * S[7]; D[i] = math.sqrt(max(x * x + y * y + z * z - l * l, 0.)) - S[1]; continue
        l = math.sqrt(x * x + y * y); r = l - .159; d = math.sqrt(r * r + z * z) - .0165
        if kind == 3:
            d -= S[1]
            if .09 < l < .165: d = min(d, z - S[2])
        if kind == 1:
            p, q = c * x - s * y, s * x + c * y
            for k in range(3):
                if k == 0: cx, cy, cz, hx, hy, hz = .1235, 0., -.0084, .0225, .028, .0091
                elif k == 1: cx, cy, cz, hx, hy, hz = -.1235, 0., -.0084, .0225, .028, .0091
                else: cx, cy, cz, hx, hy, hz = 0., -.1310, -.0083, .018, .016, .0087
                e, f, g_ = abs(p - cx) - hx, abs(q - cy) - hy, abs(z - cz) - hz; o = math.sqrt(max(e, 0.) ** 2 + max(f, 0.) ** 2 + max(g_, 0.) ** 2) + min(max(e, f, g_), 0.) - .003; d = min(d, o)
            for k in range(2):                                               # the outer parts of the two paddles, pulled by tr and tl
                u = (p if k == 0 else -p) - .0565; v = z + .055; C, S_ = (cr, sr) if k == 0 else (cl, sl); e, f, g_ = abs(C * u + S_ * v + .0565 - .1112) - .0310, abs(q - .0919) - .0105, abs(-S_ * u + C * v - .055 + .0548) - .0019; d = min(d, math.sqrt(max(e, 0.) ** 2 + max(f, 0.) ** 2 + max(g_, 0.) ** 2) + min(max(e, f, g_), 0.) - .0015)
        D[i] = d
class Scene:
    """gap of points of the hand frame to what is there; also what the solvers read"""
    def __init__(s, H, w, S): s.H, s.w, s.S = np.ascontiguousarray(H, float), np.ascontiguousarray(w, float), np.r_[np.asarray(S, float), np.zeros(8 - len(S))]
    def __call__(s, X): D = np.empty(len(X)); _gap(np.ascontiguousarray(X), s.H, s.w, s.S, D); return D
def scene(u, steer=None, pull=(0., 0.)):
    """rim, covers and paddles; steer: wheel turned on under the hand by that much (degrees), None = no spokes"""
    H, w = FR.at(u); return Scene(H, w, [0] if steer is None else [1, rad(steer - u), *pull])
def over_covers(u, off, lift): return Scene(*FR.at(u), [3, off, lift])     # nothing below the front of the covers (lift: height over the middle of the rim)
# ---------------------------------------------------------------- the solvers
LIM = rad(MOST.astype(float)); CLO = rad(CLOSED); REST = np.zeros((5, 5)); REST[:4, 0] = CLO; REST[:4, 2:4] = rad(CUP); REST[:4, 4] = END * REST[:4, 3]
_k = np.concatenate(SEL); HAND = (g.hinge.copy(), g.up.copy(), g.d[:, 0].copy(), g.J.copy(), P[_k].copy(), IV[0][_k].copy(), IV[1][_k].copy(), np.concatenate(PART).astype(np.int64), np.r_[0, np.cumsum([len(k) for k in SEL])].astype(np.int64), R_, LIM, CLO)          # handed on as K: compiled code that is kept must not know numbers of its own
@nb.njit(cache=True, fastmath=True)
def _bones(K, f, v, R, T):
    HI, UP, AL, JO = K[0], K[1], K[2], K[3]
    r = np.array([0., 0., 0., 1.]); t = np.zeros(3); R[:] = 0; R[:, 3] = 1; T[:] = 0
    for j in range(3):
        l = G._ax(HI[f, j], v[2 + j])
        if j == 0: l = G._mul(G._ax(UP[f], v[0]), G._mul(l, G._ax(AL[f], v[1])))
        r2 = G._mul(r, l); t = G._rot(r, JO[f, j]) + t - G._rot(r2, JO[f, j]); r = r2; R[2 + 3 * f + j] = r; T[2 + 3 * f + j] = t
@nb.njit(cache=True, fastmath=True)
def _touch(K, f, v, H, w, S, o, A):
    """finger f with the angles v: o = least gap of its three parts, sum of the squares of what is inside, deepest (mm); A = its axis: joints and the ball of the tip"""
    JO, _P, _I, _V, _A, _O = K[3], K[4], K[5], K[6], K[7], K[8]; R = np.empty((17, 4)); T = np.empty((17, 3)); _bones(K, f, v, R, T); a, b = _O[f], _O[f + 1]; X = np.empty((b - a, 3)); G._skin(_P[a:b], _I[a:b], _V[a:b], R, T, X); D = np.empty(b - a); _gap(X, H, w, S, D); o[:3] = 99; o[3] = 0; o[4] = 0
    for i in range(b - a):
        d = D[i] * 1000; k = _A[a + i]
        if 0 <= k < 3 and d < o[k]: o[k] = d
        if d < -.1: o[3] += (d + .1) ** 2; o[4] = min(o[4], d + .1)
    for j in range(4): k = 2 + 3 * f + min(j, 2); A[j] = G._rot(R[k], JO[f, j]) + T[k]
    A[3] = A[2] + (A[3] - A[2]) * .72
@nb.njit(cache=True, fastmath=True)
def _near(p, A, j0, j1):
    """nearest place on the axis A between joints j0 and j1: distance, place"""
    best = 1e9; at = 0.
    for j in range(j0, j1):
        d = A[j + 1] - A[j]; t = min(max(((p - A[j]) * d).sum() / (d * d).sum(), 0.), 1.); e = p - A[j] - d * t; l = math.sqrt((e * e).sum())
        if l < best: best = l; at = j + t
    return best, at
@nb.njit(cache=True, fastmath=True)
def _side(A, B, RA, RB, pull, r, k):
    """two neighbouring fingers lie side by side: never closer than the cloth gives (a tenth), nor apart if nothing is between them"""
    for j in range(1, 4):
        d, at = _near(A[j], B, 0, 3); i = min(int(at), 2); q = RB[i] + (RB[i + 1] - RB[i]) * (at - i); e = (d - .93 * (RA[j] + q)) * 1000; r[k] = 1.6 * e if e < 0 else pull * e; k += 1
        d, at = _near(B[j], A, 0, 3); i = min(int(at), 2); q = RA[i] + (RA[i + 1] - RA[i]) * (at - i); e = (d - .93 * (RB[j] + q)) * 1000; r[k] = 1.6 * e if e < 0 else 0.; k += 1
    return k
@nb.njit(cache=True, fastmath=True)
def _over(x, lo, hi): return min(x - lo, 0.) + max(x - hi, 0.)
NF = 4 * 13 + 3 * 8
@nb.njit(cache=True, fastmath=True)
def _cup(K, x, H, w, S, rest, M):
    """four fingers together: x = spread, knuckle, middle, end joint of each. M: weights [contact, rest, side by side, alike]"""
    R_, LIM, CLO = K[9], K[10], K[11]; r = np.zeros(NF); A = np.empty((4, 4, 3)); o = np.empty(5); v = np.zeros(5); k = 0
    for f in range(4):
        q = x[4 * f:4 * f + 4]; v[0] = q[0]; v[2] = q[1]; v[3] = q[2]; v[4] = q[3]; _touch(K, f, v, H, w, S, o, A[f])
        for j in range(3): r[k] = M[0] * (.5, .7, .8)[j] * min(max(o[j] - .1, -3.), 12.); k += 1
        r[k] = 2.0 * math.sqrt(o[3]); r[k + 1] = 3.0 * o[4]; k += 2; p = rest[f]
        r[k] = M[1] * 2.5 * (q[1] - p[2]); r[k + 1] = M[1] * 2.0 * (q[2] - p[3]); r[k + 2] = M[1] * 4.0 * (q[3] - p[4]); r[k + 3] = 9.0 * (q[3] - END * q[2]); r[k + 4] = M[1] * 14.0 * (q[0] - p[0]); k += 5
        r[k] = 40 * _over(q[1], LIM[0, 0], LIM[0, 1]) + 40 * _over(q[2], LIM[1, 0], LIM[1, 1]); r[k + 1] = 40 * _over(q[3], LIM[2, 0], LIM[2, 1]); free = .35 * max(1 - max(q[1], 0.) / 1.57, .12); r[k + 2] = 40 * _over(q[0] - CLO[f], -free, free); k += 3
    for f in range(3):
        a, b = x[4 * f:4 * f + 4], x[4 * f + 4:4 * f + 8]; r[k] = M[3] * 30 * _over(b[1] - a[1], -.14, .16); r[k + 1] = M[3] * 12 * _over(b[2] - a[2], -.24, .24); k = _side(A[f], A[f + 1], R_[f], R_[f + 1], M[2], r, k + 2)
    return r
@nb.njit(cache=True, fastmath=True)
def _jac(K, x, r0, H, w, S, rest, M):
    J = np.empty((len(r0), len(x))); y = x.copy()
    for i in range(len(x)): y[i] = x[i] + 1e-3; J[:, i] = (_cup(K, y, H, w, S, rest, M) - r0) / 1e-3; y[i] = x[i]
    return J
@nb.njit(cache=True, fastmath=True)
def _search(K, x, H, w, S, rest, M, n):
    """Levenberg and Marquardt"""
    r = _cup(K, x, H, w, S, rest, M); c = (r * r).sum(); lam = .02
    for it in range(n):
        J = _jac(K, x, r, H, w, S, rest, M); A = J.T @ J; b = J.T @ r; ok = False
        for t in range(6):
            Q = A.copy()
            for i in range(len(x)): Q[i, i] += lam * (A[i, i] + 1e-3)
            d = np.linalg.solve(Q, b); m = np.abs(d).max(); d = d * min(1., .35 / max(m, 1e-9)); y = x - d; q = _cup(K, y, H, w, S, rest, M); e = (q * q).sum()
            if e < c: ok = True; gain = c - e; x, r, c = y, q, e; lam = max(lam * .3, 1e-5); break
            lam *= 4
        if not ok or gain < 1e-4 * c + 1e-5: break
    return x, c
CUPPED = np.array([1.0, 1.0, .30, 1.0])                                    # weights of a hand that holds: contact, rest, side by side, alike
def cup(sc, start, rest=REST, M=CUPPED, n=40):
    """four fingers round what is there -> angles [4, 5], cost"""
    best = None; rest = np.ascontiguousarray(rest[:4], float)
    for q in start:
        x, c = _search(HAND, np.asarray(q)[:4][:, [0, 2, 3, 4]].reshape(-1).copy(), sc.H, sc.w, sc.S, rest, np.asarray(M, float), n)
        if best is None or c < best[1]: best = (x, c)
    v = np.zeros((4, 5)); v[:, [0, 2, 3, 4]] = best[0].reshape(4, 4); return v, best[1]
def gaps(sc, q):
    """least gap of the three parts of every finger, deepest place, mm"""
    o = np.empty((5, 5)); A = np.empty((4, 3)); [_touch(HAND, f, np.asarray(q[f], float), sc.H, sc.w, sc.S, o[f], A) for f in range(len(q))]; return o[:len(q), [0, 1, 2, 4]].copy()
def axis(f, v): A = np.empty((4, 3)); _touch(HAND, f, np.asarray(v, float), np.eye(3), np.zeros(3), np.zeros(8), np.empty(5), A); return A
def saddle(v):
    """first metacarpal of the thumb: angle to the metacarpals in the palm, out of the palm, turn of the nail away from the back of the hand (degrees)"""
    r = G.qmul(G.qaxis(g.up[4], v[0]), G.qmul(G.qaxis(g.hinge[4, 0], v[2]), G.qaxis(g.d[4, 0], v[1]))); d, n = G.qrot(r, g.d[4, 0]), G.qrot(r, g.up[4]); a, b = math.atan2(d[1], d[0]), math.asin(-d[2]); z = np.array([0, 0, 1.0]); z = G.nrm(z - d * d[2]); return deg(a), deg(b), deg(math.atan2(n @ np.cross(z, d), n @ z))
def at_saddle(a, b, knuckle, end, c=None):
    """angles of the thumb from the place of its first metacarpal"""
    c = pronation(a, b) if c is None else c; f = lambda x: np.array(saddle([x[0], x[1], x[2], 0, 0])) - [a, b, c]; r = least_squares(f, [0, 0, .1]).x; return np.array([*r, rad(knuckle), rad(end)])
def thumb(sc, start, near=(), rest=None, keep=1.0, want=(.0, .6, .9), side=0.0):
    """the thumb closes on what is there; near: axes and radii of the fingers. rest: its angles when nothing pushes; side: how much it wants to lie at the side of the index finger (near[0])"""
    p = np.array([*saddle(rest), deg(rest[3]), deg(rest[4])]); o = np.empty(5); A = np.empty((4, 3)); lo = THUMB["root"]
    def res(v):
        _touch(HAND, 4, v, sc.H, sc.w, sc.S, o, A); a, b, c = saddle(v); k, e = deg(v[3]), deg(v[4]); r = [want[j] * np.clip(o[j] - .1, -3, 14) for j in range(3)] + [2.2 * math.sqrt(o[3]), 3 * o[4]]
        r += [keep * .10 * (a - p[0]), keep * .10 * (b - p[1]), .25 * (c - pronation(a, b)), keep * .07 * (k - p[3]), keep * .06 * (e - p[4]), 1.0 * _over(a, lo[0], lo[1]), THUMB.get("hard", 1.0) * _over(b, lo[2], lo[3]), 1.0 * _over(k, *THUMB["knuckle"]), 1.0 * _over(e, *THUMB["end"])]
        for B_, rb in near:
            m = 0.
            for j in range(4): d, at = _near(A[j], B_, 0, 3); i = min(int(at), 2); m = min(m, (d - .93 * (R_[4, j] + rb[i])) * MM); d, at = _near(B_[j], A, 0, 3); i = min(int(at), 2); m = min(m, (d - .93 * (rb[j] + R_[4, i])) * MM)
            r.append(2.0 * m)
        for j in (2, 3) if side and near else (): d, at = _near(A[j], near[0][0], 0, 3); r.append(side * np.clip((d - R_[4, j] - near[0][1][min(int(at), 2)]) * MM, 0, 30))
        return np.array(r)
    best = None
    for s0 in start:
        r = least_squares(res, np.asarray(s0, float), diff_step=1e-3, max_nfev=40)
        if best is None or r.cost < best.cost: best = r
    return best.x, best.cost
def bent(f, v, k): R, T = g.quick(np.array([v if i == f else np.zeros(5) for i in range(5)]), f); return G.fast(P[k].copy(), (IV[0][k].copy(), IV[1][k].copy()), R, T)
HANDPTS = np.nonzero(LAB == 1)[0]
def palm():
    """what of palm and heel stands in the rim when the hand holds it: pressed flat there, in the open glove, for the places the rim can have in the hand"""
    X = P.copy(); m = W[:, 1] + W[:, 2:14:3].sum(1) > .75; m &= W[:, 14:].sum(1) < .25; bar = [scene(float(u)) for u in U]
    for it in range(12):
        D = np.zeros((len(P), 3))
        for s in bar:
            q = X @ s.H.T + s.w; d = G.tube(q); bad = m & (d < .0002) & (d > -.020) & (W[:, 0] < .3)
            if bad.any():
                a = np.hypot(q[bad, 0], q[bad, 1]); n = np.stack([q[bad, 0] / a * (a - G.RIM), q[bad, 1] / a * (a - G.RIM), q[bad, 2]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); mv = (n * (.0003 - d[bad])[:, None]) @ s.H; i = np.nonzero(bad)[0]; r = np.linalg.norm(mv, axis=1) > np.linalg.norm(D[i], axis=1); D[i[r]] = mv[r]
        if it == 0: print("palm: points in the rim", int((np.linalg.norm(D, axis=1) > 0).sum()), "deepest mm", (np.linalg.norm(D, axis=1).max() * 1000).round(2), "at", P[np.linalg.norm(D, axis=1).argmax()].round(3))
        X += D * .7
    from scipy.sparse import coo_matrix
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = len(P); M = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); M.data[:] = 1; dg = np.asarray(M.sum(1)); D = X - P
    for _ in range(4): D = np.where((np.linalg.norm(X - P, axis=1) > 1e-5)[:, None], .8 * D + .2 * (M @ D) / dg, (M @ D) / dg)
    print("pressed in by up to mm", (np.linalg.norm(D, axis=1).max() * 1000).round(2)); np.savez(os.path.join(B, "points.npz"), P=P + D, F=F, W=W)
KNOTS, FRONT = 13, 7                                                       # poses of the way, the one from which on the thumb is in front of the rim
def thumb_rest(u):
    """at the side of the wheel the thumb lies stretched along the inside of the rim, over the top it goes round it (docs/gloves.md, "Real hands on a wheel")"""
    x = high(u); return at_saddle(*(np.array([53, 27, 0, 8]) * (1 - x) + np.array([18, 48, 20, 34]) * x))
def high(u): x = np.clip((u - 35) / 40, 0, 1); return x * x * (3 - 2 * x)
def flat(u): x = np.clip((u - 5) / 35, 0, 1); return x * x * (3 - 2 * x)
def aside(u):
    """a thumb with a spoke under it: at the side of the wheel up along the rim on the front of the spoke. The further up the hand, the more it would stand off there: it lies at the side of the index finger, flat over the rim, as in a grip with the thumb on the
    side of the fingers. For that its metacarpal goes 14 degrees behind the plane of the palm (a thumb lifted off the table), its knuckle and end joint bend 20 each; with the end joint alone bent it was a hook"""
    x = flat(u); return np.array([52, 6, 0, 4]) * (1 - x) + np.array([20, -14, 28, 8]) * x
def loose(u): return np.array([34, 6, 8, 14]) * (1 - flat(u)) + np.array([25, -11, 14, 14]) * flat(u)      # a thumb that holds nothing, hand open; over the top still in front of the rim
OUT = np.array([[(52, 26, -2, 2), (58, 22, -4, -4), (60, 14, -5, -6), (58, 6, -5, -6), (52, 3, -3, -3), (45, 3, 2, 0)], [(56, 34, 9, 22), (66, 34, 6, 12), (66, 32, -5, -11), (66, 16, -7, -13), (63, 3, -6, -11), (50, -2, -2, -4)]], float)
def away(u, k):
    """and its way there, knots 1 .. 6: over the top it swings out as far as it can, stretches, passes the rim and comes back in front of it, at the side of the wheel it only rolls over the edge. A thumb cannot go through the rim (saddle joint: 53 .. 71 degrees to the side in 100 people)"""
    x = high(u); return OUT[0, k - 1] * (1 - x) + OUT[1, k - 1] * x
WIDE = dict(root=(5, 66, -15, 56), knuckle=(-8, 60), end=(-14, 75), hard=3.0)
def covers_at(u, x): return over_covers(u, .004 * max(x - .5, 0) * 2, -.014 + .0185 * min(x / .58, 1) + .003 * max(x - .6, 0) / .4)          # up to 0.58 the covers grow under it to the height of their front (3.7 mm over the middle of the rim)
def thumb_way(way, closed, u, near=(), beside=None):
    """how the thumb lets go: from where it lies to the side of the hand in small steps, each one just clear of what grows under it: a way that leads through nothing. way(share 0..1) -> scene;
    near: the fingers it must not touch there; beside: the way of the place next to it on the rim, followed where it costs no more than a little, so that the thumb does not change its mind from place to place"""
    o = [closed.copy()]; end = aside(u); tight = dict(THUMB, hard=1.0); THUMB.update(WIDE)
    for k in range(1, KNOTS):
        x = k / (KNOTS - 1); m = max(k - FRONT - 1, 0) / (KNOTS - 2 - FRONT); rest = at_saddle(*(away(u, k) if k < FRONT else end * (1 - m) + loose(u) * m)); r = [thumb(way(x), [s], near if k > 5 else (), rest, 1.6 if k < FRONT else 3.0, (0, 0, 0) if k < FRONT else (0, .3 * (1 - m), .5 * (1 - m)), .15 * flat(u) * (1 - m) if k >= FRONT else 0.) for s in ([rest, o[-1]] if beside is None else [beside[k], rest, o[-1]])]; best = min(v[1] for v in r); o.append(next(v[0] for v in r if v[1] <= best * 1.6 + .6))
    THUMB.update(tight); return np.array(o)
def near_of(q): return [(axis(f, q[f]), R_[f]) for f in range(4)]
def along_rim(Q, w=1.2): x = np.arange(len(Q)); K = np.exp(-.5 * ((x[:, None] - x) / w) ** 2); K /= K.sum(1, keepdims=True); S = np.tensordot(K, Q, 1); S[0], S[-1] = Q[0], Q[-1]; return S
def fists():
    Q = np.zeros((len(U), 5, 5)); i0 = list(U).index(0); order = list(range(i0, len(U))) + list(range(i0 - 1, -1, -1))
    for turn_ in range(3):                                                   # from place to place; then smoothed along the rim and closed again from there
        S = Q if turn_ == 0 else along_rim(Q)
        for i in order:
            sc = scene(float(U[i]))
            if turn_ == 0:
                last = None if i == i0 else Q[i - 1 if i > i0 else i + 1]; a = cup(sc, [REST]); b = a if last is None else cup(sc, [last]); Q[i, :4] = b[0] if b[1] < a[1] * 1.15 + 5 else a[0]; r = thumb_rest(U[i]); Q[i, 4] = thumb(sc, [r] if last is None else [r, last[4]], near_of(Q[i]), r, 2.5)[0]
            else: q = np.zeros((5, 5)); q[:4] = cup(sc, [S[i]], S[i], (1, 4, .3, 1))[0]; q[4] = thumb(sc, [S[i, 4]], near_of(q), S[i, 4], 3.0)[0]; S[i] = q
        Q = S.copy()
    S = along_rim(Q, .8); ways = np.zeros((len(U), KNOTS, 5))
    for i in order: u = float(U[i]); ways[i] = thumb_way(lambda x: covers_at(u, x), S[i, 4], u, near_of(S[i]), None if i == i0 else ways[i - 1 if i > i0 else i + 1])
    th = along_rim(ways); th[:, 0] = S[:, 4]; tight = dict(THUMB, hard=1.0); THUMB.update(WIDE)
    for i, u in enumerate(U):                                                # what smoothing pushed into the rim comes out again
        for k in range(1, KNOTS):
            sc = scene(float(u))
            for f in (0., .5):
                v = th[i, k] * (1 - f) + th[i, k - 1] * f
                if gaps(sc, [*np.zeros((4, 5)), v])[4, 3] < -.3: d = thumb(sc, [v], (), v, 4.0, (0, 0, 0))[0] - v; th[i, k] += d; th[i, k - 1] += d * f * (k > 1)
    THUMB.update(tight); left = np.array([[scene(float(u))(bent(4, (th[i, k] + th[i, min(k + 1, KNOTS - 1)]) / 2, SEL[4])).min() for k in range(KNOTS)] for i, u in enumerate(U)]) * 1000; print("thumb on its way off the rim: nearest mm", left.min(0).round(1)); print("  worst knot at each place", left.min(1).round(1)); np.savez(os.path.join(B, "fists.npz"), u=U, q=S, raw=Q, thumb=th); report(S, th)
def report(S, th):
    """the grips in numbers: is it a hand?"""
    old = np.get_printoptions(); np.set_printoptions(precision=0, suppress=True, linewidth=200); mc = G.nrm(g.J[0, 0] - np.array([FOOT_[0], FOOT_[1], 0])); print("  u | knuckles i m r l | middle joints | end joints | middle joints apart i-m m-r r-l, end joints | thumb: saddle (in the palm, out of it, turn), knuckle, end; first, last bone to the index metacarpal | gaps of the parts, deepest (mm)")
    for i in range(0, len(U), 4):
        q = S[i]; A = [axis(f, q[f]) for f in range(5)]; b = [math.degrees(math.acos(np.clip(G.nrm(A[4][k + 1] - A[4][k]) @ mc, -1, 1))) for k in (1, 2)]; d = [np.linalg.norm(A[f][j] - A[f + 1][j]) * 1000 for j in (1, 2) for f in range(3)]; o = gaps(scene(float(U[i])), q)
        print("%4d |" % U[i], deg(q[:4, 2]), deg(q[:4, 3]), deg(q[:4, 4]), "|", np.round(d), "|", np.round([*saddle(q[4]), deg(q[4, 3]), deg(q[4, 4])]), np.round(b), "|", " ".join("%.0f/%.0f/%.0f" % tuple(k) for k in o[:, :3]), "%.1f" % o[:, 3].min())
    np.set_printoptions(**old)
FOOT_ = (.020, .010)                                                       # root of the index metacarpal
US = U; GS = np.arange(-180, 180, 5)
def fist_at(u, Q): x = np.clip((u + 85) / 5, 0, len(U) - 1.001); i = int(x); return Q[i] * (1 - (x - i)) + Q[i + 1] * (x - i)
GIVE = (.35, 1.1, .30, .8)                                                 # weights of a hand under which a spoke runs through: it stays as closed as it can
def _spoke(u):
    """the four fingers against covers and paddles for every turn of the wheel under the hand, each turn starting from the last one, round and back; the thumb only lifts, 0 .. 1 of the way to where it is when it lets go"""
    z = np.load(os.path.join(B, "fists.npz")); q0 = fist_at(float(u), z["q"]); th = fist_at(float(u), z["thumb"]); n = len(GS); O = np.zeros((n, 5, 5)); cost = np.full(n, 1e9); was = np.zeros((n, 5)); now = np.zeros((n, 5)); last = None; S = [scene(float(u), float(s)) for s in GS]
    O[:, 4, 0] = _thumb(u)
    for i in range(n): was[i, :4] = gaps(S[i], q0[:4])[:, 3]; was[i, 4], now[i, 4] = (_one(4, along(th, k), S[i])[3] for k in (0, O[i, 4, 0]))
    for i in list(range(n)) * 2 + list(range(n - 1, -1, -1)):
        if was[i, :4].min() >= -.35: last = None; cost[i] = 0; now[i, :4] = was[i, :4]; O[i, :4] = 0; continue
        st = [q0[:4]] + ([last] if last is not None else [])
        if cost[i] > 1e8: st += [q0[:4] * k for k in ([1, 1, .55, .75, .6], [1, 1, 1.25, .35, .4], [1, 1, .4, 1.25, 1.1])]
        elif last is None: continue
        else: st = [last]
        v, c = cup(S[i], st, q0, GIVE, 25)
        if c < cost[i] * .98: O[i, :4] = v - q0[:4]; cost[i] = c; now[i, :4] = gaps(S[i], v)[:, 3]
        last = q0[:4] + O[i, :4]
    return u, O, was, now
def sharp(x):
    """a thumb lies on the rim or on the front of the spoke, never half way: the table is read so (DriverGlove.grip)"""
    t = np.clip(x / .06 - 4.5, 0, 1); return np.where(x < .6, .6 * t * t * (3 - 2 * t), x)
def along(W_, x):
    """place x (0..1) on a way of KNOTS poses"""
    y = min(max(x, 0), 1) * (KNOTS - 1.0001); i = int(y); return W_[i] * (1 - y + i) + W_[i + 1] * (y - i)
def _thumb(u):
    """how far the thumb has to go on its way for every turn of the wheel under the hand: the first place where it is clear of the covers, also a little to both sides"""
    w = fist_at(float(u), np.load(os.path.join(B, "fists.npz"))["thumb"]); X = [along(w, k) for k in np.linspace(0, 1, 11)]; r = []
    for s in GS: x = np.min([[_one(4, v, scene(float(u), s + e))[3] for v in X] for e in (-1.2, 0., 1.2)], 0); ok = np.nonzero(x > -.4)[0]; r.append((ok[0] if len(ok) else int(np.argmax(x))) / 10)
    return r
def thumbs():
    """the lift of the thumb alone, the fingers as they are"""
    z = np.load(os.path.join(B, "spokes.npz")); D = z["raw"].copy(); D[:, :, 4] = 0; D[:, :, 4, 0] = [_thumb(int(u)) for u in US]; finish(D, np.zeros((1, 1, 5)), np.zeros((1, 1, 5)))
def spokes():
    from multiprocessing import Pool
    new = [int(u) for u in US if u >= int(os.environ.get("FROM", -999))]; old = None if len(new) == len(US) else np.load(os.path.join(B, "spokes.npz"))["raw"]          # FROM=60: only the places from there up, the others as they are
    with Pool(4) as p: R = {u: r for u, *r in p.imap_unordered(_spoke, new)}
    for i, u in enumerate(US):
        if int(u) not in R: R[int(u)] = [old[i], np.zeros((len(GS), 5)), np.zeros((len(GS), 5))]
    finish(np.array([R[int(u)][0] for u in US]), np.array([R[int(u)][1] for u in US]), np.array([R[int(u)][2] for u in US]))
def tidy(S):
    """smoothing takes a finger back into the cover it had made room for: at every place of the table where one stands in something the hand is pushed out again on the side where it is, by 14 degrees a finger at most each time, so that none begins to jump"""
    z = np.load(os.path.join(B, "fists.npz")); Q = [fist_at(float(u), z["q"]) for u in US]
    for turn_ in range(2):
        for a, u in enumerate(US):
            for b, s in enumerate(GS):
                d = scene(float(u), float(s)); v0 = Q[a][:4] + S[a, b, :4]
                if gaps(d, v0)[:, 3].min() > -.8: continue
                dv = cup(d, [v0], v0, (.05, 3.0, .15, .5), 12)[0] - v0; S[a, b, :4] += dv * np.minimum(1, rad(14) / np.maximum(np.linalg.norm(dv, axis=1), 1e-6))[:, None]
        if turn_ == 0: S[:, :, :4] = (.8 * S + .1 * np.roll(S, 1, 1) + .1 * np.roll(S, -1, 1))[:, :, :4]
    return S
def finish(D, was, now):
    """smoothed along the rim and round the wheel, and what that leaves"""
    T = D[:, :, 4, 0].copy(); T = np.where(T > 0, np.maximum(T, .625), 0);  K = np.array([.05, .25, .40, .25, .05]); S = sum(k * np.roll(D, j - 2, 1) for j, k in enumerate(K)); E = np.pad(S, ((1, 1), (0, 0), (0, 0), (0, 0)), mode="edge"); S = .2 * E[:-2] + .6 * S + .2 * E[2:]; S[:, :, 4] = 0; S = tidy(S); S[:, :, 4, 0] = T; np.savez(os.path.join(B, "spokes.npz"), u=US, g=GS, d=S, raw=D); print("covers: deepest mm per finger before", was.min((0, 1)).round(1), "after", now.min((0, 1)).round(1), "share of places a finger gives way", (np.abs(D).max(-1) > .02).mean((0, 1)).round(2)); left = np.zeros((len(US), len(GS), 5))
    Q = np.load(os.path.join(B, "fists.npz"))
    for a in range(len(US)):                                                  # what smoothing and the places between leave
        for b in range(len(GS)):
            u = min(float(US[a]) + 2.5, 130); d = scene(u, float(GS[b]) + 2.5); a2, b2 = min(a + 1, len(US) - 1), (b + 1) % 72; e = (S[a, b] + S[a, b2] + S[a2, b] + S[a2, b2]) / 4; q = fist_at(u, Q["q"]); t = fist_at(u, Q["thumb"])
            for f in range(5): left[a, b, f] = d(bent(f, q[f] + e[f] if f < 4 else along(t, float(sharp(e[4, 0]))), SEL[f])).min() * MM
    np.savez(os.path.join(B, "left.npz"), left=left); h = np.abs(GS + 2.5) < 12; print("hand at its own spoke: deepest", left[:, h].min((0, 1)).round(1), "deeper than 2 mm", (left[:, h] < -2).mean((0, 1)).round(3))
    print("between the places of the table: deepest", left.min((0, 1)).round(1), "deeper than 3 mm, share", (left < -3).mean((0, 1)).round(3))
# ---------------------------------------------------------------- lever
TOP = np.array([.0180, .5900, .7470]); DOWN = np.array([.00722208, -.2022182, -.97931386]); DOWN /= np.linalg.norm(DOWN); R_LEVER = .0152; OFF_LEVER = .0
def straight_arm(H, w, e, codes):
    """the arm on its way to the lever and round it, turned in about the line from shoulder to wrist, so that the wrist is straight: line, a point on it, angle, new elbows. Less where the elbow would come to the ribs"""
    import json; sho = np.array(json.load(open(os.path.join(REPO, "assets", "car", "hands.json")))["shoulder"]); X, S, A, E = [], [], [], []
    for a, b, c in zip(w, e, codes):
        v = b - sho; s = b - v / np.linalg.norm(v) * .285; x = (a - s) / np.linalg.norm(a - s); t = rad({1000: 30, 1003: 30, 1004: 15, 1014: 20}.get(int(c), 36)); r = b - s; X.append(x); S.append(s); A.append(t); E.append(s + r * math.cos(t) + np.cross(x, r) * math.sin(t) + x * (x @ r) * (1 - math.cos(t)))
    return np.array(X), np.array(S), np.array(A), np.array(E)
def elbows():
    """only the elbows of the poses at the lever"""
    f = os.path.join(B, "lever.npz"); z = dict(np.load(f)); k = np.load(os.path.join(B, "frames.npz")); X, S, A, E = straight_arm(z["H"], k["lever_w"], k["lever_e"], z["codes"]); z.update(e=E, line=X, point=S, turn=A); np.savez(f, **z); bend = lambda e: np.degrees(np.arccos(np.clip([(h[:, 0] @ (a - b)) / np.linalg.norm(a - b) for h, a, b in zip(z["H"], k["lever_w"], e)], -1, 1))).round().astype(int).tolist(); print("angle between hand and forearm on the way to the lever, before", bend(k["lever_e"]), "now", bend(E))
def lever():
    k = np.load(os.path.join(B, "frames.npz")); H, w, codes = k["lever_H"], k["lever_w"].copy(), k["codes"]; i0 = int(np.nonzero(codes == 1200)[0][0]); H0 = H[i0]; hand = np.nonzero(W[:, 1] + W[:, 2:14:3].sum(1) > .8)[0]
    def gap(H_, w_, off=0.): return Scene(H_, w_, [2, R_LEVER + off, *TOP, *DOWN])
    d = gap(H0, w[i0])(P[hand]); print("palm at the lever: deepest mm", (d.min() * 1000).round(1)); out = max(0.0, -d.min() - .0015)
    for i, c in enumerate(codes):
        if c >= 1100: w[i] += H[i][:, 2] * out
    d = gap(H0, w[i0]); q = np.zeros((5, 5)); q[:4] = cup(d, [REST])[0]; r = at_saddle(16, 46, 40, 50); q[4] = thumb(d, [r], near_of(q), r)[0]; print("stands off by mm", round(out * 1000, 1), "\ngaps mm\n", gaps(d, q).round(1), "\nangles\n", deg(q).round(), "\nthumb", np.round(saddle(q[4]))); np.savez(os.path.join(B, "lever.npz"), thumb=thumb_way(lambda x: gap(H0, w[i0], .006 * x), q[4], 0.0), H=H, w=w, F=k["lever_F"], e=k["lever_e"], codes=codes, q=q); elbows(); return q
# ---------------------------------------------------------------- paddles
def apart(A, ra, B_, rb):
    """how deep two fingers lie in each other, mm (0 = beside each other)"""
    m = 0.
    for X, rx, Y, ry in ((A, ra, B_, rb), (B_, rb, A, ra)):
        for j in range(4): d, at = _near(X[j], Y, 0, 3); i = min(int(at), 2); m = min(m, (d - .93 * (rx[j] + ry[i] + (ry[i + 1] - ry[i]) * (at - i))) * MM)
    return m
def one(f, sc, start, near, rest):
    """finger f alone makes room for something, near the pose rest"""
    def res(x):
        v = np.array([x[0], 0, x[1], x[2], x[3]]); o = _one(f, v, sc); return np.array([.1 * np.clip(o[0], -3, 14), .3 * np.clip(o[1], -3, 14), .5 * np.clip(o[2], -3, 14), 5 * min(o[3], 0), 1.5 * apart(axis(f, v), R_[f], *near), 6 * (v[4] - END * v[3]), 12 * (v[0] - rest[0]), 3.0 * (v[2] - rest[2]), 3.0 * (v[3] - rest[3]), 40 * _over(v[2], *LIM[0]), 40 * _over(v[3], *LIM[1]), 40 * _over(v[4], *LIM[2])])
    r = [least_squares(res, np.asarray(s)[[0, 2, 3, 4]], diff_step=2e-3, max_nfev=25) for s in start]; best = min(q.cost for q in r); r = next(q for q in r if q.cost <= best * 1.5 + 1.0).x; return np.array([r[0], 0, r[1], r[2], r[3]])          # the first that is nearly as good as the best
def _one(f, v, sc): o = np.empty(5); _touch(HAND, f, v, sc.H, sc.w, sc.S, o, np.empty((4, 3))); return o[[0, 1, 2, 4]]
AU = np.arange(-80, 131, 10); GB = np.array([-12, 0, 12, 24, 100, 112, 124, 136]); PADS = np.nonzero((LAB == 4) & ((P - g.J[0, 2]) @ g.d[0, 2] > .010) & ((P - g.J[0, 2]) @ g.d[0, 2] < .028) & (P[:, 2] < g.J[0, 2, 2] - .006))[0]
def _blades(u, only=None, before=None):
    """before: poses of the neighbouring place on the rim for each turn, to go on from"""
    Q = np.load(os.path.join(B, "fists.npz"))["q"]; S_ = np.load(os.path.join(B, "spokes.npz")); q0 = fist_at(float(u), Q); H, w = FR.at(float(u)); k = SEL[0]; O = np.zeros((len(GB), 3, 5)); E = np.zeros((len(GB), 3, 2)); M = np.zeros((len(GB), 5)); KP = {n: (P[s].copy(), (IV[0][s].copy(), IV[1][s].copy())) for n, s in ((0, SEL[0]), ("pad", PADS))}
    def pts(v, n): R, T = g.quick(np.array([v] + [np.zeros(5)] * 4), 0); return G.fast(*KP[n], R, T)
    for i, gg in enumerate(GB):
        if only is not None and i != only: continue
        right = i < 4; a = rad(gg - u); sc = scene(float(u), float(gg)); last = None; near = near_of(q0)[1:2]
        for j, t in ((1, 0.0), (0, 0.0), (2, 1.0)):                          # on the blade first, then the way there, then pulled
            mir = np.array([1, 1, 1.0]) if right else np.array([-1, 1, 1.0]); c, s = math.cos(G.PULL * t), math.sin(G.PULL * t); T0 = np.array([.1300, .0915, -.0588]) - G.HG; tgt = (np.array([c * T0[0] - s * T0[2], T0[1], s * T0[0] + c * T0[2]]) + G.HG) * mir; mid = np.array([.1640, .0960, -.0560]) * mir
            def res(x):
                v = np.r_[x[0], x[1], x[2:]]; X = pts(v, 0); q = X @ H.T + w; qb = G.turn(q, a); d = np.minimum(sc(X), 9); b = G.blade(qb, t, right); pd = G.turn(pts(v, "pad") @ H.T + w, a); cp = pd.mean(0); deep = np.minimum(np.minimum(d, b) * MM, 0); e = [3 * np.sqrt((deep ** 2).sum()), 3 * deep.min()]
                if j == 0: e += list((cp - mid) * MM * [.30, .30, .35]) + [2 * min(b.min() * MM - 3.5, 0)]
                else: e += list((cp - tgt) * MM * [.30, .30, .12]) + [1.5 * np.clip(G.blade(pd, t, right).min() * MM, -3, 30), .6 * max((cp[2] - tgt[2]) * MM + 1.0, 0)]
                e += [1.5 * apart(axis(0, v), R_[0], *near[0])]
                if j != 1: e += list((v - O[i, 1]) * [3, 9, 2, 1.5, 2])               # it does not turn over on its way
                if before is not None: e += list((v - before[j]) * [3, 3, 2.5, 1.5, 1.5])                  # nor from place to place
                e += [4 * (v[4] - .62 * v[3]), 8 * v[1], 2.5 * (v[0] - rad(2)), .8 * (v[2] - .5), 50 * min(v[3] - .02, 0), 50 * min(v[4] + .1, 0), 50 * min(v[2] + .45, 0), 40 * max(v[3] - 1.9, 0), 40 * max(v[4] - 1.22, 0), 30 * max(abs(v[0]) - .38, 0), 30 * max(abs(v[1]) - .24, 0)]          # what a finger can do: end joint 70, to the side 22, about itself 14 degrees
                return np.array(e)
            st = ([last] if last is not None else []) + ([before[j]] if before is not None else []) if last is not None or before is not None else [np.array([0, 0, .1, .5, .3]), np.array([.1, 0, .5, .3, .2]), np.array([0, 0, -.2, .9, .5]), np.array([.15, .1, .7, .8, .5])]
            r = min((least_squares(res, x0, diff_step=2e-3, max_nfev=40) for x0 in st), key=lambda r: r.cost); O[i, j] = r.x; last = O[i, 1]
            X = pts(r.x, 0); q = X @ H.T + w; qb = G.turn(q, a); pd = G.turn(pts(r.x, "pad") @ H.T + w, a); E[i, j] = (np.linalg.norm(pd.mean(0) - mid) if j == 0 else G.blade(pd, t, right).min()) * MM, min(sc(X).min(), G.blade(qb, t, right).min()) * MM
    return u, O, E, M
def _chain(i):
    """one turn of the wheel under the hand for all places on the rim, from home outwards"""
    o = {}; home = None
    for k in range(i // 4 * 4, i): home = _blades(0, k, home)[1][k]            # from turn to turn at home first, so that neighbours in the table are neighbours in the hand
    for way in (range(0, 131, 10), range(-10, -81, -10)):
        for u in way:
            b = o[0][1][i] if u == -10 else home if u == 0 else o[u - way.step][1][i]; a = _blades(u, i, b); f = _blades(u, i) if b is not None else a
            o[u] = a if b is None or (abs(a[2][i, 1, 0]) + abs(a[2][i, 2, 0]) + 3 * max(-a[2][i, 1:, 1].min() - .5, 0)) <= (abs(f[2][i, 1, 0]) + abs(f[2][i, 2, 0]) + 3 * max(-f[2][i, 1:, 1].min() - .5, 0)) + 4.0 else f
    return i, o
def middles(D):
    """the middle finger makes room for the blade that comes to the rim, from place to place"""
    z = np.load(os.path.join(B, "spokes.npz")); Q = np.load(os.path.join(B, "fists.npz"))["q"]; M = np.zeros((len(AU), len(GB), 5)); i0 = list(AU).index(0)
    for g_, turn_ in enumerate(GB):
        for i in [*range(i0, len(AU)), *range(i0 - 1, -1, -1)]:
            u = float(AU[i]); m0 = fist_at(u, Q)[1] + z["d"][int(np.argmin(np.abs(z["u"] - u))), int(round((turn_ + 180) / 5)) % 72][1]; sc = scene(u, float(turn_), (1., 0.) if g_ < 4 else (0., 1.)); p = np.zeros(5) if i == i0 else M[i - 1 if i > i0 else i + 1, g_]
            if _one(1, m0, sc)[3] < -.4 or np.abs(p).max() > .05: M[i, g_] = one(1, sc, ([m0 + p] if i != i0 else []) + [m0, m0 * [1, 1, .6, .8, .7], m0 + [0, 0, .25, .3, .1], m0 * [1, 1, .4, 1.2, 1.1]], (axis(0, D[i, g_, 2]), R_[0]), m0) - m0
    S = .25 * np.concatenate([M[:1], M[:-1]]) + .5 * M + .25 * np.concatenate([M[1:], M[-1:]])
    for i, u in enumerate(AU):                                               # smoothed where that leads into nothing
        for g_, turn_ in enumerate(GB):
            m0 = fist_at(float(u), Q)[1] + z["d"][int(np.argmin(np.abs(z["u"] - u))), int(round((turn_ + 180) / 5)) % 72][1]; sc = scene(float(u), float(turn_), (1., 0.) if g_ < 4 else (0., 1.))
            if _one(1, m0 + S[i, g_], sc)[3] < _one(1, m0 + M[i, g_], sc)[3] - .5: S[i, g_] = M[i, g_]
    return S
def blades():
    from multiprocessing import Pool
    with Pool(4) as p: C = dict(p.imap_unordered(_chain, range(len(GB))))
    R = {int(u): [sum(C[i][int(u)][k] * (np.arange(len(GB)) == i).reshape((-1,) + (1,) * (C[i][int(u)][k].ndim - 1)) for i in range(len(GB))) for k in (1, 2, 3)] for u in AU}
    D = np.array([R[int(u)][0] for u in AU]); E = np.array([R[int(u)][1] for u in AU]); np.savez(os.path.join(B, "blades.npz"), u=AU, g=GB, q=D, e=E, middle=middles(D)); np.set_printoptions(linewidth=200, suppress=True)
    print("pad to the blade, mm (rows: hand up the rim, columns: turn under the hand)\n", np.c_[AU, E[:, :, 1, 0].round(1)], "\ndeepest in anything on the blade\n", np.c_[AU, E[:, :, 1:, 1].min(2).round(1)]); i = list(AU).index(0); print("home, angles: way", deg(D[i, 1, 0]).round(), "on", deg(D[i, 1, 1]).round(), "pulled", deg(D[i, 1, 2]).round())
def look(items, name, size=.30, px=640):
    """pictures: (title, angles, hand rotation and place in the frame of the wheel, extra parts)"""
    import cv2; from draw import draw, COL, torus
    tP, tF = torus(a0=0, a1=170); rows = []
    for t, q, H, w, ex in items:
        R, T = g.pose(q); X = G.skin(P, W, R, T) @ H.T + w; F_ = F if np.linalg.det(H) > 0 else F[:, ::-1]; c = (H @ np.array([.085, .01, -.02]) + w); r = []
        for v in ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[-1, 0, 0], [0, 1, 0], [0, 0, -1]], [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], [[0, 0, -1], [0, 1, 0], [1, 0, 0]], [[1, 0, 0], [0, 0, -1], [0, 1, 0]]):
            im = draw([(tP, tF, [70, 60, 60]), (X, F_, W @ COL)] + list(ex), v, c, size, px); cv2.putText(im, t, (6, 18), 0, .55, (255, 255, 255), 1); r.append(im)
        rows.append(np.hstack(r))
    cv2.imwrite(os.path.join(B, name), np.vstack(rows), [1, 90])
if __name__ == "__main__":
    for a in sys.argv[1:]: t0 = time.time(); globals()[a](); print(a, "%.0f s" % (time.time() - t0), flush=True)
