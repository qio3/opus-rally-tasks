"""python tools/car/glove/light.py      -> build/glove/light.npz : light round the hands as nine numbers per direction (spherical harmonics up to the second order, film axes) for each of the six pictures of the
surroundings, for every angle of the wheel and for the arm at the lever. Taken from the light baked for the first gloves (assets_src/car/first/light_move.bin): what open leather got there from its direction
(upper expectile, so that creases and what the fist hides do not count; the new glove brings its own shadows)."""
import os, sys, json, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
from paths import REPO
A = os.path.join(REPO, "assets", "car"); FIRST = os.path.join(REPO, "assets_src", "car", "first"); OUT = os.path.join(REPO, "build", "glove")
def sh(n):
    x, y, z = n.T; return np.stack([np.full(len(n), .282095), .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * z * z - 1), 1.092548 * x * z, .546274 * (x * x - y * y)], 1)
def glb(names):
    b = open(os.path.join(FIRST, "car.glb"), "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bi = b[28 + n:]; o = {}
    def acc(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; T = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; s = v.get("byteStride", 0) or np.dtype(T).itemsize * k; off = v.get("byteOffset", 0) + a.get("byteOffset", 0); return np.ndarray((a["count"], k), T, bi, off, (s, np.dtype(T).itemsize)).copy()
    for m in j["meshes"]:
        if m["name"] in names: o[m["name"]] = [{**{k: acc(v) for k, v in p["attributes"].items()}, "I": acc(p["indices"]).reshape(-1, 3)} for p in m["primitives"]]
    return o
if __name__ == "__main__":
    J = json.load(open(os.path.join(FIRST, "light.json"))); S = json.load(open(os.path.join(FIRST, "skins.json"))); W = J["w"]; mv = J["move"]; H = mv["h"]
    raw = np.fromfile(os.path.join(FIRST, "light_move.bin"), np.uint32).reshape(H, W); e = 2.0 ** ((raw >> 27).astype(float) - 24); L = np.stack([(raw & 511) * e, ((raw >> 9) & 511) * e, ((raw >> 18) & 511) * e], -1); sk = np.fromfile(os.path.join(FIRST, "skins.bin"), np.uint16).reshape(-1, S["w"], 4); G = glb(["GloveL", "GloveR"]); R = mv["rows"]; o = {}
    def oct(w): v = w.astype(int); e_ = np.stack([v % 256, v // 256], -1) / 255 * 2 - 1; n = np.concatenate([e_, 1 - np.abs(e_).sum(-1, keepdims=True)], -1); f = n[:, 2] < 0; n[f, :2] = (1 - np.abs(n[f, 1::-1])) * np.where(n[f, :2] >= 0, 1, -1); n /= np.linalg.norm(n, axis=1, keepdims=True); return np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1)
    def fit(N, E, tau=.88):
        B = sh(N); w = np.ones(E.shape); C = np.zeros((9, E.shape[1]))
        for it in range(25):
            for k in range(E.shape[1]): C[:, k] = np.linalg.solve((B * w[:, k:k + 1]).T @ B + 1e-3 * len(B) * np.diag([0] + [.02] * 3 + [.1] * 5), (B * w[:, k:k + 1]).T @ E[:, k])
            w = np.where(E > B @ C, tau, 1 - tau)
        P = B @ C; return C, 1 - np.var(E - P) / np.var(E), np.maximum(E, 0).mean(0), P.mean(0)
    for i, name in enumerate(["GloveL", "GloveR"]):
        p = G[name][0]; print(name, {k: v.shape for k, v in p.items()}); uv2 = p["TEXCOORD_1"]; c = np.floor(uv2 + .5).astype(int); c = np.unique(c, axis=0); b = S["blocks"]["hand"]
        def normals(h): u = h if i == 0 else -h; k = int(round((np.clip(u, -85, 130) + 85) / 5)); return oct(sk[b["row"] + k * b["rows"] + c[:, 1], c[:, 0], 3])
        def light(r): return np.concatenate([L[c[:, 1] + r, c[:, 0]], L[c[:, 1] + r + R, c[:, 0]]], 1)
        for key, d in (("diff", mv["diff"]), ("film", mv["film"]), ("eye", mv["eye"])):
            Q = []; q2 = []
            for a_i, a in enumerate(d["angles"]): C, r2, m, pm = fit(normals(np.clip(a, -70, 70)), light(d["row"] + a_i * 2 * R)); Q.append(C); q2.append(r2)
            o[name + "_" + key] = np.array(Q); print(name, key, "share explained %.2f..%.2f" % (min(q2), max(q2)), "mean light", m.round(2), "fit", pm.round(2))
            if i == 1:
                l = S["blocks"]["lever_h"]; n = oct(sk[l["row"] + 17 * l["rows"] + c[:, 1], c[:, 0], 3]); C, r2, m, pm = fit(n, light(d["lever"])); o["lever_" + key] = C; print("   at the lever %.2f" % r2)
    np.savez(os.path.join(OUT, "light.npz"), angles=np.array(mv["diff"]["angles"]), angles_spec=np.array(mv["eye"]["angles"]), **o)
