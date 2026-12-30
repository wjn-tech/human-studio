"""A hairstyle for a game engine: python build/export_hair.py STYLE [Walk|Run|Jump|Turn [COLOUR [LEVEL [OUT.glb]]]]
The light version: strips with one painted texture (1024), about 20,000 triangles near (level 0), 8,000 (1), 2,500 (2), on the head bone of the character skeleton (same bone names), so an engine hangs it on the skeleton of
the character. The movement is in the shapes hair_00 ..., it plays without physics. For live hair in the engine OUT.hair.json has chains of five points for spring bones and the second UV set says how freely every point
moves (u: 0 fixed, 1 free). Colours as in the tab Hair. The full exporter is stage R10."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review'))
from hair_bench import *                                                                   # noqa: E402,F403
from hair_bench import B, H, O, V, arm, bpy, get, hair, motion, move, np, pose, s, tab      # noqa: E402


def chains(count=14, joints=5):
    """Guides that stand for the others, as chains from the scalp or the band to the tip."""
    _, _, (g, far, tied), spec = H._kept['guides']; c = g[:, -1]; free = np.linalg.norm(g[:, -1]-g[np.arange(len(g)), (tied*(g.shape[1]-1)).astype(int)], axis=1) > .06; i = np.flatnonzero(free)
    if not len(i):
        return []
    pick = [int(i[0])]; d = np.linalg.norm(c[i]-c[pick[0]], axis=1)
    while len(pick) < min(count, len(i)):
        k = int(i[d.argmax()]); pick.append(k); d = np.minimum(d, np.linalg.norm(c[i]-c[k], axis=1))
    out = []
    for k in pick:
        t = np.linspace(tied[k], 1, joints)*(g.shape[1]-1); a = np.minimum(t.astype(int), g.shape[1]-2); out.append((g[k][a]*(1-(t-a))[:, None]+g[k][a+1]*(t-a)[:, None]).round(4).tolist())
    return out


def main(name, act='Walk', colour='Brown', level=0, out=None):
    out = Path(out or HERE/f'export/HS_hair_{name}_{act}_{level}.glb'); out.parent.mkdir(exist_ok=True); a, b, c, d = tab.COLOURS[colour]; pose('Standing'); hair(name); H.colours(root=a, tip=b, streak=c, streaks=d); H.light(s, int(level)); n = move(act); comb(act); o = O[H.LIGHT]; band = O.get(H.BAND); D = []          # noqa: F405
    for f in range(n):
        s.frame_set(f+1); D.append(get(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices, 'co', 3).astype(float))
    D = np.array(D); s.frame_set(1); hoop = get(band.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices, 'co', 3).astype(float) if band else None; rest = get(o.data.vertices, 'co', 3).astype(float); D -= rest; act_ = B.key_walk(arm, act, n, V.MOVES.get(act)); mean = D.mean(0); A = (D-mean).reshape(n, -1); e, U = np.linalg.eigh(A@A.T); q = np.argsort(-e)
    for k in range(1, n):
        P_ = U[:, q[:k]]; left = np.linalg.norm((A-P_@(P_.T@A)).reshape(n, -1, 3), axis=2); err = np.quantile(left, .995)
        if err < .004:
            break
    P_ = U[:, q[:k]]; X_ = (P_.T@A).reshape(k, -1, 3); size = np.abs(P_).max(0); X_ *= size[:, None, None]; P_ = P_/size; print('shapes', k+1, 'left over mm', round(float(err*1e3), 1)); T = np.array(arm.data.bones['Head'].matrix_local); to = lambda p: p@T[:3, :3].T+T[:3, 3]; me = o.data.copy(); me.name = 'Hair_'+name; me.vertices.foreach_set('co', to(rest).astype(np.float32).ravel()); normal = np.empty(len(me.loops)*3, np.float32); o.data.corner_normals.foreach_get('vector', normal); me.normals_split_custom_set((normal.reshape(-1, 3)@T[:3, :3].T).tolist()); t = get(me.attributes['HH_T'].data, 'value', 1)/(H.D.NODES-1); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); me.uv_layers.new(name='Free').data.foreach_set('uv', np.c_[t, 1-t][L].astype(np.float32).ravel()); me.uv_layers.active_index = 0
    for k_ in [x.name for x in me.attributes if x.name.startswith('HH_')]:
        me.attributes.remove(me.attributes[k_])
    ob = bpy.data.objects.new('Hair_'+name, me); s.collection.objects.link(ob); obs = [ob]
    if band:
        m = band.data.copy(); m.name = 'Hair_band'; m.vertices.foreach_set('co', to(hoop).astype(np.float32).ravel()); [m.attributes.remove(m.attributes[x]) for x in [y.name for y in m.attributes if y.name.startswith('HH_')]]; h = bpy.data.objects.new('Hair_band', m); s.collection.objects.link(h); obs.append(h)
    for x in obs:
        x.vertex_groups.new(name='Head').add(range(len(x.data.vertices)), 1., 'REPLACE'); x.parent = arm; x.modifiers.new('Skeleton', 'ARMATURE').object = arm
    ob.shape_key_add(name='Basis'); W = np.c_[np.ones(n), P_]
    for j, d_ in enumerate(np.concatenate([mean[None], X_])):
        d_[np.linalg.norm(d_, axis=1) < 5e-5] = 0.; b_ = ob.shape_key_add(name=f'hair_{j:02d}', from_mix=False); b_.slider_min, b_.slider_max = -1., 1.; b_.data.foreach_set('co', to(rest+d_).astype(np.float32).ravel())
        for f in range(n+1):
            b_.value = float(W[f % n, j]); b_.keyframe_insert('value', frame=f+1)
    me.shape_keys.animation_data.action.name = act+'_hair'; out.with_suffix('.hair.json').write_text(json.dumps(dict(schema='human-studio-hair/1', style=H.D.TITLES[name], colour=colour, level=int(level), triangles=o['triangles'], movement=act, bone='Head', chains=dict(space='head bone, metres, y up along the bone', points=chains()), second_uv_set='u: 0 fixed .. 1 free', firmness=H._kept['guides'][3]['spring'], transparency='mask at 0.38, both sides visible')))
    for x in s.objects:
        x.select_set(False)
    for x in (arm, *obs):
        x.hide_set(False); x.hide_viewport = False; x.select_set(True)
    bpy.context.view_layer.objects.active = arm; s.frame_start, s.frame_end = 1, n+1; s.render.fps = 30; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_nla_strips_merged_animation_name=act, export_morph=True, export_morph_normal=False, export_def_bones=True, export_frame_range=True, export_force_sampling=True, export_yup=True, export_apply=False, export_image_format='AUTO'); print('GLB', out, round(out.stat().st_size/1e6, 1), 'MB', o['triangles'], 'triangles'); return out, rest, D, W, np.concatenate([mean[None], X_])


if __name__ == '__main__':
    main(*sys.argv[1:])
