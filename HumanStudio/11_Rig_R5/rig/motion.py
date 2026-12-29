"""Poses and a walk, made by rules for this skeleton: no recorded animation, nothing from outside. NumPy only.
A pose is a dictionary: bone angles in degrees about the world axes of the T-pose (x: + bends forward/down, y: + lowers the left arm, z: + turns to her left).
'L.' and 'R.' stand for Left and Right. Feet can be planted: 'feet' gives place, turn and pitch of each foot, the legs are solved for it."""
import numpy as np
from .core import turn, about

RELAX = lambda down=71, back=2, elbow=13: {f'{s}.{b}': v for s, m in (('L', 1), ('R', -1)) for b, v in (('Shoulder', (0, m*6, 0)), ('UpperArm', [(8, 0, 0), (0, m*down, 0), (back, 0, 0)]), ('LowerArm', (10, 0, -m*elbow)), ('Hand', (0, 0, 0)))}
HAND = {**{f'{s}.{f}{p}': (0, m*a, 0) for s, m in (('L', 1), ('R', -1)) for f, q in (('Index', (10, 14, 8)), ('Middle', (14, 18, 10)), ('Ring', (18, 20, 12)), ('Little', (20, 20, 12))) for p, a in zip(('Proximal', 'Intermediate', 'Distal'), q)}, 'L.ThumbMetacarpal': (10, 12, 16), 'R.ThumbMetacarpal': (10, -12, -16)}
FEET = {'L': dict(at=(.0, .0), turn=6, pitch=0), 'R': dict(at=(.0, .0), turn=-6, pitch=0)}
# hands: place of the wrist, seen from the hip joint of that side (outwards, back, up, metres), direction of the fingers, of the palm and of the elbow. x counts outwards
ON_HIP = dict(at=(.108, .042, .128), fingers=(-.25, -.86, -.40), palm=(-.95, .10, .15), elbow=(.80, .62, -.10))
POSES = {
    'T-pose': dict(), 'A-pose': dict(angles={'L.UpperArm': (0, 42, 0), 'R.UpperArm': (0, -42, 0)}),
    'Standing': dict(angles={**RELAX(), **HAND}, feet=FEET, hips=(0, 0, 0)),
    'Model': dict(angles={**RELAX(74), **HAND, 'Spine': (-1, -5, 4), 'Chest': (-2, -5, 5), 'UpperChest': (-3, -3, 4), 'Neck': (4, 3, -4), 'Head': (3, 5, -7), 'R.Shoulder': (0, 5, 4)}, hands={'R': ON_HIP},
                  hips=(0, 7, -9), shift=(.032, .0, -.006), feet={'L': dict(at=(-.020, .005), turn=8, pitch=0), 'R': dict(at=(-.030, -.120), turn=-22, pitch=6)}),
    'Contrapposto': dict(angles={**RELAX(68, 6, 22), **HAND, 'Spine': (0, 6, 0), 'Chest': (-2, 5, -3), 'UpperChest': (-2, 3, -3), 'Neck': (5, -4, 5), 'Head': (4, -5, 12)},
                         hips=(0, -6, 5), shift=(-.036, .0, -.004), feet={'L': dict(at=(.055, -.060), turn=24, pitch=0), 'R': dict(at=(.028, .010), turn=-6, pitch=0)}),
    'Hands on hips': dict(angles={**HAND, 'L.Shoulder': (0, -4, 4), 'R.Shoulder': (0, 4, -4), 'Head': (-2, 0, 0)}, hands={'L': ON_HIP, 'R': ON_HIP}, hips=(0, 0, 0), feet={'L': dict(at=(.05, 0), turn=12, pitch=0), 'R': dict(at=(-.05, 0), turn=-12, pitch=0)}),
    'Hands up': dict(angles={**HAND, 'L.Shoulder': (0, -20, 0), 'R.Shoulder': (0, 20, 0), 'L.UpperArm': (0, -56, -8), 'R.UpperArm': (0, 56, 8), 'L.LowerArm': (0, -10, -14), 'R.LowerArm': (0, 10, 14), 'Chest': (-4, 0, 0), 'UpperChest': (-4, 0, 0), 'Head': (-6, 0, 0)}, feet=FEET),
    'Sitting': dict(angles={**HAND, 'Spine': (4, 0, 0), 'L.UpperLeg': (-88, 3, 0), 'R.UpperLeg': (-88, -3, 0), 'L.LowerLeg': (86, 0, 0), 'R.LowerLeg': (86, 0, 0)},
                    hands={q: dict(at=(.012, -.270, .098), fingers=(-.12, -.95, -.18), palm=(-.05, .10, -1.), elbow=(.75, .55, -.4)) for q in 'LR'}, floor=True),
    'Crouching': dict(angles={**HAND, 'Spine': (10, 0, 0), 'Chest': (8, 0, 0), 'Neck': (-10, 0, 0), 'Head': (-14, 0, 0), **{f'{s}.UpperArm': [(0, m*62, 0), (-35, 0, 0)] for s, m in (('L', 1), ('R', -1))}, 'L.LowerArm': (0, 0, -50), 'R.LowerArm': (0, 0, 50)}, shift=(0, .10, -.40), hips=(16, 0, 0), feet={'L': dict(at=(.03, -.03), turn=14, pitch=0), 'R': dict(at=(-.03, -.03), turn=-14, pitch=0)}),
}


def compose(v):
    """One turn (x, y, z) or a list of turns made one after the other."""
    if isinstance(v, list):
        R = np.eye(3)
        for r in v:
            R = turn(r)@R
        return R
    return turn(v)


def arm(rig, rest, M, s, h):
    """Two-bone solution for a hand at a place. M: world matrices with the shoulder already set."""
    J, E = rest; r = rig.row; m = 1 if s == 'Left' else -1; a, b, c = (J[r[s+n]] for n in ('UpperArm', 'LowerArm', 'Hand')); f = lambda v: np.array(v, float)*(m, 1, 1); H = M[r['Hips']]; S = M[r[s+'Shoulder']]; p = S[:, :3]@a+S[:, 3]; g = H[:, :3]@(J[r[s+'UpperLeg']]+f(h['at']))+H[:, 3]
    l1, l2 = np.linalg.norm(b-a), np.linalg.norm(c-b); d = g-p; n = np.linalg.norm(d); d /= n; n = min(n, (l1+l2)*.999); k = (l1*l1+n*n-l2*l2)/(2*l1*n); side = f(h['elbow']); side -= (side@d)*d; side /= np.linalg.norm(side); q = p+d*l1*k+side*l1*np.sqrt(max(0., 1-k*k)); e = p+d*n; out = np.array([0., 1., 0.])
    hinge = np.cross(q-p, e-q); hinge /= np.linalg.norm(hinge); u0 = np.cross(b-a, np.array([0., -1., 0.])); U = align(b-a, q-p, u0, hinge); L = align(c-b, e-q, np.cross(c-b, np.array([0., -1., 0.])), hinge); F = align(E[r[s+'Hand']]-c, f(h['fingers']), np.array([0., 0., -1.]), f(h['palm']))
    return {s+'UpperArm': S[:, :3].T@U, s+'LowerArm': U.T@L, s+'Hand': L.T@F}


def expand(d):
    return {('Left' if k.startswith('L.') else 'Right')+k[2:] if k[:2] in ('L.', 'R.') else k: v for k, v in d.items()}


def align(a, b, u, w):
    """Rotation that takes direction a to b and keeps the side direction u as close as possible to w."""
    f = lambda p, q: (lambda x, z: np.stack([x, np.cross(z, x), z], 1))(p/np.linalg.norm(p), (lambda z: z/np.linalg.norm(z))(q-(q@p)/(p@p)*p)); return f(b, w)@f(a, u).T


def leg(rig, rest, H, s, ankle, F, knee):
    """Two-bone solution. H: world matrix of the hips, ankle: target place, F: target turn of the foot, knee: direction the knee points to."""
    J, E = rest; r = rig.row; h, k, a = (J[r[s+n]] for n in ('UpperLeg', 'LowerLeg', 'Foot')); l1, l2 = np.linalg.norm(k-h), np.linalg.norm(a-k); p = H[:, :3]@h+H[:, 3]; d = ankle-p; n = np.linalg.norm(d); m = np.clip(n, abs(l1-l2)+.01, (l1+l2)*.9995); d = d/n; c = (l1*l1+m*m-l2*l2)/(2*l1*m)
    side = knee-(knee@d)*d; side /= np.linalg.norm(side); q = p+d*l1*c+side*l1*np.sqrt(max(0., 1-c*c)); e = p+d*m; fwd = np.array([0., -1., 0.]); T = align(k-h, q-p, fwd, side); S = align(a-k, e-q, fwd, side); return {s+'UpperLeg': H[:, :3].T@T, s+'LowerLeg': T.T@S, s+'Foot': S.T@F}


BEND, MIDDLE = (.0388, .0958), .030                                # where the foot bends, metres behind the ball, and the height at which nothing gets longer


def arch(p, ball, size, angle):
    """The bend of the middle foot in a heel: the front half turns down by `angle` degrees against the back half, evenly between BEND. The back half stays. p: places on the flat foot, ball: joint of the ball, size: length of this foot
    against the model figure. High places near the ankle belong to the back half."""
    p = np.asarray(p, float); u = (p[..., 1]-ball[1])/size; w = u+1.2*np.maximum(p[..., 2]-.045, 0); g = np.linspace(-.12, BEND[1], 500); t = np.clip((g-BEND[0])/(BEND[1]-BEND[0]), 0, 1); a = np.radians(angle)*(1-t*t*(3-2*t)); h = g[1]-g[0]; cum = lambda f: np.r_[np.cumsum((.5*(f[1:]+f[:-1])*h)[::-1])[::-1], 0.]; cy, cz = -cum(np.cos(a)), -cum(np.sin(a)); f = lambda q: np.interp(w, g, q, right=0.); A = f(a); more = u-np.minimum(w, BEND[1]); y = BEND[1]+f(cy); y = np.where(w < BEND[1], y+more*np.cos(A), u); z0 = f(cz)+more*np.sin(A)*(w < BEND[1]); e = p[..., 2]-MIDDLE
    return np.stack([p[..., 0], ball[1]+size*y-e*np.sin(A), MIDDLE+size*z0+e*np.cos(A)], -1)


AXIS = (0., -.0090, -.0291)                                          # from the ankle joint of the skeleton to the real axis just below the tips of both ankle bones, metres on the model figure


def leg_share(p, axis, size=1.):
    """Which skin around the ankle goes along with the leg, 0..1. The ankle bones are the ends of tibia and fibula, so the skin over them belongs to the leg. The heel bone and everything below belongs to the foot. Behind the ankle
    the skin over the tendon goes over from one to the other on a long way, from the place where the tendon is fixed to the heel bone up to the calf."""
    p = np.asarray(p, float); t = (p[..., 1]-axis[1])/size; z = p[..., 2]-axis[2]+.069; k = [-.050, -.030, -.012, .010, .024, .036, .050]; lo, hi = np.interp(t, k, [.064, .060, .046, .040, .042, .046, .046]), np.interp(t, k, [.106, .102, .082, .078, .100, .138, .145]); q = np.clip((z-lo)/(hi-lo), 0, 1); return q*q*(3-2*q)


def tendon(p, axis, angle, size=1.):
    """How far the Achilles tendon holds the skin behind the ankle back when the heel goes up by `angle` degrees, metres. The tendon runs almost straight from the calf to the heel bone, so the skin over it cannot sink into the bend. The
    amount is what is missing between the turned outline and that line, compared with the foot at rest. Left and right of it the hollows stay."""
    p = np.asarray(p, float); m = np.abs(p[..., 0])-abs(axis[0])+.0012; z = p[..., 2]-axis[2]+.069; q = np.clip(((p[..., 1]-axis[1])/size-.018)/.012, 0, 1); return .0170*np.sin(np.radians(max(angle, 0.)))*np.exp(-(m/.0095)**2-((z-.087)/np.where(z < .087, .026, .022))**2)*q*q*(3-2*q)


def shod(rig, rest):
    """What the shoes she wears do to her feet, None when barefoot. rig.shoe: dict(pitch, arch, toes, sole, tip) for the model figure. The heel lies on a seat that rises by `pitch` degrees. The foot bends in the middle by `arch` degrees, so its
    front half is steeper than the seat, as in a real shoe. The heel bone turns about the real axis of the ankle, below the ankle bones. The toes stay on the floor.
    foot, toes: turns about the axes of the T-pose, axis: the place the foot turns about, step: shift that belongs to it, slide: how far the bend moves the joint of the ball, lift: how much higher she stands, heel: place where the heel touches the
    floor, metres behind the axis. Longer feet get a flatter seat in the same heel."""
    q = getattr(rig, 'shoe', None)
    if not q:
        return None
    J, E = rest; a, b = J[rig.row['LeftFoot']], J[rig.row['LeftToes']]; size = max((a[1]-b[1])/.1063, .5); bow = q.get('arch', 0.); H = arch(b, b, size, bow); seat = lambda t, a, b, size, H: (turn((t, 0, 0))@(np.array([a[0], a[1]+.0225*size, 0.])-H))[2]+b[2]; a0, b0 = np.array([.1022, .0225, .0981]), np.array([.1076, -.0838, .018]); goal = seat(q['pitch'], a0, b0, 1., arch(b0, b0, 1., bow)); t = q['pitch']
    for _ in range(6):
        t -= (seat(t, a, b, size, H)-goal)/max((seat(t+.5, a, b, size, H)-seat(t-.5, a, b, size, H)), 1e-5)
    A = turn((t, 0, 0)); c = np.array(AXIS)*(1, size, 1) if bow else np.zeros(3); P = a+c; d = A@(P-H); return dict(pitch=t, arch=bow, size=size, foot=A, toes=turn((-t-q['toes'], 0, 0)), axis=P, step=c-A@c, slide=H-b, lift=float(b[2]+q['sole']+d[2]-P[2]), ball=-d, heel=q['tip'])


def foot_shape(rig, rest, v):
    """The shape of ankle and foot in this heel, as a step in front of the skeleton: {side: (points, shifts)}. Where every point has to be is worked out from the anatomy: heel bone, leg, bend of the middle foot, toes, tendon. Then the shift is
    solved so that the mixture of the bones, with the shares they have, brings it exactly there."""
    q = shod(rig, rest); out = {}
    if q is None or not q['arch']:
        return out
    b, A, Rt = rest[0][rig.row['LeftToes']], q['foot'], q['toes']; H = b+q['slide']
    for s, m in (('Left', 1), ('Right', -1)):
        P = q['axis']*(m, 1, 1); w = {n: ((rig.bone == rig.row[s+n])*rig.weight).sum(1) for n in ('Foot', 'Toes')}; side = v[:, 0]*m > .02; i = np.flatnonzero((w['Foot'] > 1e-4) | (side & (v[:, 2] < P[2]+.12) & (w['Toes'] < 1e-4) & (v[:, 2] > .01))); p = v[i]; wa, wb = w['Foot'][i], w['Toes'][i]; wc = np.clip(1-wa-wb, 0, 1); k = leg_share(p, P, q['size'])*(wb < 1e-6); up = p.copy(); up[:, 1] += tendon(p, P, q['pitch'], q['size'])
        hind = arch(p, b, q['size'], q['arch']); leg_ = P+(up-P)@A; toe = H*(0, 1, 1)+(p-b*(0, 1, 1))@Rt.T; f = 1-wb; goal = f[:, None]*((1-k)[:, None]*hind+k[:, None]*leg_)+wb[:, None]*toe
        M = wa[:, None, None]*np.eye(3)+wb[:, None, None]*Rt+wc[:, None, None]*A.T; r = goal-wb[:, None]*(H*(0, 1, 1)-Rt@(b*(0, 1, 1)))-wc[:, None]*(P-A.T@P); d = np.linalg.solve(M, r[..., None])[..., 0]-p; n = np.linalg.norm(d, axis=1) > 1e-6; out[s] = i[n], d[n]
    return out


def shoe_place(rig, rest, s, at, yaw, pitch, lift, q):
    """The same as foot_place in shoes. The floor lies `lift` below, because the hips are raised by that much afterwards. The sole bends at the ball, the part below the toes stays flat on the floor. In high heels the foot rolls less, and she sets it down flatter."""
    J, E = rest; j = J[rig.row[s+'Foot']]; k = min((q['pitch']+q['arch'])/36, 1.); p = pitch*(1-.55*k) if pitch > 0 else pitch*(1-.75*k); m = 1. if s == 'Left' else -1.; a = q['axis']*(m, 1, 1); c = a+q['ball']*(m, 1, 1) if p > 0 else np.array([a[0], a[1]+q['heel'], -q['lift']]); Y = turn((0, 0, yaw)); P = turn((p, 0, 0)); w = c+P@(a-c); w = a*(1, 1, 0)+Y@(w-a*(1, 1, 0))+(at[0], at[1], lift); F = Y@P@q['foot']; return w-F@q['foot'].T@q['step']-F@(a-j), F, p


def foot_place(rig, rest, s, at, yaw, pitch, lift=0.):
    """Ankle place and turn of a foot on the floor. pitch > 0: heel up, turning about the ball. pitch < 0: toes up, turning about the heel."""
    J, E = rest; r = rig.row; a, b = J[r[s+'Foot']], J[r[s+'Toes']]; heel = np.array([a[0], a[1]+.035, 0.]); ball = np.array([b[0], b[1], 0.]); Y = turn((0, 0, yaw)); P = turn((pitch, 0, 0)); c = ball if pitch > 0 else heel; q = c+P@(a-c); q = a*(1, 1, 0)+Y@(q-a*(1, 1, 0))+(at[0], at[1], lift); return q, Y@P


def solve(rig, rest, pose, bare=False):
    """Pose dictionary -> (local turns {bone: matrix}, root shift). Shoes with a heel change the feet, not the height of the hips. bare: as if she wore none."""
    shoe = None if bare else shod(rig, rest); ang = {k: compose(v) for k, v in expand(pose.get('angles', {})).items()}; root = np.array(pose.get('shift', (0., 0., 0.)), float)
    if 'hips' in pose:
        ang['Hips'] = turn(pose['hips'])
    if 'feet' in pose:
        i = rig.row['Hips']; R = ang.get('Hips', np.eye(3)); H = np.c_[R, rest[0][i]-R@rest[0][i]+root]
        for q, f in pose['feet'].items():
            s = {'L': 'Left', 'R': 'Right'}[q]; roll = f['pitch']
            if shoe:
                p, F, roll = shoe_place(rig, rest, s, f['at'], f['turn'], f['pitch'], f.get('lift', 0.), shoe)
            else:
                p, F = foot_place(rig, rest, s, f['at'], f['turn'], f['pitch'], f.get('lift', 0.))
            knee = turn((0, 0, f.get('knee', f['turn'])))@np.array([0., -1., 0.]); ang.update(leg(rig, rest, H, s, p, F, knee))
            if f['pitch'] > 0 and f.get('toes', True):
                ang[s+'Toes'] = turn((-roll*float(f.get('toes', True)), 0, 0))          # a share: the toes stretch again while the foot leaves the floor
    if shoe:                                                         # also feet that do not stand on the floor have the shape of the shoe
        for s, k in (('Left', 'L'), ('Right', 'R')):
            if k not in pose.get('feet', {}):
                ang[s+'Foot'] = ang.get(s+'Foot', np.eye(3))@shoe['foot']
            t = shoe['toes']@ang.get(s+'Toes', np.eye(3)); ang[s+'Toes'] = np.c_[t, shoe['slide']] if shoe['arch'] else t
            if shoe['arch']:
                ang[s+'Foot'] = np.c_[ang[s+'Foot'], ang[s+'Foot']@shoe['foot'].T@shoe['step']]
    for q, h in pose.get('hands', {}).items():
        ang.update(arm(rig, rest, rig.pose(rest, ang, root), {'L': 'Left', 'R': 'Right'}[q], h))
    return ang, root


def posed(rig, rest, pose, v, flesh=None):
    """(world matrices, posed body)"""
    from .core import key_weights
    ang, root = solve(rig, rest, pose); M = rig.pose(rest, ang, root); q = rig.skin(flesh.add(v, key_weights(rig, rest, rig.local)) if flesh else v, M)
    if pose.get('floor'):
        dz = -q[:, 2].min(); M[:, 2, 3] += dz; q[:, 2] += dz
    return M, q


# ---- walk -------------------------------------------------------------------------------------------------------------------
def _curve(t, table):
    """Smooth periodic curve through (time 0..1, value) points."""
    x = np.array([a for a, _ in table]); y = np.array([b for _, b in table], float); X = np.r_[x-1, x, x+1]; Y = np.r_[y, y, y]; k = np.searchsorted(X, t % 1, side='right')-1; h = X[k+1]-X[k]; s = (t % 1-X[k])/h; g = lambda i: (Y[i+1]-Y[i-1])/(X[i+1]-X[i-1]); m0, m1 = g(k)*h, g(k+1)*h; return (2*s**3-3*s**2+1)*Y[k]+(s**3-2*s**2+s)*m0+(-2*s**3+3*s**2)*Y[k+1]+(s**3-s**2)*m1


def walk(t, stride=1.22, narrow=.55, sway=1.):
    """One moment of an even walk on the spot, t from 0 to 1 is one cycle (left heel strikes at 0). stride: length of two steps in metres. narrow: 0 = feet under the hips, 1 = on one line."""
    w = 2*np.pi; stance = .60; half = stride*stance/2; feet = {}
    for q, m, o in (('L', 1, 0.), ('R', -1, .5)):
        u = (t+o) % 1; pitch = _curve(u, ((0., -20), (.09, 0), (.18, 0), (.30, 4), (.42, 17), (.52, 38), (.60, 58), (.68, 52), (.78, 18), (.88, -10), (.95, -21)))
        if u < stance:
            y = -half+u*stride; lift = 0.
        else:
            z = (u-stance)/(1-stance); g = z*z*(3-2*z); slope = stride*(1-stance); y = half+(-2*half)*g+slope*(z*(1-z)**2-z*z*(1-z)); lift = .042*np.sin(np.pi*z)**1.5*(1-.25*z)
        feet[q] = dict(at=(-m*.055*narrow, y), turn=m*5, pitch=pitch, lift=lift, knee=m*3, toes=u < stance+.04)
        if u >= stance+.04:                                         # the toes stretch again in the air, bit by bit, so they do not dip into the floor
            z = np.clip((u-stance-.04)/.15, 0, 1); feet[q]['toes'] = 1-z*z*(3-2*z)
    a = np.cos(w*t); b = np.sin(w*t); roll = 5.*sway*np.sin(w*t+.25); yaw = 7*a; hips = (2.5, roll, -yaw); shift = (.026*sway*np.sin(w*t-.15), 0., -.030-.017*np.cos(2*w*t-.35))
    ang = {**HAND, 'Spine': (1.5, -.55*roll, .5*yaw), 'Chest': (0, -.45*roll, .75*yaw), 'UpperChest': (-1.5, -.2*roll, .65*yaw), 'Neck': (1, .1*roll, -.45*yaw), 'Head': (0, .1*roll, -.45*yaw)}
    for q, m in (('L', 1), ('R', -1)):
        f = 21*m*a; ang[f'{q}.Shoulder'] = [(0, m*6, 0), (0, 0, m*.12*f)]; ang[f'{q}.UpperArm'] = [(8, 0, 0), (0, m*73, 0), (2+f, 0, 0)]; ang[f'{q}.LowerArm'] = (10, 0, -m*(19-.55*f)); ang[f'{q}.Hand'] = (0, m*4, 0)          # f > 0: this arm is behind
    return dict(angles=ang, hips=hips, shift=shift, feet=feet)
