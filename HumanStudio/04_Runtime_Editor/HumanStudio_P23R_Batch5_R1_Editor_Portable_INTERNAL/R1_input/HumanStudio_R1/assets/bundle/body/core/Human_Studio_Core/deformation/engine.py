"""Batch 5 on the immutable Batch 4 mesh: paired basis plus per-side offsets."""
from pathlib import Path
import json
import numpy as np
from deformation.engine_batch4 import Model as B4, NEW as B4_NEW, PAIRS, BATCH4_IDS
from deformation import batch5_hand, batch5_foot, batch5_joint
from measurements.engine import measure as measure_base
from measurements.batch1 import augment as augment_b1
from measurements.batch3 import augment as augment_b3
from measurements.batch4 import augment as augment_b4

def bases(rows):
 return tuple(k for k,m in rows.items() if m.get('paired') is True)
def load(root=None):
 return Model(Path(root) if root else Path(__file__).resolve().parents[1])

class Model:
 def __init__(self,root):
  self.root=Path(root); self.structured=B4(self.root)
  self.params=json.loads((self.root/'Body_Parameter_Registry_v02.json').read_text())
  self.ids=list(self.params);self.paired=bases(self.params)
  self.children={k:(k+'_l',k+'_r') for k in self.paired}
  self.new=frozenset((*self.paired,*(i for pair in self.children.values() for i in pair)))
  self._aliases=self.structured._aliases.copy()
  self._joint=batch5_joint.build(self.base)
  self._left=self.base[:,0]>0.; self._right=self.base[:,0]<0.
  self._floor=self.base[:,2]<=.006
  self.rules=json.loads((self.root/'Body_Batch5_Constraints.json').read_text())['rules']
  # Transform simultaneous inequalities into local bounds for range_for and the dimensions solver.
  self.rules_by_key={}
  for rule in self.rules:
   coeff=rule['coef']
   for k,a in coeff.items():
    self.rules_by_key.setdefault(k,[]).append((coeff,float(a),float(rule['limit'])))
  self._rest=self.structured._rest
 def __getattr__(self,k):
  return getattr(self.structured,k)
 def _active(self,p):
  return any(p.get(k,0.) for k in self.new)
 def range_for(self,k,sliders=None):
  p=sliders or {}
  if k in self.structured.params:
   ans=self.structured.range_for(k,{i:v for i,v in p.items() if i in self.structured.params})
  else:
   s=self.params[k]
   ans={'hard':list(s['hard']),'soft':list(s['soft']),'conditional':list(s['hard'])}
  lo,hi=ans['conditional']
  for coeff,a,limit in self.rules_by_key.get(k,()):
   rem=sum(c*p.get(i,0.) for i,c in coeff.items() if i!=k)
   bound=(limit-rem)/a
   if a>0.:hi=min(hi,bound)
   else:lo=max(lo,bound)
  return {**ans,'conditional':[lo,hi]}
 parameter_warnings=B4.parameter_warnings
 sliders=B4.sliders
 def deform(self,sliders=None):
  p=self.sliders(sliders)
  old={k:a for k,a in p.items() if k in self.structured.params}
  v,h=self.structured.deform(old)
  if not self._active(p):return v,h
  q=batch5_hand.deform_hand(self,v,p)
  q=batch5_foot.deform_foot(self,q,p)
  if q is v:q=v.copy()
  for k,f in self._joint.items():
   l=p.get(k,0.)+p.get(k+'_l',0.)
   r=p.get(k,0.)+p.get(k+'_r',0.)
   if l:q[self._left]+=l*f[self._left]
   if r:q[self._right]+=r*f[self._right]
  # Protect the canonical endpoints; don't round or recompute inactive coordinates.
  q[self.body_rim]=v[self.body_rim]
  q[self._floor,2]=v[self._floor,2]
  if not np.isfinite(q).all() or q[:,2].min()<v[:,2].min()-1.e-8:
   raise ValueError('Batch 5: nonfinite vertex or below-ground displacement')
  return q,h
 def measure(self,sliders=None,paths=False):
  p=self.sliders(sliders)
  if not self._active(p):
   return self.structured.measure({k:a for k,a in p.items() if k in self.structured.params},paths=paths)
  v,h=self.deform(p);d=measure_base(v,self.tri,self.landmarks,self.head_top+h,paths=paths)
  m,g=d if paths else (d,None)
  for augment,refs in [(augment_b1,self.measurement_references),(augment_b3,self.segment_refs),(augment_b4,self.extremity_refs)]:
   augment(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=refs)
  return (m,g) if paths else m
 def solve(self,targets,initial=None):
  p=self.sliders(initial)
  if not self._active(p):
   return self.structured.solve(targets,{k:a for k,a in p.items() if k in self.structured.params})
  return self._solve_full(targets,p)
 _solve_full=B4._solve_full
 def anatomical_snapshot(self,sliders=None):
  p=self.sliders(sliders)
  # The additional fields are explicitly surface-only; skeletal reference semantics remain B4.
  return self.structured.anatomical_snapshot({k:a for k,a in p.items() if k in self.structured.params})
