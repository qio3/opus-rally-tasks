"""python tools/bl.py tools/car/glove/raw.py in.glb outdir      -> raw.npz (points, triangles, uv per corner), pictures of the material, eight views in views.png"""
import bpy, sys, os, math, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, out = os.path.abspath(a[0]), os.path.abspath(a[1]); os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); ob = [o for o in bpy.data.objects if o.type == "MESH"]; print("meshes", [(o.name, len(o.data.vertices), len(o.data.polygons)) for o in ob]); V, F, UV, n = [], [], [], 0
for o in ob:
    m = o.data; m.calc_loop_triangles(); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3); M = np.array(o.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]; t = np.empty(len(m.loop_triangles) * 3, int); m.loop_triangles.foreach_get("vertices", t); l = np.empty(len(t), int); m.loop_triangles.foreach_get("loops", l); u = np.empty(len(m.loops) * 2); m.uv_layers.active.data.foreach_get("uv", u); V.append(v); F.append(t.reshape(-1, 3) + n); UV.append(u.reshape(-1, 2)[l].reshape(-1, 3, 2)); n += len(v)
V, F, UV = np.vstack(V), np.vstack(F), np.vstack(UV); np.savez(os.path.join(out, "raw.npz"), v=V, f=F, uv=UV); print("size", V.min(0), V.max(0), len(V), len(F))
for i in bpy.data.images:
    if i.size[0]: p = os.path.join(out, "tex_" + "".join(c if c.isalnum() else "_" for c in i.name) + ".png"); i.filepath_raw = p; i.file_format = "PNG"; i.save(); print("picture", p, tuple(i.size))
S = bpy.context.scene; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .7; li = bpy.data.lights.new("s", "SUN"); li.energy = 2.0; lo = bpy.data.objects.new("s", li); S.collection.objects.link(lo)
S.render.engine = "CYCLES"; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.resolution_x = S.render.resolution_y = 800; S.view_settings.view_transform = "Standard"
try:
    P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "OPTIX"; P.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in P.devices]; S.cycles.device = "GPU"
except Exception as e: print("no gpu", e)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co; c = (V.min(0) + V.max(0)) / 2; r = np.linalg.norm(V.max(0) - V.min(0)); cam.ortho_scale = r * .95; ims = []
from mathutils import Vector
for k in range(8):
    az = k * math.pi / 4; el = 0 if k % 2 == 0 else (.5 if k in (1, 5) else -.5); d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); co.location = Vector(c) + d * r * 2; co.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); lo.rotation_euler = (d + Vector((.4, 0, .6))).to_track_quat("Z", "Y").to_euler(); p = os.path.join(out, "v%d.png" % k); S.render.filepath = p; bpy.ops.render.render(write_still=True)
print("done")
