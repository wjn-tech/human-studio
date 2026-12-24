"""Per-digit static sculpt controls, preserving B4 nail beds on canonical v14.

All values are normalized. For any control k, a side k_l/k_r is an additive
offset to bilateral k; the effective side amount is clamped to [-1,1].
Internal start/cap estimates are material coordinates, not hand rig joints.
"""
import numpy as np

_LABELS = {
 "thumb": ("Thumbs.", "Thumb"), "index": ("Finger.", "Index finger"),
 "middle": ("Middle finger", "Middle finger"), "ring": ("No name.", "Ring finger"),
 "pinky": ("Littlefinger.", "Little finger"),
}
_CONFIG = { # travel, axial fade start/end, radial window in X (metres)
 "index": (.0028,.750,.794,(.751,.765,.777,.793)),
 "middle":(.0032,.750,.805,(.751,.772,.788,.804)),
 "ring":  (.0031,.750,.802,(.751,.768,.784,.799)),
 "pinky": (.0024,.749,.780,(.750,.757,.767,.779)),
}
_TRAVEL = dict(thumb=.0022,**{key:item[0] for key,item in _CONFIG.items()})
IDS={}
for digit,(zh,en) in _LABELS.items():
 for mode, zmode, emode in (("length","Length","length"),("girth","Thin","girth")):
  stem=f"{digit}_{mode}"
  for side,zside,eside in (("","",""),("_l","Left","Left "),("_r","Right","Right ")):
   IDS[stem+side]=dict(label_zh=zside+zh+zmode,label=eside+en+" "+emode,region="hand",
      digit=digit,side={"":"bilateral","_l":"left","_r":"right"}[side],
      mode=mode,length_range_mm=1000*_TRAVEL[digit] if mode=="length" else None,
      units="normalized",minimum=-1.,maximum=1.,default=0.)
def _ramp(x,a,b):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*t*(10+t*(-15+6*t))
def _window(x,a,b,c,d):
 return _ramp(x,a,b)*(1-_ramp(x,c,d))
def _tube_centers(a,y,z,mask,levels):
 """Smooth local axis proxy from dual transverse extents around named digit."""
 data=[]
 for q in levels:
  j=np.flatnonzero(mask & (abs(a-q)<.004))
  if len(j)<6:
   j=np.flatnonzero(mask)[np.argsort(abs(a[mask]-q),kind="stable")[:16]]
  if not len(j):raise ValueError("Finger calibration mask empty")
  data.append([(np.quantile(y[j],.08)+np.quantile(y[j],.92))*.5,
               (np.quantile(z[j],.08)+np.quantile(z[j],.92))*.5])
 yz=np.array(data)
 yz=np.vstack((yz[0],.25*yz[:-2]+.5*yz[1:-1]+.25*yz[2:],yz[-1]))
 return np.interp(a,levels,yz[:,0]),np.interp(a,levels,yz[:,1])

def build(base):
 """Precompute bilateral per-unit fields; side offsets never leak over X=0."""
 v=np.asarray(base,dtype=float)
 x,y,z=v.T;a=np.abs(x);sx=np.sign(x)
 field={}
 # Thumb elongated diagonally in the palm plane. Nail plates occupy only
 # the plateau; the remaining thumb web relaxes into the palm.
 u=.70*(a-.708)-.714*(y+.035)
 vv=.714*(a-.708)+.70*(y+.035)
 thumb=(1-_ramp(y,-.044,-.022))*_window(a,.692,.705,.733,.754)
 w=thumb*_ramp(u,-.012,.0125)
 # Conservative thumb thickness: Z thickness only, tiny, none at nail bed.
 rad=thumb*_window(u,-.011,-.003,.003,.008)
 d=np.zeros_like(v); d[:,0]=sx*.70*_TRAVEL["thumb"]*w;d[:,1]=-.714*_TRAVEL["thumb"]*w
 field["thumb_length"]=d
 d=np.zeros_like(v)
 for sign in (1.,-1.):
  pick=(sx==sign)&(thumb>.85)&(abs(u)<.008)
  if not np.any(pick):raise ValueError("Thumb girth calibration mask empty")
  zc=float(np.median(z[pick])); vc=float(np.median(vv[pick]))
  dv=.023*rad*(vv-vc)*(sx==sign)
  d[:,0]+=sx*.714*dv;d[:,1]+=.70*dv
  d[:,2]+=.023*rad*(z-zc)*(sx==sign)
 field["thumb_girth"]=d
 m0=_ramp(y,-.00305,-.00115);m1=_ramp(y,.0139,.01565);m2=_ramp(y,.0309,.0340)
 partition=dict(index=1-m0,middle=m0*(1-m1),ring=m1*(1-m2),pinky=m2)
 guard=_ramp(z,1.300,1.345)
 for digit,(travel,axial0,axial1,zone) in _CONFIG.items():
  w=partition[digit]*guard
  d=np.zeros_like(v);d[:,0]=sx*travel*_ramp(a,axial0,axial1)*w
  field[digit+"_length"]=d
  radial=w*_window(a,*zone)
  d=np.zeros_like(v)
  for s in (1.,-1.):
   choose=(sx==s)&(w>.98)&(a>=zone[0])&(a<=zone[-1])
   yc,zc=_tube_centers(a,y,z,choose,np.linspace(zone[0],zone[-1],8))
   d[:,1]+=.031*radial*(y-yc)*(sx==s)
   d[:,2]+=.038*radial*(z-zc)*(sx==s)
  field[digit+"_girth"]=d
 return field

def deform_hand(model,verts_after_b4,controls):
 """Apply independently per side to B4 vertices; nonhand coordinates unchanged."""
 if not any(controls.get(k,0.) for k in IDS):
  return verts_after_b4
 v=np.asarray(verts_after_b4)
 out=v.copy()
 fields=getattr(model,"_batch5_hand_fields",None)
 if fields is None:
  fields=build(model.base)
  try:setattr(model,"_batch5_hand_fields",fields)
  except (TypeError,AttributeError):pass
 side=np.asarray(model.base)[:,0]>=0
 b4_length=float(controls.get("finger_length",0.))
 b4_close=(max(0.,-float(controls.get("palm_width",0.)))+
           max(0.,-float(controls.get("finger_fan",0.))))
 for key,d in fields.items():
  u=float(controls.get(key,0.))
  l,r=(float(np.clip(u+float(controls.get(key+s,0.)),-1.,1.)) for s in ("_l","_r"))
  if not (l or r):continue
  # Conservative local overlays when the accepted global hand envelopes
  # already compress the same material region.
  gain=1.-(min(.5,.25*b4_close) if key.endswith("_girth") else .32*abs(b4_length))
  k=np.where(side,l,r)*gain
  out+=d*k[:,None]
 return out
