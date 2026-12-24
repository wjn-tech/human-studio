"""Focal anterior knee / posterior elbow contours. Static rest mesh; no joint transforms."""
import numpy as np
from anatomy.fields import window, ramp

IDS={
 'elbow_profile':dict(label='Elbow Point Profile',label_zh='Elbow Point Profile',region='Arms',
 definition='Resize the local contours of the back elbow only, without changing the length of the arm or the position of the joint; not the elbow。',amplitude_mm=1.35),
 'knee_profile':dict(label='Front Knee Profile',label_zh='Front Knee Profile',region='Legs',
 definition='Minorly adjust local prominence along the front of the knee; no adjustment to the knee width, knee height or internal or external flip。',amplitude_mm=1.60),
}
def build(base):
 x,y,z=base.T
 a=np.abs(x)
 # Broad falloffs along the lateral / upstream skin, exact compact support at both boundaries.
 forek=1-ramp(y,-.039,-.006)
 k=window(z,.458,.493,.525,.560)*window(a,.054,.087,.121,.155)*forek
 elbow=window(a,.360,.384,.407,.438)*window(z,1.339,1.377,1.412,1.443)*ramp(y,.027,.055)
 f={}
 for name,g in [('elbow_profile',.00135*elbow),('knee_profile',-.00160*k)]:
  f[name]=np.zeros_like(base)
  f[name][:,1]=g
 return f
