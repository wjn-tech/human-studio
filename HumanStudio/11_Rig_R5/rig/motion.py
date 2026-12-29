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


def shod(rig, rest):
    """What the shoes she wears do to her feet, None when barefoot. The back of the foot is raised by `pitch` degrees about the ball, the toes stay on the floor. rig.shoe: dict(pitch, toes, sole, tip) for the model figure.
    foot, toes: turns about the axes of the T-pose, lift: how much higher she stands, heel: place where the heel touches the floor, metres behind the ankle. Longer feet get a flatter foot in the same heel."""
    q = getattr(rig, 'shoe', None)
    if not q:
        return None
    J, E = rest; a, b = J[rig.row['LeftFoot']], J[rig.row['LeftToes']]; t = np.degrees(np.arcsin(np.clip(np.sin(np.radians(q['pitch']))*.1063/max(a[1]-b[1], .05), 0, .9))); A = turn((t, 0, 0)); d = A@(a-b); return dict(pitch=t, foot=A, toes=turn((-t-q['toes'], 0, 0)), lift=float(b[2]+q['sole']+d[2]-a[2]), ball=-d, heel=q['tip'])


def shoe_place(rig, rest, s, at, yaw, pitch, lift, q):
    """The same as foot_place in shoes. The floor lies `lift` below, because the hips are raised by that much afterwards. The sole bends at the ball, the part below the toes stays flat on the floor. In high heels the foot rolls less, and she sets it down flatter."""
    J, E = rest; a = J[rig.row[s+'Foot']]; k = min(q['pitch']/33, 1.); p = pitch*(1-.55*k) if pitch > 0 else pitch*(1-.75*k); m = 1. if s == 'Left' else -1.; c = a+q['ball']*(m, 1, 1) if p > 0 else np.array([a[0], a[1]+q['heel'], -q['lift']]); Y = turn((0, 0, yaw)); P = turn((p, 0, 0)); w = c+P@(a-c); w = a*(1, 1, 0)+Y@(w-a*(1, 1, 0))+(at[0], at[1], lift); return w, Y@P@q['foot'], p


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
            ang[s+'Toes'] = shoe['toes']@ang.get(s+'Toes', np.eye(3))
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
