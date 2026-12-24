import bpy,numpy as np,json,sys,hashlib
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.sparse import diags,eye,kron
from scipy.sparse.linalg import spsolve
from scipy.interpolate import RegularGridInterpolator
from mathutils import Vector,geometry
from mathutils.bvhtree import BVHTree
P=Path('spot');W=P/'work';O=P/'out'
D=np.load(W/'input.npz');V=D['V'];F=D['F']; old=Path('axilla/out/Female_Integrated_Axilla_Study.blend')
bpy.ops.wm.open_mainfile(filepath=str(old.resolve()),load_ui=False);o=bpy.data.objects['Body Art Master | R8 axilla study'];m=o.data;s=bpy.context.scene
S={'curves':[{'id':'left_bump','view':'Detail'}]}; T={'left_bump':np.array([[-.1062,-.0126,1.2583]])}
shots={q[0]:q[1:] for q in json.loads((W/'views.json').read_text())}
tree=BVHTree.FromPolygons(V.tolist(),F.tolist(),all_triangles=True)
cent=V[F].mean(1)
def ed(f):
 e=np.sort(f[:,[0,1,1,2,2,0]].reshape(-1,2),1)
 return np.unique(e,axis=0,return_counts=True)
def outline(ff):
 e,c=ed(ff); now=e[c==1]; dd={}
 for p,q in now.tolist():dd.setdefault(p,[]).append(q);dd.setdefault(q,[]).append(p)
 if not dd or any(len(q)!=2 for q in dd.values()):raise ValueError('rim valence')
 a=next(iter(dd));r=[a];a1=dd[a][0]
 while a1!=r[0]:
  r.append(a1);a,a1=a1,next(k for k in dd[a1] if k!=a)
  if len(r)>len(dd):raise ValueError('rim walk')
 if len(r)!=len(dd):raise ValueError(('multiple rims',len(r),len(dd)))
 return np.asarray(r)
def inside(q,p):
 x,y=q.T;a,b=p.T;c,d=np.roll(p,-1,axis=0).T
 hit=np.zeros(len(q),bool)
 for j in range(len(p)):
  if d[j]==b[j]:continue
  hit^=((y>=b[j])!=(y>=d[j]))&(x<(c[j]-a[j])*(y-b[j])/(d[j]-b[j])+a[j])
 return hit
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def eval_patch(item,width,core,dy,dz,lo,hi):
 name=item['id']; direction,c,scale=shots[item['view']]
 n=np.asarray((direction[0],dy,dz),float);n/=np.linalg.norm(n); a=np.cross([0,0,1],n);a/=np.linalg.norm(a); e=np.cross(n,a)
 basis=np.column_stack([a,e,n]);Q=V@basis;middle=cent@basis;C=T[name]@basis
 kd=cKDTree(C[:,:2]);near,ix=kd.query(middle[:,:2])
 z0=cent[:,2]
 valid=(near<width)&(abs(middle[:,2]-C[ix,2])<.042)&(z0>lo)&(z0<hi)&(cent[:,0]*direction[0]>.066)
 possible=np.flatnonzero(valid)
 # Remove disconnected small selection islands, if any, from the cut.
 E=np.sort(F[possible][:,[0,1,1,2,2,0]].reshape(-1,2),1);ord=np.lexsort((E[:,1],E[:,0]));N=E[ord]
 ii=np.flatnonzero((N[:-1]==N[1:]).all(1));pairs=np.c_[ord[ii]//3,ord[ii+1]//3]
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 _,labs=connected_components(coo_matrix((np.ones(len(pairs)),(pairs[:,0],pairs[:,1])),shape=(len(possible),len(possible))),directed=False)
 keep=possible[labs==np.argmax(np.bincount(labs))]
 try:R=outline(F[keep])
 except ValueError:
  E=np.sort(F[:,[0,1,1,2,2,0]].reshape(-1,2),1); order=np.lexsort((E[:,1],E[:,0])); NE=E[order]; ie=np.flatnonzero((NE[:-1]==NE[1:]).all(1)); ij=np.c_[order[ie]//3,order[ie+1]//3]
  in_keep=np.zeros(len(F),bool);in_keep[keep]=True
  p=ij[(~in_keep[ij]).all(1)]
  _,lab=connected_components(coo_matrix((np.ones(len(p)),(p[:,0],p[:,1])),shape=(len(F),len(F))),directed=False)
  c=np.bincount(lab[~in_keep]);keep=np.flatnonzero(in_keep | (lab!=c.argmax()))
  R=outline(F[keep])
 rp=Q[R,:2]
 # Triangulate in chart. Boundary vertex IDs and exact face winding outside each strip are preserved.
 dx=.00088;U,Z=np.meshgrid(np.arange(rp[:,0].min()+dx*.3,rp[:,0].max(),dx),np.arange(rp[:,1].min()+dx*.35,rp[:,1].max(),dx*.866));U[1::2]+=.5*dx
 C2=np.c_[U.ravel(),Z.ravel()];C2=C2[inside(C2,rp)&(cKDTree(rp).query(C2)[0]>dx*.38)]
 nR=len(R);pp=np.r_[rp,C2]
 t=geometry.delaunay_2d_cdt([Vector(q) for q in pp],[(i,(i+1)%nR) for i in range(nR)],[],0,1e-9,True)
 if len(t[0])!=len(pp) or any(len(i)!=1 for i in t[3]):raise ValueError(('rim chart crossings',nR,len(t[0])-len(pp)))
 f=np.array([q for q in t[2]],int); ff=np.array([q[0] for q in t[3]])[f]
 rules={tuple(sorted((i,(i+1)%nR))) for i in range(nR)}
 links={}
 for i,fa in enumerate(ff):
  for q,p in zip(fa,np.roll(fa,-1)):links.setdefault(tuple(sorted((q,p))),[]).append(i)
 adj=[[] for _ in ff];outside=set(); pending=[]
 for e,fs in links.items():
  if e in rules:continue
  if len(fs)==2:
   a,b=fs;adj[a].append(b);adj[b].append(a)
  elif len(fs)==1:outside.add(fs[0]);pending.append(fs[0])
 while pending:
  for ix in adj[pending.pop()]:
   if ix not in outside:outside.add(ix);pending.append(ix)
 ff=ff[~np.isin(np.arange(len(ff)),list(outside))]
 EE,counts=ed(ff); rim=set(map(tuple,EE[counts==1])); expected={tuple(sorted((i,(i+1)%nR))) for i in range(nR)}
 if rim!=expected:raise ValueError(('topology rim delta',len(rim^expected)))
 uv=pp[ff];r=uv[:,1]-uv[:,0];k=uv[:,2]-uv[:,0]
 rev=r[:,0]*k[:,1]-r[:,1]*k[:,0]<0
 ff[rev]=ff[rev][:,[0,2,1]]
 # Fit depth using robust local quadratic charts seeded only on either side of the old seam.
 low=rp.min(0)-.020;high=rp.max(0)+.020;step=.00084
 U,Z=np.meshgrid(np.arange(low[0],high[0],step),np.arange(low[1],high[1],step));q=np.c_[U.ravel(),Z.ravel()]
 dd,ii=kd.query(q);support=[];depths=[]
 for p,d,j in zip(q,dd,ii):
  if d<core or d>.023:continue
  pos,_,_,dist=tree.ray_cast(Vector(np.r_[p,2.]@basis.T),Vector(-n))
  if pos is not None and abs(2-dist-C[j,2])<.017:support.append(p);depths.append(2-dist)
 p=np.asarray(support);values=np.asarray(depths)
 if len(p)<80:raise ValueError('insufficient trustworthy depth samples')
 K=cKDTree(p)
 def fit(q):
  sd,ix=K.query(q,k=56)
  E=(p[ix]-q[:,None,:])/.012;u,v=E[:,:,0],E[:,:,1]
  M=np.stack([np.ones_like(u),u,v,u*u,u*v,v*v],axis=2);z=values[ix]
  w=np.exp(-(sd/.010)**2)
  for _ in range(3):
   A=M*w[:,:,None]
   L=np.einsum('nki,nkj->nij',A,M)+np.diag([.00003,.002,.002,.013,.013,.013])[None]
   t=np.linalg.solve(L,np.einsum('nki,nk->ni',A,z)[:,:,None])[:,:,0]
   r=np.abs(np.einsum('nki,ni->nk',M,t)-z)
   w*=np.minimum(1,.0009/np.maximum(r,1e-9))
  return t[:,0]
 est=fit(C2);er=Q[R,2]-fit(rp)
 if np.max(abs(er))>.0025:raise ValueError(('unstable chart border surface',np.round(np.max(abs(er)),4)))
 d,i=cKDTree(rp).query(C2,k=8)
 w=1/(d*d+4e-7);cor=(np.clip(er[i],-.0018,.0018)*w).sum(1)/w.sum(1)
 NEW=np.c_[C2,est+cor*(1-smooth(d[:,0]/.0048))]@basis.T
 mapped=np.r_[R,np.arange(len(V),len(V)+len(NEW))][ff]
 # Non-neighbor BVH intersections involving the new patch must be absent.
 box0=np.r_[V[R],NEW].min(0)-.012;box1=np.r_[V[R],NEW].max(0)+.012
 base=np.flatnonzero(((V[F].max(1)>=box0)&(V[F].min(1)<=box1)).all(1))
 kept=np.setdiff1d(base,keep)
 tt=np.r_[F[kept],mapped];bv=BVHTree.FromPolygons(np.r_[V,NEW].tolist(),tt.tolist(),all_triangles=True)
 hit=np.asarray(bv.overlap(bv),int).reshape(-1,2)
 h=hit[(hit[:,0]<hit[:,1])&(hit[:,1]>=len(kept))]
 hit=h[~np.any(tt[h[:,0],:,None]==tt[h[:,1],None,:],axis=(1,2))]
 if len(hit):raise ValueError(('new overlaps',len(hit)))
 # Check oriented rim incidence to ensure outward winding across the weld.
 def ori(fs):
  es=np.roll(fs,-1,axis=1);k={(int(p),int(q)) for p,q in zip(fs.ravel(),es.ravel())}
  return k
 ob=ori(F[keep]); nb=ori(mapped); rim3=[(int(p),int(q)) for p,q in zip(R,np.roll(R,-1))]
 if sum(((p,q) in ob)!=((p,q) in nb) for p,q in rim3):raise ValueError('weld winding mismatch')
 return dict(name=name,removed=keep,rim=R,new=NEW,faces=mapped,max_depth_adjust_mm=float(np.max(abs(cor))*1000))
patches=[];reject={}
from itertools import product
for item in S['curves']:
 name=item['id']
 for width,dy,dz,lo,hi in [(w,a,b,l,h) for w,l,h in [(.012,1.245,1.272),(.0132,1.244,1.274),(.0111,1.246,1.271),(.0141,1.243,1.276)] for a,b in [(0,0),(-.18,.15),(.18,-.13),(-.28,-.12)]]:
  try:
   p=eval_patch(item,width,.0096,dy,dz,lo,hi)
   patches.append(p);reject.pop(name,None);print('PASS',name,width,dy,dz,lo,hi,len(p['removed']),len(p['faces']),flush=True);break
  except (ValueError,RuntimeError) as e:reject[name]=str(e);print('SKIP',name,width,dy,dz,lo,hi,e,flush=True)
if not patches:raise ValueError('no production-safe patches')
np.savez_compressed(W/'patches.npz',**{p['name']+'_'+k:x for p in patches for k,x in p.items() if isinstance(x,np.ndarray)})
(W/'patch_rejected.json').write_text(json.dumps(reject))
