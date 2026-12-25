"""python tools/bl.py tools/car/glove/low.py build/glove/raw_a/in.glb build/glove [triangles]     -> low.npz (corner points with normal, tangent, uv), normal.png and ao.png baked from the full model"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, out = os.path.abspath(a[0]), os.path.abspath(a[1]); N = int(a[2]) if len(a) > 2 else 20000
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); S = bpy.context.scene; hi = [o for o in bpy.data.objects if o.type == "MESH"][0]; bpy.context.view_layer.objects.active = hi; hi.select_set(True); hi.parent = None
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-6); bpy.ops.object.mode_set(mode="OBJECT"); bpy.ops.object.shade_smooth(); print("full model", len(hi.data.vertices), len(hi.data.polygons))
bpy.ops.object.duplicate(); lo = bpy.context.active_object; lo.name = "low"; m = lo.modifiers.new("d", "DECIMATE"); m.ratio = N / len(lo.data.polygons); bpy.ops.object.modifier_apply(modifier="d"); bpy.ops.object.shade_smooth(); print("low", len(lo.data.vertices), len(lo.data.polygons))
# the picture shows no inside: the lid that closes the cuff goes, its border is turned in and runs up inside, with the colour of the hem
import bmesh
b = bmesh.new(); b.from_mesh(lo.data); b.normal_update(); Z = lo.matrix_world; lid = [f for f in b.faces if (Z @ f.calc_center_median()).z < .010 and (Z.to_3x3() @ f.normal).normalized().z < -.75]; bmesh.ops.delete(b, geom=lid, context="FACES"); uv = b.loops.layers.uv.active; left, loops = {e for e in b.edges if e.is_boundary}, []
while left:
    todo, one = [left.pop()], []
    while todo: e = todo.pop(); one.append(e); near = [k for v in e.verts for k in v.link_edges if k in left]; left -= set(near); todo += near
    loops.append(one)
rim = max(loops, key=len); print("lid", len(lid), "border", len(rim), "crumbs", [len(l) for l in loops if l is not rim])
lone = {f for l in loops if l is not rim for e in l for f in e.link_faces}; bmesh.ops.delete(b, geom=list(lone), context="FACES")          # crumbs of the lid
from mathutils import Vector
I = Z.inverted()
for up, thin in ((.006, .006), (.040, .009)):
    b.normal_update(); way = {}
    for v in {v for e in rim for v in e.verts}: n = Z.to_3x3() @ v.normal; n.z = 0; way[v] = n.normalized()
    inward = {}
    where = {v for e in rim for v in e.verts}; r = bmesh.ops.extrude_edge_only(b, edges=rim); new = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]; fs = [g for g in r["geom"] if isinstance(g, bmesh.types.BMFace)]
    for f in fs:                                                          # the picture of the face it goes on from: across a border of the picture its corners must not mix
        e = next(e for e in f.edges if all(v in where for v in e.verts)); o = next(g for g in e.link_faces if g is not f); at = {l.vert: l[uv].uv.copy() for l in o.loops}
        for l in f.loops: l[uv].uv = at[l.vert if l.vert in where else next(k.other_vert(l.vert) for k in f.edges if l.vert in k.verts and k.other_vert(l.vert) in where)]
    for v in new: o = min((e.other_vert(v) for e in v.link_edges if e.other_vert(v) in where), key=lambda q: (q.co - v.co).length); n = turned[o] if up != .006 else way[o]; inward[v] = n; c = Z @ v.co; v.co = I @ Vector((c.x - n.x * thin, c.y - n.y * thin, c.z + up))
    turned = inward
    rim = [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge)]
bmesh.ops.triangulate(b, faces=b.faces[:]); b.to_mesh(lo.data); b.free(); bpy.ops.object.shade_smooth(); print("low with lining", len(lo.data.vertices), len(lo.data.polygons))
img = {k: bpy.data.images.new(k, 4096, 4096, float_buffer=False, is_data=True) for k in ("normal", "ao")}; mat = bpy.data.materials.new("low"); mat.use_nodes = True; lo.data.materials.clear(); lo.data.materials.append(mat); node = mat.node_tree.nodes.new("ShaderNodeTexImage"); mat.node_tree.nodes.active = node
S.render.engine = "CYCLES"; P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "OPTIX"; P.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in P.devices]; S.cycles.device = "GPU"; w = bpy.data.worlds.new("w"); S.world = w; w.light_settings.distance = .10
S.render.bake.use_selected_to_active = True; S.render.bake.cage_extrusion = .006; S.render.bake.max_ray_distance = .02; S.render.bake.margin = 24; hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
for k, t, n in (("normal", "NORMAL", 4), ("ao", "AO", 64)):
    node.image = img[k]; S.cycles.samples = n; bpy.ops.object.bake(type=t); img[k].filepath_raw = os.path.join(out, k + ".png"); img[k].file_format = "PNG"; img[k].save(); print("baked", k)
d = lo.data; d.calc_tangents(); L = len(d.loops); g = lambda c, k, n: (lambda x: (c.foreach_get(k, x), x)[1])(np.empty(L * n)).reshape(L, n); v = np.empty(len(d.vertices) * 3); d.vertices.foreach_get("co", v); M = np.array(lo.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; vi = np.empty(L, int); d.loops.foreach_get("vertex_index", vi); uv = np.empty(L * 2); d.uv_layers.active.data.foreach_get("uv", uv); R = M[:3, :3] / np.cbrt(np.linalg.det(M[:3, :3]))
np.savez(os.path.join(out, "low.npz"), v=v, vi=vi, tri=vi.reshape(-1, 3), uv=uv.reshape(-1, 2), n=g(d.loops, "normal", 3) @ R.T, t=g(d.loops, "tangent", 3) @ R.T, s=g(d.loops, "bitangent_sign", 1)); print("done", L)
