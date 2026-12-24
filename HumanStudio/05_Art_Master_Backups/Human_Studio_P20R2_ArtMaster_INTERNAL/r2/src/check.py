import numpy as np
from scipy.spatial import cKDTree
from pathlib import Path
import json
S=np.load('r2/work/welded.npz');O=np.load('f01/work/source_geometry.npz');K=np.load('f01/work/f01_vertices.npz')
V=S['V'];T=S['T'];Z0=1.488
e=np.unique(np.sort(T[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
u,v=V[e[:,0]],V[e[:,1]];ok=(u[:,2]<Z0)!=(v[:,2]<Z0);u=u[ok];v=v[ok];Q=u+((Z0-u[:,2])/(v[:,2]-u[:,2]))[:,None]*(v-u)
R=K['V'][K['top']]; dist,j=cKDTree(Q).query(R)
print('SEAMS',len(Q),len(R),len(set(j)),(R-Q[j]).mean(0),np.quantile(dist,[0,.25,.5,.95,1.]));print('STD',(R-Q[j]).std(0))
M=np.load('r2/work/texture_mask.npz');uv=M['uv']; l=M['loop']; im=M['rgba']; k=np.mod((uv*1535+.5).astype(int),1536);p=im[k[:,1],k[:,0],:3];b=np.array([np.bincount(l,weights=p[:,i],minlength=len(O['V'])) for i in range(3)]).T/np.maximum(1,np.bincount(l,minlength=len(O['V'])))[:,None];b=b[S['original_glb_ids']];np.save('r2/work/source_color.npy',b.astype(np.float32))
def get(pt):
 di,j=cKDTree(V).query(pt,k=12);return V[j][:3],np.median(b[j],0)
for p in [(0,-.08,1.19),(.076,-.126,1.281),(.076,-.075,1.341),(.076,.067,1.369),(.175,.003,1.426),(.096,-.08,.68),(.11,-.055,.85),(.07,.105,.95),(0,-.105,1.1),(0,.06,1.42)]:
 print(p,get(p))
print('B matrix',np.load('r2/work/candidate_B.npz')['matrix'])
