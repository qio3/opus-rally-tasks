"""python tools/bl.py --cpu tools/car/pedal_box.py     -> build/car/new/<part>.npz (V, T, N per corner; film axes, pedals at rest)
Floor mounted race pedal box after the numbers of footwork.py: milled side plates on a base plate, pivot shaft, three arms with drilled pads (flared holes), levers below the pivot that
work master cylinders lying under the heel plate, balance bar, braided lines to fittings in the toe board, foot rest. Every part is bolted or runs into the next one."""
import sys, os, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
from paths import REPO
import bpy, numpy as np
from mathutils import Matrix, Vector
from footwork import *
OUT = os.path.join(REPO, "build", "car", "new"); os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
S = bpy.context.scene; parts = {}
def keep(name, o): parts.setdefault(name, []).append(o); return o
def frame(o, x, y, z=None): x, y = Vector(x).normalized(), Vector(y).normalized(); n = x.cross(y); return Matrix((x, y, n)).transposed().to_4x4() if False else Matrix([[x[i], y[i], n[i], o[i]] for i in range(3)] + [[0, 0, 0, 1]])
def plate(name, outline, holes, M, thick, bev=.0006, res=5):
    """flat plate with holes: outline and circles in the plane x y of M, thickness along its z, centred"""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = thick / 2 - bev; c.bevel_depth = bev; c.bevel_resolution = 1; c.offset = -bev
    def spline(P): s = c.splines.new("POLY"); s.points.add(len(P) - 1); [setattr(s.points[i], "co", (p[0], p[1], 0, 1)) for i, p in enumerate(P)]; s.use_cyclic_u = True
    spline(outline)
    for h in holes:
        if len(h) == 3 and not hasattr(h[0], "__len__"): n = max(10, min(18, int(h[2] * 2000))); spline([(h[0] + h[2] * math.cos(2 * math.pi * k / n), h[1] - h[2] * math.sin(2 * math.pi * k / n)) for k in range(n)])
        else: spline(h)
    o = bpy.data.objects.new(name, c); S.collection.objects.link(o); o.matrix_world = M; return keep(name, o)
def rnd(P, r, n=4):
    """polygon with rounded corners"""
    P = [np.array(p, float) for p in P]; o = []; r = r if hasattr(r, "__len__") else [r] * len(P)
    for i, c in enumerate(P):
        a, b = P[i - 1] - c, P[(i + 1) % len(P)] - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; h = math.acos(np.clip(a @ b, -1, 1)) / 2; t = min(r[i] / math.tan(h), la * .49, lb * .49); w = math.sin(h); p0, p1 = c + a * t, c + b * t
        for u in np.linspace(0, 1, n): k = (1 - u) ** 2 + 2 * w * u * (1 - u) + u * u; o.append(((1 - u) ** 2 * p0 + 2 * w * u * (1 - u) * c + u * u * p1) / k)
    return o
def lathe(name, prof, o, d, n=20, caps=True):
    """body of revolution: prof = (radius, place along d)"""
    d = Vector(d).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); V, F = [], []
    for r, h in prof:
        for k in range(n): a = 2 * math.pi * k / n; V.append(Vector(o) + d * h + (x * math.cos(a) + y * math.sin(a)) * max(r, 1e-5))
    for i in range(len(prof) - 1):
        for k in range(n): q = (k + 1) % n; F.append((i * n + k, i * n + q, (i + 1) * n + q, (i + 1) * n + k))
    if caps: F.append(tuple(range(n))[::-1]); F.append(tuple((len(prof) - 1) * n + k for k in range(n)))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); ob = bpy.data.objects.new(name, me); S.collection.objects.link(ob); return keep(name, ob)
def rod(name, a, b, r, n=14, c=.0006): a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); return lathe(name, [(r - c, 0), (r, c), (r, L - c), (r - c, L)], a, b - a, n)
def hexa(name, o, d, af, h, hole=0.0, c=.0008): r = af / math.sqrt(3); return lathe(name, [(r - c, 0), (r, c), (r, h - c), (r - c, h)], o, d, 6)
def bolt(name, o, d, af=.010, h=.0062):
    """hexagon head on a washer, seated on o, looking along d"""
    d = np.array(d, float) / np.linalg.norm(d); o = np.array(o, float); lathe(name, [(af * .72, -.0002), (af * .72, .0012), (af * .69, .0014)], o, d, 14); hexa(name, o + d * .0012, d, af, h)
def tube(name, P, r, n=8, res=6):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = max(0, n // 4 - 1); c.resolution_u = res; c.use_fill_caps = True; s = c.splines.new("BEZIER"); s.bezier_points.add(len(P) - 1)
    for q, p in zip(s.bezier_points, P): q.co = p; q.handle_left_type = q.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, c); S.collection.objects.link(o); return keep(name, o)
X = (1, 0, 0); XL, XR = -.4530, -.1735; PY, PZ = GAS["piv"]; FLOOR = .1600
def yz(o, sgn=1): return frame(o, (0, 1, 0), (0, 0, 1))                    # plate in the plane y z, thickness along x
# ---- chassis
fl = lambda y: float(toe_board(y)) + .0062                                 # on top of the beads of the floor
plate("PEDALBOX_BASE", rnd([(XL - .012, .835), (XR + .004, .835), (XR + .004, .960), (XL - .012, .960)], .006), [(XL + .02 + .058 * i, .8975, .017) for i in range(5)] + [(XL - .004, y, .0032) for y in (.85, .945)], frame((0, 0, fl(.90) + .0025), (1, 0, 0), (0, 1, 0)), .005)
side = rnd([(.838, .1655), (.955, .1690), (1.022, .2130), (1.024, .2660), (1.012, .2745), (.990, .2725), (.978, .2270), (.842, .2270)], [.004, .02, .012, .012, .012, .012, .01, .006])
for x in (XL, XR): plate("PEDALBOX_SIDES", side, [rnd([(.858, .180), (.892, .180), (.875, .214)], .004), rnd([(.884, .2155), (.900, .1835), (.917, .2155)], .004), rnd([(.910, .182), (.945, .184), (.928, .213)], .004), (.985, .213, .009)], yz((x, 0, 0)), .006)
rod("PEDALBOX_SHAFT", (XL - .009, PY, PZ), (XR + .009, PY, PZ), .0055, 16)
for x, d in ((XL - .003, -1), (XR + .003, 1)): hexa("PEDALBOX_SHAFT", (x, PY, PZ), (d, 0, 0), .016, .0062)
for y, z in ((.848, .220), (.965, .218), (.996, .200)): rod("PEDALBOX_CROSS", (XL, y, z), (XR, y, z), .0048, 12)
for x in (XL - .004,):
    for y in (.85, .945): bolt("PEDALBOX_BOLTS", (x, y, fl(.90) + .0050), (0, 0, 1))
for x, s_ in ((XL - .003, -1), (XR + .003, 1)):
    for y, z in ((.848, .220), (.965, .218), (.996, .200)): bolt("PEDALBOX_BOLTS", (x, y, z), (s_, 0, 0), .008, .0045)
# ---- heel plate: aluminium sheet on the side plates, rear edge bent down
hx0, hx1 = XL - .003, XR + .003; rows = []
for j, y in enumerate((.896, .917, .938)):
    for i in range(13 - j % 2): rows.append((hx0 + .0175 + (i + .5 * (j % 2)) * .0204, y, .0058))
plate("PEDALBOX_HEELPLATE", rnd([(hx0, .876), (hx1, .876), (hx1, .9835), (hx0, .9835)], [.002, .002, .006, .006]), rows, frame((0, 0, ZH - .0015), (1, 0, 0), (0, 1, 0)), .003)
plate("PEDALBOX_HEELPLATE", [(hx0, ZH - .016), (hx1, ZH - .016), (hx1, ZH - .0004), (hx0, ZH - .0004)], [], frame((0, .8765, 0), (1, 0, 0), (0, 0, 1)), .0028)
for x in (XL, XR):
    for y in (.892, .970): lathe("PEDALBOX_BOLTS", [(.0052, -.0002), (.0050, .0012), (.0036, .0026), (.0006, .0030)], (x, y, ZH), (0, 0, 1), 14)
# ---- pedals
def pedal(tag, p, both=False):
    a = math.radians(p["rest"]); d = np.array([0, math.cos(a), math.sin(a)]); n = np.array([0, -math.sin(a), math.cos(a)]); P = np.array([p["x"], PY, PZ]); face = P + n * p["e"]; pt = .0060                          # face = tips of the flares
    s0, s1, w = p["s0"], p["s1"], p["w"]; M = frame(face - n * (.0011 + pt / 2) + d * 0, X, d); nx = int((w - .0165) / .0150) + 1; ny = int(round((s1 - s0 - .016) / .0155)) + 1; hs = []
    for j in range(ny):
        for i in range(nx - j % 2): hs.append((-(nx - 1) * .0150 / 2 + (i + .5 * (j % 2)) * .0150, s0 + .0095 + (s1 - s0 - .019) * j / max(ny - 1, 1), .0044))
    plate(tag + "_PAD", rnd([(-w / 2, s0), (w / 2, s0), (w / 2, s1), (-w / 2, s1)], [.006, .006, .010, .010]), hs, M, pt, .0007)
    for hx, hy, hr in hs: lathe(tag + "_PAD", [(hr + .0021, -.0001), (hr + .0010, .0011), (hr - .0002, .0008), (hr - .0004, -.0012)], P + n * (p["e"] - .0011) + np.array([hx, 0, 0]) + d * hy, n, 10, False)
    # arm: milled, tapered, from the lever below the pivot to the bracket behind the pad
    sb = p["e"] - .0011 - pt; th = .0085; arm = rnd([(-.040, -.0085), (-.046, .0045), (-.028, .0080), (-.012, .0120), (.010, .0125), (s0 + .004, sb), (s1 - .016, sb), (s1 - .018, sb - .0085), (s0 + .030, sb - .0150), (.030, -.0135), (.006, -.0130), (-.014, -.0125)], [.004, .004, .02, .01, .012, .003, .003, .004, .02, .02, .012, .02]); hl = [(.036, sb * .5 - .0015, .0046), (.054, sb * .55 - .0025, .0042)]
    xs = (p["x"] - .0145, p["x"] + .0145) if both else (p["x"],)
    for x in xs: plate(tag + "_ARM", arm, hl + ([(s0 + .012, sb - .0075, .0030)] if s0 > .085 else []), frame((x, PY, PZ), d, n), th if not both else .0062)
    q = P + d * ((s0 + s1) / 2) + n * (sb - .0005)
    for dy in (-.018, .018): rod(tag + "_ARM", q + d * dy + n * .0005 - n * .004, q + d * dy + n * .0042, .0042, 12)                              # studs of the pad through the bracket
    rod(tag + "_ARM", (p["x"] - (.0230 if both else .0125), PY, PZ), (p["x"] + (.0230 if both else .0125), PY, PZ), .0098, 20)                      # hub on the shaft
    low = P + d * -.036; return P, d, n, low
def master(x, y0, z, tag="PEDALBOX_MASTERS"):
    """master cylinder lying under the heel plate, open end towards the lever at y0"""
    lathe(tag, [(.0085, 0), (.0118, .0006), (.0118, .0085), (.0108, .0090), (.0108, .070), (.0118, .0705), (.0118, .079), (.0070, .083), (.0070, .0885)], (x, y0, z), (0, -1, 0), 20); lathe("PEDALBOX_RUBBER", [(.0040, .013), (.0072, .011), (.0060, .009), (.0084, .0065), (.0070, .0045), (.0094, .002), (.0094, -.0008)], (x, y0, z), (0, 1, 0), 16); hexa("PEDALBOX_FITTINGS", (x, y0 - .0880, z), (0, -1, 0), .0110, .0070); lathe("PEDALBOX_FITTINGS", [(.0052, 0), (.0052, .0100), (.0040, .0108)], (x, y0 - .0955, z), (0, -1, 0), 12)
    lathe(tag, [(.0062, 0), (.0062, .0085), (.0050, .0092)], (x, y0 - .060, z + .008), (0, .0, 1), 14); return np.array([x, y0 - .1055, z])
Pg, dg, ng, lg = pedal("GAS", GAS); Pb, db, nb, lb = pedal("BRAKE", BRAKE, True); Pc, dc, nc, lc = pedal("CLUTCH", CLUTCH); MZ = .2045; Y0 = .9550; ends = []
# balance bar through the brake arms, one clevis for each circuit
bx = BRAKE["x"]; rod("BRAKE_ARM", (bx - .036, lb[1], lb[2]), (bx + .036, lb[1], lb[2]), .0040, 12); [hexa("BRAKE_ARM", (bx + s_ * .0325, lb[1], lb[2]), (s_, 0, 0), .0095, .0040) for s_ in (-1, 1)]
def pushrod(x, low, name):
    lathe(name, [(.0070, -.0060), (.0078, -.0050), (.0078, .0050), (.0070, .0060)], (x, low[1], low[2]), X, 14); rod(name, (x, low[1] - .006, low[2]), (x, Y0 + .008, MZ), .0033, 10); hexa(name, (x, low[1] - .0085, low[2]), (0, -1, (MZ - low[2]) / (low[1] - Y0)), .0085, .0045)
for x in (bx - .0245, bx + .0245): pushrod(x, lb, "PEDALBOX_RODS"); ends.append(master(x, Y0, MZ))
cx = CLUTCH["x"]; rod("CLUTCH_ARM", (cx - .016, lc[1], lc[2]), (cx + .016, lc[1], lc[2]), .0036, 12); pushrod(cx - .0100, lc, "PEDALBOX_RODS"); ends.append(master(cx - .0100, Y0, MZ))
# gas: cable with a return spring
gx = GAS["x"]; rod("GAS_ARM", (gx - .013, lg[1], lg[2]), (gx + .013, lg[1], lg[2]), .0036, 12); pushrod(gx + .0095, lg, "PEDALBOX_RODS"); hexa("PEDALBOX_FITTINGS", (gx + .0095, Y0 + .009, MZ), (0, -1, 0), .012, .008); rod("PEDALBOX_FITTINGS", (gx + .0095, Y0 + .002, MZ), (gx + .0095, Y0 - .040, MZ), .0040, 12)
k = 7; tube("PEDALBOX_RODS", [(gx - .0095 + .0052 * math.cos(t), y, MZ + .0052 * math.sin(t)) for t, y in zip(np.linspace(0, 2 * math.pi * k, k * 6), np.linspace(lg[1] - .004, Y0 - .034, k * 6))], .00085, 4, 2); rod("PEDALBOX_RODS", (gx - .0095, Y0 - .032, MZ), (gx - .0095, .848, .2195), .0016, 8)
plate("PEDALBOX_CROSS", rnd([(XL, MZ - .0150), (XR, MZ - .0150), (XR, MZ + .0150), (XL, MZ + .0150)], .001), [(x, MZ, .0098) for x in (bx - .0245, bx + .0245, cx - .0100)] + [(gx + .0095, MZ, .0044)], frame((0, Y0 - .012, 0), (1, 0, 0), (0, 0, 1)), .0060)          # bridge that carries the cylinders
# ---- lines: from the cylinders forward under the plate and up to fittings in the toe board
fit = [(-.2555, 1.128), (-.3560, 1.128), (-.4480, 1.120)]; order = [1, 0, 2]
for e, k_ in zip(ends, (1, 0, 2)):
    fx, fy = fit[k_]; fz = float(np.interp(fy, [1.12, 1.165], [.31, .45])); t = np.array([0, .45 - .31, -(1.165 - 1.12)]); nrm_ = np.array([0, -(.45 - .31), (1.165 - 1.12)]); nrm_ = nrm_ / np.linalg.norm(nrm_); w0 = np.array([fx, fy, fz]) + nrm_ * .001; hexa("PEDALBOX_FITTINGS", w0, nrm_, .0150, .0060); lathe("PEDALBOX_FITTINGS", [(.0056, 0), (.0056, .013), (.0046, .0145)], w0 + nrm_ * .006, nrm_, 12)
    a = e; b = w0 + nrm_ * .0200; side_x = (a[0] + fx) / 2; tube("PEDALBOX_LINES", [tuple(a), (a[0] - .004, a[1] - .014, a[2] - .010), (a[0] - .012 if fx < a[0] else a[0] + .012, a[1] + .010, .1790), (fx * .5 + a[0] * .5, .950, .1790), (fx, 1.030, float(toe_board(1.03)) + .009), (fx, b[1] - .030, b[2] - .042), tuple(b)], .0031, 8, 8)
# ---- foot rest beside the clutch
fr = np.array([-.5150, 1.0480, .3380]); a = math.radians(61); d = np.array([0, math.cos(a), math.sin(a)]); n = np.array([0, -math.sin(a), math.cos(a)]); plate("PEDALBOX_REST", rnd([(-.034, -.082), (.034, -.082), (.034, .082), (-.034, .082)], .008), [(x_ + (.5 * (j % 2)) * .016, -.068 + j * .0170, .0048) for j in range(9) for x_ in ((-.024, -.008, .008) if j % 2 else (-.024, -.008, .008, .024))], frame(fr, X, d), .0035)
for sx in (-.024, .024):
    for q in (-.062, .055): p0 = fr + X * np.array(sx) if False else fr + np.array([sx, 0, 0]) + d * q - n * .0016; y1 = p0[1]; 
    for q in (-.062, .055):
        p0 = fr + np.array([sx, 0, 0]) + d * q - n * .0016; s_ = np.linspace(0, .16, 400); L = [t for t in s_ if (p0 - n * t)[2] <= float(np.interp((p0 - n * t)[1], [.9, 1.03, 1.12, 1.165, 1.178], [.163, .205, .31, .45, .60])) + .004]; l_ = (L[0] if L else .06) + .003; rod("PEDALBOX_CROSS", p0, p0 - n * l_, .0052, 12); lathe("PEDALBOX_BOLTS", [(.0052, -.0002), (.0050, .0012), (.0036, .0026), (.0006, .0030)], p0 + n * .0033, n, 14)
# ---- to triangles
dg_ = bpy.context.evaluated_depsgraph_get(); tot = 0
for name, obs in parts.items():
    VV, TT, NN, n0 = [], [], [], 0
    for o in obs:
        e = o.evaluated_get(dg_); me = bpy.data.meshes.new_from_object(e, depsgraph=dg_)
        if o.type == "CURVE" and len(me.vertices) > 0: pass
        try: me.set_sharp_from_angle(angle=math.radians(38))
        except Exception: pass
        me.shade_smooth() if hasattr(me, "shade_smooth") else None
        try: me.set_sharp_from_angle(angle=math.radians(38))
        except Exception: pass
        me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); nr = np.empty(len(me.loop_triangles) * 9, np.float32); me.loop_triangles.foreach_get("split_normals", nr); nr = nr.reshape(-1, 3) @ M[:3, :3].T; VV.append(v); TT.append(t.reshape(-1, 3) + n0); NN.append(nr.reshape(-1, 3, 3)); n0 += len(v)
    V, T, N = np.vstack(VV), np.vstack(TT), np.vstack(NN); a_ = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); T, N = T[a_ > 1e-12], N[a_ > 1e-12]; np.savez(os.path.join(OUT, name + ".npz"), V=V, T=T, N=N); tot += len(T); print(name, len(T), V.min(0).round(3), V.max(0).round(3))
print("pedal box triangles", tot)
