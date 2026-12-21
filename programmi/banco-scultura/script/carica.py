# Carica il corpo base femminile (glb) con bpy, applica le trasformazioni, porta a Z in alto, piedi a 0, fronte -Y, altezza 1,68 m.
import bpy, numpy as np, sys
src, dst = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
V = []; F = []; off = 0
for o in obs:
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    M = np.array(o.matrix_world)
    v = np.array([(M @ np.array([*p.co, 1]))[:3] for p in me.vertices])
    me.calc_loop_triangles()
    f = np.array([t.vertices[:] for t in me.loop_triangles])
    V.append(v); F.append(f + off); off += len(v)
V = np.concatenate(V); F = np.concatenate(F)
print('bbox', V.min(0).round(3), V.max(0).round(3), len(V), len(F))
np.savez(dst, v=V, f=F)
