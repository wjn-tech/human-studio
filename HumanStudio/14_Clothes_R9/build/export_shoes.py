"""Shoes for a game engine: python build/export_shoes.py pumps [OUT.glb]
Both shoes as one mesh on the skeleton of the character, held by foot, toes and lower leg, with colour, relief, roughness and metal as pictures. The mesh is the T-pose without a heel, worked back from the shoe she wears, so with the
turns below it lies exactly where it lies in Blender. OUT.stand.json tells how foot and toes turn and shift and how much higher she stands: the same numbers as in Blender, to be added to every pose. In heels it also holds the shape of
the foot (heel bone, bend of the middle foot, tendon) as shifts of skin points before the skeleton, a morph target. The full exporter is stage R10."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'review'))
from bench import *                                                                        # noqa: E402,F403
from clothes import shoes as F                                                             # noqa: E402
from clothes.fit import DATA                                                               # noqa: E402
from soft.blend import get                                                                 # noqa: E402


def main(name='pumps', out=None, colours=None):
    import cv2
    out = Path(out or HERE/f'export/HS_shoes_{name}.glb'); out.parent.mkdir(exist_ok=True); figure({}, {}); wear(); F.change(s, name); r = B.rig(); st = motion.shod(r, r.now); q = F.load(name); colours = colours or q['spec']['colours']; pose('T-pose'); M = C.matrices(r); v = get(F.on().evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices, 'co', 3).astype(float)-(0, 0, C.outfit_heel()); n = len(q['v']); wb, wc = q['wb'].astype(float), q['wc'].astype(float)
    for i, side in enumerate(('Left', 'Right')):                     # back to the feet without a heel
        T = sum(w[:, None, None]*M[r.row[side+b]] for b, w in (('Foot', 1-wb-wc), ('Toes', wb), ('LowerLeg', wc))); k = slice(i*n, i*n+n); v[k] = np.linalg.solve(T[:, :, :3], (v[k]-T[:, :, 3])[..., None])[..., 0]
    shape = {k: dict(points=i.tolist(), shifts=np.round(d, 6).tolist()) for k, (i, d) in motion.foot_shape(r, r.now, r.body).items()}; F.change(s, None); pose('T-pose')
    me = F.mesh(name); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update(); [me.attributes.remove(x) for x in list(me.attributes) if x.name.startswith('HC_')]; me.color_attributes.remove(me.color_attributes['HS_Tissue_View']); ob = bpy.data.objects.new('Shoes', me); s.collection.objects.link(ob)
    m_ = cv2.imread(str(DATA/f'textures/shoes_{name}_areas.png')).astype(np.float32)[..., ::-1]/255; d = cv2.imread(str(DATA/f'textures/shoes_{name}_detail.jpg')).astype(np.float32)[..., ::-1]/255; c = np.broadcast_to(np.array(colours[3], np.float32), m_.shape).copy()
    for i in range(3):
        c += (np.array(colours[i], np.float32)-c)*m_[..., i:i+1]
    c += ((np.array((.83, .62, .34) if q['spec']['gold'] else (.74, .73, .71), np.float32))-c)*d[..., 2:]; c = np.clip(c*d[..., :1]*2, 0, 1); c = np.where(c < .0031308, c*12.92, 1.055*c**(1/2.4)-.055); tmp = Path('/tmp/hs_shoe_export'); tmp.mkdir(exist_ok=True); cv2.imwrite(str(tmp/f'{name}_color.jpg'), (c[..., ::-1]*255+.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    m = bpy.data.materials.new('Shoes'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; p = N['Principled BSDF']; im = {}
    for k, path, space in (('c', tmp/f'{name}_color.jpg', 'sRGB'), ('o', DATA/f'textures/shoes_{name}_detail.jpg', 'Non-Color'), ('n', DATA/f'textures/shoes_{name}_normal.jpg', 'Non-Color')):
        x = N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(str(path)); x.image.colorspace_settings.name = space; im[k] = x.outputs[0]
    e = N.new('ShaderNodeSeparateColor'); g = N.new('ShaderNodeNormalMap'); L.new(im['c'], p.inputs['Base Color']); L.new(im['o'], e.inputs[0]); L.new(e.outputs[1], p.inputs['Roughness']); L.new(e.outputs[2], p.inputs['Metallic']); L.new(im['n'], g.inputs['Color']); L.new(g.outputs[0], p.inputs['Normal']); me.materials.clear(); me.materials.append(m)
    for i, side in enumerate(('Left', 'Right')):
        for b, w in (('Foot', 1-q['wb']-q['wc']), ('Toes', q['wb']), ('LowerLeg', q['wc'])):
            g = ob.vertex_groups.new(name=side+b); [g.add([int(j)+i*n], float(w[j]), 'REPLACE') for j in np.flatnonzero(w > .002)]
    ob.parent = arm; ob.modifiers.new('Skeleton', 'ARMATURE').object = arm; tri = q['spec']['triangles']; g = lambda A: [round(float(x), 5) for x in __import__('mathutils').Matrix(A.tolist()).to_euler()]; out.with_suffix('.stand.json').write_text(json.dumps(dict(schema='human-studio-shoes/1', shoe=name, title=q['spec']['title'], triangles=tri, foot_turn_about_side_axis_degrees=round(st['pitch'], 3), toes_turn_about_side_axis_degrees=round(-st['pitch']-q['spec']['toes'], 3), axis='x of the T-pose, positive lifts the heel. Turn Foot against LowerLeg and Toes against Foot, after the turns of the pose', foot_shift_before_the_turn_of_the_shoe=[round(float(x), 6) for x in st['foot'].T@st['step']], toes_shift=[round(float(x), 6) for x in st['slide']], bend_of_the_middle_foot_degrees=st['arch'], shape_of_the_foot=shape, shape_note='shifts of skin points of the body in the T-pose, metres, x outwards of the figure, y back, z up; before the skeleton', hips_higher_metres=round(st['lift'], 5), hide_below='skin of the foot, for closed shoes'), indent=1))
    for x in s.objects:
        x.select_set(False)
    for x in (arm, ob):
        x.hide_set(False); x.hide_viewport = False; x.select_set(True)
    bpy.context.view_layer.objects.active = arm; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=False, export_def_bones=True, export_yup=True, export_apply=False, export_image_format='AUTO'); print('GLB', out, round(out.stat().st_size/1e6, 1), 'MB', tri, 'triangles'); return out


if __name__ == '__main__':
    main(*sys.argv[1:])
