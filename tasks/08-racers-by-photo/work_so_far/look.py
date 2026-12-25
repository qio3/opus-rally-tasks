"""python tools/bl.py tools/car/driver/look.py <file.npz|.glb> <out dir> [views] [size] [--tex picture] [--h 1.95]     a model on neutral grey from up to eight sides, straight projection (Cycles, no shadows of the ground)
views: front back left right fl fr bl br top (as one looks at him: left = his left side)"""
import bpy, sys, os, math, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; opt = {}; k = 0; pos = []
while k < len(a):
    if a[k].startswith("--"): opt[a[k][2:]] = a[k + 1]; k += 2
    else: pos.append(a[k]); k += 1
f, out = pos[0], pos[1]; views = pos[2].split(",") if len(pos) > 2 else ["front", "back", "left", "right"]; size = int(pos[3]) if len(pos) > 3 else 1024; os.makedirs(out, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
if f.endswith(".npz"):
    d = np.load(f); m = bpy.data.meshes.new("m"); V = d["V"]; T = d["tri"]; m.from_pydata(V.tolist(), [], T.tolist()); m.update(); m.shade_smooth(); o = bpy.data.objects.new("m", m); bpy.context.collection.objects.link(o)
    if "uv" in d: l = m.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", d["uv"][T.reshape(-1)].astype(np.float32).ravel())
else: bpy.ops.import_scene.gltf(filepath=f)
ob = [o for o in bpy.data.objects if o.type == "MESH"]
if "tex" in opt or f.endswith(".npz"):
    mt = bpy.data.materials.new("m"); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .75; b.inputs["Base Color"].default_value = (.55, .53, .5, 1)
    if "tex" in opt: t = mt.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(opt["tex"])); mt.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    if "nor" in opt: t = mt.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(opt["nor"])); t.image.colorspace_settings.name = "Non-Color"; q = mt.node_tree.nodes.new("ShaderNodeNormalMap"); mt.node_tree.links.new(t.outputs[0], q.inputs["Color"]); mt.node_tree.links.new(q.outputs[0], b.inputs["Normal"])
    for o in ob: o.data.materials.clear(); o.data.materials.append(mt)
P = np.array([o.matrix_world @ v.co for o in ob for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; h = float(opt.get("h", max(hi[2] - lo[2], hi[0] - lo[0]) * 1.06)); print("PRINT box", lo.round(3), hi.round(3), len(P))
if "mid" in opt: c = np.array([float(x) for x in opt["mid"].split(",")])
s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = int(opt.get("spp", 48)); s.cycles.use_denoising = True; s.cycles.device = "GPU"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = d.type == "OPTIX"
s.render.resolution_x = int(size * float(opt.get("wide", 1))); s.render.resolution_y = size; s.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .62, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
for e, r in ((2.2, (50, 0, 35)), (1.0, (60, 0, -60))): l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.angle = .6; q = bpy.data.objects.new("s", l); q.rotation_euler = [math.radians(x) for x in r]; bpy.context.collection.objects.link(q); SUNS = globals().setdefault("SUNS", []); SUNS.append((q, r))
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = h * max(1, float(opt.get("wide", 1))); co = bpy.data.objects.new("c", cam); bpy.context.collection.objects.link(co); s.camera = co; A = {"front": 180, "back": 0, "left": 270, "right": 90, "fl": 225, "fr": 135, "bl": 315, "br": 45}
import mathutils
for v in views:
    if v == "top": co.location = (c[0], c[1], c[2] + 5); co.rotation_euler = (0, 0, 0)
    else: t = math.radians(A[v]); d = np.array([math.sin(t), -math.cos(t), 0]); co.location = c + d * 5; co.rotation_euler = (math.pi / 2, 0, t)
    for q, r in SUNS: q.rotation_euler = (math.radians(r[0]), 0, math.radians(r[2]) + (0 if v == "top" else math.radians(A[v])))
    s.render.filepath = os.path.join(os.path.abspath(out), v + ".png"); bpy.ops.render.render(write_still=True)
