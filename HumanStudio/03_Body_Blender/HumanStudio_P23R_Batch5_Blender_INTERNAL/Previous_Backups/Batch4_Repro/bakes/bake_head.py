import bpy,numpy as np,json,hashlib,struct,zlib,sys,os,time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path(os.getenv('HS_BAKE_OUT','P23R_B4/bakes')); P.mkdir(exist_ok=True,parents=True); S=Path('P23R_B4_input')
N=int(os.getenv('HS_BAKE_RES','1024')); start=time.time()
head=next(o for o in bpy.data.objects if o.name.startswith('Head Canonical V2'))
def get(coll,key,dim=3,dtype=np.float32):
 a=np.empty(len(coll)*dim,dtype);coll.foreach_get(key,a);return a.reshape(-1,dim)
def geom(o):
 m=o.data;m.calc_loop_triangles();v=get(m.vertices,'co')
 W=np.array(o.matrix_world); A=W[:3,:3]
 return m,v@A.T+W[:3,3],get(m.loop_triangles,'vertices',3,np.int32),get(m.loop_triangles,'loops',3,np.int32),A
m,v,f,l,A=geom(head)
uv=get(m.uv_layers.active.data,'uv',2)
uv_sha=hashlib.sha256(uv.tobytes()).hexdigest()
m.calc_tangents(uvmap=m.uv_layers.active.name)
n=get(m.corner_normals,'vector') @ np.linalg.inv(A); t=get(m.loops,'tangent')@A.T; s=get(m.loops,'bitangent_sign',1)
with bpy.data.libraries.load(str((S/'Female_Head_ArtMaster_V2.blend').resolve())) as (lib,dst):
 dst.objects=[next(n for n in lib.objects if n.startswith('Head Art Master V2'))]
src=dst.objects[0]; sm,sv,sf,sl,_=geom(src)
SW=np.array(json.load(open(S/"v10/out/Head_Topology_Spec_V2_Candidate_v10.json"))["source_local_transform"]); sv=get(sm.vertices,'co')@SW[:3,:3].T+SW[:3,3]
suv=get(sm.uv_layers.active.data,'uv',2)
bvh=BVHTree.FromPolygons(sv.tolist(),sf.tolist(),all_triangles=True)
print('bounds',v.min(0),v.max(0),sv.min(0),sv.max(0),'W',src.matrix_world,flush=True)
mat=src.data.materials[0]; shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
node=shader.inputs['Base Color'].links[0].from_node
print('Albedo linked from',node.name,node.type,flush=True)
img=node.image if node.type=='TEX_IMAGE' else None
ci=None
if img:
 filename=img.name
 # Blender pixels are scene-linear for this color image. Scale private in-memory ID, not source file.
 if max(img.size)>4096: img.scale(4096,4096)
 iw,ih=img.size;ci=np.empty(iw*ih*4,np.float32);img.pixels.foreach_get(ci);ci=ci.reshape(ih,iw,4)
def norm(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)
def bary(p,T):
 a,b,c=T; AB,AC=b-a,c-a; D=p-a
 aa,ac,cc=AB@AB,AB@AC,AC@AC
 den=aa*cc-ac*ac
 if abs(den)<1e-21:return np.array([1.,0.,0.])
 u=(cc*(D@AB)-ac*(D@AC))/den;w=(aa*(D@AC)-ac*(D@AB))/den
 return np.array([1-u-w,u,w])
def blend(a,l,h):
 q=min(1.,max(0.,(a-l)/(h-l)));return q*q*(3-2*q)
mask=np.zeros((N,N),bool); overlap=0
hn=np.zeros((N,N,3),np.float32);hn[:]=[0,0,1]
dist=np.zeros((N,N),np.float32); conf=np.zeros((N,N),np.float32)
accepted=np.zeros((N,N),bool); region=np.zeros((N,N),np.uint8); rgb=np.zeros((N,N,3),np.float32)
zz=np.array([0.,0.,1.])
tri_boundary={}
for tri in f:
 for i in range(3):
  e=tuple(sorted((tri[i],tri[(i+1)%3])));tri_boundary[e]=tri_boundary.get(e,0)+1
boundary=np.unique([x for e,c in tri_boundary.items() if c==1 for x in e])
edgepts=v[boundary]
from mathutils.kdtree import KDTree
kd=KDTree(len(edgepts))
for i,p in enumerate(edgepts):kd.insert(p,i)
kd.balance()
for fi,(vs,ls) in enumerate(zip(f,l)):
 if fi%8000==0:print(f"raster {fi}/{len(f)}",time.time()-start,flush=True)
 U=uv[ls]*N-.5
 lo=np.maximum(np.floor(U.min(0)).astype(int),0); hi=np.minimum(np.ceil(U.max(0)).astype(int),N-1)
 if np.any(lo>hi): continue
 a,b,c=U; ba=b-a;ca=c-a
 det=ba[0]*ca[1]-ba[1]*ca[0]
 if abs(det)<1e-9:continue
 X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
 u=((X-a[0])*ca[1]-(Y-a[1])*ca[0])/det
 w=(ba[0]*(Y-a[1])-ba[1]*(X-a[0]))/det
 ok=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7)
 X,Y=X[ok],Y[ok]; B=np.stack((1-u[ok]-w[ok],u[ok],w[ok]),axis=-1)
 overlap+=int(mask[Y,X].sum()); new=~mask[Y,X]; X,Y,B=X[new],Y[new],B[new];mask[Y,X]=True
 if len(X)==0:continue
 ps=B@v[vs]; ns=norm(B@n[ls]); ts=B@t[ls]; ts=norm(ts-(ts*ns).sum(1)[:,None]*ns); ss=np.where((B@s[ls])[:,0]>=0,1.,-1.)
 for iy,ix,p,nn,tt,sg in zip(Y,X,ps,ns,ts,ss):
  bb=np.array([nn[1]*tt[2]-nn[2]*tt[1], nn[2]*tt[0]-nn[0]*tt[2], nn[0]*tt[1]-nn[1]*tt[0]])*sg
  z=p[2]; hdist=kd.find(p)[2]
  # Fixed rim/neck and aperture distance are conservative; project elsewhere independently of gating.
  edge=blend(hdist,.0014,.006)
  neck=blend(z,1.497,1.530)
  gate=edge*neck
  region[iy,ix]=1 if z<1.530 else 2 if hdist<.006 else 3
  candidates=[]
  for side in (-1,1):
   hit,Nh,i,dd=bvh.ray_cast(Vector(p-nn*.000003*side),Vector(nn*side),.008)
   if hit is not None:
    sn=np.array(Nh)
    dot=sn@nn
    if dot>.48:candidates.append((abs(dd),side*(dd-.000003),dot,i,np.array(hit),sn))
  if not candidates:continue
  _,d,dot,i,hit,sn=min(candidates,key=lambda x:x[0]); accepted[iy,ix]=True
  dist[iy,ix]=d
  gain=float(gate*(1-blend(abs(d),.0013,.0038))*blend(dot,.53,.90))
  conf[iy,ix]=gain
  target=np.array([sn@tt,sn@bb,dot])
  hn[iy,ix]=norm(zz+gain*(target-zz))
  if ci is not None and gain>.04:
   hu=np.clip(bary(hit,sv[sf[i]])@suv[sl[i]],0.,1.)
   tx,ty=hu*np.array([iw-1,ih-1]); x0,y0=int(tx),int(ty);x1,y1=min(x0+1,iw-1),min(y0+1,ih-1)
   wx,wy=tx-x0,ty-y0
   rgb[iy,ix]=ci[y0,x0,:3]*(1-wx)*(1-wy)+ci[y0,x1,:3]*wx*(1-wy)+ci[y1,x0,:3]*(1-wx)*wy+ci[y1,x1,:3]*wx*wy
def png(name,array,bit):
 a=np.asarray(array); color=0 if a.ndim==2 else (6 if a.shape[2]==4 else 2)
 raw=a[::-1].astype('>u2' if bit==16 else 'u1')
 def chunk(n,d):return struct.pack('>I',len(d))+n+d+struct.pack('>I',zlib.crc32(n+d)&0xffffffff)
 data=b''.join(b'\0'+p.tobytes() for p in raw)
 (P/name).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',N,N,bit,color,0,0,0))+chunk(b'IDAT',zlib.compress(data,5))+chunk(b'IEND',b''))
# Dilation only into unoccupied pixels (never cross existing charts). 8 iterations bounded in texture space.
def pad(a,w,width=8):
 a=a.copy(); fill=w.copy()
 for i in range(width):
  pending=~fill; nb=fill.copy()
  for dy,dx in ((-1,0),(1,0),(0,1),(0,-1)):
   p=np.roll(fill,(dy,dx),(0,1)) & pending
   if dy>0:p[0]=False
   if dy<0:p[-1]=False
   if dx>0:p[:,0]=False
   if dx<0:p[:,-1]=False
   a[p]=np.roll(a,(dy,dx),(0,1))[p]; pending[p]=False;nb[p]=True
  fill=nb
 return a
png('Head_V2_Normal_OpenGL.png',np.round(np.clip(pad(hn,mask)*.5+.5,0,1)*65535),16)
png('Head_V2_BakeConfidence.png',np.round(conf*255),8)
disp=np.where((conf>.6)&(abs(dist)<.002),dist,0)
png('Head_V2_Displacement_Diagnostic.png',np.round(np.clip(.5+pad(disp,mask)/.004,0,1)*65535),16)
if ci is not None:
 color=np.where(rgb<=.0031308,rgb*12.92,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
 rgba=np.concatenate([np.clip(color,0,1),((conf>.04)&mask)[...,None].astype(float)],axis=-1)
 png('Head_V2_Source_BaseColor_INTERNAL.png',np.round(rgba*255),8)
zones={nm:dict(texels=int((region==id).sum()),hits=int(((region==id)&accepted).sum()),trusted=int(((region==id)&(conf>.6)).sum())) for id,nm in ((1,'neck_below_1.530'),(2,'aperture_proximity_above_neck'),(3,'rest_of_chart'))}
report=dict(res=N,atlas=m.uv_layers.active.name,uv_sha256=uv_sha,source_material=mat.name,source_base_color_node=node.name,source_base_color_image=img.name if img else None,candidate_overlap_sampled=overlap,
 covered=int(mask.sum()),valid_hits=int(accepted.sum()),trusted_gt_60=int(((conf>.6)&mask).sum()),zones=zones,raw_abs_signed_distance_mm_p50_90_99=np.percentile(abs(dist[accepted])*1000,[50,90,99]).tolist(),
 normal_open_gl='MikkTSpace target tangents, OpenGL +Y, normalized raw source triangle geometric normals confidence blended to neutral. Winding checked via positive dot. Not selected-to-active Cycles.',
 displacement='diagnostic only, 0.5 + signed_m/0.004 (+ outward), zeros for unreliable and above 2mm',
 basecolor='INTERNAL ONLY, provenance unverified, no commercial hook. Alpha indicates projection confidence above .04, not skin transparency.',
 normalization_gate='Boundary vertex distance smoothstep 1.4-6 mm; neck height fade 1.497-1.530m; reject distance >8mm or source/target dot <.48; trust tapers .53-.90 dot and 1.3-3.8mm; padding into unoccupied texels only.',
 wall_sec=time.time()-start)
(P/'Head_V2_Bake_Report.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
