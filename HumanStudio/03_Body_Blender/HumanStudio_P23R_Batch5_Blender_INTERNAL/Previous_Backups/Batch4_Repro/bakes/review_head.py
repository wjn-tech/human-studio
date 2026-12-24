import bpy,hashlib,json,numpy as np
from mathutils import Vector
from pathlib import Path
P=Path('P23R_B4/bakes').resolve()
h=next(o for o in bpy.context.scene.objects if o.name.startswith('Head Canonical V2'))
sc=bpy.context.scene
for o in sc.objects:o.hide_render=o!=h
rep=json.loads((P/'Head_V2_Bake_Report.json').read_text())
rep['normalization_gate']=rep['normalization_gate'].replace('1.417-1.470m','1.497-1.530m')
coords=np.empty(3*len(h.data.vertices),dtype='<f4');h.data.vertices.foreach_get('co',coords)
rep['head_basis_sha256']=hashlib.sha256(coords.tobytes()).hexdigest()
rep['head_ordered_topology_sha256']=hashlib.sha256(np.array([len(q.vertices) for q in h.data.polygons],dtype='<u4').tobytes()+np.array([v for q in h.data.polygons for v in q.vertices],dtype='<u4').tobytes()).hexdigest()
rep['file_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(P.glob('Head_V2_*.png'))}
(P/'Head_V2_Bake_Report.json').write_text(json.dumps(rep,indent=2)+'\n')
sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_x=420;sc.render.resolution_y=520;sc.render.resolution_percentage=100
cam=bpy.data.objects.new('Proof camera',bpy.data.cameras.new('Proof camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.249
center=Vector((0.,-.047,1.580));cam.location=(.24,-.44,1.6);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
if sc.world is None:sc.world=bpy.data.worlds.new('Proof World')
sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.20
for name,p,e,s in [('Key',(-.28,-.3,1.83),17,.38),('Fill',(.27,-.2,1.65),11,.32)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=e;d.size=s;o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
mat=bpy.data.materials.new('Proof only | clay');mat.use_nodes=True;h.data.materials.clear();h.data.materials.append(mat)
for f in h.data.polygons:f.material_index=0
nt=mat.node_tree; b=nt.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(.28,.22,.19,1);b.inputs['Roughness'].default_value=.53
def render(name):
 sc.render.filepath=str(P/name);bpy.ops.render.render(write_still=True)
render('Review_Head_Procedural_Clay.png')
uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=rep['atlas']
im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(P/'Head_V2_Normal_OpenGL.png'));im.image.colorspace_settings.name='Non-Color';nt.links.new(uv.outputs[0],im.inputs['Vector'])
norm=nt.nodes.new('ShaderNodeNormalMap');norm.space='TANGENT';norm.uv_map=rep['atlas'];norm.inputs['Strength'].default_value=.23
nt.links.new(im.outputs['Color'],norm.inputs['Color']);nt.links.new(norm.outputs['Normal'],b.inputs['Normal'])
render('Review_Head_Atlas_023.png')
