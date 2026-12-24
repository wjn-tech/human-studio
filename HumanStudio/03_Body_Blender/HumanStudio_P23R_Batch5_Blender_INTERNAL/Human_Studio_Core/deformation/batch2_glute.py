"""Static posterior contour controls on the immutable body carrier.

Coordinates and coefficient fields are in metres. Use the original carrier
to evaluate the supports, then add the fields to the shaped body. These are
visual surface controls, not a skeleton adjustment or a tissue simulation.
"""
import numpy as np
from anatomy.fields import ramp, window, gaussian


def build(base):
    """Return Nx3 displacement fields keyed by dimensionless control ID."""
    carrier = np.asarray(base, dtype=np.float64)
    x, y, z = carrier.T
    ax = np.abs(x)

    # Clean falloff before the midline valley, the outer pelvis anchors, and
    # the lower thigh transition. Symmetry is an analytic bilateral support:
    # it does not overwrite the artist-authored neutral asymmetry.
    side = window(ax, .012, .041, .111, .161)
    posterior = ramp(y, .047, .085)
    vertical = window(z, .824, .857, 1.001, 1.040)
    active = side * posterior * vertical
    main = gaussian(z, .932, .033) * gaussian(ax, .084, .035)
    # Balance projection with a small shallow retraction over the surrounding
    # posterior shell, rather than swelling the entire existing volume region.
    # Smooth fourth-norm blend avoids ridges where the balancing bands meet.
    skirt = (
        (.84 * gaussian(z, .865, .020)) ** 4
        + (.69 * gaussian(z, 1.004, .022)) ** 4
        + (.81 * gaussian(ax, .132, .017)) ** 4
    ) ** .25
    projection = active * (main - .72 * skirt)

    # Exchange shape between the two posterior bands. Weight the upper
    # shoulder more broadly so the overall profile is not just a second
    # uniform volume field. No vertical translation or hip-anchor motion.
    upper = gaussian(z, .991, .024)
    lower = gaussian(z, .879, .021)
    fill = active * gaussian(ax, .084, .044) * (upper - 1.05 * lower)

    result = {}
    for name, dy, amplitude in (
        ('glute_projection', projection, .010),
        ('glute_upper_fill', fill, .009),
    ):
        field = np.zeros_like(carrier)
        field[:, 1] = amplitude * dy / max(float(np.max(np.abs(dy))), 1.e-12)
        result[name] = field
    return result
