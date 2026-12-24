"""Conservative bilateral foot shape controls on immutable material coordinates.

Coordinates are metres. The local foot length controls translate the toe
area fore-aft, preserving the base geometry for barycentric nail following.
These are surface controls, not a foot rig or clinical recommendations.
"""
import numpy as np
from anatomy.fields import ramp, window


# Stop below the upper ankle; no new field may move Z at plantar contacts.
UPPER_BOUNDARY_Z = .134
PROTECTED_ARCH_FLOOR_Z = .006


def build(base):
    """Return Nx3 displacement coefficients in metres per +1 slider unit."""
    carrier = np.asarray(base, dtype=np.float64)
    x, y, z = carrier.T
    ax = np.abs(x)
    side = np.sign(x)
    # Canonical toes point toward -Y. Neutral rear heel (Y >= +34 mm)
    # and the whole upper ankle retain their original positions.
    support = (1. - ramp(z, .069, UPPER_BOUNDARY_Z)) * ramp(ax, .050, .082)
    heel_guard = 1. - ramp(y, -.098, .034)
    length = -.0085 * support * heel_guard

    # Transverse scaling around each foot's own center, not across both
    # feet. At a toe depth, every digit is scaled with the same gain; no
    # attraction toward neighboring tips or nearest-digit reassignment.
    width_win = 1. - ramp(y, -.079, -.016)
    width = .099 * side * (ax - .137) * width_win * support

    # Oblique front of the toe fan in the canonical material frame. The
    # medial two digits are longer and the lateral tips recede. There is
    # no change in transverse toe separation from this control.
    tipline = -.138 + .035 * ramp(ax, .132, .173)
    fan = 1. - ramp(y - tipline, .010, .052)
    toe = -.0040 * fan * (1. - ramp(z, .034, .070)) * support

    # A medial midfoot-only plantar profile. Preserve the entire original
    # contact band Z <= 6 mm, and do not reach the heel or forefoot tips.
    # 3.2 mm maximum lowering where the input Z > 6 mm means this field
    # alone cannot move the surface below the canonical floor at |u| <= 1.
    medial = (1. - ramp(ax, .116, .148)) * ramp(ax, .084, .101)
    arch_span = window(y, -.071, -.049, -.018, .020)
    plantar = window(z, PROTECTED_ARCH_FLOOR_Z, .021, .039, .076)
    arch = .0032 * medial * arch_span * plantar

    fields = {k: np.zeros_like(carrier) for k in
              ('foot_length', 'forefoot_width', 'arch_height', 'toe_length')}
    fields['foot_length'][:, 1] = length
    fields['forefoot_width'][:, 0] = width
    fields['arch_height'][:, 2] = arch
    fields['toe_length'][:, 1] = toe
    return fields
