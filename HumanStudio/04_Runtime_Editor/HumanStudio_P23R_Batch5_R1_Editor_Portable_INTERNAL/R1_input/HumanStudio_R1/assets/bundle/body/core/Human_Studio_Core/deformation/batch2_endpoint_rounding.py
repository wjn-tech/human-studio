"""Local end-of-slider sculpt alternatives; never touch neutral or the central 60%."""
import numpy as np
from anatomy.fields import ramp,window

def build(base):
 x,y,z=base.T;ax=np.sqrt(x*x+.004**2);out={}
 shape=window(ax,.012,.042,.113,.161)*ramp(y,.049,.099)*window(z,.832,.891,.957,1.026)
 g=np.zeros_like(base,dtype=float)
 g[:,1]=-.0043*shape
 out['glute_projection']=g
 start=ramp(z,1.226,1.258)
 ellipse=(1-ramp(((ax-.066)/.083)**2+((z-1.287)/.079)**2,.05,1.33))*start*(1-ramp(y,-.085,-.040))*(.58+.42*ramp(ax,.006,.052))*(1-ramp(z,1.327,1.367))
 b=np.zeros_like(base,dtype=float)
 b[:,1]=.0074*ellipse
 b[:,2]=.00095*ellipse
 out['bust_lower_fill']=b
 return out
