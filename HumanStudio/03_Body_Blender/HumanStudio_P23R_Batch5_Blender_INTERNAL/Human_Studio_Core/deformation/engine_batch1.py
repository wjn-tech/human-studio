"""P2.3 ordered body engine; the accepted P2.2 implementation is a protected dependency."""
from pathlib import Path
import json
import numpy as np
from deformation.engine_p22 import Model as Legacy
from deformation.anatomic_batch1 import AnatomyFields, PAIRS, NEW
from measurements.engine import measure as measure_base
try:
 from measurements.batch1 import calibrate, augment
except ImportError:
 calibrate=augment=None

def load(root=None):
 return Model(Path(root) if root else Path(__file__).resolve().parents[1])

class Model:
 def __init__(self,root):
  self.root=root
  self.legacy=Legacy(root)
  self.params=json.loads((root/'Body_Parameter_Registry_Batch1.json').read_text())
  self.ids=list(self.params)
  self.frames=AnatomyFields(self.base)
  self.amp={k:self.params[k]['amplitude_m'] for k in NEW}
  self.measurement_references=calibrate(self.base,self.tri) if calibrate else None
  self._rest=self.measure({})
  self._aliases={a['metric']:n for n,a in self.params.items() if a['metric']}
 def __getattr__(self,k):return getattr(self.legacy,k)
 def range_for(self,k,sliders=None):
  spec=self.params[k];p=sliders or {}
  lo,hi=spec['hard']
  for a,b,cap in PAIRS:
   if k not in (a,b):continue
   x=p.get(b if k==a else a,0.)
   if x>0:hi=min(hi,cap-x)
   if x<0:lo=max(lo,-cap-x)
  return {'hard':list(spec['hard']),'soft':list(spec['soft']),'conditional':[lo,hi]}
 def parameter_warnings(self,sliders):
  msg=[]
  for n,u in sliders.items():
   if n not in self.params:msg.append(f'{n}: Unregistered');continue
   lo,hi=self.range_for(n,sliders)['conditional']
   if not lo-1e-9<=u<=hi+1e-9:msg.append(f'{n}: Combination range limit [{lo:.2f}, {hi:.2f}]')
  return msg
 def sliders(self,values):
  p={}
  for k,u in (values or {}).items():
   if k not in self.params:raise ValueError(f'{k}: unknown parameter')
   a=float(u)
   if not np.isfinite(a) or not -1.-1.e-10<=a<=1.+1.e-10:raise ValueError(f'{k}: outside hard [-1,1]')
   p[k]=float(np.clip(a,-1,1))
  issues=self.parameter_warnings(p)
  if issues:raise ValueError('; '.join(issues))
  return p
 def deform(self,sliders=None):
  v=self.sliders(sliders)
  b,h=self.legacy.deform({k:u for k,u in v.items() if k in self.legacy.params})
  if not any(v.get(k,0) for k in NEW):return b,h
  return self.frames.transform(b,v,self.amp,h,self.body_rim,self.base[self.body_rim])
 def measure(self,sliders=None,paths=False):
  b,h=self.deform(sliders)
  data=measure_base(b,self.tri,self.landmarks,self.head_top+h,paths=paths)
  if not augment:return data
  if paths:
   m,g=data;augment(m,b,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.measurement_references);return m,g
  augment(data,b,self.tri,self.landmarks,self.head_top+h,refs=self.measurement_references);return data
 def anatomical_snapshot(self,sliders=None):
  # Explicit surface donors -> moving anchors. Not a skeletal model.
  v,h=self.deform(sliders)
  refs={'neck_root':(0.,.025,1.426),'shoulder_L':(.157,.016,1.428),'shoulder_R':(-.157,.016,1.428),
        'elbow_L':(.420,.014,1.393),'elbow_R':(-.420,.014,1.393),'knee_L':(.109,-.045,.482),'knee_R':(-.109,-.045,.482),
        'rib_front':(0.,-.112,1.241),'pelvis_L':(.153,.010,.918),'pelvis_R':(-.153,.010,.918)}
  h0=float(np.max(self.base[self.body_rim,2]))
  ans={k:v[np.argmin(np.sum((self.base-q)**2,axis=1))].tolist() for k,q in refs.items()}
  ans['neck_ring_z']=h0+h
  return ans
 def solve(self,targets,initial=None):
  start=self.sliders(initial)
  if not targets:return start,self.measure(start)
  prs=[];goal=[];metrics=[]
  for n,g in targets.items():
   k=n if n in self.params else self._aliases.get(n)
   if not k or not self.params[k]['metric']:raise ValueError(f'{n}: no physical target definition')
   mk=self.params[k]['metric']
   g=float(g)
   if not np.isfinite(g) or g<=0 or k in prs:raise ValueError('physical targets must be finite positive and uniquely controlled')
   if mk not in self._rest:raise ValueError(f'{n}: measurement unavailable')
   prs.append(k);goal.append(g);metrics.append(mk)
  if all(k in self.legacy.params for k in prs) and not any(start.get(k,0) for k in NEW):
   old={k:u for k,u in start.items() if k in self.legacy.params}
   sol,_=self.legacy.solve(targets,old)
   return sol,self.measure(sol)
  g=np.array(goal)
  def project(c):
   q={**start,**dict(zip(prs,c))}
   for _ in range(3):
    for k in prs:
     low,hi=self.range_for(k,q)['conditional'];q[k]=float(np.clip(q[k],low,hi))
   return q
  def sample(c):
   q=project(c);m=self.measure(q);z=np.array([m[k] for k in metrics],float)
   if not np.isfinite(z).all():raise ValueError('invalid authored measurement loop')
   return z,q,m
  x=np.array([start.get(k,0.) for k in prs])
  if len(x)==1:
   l,h=self.range_for(prs[0],start)['conditional'];y0=sample([l])[0][0];y1=sample([h])[0][0]
   if not min(y0,y1)-.0003<=g[0]<=max(y0,y1)+.0003:raise ValueError(f'{metrics[0]} target outside measured range [{min(y0,y1)*100:.2f}, {max(y0,y1)*100:.2f}] cm')
   for _ in range(25):
    x=(l+h)*.5;y,q,m=sample([x])
    if abs(y[0]-g[0])<=.0003:return q,m
    if (y[0]<g[0])==(y0<y1):l=x
    else:h=x
  else:
   for _ in range(16):
    y,q,m=sample(x);x=np.array([q[k] for k in prs]);e=g-y
    if max(abs(e))<=.0003:return q,m
    J=np.empty((len(x),len(x)))
    for i in range(len(x)):
     z=np.eye(len(x))[i]*.02
     jp,pp,_=sample(x+z);jm,pm,_=sample(x-z)
     J[:,i]=(jp-jm)/max(pp[prs[i]]-pm[prs[i]],1.e-9)
    d=np.clip(np.linalg.lstsq(J,e,rcond=1.e-6)[0],-.8,.8)
    for t in (1,.5,.25,.125):
     xx=x+t*d
     if np.linalg.norm(sample(xx)[0]-g)<np.linalg.norm(e):x=xx;break
    else:break
  raise ValueError('requested dimension not reachable within conditional ranges at matching tolerances')
