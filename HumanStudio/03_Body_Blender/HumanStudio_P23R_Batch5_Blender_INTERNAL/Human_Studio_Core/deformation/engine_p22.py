"""Deterministic two-stage body deformation and bounded physical inverse. No Blender dependency."""
from pathlib import Path
import json
import numpy as np
from anatomy.fields import supports,ramp,window,gaussian
from anatomy.landmarks import calibrate
from measurements.engine import measure as measure_mesh
from correctives.engine import apply as correct
from deformation.bust_sculpt import endpoints, interpolate
def load(root=None):
 return Model(Path(root) if root else Path(__file__).resolve().parents[1])
class Model:
 def __init__(self,root):
  self.root=root
  d=np.load(root/'canonical/body.npz',allow_pickle=False)
  self.base=d['v'].astype(np.float64);self.base.setflags(write=False)
  for k in ('tri','flat','counts','uv','body_rim','head_rim','head_top','ev'):setattr(self,k,d[k])
  self.head_top=float(self.head_top)
  self.params=json.loads((root/'Body_Parameter_Registry_P22.json').read_text())
  self.ids=list(self.params)
  fp=root/'anatomy/Body_Landmarks.json';self.landmarks=json.loads(fp.read_text()) if fp.exists() else calibrate(self.base)
  self.weights,axis=supports(self.base)
  self._fields=self.build_fields(axis)
  self._bust=endpoints(self.base)
  self._metric_alias={q['metric']:p for p,q in self.params.items() if q['metric']}
  self._rest=measure_mesh(self.base,self.tri,self.landmarks,self.head_top)
 def build_fields(self,axis):
  b=self.base;x,y,z=b.T;ax=abs(x);sign=np.sign(x);M=np.zeros((len(self.ids),len(b),3),np.float64);w=self.weights
  def put(n,xyz):
   i=self.ids.index(n);amp=self.params[n]['amplitude_m']
   for k,q in enumerate(xyz):M[i,:,k]=amp*q
  def clear(v):return v
  # Segmented C2 spatial warps, feet and rigid-head coupling on the first mode.
  zg=.58*ramp(z,.06,.925)+.42*ramp(z,.86,1.439)
  leg=ramp(z,.068,.858)*(1.-ramp(z,.966,1.437))
  put('height',(0,0,zg));put('leg_length',(0,0,leg))
  armZone=np.maximum(window(z,1.22,1.322,1.438,1.475),ramp(ax,.21,.425)*window(z,1.30,1.348,1.420,1.463))
  armZone=np.where(ax>.55,1.,armZone)
  # Profile reaches full shift at the arm. At the armpit the falloff in X
  # is broad enough to avoid sharp gradient in the very small repair charts.
  sh=ramp(ax,.064,.235)*armZone
  sh*=1-ramp(z,1.427,1.475)
  put('shoulder_width',(sign*sh,0,0))
  stretch=.53*ramp(ax,.201,.420)+.47*ramp(ax,.397,.636)
  put('arm_length',(sign*stretch*armZone,0,0))
  c=window(z,1.137,1.202,1.255,1.356)*(1-ramp(ax,.145,.222))
  limb=1-ramp(z,1.365,1.471)
  put('rib_width',(np.clip(x/.107,-1.28,1.28)*c*limb,0,0))
  depthc=window(z,1.137,1.202,1.306,1.365)*(1-ramp(ax,.145,.222))
  put('rib_depth',(0,np.clip((y+.023)/.082,-1.29,1.24)*depthc*limb,0))
  ww=w['waist']
  put('waist',(np.clip(x/.090,-1.40,1.40)*ww,np.clip((y+.043)/.079,-1.34,1.34)*ww*.87,0))
  pv=window(z,.761,.857,.950,1.083)*np.clip(x/.166,-1.25,1.25)
  put('pelvis_width',(pv,0,0))
  # Bust sculpt is evaluated independently (two signed endpoints).
  g=gaussian(ax,.090,.058)*gaussian(z,.915,.072)*ramp(y,.018,.069)
  g*=window(z,.765,.841,.962,1.059)
  put('glute_volume',(.23*np.clip((ax-.075)/.090,-1.,1.)*sign*g,g,.11*np.clip((z-.918)/.085,-1.,1.)*g))
  ax0,y0=axis
  rx=sign*(ax-ax0)
  def legcirc(n,fx,fy,r0,y0scale,inside):
   xx=np.clip(fx/r0,-1.35,1.35)
   yy=np.clip(fy/y0scale,-1.35,1.35)
   weight=w[n+'_region']
   if inside:xx*=.66+.34*ramp(ax,.021,.079)
   put(n+'_circ',(xx*weight,yy*weight,0))
  w['thigh_region']=window(z,.481,.613,.766,.853)
  w['calf_region']=window(z,.103,.203,.365,.479)
  legcirc('thigh',rx,y-y0,.076,.072,True)
  legcirc('calf',rx,y-y0,.051,.058,False)
  # Canonical neck ring is mathematically invariant, except height's common rigid shift.
  neck=np.flatnonzero(z>=1.476)
  for j,n in enumerate(self.ids):
   if n!='height':M[j,neck]=0.
  M[self.ids.index('height'),self.body_rim]=[0.,0.,self.params['height']['amplitude_m']]
  M[:,z<.035]=0.
  M.setflags(write=False)
  return M
 def sliders(self,sliders):
  if sliders is None:return {}
  values={}
  for name,a in sliders.items():
   if name not in self.params:raise ValueError(f'unknown slider: {name}')
   z=float(a);t=self.params[name]
   if not np.isfinite(z) or not t['minimum']-1.e-10<=z<=t['maximum']+1.e-10:raise ValueError(f'{name} slider outside [{t["minimum"]}, {t["maximum"]}]')
   values[name]=min(t['maximum'],max(t['minimum'],z))
  return values
 def deform(self,sliders=None):
  p=self.sliders(sliders)
  p={k:p.get(k,0.) for k in self.ids}
  if not any(p.values()):return self.base.copy(),0.0
  a=np.array([p[k] for k in self.ids],np.float64)
  # A single additive field in the fixed canonical frame, then second-order
  # corrections. Never read back deformed coordinates as the next baseline.
  d=np.einsum('n,nij->ij',a,self._fields)
  d+=interpolate(*self._bust,p['bust_volume'])
  d=correct(d,self.base,p,self.weights)
  h=float(p['height']*self.params['height']['amplitude_m'])
  d[self.body_rim]=[0.0,0.0,h]
  return self.base+d,h
 def measure(self,sliders=None,paths=False):
  v,h=self.deform(sliders)
  return measure_mesh(v,self.tri,self.landmarks,self.head_top+h,paths=paths)
 def solve(self,targets,initial=None):
  init=self.sliders(initial)
  keys=[];goals=[];met=[]
  for name,val in targets.items():
   par=name if name in self.params else self._metric_alias.get(name)
   if not par or self.params[par]['metric'] is None:raise ValueError(f'{name}: normalized only, or not a solvable physical parameter')
   if par in keys:raise ValueError(f'duplicate targets for {par}')
   x=float(val)
   if not np.isfinite(x) or x<=0:raise ValueError(f'{name}: finite positive metres required')
   keys.append(par);goals.append(x);met.append(self.params[par]['metric'])
  if not keys:return init,self.measure(init)
  lower=np.array([self.params[k]['minimum'] for k in keys]);upper=np.array([self.params[k]['maximum'] for k in keys]);goal=np.array(goals)
  z=np.array([init.get(k,0.) for k in keys])
  def sample(x):
   px={**init,**dict(zip(keys,x.tolist()))}; m=self.measure(px)
   return np.array([m[k] for k in met]),px,m
  tol=.00030
  if len(keys)==1:
   lo=lower.copy();hi=upper.copy();a=sample(lo)[0][0];b=sample(hi)[0][0]
   if not (min(a,b)-tol<=goal[0]<=max(a,b)+tol):
    raise ValueError(f'{met[0]} {goal[0]*100:.2f} cm outside reachable [{min(a,b)*100:.2f}, {max(a,b)*100:.2f}] cm with other parameters held')
   for _ in range(21):
    u=.5*(lo+hi);y,px,m=sample(u)
    if abs(y[0]-goal[0])<=tol:return px,m
    if (y[0]<goal[0])==(b>a):lo=u
    else:hi=u
  else:
   for _ in range(16):
    y,px,m=sample(z);e=goal-y
    if max(abs(e))<=tol:return px,m
    J=np.empty((len(z),len(z)))
    for i in range(len(z)):
     h=.018
     pm=z.copy();pp=z.copy()
     pm[i]=max(lower[i],z[i]-h);pp[i]=min(upper[i],z[i]+h)
     J[:,i]=(sample(pp)[0]-sample(pm)[0])/(pp[i]-pm[i])
    delta=np.linalg.lstsq(J,e,rcond=2e-6)[0]
    now=np.linalg.norm(e)
    for t in (1.,.5,.25,.125,.0625):
     c=np.clip(z+t*np.clip(delta,-1.3,1.3),lower,upper)
     if np.linalg.norm(goal-sample(c)[0])<now-1.e-8:z=c;break
    else:break
   y,px,m=sample(z)
  errs=', '.join(f'{name} reached {m[name]*100:.2f} cm (target {val*100:.2f})' for name,val in zip(met,goal))
  raise ValueError('Target(s) not reachable or solver did not converge at current limits: '+errs)
