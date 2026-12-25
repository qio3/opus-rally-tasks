"""python tools/car/driver/build.py [seat] [light] [data]     low_raw.npz -> assets/car/driver.bin, driver.json (game/car/visual/driver_body.gd)
seat: in the seat the cloth lies under belts, HANS and against the seat: a way for every point, in his standing rest (build/driver/seated.npz)
light: what was baked for the suit of the film goes over to the new one: for every point the light round it as a value and a slope over the direction, read at its own normal (build/driver/light.npz)"""
import os, sys, json
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from body import REPO, OUT, nrm; import seat, old
A = os.path.join(REPO, "assets", "car"); PARTS = os.path.join(REPO, "build", "car", "mesh")
BONES = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"] + [S + k for S in ("Left", "Right") for k in ("Shoulder", "UpperArm", "UpperArmTwist", "LowerArm", "LowerArmTwist", "Hand", "UpperLeg", "UpperLegTwist", "LowerLeg", "Foot")]
z = np.load(OUT + "/low_raw.npz"); V, T, UV = z["V"].astype(float), z["tri"], z["uv"]; s = seat.Man(); w = z["w"].astype(float); w[w < .015] = 0; o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q /= q.sum(1, keepdims=True); W8 = np.round(q * 255).astype(int); W8[:, 0] += 255 - W8.sum(1); q = W8 / 255.; new = np.array([BONES.index(n) if n in BONES else 0 for n in s.names]); share = lambda *k: sum(np.where(np.isin(o[:, i], [s.ix[n] for n in s.names if any(x in n for x in k)]), q[:, i], 0) for i in range(4))
def normals(V, T): n = np.zeros_like(V); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def graph(T, n): e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; a = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); a.data[:] = 1; return sp.diags(1 / np.asarray(a.sum(1)).ravel()) @ a
def samples(names, step=.0025):
    r = np.random.default_rng(1); P = []
    for n in names:
        d = np.load(os.path.join(PARTS, n + ".npz"), allow_pickle=True); v, t = d["V"].astype(float), d["T"]; a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; k = r.choice(len(t), int(ar.sum() / step ** 2), p=ar / ar.sum()); x, y = r.random((2, len(k))); m = x + y > 1; x[m], y[m] = 1 - x[m], 1 - y[m]; P.append(a[k] + x[:, None] * (b - a)[k] + y[:, None] * (c - a)[k])
    return np.vstack(P)
def do_seat():
    O = old.Old(); P0, N0 = O.pose(0, 0); C = samples(["BELTS", "BELT_HARDWARE", "BELT_TONGUES", "HANS_YOKE", "HANS_COLLAR", "SEAT_BOLSTER", "SEAT_LINER", "SEAT_SHELL", "SEAT_PIPING"]); belts = len(samples(["BELTS", "BELT_HARDWARE", "BELT_TONGUES", "HANS_YOKE"])); tr = cKDTree(C); M = s.mats(s.pose(0, 0)); P = seat.skin(V, o, q, M); N = normals(P, T); Mr = np.einsum("nk,nkij->nij", q, M[o][..., :3])
    room = np.full(len(P0), .5); lay = np.full(len(P0), .5)                  # over every point of the film's suit: the first thing that lies on it, and whether it is a belt
    for i, k in enumerate(tr.query_ball_point(P0 + N0 * .012, .024, workers=-1)):
        if k: k = np.array(k); d = C[k] - P0[i]; h = d @ N0[i]; m = (np.linalg.norm(d - np.outer(h, N0[i]), axis=1) < .006) & (h > -.004); room[i] = h[m].min(initial=.5); lay[i] = h[m & (k < belts)].min(initial=.5)
    t0 = cKDTree(P0); D = np.zeros_like(P); G = graph(T, len(P)); body = 1 - np.clip(share("LowerArm", "Hand", "UpperArmTwist") * 1.3 + share("LowerLeg", "Foot"), 0, 1); lab_ = new[o[:, 0]]
    for turn in range(40):
        X = P + D; d, k = t0.query(X, 5); g = 1 / (d + .003); g /= g.sum(1, keepdims=True); hgt = (g * np.einsum("nkj,nkj->nk", X[:, None] - P0[k], N0[k])).sum(1); nn = (g[..., None] * N0[k]).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); r = (g * np.minimum(room[k], .5)).min(1) if False else room[k].min(1); l = np.where(lay[k] < .02, lay[k], .5).min(1); near = d[:, 0] < .06
        push = np.minimum(r - .0022 - hgt, 0) * near; pull = np.where((l < .015) & (hgt < l - .006) & (hgt > -.05), l - .004 - hgt, 0) * near; need = (push + pull) * body; D += nn * need[:, None] * .7; l_ = np.linalg.norm(D, axis=1, keepdims=True); D *= np.minimum(1, .030 / np.maximum(l_, 1e-6))
        for _ in range(3 if turn < 32 else 1): D = .5 * D + .5 * (G @ D)
        if turn % 8 == 7 or turn == 39: print("turn %d: through something %.0f points, deepest %.1f mm; more than 8 mm under a belt %.0f" % (turn, (push * body < -.001).sum(), (push * body).min() * 1000, (pull * body > .008).sum()), "moved %.1f mm at most, mean %.1f" % (np.linalg.norm(D, axis=1).max() * 1000, np.linalg.norm(D, axis=1).mean() * 1000), flush=True)
    R = np.linalg.solve(Mr, D[:, :, None])[:, :, 0]; np.savez(OUT + "/seated.npz", D=R.astype(np.float32), P=(P + D).astype(np.float32)); np.savez(OUT + "/p0.npz", V=P + D, tri=T); i = push * body < -.004; print("left through:", {n: int(i[lab_ == k].sum()) for k, n in enumerate(BONES) if i[lab_ == k].any()}, "around", (P + D)[i].mean(0).round(2), (P + D)[i].std(0).round(2))
def rgb9(u): e = (u >> 27).astype(int); m = np.stack([u & 511, (u >> 9) & 511, (u >> 18) & 511], -1).astype(np.float32); return m * (2.0 ** (e - 24))[..., None].astype(np.float32)
def to9(c): c = np.clip(c, 0, 65408); m = c.max(-1); e = np.clip(np.floor(np.log2(np.maximum(m, 1e-9))) + 1, -15, 16); k = 2.0 ** (e - 9); e = np.where(np.floor(m / k + .5) >= 512, e + 1, e); k = 2.0 ** (e - 9); v = np.clip(np.floor(c / k[..., None] + .5), 0, 511).astype(np.uint32); return v[..., 0] | v[..., 1] << 9 | v[..., 2] << 18 | (e + 15).astype(np.uint32) << 27
def do_light():
    O = old.Old(); P0, N0 = O.pose(0, 0); L = json.load(open(old.fl("light.json"))); m, wd, n = L["move"], L["w"], L["move"]["rows"]; raw = np.fromfile(old.fl("light_move.bin"), np.uint32).reshape(-1, wd); c = O.c; f = c - [0, O.j["suit_row"]]; dn = np.fromfile(old.fl("sleeve.bin"), np.uint8).reshape(-1, wd, 4)[f[:, 1], f[:, 0]].astype(int); al = dn[:, 3:4] / 255.; g = np.stack([dn[:, 0] + dn[:, 1] * 256, dn[:, 2]], 1); order, R, info = [], [], {}
    for k in ("diff", "film", "eye"): cnt = len(m[k]["angles"]); info[k] = dict(row=len(order) * 2, angles=m[k]["angles"], lever=0); order += [m[k]["row"] + i * 2 * n for i in range(cnt)] + [m[k]["lever"]]; info[k]["lever"] = (len(order) - 1) * 2
    for r in order:
        for b in (0, n): a = rgb9(raw[r + b + c[:, 1], c[:, 0]]); d = rgb9(raw[r + b + np.where(al[:, 0] > 0, g[:, 1], 0), np.where(al[:, 0] > 0, g[:, 0], 0)]); R.append(a * (1 - al) + d * al)
    R = np.stack(R, 1).astype(np.float32); K = R.shape[1]; P = np.load(OUT + "/seated.npz")["P"].astype(float); N = normals(P, T); G = graph(T, len(P)); Ns = N.copy()
    d, k = cKDTree(P0).query(P, 48); print("old points: %d, tables %d, nearest one %.1f mm (99 %%: %.1f)" % (len(P0), K, np.median(d[:, 0]) * 1000, np.percentile(d[:, 0], 99) * 1000)); sig = np.maximum(d[:, 12:13], .012); wt = np.exp(-(d / sig) ** 2 / 2) * np.clip(np.einsum("nj,nkj->nk", N, N0[k]) + .45, .03, 1); wt /= wt.sum(1, keepdims=True); F = np.concatenate([np.ones(k.shape + (1,)), N0[k]], 2); H = np.einsum("nk,nki,nkj->nij", wt, F, F) + np.diag([1e-6, .05, .05, .05]); out = np.zeros((len(P), K, 3), np.float32); slope = np.zeros((len(P), 3)); f1 = np.c_[np.ones(len(P)), N]; mean = np.zeros(len(P))
    for t in range(K):
        y = R[k, t]; b = np.einsum("nk,nki,nkc->nic", wt, F, y); x = np.linalg.solve(H, b); v = np.einsum("ni,nic->nc", f1, x); lo, hi = np.percentile(y, 6, axis=1), np.percentile(y, 97, axis=1); out[:, t] = np.clip(v, lo, hi)
        if t < info["diff"]["lever"]: slope += x[:, 1:].sum(2); mean += np.einsum("ni,nic->n", f1, x)
    for _ in range(2): out = .6 * out + .4 * np.stack([G @ out[:, :, i] for i in range(3)], 2)
    sl = slope / np.maximum(mean, 1e-6)[:, None]; l = np.linalg.norm(sl, axis=1, keepdims=True); sl *= np.minimum(1, 1.2 / np.maximum(l, 1e-6)); W = 1024; rows = -(-len(P) // W); tab = np.zeros((K * rows, W), np.uint32); i = np.arange(len(P))
    for t in range(K): tab[t * rows + i // W, i % W] = to9(out[:, t])
    print("slope of the light against its value, median %.2f" % np.median(l)); np.savez(OUT + "/light.npz", tab=tab, slope=sl, info=json.dumps(dict(w=W, h=len(tab), rows=rows, **{k: dict(row=v["row"] * rows, angles=v["angles"], lever=v["lever"] * rows) for k, v in info.items()})))
CHEST = (-.63, .52, .52, .50, 64)                                         # x, z of the corner, width, height, points
def chest():
    """how far forward the front of the chest with belts, buckle and HANS stands, as a map over x and z: y, slope to x and z. A sleeve that would go into it lies against it (suit.gdshader)"""
    from scipy.ndimage import maximum_filter, gaussian_filter
    P = np.load(OUT + "/seated.npz")["P"]; t = T[(share("Hips", "Spine", "Chest", "Neck", "Shoulder")[T] > .75).all(1)]; a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]; r = np.random.default_rng(0); k = np.repeat(np.arange(len(t)), 40); x, y = r.random((2, len(k))); m = x + y > 1; x[m], y[m] = 1 - x[m], 1 - y[m]; Q = np.vstack([a[k] + x[:, None] * (b - a)[k] + y[:, None] * (c - a)[k], samples(["BELTS", "BELT_HARDWARE", "BELT_TONGUES", "HANS_YOKE", "HANS_PIPING"], .0015)]); n = CHEST[4]; i = ((Q[:, 0] - CHEST[0]) / CHEST[2] * n).astype(int); j = ((Q[:, 2] - CHEST[1]) / CHEST[3] * n).astype(int); ok = (i >= 0) & (i < n) & (j >= 0) & (j < n) & (Q[:, 1] > .05); Y = np.full((n, n), -1.); np.maximum.at(Y, (j[ok], i[ok]), Q[ok, 1]); F = maximum_filter(Y, 3); on = F > 0; v = np.where(on, F, 0.); Z = gaussian_filter(v, 1.0) / np.maximum(gaussian_filter(on.astype(float), 1.0), 1e-6); Z = np.where(on, np.maximum(Z, F - .004), -1); W = np.where(on, Z, np.nan); gx = np.nan_to_num(np.gradient(W, CHEST[2] / n, axis=1), nan=0.); gz = np.nan_to_num(np.gradient(W, CHEST[3] / n, axis=0), nan=0.); return np.stack([Z, np.clip(gx, -4, 4), np.clip(gz, -4, 4), on], 2).astype(np.float32)
WING = (-.06, .50, .50, .60, 64)                                          # y, z of the corner, width, height, points
def wing():
    """how far to the side the inner face of the seat's wings stands from the middle of the seat, over y and z"""
    from scipy.ndimage import minimum_filter, gaussian_filter
    Q = samples(["SEAT_BOLSTER", "SEAT_LINER", "SEAT_SHELL", "SEAT_PIPING"], .0015); d = np.abs(Q[:, 0] - seat.CX); n = WING[4]; i = ((Q[:, 1] - WING[0]) / WING[2] * n).astype(int); j = ((Q[:, 2] - WING[1]) / WING[3] * n).astype(int); ok = (i >= 0) & (i < n) & (j >= 0) & (j < n) & (d > .13); X = np.full((n, n), 9.); np.minimum.at(X, (j[ok], i[ok]), d[ok]); X = minimum_filter(X, 3); on = X < 1; Z = gaussian_filter(np.where(on, X, 0), .8) / np.maximum(gaussian_filter(on.astype(float), .8), 1e-6); return np.where(on, np.minimum(Z, X + .002), 9.).astype(np.float32)
def do_data():
    lp = np.load(OUT + "/loops.npz"); ln, lt, ls = lp["normal"].reshape(-1, 3), lp["tangent"].reshape(-1, 3), lp["sign"].ravel(); vi = T.reshape(-1); uv = UV.reshape(-1, 2); key = np.c_[vi, np.round(uv * 2 ** 18).astype(np.int64)]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); n = len(first); v = vi[first]; tri = inv.reshape(-1, 3); sys.path.insert(0, os.path.join(REPO, "tools")); import meshorder; tri = np.asarray(meshorder.order(tri[:, ::-1])).reshape(-1, 3).astype(np.int64)[:, ::-1]; seen = np.unique(tri[:, ::-1].reshape(-1), return_index=True)[1]; rank = np.argsort(np.argsort(seen)); tri = rank[tri]; perm = np.argsort(rank); first = first[perm]; v = v[perm]; D = np.load(OUT + "/seated.npz")["D"]; li = np.load(OUT + "/light.npz"); sl = li["slope"]; info = json.loads(str(li["info"]))
    print("points on the card", n, "triangles", len(tri)); o_ = [("pos", V[v].astype(np.float32)), ("nor", ln[first].astype(np.float32)), ("tan", np.c_[lt[first], ls[first]].astype(np.float32)), ("uv", np.c_[uv[first][:, 0], 1 - uv[first][:, 1]].astype(np.float32)), ("point", v.astype(np.float32)), ("bones", new[o[v]].astype(np.uint8)), ("weights", W8[v].astype(np.uint8)), ("seated", D[v].astype(np.float32)), ("slope", np.c_[np.clip(sl[v] / 1.2 * .5 + .5, 0, 1) * 255 + .5, np.full(n, 255)].astype(np.uint8)), ("idx", tri[:, ::-1].astype(np.int32)), ("light", li["tab"]), ("chest", chest()), ("wing", wing())]
    raw, at = b"", {}
    for k, x in o_: at[k] = [len(raw), x.nbytes]; raw += x.tobytes()
    open(A + "/driver.bin", "wb").write(raw); ix = s.ix; f = lambda a: np.round(np.asarray(a, float), 6).ravel().tolist(); par = {}
    for b in BONES:
        p = s.parent[ix[b]]; par[b] = s.names[p] if p >= 0 else None
    tip = lambda b: s.H[ix[{"Head": "Head"}.get(b, b)]]
    json.dump(dict(note="tools/car/driver/build.py: axes of the film, metres; bones: name, parent, joint at rest", points=n, at=at, bones=BONES, parent=[BONES.index(par[b]) if par[b] else -1 for b in BONES], joint=[f(s.H[ix[b]]) for b in BONES], trunk={k: f(m) for k, m in s.trunk.items()}, hand={S: f(s.H0[S]) for S in ("Left", "Right")}, knee={S: f(s.KNEE[S]) for S in ("Left", "Right")}, ankle={S: f(s.ANK[S]) for S in ("Left", "Right")}, pitch=[s.PITCH["Left"], s.PITCH["Right"]], upper=seat.UPPER, chest=CHEST, wing=WING, light=info, skeleton=[[n, s.names[s.parent[i]] if s.parent[i] >= 0 else "", f(s.H[i])] for i, n in enumerate(s.names)]), open(A + "/driver.json", "w")); print("driver.bin %.1f MB" % (len(raw) / 1e6))
if __name__ == "__main__":
    a = sys.argv[1:] or ["seat", "light", "data"]
    if "seat" in a: do_seat()
    if "light" in a: do_light()
    if "data" in a: do_data()
