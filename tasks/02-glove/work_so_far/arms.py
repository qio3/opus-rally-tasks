"""Both arms with their gloves as the game shows them (driver_rig.gd, glove.gd), for measuring: Arms().at(state) -> points of the left and right glove, forearms. Used by clear.py.
python tools/car/glove/arms.py     the least room between the two gloves for every pair of places on the rim"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import grips as R, glove as G, cuff as C
from paths import REPO
from scipy.spatial import cKDTree
A_ = os.path.join(REPO, "assets", "car"); UA, FA, CX = .285, .270, -.37
HOLD, SLIDE, FEED, FLY, TO, AT, BACK = range(7)
nrm = lambda v: v / np.linalg.norm(v); rad_ = math.radians
QUICK, LIFT, HIGH, FAST = 1700.0, 7.0, 40.0, 250.0                          # DriverGlove
def close(hl, hr, lever=0.):
    """how far the hands turn out of the way of each other (DriverRig.CLOSE)"""
    x = min(max((hl - hr - 66) / 12, 0), 1); y = min(max(lever / .3, 0), 1); return x * x * (3 - 2 * x) * (1 - y * y * (3 - 2 * y))
class Arms:
    def __init__(s, step=4):
        d = json.load(open(os.path.join(A_, "hands.json"))); j = json.load(open(os.path.join(A_, "glove.json"))); s.arm = np.array(d["arm"]); s.W = np.array(d["wheel"]).reshape(3, 3); s.C = np.array(d["wheel_c"]); s.palm = np.array(d["palm"]); s.sho = np.array(d["shoulder"]); s.clock = d["clock"]; s.seat = np.array(d["seat"]) * .001; s.moves = {}
        for k, v in d["moves"].items(): m = np.array(v["v"]); m[:, :15] = np.array(j["close"][k]); s.moves[k] = m
        s.fists = np.load(os.path.join(R.B, "fists.npz"))["q"]; s.th = np.load(os.path.join(R.B, "fists.npz"))["thumb"]; q = np.load(os.path.join(R.B, "spokes.npz")); s.su, s.sd = q["u"], q["d"]; b = np.load(os.path.join(R.B, "blades.npz")); s.bu, s.bq, s.bm = b["u"], b["q"], b["middle"]; l = np.load(os.path.join(R.B, "lever.npz")); s.lH, s.lw, s.le, s.lq, s.lth = l["H"], l["w"], l["e"], l["q"], l["thumb"]
        s.sel = np.arange(0, len(R.P), step); s.P = C.shape(R.P)[s.sel].copy(); s.IV = (R.IV[0][s.sel].copy(), R.IV[1][s.sel].copy()); s.lab = R.LAB[s.sel]; N = np.zeros((len(R.P), 3)); f = R.F; Q = C.shape(R.P); n = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]]); [np.add.at(N, f[:, k], n) for k in range(3)]; s.N = G.nrm(N)[s.sel]; s.inner = s.P[:, 0] < -.05; s.shown = np.zeros((2, 23)); s.err = np.zeros((2, 23)); s.last = [-1, -1]; s.q = [None, None]; s.way = [0., 0.]; s.forward = [False, False]; s.was = [0., 0.]; s.beside = 0.          # the hands towards each other over the top, degrees: whoever poses both sets it
    def reset(s): s.shown[:] = 0; s.err[:] = 0; s.last = [-1, -1]; s.q = [None, None]; s.forward = [False, False]
    def ahead(s, i, u, delta):
        if delta < 1: s.forward[i] = True if (u - s.was[i]) / delta > FAST and u > -HIGH else False if u < HIGH else s.forward[i] or s.way[i] > .55
        s.was[i] = u; return s.forward[i]
    def want(s, i, state, ph, eff, seed, fin, delta, along=0.):
        w = np.zeros(23); calm = 1.0; bump = math.sin(math.pi * min(max(ph, 0), 1))
        def add(m, p, k): v = s.moves[m]; x = min(max(p, 0), 1) * 39.9999; n = int(x); t = x - n; w[:] += k * (v[n] * (1 - t) + v[n + 1] * t)
        if state == SLIDE: add("slide", ph, 1); calm = 1 - .8 * bump
        elif state == FEED: add("feed", ph, 1); calm = 1 - .8 * bump
        elif state == FLY: add("fly", ph, 1); calm = 1 - bump; w[19] *= .85 + .3 * seed
        elif state >= TO: calm = 0.0
        add("hold", .4 + .6 * eff, calm); add("pull", eff, calm * .8); w[15] += 1.2 * fin; w[16] -= 1.2 * fin; w[12:15] -= .10 * fin; w[20] += 1.5 * fin; w[3] -= .07 * fin; w[4] -= .04 * fin; w[6] -= .03 * fin
        if SLIDE <= state <= FLY: w[20] += (seed - .5) * 4 * bump; w[15] += ((seed * 7.13) % 1.0 - .5) * 3 * bump
        w[:3] *= 1 - fin; w[16] += along
        if s.last[i] != state:
            if s.last[i] >= 0: s.err[i] = s.shown[i] - w
            s.last[i] = state
        s.err[i] *= math.exp(-delta / .035); s.shown[i] = w + s.err[i]; return s.shown[i]
    def solve(s, h, ch):
        x = min(max((-h + 85) / 5, 0), len(s.arm) - 1.001); i = int(x); t = x - i; a = s.arm[i] * (1 - t) + s.arm[i + 1] * t; e1, e2, z = s.W.T; b, g, sw = np.radians([a[0] + ch[15], a[1] + ch[16], a[2] + ch[20]]); p = math.radians(s.clock + h); er = e1 * math.sin(p) + e2 * math.cos(p); up = e2 * math.sin(p) - e1 * math.cos(p); n = er * math.cos(b) + z * math.sin(b); d = (er * math.sin(b) - z * math.cos(b)) * math.cos(g) + up * math.sin(g); H = np.stack([d, np.cross(n, d), n], 1); o = math.radians(a[0] - 15); q = s.C + er * .159 + ((er * math.cos(o) + z * math.sin(o)) * ch[18] - up * ch[17] + (z * math.cos(o) - er * math.sin(o)) * ch[19]) * .001; sh = s.sho + np.array([-a[3], a[4] + ch[21], a[5] + ch[22]]) * .001
        k = s.seat[i] * (1 - t) + s.seat[i + 1] * t; w = q + n * (.031 + k[1]) - H @ (s.palm - k[0] * np.array([math.cos(g), -math.sin(g), 0])); v = w - sh; l = np.linalg.norm(v); e = v / l; l2 = min(l, (UA + FA) * .999); k = (UA ** 2 - FA ** 2 + l2 * l2) / (2 * l2); r = math.sqrt(max(UA ** 2 - k * k, 1e-9)); dn = np.array([.35, 0, -1.0]); u = nrm(dn - e * (dn @ e)); u = u * math.cos(sw) + np.cross(e, u) * math.sin(sw); el = sh + e * k + u * r; w = sh + e * l2 if l > l2 else w; return H, w, el
    def grip(s, u, g, close, aside=0., over=False, front=False):
        x = min(max((u + 85) / 5, 0), 42.999); i = int(x); t = x - i; q = s.fists[i] * (1 - t) + s.fists[i + 1] * t; y = ((g + 180) % 360) / 5; j = int(y) % 72; f = y - int(y); n = i; v = t; D = s.sd; e = (D[n, j] * (1 - f) + D[n, (j + 1) % 72] * f) * (1 - v) + (D[n + 1, j] * (1 - f) + D[n + 1, (j + 1) % 72] * f) * v; q = q + e; q[4] = s.fists[i][4] * (1 - t) + s.fists[i + 1][4] * t; k = np.clip(1 + close[:15].reshape(5, 3), 0, 1); q[:4, 2:] *= k[:4]; q[0, 2] -= .95 * rad_(aside); q[2, 2] += .45 * rad_(aside); q[3, 2] += .85 * rad_(aside); s.free = s.th[i] * (1 - t) + s.th[i + 1] * t + rad_(aside) * np.outer([1, .5, 0, 0, 0, 0, .5] + [1. * (u < 0)] * 6, [-.60, .30, .69, 0, 0]); let = min(max((1 - k[4].mean()) * 1.4, 0), 1); let = let if u <= HIGH else max(let, .625) if let > .2 else 0.; s.off = max(float(R.sharp(e[4, 0])), let); s.off = max(s.off, .625) if front or (over and s.way[0] < .3) else s.off; s.lift = s.off; q[4] = R.along(s.free, s.off); return q
    CLOSED = [.62] * 5 + [.20] * 5 + [.14] * 5 + [.18, .62, 1, 1, 1]
    def lever(s, way, h, pull, H, w, e, q):
        """CarVisual._arm and DriverGlove.to_lever"""
        x = min(max((h + 70) / 35, 0), 3.999); j = int(x); f = x - j; p = min(max(pull, 0), 1) * 1.999; g = int(p); pf = p - g; to = [w] + [s.lw[k * 5 + j] * (1 - f) + s.lw[k * 5 + j + 1] * f for k in range(3)] + [s.lw[15]]; W = np.r_[0, np.cumsum([max(np.linalg.norm(a - b), .03) for a, b in zip(to[1:], to)])]; i = 0
        if way < .78:
            v = (1 - (1 - way / .78) ** 1.5) * W[-1]
            while i < 3 and v > W[i + 1]: i += 1
            t = (v - W[i]) / (W[i + 1] - W[i]); t = t * t * (2 - t) if i == 0 else t
        else: i = 4 if way < .89 else 5; t = min(max((way - .78) / .11 if i == 4 else (way - .89) / .11, 0), 1)
        k = {0: [(j, t * (1 - f)), (j + 1, t * f)], 3: [(10 + j, (1 - t) * (1 - f)), (11 + j, (1 - t) * f), (15, t)], 4: [(15, 1 - t), (16, t)], 5: [(16, 1 - t), (17 + g, t * (1 - pf)), (18 + g, t * pf)]}.get(i) or [((i - 1) * 5 + j, (1 - t) * (1 - f)), ((i - 1) * 5 + j + 1, (1 - t) * f), ((i - 1) * 5 + j + 5, t * (1 - f)), ((i - 1) * 5 + j + 6, t * f)]
        W_ = sum(b for a, b in k); r = G.qmat(H); c = r * (1 - W_); w2 = w * (1 - W_); e2 = e * (1 - W_); op = 1 - W_; rd = 0.0
        for a, b in k:
            if b <= 0: continue
            m = G.qmat(s.lH[a]); c = c + m * (b if m @ r >= 0 else -b); w2 = w2 + s.lw[a] * b; e2 = e2 + s.le[a] * b; op += b * (.30 + .70 * s.CLOSED[a]); rd += b if a >= 15 else 0
        y = min(max(way / .045, 0), 1); op = min(op, 1 - .62 * y * y * (3 - 2 * y) * (1 - rd)); q = q * (1 - rd) + s.lq * rd; q[:4, 2:] *= op; s.free = s.free * (1 - rd) + s.lth * rd; s.lift = max(s.off * (1 - rd), min((1 - op) * 1.5, 1)); q[4] = R.along(s.free, s.lift); from scipy.spatial.transform import Rotation as Ro; return Ro.from_quat(c / np.linalg.norm(c)).as_matrix(), w2, e2, q
    def blade(s, q, u, g, r, t):
        x = min(max((u + 80) / 10, 0), len(s.bu) - 1.001); i = int(x); f = x - i; row = min(max((g + 12) / 12, 0), 2.999) if g < 62 else 4 + min(max((g - 100) / 12, 0), 2.999); j = int(row); v = row - j; b = (s.bq[i, j] * (1 - v) + s.bq[i, j + 1] * v) * (1 - f) + (s.bq[i + 1, j] * (1 - v) + s.bq[i + 1, j + 1] * v) * f; e = b[1] * (1 - t) + b[2] * t; a = q[0].copy(); q[0] = a * (1 - r) ** 2 + (2 * b[0] - .5 * (a + e)) * 2 * r * (1 - r) + e * r * r; b = s.bm; q[1] += r * t * ((b[i, j] * (1 - v) + b[i, j + 1] * v) * (1 - f) + (b[i + 1, j] * (1 - v) + b[i + 1, j + 1] * v) * f)
    def hand(s, i, h, steer, state=HOLD, ph=0., eff=.3, seed=.5, fin=0., bl=None, travel=0., lever=0., pull=0., delta=10., close=0.):
        """points, normals (film axes), wrist, elbow of hand i"""
        left = i == 0; a = -h if left else h; ch = s.want(i, state if lever <= 0 else TO, ph, eff, seed, fin, delta, aside := (.23 * min(max(-a - 75, 0), 46) + .25 * min(max(a - 45, 0), 36)) * close * (1 - .6 * fin)); H, w, e = s.solve(a, ch); u, g = -a, (steer - h) * (-1 if left else 1); q = s.grip(u, g, ch, aside, i == 1 and u < 62 and s.beside > 56 and lever < .1, s.ahead(i, u, delta)); out = max(-12 - g, g - 24, 0) if g < 62 else max(100 - g, g - 136, 0); f = 1 - min(out / 16, 1) ** 2 * (3 - 2 * min(out / 16, 1)); r = fin * f; q[0, 2:] *= 1 - .3 * fin * (1 - f)
        if r > 0: s.blade(q, u, g, r, travel)
        if lever > 0: H, w, e, q = s.lever(lever, h, pull, H, w, e, q)
        wait = close > .3 and .08 < s.way[1 - i] < .55 and not .08 < s.way[i] < .55
        s.way[i] = s.lift if delta >= 1 or s.q[i] is None else s.way[i] if wait else s.way[i] + min(max(s.lift - s.way[i], -LIFT * delta), LIFT * delta); q[4] = R.along(s.free, s.way[i])
        if delta < 1 and s.q[i] is not None: d = q - s.q[i]; q = s.q[i] + d * np.minimum(1, rad_(QUICK) * delta / np.maximum(np.linalg.norm(d, axis=1), 1e-5))[:, None]
        s.q[i] = q; s.H = H; R_, T = R.g.quick(q); arm = nrm(H.T @ (w - e)); c = np.cross([1.0, 0, 0], arm); bend = np.r_[c, 1 + arm[0]]; R_[0] = bend / np.linalg.norm(bend); X = G.fast(s.P, s.IV, R_, T) @ H.T + w; N = np.empty_like(s.N)
        for b in range(17): m = s.lab == b; q_ = R_[b]; N[m] = G.qrot(np.broadcast_to(q_, (m.sum(), 4)).T[:, 0], s.N[m]) if m.any() else 0
        N = N @ H.T
        if left: X = X * [-1, 1, 1] + [2 * CX, 0, 0]; N = N * [-1, 1, 1]; w = w * [-1, 1, 1] + [2 * CX, 0, 0]; e = e * [-1, 1, 1] + [2 * CX, 0, 0]
        return X, N, w, e
    def room(s, L, R_):
        """least distance of the gloves (metres, negative: one stands in the other), and of each glove to the forearm of the other in its sleeve"""
        t = cKDTree(L[0]); d, k = t.query(R_[0], distance_upper_bound=.2); m = d < .19
        if not m.any(): gap = .2
        else:
            v = R_[0][m] - L[0][k[m]]; sd = (v * L[1][k[m]]).sum(1); near = d[m] < .02; gap = d[m].min()
            if near.any(): inside = near & (sd < -.0015); gap = -d[m][inside].max() if inside.any() else gap
        def arm(X, w, e): x = e - w; l = np.linalg.norm(x); x = x / l; r = X - w; a = r @ x; c = np.linalg.norm(r - np.outer(a, x), axis=1); on = (a > .10) & (a < l); return (c[on] - .046).min() if on.any() else .2
        def rods():
            p, u, q, v = L[2], L[3] - L[2], R_[2], R_[3] - R_[2]; w = p - q; A, B, C_, D, E = u @ u, u @ v, v @ v, u @ w, v @ w; n = A * C_ - B * B + 1e-12; a = min(max((B * E - C_ * D) / n, 0), 1); b = min(max((B * a + E) / C_, 0), 1); a = min(max((B * b - D) / A, 0), 1); return np.linalg.norm(w + u * a - v * b) - .095
        return gap, min(arm(R_[0], L[2], L[3]), arm(L[0], R_[2], R_[3])), rods()
if __name__ == "__main__":
    s = Arms(3); us = list(range(-80, 131, 10)); print("room between the gloves, mm, rows: left hand up its side, columns: right hand up its side; * = also glove against the other sleeve closer than 5 mm"); print("      " + " ".join("%5d" % u for u in us)); ways = {}
    for ul in us:
        o = []
        for ur in us:
            c = close(ul, -ur); s.beside = ul + ur; L = s.hand(0, float(ul), float(ul), close=c); R_ = s.hand(1, -float(ur), -float(ur), close=c); a, b, c = s.room(L, R_); ways[ul, ur] = (a, b, c); o.append("%4.0f%s" % (a * 1000, "*" if min(b, c) < .005 else " "))
        print("%5d " % ul + " ".join(o))
    for ul, ur in ((130, -10), (100, 20), (80, 40), (60, 60), (120, 10)): pass
    for lim in range(100, 200, 10): v = [ways[a, b] for a, b in ways if a + b == lim]; print("sum of both", lim, "= %d degrees apart: least room gloves %.0f, glove to sleeve %.0f, sleeves %.0f mm" % (160 - lim if s.clock == 80 else 2 * s.clock - lim, *[min(x[k] for x in v) * 1000 for k in range(3)]))
