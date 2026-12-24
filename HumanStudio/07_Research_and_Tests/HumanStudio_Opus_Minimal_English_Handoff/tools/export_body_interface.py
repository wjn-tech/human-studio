"""Run in Blender with the preserved P23R Batch5 integrated master open. Never save edits to the original."""
import bpy,numpy as np,pathlib,hashlib,json,sys
dest=pathlib.Path(sys.argv[-1]);dest.mkdir(exist_ok=True,parents=True)
b=bpy.data.objects['Body Canonical | P2.1 v14 Long Arc Toe Ends'];h=bpy.data.objects['Head Canonical V2 | candidate | source-first'];neck=bpy.data.objects['HS_V2_Neck | collar bridge']
def arrays(o):
 v=np.array([o.matrix_world@x.co for x in o.data.vertices],dtype=np.float32)
 counts=np.array([len(p.vertices) for p in o.data.polygons],dtype=np.uint8)
 flat=np.array([q for p in o.data.polygons for q in p.vertices],dtype=np.uint32)
 uv=np.array([x.uv[:] for x in o.data.uv_layers.active.data],dtype=np.float32) if o.data.uv_layers.active else np.empty((0,2),dtype=np.float32)
 return v,counts,flat,uv
V,c,f,uv=arrays(b);nv,nc,nf,nu=arrays(neck);hv,hc,hf,hu=arrays(h)
np.savez_compressed(dest/'Frozen_Body_And_Neck_Interface.npz',body_world_m=V,body_face_counts=c,body_face_indices=f,body_uv_corner=uv,neck_world_m=nv,neck_face_counts=nc,neck_face_indices=nf,old_head_world_m=hv,old_head_face_counts=hc,old_head_face_indices=hf)
json.dump({'body_vertices':len(V),'body_faces':len(c),'body_corners':len(f),'body_uv':b.data.uv_layers.active.name,'body_face_index_sha256':hashlib.sha256(f.tobytes()).hexdigest(),'neck_vertices':len(nv),'old_head_vertices':len(hv),'notes':'Frozen neutral reference, not body engine or re-approved face. Preserve body topology and geometry. Old head and neck only illustrate existing boundary interface.'},open(dest/'Frozen_Body_And_Neck_Integrity.json','w'),indent=2)
