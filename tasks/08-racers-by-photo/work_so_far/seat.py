"""The man in the seat: a matrix for every bone from his standing rest to any place of hands and pedals. Python twin of game/car/visual/driver_body.gd (axes of the film; matrices 3 x 4)"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rig import Rig, nrm, frame, rot, twist, REPO, UA, FA, CX
UPPER = .300                                                              # his upper arm; the rig of the hands reckons with UA from the elbow: the shoulder lies further back on the same line, elbow, forearm and glove stay where they are
HIP = np.array([CX, .190, .425]); LEAN = dict(Hips=26., Spine=22., Chest=14., UpperChest=6., Neck=0., Head=0.)
X = np.array([1., 0, 0]); lean = lambda a: rot(X, math.radians(a)); at = lambda R, to, frm: np.c_[R, to - R @ frm]; ap = lambda M, p: p @ M[:, :3].T + M[:, 3]
class Man:
    def __init__(s):
        b = np.load(os.path.join(REPO, "build", "driver", "body.npz")); s.names = b["names"].tolist(); s.H = b["H"]; s.ix = {n: i for i, n in enumerate(s.names)}; s.parent = b["parent"]; s.rig = Rig(); s.feet = json.load(open(os.path.join(REPO, "assets", "car", "feet.json"))); s.trunk = s._trunk(); s.H0 = {}
        for S in ("Right", "Left"):                                          # hand at rest: to the knuckles, to the thumb, out of the back (hand_rest() of the film)
            h = lambda n: s.H[s.ix[S + n]]; w, i, m, p = h("Hand"), h("IndexProximal"), h("MiddleProximal"), h("LittleProximal"); d = nrm((i + p) / 4 + m / 2 - w); u = nrm((i - p) - d * (d @ (i - p))); n = np.cross(d, u); s.H0[S] = np.stack([d, u, n if n @ (h("MiddleDistal") - m) < 0 else -n], 1)
    def _trunk(s):
        h = lambda n: s.H[s.ix[n]]; G = {}; mid = (h("LeftUpperLeg") + h("RightUpperLeg")) / 2; G["Hips"] = at(lean(LEAN["Hips"]), HIP, mid); p = "Hips"
        for n in ("Spine", "Chest", "UpperChest", "Neck", "Head"): G[n] = at(lean(LEAN[n]), ap(G[p], h(n)), h(n)); p = n
        return G
    def arm(s, S, T, G):
        """T: solution of the right arm (rig.py); the left one is mirrored here"""
        left = S == "Left"; D = np.diag([-1., 1, 1]) if left else np.eye(3); c = np.array([2 * CX, 0, 0]) if left else 0; sh, el, wr = (D @ T[k] + c for k in ("sh", "el", "wr")); sh = el + (sh - el) * UPPER / UA; h = lambda n: s.H[s.ix[S + n]]; H = D @ T["H"] @ np.diag([1, 1, 1.]); H0 = s.H0[S]
        if left: H = H @ np.eye(3)                                           # a mirrored frame against a mirrored frame: both left-handed
        rs, re, rw = h("UpperArm"), h("LowerArm"), h("Hand"); n0 = nrm(np.cross(re - rs, rw - re)); n1 = nrm(np.cross(el - sh, wr - el)); Ru = frame(el - sh, n1) @ frame(re - rs, n0).T; Rf = frame(wr - el, n1) @ frame(rw - re, n0).T; Rw = H @ H0.T; e = nrm(rw - re); tw = twist(Rf.T @ Rw, e)
        U = G["UpperChest"]; cl = h("Shoulder"); c0, s0 = ap(U, cl), ap(U, rs); a, b = s0 - c0, sh - c0; ax = np.cross(a, b); an = math.asin(min(1, np.linalg.norm(ax) / np.linalg.norm(a) / np.linalg.norm(b))); Rc = (rot(ax, an) if an > 1e-6 else np.eye(3)) @ U[:, :3]; G[S + "Shoulder"] = at(Rc, c0, cl)
        e0 = nrm(re - rs); roll = twist(Rc.T @ Ru, e0); G[S + "UpperArm"] = at(Ru @ rot(e0, -.55 * roll), sh, rs); G[S + "UpperArmTwist"] = at(Ru @ rot(e0, -.15 * roll), sh, rs); G[S + "LowerArm"] = at(Rf @ rot(e, .15 * tw), el, re); G[S + "LowerArmTwist"] = at(Rf @ rot(e, .65 * tw), el, re); G[S + "Hand"] = at(Rw, wr, rw); s.info = getattr(s, "info", {}); s.info[S] = dict(clavicle=math.degrees(an), roll=math.degrees(roll), twist=math.degrees(tw), sh=sh, el=el, wr=wr, s0=s0, stretch=np.linalg.norm(wr - el) / np.linalg.norm(rw - re))
    def boot(s, S, t):
        """foot and shin over the travel t of its pedal (feet.json: rows of 24 in the game's axes)"""
        tab = np.array(s.feet["R" if S == "Right" else "L"]); x = t * (len(tab) - 1.001); j = int(x); v = tab[j] * (1 - x + j) + tab[j + 1] * (x - j); Q = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]); o = []
        for k in (0, 12): R = v[k:k + 9].reshape(3, 3); o.append(np.c_[Q @ R @ Q.T, Q @ v[k + 9:k + 12]])
        return o
    def leg(s, S, ank, G, knee, foot):
        h = lambda n: s.H[s.ix[S + n]]; rh, rk, ra = h("UpperLeg"), h("LowerLeg"), h("Foot"); hp = ap(G["Hips"], rh); a, b = np.linalg.norm(rk - rh), np.linalg.norm(ra - rk); v = ank - hp; l = np.linalg.norm(v); e = v / l; l2 = min(l, (a + b) * .9995); k = (a * a - b * b + l2 * l2) / (2 * l2); r = math.sqrt(max(a * a - k * k, 1e-9)); u = nrm((knee - hp) - e * (e @ (knee - hp))); kn = hp + e * k + u * r; n = nrm(np.cross(u, e)); n0 = nrm(np.cross(rk - rh, np.array([0, 1., 0]))); n0 = n0 if n0 @ X * (n @ X) > 0 else -n0
        Rt = frame(kn - hp, n) @ frame(rk - rh, n0).T; Rs = frame(ank - kn, n) @ frame(ra - rk, n0).T; roll = twist(G["Hips"][:, :3].T @ Rt, nrm(rk - rh)); G[S + "UpperLeg"] = at(Rt @ rot(nrm(rk - rh), -.5 * roll), hp, rh); G[S + "UpperLegTwist"] = at(Rt, hp, rh); G[S + "LowerLeg"] = at(Rs, kn, rk); G[S + "Foot"] = at(foot, ank, ra); G[S + "Toes"] = G[S + "Foot"]; s.info[S].update(knee=kn, hip=hp, short=l / (a + b))
    def pose(s, hl=0., hr=0., gas=0., brake=0., eff=.3, solved=None):
        G = dict(s.trunk); s.info = {}; ch = s.rig.calm(eff); s.sol = solved or {"Right": s.rig.solve(hr, False, ch), "Left": s.rig.solve(-hl, False, ch)}
        for S in ("Right", "Left"): s.arm(S, s.sol[S], G); s.legs(S, gas if S == "Right" else brake, G)
        return G
    ANK = {"Right": np.array([-.207, .9209, .3212]), "Left": np.array([-.3116, .9168, .3197])}; PITCH = {"Right": 62.2, "Left": 65.1}      # joint and pitch of the race boots as they rest on the pedals (car.glb BootR, BootL: 67 mm before the heel, 86 mm over the sole)
    KNEE = {"Right": np.array([-.145, .570, .610]), "Left": np.array([-.510, .570, .595])}                                                    # knees apart, on both sides of the column
    def legs(s, S, t, G): f, sh = s.boot(S, t); s.leg(S, ap(sh, s.ANK[S]), G, s.KNEE[S], f[:, :3] @ lean(s.PITCH[S]))
    def mats(s, G): M = np.zeros((len(s.names), 3, 4)); M[:, :, :3] = np.eye(3); [M.__setitem__(s.ix[k], v) for k, v in G.items()]; return M
def skin(V, ids, w, M):
    o = np.zeros((len(V), 3)); 
    for k in range(ids.shape[1]): m = M[ids[:, k]]; o += w[:, k:k + 1] * (np.einsum("nij,nj->ni", m[:, :, :3], V) + m[:, :, 3])
    return o
if __name__ == "__main__":
    s = Man(); G = s.pose(); f = lambda v: v.round(3).tolist() if isinstance(v, np.ndarray) else round(float(v), 3)
    for S in ("Right", "Left"): print(S, {k: f(v) for k, v in s.info[S].items()})
    print("head joint", ap(G["Head"], s.H[s.ix["Head"]]).round(3), "eyes at rest 1.68 ->", ap(G["Head"], np.array([0, .12, 1.68])).round(3), "neck", ap(G["Neck"], s.H[s.ix["Neck"]]).round(3))
    for h in (-85, -45, 45, 85, 128): s.pose(h, h if h <= 82 else 82); print(h, {S: {k: f(s.info[S][k]) for k in ("clavicle", "roll", "twist", "stretch")} for S in ("Right", "Left")})
