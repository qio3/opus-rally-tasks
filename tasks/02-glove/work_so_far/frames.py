"""python tools/car/glove/frames.py      -> build/glove/frames.npz: where hand and forearm of the right arm are in the poses that were baked for the sleeve (build/car/keys.npz of the first gloves):
on the way to the lever, round it, and in the grips of the film. Fitted as rigid movements of the points that belong to hand and forearm. The left hand of the film is the mirror of the right one."""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), os.path.dirname(HERE), HERE]
from paths import REPO, FILM; sys.path.insert(0, os.path.join(FILM, "scripts"))
OLD = os.environ.get("CAR_BUILD", os.path.join(REPO, "build", "car")); OUT = os.path.join(REPO, "build", "glove")
def rigid(A, B):
    """R, t with B = R A + t"""
    a, b = A.mean(0), B.mean(0); u, _, v = np.linalg.svd((A - a).T @ (B - b)); d = np.sign(np.linalg.det(v.T @ u.T)); R = v.T @ np.diag([1, 1, d]) @ u.T; return R, b - R @ a
if __name__ == "__main__":
    import hand_rig as HR
    HR.B = OLD; s = HR.Rig(); r = s.r; w = r["glove_w"]; K = np.load(os.path.join(OLD, "keys.npz")); hand = np.nonzero(w[:, 1] > .98)[0]; sw = r["suit_w"]; cuff = (sw[:, 8] + sw[:, 7] > .9) & (sw[:, 8] > .35); arm = np.nonzero(cuff)[0]; ext = K["GLOVE_R_ext"].astype(float); lev = K["GLOVE_R_lever"].astype(float); film = K["GLOVE_R"].astype(float); print("points", len(hand), len(arm))
    def frame(h): T = s.solve(h, s.row(s.base, -h)); return T
    T0 = frame(0.0); X0 = ext[17]; o = {}; Y0 = K["SUIT_ext_R"][8].astype(float); SL = K["SUIT_lever"].astype(float); SF = K["suit"].astype(float); print("sleeve weights of forearm 2: max", sw[:, 8].max())
    def pose(X, Y):
        R, t = rigid(X0[hand], X[hand]); Ra, ta = rigid(Y0[arm], Y[arm]); e = np.linalg.norm(X0[hand] @ R.T + t - X[hand], axis=1).max() * 1000; ea = np.linalg.norm(Y0[arm] @ Ra.T + ta - Y[arm], axis=1).max() * 1000
        return R @ T0["H"], R @ T0["wr"] + t, Ra @ T0["Ff"], Ra @ T0["el"] + ta, e, ea
    for name, M, N in (("ext", ext[::2], K["SUIT_ext_R"].astype(float)), ("lever", lev, SL), ("film", film, SF)):
        q = [pose(X, Y) for X, Y in zip(M, N)]; o[name + "_H"] = np.array([a[0] for a in q]); o[name + "_w"] = np.array([a[1] for a in q]); o[name + "_F"] = np.array([a[2] for a in q]); o[name + "_e"] = np.array([a[3] for a in q]); print(name, len(M), "rest of the fit, mm: hand %.2f forearm %.2f" % (max(a[4] for a in q), max(a[5] for a in q)))
    u = np.arange(-85, 131, 10); d = []
    for i, a in enumerate(u): T = frame(-float(a)); d.append((np.linalg.norm(T["wr"] - o["ext_w"][i]) * 1000, np.degrees(np.arccos(np.clip((np.trace(T["H"].T @ o["ext_H"][i]) - 1) / 2, -1, 1))), np.linalg.norm(T["el"] - o["ext_e"][i]) * 1000, np.degrees(np.arccos(np.clip((np.trace(T["Ff"].T @ o["ext_F"][i]) - 1) / 2, -1, 1)))))
    d = np.array(d); print("rig against the baked grips: wrist mm, hand deg, elbow mm, forearm deg (max)", d.max(0).round(2)); np.set_printoptions(precision=3, suppress=True)
    print("codes", K["codes"], "film angles", K["ang"][[0, -1]]); X = (X0 - T0["wr"]) @ T0["H"]; print("old glove in its hand frame: lo", X.min(0), "hi", X.max(0)); Y = (X0 - T0["wr"]) @ T0["Ff"]; print("glove along the forearm from the wrist", Y.min(0), Y.max(0)); o["old"] = X; o["old_w"] = w; o["old_arm"] = (X0 - T0["wr"]) @ T0["Ff"]; o["bend0"] = T0["Ff"].T @ T0["H"]; print("forearm to hand at home\n", o["bend0"]); np.savez(os.path.join(OUT, "frames.npz"), codes=K["codes"], film_ang=K["ang"], palm=r["palm"], wheel=r["wheel"], wheel_c=r["wheel_c"], suit=K["SUIT_ext_R"][8].astype(np.float32), suit_w=r["suit_w"], **o)
