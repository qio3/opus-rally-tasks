"""python tools/photofit/fit.py refs.json marks.json -o fit.json [--sheet leftovers.jpg]
One set of proportions for all photos, a camera and a pose for each of them, by least squares.

refs.json    {"subject": "man", "photos": [{"name", "file", "url", "view": "front-left", "lens_mm": 85 (if known), "cropped": true, "mirror": true}]}
marks.json   written by marks.py: {"photos": {name: {"size": [w, h], "marks": {mark: [x, y, error] or for a width [x1, y1, x2, y2, error]}, "closer": [["wrist_l", "elbow_l"]]}}}
fit.json     proportions with their uncertainty, what every photo alone says, cameras, poses, leftovers

A mark counts by its error: difference of the two times it was set, and how sharply the place itself is defined ("blur" in the subject). A mark that lies far off loses its weight and is named in the end."""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subject import CAM, Subject, rot

K = 3.0                                                     # leftovers above so many errors lose weight
EDGE = 25.0                                                 # a joint bent past its limit costs so much for each radian
LENS, LENS_S = np.log(60 / 18), .6                          # unknown lens: 33 .. 110 mm (as on 36 mm film) are the middle two thirds


class Photo:
    def __init__(self, S, ref, m):
        self.S, self.name, self.ref = S, ref["name"], ref
        w, h = m["size"]
        self.L, self.mid = max(w, h) / 2, np.array([w, h]) / 2
        names = [k for k in m["marks"] if k in S.kind]
        unknown = [k for k in m["marks"] if k not in S.kind]
        if unknown:
            print(self.name, "marks the subject does not know:", *unknown)
        self.names, self.use = names, np.array([S.marks.index(k) for k in names])
        self.isw = S.isw[self.use]
        flip = np.array([-1.0, 1.0]) if ref.get("mirror") else np.ones(2)
        at = lambda v: (np.array(v[:2], float) - self.mid) / self.L * flip
        self.o1 = np.array([at(m["marks"][k]) for k in names])
        self.o2 = np.array([at(m["marks"][k][2:4]) if S.isw[S.marks.index(k)] else [0, 0] for k in names])
        self.err = np.array([m["marks"][k][-1] for k in names]) / self.L
        self.blur = S.bl[self.use]
        near = [(S.marks.index(a), S.marks.index(b)) for a, b in m.get("closer", [])]
        self.near = np.array(near, int).reshape(-1, 2)
        mm = ref.get("lens_mm")
        self.c0, self.cs = np.zeros(CAM), np.full(CAM, np.inf)
        self.c0[6], self.cs[6] = (np.log(mm / 18), .04) if mm else (LENS, LENS_S)
        self.cs[7] = .3 if ref.get("wide") else .02
        self.cs[8:] = .5 if ref.get("cropped") else .02

    def look(self, p, q, c, R0):
        """what the subject shows at the marks: [B, rows] in the units of the picture, and the errors belonging to it"""
        S, use = self.S, self.use
        P, X, PE, along = S.see(p, q, c, R0, use)
        f = np.exp(c[:, 6])[:, None]
        px = f / np.maximum(X[..., 2], 1e-3)                # picture units for a metre at the mark
        n = PE[:, :, 0] - PE[:, :, 1]
        ln = np.linalg.norm(n, axis=-1)
        n = n / np.maximum(ln, 1e-9)[..., None]
        d = P - self.o1
        obs = np.abs(((self.o2 - self.o1) * n).sum(-1))
        o = S.iso[use]
        r1 = np.where(self.isw, ln - obs, np.where(o, (d * n).sum(-1), d[..., 0]))
        r2 = np.where(self.isw | o, 0, d[..., 1])
        s = np.sqrt(self.err ** 2 + (self.blur * px * np.where(self.isw, 1 + 8 * along ** 4, 1)) ** 2)
        s = np.where(self.isw & (along > .94), 1e3, s)
        r3 = np.zeros((len(p), 0))
        if len(self.near):
            z = S.see(p, q, c, R0, self.near.ravel())[1][..., 2].reshape(len(p), -1, 2)
            r3 = np.maximum(0, z[..., 0] - z[..., 1]) / (.02 * S.size["value"])
        return np.concatenate([r1, r2, r3], 1), np.concatenate([s, s, np.ones_like(r3)], 1)

    def slopes(self, p, q, c, R0, props=False):
        """leftovers [B, rows] in errors and their slopes over camera, pose (and proportions)"""
        B, nq, np_ = len(q), q.shape[1], p.shape[1]
        n = CAM + nq + (np_ if props else 0)
        h = 1e-5
        rep = lambda a: np.repeat(a, n + 1, 0)
        P, Q, C = rep(p), rep(q), rep(c)
        row = np.arange(B)[:, None] * (n + 1) + np.arange(1, n + 1)
        for k in range(n):
            t, j = (C, k) if k < CAM else (Q, k - CAM) if k < CAM + nq else (P, k - CAM - nq)
            t[row[:, k], j] += h
        r, s = self.look(P, Q, C, rep(R0))
        r = r.reshape(B, n + 1, -1)
        s = s.reshape(B, n + 1, -1)[:, :1]
        return r[:, 0] / s[:, 0], np.swapaxes((r[:, 1:] - r[:, :1]) / s / h, 1, 2), s[:, 0]

    def prior(self, q, c):
        """slope and curvature of what is known beforehand of pose and camera, and its cost"""
        S = self.S
        over = np.maximum(q - S.qhi, 0) + np.minimum(q - S.qlo, 0)
        dq, dc = (q - S.q0) / S.qs, (c - self.c0) / self.cs
        g = np.concatenate([dc / self.cs, dq / S.qs + over * EDGE ** 2], 1)
        H = np.concatenate([np.broadcast_to(1 / self.cs ** 2, c.shape), 1 / S.qs ** 2 + (over != 0) * EDGE ** 2], 1)
        return g, H, (dc ** 2).sum(1) + (dq ** 2).sum(1) + ((over * EDGE) ** 2).sum(1)


def rho(r):
    return K * K * np.log1p(r * r / K / K)


def first_turns(S, ref, n, rng):
    """turns of the camera to begin with, from the words of `view`"""
    dirs = S.js["views"]
    words = [w for w in ref.get("view", "").replace(" ", "-").split("-") if w in dirs]
    v = np.sum([dirs[w] for w in words], 0) if words else np.zeros(3)
    out = []
    for _ in range(n):
        d = v / np.linalg.norm(v) + rng.normal(0, .28, 3) if words else rng.normal(0, 1, 3) * ([1, 1, .3] if S.js.get("upright") else [1, 1, 1])
        d = d / np.linalg.norm(d)
        up = np.array([0, 0, 1.0]) if abs(d[2]) < .95 else np.array([0, 1.0, 0])
        x = np.cross(-d, up)
        x /= np.linalg.norm(x)
        out.append(np.stack([x, np.cross(-d, x), -d]))
    return np.array(out)


def begin(ph, p, q, c, R0):
    """turn in the plane of the picture, size and place that bring the subject nearest to the marks"""
    S = ph.S
    pts = ~ph.isw
    P = S.see(p, q, c, R0, ph.use)[1][:, pts]
    X = P - np.array([0, 0, 1.0]) * np.exp(c[:, 5] + c[:, 6])[:, None, None]
    a, b = X[..., 0] + 1j * X[..., 1], (ph.o1[pts] @ [1, 1j])[None]
    am = a.mean(1, keepdims=True)
    z = ((b - b.mean()) * np.conj(a - am)).sum(1) / (np.abs(a - am) ** 2).sum(1)
    ang = np.angle(z)
    if S.js.get("upright"):
        ang = np.clip(ang, -.5, .5)
    size = np.maximum(np.abs(z), .2 * np.std(b) / np.sqrt((np.abs(a - am) ** 2).mean(1)))
    w = np.zeros((len(q), 3))
    w[:, 2] = ang
    R0 = rot(w) @ R0
    c[:, 5] = -np.log(size)
    o = b.mean() - (size * np.exp(1j * ang)) * am[:, 0]
    c[:, 3], c[:, 4] = o.real, o.imag
    return c, R0


def settle(ph, p, q, c, R0, rounds):
    """camera and pose for fixed proportions, many beginnings at once"""
    B, lam = len(q), np.full(len(q), 1e-2)
    p = np.broadcast_to(p, (B, len(p)))
    cost = None
    for it in range(rounds):
        r, J, s = ph.slopes(p, q, c, R0)
        w = 1 / (1 + r * r / K / K)
        g0, H0, c0 = ph.prior(q, c)
        cost = rho(r).sum(1) + c0
        H = np.einsum("bri,br,brj->bij", J, w, J)
        g = np.einsum("bri,br->bi", J, w * r) + g0
        n = H.shape[1]
        H[:, range(n), range(n)] += H0
        for _ in range(4):
            A = H.copy()
            A[:, range(n), range(n)] *= 1 + lam[:, None]
            A[:, range(n), range(n)] += 1e-9
            d = -np.linalg.solve(A, g[..., None])[..., 0]
            d = np.clip(d, -.6, .6)
            q2, c2 = q + d[:, CAM:], c + d[:, :CAM]
            r2, s2 = ph.look(p, q2, c2, R0)
            k2 = rho(r2 / s).sum(1) + ph.prior(q2, c2)[2]
            ok = k2 < cost
            q, c, cost = np.where(ok[:, None], q2, q), np.where(ok[:, None], c2, c), np.where(ok, k2, cost)
            lam = np.where(ok, lam * .3, lam * 6)
            if ok.mean() > .5:
                break
        R0 = rot(c[:, :3]) @ R0
        c[:, :3] = 0
    r, s = ph.look(p, q, c, R0)
    return q, c, R0, rho(r / s).sum(1) + ph.prior(q, c)[2]


def start(ph, p, rng, n=40, keep=None):
    """many beginnings, the best one goes on"""
    S = ph.S
    q = np.clip(S.q0 + S.qs * rng.normal(0, .8, (n, len(S.q0))), S.qlo, S.qhi)
    c = np.tile(ph.c0, (n, 1))
    R0 = first_turns(S, ph.ref, n, rng)
    c, R0 = begin(ph, np.broadcast_to(p, (n, len(p))), q, c, R0)
    if keep is not None:
        q[0], c[0], R0[0] = keep
    q, c, R0, k = settle(ph, p, q, c, R0, 12)
    b = np.argsort(k)[:6]
    q, c, R0, k = settle(ph, p, q[b], c[b], R0[b], 25)
    i = k.argmin()
    return q[i], c[i], R0[i], k[i]


def known(S, p):
    """what the tables and the known size say about the proportions: slope, curvature, cost"""
    g, H = (p - S.p0) / S.ps ** 2, np.diag(1 / S.ps ** 2)
    cost = (((p - S.p0) / S.ps) ** 2).sum()
    for a, b, s in S.ratio:
        k0 = S.p0[b] / S.p0[a]
        r, j = (p[b] / p[a] / k0 - 1) / s, np.zeros(len(p))
        j[a], j[b] = -p[b] / p[a] ** 2 / k0 / s, 1 / p[a] / k0 / s
        g, H, cost = g + j * r, H + np.outer(j, j), cost + r * r
    j = S.size_m[0] / (.0005 * S.size["value"])
    r = (S.size_c[0] + S.size_m[0] @ p - S.size["value"]) / (.0005 * S.size["value"])
    return g + j * r, H + np.outer(j, j), cost + r * r


def together(S, photos, p, st, rounds=40):
    """proportions, cameras and poses at once; the photos meet only in the proportions"""
    lam, n = 1e-3, CAM + len(S.q0)
    total = lambda p, st, ss: known(S, p)[2] + sum(rho(ph.look(p[None], q[None], c[None], R[None])[0][0] / s).sum() + ph.prior(q[None], c[None])[2][0] for ph, (q, c, R), s in zip(photos, st, ss))
    for it in range(rounds):
        parts, ss = [], []
        g0, H0, k0 = known(S, p)
        A, b = H0.copy(), g0.copy()
        for ph, (q, c, R) in zip(photos, st):
            r, J, s = ph.slopes(p[None], q[None], c[None], R[None], True)
            r, J = r[0], J[0]
            w = 1 / (1 + r * r / K / K)
            gl, Hl, _ = ph.prior(q[None], c[None])
            H, g = J.T @ (w[:, None] * J), J.T @ (w * r)
            H[range(n), range(n)] += Hl[0]
            g[:n] += gl[0]
            parts.append((H, g)), ss.append(s[0])
        cost = total(p, st, ss)
        done = False
        for _ in range(8):
            A, b, back = H0 + np.diag(np.diag(H0)) * lam, g0.copy(), []
            for H, g in parts:
                L = H[:n, :n] + np.diag(np.diag(H[:n, :n])) * lam + np.eye(n) * 1e-9
                X = np.linalg.solve(L, np.c_[H[:n, n:], g[:n]])
                A += H[n:, n:] - H[n:, :n] @ X[:, :-1]
                b += g[n:] - H[n:, :n] @ X[:, -1]
                back.append(X)
            dp = -np.linalg.solve(A, b)
            p2, st2 = p + dp, []
            for (q, c, R), X in zip(st, back):
                d = np.clip(-X[:, -1] - X[:, :-1] @ dp, -.5, .5)
                st2.append((q + d[CAM:], c + d[:CAM], R))
            k2 = total(p2, st2, ss) if (p2 > S.lowest).all() else np.inf
            if k2 < cost:
                p, lam, done = p2, lam * .2, cost - k2 < 1e-4 * cost
                st = [(q, np.r_[np.zeros(3), c[3:]], rot(c[:3]) @ R) for q, c, R in st2]
                break
            lam = lam * 8 + 1e-6
        else:
            break
        if done:
            break
    return p, st


def curvature(S, photos, p, st):
    """what every photo says about the proportions after its own camera and pose are set free: (matrix, slope), leftovers in errors"""
    out, left, n = [], [], CAM + len(S.q0)
    for ph, (q, c, R) in zip(photos, st):
        r, J, s = ph.slopes(p[None], q[None], c[None], R[None], True)
        r, J = r[0], J[0]
        w = 1 / (1 + r * r / K / K)
        gl, Hl, _ = ph.prior(q[None], c[None])
        H, g = J.T @ (w[:, None] * J), J.T @ (w * r)
        H[range(n), range(n)] += Hl[0] + 1e-9
        g[:n] += gl[0]
        X = np.linalg.solve(H[:n, :n], np.c_[H[:n, n:], g[:n]])
        out.append((H[n:, n:] - H[n:, :n] @ X[:, :-1], g[n:] - H[n:, :n] @ X[:, -1], X[:, :-1], np.linalg.inv(H[:n, :n])))
        m = len(ph.names)
        left.append((np.hypot(r[:m], r[m:2 * m]), s[0][:m]))
    return out, left


def fit(S, photos, rounds=2, n=40, seed=1, say=print):
    rng = np.random.default_rng(seed)
    p = S.p0.copy()
    st = [start(ph, p, rng, n) for ph in photos]
    for k in range(rounds):
        p, st = together(S, photos, p, [s[:3] for s in st], 12 if k < rounds - 1 else 40)
        if k < rounds - 1:                                  # with better proportions a better pose may be found
            st = [start(ph, p, rng, n, s) for ph, s in zip(photos, st)]
    info, left = curvature(S, photos, p, st)
    return p, st, info, left


def report(S, photos, p, st, info, left):
    """measures with uncertainty, share of the tables, what each photo alone says"""
    P0 = known(S, p)[1]
    H = P0 + sum(a[0] for a in info)
    Ci = np.linalg.inv(H)
    n = len(info)
    G = np.array([a[1] for a in info])
    M = {}
    for name, e in S.measures.items():
        v = float(S.value(e, p))
        a = np.array([(S.value(e, p + h) - S.value(e, p - h)) / 2e-6 for h in np.eye(len(p)) * 1e-6])
        var = a @ Ci @ a
        if var <= 0:
            continue
        d = Ci @ a / var                                    # how all proportions move when this measure grows by one
        hi = np.array([d @ a[0] @ d for a in info])
        wi = np.array([-d @ a[1] for a in info]) / np.maximum(hi, 1e-12)
        si = 1 / np.sqrt(np.maximum(hi, 1e-12))
        says = hi > .07 * hi.sum()                          # photos that carry a real part of what is known
        between = np.sqrt((G @ Ci @ a) @ (G @ Ci @ a) * n / (n - 1)) if n > 2 else 0
        k = says.sum()
        sp = float(np.sqrt((hi[says] * (wi[says] - np.average(wi[says], weights=hi[says])) ** 2).sum() / hi[says].sum() * k / (k - 1))) if k > 1 else None
        M[name] = dict(value=v, unc=float(max(np.sqrt(var), between)), n=int(k), spread=sp, tables=float(d @ P0 @ d * var), photos={ph.name: [v + float(w), float(s)] for ph, w, s, ok in zip(photos, wi, si, says) if ok})
    for name, e in S.postures.items():                      # the same for every photo: a posture is no proportion, its mean over the photos is what counts
        ph_ = {}
        for ph, (q, c, R), a in zip(photos, st, info):
            f = lambda P, Q: S.posture(e, P, Q)
            v = float(f(p[None], q[None])[0])
            h = 1e-5
            gq = (f(np.tile(p, (len(q), 1)), q + np.eye(len(q)) * h) - v) / h
            gp = (f(p + np.eye(len(p)) * h, np.tile(q, (len(p), 1))) - v) / h
            free = gp - a[2][CAM:].T @ gq
            s = np.sqrt(gq @ a[3][CAM:, CAM:] @ gq + free @ Ci @ free)
            if s < .02 * S.size["value"]:
                ph_[ph.name] = [v, float(s)]
        x = np.array(list(ph_.values())).reshape(-1, 2)
        k = len(x)
        if k:
            sp = float(x[:, 0].std(ddof=1)) if k > 1 else None
            M[name] = dict(value=float(np.average(x[:, 0], weights=x[:, 1] ** -2)), unc=float(max(np.sqrt((x[:, 1] ** 2).mean() / k), (sp or 0) / np.sqrt(k))), n=k, spread=sp, tables=0.0, photos=ph_, posture=True)
        else:
            M[name] = dict(value=None, unc=None, n=0, spread=None, tables=1.0, photos={}, posture=True)
    out = dict(subject=S.js["name"], size=S.size["value"], params=dict(zip(S.pn, p.tolist())), unc=dict(zip(S.pn, np.sqrt(np.diag(Ci)).tolist())), measures=M, photos={})
    for ph, (q, c, R), (r, s) in zip(photos, st, left):
        out["photos"][ph.name] = dict(turn=(rot(c[:3]) @ R).tolist(), camera=c.tolist(), lens_mm=float(18 * np.exp(c[6])), distance=float(np.exp(c[5] + c[6])), half=ph.L, mid=ph.mid.tolist(), pose=dict(zip(S.qn, np.degrees(q).round(2).tolist())), leftover=float(np.sqrt(np.mean(np.minimum(r, 6) ** 2))), marks={k: [round(float(a), 2), round(float(b * ph.L), 2)] for k, a, b in zip(ph.names, r, s)})
    return out


def load(refs, marks):
    refs, marks = json.load(open(refs, encoding="utf8")), json.load(open(marks, encoding="utf8"))
    S = Subject(refs["subject"])
    if refs.get("size"):
        k = refs["size"] / S.size["value"]
        S.p0, S.ps, S.bl, S.size["value"] = S.p0 * k, S.ps * k, S.bl * k, refs["size"]
    return S, [Photo(S, r, marks["photos"][r["name"]]) for r in refs["photos"] if r["name"] in marks["photos"]]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("refs"), ap.add_argument("marks"), ap.add_argument("-o", default="fit.json")
    ap.add_argument("--leave-out", default="", help="names of photos, with commas")
    ap.add_argument("--starts", type=int, default=40, help="beginnings for each photo (more: slower, safer)")
    a = ap.parse_args()
    S, photos = load(a.refs, a.marks)
    photos = [ph for ph in photos if ph.name not in a.leave_out.split(",")]
    res = report(S, photos, *fit(S, photos, n=a.starts))
    json.dump(res, open(a.o, "w"), indent=1)
    for n, m in res["measures"].items():
        if m["value"] is None:
            print("%-38s not measured" % n)
            continue
        print("%-38s %7.1f mm +- %-5.1f %5.2f %% of the size, %d photos%s" % (n, 1000 * m["value"], 1000 * m["unc"], 100 * m["value"] / res["size"], m["n"], "" if m["tables"] < .5 else "   (mostly from the tables: not measured)"))
    for n, d in res["photos"].items():
        bad = sorted(((v[0], k) for k, v in d["marks"].items() if v[0] > 2.5), reverse=True)[:6]
        if d["leftover"] > 1.8:
            print("%-16s DOES NOT FIT: right and left mixed up, a wrong view, another build, or too few beginnings (--starts 100)" % n)
        print("%-16s lens %4.0f mm, %.1f m, leftover %.2f%s" % (n, d["lens_mm"], d["distance"], d["leftover"], "  look again at: " + ", ".join("%s (%.1f)" % (k, v) for v, k in bad) if bad else ""))
