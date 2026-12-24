import numpy as np,json,pathlib,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
r=pathlib.Path(__file__).parent;o=r/'out';T=np.load(o/'Gold_target_observed.npz');xyz=T['xyz'];nn=T['normals'];mask=T['valid']
def approx(d):return {'n':len(d),'median':float(np.median(d)),'p95':float(np.percentile(d,95))} if len(d) else None
for n in ['MH','ICT']:
 a=np.load(o/f'{n}_native.npz');f=np.load(o/f'{n}_fit.npz');t=a['fit_tri'];ii=f['test'];rows={}
 for state in ['default','fit']:
  v=f[state];bv=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);ang=[];prof=[];jaw=[]
  for i in ii:
   p,norm,ix,d=bv.find_nearest(Vector(xyz[i]));n0=np.array(norm);angle=np.degrees(np.arccos(np.clip(n0@nn[i],-1,1)));ang.append(angle)
   # Visible centerline profile discrepancy in sagittal depth, not hidden back of head.
   if abs(xyz[i,0])<3:prof.append(abs(np.array(p)[1]-xyz[i,1]))
   if xyz[i,2]<-58 and abs(xyz[i,0])>15:jaw.append(np.linalg.norm((np.array(p)-xyz[i])[[0,2]]))
  rows[state]={'normal_angle_deg':approx(np.array(ang)),'observed_centerline_depth_mm':approx(np.array(prof)),'observed_lower_jaw_projected_xz_mm':approx(np.array(jaw))}
 json.dump(rows,open(o/f'{n}_normal_profile_diagnostics.json','w'),indent=2)
 print(n,rows)
