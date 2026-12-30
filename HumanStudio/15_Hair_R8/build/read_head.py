"""Head and body of the start figure, standing, for the generator: python build/read_head.py OUT.npz (bpy 4.3). Then python build/build_hair.py OUT.npz makes all styles (numpy, scipy)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review'))
from hair_bench import H, O, bpy, figure, get, np, pose                                    # noqa: E402

figure(); pose('Standing'); d = {}
for k, o in (('face', O['HS_Face']), ('body', H.body())):
    [setattr(m, 'show_viewport', False) for m in o.modifiers if m.type == 'SUBSURF']; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); W = np.array(e.matrix_world); n = len(o.data.vertices); o.data.calc_loop_triangles(); d[k+'_v'] = get(e.data.vertices, 'co', 3)[:n].astype(float)@W[:3, :3].T+W[:3, 3]; d[k+'_t'] = get(o.data.loop_triangles, 'vertices', 3, np.int32).astype(int); d[k+'_m'] = get(o.data.loop_triangles, 'material_index', 1, np.int32).astype(int)
np.savez(sys.argv[1], bone=np.array(O['HS_Rig'].pose.bones['Head'].matrix), **d); print('HEAD', sys.argv[1], {k: v.shape for k, v in d.items()})
