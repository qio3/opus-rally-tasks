"""python tools/bl.py tools/car/driver/low.py [mesh] [bake]     build/driver/high.npz -> low.npz (points for the game, picture coordinates, weights) and bake_nor.exr, bake_at.exr (place on the model of Tripo), bake_out.exr (its normal), bake_ao.exr
The sleeves and shoulders, which one sees from 0.3 m, keep their points; seat, back and shins lie in the dark or behind something"""
import bpy, sys, os, bmesh, math, numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); B = os.path.join(R, "build", "driver"); a = sys.argv[sys.argv.index("--") + 1:]; SIZE = 4096
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
b = np.load(B + "/body.npz"); names = b["names"].tolist(); H = b["H"]; ix = {n: i for i, n in enumerate(names)}; h = np.load(B + "/high.npz"); C = bpy.context.scene.collection
ARM = [ix[S + k] for S in ("Right", "Left") for k in ("UpperArm", "UpperArmTwist", "LowerArm", "LowerArmTwist", "Hand")]; LEG = [ix[S + k] for S in ("Right", "Left") for k in ("UpperLeg", "UpperLegTwist", "LowerLeg", "Foot")]
def mesh(n, V, T):
    m = bpy.data.meshes.new(n); m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); m.loops.add(len(T) * 3); m.loops.foreach_set("vertex_index", T.astype(np.int32).ravel()); m.polygons.add(len(T)); m.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32)); m.update(calc_edges=True); m.validate(); m.shade_smooth(); o = bpy.data.objects.new(n, m); C.objects.link(o); return o
def co(m, k="co"): v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get(k, v); return v.reshape(-1, 3)
def faces(m): t = np.empty(len(m.polygons) * 3, np.int32); m.polygons.foreach_get("vertices", t); return t.reshape(-1, 3)
def active(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
full = h["full"].astype(np.float32)
if "mesh" in a:
    V = h["V"]; o = mesh("all", V, h["tri"]); active(o); d = o.modifiers.new("d", "DECIMATE"); d.ratio = 200000 / len(h["tri"]); d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); P, T = co(o.data), faces(o.data); bpy.data.objects.remove(o)
    from mathutils.kdtree import KDTree
    kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); fw = np.array([full[kd.find(p)[1]] for p in P])[T].mean(1); c = P[T].mean(1); arm = fw[:, ARM].sum(1); leg = fw[:, LEG].sum(1); part = np.where(arm > .35, 0, np.where(leg > .5, 2, np.where((c[:, 1] > .03) | (c[:, 2] > 1.38), 1, 3))); parts = []
    for k, n in enumerate((25000, 9000, 9500, 3500)):                         # every part by itself; the points between two parts keep still (weight 0 of the group), so they meet again
        t = T[part == k]; own, t2 = np.unique(t, return_inverse=True); other = np.zeros(len(P), bool); other[np.unique(T[part != k])] = True; q = mesh("p%d" % k, P[own], t2.reshape(-1, 3)); g = q.vertex_groups.new(name="d"); free = np.nonzero(~other[own])[0]; g.add(free.tolist(), 1.0, "REPLACE"); active(q); d = q.modifiers.new("d", "DECIMATE"); d.ratio = n / len(t); d.vertex_group = "d"; d.vertex_group_factor = 1; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); q.vertex_groups.clear(); parts.append(q); print("PRINT part", k, len(t), "->", len(q.data.polygons))
    bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = parts[0]; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); print("PRINT open edges", sum(1 for e in bm.edges if len(e.link_faces) != 2)); bm.to_mesh(o.data); o.data.shade_smooth(); m = o.data; P = co(m); T = faces(m); print("PRINT low", len(P), len(T))
    # weights from the nearest points of the high one
    w = np.zeros((len(P), len(names)), np.float32)
    for i, p in enumerate(P): w[i] = sum(full[j] / (d + 1e-4) for _, j, d in kd.find_n(p, 4))
    w /= w.sum(1, keepdims=True); c = P[T].mean(1); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); ar = np.linalg.norm(n, axis=1, keepdims=True); n /= np.maximum(ar, 1e-12); fw = w[T].mean(1); side = c[:, 0] > 0
    print("PRINT triangles: arms", int((fw[:, ARM].sum(1) > .5).sum()), "legs", int((fw[:, LEG].sum(1) > .5).sum()))
    # islands: each arm and leg one tube with a cut underneath, trunk in front and behind, what lies inside the openings apart
    lab = np.zeros(len(T), int); ang = np.zeros(len(T)); E = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; E.sort(1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); f = np.tile(np.arange(len(T)), 3); o_ = np.argsort(inv, kind="stable"); si, sf = inv[o_], f[o_]; k = np.nonzero(si[1:] == si[:-1])[0]; pair = np.stack([sf[k], sf[k + 1]], 1); pe = si[k]
    def tube(sel, chain, ref, code):
        """angle round a chain of bones, 0 = ref"""
        J = [H[ix[j]] for j in chain]; best = np.full(len(T), 9e9); A = np.zeros(len(T)); out = np.zeros(len(T))
        for p, q in zip(J, J[1:]):
            x = (q - p) / np.linalg.norm(q - p); t = np.clip((c - p) @ x / np.linalg.norm(q - p), -.6, 1.6); r = c - p - np.outer(t * np.linalg.norm(q - p), x); d = np.linalg.norm(c - p - np.outer(np.clip(t, 0, 1) * np.linalg.norm(q - p), x), axis=1); e = ref - x * (ref @ x); e /= np.linalg.norm(e); g = np.cross(x, e); m = d < best; best[m] = d[m]; A[m] = np.arctan2(r @ g, r @ e)[m]; rn = r / np.maximum(d, 1e-6)[:, None]; out[m] = (n * rn).sum(1)[m]
        lab[sel] = np.where(out[sel] < -.45, code + 1, code); ang[sel] = A[sel]
    for i, S in enumerate(("Right", "Left")):
        arm = [ix[S + k] for k in ("UpperArm", "UpperArmTwist", "LowerArm", "LowerArmTwist", "Hand")]; leg = [ix[S + k] for k in ("UpperLeg", "UpperLegTwist", "LowerLeg", "Foot")]; sg = 1 if i == 0 else -1; hand = 2 * H[ix[S + "Hand"]] - H[ix[S + "LowerArm"]]; H_ = H
        J = [H[ix[S + "UpperArm"]], H[ix[S + "LowerArm"]], H[ix[S + "Hand"]]]; tip = J[1] - (J[0] + J[2]) / 2; ref = -tip / np.linalg.norm(tip); tube(fw[:, arm].sum(1) > .5, [S + "UpperArm", S + "LowerArm", S + "Hand"], ref, 10 + 4 * i); tube(fw[:, leg].sum(1) > .5, [S + "UpperLeg", S + "LowerLeg", S + "Foot"], np.array([sg * .6, .8, 0]), 30 + 4 * i)
    body = lab == 0; mid = np.interp(c[:, 2], np.linspace(.85, 1.65, 33), [np.mean([c[body & (np.abs(c[:, 2] - z) < .03), 1].min(initial=.1), c[body & (np.abs(c[:, 2] - z) < .03), 1].max(initial=-.1)]) for z in np.linspace(.85, 1.65, 33)]); lab[body] = np.where(c[body, 1] > mid[body], 1, 2); ax = c.copy(); ax[:, 0] = 0; ax[:, 1] = np.interp(c[:, 2], [1.45, 1.62], [0, .03]); r = c - np.c_[ax[:, :2], c[:, 2]]; inside = body & (c[:, 2] > 1.44) & ((n * r).sum(1) / np.maximum(np.linalg.norm(r, axis=1), 1e-6) < -.35); lab[inside] = 3
    for _ in range(14):                                                      # single triangles go with their neighbours
        cnt = {k: np.zeros(len(T)) for k in np.unique(lab)}
        for k in cnt: np.add.at(cnt[k], pair[:, 0], lab[pair[:, 1]] == k); np.add.at(cnt[k], pair[:, 1], lab[pair[:, 0]] == k); cnt[k] += 1.01 * (lab == k)
        ks = np.array(list(cnt)); lab = ks[np.argmax(np.stack([cnt[k] for k in ks]), 0)]
    cut = lab[pair[:, 0]] != lab[pair[:, 1]]; seam = {tuple(e) for e in u[pe[cut]]}; import heapq
    va = np.zeros(len(P)); va2 = np.zeros(len(P)); n_ = np.zeros(len(P)); [(np.add.at(va, T[:, k], np.cos(ang)), np.add.at(va2, T[:, k], np.sin(ang)), np.add.at(n_, T[:, k], 1)) for k in range(3)]; off = np.abs(np.arctan2(-va2, -va)); edge = lambda x, y: np.unique(u[pe[cut & (((lab[pair[:, 0]] == x) & np.isin(lab[pair[:, 1]], y)) | ((lab[pair[:, 1]] == x) & np.isin(lab[pair[:, 0]], y)))]])
    for L in (10, 14, 30, 34):                                               # one cut along every tube, on the side that looks to the seat
        t = np.unique(E[np.tile(lab == L, 3)], axis=0); l = np.linalg.norm(P[t[:, 0]] - P[t[:, 1]], axis=1) * (1 + 6 * (off[t].mean(1)) ** 2); nb = {}; [(nb.setdefault(int(x), []).append((int(y), z)), nb.setdefault(int(y), []).append((int(x), z))) for (x, y), z in zip(t, l)]; A, Z = edge(L, [L + 1]), edge(L, [1, 2]); st = int(A[np.argmin(off[A])]); d = {st: 0.}; pr = {}; hp = [(0., st)]
        while hp:
            z, x = heapq.heappop(hp)
            if z <= d[x]:
                for y, q in nb.get(x, ()):
                    if z + q < d.get(y, 1e9): d[y] = z + q; pr[y] = x; heapq.heappush(hp, (z + q, y))
        v = min((int(q) for q in Z), key=lambda q: d.get(q, 1e9)); k = 0
        while v != st: seam.add(tuple(sorted((int(v), int(pr[v]))))); v = pr[v]; k += 1
        print("PRINT cut", L, k, "edges")
    print("PRINT seams", len(seam), {int(k): int((lab == k).sum()) for k in np.unique(lab)})
    for e in m.edges: e.use_seam = tuple(sorted(e.vertices)) in seam
    m.uv_layers.new(name="UVMap"); active(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", iterations=60, margin=.002); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT"); uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2)
    k = np.where((lab >= 10) & (lab < 20), 1.75, np.where(lab == 1, 1.0, np.where(lab == 2, .8, np.where(lab >= 30, .85, .8)))); k = np.where((lab % 2 == 1) & (lab >= 10) | (lab == 3), .45, k); m.uv_layers[0].data.foreach_set("uv", (uv * k[:, None, None]).astype(np.float32).ravel()); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.0022, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT"); m.uv_layers[0].data.foreach_get("uv", uv.reshape(-1)); uv = uv.reshape(-1, 3, 2)
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; ua = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]); d = np.sqrt(ua / np.maximum(ar[:, 0], 1e-12)) * SIZE / 1000; arm = (lab >= 10) & (lab < 20) & (lab % 2 == 0); print("PRINT texels per mm: arms %.2f, front %.2f, legs %.2f; filled %.2f" % (np.median(d[arm]), np.median(d[lab == 1]), np.median(d[lab >= 30]), ua.sum() / 2))
    np.savez(B + "/low_raw.npz", V=P, tri=T, uv=uv, w=w, lab=lab)
if "bake" in a:
    z = np.load(B + "/low_raw.npz"); lo = mesh("low", z["V"], z["tri"]); lo.data.uv_layers.new(name="UVMap"); lo.data.uv_layers[0].data.foreach_set("uv", z["uv"].ravel()); lo.data.calc_tangents(uvmap="UVMap"); n3 = len(lo.data.loops); g = lambda k, d: (lambda q: (lo.data.loops.foreach_get(k, q), q.reshape(n3, -1))[1])(np.empty(n3 * d, np.float32)); np.savez(B + "/loops.npz", normal=g("normal", 3), tangent=g("tangent", 3), sign=g("bitangent_sign", 1)); hi = mesh("high", h["V"], h["tri"]); r = np.load(B + "/raw.npz"); at = r["V"]; at = at - [(at[:, 0].min() + at[:, 0].max()) / 2, 0, at[:, 2].min()]; rm = mesh("raw", at, r["tri"]); rn = co(rm.data, "normal"); bpy.data.objects.remove(rm)
    for k, v in (("at", at + [.5, .5, 0]), ("out", rn * .5 + .5)): l = hi.data.attributes.new(k, "FLOAT_VECTOR", "POINT"); l.data.foreach_set("vector", v.astype(np.float32).ravel())
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "GPU"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]; mh = bpy.data.materials.new("h"); mh.use_nodes = True; t = mh.node_tree; at_ = t.nodes.new("ShaderNodeAttribute"); em = t.nodes.new("ShaderNodeEmission"); t.links.new(at_.outputs["Vector"], em.inputs[0]); hi.data.materials.append(mh); ml = bpy.data.materials.new("l"); ml.use_nodes = True; im = ml.node_tree.nodes.new("ShaderNodeTexImage"); ml.node_tree.nodes.active = im; lo.data.materials.append(ml); bpy.ops.object.select_all(action="DESELECT"); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    def bake(name, kind, size, spp, **kw):
        i = bpy.data.images.new(name, size, size, float_buffer=True, alpha=False); i.colorspace_settings.name = "Non-Color"; im.image = i; s.cycles.samples = spp; bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.012, max_ray_distance=.03, margin=10, margin_type="EXTEND", **kw); np.save(B + "/" + name + ".npy", np.array(i.pixels, np.float32).reshape(size, size, 4)[::-1, :, :3].astype(np.float16)); print("PRINT baked", name)
    bake("bake_nor", "NORMAL", SIZE, 4); surf = [l for l in t.links if l.to_socket.name == "Surface"][0]; bs = surf.from_socket; outn = surf.to_node; bpy.context.scene.world = bpy.data.worlds.new("w")
    t.links.new(em.outputs[0], outn.inputs["Surface"]); at_.attribute_name = "at"; bake("bake_at", "EMIT", SIZE, 1); at_.attribute_name = "out"; bake("bake_out", "EMIT", SIZE, 1); t.links.new(bs, outn.inputs["Surface"]); s.world.light_settings.distance = .06; bake("bake_ao", "AO", 2048, 64)
