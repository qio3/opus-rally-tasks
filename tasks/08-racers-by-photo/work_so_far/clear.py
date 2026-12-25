"""python tools/car/driver/clear.py [drives] [first seed]     the arms of the new driver over random driving with the keys (tools/car/glove/clear.py: full lock both ways, paddles, lever at any moment): sleeves against door, dash, tunnel, lever, seat, belts, rim and his own legs;
lengths of the bones; steps of shoulder and elbow between two pictures"""
import os, sys, math
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); G_ = os.path.join(os.path.dirname(HERE), "glove"); sys.path[:0] = [HERE, G_]
import seat, old, arms, clear as GC, glove as GL
from build import V, T, o, q, s as man, share, OUT
from body import nrm
D = np.load(OUT + "/seated.npz")["D"]; Vs = V + D
class A(arms.Arms):
    def solve(s, h, ch): x = min(max((-h + 85) / 5, 0), len(s.arm) - 1.001); i = int(x); t = x - i; a = s.arm[i] * (1 - t) + s.arm[i + 1] * t; s.last_sh = s.sho + np.array([-a[3], a[4] + ch[21], a[5] + ch[22]]) * .001; return super().solve(h, ch)
def obstacles():
    """points and normals of what stands still in the cabin, and what they belong to"""
    P, N, K = [], [], []; r = np.random.default_rng(3); own = {}
    for k, names in (("belts and HANS", ("BELTS", "BELT_HARDWARE", "BELT_TONGUES", "HANS_YOKE", "HANS_COLLAR", "HANS_PIPING")), ("seat", ("SEAT_BOLSTER", "SEAT_LINER", "SEAT_SHELL", "SEAT_PIPING"))): own[k] = cKDTree(np.vstack([np.load(os.path.join(seat.REPO, "build", "car", "mesh", n + ".npz"), allow_pickle=True)["V"] for n in names]))
    for n in ("Body", "Worn", "Lever"):
        g = old.glb(os.path.join(old.A, "car.glb"), n); v = np.c_[g["POSITION"][:, 0], -g["POSITION"][:, 2], g["POSITION"][:, 1]]; t = g["tri"]; a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; m = (a[:, 0] < .2) & (a[:, 1] > -.15) & (a[:, 1] < .95) & (a[:, 2] > .35) & (a[:, 2] < 1.15); a, b, c = a[m], b[m], c[m]; f = np.cross(b - a, c - a); ar = np.linalg.norm(f, axis=1) / 2; ok = ar > 1e-12; a, b, c, f, ar = a[ok], b[ok], c[ok], f[ok], ar[ok]; cnt = np.maximum(1, np.round(ar / .003 ** 2)).astype(int); k = np.repeat(np.arange(len(a)), cnt); x, y = r.random((2, len(k))); w = x + y > 1; x[w], y[w] = 1 - x[w], 1 - y[w]; p = a[k] + x[:, None] * (b - a)[k] + y[:, None] * (c - a)[k]; P.append(p); N.append((f / (2 * ar[:, None]))[k]); lab = np.where(np.abs(p[:, 0] + .02) > .60, 2, np.where(p[:, 1] > .70, 3, 4)); lab = np.where(own["belts and HANS"].query(p)[0] < .012, 0, np.where(own["seat"].query(p)[0] < .004, 1, lab)); lab[:] = 5 if n == "Lever" else lab; K.append(lab)
    return np.vstack(P), np.vstack(N), np.concatenate(K)
NAMES = ["belts and HANS", "seat", "door", "dash and column", "tunnel, floor and rest", "handbrake lever"]
def cuff(P, w, e, back):
    """into_cuff() of suit.gdshader"""
    x = nrm(e - w); r = P - w; h = r @ x; r = r - np.outer(h, x); l = np.maximum(np.linalg.norm(r, axis=1), .001); sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (b - a) * t; ic = 1 - sm(.094, .128, h); u, v = sm(.030, .086, h), sm(.092, .102, h); ex, ey = mix(mix(.022, .0335, u), .0385, v), mix(mix(.019, .0258, u), .0318, v); up = nrm(back - x * (back @ x)); c = r @ up / l; room = 1 / np.sqrt((1 - c * c) / ex ** 2 + c * c / ey ** 2); to = mix(l, room * (.93 + .07 * np.minimum(l, .06) / .05), ic); return np.where((h < .19)[:, None], w + np.outer(np.maximum(h, mix(.012, .040, ic)), x) + r / l[:, None] * to[:, None], P)
from build import CHEST, chest, WING, wing
WG = None
def beside(P):
    global WG
    if WG is None: WG = wing()
    i = ((P[:, 1] - WING[0]) / WING[2] * WING[4]).astype(int); j = ((P[:, 2] - WING[1]) / WING[3] * WING[4]).astype(int); ok = (i >= 0) & (i < WING[4]) & (j >= 0) & (j < WING[4]); w = np.where(ok, WG[np.clip(j, 0, 63), np.clip(i, 0, 63)], 9.) - .0015; d = P[:, 0] - seat.CX; ov = np.abs(d) - w; Q = P.copy(); Q[:, 0] -= np.sign(d) * np.where((ov > 0) & (ov < .05), ov, 0); return Q
MAP = None; low = share("UpperArmTwist", "LowerArm")
def against(P, j):
    """against() of suit.gdshader"""
    global MAP
    from scipy.ndimage import map_coordinates
    if MAP is None: MAP = chest()
    u = (P[:, 0] - CHEST[0]) / CHEST[2] * CHEST[4] - .5; v = (P[:, 2] - CHEST[1]) / CHEST[3] * CHEST[4] - .5; c = np.stack([map_coordinates(MAP[..., k], [v, u], order=1, mode="nearest") for k in range(4)], 1); d = c[:, 0] + .0015 - P[:, 1]; m = (c[:, 3] > .9) & (d > 0) & (d < .055) & (u > .8) & (v > .8) & (u < 62.2) & (v < 62.2); t = np.clip((low[j] - .1) / .4, 0, 1); f = np.clip((d - .030) / .025, 0, 1); g = d / (1 + c[:, 1] ** 2 + c[:, 2] ** 2) * t * t * (3 - 2 * t) * (1 - f * f * (3 - 2 * f)) * m; return P + np.stack([-c[:, 1], np.ones(len(P)), -c[:, 2]], 1) * g[:, None]
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24; s0 = int(sys.argv[2]) if len(sys.argv) > 2 else 300; OP, ON, OK = obstacles(); tree = cKDTree(OP); from build import samples; FQ = samples(["BELTS", "BELT_HARDWARE", "BELT_TONGUES", "HANS_YOKE", "HANS_PIPING"], .0015); FT = cKDTree(FQ[:, [0, 2]]); print("points of the cabin", len(OP)); arm = [np.nonzero((share(S + "UpperArm", S + "LowerArm", S + "Hand") > .6))[0] for S in ("Left", "Right")]; legs = np.nonzero(share("UpperLeg", "LowerLeg") > .6)[0]; an = [i[::2] for i in arm]; deep = np.zeros((len(NAMES) + 3, 3)); where = {}; a = A(40); L = []; cnt = 0; W, C = a.W, a.C; hist = []
    G0 = man.pose(0, 0); lg = seat.skin(Vs[legs], o[legs], q[legs], man.mats(G0)); lt = cKDTree(lg)
    for sd in range(s0, s0 + n):
        R = GC.drive(sd); a.reset(); prev = []
        for k, r in enumerate(R):
            c = arms.close(r[1], r[2], r[16]); a.beside = r[1] - r[2]; sol = {}; row = []
            for i, S in ((0, "Left"), (1, "Right")):
                X, N, w, e = a.hand(i, r[1 + i], r[0], int(r[3 + i]), r[5 + i], r[15], r[7 + i], max(r[9 + i], 0), None, r[13 + (i if (r[0] - r[1 + i]) * (1 if i else -1) < 62 else 1 - i)], r[16] if i else 0., r[17], delta=1 / 60, close=c); m = np.array([-1., 1, 1]); w_, e_ = (w, e) if i else (w * m + [2 * seat.CX, 0, 0], e * m + [2 * seat.CX, 0, 0]); e_ = w_ + nrm(e_ - w_) * seat.FA; sh = a.last_sh; sol[S] = dict(sh=e_ + nrm(sh - e_) * seat.UA, el=e_, wr=w_, H=a.H); row += [e_ + nrm(sh - e_) * seat.UPPER, e_]; L.append(np.linalg.norm(sh - e_) * 1000 - seat.UA * 1000)
            prev.append(np.concatenate(row))
            if k % 6: continue
            G = dict(man.trunk); man.info = {}
            for S in ("Left", "Right"): man.arm(S, sol[S], G)
            for S in ("Left", "Right"): G.update({S + b: G0[S + b] for b in ("UpperLeg", "UpperLegTwist", "LowerLeg", "Foot")})
            M = man.mats(G); cnt += 1
            for i, S in ((0, "Left"), (1, "Right")):
                j = an[i]; P = seat.skin(Vs[j], o[j], q[j], M); inf = man.info[S]; hb = a.H if i else a.H * np.array([[-1.], [1], [1]]); P = cuff(P, inf["wr"], inf["el"], man.mats(G)[man.ix[S + "Hand"], :, :3] @ man.H0[S][:, 2]); P = beside(against(against(P, j), j)); d, kk = tree.query(P, distance_upper_bound=.02); m = d < .019; dp = np.full(len(P), 0.); dp[m] = ((P[m] - OP[kk[m]]) * ON[kk[m]]).sum(1); lab = np.where(m, OK[np.minimum(kk, len(OK) - 1)], -1)
                f1, f2 = FT.query(P[:, [0, 2]], 4, distance_upper_bound=.004); y = np.where(f1 < .004, FQ[np.minimum(f2, len(FQ) - 1), 1], -9).max(1) - P[:, 1]; dp[lab == 0] = 0; m = (y > .0015) & (y < .030); lab[m] = 0; dp[m] = -y[m]          # belts are thin and have no back in the game: what counts is whether a sleeve lies behind their front; 30 mm and more behind it is the armpit
                for z in range(len(NAMES)):
                    x = -dp[(lab == z) & (low[j] > .5)]; x = x[x > .0015]
                    if len(x): deep[z, 0] += 1; deep[z, 2] += len(x); (deep[z, 1] < x.max()) and where.__setitem__(NAMES[z], (sd, k, S, round(r[0]), round(r[1 + i]), round(r[16], 2), P[(lab == z) & (low[j] > .5)][np.argmax(-dp[(lab == z) & (low[j] > .5)])].round(2).tolist())); deep[z, 1] = max(deep[z, 1], x.max())
                qf = (P - C) @ W; tube = np.hypot(np.hypot(qf[:, 0], qf[:, 1]) - .159, qf[:, 2]) - .016; x = -tube.min(); z = len(NAMES)
                if x > .0015: deep[z, 0] += 1; (deep[z, 1] < x) and where.__setitem__("rim", (sd, k, S, round(r[0]), round(r[1 + i]), round(r[16], 2))); deep[z, 1] = max(deep[z, 1], x)
                d2, _ = lt.query(P); x = .0; m2 = d2.min(); deep[z + 1, 1] = max(deep[z + 1, 1], .1 - m2)
        if len(prev) > 3: hist.append(np.abs(np.linalg.norm(np.diff(np.array(prev).reshape(-1, 4, 3), 2, axis=0), axis=2)).max(0)); v = np.linalg.norm(np.diff(np.array(prev).reshape(-1, 4, 3), axis=0), axis=2) * 60; hist[-1] = np.r_[hist[-1] * 1000, v.max(0)]
    for z, nm in enumerate(NAMES + ["rim"]): print("%-24s in it deeper than 1.5 mm: %.1f %% of the arms, deepest %.1f mm %s" % (nm, 100 * deep[z, 0] / cnt / 2, deep[z, 1] * 1000, where.get(nm, "")))
    print("sleeve to the nearest point of the legs: %.0f mm at the least" % (100 - deep[len(NAMES) + 1, 1] * 1000)); L = np.array(L); print("%d pictures; the shoulder gives way along the upper arm: %.1f .. %.1f mm (99 %%: %.1f)" % (cnt, L.min(), L.max(), np.percentile(np.abs(L), 99))); h = np.array(hist).max(0); print("greatest change of the step between two pictures, mm: shoulder L R %.0f %.0f, elbow L R %.0f %.0f; fastest m/s: shoulder %.1f %.1f elbow %.1f %.1f" % (h[0], h[2], h[1], h[3], h[4], h[6], h[5], h[7]))
