"""Deterministic static anatomical supports in physical units, independent from Blender."""
import numpy as np
def ramp(x,a,b):
 t=np.clip((x-a)/(b-a),0.0,1.0)
 return t*t*t*(10.+t*(-15.+6.*t))
def window(x,a,b,c,d):return ramp(x,a,b)*(1.-ramp(x,c,d))
def leg_axis(v):
 z=v[:,2];x=np.abs(v[:,0]);y=v[:,1];zz=np.linspace(.10,.79,24)
 cent=[]
 for h in zz:
  k=(abs(z-h)<.018)&(v[:,0]>.012)
  cent.append([np.median(x[k]),np.median(y[k])])
 cent=np.array(cent)
 # Three-point symmetric filtering prevents arbitrary rapid axis changes with tessellation.
 c=np.vstack([cent[0],.25*cent[:-2]+.50*cent[1:-1]+.25*cent[2:],cent[-1]])
 return np.interp(z,zz,c[:,0]),np.interp(z,zz,c[:,1])
def gaussian(z,c,d):
 return np.exp(-.5*((z-c)/d)**2)
def supports(v):
 x,y,z=v.T;a=abs(x);a0,c0=leg_axis(v);yy=y-c0
 T=1-ramp(a,.183,.252)
 upper=window(z,1.207,1.31,1.445,1.474)
 upper=np.maximum(upper,ramp(a,.242,.39)*window(z,1.305,1.350,1.427,1.476))
 chest=window(z,1.145,1.196,1.276,1.355)*T
 waist=window(z,1.018,1.104,1.165,1.245)*T
 pelvis=window(z,.755,.845,.987,1.070)
 front=1-ramp(y,-.074,-.023)
 back=ramp(y,.012,.062)
 thigh=window(z,.485,.580,.735,.858)
 calf=window(z,.105,.196,.354,.49)
 foot=(1-ramp(z,.098,.154))*ramp(a,.035,.070)
 hand=ramp(a,.611,.651)*ramp(z,1.286,1.335)
 arm=ramp(a,.202,.285)*upper
 w={
 'neck':ramp(z,1.411,1.470)*(1-ramp(a,.058,.111)),
 'shoulder':upper*window(a,.089,.145,.215,.296),
 'clavicle':window(z,1.344,1.380,1.409,1.454)*window(a,.017,.05,.155,.216)*(1-ramp(y,.015,.068)),
 'rib_cage':chest,'bust':chest*front*ramp(a,.014,.060),
 'back':window(z,.99,1.071,1.368,1.434)*T*back,
 'waist':waist,
 'abdomen':window(z,.991,1.041,1.156,1.226)*T*front,
 'pelvis':pelvis,'glutes':pelvis*back,
 'upper_arm':arm*(1-ramp(a,.379,.468)),
 'forearm':arm*window(a,.391,.46,.594,.654),
 'wrist':hand*0+arm*window(a,.569,.613,.642,.689),
 'palm':hand*(1-ramp(a,.689,.743)),
 'thigh':thigh,
 'knee':window(z,.419,.475,.526,.601),
 'calf':calf,
 'ankle':window(z,.041,.076,.122,.18),
 'foot':foot}
 # Digits are soft basin weights, not new bones or hard cuts. Y axes were set
 # using the actual T-pose nail anchors; feet follow the oblique toe-length fan.
 fd=np.stack([gaussian(y,c,b) for c,b in [(-.054,.010),(-.015,.007),(.006,.007),(.024,.007),(.043,.0058)]])
 fd/=np.maximum(fd.sum(0),1.e-12)
 ft=np.stack([gaussian(a,c,b) for c,b in [(.114,.0095),(.133,.0059),(.146,.00545),(.159,.0048),(.169,.0042)]])
 ft/=np.maximum(ft.sum(0),1.e-12)
 for i in range(5):
  hh=ramp(a,[.677,.726,.733,.729,.705][i],[.710,.766,.780,.774,.747][i])*hand
  tt=(1-ramp(y,[-.087,-.096,-.092,-.091,-.078][i],[-.064,-.073,-.071,-.068,-.057][i]))*foot
  w[f'finger_{i+1}']=hh*fd[i];w[f'toe_{i+1}']=tt*ft[i]
 for k in list(w):
  if k.startswith(('finger','toe')) or k in ['foot','hand','palm','wrist','calf','thigh','knee','ankle','shoulder','forearm','upper_arm','glutes','clavicle']:
   lf=ramp(x,-.005,.005)
   w[k+'_L']=w[k]*lf;w[k+'_R']=w[k]*(1.-lf)
 return w, (a0,c0)
