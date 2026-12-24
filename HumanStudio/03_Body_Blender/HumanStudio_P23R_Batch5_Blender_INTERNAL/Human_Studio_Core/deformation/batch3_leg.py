"""Static, separate leg length and knee silhouette fields for Human Studio.

Evaluate on immutable canonical material coordinates, then add to the shaped
mesh. Positive length increases the relevant segment upwards, leaving the
soles on their existing support plane. This is not a skeletal model.
"""
import numpy as np
from anatomy.fields import ramp, window


# Metres / unit. Use the same constants for the separate head and its neck ring.
HEAD_Z = {'thigh_length': .026, 'calf_length': .023}


def build(base):
    """Return Nx3 coefficient fields in metres for unit slider displacement."""
    carrier = np.asarray(base, dtype=np.float64)
    x, y, z = carrier.T
    field = {k: np.zeros_like(carrier) for k in (*HEAD_Z, 'knee_contour')}

    # The soft transition is strictly confined to the appropriate leg segment.
    # Above it the coefficient is exactly constant, including on all arm and
    # neck anchors: do not add width, side shift, or global scaling.
    field['thigh_length'][:, 2] = HEAD_Z['thigh_length'] * ramp(z, .543, .842)
    field['calf_length'][:, 2] = HEAD_Z['calf_length'] * ramp(z, .157, .447)

    # Small bilateral silhouette change of the knee in material coordinates,
    # spread over the surrounding surface. Do not alter the joint height or
    # attempt to sculpt a displaced knee cap.
    knee = window(z, .421, .471, .524, .587)
    side = np.sign(x)
    cx = .110 + .095 * (.511 - z)
    lateral = np.tanh((np.abs(x) - cx) / .044)
    broad = .70 + .30 * window(y, -.061, -.026, .017, .065)
    anterior = 1. - ramp(y, -.042, .010)
    transverse = 1. - .31 * lateral ** 2
    field['knee_contour'][:, 0] = .0030 * side * lateral * broad * knee
    field['knee_contour'][:, 1] = -.0018 * anterior * transverse * knee
    return field
