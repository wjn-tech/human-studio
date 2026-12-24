"""Ordered static anatomical spaces on immutable canonical carriers."""
import numpy as np
from anatomy.fields import ramp, window

NEW=('body_width','body_depth','torso_length','neck_length','neck_width','neck_depth','shoulder_slope','rib_length','pelvis_depth')
# Dimensionless cap for same-direction combinations. Caps never alter P2.2-only states.
PAIRS=(
 ('body_width','rib_width',1.50),('body_width','shoulder_width',1.57),('body_width','pelvis_width',1.55),
 ('body_depth','rib_depth',1.48),('body_depth','pelvis_depth',1.46),('neck_width','neck_depth',1.54),
 ('torso_length','neck_length',1.49),('torso_length','height',1.67),('torso_length','rib_length',1.54),
 ('shoulder_slope','neck_length',1.64),('rib_length','rib_depth',1.55),('pelvis_depth','glute_volume',1.63),
)
class AnatomyFields:
 def __init__(self, base):
  x,y,z=base.T;ax=abs(x)
  self.floor=z<.035
  self.torso=window(z,.675,.948,1.337,1.453)*(1-ramp(ax,.132,.262))
  self.tlen=np.where((ax>.29)&(z>1.245),1.,ramp(z,.955,1.392))
  self.necklen=ramp(z,1.401,1.477)*(1-ramp(ax,.059,.100))
  # These cross-section changes attenuate before the fixed interface ring.
  self.neckcross=window(z,1.404,1.449,1.468,1.488)*(1-ramp(ax,.047,.101))
  self.slope=ramp(ax,.056,.238)*window(z,1.254,1.324,1.443,1.475)
  self.slope=np.where((ax>.29)&(z>1.245),1.,self.slope)
  self.ribwin=window(z,1.115,1.186,1.323,1.381)*(1-ramp(ax,.144,.227))
  self.ribdist=np.clip((z-1.253)/.071,-1.45,1.45)
  self.pelvis=window(z,.730,.841,.961,1.066)
  self.xyz=base
 def fields(self):
  return {'frame_torso':self.torso,'frame_trunk_length':self.tlen,'frame_neck_length':self.necklen,
          'frame_neck_section':self.neckcross,'frame_shoulder':self.slope,'frame_rib':self.ribwin,'frame_pelvis':self.pelvis}
 def transform(self, body, p, amp, head_z, ring, base_rim):
  q=body.copy()
  def a(n):return float(p.get(n,0)*amp[n])
  # L1 framing scales pre-deformed POSITION, not the original P2.2 endpoint vector.
  q[:,0]*=1+a('body_width')*self.torso
  q[:,1]+=(q[:,1]+.024)*a('body_depth')*self.torso
  l=a('torso_length')
  q[:,2]+=l*self.tlen
  # L2 local shells follow framing (material carrier coordinates provide support).
  # Relation gains are deliberately small; details are still static geometry.
  coupling=1.-.20*max(0.,p.get('body_depth',0.)*p.get('pelvis_depth',0.))
  q[:,1]+=(q[:,1]-.009)*a('pelvis_depth')*self.pelvis*coupling
  q[:,2]+=self.ribdist*a('rib_length')*self.ribwin*(1.-.17*max(0.,p.get('torso_length',0.)*p.get('rib_length',0.)))
  q[:,2]+=a('shoulder_slope')*self.slope
  q[:,0]*=1+a('neck_width')*self.neckcross
  q[:,1]+=(q[:,1]-.015)*a('neck_depth')*self.neckcross
  nz=a('neck_length')
  q[:,2]+=nz*self.necklen
  q[self.floor]=body[self.floor]
  h=head_z+l+nz
  q[ring]=base_rim+[0.,0.,h]
  return q,h
