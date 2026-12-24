import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,'f01')
from geom import *
W=Path('r2/work')
S=np.load('f01/work/source_geometry.npz');A=S['V'];F=S['T']
V,prev,inv=np.unique(A,axis=0,return_inverse=True,return_index=True)
F=inv[F]; E=F[:,[0,1,1,2,2,0]].reshape(-1,2);M=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(V),len(V))).tocsr()
_,L=connected_components(M,directed=False);b=Counter(L)
print('components',b.most_common(10)); big=L==b.most_common(1)[0][0];use=big[F].all(axis=1)
Wv=V.copy(); Wv-=np.r_[(A[:,:2].min(0)+A[:,:2].max(0))/2,A[:,2].min()];Wv*=1.7/np.ptp(A[:,2]);Wv[:,1]-=.01485
for i,num in b.most_common(8):
 v=Wv[L==i];print('comp',num,'bounds',v.min(0),v.max(0))
print('edges unique',len(V),'faces kept',use.sum(),'armspan',np.ptp(Wv[:,0]))
for side in [+1,-1]:
 print('SIDE',side)
 for x in [.15,.19,.23,.26,.30,.33,.36,.39,.42,.45,.48,.50,.52,.54,.56,.58,.60,.62,.636]:
  q=segs(Wv[:,[1,2,0]],F[use],side*x).reshape(-1,3);q=q[q[:,1]>1.25]
  if len(q):print(x,np.round(q[:,:2].min(0),4),np.round(q[:,:2].max(0),4),len(q))
np.savez_compressed(W/'welded.npz',V=Wv,T=F[use],original_glb_ids=prev,raw_triangle_count=len(F),removed_component_ids=np.flatnonzero(~big),retained_outer_ids=np.flatnonzero(big))
