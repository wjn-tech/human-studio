"""Breast shapes, added on top of the approved ones. Called by build_r45b.py.

The chest wall behind the breast is the fairest surface through the skin around it, the rest is breast.
smaller   less height over that wall.
fuller    two parts. Rounder: more of its own height and a wider base. Forward: growth with the outline of a real breast, a long slope from below the collarbone, the most volume at and below the tip, a soft end
          towards the breastbone and the armpit, and a fold underneath that holds the skin. Heavier stages rest lower.
Static T-pose shapes: real hanging belongs to the physics stage."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
import geo
from shapes_r43 import stiff_knots

s = geo.smooth
SMALL = .52                                      # share of the height that is lost at -1
# forward mm, outward and down (direction of the growth at the tip); rounder: share of the own height added, wider: base in share of its width, rest: mm lower, blunt: broader tip
STAGES = dict(full=dict(forward=11.5, out=.22, down=.12, rounder=.38, wider=.13, rest=2.5, blunt=1.), heavy=dict(forward=9.5, out=.28, down=.34, rounder=.50, wider=.16, rest=9.5, blunt=2.1))      # heavy comes on top of full
FOLLOW = dict(lean=.45, soft=.55, heavy=.75)     # breast size per unit of chest fat: below 0, from 0 to 1, from 1 to 2
LIMITS = (-1., 2.)
ROOM = .3                                        # a fuller body has room for larger breasts: added to the upper limit per unit of chest fat
TIP = (.067, 1.274)                              # metres beside the breastbone and above the floor
REACH = dict(up=.128, middle=.060, side=.080)    # metres from the tip to where the growth ends


def wall(b, sg):
    """Chest wall behind one breast and the height of the breast over it."""
    x, y, z = b.v.T; ax = x*sg; e = ((ax-.071)/.064)**2+((z-1.298)/.069)**2; free = (e < 1.) & (y < -.01) & (z > 1.231) & (ax > .008)
    A = (b.L@sparse.diags(1/b.m)@b.L).tocsr(); i, k = np.flatnonzero(free), np.flatnonzero(~free); w = b.v.copy(); w[i] = splu(A[i][:, i].tocsc()).solve(-(A[i][:, k]@b.v[k])); return i, w


def growth(b, sg):
    """0..1 on the skin: 1 at the tip. Above the tip a long, almost straight slope; below it the growth follows the height of the breast, so the fold stays."""
    x, y, z = b.v.T; ax = x*sg; i, w = wall(b, sg); h = np.clip((w[:, 1]-b.v[:, 1])/(w[:, 1]-b.v[:, 1])[i].max(), 0, 1); u, q = ax-TIP[0], z-TIP[1]
    tx = np.where(u > 0, u/REACH['side'], -u/REACH['middle']); tz = np.clip(q/REACH['up'], 0, None); r = np.sqrt(tx**2+tz**2); f = np.clip(1-r**2., 0, 1)**1.8
    below = s((q+.012)/.024); f = f*(below+(1-below)*s(h/.92)); return f*(y < 0)*(ax > 0)*s(ax/.012)


def shapes(b):
    out = {}
    for side, sg in (('l', 1), ('r', -1)):
        i, w = wall(b, sg); f = growth(b, sg); D = dict(small=-SMALL*(b.v-w))
        h = b.v-w; H = -h[:, 1]; k = np.clip(H/H[i].max(), 0, 1); c = np.array([sg*(TIP[0]+.004), 0, 1.262])
        low = (.40+.60*s((TIP[1]+.040-b.v[:, 2])/.065))[:, None]                     # the upper half keeps its slope, the lower half fills
        for name, q in STAGES.items():
            d = q['forward']*1e-3*(1-(1-f)**q['blunt'])[:, None]*np.array([sg*q['out'], -1., -q['down']])+q['rounder']*low*h; g = (w-c)*q['wider']*np.array([1., 0, .7]); g[:, 0] *= np.where(g[:, 0]*sg < 0, .6, 1.)
            d += g*low*s(k/1.05)[:, None]*1.25; d[:, 2] -= q['rest']*1e-3*s(k/.9); D[name] = d
        for name, d in D.items():
            d = b.diffuse(d, dict(small=5., full=8., heavy=10.)[name]); d[b.v[:, 0]*sg <= 0] = 0; d[np.linalg.norm(d, axis=1) < 4e-5] = 0; d[b.rim] = 0; out[f'breast_{name}_{side}'] = d
    return out


def knots(b, covered):
    """Beside the spine the body holds two knots of needle triangles. The R4.4 shapes for covered slider edges still stretch them by up to half a
    millimetre, which turned one triangle over in one of 3,264 test bodies. These small additions let the knots shift and turn only."""
    out = {}
    for k, c in covered.items():
        d = stiff_knots(b, c)-c; d[np.linalg.norm(d, axis=1) < 1e-7] = 0; d[b.rim] = 0
        if np.abs(d).max() > 1e-6:
            out[f'knot.{k}'] = d
    return out
