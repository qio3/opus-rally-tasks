"""python tools/bl.py --cpu tools/car/driver/raw.py assets_src/car/driver/overall.glb build/driver/raw.npz     points and triangles of the overall from Tripo, turned to the axes of the film (he looks along +y)"""
import bpy, sys, bmesh, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=a[0]); o = [o for o in bpy.data.objects if o.type == "MESH"][0]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.triangulate(bm, faces=bm.faces); m = bpy.data.meshes.new("x"); bm.to_mesh(m)
V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); T = np.empty(len(m.polygons) * 3, np.int32); m.polygons.foreach_get("vertices", T); print("PRINT", len(V), len(T) // 3, "open edges", sum(1 for e in bm.edges if len(e.link_faces) == 1)); np.savez(a[1], V=np.c_[-V[:, 1], V[:, 0], V[:, 2]], tri=T.reshape(-1, 3))
