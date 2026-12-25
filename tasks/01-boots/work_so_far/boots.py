"""python tools/car/boots.py     -> build/car/new/BOOT_<part>_<R|L>.npz (car space, pedals at rest; W = share of the shin bone per point), build/car/new/boots_high.npz
Race boots after the numbers of footwork.py: one sculpted upper that hugs foot and ankle, wrapped rubber sole (its underside is the curve the pedals are solved with), tongue, laces through eyelets,
strap over the instep and round the ankle. Built for the right foot in its own frame (x to the right, f along the sole, u up, origin ankle joint), the left one is the mirror."""
import sys, os, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
from paths import REPO
import numpy as np
from scipy.interpolate import PchipInterpolator as PI
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
from footwork import *
OUT = os.path.join(REPO, "build", "car", "new"); os.makedirs(OUT, exist_ok=True); REL = math.radians(84.0); SD = np.array([math.cos(REL), math.sin(REL)])          # direction of the shin in the plane f u the boot is built with
ST = np.array([-.068, -.060, -.045, -.020, .020, .060, .100, .135, .165, .190, .210, .2235])
WR = PI(ST, [.010, .0205, .0285, .0325, .0325, .0355, .0420, .0455, .0430, .0360, .0250, .0065]); WL = PI(ST, [.010, .0205, .0280, .0310, .0275, .0275, .0360, .0430, .0435, .0395, .0310, .0130])     # outline of the foot: outer, inner side
TOPU = PI([-.068, -.05, .0, .03, .06, .10, .135, .165, .190, .210, .2235], [-.030, .010, .030, .026, .006, -.018, -.0335, -.0415, -.0465, -.0535, -.0680]); BASE_U = -.0815
def body(x, f, u):
    """implicit upper: < 0 inside, about metres"""
    ff = np.clip(f, ST[0], ST[-1]); wr, wl = WR(ff), WL(ff); cx = (wr - wl) / 2; w = (wr + wl) / 2 - .0015; t = TOPU(ff); h = (t - BASE_U); v = np.clip((u - BASE_U) / h, -.3, 1.6); nar = 1 - .30 * np.clip(v, 0, 1) ** 1.6; a = np.abs(x - cx * (1 - .5 * np.clip(v, 0, 1))) / (w * nar); q = (a ** 2.6 + np.clip(v, 0, 2) ** 3.0) ** (1 / 2.8); d = (q - 1) * np.minimum(w, h * .6); d = np.maximum(d, BASE_U - u); d = np.maximum(d, np.maximum(ST[0] - f, f - ST[-1]))
    s = f * SD[0] + u * SD[1]; c = -(f * SD[1] - u * SD[0]) * -1.0; sf = np.clip(s, -.06, .125); hx = np.interp(sf, [-.06, -.02, .02, .05, .08, .125], [.030, .0345, .0345, .0320, .0330, .0365]); hf = np.interp(sf, [-.06, -.02, .02, .05, .08, .125], [.045, .0480, .0455, .0410, .0400, .0425]); cf = np.interp(sf, [-.06, -.02, .02, .05, .08, .125], [-.010, -.006, .000, .002, .002, .000]); e = (np.sqrt((x / hx) ** 2 + ((c - cf) / hf) ** 2) - 1) * np.minimum(hx, hf); e = np.maximum(e, np.maximum(-.055 - s, s - .118)); k = .016; hh = np.clip(.5 + .5 * (e - d) / k, 0, 1); r = e * (1 - hh) + d * hh - k * hh * (1 - hh)
    crease = .0011 * np.exp(-((f - .098 - .18 * np.abs(x)) / .006) ** 2) * (u > -.05) + .0012 * np.exp(-((f - .112 - .15 * np.abs(x)) / .005) ** 2) * (u > -.05)                 # the ball bends: two folds
    ribs = .0011 * np.sin(s * 2 * math.pi / .0085) * np.exp(-((s - .030) / .022) ** 2) * np.clip((-c - .020) / .012, 0, 1)                                                            # flex zone over the heel
    return r + crease + ribs
def surf(P, D, n=60, far=.12):
    """from inside points P along D to the surface"""
    lo, hi = np.zeros(len(P)), np.full(len(P), far)
    for _ in range(40): m = (lo + hi) / 2; q = P + D * m[:, None]; ins = body(*q.T) < 0; lo, hi = np.where(ins, m, lo), np.where(ins, hi, m)
    return P + D * lo[:, None]
def grad(P, h=4e-4): g = np.stack([body(*(P + np.eye(3)[i] * h).T) - body(*(P - np.eye(3)[i] * h).T) for i in range(3)], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)
def grid(G, closed_v=False):
    r, c = G.shape[:2]; i = np.arange(r * c).reshape(r, c); j = np.roll(i, -1, 1) if closed_v else i[:, 1:]; a = i if closed_v else i[:, :-1]; return np.concatenate([np.stack([a[:-1], j[:-1], j[1:]], -1).reshape(-1, 3), np.stack([a[:-1], j[1:], a[1:]], -1).reshape(-1, 3)])
def tube(P, r, n=6, up=None):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = grad(P) if up is None else np.tile(up, (len(P), 1)); N -= T * (N * T).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); B = np.cross(T, N); a = np.linspace(0, 2 * np.pi, n, endpoint=False); return (P[:, None] + (N[:, None] * np.cos(a)[None, :, None] * .8 + B[:, None] * np.sin(a)[None, :, None]) * r).reshape(-1, 3), grid(np.zeros((len(P), n, 3)), True)
def normals(V, T):
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T[:, c], fn) for c in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-20)
def join(L): V, T, n = [], [], 0; [(V.append(v), T.append(t + n)) for v, t in L if True]; o = 0; T2 = []; [T2.append(t + o_) for (v, t), o_ in zip(L, np.cumsum([0] + [len(v) for v, _ in L[:-1]]))]; return np.vstack([v for v, _ in L]), np.vstack(T2)
def turn_out(V, T):
    """closed or open piece: faces away from the boot"""
    c = V[T].mean(1); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); return T if (fn * grad(c)).sum() > 0 else T[:, ::-1]
P = {}
# upper
lo, hi, h = np.array([-.058, -.080, -.095]), np.array([.058, .235, .135]), .0016; ax = [np.arange(lo[i], hi[i], h) for i in range(3)]; X, F, U = np.meshgrid(*ax, indexing="ij"); D = gaussian_filter(body(X, F, U).astype(np.float32), .8); V, T, _, _ = marching_cubes(D, 0.0, spacing=(h,) * 3); V = V + lo; g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T if (g * grad(V[T].mean(1))).sum() > 0 else T[:, ::-1]; P["UPPER"] = (V, T); print("upper", len(T))
# sole: wrapped rim, underside = footwork.sole, heel rounded with HEEL_R
a = np.linspace(0, 2 * np.pi, 120, endpoint=False); fs = np.r_[-.0665 + .0 * a[:0]]; f_ = np.concatenate([np.linspace(ST[0], ST[-1], 60), np.linspace(ST[-1], ST[0], 60)[1:-1]]); sd = np.r_[np.ones(60), -np.ones(58)]; w_ = np.where(sd > 0, WR(f_), -WL(f_)); ring = np.stack([w_, f_], 1); d = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); nn = np.stack([d[:, 1], -d[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn = nn if (nn * (ring - ring.mean(0))).sum() > 0 else -nn
def under(f): f = np.asarray(f, float); r = HEEL_R; k = np.clip((HEEL_F - f) / r, 0, .995); return np.where(f < HEEL_F, HEEL_U - r * np.sqrt(1 - k * k), sole(f))
rows = []
for off, t in ((-.004, 0.0), (.0004, .0), (.0016, .12), (.0018, .5), (.0010, .62), (.0018, .74), (.0018, .93), (.0006, 1.0)):            # t: 0 underside .. 1 upper edge; a groove runs round
    q = ring + nn * off; ub = under(np.clip(q[:, 1], -.0679, .2235)); ut = BASE_U + .0035 + .010 * np.clip((-.045 - q[:, 1]) / .02, 0, 1) + .006 * np.clip((q[:, 1] - .195) / .03, 0, 1); rows.append(np.stack([q[:, 0], q[:, 1], ub + (ut - ub) * t], 1))
inner = [np.stack([ring[:, 0] * k, HEEL_F * (1 - k) * 0 + .075 + (ring[:, 1] - .075) * k, under(.075 + (ring[:, 1] - .075) * k)], 1) for k in (.0, .35, .65, .85)]; G = np.array(inner + rows); P["SOLE"] = (G.reshape(-1, 3), grid(G, True)); v, t = P["SOLE"]; c = v[t].mean(1); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); P["SOLE"] = (v, t if (fn * (c - [0, .075, -.05])).sum() > 0 else t[:, ::-1])
# instep: line of the tongue on the surface, lace rows
def over(f, x): p = np.stack([np.asarray(x, float), np.asarray(f, float), np.full(len(np.atleast_1d(f)), -.055)], 1); dr = np.array([0, -.22, .975]); return surf(p, np.tile(dr, (len(p), 1)), far=.16)
fr = np.linspace(.128, .080, 6); tong = np.array([over(np.linspace(.142, .022, 26), np.full(26, x)) for x in np.linspace(-.0135, .0135, 7)]); n_ = grad(tong.reshape(-1, 3)).reshape(tong.shape); bulge = .0020 * np.sqrt(np.clip(1 - (np.linspace(-1, 1, 7)) ** 2, 0, 1))[:, None, None]; G = tong + n_ * (bulge - .0004); P["TONGUE"] = (G.reshape(-1, 3), turn_out(G.reshape(-1, 3), grid(G)))
L = []; E = []
for i, f0 in enumerate(fr):
    hw = .0165 + .0015 * i / 5; pr, pl = over([f0], [hw])[0], over([f0], [-hw])[0]
    for p in (pr, pl):
        n = grad(p[None])[0]; t1 = np.cross(n, [0, 1, 0]); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); a = np.linspace(0, 2 * np.pi, 10, endpoint=False); G = np.array([[p + n * h_ + (t1 * math.cos(q) + t2 * math.sin(q)) * r_ for q in a] for r_, h_ in ((.0044, -.0002), (.0036, .0009), (.0022, .0008), (.0017, -.0006))]); E.append((G.reshape(-1, 3), turn_out(G.reshape(-1, 3), grid(G, True))))
    if i + 1 < len(fr):
        for s_ in (1, -1): k = np.linspace(0, 1, 13); xs = s_ * hw * (1 - 2 * k); q = over(f0 + (fr[i + 1] - f0) * k, xs); q = q + grad(q) * (.0022 + .0012 * np.sin(np.pi * k) + (.0022 * np.exp(-((k - .5) / .13) ** 2) if s_ > 0 else 0))[:, None]; q[0] -= grad(q[:1])[0] * .0028; q[-1] -= grad(q[-1:])[0] * .0028; v, t = tube(q, .00165, 6); L.append((v, turn_out(v, t)))
P["LACES"] = join(L); P["EYELETS"] = join(E)
# straps: around a section, from the sole over the top to the sole; the end lies on it
def strap(f0, u0, dirn, w, t0, t1, th=.0022, n=46, s0=None):
    """band on the surface: rays from a point of the section, turning from t0 to t1; dirn: direction along the band's width"""
    ang = np.linspace(t0, t1, n); rowsG = []; dirn = np.array([0, dirn[0], dirn[1]]); per = np.cross([1, 0, 0], dirn)
    for j, o in enumerate(np.linspace(-w / 2, w / 2, 6)): c = np.array([0, f0, u0]) + dirn * o; D = np.array([np.array([1.0, 0, 0]) * math.cos(q) + per * math.sin(q) for q in ang]); rowsG.append(surf(np.tile(c, (n, 1)), D, far=.13))
    G = np.array(rowsG); N = grad(G.reshape(-1, 3)).reshape(G.shape)
    for _ in range(3): G[:, 1:-1] = .5 * G[:, 1:-1] + .25 * (G[:, 2:] + G[:, :-2])
    top = G + N * th; edge0, edge1 = G[:1] - N[:1] * .0004, G[-1:] - N[-1:] * .0004; A_ = np.concatenate([edge0, top[:1] - dirn * .0002, top, top[-1:] + dirn * .0002, edge1]); return A_.reshape(-1, 3), grid(A_)
v1 = strap(.052, -.046, (.80, -.60), .032, -.25, math.pi + .25); v2 = strap(.052, -.046, (.80, -.60), .0285, .15, 1.95, .0040, 26); s2 = strap(-.002 + SD[0] * .052, SD[1] * .052, tuple(SD), .026, -math.pi + .02, math.pi - .02, .0022, 64); s3 = strap(-.002 + SD[0] * .052, SD[1] * .052, tuple(SD), .0225, -.35, 1.75, .0040, 26)
P["STRAPS"] = join([(v, turn_out(v, t)) for v, t in (v1, v2, s2, s3)])
def wshin(V): s = V[:, 1] * SD[0] + V[:, 2] * SD[1]; k = np.clip((s + .022) / .070, 0, 1); return k * k * (3 - 2 * k)
def bones(S, t):
    """rotation and place of foot and shin for pedal travel t: x' = R x + p, from the frame of the boot (x, f, u) to the car"""
    phi, A, K = leg(S, t); f, u = axes(phi); Rf = np.stack([[1, 0, 0], [0, *f], [0, *u]], 1); z = (K - A) / np.linalg.norm(K - A); x = np.array([1.0, 0, 0]); x -= z * (x @ z); x /= np.linalg.norm(x); Rs = np.stack([x, -np.cross(x, z) * -1 if False else np.cross(z, x), z], 1); B0 = np.stack([[1, 0, 0], [0, SD[1], -SD[0]], [0, SD[0], SD[1]]], 1); return (Rf, A), (Rs @ B0.T, A)
def pose(V, W, S, t): (Rf, a), (Rs, b) = bones(S, t); return (V @ Rf.T + a) * (1 - W[:, None]) + (V @ Rs.T + b) * W[:, None]
if __name__ == "__main__":
    for S, m in (("R", 1), ("L", -1)):
        for k, (V, T) in P.items():
            V2 = V * [m, 1, 1]; T2 = T if m > 0 else T[:, ::-1]; W = wshin(V2); X_ = pose(V2, W, S, 0.0); N = normals(X_, T2); np.savez(os.path.join(OUT, "BOOT_%s_%s.npz" % (k, S)), V=X_.astype(np.float32), T=T2.astype(np.int32), N=N[T2].astype(np.float32), W=W.astype(np.float32), local=V2.astype(np.float32)); print(S, k, len(T), X_.min(0).round(3), X_.max(0).round(3))
