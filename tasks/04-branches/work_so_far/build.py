"""python tools/flora/build.py [pages] [meshes] [names=SPRUCE_EDGE_A,...]      pictures of twigs + game meshes -> build/flora/*.bin, then tools/flora/pack.gd turns them into assets/flora/*.res"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, src, look, cards, plants as P, vis, cv2
from cards import Arch, S
OUT = os.path.join(src.REPO, "build", "flora"); TEX = os.path.join(src.FILM, "assets", "flora")
tosrgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055); tolin = lambda x: np.where(x < .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def load(n): return cv2.imread(os.path.join(TEX, n), cv2.IMREAD_COLOR)[..., ::-1].astype(np.float64) / 255
def normal_of(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.stack([-gx, -gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def bark_pages():
    """photographs of 70 cm of a spruce trunk and 64 cm of a birch (assets_src/flora/bark_*.webp), each on a page of its own; colour brought to the mean P.BARKS"""
    o = []
    for n, k in (("bark_spruce", 9.0), ("bark_birch", 5.0)):
        a = cv2.resize(cv2.imread(os.path.join(src.REPO, "assets_src", "flora", n + ".webp")), (S, S), interpolation=cv2.INTER_CUBIC)[..., ::-1].astype(np.float32) / 255; d = tolin(a).astype(np.float32); g = a.mean(-1); wrap = lambda q, s: cv2.GaussianBlur(np.tile(q, (3, 3))[S // 2:-S // 2, S // 2:-S // 2], (0, 0), s)[S // 2:-S // 2, S // 2:-S // 2]; hgt = wrap(g, 1.2) - wrap(g, 24); d = d * (P.BARKS[n[5:]] / d.mean((0, 1))); oc = np.clip(.65 + 1.5 * hgt, .16, 1.); o.append((np.clip(d, 0, 1), normal_of(hgt, k), oc * (.65 / oc.mean())))
    return o
def mips(rect, c, a, m, o, fourth=None):
    """own mip chain: colour in linear light weighted by coverage; alpha stays close to the true coverage (the shader dithers it over the frames), only slightly lifted where thin things would fade
    rect: places of the pictures on the page; fourth: what the last channel holds instead of the normal's z"""
    q8 = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8); A, B = [], []; base = [float((a[y:y + h, x:x + w] > .5).mean()) for x, y, w, h in rect]; w8 = np.maximum(a, 1e-3)[..., None]; X = np.dstack([c, m, o[..., None]] + ([] if fourth is None else [fourth[..., None]])) * w8; W = w8[..., 0]; al = a.copy(); n = S; lv = 0
    while True:
        Y = X / W[..., None]; aa = al.copy()
        if lv:
            for (x, y, w, h), t in zip(rect, base):
                k = 2 ** lv; sl = (slice(max(0, (y - 4) // k), -(-(y + h + 4) // k)), slice(max(0, (x - 4) // k), -(-(x + w + 4) // k))); r = al[sl]
                if min(w, h) / k < 2 or t <= 0: continue
                v = np.sort(r.ravel())[::-1]; z = v[min(len(v) - 1, int(round(t * (w * h / k / k))))]; aa[sl] = np.clip(r * np.clip(.5 / max(z, 1e-3), 1, 1.25), 0, 1)
        nn = Y[..., 3:6]; A.append(np.dstack([q8(tosrgb(Y[..., :3])), q8(aa)]).tobytes()); B.append(np.dstack([q8(nn[..., 0] * .5 + .5), q8(nn[..., 1] * .5 + .5), q8(Y[..., 6]), q8(nn[..., 2] * .5 + .5 if fourth is None else Y[..., 7])]).tobytes())
        if n == 1: break
        n //= 2; lv += 1; X = X.reshape(n, 2, n, 2, -1).mean((1, 3)); W = W.reshape(n, 2, n, 2).mean((1, 3)); al = al.reshape(n, 2, n, 2).mean((1, 3))
    return b"".join(A), b"".join(B)
def make_pages():
    P.spruce_pictures(); P.dead_pictures(); n = 0
    for f in (getattr(P, "leaf_pictures", None), getattr(P, "low_pictures", None), getattr(P, "grass_pictures", None)):
        if f: f()
    for g in dict.fromkeys(a.group for a in Arch.ALL): n += cards.pack(g, n)
    P.BARK.update(spruce=(n, 2), birch=(n + 1, 2)); return n
def write_pages(n):
    t = time.time(); rgb, al, no, oc = cards.pages(n); import raster; meta = []
    for i in range(n):
        c, m = raster.dilate(rgb[i], al[i], no[i]); o = raster.dilate(np.repeat(oc[i][..., None], 3, 2), al[i])[0][..., 0]; save(i, c, al[i], m, o)
    for i, (c, m, o) in enumerate(bark_pages()): save(n + i, c, np.ones((S, S)), m, o)
    print("pages", n + 2, "%.0f s" % (time.time() - t)); json.dump(dict(pages=n + 2, size=S), open(os.path.join(OUT, "pages.json"), "w"))
def save(i, c, a, m, o, stem="page"):
    import hashlib
    h = hashlib.md5(b"".join(np.ascontiguousarray(x, np.float32).tobytes() for x in (c, a, m, o))).hexdigest(); hf = os.path.join(OUT, stem + "%02d.md5" % i)
    if os.path.exists(hf) and open(hf).read() == h: return
    open(hf, "w").write(h); A, B = mips([(q.px, q.py, q.w, q.h) for q in Arch.ALL if getattr(q, "layer", -1) == i], c, a, m, o); open(os.path.join(OUT, stem + "%02d_a.raw" % i), "wb").write(A); open(os.path.join(OUT, stem + "%02d_b.raw" % i), "wb").write(B)
    k = np.frombuffer(A, np.uint8, S * S * 4).reshape(S, S, 4).astype(float); w = k[..., 3:] / 255; cv2.imwrite(os.path.join(OUT, stem + "%02d.jpg" % i), np.clip(k[..., 2::-1] * w * 2.2 + 90 * (1 - w), 0, 255).astype(np.uint8), [1, 88])
class Half:
    """open ground under a uniform sky"""
    def at(s, P): return np.broadcast_to(np.array([.5, 0, 0, .75]), (len(P), 4))
def light(name, g):
    """fine and coarse sky visibility of the high-poly plant. Grass stands in a lawn of itself on black ground"""
    C, A = [], []
    for p in g.parts: c, a = vis.area(p[1], p[2]); C.append(c); A.append(a * (.5 if p[0] == "tubes" else 1))
    C, A = np.concatenate(C).astype(float), np.concatenate(A); big = np.ptp(C[:, 2])
    if name.startswith("GRASS"):
        rng = np.random.default_rng(1); k = rng.choice(len(A), min(len(A), 5000), replace=False); C, A = C[k], A[k] * A.sum() / A[k].sum(); P_, W = [C], [A]
        for i in range(-3, 4):
            for j in range(-3, 4):
                if i or j: P_.append(C * [1, 1, .8] + [i * .52 + rng.uniform(-.1, .1), j * .52 + rng.uniform(-.1, .1), 0]); W.append(A)
        f = vis.Vis(np.concatenate(P_), np.concatenate(W), .07, ground=True); return f, Half()
    return vis.Vis(C, A, .25 if big > 4 else .16 if big > 1.5 else .09), vis.Vis(C, A, .3, blur=.7)
FAMILY = (("SPRUCE_TALL", 0), ("SPRUCE_EDGE", 0), ("DEADPOLE", 0), ("BIRCH", 1), ("ROWAN", 1), ("BUSH", 2), ("GORSE", 2), ("SPRUCE_YOUNG", 2), ("BRACKEN", 3), ("HEATHER", 3), ("BRUSH", 3), ("GRASS", 4))
TONE = {0: (1.42, .75), 1: (.64, 1.25), 2: (.57, .95), 3: (.71, .8), 4: (.90, .6), 5: (1.4, .6), 6: (1.12, .7), 7: (1.12, .7), 8: (1.22, .7), 9: (.79, .36), 10: (1.01, .36), 11: (.86, .9), 12: (.75, .9), 13: (.54, .95), 14: (.54, .9)}      # per class: gain and exponent of the light inside the plant, fitted with tools/flora/calib.py
def cached_light(name, g):
    import pickle, hashlib, inspect
    k = hashlib.md5((inspect.getsource(light) + inspect.getsource(vis)).encode()).hexdigest()[:8]; f = os.path.join(OUT, "cache", "vis_%s_%s.pkl" % (name, k))
    if not os.path.exists(f): pickle.dump(light(name, g), open(f, "wb"))
    return pickle.load(open(f, "rb"))
def shade(name, sv, cls, fine, coarse, near=False):
    """light of the sky at the points sv inside the plant against the open: share and direction (Godot axes)"""
    f, c = fine.at(sv), coarse.at(sv); ratio = np.clip(f[:, 0] / np.maximum(c[:, 0], .02), .04, 2); d1 = (f[:, 1:] - c[:, 1:] * ratio[:, None]) * (.45 if name.startswith("GRASS") else .7); tone = np.array([TONE.get(int(k), (1, 1)) for k in range(15)])[np.asarray(cls).astype(int)]; ratio = np.clip(tone[:, 0] * ratio ** tone[:, 1] * (1.28 if name.startswith(("BIRCH", "ROWAN")) else 1.0), 0, 2); k = next(v for n, v in NEAR_TONE if name.startswith(n)) if near else 1.0; return ratio * k, gd(d1 * k)
gd = lambda a: np.c_[a[:, 0], a[:, 2], -a[:, 1]].astype("<f4")
def write_mesh(name, o, fine, coarse):
    rid = [f for k, f in FAMILY if name.startswith(k)][0] * 3 + int(name[-1]); ratio, d1 = shade(name, o["sv"], o["misc"][:, 3], fine, coarse); q = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
    n = len(o["v"]); a = [gd(o["v"]), gd(o["n"]), np.c_[gd(o["t"]), o["t"][:, 3]].astype("<f4"), o["uv"].astype("<f4"), np.c_[o["lay"], 0 * o["lay"] + rid].astype("<f4"), q(np.c_[o["tint"] / 3, np.ones(n)]), q(np.c_[ratio / 2, d1 * .5 + .5]), np.c_[q(o["misc"][:, :3]), (o["misc"][:, 3] * 16 + 8).astype(np.uint8)], np.c_[o["off"], gd(o["piv"])].astype("<f4"), np.c_[o["bone"] % 256, o["bone"] // 256, np.clip(np.c_[o["ext"][:, 0] / 2.55, o["ext"][:, 1] / 1.275] * 255 + .5, 0, 255)].astype(np.uint8), o["f"].astype("<i4")]
    with open(os.path.join(OUT, name + ".mesh"), "wb") as h: np.array([n, len(o["f"])], "<i4").tofile(h); [h.write(x.tobytes()) for x in a]
    v = a[0]; print("%-22s %6d tris %6d verts  box %s  light ratio %s" % (name, len(o["f"]), n, np.round(v.max(0) - v.min(0), 1), np.percentile(ratio, [5, 50, 95]).round(2)), flush=True)
def write_bones(T):
    """assets/flora/bones.bin: the rods of all species one after the other (bones.py), bones.json: where each species starts"""
    A = os.path.join(src.REPO, "assets", "flora"); names = sorted(T); n = [len(T[k]) for k in names]; assert max(n) < cards.NONE; np.concatenate([T[k] for k in names]).astype("<f4").tofile(os.path.join(A, "bones.bin"))
    json.dump({k: dict(first=int(sum(n[:i])), count=n[i], stems=int((T[k][:, 14] == 0).sum()) if n[i] else 0) for i, k in enumerate(names)}, open(os.path.join(A, "bones.json"), "w", newline="\n")); print("bones", sum(n), "most", max(n))
NEAR_TONE = (("HEATHER", .92), ("GORSE", .79), ("BRACKEN_GREEN", .86), ("BRACKEN_BROWN", .66), ("BRACKEN", .67), ("BUSH_WILLOW", .73), ("BUSH_ALDER", .74), ("BUSH_YELLOW", .88), ("BUSH_BIRCH", .87), ("BIRCH", .77), ("ROWAN_ORANGE", .81), ("ROWAN", .94), ("SPRUCE_YOUNG", .67), ("SPRUCE_EDGE", 1.02), ("GRASS", .95), ("", 1.0))      # single leaves against the cards of level 0, fitted with tools/flora/near_look.py cal
PLANTS = {}
for n in ("SPRUCE_TALL_A", "SPRUCE_TALL_B", "SPRUCE_TALL_C", "SPRUCE_EDGE_A", "SPRUCE_EDGE_B", "SPRUCE_EDGE_C"): PLANTS[n] = P.spruce
for n in ("SPRUCE_YOUNG_A", "SPRUCE_YOUNG_B", "SPRUCE_YOUNG_C"): PLANTS[n] = lambda n, l: P.spruce(n, l, True)
for n in P.BROAD: PLANTS[n] = P.broad
for n in ("GORSE_A", "GORSE_B", "GORSE_C", "HEATHER_A"): PLANTS[n] = P.spiny
for n in ("BRACKEN_BROWN_A", "BRACKEN_BROWN_B", "BRACKEN_ORANGE_A", "BRACKEN_ORANGE_B", "BRACKEN_GREEN_A"): PLANTS[n] = P.bracken
for n in ("BRUSHWOOD_A", "BRUSHWOOD_B"): PLANTS[n] = P.brush
for n in ("DEADPOLE_A", "DEADPOLE_B"): PLANTS[n] = P.deadpole
for n in P.GRASS: PLANTS[n] = P.grass
def main():
    a = sys.argv[1:]; os.makedirs(OUT, exist_ok=True); names = [x[6:].split(",") for x in a if x.startswith("names=")]; names = [k for k in PLANTS if any(k.startswith(x) for x in names[0])] if names else list(PLANTS); todo = [x for x in a if "=" not in x] or ["pages", "meshes"]; n = make_pages()
    if "pages" in todo: write_pages(n)
    if "meshes" in todo:
        bf = os.path.join(OUT, "bones.npz"); T = dict(np.load(bf)) if os.path.exists(bf) else {}
        for nm in names:
            fine = None
            for lod in (0, 1, 2) if nm.startswith("GRASS") else (0, 1):
                o, g = PLANTS[nm](nm, lod)
                if fine is None: fine, coarse = cached_light(nm, g)
                write_mesh("%s_%d" % (nm, lod), o, fine, coarse); b = np.zeros((0, 16)) if o["bones"] is None else o["bones"]; assert lod == 0 or np.array_equal(b, T[nm]), nm; T[nm] = b; assert (o["bone"] % 512 < max(len(b), 1)).all() or nm.startswith("GRASS"), nm
        np.savez(bf, **T); write_bones(T)
if __name__ == "__main__": main()
