import numpy as np,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
W=Path('v14/work');d=np.load('v14/in/000/v13/work/v13_final_state.npz');v=d['v'];F=d['tri'];labels=d['labels']
reg=(labels[F]>0).any(1)
body=np.where(reg|((abs(v[F,0])>.082)&(v[F,1]<-.082)&(v[F,2]<.040)).any(1))[0];f=F[body]
def n(v):
 t=v[f].astype(float);return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
n0=n(v)
def pairs(p):
 b=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True);q=np.array(b.overlap(b),np.int32).reshape(-1,2);q=q[q[:,0]<q[:,1]]
 return q[~(f[q[:,0],:,None]==f[q[:,1],None,:]).any((1,2))]
x={}
for tag,rel,rate in [('arcwarp','strong',1.0)]:
 p=np.load(W/'arcwarp_proposal.npz')['v'];target=p.copy()
 for j in range(12):
  r=pairs(p);nn=n(p);rev=np.flatnonzero(((n0*nn).sum(1)<0)|(np.linalg.norm(nn,axis=1)<1e-13))
  k=np.unique(np.r_[f[r].ravel(),f[rev].ravel()])
  if not len(k):break
  p[k]=v[k]+.55*(p[k]-v[k])
 if len(r) or len(rev):
  print('unsafe',tag,len(r),len(rev),flush=True);continue
 h=np.linalg.norm(p-v,axis=1)
 x[tag]={'changed':int(sum(h>0)),'max_movement_mm':float(h.max()*1000),'local_backoff_gt_0_05_mm':int(sum(np.linalg.norm(target-p,axis=1)>.00005))}
 print(tag,x[tag],flush=True)
 np.savez_compressed(W/(tag+'.npz'),v=p)
(W/'ArcWarp_Pass.json').write_text(json.dumps(x,indent=2))
