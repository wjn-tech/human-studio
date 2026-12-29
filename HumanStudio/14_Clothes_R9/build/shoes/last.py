"""The room inside a shoe. Everything is built round her flat left foot in the T-pose of the model figure, in metres: x outwards (little toe), y backwards (heel), z up, insole at z = 0.
A shoe has its own shape: a sole outline seen from above, a height seen from the side, rounded sections in between. It is joined smoothly with the foot itself, so it hugs heel and instep and always has room for the foot."""
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import distance_transform_edt as far, gaussian_filter, gaussian_filter1d, map_coordinates

KEEP = Path('/tmp/hs_foot.npz')
unit = lambda a: a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
smooth = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
OUTLINE = np.array([(.1045, .0705), (.1255, .0615), (.1342, .040), (.1352, .015), (.1370, -.010), (.1425, -.035), (.1472, -.060), (.1487, -.085), (.1462, -.110), (.1365, -.133), (.1190, -.149), (.0995, -.1530), (.0815, -.1470), (.0695, -.130), (.0655, -.105), (.0655, -.080), (.0705, -.055), (.0780, -.030), (.0805, -.010), (.0780, .015), (.0758, .040), (.0838, .0615)])          # a plain round shoe, from the heel over the outer side to the toes and back
LO, HI = np.array([.035, -.200, -.034]), np.array([.180, .105, .305])


def closed(p, n):
    """A closed smooth curve through these points, n places at even distances, starting at the first point."""
    q = np.r_[p, p[:1]]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1)**.7)]; f = CubicSpline(t, q, bc_type='periodic'); s = np.linspace(0, t[-1], 4000); c = f(s); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; return f(np.interp(np.linspace(0, l[-1], n+1)[:-1], l, s))


def even(c, n, marks=None, to=None, wrap=True, bend=0.):
    """n places at even distances on a fine curve. marks: places (0..1 of the numbers) that get the shares `to`. bend: metres, more places where the curve bends tighter than this."""
    q = np.r_[c, c[:1]] if wrap else c; d = np.diff(q, axis=0); e = np.linalg.norm(d, axis=1)
    if bend:
        t = unit(d); a = np.arccos(np.clip((t*np.roll(t, -1, 0)).sum(1), -1, 1)); k = gaussian_filter1d(a, 3e-3/np.median(e), mode='wrap')/np.median(e); e = e*np.clip(1+bend*k*.5, 1, 2.6)
    l = np.r_[0, np.cumsum(e)]; l /= l[-1]; g = np.linspace(0, 1, n+1)[:-1] if wrap else np.linspace(0, 1, n)
    if marks is not None:
        g = np.interp(g, np.r_[0, to, 1], np.r_[0, np.interp(marks, np.linspace(0, 1, len(l)), l), 1])
    return np.stack([np.interp(g, l, q[:, k]) for k in range(q.shape[1])], 1)


def offset(c, d):
    """A closed curve in the plane moved outwards by d (number or one for every place), kept smooth."""
    t = np.roll(c, -1, 0)-np.roll(c, 1, 0); n = unit(np.c_[t[:, 1], -t[:, 0]]); n *= np.sign(((c-c.mean(0))*n).sum(1).mean()); return c+n*np.broadcast_to(np.asarray(d, float), len(c))[:, None]


class Foot:
    def __init__(s, h=.001):
        z = np.load(KEEP); s.v, s.tri, s.h, s.lo = z['v'].astype(float), z['tri'], h, LO
        if 'field' not in z.files or abs(float(z['h'])-h) > 1e-9:
            s.field = s.make(z['nails'], h); np.savez(KEEP, **{k: z[k] for k in z.files if k not in ('field', 'h')}, field=s.field.astype(np.float32), h=h)
        else:
            s.field = z['field']
        s.n = s.field.shape; s.X, s.Y, s.Z = (LO[k]+h*np.arange(s.n[k]) for k in range(3))

    def make(s, nails, h, ball=.013):
        """Distance to the foot with the gaps between the toes filled."""
        import trimesh
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        n = np.ceil((HI-LO)/h).astype(int); X, Y = np.meshgrid(*(LO[k]+h*np.arange(n[k]) for k in (0, 1)), indexing='ij'); o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, -.04)]; m = trimesh.Trimesh(s.v, s.tri, process=False); at, ray, t = RayMeshIntersector(m).intersects_location(o, np.tile([0., 0, 1], (len(o), 1)), multiple_hits=True); up = m.face_normals[t][:, 2] > 0; step = np.zeros((len(o), n[2]+1), np.int32); k = np.clip(np.ceil((at[:, 2]-LO[2])/h).astype(int), 0, n[2]); np.add.at(step, (ray, k), np.where(up, -1, 1)); C = (np.cumsum(step, 1)[:, :n[2]] > 0).reshape(n); q = np.round((nails-LO)/h).astype(int); C[tuple(q.T)] = True
        low = C[:, :, :int(.075/h)]; D = far(~low) <= ball/h; low = far(D) > ball/h; low[:, Y[0] > -.05] = C[:, :, :int(.075/h)][:, Y[0] > -.05]; C[:, :, :int(.075/h)] |= low; return gaussian_filter((far(~C)-far(C)).astype(np.float32), 1.2)*h


def table(points, k=PchipInterpolator):
    p = np.array(sorted(points), float); f = k(p[:, 0], p[:, 1]); return lambda y: f(np.clip(y, p[0, 0], p[-1, 0]))


class Field:
    """A shape as distances on a grid."""
    def __init__(s, d, lo, h): s.d, s.lo, s.h = d, lo, h

    def value(s, p): return map_coordinates(s.d, ((p-s.lo)/s.h).T, order=1, mode='nearest')

    def __call__(s, p):
        g = np.stack([s.value(p+np.eye(3)[k]*1.5*s.h)-s.value(p-np.eye(3)[k]*1.5*s.h) for k in range(3)], 1)/(3*s.h); return s.value(p), g

    def onto(s, p, away=0., turns=6, flat=False):
        """Bring points onto the surface (or `away` from it). flat: only sideways."""
        p = np.array(p, float)
        for _ in range(turns):
            d, g = s(p)
            if flat:
                g = g*(1, 1, 0)
            p = p-g*((d-away)/np.maximum((g*g).sum(1), .05))[:, None]*.95
        return p

    def normal(s, p): return unit(s(p)[1])


class Last(Field):
    """Shape of a shoe from outside. outline: points from above. height: (y, z) of the ridge from the toes to the instep. crown: how round the sections are (2 = ellipse, 4 = nearly a box). room: distance from the foot, a number or (y, z) -> metres. lean: how far the ridge lies on the inner side, metres."""
    def __init__(s, foot, outline=OUTLINE, height=(), crown=2.5, room=.0025, lean=.006, join=.010, soft=1.8, low=.030, top=2.1, cap=None):
        s.foot = foot; h = foot.h; s.outline = closed(np.asarray(outline, float), 720); X, Y, Z = foot.X, foot.Y, foot.Z; c = s.outline; y0, y1 = c[:, 1].min(), c[:, 1].max(); s.tip, s.back = y0, y1; i, j = int(c[:, 1].argmin()), int(c[:, 1].argmax()); r = np.roll(c, -j, 0); i = (i-j) % len(c); out, inn = r[:i+1], np.r_[r[i:], r[:1]][::-1]; s.lat, s.med = (lambda y, a=a: np.interp(y, a[::-1, 1], a[::-1, 0]) for a in (out, inn))
        y = np.clip(Y, y0+1e-5, y1-1e-5); w = np.maximum((s.lat(y)-s.med(y))/2, 1e-4); m = (s.lat(y)+s.med(y))/2; f = table([(y0-.0005, .004), *height, (y1+.002, low)]); H = np.maximum(f(Y), .003); s.height = f
        x = X[:, None, None]; z = np.maximum(Z, 0)[None, None]; eta = z/H[None, :, None]; xi = np.abs(x-m[None, :, None]+lean*np.clip(eta, 0, 1.4)*smooth(-Y, -.03, .02)[None, :, None])/w[None, :, None]; p = crown(Y)[None, :, None] if callable(crown) else crown; out_ = np.maximum(np.maximum(y0-Y, Y-y1), 0)[None, :, None]
        F = (xi**p+eta**top).astype(np.float32); g = np.sqrt(sum(np.gradient(F, h, axis=k)**2 for k in range(3)))+1e-3; S = np.clip((F-1)/np.maximum(g, 4.), -.03, .06).astype(np.float32); S = np.maximum(S, out_-.03*(out_ == 0))
        R = room(Y[:, None], Z[None]) if callable(room) else np.full((len(Y), len(Z)), room); A = foot.field-R[None].astype(np.float32); k = np.clip(.5+.5*(A-S)/join, 0, 1); D = A*(1-k)+S*k-join*k*(1-k)
        s.d = gaussian_filter(D.astype(np.float32), soft); s.h, s.lo = h, foot.lo

    def side(s, y, z, outer=True):
        """Place on the wall at this length and height."""
        x = np.linspace(0, .06, 240)*(1 if outer else -1)+(.5*(s.lat(np.clip(y, s.tip, s.back))+s.med(np.clip(y, s.tip, s.back)))); q = np.c_[x, np.full(240, y), np.full(240, z)]; d = s.value(q); i = int(np.argmax(d > 0)); return q[i]

    def ridge(s, y, dx=0.):
        """Place on the back of the foot at this length, dx metres outwards from the middle."""
        x = .5*(s.lat(y)+s.med(y))-.006+dx; z = np.linspace(.01, .13, 480); q = np.c_[np.full(480, x), np.full(480, y), z]; d = s.value(q); i = int(np.argmax(d > 0)); return q[i]

    def front(s, z, dx=0., x=.1005):
        """Place on the front of the leg at this height."""
        y = np.linspace(.015, -.10, 400); q = np.c_[np.full(400, x+dx), y, np.full(400, z)]; return q[int(np.argmax(s.value(q) > 0))]

    def heel(s, z, x=.1045):
        y = np.linspace(.02, .10, 320); q = np.c_[np.full(320, x), y, np.full(320, z)]; return q[int(np.argmax(s.value(q) > 0))]


def skin(last, low, high, rows, turns=260, ease=None):
    """An even net on the shape between two closed curves with the same number of places. low, high: (n, 3). ease: shares 0..1 of the rows."""
    n = len(low); t = np.linspace(0, 1, rows) if ease is None else np.asarray(ease, float); P = low[None]*(1-t)[:, None, None]+high[None]*t[:, None, None]; mid = P[1:-1].reshape(-1, 3); P[1:-1] = last.onto(mid, turns=14).reshape(rows-2, n, 3); a = ((t[2:]-t[1:-1])/(t[2:]-t[:-2]))[:, None, None]
    for k in range(turns):
        q = .5*(np.roll(P, 1, 1)+np.roll(P, -1, 1))[1:-1]; r = P[:-2]*a+P[2:]*(1-a); P[1:-1] += .5*(.4*q+.6*r-P[1:-1])
        if k % 4 == 3 or k > turns-4:
            P[1:-1] = last.onto(P[1:-1].reshape(-1, 3), turns=2).reshape(rows-2, n, 3)
    return P


# ---- how a shoe is held --------------------------------------------------------------------------------------------------------------------------
HINGE, ANKLE = np.array([.1076, -.0838, .018]), np.array([.1022, .0225, .0981])          # joints of ball and ankle
TOE_SHARE = lambda y: np.interp(y, [-.105, -.100, -.095, -.090, -.085, -.080, -.075, -.070, -.065, -.060], [1, .98, .88, .73, .52, .31, .15, .04, .01, 0])          # the same shares as the skin has
LEG_SHARE = lambda z: np.interp(z, [.070, .08, .09, .10, .11, .12, .13, .14, .16, .17], [0, .07, .25, .47, .68, .85, .91, .94, .99, 1])
rx = lambda a: np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


class Stand:
    """The foot in this shoe. pitch: degrees the seat below the heel rises to the back, bow: degrees the foot bends in the middle, so its front half is steeper than the seat, toes: degrees the toes point up, sole: metres below the ball.
    Shoes are drawn on the flat foot. bent() gives the foot its bend with the heel still flat, rear() then raises it."""
    def __init__(s, pitch=0., sole=.01, toes=0., bow=0.):
        from rig.motion import AXIS, arch, leg_share, tendon
        s.pitch, s.sole, s.toes, s.bow = pitch, sole, toes, bow; s.bent = lambda p: arch(p, HINGE, 1., bow) if bow else np.asarray(p, float); s.A, s.B = rx(np.radians(pitch)), rx(np.radians(-toes)); s.H = HINGE+(0, 0, sole); s.H1 = s.bent(HINGE); s.slide = s.H1-HINGE; s.axis = ANKLE+np.array(AXIS)*(1 if bow else 0); s.K = s.H+s.A@(s.axis-s.H1); s.lift = float(s.K[2]-s.axis[2]); s.leg = (lambda p: leg_share(p, s.axis)*(p[..., 1] > -.06)) if bow else (lambda p: LEG_SHARE(p[..., 2])*(p[..., 1] > -.06)); s.up = lambda p: np.stack([p[..., 0], p[..., 1]+(tendon(p, s.axis, pitch) if bow else 0), p[..., 2]], -1)

    def rear(s, p): return s.H+(p-s.H1)@s.A.T
    def back(s, p): return s.H1+(p-s.H)@s.A

    def __call__(s, p, toe=None, leg=None, done=None):
        """Places on the flat foot -> places as she stands in the shoe. done: points that have the bend already."""
        p = np.asarray(p, float); b = TOE_SHARE(p[..., 1]) if toe is None else toe; c = s.leg(p) if leg is None else leg; q = s.bent(p)
        if done is not None:
            q = np.where(done[..., None], p, q); b, c = np.where(done, 0, b), np.where(done, 0, c)
        a = 1-b-c; return s.rear(q)*a[..., None]+(s.H+(p-HINGE)@s.B.T)*b[..., None]+(s.K+(s.up(p)-s.axis))*c[..., None]
