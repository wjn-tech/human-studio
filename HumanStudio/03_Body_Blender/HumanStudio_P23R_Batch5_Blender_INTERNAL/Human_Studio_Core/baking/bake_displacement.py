"""Body-only neutral signed normal-ray displacement and UV confidence."""
import hashlib,json,os,sys,time,subprocess
from pathlib import Path
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

R=Path(__file__).resolve().parent
MASTER=Path(os.environ.get('HS_BAKE_MASTER',R.parents[2]/'p235/out/Female_Parametric_Master_v02b5.blend'))
bpy.ops.wm.open_mainfile(filepath=str(MASTER.resolve()),load_ui=False)
a,b=(bpy.data.objects[n] for n in ('Body Canonical | P2.1 v14 Long Arc Toe Ends','Body Art Master | R9 final axilla'))
n=int(sys.argv[-1])
for obj in (a,b):
 if not np.allclose(np.asarray(obj.matrix_world),np.eye(4),atol=1.e-8):
  raise AssertionError('source and target not identity in metres')
def read_mesh(obj):
 m=obj.data;m.calc_loop_triangles()
 def arr(rows,prop,dtype,k):
  out=np.empty(len(rows)*k,dtype=dtype);rows.foreach_get(prop,out)
  return out.reshape((-1,k))
 v=arr(m.vertices,'co',np.float32,3)
 f=arr(m.loop_triangles,'vertices',np.int32,3)
 loop=arr(m.loop_triangles,'loops',np.int32,3)
 normals=arr(m.corner_normals,'vector',np.float32,3)
 uv=arr(m.uv_layers.active.data,'uv',np.float32,2) if m.uv_layers else None
 return v,f,loop,normals,uv
v,f,loop,normals,uv=read_mesh(a);hp,hf,_,_,_=read_mesh(b)
tree=BVHTree.FromPolygons(hp.tolist(),hf.tolist(),all_triangles=True,epsilon=0.)
tile_xy=np.floor(uv[loop].mean(1)).astype(int)
assert (np.floor(uv[loop])==tile_xy[:,None,:]).all()
face_tiles=1001+tile_xy[:,0]+10*tile_xy[:,1]
exe=Path('/tmp/hs_bake_raster')
subprocess.check_call(['g++','-O3','-std=c++17',str(R/'raster_uv.cpp'),'-o',str(exe)])
def bake(tile):
 print('Preparing atlas',n,tile,flush=True)
 binpath=Path(f'/tmp/hs_uvatlas_{n}_{tile}.bin');uvpath=Path(f'/tmp/hs_body_uvs_{tile}.bin')
 tile0=tile-1001;offset=np.array([tile0%10,tile0//10],np.float32)
 face_map=np.flatnonzero(face_tiles==tile)
 (uv[loop[face_map]]-offset).astype('<f4',copy=False).tofile(uvpath)
 atlas=json.loads(subprocess.check_output([str(exe),str(n),str(uvpath),str(binpath)]))
 a0=np.memmap(binpath,mode='r',dtype=[('id','<i4'),('w1','<f4'),('w2','<f4')],shape=(n*n,))
 overlap=np.memmap(binpath,mode='r',dtype='uint8',offset=(n*n*12),shape=(n*n,))
 idx=np.flatnonzero((a0['id']>=0)&(~overlap.astype(bool)))
 ids=face_map[a0['id'][idx]];tri=f[ids];tloop=loop[ids]
 u=a0['w1'][idx];w=a0['w2'][idx];bw=np.column_stack([1-u-w,u,w])
 p=np.einsum('ij,ijk->ik',bw,v[tri])
 N=np.einsum('ij,ijk->ik',bw,normals[tloop])
 N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
 del bw,tri,tloop,u,w
 print('Atlas',atlas,'ray jobs',len(idx),flush=True)
 eps=2.e-6;rmax=.006
 distance=np.full(n*n,np.nan,np.float32);modes=np.zeros(n*n,np.uint8)
 start=time.monotonic()
 rays=tree.ray_cast
 for i,((x,y,z),(nx,ny,nz)) in enumerate(zip(p.tolist(),N.tolist())):
  choices=[]
  for sgn in (1,-1):
   sx,sy,sz=sgn*nx,sgn*ny,sgn*nz
   hit,hn,hid,hd=rays((x+eps*sx,y+eps*sy,z+eps*sz),(sx,sy,sz),rmax)
   if hit is not None and hn.x*nx+hn.y*ny+hn.z*nz>.55:
    choices.append((hd+eps,sgn))
  if choices:
   d,s=min(choices);distance[idx[i]]=d*s;modes[idx[i]]=1
  if i and i%200000==0:print(i,len(idx),round(time.monotonic()-start,1),flush=True)
 np.savez_compressed(R/f'_ray_fields_{n}.{tile}.npz',distance=distance.reshape(n,n),mode=modes.reshape(n,n),face=a0['id'].reshape(n,n),overlap=overlap.reshape(n,n))
 def quant(d):return [float(z) for z in np.quantile(d,[0,.01,.05,.5,.95,.99,1])] if len(d) else []
 zone_masks={
  'neck_boundary':p[:,2]>=1.46,
  'hands':(np.abs(p[:,0])>=.59)&(p[:,2]>1.25),
  'feet':p[:,2]<=.15,
  'axilla_sides':(p[:,2]>1.26)&(p[:,2]<1.46)&(np.abs(p[:,0])>.10)&(np.abs(p[:,0])<.26),
  'torso':(p[:,2]>.78)&(p[:,2]<1.46)&(np.abs(p[:,0])<=.17),
  'legs':(p[:,2]>.15)&(p[:,2]<=.78),
 }
 valid=np.isfinite(distance[idx]);res={}
 for k,mask in zone_masks.items():
  mask=mask.astype(bool); d=distance[idx[mask&valid]]
  res[k]={'eligible_texels':int(mask.sum()),'valid_texels':len(d),'hit_pct':float(100*len(d)/max(1,mask.sum())), 'signed_mm_q':quant(d*1000)}
 report={**atlas,'tile':tile,'resolution':n,'eligible_texels':len(idx),'valid_texels':int(valid.sum()),'miss_texels':int((~valid).sum()),
  'valid_pct':float(np.mean(valid)*100),'signed_displacement_mm_q0_q01_q05_q50_q95_q99_q100':quant(distance[idx][valid]*1000),
  'absolute_displacement_mm_q0_q01_q05_q50_q95_q99_q100':quant(abs(distance[idx][valid])*1000),
  'zones':res,'normal_dot_threshold':.55,'radius_m':rmax,
  'uv_sha256_float32_le':hashlib.sha256(uv.astype('<f4',copy=False).tobytes()).hexdigest(),
  'mesh':a.name,'high':b.name}
 (R/f'_Ray_Bake_Report_{n}.{tile}.json').write_text(json.dumps(report,indent=2))
 print(json.dumps(report),flush=True)

 binpath.unlink(missing_ok=True);uvpath.unlink(missing_ok=True)
 return report
reports=[bake(int(tile)) for tile in np.unique(face_tiles)]
(R/f'Ray_Bake_Report_{n}_UDIM.json').write_text(json.dumps(reports,indent=2))
