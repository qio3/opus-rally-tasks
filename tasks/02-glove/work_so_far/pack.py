"""python tools/car/glove/pack.py [film light mesh tex data]    -> assets/car/glove.bin, glove.json, glove_a.webp (colour, roughness of the nap in alpha), glove_n.webp (normal xy, shadow of the creases in b)
film: the same grips for the hand frames of the scripted film. light: what the first gloves know about the light, fitted with their own shadows. mesh: points for the graphics card."""
import os, sys, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import grips as R, glove as G, cuff as C
from draw import _fill, torus
from paths import REPO, FILM
B = G.B; A = os.path.join(REPO, "assets", "car"); FIRST = os.path.join(REPO, "assets_src", "car", "first")
def sky(P, N, parts, n=160, px=420, cos=True):
    """share of the light from all sides that reaches points P with normals N past the triangles in parts: depth pictures from n directions"""
    i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); o = np.zeros(len(P)); s = np.zeros(len(P)); X = np.vstack([p for p, f in parts]); c = (X.min(0) + X.max(0)) / 2; r = np.linalg.norm(X - c, axis=1).max() * 1.02
    for d in D:
        a = G.nrm(np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0])); b = np.cross(d, a); V = np.stack([a, b, d]); zb = np.full((px, px), -1e9); im = np.zeros((px, px, 3)); S = lambda Y: (lambda q: np.stack([(q[:, 0] / r + 1) * px / 2, (q[:, 1] / r + 1) * px / 2, q[:, 2]], 1))((Y - c) @ V.T)
        for p, f in parts: _fill(S(p), f.astype(np.int64), np.zeros((len(f), 3)), im, zb)
        q = S(P + N * .0012); k = np.clip(q[:, :2].astype(int), 0, px - 1); w = np.maximum(N @ d, 0); o += w * (q[:, 2] > zb[k[:, 1], k[:, 0]] - .0010); s += w
    return o / np.maximum(s, 1e-6)
def rim_parts(u, full=True): H, w = R.FR.at(u); p, f = torus(a0=0, a1=360, n=140, m=16); return [((p - w) @ H, f)]
def film():
    k = np.load(os.path.join(B, "frames.npz")); H, w, e, ang = k["film_H"], k["film_w"], k["film_e"], k["film_ang"]; W_, C = R.FR.W, R.FR.C; hs = np.arange(-70, 71, 10); o = np.zeros((len(hs), 5, 5)); b = np.zeros((len(hs), 3, 5)); FH, Fw, Fe = [], [], []; last = None; old = R.FR.at
    print("film's hand against the game's at home: deg", np.degrees(np.arccos((np.trace(H[14].T @ W_ @ old(0.0)[0]) - 1) / 2)).round(1), "mm", (np.linalg.norm(w[14] - (W_ @ old(0.0)[1] + C)) * 1000).round(1))
    hand = np.nonzero(R.W[:, 1] + R.W[:, 2:14:3].sum(1) > .8)[0]; SEAT = .009          # the rim lies nearer to the wrist here too (hand_rig.py SEAT), the hand keeps its direction
    for i in sorted(range(len(hs)), key=lambda i: abs(hs[i])):
        j = list(ang).index(hs[i]); h = H[j]; u_ = -float(hs[i]); p = np.radians(R.FR.clock - u_); l = (W_ @ np.array([-np.cos(p), np.sin(p), 0])) @ h; l = l[:2] / np.hypot(*l[:2]); t = w[j] + h @ np.array([l[1], -l[0], 0]) * SEAT
        def at(u): return W_.T @ h, W_.T @ (t - C)
        R.FR.at = at; d = R.scene(u_, 0.0)(R.P[hand])
        if d.min() < -.001: t = t + h[:, 2] * (-d.min() - .001)
        FH.append((i, h)); Fw.append((i, t)); Fe.append((i, e[j])); d_ = R.scene(u_, 0.0); q = np.zeros((5, 5)); free = R.scene(u_); a = R.cup(free, [R.REST] + ([last[:4]] if last is not None else []))[0]; q[:4] = R.cup(d_, [a, a * [1, 1, .6, .8, .7], a * [1, 1, 1.2, .5, .5]], a, R.GIVE)[0]; near = R.near_of(q); q[4] = R.thumb(d_, [R.at_saddle(*R.aside(0)), R.at_saddle(45, 5, 5, 5)], near, R.at_saddle(*R.aside(0)), .6, (0, .3, .5))[0]; last = q; rep = R.gaps(d_, q)
        o[i] = q; np.savez(os.path.join(B, "_f.npz"), q=np.repeat(q[None], len(R.U), 0)); keep = os.path.join(B, "fists.npz")
        real = np.load; np.load = lambda f, *a, **kw: real(os.path.join(B, "_f.npz")) if str(f).endswith("fists.npz") else real(f, *a, **kw); GB = R.GB; R.GB = np.array([0, 0, 0, 0, 100]); _, D, E, _m = R._blades(-int(hs[i])); R.GB = GB; np.load = real; b[i] = D[0]; print(hs[i], "knuckles", np.degrees(q[:4, 2]).round(), "thumb", np.round(R.saddle(q[4])), "deepest", rep[:, 3].round(1), "blade", E[0].round(1).tolist(), flush=True)
    R.FR.at = old; s = lambda L: np.array([v for _, v in sorted(L, key=lambda x: x[0])]); np.savez(os.path.join(B, "film.npz"), h=hs, H=s(FH), w=s(Fw), e=s(Fe), q=o, b=b)
def light():
    """E = shadow of the point x light from its direction, nine numbers for each angle and picture, for both gloves; the shadow from the first glove's own mesh closed round the rim"""
    from light import glb, sh
    J = json.load(open(os.path.join(FIRST, "light.json"))); S = json.load(open(os.path.join(FIRST, "skins.json"))); W = J["w"]; mv = J["move"]; raw = np.fromfile(os.path.join(FIRST, "light_move.bin"), np.uint32).reshape(mv["h"], W); e = 2.0 ** ((raw >> 27).astype(float) - 24); L = np.stack([(raw & 511) * e, ((raw >> 9) & 511) * e, ((raw >> 18) & 511) * e], -1); sk = np.fromfile(os.path.join(FIRST, "skins.bin"), np.uint16).reshape(-1, S["w"], 4); M = glb(["GloveL", "GloveR"]); rows = mv["rows"]; lo, hi = np.array(S["lo"]), np.array(S["hi"]); o = {}
    def oct(w): v = w.astype(int); e_ = np.stack([v % 256, v // 256], -1) / 255 * 2 - 1; n = np.concatenate([e_, 1 - np.abs(e_).sum(-1, keepdims=True)], -1); f = n[:, 2] < 0; n[f, :2] = (1 - np.abs(n[f, 1::-1])) * np.where(n[f, :2] >= 0, 1, -1); n /= np.linalg.norm(n, axis=1, keepdims=True); return np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1)
    tp, tf = torus(a0=0, a1=360, n=140, m=16); rim = (tp @ R.FR.W.T + R.FR.C, tf)
    for i, name in enumerate(("GloveL", "GloveR")):
        p = M[name][0]; c = np.floor(p["TEXCOORD_1"] + .5).astype(int); b = S["blocks"]["hand"]; b2 = S["blocks"]["lever_h"]
        def at(block, k): t = sk[block["row"] + k * block["rows"] + c[:, 1], c[:, 0]]; return lo + t[:, :3] / 65535 * (hi - lo), oct(t[:, 3])
        def val(r): return np.concatenate([L[c[:, 1] + r, c[:, 0]], L[c[:, 1] + r + rows, c[:, 0]]], 1)
        shade = {}
        def fit(block, k, E):
            if (id(block), k) not in shade: P, N = at(block, k); shade[id(block), k] = N, sky(P, N, [(P, p["I"])] + ([rim] if block is b else []), n=96, px=360)
            N, ao = shade[id(block), k]; m = ao > .25; X = sh(N[m]) * ao[m, None]; Y = E[m]; C = np.linalg.solve(X.T @ X + 2e-3 * m.sum() * np.diag([0] + [.05] * 3 + [.3] * 5), X.T @ Y); return C, 1 - np.var(Y - X @ C) / np.var(Y), Y.mean(0)
        for key, d in (("diff", mv["diff"]), ("film", mv["film"]), ("eye", mv["eye"])):
            q = []; r2 = []
            for ai, a in enumerate(d["angles"]): h = np.clip(a, -70, 70); u = h if i == 0 else -h; C, r_, m = fit(b, int(round((u + 85) / 5)), val(d["row"] + ai * 2 * rows)); q.append(C); r2.append(r_)
            o[name[-1] + "_" + key] = np.array(q); print(name, key, "explained %.2f..%.2f" % (min(r2), max(r2)))
            if i == 1: C, r_, m = fit(b2, 17, val(d["lever"])); o["lever_" + key] = C; print("  at the lever %.2f" % r_)
    np.savez(os.path.join(B, "light.npz"), angles=np.array(mv["diff"]["angles"]), angles_spec=np.array(mv["eye"]["angles"]), **o)
def mesh():
    from skeleton import hand; from fit import fit
    z = np.load(os.path.join(B, "low.npz")); m = np.array([[0, 0, 1.0], [0, 1.0, 0], [1.0, 0, 0]]); t, s, uv, vi = z["t"] @ m.T, -z["s"][:, 0], z["uv"], z["vi"]; P, W, F = R.P, R.W, R.F; f_ = fit(); q0 = hand(z["v"])[vi]; t = f_.turn(t, q0, "t"); P, t = C.shape(P, (t, P[vi], "t")); key = np.c_[vi, np.round(uv * 65536).astype(int), s > 0]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); k = len(first)
    T = np.zeros((k, 3)); np.add.at(T, inv, t); I = inv.reshape(-1, 3)[:, ::-1]; v = vi[first]; print("points", k, "triangles", len(I))
    Nv = np.zeros((len(P), 3)); a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; fn = G.nrm(np.cross(b - a, c - a)); [np.add.at(Nv, F[:, i], fn * np.arccos(np.clip((G.nrm(y - x) * G.nrm(w_ - x)).sum(1), -1, 1))[:, None]) for i, x, y, w_ in ((0, a, b, c), (1, b, c, a), (2, c, a, b))]; Nv = G.nrm(Nv); N = Nv[v]; q = np.load(os.path.join(B, "fists.npz"))["q"][17] + np.load(os.path.join(B, "spokes.npz"))["d"][list(R.US).index(5), 36]; Ro, To = g_pose(np.zeros((5, 5))); Rf, Tf = g_pose(q); X, NX = G.skin(P, W, Rf, Tf, Nv); X0 = P; a0 = sky(X0, Nv, [(X0, F)]); a1 = sky(X, NX, [(X, F)] + rim_parts(0.0)); print("light on the open glove %.2f, closed %.2f" % (a0.mean(), a1.mean()))
    from scipy.sparse import coo_matrix                                       # the folds take half of their light from the shape under them: soft suede in light from all sides
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); M = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (len(P), len(P))).tocsr(); M.data[:] = 1; dg = np.maximum(np.asarray(M.sum(1)), 1); Ns = Nv.copy()
    for _ in range(22): Ns = .5 * Ns + .5 * (M @ Ns) / dg
    N = G.nrm(N * (1 - FOLDS) + G.nrm(Ns)[v] * FOLDS); T = G.nrm(T - N * (T * N).sum(1, keepdims=True))
    lab = W.argmax(1); fin = np.where(lab < 2, 5, (lab - 2) // 3); J, V = G.pack(W); V8 = np.round(V * 255).astype(int); V8[:, 0] += 255 - V8.sum(1); np.savez(os.path.join(B, "gpu.npz"), P=P[v], N=N, T=np.c_[T, s[first]], uv=uv[first], J=J[v], V=V8[v], ao=np.stack([a0, a1], 1)[v], fin=fin[v], I=I, v=v)
def g_pose(q): return R.g.quick(q)
FOLDS = .55
GAIN, FLAT = 1.05, .45                                                    # the shade in the folds is made by the light of the game, not by the picture
import numba as nb
@nb.njit(cache=True)
def _spread(Q, I, A, O, on):
    """corner values A laid over the picture: triangles I at the places Q"""
    h, w = on.shape
    for t in range(len(I)):
        a, b, c = Q[I[t, 0]], Q[I[t, 1]], Q[I[t, 2]]; ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(ar) < 1e-9: continue
        for y in range(max(int(min(a[1], b[1], c[1])) - 2, 0), min(int(max(a[1], b[1], c[1])) + 3, h)):
            for x in range(max(int(min(a[0], b[0], c[0])) - 2, 0), min(int(max(a[0], b[0], c[0])) + 3, w)):
                u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / ar; v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / ar; k = 1 - u - v; m = min(u, v, k)
                if m < -.0001 and (on[y, x] or m * abs(ar) < -3.0 * max(abs(b[0] - a[0]) + abs(b[1] - a[1]), abs(c[0] - a[0]) + abs(c[1] - a[1]))): continue
                if m >= -.0001: on[y, x] = 1
                for q in range(A.shape[1]): O[y, x, q] = u * A[I[t, 0], q] + v * A[I[t, 1], q] + k * A[I[t, 2], q]
RIBS, SEAM = 104, -.0045                                                  # ribs of the knitted cuff round the wrist, where it is sewn to the hand
def cuff(im, N, O):
    """the cuff is a ribbed knit of its own, sewn on at the wrist: the model carried the strips of the fingers on down to the hem, with a seam that ran in waves. Colour (linear), normal picture, shadow"""
    import cv2
    q = np.load(os.path.join(B, "gpu.npz")); S = im.shape[0]; uv = q["uv"]; P, Nn, T = q["P"].astype(float), q["N"], q["T"]; A = np.c_[P, Nn, T[:, :3], T[:, 3:]]; G_ = np.zeros((S, S, 10)); on = np.zeros((S, S), np.uint8); lining = (P[:, 0] < -.045) & ((Nn[:, 1:] * P[:, 1:]).sum(1) < -.010); keep = ~lining[q["I"]].any(1)
    _spread(np.c_[uv[:, 0] * S - .5, (1 - uv[:, 1]) * S - .5], q["I"][keep].astype(np.int64), A, G_, on); X = G_[..., :3]; x = X[..., 0]; hem = P[:, 0].min(); some = np.abs(G_).sum(-1) > 0
    k = some * np.clip((SEAM - x) / .0008, 0, 1) * np.clip((x - hem - .0045) / .0010, 0, 1); F = C.FORM; at = np.clip(x, F[0, 0], F[-1, 0]); a, b, y0, z0 = (np.interp(at, F[:, 0], F[:, i]) / 1000 for i in (1, 2, 3, 4)); ph = np.arctan2((X[..., 2] - z0) / b, (X[..., 1] - y0) / a); t = np.linspace(-np.pi, np.pi, 721); e = np.hypot(39.0 * np.sin(t), 31.0 * np.cos(t)); L = np.r_[0, np.cumsum((e[1:] + e[:-1]) / 2)]; s = np.interp(ph, t, L / L[-1]); w = 2 * np.pi * RIBS * s
    def rolls(x, ph):
        """the knit is pushed together behind the wrist: soft rolls with a few creases between them, slanted, running out half way round (mm)"""
        c = x * 1000; a = np.abs(np.sin((c + 4.5 * np.sin(ph + .5) + 3.0 * np.sin(2 * ph + 1.4)) * np.pi / 17.0)); b_ = np.abs(np.sin((c * .93 - 7.0 * np.sin(ph - .9) + 2.5 * np.sin(3 * ph)) * np.pi / 23.0 + 1.1)); m1 = np.clip(.5 + .75 * np.sin(1.0 * ph + .30 * c * .4 + 2.0), 0, 1); m2 = np.clip(.5 + .75 * np.sin(2.0 * ph - .21 * c * .5 + .3), 0, 1); f = np.clip((c - hem * 1000 - 9) / 16, 0, 1)
        return -(np.exp(-(a / .46) ** 2) * m1 * 1.5 + np.exp(-(b_ / .40) ** 2) * m2 * 1.1) * f
    H0 = rolls(x, ph); hx = (rolls(x + 4e-4, ph) - rolls(x - 4e-4, ph)) / .8; hs = (rolls(x, ph + .01) - rolls(x, ph - .01)) / (.02 * 1000 * np.hypot(a * np.sin(ph), b * np.cos(ph)) + 1e-9); deep = np.clip(-H0 / 1.5, 0, 1)
    rib = np.cos(w); g = im.mean(-1); mid = np.median(g[k > .9]); hue = np.median(im[k > .9], 0) / mid; soft = cv2.GaussianBlur(np.where(k > .5, np.clip(g / mid, .75, 1.25), 1.0).astype(np.float32), (0, 0), 12); rng = np.random.default_rng(3); grain = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), .8); grain /= grain.std()
    row = np.cos(2 * np.pi * x / .00115); X_ = X * [55, 48, 48]; dirt = np.sin(X_[..., 0] + 2.1 * np.sin(X_[..., 1] * 1.3) + .7) * np.sin(X_[..., 2] * 1.1 + 1.7 * np.sin(X_[..., 0] * .8)) + .5 * np.sin(X_[..., 1] * 2.3 + X_[..., 0] * 1.9); dirt = np.clip(dirt * .5 + .28, 0, 1) ** 1.5          # wiped and greyed by use, more so towards the hem and in patches, as the rest of the glove
    dirt = dirt * .55 + .45 * np.clip((hem + .030 - x) / .030, 0, 1); knit = mid * .96 * (1 + (soft - 1) * .9) * (1 + .095 * rib + .03 * row * (rib > 0) + .05 * grain); im = im * (1 - k[..., None]) + knit[..., None] * hue * (1 - dirt[..., None] * [.21, .26, .33]) * (1 - .07 * deep[..., None]) * k[..., None]
    Nm, Tm = G.nrm(G_[..., 3:6] + 1e-9), G_[..., 6:9]; Tm = G.nrm(Tm - Nm * (Tm * Nm).sum(-1, keepdims=True) + 1e-9); Bm = np.cross(Nm, Tm) * np.sign(G_[..., 9:]); r = G.nrm(np.cross(np.array([1.0, 0, 0]), Nm) + 1e-9)          # r: round the wrist, the way in which s grows
    n = N[..., ::-1].astype(np.float32) / 255 * 2 - 1; up = .32 * np.sin(w); ax_ = np.array([1.0, 0, 0]); hx, hs = np.clip(hx, -.7, .7), np.clip(hs, -.7, .7); flat = np.stack([(r * D_).sum(-1) * (up - hs) - (D_ @ ax_) * hx for D_ in (Tm, Bm)] + [np.ones_like(up)], -1); n = n * (1 - k[..., None]) + flat * k[..., None]; O = O * (1 - k) + 255 * (.90 + .10 * rib) * (1 - .26 * deep) * k
    d = (x - SEAM - .0004) / .0009; ridge = some * np.exp(-d * d) * (x < .02); tx = np.array([1.0, 0, 0]); slope = ridge * d * .9; n[..., 0] += (Tm @ tx) * slope; n[..., 1] += (Bm @ tx) * slope; line = some * np.exp(-((x - SEAM + .0010) / .0005) ** 2); stitch = some * np.exp(-((x - SEAM - .0016) / .00035) ** 2) * (np.cos(2 * np.pi * 80 * s) > -.35); im = im * (1 - .45 * line[..., None]) * (1 + .35 * stitch[..., None]); O = O * (1 - .35 * line)
    n = G.nrm(n); return im, ((n[..., ::-1] * .5 + .5) * 255 + .5).clip(0, 255).astype(np.uint8), O.clip(0, 255).astype(np.uint8)
def mend(im, N, O):
    """the sculpt has the rest of a print beside the little finger, a sliver of orange between ragged light edges: it looked like a hole in every picture of a hand over the top. Knit of the back 3 cm in front of it is laid over it: colour, relief, shadow"""
    from scipy.spatial import cKDTree
    q = np.load(os.path.join(B, "gpu.npz")); S = im.shape[0]; uv = q["uv"]; A = np.c_[q["P"].astype(float), q["N"], q["T"][:, :3], q["T"][:, 3:]]; G_ = np.zeros((S, S, 10)); on = np.zeros((S, S), np.uint8); _spread(np.c_[uv[:, 0] * S - .5, (1 - uv[:, 1]) * S - .5], q["I"].astype(np.int64), A, G_, on)
    X = G_[..., :3]; back = (np.abs(G_).sum(-1) > 0) & (G_[..., 5] > .2); r = np.hypot((X[..., 0] - .034) / .021, (X[..., 1] + .033) / .0145); k = np.clip((1 - r) / .22, 0, 1) * back; k = k * k * (3 - 2 * k); to = np.nonzero(k > 0); near = np.nonzero(back & (np.abs(X[..., 0] - .066) < .030) & (np.abs(X[..., 1] + .022) < .026)); t = cKDTree(X[near][:, :2]); i = t.query(X[to][:, :2] + [.031, .009])[1]; a = (near[0][i], near[1][i]); w = k[to][:, None]
    tone = np.median(im[to[0][k[to] < .5], to[1][k[to] < .5]], 0) / np.median(im[a], 0); im[to] = im[to] * (1 - w) + im[a] * tone * w; O[to] = O[to] * (1 - w[:, 0]) + O[a] * w[:, 0]
    n = N[..., ::-1].astype(np.float32) / 255 * 2 - 1; side = lambda p: (lambda Nm, T: (G.nrm(T - Nm * (T * Nm).sum(1, keepdims=True)), Nm, np.sign(G_[p][:, 9:])))(G.nrm(G_[p][:, 3:6]), G_[p][:, 6:9]); (T0, N0, s0), (T1, N1, s1) = side(a), side(to); d = T0 * n[a][:, :1] + np.cross(N0, T0) * s0 * n[a][:, 1:2]; m = np.c_[(d * T1).sum(1), (d * np.cross(N1, T1) * s1).sum(1), n[a][:, 2]]; n[to] = G.nrm(n[to] * (1 - w) + m * w); N = N.copy(); N[to] = ((n[to][:, ::-1] * .5 + .5) * 255 + .5).clip(0, 255).astype(np.uint8); return im, N, O
def tex():
    import cv2
    a = cv2.imread(os.path.join(B, "raw_a", "tex_glove_slim_basecolor.png")); n = cv2.imread(os.path.join(B, "normal.png")); ao = cv2.imread(os.path.join(B, "ao.png"), 0); S = 2048
    from light import glb
    old = cv2.imread(os.path.join(A, "move_a.webp"), -1); oldf = cv2.imread(os.path.join(A, "move_f.webp"), -1); m = glb(["GloveR"])["GloveR"][0]; uv = m["TEXCOORD_0"]; c = m["COLOR_0"]; sm = lambda im, uv: im[np.clip((uv[:, 1] * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((uv[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
    lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
    o = sm(old, uv); q = np.load(os.path.join(B, "gpu.npz")); w = sm(a, np.c_[q["uv"][:, 0], 1 - q["uv"][:, 1]]); out = q["ao"][:, 0] > .35; ol = lin(o[:, 2::-1] / 255.0); wl = lin(w[out][:, ::-1] / 255.0); bright = ol.sum(1) > np.percentile(ol.sum(1), 40); print("first glove linear", np.median(ol[bright], 0).round(3), "roughness", np.median(o[bright, 3]) / 255, "f0", np.median(sm(oldf, uv)[bright], 0) / 255, "nap", np.median(c[bright, 3]) / 255., c.dtype, "| new", np.median(wl, 0).round(3))
    k = np.median(ol[bright], 0) / np.median(wl, 0); print("lifted by", k.round(2)); im = lin(cv2.resize(a, (S, S), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255) * k * GAIN; g = im.mean(-1); print_ = cv2.GaussianBlur((im.max(-1) - im.min(-1) > .55 * im.max(-1)).astype(np.float32), (0, 0), 3) > .1
    calm = cv2.GaussianBlur(cv2.medianBlur((np.clip(srgb(g), 0, 1) * 255).astype(np.uint8), 31), (0, 0), 3) / 255.0; calm = lin(calm); mid = np.median(g); k_ = np.clip(mid / np.maximum(calm, 1e-3), .3, 3.0)          # the strips between back and palm came out light: down to the grey of the knit; the darker suede of the palm stays darker
    im *= np.where(print_, 1.12 / GAIN, k_ ** np.where(calm > mid, .95, FLAT))[..., None]; N = cv2.resize(n, (S, S), interpolation=cv2.INTER_AREA); O = cv2.resize(ao, (S, S), interpolation=cv2.INTER_AREA); im, N, O = cuff(im, N, O); im, N, O = mend(im, N, O); im = np.clip(im, 0, .9); im = srgb(im).astype(np.float32); cv2.imwrite(os.path.join(A, "glove_a.webp"), (np.clip(im[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 93])
    cv2.imwrite(os.path.join(A, "glove_n.webp"), np.dstack([O, N[..., 1], N[..., 2]]), [cv2.IMWRITE_WEBP_QUALITY, 96])
    import re
    from PIL import Image, ImageDraw
    s = 32; im = Image.new("L", (24 * s, 24 * s), 0); d = ImageDraw.Draw(im); q_ = lambda *p: [(x * s, y * s) for x, y in p]; d.polygon(q_((17.3041, 3.541), (13.6323, 3.541), (20.3283, 20.459), (24, 20.459)), fill=255); d.polygon(q_((6.6959, 3.541), (0, 20.459), (3.7442, 20.459), (5.1135, 16.9063), (12.1187, 16.9063), (13.488, 20.4591), (17.2322, 20.4591), (10.5363, 3.5409)), fill=255); d.polygon(q_((6.3247, 13.7642), (8.6161, 7.8186), (10.9075, 13.7642)), fill=0); im.resize((256, 256), Image.LANCZOS).save(os.path.join(A, "glove_mark.png"))
def data():
    q = np.load(os.path.join(B, "gpu.npz")); L = np.load(os.path.join(B, "light.npz")); f = np.load(os.path.join(B, "fists.npz")); s = np.load(os.path.join(B, "spokes.npz")); b = np.load(os.path.join(B, "blades.npz")); le = np.load(os.path.join(B, "lever.npz")); fi = np.load(os.path.join(B, "film.npz")); out = bytearray(); H = {}
    def put(name, a): H[name] = [len(out), a.nbytes]; out.extend(a.tobytes()); out.extend(b"\0" * (-len(out) % 16))
    put("pos", q["P"].astype(np.float32)); put("nor", q["N"].astype(np.float32)); put("tan", q["T"].astype(np.float32)); uv = q["uv"].copy(); uv[:, 1] = 1 - uv[:, 1]; put("uv", uv.astype(np.float32)); put("bones", q["J"].astype(np.uint8)); put("weights", q["V"].astype(np.uint8)); c = np.zeros((len(q["P"]), 4), np.uint8); c[:, 0] = np.clip(q["ao"][:, 1] / np.maximum(q["ao"][:, 0], .05), 0, 1) * 255; c[:, 1] = q["fin"] * 40; put("extra", c); put("idx", q["I"].astype(np.int32)); put("idx_left", q["I"][:, ::-1].astype(np.int32))
    for k in ("L_diff", "L_film", "L_eye", "R_diff", "R_film", "R_eye", "lever_diff", "lever_film", "lever_eye"): v = L[k]; v = v[None] if v.ndim == 2 else v; put(k, v.transpose(0, 2, 1).astype(np.float32))          # angle, picture, nine numbers
    dg = np.degrees; put("fists", dg(f["q"]).astype(np.float32)); put("middle", dg(b["middle"]).astype(np.float32)); put("spokes", dg(s["d"]).astype(np.float32)); put("blades", dg(b["q"]).astype(np.float32)); put("lever_q", dg(np.r_[le["q"].ravel(), le["thumb"].ravel()]).astype(np.float32)); put("thumbs", dg(f["thumb"]).astype(np.float32)); put("film_q", dg(fi["q"]).astype(np.float32)); put("film_b", dg(fi["b"]).astype(np.float32))
    fr = lambda H_, w, e: np.concatenate([H_.transpose(0, 2, 1).reshape(len(H_), 9), w, e], 1).astype(np.float32); put("lever_f", fr(le["H"], le["w"], le["e"])); put("film_f", fr(fi["H"], fi["w"], fi["e"])); g = R.g
    import hand_rig as HR
    HR.B = os.environ.get("CAR_BUILD", HR.B); grip = np.array(HR.D_["pose_deg"]["grip"], float).reshape(-1); close = {k: (np.minimum(v["v"][:, :15], 0) / grip).round(4).tolist() for k, v in HR.curves().items()}
    J = dict(lever_line=np.c_[le["line"], le["turn"]].round(6).reshape(-1).tolist(), lever_point=le["point"].round(6).reshape(-1).tolist(), close=close, at=H, points=len(q["P"]), joints=g.J[:, :3].round(6).reshape(-1).tolist(), hinges=g.hinge.round(6).reshape(-1).tolist(), out=g.up.round(6).reshape(-1).tolist(), along=g.d[:, 0].round(6).reshape(-1).tolist(), blade_u=[int(b["u"][0]), 10, len(b["u"])], blade_g=[int(x) for x in b["g"]], film_h=[-70, 10, 15], angles=L["angles"].tolist(), angles_spec=L["angles_spec"].tolist(), note="docs/gloves.md, tools/car/glove")
    open(os.path.join(A, "glove.bin"), "wb").write(out); json.dump(J, open(os.path.join(A, "glove.json"), "w")); print("glove.bin", len(out) // 1024, "KB")
if __name__ == "__main__":
    for a in sys.argv[1:]: t0 = time.time(); globals()[a](); print(a, "%.0f s" % (time.time() - t0), flush=True)
    import subprocess, sys; subprocess.run([sys.executable, os.path.join(REPO, "tools", "meshorder.py")], check=True)          # triangles in an order that the graphics card likes
