"""Parts of shoes. Every part is a net of rows and columns, so it has clean four-sided faces and a flat picture of its own. Places are those of last.py."""
import numpy as np
from scipy.ndimage import gaussian_filter1d

from .last import closed, even, offset, skin, smooth, unit


class Part:
    """P: (rows, columns, 3). wrap: the last column joins the first. look: function that paints it (paint.py). rigid: 'rear' = never bends at the ball. out: +1 if rows x columns look outwards."""
    def __init__(s, name, P, wrap=False, look=None, flip=False, kind='', **info):
        s.name, s.P, s.wrap, s.look, s.flip, s.kind, s.info = name, np.asarray(P, float), wrap, look, flip, kind, info

    def grid(s):
        r, c = s.P.shape[:2]; k = c if s.wrap else c-1; i, j = np.meshgrid(np.arange(r-1), np.arange(k), indexing='ij'); a, b = i*c+j, i*c+(j+1) % c; q = np.stack([a, b, b+c, a+c], -1).reshape(-1, 4); return q[:, ::-1] if s.flip else q

    def normals(s):
        P = np.concatenate([s.P[:, -1:], s.P, s.P[:, :1]], 1) if s.wrap else np.concatenate([2*s.P[:, :1]-s.P[:, 1:2], s.P, 2*s.P[:, -1:]-s.P[:, -2:-1]], 1); u = P[:, 2:]-P[:, :-2]; Q = np.concatenate([2*s.P[:1]-s.P[1:2], s.P, 2*s.P[-1:]-s.P[-2:-1]]); v = Q[2:]-Q[:-2]; return unit(np.cross(u, v))*(-1 if s.flip else 1)


def rim_line(last, heel, side, middle, inner=None, n=1200, heel_x=.1045, fair=.0025):
    """The upper edge, from the heel over the outer side to the front and back over the inner side. heel: height at the back. Places: ('s', y, z) on the side, ('r', y, dx) on the back of the foot, ('f', z, dx) on the front of the leg, dx metres away from the middle. fair: metres over which corners are rounded."""
    def at(q, out):
        k, a, b = (*q, 0.)[:3]; b = b if k == 's' or out else -b; return last.side(a, b, out) if k == 's' else last.ridge(a, b) if k == 'r' else last.front(a, b)
    m = at(middle, True); p = np.array([last.heel(heel, heel_x), *(at(q, True) for q in side), m, *(at(q, False) for q in (inner or side)[::-1])]); c = closed(p, n); k = fair*n/np.linalg.norm(np.roll(c, -1, 0)-c, axis=1).sum(); c = gaussian_filter1d(c, k, axis=0, mode='wrap'); c = last.onto(c, turns=4); return c, int(np.argmin(np.linalg.norm(c-m, axis=1)))/n


def upper(last, low, high, mid, n=112, rows=15, ease=None, turns=260, toe=.5):
    """The net between the sole and the upper edge. mid: share of the edge where the foremost point lies."""
    i = int(low[:, 1].argmin()); L = even(low, n, marks=[i/len(low)], to=[toe], bend=.016); H = even(high, n, marks=[mid], to=[toe]); return skin(last, L, H, rows, turns, ease)


def feather(last, z=.002, out=0.):
    """Where the upper meets the sole: all round at the height z."""
    c = last.outline[::2]; p = np.c_[c, np.full(len(c), z)]; return last.onto(p, away=out, turns=10, flat=True)


def finish(last, P, thick, puff=None, inside=.030, rows=5, roll=3, wrap=True):
    """Outer net -> with thickness: a round edge and a lining that goes `inside` metres down. thick: metres, puff: (rows, columns) more on the outside. The first rows are the outside, then the edge, then the lining."""
    N = Part('', P, wrap).normals(); N *= np.sign((N*last.normal(P.reshape(-1, 3)).reshape(P.shape)).sum(2).mean()); t = np.broadcast_to(np.asarray(thick, float), P.shape[1:2])[:, None]; e = 0 if puff is None else puff[..., None]; O = P+N*e; top, m = P[-1], N[-1]; along = unit(P[-1]-P[-2]); along = unit(along-m*(along*m).sum(1, keepdims=True)); full = t+(0 if puff is None else puff[-1][:, None]); c = top+m*(full/2-t); R = []
    for k in range(1, roll+1):
        a = np.pi*k/(roll+1); R.append(c+m*np.cos(a)*full/2+along*np.sin(a)*full/2)
    l = np.r_[0, np.cumsum(np.linalg.norm(P[::-1][1:]-P[::-1][:-1], axis=2).mean(1))]; I = []; inside = min(inside, l[-1])
    for k in range(rows+1):
        q = inside*k/rows; j = np.interp(q, l, np.arange(len(l))); a = int(j); f = j-a; Q = P[::-1]; M = N[::-1]; b = min(a+1, len(Q)-1); I.append(Q[a]*(1-f)+Q[b]*f-(M[a]*(1-f)+M[b]*f)*t*(1+1.2*smooth(q, .012, .040)))          # deeper down it keeps away from the outside, so it never looks out of a fold
    return np.concatenate([O, np.array(R), np.array(I)]), len(P), roll


def tube(last, line, radius, around=10, wrap=True, away=0.):
    """A soft roll along a curve on the shape."""
    l = np.asarray(line, float); d = unit(np.roll(l, -1, 0)-np.roll(l, 1, 0)) if wrap else unit(np.gradient(l, axis=0)); n = last.normal(l); n = unit(n-d*(n*d).sum(1, keepdims=True)); b = np.cross(d, n); a = 2*np.pi*np.arange(around)/around; r = np.broadcast_to(np.asarray(radius, float), len(l))[:, None, None]; return (l+n*away)[:, None]+r*(np.cos(a)[None, :, None]*n[:, None]+np.sin(a)[None, :, None]*b[:, None])


def slab(O, N, thick, edge=3):
    """A piece with an outside and an inside and round edges: strap or tongue. O: outer net (rows along, columns across), closed round the columns."""
    r, c = O.shape[:2]; t = np.broadcast_to(np.asarray(thick, float), (r, c))[..., None]; I = O-N*t; side = []
    for k, (j, w) in enumerate(((-1, 1), (0, -1))):
        u = unit(O[:, j]-O[:, -2 if j else 1]); m = (O[:, j]+I[:, j])/2; h = t[:, j]/2; side.append([m+u*np.sin(a)*h*1.0+N[:, j]*np.cos(a)*h for a in np.pi*np.arange(1, edge+1)/(edge+1)])
    return np.concatenate([O, np.stack(side[0], 1), I[:, ::-1], np.stack(side[1][::-1], 1)], 1)


# ---- soles ---------------------------------------------------------------------------------------------------------------------------------------
def wall(outline, top, bottom, bulge, rows, n=112, toe=.5, share=None):
    """Side of a sole. top, bottom: height at every place of y. bulge: (share 0 below .. 1 above, y) -> metres outside the outline."""
    i = int(outline[:, 1].argmin()); c = even(outline, n, marks=[i/len(outline)], to=[toe], bend=.016); R = []
    for t in (np.linspace(0, 1, rows) if share is None else share):
        q = offset(c, bulge(t, c[:, 1])); R.append(np.c_[q, bottom(c[:, 1])*(1-t)+top(c[:, 1])*t])
    return np.array(R)


def plate(ring, height, across=5, n=None):
    """Closes a ring from side to side: first and middle place are the tips. height: (x, y) -> z or None to go straight across."""
    n = len(ring); h = n//2; a = ring[:h+1]; b = np.r_[ring[:1], ring[h:][::-1]] if n % 2 == 0 else None; b = np.array([ring[(-k) % n] for k in range(h+1)]); t = np.linspace(0, 1, across+1)[:, None, None]; P = a[None]*(1-t)+b[None]*t
    if height is not None:
        P[..., 2] = np.where((t[..., 0] > 0) & (t[..., 0] < 1), height(P[..., 0], P[..., 1]), P[..., 2])
    return P


# ---- laces, cords, straps ------------------------------------------------------------------------------------------------------------------------
def spline(p, n):
    """An open smooth curve through points, n places."""
    from scipy.interpolate import CubicSpline
    p = np.asarray(p, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)**.6)]; f = CubicSpline(t, p, bc_type='natural'); c = f(np.linspace(0, t[-1], 60*len(p))); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; return np.stack([np.interp(np.linspace(0, l[-1], n), l, c[:, k]) for k in range(3)], 1)


def ribbon(line, up, width, thick, around=8, power=4., taper=None):
    """A band along a curve. up: direction of its flat side at every place. Its section is a flat rounded box. Returns (places along, around, 3)."""
    line = np.asarray(line, float); d = unit(np.gradient(line, axis=0)); up = np.broadcast_to(np.asarray(up, float), line.shape); u = unit(up-d*(up*d).sum(1, keepdims=True)); s = np.cross(d, u); a = 2*np.pi*(np.arange(around)+.5)/around; f = lambda q: np.sign(q)*np.abs(q)**(2/power); w = np.broadcast_to(np.asarray(width, float), len(line)); h = np.broadcast_to(np.asarray(thick, float), len(line)); k = 1. if taper is None else np.asarray(taper)[:, None]
    return line[:, None]+s[:, None]*(f(np.cos(a))[None]*w[:, None]/2*k)[..., None]+u[:, None]*(f(np.sin(a))[None]*h[:, None]/2*k)[..., None]


def ring(middle, axis, radius, tube, around=14, sides=6):
    """A small ring: eyelet or part of a buckle."""
    axis = unit(np.asarray(axis, float)); a = unit(np.cross(axis, [0, 0, 1.]) if abs(axis[2]) < .9 else np.cross(axis, [1., 0, 0])); b = np.cross(axis, a); t = 2*np.pi*np.arange(around)/around; c = np.cos(t)[:, None]*a+np.sin(t)[:, None]*b; q = 2*np.pi*np.arange(sides)/sides; return np.asarray(middle)+(c[None]*(radius+tube*np.cos(q))[:, None, None]+axis*(tube*np.sin(q))[:, None, None])


def block(stand, outline, under, tip, front, curve, n=36, rows=12, lean=0., grow=.0):
    """The heel. outline: the sole seen from above (flat foot). under: (y) -> z of the sole above it. tip: (middle y, half width, half length, power) of the place on the floor, in the pose. front: y (flat foot) of its front side. curve: share 0 floor .. 1 sole -> share of the way from the tip shape to the sole shape. Returns net and lid in flat places."""
    c = outline[outline[:, 1] > front]; c = c[np.argsort(np.arctan2(c[:, 0]-c[:, 0].mean(), c[:, 1]-front))]; c = np.r_[c, np.stack([np.linspace(c[-1, 0], c[0, 0], 40)[1:-1], np.full(38, front)], 1)]; c = np.c_[even(c, n), np.zeros(n)]; c[:, 2] = under(c[:, 1])+.0008; a = stand.rear(stand.bent(c)); mid = np.array([a[:, 0].mean(), 0]); y, w, l, p = tip; t = np.arctan2(a[:, 0]-mid[0], a[:, 1]-(a[:, 1].max()+a[:, 1].min())/2); f = lambda q: np.sign(q)*np.abs(q)**(2/p); b = np.stack([mid[0]+w*f(np.sin(t)), y+l*f(np.cos(t)), np.zeros(n)], 1); R = []
    for s in np.linspace(0, 1, rows):
        k = curve(s); q = b*(1-k)+a*k; q[:, 2] = a[:, 2]*s; q[:, 1] += lean*np.sin(np.pi*s); R.append(q)
    P = np.array(R); return stand.back(P), stand.back(np.stack([b, np.broadcast_to(b.mean(0), b.shape)*.98+b*.02]))
