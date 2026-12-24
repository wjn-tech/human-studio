"""Save batch5 integrated canonical review master, no geometry or shader edits."""
import bpy,hashlib,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parent;D=R.parent/'delivery/Blender';D.mkdir(parents=True,exist_ok=True)
def fp(o):
 m=o.data
 def a(col,key,n,dtype):
  p=np.empty(len(col)*n,dtype);col.foreach_get(key,p);return hashlib.sha256(p.tobytes()).hexdigest()
 return {'vertices':len(m.vertices),'faces':len(m.polygons),'xyz':a(m.vertices,'co',3,np.float32),'face_counts':a(m.polygons,'loop_total',1,np.int32),'indices':a(m.loops,'vertex_index',1,np.int32),'normals':a(m.corner_normals,'vector',3,np.float32),'uv':{l.name:a(l.data,'uv',2,np.float32)for l in m.uv_layers},'matrix':np.asarray(o.matrix_world).tolist()}
objects={o.name:fp(o)for o in bpy.data.objects if o.type=='MESH'}
scene=bpy.context.scene
scene['HS_head_status']='V2 P23R Batch5 fully integrated static asset candidate; previous Batch4 approved; final Batch5 review pending'
scene['HS_production_release_allowed']=False
scene['HS_commercial_clearance']='INTERNAL ONLY: original AI-derived geometry/texture rights remain unverified'
scene['HS_face_Morph_status']='Deferred until final art acceptance and dedicated phase'
scene['HS_skeleton_status']='Not production rigged; static engineering asset only'
# All 37 approved semantic fields remain present.
head=next(o for o in scene.objects if o.name.startswith('Head Canonical V2'));fields=[x.name for x in head.data.attributes if x.name.startswith('HS_V2_sem_')]
assert len(fields)==37
assert {o.name:fp(o)for o in bpy.data.objects if o.type=='MESH'}==objects
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Female_Integrated_Master_V2.blend'),compress=True)
report={'status':'static integrated candidate, final user review pending','approved_batch4_source_sha256':hashlib.sha256((R.parent.parent/'B5_input/B4/Female_Integrated_Master_V2_Batch4.blend').read_bytes()).hexdigest(),'saved_blend_sha256':hashlib.sha256((D/'Female_Integrated_Master_V2.blend').read_bytes()).hexdigest(),'all_mesh_coordinates_topology_uv_and_normals_unchanged':True,'mesh_object_count':len(objects),'head_semantic_attributes':fields,'head':objects[head.name],'body':objects[next(o.name for o in scene.objects if o.name.startswith('Body Canonical'))], 'notes':'No commercial release flag, no facial Morph or production rig.'}
(R/'Blender_Master_Protection_Report.json').write_text(json.dumps(report,indent=2));print('Saved exact geometry V2 Batch5 master')
