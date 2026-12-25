"""The plants closer than 4 m to the eye: every blade, leaf, sprig, pinna and twig stands alone, where the film's generator put it, and carries a scanned picture (near_src.py). The cards of level 0 keep the same places, so one goes over into the other.
python tools/flora/near.py [pages] [plants]     pages: build/flora/near_page*.raw, then tools/flora/pack.py near makes assets/flora/near_a.bin, near_b.bin; plants: assets/flora/near.bin, near.json
What moves together is one stiff card for the shader, as in level 0: T = along it, M = out of it, piv = the place on the limb it sits on, ext = how far it reaches."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, src, look, near_src as N, raster, plants as P, build as B
from cards import nrm, NONE, CLASS, S
F = src.F; Z = np.array([0., 0., 1.]); TOP = 4.2                    # metres of the unscaled plant: what sits higher is never within reach of the eye; the same number stands in flora.gdshader
OUT = B.OUT; KEEP = dict(willow=.80, alder=.72, birch=.66, bbirch=.8, yellow=.8)          # share of the film's leaves, the rest a little larger

# ------------------------------------------------------------------ pages
class Cell:
    """a picture on a page: foot at (0, 0), y up, in heights of the picture"""
def outline(p):
    """six corners that hold the whole leaf: foot, two on the left, tip, two on the right (x right, y up, in heights of the leaf)"""
    y, x = np.where(p.a > .12); h = p.h; foot = np.median(x[y >= y.max() - max(3, h // 60)]); X, Y = (x - foot) / h, (h - y) / h; e = .012; side = []
    for sg in (-1, 1):
        u = np.maximum(0, X * sg); best = None
        for lo in np.linspace(.06, .60, 28):
            for hi in np.linspace(lo + .06, .92, 24):
                a = (u * np.maximum(np.maximum((lo + e) / (Y + e), (1 + e - hi) / np.maximum(1 + e - Y, 1e-3)), 1)).max(); f = a * (1 + 2 * e + hi - lo)
                if best is None or f < best[0]: best = (f, sg * (a + .008), lo, hi)
        side.append(best[1:])
    (l, l1, l2), (r, r1, r2) = side; return foot, np.array([[0, -e], [l, l1], [l, l2], [0, 1 + e], [r, r2], [r, r1]])
def level(p, want=.21, lim=.92):
    """same brightness for all pictures: the colour comes from the film's formulas (look.py)"""
    k = min(want / max(float(p.mean() @ np.array([.3, .59, .11])), 1e-3), lim / max(np.percentile(p.c[p.a > .5], 99.5), 1e-3)); p.c = p.c * k; return p
def cells():
    """all pictures with their place on the pages; first page: 32 strips for blades, stalks, twigs"""
    A = N.pictures(); dry, green = N.blades(); C, L, st = {}, [], []
    for k, l in A.items():
        C[k] = []
        for i, p in enumerate(l):
            level(p); c = Cell(); c.name = "%s%d" % (k, i); c.h0 = p.h; c.mean = p.mean(); c.fill = p.a.sum() / p.h ** 2; l_ = r_ = t_ = b_ = 6
            if k in ("birch", "alder", "willow"): foot, c.k = outline(p); l_, r_ = max(0, int(np.ceil(-foot - c.k[1, 0] * p.h))) + 2, max(0, int(np.ceil(foot + c.k[4, 0] * p.h - p.w))) + 2; rows = (p.a > .4).sum(1); c.blade = np.where(rows > .30 * rows.max())[0].max() / p.h      # share of the height that is not stalk
            else: x = np.where(p.a[-max(4, p.h // 50):] > .4)[1]; foot = np.median(x) if len(x) else p.w / 2
            q = lambda a: np.pad(a, ((t_, b_), (l_, r_)) + ((0, 0),) * (a.ndim - 2)); c.pic = N.Pic(q(p.c), q(p.a), q(p.n), c.name); c.w, c.h = c.pic.w, c.pic.h; c.fx, c.fy = foot + l_, p.h + t_; c.x0, c.x1 = -foot / p.h, (p.w - foot) / p.h; C[k].append(c); L.append(c)
    def strip(k, p): level(p); c = Cell(); c.name = p.name; c.pic = p; c.w, c.h, c.px, c.py, c.layer = 64, S, 64 * len(st), 0, 0; c.mean = p.mean(); C.setdefault(k, []).append(c); st.append(c)
    for p in dry: strip("dry", p)
    for p in green: strip("green", p)
    bark = N.haven("wild_rooibos_bush"); flat = lambda a, n: N.Pic(np.clip(a, 0, 1), np.ones((S, 64), np.float32), n)
    for x0, y0 in ((3300, 0), (3560, 1500), (3000, 2040)): q = lambda a: cv2.resize(np.ascontiguousarray(a[y0:y0 + 2048, x0:x0 + 256]), (64, S), interpolation=cv2.INTER_AREA); strip("bark", flat(q(bark[0]), q(bark[2])))
    for p in (dry[5], green[4]): q = lambda a: cv2.resize(np.ascontiguousarray(a[700:1500, 18:46]), (64, S), interpolation=cv2.INTER_CUBIC); strip("culm", flat(q(p.c), q(p.n)))                      # stalks: the middle of a blade, without its edges
    assert len(st) <= 32, len(st); page = 1; x = y = sh = 0
    for c in sorted(L, key=lambda c: (-c.h, -c.w)):
        if x + c.w + 4 > S: x = 0; y += sh; sh = 0
        if y + c.h + 4 > S: page += 1; x = y = sh = 0
        c.layer, c.px, c.py = page, x + 2, y + 2; x += c.w + 4; sh = max(sh, c.h + 4)
    print("near pages", page + 1, "pictures", len(L), "strips", len(st), "last page filled to", y + sh); return C, st + L, page + 1
_C = None
def cell(kind):
    global _C
    if _C is None: _C = cells()
    return _C[0][kind]
def sheets_of_pages():
    """the pages as they are before they are packed: per page colour, coverage, normal, occlusion, light that comes through, places of the pictures"""
    cell("dry"); _, L, n = _C; g3 = np.array([.3, .59, .11], np.float32)
    for i in range(n):
        rgb = np.zeros((S, S, 3), np.float32); al = np.zeros((S, S), np.float32); no = np.zeros((S, S, 3), np.float32); no[..., 2] = 1; oc = np.full((S, S), .65, np.float32); th = np.full((S, S), .5, np.float32); rect = []
        for c in L:
            if c.layer != i: continue
            p = c.pic; sl = (slice(c.py, c.py + c.h), slice(c.px, c.px + c.w)); g = p.c @ g3; w = np.maximum(p.a, 1e-3).astype(np.float32); bl = lambda s: cv2.GaussianBlur(g * w, (0, 0), s) / cv2.GaussianBlur(w, (0, 0), s); rgb[sl], al[sl], no[sl] = p.c, p.a, p.n; oc[sl] = np.clip(.65 * (bl(1.5) / np.maximum(bl(7), 1e-3)) ** .5, .3, .95); th[sl] = np.clip(.5 * (g / np.maximum(bl(12), 1e-3)) ** .8, .15, .95); rect.append((c.px, c.py, c.w, c.h))      # th: how much light comes through; veins and folds less
        yield i, rgb, al, no, oc, th, rect
_T = {}
def atlas(lv):
    """all pages in a smaller copy (level lv) for raster.textured(): r g b a, normal"""
    if lv not in _T:
        o = []; k = 2 ** lv
        for i, rgb, al, no, oc, th, rect in sheets_of_pages(): w = np.maximum(al, 1e-4)[..., None]; f = lambda q: q.reshape(S // k, k, S // k, k, -1).mean((1, 3)); W = f(w); o.append(np.concatenate([f(rgb * w) / W, f(al[..., None]), f(no * w) / W], -1).astype(np.float32))
        _T[lv] = np.stack(o)
    return _T[lv]
def drawn(so):
    """the pieces of a plant as triangles: corners, normals, places in the pictures (0..1), page, colour, twig they sit on, class"""
    o = [[] for _ in range(7)]; rod = [[] for _ in range(4)]
    for kind, l in so.p.items():
        for q in l:
            k = q["lod"] != COARSE; V, n = q["V"][k].copy(), q["n"][k].copy()
            if not k.any(): continue
            f = [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)] if kind == "strip" else [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]; m = len(V); g = lambda a: a[:, np.array(f)].reshape(m * 4, 3, -1); e = lambda a: np.repeat(a, 4, 0)
            r = q["misc"][k][:, 2] > .99 if kind == "strip" else np.zeros(m, bool); c = np.repeat((V[:, 0::2] + V[:, 1::2]) / 2, 2, 1); d = V - c; w = np.linalg.norm(d, axis=2, keepdims=True) * np.tile([-1., 1.], 3)[None, :, None]
            for lst, v in zip(rod, (e(r), g(c), g(w), g(n))): lst.append(v)
            for lst, v in zip(o, (g(V), g(n), g(q["uv"][k]), e(q["lay"][k].astype(int)), g(q["tint"][k]), e(q["piv"][k]), e(q["cls"][k]))): lst.append(v)
    T = Drawn(np.concatenate(x) for x in o); T.round, c, w, n = (np.concatenate(x) for x in rod); k = T.round; T.rod = c[k], w[k], n[k]; T[1][k] = nrm(np.cross(np.cross(n[k], Z), n[k]) + 1e-9); return T
class Drawn(list): pass
def turned(T, so_view):
    """corners of the triangles of drawn() with the round twigs turned to a viewer; they are kept apart in T.round"""
    V = T[0].copy(); k = T.round; mid, w, way = T.rod; X = nrm(np.cross(way, so_view)); V[k] = mid + X * w; return V
def write_pages():
    t = time.time()
    for i, rgb, al, no, oc, th, rect in sheets_of_pages():
        c_, m_ = raster.dilate(rgb, al, no); o_ = raster.dilate(np.dstack([oc, th, th]), al)[0]; w = al > .02; save(i, c_, al, np.where(w[..., None], no, m_), np.where(w, oc, o_[..., 0]), np.where(w, th, o_[..., 1]), rect)
    n = _C[2]; json.dump(dict(pages=n, size=S), open(os.path.join(OUT, "near.json"), "w")); print("near pages written %.0f s" % (time.time() - t))
def save(i, c, a, n, o, th, rect):
    """like build.save, but the last channel of the second page is the light that comes through instead of the normal's z"""
    A, Q = B.mips(rect, c, a, n, o, th); open(os.path.join(OUT, "near_page%02d_a.raw" % i), "wb").write(A); open(os.path.join(OUT, "near_page%02d_b.raw" % i), "wb").write(Q); k = np.frombuffer(A, np.uint8, S * S * 4).reshape(S, S, 4).astype(float); w = k[..., 3:] / 255; cv2.imwrite(os.path.join(OUT, "near_page%02d.jpg" % i), np.clip(k[..., 2::-1] * w + 90 * (1 - w), 0, 255).astype(np.uint8), [1, 90])

# ------------------------------------------------------------------ pieces of six corners
# Everything is made of pieces with six corners and four triangles: "leaf" = foot, two left, tip, two right, creased from foot to tip; "strip" = three rows of two.
# 16 pieces that lie close together are one block; the graphics card draws only the blocks that are near and in view (game/flora/near_pick.glsl). 128 bytes a piece, unpacked in flora.gdshader.
RANGE = 6.0                                                         # metres: places are stored as 16 bit numbers between -RANGE and RANGE
ALL, FINE, COARSE = 0, 1, 2                                         # at any distance | only close by | only further away (limits: NEAR_LOD in flora.gdshader and near_pick.glsl)
class Pieces:
    def __init__(s): s.p = {"leaf": [], "strip": []}; s.bones = None
    def put(s, kind, V, n, frame, uv, lay, tint, misc, piv, bone, ext, sv=None, lod=ALL):
        """V, n (m,6,3) corners and normals of the surface, frame (T, M, class) of the stiff card they belong to, uv (m,6,2), lay (m,), tint (m,6,3) or (m,3), misc (m,3) sway, phase, turn toward the viewer, piv (m,3), bone (m,), ext (m,2), sv points for the light"""
        m = len(V)
        if m == 0: return
        b = lambda a, *d: np.broadcast_to(np.asarray(a, float), (m,) + d).copy(); T, M, cls = frame; tint = np.array(tint, float); tint = tint[:, None] if tint.ndim == 2 else tint; tint = b(tint, 6, 3); tint[..., 2] = np.minimum(tint[..., 2], 1.5 * tint[..., :2].max(-1))                  # yellow and orange pictures have next to no blue: do not make their dark rims violet
        s.p[kind].append(dict(V=b(V, 6, 3), n=b(nrm(n), 6, 3), T=b(nrm(b(T, 3)), 3), M=b(M, 3), cls=b(cls), uv=b(uv, 6, 2), lay=b(lay), tint=np.clip(tint, 0, 2.99), misc=b(misc, 3), piv=b(piv, 3), bone=b(bone), ext=b(ext, 2), sv=b(V if sv is None else sv, 6, 3), lod=b(lod)))
    def grid(s, V, n, frame, uv, lay, tint, misc, piv, bone, ext, lod=ALL):
        """a sheet of R rows and C columns, (m,R,C,.), R odd: cut into pieces. piv (m,3) or one for every row (m,R,3)"""
        m, R, C_ = V.shape[:3]; assert R % 2 == 1
        for r in range(0, R - 1, 2):
            for c in range(C_ - 1): g = lambda a: np.stack([a[:, r + k // 2, c + k % 2] for k in range(6)], 1); s.put("strip", g(V), g(n), frame, g(uv), lay, tint if tint.ndim == 2 else g(tint), misc, piv if piv.ndim == 2 else piv[:, r], bone, ext, None, lod)
    def write(s, name, fine, coarse):
        """-> table of blocks (n,8), data of the pieces (n * 16, 32 words)"""
        rid = [f for k, f in B.FAMILY if name.startswith(k)][0] * 3; low = rid > 8; T_, D_ = [], []
        for kind, l in s.p.items():
            if not l: continue
            o = {k: np.concatenate([q[k] for q in l]) for k in l[0]}; g = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1); c = g(o["piv"] if name.startswith("GRASS") else o["V"].mean(1)); q = np.clip(((c + 8) / 16 * 1024), 0, 1023).astype(np.int64); code = sum((((q[:, a] >> b) & 1) << (3 * b + a)) for a in range(3) for b in range(10)); order = np.lexsort((code, o["lod"])); o = {k: v[order] for k, v in o.items()}
            m = len(order); lods = o["lod"]; cut = np.r_[0, np.where(np.diff(lods))[0] + 1, m]; pad = [];
            for a, b in zip(cut[:-1], cut[1:]): pad.append(np.r_[np.arange(a, b), np.full(-(b - a) % 16, -1)])
            ix = np.concatenate(pad); empty = ix < 0; ix = np.where(empty, 0, ix); o = {k: v[ix] for k, v in o.items()}; o["V"] = np.where(empty[:, None, None], o["piv"][:, None], o["V"]); m = len(ix); V, n, T, M, piv = g(o["V"]), g(o["n"]), g(o["T"]), g(o["M"]), g(o["piv"]); ratio, d1 = B.shade(name, o["sv"].reshape(-1, 3), np.repeat(o["cls"], 6), fine, coarse, True); ratio = ratio.reshape(m, 6); d1 = d1.reshape(m, 6, 3).mean(1)
            u16 = lambda a: np.clip(np.round((a / RANGE * .5 + .5) * 65535), 0, 65535).astype(np.uint32); u8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint32); w = np.zeros((m, 32), np.uint32)
            def oct_(a, bits): a = a / np.abs(a).sum(-1, keepdims=True); f = a[..., 2] < 0; sg = lambda x: np.where(x >= 0, 1., -1.); x, y = np.where(f, (1 - np.abs(a[..., 1])) * sg(a[..., 0]), a[..., 0]), np.where(f, (1 - np.abs(a[..., 0])) * sg(a[..., 1]), a[..., 1]); k = 2 ** bits - 1; e = lambda t: np.clip(np.round((t * .5 + .5) * k), 0, k).astype(np.uint32); x, y = e(x), e(y); X, Y = x / k * 2. - 1, y / k * 2. - 1; z = 1 - np.abs(X) - np.abs(Y); f = z < 0; X, Y = np.where(f, (1 - np.abs(Y)) * sg(X), X), np.where(f, (1 - np.abs(X)) * sg(Y), Y); return x, y, nrm(np.stack([X, Y, z], -1))
            tx, ty, Tq = oct_(T, 12); up = np.where(np.abs(Tq[:, 1:2]) < .9, [[0., 1., 0.]], [[1., 0., 0.]]); A = nrm(np.cross(up, Tq)); Bq = np.cross(Tq, A); ang = np.arctan2((M * Bq).sum(1), (M * A).sum(1)); ang = np.round((ang / (2 * np.pi) % 1) * 4096).astype(np.uint32) % 4096; bone = o["bone"].astype(np.uint32); P16 = u16(piv)
            w[:, 0] = P16[:, 0] | P16[:, 1] << 16; w[:, 1] = P16[:, 2] | (bone & 511) << 16 | (bone >> 9 & 1) << 25 | o["cls"].astype(np.uint32) << 26; w[:, 2] = tx | ty << 12 | o["lay"].astype(np.uint32) << 24 | o["lod"].astype(np.uint32) << 27; w[:, 3] = ang | u8(o["misc"][:, 0]) << 12 | u8(o["misc"][:, 1]) << 20; w[:, 4] = u8(o["ext"][:, 0] / 2.55) | u8(o["ext"][:, 1] / 1.275) << 8 | u8(o["misc"][:, 2]) << 16 | np.uint32(rid) << 24; e = u8(d1 * .5 + .5); w[:, 5] = e[:, 0] | e[:, 1] << 8 | e[:, 2] << 16
            Q = u16(V); nx, ny, _ = oct_(n, 8); uv = np.clip(np.round(o["uv"] * 65535), 0, 65535).astype(np.uint32); t = u8(o["tint"] / 3); r = u8(ratio / 2)
            for k in range(6): a = 8 + k * 4; w[:, a] = Q[:, k, 0] | Q[:, k, 1] << 16; w[:, a + 1] = Q[:, k, 2] | nx[:, k] << 16 | ny[:, k] << 24; w[:, a + 2] = uv[:, k, 0] | uv[:, k, 1] << 16; w[:, a + 3] = t[:, k, 0] | t[:, k, 1] << 8 | t[:, k, 2] << 16 | r[:, k] << 24
            q = V.reshape(-1, 96, 3); q = np.concatenate([q, piv.reshape(-1, 16, 3)], 1) if low else q; lo, hi = q.min(1), q.max(1); mid = (lo + hi) / 2; rad = np.linalg.norm(q - mid[:, None], axis=2).max(1); sits = np.linalg.norm(piv.reshape(-1, 16, 3) - mid[:, None], axis=2); T_.append(np.c_[mid, rad, np.full(len(mid), {"leaf": 0., "strip": 1.}[kind]), o["lod"].reshape(-1, 16)[:, 0], sits.max(1), 0 * rad]); D_.append(w)
        return np.concatenate(T_), np.concatenate(D_)
def field(L, k, i): return np.array([getattr(c, k) for c in L], float)[i]
def means(L, i): return np.stack([c.mean for c in L])[i]
def single(so, L, i, O, D, X, size, col, frame, piv, bone, ext, misc, fold, droop=.12, lod=ALL):
    """leaves with stalk: picture i of each, O foot, D along, X to the right (unit), size = length of the blade"""
    K = np.stack([c.k for c in L])[i]; h = (size / field(L, "blade", i))[:, None, None]; Nn = np.cross(X, D); y = K[..., 1]; z = np.abs(K[..., 0]) * fold[:, None] - droop * y ** 2; O = O - D * (size * .10)[:, None]; V = O[:, None] + (X[:, None] * K[..., :1] + D[:, None] * y[..., None] + Nn[:, None] * z[..., None]) * h; sl = fold[:, None]
    n = np.stack([Nn, Nn + X * sl, Nn + X * sl + D * .15, Nn + D * .3, Nn - X * sl + D * .15, Nn - X * sl], 1); px, py, fx, fy, h0 = (field(L, q, i)[:, None] for q in ("px", "py", "fx", "fy", "h0")); uv = np.stack([(px + fx + K[..., 0] * h0) / S, (py + fy - y * h0) / S], -1); so.put("leaf", V, n, frame, uv, field(L, "layer", i), col / means(L, i), misc, piv, bone, ext, V.mean(1, keepdims=True), lod)
def ways(line):
    T = np.empty_like(line); T[:, 1:-1] = line[:, 2:] - line[:, :-2]; T[:, 0] = line[:, 1] - line[:, 0]; T[:, -1] = line[:, -1] - line[:, -2]; return nrm(T)
def sheets(so, L, i, line, X, w, col, frame, piv, bone, ext, misc, cup=0.0, mirror=None, lod=ALL, own_hue=0.0):
    """long pictures along a line: line (m,R,3) from foot to tip, X (m,3) to the right, w (m,) metres per height of the picture across; cup = both sides drop by that share of their width (then three columns)"""
    m, R = line.shape[:2]; T = ways(line); X = nrm(X[:, None] - T * (X[:, None] * T).sum(-1, keepdims=True)); Nn = np.cross(X, T); a, b = field(L, "x0", i), field(L, "x1", i); mi = np.ones(m) if mirror is None else np.where(mirror, -1., 1.); cup = np.broadcast_to(np.asarray(cup, float), (m,)); y = np.linspace(0, 1, R)[None]; px, py, fx, fy, h0 = (field(L, q, i) for q in ("px", "py", "fx", "fy", "h0")); V, n, uv = [], [], []
    for c in (a, 0 * a, b) if np.any(cup) else (a, b): x = c * w * mi; V.append(line + X * x[:, None, None] - Nn * (np.abs(x) * cup)[:, None, None]); n.append(Nn + X * (np.sign(x) * cup)[:, None, None]); uv.append(np.stack([np.broadcast_to(((px + fx + c * h0) / S)[:, None], (m, R)), ((py + fy)[:, None] - y * h0[:, None]) / S], -1))
    so.grid(np.stack(V, 2), np.stack(n, 2), frame, np.stack(uv, 2), field(L, "layer", i), toned(np.asarray(col, float), means(L, i), own_hue), misc, piv, bone, ext, lod)
def toned(col, mean, own_hue):
    """factor that brings a picture to a colour; own_hue: share of its own hue that it keeps"""
    if own_hue == 0: return col / mean
    g = np.array([.3, .59, .11]); a, b = (col @ g)[:, None], (mean @ g)[:, None]; return a / b * ((col / a) / (mean / b)) ** (1 - own_hue)
def rods(so, k, line, r, col, frame, piv, bone, ext, misc, i=0, lod=ALL):
    """thin twigs and stalks: line (m,R,3), r radius (m,R); a ribbon with bark from a strip whose width the shader turns to the viewer. That is what misc[2] = 1 says; the normals hold the way along the twig"""
    c = cell(k)[i]; m, R = line.shape[:2]; r = np.broadcast_to(r, (m, R)); T = ways(line); ref = np.where(np.abs(T[..., 2:3]) > .8, np.array([1., .1, 0]), Z); X = nrm(np.cross(T, ref)); arc = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(line, axis=1), axis=2), 1)], 1); v = 1 - ((np.arange(m) * .371 % 1)[:, None] * .5 + np.minimum(arc / .55, .49)); col = np.broadcast_to(np.asarray(col, float), (m, 3)) / c.mean; misc = np.array(np.broadcast_to(misc, (m, 3)), float); misc[:, 2] = 1
    so.grid(np.stack([line + X * (sg * r)[..., None] for sg in (-1, 1)], 2), np.stack([T, T], 2), frame, np.stack([np.stack([np.full((m, R), (c.px + 32 + 26 * sg) / S), v], -1) for sg in (-1, 1)], 2), c.layer, col, misc, piv, bone, ext, lod)
def limb(so, st, r, col, cls, bone, ph, key="culm", lod=ALL):
    """a limb in stiff lengths of three rings, each on its own place of the rod"""
    n, R = st.shape[:2]
    for q in range(0, R - 1, 2): line = st[:, q:q + 3]; T = nrm(line[:, -1] - line[:, 0]); ref = np.where(np.abs(T[:, 2:3]) > .8, np.array([[1., .03, 0]]), Z[None]); M = nrm(np.cross(T, ref)); rods(so, key, line, np.broadcast_to(r, (n, R))[:, q:q + 3], col, (T, M, float(cls)), line[:, 0], bone, np.stack([np.zeros(n), np.full(n, float(np.max(r)))], 1), np.stack([np.full(n, .5 * q / R), ph, 0 * ph], -1), lod=lod)
BARK = np.array([.0183, .0151, .0124])                                 # mean colour of the bark page of the cards
def stems(so, P, r, col, bone, ph, flex, R, lod=ALL):
    """round stems and branches: a smooth curve instead of the corners at every ring of the card level. r (n,R) radius, bone (n,(R-1)/2) rod of every length, flex (from, to) how much it sways"""
    st = curve(P, np.linspace(0, 1, R)); n = len(P); r = np.broadcast_to(r, (n, R)); col = np.broadcast_to(np.asarray(col, float), (n, 3))
    for q in range((R - 1) // 2):
        line = st[:, 2 * q:2 * q + 3]; j = np.where(line[:, 0, 2] < TOP)[0]
        if len(j) == 0: continue
        line = line[j]; T = nrm(line[:, 2] - line[:, 0]); ref = np.where(np.abs(T[:, 2:3]) > .8, np.array([[1., .1, 0]]), Z[None]); m = len(j); rr = r[j][:, 2 * q:2 * q + 3]
        rods(so, "bark", line, rr, col[j], (T, nrm(np.cross(T, ref)), 0.0), line[:, 0], np.asarray(bone)[j, q], np.stack([np.zeros(m), rr.max(1)], 1), np.stack([np.full(m, flex[0] + (flex[1] - flex[0]) * 2 * q / (R - 1)), np.asarray(ph)[j], np.ones(m)], -1), 1 + q % 2, lod)
def curve(q, x):
    """a polyline of few corners as a smooth curve, at the places x (0..1)"""
    from scipy.interpolate import CubicSpline
    return CubicSpline(np.linspace(0, 1, q.shape[1]), q, axis=1, bc_type="natural")(x)
def choose(L, want, rng, near=.35):
    """for every wanted colour one of the pictures that come closest in hue"""
    h = lambda c: np.stack([np.log(np.maximum(c[..., 0], 1e-3) / np.maximum(c[..., 1], 1e-3)), .5 * np.log(np.maximum(c[..., 2], 1e-3) / np.maximum(c[..., 1], 1e-3))], -1); d = np.linalg.norm(h(want)[:, None] - h(np.stack([c.mean for c in L]))[None], axis=-1); return (d - rng.gumbel(0, near * .35, d.shape)).argmin(1)

# ------------------------------------------------------------------ kinds of plants
def grass(name):
    g, m = src.make([name])[name]; so = Pieces(); rng = np.random.default_rng(14); kind = m[0]; cls = float(CLASS[kind])
    for part, p in enumerate([p for p in g.parts if p[0] == "ribbons"]):
        V, f = p[1].astype(float), p[2]; per = int(round(2 / (len(V) / len(f) - 1))) + 2; n = len(V) // per; v = V.reshape(n, per, 3); K = (per + 1) // 2; c = np.concatenate([(v[:, 0:-1:2] + v[:, 1:-1:2]) / 2, v[:, -1:]], 1); side = nrm(v[:, 1] - v[:, 0]); w = np.linalg.norm(v[:, 3] - v[:, 2], axis=1); fa = p[3].reshape(n, per, 3)[:, [2 * k for k in range(K - 1)] + [per - 1]]; L = np.linalg.norm(np.diff(c, axis=1), axis=2).sum(1)
        if part == 0:
            tall = L > np.quantile(L, .55); order = rng.uniform(0, 1, n) / np.where(tall, .85, .46) / (.62 if "SHORT" in name else 1); wide = np.where(tall, 1.0, 1.25) * 1.18 * rng.uniform(.75, 1.2, n); a0 = fa[:, 0, 0]; dead = rng.uniform(0, 1, n) < np.clip(a0 * 1.8 - .1 if kind == "straw" else a0 * 5 - 3.9, 0, 1); tw = rng.normal(0, .9, n); ph = rng.uniform(0, 1, n); pic = rng.integers(0, 1 << 20, n); mir = np.where(rng.uniform(0, 1, n) < .5, -1., 1.); v0 = rng.uniform(0, .10, n)
            for lod, keep, bigger, rows in ((FINE, 1.0, 1.0, (7, 5, 3)), (COARSE, .62, 1.36, (5, 3, 3))):                   # further away the same blades, two of three, wider and in fewer lengths
                for (lo, hi), R in zip(((.42, 9), (.22, .42), (0, .22)), rows):
                    for k, q in (("dry", dead), ("green", ~dead)):
                        j = np.where(q & (order < keep) & (L >= lo) & (L < hi))[0]
                        if len(j) == 0: continue
                        x = np.linspace(0, 1, R) ** 1.12; line = curve(c[j], x); T = ways(line); X0 = nrm(side[j][:, None] - T * (side[j][:, None] * T).sum(-1, keepdims=True)); t = tw[j][:, None, None] * x[None, :, None] ** 1.3; X = X0 * np.cos(t) + np.cross(T, X0) * np.sin(t); col = look.leaf(kind, curve_of(fa[j], x)); A = cell(k); i = pic[j] % len(A); hw = (w[j] * wide[j] * bigger)[:, None] * .5 * np.interp(x, [0, .08, .8, 1], [.75, 1, .9, .45])[None]; Nn = np.cross(X, T); px = field(A, "px", i)
                        d = line[:, -1] - line[:, 0]; H = np.linalg.norm(d, axis=1); d = d / H[:, None]; ac = nrm(X[:, 0] - d * (X[:, 0] * d).sum(-1, keepdims=True)); y = 1 - (v0[j][:, None] + (1 - v0[j][:, None]) * x[None]) * .996 - .002; e = lambda f: np.stack([f(-1.), f(1.)], 2)
                        so.grid(e(lambda s: line + X * (s * hw)[..., None]), e(lambda s: Nn + X * s * .55), (ac, d, cls), e(lambda s: np.stack([np.broadcast_to(((px + 32 + 30.5 * s * mir[j]) / S)[:, None], y.shape), y], -1)), 0, np.repeat((col / means(A, i)[:, None])[:, :, None], 2, 2), np.stack([0 * H, ph[j], 0 * H], -1), line[:, 0], NONE, np.stack([H, 0 * H + .004], 1), lod)
        else:
            x = np.linspace(0, 1, 5); line = curve(c, x); d = line[:, -1] - line[:, 0]; H = np.linalg.norm(d, axis=1); d = d / H[:, None]; ph = rng.uniform(0, 1, n); mi = np.stack([0 * ph, ph, 0 * ph], -1); fr = (side, d, cls); piv = c[:, 0]; seed = look.leaf("seed", fa[:, -1]) * [.62, .70, .64]; ex = np.stack([H, np.full(n, .02)], 1)
            hp = np.minimum(L * .36, .20) * rng.uniform(.75, 1.15, n); D41 = curve(c, np.linspace(0, 1, 41)); u = np.linspace(0, 1, 5)[None] * (1.004 - hp / L)[:, None] * 40; a = np.minimum(u.astype(int), 39); g_ = (u - a)[..., None]; r_ = np.arange(n)[:, None]; rods(so, "culm", D41[r_, a] * (1 - g_) + D41[r_, a + 1] * g_, .0009 * np.interp(x, [0, 1], [1.2, .75])[None], seed * [.95, 1.0, .85], fr, piv, NONE, ex, mi)          # the picture of the ear has a stalk of its own: this one ends where it begins
            t = 1 - (hp / L)[:, None] * (1 - np.linspace(0, .9999, 3))[None]; k = np.minimum((t * 40).astype(int), 39); e = (t * 40 - k)[..., None]; pl = D41[r_, k] * (1 - e) + D41[r_, k + 1] * e; Lp = cell("panicle"); i = rng.integers(0, len(Lp), n)
            for turn in (False, True): sheets(so, Lp, i, pl, nrm(np.cross(d, side)) if turn else side, hp * .92, seed, fr, piv, NONE, ex, mi, mirror=np.full(n, turn))
    return so, g
def curve_of(fa, x): K = fa.shape[1]; q = np.clip(x, 0, 1) * (K - 1); i = np.minimum(q.astype(int), K - 2); t = (q - i)[None, :, None]; return fa[:, i] * (1 - t) + fa[:, i + 1] * t
def table(so, bo): so.bones, new = bo.table(); return new
def bracken(name):
    g, m = src.make([name])[name]; l = g.loc; so = Pieces(); rng = np.random.default_rng(l["seed"] + 5); kind = m[1]; bo = P.Bones(); bid = bo.add(l["P"], .0045, "frond" if "GREEN" in name else "dry", .22, 0); new = table(so, bo); cls = float(CLASS["br_" + kind.split("_")[1]]); own, lp = l["own"], l["lp"]; n = len(own); D = nrm(l["d"]); X = nrm(l["S"] - D * (l["S"] * D).sum(1, keepdims=True)); X = np.where(np.cross(X, D)[:, 2:3] < 0, -X, X)
    A = cell("bracken_dry") + cell("bracken"); A = [A[i] for i in dict(bracken_brown=(0, 2, 3, 4), bracken_orange=(0, 1, 3, 6), bracken_green=(5, 7, 8, 9))[kind]]; k = np.where(rng.uniform(0, 1, n) < .25, rng.integers(0, len(A), n), own % len(A)); curl = rng.normal(0, .10, n) + rng.uniform(0, .34, n) * l["collapse"]; ro = rng.normal(0, .10 + .5 * l["collapse"], n)[:, None]; X = X * np.cos(ro) + np.cross(D, X) * np.sin(ro); col = look.leaf(kind, np.stack([l["c"], np.full(n, .55), 1 - .4 * l["r"]], -1)) * rng.uniform(.88, 1.12, n)[:, None]; ph = np.random.default_rng(l["seed"]).uniform(0, 1, l["n"]); wide = lp * rng.uniform(1.02, 1.30, n); mir = rng.uniform(0, 1, n) < .5; mi = np.stack([np.clip(l["ss"], 0, 1) ** 1.3 * .8 + .1, ph[own], 0 * lp], -1)
    keep = rng.uniform(0, 1, n) > .14 * min(l["collapse"] * 2, 1)                       # dead fronds have lost some
    for lod, R in ((FINE, 5), (COARSE, 3)): u = np.linspace(0, 1, R); line = l["p"][:, None] + D[:, None] * (lp[:, None] * u)[..., None] - Z * (l["sag"][:, None] * lp[:, None] * u[None] ** 2)[..., None] + np.cross(X, D)[:, None] * ((curl * lp)[:, None] * np.sin(u * 3.1)[None])[..., None]; q = keep; sheets(so, A, k[q], line[q], X[q], wide[q], col[q], (D[q], np.cross(X, D)[q], cls), l["p"][q], new[bid][own][q], np.stack([lp, np.full(n, .03)], 1)[q], mi[q], cup=.18 + .5 * l["collapse"], mirror=mir[q], lod=lod)
    limb(so, P.resample(l["P"], 9), .0042 * (1 - .85 * np.linspace(0, 1, 9))[None], look.color("stalk", np.zeros(3)) * ([.8, 1.25, .8] if "GREEN" in name else [1, 1, 1]), cls, new[bid], ph); return so, g
def broad_bones(so, l, g):
    """the rods of plants.broad(): the same table"""
    bo = P.Bones(); PS = l["PS"]; sp = np.minimum(.42 * l["L"] ** .9, .45)
    if l["stems"] == 1: C_, R = P.stem_line(g.parts[0], 9); Ht = l["H"]; lo, up, zj = P.trunk_bones(bo, C_, R, Ht); par, xp = P.on_trunk(l["P0"][:, 2], lo, up, zj, Ht); mass = P.share(l["L"])
    else:
        cut = .38; lo, up = bo.split(PS, l["RS"][:, 0], "stem", cut); so_, u_ = l["so"], l["u"]; q = u_ > cut; par = np.where(q, up[so_], lo[so_]); xp = np.where(q, (u_ - cut) / (1 - cut), u_ / cut); mass = np.zeros(l["m"])
        for i in range(l["stems"]): mass[so_ == i] = P.share(l["L"][so_ == i])
    bid = bo.add(l["B1"], l["r1"], "branch", sp, 2, par, xp, mass); new = table(so, bo); return new[bid], new[lo], new[up]
def broad(name):
    fam, kind = P.BROAD[name]; g, m = src.make([name])[name]; l = g.loc; so = Pieces(); O, X, Y, W, ln = P.spray_frames(l); ph = np.random.default_rng(l["seed"]).uniform(0, 1, l["m"]); br = l["o2"]; bid, lo, up = broad_bones(so, l, g); rng = np.random.default_rng(l["seed"] + 9); cls = float(CLASS[kind]); use = O[:, 2] < TOP; fl = .55 + .45 * l["s"]; share = KEEP.get(fam, 1.0)
    lf = [p for p in g.parts if p[0] == "leaves"][0]; V = lf[1].astype(float); comp = l["comp"]; nn = len(l["ol"]) if comp else l["nn"]; own = l["o3"][l["ol"] if comp else l["ol"][l["j"]]]; V = V.reshape(nn, -1, 3); fa = lf[3].reshape(nn, -1, 3).mean(1); j = np.where(use[own] & (rng.uniform(0, 1, nn) < share))[0]; o = own[j]; col = look.leaf(kind, np.stack([fa[j, 0], np.full(len(j), .55), fa[j, 2]], -1)); wy = np.zeros(len(O)); np.maximum.at(wy, o, np.abs(((V[j].mean(1) - O[o]) * Y[o]).sum(1)))
    ride = lambda o: ((X[o], W[o], cls), O[o], bid[br[o]], np.stack([ln[o] * 1.12, np.minimum(wy[o], .5)], 1), np.stack([fl[o], ph[br[o]], 0 * fl[o]], -1))
    if comp: L = cell("rowan"); i = choose(L, col, rng); D = nrm(l["dl"][j]); LL = l["LL"][j] * 1.10; u = np.linspace(0, 1, 3); line = l["pl"][j][:, None] + D[:, None] * (LL[:, None] * u)[..., None] - Z * (.30 * LL[:, None] * u[None] ** 2)[..., None]; sheets(so, L, i, line, nrm(np.cross(D, Z) + rng.normal(0, .15, D.shape)), LL * rng.uniform(1.05, 1.28, len(j)), col, *ride(o), cup=.35, own_hue=.45)          # its midrib is yellow: under the full tint of a dark green leaf it glowed orange
    else:
        L = cell(dict(willow="willow", alder="alder").get(fam, "birch")); i = choose(L, col, rng); v = V[j]; k = v.shape[1]; D = v[:, 2 if k == 4 else 3] - v[:, 0]; size = np.linalg.norm(D, axis=1); D = D / size[:, None]; Xs = (v[:, 3] - v[:, 1]) if k == 4 else (v[:, 5] - v[:, 1]); area = .62 * size * np.linalg.norm(Xs, axis=1) / (1 if k == 4 else .92); Xs = nrm(Xs - D * (Xs * D).sum(1, keepdims=True)); pic = field(L, "fill", i) / field(L, "blade", i) ** 2; size = size * np.clip(np.sqrt(area / (pic * size ** 2)), .85, 1.15 if fam == "willow" else 1.35) * share ** -.42
        fold = np.clip(rng.normal(.42, .22, len(j)), -.1, 1.0); some = np.where(rng.uniform(0, 1, len(j)) < .46)[0]; single(so, L, i, v[:, 0], D, Xs, size, col, *ride(o), fold=fold, droop=.16, lod=FINE); q = some; single(so, L, i[q], v[q, 0], D[q], Xs[q], size[q] * 1.43, col[q], *ride(o[q]), fold=fold[q], droop=.16, lod=COARSE)            # further away every second leaf, larger
    tw = look.color("twig", np.zeros(3)) * (1.0 if "birch" in fam else 1.4); k = np.where(use)[0]; B2 = curve(l["B2"][k].astype(float), np.linspace(0, 1, 5)); r2 = np.stack([np.interp(np.linspace(0, 1, 5), np.linspace(0, 1, 4), q) for q in l["r2"][k]]); rods(so, "bark", B2, r2, tw, *ride(k), lod=FINE); rods(so, "bark", B2[:, ::2], r2[:, ::2], tw, *ride(k), lod=COARSE); k = np.where(use[l["o3"]])[0]; rods(so, "bark", l["B3"][k], .0011 * np.array([[1, .75, .45]]), tw * 1.15, *ride(l["o3"][k]), i=1, lod=FINE)
    if name.startswith("BUSH"):                                                  # the stems of level 0 give way to these (flora.gdshader: all plants of the family of the bushes)
        col = BARK * [2.7, 2.8, 2.5]; m = l["stems"]; u = (np.arange(8) + .5) / 8; stems(so, l["PS"].astype(float), np.stack([np.interp(np.linspace(0, 1, 17), np.linspace(0, 1, 22), q) for q in l["RS"]]), col, np.where(u[None] > .38, up[:, None], lo[:, None]), np.zeros(m), (0, .3), 17); r1 = l["r1"][:, None] * np.interp(np.linspace(0, 1, 7), [0, 1], [1, .15])[None]
        for lod, R in ((FINE, 7), (COARSE, 3)): stems(so, l["B1"].astype(float), r1[:, ::(6 // (R - 1))], col, np.repeat(bid[:, None], 3, 1), ph, (0, .55), R, lod)
    return so, g
def spiny(name):
    g, m = src.make([name])[name]; l = g.loc; so = Pieces(); rng = np.random.default_rng(l["seed"] + 3); kind = m[1]; cls = float(CLASS[kind]); hea = kind == "heather"; bo = P.Bones(); bid = bo.add(l["P"], .005, kind, .10 if hea else .20, 0); new = table(so, bo)[bid]; own = l["own"]; L = cell(kind); n = len(own); col = look.leaf(kind, np.stack([l["cl"], np.full(n, .55), l["dep"]], -1)) * P.MOOR[kind]; St = l["P"]; ph = rng.uniform(0, 1, len(St)); full = np.linalg.norm(St[:, -1] - St[:, 0], axis=1)
    if hea: T = nrm(St[:, -1] - St[:, 0]); r = nrm(St[:, -1] * [1, 1, 0] + 1e-6); M = np.cross(T, nrm(r - T * (r * T).sum(1, keepdims=True))); fr = (T[own], M[own], cls); piv = St[own, 0]; ex = np.stack([full[own] * 1.2, np.full(n, .06)], 1); bone = new[own] + 512; size = l["l"] * rng.uniform(1.7, 2.3, n); fx = .3 + .6 * l["sp"]          # + 512: the card is the whole stem
    else: X = nrm(l["d"] - Z * .1); fr = (X, np.cross(X, nrm(np.cross(np.cross(X, l["S"]), X))), cls); piv = l["p"]; ex = np.stack([l["l"] * 1.15, np.full(n, .05)], 1); bone = new[own]; size = l["l"] * 1.25; fx = np.full(n, .5)
    D = nrm(l["d"] - Z * .06); u = np.linspace(0, 1, 3); line = (l["p"] - D * (size * .10)[:, None])[:, None] + D[:, None] * (size[:, None] * u)[..., None] + (nrm(rng.normal(0, 1, D.shape)) * (size * .08)[:, None])[:, None] * (u ** 2)[None, :, None]; pick = lambda: choose(L, col, rng, 1.2) if hea else rng.integers(0, len(L), n)
    for X, mir in ((l["S"], False), (nrm(np.cross(D, l["S"])), True)): sheets(so, L, pick(), line, X, size * (.92 if hea else 1.1), col, fr, piv, bone, ex, np.stack([fx, ph[own], 0 * fx], -1), mirror=np.full(n, mir), lod=FINE if mir and hea else ALL, own_hue=.5 if hea else 0.0)
    if not hea: stems(so, St.astype(float), np.broadcast_to(np.interp(np.linspace(0, 1, 5), [0, .5, 1], [.0065, .0042, .0009]), (len(St), 5)), BARK * 2.2, np.repeat(new[:, None], 2, 1), ph, (0, .4), 5)
    if hea: rods(so, "bark", St, .0016 * np.linspace(1, .4, 5)[None], look.color("twig", np.zeros(3)) * 2, (T, M, cls), St[:, 0], new + 512, np.stack([full * 1.2, np.full(len(St), .06)], 1), np.stack([np.full(len(St), .3), ph, 0 * ph], -1))
    return so, g
def bare(so, d, new, kind=1.0):
    """dead branches: pictures of whole ones along the limb, two of them across each other, the thicker end of the limb round"""
    rng = np.random.default_rng(31); ok = np.where(d["path"][:, 0, 2] < TOP)[0]
    if len(ok) == 0: return
    n = d["n"]; ti = rng.uniform(.72, 1.28, n)[:, None]; dead = look.color("dead", np.zeros(3)) * kind; ph = rng.uniform(0, 1, n); P5 = P.resample(d["path"][ok], 5); L = cell("bare"); Ld = d["L"][ok]; m = len(ok)
    limb(so, P5[:, :3], P.DEAD_R * d["r"][ok][:, None] * np.array([[1, .72, .46]]), dead * ti[ok] * .8, 11, new[ok], ph[ok], key="bark"); X = nrm(np.cross(Z, P5[:, -1] - P5[:, 0])); U = nrm(np.cross(P5[:, -1] - P5[:, 0], X)); T = nrm(P5[:, 4] - P5[:, 0])
    for r, mir in ((.25, False), (1.45, True)):
        a = (r + rng.normal(0, .25, m))[:, None]; sheets(so, L, rng.integers(0, len(L), m), P5, X * np.cos(a) + U * np.sin(a), np.clip(Ld * 1.45, .5, 1.6), dead * ti[ok], (T, np.cross(T, X), 11.0), P5[:, 0], new[ok], np.stack([Ld, np.minimum(Ld * .1, .1)], 1), np.stack([np.full(m, .4), ph[ok], np.full(m, .4)], -1), mirror=np.full(m, mir), own_hue=.6)
def spruce(name):
    young = "YOUNG" in name; g, m = src.make([name])[name]; l = g.loc; so = Pieces(); rng = np.random.default_rng(l["seed"] + 2); Ht = l["H"]; C_, R_ = P.stem_line(g.parts[0], 20); bo = P.Bones(); lo, up, zj = P.trunk_bones(bo, C_, R_, Ht); par, xp = P.on_trunk(l["B"][:, 0, 2], lo, up, zj, Ht); bid = bo.add(l["B"], l["br"], "bough", np.minimum(.32 * l["L"] ** .86, .5), 2, par, xp, P.share(l["L"])); has = hasattr(g, "dead")
    if has: par, xp = P.on_trunk(g.dead["path"][:, 0, 2], lo, up, zj, Ht); did = P.dead_bones(bo, g.dead, par, xp, 2)
    new = table(so, bo); ph = np.random.default_rng(l["seed"]).uniform(0, 1, l["nb"]); E = l["E"]; q = np.where((l["l2"] > (.06 if young else .07)) & (E[:, 0, 2] < TOP))[0]; E = E[q]; own = l["own"][q]; X = E[:, 2] - E[:, 0]; ln = np.linalg.norm(X, axis=1); X = X / ln[:, None]; col = look.leaf("needles_young" if young else "needles", np.stack([np.clip(l["clump"][q], 0, 1), np.full(len(q), .62), l["depth"][q]], -1)); S0 = l["sd"][q]; S0 = nrm(S0 - X * (S0 * X).sum(1, keepdims=True)); S0 = np.where(np.cross(X, S0)[:, 2:3] < 0, -S0, S0); U = np.cross(X, S0); sw = l["s"][q] * .9
    if len(q):
        ride = lambda o: ((X[o], U[o], 1.0), E[o, 0], new[bid][own[o]], np.stack([ln[o] * 1.05, np.full(len(o), .10)], 1), np.stack([sw[o], ph[own[o]], np.full(len(o), .42)], -1)); L = cell("spruce"); mid = 2 * E[:, 1] - .5 * (E[:, 0] + E[:, 2])
        at = lambda o, t: (1 - t) ** 2 * E[o, 0] + 2 * t * (1 - t) * mid[o] + t ** 2 * E[o, 2]
        def twigs(o, i, line, side, size): sheets(so, L, i, line, side, size * .88, col[o] * 1.05 * P.NEEDLES, *ride(o), mirror=rng.uniform(0, 1, len(o)) < .5)
        # the end of every shoot is one picture that follows it: a whole side branch where there is room, else a twig
        o = np.arange(len(E)); i = np.where(ln > .25, rng.integers(0, 4, len(o)), np.where(ln > .16, rng.integers(4, 8, len(o)), np.where(ln > .105, rng.integers(8, 12, len(o)), rng.integers(12, 16, len(o))))); size = np.clip(np.where(ln > .25, ln * .84, ln * 1.12), N.SPRUCE[i] * .62, N.SPRUCE[i] * 1.18) * rng.uniform(.93, 1.07, len(o)); t0 = np.clip(1.06 - size / ln, -.04, 1); line = np.stack([at(o, (t0 + (1.06 - t0) * u)[:, None]) for u in (0, .5, 1.)], 1); roll = rng.normal(0, .30, len(o))[:, None]; twigs(o, i, line, S0 * np.cos(roll) + U * np.sin(roll), size)
        # twigs on the bare part before it, and some that rise over it and hang under it: from the side a shoot is not a line
        n = np.where(ln > .16, np.maximum(1, np.round(ln / .115)), 0).astype(int); o, k = F.spread(n); t = np.clip((k + .10 + .5 * rng.uniform(0, 1, len(o))) / n[o] * .86, 0, 1); inside = t > t0[o] + .05; q_ = ~inside | (rng.uniform(0, 1, len(o)) < .55); o, k, t, inside = o[q_], k[q_], t[q_], inside[q_]; ang = np.where((k + o) % 2, 1., -1.) * rng.uniform(.55, 1.0, len(o)) * np.where(inside, .75, 1.); lift = np.where(inside, np.where(rng.uniform(0, 1, len(o)) < .45, 1., -1.) * rng.uniform(.9, 1.5, len(o)), rng.normal(-.25, .35, len(o)))[:, None]; S1 = S0[o] * np.sign(ang)[:, None] * np.cos(lift) + U[o] * np.sin(lift); a_ = np.abs(ang)[:, None]; D = nrm(X[o] * np.cos(a_) + S1 * np.sin(a_) - Z * .12)
        want = np.clip(ln[o] * (1 - t) * .55 + .05, .075, .23) * rng.uniform(.85, 1.15, len(o)); i = np.where(want < .105, rng.integers(12, 16, len(o)), np.where(want < .165, rng.integers(8, 12, len(o)), rng.integers(4, 8, len(o)))); size = np.clip(want, N.SPRUCE[i] * .62, N.SPRUCE[i] * 1.2); h = size[:, None]; b0 = at(o, t[:, None]); line = np.stack([b0, b0 + D * h * .5 - Z * h * .02, b0 + D * h - Z * h * .10], 1); twigs(o, i, line, -nrm(np.cross(np.cross(X[o], S1), D)), size)
        k = np.where(ln > .12)[0]; rods(so, "bark", E[k], (.0007 + .0022 * ln[k])[:, None] * np.array([[1, .7, .3]]), look.color("spruce_bark", np.zeros(3)) * 3.2, *ride(k))
    if young:
        hs = np.linspace(-.05, Ht, 21); P_ = np.stack([np.interp(hs, C_[:, 2], C_[:, k]) for k in range(3)], 1); P_[:, 2] = hs; mid = (hs[::2][:-1] + hs[2::2]) / 2; stems(so, P_[None], np.interp(hs, C_[:, 2], R_)[None], BARK * [2.1, 2.1, 1.9], np.where(mid > zj, new[up], new[lo])[None], np.zeros(1), (0, 0), 21); b = np.where(l["L"] > .12)[0]; stems(so, l["B"][b].astype(float), l["br"][b][:, None] * np.interp(np.linspace(0, 1, 7), [0, .33, .66, 1], [1, .72, .42, .14])[None], BARK * 1.5, np.repeat(new[bid][b][:, None], 3, 1), ph[b], (0, .35), 7)
    if has: bare(so, g.dead, new[did])
    return so, g
def brush(name):
    g, m = src.make([name])[name]; so = Pieces(); d = g.dead; d["path"] = d["path"].copy(); d["path"][..., 2] = np.maximum(d["path"][..., 2], .012); bo = P.Bones(); bid = P.dead_bones(bo, d); bare(so, d, table(so, bo)[bid], .85); return so, g
def deadpole(name):
    g, m = src.make([name])[name]; so = Pieces(); C_, R = P.stem_line(g.parts[0], 10); H = C_[-1, 2]; bo = P.Bones(); lo, up, zj = P.trunk_bones(bo, C_, R, H); par, xp = P.on_trunk(g.dead["path"][:, 0, 2], lo, up, zj, H); did = P.dead_bones(bo, g.dead, par, xp, 2); bare(so, g.dead, table(so, bo)[did]); return so, g
KIND = (("GRASS", grass), ("BRACKEN", bracken), ("HEATHER", spiny), ("GORSE", spiny), ("BUSH", broad), ("BIRCH", broad), ("ROWAN", broad), ("SPRUCE", spruce), ("BRUSH", brush), ("DEADPOLE", deadpole))
def write_pieces():
    """assets/flora/near.bin: blocks (8 floats: middle, radius, 0 leaf 1 strip, lod, how far from the middle its twigs sit at most, 0), then the pieces (32 words each) as a picture 4096 texels of 4 x 16 bit wide; near.json: first block and number of blocks of each species"""
    import zstandard
    sys.modules["__main__"].Half = B.Half                                       # the stored light was written by build.py as the main program
    A = os.path.join(src.REPO, "assets", "flora"); idx = json.load(open(os.path.join(A, "bones.json"))); T = np.fromfile(os.path.join(A, "bones.bin"), "<f4").reshape(-1, 16); H, W, J, first = [], [], {}, 0
    for nm in B.PLANTS:
        so, g = [f for k, f in KIND if nm.startswith(k)][0](nm); fine, coarse = B.cached_light(nm, g)
        if so.bones is not None: assert np.allclose(so.bones, T[idx[nm]["first"]:][:idx[nm]["count"]], atol=1e-3), "rods of " + nm                     # the near version hangs on the same rods as the cards
        h, w = so.write(nm, fine, coarse); H.append(h); W.append(w); J[nm] = [first, len(h)]; first += len(h); n = np.bincount(h[:, 5].astype(int), minlength=3) * 96; print("%-22s blocks %5d  corners at any distance %6d, close by %6d, further away %6d   radius of a block %.2f" % (nm, len(h), *n, np.median(h[:, 3])), flush=True)
    H, W = np.concatenate(H).astype("<f4"), np.concatenate(W); rows = -(-len(W) // 256); W = np.concatenate([W, np.zeros((rows * 256 - len(W), 32), np.uint32)]).astype("<u4"); raw = H.tobytes() + W.tobytes(); z = zstandard.ZstdCompressor(level=15).compress(raw); open(os.path.join(A, "near.bin"), "wb").write(z); json.dump(dict(blocks=len(H), rows=rows, bytes=len(raw), plants=J), open(os.path.join(A, "near.json"), "w", newline="\n")); print("near: %d blocks, %d pieces, %.0f MB on the card, %.0f MB in the file" % (len(H), len(H) * 16, len(raw) / 2 ** 20, len(z) / 2 ** 20))
def main(): a = sys.argv[1:] or ["pages", "plants"]; cell("dry"); [f() for k, f in (("pages", write_pages), ("plants", write_pieces)) if k in a]
if __name__ == "__main__": main()
