"""Two independent local static art sculpts. No dynamics or material inference."""
import numpy as np
from anatomy.fields import ramp, window

def belly(x,c,r):
 return 1.0-ramp(abs(x-c),0.,r)

def endpoints(v):
 x,y,z=v.T; ax=np.sqrt(x*x+.006**2); sign=np.sign(x)
 front=(1-ramp(y,-.083,-.031))*ramp(z,1.187,1.224)*(1-ramp(z,1.343,1.368))
 side=1-ramp(ax,.116,.150)
 # Smooth elliptical front-facing displacement. The lower blend follows
 # local footprint curvature (rather than ending on a shared height plane).
 cx=.067
 mid0=.87+.13*ramp(ax,.0,.065)
 mid1=.43+.57*ramp(ax,.0,.056)
 zc=1.277 + .007*((ax-cx)/.065)**2
 rr0=((ax-cx)/.080)**2+((z-zc)/.084)**2
 rr1=((ax-.071)/.087)**2+((z-(zc-.001))/.093)**2
 field0=(1-ramp(rr0,.05,1.30))*front*side*mid0
 field1=(1-ramp(rr1,.04,1.28))*front*side*mid1
 low0=(1-ramp(((ax-.063)/.069)**2+((z-1.235)/.036)**2,.06,1.2))*front*side*mid0
 anchor=ramp(z,1.211,1.251)
 # Small: soften the upper/front apex; add a gentle transition near the
 # footprint below instead of creating a stepped subtraction.
 minus=np.stack((
   -sign*.0042*ramp(ax,.004,.039)*field0*(ax-.051)/.075,
   .0137*field0*anchor-.0024*low0,
   .0028*field0*anchor
 ),axis=1)
 # Full: lateral footprint grows and the centre rides slightly lower;
 # avoid a single horizontal underbust line from an abrupt lower push.
 plus=np.stack((
   sign*.0102*field1*ramp(ax,.031,.095)*ramp(z,1.206,1.258),
   -.0204*field1*(.20+.80*ramp(z,1.212,1.273)),
   -.0038*field1*anchor
 ),axis=1)
 return minus, plus

def interpolate(minus,plus,slider):
 u=float(slider); a=abs(u)
 tangent=(plus-minus)*.5
 return (a*a)*(minus if u<0 else plus) + u*(1.-a)*tangent
