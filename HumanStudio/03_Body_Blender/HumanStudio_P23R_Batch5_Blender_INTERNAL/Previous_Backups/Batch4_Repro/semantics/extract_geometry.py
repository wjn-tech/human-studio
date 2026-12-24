"""Read approved integrated V2 scene, export numerical QA inputs without mutating files."""
import bpy,numpy as np,json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent;source=Path(bpy.data.filepath)
head=next(o for o in bpy.data.objects if o.name.startswith('Head Canonical V2'))
body=next(o for o in bpy.data.objects if o.name.startswith('Body Canonical'))
bridge=next(o for o in bpy.data.objects if o.name.startswith('HS_V2_Neck'))
def a(o):
 m=o.data;v=np.array([x.co[:] for x in m.vertices],np.float32);M=np.array(o.matrix_world,float);world=v.astype(float)@M[:3,:3].T+M[:3,3]
 counts=np.array([len(p.vertices) for p in m.polygons],np.uint32);flat=np.array([i for p in m.polygons for i in p.vertices],np.uint32);uv=np.array([u.uv[:] for u in m.uv_layers.active.data],np.float32) if m.uv_layers.active else np.empty((0,2),np.float32);edges=np.array([e.vertices[:] for e in m.edges],np.uint32)
 return v,world,counts,flat,uv,edges
def dig(a):return hashlib.sha256(a.tobytes()).hexdigest()
v,w,c,f,u,e=a(head);bv,bw,bc,bf,bu,be=a(body);nv,nw,nc,nf,nu,ne=a(bridge)
np.savez_compressed(D/'Approved_Head_Geometry_Reference.npz',v=v,world=w,counts=c,flat=f,uv=u,edges=e,body_world=bw,neck_world=nw,neck_counts=nc,neck_flat=nf)
meta={'sourceFile':source.name,'sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'objects':{}}
for obj,arrays in [(head,(v,w,c,f,u,e)),(body,(bv,bw,bc,bf,bu,be)),(bridge,(nv,nw,nc,nf,nu,ne))]:
 x,world,counts,flat,uv,edges=arrays
 meta['objects'][obj.name]={'vertices':len(x),'faces':len(counts),'corners':len(flat),'positionsSha256':dig(x),'worldPositionsSha256':dig(world),'topologySignature':hashlib.sha256(counts.astype('<u4').tobytes()+flat.astype('<u4').tobytes()).hexdigest(),'uvSha256':dig(uv),'matrixWorld':np.array(obj.matrix_world).tolist(),'vertexGroups':{g.name:[v.index for v in obj.data.vertices if any(k.group==g.index for k in v.groups)] for g in obj.vertex_groups}}
for obj in [o for o in bpy.data.objects if o.name.startswith(('HS_V2_Eye','HS_V2_LidInner','V2 | jaw reference','V2 | inner lips','V2 | Lower dental','V2 | Upper dental','V2 | Tongue','V2 | Nasal vestibule','Brow_'))]:
 meta['objects'][obj.name]={'type':obj.type,'matrixWorld':np.asarray(obj.matrix_world).tolist(),'locationWorld':list(obj.matrix_world.translation),'customProps':{k:obj[k].to_list() if hasattr(obj[k],'to_list') else obj[k] for k in obj.keys() if k!='_RNA_UI'},'vertices':len(obj.data.vertices) if obj.type=='MESH' else None}
 if obj.type=='MESH':
  vv,ww,cc,ff,uu,ee=a(obj)
  meta['objects'][obj.name]['topologySignature']=hashlib.sha256(cc.astype('<u4').tobytes()+ff.astype('<u4').tobytes()).hexdigest()
  meta['objects'][obj.name]['boundsWorld']=[ww.min(0).tolist(),ww.max(0).tolist()]
  # Retain actual component points only if necessary for surface-proxy eyebrow landmarks.
  if obj.name.startswith('Brow_'):np.save(D/('Brow_'+obj.name[5]+'_world.npy'),ww)
(D/'Approved_Head_Geometry_Metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
print('EXTRACT',meta['sourceSha256'],len(v),len(c),v.min(0),v.max(0))
