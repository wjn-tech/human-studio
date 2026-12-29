"""An outfit for a game engine: python build/export_outfit.py OUTFIT [Walk|Run|Jump|Turn [FIGURE [OUT.glb]]]
One skinned mesh in the T-pose of this figure on the same skeleton as the character (same bone names), so an engine hangs it on the skeleton of the character. The movement of the cloth is in the shapes cloth_00 ..., it plays without
physics. For live cloth in the engine the second UV set says what may move: u = how far (1 = 40 cm), v = 0 cloth, 0.5 soft armor, 1 hard armor. OUT.cloth.json has the values of every cloth, the hard parts and the
triangles of the body that may be hidden below the outfit. Textures: colour, relief, roughness and metal as in glTF. The full exporter is stage R10."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'review'))
from bench import *                                                                        # noqa: E402,F403
from clothes.materials import CLOTH                                                        # noqa: E402
from soft.blend import get                                                                 # noqa: E402


def weights(q, R, most=4):
    """Weights of the bones for every point of the outfit, from the skin it lies on. A hard part belongs to one bone."""
    NB = q.spec['body']; B_ = len(R.names); S = np.zeros((q.n, B_)); i, w = q.on_skin.index, q.on_skin.share
    for k in range(i.shape[1]):
        b = i[:, k] < NB; r = np.flatnonzero(b)
        for j in range(R.bone.shape[1]):
            np.add.at(S, (r, R.bone[i[r, k], j]), w[r, k]*R.weight[i[r, k], j])
        S[~b, R.row['Head']] += w[~b, k]
    A = np.einsum('vk,vkb->vb', q.on_nodes.share, S[q.on_nodes.index]); part = q.z['part'].astype(int)
    for c in range(part.max()+1):
        A[part == c] = np.eye(B_)[A[part == c].sum(0).argmax()]
    o = np.argsort(-A, 1)[:, :most]; w = np.take_along_axis(A, o, 1); return o, w/w.sum(1, keepdims=True)


def main(name, act='Walk', fig='Model', out=None):
    q = C.outfit(name); out = Path(out or HERE/f'export/HS_{name}_{fig.replace(" ", "_").replace(",", "")}_{act}.glb'); out.parent.mkdir(exist_ok=True); look(fig); wear(name); a_ = C.mesh_of(name).data; a_.attributes['HC_Away'].data.foreach_set('value', np.zeros(q.m, np.float32)); a_.update(); seen = C.hidden(q, lambda k: True)[q.tri].sum(1) < 2; R = B.rig(); J = R.now; bone, w = weights(q, R); v = np.asarray(model.deform(lab.slider_values(s), T.values(s))[0], float); fo = C.face()
    pose('T-pose'); e = fo.evaluated_get(bpy.context.evaluated_depsgraph_get()); h = get(e.data.vertices, 'co', 3)[:len(fo.data.vertices)].astype(float); M = np.array(e.matrix_world); rest = q.on_nodes(q.on_skin(np.r_[v, h@M[:3, :3].T+M[:3, 3]-(0, 0, C.outfit_heel())])); n = move(act); how = V.MOVES.get(act, motion.walk); D = []
    for f in range(n):
        s.frame_set(f+1); m = get(C.mesh_of(name).evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices, 'co', 3)[:q.m].astype(float)-(0, 0, C.outfit_heel()); ang, root = motion.solve(R, J, how(f/n)); G = R.pose(J, ang, root); K_ = np.einsum('vk,vkij->vij', w, G[bone]); D.append(np.linalg.solve(K_[:, :, :3], (m-K_[:, :, 3])[:, :, None])[:, :, 0]-rest)
    D = np.array(D); mean = D.mean(0); A = (D-mean).reshape(n, -1); e_, U = np.linalg.eigh(A@A.T); o = np.argsort(-e_); k = n
    for k in range(2, n):
        P_ = U[:, o[:k]]; left = np.linalg.norm((A-P_@(P_.T@A)).reshape(n, -1, 3), axis=2); err = np.quantile(left, .999)
        if err < .003:
            break
    P_ = U[:, o[:k]]; X_ = (P_.T@A).reshape(k, -1, 3); size = np.abs(P_).max(0); X_ *= size[:, None, None]; P_ = P_/size; print('shapes', k+1, 'left over mm', round(float(err*1e3), 1))
    act_ = B.key_walk(arm, act, n, V.MOVES.get(act)); me = bpy.data.meshes.new(name); me.from_pydata(rest.tolist(), [], q.tri[seen].tolist()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.uv_layers.new(name='UV').data.foreach_set('uv', q.uv[seen].astype(np.float32).ravel()); ob = bpy.data.objects.new('Outfit_'+name, me); s.collection.objects.link(ob)
    part = q.z['part'] >= 0; kinds = np.array(q.spec['kinds'])[q.kind[q.on_nodes.index[:, 0]]]; free = np.clip((1-np.einsum('nk,nk->n', q.on_nodes.share, q.hold[q.on_nodes.index]))*np.minimum(q.z['most'], .4)[q.on_nodes.index[:, 0]]/.4, 0, 1); code = np.where(part, 1., np.where(kinds == 'leather', .5, 0.)); L_ = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L_); me.uv_layers.new(name='Cloth').data.foreach_set('uv', np.c_[free, 1-code][L_].astype(np.float32).ravel()); me.uv_layers.active_index = 0          # glTF turns v around
    m = bpy.data.materials.new('Outfit_'+name); m.use_nodes = True; N_, L = m.node_tree.nodes, m.node_tree.links; p = N_['Principled BSDF']; t = {}
    for c_, sp in (('color', 'sRGB'), ('normal', 'Non-Color'), ('orm', 'Non-Color')):
        t[c_] = N_.new('ShaderNodeTexImage'); t[c_].image = bpy.data.images[f'HC {name} {c_}']
    L.new(t['color'].outputs[0], p.inputs['Base Color']); r = N_.new('ShaderNodeSeparateColor'); L.new(t['orm'].outputs[0], r.inputs[0]); L.new(r.outputs[1], p.inputs['Roughness']); L.new(r.outputs[2], p.inputs['Metallic']); r = N_.new('ShaderNodeNormalMap'); L.new(t['normal'].outputs[0], r.inputs['Color']); L.new(r.outputs[0], p.inputs['Normal']); m.use_backface_culling = False; me.materials.append(m)
    for i, b in enumerate(R.names):
        g = ob.vertex_groups.new(name=b); j, c_ = np.where(bone == i)
        for a, x in zip(j.tolist(), w[j, c_].tolist()):
            if x > .004:
                g.add([a], x, 'REPLACE')
    ob.parent = arm; ob.modifiers.new('Skeleton', 'ARMATURE').object = arm; ob.shape_key_add(name='Basis'); full = np.concatenate([mean[None], X_]); W_ = np.c_[np.ones(n), P_]
    for j, d in enumerate(full):
        d[np.linalg.norm(d, axis=1) < 5e-5] = 0.; b = ob.shape_key_add(name=f'cloth_{j:02d}', from_mix=False); b.slider_min, b.slider_max = -1., 1.; b.data.foreach_set('co', (rest+d).astype(np.float32).ravel())
        for f in range(n+1):
            b.value = float(W_[f % n, j]); b.keyframe_insert('value', frame=f+1)
    me.shape_keys.animation_data.action.name = act+'_cloth'; heel = q.spec['heel']; tri = C._tris(C.body()); u = q.under[:q.spec['body']] > .02
    out.with_suffix('.cloth.json').write_text(json.dumps(dict(schema='human-studio-outfit/1', outfit=q.spec['title'], figure=fig, movement=act, lift_of_the_character_metres=heel, shoes=q.spec.get('shoes'), cloth={k_: CLOTH[k_]._asdict() for k_ in np.unique(kinds)}, second_uv_set='u: free distance, 1 = 0.40 m; v: 0 cloth, 0.5 soft armor, 1 hard armor', hard_parts=q.spec['hard'], pieces=q.spec['pieces'], body_triangles_that_may_be_hidden=np.flatnonzero(u[tri].all(1)).tolist(), textures='colour, normal (OpenGL), roughness in green, metal in blue'), default=float))
    for o_ in s.objects:
        o_.select_set(False)
    for o_ in (arm, ob):
        o_.hide_set(False); o_.hide_viewport = False; o_.select_set(True)
    bpy.context.view_layer.objects.active = arm; s.frame_start, s.frame_end = 1, n+1; s.render.fps = 30; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_nla_strips_merged_animation_name=act, export_morph=True, export_morph_normal=False, export_def_bones=True, export_frame_range=True, export_force_sampling=True, export_yup=True, export_apply=False, export_vertex_color='ACTIVE', export_image_format='AUTO'); print('GLB', out, round(out.stat().st_size/1e6, 1), 'MB', len(q.tri), 'triangles'); return out, rest, bone, w, full, W_, D


if __name__ == '__main__':
    main(*sys.argv[1:])
