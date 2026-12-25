"""python tools/photofit/model.py model.json -o model_fit.json
The same measures taken from a 3D model: its named points give lengths (whatever pose it stands in), cuts through its mesh give widths.

model.json  {"subject": "man", "mesh": "body.npz" | .obj | .glb, "scale": 1, "axes": ["x","y","z"],
             "points": {"hip_r": "RightUpperLeg"            a joint of the mesh file
                        "hip_r": {"joint": "RightUpperLeg", "plus": [0, 0, -0.02]}   a joint and so many metres from it
                        "chin": [0, .14, 1.56]              a place in metres, in the axes of the subject
                        "nose": {"vertex": 1234}            a point of the mesh; of several the middle
                        "toe_r": {"far": [0, 1, 0], "near": "ankle_r", "within": 0.3}   the furthest point in a direction; with "of": "Index2" only skin of that joint}}
Points ending in _l are taken from their fellow in _r when only that is given and the joints are called Right.. / Left... "axes": which axis of the file is the subject's x, y, z, for instance ["x", "-z", "y"].
npz: V [N,3], tri [T,3], and if there are joints H [J,3], names [J], parent [J], w [N,J]. Without weights every point follows the nearest bones.
The points must lie where the WORDS of the subject put them (marks.py words man), not where a rig happens to have its joint: hips, neck and knuckles of rigs lie 2 to 3 cm off."""
import argparse, json, os, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subject import Subject, rot


class Model:
    def __init__(self, path, V=None, H=None):
        js = json.load(open(path, encoding="utf8"))
        self.S, self.js = Subject(js["subject"]), js
        f = os.path.join(os.path.dirname(os.path.abspath(path)), js["mesh"])
        self.names = self.w = self.parent = self.H = None
        if f.endswith(".npz"):
            d = np.load(f)
            self.V, self.tri = d["V"].astype(float), d["tri"]
            if "H" in d:
                self.H, self.names, self.parent = d["H"].astype(float), d["names"].tolist(), d["parent"]
                self.w = d["w"] if "w" in d else None
        else:
            import trimesh
            m = trimesh.load(f, force="mesh", process=False)
            self.V, self.tri = np.array(m.vertices, float), np.array(m.faces)
        A = np.array([[(-1.0 if a[0] == "-" else 1.0) * (a[-1] == b) for b in "xyz"] for a in js.get("axes", ["x", "y", "z"])]) * js.get("scale", 1)
        self.V = self.V @ A.T
        self.H = None if self.H is None else self.H @ A.T
        if V is not None:
            self.V, self.H = V, H
        self.points()

    def points(self):
        self.P, self.at, self.plus, js, side = {}, {}, {}, dict(self.js["points"]), {"Right": "Left", "right": "left", ".R": ".L", "_r": "_l"}
        for k, r in list(js.items()):
            if k.endswith("_r") and k[:-2] + "_l" not in js:
                if isinstance(r, str):
                    for a, b in side.items():
                        if a in r:
                            js[k[:-2] + "_l"] = r.replace(a, b)
                            break
                elif isinstance(r, dict) and "joint" in r:
                    js[k[:-2] + "_l"] = dict(r, joint=r["joint"].replace("Right", "Left").replace("right", "left").replace(".R", ".L"), plus=[-r["plus"][0]] + r["plus"][1:])
                elif isinstance(r, dict) and "far" in r:
                    js[k[:-2] + "_l"] = dict(r, far=[-r["far"][0]] + r["far"][1:], near=r["near"].replace("_r", "_l"))
        for k, r in js.items():
            if isinstance(r, str):
                self.P[k] = self.H[self.names.index(r)]
                self.at[k] = [len(self.V) + self.names.index(r)]           # where it comes from: point of the mesh, or joint after them
            elif isinstance(r, list):
                self.P[k] = np.array(r, float)
            elif "joint" in r:
                self.P[k] = self.H[self.names.index(r["joint"])] + r["plus"]
                self.at[k] = [len(self.V) + self.names.index(r["joint"])]
                self.plus[k] = np.array(r["plus"], float)
            elif "vertex" in r:
                self.P[k] = self.V[r["vertex"]].reshape(-1, 3).mean(0)
                self.at[k] = np.atleast_1d(r["vertex"]).tolist()
            else:
                m = np.linalg.norm(self.V - self.P[r["near"]], axis=1) < r["within"]
                if "of" in r:
                    m &= self.w[:, self.names.index(r["of"])] > .5
                for ax, lo, hi in r.get("box", []):                       # and between lo and hi along an axis, from the point it lies near to
                    e = self.V[:, "xyz".index(ax)] - self.P[r["near"]]["xyz".index(ax)]
                    m &= (e >= lo) & (e <= hi)
                i = np.flatnonzero(m)
                self.at[k] = [int(i[(self.V[i] @ np.array(r["far"], float)).argmax()])]
                self.P[k] = self.V[self.at[k][0]]
        self.joints = {k: r if isinstance(r, str) else r["joint"] for k, r in js.items() if isinstance(r, str) or "joint" in r}

    def fit(self):
        """proportions and pose of the model itself: the subject laid through its named points"""
        S = self.S
        use = [k for k in self.P if k in S.kind]
        ix = np.array([S.marks.index(k) for k in use])
        O = np.array([self.P[k] for k in use])
        np_, nq = len(S.pn), len(S.qn)

        def spread(x):
            p, q, w, t = x[:np_], x[np_:np_ + nq], x[-6:-3], x[-3:]
            return p, q, rot(w), t

        def res(x):
            p, q, W, t = spread(x)
            R, T = S.pose(p[None], q[None])
            R, T = R[0], T[0]
            o = []
            for k, i in enumerate(ix):
                n = S.node[i]
                Rn = W @ R[n]
                X = W @ (T[n] + R[n] @ (S.C[i] + S.M[i] @ p)) + t
                if S.iso[i]:
                    e, d = S.SM[i] @ p, S.T[i]
                    X = X + Rn @ (e * e * d / np.linalg.norm(e * d))
                    o.append(np.r_[(O[k] - X) @ (Rn @ d), 0, 0] / .0005)
                else:
                    o.append((X - O[k]) / .0005)
            return np.concatenate(o + [(p - S.p0) / S.ps * .03, (q - S.q0) / S.qs * .03, (np.maximum(q - S.qhi, 0) + np.minimum(q - S.qlo, 0)) * 3])

        x0 = np.r_[S.p0, S.q0, np.zeros(3), O.mean(0) * 0]
        r = least_squares(res, x0, x_scale=np.r_[S.ps, S.qs, np.full(3, .3), np.full(3, .1)], max_nfev=200)
        self.p, self.q, self.W, self.t = spread(r.x)
        n = 3 * len(ix)
        J = r.jac[:n]
        self.known = np.linalg.inv(J.T @ J + np.diag(np.r_[1 / S.ps ** 2, 1 / S.qs ** 2, np.full(6, 1e-6)]))[:np_, :np_]
        self.off = dict(zip(use, (np.linalg.norm(res(r.x)[:n].reshape(-1, 3), axis=1) * .5).round(1).tolist()))      # mm
        self.miss = float(np.sqrt((res(r.x)[:n] ** 2).sum() / len(ix)) * .0005)
        R, T = S.pose(self.p[None], self.q[None])
        self.R, self.T = self.W @ R[0], T[0] @ self.W.T + self.t
        self.cuts()
        return self

    def cut(self, c, axis, u, v, side=None, off=None):
        """widths along u and v of the piece of the mesh round c in the plane across the axis"""
        r = (self.V - c) @ axis
        t = self.tri[(np.sign(r[self.tri]).min(1) < 0) & (np.sign(r[self.tri]).max(1) >= 0)]
        if side is not None:
            t = t[((self.V[t] - side[0]) @ side[1] > 0).all(1)]
        if off is not None:
            t = t[~off[t].any(1)]
        if not len(t):
            return None
        a, b, own = [], [], []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            m = (r[t[:, i]] < 0) != (r[t[:, j]] < 0)
            a.append(np.sort(t[m][:, [i, j]], 1)), own.append(np.flatnonzero(m))
        e, own = np.concatenate(a), np.concatenate(own)
        E, eid = np.unique(e, axis=0, return_inverse=True)
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        n = len(t)
        _, lab = connected_components(coo_matrix((np.ones(len(own)), (own, n + eid.ravel())), (n + len(E), n + len(E))), directed=False)
        k = r[E[:, 0]] / (r[E[:, 0]] - r[E[:, 1]])
        q = self.V[E[:, 0]] * (1 - k)[:, None] + self.V[E[:, 1]] * k[:, None] - c
        q, l = np.c_[q @ u, q @ v], lab[n:]
        if off is not None:                                     # with parts left out the ring is open: all that is left of it
            self.ring = E, k
            return np.ptp(q, axis=0)
        best = None
        for g in np.unique(l):
            s = q[l == g]
            lo, hi = s.min(0), s.max(0)
            out = np.linalg.norm(np.maximum(0, np.maximum(lo, -hi)))      # 0: the piece goes round c
            if len(s) > 5 and (best is None or (out, -np.prod(hi - lo)) < best[0]):
                best = ((out, -np.prod(hi - lo)), hi - lo)
                self.ring = E[l == g], k[l == g]
        return None if best is None else best[1]

    def cuts(self):
        S, self.widths, self.rings, got = self.S, {}, {}, {}
        for i, m in enumerate(S.marks):
            if not S.isw[i]:
                continue
            n = S.node[i]
            G = self.R[n]
            c = self.T[n] + G @ (S.C[i] + S.M[i] @ self.p)
            ax = [k for k in range(3) if S.SM[i][k].any()]
            side = None
            if m.endswith(("_r", "_l")):
                side = (self.T[0], self.R[0][:, 0] * (1 if m.endswith("_r") else -1))
            off = self.weights()[:, S.without[m]].sum(1) > .5 if m in S.without else None
            e = self.cut(c, G @ S.T[i], G[:, ax[0]], G[:, ax[1]], side, off)
            if e is None:
                continue
            self.widths[m] = e.tolist()
            self.rings[m] = self.ring
            for k, w in zip(ax, e):
                j = S.SM[i][k].argmax()
                got.setdefault(j, []).append(w / 2 / S.SM[i][k][j])
        self.cutted = set(got)
        for j, v in got.items():
            self.p[j] = np.mean(v)

    def measures(self):
        S, out = self.S, {}
        size = float(S.size_c[0] + S.size_m[0] @ self.p)
        for n, e in S.measures.items():
            used = [j for j, k in enumerate(S.pn) if __import__("re").search(r"\b" + k + r"\b", e)]
            ok = all(j in self.cutted or self.known[j, j] < (.25 * S.ps[j]) ** 2 for j in used)
            out[n] = float(S.value(e, self.p)) if ok else None
        for n, d in S.postures.items():
            out[n] = float(S.posture(d, self.p[None], self.q[None])[0])
        return dict(subject=S.js["name"], size=size, params=dict(zip(S.pn, self.p.tolist())), measures=out, miss=self.miss)

    def weights(self):
        """how much every point of the mesh follows each node of the subject"""
        S, n = self.S, len(self.S.nn)
        if self.w is not None:
            of = {r: S.node[S.marks.index(k)] for k, r in self.joints.items() if k in S.kind and S.kind[k] == "point"}
            of.update({r: S.nn.index(k) for r, k in self.js.get("bones", {}).items()})
            of.update({r.replace("Right", "Left"): S.nn.index(k.replace("_r", "_l")) for r, k in self.js.get("bones", {}).items() if k.endswith("_r")})
            node = []
            for j in range(len(self.names)):
                k = j
                while self.names[k] not in of and self.parent[k] >= 0:
                    k = self.parent[k]
                node.append(of.get(self.names[k], 0))
            W = np.zeros((len(self.V), n))
            for j, k in enumerate(node):
                W[:, k] += self.w[:, j]
            return W / W.sum(1, keepdims=True)
        D = np.full((len(self.V), n), 1e3)
        ends = [[] for _ in range(n)]
        for i, nd in enumerate(S.nodes):
            if nd[0] >= 0:
                ends[nd[0]].append(self.T[i])
        for i in range(len(S.marks)):
            ends[S.node[i]].append(self.T[S.node[i]] + self.R[S.node[i]] @ (S.C[i] + S.M[i] @ self.p))
        for i in range(n):
            for e in ends[i]:
                a, d = self.T[i], e - self.T[i]
                k = np.clip((self.V - a) @ d / max(d @ d, 1e-9), 0, 1)
                D[:, i] = np.minimum(D[:, i], np.linalg.norm(self.V - a - k[:, None] * d, axis=1))
        W = 1 / (D + 1e-3) ** 6
        return W / W.sum(1, keepdims=True)

    def posed(self, q, p=None):
        """the mesh in the pose q of a photo, in the frame of the subject"""
        S = self.S
        R, T = S.pose((self.p if p is None else p)[None], q[None])
        R, T = R[0], T[0]
        if not hasattr(self, "W_"):
            self.W_ = self.weights()
        X = np.zeros_like(self.V)
        for i in range(len(S.nn)):
            m = self.W_[:, i] > 1e-4
            X[m] += self.W_[m, i][:, None] * ((self.V[m] - self.T[i]) @ self.R[i] @ R[i].T + T[i])
        return X


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"), ap.add_argument("-o", default="model_fit.json")
    a = ap.parse_args()
    m = Model(a.model).fit()
    r = m.measures()
    json.dump(r, open(a.o, "w"), indent=1)
    print("the subject lies %.1f mm (mean) beside the named points; size %.0f mm" % (1000 * r["miss"], 1000 * r["size"]))
    for n, v in r["measures"].items():
        print("%-42s %s" % (n, "not measured" if v is None else "%.1f mm" % (1000 * v)))
