"""P2.3 Batch 2 waist/abdomen generators authored on frozen material coordinates."""
import numpy as np
from anatomy.fields import ramp, window

def build(base):
    """Return signed unit slider deltas in world metres for calibrated canonical vertices.

    Waist width is a flank-led transverse change, with a small reciprocal
    front/back component to distinguish it from the girth control. The lower
    abdominal slider changes the anterior silhouette only below the navel;
    it does not change pelvis coordinates. No displacement changes Z.
    """
    base = np.asarray(base, dtype=float)
    x, y, z = base.T
    ax = np.abs(x)

    waist = np.zeros_like(base)
    flank = ramp(ax, .021, .086)*window(z, 1.033, 1.129, 1.158, 1.226)
    waist[:,0] = .0062*np.sign(x)*flank
    # Tiny recoil is distributed on the front/back surfaces, rather than
    # compressing the entire waist section or dragging the chest and hips.
    yc = y + .0365
    face = (1-ramp(ax, .037, .089))*window(z, 1.072, 1.132, 1.157, 1.217)
    waist[:,1] = -.00125*np.clip(yc/.055,-1.,1.)*face

    abdomen = np.zeros_like(base)
    # Flat endpoints use quintic ramps on the original anatomy. The compact
    # window excludes pelvis, side/back and the upper abdomen/navel carriers.
    anatomy = window(z, 1.005, 1.048, 1.070, 1.113)
    anterior = 1.-ramp(y, -.078, -.030)
    center = 1.-ramp(ax, .036, .106)
    abdomen[:,1] = -.0055 * anatomy * anterior * center
    return {"waist_width": waist, "abdomen_lower": abdomen}
