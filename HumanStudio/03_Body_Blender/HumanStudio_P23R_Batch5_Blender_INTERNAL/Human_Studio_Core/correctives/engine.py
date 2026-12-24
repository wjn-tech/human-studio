"""Second-order fixes of overlapping first-order fields; no rest geometry change."""
import numpy as np
def apply(d,v,p,w):
 x,y,z=v.T
 # Body midline is preserved; correct adjacent surfaces after same-sign overlap.
 a=max(0,p['rib_width'])*max(0,p['bust_volume'])
 if a:
  d[:,0]-=.0027*a*w['bust']*np.tanh(x/.055)
 b=max(0,p['pelvis_width'])*max(0,-p['waist'])
 if b:
  d[:,0]+=.0025*b*np.tanh(x/.075)*w['waist']*w['pelvis']
 c=max(0,p['leg_length'])*max(0,p['thigh_circ'])
 if c:d[:,0]-=.0030*c*w['thigh']*np.tanh(x/.055)
 e=max(0,p['shoulder_width'])*max(0,p['arm_length'])
 if e:d[:,0]-=.0021*e*w['shoulder']*np.tanh(x/.075)
 return d
