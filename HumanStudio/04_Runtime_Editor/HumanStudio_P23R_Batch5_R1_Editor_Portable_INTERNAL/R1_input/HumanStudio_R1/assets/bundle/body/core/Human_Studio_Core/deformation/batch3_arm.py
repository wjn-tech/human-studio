"""Static upper-arm, forearm and elbow controls in frozen T-pose coordinates."""
import numpy as np
from anatomy.fields import ramp, window

UPPER_DISPLACEMENT_M = .014
FOREARM_DISPLACEMENT_M = .015

def build(base):
    """Return per-vertex metre displacements per unit slider coefficient.

    Length controls use eased material-coordinate displacements. Distal plateau
    preserves hand shape; callers must translate detached nail objects too.
    Elbow contour changes cross section only and preserves the joint carrier.
    """
    base=np.asarray(base,dtype=float)
    x,y,z=base.T
    ax=np.abs(x)
    sx=np.sign(x)
    upper=np.zeros_like(base); fore=np.zeros_like(base); elbow=np.zeros_like(base)
    arm_gate=ramp(z,1.265,1.336)
    upper[:,0]=UPPER_DISPLACEMENT_M*sx*ramp(ax,.200,.387)*arm_gate
    fore[:,0]=FOREARM_DISPLACEMENT_M*sx*ramp(ax,.412,.623)*arm_gate
    w=window(ax,.339,.385,.416,.461)*arm_gate
    for side in (1.,-1.):
        ok=sx==side
        pool=np.flatnonzero(ok&(z>1.30))
        # Same donor selection as P2.2 landmark calibration. Each donor lies
        # in the plateau, hence the arithmetic mean displacement is zero.
        donors=pool[np.argsort(np.abs(ax[pool]-.400),kind="stable")[:36]]
        c=base[donors].mean(0)
        elbow[ok,1]=.052*(y[ok]-c[1])*w[ok]
        elbow[ok,2]=-.028*(z[ok]-c[2])*w[ok]
    return {"upper_arm_length":upper,"forearm_length":fore,"elbow_contour":elbow}
