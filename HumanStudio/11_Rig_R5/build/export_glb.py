"""A first export for game engines: the start figure with skeleton, corrective shapes and face movements as morph targets, and the walk.
    python build/export_glb.py [OUT.glb [Walk|Run|Jump|Turn [FIGURE [LOOK [SIZE]]]]]          FIGURE: a ready figure of the tab Body motion, LOOK: a ready look of the tab Skin, SIZE of the face pictures. One body mesh with the project's opaque training cover, one head mesh with baked pictures, brows, lashes and eye makeup of the start face. Another figure than Model gets its joint rules in OUT.rules.json
The face shapes carry the names of Apple's ARKit list, so face capture tools and speech plug-ins that know these names find them. Eyeballs turn with the bones LeftEye and RightEye,
the shapes eyeLook... move only the lids. In the clip she smiles a little and blinks once. The movement of the soft tissue (R6) is in the shapes soft_00, soft_01 ... so it plays in every engine without physics. The morph weights of the movement are keyed. For free posing the engine sets them by the rules in data/Pose_Rules_R5.json. The full exporter is stage R10."""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review')); sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
from stage_rig import Posed                                                                # noqa: E402
from rig import blend as B, face as FA, face_blend as FB, motion as P                      # noqa: E402
from rig.core import KEY_ANGLES, PATHS, key_weights, path_direction                        # noqa: E402


LOOKS = (({'side': FA.LOOK_SIDE}, 'eyeLookOutLeft', 'eyeLookInRight'), ({'side': -FA.LOOK_SIDE}, 'eyeLookInLeft', 'eyeLookOutRight'), ({'up': FA.LOOK_UP}, 'eyeLookUpLeft', 'eyeLookUpRight'), ({'up': -FA.LOOK_DOWN}, 'eyeLookDownLeft', 'eyeLookDownRight'))          # movement, name on her left, name on her right


def rules(rig):
    """How an engine finds the weights: turn of a bone away from the T-pose, measured along one direction, through a hat function."""
    J, E = rig.now; out = []
    for bone, paths in PATHS.items():
        for s, m in (('Left', 1), ('Right', -1)):
            i = rig.row[s+bone]; a = (E[i]-J[i])/np.linalg.norm(E[i]-J[i])
            for keys in paths:
                f = [path_direction(a, (r[0], m*r[1], m*r[2])) for r in (KEY_ANGLES[k] for k in keys)]; out.append(dict(bone=s+bone, bone_axis=a.round(6).tolist(), direction=f[0][0].round(6).tolist(), knots_radians=[0.]+[round(float(x[1]), 6) for x in f], shapes=[f'{k}_{s}' for k in keys]))
    return dict(schema='human-studio-pose-rules/1', space='model space of the T-pose, Z up, -Y forward', rule='d = bone turn * bone_axis; u = angle(d, bone_axis) * unit(d - (d.bone_axis) bone_axis); t = u . direction; weight k rises from knot k to 1 at knot k+1 and falls to 0 at knot k+2, the last one stays (at most 1.15)', rules=out)


def face_shapes(face, W, ball):
    """Name -> moved points: every movement alone at full strength, as Blender shows it, lids already on the eyeball."""
    def points(e):
        FB.apply(e); q = face.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = q.to_mesh(); v = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', v); q.to_mesh_clear(); return v.reshape(-1, 3).astype(float)@W[:3, :3].T
    rest = points({}); o = {n: points({n: 1.})-rest for n in FA.names()}; left = rest[:, 0] > 0
    for e, l, r in LOOKS:
        d = points(e)-rest; d[ball] = 0.; o[l], o[r] = d*left[:, None], d*~left[:, None]
    FB.apply({}); return o


def head_colours(scene, hm, h, eye_size=512, size=2048):
    """Baked materials. The slots of the head: skin, white of the eye, iris twice, cornea, teeth, gums and tongue, lips, tear duct. Skin and lips share one set of pictures."""
    from skin import bake as Q
    folder = tempfile.mkdtemp(); face = Q.pictures(scene, h, (0, 7), 'Face', size); white = Q.pictures(scene, h, (1,), 'EyeWhite', eye_size, ('Colour',)); iris = Q.pictures(scene, h, (2, 3), 'Iris', eye_size//2, ('Colour',)); duct = Q.pictures(scene, h, (8,), 'Duct', 64, ('Colour',))['Colour']; c = np.array(duct.pixels[:]).reshape(-1, 4); c = c[c[:, :3].sum(1) > .3][:, :3].mean(0); c = np.where(c > .04045, ((c+.055)/1.055)**2.4, c/12.92)
    skin = Q.material('Skin', face, folder=folder); M = [skin, Q.material('EyeWhite', white, roughness=.22, folder=folder), None, None, Q.material('Cornea', colour=(1, 1, 1, .06), roughness=.05, blend=True), Q.material('Teeth', colour=(.80, .74, .62), roughness=.25), Q.material('Mouth', colour=(.36, .075, .065), roughness=.35), skin, Q.material('TearDuct', colour=c, roughness=.3)]; M[2] = M[3] = Q.material('Iris', iris, roughness=.5, folder=folder)
    for i, m in enumerate(M):
        hm.materials[i] = m


def extras(F):
    """Brows, lashes and eye makeup of the face that is shown: one mesh each, with the shapes of the face that move them."""
    from skin import bake as Q
    out = []; dg = bpy.context.evaluated_depsgraph_get
    def points(o):
        q = o.evaluated_get(dg()); m = q.to_mesh(); v = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', v); q.to_mesh_clear(); w = np.array(o.matrix_world); return v.reshape(-1, 3).astype(float)@w[:3, :3].T+w[:3, 3]
    O = [o for o in F.O.values() if o.name.startswith(('HS_Brows_Face', 'HS_Lashes_Face', 'HS_EyeMakeup_Face')) and not o.hide_render]; base = {o.name: points(o) for o in O}; move = {o.name: {} for o in O}
    looks = [(e, l, r) for e, l, r in LOOKS]+[({n: 1.}, n, None) for n in FA.names()]
    for e, l, r in looks:
        FB.apply(e)
        for o in O:
            d = points(o)-base[o.name]; d[np.linalg.norm(d, axis=1) < 1e-4] = 0.; left = base[o.name][:, :1] > 0
            for n, x in (((l, d),) if r is None else ((l, d*left), (r, d*~left))):
                if x.any():
                    move[o.name][n] = x
    FB.apply({})
    for o in O:
        soft = 'Makeup' in o.name; me = bpy.data.meshes.new_from_object(o.evaluated_get(dg()), preserve_all_data_layers=True, depsgraph=dg()); me.name = o.name.rsplit('_', 1)[0][3:]; q = bpy.data.objects.new(me.name+'Mesh', me); F.s.collection.objects.link(q); q.matrix_world = o.matrix_world.copy(); bpy.context.view_layer.update(); col = Q.points(F.s, q, alpha=True if soft else None); W_ = q.matrix_world.copy(); me.transform(W_); q.matrix_world.identity()
        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', col.ravel()); me.color_attributes.active_color = a; me.materials.clear(); me.materials.append(Q.material(me.name, roughness=.5, corners=True, blend=True) if soft else Q.material(me.name, colour=col[:, :3].mean(0), roughness=.5)); x = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', x); x = x.reshape(-1, 3)
        q.shape_key_add(name='Basis')
        for n, d in sorted(move[o.name].items()):
            b = q.shape_key_add(name=n, from_mix=False); b.data.foreach_set('co', (x+d).astype(np.float32).ravel())
        q.vertex_groups.clear(); q.vertex_groups.new(name='Head').add(range(len(me.vertices)), 1., 'REPLACE'); out.append(q)
    return out


def same_movement(o, source):
    """The extras follow the head: same keys on the shapes of the same name."""
    k = o.data.shape_keys
    for c in source.data.shape_keys.animation_data.action.fcurves:
        n = c.data_path.split('"')[1]
        if n in k.key_blocks:
            for p in c.keyframe_points:
                k.key_blocks[n].value = p.co[1]; k.key_blocks[n].keyframe_insert('value', frame=p.co[0])
    if k.animation_data:
        k.animation_data.action.name = o.name+'_face'


def main(out, move='Walk', figure='Model', look='Natural', size=2048):
    sys.path[:0] = [str(HERE.parent/'12_Soft_R6'), str(HERE.parent/'13_Skin_R7')]; from skin import blend as K, values as V, bake as Q; from soft import clip, moves; from soft.flesh import Whole; import ast
    text = (HERE.parent/'12_Soft_R6/soft_panel.py').read_text(); looks = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign) and n.targets[0].id == 'LOOKS'); _, tissue, sliders = next(x for x in eval(ast.unparse(looks.value), {'dict': dict}) if x[0] == figure); how = moves.MOVES.get(move, P.walk); count = moves.LENGTH[move]
    F = Posed(samples=1, clay=False); F.state(sliders, tissue); s = F.s; K.build(s, F.body.users_collection[0]); K.put(V.look(look)); bpy.context.view_layer.update(); rig = B.rig(); flesh = B.flesh(); (HERE/'data/Pose_Rules_R5.json' if figure == 'Model' else Path(out).with_suffix('.rules.json')).write_text(json.dumps(rules(rig), indent=1)+'\n'); a = B.key_walk(F.arm, move, count, moves.MOVES.get(move))
    S = Whole(); S.fit(F.v, F.m.deform(sliders, {'model_figure': 1., 'breast_size': -1.})[0]); D, Ms = clip.loop(S, rig, how, count); extra, weights, left = clip.shapes(S, rig, D, Ms); print('SOFT', len(extra), 'shapes, rest', round(left*1000, 2), 'mm')
    base = np.asarray(F.m.base); src = F.body.data; me = bpy.data.meshes.new('Body'); me.from_pydata(F.v.astype(np.float32).tolist(), [], [tuple(p.vertices) for p in src.polygons]); uv = src.uv_layers['Body_UV_v14']; q = me.uv_layers.new(name='UV'); x = np.empty(len(src.loops)*2, np.float32); uv.data.foreach_get('uv', x); q.data.foreach_set('uv', x); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); ob = bpy.data.objects.new('BodyMesh', me); s.collection.objects.link(ob); ob.parent = F.arm; ob.modifiers.new('Skeleton', 'ARMATURE').object = F.arm; B._group(ob, rig.names, rig.bone, rig.weight)
    ob.shape_key_add(name='Basis'); keys = sorted(flesh.shape)
    for k in keys:
        b = ob.shape_key_add(name=f'{k[0]}_{k[1]}', from_mix=False); y = F.v.copy(); i, d = flesh.shape[k]; y[i] += d; b.data.foreach_set('co', y.astype(np.float32).ravel())
    for j, d in enumerate(extra):
        d[np.linalg.norm(d, axis=1) < 5e-6] = 0.; b = ob.shape_key_add(name=f'soft_{j:02d}', from_mix=False); b.slider_min, b.slider_max = -1., 1.; b.data.foreach_set('co', (F.v+d).astype(np.float32).ravel())
        for f in range(count+1):
            b.value = float(weights[f % count, j]); b.keyframe_insert('value', frame=f+1)
    for f in range(count+1):
        ang, root = P.solve(rig, rig.now, how((f % count)/count)); rig.pose(rig.now, ang, root); w = key_weights(rig, rig.now, rig.local)
        for k in keys:
            b = me.shape_keys.key_blocks[f'{k[0]}_{k[1]}']; b.value = min(1., w.get(k, 0.)); b.keyframe_insert('value', frame=f+1)
    me.shape_keys.animation_data.action.name = move+'_shapes'
    F.arm.data.pose_position = 'REST'; face = F.O['HS_Face']; sub = next(m for m in face.modifiers if m.type == 'SUBSURF'); sub.show_viewport = False; bpy.context.view_layer.update(); e = face.evaluated_get(bpy.context.evaluated_depsgraph_get()); hm = bpy.data.meshes.new_from_object(e); hm.name = 'Head'; W = face.matrix_world; hm.transform(W); h = bpy.data.objects.new('HeadMesh', hm); s.collection.objects.link(h)
    ball = np.zeros(len(hm.vertices), bool); ball[:FA.HEAD] = FA.data().lid['ball'] > 0; x = np.empty(len(hm.vertices)*3, np.float32); hm.vertices.foreach_get('co', x); x = x.reshape(-1, 3); h.shape_key_add(name='Basis')
    for n, d in sorted(face_shapes(face, np.array(W), ball).items()):
        d[np.linalg.norm(d, axis=1) < 5e-6] = 0.; b = h.shape_key_add(name=n, from_mix=False); b.data.foreach_set('co', (x+d).astype(np.float32).ravel())
    for n, f, v in (*((f'mouthSmile{s}', 1, .35) for s in FA.SIDES), *((f'eyeBlink{s}', f, v) for s in FA.SIDES for f, v in ((1, 0.), (8, 0.), (11, 1.), (12, 1.), (17, 0.), (count+1, 0.)))):
        b = hm.shape_keys.key_blocks[n]; b.value = v; b.keyframe_insert('value', frame=f)
    hm.shape_keys.animation_data.action.name = move+'_face'
    for g in face.vertex_groups:
        h.vertex_groups.new(name=g.name)
    for m in list(h.modifiers):
        h.modifiers.remove(m)
    h.parent = F.arm; h.modifiers.new('Skeleton', 'ARMATURE').object = F.arm; F.arm.data.pose_position = 'POSE'
    pose = bpy.data.meshes.new_from_object(F.body.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); q = bpy.data.objects.new('BodyBake', pose); s.collection.objects.link(q); pose.materials.clear(); pose.materials.append(bpy.data.materials['HS_Skin_Body'])
    if len(pose.loops) != len(me.loops):
        raise ValueError('the body on screen has other points than the body of the project')
    x = np.empty(len(me.loops)*2, np.float32); me.uv_layers['UV'].data.foreach_get('uv', x); x = x.reshape(-1, 2).astype(float); tile = np.floor(x).astype(int); k = tile[:, 0]+tile[:, 1]*10; sheet = (np.stack([k % 4, k//4], 1)+x-tile)/4          # the eleven sheets of the body side by side in one picture
    for w in (me, pose):
        l = w.uv_layers.new(name='Sheet'); l.data.foreach_set('uv', sheet.astype(np.float32).ravel()); w.uv_layers.active = l; l.active_render = True
    skin = Q.pictures(s, q, (0,), 'Body', int(size), ('Colour',)); bpy.data.objects.remove(q); me.uv_layers.remove(me.uv_layers['UV']); cover = Q.material('Training cover', colour=(.10, .12, .15), roughness=.8); c = np.array([np.mean([base[v] for v in p.vertices], axis=0) for p in me.polygons]); on = (c[:, 2] > .76) & (c[:, 2] < 1.437) & (np.abs(c[:, 0]) < .278); me.materials.append(Q.material('Body skin', skin, roughness=.52, folder=tempfile.mkdtemp())); me.materials.append(cover); me.polygons.foreach_set('material_index', on.astype(int).tolist())
    hm.polygons.foreach_set('material_index', [p.material_index for p in face.data.polygons]); hm.polygons.foreach_set('use_smooth', [True]*len(hm.polygons)); F.arm.data.pose_position = 'REST'; bpy.context.view_layer.update(); hang = [m for m in h.modifiers]; hang[0].show_render = False; head_colours(s, hm, h, size=int(size)); hang[0].show_render = True; more = extras(F)
    for o in more:
        o.parent = F.arm; o.modifiers.new('Skeleton', 'ARMATURE').object = F.arm; same_movement(o, h)
    F.arm.data.pose_position = 'POSE'
    for o in s.objects:
        o.select_set(False)
    for o in (F.arm, ob, h, *more):
        o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = F.arm; s.frame_start, s.frame_end = 1, count+1; s.render.fps = 30; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_nla_strips_merged_animation_name=move, export_morph=True, export_morph_normal=False, export_def_bones=True, export_frame_range=True, export_force_sampling=True, export_yup=True, export_apply=False, export_vertex_color='MATERIAL', export_all_vertex_colors=False, export_image_format='AUTO'); print('GLB', out, Path(out).stat().st_size)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else HERE/'export/HS_Start_Figure_Walk.glb', *sys.argv[2:6])
