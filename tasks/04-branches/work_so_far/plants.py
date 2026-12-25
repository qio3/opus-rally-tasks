"""Game versions of the film plants. Every bough, spray, frond and dead branch stands where the film's generator put it; its needles and leaves are a picture of a real twig of the same length (cards.Arch)."""
import numpy as np, src, look
from cards import Arch, Photo, Soup, CLASS, nrm, quads, tube, S, NONE
from bones import Bones
F = src.F; Z = np.array([0., 0., 1.]); H = np.array([[0.0, .5, 1.0]])
def face_normals(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); return np.repeat(nrm(n)[:, None], 3, 1)
def local(T, O, A): return (T - O) @ np.stack(A, 1)                                   # triangles in the axes A (x, y, z)
def pick(lengths, want):
    """for every wanted length the unit with the nearest one, no unit twice"""
    used, o = set(), []
    for w in want:
        for k in np.argsort(np.abs(np.asarray(lengths) - w)):
            if k not in used: used.add(int(k)); o.append(int(k)); break
    return o
def nearest(arch, l, rng):
    """picture index per unit: nearest length, at random among pictures of similar length"""
    L = np.array([a.L for a in arch]); c = np.abs(np.log(np.maximum(l, .02))[:, None] - np.log(L)[None]) + rng.uniform(0, .16, (len(l), len(L))); return c.argmin(1)

# ------------------------------------------------------------------ real needles
def needles(rng, P, D, l, sag, S_, a0, a2, step=.0010, nl=.0265, w=.0044, flat=.72):
    """round spruce shoots: needles all around the axis, pointing forward; plus the woody axis"""
    n = np.maximum(3, np.round(l / step)).astype(int); own, k = F.spread(n); r = (k + .5) / n[own]; D = nrm(D); S_ = nrm(S_ - D * (S_ * D).sum(1, keepdims=True)); N = np.cross(D, S_); a = rng.uniform(0, 2 * np.pi, len(own)); O = nrm(np.cos(a)[:, None] * S_[own] + flat * np.sin(a)[:, None] * N[own]); f = np.cos(np.radians(rng.normal(50, 9, len(own))))
    sz = nl * rng.uniform(.75, 1.15, len(own)) * (1 - .35 * r ** 6) * np.minimum(1, .55 + r * 4); B = P[own] + D[own] * (l[own] * r)[:, None] - Z * (sag[own] * l[own] * r * r)[:, None]; d = D[own] * f[:, None] + O * np.sqrt(np.maximum(0, 1 - f * f))[:, None]; q = nrm(np.cross(d, rng.normal(0, 1, d.shape))) * (w * .5); V = np.stack([B - q, B + q, B + d * sz[:, None]], 1)
    A = np.empty((len(own), 3, 3)); A[..., 0] = np.clip(a0[own] + rng.normal(0, .10, len(own)), 0, 1)[:, None]; A[..., 1] = r[:, None] * .55 + np.array([.1, .1, .45]); A[..., 2] = a2[own][:, None]; return V, A, own
def shoot_tris(l, m, rng):
    """triangles, colours, normals of side shoots m (indices) of a spruce with the generator's variables l"""
    m = np.asarray(m); inv = np.full(l["m"], -1); inv[m] = np.arange(len(m)); c0 = np.full(len(m), .5); dp = l["depth"][m]
    V1, A1, o1 = needles(rng, l["p"][m], l["d2"][m], l["l2"][m], l["h2"][m], l["sd"][m], c0, dp); j = np.where(inv[l["o3"]] >= 0)[0]; k = inv[l["o3"][j]]
    V, A, o = [V1], [A1], [o1]
    if len(j): V2, A2, o2 = needles(rng, l["p3"][j], l["d3"][j], l["l3"][j] * 1.45, np.full(len(j), .1), l["s3"][j], c0[k], dp[k] * (.75 + .25 * l["r"][j]) if len(l["r"]) == len(l["o3"]) else dp[k]); V.append(V2); A.append(A2); o.append(k[o2])
    V, A, o = np.concatenate(V), np.concatenate(A), np.concatenate(o); C = look.leaf("needles", A)
    E = l["E"][m]; W = np.array([1, .7, .25])[None] * (.0010 + .0035 * l["l2"][m])[:, None]; sd = nrm(np.cross(l["d2"][m], Z)); g = src.Geo(); F.ribbons(g, E, W, sd, 0, np.zeros((len(m), 3, 3))); v, f = g.V[0], g.F[0]; V = np.concatenate([V, v[f]]); C = np.concatenate([C, np.full((len(f), 3, 3), 1.) * look.color("spruce_bark", np.zeros(3)) * 1.1]); o = np.concatenate([o, np.repeat(np.arange(len(m)), len(f) // len(m))]); return V, C, face_normals(V), o

# ------------------------------------------------------------------ pictures
A = {}                                                                              # family -> list of Arch
def solid(name, group, kind, k=1.0, size=.16):
    c = look.color(kind, np.zeros(3)) * k; v = np.array([[[0, 0, 0], [size, 0, 0], [size, size, 0]], [[0, 0, 0], [size, size, 0], [0, size, 0]]], float); a = Arch(name, v, np.full((2, 3, 3), 1.) * c, np.full((2, 3, 3), 1.) * Z, 400, group, pad=0); A[name] = [a]; return a
def whole(name):
    """a plant of single pieces with their photographs up to its top (near.py), as triangles with the twig each of them sits on"""
    import near
    was, near.TOP = near.TOP, 99.; so, g = [f for k, f in near.KIND if name.startswith(k)][0](name); near.TOP = was; return near.drawn(so), g
def of_unit(T, O):
    """triangles of the pieces that sit on the twig with its foot at O"""
    return np.where(np.abs(T[5] - O).max(1) < 2e-5)[0]
def mean_colour(V, C): w = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1); return (C.mean(1) * w[:, None]).sum(0) / w.sum()
def spruce_pictures():
    """side branches: the pieces of the near level seen from above, so near and far the same photographs lie on the same twigs. Colour = mean of the film's needles (shoot_tris)"""
    rng = np.random.default_rng(7); T, g = whole("SPRUCE_EDGE_B"); l = g.loc; out = []
    for w in (.80, .74, .66, .60, .54, .48, .43, .38, .33, .33, .28, .24, .20, .16, .12, .08):
        c = np.abs(l["l2"] - w) + 9 * (l["h2"] > .30) + 9 * (l["depth"] < .45) + np.where([m in {a.unit for a in out} for m in range(l["m"])], 9, 0); m = int(c.argmin()); E = l["E"][m]; X = nrm(E[2] - E[0]); Y = nrm(np.cross(np.cross(l["sd"][m], X) * -1, X)); N = np.cross(X, Y)
        if N[2] < 0: Y, N = -Y, -N
        k = of_unit(T, E[0]); R = np.stack([X, Y, N], 1); V0, C0, _, _ = shoot_tris(l, [m], rng); a = Photo("shoot%.2f" % w, (T[0][k] - E[0]) @ R, T[2][k], T[3][k], T[4][k], T[1][k] @ R, 820, "needles", mean=mean_colour(V0, C0) * NEEDLES); a.L = float(np.linalg.norm(E[2] - E[0])); a.unit = m; out.append(a)
    A["shoot"] = out
NEEDLES = np.array([1.85, 1.72, 1.48])          # less mirror and more colour of their own than in the film (SPEC in flora.gdshader)
DEAD_R = 1.0
def dead_branch(d, b, rng, half=None, main=False):
    """one dead branch straightened: twigs on both sides; half = +1 / -1 keeps the twigs that rise on that side"""
    m = np.where(d["own"] == b)[0]; path = d["path"][b]; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; x0 = np.interp(np.clip(d["s"][m], 0, .99999), np.linspace(0, 1, len(path)), seg); T = d["t"][m]; Y = -d["sd"][m]; U = np.cross(T, Y); R = np.stack([T, Y, U], 2); base = d["p"][m]
    tw = d["tw"][m]; mid = np.einsum("ni,nij->nj", tw[:, 2] - base, R); keep = np.ones(len(m), bool) if half is None else (mid[:, 1] * mid[:, 2] * half >= 0); V, o = [], []
    def rib(P, W, own):
        g = src.Geo(); F.ribbons(g, P, W, nrm(np.cross(P[:, -1] - P[:, 0], Z + rng.normal(0, .25, (len(P), 3)))), 0, np.zeros(P.shape)); V.append(g.V[0][g.F[0]]); o.append(np.repeat(own, len(g.F[0]) // len(P)))
    if keep.any(): rib(tw[keep], (np.array([[1, .7, .3]]) * (.0026 + .0062 * d["l"][m][keep][:, None])), np.where(keep)[0])
    inv = np.full(d["m"] if False else len(d["own"]), -1); inv[m[keep]] = np.where(keep)[0]; j = np.where(inv[d["o3"]] >= 0)[0]
    if len(j): T3 = d["T3"][j]; rib(T3, np.array([[1, .75, .35]]) * np.full((len(j), 1), .0026), inv[d["o3"][j]])
    if len(V): V, o = np.concatenate(V), np.concatenate(o); q = np.einsum("nki,nij->nkj", V - base[o][:, None], R[o]); q[..., 0] += x0[o][:, None]
    else: q = np.zeros((0, 3, 3))
    if main: g = src.Geo(); x = np.linspace(0, seg[-1], 8); F.ribbons(g, np.stack([x, 0 * x, 0 * x + .002], 1)[None], (1.25 * d["r"][b] * (1 - .8 * np.linspace(0, 1, 8)))[None], np.array([[0, 1., 0]]), 0, np.zeros((1, 8, 3))); q = np.concatenate([q, g.V[0][g.F[0]]])
    c = look.color("dead", np.zeros(q.shape[:1] + (1, 3))) * rng.uniform(.72, 1.28, (len(q), 1, 1)) * np.ones((1, 3, 1)); n = nrm(np.stack([rng.normal(0, .25, len(q)), rng.normal(0, .7, len(q)), np.ones(len(q))], 1))[:, None] * np.ones((1, 3, 1)); return q, c, n
def dead_pictures():
    """whole dead branches, photographs as they are (near_src, "bare"): foot at the left"""
    import near
    L = near.cell("bare"); dead = look.color("dead", np.zeros(3)); g3 = np.array([.3, .59, .11])
    for key, dens in (("dead_p", 620), ("dead_m", 420)):
        A[key] = []
        for i, c in enumerate(L):
            m = c.mean; f = (dead @ g3) / (m @ g3) * ((dead / (dead @ g3)) / (m / (m @ g3))) ** .4; h = .95; q = lambda *k: np.array([[k]], float); P4 = np.array([[0, c.x0 * -h, 0], [h, c.x0 * -h, 0], [h, c.x1 * -h, 0], [0, c.x1 * -h, 0]]); uv = np.array([[c.x0, 0], [c.x0, 1], [c.x1, 1], [c.x1, 0]]); uv = np.stack([(c.px + c.fx + uv[:, 0] * c.h0) / S, (c.py + c.fy - uv[:, 1] * c.h0) / S], 1); F_ = np.array([[0, 1, 2], [0, 2, 3]])
            a = Photo("%s%d" % (key, i), P4[F_], uv[F_], [c.layer] * 2, np.full((2, 3, 3), 1.) * f, np.full((2, 3, 3), 1.) * Z, dens, "dead"); a.L = h; A[key].append(a)
    solid("wood_dead", "dead", "dead")

# ------------------------------------------------------------------ cards along a curved limb
def strip(soup, arch, P, Sd, roll, fold, ys, tint, flex, phase, cls, K=4, turn=0.0, bone=NONE):
    """arch per unit; P (n,k,3) limb, Sd (n,3) sideways (left), roll (n,) tilt of a flat strip, fold (n,) drop of both halves per metre sideways, ys width scale, flex (base, tip)"""
    n, k = P.shape[:2]; L = np.array([a.L for a in arch]); x0, x1, y0, y1 = (np.array([getattr(a, q) for a in arch]) for q in ("x0", "x1", "y0", "y1")); d, px, py, lay = (np.array([getattr(a, q) for a in arch], float) for q in ("d", "px", "py", "layer")); seg = np.linalg.norm(np.diff(P, axis=1), axis=2); arc = np.concatenate([np.zeros((n, 1)), np.cumsum(seg, 1)], 1); kx = arc[:, -1] / L
    fr = np.linspace(0, 1, K)[None] * (x1 - x0)[:, None] + x0[:, None]; X = fr * kx[:, None]; C = np.empty((n, K, 3)); T = np.empty((n, K, 3))                # stations in the picture and on the limb
    for i in range(n):
        for q in range(3): C[i, :, q] = np.interp(X[i], arc[i], P[i, :, q])
        a, b = nrm(P[i, 1] - P[i, 0]), nrm(P[i, -1] - P[i, -2]); lo, hi = X[i] < 0, X[i] > arc[i, -1]; C[i, lo] = P[i, 0] + X[i, lo, None] * a; C[i, hi] = P[i, -1] + (X[i, hi, None] - arc[i, -1]) * b
    T[:, 1:-1] = C[:, 2:] - C[:, :-2]; T[:, 0] = C[:, 1] - C[:, 0]; T[:, -1] = C[:, -1] - C[:, -2]; T = nrm(T); Y = nrm(Sd[:, None] - T * (Sd[:, None] * T).sum(-1, keepdims=True)); U = np.cross(T, Y); c, s = np.cos(roll)[:, None, None], np.sin(roll)[:, None, None]; Y, U = Y * c + U * s, U * c - Y * s
    folded = fold is not None; cols = ([y0, 0 * y0, y1] if folded else [y0, y1]); nc = len(cols); v, nn, tt, uv, mi = [], [], [], [], []
    for y in cols:
        yy = y * ys; z = -np.abs(yy) * fold if folded else 0 * yy; v.append(C + Y * yy[:, None, None] + U * z[:, None, None]); g = -np.sign(yy) * fold if folded else 0 * yy; nn.append(U - Y * g[:, None, None]); tt.append(T); uv.append(np.stack([(px[:, None] + (fr - x0[:, None]) * d[:, None]) / S, np.broadcast_to((py + (y - y0) * d)[:, None], (n, K)) / S], -1)); t = np.linspace(0, 1, K)[None] ** 1.3; mi.append(np.stack([np.broadcast_to(flex[0] + (flex[1] - flex[0]) * t, (n, K)), np.broadcast_to(np.asarray(phase)[:, None], (n, K)), np.full((n, K), turn), np.full((n, K), float(cls))], -1))
    st = lambda q: np.stack(q, 2).reshape(n * K * nc, -1); f = []
    for a in range(K - 1):
        for b in range(nc - 1): i = a * nc + b; f += [(i, i + nc, i + nc + 1), (i, i + nc + 1, i + 1)]
    f = (np.array(f)[None] + (np.arange(n) * K * nc)[:, None, None]).reshape(-1, 3); r = lambda q: np.repeat(np.asarray(q, float), K * nc, 0); soup.add(st(v), st(nn), st(tt), 1.0, st(uv), r(lay), r(tint), st(mi), f, off=0.0 if folded else np.stack([np.broadcast_to((y * ys)[:, None], (n, K)) for y in cols], 2).ravel(), piv=st([C] * nc), bone=np.repeat(np.asarray(bone) * np.ones(n, int), K * nc), ext=r(np.stack([0 * L, np.maximum(-y0, y1) * ys], 1)))
def resample(P, K):
    n, k = P.shape[:2]; x = np.linspace(0, k - 1, K); i = np.minimum(x.astype(int), k - 2); t = (x - i)[None, :, None]; return P[:, i] * (1 - t) + P[:, i + 1] * t
def clump_tint(kind, c): r = look.RAMP[kind]["stops"]; return look.grade(look.ramp(r, c), look.RAMP[kind]["gain"]) / look.grade(look.ramp(r, np.array([.5])), look.RAMP[kind]["gain"])

# ------------------------------------------------------------------ whole plants
BARKS = dict(spruce=np.array([.060, .049, .041]), birch=np.array([.40, .385, .34]))          # mean colour of the two pages of bark
def moss_at(h, seed=0.0, k=1.0): return np.clip(1.25 - h * .55 + .35 * np.sin(h * 4.1 + seed), 0, 1) ** 1.5 * k      # how much moss covers a trunk at the height h
def birch_tint(f):
    """a birch is dark at its foot and brown in its crown; f = share of the height"""
    f = np.asarray(f, float); t = np.ones(f.shape + (3,)); g = np.clip((.52 - 5.5 * f) * 3, 0, 1)[..., None] * .8; t = t * (1 - g) + np.array([.17, .155, .135]) * g; g = np.clip((f - .55) * 2.6, 0, 1)[..., None]; return t * (1 - g) + np.array([.38, .28, .22]) * g
def bark_colour(kind, h, trunk):
    """mean colour of the wood of the far pictures at the height h"""
    h = np.asarray(h); one = np.ones(h.shape + (3,))
    if kind == "birch_bark": return BARKS["birch"] * (birch_tint(h / max(h.max(), 1e-3)) if trunk else one * [.38, .28, .22])
    c = BARKS["spruce"] * one * (1.0 if trunk else .8); g = (moss_at(h) * .6)[..., None] if trunk else 0.0; return c * (1 - g) + np.asarray(MOSS) * BARKS["spruce"] * g
BARK = {}                                                                           # name -> (layer, tiles per page), filled by build.py
def stem_line(part, sides):
    v = part[1].reshape(-1, sides + 1, 3).astype(float); c = v[:, :sides].mean(1); return c, np.linalg.norm(v[:, :sides] - c[:, None], axis=2).mean(1)
def stem(soup, C, R, sides, hs, bark, uvt, moss=None, flex=0.0, seed=0, tint=(1, 1, 1), bone=NONE):
    """trunk through the centre line C with radius R, rings at the heights hs"""
    lay, tiles = BARK[bark]; P = np.stack([np.interp(hs, C[:, 2], C[:, k]) for k in range(3)], 1); P[:, 2] = hs; r = np.interp(hs, C[:, 2], R); nu = max(1, round(2 * np.pi * R.max() / uvt)); K = len(hs); uv = np.stack([np.full(K, seed * .37 % 1), hs / uvt, np.full(K, float(nu))], 1) / tiles; t = np.ones((K, 3)) * np.asarray(tint, float)
    if bark == "birch": t = t * birch_tint(np.clip(hs / hs[-1], 0, 1))
    tube(soup, P[None], r[None], sides, uv[None], lay, t[None], np.stack([np.full(K, flex), np.zeros(K), np.zeros(K), np.zeros(K)], 1)[None], np.broadcast_to(np.asarray(bone), (K,))[None])
    # the foot spreads into roots; moss sits on it all round and climbs higher on one side
    a = np.arange(sides + 1) * 2 * np.pi / sides; v = soup.c["v"][-1].reshape(K, sides + 1, 3).copy(); foot = np.exp(-np.maximum(hs, 0) / .22)[:, None] * min(1, R.max() / .08); lobe = np.maximum(np.cos(3 * a + seed) + .6 * np.cos(5 * a + 2 * seed), -.6)[None]; lobe[:, -1] = lobe[:, 0]; v = P[:, None] + (v - P[:, None]) * (1 + foot * (.10 + .30 * lobe))[..., None]; soup.c["v"][-1] = v.reshape(-1, 3)
    if moss is not None: side = .5 + .5 * np.cos(a - seed * 1.7)[None]; g = np.clip(moss_at(hs, seed)[:, None] * (.35 + .75 * side) + foot * .5, 0, .92)[..., None]; side[:, -1] = side[:, 0]; c = t[:, None] * (1 - g) + np.asarray(moss) * g; c[:, -1] = c[:, 0]; soup.c["tint"][-1] = c.reshape(-1, 3)
MOSS = (1.25, 2.15, .50)
def limbs(soup, P, R, bark, tint=1.0, sides=3, phase=None, flex=.35, bone=NONE):
    lay, tiles = BARK[bark]; n, K = P.shape[:2]; arc = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); uv = np.stack([np.repeat((np.arange(n) * .37 % 1)[:, None], K, 1), arc / .3, np.repeat(np.clip(2 * np.pi * np.max(R * np.ones((n, K)), 1) / .3, .18, 1.)[:, None], K, 1)], -1) / tiles; ph = np.zeros(n) if phase is None else phase; misc = np.stack([np.linspace(0, flex, K)[None] * np.ones((n, 1)), np.repeat(ph[:, None], K, 1), np.zeros((n, K)), np.zeros((n, K))], -1); tube(soup, P, R, sides, uv, lay, np.broadcast_to(np.asarray(tint, float), (n, K, 3)), misc, bone)
def dead_cards(soup, d, lod, rng, bid, keep=1.0, sides=3, kind=1.0):
    n = d["n"]; j = np.where(rng.uniform(0, 1, n) < keep)[0]; P = d["path"][j]; L = d["L"][j]; ph = rng.uniform(0, 1, len(j)); ti = rng.uniform(.72, 1.28, len(j))[:, None] * np.array([[1, .985, .97]]) * kind; Sd = nrm(np.cross(Z, P[:, -1] - P[:, 0]))
    if lod == 0:
        w = A["wood_dead"][0]; uv0 = np.array([(w.px + w.w * .5) / S, (w.py + w.h * .5) / S]); q = resample(P, 5)[:, :3]; r = DEAD_R * d["r"][j][:, None] * np.array([[1, .72, .46]]); uv = np.zeros((len(j), 3, 3)); uv[..., :2] = uv0; tube(soup, q, r, sides, uv, w.layer, np.repeat(ti[:, None], 3, 1) * .8, np.stack([np.linspace(0, .25, 3)[None] * np.ones((len(j), 1)), np.repeat(ph[:, None], 3, 1), np.zeros((len(j), 3)), np.full((len(j), 3), 11.0)], -1), bid[j])
        for ro in (.25, 1.45): a = A["dead_p"]; k = rng.integers(0, len(a), len(j)); strip(soup, [a[i] for i in k], P, Sd, np.full(len(j), ro) + rng.normal(0, .25, len(j)), None, np.clip(L * 1.45, .5, 1.6) / a[0].L, ti, (0, .5), ph, 11, K=5, turn=.4, bone=bid[j])
    else: a = A["dead_m"]; k = rng.integers(0, len(a), len(j)); strip(soup, [a[i] for i in k], P, Sd, rng.choice([-.35, .35], len(j)) + rng.normal(0, .1, len(j)), None, np.clip(L * 1.7, .6, 1.9) / a[0].L, ti, (0, .5), ph, 11, K=2, turn=.6, bone=bid[j])
def trunk_bones(b, C, R, H):
    """trunk as two bones; returns (lower, upper) and the height of the joint. The lower one is about as long as the front of the car is high"""
    j = min(1.1, .3 * H); at = lambda q: np.stack([np.interp(q, C[:, 2], C[:, k]) for k in range(3)], -1); a = b.add(at(np.linspace(0, j, 5))[None], np.interp(min(.4, j), C[:, 2], R), "trunk", 0, 0); return a[0], b.add(at(np.linspace(j, H, 9))[None], np.interp(j, C[:, 2], R), "trunk", 0, 1, a, 1.0)[0], j
def on_trunk(z, lo, up, j, H):
    """parent and place on it for something that grows out of the trunk at the height z"""
    q = z > j; return np.where(q, up, lo), np.where(q, (z - j) / (H - j), z / j).clip(0, 1)
def share(L): return L ** 2 / max((L ** 2).sum(), 1e-9) * .5                          # mass of the limbs against the wood they grow on
def dead_bones(b, d, parent=-1, x=0.0, level=0): L = d["L"]; return b.add(d["path"], d["r"], "dead", np.minimum(.30 * L, .35), level, parent, x, 0.0 if level == 0 else share(L) * .2)
def spruce(name, lod, young=False):
    g, m = src.make([name])[name]; l = g.loc; so = Soup(); rng = np.random.default_rng(l["seed"]); Ht = l["H"]; C, R = stem_line(g.parts[0], 20); kind = "needles_young" if young else "needles"; young_k = look.grade(look.ramp(look.RAMP["needles_young"]["stops"], np.array([.5])), look.RAMP["needles_young"]["gain"]) / look.grade(look.ramp(look.RAMP["needles"]["stops"], np.array([.5])), look.RAMP["needles"]["gain"]) if young else 1.0
    hs = (np.r_[-.12, 0, .12, .35, .8, 1.6, 2.8, 4.2, 6, 8, 10.5, 13, 16, 20] if lod == 0 else np.r_[-.12, .1, .5, 2.2, 5, 9, 14, 20]) * (Ht / 16.5 if Ht < 8 else 1); hs = np.r_[hs[hs < Ht * .97], Ht]; bo = Bones(); lo, up, zj = trunk_bones(bo, C, R, Ht); par, xp = on_trunk(l["B"][:, 0, 2], lo, up, zj, Ht); bid = bo.add(l["B"], l["br"], "bough", np.minimum(.32 * l["L"] ** .86, .5), 2, par, xp, share(l["L"]))
    if hasattr(g, "dead"): par, xp = on_trunk(g.dead["path"][:, 0, 2], lo, up, zj, Ht); did = dead_bones(bo, g.dead, par, xp, 2)
    so.bones, new = bo.table(); bid = new[bid]; btop = new[up]; stem(so, C, R, 10 if lod == 0 and not young else 6 if lod == 0 else 5, hs, "spruce", .35, MOSS, seed=l["seed"], bone=np.where(hs > zj, new[up], new[lo]))
    ph = rng.uniform(0, 1, l["nb"]); B, Lb = l["B"], l["L"]; E = l["E"]
    j = np.where(Lb > ((.25 if not young else .3) if lod == 0 else .9))[0]
    if len(j): K = 4 if lod == 0 else 2; limbs(so, resample(B[j], K), l["br"][j][:, None] * np.interp(np.linspace(0, 1, K), [0, .33, .66, 1], [1, .72, .42, .14])[None], "spruce", phase=ph[j], tint=.8, bone=bid[j])
    # side shoots: all of them near by, every second or third and larger ones further away
    q = l["l2"] > ((.07 if not young else .06) if lod == 0 else .10); m = np.where(q)[0]; big = 1.04
    if lod: step = 2; m = m[(np.arange(len(m)) + l["own"][m]) % step == 0]; big = 1.04 * 1.38
    X = E[m, 2] - E[m, 0]; ln = np.linalg.norm(X, axis=1); X = nrm(X); a = A["shoot"]; k = nearest(a, ln * (1 if lod == 0 else 1.2), rng); up = nrm(Z + rng.normal(0, .30 if lod == 0 else .42, (len(m), 3))); Y = nrm(np.cross(up, X)); fl = l["s"][m]; ti = clump_tint(kind, l["clump"][m]) * young_k * (l["depth"][m] * .45 + .60)[:, None] / (.45 * .8 + .60); sc = ln / np.array([a[i].L for i in k]) * big; quads(so, [a[i] for i in k], E[m, 0] - X * (0 if lod == 0 else .16) * ln[:, None], X, Y, sc, ti, fl, ph[l["own"][m]], 1, turn=.42, flex0=fl * .8, bone=bid[l["own"][m]], piv=E[m, 0])
    # leader
    a = A["shoot"][3]; o = np.array([np.interp(Ht - .55, C[:, 2], C[:, k]) for k in range(3)]); X = np.array([[0, 0, 1.], [0, 0, 1.]]); Y = np.array([[1., 0, 0], [0, 1., 0]]); quads(so, [a, a], np.stack([o, o]), X, Y, np.full(2, .62 / a.L), np.ones((2, 3)) * young_k, .2, 0.0, 1, bone=btop)
    if hasattr(g, "dead"): dead_cards(so, g.dead, lod, rng, new[did], 1.0)
    return so.get(), g

# ------------------------------------------------------------------ birch, rowan, bushes
BROAD = dict(BIRCH_GREEN_A=("birch", "leaf_green"), BIRCH_GREEN_B=("birch", "leaf_green"), BIRCH_YELLOW_A=("birch", "leaf_yellow"), BIRCH_MIXED_A=("birch", "leaf_mixed"), ROWAN_GREEN_A=("rowan", "leaf_green"), ROWAN_ORANGE_A=("rowan", "leaf_orange"), ROWAN_ORANGE_B=("rowan", "leaf_orange"), ROWAN_MIXED_A=("rowan", "leaf_mixed"),
             BUSH_WILLOW_A=("willow", "leaf_willow"), BUSH_WILLOW_B=("willow", "leaf_willow"), BUSH_ALDER_A=("alder", "leaf_green"), BUSH_BIRCH_A=("bbirch", "leaf_mixed"), BUSH_YELLOW_A=("yellow", "leaf_yellow"))
FAM = {("birch", "leaf_green"): "BIRCH_GREEN_A", ("birch", "leaf_yellow"): "BIRCH_YELLOW_A", ("birch", "leaf_mixed"): "BIRCH_MIXED_A", ("rowan", "leaf_green"): "ROWAN_GREEN_A", ("rowan", "leaf_orange"): "ROWAN_ORANGE_A", ("rowan", "leaf_mixed"): "ROWAN_MIXED_A", ("willow", "leaf_willow"): "BUSH_WILLOW_A", ("alder", "leaf_green"): "BUSH_ALDER_A", ("bbirch", "leaf_mixed"): "BUSH_BIRCH_A", ("yellow", "leaf_yellow"): "BUSH_YELLOW_A"}
def spray_frames(l):
    """axes of every second order branch: x along its chord, y1 = up across it, y2 = to the side"""
    B = l["B2"]; X = B[:, -1] - B[:, 0]; ln = np.linalg.norm(X, axis=1); X = nrm(X); ref = np.where(np.abs(X[:, 2:3]) > .92, np.c_[B[:, 0, :2] * -1, 0 * ln + .05], Z[None]); Y = nrm(ref - X * (ref * X).sum(1, keepdims=True)); return B[:, 0], X, Y, np.cross(X, Y), ln
def leaf_pictures():
    for (fam, kind), name in FAM.items():
        g, m = src.make([name])[name]; l = g.loc; O, X, Y, W, ln = spray_frames(l); rng = np.random.default_rng(l["seed"]); nl = np.bincount(l["o3"][l["ol"][l["j"]]] if len(l["j"]) == len(l["ol"]) else l["o3"][l["ol"]], minlength=l["m2"]); med = np.median(nl / ln); lf = [p for p in g.parts if p[0] == "leaves"][0]; V = lf[1].astype(float); per = len(V) // (l["nn"] * (l["comp"] * 2 + 1 if l["comp"] else 1)); leaf_own = np.repeat(l["o3"][l["ol"]][l["j"]] if len(l["j"]) == len(l["ol"]) else l["o3"][l["ol"]], len(V) // l["nn"]); tw = [p for p in g.parts if p[0] == "ribbons"][-1]; tv = tw[1].astype(float); town = l["o3"][np.repeat(np.arange(l["m3"]), len(tv) // l["m3"])]
        hi = ln.max(); wants = [w for w in ((.85, .66, .52, .40, .30, .20, .12) if fam in ("birch", "rowan") else (.38, .28, .21, .16, .12, .09)) if w < hi * 1.05]; L_ = np.where(np.abs(nl / ln / med - 1) < .6, ln, 9); up, sd = [], []
        T, _ = whole(name); leafy = T[6] > .5
        for i in pick(L_, wants):
            R = np.stack([X[i], Y[i], W[i]], 1); k = of_unit(T, O[i]); q = (T[0][k] - O[i]) @ R; n = (T[1][k] @ R) + rng.normal(0, .45, (len(k) // 4 + 1, 3)).repeat(4, 0)[:len(k), None]; f = lf[2][leaf_own[lf[2][:, 0]] == i]; a0 = lf[3][f].copy(); a0[..., 0] += .5 - a0[..., 0].mean(); mean = mean_colour(V[f], look.leaf(kind, a0)); c = q.mean(1).reshape(-1, 4, 3).mean(1).repeat(4, 0) if len(q) % 4 == 0 else q.mean(1); wood = ~leafy[k]
            for axis, lst in ((0, up), (1, sd)):
                s = wood | ((np.abs(c[:, 2]) <= np.abs(c[:, 1])) if axis == 0 else (np.abs(c[:, 2]) > np.abs(c[:, 1]))); M = np.eye(3) if axis == 0 else np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]).T      # second card: y = side, z = up turned to the viewer
                if (s & ~wood).sum() < 12: s = np.ones(len(q), bool)
                a = Photo("%s_%s_%.2f_%d" % (fam, kind, ln[i], axis), q[s] @ M, T[2][k][s], T[3][k][s], (T[4][k] * np.where(wood[:, None, None], [1, .92, .55], 1.))[s], n[s] @ M, 560, "leaves", mean=mean); a.L = float(ln[i]); lst.append(a)
        A[fam + kind + "0"], A[fam + kind + "1"] = up, sd
def broad(name, lod):
    fam, kind = BROAD[name]; g, m = src.make([name])[name]; l = g.loc; so = Soup(); rng = np.random.default_rng(l["seed"]); O, X, Y, W, ln = spray_frames(l); ph = rng.uniform(0, 1, l["m"]); br = l["o2"]; bark = "birch" if fam == "birch" else "spruce"; dark = 1.0 if fam == "birch" else 1.3; limbt = np.array([.38, .28, .22]) if fam == "birch" else np.array([.95, .93, .93])
    bo = Bones(); PS = l["PS"]; sp = np.minimum(.42 * l["L"] ** .9, .45)
    if l["stems"] == 1: C, R = stem_line(g.parts[0], 9); Ht = l["H"]; lo, up, zj = trunk_bones(bo, C, R, Ht); par, xp = on_trunk(l["P0"][:, 2], lo, up, zj, Ht); mass = share(l["L"])
    else:
        cut = .38; lo, up = bo.split(PS, l["RS"][:, 0], "stem", cut); so_, u_ = l["so"], l["u"]; q = u_ > cut; par = np.where(q, up[so_], lo[so_]); xp = np.where(q, (u_ - cut) / (1 - cut), u_ / cut); mass = np.zeros(l["m"])
        for i in range(l["stems"]): mass[so_ == i] = share(l["L"][so_ == i])
    bid = bo.add(l["B1"], l["r1"], "branch", sp, 2, par, xp, mass); so.bones, new = bo.table(); bid = new[bid]
    if l["stems"] == 1:
        hs = np.r_[(-.1, .06, .3, .8, 1.5, 2.4, 3.4, 4.6, 6, 7.5) if lod == 0 else (-.1, .2, 1.2, 3, 5.5)]; hs = np.r_[hs[hs < Ht * .95], Ht]; stem(so, C, R, 8 if lod == 0 else 5, hs, bark, .32, None if fam == "birch" else MOSS, seed=l["seed"], tint=(1, 1, 1) if fam == "birch" else (1.0, .97, .97), bone=np.where(hs > zj, new[up], new[lo]))
    else: K = 5 if lod == 0 else 3; limbs(so, resample(np.stack([stem_line(p, 6)[0] for p in g.parts[:l["stems"]]]), 5 if lod == 0 else 3), resample(np.stack([stem_line(p, 6)[1] for p in g.parts[:l["stems"]]])[..., None], 5 if lod == 0 else 3)[..., 0], bark, tint=limbt, sides=4 if lod == 0 else 3, flex=.3, bone=np.where(np.linspace(0, 1, K)[None] > cut, new[up][:, None], new[lo][:, None]))
    j = np.arange(l["m"]) if lod == 0 else np.where(l["L"] > np.median(l["L"]))[0]; limbs(so, resample(l["B1"][j], 4 if lod == 0 else 3), l["r1"][j][:, None] * np.interp(np.linspace(0, 1, 4 if lod == 0 else 3), [0, 1], [1, .15])[None], bark, tint=limbt, phase=ph[j], flex=.55, bone=bid[j])
    lo = l["o3"][l["ol"]]; cl = np.bincount(lo[l["j"]] if len(l["j"]) == len(lo) else lo, l["clump"], l["m2"]) / np.maximum(np.bincount(lo[l["j"]] if len(l["j"]) == len(lo) else lo, minlength=l["m2"]), 1); dep = np.bincount(lo[l["j"]] if len(l["j"]) == len(lo) else lo, l["dep"], l["m2"]) / np.maximum(np.bincount(lo[l["j"]] if len(l["j"]) == len(lo) else lo, minlength=l["m2"]), 1); inner = np.array(look.RAMP[kind].get("inner", look.DEF["inner"])); ti = clump_tint(kind, cl) * (inner + (1 - inner) * dep[:, None]) / (inner + (1 - inner) * .62); fl = .55 + .45 * l["s"]; ti = ti * (np.array([1.0, .91, .90]) if kind == "leaf_orange" else 1.0); cls = CLASS[kind]
    for axis, ax in ((0, Y), (1, W)):
        a = A[fam + kind + str(axis)]; u = np.arange(l["m2"]) if lod == 0 else np.arange(l["m2"])[np.arange(l["m2"]) % 2 == axis]; k = nearest(a, ln[u], rng); sc = ln[u] / np.array([a[i].L for i in k]) * (1.06 if lod == 0 else 1.45) * (1.18 if fam == "birch" else 1.12 if fam == "rowan" else 1.0); sc = np.clip(sc, .75, 2.4); quads(so, [a[i] for i in k], O[u], X[u], ax[u] if axis == 0 else ax[u], sc, ti[u], fl[u], ph[br[u]], cls, turn=(.22, .50)[axis], bone=bid[br[u]])
    return so.get(), g

# ------------------------------------------------------------------ gorse, heather
MOOR = dict(heather=np.array([1.0, 1.16, .82]), gorse=np.array([1.0, 1.0, 1.0]))          # colour of the pictures against the film's formula: heather in late autumn is brown and olive, not violet
def low_pictures():
    """shoots of gorse and whole stems of gorse and heather, seen on the pieces of the near level like the twigs of the trees"""
    from scipy.spatial import cKDTree
    def tris(name, T_, own, i, O, M):
        """film's triangles of unit i: they give the mean colour"""
        V, C = [], []
        for p, o in zip(T_, own): f = p[2][o == i]; V.append(local(p[1][f].astype(float), O, M)); C.append(look.leaf(name, p[3][f]))
        return mean_colour(np.concatenate(V), np.concatenate(C)) * MOOR[name]
    for name, kind, key in (("GORSE_A", "gorse", "gorse_s"), ("HEATHER_A", "heather", "heather_s")):
        T, g = whole(name); l = g.loc; Tf = [p for p in g.parts if p[4] == 1]; n1 = np.maximum(1, np.round(l["l"] / l["step"])).astype(int); q = l["l3"]; n3 = np.maximum(1, np.round(q / (l["step"] * 1.25))).astype(int); shoot = [np.r_[np.repeat(np.arange(len(n1)), n1), np.arange(len(n1))], l["o3"][Tf[1][2][:, 0] // 4], l["o3"][np.r_[np.repeat(np.arange(len(q)), n3), np.arange(len(q))]]]; St = l["P"].astype(float)
        dd, k = cKDTree(l["p"]).query(T[5]); on = np.where(dd < 2e-5, k, -1); ds, ks = cKDTree(St[:, [0, 2]].reshape(-1, 3)).query(T[5]); stem_ = np.where(ds < 2e-5, ks // 2, np.where(on >= 0, l["own"][on], -1))
        def photo(nm, sel, O, M, dens, mean): R = np.stack(M, 1); return Photo(nm, (T[0][sel] - O) @ R, T[2][sel], T[3][sel], T[4][sel], T[1][sel] @ R, dens, "low", mean=mean)
        if kind == "gorse":
            A[kind] = []
            for i in pick(l["l"], (.30, .27, .24, .21, .18, .15)): X = nrm(l["d"][i] - Z * .12); Y = nrm(np.cross(np.cross(X, l["S"][i]), X)); M = (X, Y, np.cross(X, Y)); a = photo("%s%.2f" % (kind, l["l"][i]), on == i, l["p"][i], M, 720, tris(kind, Tf, shoot, i, l["p"][i], M)); a.L = float(l["l"][i]); A[kind].append(a)
        ln = np.linalg.norm(St[:, -1] - St[:, 0], axis=1); up, sd = [], []; own = [l["own"][o] for o in shoot]
        for i in pick(ln, np.quantile(ln, (.95, .75, .5, .25))):
            X = nrm(St[i, -1] - St[i, 0]); r = nrm(np.array([St[i, -1, 0], St[i, -1, 1], 0.])); Y = nrm(r - X * (r @ X)); N = np.cross(X, Y)
            for M, lst in (((X, Y, N), up), ((X, N, -Y), sd)): a = photo("%s%.2f" % (key, ln[i]), stem_ == i, St[i, 0], M, 600 if kind == "heather" else 300, tris(kind, Tf, own, i, St[i, 0], M)); a.L = float(ln[i]); lst.append(a)
        A[key + "0"], A[key + "1"] = up, sd
    rng = np.random.default_rng(12)
    for name in ("BRACKEN_BROWN_A", "BRACKEN_BROWN_B", "BRACKEN_ORANGE_A", "BRACKEN_ORANGE_B", "BRACKEN_GREEN_A"): A[name] = [frond(name, i) for i in pick(-src.make([name])[name][0].loc["tot"], (-9, -9, -9, -9, -9))]
def pinnules(rng, l, i):
    """the pinnae of frond i with finely cut leaflets: long blunt ovals on both sides of every pinna, close to each other as on real bracken"""
    j = np.where(l["own"] == i)[0]; lp = l["lp"][j]; n = np.maximum(3, np.round(lp / .0088)).astype(int); own, k = F.spread(n); q = rng.uniform(0, 1, len(k)) > (.30 if l["collapse"] > .1 else .06) + .25 * (rng.uniform(0, 1, len(j)) < .2)[own]; own, k = own[q], k[q]; r = (k + .5) / n[own]; D = nrm(l["d"][j]); S_ = l["S"][j]; S_ = nrm(S_ - D * (S_ * D).sum(1, keepdims=True)); N = np.cross(D, S_); sg = np.where(k % 2, 1.0, -1.0); ang = rng.normal(0, .16, len(k)); O = S_[own] * (sg * np.cos(ang))[:, None] + N[own] * np.sin(ang)[:, None]
    B = l["p"][j][own] + D[own] * (lp[own] * r)[:, None] - Z * (l["sag"][j][own] * lp[own] * r * r)[:, None]; t = np.clip(lp * .25, .014, .060)[own] * (1.04 - .86 * r ** 1.3) * rng.uniform(.85, 1.1, len(k)); w = np.clip(t * (.21 if l["collapse"] > .1 else .25), .0032, .0100); X = nrm(O * .93 + D[own] * .36); Y = nrm(np.cross(N[own], X)); u = np.array([0, .10, .32, .62, .86, 1.0]); h = np.array([.55, .95, 1.0, .80, .45, 0]); P = B[:, None] + X[:, None] * (u[None] * t[:, None])[..., None] - Z * (.18 * t[:, None] * u[None] ** 2)[..., None]
    g = src.Geo(); at = np.empty((len(k), 6, 3)); at[..., 0] = np.clip(l["c"][j][own] + rng.normal(0, .07, len(k)), 0, 1)[:, None]; at[..., 1] = r[:, None] * .6 + u[None] * .4; at[..., 2] = (1 - .4 * l["r"][j][own])[:, None]; F.ribbons(g, P, w[:, None] * h[None], Y, 0, at); f = g.F[0]; return g.V[0][f].astype(float), g.A[0][f], np.repeat(j[own], len(f) // len(k))
_W = {}
def frond(name, i):
    """frond i laid straight: its pinnae as in the near level, each turned back into the frame of the stalk where it sits"""
    import near
    from scipy.spatial import cKDTree
    if name not in _W: _W[name] = whole(name)
    T, g = _W[name]; l = g.loc; kind = src.make([name])[name][1][1]; path = l["P"][i]; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; j = np.where(l["own"] == i)[0]; dd, k = cKDTree(l["p"][j]).query(T[5]); q = np.where(dd < 2e-5)[0]; pin = j[k[q]]
    x0 = np.interp(l["ss"][pin], np.linspace(0, 1, len(path)), seg); t = l["t"][pin]; Y = nrm(-l["X"][pin]); U = np.cross(t, Y); R = np.stack([t, Y, U], 2); V = np.einsum("nki,nij->nkj", T[0][q] - l["p"][pin][:, None], R); V[..., 0] += x0[:, None]; N = np.einsum("nki,nij->nkj", T[1][q], R)
    c = near.cell("culm")[1 if "GREEN" in name else 0]; x = np.linspace(0, seg[-1], 6); w = .0055 * (1 - .8 * np.linspace(0, 1, 6)); P0 = np.stack([np.stack([x, sg * w, 0 * x + .002], 1) for sg in (-1, 1)], 1); uv = np.stack([np.stack([np.full(6, (c.px + 32 + 26 * sg) / S), 1 - x / seg[-1] * .9], 1) for sg in (-1, 1)], 1); f = np.array([f for r in range(5) for f in ((2 * r, 2 * r + 1, 2 * r + 3), (2 * r, 2 * r + 3, 2 * r + 2))]); sv = P0.reshape(-1, 3)[f]
    V1, fa, _ = pinnules(np.random.default_rng(i + 40), l, i); mean = mean_colour(V1, look.leaf(kind, fa)); a = Photo("%s_%d" % (name, i), np.concatenate([V, sv]), np.concatenate([T[2][q], uv.reshape(-1, 2)[f]]), np.concatenate([T[3][q], np.full(len(f), c.layer)]), np.concatenate([T[4][q], np.ones(sv.shape) * look.color("stalk", np.zeros(3)) * [1, .95, .5] / c.mean]), np.concatenate([N, np.ones(sv.shape) * Z]), 460, "low", mean=mean)
    a.L = float(seg[-1]); w = V.reshape(-1, 3); a.slope = float(np.clip((np.abs(w[:, 1]) * -w[:, 2]).sum() / (w[:, 1] ** 2).sum(), -.1, .9)); return a
def spiny(name, lod):
    g, m = src.make([name])[name]; l = g.loc; so = Soup(); rng = np.random.default_rng(l["seed"]); kind = m[1]; cls = CLASS[kind]; bo = Bones(); bid = bo.add(l["P"], .005, kind, .10 if kind == "heather" else .20, 0); so.bones, new = bo.table(); bid = new[bid]
    if lod == 0 and kind == "gorse":
        limbs(so, resample(l["P"], 3), np.array([[.007, .005, .002]]) * np.ones((l["n1"], 1)), "spruce", tint=.85, flex=.4, bone=bid); a = A["gorse"]; k = nearest(a, l["l"], rng); X = nrm(l["d"] - Z * .1); Y = nrm(np.cross(np.cross(X, l["S"]), X)); quads(so, [a[i] for i in k], l["p"], X, Y, l["l"] / np.array([a[i].L for i in k]) * 1.05, clump_tint(kind, l["cl"]) * (.55 + .45 * l["dep"])[:, None] / .93, .5, rng.uniform(0, 1, len(k)), cls, turn=.6, bone=bid[l["own"]])
    else:
        St = l["P"]; X = St[:, -1] - St[:, 0]; ln = np.linalg.norm(X, axis=1); X = nrm(X); r = nrm(St[:, -1] * [1, 1, 0] + 1e-6); Y = nrm(r - X * (r * X).sum(1, keepdims=True)); N = np.cross(X, Y); key = "gorse_s" if kind == "gorse" else "heather_s"; c = np.array([l["cl"][l["own"] == i].mean() for i in range(l["n1"])]); u = np.arange(l["n1"]) if lod == 0 else np.arange(0, l["n1"], 2); f = 1.0 if lod == 0 else 1.25
        for ax, ay in ((0, Y), (1, N)): a = A[key + str(ax)]; k = nearest(a, ln[u], rng); v = u if lod == 0 else u; quads(so, [a[i] for i in k], St[v, 0], X[v], ay[v], ln[v] / np.array([a[i].L for i in k]) * np.ones(len(v)), clump_tint(kind, c[v]), .6, rng.uniform(0, 1, len(v)), cls, sy=ln[v] / np.array([a[i].L for i in k]) * f, flex0=0.0, bone=bid[v] + 512)                 # + 512: the card is the whole stem
    return so.get(), g
def bracken(name, lod):
    g, m = src.make([name])[name]; l = g.loc; so = Soup(); rng = np.random.default_rng(l["seed"]); a = A[name]; L_ = np.linalg.norm(np.diff(l["P"], axis=1), axis=2).sum(1); n = l["n"]; k = np.array([next((j for j, q in enumerate(a) if q.name == "%s_%d" % (name, i)), None) if any(q.name == "%s_%d" % (name, i) for q in a) else i % len(a) for i in range(n)]); Sd = nrm(np.cross(Z, l["P"][:, -1] - l["P"][:, 0])); kind = m[1]; bo = Bones(); bid = bo.add(l["P"], .0045, "frond" if "GREEN" in name else "dry", .22, 0); so.bones, new = bo.table()
    strip(so, [a[i] for i in k], l["P"], Sd, rng.normal(0, .08, n), np.array([a[i].slope for i in k]), np.clip(L_ / np.array([a[i].L for i in k]), .7, 1.3), np.ones((n, 3)) * rng.uniform(.88, 1.12, (n, 1)), (0, 1), rng.uniform(0, 1, n), CLASS["br_" + kind.split("_")[1]], K=7 if lod == 0 else 4, bone=new[bid]); return so.get(), g
def brush(name, lod):
    g, m = src.make([name])[name]; so = Soup(); rng = np.random.default_rng(5); d = g.dead; d["path"] = d["path"].copy(); d["path"][..., 2] = np.maximum(d["path"][..., 2], .012); bo = Bones(); bid = dead_bones(bo, d); so.bones, new = bo.table(); dead_cards(so, d, lod, rng, new[bid], 1.0, kind=.85); return so.get(), g
def deadpole(name, lod):
    g, m = src.make([name])[name]; so = Soup(); rng = np.random.default_rng(6); C, R = stem_line(g.parts[0], 10); H = C[-1, 2]; hs = np.r_[(-.1, .1, .5, 1.5, 3, 5, 7.5) if lod == 0 else (-.1, .3, 2, 5)]; hs = np.r_[hs[hs < H * .95], H]; bo = Bones(); lo, up, zj = trunk_bones(bo, C, R, H); par, xp = on_trunk(g.dead["path"][:, 0, 2], lo, up, zj, H); did = dead_bones(bo, g.dead, par, xp, 2); so.bones, new = bo.table(); stem(so, C, R, 8 if lod == 0 else 5, hs, "spruce", .35, MOSS, seed=3, tint=(1.05, 1.08, 1.1), bone=np.where(hs > zj, new[up], new[lo])); dead_cards(so, g.dead, lod, rng, new[did], 1.0 if lod == 0 else .7); return so.get(), g

# ------------------------------------------------------------------ grass: the blades of a clump sorted onto a few leaning planes
GRASS = ("GRASS_STRAW_A", "GRASS_STRAW_B", "GRASS_STRAW_C", "GRASS_STRAW_D", "GRASS_STRAW_E", "GRASS_GREEN_A", "GRASS_GREEN_B", "GRASS_SHORT_A")
def blades(g):
    """triangles and centre lines of all blades and seed heads: list of (V, F, fa, material, owner), lines (n,k,3)"""
    out, lines, n0 = [], [], 0; rb = [p for p in g.parts if p[0] == "ribbons"]; te = [p for p in g.parts if p[0] == "teeth"]
    for q, p in enumerate(rb):
        V = p[1].astype(float); f = p[2]; per = int(round(2 / (len(V) / len(f) - 1))) + 2; n = len(V) // per; L_ = V.reshape(n, per, 3); K = (per + 1) // 2; c = np.concatenate([(L_[:, 0:-1:2] + L_[:, 1:-1:2][:, :K - 1]) / 2, L_[:, -1:]], 1); x = np.linspace(0, K - 1, 6); i = np.minimum(x.astype(int), K - 2); t = (x - i)[None, :, None]; lines.append(c[:, i] * (1 - t) + c[:, i + 1] * t); out.append((V, f, p[3], p[4], f[:, 0] // per + n0))
        if q == 1 and te: v = te[0][1].astype(float); ends = c[:, -1]; d = np.linalg.norm(v[te[0][2][:, 0]][:, None] - ends[None], axis=2).argmin(1); out.append((v, te[0][2], te[0][3], 1, d + n0))
        n0 += n
    return out, np.concatenate(lines)
def k_planes(P, k, rng, wind, it=40, tilt=.62):
    """P (n,m,3) blades -> plane index, centres, normals; planes stay steep enough to be seen from the road"""
    n = len(P); w = np.linalg.norm(P[:, -1] - P[:, 0], axis=1) + .05; best = None
    for trial in range(6):
        az = np.where(np.arange(k) < round(k * wind), rng.normal(0, .5, k), rng.uniform(0, np.pi, k)) + np.pi / 2; N = np.stack([np.cos(az), np.sin(az), 0 * az], 1); C = P[rng.choice(n, k), 2]
        for _ in range(it):
            D = (np.einsum("nmi,ki->nkm", P, N) - (C * N).sum(1)[None, :, None]); E = (D ** 2).mean(2) + .004 * np.linalg.norm(P[:, None, 3] - C[None], axis=2) ** 2; a = E.argmin(1)
            for j in range(k):
                m = a == j
                if m.sum() < 4: a[rng.integers(0, n, 6)] = j; m = a == j
                q = P[m].reshape(-1, 3); ww = np.repeat(w[m], P.shape[1]); c = (q * ww[:, None]).sum(0) / ww.sum(); u, s, vt = np.linalg.svd((q - c) * np.sqrt(ww)[:, None], full_matrices=False); nn = vt[2]; h = np.hypot(nn[0], nn[1])
                if abs(nn[2]) > tilt * h: nn = np.r_[nn[:2] / max(h, 1e-6), np.sign(nn[2]) * tilt]
                C[j], N[j] = c, nn / np.linalg.norm(nn)
        e = E.min(1).mean()
        if best is None or e < best[0]: best = (e, a.copy(), C.copy(), N.copy())
    return best
def grass_pictures():
    for name in GRASS:
        g, m = src.make([name])[name]; T, P = blades(g); kind = m[0]; rng = np.random.default_rng(2)
        for lod, k, dens in ((0, 9 if "SHORT" not in name else 8, 400), (1, 4, 230), (2, 2, 150)):
            e, a, C, N = k_planes(P, k, rng, .75 if kind == "straw" else .4); out = []
            for j in range(k):
                n = N[j]; X = nrm(np.cross(Z, n)); Y = np.cross(n, X); V, CC, NN = [], [], []
                for v, f, fa, mt, own in T:
                    q = a[own] == j
                    if q.any(): t = v[f[q]]; nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); V.append((t - C[j]) @ np.stack([X, Y, n], 1)); CC.append(look.leaf(kind if mt == 0 else "seed", fa[f[q]])); NN.append(np.repeat((nrm(nn) @ np.stack([X, Y, n], 1))[:, None], 3, 1))
                V, CC, NN = map(np.concatenate, (V, CC, NN))
                if lod: c = V.mean(1, keepdims=True); V = V.copy(); ax = nrm(V[:, 1:2] - V[:, 0:1]); V = c + (V - c) * (1 + .0)                    # same blades, coarser picture
                ar = Arch("%s_%d_%d" % (name, lod, j), V, CC, NN, dens, "grass", clip=((-1.3, -1.0), (1.3, 1.6))); ar.frame = (C[j], X, Y); ar.L = 1.0; out.append(ar)
            A["%s_%d" % (name, lod)] = out; print(name, lod, "rms distance of the blades to their card %.3f m" % np.sqrt(e))
def grass(name, lod):
    g, m = src.make([name])[name]; so = Soup(); a = A["%s_%d" % (name, lod)]; rng = np.random.default_rng(4); n = len(a); cls = CLASS[m[0]]; kx = 1
    for ar in a:
        C, X, Y = ar.frame; n = np.cross(X, Y); u = np.linspace(ar.x0, ar.x1, kx + 1); v = (ar.y0 + (ar.y1 - ar.y0) * np.linspace(0, 1, 8) ** 1.35 if lod == 0 else np.linspace(ar.y0, ar.y1, 2)); U, W = np.meshgrid(u, v, indexing="ij"); q = np.stack([U.ravel(), W.ravel()], 1); p = C + q[:, :1] * X + q[:, 1:] * Y; ht = np.clip(p[:, 2] / .5, 0, 1); uv = np.stack([(ar.px + (q[:, 0] - ar.x0) * ar.d) / S, (ar.py + (q[:, 1] - ar.y0) * ar.d) / S], 1); nv = len(v); f = []
        for i in range(kx):
            for j in range(nv - 1): b = i * nv + j; f += [(b, b + nv, b + nv + 1), (b, b + nv + 1, b + 1)]
        so.add(p, n, X, 1.0, uv, ar.layer, (1, 1, 1), np.stack([ht, np.full(len(p), rng.uniform()), np.full(len(p), .5), np.full(len(p), cls)], 1), f, off=q[:, 0], piv=C - Y * (C[2] / Y[2]), ext=(ar.y1 + C[2] / Y[2], (ar.x1 - ar.x0) / 2))
    return so.get(), g
