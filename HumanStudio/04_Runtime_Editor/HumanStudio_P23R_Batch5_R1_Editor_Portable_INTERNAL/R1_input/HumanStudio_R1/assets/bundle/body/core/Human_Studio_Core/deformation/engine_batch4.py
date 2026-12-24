"""P2.3 Batch 4: continuous extremity shape maps after accepted Batch 3."""
from pathlib import Path
import json
import numpy as np
from deformation.engine_batch3 import Model as B3, PAIRS as B3_PAIRS, NEW as B3_IDS
from measurements.engine import measure as measure_base
from measurements.batch1 import augment as augment_b1
from measurements.batch3 import augment as augment_b3
from measurements.batch4 import augment as augment_b4,calibrate as calibrate_b4
BATCH4_IDS=('palm_length','palm_width','finger_length','finger_fan','foot_length','forefoot_width','arch_height','toe_length')
NEW=(*B3_IDS,*BATCH4_IDS)
B4_PAIRS=(
 ('palm_length','finger_length',1.54),('palm_width','finger_fan',1.46),
 ('finger_length','finger_fan',1.68),('palm_length','forearm_length',1.67),
 ('foot_length','toe_length',1.42),('forefoot_width','toe_length',1.58),
 ('arch_height','forefoot_width',1.64),('arch_height','foot_length',1.63),
 ('foot_length','calf_length',1.68),('palm_width','elbow_contour',1.73),
)
PAIRS=B3_PAIRS+B4_PAIRS

def load(root=None):
 return Model(Path(root) if root else Path(__file__).resolve().parents[1])
class Model:
 def __init__(self,root):
  self.root=root;self.structured=B3(root)
  self.params=json.loads((root/'Body_Parameter_Registry_Batch4.json').read_text())
  self.ids=list(self.params)
  from deformation.batch4_hand import build as hands
  from deformation.batch4_foot import build as feet
  self.extremity={**hands(self.base),**feet(self.base)}
  assert set(self.extremity)==set(BATCH4_IDS)
  for a in self.extremity.values():
   assert a.shape==self.base.shape and np.isfinite(a).all()
   a.setflags(write=False)
  self.extremity_refs=calibrate_b4(self.base,self.tri,self.landmarks)
  self._aliases={a['metric']:n for n,a in self.params.items() if a['metric']}
  self._rest=self.measure({})
 def __getattr__(self,name):return getattr(self.structured,name)
 def range_for(self,k,sliders=None):
  p=sliders or {}
  r=self.structured.range_for(k,p) if k in self.structured.params else {'hard':[-1.,1.],'soft':self.params[k]['soft'],'conditional':[-1.,1.]}
  lo,hi=r['conditional']
  for a,b,c in B4_PAIRS:
   if k not in (a,b):continue
   x=p.get(a if k==b else b,0.)
   if x>0:hi=min(hi,c-x)
   if x<0:lo=max(lo,-c-x)
  return {**r,'conditional':[lo,hi]}
 parameter_warnings=B3.parameter_warnings
 sliders=B3.sliders
 def deform(self,sliders=None):
  p=self.sliders(sliders)
  old={k:a for k,a in p.items() if k in self.structured.params}
  v,h=self.structured.deform(old)
  if not any(p.get(k,0.) for k in BATCH4_IDS):return v,h
  q=v.copy()
  for n in BATCH4_IDS:
   a=p.get(n,0.)
   if a:
    q+=a*self.extremity[n]
  floor=self.base[:,2]<=.006
  q[floor,2]=v[floor,2]
  if q[:,2].min()<v[:,2].min()-1.e-8:
   raise ValueError('Foot bottom fence: the bow changes beyond the ground level')
  return q,h
 def measure(self,sliders=None,paths=False):
  p=self.sliders(sliders)
  old={k:a for k,a in p.items() if k in self.structured.params}
  if not any(p.get(k,0.) for k in BATCH4_IDS):
   d=self.structured.measure(old,paths=paths)
   v,h=self.structured.deform(old)
  else:
   v,h=self.deform(p);d=measure_base(v,self.tri,self.landmarks,self.head_top+h,paths=paths)
   if paths:m,g=d
   else:m,g=d,None
   augment_b1(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.measurement_references)
   augment_b3(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.segment_refs)
  if paths:m,g=d
  else:m,g=d,None
  augment_b4(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.extremity_refs)
  return (m,g) if paths else m
 def solve(self,targets,initial=None):
  start=self.sliders(initial)
  if not any(start.get(k,0.) for k in BATCH4_IDS) and all(k in self.structured.params or k in self.structured._aliases for k in targets):
   return self.structured.solve(targets,{k:v for k,v in start.items() if k in self.structured.params})
  return self._solve_full(targets,start)
 _solve_full=B3._solve_full
 def anatomical_snapshot(self,sliders=None):
  p=self.sliders(sliders)
  return self.structured.anatomical_snapshot({k:a for k,a in p.items() if k in self.structured.params})
