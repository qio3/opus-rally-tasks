"""The suit of the film as the game posed it until 25.12.2026 (car.glb Suit, skins.bin, bones.bin, hands.json): points, normals, triangles, colour at any place of the hands. Its light and its fit under the harness go over to the new one."""
import os, sys, json, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
from paths import REPO
A = os.path.join(REPO, "assets", "car"); FIRST = os.environ.get("OLD_CAR", os.path.join(REPO, "assets_src", "car", "first"))      # the files of that time
CX = -.37; MIR = np.array([-1., 1, 1])
def glb(f, node):
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); o = 20 + n + 8; T = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def acc(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = T[a["componentType"]]; c = C[a["type"]]; s = o + v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", 0); w = c * np.dtype(t).itemsize; q = np.frombuffer(b, t, a["count"] * c, s).reshape(-1, c) if st in (0, w) else np.stack([np.frombuffer(b, t, c, s + k * st) for k in range(a["count"])]); return (q / np.iinfo(t).max if a.get("normalized") else q).astype(np.float64 if t == np.float32 or a.get("normalized") else np.int64)
    p = j["meshes"][[x for x in j["nodes"] if x["name"] == node][0]["mesh"]]["primitives"][0]; return {**{k: acc(i) for k, i in p["attributes"].items()}, "tri": acc(p["indices"]).reshape(-1, 3)}
def unoct(w): v = np.round(w).astype(int); e = np.stack([v % 256, v // 256], -1) / 255 * 2 - 1; n = np.c_[e, 1 - np.abs(e).sum(-1)]; m = n[:, 2] < 0; n[m, :2] = (1 - np.abs(n[m][:, 1::-1])) * np.where(n[m, :2] >= 0, 1, -1); return n / np.linalg.norm(n, axis=1, keepdims=True)
def fl(n): p = os.path.join(FIRST, n); return p if os.path.exists(p) else os.path.join(A, n)      # the files as they were
def raw(f): return open(f, "rb").read()
class Old:
    def __init__(s):
        g = glb(fl("car.glb"), "Suit"); s.g = g; s.tri = g["tri"]; s.uv = g["TEXCOORD_0"]; s.c = np.round(g["TEXCOORD_1"]).astype(int); f = fl
        s.j = json.load(open(f("skins.json"))); w, h = s.j["w"], s.j["h"]; s.T = np.frombuffer(raw(f("skins.bin")), np.uint16).reshape(h, w, 4); s.lo = np.array(s.j["lo"]); s.hi = np.array(s.j["hi"]); b = np.frombuffer(raw(f("bones.bin")), np.uint8); n = w * s.j["bone_rows"] * 4; s.id = b[:n].reshape(-1, w, 4)[s.c[:, 1], s.c[:, 0]].astype(int); s.w = b[n:2 * n].reshape(-1, w, 4)[s.c[:, 1], s.c[:, 0]] / 255.; import rig; s.rig = rig.Rig(); s.F = s.c - [0, s.j["suit_row"]]
        s.x0 = np.c_[g["POSITION"][:, 0], -g["POSITION"][:, 2], g["POSITION"][:, 1]]
    def table(s, row): a = s.T[s.F[:, 1] + row, s.F[:, 0]].astype(float); n = unoct(a[:, 3]); return s.lo + a[:, :3] / 65535 * (s.hi - s.lo), np.c_[n[:, 0], -n[:, 2], n[:, 1]]
    def at(s, block, key): i = int(min(key, s.j["blocks"][block]["keys"] - 1.0001)); t = key - i; r = s.j["blocks"][block]; a, b = s.table(r["row"] + i * r["rows"]), s.table(r["row"] + (i + 1) * r["rows"]); return a[0] * (1 - t) + b[0] * t, a[1] * (1 - t) + b[1] * t
    def pose(s, hl=0., hr=0., rig=True, eff=.3):
        """both hands on the rim at these angles (as state.hand_angle), points and normals in the film's axes. rig=False: as baked"""
        key = lambda u: min(u + 85, 210) / 10 + max(u - 125, 0) / 5.001; ul, ur = hl, -hr; L, R = s.at("arm_l", key(ul)), s.at("arm_r", key(ur)); k = np.clip((s.x0[:, 0] + .45) / .16, 0, 1); k = (k * k * (3 - 2 * k))[:, None]; p = L[0] * (1 - k) + R[0] * k; n = L[1] * (1 - k) + R[1] * k
        if not rig: return p, n / np.linalg.norm(n, axis=1, keepdims=True)
        B = []; s.T_ = []; D = np.diag(MIR); c = np.array([2 * CX, 0, 0])
        for u, left in ((ul, True), (ur, False)):
            b, T = s.rig.turn(-u, s.rig.calm(eff)); s.T_.append(T)
            for m in b: B.append(np.c_[D @ m[:, :3] @ D, D @ (m[:, :3] @ c + m[:, 3]) + c] if left else m)
        B = np.array(B)
        q = p * (1 - s.w.sum(1, keepdims=True)); m_ = n * (1 - s.w.sum(1, keepdims=True))
        for i in range(4): M = B[s.id[:, i]]; q += s.w[:, i:i + 1] * (np.einsum("nij,nj->ni", M[:, :, :3], p) + M[:, :, 3]); m_ += s.w[:, i:i + 1] * np.einsum("nij,nj->ni", M[:, :, :3], n)
        return q, m_ / np.linalg.norm(m_, axis=1, keepdims=True)
