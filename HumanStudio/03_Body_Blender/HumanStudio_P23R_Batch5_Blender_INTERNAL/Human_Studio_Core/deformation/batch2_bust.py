"""Conservative upper/lower redistribution around the existing v01.2 chest footprint."""
import numpy as np
from anatomy.fields import ramp

def build(base):
 x,y,z=base.T
 ax=np.sqrt(x*x+.005**2)
 anterior=(1-ramp(y,-.088,-.030))*(1-ramp(ax,.107,.147))
 sternum=.26+.74*ramp(ax,.006,.050)
 upper=1-ramp(((ax-.067)/.081)**2+((z-1.306)/.056)**2,.035,1.)
 lower=1-ramp(((ax-.070)/.076)**2+((z-(1.273+.006*((ax-.070)/.072)**2))/.047)**2,.04,1.)
 # Both curves fade before the shoulder and existing lower rib contour.
 lower_gate=ramp(z,1.221,1.260)
 top_gate=1-ramp(z,1.329,1.369)
 H=upper*anterior*sternum*top_gate
 L=lower*anterior*sternum*lower_gate
 sy=np.sign(x)
 flank=ramp(ax,.039,.100)
 A=np.stack((.0014*sy*flank*H, -.0068*H+.0009*L, .0012*H),axis=1)
 B=np.stack((.0020*sy*flank*L, -.0085*L+.0012*H, -.0017*L),axis=1)
 return {'bust_upper_fill':A,'bust_lower_fill':B}
