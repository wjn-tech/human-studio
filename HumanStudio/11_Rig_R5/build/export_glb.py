"""A first export for game engines: the start figure with skeleton, corrective shapes and face movements as morph targets, and the walk.
    python build/export_glb.py [OUT.glb]          one body mesh with the project's opaque training cover, one head mesh, plain colours, no textures (the face colours are not cleared)
The face shapes carry the names of Apple's ARKit list, so face capture tools and speech plug-ins that know these names find them. Eyeballs turn with the bones LeftEye and RightEye,
the shapes eyeLook... move only the lids. In the clip she smiles a little and blinks once. The morph weights of the walk are keyed. For free posing the engine sets them by the rules in data/Pose_Rules_R5.json. The full exporter is stage R10."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review')); sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
from stage_rig import Posed                                                                # noqa: E402
from rig import blend as B, face as FA, face_blend as FB, motion as P                      # noqa: E402
from rig.core import KEY_ANGLES, PATHS, key_weights, path_direction                        # noqa: E402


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
    for e, l, r in (({'side': FA.LOOK_SIDE}, 'eyeLookOutLeft', 'eyeLookInRight'), ({'side': -FA.LOOK_SIDE}, 'eyeLookInLeft', 'eyeLookOutRight'), ({'up': FA.LOOK_UP}, 'eyeLookUpLeft', 'eyeLookUpRight'), ({'up': -FA.LOOK_DOWN}, 'eyeLookDownLeft', 'eyeLookDownRight')):
        d = points(e)-rest; d[ball] = 0.; o[l], o[r] = d*left[:, None], d*~left[:, None]
    FB.apply({}); return o


def head_colours(hm, skin, eye):
    """Plain colours by part. The slots of the head: skin, white of the eye, iris twice, cornea, teeth, gums and tongue, lips, tear duct."""
    hm.materials.clear(); C = dict(Iris=(.16, .30, .48, 1), Cornea=(1, 1, 1, .06), Teeth=(.86, .83, .77, 1), Mouth=(.42, .10, .09, 1), Lips=(.62, .24, .20, 1)); M = {}
    for n, c in C.items():
        m = M[n] = bpy.data.materials.new(n); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (*c[:3], 1); q['Alpha'].default_value = c[3]
        if c[3] < 1:
            m.surface_render_method = 'BLENDED'; q['Roughness'].default_value = .05
    for m in (skin, eye, M['Iris'], M['Iris'], M['Cornea'], M['Teeth'], M['Mouth'], M['Lips'], M['Lips']):
        hm.materials.append(m)


def main(out):
    F = Posed(samples=1); F.state({}); s = F.s; rig = B.rig(); flesh = B.flesh(); (HERE/'data/Pose_Rules_R5.json').write_text(json.dumps(rules(rig), indent=1)+'\n'); a = B.key_walk(F.arm)
    base = np.asarray(F.m.base); src = F.body.data; me = bpy.data.meshes.new('Body'); me.from_pydata(F.v.astype(np.float32).tolist(), [], [tuple(p.vertices) for p in src.polygons]); uv = src.uv_layers['Body_UV_v14']; q = me.uv_layers.new(name='UV'); x = np.empty(len(src.loops)*2, np.float32); uv.data.foreach_get('uv', x); q.data.foreach_set('uv', x); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); ob = bpy.data.objects.new('BodyMesh', me); s.collection.objects.link(ob); ob.parent = F.arm; ob.modifiers.new('Skeleton', 'ARMATURE').object = F.arm; B._group(ob, rig.names, rig.bone, rig.weight)
    ob.shape_key_add(name='Basis'); keys = sorted(flesh.shape)
    for k in keys:
        b = ob.shape_key_add(name=f'{k[0]}_{k[1]}', from_mix=False); y = F.v.copy(); i, d = flesh.shape[k]; y[i] += d; b.data.foreach_set('co', y.astype(np.float32).ravel())
    for f in range(33):
        ang, root = P.solve(rig, rig.now, P.walk((f % 32)/32)); rig.pose(rig.now, ang, root); w = key_weights(rig, rig.now, rig.local)
        for k in keys:
            b = me.shape_keys.key_blocks[f'{k[0]}_{k[1]}']; b.value = min(1., w.get(k, 0.)); b.keyframe_insert('value', frame=f+1)
    me.shape_keys.animation_data.action.name = 'Walk_shapes'
    F.arm.data.pose_position = 'REST'; face = F.O['HS_Face']; sub = next(m for m in face.modifiers if m.type == 'SUBSURF'); sub.show_viewport = False; bpy.context.view_layer.update(); e = face.evaluated_get(bpy.context.evaluated_depsgraph_get()); hm = bpy.data.meshes.new_from_object(e); hm.name = 'Head'; W = face.matrix_world; hm.transform(W); h = bpy.data.objects.new('HeadMesh', hm); s.collection.objects.link(h)
    ball = np.zeros(len(hm.vertices), bool); ball[:FA.HEAD] = FA.data().lid['ball'] > 0; x = np.empty(len(hm.vertices)*3, np.float32); hm.vertices.foreach_get('co', x); x = x.reshape(-1, 3); h.shape_key_add(name='Basis')
    for n, d in sorted(face_shapes(face, np.array(W), ball).items()):
        d[np.linalg.norm(d, axis=1) < 5e-6] = 0.; b = h.shape_key_add(name=n, from_mix=False); b.data.foreach_set('co', (x+d).astype(np.float32).ravel())
    for n, f, v in (*((f'mouthSmile{s}', 1, .35) for s in FA.SIDES), *((f'eyeBlink{s}', f, v) for s in FA.SIDES for f, v in ((1, 0.), (14, 0.), (17, 1.), (18, 1.), (23, 0.), (33, 0.)))):
        b = hm.shape_keys.key_blocks[n]; b.value = v; b.keyframe_insert('value', frame=f)
    hm.shape_keys.animation_data.action.name = 'Walk_face'
    for g in face.vertex_groups:
        h.vertex_groups.new(name=g.name)
    for m in list(h.modifiers):
        h.modifiers.remove(m)
    h.parent = F.arm; h.modifiers.new('Skeleton', 'ARMATURE').object = F.arm; F.arm.data.pose_position = 'POSE'
    skin = bpy.data.materials.new('Skin'); skin.use_nodes = True; skin.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.72, .50, .42, 1); eye = bpy.data.materials.new('Eye'); eye.use_nodes = True; eye.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.8, .8, .8, 1)
    cover = bpy.data.materials.new('Training cover'); cover.use_nodes = True; cover.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.10, .12, .15, 1); c = np.array([np.mean([base[v] for v in p.vertices], axis=0) for p in me.polygons]); on = (c[:, 2] > .76) & (c[:, 2] < 1.437) & (np.abs(c[:, 0]) < .278); me.materials.append(skin); me.materials.append(cover); me.polygons.foreach_set('material_index', on.astype(int).tolist()); head_colours(hm, skin, eye); hm.polygons.foreach_set('material_index', [p.material_index for p in face.data.polygons]); hm.polygons.foreach_set('use_smooth', [True]*len(hm.polygons))
    for o in s.objects:
        o.select_set(False)
    for o in (F.arm, ob, h):
        o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = F.arm; s.frame_start, s.frame_end = 1, 33; s.render.fps = 30; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_nla_strips_merged_animation_name='Walk', export_morph=True, export_morph_normal=False, export_def_bones=True, export_frame_range=True, export_force_sampling=True, export_yup=True, export_apply=False); print('GLB', out, Path(out).stat().st_size)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else HERE/'export/HS_Start_Figure_Walk.glb')
