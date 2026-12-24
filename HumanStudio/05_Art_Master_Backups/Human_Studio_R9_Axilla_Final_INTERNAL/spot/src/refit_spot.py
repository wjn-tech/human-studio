"""Continue an undamaged lateral rib-surface paraboloid through one bump."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W=Path('spot/work');Z=np.load(W/'input.npz');V=Z['V'];F=Z['F']
P=np.load(W/'patches.npz'); out={k:P[k] for k in P.files}
k='left_bump'; new=out[k+'_new']; rim=V[out[k+'_rim']]
C=np.mean(rim[:,1:],axis=0);T=BVHTree.FromPolygons(V.tolist(),F.tolist(),all_triangles=True)
qs=[];val=[]
for r in [.0135,.016,.0185,.021,.0235]:
 for t in np.linspace(-np.pi,np.pi,96,endpoint=False):
  yz=C+np.array([np.cos(t),np.sin(t)])*r
  p,n,i,d=T.ray_cast(Vector((-1.0,*yz)),Vector((1,0,0)))
  if p is not None and -.14<p.x<-.079:
   qs.append(yz);val.append(p.x)
a=np.array(qs);b=np.array(val)
def features(q):
 y,z=((q-C)/.02).T
 return np.c_[np.ones(len(y)),y,z,y*y,y*z,z*z]
M=features(a);w=np.ones(len(a))
for f in range(7):
 coef=np.linalg.solve((M*w[:,None]).T@M+.006*np.diag([.01,.1,.1,1,1,1]),(M*w[:,None]).T@b)
 e=np.abs(M@coef-b); w=np.minimum(1,.00023/np.maximum(e,1e-9))
err=rim[:,0]-features(rim[:,1:])@coef
print('annular fit residual mm:',np.quantile(abs(M@coef-b)*1000,[.5,.9,.99,1.]),'rim residual mm:',np.quantile(abs(err)*1000,[.5,.9,.99,1.]))
q,r=cKDTree(rim[:,1:]).query(new[:,1:],k=10)
w=1/(q*q+4e-7)
s=np.clip(q[:,0]/.005,0,1);s=s*s*s*(10+s*(-15+6*s))
temp=np.clip(err[r],-.0013,.0013)
new[:,0]=features(new[:,1:])@coef+((w*temp).sum(1)/w.sum(1))*(1-s)
out[k+'_new']=new
np.savez_compressed(W/'patches_clean.npz',**out)
