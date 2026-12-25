"""python tools/car/hand_rig.py arm        -> elbow and tilt of the hand (ELBOW, TILT) into assets/car/hands.json; then the grips are solved again: tools/car/glove/grips.py palm fists spokes blades, pack.py mesh data
python tools/car/hand_rig.py export     -> assets/car/hands.json : joints of the driver's arms, base arm table, the movements of docs/research/hands_motion.json sampled for the game (game/car/visual/driver_rig.gd)
python tools/car/hand_rig.py dofit      -> build/car/hand_fit.npz: the movements limited so that no finger goes through the rim
python tools/car/hand_rig.py test       contact of the glove with the rim over every state, phase and angle (the same mathematics as in the game)
Baked meshes give the hand closed round the rim at every angle (build/car/keys.npz). On top of them runs a light rig: shoulder, elbow, two halves of the forearm, hand and fifteen finger
joints, solved for the pose the movement asks for and for the pose that was baked; the difference turns the mesh. Right hand in the film's axes, the left one is its mirror."""
import sys, os, json, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
from paths import REPO, FILM
import numpy as np
from scipy.interpolate import PchipInterpolator as PI
B = os.path.join(REPO, "build", "car"); UA, FA, RIM, TUBE, STAND, CX = .285, .270, .159, .016, .031, -.37
D_ = json.load(open(os.path.join(REPO, "docs", "research", "hands_motion.json"))); U = np.arange(-85, 131, 5); NP = 41
STATES = {"hold": ["hold"], "pull": ["pull"], "slide": ["slide"], "feed": ["solo_feed"], "fly": ["release", "flight", "land", "settle"]}                                                # the lever has its own baked way
CH = 15 + 8                                                               # 15 finger angles against the grip, back tilt, finger tilt, along the rim, outwards, to the driver (mm), elbow plane, shoulder forward, up (mm)
def film_arm(u): return np.array([15 + .6 * u, 45.0, np.clip(-25 - .8 * u, -45, 20), 0, 0, 0])
# plane of the elbow (degrees about the line from shoulder to wrist, + = in, to the ribs) for the hand u degrees up the rising side: in the onboards of docs/gloves.md hand and forearm are one line,
# the elbow hangs under the wrist and only comes up and out for a hand that goes over the top. The film's elbow (base) stands 0.29 m out at the height of the hub: 30 degrees of kink at 9 and 3
ELBOW = [(-85, 40), (-60, 38), (-30, 33), (0, 24), (20, 13), (45, -6), (75, -29), (100, -44), (130, -60)]
# how far the hand lies along the rim (degrees, 0 = fingers straight over it): 45 where the thumb goes up the spoke; over the top and low down the hand turns back, so that the wrist need not bend sideways.
# Beyond the top (left hand at 1 .. 2 o'clock) it lies as real ones do, one line with the arm; where the other hand comes near, DriverRig.CLOSE turns it on along the rim, out of the way of its thumb
# 25.12.2026: no more than 29. At 45 degrees the rim ran along under the first bone of the index finger, which had to stay straight and alone while the others closed; a power grip has the bar across the roots of all four fingers (docs/gloves.md)
TILT = [(-85, 3), (-65, 12), (-45, 19), (-30, 24), (-15, 27), (0, 28), (30, 29), (45, 28.5), (60, 26.5), (75, 23.5), (90, 21), (110, 19.5), (130, 19)]
# where the rim lies in the hand: by how much it is nearer to the wrist than in the grips the sleeve was baked with (mm across the rim), and how far the palm stands off it more than there
SEAT = [(-85, 8), (-60, 9), (-30, 9.5), (0, 9.5), (45, 8.5), (90, 7), (110, 6), (130, 5)]; OFF = 3.0
def seat(): return np.stack([PI(*zip(*SEAT))(U), np.full(len(U), OFF)], 1)
def straight(base): a = base.copy(); a[:, 1] = PI(*zip(*TILT))(U); a[:, 2] = PI(*zip(*ELBOW))(U); return a
def tables():
    """base = what the meshes were baked with; arm = where the arm is in the game"""
    import lever_hand as LH
    base = np.array([LH.arm_game(float(u)) for u in U]); return base, straight(base)
def curves():
    P = {k: np.array(v, float).reshape(-1) for k, v in D_["pose_deg"].items()}; out = {}
    for name, parts in STATES.items():
        T, V, t0 = [], [], 0.0
        for s in parts:
            S = D_["states"][s]; dur = S["duration_ms"] or 1.0
            for k in S["keys"]:
                t = t0 + k[0] * dur
                if T and abs(t - T[-1]) < 1e-6: continue
                T.append(t); f = P[k[1]] - P["grip"]; f = np.where(f > 0, np.minimum(f, .6), f); V.append(np.r_[f, k[3], k[4], k[5], k[6], k[7], k[8], k[9], k[10]])          # the baked grip lies on the leather: fingers may open, not press into it
            t0 += dur
        T, V = np.array(T), np.array(V); x = np.linspace(0, T[-1], NP); out[name] = dict(ms=T[-1] if len(parts) > 1 or D_["states"][parts[0]]["duration_ms"] else 0, v=np.array([PI(T, V[:, c])(x) for c in range(CH)]).T)
    return out
nrm = lambda v: v / np.linalg.norm(v)
def frame(x, y): x = nrm(x); y = nrm(y - x * (x @ y)); return np.stack([x, y, np.cross(x, y)], 1)
def rot(a, t): a = nrm(a); c, s = math.cos(t), math.sin(t); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
class Rig:
    def __init__(s):
        s.r = np.load(os.path.join(B, "rig_keys.npz")); s.W = s.r["wheel"]; s.C = s.r["wheel_c"]; s.S = s.r["sho_R"]; s.J = s.r["joints"]; s.X = s.r["axes"].copy()
        for q in range(len(U)): j = s.J[q, 4]; s.X[q, 4] = nrm(np.cross(j[1] - j[0], j[2] - j[1]))           # the thumb curls round the other side of the tube, in the plane of its own joints
        import lever_hand as LH; s.clock = 80.0 - LH.HIGHER; s.base, s.arm = tables(); s.cur = curves()
    def at(s, T, h): x = np.clip((-h + 85) / 5, 0, len(U) - 1.001); i = int(x); return T[i] * (1 - (x - i)) + T[i + 1] * (x - i)
    def row(s, T, u): x = np.clip((u + 85) / 5, 0, len(U) - 1.001); i = int(x); return T[i] * (1 - (x - i)) + T[i + 1] * (x - i)
    def solve(s, h, a, ch=None):
        """right arm for the hand angle h, arm row a (back tilt, finger tilt, elbow plane, shoulder in / forward / up), channels 15.. of a movement"""
        c = np.zeros(8) if ch is None else ch[15:]; e1, e2, z = s.W.T; p = math.radians(s.clock + h); er = math.sin(p) * e1 + math.cos(p) * e2; up = -math.cos(p) * e1 + math.sin(p) * e2; b, g = math.radians(a[0] + c[0]), math.radians(a[1] + c[1]); n = math.cos(b) * er + math.sin(b) * z; d = math.cos(g) * (math.sin(b) * er - math.cos(b) * z) + math.sin(g) * up; u = np.cross(n, d); H = np.stack([d, u, n], 1)
        t = math.radians(a[0] - 15); off = c[3] * (er * math.cos(t) + z * math.sin(t)) + c[4] * (z * math.cos(t) - er * math.sin(t))          # the way off the rim turns with the palm: always out of the grip, wherever the hand sits
        Q = s.C + er * RIM - up * c[2] / 1000 + off / 1000; w = Q + n * STAND - H @ s.r["palm"]; sh = s.S + np.array([-a[3], a[4] + c[6], a[5] + c[7]]) / 1000; v = w - sh; L = np.linalg.norm(v); L2 = min(L, (UA + FA) * .999); e = v / L; x = (UA ** 2 - FA ** 2 + L2 ** 2) / (2 * L2); k = math.sqrt(max(UA ** 2 - x * x, 1e-9)); dn = np.array([.35, 0, -1.0]); q = rot(e, math.radians(a[2] + c[5])) @ nrm(dn - e * (dn @ e)); el = sh + e * x + q * k; w = sh + e * L2 if L > L2 else w; nn = nrm(np.cross(el - sh, w - el)); return dict(sh=sh, el=el, wr=w, H=H, Fu=frame(el - sh, nn), Ff=frame(w - el, nn))
    def bones(s, h, ch):
        """transforms (3x4) that take the mesh baked for h to the pose of the movement: shoulder, upper arm, forearm (two halves), hand, then the fingers"""
        u = -h; A, T = s.solve(h, s.row(s.base, u)), s.solve(h, s.row(s.arm, u), ch); tr = lambda R, a, b: np.c_[R, a - R @ b]; Ru, Rf, Rh = T["Fu"] @ A["Fu"].T, T["Ff"] @ A["Ff"].T, T["H"] @ A["H"].T; e = T["Ff"][:, 0]; M = Rh @ Rf.T; q = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / 2; tw = math.atan2(q @ e, (np.trace(M) - 1) / 2)
        o = [tr(np.eye(3), .5 * (T["sh"] - A["sh"]), np.zeros(3)), tr(Ru, T["sh"], A["sh"]), tr(rot(e, .25 * tw) @ Rf, T["el"], A["el"]), tr(rot(e, .70 * tw) @ Rf, T["el"], A["el"]), tr(Rh, T["wr"], A["wr"])]; hand = np.vstack([o[4], [0, 0, 0, 1]])
        Jh, Xh = s.at(s.J, h), s.at(s.X, h)
        for f in range(5):
            m = hand
            for j in range(3): p = A["wr"] + A["H"] @ Jh[f, j]; R = rot(A["H"] @ Xh[f, j], math.radians(ch[f * 3 + j])); m = m @ np.vstack([tr(R, p, p), [0, 0, 0, 1]]); o.append(m[:3])
        return np.array(o), T
def rim_gap(P, W, C):
    q = (P - C) @ W; return np.hypot(np.hypot(q[:, 0], q[:, 1]) - RIM, q[:, 2]) - TUBE
def meshes(step=1):
    K = np.load(os.path.join(B, "keys.npz")); m = {int(a): K["GLOVE_R"][j][::step].astype(float) for j, a in enumerate(K["ang"])}; m.update({-int(u): K["GLOVE_R_ext"][j][::step].astype(float) for j, u in enumerate(K["ext_u"])}); return m
IX = np.r_[3, np.arange(4, 20)]
def fit(s, tol=.0008):
    """how far each finger follows the study's pose without going into the rim: share for the knuckle and for the two outer joints, per movement and phase, and how much further the free hand
    stands off. The little finger of the film's fist lies between palm and rim, it can only open once the hand has lifted"""
    mesh = meshes(6); w = s.r["glove_w"][::6]; hs = [70, 20, -35, -80, -120]; sel = [np.nonzero(w[:, 2 + 3 * f:5 + 3 * f].sum(1) > .02)[0] for f in range(5)]; pal = np.nonzero(w[:, 1] > .5)[0]; g0 = {h: np.minimum(rim_gap(mesh[h], s.W, s.C), 0) for h in hs}
    deep = lambda Y, h, k: max(0.0, -(np.minimum(rim_gap(Y, s.W, s.C), 0) - g0[h][k]).min() - tol) * 1000
    def fingers(v, f, G):
        """cheapest shares of finger f for channels v: deepest point over all angles against the distance from the study"""
        k = sel[f]; W_ = w[k]; c = np.array([[(.9 if a < 1 else .5) * abs(1 - a) + (.9 if b < 1 else .5) * abs(1 - b), a, b] for a in G for b in G]); c = c[np.argsort(c[:, 0])]; D = np.zeros(len(c)); pre = []
        for h in hs: ch = v.copy(); ch[:15] = 0; A = s.solve(h, s.row(s.base, -h)); bo, _ = s.bones(h, ch); X = mesh[h][k]; o = W_[:, 2 + 3 * f:5 + 3 * f]; pre.append((h, A, np.vstack([bo[4], [0, 0, 0, 1]]), X, W_[:, 0:1] * (X @ bo[3, :, :3].T + bo[3, :, 3]) + (1 - W_[:, 0:1] - o.sum(1, keepdims=True)) * (X @ bo[4, :, :3].T + bo[4, :, 3]), o))
        best = 1e9; r = (0, 1, 1)
        for q, (c0, a, b) in enumerate(c):
            if c0 >= best: break
            d = 0
            for h, A, m, X, rest, o in pre:
                Y = rest.copy()
                for j in range(3): p = A["wr"] + A["H"] @ s.at(s.J, h)[f, j]; R = rot(A["H"] @ s.at(s.X, h)[f, j], math.radians(v[f * 3 + j] * (a if j == 0 else b))); m = m @ np.vstack([np.c_[R, p - R @ p], [0, 0, 0, 1]]); Y += o[:, j:j + 1] * (X @ m[:3, :3].T + m[:3, 3])
                d = max(d, deep(Y, h, k))
                if c0 + d >= best: break
            if c0 + d < best: best = c0 + d; r = (d, a, b)
        return best, r
    def shares(v, f, a, b):
        """deepest point of finger f with these shares over all angles, mm"""
        x = v.copy(); x[f * 3] *= a; x[f * 3 + 1:f * 3 + 3] *= b; k = sel[f]; d = 0
        for h in hs: bo, _ = s.bones(h, x); d = max(d, deep(sum(w[k][:, j:j + 1] * (mesh[h][k] @ bo[3 + j, :, :3].T + bo[3 + j, :, 3]) for j in range(17)), h, k))
        return d
    for name, c in s.cur.items():
        V = c["v"].copy(); S = np.ones((NP, 5, 2)); wr = np.ones(NP); up = np.zeros(NP); D = np.zeros(NP); fly = name == "fly"; G = [1.6, 1.3, 1, .75, .5, .25, 0] if fly else [1, .75, .5, .25, 0]
        for i in range(NP):
            for q in (1, .7, .4, 0):                                     # the tilt of the hand first
                ch = V[i].copy(); ch[:15] = 0; ch[15:17] *= q; bad = max(deep(mesh[h][pal] @ s.bones(h, ch)[0][4, :, :3].T + s.bones(h, ch)[0][4, :, 3], h, pal) for h in hs)
                if bad <= 0: break
            wr[i] = q
        wr = smooth(wr); V[:, 15:17] *= wr[:, None]
        free = V[:, 18] + V[:, 19] > .5; blur = lambda x, k=2: np.convolve(np.pad(x, k, mode="edge"), dict([(1, [.25, .5, .25]), (2, [.1, .2, .4, .2, .1])])[k], "valid"); GG = lambda f: G if f < 4 or not fly else [2.6, 2.2, 1.8, 1.4, 1, .6, .3, 0]
        if fly:                                                              # the way of the free hand first: outwards and towards the driver as far as it takes until fingers and thumb have come out from round the rim
            way = np.zeros((NP, 2)); lift = [(a, e) for a in (0, 6, 14, 24) for e in (0, 8, 18, 30)]
            ii = np.nonzero(free)[0]
            for i in ii[::2]:
                top = 1e9
                for a, e in lift:
                    v = V[i].copy(); v[18] = a; v[19] += e; cost = sum(fingers(v, f, GG(f))[0] for f in range(5)) + .05 * e + .03 * abs(a - V[i, 18])
                    if cost < top: top = cost; way[i] = a - V[i, 18], e
            x = np.arange(NP); known = np.r_[np.nonzero(~free)[0], ii[::2]]; known.sort(); way = np.stack([np.interp(x, known, way[known, k]) for k in (0, 1)], 1); V[:, 18] += blur(way[:, 0]); V[:, 19] += blur(way[:, 1]); up[:] = way[:, 1]
        for q in range(2 if fly else 1):                                     # fingers for the way as it is after smoothing; a second time where the smoothing of the fingers led one into the rim
            for i in range(NP):
                for f in range(5):
                    if q == 0: r = fingers(V[i], f, GG(f))[1]; S[i, f] = r[1:]; D[i] = max(D[i], r[0])
            for f in range(5):
                for k in range(2): S[:, f, k] = blur(S[:, f, k], 1)
            if q == 1:
                for i in range(NP):
                    for f in range(5):
                        g = sorted(set([float(S[i, f, 0]), float(S[i, f, 1])] + list(GG(f))), key=lambda a: abs(a - S[i, f, 0])); d0 = shares(V[i], f, *S[i, f])
                        if d0 > .8: r = fingers(V[i], f, g)[1]; S[i, f] = r[1:]
        for f in range(5): V[:, f * 3] *= S[:, f, 0]; V[:, f * 3 + 1:f * 3 + 3] *= S[:, f, 1:2]
        c["v"] = V; print(name, "tilt kept %.2f, stands off %.1f mm further, deepest left %.1f mm (mean %.2f)" % (wr.mean(), up.max(), D.max(), D.mean()), "fingers", [tuple(float(x) for x in S[:, f].mean(0).round(2)) for f in range(5)], flush=True)
def smooth(x): e = np.r_[x[0], x, x[-1]]; y = np.minimum(np.minimum(e[:-2], e[1:-1]), e[2:]); e = np.r_[y[0], y, y[-1]]; return e[:-2] * .25 + e[1:-1] * .5 + e[2:] * .25
def fitted():
    s = Rig(); f = os.path.join(B, "hand_fit.npz")
    for k, v in np.load(f).items(): s.cur[k]["v"] = v
    return s
def dofit(): s = Rig(); fit(s); np.savez(os.path.join(B, "hand_fit.npz"), **{k: c["v"] for k, c in s.cur.items()})
def test():
    """every state, 41 phases, every 10 degrees of the hand: deepest point of the glove in the rim beyond the baked grip (that one touches without entering), and how far the pads of palm and fingers
    get off the leather"""
    s = fitted(); mesh = meshes(10); w = s.r["glove_w"][::10]; fb = w.argmax(1); print("wrist of the rig against the film's rig, mm %.3f, elbow %.3f" % (np.linalg.norm(s.solve(0, s.row(s.base, 0))["wr"] - s.r["check_wr"]) * 1000, np.linalg.norm(s.solve(0, s.row(s.base, 0))["el"] - s.r["check_el"]) * 1000)); pad = [fb == 1] + [(fb >= 2 + 3 * f) & (fb < 5 + 3 * f) for f in range(5)]
    for name, c in s.cur.items():
        worst, where, cnt, far, off, offmax = 0, None, [], 0, [], np.zeros(6); part = range(NP) if name not in ("hold", "pull") else range(16 if name == "hold" else 0, NP)
        for h in range(-130, 86, 10):
            X = mesh[h]; g0 = np.minimum(rim_gap(X, s.W, s.C), 0)
            for i in part:
                b, T = s.bones(h, c["v"][i]); D = b[IX]; Y = np.einsum("nk,kij,nj->ni", w, D[:, :, :3], X) + w @ D[:, :, 3]; g = rim_gap(Y, s.W, s.C); d = np.minimum(g, 0) - g0; m = d.min() * 1000; far = max(far, np.linalg.norm(T["wr"] - T["sh"])); cnt.append((d < -.001).mean()); q = np.array([max(0, g[p].min()) for p in pad]) * 1000; off.append(np.sort(q)[2]); offmax = np.maximum(offmax, q)
                if m < worst: worst, where = m, (h, round(i / (NP - 1), 2))
        print("%-5s deepest %.2f mm at (hand, phase) %s, poses with more than 0.3 %% of the points below 1 mm: %.1f %%, third closest pad off the rim: mean %.2f max %.2f mm, reach %.3f of %.3f m, pads max (palm, index .. little, thumb) %s" % (name, worst, where, 100 * (np.array(cnt) > .003).mean(), np.mean(off), np.max(off), far, UA + FA, offmax.round(1).tolist()))
def stretch(names=None, step=20):
    """edges of the glove in every movement against the baked grip: longer than 1.25 times and by more than 2 mm = the skin tears into webs"""
    s = fitted(); K = np.load(os.path.join(B, "keys.npz")); w = s.r["glove_w"]; F = np.load(os.path.join(FILM, "assets", "driver", "final.npz"))["GLOVE_R|F"].astype(int); e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; lab = s.r["glove_l"]; import glove_skin; e = e[~(glove_skin.apart(lab[e[:, 0]], lab[e[:, 1]]) | (np.abs(w[e[:, 0]] - w[e[:, 1]]).sum(1) / 2 > .35))]; mesh = meshes(); fb = w.argmax(1); nm = ["forearm", "hand"] + [a + str(j) for a in ("index", "middle", "ring", "little", "thumb") for j in (1, 2, 3)]; worst = {}
    for name in names or s.cur:
        V = s.cur[name]["v"]; top, bad, at, pairs = 0, 0, None, {}
        for h in range(-130, 86, step):
            X = mesh[h // 5 * 5]; L0 = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1)
            for i in range(0, NP, 2):
                b, T = s.bones(h // 5 * 5, V[i]); D = b[IX]; Y = np.einsum("nk,kij,nj->ni", w, D[:, :, :3], X) + w @ D[:, :, 3]; L = np.linalg.norm(Y[e[:, 0]] - Y[e[:, 1]], axis=1); q = (L > L0 * 1.25) & (L - L0 > .002); n = int(q.sum()); m = (L - L0)[q].max() * 1000 if n else 0
                for a, c in zip(fb[e[q, 0]], fb[e[q, 1]]): k = tuple(sorted((nm[a], nm[c]))); pairs[k] = pairs.get(k, 0) + 1
                bad = max(bad, n)
                if m > top: top, at = m, (h, round(i / (NP - 1), 2))
        print("%-5s edges over 1.25 and 2 mm: at most %d of %d, longest gain %.1f mm at (hand, phase) %s, between %s" % (name, bad, len(e), top, at, sorted(pairs.items(), key=lambda x: -x[1])[:5]))
def arm():
    """only the table of the arm in assets/car/hands.json, without the baked poses"""
    f = os.path.join(REPO, "assets", "car", "hands.json"); o = json.load(open(f)); o["arm"] = straight(np.array(o["base"])).round(4).tolist(); o["seat"] = seat().round(3).tolist(); json.dump(o, open(f, "w")); print("hands.json: elbow", o["arm"][17], "at home")
def export():
    s = fitted(); r = s.r; o = dict(clock=s.clock, joints=s.J.round(5).reshape(-1).tolist(), axes=s.X.round(4).reshape(-1).tolist(), palm=r["palm"].round(6).tolist(), shoulder=s.S.round(6).tolist(), wheel=s.W.round(7).tolist(), wheel_c=s.C.round(6).tolist(), spoke_u=np.load(os.path.join(B, "spokes.npz"))["u"].tolist(), spokes=np.load(os.path.join(B, "spokes.npz"))["d"].round(1).reshape(-1).tolist(), least=np.load(os.path.join(B, "spokes.npz"))["least"].round(1).reshape(-1).tolist(), u0=-85, du=5, base=s.base.round(4).tolist(), arm=s.arm.round(4).tolist(), seat=seat().round(3).tolist(), samples=NP, moves={k: dict(ms=v["ms"], v=v["v"].round(4).tolist()) for k, v in s.cur.items()}, note="docs/car.md, tools/car/hand_rig.py")
    json.dump(o, open(os.path.join(REPO, "assets", "car", "hands.json"), "w")); print("hands.json", os.path.getsize(os.path.join(REPO, "assets", "car", "hands.json")) // 1024, "KB", {k: v["ms"] for k, v in s.cur.items()})
if __name__ == "__main__":
    sys.path.insert(0, os.path.join(FILM, "scripts")); [globals()[a]() for a in sys.argv[1:]]
