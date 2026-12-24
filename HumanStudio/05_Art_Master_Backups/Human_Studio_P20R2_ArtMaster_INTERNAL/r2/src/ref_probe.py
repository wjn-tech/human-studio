import bpy,numpy as np
from pathlib import Path
P=Path('r2/work')
B=Path('f01/in/official_human_v141.blend')
with bpy.data.libraries.load(str(B.resolve()),link=False) as(src,dst):
 dst.objects=['GEO-body_female_realistic']
o=dst.objects[0];m=o.data;m.calc_loop_triangles()
np.savez_compressed(P/'candidate_B.npz',V=np.array([v.co[:] for v in m.vertices]),T=np.array([t.vertices[:] for t in m.loop_triangles]),matrix=np.array(o.matrix_world))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(next(Path('f01/in').rglob('*.glb')).resolve()))
o=next(o for o in bpy.context.scene.objects if o.type=='MESH')
print('materials',[(m.name, [(n.name,n.type, (n.image.name,tuple(n.image.size)) if n.type=='TEX_IMAGE' and n.image else '') for n in m.node_tree.nodes]) for m in o.data.materials])
m=o.data
uv=np.array([q.uv[:] for q in m.uv_layers[0].data],np.float32);loop=np.array([l.vertex_index for l in m.loops],int)
pc=next(n for n in m.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
start=pc.inputs['Base Color'].links[0].from_node
if start.type=='TEX_IMAGE':
 im=start.image;print('Base',im.name,im.size[:]);im.scale(1536,1536);a=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(a)
 np.savez_compressed(P/'texture_mask.npz',uv=uv,loop=loop,rgba=(a.reshape((1536,1536,4))*255+.5).astype(np.uint8))
