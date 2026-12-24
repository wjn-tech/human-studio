"""Read actual previous and delivered .blend files and compare all mesh geometry, UV and normals."""
import bpy,numpy as np,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent;D=R.parent/'delivery'
def sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def sig(o):
 m=o.data
 def arr(col,prop,n,dtype=np.float32):
  a=np.empty(len(col)*n,dtype);col.foreach_get(prop,a);return sha(a)
 f=arr(m.polygons,'loop_total',1,np.int32);l=arr(m.loops,'vertex_index',1,np.int32);v=arr(m.vertices,'co',3);ns=arr(m.corner_normals,'vector',3);u={x.name:arr(x.data,'uv',2)for x in m.uv_layers}
 return [len(m.vertices),len(m.polygons),v,l,f,ns,u,m.uv_layers.active.name if m.uv_layers.active else None,np.asarray(o.matrix_world).tolist()]
def snapshot():return {o.name:sig(o) for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(R.parent.parent/'Neck_R4/revised/Female_Integrated_Master_V2_NeckSeamRefined.blend'));before=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(D/'Female_Integrated_Master_V2_Batch4.blend'));after=snapshot()
assert before==after,[(k,before.get(k),after.get(k))for k in set(before)|set(after)if before.get(k)!=after.get(k)][:1]
assert all(i.packed_file for i in bpy.data.images if i.name.startswith('Iris_V2'))
assert not any(i.name.startswith('Head_V2_Normal')or 'Source_BaseColor' in i.name for i in bpy.data.images)
report={'protected_mesh_count':len(before),'all_coordinates_topology_uv_corner_normals_transforms_exact':True,'default_source_derived_images_active':False,'packed_iris_textures':[i.name for i in bpy.data.images if i.name.startswith('Iris_V2')],'head_geometry_fingerprint':after['Head Canonical V2 | candidate | source-first'],'body_geometry_fingerprint':after['Body Canonical | P2.1 v14 Long Arc Toe Ends']}
(R/'Batch4_Protected_Assets_Report.json').write_text(json.dumps(report,indent=2));print('PROTECTED_PASS',len(before))
