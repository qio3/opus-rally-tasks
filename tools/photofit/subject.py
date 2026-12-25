"""A subject (subjects/*.json) as numbers: proportions p, a pose q and a camera c go in, the places of all marks in the picture come out.

Frame of a subject: metres; every node (a stiff part) has its own axes, a turn is a rotation vector about them, in degrees in the json.
Camera of a picture: 3 for its turn (added to a turn R0), U V place of the subject's origin in the picture, s = log(distance / focal length), logf, bending of straight lines k, the centre of the lens px py.
Pixels are counted in units of half the picture's longer side, so that all numbers are of size 1."""
import json, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAM = 10                                                   # numbers of one camera


def subject_file(name):
    return name if os.path.isfile(name) else os.path.join(HERE, "subjects", name + ".json")


def rot(w):
    """rotation vectors [..., 3] -> matrices"""
    a = np.sqrt((w * w).sum(-1) + 1e-24)[..., None, None]
    x, y, z = w[..., 0], w[..., 1], w[..., 2]
    o = np.zeros_like(x)
    K = np.stack([o, -z, y, z, o, -x, -y, x, o], -1).reshape(w.shape[:-1] + (3, 3))
    return np.eye(3) + np.sin(a) / a * K + (1 - np.cos(a)) / a ** 2 * (K @ K)


class Subject:
    def __init__(self, name):
        js = json.load(open(subject_file(name), encoding="utf8"))
        self.name, self.js = js["name"], js
        self.pn = list(js["params"])
        self.p0 = np.array([v[0] for v in js["params"].values()], float)
        self.ps = np.array([v[1] for v in js["params"].values()], float)
        self.lowest = np.where(self.p0 > 2.5 * self.ps, .2 * self.p0, -np.inf)     # a length does not become nothing, a place may lie on either side
        self.source = {k: v[2] for k, v in js["params"].items()}
        self.ratio = [(self.pn.index(a), self.pn.index(b), s) for a, b, s in js.get("ratios", [])]
        self.size = js["size"]
        self.size_c, self.size_m = self.linear([self.size["of"]])
        both = lambda d: self.mirrored(js.get(d, {}))
        self.nodes, self.nn, self.qn, lim = [], [], [], []
        for n, d in both("nodes").items():
            turn = d.get("turn", {})
            at = [None, None, None]
            for ax, l in turn.items():
                at["xyz".index(ax)] = len(self.qn)
                self.qn.append(n + "." + ax)
                lim.append(np.radians(l))
            base = np.eye(3)
            for ax, deg in d.get("base", []):
                w = np.zeros(3)
                w["xyz".index(ax)] = np.radians(deg)
                base = base @ rot(w)
            c, m = self.linear(d.get("at", [0, 0, 0]))
            self.nodes.append((self.nn.index(d["parent"]) if d.get("parent") else -1, c, m, at, base))
            self.nn.append(n)
        lim = np.array(lim).reshape(-1, 4)
        self.qlo, self.qhi, self.q0, self.qs = lim.T
        self.marks, self.words, self.blur, self.kind = [], {}, {}, {}
        self.node, C, M, SM, T, rd = [], [], [], [], [], []
        for kind in ("points", "outlines", "widths"):
            for n, d in both(kind).items():
                self.marks.append(n)
                self.kind[n], self.words[n], self.blur[n] = kind[:-1], d["words"], d["blur"]
                self.node.append(self.nn.index(d["node"]))
                c, m = self.linear(d["at"])
                C.append(c), M.append(m), SM.append(self.linear(d.get("semi", [0, 0, 0]))[1])
                rd.append(d.get("round", 2.0))
                T.append(d.get("toward") or [float(v == 0) for v in d.get("semi", [1, 1, 1])])
        self.node, self.C, self.M, self.SM, self.T = np.array(self.node), np.array(C), np.array(M), np.array(SM), np.array(T, float)
        self.rd = np.array(rd)                              # form of a cross-section: 2 an oval, 1 a box, between them a box with round corners
        self.sections = {j for j in range(len(self.pn)) if any(m[:, j].any() for m in self.SM)} if len(self.SM) else set()
        self.isw = np.array([self.kind[m] == "width" for m in self.marks])
        self.iso = np.array([self.kind[m] == "outline" for m in self.marks])
        self.bl = np.array([self.blur[m] for m in self.marks])
        self.measures = js["measures"]
        self.postures = js.get("postures", {})
        w = both("widths")
        self.without = {n: [i for i in range(len(self.nn)) if self.under(i, d["without"])] for n, d in w.items() if "without" in d}
        self.groups = {g: [m for m in v if m in self.kind] for g, v in js.get("groups", {"all": self.marks}).items()}

    def mirrored(self, d):
        """what ends in _r is written once; its fellow _l is the picture of it in the plane x = 0"""
        out = {}
        neg = lambda e: -e if not isinstance(e, str) else re.sub(r"[+-]", lambda m: "-+"[m[0] == "-"], e if e.strip()[0] in "+-" else "+" + e)
        for n, v in d.items():
            out[n] = v
            if not n.endswith("_r") or "_l" in v.get("only", ""):
                continue
            u = {k: re.sub(r"\bright\b", "left", w).replace("_r", "_l") if isinstance(w, str) else w for k, w in v.items()}
            if "at" in u:
                u["at"] = [neg(u["at"][0])] + u["at"][1:]
            if "toward" in u:
                u["toward"] = [-u["toward"][0]] + u["toward"][1:]
            if "base" in u:
                u["base"] = [[a, g if a == "x" else -g] for a, g in u["base"]]
            if "turn" in u:
                u["turn"] = {a: l if a == "x" else [-l[1], -l[0], -l[2], l[3]] for a, l in u["turn"].items()}
            out[n[:-2] + "_l"] = u
        return out

    def under(self, i, names):
        while i >= 0:
            if self.nn[i] in names:
                return True
            i = self.nodes[i][0]
        return False

    def linear(self, exprs):
        """'0.5*hip_w - heel' -> constant and one row of factors over the proportions"""
        C, M = np.zeros(len(exprs)), np.zeros((len(exprs), len(self.pn)))
        for i, e in enumerate(exprs):
            for sign, term in re.findall(r"([+-]?)\s*([^+-]+)", str(e)):
                f = -1.0 if sign == "-" else 1.0
                name = None
                for t in term.split("*"):
                    t = t.strip()
                    if t in self.pn:
                        name = t
                    else:
                        f *= float(t)
                if name:
                    M[i, self.pn.index(name)] += f
                else:
                    C[i] += f
        return C, M

    def value(self, expr, p):
        ns = dict(zip(self.pn, p))
        ns.update(girth=girth, sqrt=np.sqrt, hypot=np.hypot)
        return eval(expr, {"__builtins__": {}}, ns)

    def pose(self, p, q):
        """p [B, P], q [B, Q] -> turns [B, N, 3, 3] and places [B, N, 3] of the nodes in the frame of the first one"""
        B = len(q)
        R, t = np.empty((B, len(self.nodes), 3, 3)), np.empty((B, len(self.nodes), 3))
        for i, (up, c, m, at, base) in enumerate(self.nodes):
            o = c + p @ m.T
            w = np.zeros((B, 3))
            for k in range(3):
                if at[k] is not None:
                    w[:, k] = q[:, at[k]]
            r = base @ rot(w)
            if up < 0:
                R[:, i], t[:, i] = r, o
            else:
                R[:, i] = R[:, up] @ r
                t[:, i] = t[:, up] + (R[:, up] @ o[..., None])[..., 0]
        return R, t

    def places(self, p, q, names, R=None, t=None):
        """marks (their middle) in the frame of the first node [B, len(names), 3]"""
        i = [self.marks.index(n) for n in names]
        if R is None:
            R, t = self.pose(p, q)
        n = self.node[i]
        return t[:, n] + (R[:, n] @ (self.C[i] + np.einsum("mkp,bp->bmk", self.M[i], p))[..., None])[..., 0]

    def posture(self, d, p, q, R=None, t=None):
        """how far the middle of the marks `of` lies from the middle of `from`, along the line that runs up from `up`, or forward of it (square to it and to the line `right`)"""
        at = {}
        for k in ("of", "from", "up", "right"):
            at.update(zip(d[k], np.moveaxis(self.places(p, q, d[k], R, t), 1, 0)))
        return self.posture_of(d, at)

    @staticmethod
    def posture_of(d, at):
        a, b, c = (sum(at[n] for n in d[k]) / len(d[k]) for k in ("of", "from", "up"))
        l, r = (at[n] for n in d["right"])
        u = (b - c) / np.linalg.norm(b - c, axis=-1, keepdims=True)
        f = np.cross(u, r - l)
        f /= np.linalg.norm(f, axis=-1, keepdims=True)
        return ((a - b) * (f if d["axis"] == "forward" else u)).sum(-1)

    def see(self, p, q, c, R0, use=None):
        """the marks `use` (numbers) in the picture: centre of each in the picture [B, M, 2], for outlines the point of the outline, its distance, for widths the two edges [B, M, 2, 2] and how much the limb points at the camera"""
        use = np.arange(len(self.marks)) if use is None else use
        R, t = self.pose(p, q)
        n = self.node[use]
        Rn = R[:, n]
        X = t[:, n] + (Rn @ (self.C[use] + np.einsum("mkp,bp->bmk", self.M[use], p))[..., None])[..., 0]
        Rc = rot(c[:, :3]) @ R0
        f = np.exp(c[:, 6])
        Z = np.exp(c[:, 5]) * f
        at = np.stack([c[:, 3] * Z / f, c[:, 4] * Z / f, Z], -1)
        X = np.einsum("bij,bmj->bmi", Rc, X) + at[:, None]
        E = np.zeros(X.shape[:2] + (2, 3))
        along = np.zeros(X.shape[:2])
        shaped = np.flatnonzero(self.isw[use] | self.iso[use])
        if len(shaped):
            u = use[shaped]
            G = Rc[:, None] @ Rn[:, shaped]
            semi = np.einsum("mkp,bp->bmk", self.SM[u], p)
            axis = np.einsum("bmij,mj->bmi", G, self.T[u])
            x = X[:, shaped]
            far = np.linalg.norm(x, axis=-1, keepdims=True)
            ray = x / far
            axis = axis / np.linalg.norm(axis, axis=-1, keepdims=True)
            cos = (axis * ray).sum(-1, keepdims=True)
            d = np.where(self.iso[u][None, :, None], axis - cos * ray, np.cross(ray, axis))
            d = d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
            h = np.einsum("bmij,bmi->bmj", G, d) * semi
            k = self.rd[u][None, :, None]
            half = np.maximum((np.abs(h) ** k).sum(-1, keepdims=True) ** (1 / k), 1e-6)
            reach = np.einsum("bmij,bmj->bmi", G, semi * np.sign(h) * (np.abs(h) / half) ** (k - 1))
            grow = 1 / np.sqrt(np.maximum(1 - (half / far) ** 2, .05))          # the sight line touches a round limb a little in front of its widest place
            E[:, shaped, 0], E[:, shaped, 1] = x + reach * grow, x - reach * grow
            along[:, shaped] = np.abs(cos[..., 0])
        P = self.project(X, c)
        PE = self.project(E.reshape(len(p), -1, 3), c).reshape(E.shape[:-1] + (2,))
        o = self.iso[use]
        P[:, o] = PE[:, o, 0]
        return P, X, PE, along

    @staticmethod
    def project(X, c):
        z = np.maximum(X[..., 2], 1e-3)
        f = np.exp(c[:, 6])[:, None]
        x, y = X[..., 0] / z, X[..., 1] / z
        k = f * (1 + c[:, 7][:, None] * (x * x + y * y))
        return np.stack([x * k + c[:, 8][:, None], y * k + c[:, 9][:, None]], -1)


def girth(a, b):
    """round an oval with the two widths a and b (Ramanujan)"""
    a, b = a / 2, b / 2
    return np.pi * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b)))
