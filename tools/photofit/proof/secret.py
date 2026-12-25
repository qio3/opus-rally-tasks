"""The proof on known truth: a body or a hand gets secret proportions, is posed at random and photographed by random cameras; the tools have to find the proportions again.

python tools/photofit/proof/secret.py make man|hand folder [--photos 8]     pictures, refs.json, marks_exact.json, truth.json (do not read it before the marks are set)
python tools/photofit/proof/secret.py count man|hand|car -o result.json [--bodies 20]   the same many times without pictures: marks projected exactly, plus noise of 1 and 3 pixels; 2, 4, 8 photos; lens known or not
python tools/photofit/proof/secret.py views man|hand -o result.json [--bodies 6]    four photos all from one side: which measure needs which view
python tools/photofit/proof/secret.py score fit.json truth.json             found against true
The poses here come from the skeleton of the mesh itself (its own bones, turned about its own joints), not from the simpler skeleton of the tools."""
import argparse, json, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1"), os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from fit import CAM, Photo, first_turns, fit, report
from model import Model
from raster import paint, shade
from subject import Subject, rot
from table import best_scale


def skin(V, H, w, parent, turns):
    """turns {joint: 3x3} about the joints' own places, in the axes of the rest pose"""
    R, t = [None] * len(H), [None] * len(H)
    for j in range(len(H)):
        r = turns.get(j, np.eye(3))
        k = parent[j]
        if k < 0:
            R[j], t[j] = r, H[j]
        else:
            R[j], t[j] = R[k] @ r, R[k] @ (H[j] - H[k]) + t[k]
    X = np.zeros_like(V)
    for j in range(len(H)):
        m = w[:, j] > 0
        X[m] += w[m, j][:, None] * ((V[m] - H[j]) @ R[j].T + t[j])
    return X, np.array(t)


class Man:
    subject, model, height = "man", "man.json", 2.0
    views = {"front": 0, "front-left": 45, "left": 90, "back-left": 135, "back": 180, "back-right": -135, "right": -90, "front-right": -45}

    def __init__(self):
        self.base = Model(os.path.join(HERE, self.model)).fit()
        self.names = self.base.names
        lab = self.base.weights().argmax(1)
        nn = self.base.S.nn
        limb = {"thigh": 2, "shin": 2, "foot": 3, "arm": 4, "elbow": 4, "turn": 4, "hand": 5, "fingers": 5, "neck": 1, "head": 1}
        self.part = np.array([1 + 2 * limb.get(n.rsplit("_", 1)[0], 0) + n.endswith("_l") for n in nn])[lab]
        self.group = {n: 1 + 2 * limb.get(n.rsplit("_", 1)[0], 0) + n.endswith("_l") for n in nn}
        self.colour = {0: (120, 92, 70), 1: (160, 175, 215), 2: (150, 130, 95), 3: (70, 75, 80), 4: (125, 98, 72), 5: (160, 175, 215)}

    def j(self, n):
        return self.names.index(n)

    def change(self, rng):
        B = self.base
        V, H, W = B.V.copy(), B.H.copy(), B.w
        f = {k: float(np.clip(rng.normal(1, s), 1 - 2 * s, 1 + 2 * s)) for k, s in dict(hand=.07, foot_w=.09, foot_l=.06, head=.05, thigh=.10, calf=.09, hips=.06, waist=.08, uarm=.09, farm=.08, uarm_l=.06, farm_l=.06, thigh_l=.05, shank_l=.05, shoulders=.06, neck=.08).items()}
        f["head_forward_mm"] = float(rng.uniform(-15, 45))
        own = lambda *k: W[:, [self.j(n) for n in k]].sum(1)
        below = lambda n: [i for i in range(len(H)) if self.under(i, self.j(n))]
        for S, sg in (("Right", 1), ("Left", -1)):
            def longer(a, b, k):
                d = (H[self.j(b)] - H[self.j(a)]) * (k - 1)
                x = H[self.j(b)] - H[self.j(a)]
                t = np.clip((V - H[self.j(a)]) @ x / (x @ x), 0, 1)
                q = below(a)
                V[:] += np.outer(t * W[:, q].sum(1), d)
                th = np.clip((H - H[self.j(a)]) @ x / (x @ x), 0, 1)
                H[q] += np.outer(th[q], d)

            def thicker(a, b, k, more, lo=0., hi=1.):
                x, o = H[self.j(b)] - H[self.j(a)], H[self.j(a)]
                t = (V - o) @ x / (x @ x)
                r = V - o - np.outer(t, x)
                bump = np.interp(t, [lo, lo + .15, hi - .15, hi], [0, 1, 1, 0])
                V[:] += r * (bump * (k - 1) * own(*more))[:, None]

            q = below(S + "Hand")
            o = H[self.j(S + "Hand")].copy()
            V += (V - o) * (W[:, q].sum(1) * (f["hand"] - 1))[:, None]
            H[q] = o + (H[q] - o) * f["hand"]
            q = below(S + "Foot")
            o = H[self.j(S + "Foot")].copy()
            sc = np.array([f["foot_w"], f["foot_l"], 1.0])
            m = W[:, q].sum(1) * np.interp(V[:, 2], [.05, .09], [1, 0])
            V += (V - o) * m[:, None] * (sc - 1)
            H[q] = o + (H[q] - o) * sc
            thicker(S + "UpperArm", S + "LowerArm", f["uarm"], (S + "UpperArm", S + "UpperArmTwist"), .1, 1.05)
            thicker(S + "LowerArm", S + "Hand", f["farm"], (S + "LowerArm", S + "LowerArmTwist"), -.05, 1.1)
            thicker(S + "UpperLeg", S + "LowerLeg", f["thigh"], (S + "UpperLeg", S + "UpperLegTwist"), .0, 1.0)
            thicker(S + "LowerLeg", S + "Foot", f["calf"], (S + "LowerLeg",), .0, .95)
            longer(S + "UpperArm", S + "LowerArm", f["uarm_l"]), longer(S + "LowerArm", S + "Hand", f["farm_l"])
            longer(S + "UpperLeg", S + "LowerLeg", f["thigh_l"]), longer(S + "LowerLeg", S + "Foot", f["shank_l"])
            d = np.array([sg * .19 * (f["shoulders"] - 1), 0, 0])
            q = below(S + "UpperArm")
            V += np.outer(W[:, q].sum(1) + .5 * own(S + "Shoulder"), d)
            H[q] += d
        z = V[:, 2]
        tr = own("Hips", "Spine", "Chest", "UpperChest")
        k = np.interp(H[self.j("Hips"), 2] - z, [-.35, -.22, -.14, .02, .10], [0, f["waist"] - 1, .5 * (f["hips"] + f["waist"]) - 1, f["hips"] - 1, 0])
        V[:, :2] += V[:, :2] * (k * tr)[:, None]
        o = H[self.j("Head")].copy()
        q = below("Head")
        V += (V - o) * (W[:, q].sum(1) * (f["head"] - 1))[:, None]
        n = own("Neck")
        V[:, :2] += (V[:, :2] - H[self.j("Neck"), :2] - [0, .015]) * (n * (f["neck"] - 1))[:, None]
        d = np.array([0, f["head_forward_mm"] / 1000, 0])
        V += np.outer(W[:, q].sum(1) + .5 * n, d)
        H[q] += d
        lo = V[:, 2].min()
        V[:, 2] -= lo
        H[:, 2] -= lo
        return V, H, f

    def under(self, i, j):
        while i >= 0:
            if i == j:
                return True
            i = self.base.parent[i]
        return False

    def turns(self, H, rng):
        T, g = {}, lambda s, m=0, lo=-180, hi=180: np.radians(np.clip(rng.normal(m, s), lo, hi))
        sit = rng.random() < .3
        for n in ("Spine", "Chest", "UpperChest"):
            T[n] = rot(np.array([g(4, -5 if sit else -1), g(3), g(4)]))
        T["Neck"], T["Head"] = rot(np.array([g(6), g(3), g(8)])), rot(np.array([g(7), g(4), g(10)]))
        for S, s in (("Right", 1), ("Left", -1)):
            P = lambda n: H[self.j(S + n)]
            T[S + "Shoulder"] = rot(np.array([0, -s * g(4, 2, -4, 12), s * g(4)]))
            a = P("LowerArm") - P("UpperArm")
            a = a / np.linalg.norm(a)
            hang = np.cross(a, [0, 0, -1.0])
            hang = rot(hang / np.linalg.norm(hang) * np.arccos(-a[2]))
            T[S + "UpperArm"] = rot(np.array([g(35, 25, -40, 130), -s * g(20, 20, -5, 80), s * g(20)])) @ hang
            b = P("Hand") - P("LowerArm")
            h = np.cross(a, b)
            T[S + "LowerArm"] = rot(h / np.linalg.norm(h) * g(30, 5, -40, 80))
            b = b / np.linalg.norm(b)
            T[S + "LowerArmTwist"] = rot(b * g(15))
            T[S + "Hand"] = rot(b * g(15)) @ rot(np.array([g(10), g(6), g(10)]))
            T[S + "UpperLeg"] = rot(np.array([g(12, 80, 55, 105) if sit else g(18, 12, -25, 60), -s * g(6, 6, -4, 25), s * g(8)]))
            T[S + "LowerLeg"] = rot(np.array([-g(20, 80, 30, 120) if sit else -g(18, 15, 0, 70), 0, 0]))
            T[S + "Foot"] = rot(np.array([g(10), g(5), g(6)]))
        return {self.j(n): r for n, r in T.items()}

    def camera(self, yaw, rng):
        a, e = np.radians(yaw + rng.uniform(-18, 18)), np.radians(rng.uniform(-8, 28))
        return np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])

    def background(self, w, h, rng):
        g = np.linspace(185, 120, h)[:, None, None] * np.array([1, .98, .93])
        n = cv2.resize(rng.normal(0, 1, (12, 9, 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * 9
        return np.clip(np.broadcast_to(g, (h, w, 3)) + n, 0, 255).astype(np.uint8)


class Hand(Man):
    subject, model, height = "hand", "glove.json", .33
    views = {"back": (0, 0, 1), "back-thumb": (-.75, 0, .7), "back-little": (.75, 0, .7), "palm": (0, 0, -1), "palm-thumb": (-.6, 0, -.8), "back-tips": (0, .6, .8), "thumb": (-1, .1, .15), "palm-little": (.6, 0, -.8)}
    F = ("Index", "Middle", "Ring", "Little", "Thumb")

    def __init__(self):
        self.base = Model(os.path.join(HERE, self.model)).fit()
        self.names = self.base.names
        lab = self.base.weights().argmax(1)
        num = lambda n: next((k + 2 for k, f in enumerate(self.F) if n.startswith(f.lower())), 1)
        self.group = {n: num(n) for n in self.base.S.nn}
        self.part = np.array([self.group[n] for n in self.base.S.nn])[lab]
        self.colour = {k: (150, 150, 145) for k in range(8)}

    def change(self, rng):
        B = self.base
        V, H, W = B.V.copy(), B.H.copy(), B.w
        f = {}
        for F in self.F:
            j = [self.j(F + str(k)) for k in range(3)]
            tip = B.P[F.lower() + "_tip"]
            ends = [H[j[0]].copy(), H[j[1]].copy(), H[j[2]].copy(), tip.copy()]
            for k in range(3):                                      # length of each bone; the thumb also as a whole
                f[F + str(k)] = float(np.clip(rng.normal(1, .06), .88, 1.12))
            if F == "Thumb":
                whole = float(rng.uniform(.88, 1.18))
                for k in range(3):
                    f[F + str(k)] *= whole
            f[F + "_thick"] = float(np.clip(rng.normal(1, .08), .84, 1.16))
            for k in range(3):
                a, b = ends[k], ends[k + 1]
                x = b - a
                t = (V - a) @ x / (x @ x)
                own = W[:, j[k]]
                rad = V - a - np.outer(t, x)
                V += rad * (own * (f[F + "_thick"] - 1))[:, None]
                d = x * (f[F + str(k)] - 1)
                rest = W[:, j[k:]].sum(1)
                far = W[:, j[k + 1:]].sum(1) if k < 2 else 0 * own
                V += np.outer(np.clip(t, 0, 1) * own + far, d)
                for m in range(k + 1, 3):
                    H[j[m]] += d
                for m in range(k + 1, 4):
                    ends[m] = ends[m] + d
        f["palm_w"] = float(np.clip(rng.normal(1, .06), .88, 1.12))
        s = np.array([f["palm_w"], 1, 1])
        d = np.zeros_like(V)
        d += V * W[:, :2].sum(1)[:, None] * (s - 1)
        for F in self.F:
            j0 = self.j(F + "0")
            d += np.outer(W[:, [self.j(F + str(k)) for k in range(3)]].sum(1), H[j0] * (s - 1))
        h = H.copy()
        for F in self.F:
            for k in range(3):
                h[self.j(F + str(k))] += H[self.j(F + "0")] * (s - 1)
        return V + d, h, f

    def turns(self, H, rng):
        g = lambda s, m=0, lo=-180, hi=180: np.radians(np.clip(rng.normal(m, s), lo, hi))
        T, all_ = {}, rng.uniform(0, 35)
        for F in self.F[:4]:
            for k in range(3):
                x = H[self.j(F + str(min(k + 1, 2)))] - H[self.j(F + str(min(k, 1)))]
                side = np.cross(x, [0, 0, 1.0])
                T[F + str(k)] = rot(side / np.linalg.norm(side) * -g(8, all_ * (.7, 1, .6)[k], -8, 70)) @ (rot(np.array([0, 0, g(4)])) if k == 0 else np.eye(3))
        T["Thumb0"] = rot(np.radians(rng.normal(0, 10, 3)))
        x = H[self.j("Thumb2")] - H[self.j("Thumb1")]
        side = np.cross(x, [.5, -.3, .8])
        for k in (1, 2):
            T["Thumb" + str(k)] = rot(side / np.linalg.norm(side) * -g(10, 5, -8, 40))
        T["Cuff"] = np.eye(3)
        return {self.j(n): r for n, r in T.items()}

    def camera(self, d, rng):
        d = np.array(d, float) + rng.normal(0, .15, 3)
        return d / np.linalg.norm(d)


def photo(K, M, V, H, view, rng, picture=True):
    """one photo of the changed subject: marks as they lie in the picture, and the picture"""
    S = K.base.S
    X, J = skin(V, H, K.base.w, K.base.parent, K.turns(H, rng))
    dr = K.camera(K.views[view], rng)
    up = np.array([0, 0, 1.0]) if K.subject == "man" else rng.normal(0, 1, 3)
    up = up + rng.normal(0, .06, 3)
    x = np.cross(-dr, up)
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(-dr, x), -dr])
    w, h = (900, 1200) if K.subject == "man" else (1100, 1100)
    c = (X.min(0) + X.max(0)) / 2
    lo, hi = (1, 8) if K.subject == "man" else (.35, 2.5)
    Y = (X - c) @ R.T
    for _ in range(20):                                             # a lens and a distance that show most of him
        mm = float(np.exp(rng.uniform(np.log(24), np.log(200))))
        f = mm / 36 * h
        far = np.ptp(Y[:, 1]) * f / (.86 * h)
        if K.subject != "man":
            far = max(np.ptp(Y[:, 1]), np.ptp(Y[:, 0])) * f / (.86 * h)
        if lo <= far <= hi * 1.25:
            break
    D = float(np.clip(far + .1, lo, hi))
    p0 = np.array([w, h]) / 2 + rng.uniform(-.03, .03, 2) * h
    at = np.r_[(p0 - np.array([w, h]) / 2) * D / f, D]
    Xc, Jc = Y + at, (J - c) @ R.T + at
    pr = lambda q: q[..., :2] / q[..., 2:] * f + np.array([w, h]) / 2
    xy, z = pr(Xc), Xc[:, 2]
    part = paint((w, h), xy, z, K.base.tri, value=K.part[K.base.tri[:, 0]])
    all_ = np.r_[Xc, Jc]
    inside = lambda q: 3 < q[0] < w - 3 and 3 < q[1] < h - 3
    ids = lambda q: part[int(np.clip(q[1], 0, h - 1)), int(np.clip(q[0], 0, w - 1))]
    marks = {}
    if K.subject == "man":
        P = {k: X[M.at[k][0]] for k in ("ear_r", "ear_l", "nose")}
        x, y = P["ear_r"] - P["ear_l"], P["nose"] - (P["ear_r"] + P["ear_l"]) / 2
        z_ = np.cross(x, y)
        K.head = (z_ / np.linalg.norm(z_) + .28 * y / np.linalg.norm(y)) * .1      # up, as the subject counts it
        K.neck = X[M.at["neck"]].mean(0), (P["ear_r"] + P["ear_l"]) / 2
    for i, m in enumerate(S.marks):
        g = K.group[S.nn[S.node[i]]]
        near = {g} | ({1, 3, 2} if g in (1, 3) else set()) | ({1, 2} if m[:4] in ("hip_", "shou", "neck") else set())
        if S.isw[i]:
            if m not in M.rings:
                continue
            E, k = M.rings[m]
            q = pr(Xc[E[:, 0]] * (1 - k)[:, None] + Xc[E[:, 1]] * k[:, None])
            n = S.node[i]
            o = K.axis(S, S.nn[n], J)
            a = pr((np.stack(o) - c) @ R.T + at)
            d = a[1] - a[0]
            sight = (o[0] + o[1]) / 2 - c + R.T @ at
            foreshort = abs((o[1] - o[0]) @ sight) / np.linalg.norm(o[1] - o[0]) / np.linalg.norm(sight)
            if foreshort > .8:
                continue
            d = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            e = q @ d
            a, b = q[e.argmax()], q[e.argmin()]
            mid = (a + b) / 2
            a, b = mid + d * (e.max() - e.min()) / 2, mid - d * (e.max() - e.min()) / 2
            if inside(a) and inside(b) and ids(mid) in near and ids(a * .93 + b * .07) in near and ids(a * .07 + b * .93) in near:
                marks[m] = a.tolist() + b.tolist()
        elif S.iso[i]:
            n = S.nn[S.node[i]]
            o = pr((np.stack(K.axis(S, n, J)) - c) @ R.T + at)
            v = K.base.weights()[:, S.node[i]] > .5
            q = xy[v]
            d = (o[1] - o[0]) / np.linalg.norm(o[1] - o[0])
            a = q[(q @ d).argmax()]
            if inside(a):
                marks[m] = a.tolist()
        elif m in M.at:
            a = all_[M.at[m]].mean(0)
            if m in M.plus:                                         # goes along with the limb it belongs to
                x = np.stack(K.axis(S, S.nn[S.node[i]], J))
                a = J[M.at[m][0] - len(X)] - (x[1] - x[0]) / np.linalg.norm(x[1] - x[0]) * np.linalg.norm(M.plus[m])
                a = (a - c) @ R.T + at
            a = pr(a)
            if m.startswith("ear") and (X[M.at[m][0]] - J[K.j("Head")]) @ dr < 0:
                continue
            if inside(a) and ids(a) in near:
                marks[m] = a.tolist()
    if K.subject == "man":                                          # face and pit of the neck are seen from in front only
        face = dr @ (X[M.at["nose"][0]] - (X[M.at["ear_r"][0]] + X[M.at["ear_l"][0]]) / 2)
        for m in ("nose", "chin"):
            if face < -.02:
                marks.pop(m, None)
    im = None
    if picture:
        col = np.array([K.colour[(int(v) - 1) // 2 if K.subject == "man" else int(v)] for v in K.part[K.base.tri[:, 0]]], float)
        im = paint((w * 2, h * 2), xy * 2, z, K.base.tri, shade(Xc, K.base.tri, col, (rng.uniform(-.8, .8), -.8, -.6)), ground=K.background(w * 2, h * 2, rng))
        im = cv2.GaussianBlur(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), (0, 0), .7)
        im = np.clip(im + rng.normal(0, 2.5, im.shape), 0, 255).astype(np.uint8)
    return dict(marks=marks, size=[w, h], lens_mm=mm, distance=D, view=view, posture={n: float(S.posture_of(d, {k: all_w(M, X, J, k) for k in d["of"] + d["from"] + d["up"] + d["right"]})) for n, d in S.postures.items()}, picture=im)


def all_w(M, X, J, k):
    return np.r_[X, J][M.at[k]].mean(0)


def man_axis(self, S, n, J):
    """two places on the axis of a part, in its positive direction, from the joints of the posed mesh"""
    P = lambda k: J[self.j(k)]
    s = "Left" if n.endswith("_l") else "Right"
    a = {"pelvis": ("Hips", "Chest"), "chest": ("Chest", "Neck")}
    if n == "neck":
        return self.neck
    if n == "head":
        o = P("Head")
        h = self.head
        return o, o + h
    if n in a:
        return P(a[n][0]), P(a[n][1])
    k = {"thigh": ("LowerLeg", "UpperLeg"), "shin": ("Foot", "LowerLeg"), "arm": ("LowerArm", "UpperArm"), "elbow": ("Hand", "LowerArm"), "turn": ("Hand", "LowerArm"), "hand": ("MiddleProximal", "Hand")}[n[:-2]]
    return P(s + k[0]), P(s + k[1])


Man.axis = man_axis


def hand_axis(self, S, n, J):
    P = lambda k: J[self.j(k)]
    if n == "palm":
        return P("Hand"), P("Middle0")
    f, k = n.split("_")
    k = {"a": 0, "b": 1, "c": 2}[k]
    a = P(f.capitalize() + str(k))
    b = P(f.capitalize() + str(k + 1)) if k < 2 else a + (a - P(f.capitalize() + "1"))
    return a, b


Hand.axis = hand_axis


def noisy(ph, px, rng, name, lens):
    """marks with an error of px pixels; the lens is told when asked for"""
    m = {k: (np.array(v) + rng.normal(0, px, len(v))).tolist() + [max(px, .7)] for k, v in ph["marks"].items()}
    return dict(name=name, view=ph["view"], **({"lens_mm": ph["lens_mm"]} if lens else {})), dict(size=ph["size"], marks=m)


def secret(K, rng, views, picture=False):
    V, H, f = K.change(rng)
    M = Model(os.path.join(HERE, K.model), V, H).fit()
    M.height = float(np.ptp(V[:, 2])) if K.subject == "man" else None
    T = M.measures()
    if M.height:
        T["size"] = M.height
    photos = []
    for v in views:
        for _ in range(30):                                         # a photo that shows less than a third of the marks is none
            ph = photo(K, M, V, H, v, rng, picture)
            if len(ph["marks"]) > .33 * len(K.base.S.marks):
                break
        photos.append(ph)
    return f, T, photos


def solve(K, photos, px, rng, lens, starts=30):
    S = Subject(K.subject)
    ps = [Photo(S, *noisy(ph, px, rng, "p%d" % i, lens)) for i, ph in enumerate(photos)]
    return report(S, ps, *fit(S, ps, n=starts, seed=int(rng.integers(1e9))))


def errors(res, T, photos=None):
    """found less true in percent of the true measure (postures: in percent of the size, photo by photo)"""
    k, out = res["size"] / T["size"], {}
    if Subject(res["subject"]).js.get("scale") == "best":
        k = 1 / best_scale({n: (m["value"], m["unc"] / m["value"]) for n, m in res["measures"].items() if m["tables"] < .5 and not m.get("posture")}, T["measures"])
    for n, m in res["measures"].items():
        t = T["measures"].get(n)
        if m.get("posture"):
            if photos:
                d = [(v[0] / res["size"] - photos[int(p[1:])]["posture"][n] / T["size"]) * 100 for p, v in m["photos"].items()]
                if d:
                    out[n] = [float(np.mean(d)), 100 * m["unc"] / res["size"], 0]
        elif t:
            out[n] = [100 * (m["value"] / (t * k) - 1), 100 * m["unc"] / (t * k), m["tables"]]
    return out


def stiff(what, seed):
    """a thing without joints (car, mirror, chair): places of its own, seen by random cameras, a mark is lost when it lies on the far side"""
    S, rng, rows = Subject(what), np.random.default_rng(seed), []
    p = S.p0 + S.ps * rng.normal(0, .8, len(S.p0))
    p *= S.size["value"] / (S.size_m[0] @ p)
    photos, q = [], np.zeros((1, 0))
    for v in rng.permutation(["front-left", "left", "back-left", "front", "back-right", "right", "front-right", "back"]):
        mm = float(np.exp(rng.uniform(np.log(24), np.log(200))))
        c = np.zeros((1, CAM))
        c[0, 6] = np.log(mm / 18)
        c[0, 5] = np.log(2.6 * rng.uniform(.9, 1.4) / .9)
        R = first_turns(S, {"view": str(v)}, 1, rng)
        P = S.see(p[None], q, c, R)[0][0]
        X = S.places(p[None], q, S.marks)[0]
        dr = -R[0, 2]
        n = {}
        for k, m in enumerate(S.marks):
            out = X[k] - [0, 0, .6]
            side = np.array([np.sign(out[0]) if m[-2:] in ("_r", "_l") else 0, 0, 0]) * 1.2 + [0, out[1] / 1.5, 0]
            if side @ dr > -.15 and abs(P[k]).max() < 1:
                n[m] = (P[k] * 600 + [600, 400]).tolist()
        photos.append(dict(marks=n, size=[1200, 800], lens_mm=mm, view=str(v)))
    T = dict(size=S.size["value"], measures={k: float(S.value(e, p)) for k, e in S.measures.items()})
    K = type("K", (), dict(subject=what))
    for n in (2, 4, 8):
        for px in (1, 3):
            for lens in (False, True):
                if n == 8 or not lens:
                    rows.append(dict(n=n, px=px, lens=lens, err=errors(solve(K, photos[:n], px, rng, lens), T)))
    return rows


def body(args):
    what, seed, plan = args
    if what not in ("man", "hand"):
        return stiff(what, seed)
    K = {"man": Man, "hand": Hand}[what]()
    rng = np.random.default_rng(seed)
    rows, names = [], list(K.views)
    if plan == "count":
        order = [names[i] for i in rng.permutation(len(names))]
        f, T, photos = secret(K, rng, order)
        for n in (2, 4, 8):
            for px in (1, 3):
                for lens in (False, True):
                    if n == 8 or not lens:
                        rows.append(dict(n=n, px=px, lens=lens, err=errors(solve(K, photos[:n], px, rng, lens), T, photos)))
    else:
        for v in names:
            f, T, photos = secret(K, rng, [v] * 4)
            rows.append(dict(n=4, px=2, view=v, err=errors(solve(K, photos, 2, rng, False), T, photos)))
    return rows


def table(rows, keys, title):
    names = list(dict.fromkeys(n for r in rows for n in r["err"]))
    print(title)
    print("%-52s" % "" + "".join("%16s" % k for k, _ in keys))
    for n in names:
        c = []
        for _, sel in keys:
            e = np.array([r["err"][n] for r in rows if sel(r) and n in r["err"]])
            c.append("%16s" % ("-" if not len(e) else "%.1f/%.1f%s" % (np.median(abs(e[:, 0])), np.percentile(abs(e[:, 0]), 90), " t" if np.median(e[:, 2]) > .5 else "")))
        print("%-52s" % n + "".join(c))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["make", "count", "views", "score", "show"]), ap.add_argument("what"), ap.add_argument("folder", nargs="?")
    ap.add_argument("--photos", type=int, default=8), ap.add_argument("--bodies", type=int, default=20), ap.add_argument("-o"), ap.add_argument("--jobs", type=int, default=9), ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int.from_bytes(os.urandom(6), "big")
    if a.do == "make":
        K = {"man": Man, "hand": Hand}[a.what]()
        rng = np.random.default_rng(seed)
        f, T, photos = secret(K, rng, (list(K.views) * 9)[:a.photos], True)
        os.makedirs(a.folder, exist_ok=True)
        refs = dict(subject=K.subject, photos=[])
        for i, ph in enumerate(photos):
            cv2.imwrite(os.path.join(a.folder, "p%d.jpg" % i), ph.pop("picture"), [cv2.IMWRITE_JPEG_QUALITY, 88])
            refs["photos"].append(dict(name="p%d" % i, file="p%d.jpg" % i, url="own render", view=ph["view"]))
        json.dump(refs, open(os.path.join(a.folder, "refs.json"), "w"), indent=1)
        json.dump(dict(changes=f, seed=seed, **T, photos=photos), open(os.path.join(a.folder, "truth.json"), "w"), indent=1)
        print("written:", len(photos), "photos, marks to be seen in each:", [len(p["marks"]) for p in photos])
    elif a.do == "score":
        res, T = json.load(open(a.what)), json.load(open(a.folder))
        K = {"man": Man, "hand": Hand}[T["subject"]]()              # the truth in today's definitions of the measures
        V, H, _ = K.change(np.random.default_rng(T["seed"]))
        T["measures"] = Model(os.path.join(HERE, K.model), V, H).fit().measures()["measures"]
        for n, e in sorted(errors(res, T, T["photos"]).items(), key=lambda v: -abs(v[1][0])):
            print("%-52s %+6.1f %% (said +-%.1f)%s" % (n, e[0], e[1], "  mostly from the tables" if e[2] > .5 else ""))
        print("secret changes:", {k: round(v, 3) for k, v in T["changes"].items()})
    elif a.do in ("count", "views"):
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(a.jobs) as ex:
            rows = [r for b in ex.map(body, [(a.what, seed + i, a.do) for i in range(a.bodies)]) for r in b]
        json.dump(rows, open(a.o, "w"))
        a.what, a.do = a.o, "show"
    if a.do == "show":
        rows = json.load(open(a.what))
        if "view" in rows[0]:
            table(rows, [(v, lambda r, v=v: r["view"] == v) for v in dict.fromkeys(r["view"] for r in rows)], "median / 90 of 100: error in % of the measure, four photos all from one side, 2 pixels (t: mostly from the tables)")
        else:
            table(rows, [("%d ph %d px%s" % (n, p, " lens" if l else ""), lambda r, n=n, p=p, l=l: (r["n"], r["px"], r["lens"]) == (n, p, l)) for n in (2, 4, 8) for p in (1, 3) for l in (False, True) if n == 8 or not l], "median / 90 of 100: error in % of the measure (t: mostly from the tables)")
        for k in (2, 8):
            e = [x for r in rows if r["n"] == k or "view" in r for x in r["err"].values() if x[2] < .5]
            if e:
                print("%d photos: within twice the stated uncertainty: %.0f %%" % (k, 100 * np.mean([abs(x[0]) < 2 * x[1] for x in e])))
