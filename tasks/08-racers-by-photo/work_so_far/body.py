"""python tools/car/driver/body.py        -> build/driver/body.npz: a man of 1.80 m and 80 kg, standing, arms 45 degrees down: skin, bones, weights; prints his measures beside those of 92 real men (docs/driver.md)
Base: MakeHuman mesh, targets, rig and weights (CC0, assets_src/car/driver/makehuman). Lengths and girths are then brought to the mean of the men between 1.78 and 1.82 m and 78 and 82 kg in ANSUR II.
Axes of the film: x right, y forward, z up, metres, feet on z = 0, middle of the body on x = 0. L is the driver's left (-x)."""
import os, sys, json, math
import numpy as np
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from paths import REPO
MH = os.path.join(REPO, "assets_src", "car", "driver", "makehuman"); OUT = os.path.join(REPO, "build", "driver"); os.makedirs(OUT, exist_ok=True)
nrm = lambda v: np.asarray(v, float) / np.linalg.norm(v, axis=-1, keepdims=True)
TARGETS = (("caucasian-male-young", 1.0), ("universal-male-young-maxmuscle-averageweight", .15))
# bones of the game: Godot's humanoid names, with one or two more bones along arm and thigh that share the twist
SIDE = {"R": "Right", "L": "Left"}
def table():
    """name -> (parent, joint of MakeHuman at its head, MakeHuman bones whose skin it carries)"""
    T = {"Hips": (None, "root", ["root", "pelvis.L", "pelvis.R"]), "Spine": ("Hips", "spine05", ["spine05", "spine04"]), "Chest": ("Spine", "spine03", ["spine03"]), "UpperChest": ("Chest", "spine02", ["spine02", "spine01", "breast.L", "breast.R"]), "Neck": ("UpperChest", "neck01", ["neck01", "neck02"]), "Head": ("Neck", "neck03", ["neck03", "head"])}
    for S, n in SIDE.items():
        T[n + "Shoulder"] = ("UpperChest", "clavicle." + S, ["clavicle." + S, "shoulder01." + S]); T[n + "UpperArm"] = (n + "Shoulder", "upperarm01." + S, ["upperarm01." + S]); T[n + "UpperArmTwist"] = (n + "UpperArm", "upperarm02." + S, ["upperarm02." + S]); T[n + "LowerArm"] = (n + "UpperArm", "lowerarm01." + S, ["lowerarm01." + S]); T[n + "LowerArmTwist"] = (n + "LowerArm", "lowerarm02." + S, ["lowerarm02." + S]); T[n + "Hand"] = (n + "LowerArm", "wrist." + S, ["wrist." + S] + [f"metacarpal{k}.{S}" for k in range(1, 5)])
        for f, g in zip((1, 2, 3, 4, 5), ("Thumb", "Index", "Middle", "Ring", "Little")):
            for j, p in enumerate(("Metacarpal", "Proximal", "Distal") if f == 1 else ("Proximal", "Intermediate", "Distal")): T[n + g + p] = (n + "Hand" if j == 0 else n + g + (("Metacarpal", "Proximal") if f == 1 else ("Proximal", "Intermediate"))[j - 1], f"finger{f}-{j + 1}.{S}", [f"finger{f}-{j + 1}.{S}"])
        T[n + "UpperLeg"] = ("Hips", "upperleg01." + S, ["upperleg01." + S]); T[n + "UpperLegTwist"] = (n + "UpperLeg", "upperleg02." + S, ["upperleg02." + S]); T[n + "LowerLeg"] = (n + "UpperLeg", "lowerleg01." + S, ["lowerleg01." + S, "lowerleg02." + S]); T[n + "Foot"] = (n + "LowerLeg", "foot." + S, ["foot." + S]); T[n + "Toes"] = (n + "Foot", "toe1-1." + S, [f"toe{k}-{j}.{S}" for k in range(1, 6) for j in range(1, 4)])
    return T
def load():
    V, F, cur = [], [], None
    for l in open(os.path.join(MH, "base.obj")):
        if l.startswith("v "): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith("g "): cur = l.split()[1]
        elif l.startswith("f ") and cur == "body": F.append([int(t.split("/")[0]) - 1 for t in l.split()[1:]])
    V = np.array(V)
    for n, w in TARGETS:
        for l in open(os.path.join(MH, n + ".target")):
            if l[0] != "#" and l.strip(): a = l.split(); V[int(a[0])] += w * np.array([float(t) for t in a[1:4]])
    V = np.c_[-V[:, 0], V[:, 2], V[:, 1]] * .1; sk = json.load(open(os.path.join(MH, "default.mhskel"))); W = json.load(open(os.path.join(MH, "default_weights.mhw")))["weights"]; J = {k: V[v].mean(0) for k, v in sk["joints"].items()}; B = {k: (J[b["head"]], J[b["tail"]], b["parent"]) for k, b in sk["bones"].items()}
    F = np.array([f if len(f) == 4 else f + f[2:3] for f in F]); used = np.unique(F); T = table(); names = list(T); col = {m: i for i, n in enumerate(names) for m in T[n][2]}; w = np.zeros((len(V), len(names)))
    for k, l in W.items():
        m = k
        while m not in col: m = B[m][2] or "root"
        l = np.array(l); np.add.at(w[:, col[m]], l[:, 0].astype(int), l[:, 1])
    w[w.sum(1) == 0, 0] = 1; w /= w.sum(1, keepdims=True); lo = V[used, 2].min(); V[:, 2] -= lo; H = np.array([B[T[n][1]][0] - [0, 0, lo] for n in names]); return V, F, used, names, T, w, H
EDGES = None
def girth(V, o, x, sel, wide=False):
    """length of the tape round the skin where the plane through o across the axis x cuts it (widest and narrowest width with it)"""
    global EDGES
    if EDGES is None: f = load()[1]; e = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]]; e.sort(1); e = np.unique(e, axis=0); EDGES = e[e[:, 0] != e[:, 1]]
    x = nrm(x); r = (V - o) @ x; e = EDGES[sel[EDGES].all(1)]; e = e[(r[e[:, 0]] > 0) != (r[e[:, 1]] > 0)]; t = r[e[:, 0]] / (r[e[:, 0]] - r[e[:, 1]]); p = V[e[:, 0]] * (1 - t)[:, None] + V[e[:, 1]] * t[:, None] - o; a = nrm(np.cross(x, [0, 1, 0] if abs(x[1]) < .9 else [1, 0, 0])); b = np.cross(x, a); q = np.c_[p @ a, p @ b]
    if len(q) < 4: return (0, 0, 0) if wide else 0
    h = ConvexHull(q); s = q[h.vertices]; g = np.linalg.norm(np.diff(np.r_[s, s[:1]], axis=0), axis=1).sum()
    if not wide: return g
    t = np.linspace(0, np.pi, 60); d = np.array([np.ptp(s @ [np.cos(u), np.sin(u)]) for u in t]); return g, d.max(), d.min()
# girths of the 92 men (ANSUR II, mm) and where the tape lies: bone, share of its length. Arms: the study tapes them flexed and tensed; relaxed they are some 5 % less (ours)
LIMB = {"UpperArm": [(.0, None), (.3, 338), (.5, 330), (.7, 312), (1., None)], "LowerArm": [(.0, None), (.18, 296), (.35, 270), (.6, 222), (.8, 184), (1., 172)], "UpperLeg": [(.0, None), (.14, 600), (.5, 520), (.85, 400), (1., None)], "LowerLeg": [(.0, None), (.28, 380), (.6, 290), (.88, 224), (1., None)]}
TORSO = [(.90, 991), (1.06, 889), (1.30, 1016), (1.52, None), (1.575, 386)]
LENGTH = {"UpperArm": .300, "LowerArm": .270}                              # shoulder joint to elbow: acromion to radiale 342 less the 40 mm the joint lies under the acromion; elbow to wrist: the forearm the gloves were made for (radiale to stylion 273)
def seg(V, a, b): d = b - a; l2 = d @ d; t = (V - a) @ d / l2; return t, V - a - np.outer(t, d)
def build():
    V, F, used, names, T, w, H = load(); ix = {n: i for i, n in enumerate(names)}; s = 1.797 / V[used, 2].max(); V *= s; H *= s; on = np.zeros(len(V), bool); on[used] = True; up = lambda S, *k: [ix[S + n] for n in k]
    for S in ("Right", "Left"):                                             # lengths of the arm: everything behind a joint moves along with it
        for a, b, l in (("UpperArm", "LowerArm", LENGTH["UpperArm"]), ("LowerArm", "Hand", LENGTH["LowerArm"])):
            A, B = H[ix[S + a]].copy(), H[ix[S + b]].copy(); d = (B - A) * (l / np.linalg.norm(B - A) - 1); side = V[:, 0] * (1 if S == "Right" else -1) > 0; t = np.clip(seg(V, A, B)[0], 0, 1); arm = w[:, [i for i, n in enumerate(names) if n.startswith(S) and any(k in n for k in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]].sum(1); V += np.outer(t * arm * side, d); own = [i for i, n in enumerate(names) if n.startswith(S) and any(k in n for k in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]; th = np.clip(seg(H, A, B)[0], 0, 1); H[own] += np.outer(th[own], d)
    lab = w.argmax(1)
    for S in ("Right", "Left"):
        for k, nxt, more in (("UpperArm", "LowerArm", ("UpperArm", "UpperArmTwist")), ("LowerArm", "Hand", ("LowerArm", "LowerArmTwist")), ("UpperLeg", "LowerLeg", ("UpperLeg", "UpperLegTwist")), ("LowerLeg", "Foot", ("LowerLeg",))):
            A, B = H[ix[S + k]], H[ix[S + nxt]]; near = on & np.isin(lab, up(S, *more, nxt, "UpperArm" if k == "LowerArm" else k, "UpperArmTwist" if k == "LowerArm" else k)); x, y = [], []
            for t, g in LIMB[k]: now = girth(V, A + t * (B - A), B - A, near); x.append(t); y.append(1.0 if g is None or now == 0 else g / 1000 / now)
            y = [y[1] ** .5 if LIMB[k][0][1] is None else y[0]] + y[1:]; y[-1] = y[-2] ** .5 if LIMB[k][-1][1] is None else y[-1]; t, r = seg(V, A, B); f = np.interp(t, x, y); share = w[:, up(S, *more)].sum(1); V += r * ((f - 1) * share)[:, None]
    z = V[:, 2]; tor = on & np.isin(lab, [ix[k] for k in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "RightShoulder", "LeftUpperLeg", "RightUpperLeg")]); x, y = [], []
    for h, g in TORSO: now = girth(V, np.array([0, 0, h]), np.array([0, 0, 1.]), tor); x.append(h); y.append(1. if g is None else g / 1000 / now)
    f = np.interp(z, x, y); f = np.where(z < .90, 1 + (y[0] - 1) * np.clip((z - .80) / .1, 0, 1), f); f = np.where(z > 1.60, 1, f); share = w[:, [ix[k] for k in ("Hips", "Spine", "Chest", "UpperChest", "Neck")]].sum(1); mid = np.array([0, .0]); V[:, :2] += (V[:, :2] - mid) * ((f - 1) * share)[:, None]
    return V, F, used, names, T, w, H
if __name__ == "__main__":
    V, F, used, names, T, w, H = build(); ix = {n: i for i, n in enumerate(names)}; lab = w.argmax(1); on = np.zeros(len(V), bool); on[used] = True; part = lambda *n: on & np.isin(lab, [ix[k] for k in n]); mm = lambda v: int(round(1000 * v))
    print("height", mm(V[used, 2].max()), "shoulder joints", mm(np.linalg.norm(H[ix["LeftUpperArm"]] - H[ix["RightUpperArm"]])))
    for k, nxt, more in (("RightUpperArm", "RightLowerArm", ("RightUpperArm", "RightUpperArmTwist", "RightLowerArm")), ("RightLowerArm", "RightHand", ("RightLowerArm", "RightLowerArmTwist", "RightHand")), ("RightUpperLeg", "RightLowerLeg", ("RightUpperLeg", "RightUpperLegTwist", "RightLowerLeg")), ("RightLowerLeg", "RightFoot", ("RightLowerLeg",))):
        A, B = H[ix[k]], H[ix[nxt]]; print(k, mm(np.linalg.norm(B - A)), [(t, *map(mm, girth(V, A + t * (B - A), B - A, part(*more), True))) for t, g in LIMB[k[5:]] if g])
    print("torso", [(z, *map(mm, girth(V, np.array([0, 0, z]), np.array([0, 0, 1.]), part("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "RightShoulder", "LeftUpperLeg", "RightUpperLeg"), True))) for z, g in TORSO if g])
    re = np.full(len(V), -1); re[used] = np.arange(len(used)); f = re[F]; tri = np.r_[f[:, :3], f[:, [0, 2, 3]]]; tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    np.savez(os.path.join(OUT, "body.npz"), V=V[used], tri=tri, w=w[used], H=H, names=np.array(names), parent=np.array([names.index(T[n][0]) if T[n][0] else -1 for n in names]))
