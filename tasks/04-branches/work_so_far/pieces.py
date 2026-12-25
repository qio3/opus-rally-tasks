"""What breaks off the plants and what lies on the road besides leaves: pictures and meshes, used by make_debris.py.
Rows 5 to 8 of leaves.png (cells 32..63) and the bark in cells 26..29: spruce shoots and rowan leaves of the near plants (tools/flora/near_src.py), bark, torn wood and branches of assets_src/debris/*.webp, the cone of cone.npz.
A corner names its picture in its material: material + 16 * code, code 0 = the picture of the bit, 1 = its neighbour (cell ^ 1, so that no twig carries the same leaf twice in a row), 2 + n = cell n whatever the bit has."""
import os, sys, numpy as np, cv2
from scipy.ndimage import distance_transform_edt
WOOD, LEAF, NEEDLE, STRAW, EARTH, STONE, BARK, SPRAY, TORN = range(9)
SHOOT, STRIP, TEAR, CONE, SCALE, SOIL, ROCK, FROND = (32, 33, 34, 35), (36, 37), (38, 39), 46, 47, 48, 49, (50, 51, 52, 53, 54, 55); BARKS = dict(dead=40, birch=41, white=42, rowan=43, alder=44, spruce=45)
at = lambda mat, cell: mat + 16 * (2 + cell); own = lambda mat, k=0: mat + 16 * k
C = 256
def cells(M, A, B, names):
    """fills the pictures into the atlas A (srgb, alpha, BGR) and B (relief); names: name -> cells"""
    import near_src as S
    H = os.path.join(M.REPO, "assets_src", "debris"); keep = S.OWN; P = S.pictures(); S.OWN = H; lum = lambda c: (c * [.3, .59, .11]).sum(-1); lin = lambda x: np.where(x < .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    def put(i, c, a, n, mean=None, hue=.6):
        """c linear RGB, a coverage, n relief x right y up; mean: the colour it gets on average, hue: how much of its own colour stays"""
        y, x = i // 8 * C, i % 8 * C; w = np.maximum(a, 0)
        if mean is not None: m = (c * w[..., None]).sum((0, 1)) / w.sum(); q = np.asarray(mean) / np.maximum(m, 1e-4); g = lum(np.asarray(mean)) / lum(m); c = c * g * (q / g) ** (1 - hue)
        t = distance_transform_edt(a < .6, return_distances=False, return_indices=True); c = np.clip(c[t[0], t[1]], .002, 1); A[y:y + C, x:x + C, 2::-1] = np.clip(M.srgb(c) * 255 + .5, 0, 255); A[y:y + C, x:x + C, 3] = np.clip(a * 255 + .5, 0, 255); B[y:y + C, x:x + C, 2] = np.clip(n[..., 0] * 127 + 128, 0, 255); B[y:y + C, x:x + C, 1] = np.clip(-n[..., 1] * 127 + 128, 0, 255); B[y:y + C, x:x + C, 0] = 255
    def lay(p, wide=250, high=236):
        """a cut out thing, its foot at the left border, in the middle of the cell"""
        s = min(wide / p.w, high / p.h); p = p.size(w=max(int(p.w * s), 2)); c, a, n = np.zeros((C, C, 3)), np.zeros((C, C)), np.zeros((C, C, 2)); y = (C - p.h) // 2; q = (slice(y, y + p.h), slice(3, 3 + p.w)); c[q], a[q], n[q] = p.c, p.a, p.n[..., :2] * p.a[..., None]; return c, a, n, p.h / p.w
    size = {}
    for i, k in zip(SHOOT, (8, 13, 11, 6)): c, a, n, size[i] = lay(P["spruce"][k].turned(-1)); put(i, c, a, n, M.look.leaf("needles", np.array([[.5, .6, 1.]]))[0] * 1.25, .55)
    ref = lambda name: np.mean([(lin(A[i // 8 * C:i // 8 * C + C, i % 8 * C:i % 8 * C + C, 2::-1] / 255.) * (w := A[i // 8 * C:i // 8 * C + C, i % 8 * C:i % 8 * C + C, 3:] / 255.)).sum((0, 1)) / w.sum() for i in names[name]], 0)
    for i, k, t in zip(FROND, (0, 1, 3, 5, 2, 4), ("orange", "orange", "mixed", "mixed", "green", "green")): c, a, n, size[i] = lay(P["rowan"][6:][k].turned(-1)); put(i, c, a, n, ref("rowan_" + t), .7)
    c, a, n = S.own("barks", 18.); Q = [S.Pic(c[b] * 1., a[b] * (cv2.dilate(m.astype(np.uint8), np.ones((5, 5))) > 0), n[b]) for m, b in S.pieces(a, 9000, join=3)]; Q = sorted(Q, key=lambda p: 0); print("bark pieces", [(p.w, p.h) for p in Q]); global SHEET
    rows = np.array([b[0].start for _, b in S.pieces(a, 9000, join=3)]); cols = np.array([b[1].start for _, b in S.pieces(a, 9000, join=3)]); o = np.lexsort((cols, (rows > c.shape[0] * .20) * 1 + (rows > c.shape[0] * .50))); Q = [Q[i] for i in o]; assert len(Q) == 12, len(Q)
    for i, p, m in ((26, Q[0], (.052, .040, .031)), (27, Q[3], (.060, .036, .025)), (28, Q[9], (.30, .28, .25)), (29, Q[11], (.27, .25, .22)), (36, Q[4].turned(-1), (.050, .030, .019)), (37, Q[6].turned(-1), (.048, .036, .019))): c1, a1, n1, size[i] = lay(p, 244, 244); put(i, c1, a1, n1, m, .7)
    c, a, n = S.own("splinters", 14.); L = S.pieces(a, 9000, join=4); L = [(m, b) for m, b in L]; print("torn ends", len(L))
    for i, k in zip(TEAR, (1, 6)):
        m, b = L[k]; p = S.Pic(c[b], a[b] * (cv2.dilate(m.astype(np.uint8), np.ones((5, 5))) > 0), n[b]); x = int(p.w * .30); p = S.Pic(p.c[:, x:], p.a[:, x:], p.n[:, x:]); stub = (p.a[:, 3] > .5).sum() / p.h; mid = np.where(p.a[:, 3] > .5)[0].mean() / p.h - .5; c1, a1, n1, size[i] = lay(p, 250, 250); size[i] = (size[i], stub, mid); put(i, c1, a1, n1, (.30, .22, .125), .7)
    c, a, n = S.own("branches", 12.); h = c.shape[0]; r = np.where(a.mean(1) > .5)[0]; g = np.split(r, np.where(np.diff(r) > 20)[0] + 1); g = [q for q in g if len(q) > 40]; assert len(g) == 6, len(g)
    for k, x0, m in ((0, 660, np.array([.085, .078, .064])), (1, 540, (.052, .034, .027)), (2, 900, (.30, .28, .25)), (3, 640, (.075, .064, .050)), (4, 150, (.052, .043, .026)), (5, 860, (.080, .054, .034))):
        y0, y1 = g[k][0], g[k][-1]; e = int((y1 - y0) * .13); f = lambda q: cv2.resize(q[y0 + e:y1 - e, x0:x0 + int(4 * (y1 - y0))].astype(np.float32), (C, C), interpolation=cv2.INTER_AREA); c1 = f(c); s = lum(c1).mean(1); c1 = c1 * (s.mean() / cv2.GaussianBlur(s[:, None].astype(np.float32), (1, 0 or 91), 30))[..., None]; put(40 + k, c1, np.ones((C, C)), f(n)[..., :2], m, (.75, .30, .75, .7, .7, .40)[k])
    z = np.load(os.path.join(H, "cone.npz")); put(CONE, z["c"].transpose(1, 0, 2).astype(float), np.ones((C, C)), np.stack([z["n"][..., 0].T, z["n"][..., 1].T], -1).astype(float) * .8, (.070, .045, .028), .15)
    g = np.random.default_rng(5); y, x = np.mgrid[0:C, 0:C] / C; u, v = x, (y - .5) * 2; nz = lambda sx, sy: cv2.resize(g.normal(0, 1, (sy + 2, sx + 2)).astype(np.float32), (C, C), interpolation=cv2.INTER_CUBIC); tip = .93 + .05 * nz(2, 22); wide = np.where(u < .55, .30 + .62 * (u / .55) ** .8, .92 * np.clip(1 - ((u - .55) / .43) ** 2.2, 0, 1) ** .5); a = ((np.abs(v) < wide * (1 + .04 * nz(9, 2))) & (u < tip)).astype(float); a = cv2.GaussianBlur(a, (0, 0), 1.); s = nz(5, 60) * .5 + nz(9, 120) * .4; c1 = np.array([.105, .072, .046]) * (1 + .28 * s - .35 * M.sm(.25, .0, u) + .35 * M.sm(.62, .92, u) + .15 * nz(6, 6))[..., None]; put(SCALE, c1, a, np.stack([0 * u, .5 * s], -1))
    e = lin(cv2.imread(os.path.join(M.REPO, "build", "litter_dl", "ph", "brown_mud_rocks_01_diffuse.jpg"))[..., ::-1] / 255.)[620:1132, 60:572]; e = cv2.resize(e.astype(np.float32), (C, C), interpolation=cv2.INTER_AREA); put(SOIL, e, np.ones((C, C)), S.bump(e.astype(np.float32), np.ones((C, C), np.float32), 20.)[..., :2], (.040, .029, .020), .5)
    s = nz(8, 8) * .35 + nz(40, 40) * .35 + nz(110, 110) * .45; c1 = np.array([.112, .114, .110]) * np.clip(1 + .30 * s, .3, 2)[..., None] * np.where(nz(70, 70) > 1.7, 1.7, 1)[..., None]; put(ROCK, c1, np.ones((C, C)), S.bump(c1.astype(np.float32), np.ones((C, C), np.float32), 14.)[..., :2])
    S.OWN = keep; names.update(shoot=list(SHOOT), strip=list(STRIP), birch_strip=[28, 29], alder_pair=[14, 15], willow_pair=[18, 19], frond_orange=[50, 51], frond_mixed=[52, 53], frond_green=[54, 55]); return size

# ---------------------------------------------------------------- meshes. x along the thing from its broken end, z = its flat side
def bark(m, M, P, R, cell, sides=6, tint=1.0):
    """a stick with a picture of its bark: the picture runs to and fro along it and round it, so it has no seam"""
    P = np.asarray(P, float); K = len(P); R = np.broadcast_to(R, K); T = M.nrm(np.gradient(P, axis=0)); ref = np.array([0, 0, 1.]) if abs(T[0, 2]) < .8 else np.array([1., 0, 0]); X = M.nrm(np.cross(T, ref)); Y = np.cross(T, X); a = np.arange(sides) * 2 * np.pi / sides; r = X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]; V = P[:, None] + r * R[:, None, None]
    uv = np.stack(np.broadcast_arrays((.03 + .94 * (1 - np.abs(2 * ((np.arange(K) * .37 + abs(P[0, 1] * 37 + P[-1, 1] * 91)) % 1) - 1)))[:, None], (.03 + .94 * (1 - np.abs(2 * np.arange(sides) / sides - 1)))[None]), -1); i = np.arange(K - 1)[:, None] * sides; j = np.arange(sides)[None]; j1 = (j + 1) % sides; f = np.concatenate([np.stack([i + j, i + sides + j1, i + j1], -1).reshape(-1, 3), np.stack([i + j, i + sides + j, i + sides + j1], -1).reshape(-1, 3)]); m.add(V.reshape(-1, 3), r.reshape(-1, 3), uv.reshape(-1, 2), np.repeat(np.broadcast_to(np.asarray(tint, float).reshape(-1, 1), (K, 1)), sides, 0) * np.ones(3), at(WOOD, cell), f); return T
PALE = np.array([.40, .30, .17])
def torn(m, M, p, d, R, q, size):
    """the break: a hollow pale end with uneven splinters, and on what is thick enough the picture of torn fibres, two of them crossed. d: outwards"""
    d = M.nrm(np.asarray(d, float)); X = M.nrm(np.cross(d, [0, .3, 1.])); Y = np.cross(d, X); n = 6; a = (np.arange(n) + .5) * 2 * np.pi / n; ring = p + (X * np.cos(a)[:, None] + Y * np.sin(a)[:, None]) * R * .97; far = ring * .72 + p * .28 + d * R * q.uniform(.2, 2.8, n)[:, None]
    f = [[j, (j + 1) % n, n + j] for j in range(n)] + [[n + j, (j + 1) % n, 2 * n] for j in range(n)]; V = np.r_[ring, far, [p - d * R * .3]]; m.add(V, np.r_[(ring - p) + d * R * .5, (far - p), [d]], (-1, -1), np.r_[np.tile(PALE * .55, (n, 1)), np.tile(PALE * q.uniform(.8, 1.15), (n, 1)), [PALE * .6]], TORN, f)
    if R < .0010: return
    for k in range(2):
        c = TEAR[(k + q.integers(2)) % 2]; asp, stub, mid = size[c]; H = 2.15 * R / stub; L = H / asp; w = k * np.pi / 2 + q.uniform(-.4, .4); y = X * np.cos(w) + Y * np.sin(w); z = np.cross(d, y); Rm = np.stack([d, y, z], 1); M.sheet(m, L, H, q, curl=q.uniform(-.25, .25), nx=2, ny=1, mat=at(TORN, c), at=(p - d * L * .10 + y * H * mid, Rm))
def side_way(M, T, q, sg, open_=.95, lift=.25):
    X = M.nrm(np.cross([0, 0, 1.], T)); return M.nrm(T * .75 + X * sg * open_ * q.uniform(.75, 1.2) + np.array([0, 0, 1.]) * q.normal(0, lift))
def twig(M, L, R, q, cell, size, sides=5, nside=2, wig=.07, tint=1.0, stubs=.3, both=False, K=None):
    """a bare branch: broken end at x = 0, side twigs, some of them broken off short. Gives back the mesh and the places where something may sit: place, way"""
    m = M.Mesh(); K = K or int(np.clip(L / .024, 6, 15)); P = M.path(L, K, q, wig); T = bark(m, M, P, R * np.linspace(1.08, .40 if not both else .8, K) * (1 + .06 * q.normal(0, 1, K)), cell, sides, tint * q.uniform(.85, 1.1, K)); torn(m, M, P[0], -T[0], R * 1.08, q, size); S = [(P[j], T[j], j / (K - 1)) for j in range(int(K * .35), K)]
    if both: torn(m, M, P[-1], T[-1], R * .8, q, size)
    for k in range(nside):
        t = (k + q.uniform(.2, .9)) / nside * .72 + .14; j = min(int(t * (K - 1)), K - 2); d = side_way(M, T[j], q, (-1) ** k); r = R * (1.08 - .68 * t) * q.uniform(.42, .62)
        if q.random() < stubs: p = M.path(L * q.uniform(.03, .08) + r * 3, 3, q, .1, P[j], d); bark(m, M, p, r, cell, 4, tint * .95); torn(m, M, p[-1], p[-1] - p[-2], r, q, size); continue
        n = 5 if L > .15 else 4; p = M.path(L * q.uniform(.24, .46) * (1.15 - .6 * t), n, q, wig * 1.4, P[j], d); bark(m, M, p, r * np.linspace(1, .4, n), cell, 4, tint); S += [(p[z], M.nrm(p[z] - p[z - 1]), t) for z in range(1, n)]
    return m, S
def leaves(M, m, S, q, n, L, W, codes=(0, 1), droop=.3, **kw):
    """n leaves at the free places, the outer ones first"""
    w = np.array([.25 + s[2] for s in S]); pick = [] if n == 0 else list(q.choice(len(S), min(n, len(S)), replace=False, p=w / w.sum())); pick += list(q.choice(len(S), n - len(pick))) if n > len(pick) else []
    for k, i in enumerate(pick): o, d, _ = S[i]; d = M.nrm(d * .6 + np.r_[q.normal(0, .35), (-1) ** k * q.uniform(.4, 1.1), q.normal(-.1, droop)]); g = q.uniform(.75, 1.15); M.sheet(m, L * g, W * g, q, curl=q.uniform(-1.0, .8), cup=q.uniform(.08, .40), twist=q.normal(0, .35), nx=4, ny=2, mat=own(LEAF, codes[k % len(codes)]), at=(o, M.rot(d, M.nrm(q.normal(0, .45, 3) + [0, 0, 1]))), c=np.ones(3) * q.uniform(.8, 1.15), **kw)
def spray(M, L, R, q, size, n, bare=.25, brown=.0):
    """a spruce branch: flat, shoots to both sides and at the end, every shoot two crossed pictures of a real one"""
    m = M.Mesh(); K = int(np.clip(L / .028, 5, 14)); P = M.path(L, K, q, .045); T = bark(m, M, P, R * np.linspace(1.1, .38, K), BARKS["spruce"], 5, q.uniform(.8, 1.05, K)); torn(m, M, P[0], -T[0], R * 1.1, q, size); s = np.linspace(0, 1, K)
    def shoot(o, d, l, roll=0.):
        c = SHOOT[q.integers(4)]; w = l * size[c]; up = M.nrm(q.normal(0, .22, 3) + [0, 0, 1]); r = M.rot(d, up); tone = np.array([1.35, .72, .42]) * .8 if q.random() < brown else np.ones(3) * q.uniform(.78, 1.12)
        for a in (roll, roll + q.uniform(1.0, 1.9)): Rm = r @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); M.sheet(m, l, w, q, curl=q.uniform(-.35, .12), cup=q.uniform(0, .25), nx=2, ny=1 if l < .06 else 2, mat=at(SPRAY, c), at=(o - d * l * .03, Rm), c=tone)
    for k in range(n):
        t = bare + (1 - bare) * (k + q.uniform(.1, .9)) / n; o = np.array([np.interp(t, s, P[:, z]) for z in range(3)]); d0 = np.array([np.interp(t, s, T[:, z]) for z in range(3)]); shoot(o, side_way(M, d0, q, (-1) ** k, .95, .16), min(L * (.50 - .24 * t) + .015, .125) * q.uniform(.75, 1.15))
    for k in range(max(1, int(L * (1 - bare) / .085))): t = min(1 - .06 / L * 0 - (k + 1) * .075 / L, 1); o = np.array([np.interp(max(t, bare), s, P[:, z]) for z in range(3)]); shoot(o, np.array([np.interp(max(t, bare), s, T[:, z]) for z in range(3)]), min(.092, L * .55) * q.uniform(.9, 1.1), q.uniform(0, 3))
    return m
def cone(M, q, kind):
    z = np.load(os.path.join(M.REPO, "assets_src", "debris", "cone.npz")); m = M.Mesh(); L = .108
    if kind == "closed":
        r = z["r"].astype(float); K, Sd = 27, 14; u = np.linspace(.004, .985, K); th = np.arange(Sd + 1) / Sd; i = np.clip((u * 256).astype(int), 0, 255); j = (th * 256).astype(int) % 256; lo = cv2.blur(np.concatenate([r, r, r], 1).astype(np.float32), (9, 5))[:, 256:512]; rr = lo[i][:, j] * L; rr[-1] *= .3; rr[0] *= .5; a = th * 2 * np.pi; V = np.stack([np.repeat((u * L)[:, None], Sd + 1, 1), rr * np.cos(a), rr * np.sin(a)], -1); n = np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)); n[:, 0] = n[:, -1] = M.nrm(n[:, 0]) + M.nrm(n[:, -1]); n *= np.sign((n[..., 1:] * V[..., 1:]).sum(-1, keepdims=True) + 1e-12); k = (np.arange(K - 1)[:, None] * (Sd + 1) + np.arange(Sd)[None]).ravel(); f = np.concatenate([np.stack([k, k + Sd + 1, k + Sd + 2], 1), np.stack([k, k + Sd + 2, k + 1], 1)])
        m.add(V.reshape(-1, 3), n.reshape(-1, 3), np.stack(np.broadcast_arrays(u[:, None], th[None]), -1).reshape(-1, 2), (1, 1, 1), at(WOOD, CONE), f); return m
    P = M.path(L * (.95 if kind == "open" else .8), 7, q, .025); bark(m, M, P, np.array([.0032, .0045, .0048, .0046, .0042, .0036, .0022]) * (1 if kind == "open" else 1.1), BARKS["spruce"], 6, .5 if kind == "open" else .8); s = np.linspace(0, 1, 7); N = 66 if kind == "open" else 74
    for k in range(N):
        t = (k + .5) / N; a = k * 2.39996; o = np.array([np.interp(t, s, P[:, c]) for c in range(3)]); out = np.array([0, np.cos(a), np.sin(a)]); big = kind == "open" or t > .86; g = (.55 + .45 * np.sin(np.pi * min(t * 1.15 + .12, 1)) ** .7) * q.uniform(.85, 1.1)
        if big and q.random() < .07: continue
        lean = np.radians((62 - 34 * t if kind == "open" else 38) + q.normal(0, 7)); d = np.array([np.cos(lean), 0, 0]) + out * np.sin(lean); l = .0265 * g if big else .0060 * q.uniform(.5, 1.5); W = l * (.78 if big else .9)
        M.sheet(m, l, W, q, curl=q.uniform(-.5, .1), cup=-.28, nx=2 if big else 1, ny=2 if big else 1, mat=at(TORN, SCALE), at=(o + out * .0026, M.rot(d, np.array([-np.sin(lean), 0, 0]) + out * np.cos(lean))), c=np.array([1, 1, 1]) * q.uniform(.75, 1.15) if big else np.array([1.5, 1.05, .8]) * q.uniform(.8, 1.2))
    return m
def ball(M, m, first=0):
    """gives a lump (the corners from the part `first` on) the coordinates of a picture without a seam"""
    for k in range(first, len(m.v)):
        if m.c[k][0, 3] in (EARTH, STONE): d = M.nrm(m.v[k] - m.v[k].mean(0)); m.uv[k] = np.stack([.03 + .94 * np.abs(np.arctan2(d[:, 1], d[:, 0])) / np.pi, .03 + .94 * np.arccos(np.clip(d[:, 2], -1, 1)) / np.pi], 1); cell = SOIL if m.c[k][0, 3] == EARTH else ROCK; mean = np.array([.040, .029, .020]) if cell == SOIL else np.array([.112, .114, .110]); m.c[k][:, :3] *= (1.35 if cell == SOIL else 1.0) / mean; m.c[k][:, 3] = at(int(m.c[k][0, 3]), cell)
    return m
def bodies(M, B, size):
    """B: name -> meshes, as make_debris.bodies() has made them; the old twigs, sticks and boughs are made anew here, everything else is added"""
    r = lambda k: np.random.default_rng(7000 + k); BI, RO, AL, DE, SP = BARKS["birch"], BARKS["rowan"], BARKS["alder"], BARKS["dead"], BARKS["spruce"]
    B["twig"] = [twig(M, L, R, r(i), (BI, BI, RO, AL, BI)[i], size, 5, n, .09)[0] for i, (L, R, n) in enumerate(((.045, .0009, 1), (.08, .0013, 2), (.13, .0019, 3), (.19, .0024, 3), (.065, .0014, 1)))]
    B["dead"] = [twig(M, L, R, r(10 + i), (DE, DE, DE, SP, DE)[i], size, 5, n, .12, stubs=.55, both=i in (1, 4))[0] for i, (L, R, n) in enumerate(((.06, .0014, 1), (.11, .0022, 2), (.19, .0034, 3), (.15, .0024, 4), (.045, .0026, 0)))]
    B["stick"] = [twig(M, L, R, r(20 + i), (DE, SP, DE, BI, DE)[i], size, 7, n, .10, stubs=.5, both=i in (0, 2))[0] for i, (L, R, n) in enumerate(((.24, .0042, 3), (.36, .0054, 4), (.50, .0072, 5), (.30, .0046, 4), (.60, .0088, 6)))]
    for i, (L, nl) in enumerate(((.07, 2), (.10, 3), (.085, 4))): q = r(30 + i); m, S = twig(M, L, .0012, q, BI, size, 5, 1, .08); leaves(M, m, S, q, nl, .043, .039); (B.__setitem__("birch_twig", [m]) if i == 0 else B["birch_twig"].append(m))
    B["bough"] = []
    for i, (L, R, n, nl) in enumerate(((.13, .0018, 1, 5), (.22, .0025, 3, 10), (.33, .0033, 4, 16), (.45, .0043, 5, 21), (.58, .0055, 6, 26))): q = r(40 + i); m, S = twig(M, L, R, q, BI, size, 5, n, .06, stubs=.12); leaves(M, m, S, q, nl, .046, .042); B["bough"].append(m)
    q = r(50); m, S = twig(M, .095, .0012, q, RO, size, 5, 0, .04); leaves(M, m, S, q, 5, .046, .020, droop=.15); B["rowan_twig"] = [m]
    for i, (L, R, n, nl) in enumerate(((.10, .0016, 0, 2), (.19, .0026, 1, 4), (.33, .0038, 3, 7), (.50, .0052, 4, 10))): q = r(60 + i); m, S = twig(M, L, R, q, RO, size, 5, n, .05, stubs=.2); a = size[50]; leaves(M, m, S, q, nl, .125, .125 * a, droop=.2); B.setdefault("rowan_bough", []).append(m)
    for i, (L, R, n, nl) in enumerate(((.12, .0017, 1, 3), (.24, .0028, 3, 8), (.40, .0042, 4, 13), (.55, .0056, 5, 17))):
        q = r(70 + i); m, S = twig(M, L, R, q, AL, size, 5, n, .06, stubs=.15); leaves(M, m, S, q, nl, .062, .056)
        for k in range(i + 1): o, d, _ = S[q.integers(len(S))]; M.lump(.0062, q, 1, .35, 0., (1.25, .8, .8), np.array([.030, .021, .015]), WOOD, m, o + np.array([0, 0, -.007]))          # last year's small cones
        B.setdefault("alder_bough", []).append(m)
    for i, (L, R, n, nl) in enumerate(((.14, .0014, 1, 7), (.27, .0021, 2, 14), (.44, .0032, 4, 22))): q = r(80 + i); m, S = twig(M, L, R, q, AL, size, 5, n, .045, np.float64(1.15), stubs=.1); leaves(M, m, S, q, nl, .058, .028, droop=.2); B.setdefault("willow_bough", []).append(m)
    for i, (L, R, n) in enumerate(((.13, .0015, 4), (.21, .0021, 8), (.31, .0030, 12), (.44, .0041, 17), (.60, .0056, 22))): B.setdefault("spruce_bough", []).append(spray(M, L, R, r(90 + i), size, n, (.12, .15, .2, .25, .28)[i], (.05, .0, .10, .05, .12)[i]))
    for i, (L, W, c, t) in enumerate(((.07, .026, .5, .4), (.11, .036, 1.0, .7), (.16, .044, .7, 1.1), (.23, .052, 1.3, 1.5))): q = r(100 + i); m = M.Mesh(); M.sheet(m, L, W, q, curl=c, cup=q.uniform(-.7, -.3), twist=t, wave=.02, nx=8, ny=3, mat=BARK); m.uv[0] = m.uv[0].copy(); m.uv[0][:, 1] = .5 + (m.uv[0][:, 1] - .5) * L / W * (.62 if i % 2 else .56); B.setdefault("strip", []).append(m)
    B["bark"] = []
    for i, (L, W) in enumerate(((.026, .023), (.042, .037), (.065, .057))): q = r(130 + i); m = M.Mesh(); M.sheet(m, L, W, q, curl=q.uniform(-.35, .35), cup=q.uniform(-.35, -.1), wave=.03, nx=5, ny=4, mat=BARK); B["bark"].append(m)
    for i, (L, R) in enumerate(((.010, .0012), (.018, .0011), (.027, .0016), (.036, .0020))): q = r(110 + i); m = M.Mesh(); P = M.path(L, 4, q, .10); M.tube(m, P, R * np.array([.7, 1, .7, .08]), PALE * q.uniform(.75, 1.1, (4, 1)) * np.linspace(.8, 1.1, 4)[:, None], sides=3, cap=False); B.setdefault("chip", []).append(m)
    B["cone"] = [cone(M, r(120), "closed"), cone(M, r(121), "open"), cone(M, r(122), "core")]
    B["gorse"].append(prickly(M, r(125), M.look, "gorse", .15, 5, 13)); B["heather"].append(prickly(M, r(126), M.look, "heather", .14, 6, 24))
    for k in ("clod", "sod", "stone"): [ball(M, m) for m in B[k]]
def prickly(M, q, look, kind, L, side, n):
    """a sprig of gorse with its spines or of heather with its scales, torn off"""
    m = M.Mesh(); g = kind == "gorse"; P = M.path(L, 8, q, .06); tint = M.G("stalk") * .6 if g else M.TW * 1.3; M.tube(m, P, .0016 * np.linspace(1.1, .5, 8), tint, sides=5, tipc=PALE); T = M.nrm(np.gradient(P, axis=0)); W = [(P[3:], n)]
    for k in range(side): j = 1 + int(k * 5 / side); d = side_way(M, T[j], q, (-1) ** k); p = M.path(L * q.uniform(.28, .45), 5, q, .09, P[j], d); M.tube(m, p, .0010 * np.linspace(1, .5, 5), tint, sides=4, cap=False); W.append((p[1:], n))
    for p, z in W:
        for k in range(z): t = q.uniform(0, 1) * (len(p) - 1.001); i = int(t); o = p[i] + (p[i + 1] - p[i]) * (t - i); a = M.nrm(p[i + 1] - p[i]); d = M.nrm(a * .6 + M.nrm(np.cross(a, q.normal(0, 1, 3)))); l = q.uniform(.010, .019) if g else q.uniform(.003, .006); c = look.leaf(kind, np.array([q.uniform(.2, 1), .7, 1.])); M.tube(m, [o, o + d * l], np.array([.0008, .0001]) if g else np.array([.0013, .0004]), c, NEEDLE, sides=3, cap=False)
    return m
