"""python tools/car/driver/measure.py     the driver of before and now in numbers: thickness of the arms along their bones, width of the shoulders, elbows (docs/driver.md)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from body import nrm
def across(P, a, b, t, sel, half=.006):
    """tape round the points at a + t (b - a), and the widest and the narrowest width there, mm"""
    from scipy.spatial import ConvexHull
    x = nrm(b - a); o = a + t * (b - a); r = P - o; m = sel & (np.abs(r @ x) < half) & (np.linalg.norm(r, axis=1) < .13); u = nrm(np.cross(x, [0, 0, 1.])); v = np.cross(x, u); q = np.c_[r[m] @ u, r[m] @ v]
    if len(q) < 6: return (0, 0, 0)
    h = ConvexHull(q); s = q[h.vertices]; g = np.linalg.norm(np.diff(np.r_[s, s[:1]], axis=0), axis=1).sum(); d = np.array([np.ptp(s @ [np.cos(k), np.sin(k)]) for k in np.linspace(0, np.pi, 60)]); return tuple(np.round(1000 * np.array([g, d.max(), d.min()])).astype(int).tolist())
def film_cuff(P, w, e, back):
    """the sleeve behind the glove as skin.gdshader drew it until 25.12.2026"""
    x = nrm(e - w); r = P - w; h = r @ x; r = r - np.outer(h, x); l = np.maximum(np.linalg.norm(r, axis=1), .001); sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (b - a) * t; ic = 1 - sm(.108, .190, h); u, v = sm(.030, .088, h), sm(.093, .110, h); ex, ey = mix(mix(.022, .0345, u), .0400, v), mix(mix(.019, .0262, u), .0326, v); up = nrm(back - x * (back @ x)); c = r @ up / l; room = 1 / np.sqrt((1 - c * c) / ex ** 2 + c * c / ey ** 2); to = mix(l, room * (.92 + .08 * np.minimum(l, .06) / .045), ic); return w + np.outer(np.maximum(h, mix(.012, .040, ic)), x) + r / l[:, None] * to[:, None]
def seen(P, a, b, t, sel, cam):
    """width in the picture of a camera at cam, as an angle over the distance of the knuckles: mm at 1 m"""
    o = a + t * (b - a); x = nrm(b - a); r = P[sel] - o; m = np.abs(r @ x) < .008; d = P[sel][m] - cam; side = nrm(np.cross(x, o - cam)); f = nrm(o - cam); return 1000 * np.ptp((d @ side) / (d @ f)) if m.sum() > 5 else 0
if __name__ == "__main__":
    import old, seat, importlib.util; sp = importlib.util.spec_from_file_location("sleeves", os.path.join(HERE, "clear.py")); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C); from build import V, o, q, s as man, share, OUT; CAM = np.array([.1849, -.2153, 1.1943]); EYE = np.array([-.37, .20, 1.135]); O = old.Old(); D = np.load(OUT + "/seated.npz")["D"]
    for hr in (0, -60):
        P, N = O.pose(0, hr); R = O.T_[1]; w = O.w; fore = sum(w[:, i] * np.isin(O.id[:, i], (7, 8, 9)) for i in range(4)); arm = sum(w[:, i] * (O.id[:, i] == 6) for i in range(4)); Pf = np.where((fore > .25)[:, None], film_cuff(P, R["wr"], R["el"], R["H"][:, 2]), P)
        G = man.pose(0, hr); inf = man.info["Right"]; Q = seat.skin(V + D, o, q, man.mats(G)); j = share("RightLowerArm", "RightHand") > .5; ja = share("RightUpperArm") > .5; Q[j] = C.cuff(Q[j], inf["wr"], inf["el"], man.sol["Right"]["H"][:, 2]); f = lambda A, s0, s1, t, sel: across(A, s0, s1, t, sel)
        print("right hand at", hr); FAm = 270.
        for mm in (105, 120, 140, 170, 200, 240): print("  %3d mm behind the wrist: before %s  now %s   seen from the eyes %.0f -> %.0f, from the cabin camera %.0f -> %.0f" % (mm, f(Pf, R["wr"], R["el"], mm / FAm, fore > .5), f(Q, inf["wr"], inf["el"], mm / FAm, j), seen(Pf, R["wr"], R["el"], mm / FAm, fore > .5, EYE), seen(Q, inf["wr"], inf["el"], mm / FAm, j, EYE), seen(Pf, R["wr"], R["el"], mm / FAm, fore > .5, CAM), seen(Q, inf["wr"], inf["el"], mm / FAm, j, CAM)))
        for t in (.3, .5, .7): print("  upper arm %.1f: before %s  now %s" % (t, f(P, R["sh"], R["el"], t, arm > .5), f(Q, inf["sh"], inf["el"], t, ja)))
        if hr == 0:
            print("bones before: upper arm %.0f, forearm %.0f; now %.0f, %.0f; elbow bent to %.0f degrees" % (1000 * np.linalg.norm(R["sh"] - R["el"]), 1000 * np.linalg.norm(R["wr"] - R["el"]), 1000 * np.linalg.norm(inf["sh"] - inf["el"]), 1000 * np.linalg.norm(inf["wr"] - inf["el"]), np.degrees(np.arccos(nrm(R["sh"] - R["el"]) @ nrm(R["wr"] - R["el"])))))
            m = (P[:, 2] > .80) & (P[:, 1] < .30); n = (Q[:, 2] > .80) & (Q[:, 1] < .30); print("across both shoulders: before %.0f, now %.0f; helmet 244 (visor 260)" % (1000 * np.ptp(P[m][:, 0]), 1000 * np.ptp(Q[n][:, 0])))
            for z in (.60, .75, .85): a, b = P[(np.abs(P[:, 2] - z) < .01) & (P[:, 1] < .33) & (np.maximum(fore, arm) < .3)], Q[(np.abs(Q[:, 2] - z) < .01) & (Q[:, 1] < .33) & (share("Arm") < .3)]; print("  trunk at z %.2f: before %.0f x %.0f, now %.0f x %.0f" % (z, *(1000 * np.ptp(a[:, :2], axis=0)), *(1000 * np.ptp(b[:, :2], axis=0))))
