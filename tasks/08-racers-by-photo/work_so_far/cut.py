"""python tools/car/driver/cut.py     after slim.py: takes out of assets/car what the new driver does himself: mesh, poses and light of the suit of the film, its collar; what he wears round his neck (HANS, balaclava) becomes a mesh of its own, "Worn", that goes with his chest when he gets out
The points of Body stay in their order (door.gd, trim.gd), only triangles go. The files of before lie in assets_src/car/first"""
import hashlib, json, os, struct, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(HERE))]
from paths import REPO
A = os.path.join(REPO, "assets", "car"); M = os.path.join(REPO, "build", "car", "mesh"); WORN = ("HANS_ANCHOR_PLATES", "HANS_CLIPS", "HANS_COLLAR", "HANS_PIPING", "HANS_SLOTS", "HANS_YOKE", "HANS_TETHER_STITCH", "NECK"); GONE = ("SUIT_COLLAR",); LOW, HIGH = 9, 16      # rows of the table that held nothing but the suit
G = os.path.join(A, "car.glb"); b = open(G, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); raw = b[28 + n:]; T = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}; C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
if not any(q["name"] == "Suit" for q in j["nodes"]): sys.exit("the suit is out already")
def arr(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; return np.frombuffer(raw, T[a["componentType"]], a["count"] * C[a["type"]], v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], -1), a
out, views, acc, meshes, nodes = b"", [], [], [], []
def put(x, a, **kw):
    global out
    views.append(dict(buffer=0, byteOffset=len(out), byteLength=x.nbytes)); out += x.tobytes(); out += b"\0" * (-len(out) % 4); q = {k: v for k, v in a.items() if k in ("componentType", "type", "normalized", "min", "max")}; acc.append(dict(q, bufferView=len(views) - 1, count=len(x) if C[a["type"]] > 1 else x.size, **kw)); return len(acc) - 1
def add(node, at, idx, prim):
    k = {}
    for name, (x, a) in at.items(): k[name] = put(x, a, **(dict(min=x.min(0).tolist(), max=x.max(0).tolist()) if name == "POSITION" else {}))
    meshes.append(dict(name=node["name"], primitives=[dict(prim, attributes=k, indices=put(idx.astype("<u4"), dict(componentType=5125, type="SCALAR")))])); nodes.append(dict(node, mesh=len(meshes) - 1))
def part(names):
    P = [np.load(os.path.join(M, k + ".npz"), allow_pickle=True) for k in names]; return cKDTree(np.vstack([p["V"][p["T"]].mean(1) for p in P])), cKDTree(np.vstack([p["V"] for p in P])), sum(len(p["T"]) for p in P)
for q in j["nodes"]:
    if q["name"] == "Suit": continue
    p = j["meshes"][q["mesh"]]["primitives"][0]; at = {k: arr(i) for k, i in p["attributes"].items()}; idx = arr(p["indices"])[0].reshape(-1, 3).astype(np.int64)
    if q["name"] in ("Wheel", "PaddleL", "PaddleR"): x = at["TEXCOORD_1"][0].copy(); assert not ((x[:, 1] >= LOW) & (x[:, 1] < HIGH)).any(); x[x[:, 1] >= HIGH, 1] -= HIGH - LOW; at["TEXCOORD_1"] = (x, at["TEXCOORD_1"][1])
    if q["name"] == "Body":
        V = at["POSITION"][0]; F = np.c_[V[:, 0], -V[:, 2], V[:, 1]]; own = {}
        for k, names in (("worn", WORN), ("gone", GONE)):
            tc, tv, cnt = part(names); m = (tc.query(F[idx].mean(1), workers=-1)[0] < 2e-5) & (tv.query(F, workers=-1)[0] < 2e-5)[idx].all(1); own[k] = m; print(k, "triangles", int(m.sum()), "of", cnt)
        w = idx[own["worn"]]; u, inv = np.unique(w, return_inverse=True); add(dict(name="Worn"), {k: (x[u], a) for k, (x, a) in at.items()}, inv.reshape(-1), p); idx = idx[~(own["worn"] | own["gone"])]
    add(q, at, idx.reshape(-1), p)
js = json.dumps(dict(j, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, buffers=[dict(byteLength=len(out))], bufferViews=views, accessors=acc), separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
f = struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(out), 0x004E4942) + out; pj = os.path.join(A, "trim", "parts.json"); t = json.load(open(pj)); was = hashlib.md5(b).hexdigest(); now = hashlib.md5(f).hexdigest(); assert was in t["cars"]
if now not in t["cars"]: t["cars"].append(now); json.dump(t, open(pj, "w"))
open(G, "wb").write(f); print("car.glb %.1f -> %.1f MB" % (len(b) / 1e6, len(f) / 1e6))
L = json.load(open(os.path.join(A, "light.json"))); m = L["move"]; r = m["rows"]; low = 7; X = np.fromfile(os.path.join(A, "light_move.bin"), np.uint32).reshape(m["h"] // r, r, L["w"]); X = np.delete(X, np.s_[LOW - low:HIGH - low], 1); k = HIGH - LOW; X.tofile(os.path.join(A, "light_move.bin")); to = lambda v: (v + low) // r * (r - k) - low
for q in ("diff", "film", "eye"): m[q]["row"] = to(m[q]["row"]); m[q]["lever"] = to(m[q]["lever"])
m["rows"] = r - k; m["h"] = X.shape[0] * X.shape[1]; json.dump(L, open(os.path.join(A, "light.json"), "w")); print("light_move.bin", X.nbytes / 1e6, "MB", {q: m[q]["row"] for q in ("diff", "film", "eye")})
for n_ in ("skins.bin", "skins.json", "bones.bin", "sleeve.bin"): p = os.path.join(A, n_); os.path.exists(p) and os.remove(p)
