"""python tools/car/driver/fit.py     build/driver/raw.npz + body.npz -> build/driver/high.npz: the overall on the bones of the body: every limb of cloth centred on its bone, as thick as cloth of three layers is on such a man (WANT), weights from the skin under it"""
import os, sys
import numpy as np, scipy.sparse as sp, trimesh
from scipy.spatial import cKDTree, ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from body import nrm, OUT
SCALE, FOOT = 1.507, .111                                                 # from the pictures: 1.95 m to the frame
# tape round the cloth, mm, at shares of the bone. Skin of the 92 men (docs/driver.md): upper arm 338 .. 344 tensed, forearm 302, wrist 175, thigh 600, knee 396, calf 380. Cloth: 31 for five millimetres all round, the rest is air
WANT = {"UpperArm": [(.35, 398), (.5, 392), (.65, 384), (.8, 376), (1., 372)], "LowerArm": [(.15, 358), (.3, 342), (.45, 320), (.6, 296), (.75, 262), (.9, 212), (1., 186)], "UpperLeg": [(.3, 640), (.5, 580), (.7, 512), (1., 462)], "LowerLeg": [(.2, 446), (.35, 440), (.55, 398), (.75, 330), (.95, 262)]}
def graph(tri, n): e = np.r_[tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]; A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
def section(m, o, x, rad):
    """the loop of the plane through o across x that goes round o: its middle against o and the tape round it"""
    s = m.section(plane_origin=o, plane_normal=x)
    if s is None: return None
    x = nrm(x); u = nrm(np.cross(x, [0, 1, 0])); v = np.cross(x, u); best = None
    for d in s.discrete:
        q = np.c_[(d - o) @ u, (d - o) @ v]
        if np.linalg.norm(q, axis=1).max() > rad or len(q) < 8: continue
        h = q[ConvexHull(q).vertices]; g = np.linalg.norm(np.diff(np.r_[h, h[:1]], axis=0), axis=1).sum()
        if best is None or g > best[1]: c = (h.min(0) + h.max(0)) / 2; best = (u * c[0] + v * c[1], g)
    return best
def limbs(H, names):
    ix = {n: i for i, n in enumerate(names)}
    for S in ("Right", "Left"):
        for a, b, own, rad in (("UpperArm", "LowerArm", ("UpperArm", "UpperArmTwist"), .13), ("LowerArm", "Hand", ("LowerArm", "LowerArmTwist", "Hand"), .11), ("UpperLeg", "LowerLeg", ("UpperLeg", "UpperLegTwist"), .19), ("LowerLeg", "Foot", ("LowerLeg", "Foot"), .16)): yield S, a, H[ix[S + a]], H[ix[S + b]], [ix[S + k] for k in own], rad
if __name__ == "__main__":
    b = np.load(os.path.join(OUT, "body.npz")); names = b["names"].tolist(); H = b["H"]; W, BV = b["w"].copy(), b["V"]; r = np.load(os.path.join(OUT, "raw.npz")); V = r["V"].astype(float) * SCALE; tri = r["tri"]; V[:, 2] += FOOT - V[:, 2].min(); V[:, 0] -= (V[:, 0].min() + V[:, 0].max()) / 2; V[:, 1] += .080
    ix = {n: i for i, n in enumerate(names)}
    for S in ("Right", "Left"):                                             # fingers and toes carry no cloth
        for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
            for p in ("Metacarpal", "Proximal", "Intermediate", "Distal"):
                if S + f + p in ix: W[:, ix[S + "Hand"]] += W[:, ix[S + f + p]]; W[:, ix[S + f + p]] = 0
        W[:, ix[S + "Foot"]] += W[:, ix[S + "Toes"]]; W[:, ix[S + "Toes"]] = 0
    BN = trimesh.Trimesh(BV, b["tri"], process=False).vertex_normals; keep = W[:, [ix["RightHand"], ix["LeftHand"], ix["RightFoot"], ix["LeftFoot"], ix["Head"]]].max(1) < .97; tree = cKDTree(BV[keep]); idk = np.nonzero(keep)[0]; A = graph(tri, len(V))
    def weights(V):
        N = trimesh.Trimesh(V, tri, process=False).vertex_normals; d, k = tree.query(V, 24, workers=-1); k = idk[k]; c = np.einsum("nj,nkj->nk", N, BN[k]); q = 1 / (d + .004) ** 3 * np.clip(c + .35, .02, 1); q /= q.sum(1, keepdims=True); w = np.zeros((len(V), len(names)), np.float32)
        for j in range(24): w += q[:, j:j + 1] * W[k[:, j]]
        for _ in range(120): w = .3 * w + .7 * (A @ w)
        return w / w.sum(1, keepdims=True)
    w = weights(V)
    for turn in range(3):
        m = trimesh.Trimesh(V, tri, process=False); D = np.zeros_like(V); err = []
        for S, a, P, Q, own, rad in limbs(H, names):
            x = nrm(Q - P); ts, C, G = [], [], []
            for t, g in WANT[a]:
                for dt in (-.02, 0, .02):                                    # three planes: one alone may cut along a fold
                    s = section(m, P + (t + dt) * (Q - P), x, rad)
                    if s: ts.append(t + dt); C.append(s[0]); G.append(g / 1000 / s[1]); err.append((S[0] + a, t, round(s[1] * 1000), round(1000 * np.linalg.norm(s[0]))))
            if not ts: print("no section", S, a); continue
            t = ((V - P) @ x) / np.linalg.norm(Q - P); o = np.argsort(ts); ts, C, G = np.array(ts)[o], np.array(C)[o], np.array(G)[o]; k = np.ones(5) / 5 if len(ts) > 8 else np.ones(3) / 3; sm = lambda v: np.convolve(np.pad(v, len(k) // 2, mode="edge"), k, "valid"); G = sm(G); C = np.stack([sm(C[:, i]) for i in range(3)], 1); c = np.stack([np.interp(t, ts, C[:, i]) for i in range(3)], 1); g = np.interp(t, ts, G); q = V - P - np.outer(t * np.linalg.norm(Q - P), x); share = w[:, own].sum(1)
            D += share[:, None] * (-c + (q - c) * (g - 1)[:, None])
        for _ in range(60): D = .4 * D + .6 * (A @ D)
        V = V + D; print("turn", turn, [e for e in err if e[1] in (.5, .3, .6, .35)][:12]); w = weights(V)
    w[w < .01] = 0; o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q /= q.sum(1, keepdims=True); np.savez(os.path.join(OUT, "high.npz"), V=V.astype(np.float32), tri=tri, id=o.astype(np.uint8), w=q.astype(np.float32), full=w.astype(np.float16)); m = trimesh.Trimesh(V, tri, process=False)
    for S, a, P, Q, own, rad in limbs(H, names): print(S, a, [(t, g, None if (s := section(m, P + t * (Q - P), Q - P, rad)) is None else (round(s[1] * 1000), round(1000 * np.linalg.norm(s[0])))) for t, g in WANT[a]])
