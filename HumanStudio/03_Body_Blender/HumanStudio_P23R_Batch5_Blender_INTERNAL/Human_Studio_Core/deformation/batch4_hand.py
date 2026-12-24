"""Static hand proportions on the canonical T-pose mesh, with protected nail beds."""
import numpy as np
from anatomy.fields import ramp

PALM_TRAVEL_M = .0075
FINGER_TRAVEL_M = .0062
FAN_STEP_M = .00055

def build(base):
    """Return metre vertex deltas per unit coefficient (world X outward, Y across hand).

    Palm length translates the entire digit frame instead of scaling fingers.
    Palm width is a transverse palm change, handed off to translation per digit.
    Finger length follows digit axes, with a separate diagonal thumb and an
    earlier plateau for the shorter fifth digit. Terminal fields are constant
    per digit where possible, leaving the skin plate physically stable for
    barycentric nail attachments; this method does not open/split any digits.
    """
    base=np.asarray(base,dtype=float)
    x,y,z=base.T
    a=np.abs(x); sx=np.sign(x)
    wrist=ramp(a,.646,.688)*ramp(z,1.300,1.345)
    long_mask=ramp(y,-.039,-.023)
    thumb_mask=1.-long_mask
    # Smooth interpolants between observed digit corridors; for separated
    # distal segments the thresholds lie in neutral interdigital gaps.
    step23=ramp(y,-.0031,-.0012)
    step34=ramp(y,.0140,.0158)
    step45=ramp(y,.0307,.0340)
    corridor=-1.5+step23+step34+step45
    palm_l=np.zeros_like(base)
    palm_w=np.zeros_like(base)
    len_f=np.zeros_like(base)
    fan=np.zeros_like(base)
    palm_l[:,0]=PALM_TRAVEL_M*sx*ramp(a,.646,.714)*ramp(z,1.300,1.345)
    palm_y=.094*(y-.0128)
    # Keep the long-digit base section physical and move by corridor after
    # branch separation. Thumb blends earlier due to the diagonal outgrowth.
    hw=ramp(a,.732,.780)
    ht=ramp(a,.699,.715)
    width=(1.-hw)*palm_y + hw*.00120*corridor
    twidth=(1.-ht)*palm_y + ht*(-.00355)
    palm_w[:,1]=wrist*(long_mask*width+thumb_mask*twidth)
    f_middle=ramp(a,.737,.781)
    f_short=ramp(a,.730,.780)
    ft=ramp(a,.673,.715)*(1-ramp(y,-.043,-.015))*(1-ramp(a,.733,.758))
    long_len=(1-step45)*f_middle+step45*f_short
    len_f[:,0]=wrist*sx*(long_mask*FINGER_TRAVEL_M*long_len+.0029*ft)
    len_f[:,1]=-wrist*.0038*ft
    fan_ramp=(1-step45)*ramp(a,.746,.788)+step45*ramp(a,.741,.782)
    fan[:,1]=wrist*(long_mask*FAN_STEP_M*corridor*fan_ramp-.0021*ft)
    return {"palm_length":palm_l,"palm_width":palm_w,"finger_length":len_f,"finger_fan":fan}
