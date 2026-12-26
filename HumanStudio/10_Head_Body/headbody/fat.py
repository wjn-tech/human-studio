"""Fullness of face and neck that goes with body fat. NumPy only.

One smooth displacement field in space, for the whole neck: the same function is evaluated on the head, on the neck piece and on the
body, so both sides of the seam move by exactly the same amount. The field is a radial basis interpolation (r^3 with a linear part) of
a few hundred handles: pads on cheeks, jaw, under the chin and round the neck, and points that must stay (eyes, nose, mouth, skull, shoulders).
Two stages, as on the body: soft = body fat 0 to 1, heavy = what is added from 1 to 2. Lean bodies use a part of soft with the other sign."""
import numpy as np

JAW_EDGE = -.35, -.45                                             # the approved 'softer jawline' shape of the face comes along, soft and heavy
LEAN = .5                                                          # body fat -1 takes away this share of the soft stage

# pads on the left side (x > 0), mirrored to the right: place in head space of face 1 (metres), direction or None = skin normal, soft and heavy in mm
PADS = (
    ('cheek, front', (.036, -.022, -.050), None, 3.2, 5.2), ('cheek, side', (.052, .004, -.048), None, 4.2, 6.4), ('cheekbone', (.056, .008, -.024), None, 1.2, 1.8),
    ('jowl', (.034, -.012, -.082), None, 3.8, 6.8), ('jaw, middle', (.045, .008, -.080), None, 3.8, 5.8), ('jaw, corner', (.053, .034, -.066), None, 3., 4.2), ('below the ear', (.058, .058, -.058), None, 4., 6.4),
    ('chin, side', (.017, -.026, -.098), None, 1.2, 3.), ('under the jaw', (.030, .012, -.104), (.45, -.15, -.88), 6., 10.), ('under the chin, side', (.014, .004, -.112), (.1, -.25, -.96), 6., 11.), ('neck behind the ear', (.050, .084, -.070), None, 3.2, 4.6), ('neck below the jaw', (.042, .042, -.096), None, 7., 12.))
MIDDLE = (('chin', (0., -.030, -.098), None, .5, 1.4), ('under the chin, front', (0., -.012, -.110), (0., -.15, -.99), 3., 6.4), ('under the chin', (0., .012, -.112), (0., -.3, -.95), 7., 14.), ('throat', (0., .034, -.110), (0., -.72, -.69), 7., 12.), ('nape', (0., .140, -.080), None, 2.2, 3.8))
STAY = ((0., -.040, -.040), (0., -.036, -.052), (.012, -.034, -.040), (.018, -.032, -.066), (.026, -.026, -.066), (0., -.036, -.066), (0., -.034, -.080), (0., -.030, -.088), (.030, -.026, .004), (.046, -.012, .002), (.030, -.026, -.014), (.046, -.012, -.012), (.014, -.030, -.004),
        (.018, -.034, .020), (.045, -.018, .024), (.062, .010, .014), (0., -.036, .040), (.040, -.020, .050), (.070, .040, .020), (.074, .080, .010), (.060, .130, 0.), (0., .165, .010), (0., .170, .050), (0., .06, .110), (.05, .06, .09), (.072, .09, .05), (0., 0., .09), (.04, .15, .06))
RING = ((0., 6.4, 10.5), (.15, 6., 10.5), (.3, 5.6, 10.), (.5, 4.8, 8.6), (.7, 4.2, 7.2), (.85, 3.4, 5.8), (1., 2.8, 5.))       # neck: 0 front .. 1 back, outward mm soft, heavy


def rbf(points, values):
    """Interpolates `values` at `points`; returns the function."""
    n = len(points); d = np.linalg.norm(points[:, None]-points[None], axis=2); P = np.c_[np.ones(n), points]; M = np.zeros((n+4, n+4)); M[:n, :n] = d**3; M[:n, n:] = P; M[n:, :n] = P.T
    c = np.linalg.solve(M, np.vstack([values, np.zeros((4, values.shape[1]))]))
    def f(x):
        out = np.empty((len(x), values.shape[1]))
        for i in range(0, len(x), 4000):
            q = x[i:i+4000]; r = np.linalg.norm(q[:, None]-points[None], axis=2); out[i:i+4000] = r**3@c[:n]+np.c_[np.ones(len(q)), q]@c[n:]
        return out
    return f


def _smooth_normal(v, normals, p, r=.014):
    d = np.linalg.norm(v-p, axis=1); w = np.exp(-.5*(d/r)**2); n = (w[:, None]*normals).sum(0); return n/np.linalg.norm(n)


def handles(head, normals, scale, loc, body, rim, levels=((1.488, 1.), (1.468, .82), (1.446, .42)), above=(.012, 1.)):
    """Places and movements of all handles in body space. head, normals: skin of the default head in its own space; body: default body."""
    X, S, H = [], [], []; world = lambda p: np.asarray(p, float)*scale+loc
    def snap(p):
        return head[np.argmin(np.linalg.norm(head-p, axis=1))]
    for _, p, d, a, b in PADS:
        for sx in (1, -1):
            m = np.array([sx, 1., 1.]); q = snap(np.array(p)*m); n = _smooth_normal(head, normals, q) if d is None else np.array(d)*m/np.linalg.norm(d); X.append(world(q)); S.append(n*a); H.append(n*b)
    for _, p, d, a, b in MIDDLE:
        q = snap(np.array(p)); n = _smooth_normal(head, normals, q) if d is None else np.array(d)/np.linalg.norm(d); n = n*(0., 1., 1.); X.append(world(q)*(0., 1., 1.)); S.append(n*a); H.append(n*b)
    for p in STAY:
        for sx in ((1, -1) if p[0] else (1,)):
            q = snap(np.array(p)*(sx, 1., 1.)); X.append(world(q)); S.append(np.zeros(3)); H.append(np.zeros(3))
    r = body[rim]; c = np.array([0., (r[:, 1].min()+r[:, 1].max())/2]); t = np.array([q[0] for q in RING]); amp = np.array([q[1:] for q in RING]); low = body[(body[:, 2] > 1.39) & (np.abs(body[:, 0]) < .10)]
    for z, k in levels:
        s = low[np.abs(low[:, 2]-z) < (.0006 if z > 1.487 else .006)]; cz = np.array([0., (s[:, 1].min()+s[:, 1].max())/2])
        for a in np.linspace(0, 2*np.pi, 20, endpoint=False):
            d = np.array([np.sin(a), -np.cos(a)]); e = s[:, :2]-cz; g = (e@d)/np.linalg.norm(e, axis=1); q = s[np.argmax(g)]
            if np.linalg.norm(q[:2]-cz) > .075:
                continue
            f = abs((a+np.pi) % (2*np.pi)-np.pi)/np.pi; m = [np.interp(f, t, amp[:, i])*k for i in (0, 1)]; o = np.array([d[0], d[1], 0.]); X.append(q); S.append(o*m[0]); H.append(o*m[1])
    for z, lim in ((1.395, .30), (1.36, .30), (1.31, .30)):                 # shoulders and chest stay
        s = body[(np.abs(body[:, 2]-z) < .004) & (np.abs(body[:, 0]) < lim)]
        for a in np.linspace(0, 2*np.pi, 18, endpoint=False):
            d = np.array([np.sin(a), -np.cos(a)]); e = s[:, :2]-[0., .03]; X.append(s[np.argmax((e@d)/np.maximum(np.linalg.norm(e, axis=1), 1e-9)+1e-3*np.linalg.norm(e, axis=1))]); S.append(np.zeros(3)); H.append(np.zeros(3))
    X, S, H = np.array(X), np.array(S)/1e3, np.array(H)/1e3; keep = [0]
    for i in range(1, len(X)):
        if np.linalg.norm(X[keep]-X[i], axis=1).min() > .003:
            keep.append(i)
    return X[keep], np.hstack([S[keep], H[keep]])


def fade(body):
    """1 on the neck, 0 on shoulders and chest: the field is already tiny there, this makes it exactly nothing."""
    q = lambda x: (lambda t: t*t*(3-2*t))(np.clip(x, 0, 1)); return q((body[:, 2]-1.385)/.02)*q((.13-np.hypot(body[:, 0], body[:, 1]-.03))/.04)


def eyes(head, centre=(.0316, .001, 0.), near=.018, far=.031):
    """0 at the lids, 1 from `far` on: the eyeballs stay, so the lids round them must stay too. Head space."""
    d = np.minimum(*(np.linalg.norm(head-np.array(centre)*(sx, 1., 1.), axis=1) for sx in (1, -1))); t = np.clip((d-near)/(far-near), 0, 1); return t*t*(3-2*t)


def split(U, neck, count, ids, rim_move):
    """Two parts of the movement U of the joined head: what belongs to the rim of the body (fixed in metres) and the rest (grows with the head)."""
    from .neck import periodic
    t = neck.t; R = np.zeros((count, 3)); R[ids[40:40+len(t)]] = (3*t**2-2*t**3)[:, None]*(periodic(neck.ur, neck.u, 'linear')@rim_move); R[ids[40+len(t):]] = rim_move; F = U-R; F[ids[40+len(t):]] = 0.; return F, R
