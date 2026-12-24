import sys
mode=sys.argv[-1] if '--' in sys.argv else 'bold'
import numpy as np,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
W=Path('v14/work');O=Path('v14/out')
t=np.load(W/(mode+'_static.npz'));p=np.load('v14/in/000/v13/work/v13_final_state.npz')
def spans(v,F,sign):
 cand=F[((v[F,0]*sign>.09)&(v[F,1]<-.080)&(v[F,2]<.045)).all(1)]
 b=BVHTree.FromPolygons(v.tolist(),cand.tolist(),all_triangles=True)
 res={}
 for n,(y,c1,c2) in enumerate([(-133.,114.,133.5),(-126.,132.,146.),(-119.,146.,159.),(-105.,159.7,169.5)],1):
  rows=[]
  for dy in [-.55,0.,.55]:
   xx=np.arange(c1,c2+.08,.07)
   a=np.array([b.ray_cast((x*sign/1000,(y+dy)/1000,.041),(0,0,-1),.047)[0] is None for x in xx])
   groups=np.split(np.where(a)[0],np.flatnonzero(np.diff(np.where(a)[0])>1)+1)
   am=max(map(len,groups));assert am>2,(sign,n,y,dy,am)
   rows.append(float(round(am*.07,2)))
  res[str(n)+'_'+str(n+1)]={'average_x_gap_mm':float(round(np.mean(rows),2)),'min_x_gap_mm_of_3_slices':float(min(rows))}
 return res
data={}
for s,k in [(-1,'R'),(1,'L')]:
 data[k]={'v13':spans(p['v'],p['tri'],s),'v14':spans(t['v'],t['tri'],s)}
R=O/('Toe_Arc_Static_QA_v14_'+mode+'.json');a=json.loads(R.read_text());a['open_gap_static_orthographic_ray_tests']=data;R.write_text(json.dumps(a,indent=2));print(data)
