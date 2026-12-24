"""P2.3 Batch 3: static segment-length maps and joint shapes on the accepted Batch 2 R1."""
from pathlib import Path
import json
import numpy as np
from deformation.engine_batch2 import Model as B2, PAIRS as B2_PAIRS, NEW as B2_IDS
from measurements.engine import measure as measure_base
from measurements.batch1 import augment as augment_b1
BATCH3_IDS=('upper_arm_length','forearm_length','thigh_length','calf_length','elbow_contour','knee_contour')
NEW=(*B2_IDS,*BATCH3_IDS)
B3_PAIRS=(
 ('upper_arm_length','arm_length',1.46),('forearm_length','arm_length',1.46),('upper_arm_length','forearm_length',1.56),
 ('upper_arm_length','shoulder_width',1.64),('elbow_contour','upper_arm_length',1.63),('elbow_contour','forearm_length',1.62),
 ('thigh_length','leg_length',1.43),('calf_length','leg_length',1.48),('thigh_length','calf_length',1.56),
 ('thigh_length','height',1.58),('calf_length','height',1.59),('thigh_length','thigh_circ',1.57),('calf_length','calf_circ',1.57),
 ('knee_contour','thigh_circ',1.61),('knee_contour','calf_circ',1.61),('knee_contour','thigh_length',1.70),
)
PAIRS=B2_PAIRS+B3_PAIRS

def load(root=None):
 return Model(Path(root) if root else Path(__file__).resolve().parents[1])
class Model:
 def __init__(self,root):
  self.root=root
  self.structured=B2(root)
  self.params=json.loads((root/'Body_Parameter_Registry_Batch3.json').read_text())
  self.ids=list(self.params)
  from deformation.batch3_arm import build as arm
  from deformation.batch3_leg import build as leg, HEAD_Z
  from measurements.batch3 import calibrate,augment
  self.segment={**arm(self.base),**leg(self.base)}
  assert set(self.segment)==set(BATCH3_IDS)
  for d in self.segment.values():
   assert d.shape==self.base.shape and np.isfinite(d).all()
   d.setflags(write=False)
  self.segment_head=dict(HEAD_Z)
  self.segment_refs=calibrate(self.base,self.tri,self.landmarks)
  self._augment_b3=augment
  self._aliases={a['metric']:n for n,a in self.params.items() if a['metric']}
  self._rest=self.measure({})
 def __getattr__(self,name):
  return getattr(self.structured,name)
 def range_for(self,k,sliders=None):
  p=sliders or {}
  r=self.structured.range_for(k,p) if k in self.structured.params else {'hard':[-1.,1.],'soft':self.params[k]['soft'],'conditional':[-1.,1.]}
  lo,hi=r['conditional']
  for a,b,c in B3_PAIRS:
   if k not in (a,b):continue
   x=p.get(a if k==b else b,0.)
   if x>0:hi=min(hi,c-x)
   if x<0:lo=max(lo,-c-x)
  return {**r,'conditional':[lo,hi]}
 parameter_warnings=B2.parameter_warnings
 sliders=B2.sliders
 def deform(self,sliders=None):
  p=self.sliders(sliders)
  old={k:a for k,a in p.items() if k in self.structured.params}
  v,h=self.structured.deform(old)
  if not any(p.get(k,0.) for k in BATCH3_IDS):return v,h
  q=v.copy()
  for k in BATCH3_IDS:
   a=p.get(k,0.)
   if a:
    q+=a*self.segment[k]
    h+=a*self.segment_head.get(k,0.)
  q[self.body_rim]=self.base[self.body_rim]+[0.,0.,h]
  return q,h
 def measure(self,sliders=None,paths=False):
  p=self.sliders(sliders)
  old={k:a for k,a in p.items() if k in self.structured.params}
  if not any(p.get(k,0.) for k in BATCH3_IDS):
   data=self.structured.measure(old,paths=paths)
   v,h=self.structured.deform(old)
  else:
   v,h=self.deform(p)
   data=measure_base(v,self.tri,self.landmarks,self.head_top+h,paths=paths)
   if paths:
    m,g=data;augment_b1(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.measurement_references)
   else:
    augment_b1(data,v,self.tri,self.landmarks,self.head_top+h,refs=self.measurement_references)
  if paths:m,g=data
  else:m,g=data,None
  self._augment_b3(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.segment_refs)
  return (m,g) if paths else m
 def solve(self,targets,initial=None):
  start=self.sliders(initial)
  if not any(start.get(k,0.) for k in BATCH3_IDS) and all(k in self.structured.params or k in self.structured._aliases for k in targets):
   return self.structured.solve(targets,{k:v for k,v in start.items() if k in self.structured.params})
  return self._solve_full(targets,start)
 _solve_full=B2._solve_full
 def anatomical_snapshot(self,sliders=None):
  p=self.sliders(sliders)
  old={k:a for k,a in p.items() if k in self.structured.params}
  a=self.structured.anatomical_snapshot(old)
  if not any(p.get(k,0.) for k in BATCH3_IDS):return a
  v,h=self.deform(p);b,_=self.structured.deform(old);delta=v-b
  refs={'neck_root':(0.,.025,1.426),'shoulder_L':(.157,.016,1.428),'shoulder_R':(-.157,.016,1.428),
        'elbow_L':(.420,.014,1.393),'elbow_R':(-.420,.014,1.393),'knee_L':(.109,-.045,.482),'knee_R':(-.109,-.045,.482),
        'rib_front':(0.,-.112,1.241),'pelvis_L':(.153,.010,.918),'pelvis_R':(-.153,.010,.918)}
  for k,z in refs.items():
   i=int(np.argmin(np.sum((self.base-z)**2,axis=1)))
   a[k]=(np.asarray(a[k])+delta[i]).tolist()
  a['neck_ring_z']=float(np.max(self.base[self.body_rim,2])+h)
  return a
