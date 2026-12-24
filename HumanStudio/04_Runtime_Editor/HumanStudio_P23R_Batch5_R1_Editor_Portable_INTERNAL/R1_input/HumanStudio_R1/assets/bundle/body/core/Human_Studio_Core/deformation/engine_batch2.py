"""P2.3 Batch 2: localized static tissue composition after accepted Batch 1."""
from pathlib import Path
import json
import numpy as np
from deformation.engine_batch1 import Model as B1, PAIRS as B1_PAIRS, NEW as BATCH1_IDS
from deformation.batch2_bust import build as build_bust
from deformation.batch2_endpoint_rounding import build as build_rounded
from anatomy.fields import ramp
from measurements.engine import measure as measure_base
from measurements.batch1 import augment
BATCH2_IDS=('bust_upper_fill','bust_lower_fill','waist_width','abdomen_lower','glute_projection','glute_upper_fill')
NEW=(*BATCH1_IDS,*BATCH2_IDS)
# Conditional limits only constrain combinations containing Batch2 controls.
B2_PAIRS=(
 ('bust_upper_fill','bust_lower_fill',1.42),('bust_upper_fill','bust_volume',1.48),('bust_lower_fill','bust_volume',1.44),
 ('bust_upper_fill','rib_depth',1.57),('bust_lower_fill','rib_width',1.56),
 ('waist_width','waist',1.48),('waist_width','body_width',1.56),('waist_width','pelvis_width',1.68),
 ('abdomen_lower','waist',1.60),('abdomen_lower','body_depth',1.48),('abdomen_lower','pelvis_depth',1.60),
 ('glute_projection','glute_upper_fill',1.46),('glute_projection','glute_volume',1.44),('glute_upper_fill','glute_volume',1.49),
 ('glute_projection','pelvis_depth',1.53),('glute_upper_fill','pelvis_width',1.63),('glute_projection','thigh_circ',1.62),
)
PAIRS=B1_PAIRS+B2_PAIRS

def load(root=None):return Model(Path(root) if root else Path(__file__).resolve().parents[1])
class Model:
 def __init__(self,root):
  self.root=root
  self.structured=B1(root)
  self.params=json.loads((root/'Body_Parameter_Registry_Batch2_R1.json').read_text())
  self.ids=list(self.params)
  from deformation.batch2_abdomen import build as build_abdomen
  from deformation.batch2_glute import build as build_glute
  self.local={**build_bust(self.base),**build_abdomen(self.base),**build_glute(self.base)}
  assert set(self.local)==set(BATCH2_IDS)
  for a in self.local.values():
   assert a.shape==self.base.shape and np.isfinite(a).all()
   a.setflags(write=False)
  self.rounded=build_rounded(self.base)
  self._aliases={a['metric']:n for n,a in self.params.items() if a['metric']}
  self._rest=self.measure({})
 def __getattr__(self,k):return getattr(self.structured,k)
 def range_for(self,k,sliders=None):
  p=sliders or {}
  ranges=self.structured.range_for(k,p) if k in self.structured.params else {'hard':[-1.,1.],'soft':self.params[k]['soft'],'conditional':[-1.,1.]}
  lo,hi=ranges['conditional']
  for a,b,c in B2_PAIRS:
   if k not in (a,b):continue
   x=p.get(a if k==b else b,0.)
   if x>0:hi=min(hi,c-x)
   if x<0:lo=max(lo,-c-x)
  return {**ranges,'conditional':[lo,hi]}
 def parameter_warnings(self,sliders):
  out=[]
  for n in sorted(sliders):
   u=sliders[n]
   if n not in self.params:out.append(f'{n}: Unregistered');continue
   lo,hi=self.range_for(n,sliders)['conditional']
   if not lo-1e-9<=u<=hi+1e-9:out.append(f'{n}: Combination range limit [{lo:.2f}, {hi:.2f}]')
  return out
 sliders=B1.sliders
 def deform(self,sliders=None):
  p=self.sliders(sliders)
  v,h=self.structured.deform({k:u for k,u in p.items() if k in self.structured.params})
  if not any(p.get(k,0.) for k in BATCH2_IDS):return v,h
  def get(k):return p.get(k,0.)
  q=v.copy();x0,y0,_=self.base.T
  # Transport soft coefficients through the current geometric frame; there is no
  # future gravity or tissue solver here. Shape-aware gains keep overlaid ends in check.
  for keys, parent_ids, geom_x, geom_y in [
   (BATCH2_IDS[:2], ['bust_volume'], ['rib_width','body_width'],['rib_depth','body_depth']),
   (BATCH2_IDS[2:4], ['waist'], ['body_width','pelvis_width'],['body_depth','pelvis_depth']),
   (BATCH2_IDS[4:], ['glute_volume'], ['pelvis_width','body_width'],['pelvis_depth','body_depth']),
  ]:
   a,b=keys;u,w=get(a),get(b);parent=get(parent_ids[0])
   scx=1.+.06*get(geom_x[0])+.04*get(geom_x[1])
   scy=1.+.06*get(geom_y[0])+.03*get(geom_y[1])
   stretch=np.array([scx,scy,1.+.10*get('rib_length') if a.startswith('bust') else 1.])
   # Fade overlapping phases only, preserve authored pure endpoint coefficients.
   gain_a=(1-.22*abs(u)*abs(parent))*(1-.18*max(0.,u*w))
   gain_b=(1-.22*abs(w)*abs(parent))*(1-.18*max(0.,u*w))
   # Concave ease near extreme has unit endpoint and nonzero centre slope.
   blend=lambda z:z*(.86+.14*abs(z)**2)
   u_weight=blend(u)
   if a=='glute_projection':
    # Final art pass: avoid a flat retraction or bulbous end while keeping
    # the centre slope and monotonic signed response.
    u_weight*=1.-(.35 if u<0 else .10)*u*u
   da=u_weight*gain_a*self.local[a]
   db=blend(w)*gain_b*self.local[b]
   if a=='glute_projection' and u<-.60:
    t=float(ramp(-u,.60,1.00))
    da=(1.-t)*da+t*abs(blend(u))*gain_a*self.rounded[a]
   if b=='bust_lower_fill' and w<-.60:
    t=float(ramp(-w,.60,1.00))
    db=(1.-t)*db+t*abs(blend(w))*gain_b*self.rounded[b]
   q+=(da+db)*stretch
  q[self.body_rim]=v[self.body_rim]
  return q,h
 def measure(self,sliders=None,paths=False):
  p=self.sliders(sliders)
  if not any(p.get(k,0.) for k in BATCH2_IDS):
   return self.structured.measure({k:v for k,v in p.items() if k in self.structured.params},paths=paths)
  v,h=self.deform(p)
  d=measure_base(v,self.tri,self.landmarks,self.head_top+h,paths=paths)
  if paths:
   m,g=d;augment(m,v,self.tri,self.landmarks,self.head_top+h,paths=g,refs=self.measurement_references)
   return m,g
  return augment(d,v,self.tri,self.landmarks,self.head_top+h,refs=self.measurement_references)
 def solve(self,targets,initial=None):
  # B1 solver uses its protected legacy shortcut for unmodified P2.2 requests only;
  # otherwise solve on this object's full measured geometry.
  p=self.sliders(initial)
  if not any(p.get(k,0.) for k in BATCH2_IDS) and all(k in self.structured.params or k in self.structured._aliases for k in targets):
   return self.structured.solve(targets,{k:v for k,v in p.items() if k in self.structured.params})
  return self._solve_full(targets,p)
 def _solve_full(self,targets,initial):
  ids=[];metrics=[];goal=[]
  for k,v in targets.items():
   n=k if k in self.params else self._aliases.get(k)
   if n is None or self.params[n]['metric'] is None:raise ValueError(f'{k}: no physical dimension')
   a=float(v)
   if n in ids or not np.isfinite(a) or a<=0:raise ValueError('invalid physical target')
   ids.append(n);metrics.append(self.params[n]['metric']);goal.append(a)
  if not ids:return initial,self.measure(initial)
  t=np.array(goal)
  def proj(u):
   ps={**initial,**dict(zip(ids,u))}
   for _ in range(3):
    for k in ids:ps[k]=float(np.clip(ps[k],*self.range_for(k,ps)['conditional']))
   return ps
  def read(u):
   ps=proj(u);m=self.measure(ps);return np.array([m[k] for k in metrics]),ps,m
  x=np.array([initial.get(n,0.) for n in ids])
  if len(ids)==1:
   lo,hi=self.range_for(ids[0],initial)['conditional']
   y0,y1=read([lo])[0][0],read([hi])[0][0]
   if not min(y0,y1)-.0003<=t[0]<=max(y0,y1)+.0003:raise ValueError(f'{ids[0]} outside measured allowable dimensions')
   for _ in range(25):
    s=(lo+hi)*.5;y,p,m=read([s])
    if abs(y[0]-t[0])<=.0003:return p,m
    if (y[0]<t[0])==(y0<y1):lo=s
    else:hi=s
  else:
   for _ in range(16):
    y,p,m=read(x);e=t-y;x=np.array([p[k] for k in ids])
    if max(abs(e))<=.0003:return p,m
    J=[]
    for i,k in enumerate(ids):
     step=np.eye(len(ids))[i]*.022
     yp,pp,_=read(x+step);ym,pm,_=read(x-step)
     J.append((yp-ym)/max(pp[k]-pm[k],1.e-9))
    d=np.clip(np.linalg.lstsq(np.array(J).T,e,rcond=1e-6)[0],-1.,1.)
    for s in (1.,.5,.25,.125):
     yy=x+s*d
     if np.linalg.norm(t-read(yy)[0])<np.linalg.norm(e):x=yy;break
    else:break
  raise ValueError('targets not reached in tested conditional domain')

 def anatomical_snapshot(self,sliders=None):
  p=self.sliders(sliders)
  return self.structured.anatomical_snapshot({k:u for k,u in p.items() if k in self.structured.params})
