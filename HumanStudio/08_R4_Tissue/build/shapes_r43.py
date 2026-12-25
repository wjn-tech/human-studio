"""R4.3: fat for the rest of the body, and a second stage that turns every fat control into a heavier figure.

Method: a thickness is given at some hundred places on the skin, in millimetres, and the smoothest surface through these values is
solved on the mesh. Then the body is inflated in small steps, with a direction that is smoothed over a wide area, so that breast,
navel and creases travel with the skin under them and do not close up.

Stage 1 (slider 0..1): four new controls. The approved R4.1 fat shapes are not touched.
Stage 2 (slider 1..2): one coherent heavy figure is sculpted on top of the full figure and then divided among the eight controls with
weights that sum to one. All sliders at 2 therefore give exactly that figure, without gaps or double layers at the borders.

All thicknesses are artistic values for a body at rest, standing, arms out. Hanging is already in the shape."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from geo import smooth, unit
from fields import SIDES
from shapes import settle, short_edges, trim
from shapes_r42 import calm, calm_zones, edge_points

A4 = (0, 90, 180, -90)                                                  # arm: up, front, down, back.   leg: front, outer, back, inner
A7 = (0, 35, 70, 105, 140, 165, 180)                                    # trunk, around its own axis: 0 front, 90 side, 180 back
ring = lambda k, at, *mm: [((k, at, a), m) for a, m in zip(A4, mm)]
belt = lambda z, *mm: [(('tr', z, a), m) for a, m in zip(A7, mm) if m is not None]
row = lambda k, x, *zm: [((k, x, z), m) for z, m in zm]
no = None

# ---- stage 1: skin moves this many mm at +1 --------------------------------------------------------------------------------
LIGHT = {
 'fat_back': row('bk', 0., (1.450, 0), (1.405, 2.2), (1.350, 3.2))+row('bk', .050, (1.440, .5), (1.405, 4.5), (1.350, 7.))+row('bk', .095, (1.385, 5.), (1.330, 8.5))+belt(1.300, 0, 0, 1.5, 7., 9.5, 7.5, 3.8)+belt(1.250, 0, 0, 3., 9.5, 11.5, 9., 4.2)
   + belt(1.205, 0, .3, 4., 10.5, 11.5, 9., 4.6)+belt(1.165, 0, .6, 5.5, 11.5, 11., 8., 4.4)+belt(1.130, 0, .3, 3.5, 7.5, 7.5, 5.5, 3.)+belt(1.090, 0, 0, 1.2, 3., 3.2, 2.5, 1.4)+belt(1.045, 0, 0, 0, 0, 0, 0, 0)+row('fr', .06, (1.38, 0))+ring('arm', .230, 0, 0, 0, 0)+[(('tp', .110, .030), 1.5)],
 'fat_chest': row('fr', 0., (1.405, .5), (1.360, 2.0), (1.310, 3.0), (1.262, 3.5))+row('fr', .045, (1.410, .5), (1.370, 3.5), (1.330, 7.), (1.290, 10.), (1.255, 9.))+row('fr', .085, (1.390, 2.5), (1.340, 7.), (1.290, 11.), (1.260, 10.))
   + row('fr', .118, (1.370, 4.5), (1.335, 7.5))+belt(1.300, no, no, 9., 4., .5, 0, 0)+belt(1.250, no, no, 6., 2., 0, 0, 0)+belt(1.210, .5, .8, 1.5, .8, 0, 0, 0)+belt(1.165, 0, 0, 0, 0, 0, 0, 0)+row('bk', .06, (1.38, 0))+ring('arm', .235, 0, 0, 0, 0),
 'fat_forearm': ring('arm', .400, 0, 0, 0, 0)+ring('arm', .426, 1.4, 1.6, 1.6, 1.2)+ring('arm', .460, 4.6, 5.0, 4.6, 3.8)+ring('arm', .500, 4.6, 5.0, 4.8, 4.0)+ring('arm', .550, 3.0, 3.2, 3.2, 2.6)+ring('arm', .600, 1.4, 1.5, 1.6, 1.2)+ring('arm', .630, 0, 0, 0, 0),
 'fat_lower_leg': ring('leg', .560, 0, 0, 0, .6)+ring('leg', .515, .2, .8, 2.2, 4.0)+ring('leg', .470, .6, 3.0, 5.0, 6.6)+ring('leg', .410, 1.4, 5.0, 7.0, 6.4)+ring('leg', .340, 1.4, 5.0, 7.2, 5.8)+ring('leg', .260, 1.6, 4.0, 5.4, 4.6)+ring('leg', .180, 1.6, 2.6, 2.8, 3.0)+ring('leg', .125, 1.2, 1.8, 1.6, 2.2)+ring('leg', .092, 0, 0, 0, 0),
}
# ---- stage 2: further mm between slider 1 and 2, on top of the full figure --------------------------------------------------
HEAVY = (row('fr', 0., (1.440, 1.), (1.405, 4.), (1.360, 8.), (1.310, 13.), (1.262, 23.), (.950, 31.), (.918, 17.))+row('fr', .045, (1.410, 4.), (1.370, 9.), (1.325, 18.), (1.290, 25.), (1.255, 28.), (.930, 20.))+row('fr', .085, (1.400, 5.), (1.340, 17.), (1.290, 26.), (1.255, 29.), (.960, 28.))+row('fr', .118, (1.370, 10.), (1.335, 17.), (.970, 28.))
   + belt(1.300, no, no, 23., 23., 20., 15., 11.)+belt(1.250, no, no, 30., 30., 26., 19., 13.)+belt(1.210, 38., 37., 36., 35., 30., 21., 14.)+belt(1.170, 48., 46., 45., 43., 35., 23., 15.)+belt(1.130, 54., 52., 48., 44., 36., 24., 16.)+belt(1.090, 57., 54., 47., 41., 34., 24., 16.)
   + belt(1.050, 56., 53., 45., 38., 32., 25., 16.)+belt(1.010, 50., 47., 40., 34., 31., 26., 16.)+[(('sd', 0., z), m) for z, m in ((.965, 31.), (.930, 30.), (.900, 30.), (.865, 28.))]
   + row('bk', 0., (1.460, 1.), (1.420, 5.), (1.360, 8.), (.970, 17.))+row('bk', .050, (1.440, 4.), (1.405, 10.), (1.350, 15.), (.955, 31.), (.905, 26.), (.872, 17.))+row('bk', .095, (1.385, 12.), (1.330, 18.), (.970, 32.), (.935, 31.), (.895, 26.))+[(('tp', .070, .022), 5.), (('tp', .120, .030), 7.)]
   + ring('leg', .830, 20., 22., 29., 18.)+ring('leg', .770, 20., 24., 25., 19.)+ring('leg', .720, 19., 31., 22., 19.)+ring('leg', .690, 18., 34., 21., 19.)+ring('leg', .655, 17., 32., 20., 19.)+ring('leg', .620, 14., 28., 17., 18.)+ring('leg', .590, 12., 22., 15., 17.)+ring('leg', .560, 9., 15., 12., 16.)+ring('leg', .535, 5., 10., 9., 14.)+ring('leg', .485, 4., 8., 9., 13.)
   + ring('leg', .420, 3.5, 9., 11., 9.)+ring('leg', .340, 3.5, 9., 11., 8.)+ring('leg', .260, 3.5, 7., 8.5, 7.)+ring('leg', .180, 3.5, 5., 5., 5.5)+ring('leg', .125, 2.5, 3.5, 3., 4.)+ring('leg', .090, 0, 0, 0, 0)
   + ring('arm', .200, 9., 9., 14., 11.)+ring('arm', .260, 9., 9., 19., 15.)+ring('arm', .330, 8., 8., 17., 13.)+ring('arm', .390, 5., 5., 10., 8.)+ring('arm', .426, 2.6, 2.6, 3.5, 3.)+ring('arm', .465, 7., 7., 6.5, 5.5)+ring('arm', .520, 6., 6., 6., 5.)+ring('arm', .580, 3., 3., 3., 2.6)+ring('arm', .628, 0, 0, 0, 0))
BLEND = {'fat_abdomen', 'fat_back', 'fat_chest'}                        # meet at the middle of the body and blend there; the others are strictly one-sided
CONTROLS = ('fat_abdomen', 'fat_gluteal', 'fat_upper_arm', 'fat_thigh', 'fat_back', 'fat_chest', 'fat_forearm', 'fat_lower_leg')


def place(b, spec, sg):
    """Control point on the skin. 'tr' z a: a ray from the middle of the trunk at height z. A front or back point beside a narrow waist slides inwards until it meets the body."""
    if spec[0] == 'tr':
        z, a = spec[1], np.radians(spec[2]); f, g = (b.point((k, 0., z), 1)[0][1] for k in ('fr', 'bk')); return b.ray(np.array([0., .5*(f+g), z]), np.array([sg*np.sin(a), -np.cos(a), 0.]), .4)[0]
    for _ in range(12):
        try:
            q = b.point(spec, sg); return q[0] if isinstance(q, tuple) else q
        except ValueError:
            spec = (spec[0], spec[1]*.93, *spec[2:])
    raise ValueError(f'{spec} misses the skin')


class Spread:
    """The smoothest function on the skin through given values."""
    def __init__(self, b, stiff=2.5e-11):
        self.b = b; Mi = sparse.diags(1/b.m); self.K = (b.L@Mi@b.L).tocsc()*stiff

    def __call__(self, marks, mirror=True, still=None, strong=1.):
        b = self.b; I, T = [], []
        for sg in ((1, -1) if mirror else (1,)):
            for spec, mm in marks:
                if sg < 0 and (spec[0] in ('fr', 'bk') and spec[1] == 0. or spec[0] == 'tr' and spec[2] in (0, 180)):
                    continue
                I.append(int(b.kd.query(place(b, spec, sg))[1])); T.append(mm)
        C = np.zeros(len(b.v)); t = np.zeros(len(b.v)); np.add.at(C, I, strong); np.add.at(t, I, strong*np.array(T, float))
        if still is not None:
            C += still*50.
        f = splu((self.K+sparse.diags(C+1e-9)).tocsc()).solve(t); return np.clip(f, 0, None)


def normals(b, v):
    fn = np.cross(v[b.t[:, 1]]-v[b.t[:, 0]], v[b.t[:, 2]]-v[b.t[:, 0]]); n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, b.t[:, k], fn)
    return unit(n)


def direction(q, v):
    """Outward direction. Wide smoothing on the trunk so that local forms are carried along, narrower on the limbs."""
    b = q.b; J = q.JW; limb = np.clip(sum(J[g+'_'+s] for g in ('upper_arm', 'forearm', 'hand', 'thigh', 'lower_leg', 'foot') for _, s in SIDES), 0, 1)[:, None]; n = normals(b, v)
    return unit(unit(b.diffuse(n, 42.))*(1-limb)+unit(b.diffuse(n, 17.))*limb)


def plain(q):
    """Where a thick layer of fat hides small old lines: trunk without breast, navel, spine and groin."""
    b = q.b; J = q.JW; z, y, x = q.z, b.v[:, 1], np.abs(q.x); trunk = np.clip(J['thorax']+J['abdomen']+J['pelvis'], 0, 1)*(1-np.clip(2.2*b.diffuse(J['breast_L']+J['breast_R'], 9.), 0, 1))
    navel = np.exp(-.5*((x/.024)**2+((z-1.099)/.024)**2))*(y < 0); spine = np.exp(-.5*(x/.016)**2)*(y > 0); return trunk*smooth((z-.990)/.040)*(1-smooth((z-1.300)/.050))*(1-navel)*(1-.75*spine)


def hollow(q, v, wide=30.):
    """mm by which the skin lies below its own wide average: notches between two layers of fat. Creases that belong to the body are left out."""
    b = q.b; return b.diffuse(np.clip(((b.diffuse(v, wide)-v)*normals(b, v)).sum(1)*1e3, 0, None)*plain(q), 4.)


def inflate(q, v0, h, sag, steps=8, ease=5.):
    b = q.b; D = np.zeros_like(v0)
    for _ in range(steps):
        D = D+(h/steps+.55*hollow(q, v0+D))[:, None]*direction(q, v0+D)*1e-3; D = b.diffuse(D, ease/np.sqrt(steps))
    m = plain(q)[:, None]
    for _ in range(4):                                                # the lines of the slim waist do not show through a thick layer
        v = v0+D; n = normals(b, v); f = ((b.diffuse(v, 15.)-v)*n).sum(1); D = D+.85*m*n*(f-b.diffuse(f, 30.))[:, None]          # only the fine part, so that no volume is lost
    D[:, 2] -= sag*1e-3; return D


ANKLE = [[-.139, .038, .113], [-.152, .018, .118], [-.107, .016, .115]]; SPINE = [[.016, .059, 1.267], [.024, .064, 1.283], [-.017, .063, 1.286], [-.013, .058, 1.264]]
reach = lambda b, c: np.min(np.linalg.norm(b.v[:, None]-np.array(c)[None], axis=2), axis=1)*1e3


def rigid_ankle(b, D):
    """The folds at the right ankle are an old fault of the master. The skin around them moves as one piece, so that they do not get worse."""
    d = reach(b, ANKLE); near = (b.v[:, 0] < -.08) & (b.v[:, 2] < .17)
    w = np.exp(-.5*(d/12.)**2)*near*b.m; m = (1-smooth((d-15.)/18.))*near; return D*(1-m[:, None])+m[:, None]*(w@D/w.sum())


def turn_with_skin(b, D, pts, rounds=40):
    """Needle-thin triangles: their middle point follows the long edge and its small distance to that edge turns with the skin around it."""
    m, a, c, s = pts; n = len(D); D = D.copy(); cnt = np.maximum(np.bincount(m, minlength=n), 1); hit = np.bincount(m, minlength=n) > 0
    n0 = unit(b.diffuse(b.n, 9.)); n1 = unit(b.diffuse(normals(b, b.v+D), 9.)); w = np.cross(n0, n1); o = b.v[m]-(b.v[a]*(1-s)[:, None]+b.v[c]*s[:, None]); r = np.cross(w[m], o)
    for _ in range(rounds):
        t = D[a]*(1-s)[:, None]+D[c]*s[:, None]+r; S = np.stack([np.bincount(m, t[:, j], n) for j in range(3)], 1)/cnt[:, None]; D[hit] = S[hit]
    return D


def stiff_knots(b, D, inner=12., outer=26.):
    """The two knots beside the spine only shift and turn, they never stretch. Best fit of a small rigid motion, so sums of controls stay exact."""
    out = D.copy(); back = b.n_soft[:, 1] > .2
    for c in ([.0205, .0610, 1.2730], [-.0205, .0620, 1.2750]):
        o = b.v-np.array(c); d = np.linalg.norm(o, axis=1)*1e3; m = ((1-smooth((d-inner)/(outer-inner)))*back)[:, None]; i = np.flatnonzero((d < inner+4) & back); w = np.sqrt(b.m[i]/b.m[i].sum()); Z = np.zeros(len(i)); x, y, z = o[i].T
        A = np.concatenate([np.stack([Z+1, Z, Z, Z, z, -y], 1), np.stack([Z, Z+1, Z, -z, Z, x], 1), np.stack([Z, Z, Z+1, y, -x, Z], 1)]); W = np.tile(w, 3); p = np.linalg.lstsq(A*W[:, None], D[i].T.ravel()*W, rcond=None)[0]
        out = out*(1-m)+m*(p[:3]+np.cross(p[3:], o))
    return out


def even_spine(b, D):
    """Beside the spine the master holds a knot of tiny triangles that shows the smallest unevenness. There the growth follows one single smooth function of the place."""
    d = reach(b, SPINE); back = b.n_soft[:, 1] > .2; m = (1-smooth((d-10.)/18.))*back; w = np.exp(-.5*(np.maximum(d-10., 0)/14.)**2)*b.m*back*(d < 60); i = np.flatnonzero(w > 0); x, z = b.v[:, 0]/.03, (b.v[:, 2]-1.275)/.03
    X = np.stack([np.ones(len(x)), z, z*z, x, x*z, x*x, x*x*z, x*x*z*z, x**4], 1); c = np.linalg.solve((X[i]*w[i, None]).T@X[i]+1e-9*w[i].sum()*np.eye(9), (X[i]*w[i, None]).T@D[i]); return D*(1-m[:, None])+m[:, None]*(X@c)


def partition(q):
    """Which control owns which part of the heavy figure. Sums to one at every vertex."""
    b = q.b; J = q.JW; z, y = q.z, b.v[:, 1]; back = smooth((y-.006)/.040); W = {}
    trunk = np.clip(J['thorax']+J['abdomen']+J['pelvis']+J['neck']+J['breast_L']+J['breast_R'], 0, 1); up = smooth((z-1.180)/.090)*(1-back)+smooth((z-1.050)/.140)*back
    side = {'fat_back': trunk*up*back, 'fat_chest': trunk*up*(1-back), 'fat_abdomen': trunk*(1-up)}
    for k, w in side.items():
        for _, s in SIDES:
            W[k, s] = w*q.half[s]
    for k, g in (('fat_gluteal', 'gluteal'), ('fat_thigh', 'thigh'), ('fat_upper_arm', 'upper_arm'), ('fat_forearm', 'forearm'), ('fat_lower_leg', 'lower_leg')):
        for _, s in SIDES:
            W[k, s] = J[f'{g}_{s}'].copy()
    hip = smooth((np.abs(q.x)-.105)/.040)*smooth((.985-z)/.050)*(z > .84)          # the outer hip belongs to buttocks and thigh, not to the belly
    for _, s in SIDES:
        m = W['fat_abdomen', s]*hip; W['fat_abdomen', s] = W['fat_abdomen', s]-m; W['fat_gluteal', s] = W['fat_gluteal', s]+.55*m; W['fat_thigh', s] = W['fat_thigh', s]+.45*m
        for g, k in (('foot', 'fat_lower_leg'), ('hand', 'fat_forearm')):
            W[k, s] = W[k, s]+J[f'{g}_{s}']
    for (k, s) in W:
        w = np.clip(b.diffuse(W[k, s], 12.), 0, None); W[k, s] = w if k in BLEND else w*(q.x*(1 if s == 'L' else -1) > 0)
    T = sum(W.values()); return {k: w/T for k, w in W.items()}


def build(q, full):
    """full(): the body with all fat controls at 1, as the runtime layer gives it. Returns {'fat_back_l': {...}, 'fat_back_heavy_l': {...}}."""
    b = q.b; J = q.JW; F = Spread(b); ties = short_edges(b); x = q.x; still = np.clip(sum(J[g+'_'+s] for g in ('hand', 'foot') for _, s in SIDES), 0, 1); still = np.where(still > .55, 1., 0.); still[b.rim] = 1.
    pin = np.clip(b.diffuse(np.isin(np.arange(len(b.v)), b.rim).astype(float), 10.)*6, 0, 1); quiet = (1-smooth(pin))*(1-smooth(still_soft(q)))
    hold = 1-.55*np.clip(q.A, 0, 1)**1.2; hold = np.maximum(hold, .92*np.clip(b.diffuse(J['breast_L']+J['breast_R'], 10.), 0, 1)); out = {}; n1 = direction(q, b.v)
    if not hasattr(q, 'old_faults'):
        q.old_faults = calm_zones(b), edge_points(b)
    zones, pts = q.old_faults; knot = ((1-smooth((reach(b, SPINE)-10.)/14.))*(b.n_soft[:, 1] > .2))[:, None]
    def finish(D, k, s):
        sx = x*(1 if s == 'L' else -1); own = np.ones(len(x)) if k in BLEND else smooth(sx/.012); raw = D*(own*quiet)[:, None]; D = trim(settle(raw, ties)); D = rigid_ankle(b, D) if 'leg' in k and s == 'R' else D; D = calm(D, zones); D = D*(1-knot)+raw*knot if k == 'fat_back' else D; D = turn_with_skin(b, D, pts); D[b.rim] = 0; D[sx < (-.024 if k in BLEND else 1e-12)] = 0
        return stiff_knots(b, D) if k == 'fat_back' else D
    for k, marks in LIGHT.items():
        h = b.diffuse(F(marks, still=still)*hold, 5.); br = np.clip(b.diffuse(J['breast_L']+J['breast_R'], 8.), 0, 1)
        d = h[:, None]*n1*1e-3
        if k == 'fat_back':
            d = even_spine(b, d)
        if k == 'fat_chest':
            d[:, 2] -= 3.2e-3*br*smooth(h/9.)                              # a heavier breast rests lower
        for _, s in SIDES:
            w = (q.half[s] if k in BLEND else (x*(1 if s == 'L' else -1) > 0).astype(float))[:, None]
            out[f'{k}_{s.lower()}'] = dict(pos=finish(d*w, k, s), neg=finish(-.34*d*w, k, s))
    fill = np.zeros_like(b.v); v1 = full(out)
    for _ in range(5):                                                # where belly and back fat meet, the full figure had a notch at the waist: the back fills it
        fill = b.diffuse(fill+.6*hollow(q, v1+fill)[:, None]*direction(q, v1+fill)*1e-3, 3.)
    fill = even_spine(b, fill)
    for _, s in SIDES:
        z_ = out[f'fat_back_{s.lower()}']; e = finish(fill*q.half[s][:, None], 'fat_back', s); z_['pos'] = z_['pos']+e; z_['neg'] = z_['neg']-.34*e
    v1 = full(out); h = b.diffuse(F(HEAVY, still=still)*(1-.32*np.clip(q.A, 0, 1)), 6.); br = np.clip(b.diffuse(J['breast_L']+J['breast_R'], 9.), 0, 1); front = smooth((-.005-b.v[:, 1])/.05)
    belly = np.exp(-.5*((q.z-1.035)/.060)**2)*front*np.clip(J['abdomen']+J['pelvis'], 0, 1); seat = np.clip(J['gluteal_L']+J['gluteal_R'], 0, 1); under = np.clip(J['upper_arm_L']+J['upper_arm_R'], 0, 1)*smooth((1.385-q.z)/.03)
    sag = b.diffuse(11.*belly+10.*br+2.*seat+4.*under, 9.); D = even_spine(b, inflate(q, v1, h, sag)); P = partition(q)
    for (k, s), w in P.items():
        out[f'{k}_heavy_{s.lower()}'] = dict(pos=finish(D*w[:, None], k, s))
    return out, dict(v1=v1, D=D, h=h)


def still_soft(q):
    J = q.JW; return np.clip(sum(J[g+'_'+s] for g in ('hand', 'foot') for _, s in SIDES), 0, 1)


def covers(q, shapes):
    """Muscles of R4.2 under the new fat: a wide, soft version of their form, kept inside the same vertices."""
    b = q.b; out = {}
    for k, z in shapes.items():
        i = z['i']; d = np.zeros((len(b.v), 3)); d[i] = z['pos']; inside = np.zeros(len(b.v)); inside[i] = 1; m = smooth((b.diffuse(inside, 9.)-.5)/.45)
        out[k] = stiff_knots(b, trim(b.diffuse(d, 24.)*m[:, None]))[i]
    return out
