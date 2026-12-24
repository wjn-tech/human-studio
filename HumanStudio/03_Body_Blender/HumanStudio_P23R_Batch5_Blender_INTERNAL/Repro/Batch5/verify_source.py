"""B4 actual neutral scene and archive fingerprint parity; never saves a .blend."""
import numpy as np, bpy,hashlib,json,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent; src=OUT.parent.parent/'B5_input/B4'
R=json.loads((src/'Validation/Batch4_Protected_Assets_Report.json').read_text())
S=bpy.context.scene
def sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def sig(o):
 m=o.data
 def arr(col,prop,n,dtype=np.float32):
  a=np.empty(len(col)*n,dtype);col.foreach_get(prop,a);return sha(a)
 f=arr(m.polygons,'loop_total',1,np.int32);l=arr(m.loops,'vertex_index',1,np.int32);v=arr(m.vertices,'co',3);ns=arr(m.corner_normals,'vector',3);u={x.name:arr(x.data,'uv',2)for x in m.uv_layers}
 return [len(m.vertices),len(m.polygons),v,l,f,ns,u,m.uv_layers.active.name if m.uv_layers.active else None,np.asarray(o.matrix_world).tolist()]
actual={}
for name,key in [('Head Canonical V2 | candidate | source-first','head'),('Body Canonical | P2.1 v14 Long Arc Toe Ends','body')]:
 o=S.objects.get(name);assert o is not None
 v=sig(o);assert v==R[f'{key}_geometry_fingerprint'],key
 actual[key]=dict(name=name,coords_sha256=v[2],index_sha256=v[3],face_counts_sha256=v[4],corner_normals_sha256=v[5],uv_sha256=v[6],active_uv=v[7],matrix_world=v[8])
p=Path(bpy.data.filepath); archive_hash=(OUT/'source_before.sha256').read_text().split()[0]
hashnow=h=hashlib.sha256(p.read_bytes()).hexdigest()
assert hashnow==archive_hash
q={'actual_blend_hash_identical_before_and_after_runtime_tests':True,'source_sha256':hashnow,'head_body_archive_fingerprint_exact':True,'archive_note':'Archived B4 fingerprints recomputed here on the actual neutral mesh; retained earlier before/after B4 proof, not claimed as direct reload of a pre-B4 .blend.', 'mesh_fingerprints':actual}
(OUT/'Blender_Source_Integrity_Batch5.json').write_text(json.dumps(q,indent=2)+'\n')
print(q)
