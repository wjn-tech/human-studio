"""Run, jump and turn, made by rules like the walk of stage R5: no recorded animation, nothing from outside. They show how the soft parts follow. NumPy only."""
import numpy as np

from rig.motion import FEET, HAND, RELAX, _curve

LENGTH = {'Walk': 32, 'Run': 21, 'Jump': 54, 'Turn': 60}            # pictures of one loop at 30 a second


def _bounce(t, stance=.33, step=.35):
    """Up and down of a running body from the forces: free fall between the steps, one push of the leg in each stance. Metres around the middle."""
    global _B
    if _B is None:
        n = 400; s = np.arange(n)/n; push = np.where(s < 2*stance, np.sin(np.pi*s/(2*stance)), 0.); a = 9.81*(push/push.mean()-1); f = np.fft.rfft(a); k = 2*np.pi*np.arange(len(f))/step; f[1:] /= -k[1:]**2; f[0] = 0; _B = np.fft.irfft(f, n)
    return float(np.interp((2*t) % 1, np.arange(401)/400, np.r_[_B, _B[0]]))


_B = None


def run(t):
    """One moment of an even run on the spot, t from 0 to 1 is one cycle. The left foot lands at 0."""
    w = 2*np.pi; feet = {}
    for q, m, o in (('L', 1, 0.), ('R', -1, .5)):
        u = (t+o) % 1; y = _curve(u, ((0., -.20), (.10, -.06), (.20, .11), (.32, .33), (.42, .47), (.54, .44), (.68, .10), (.80, -.24), (.91, -.31))); lift = _curve(u, ((0., 0.), (.10, 0.), (.20, 0.), (.30, .015), (.40, .15), (.54, .30), (.68, .22), (.80, .13), (.91, .055))); pitch = _curve(u, ((0., -6), (.07, 0), (.18, 6), (.28, 34), (.38, 66), (.54, 84), (.68, 52), (.80, 8), (.91, -12)))
        feet[q] = dict(at=(-m*.055*.7, y), turn=m*4, pitch=pitch, lift=max(lift, 0.), knee=m*2, toes=u < .33)
    a = np.cos(w*(t-.03)); b = np.sin(w*(t-.03)); up = -.052+_bounce(t); roll = 4*b; yaw = 9*a
    ang = {**HAND, 'Spine': (4, -.6*roll, .6*yaw), 'Chest': (3, -.5*roll, .9*yaw), 'UpperChest': (1, -.2*roll, .8*yaw), 'Neck': (-3, .1*roll, -.6*yaw), 'Head': (-4, .1*roll, -.7*yaw)}
    for q, m in (('L', 1), ('R', -1)):
        f = 30*m*a; ang[f'{q}.Shoulder'] = [(0, m*4, 0), (0, 0, m*.14*f)]; ang[f'{q}.UpperArm'] = [(8, 0, 0), (0, m*70, 0), (6+f, 0, 0), (0, 0, m*4)]; ang[f'{q}.LowerArm'] = (8, 0, -m*(86-.35*f)); ang[f'{q}.Hand'] = (0, m*6, 0)
    return dict(angles=ang, hips=(6, roll, -yaw), shift=(.012*np.sin(w*t-.15), 0., up), feet=feet)


def _knots(x, table):
    """Smooth curve through (moment, value) points that stands still at both ends."""
    X = np.array([a for a, _ in table], float); Y = np.array([b for _, b in table], float); x = np.clip(x, X[0], X[-1]); k = min(np.searchsorted(X, x, side='right')-1, len(X)-2); h = X[k+1]-X[k]; s = (x-X[k])/h; g = lambda i: 0. if i in (0, len(X)-1) or (Y[i]-Y[i-1])*(Y[i+1]-Y[i]) <= 0 else (Y[i+1]-Y[i-1])/(X[i+1]-X[i-1]); m0, m1 = g(k)*h, g(k+1)*h
    return (2*s**3-3*s**2+1)*Y[k]+(s**3-2*s**2+s)*m0+(-2*s**3+3*s**2)*Y[k+1]+(s**3-s**2)*m1


def jump(t, height=.17):
    """Stand, bend, jump, land, stand. t from 0 to 1 is 1.8 seconds."""
    T = LENGTH['Jump']/30; s = t*T; v = np.sqrt(2*9.81*height); fly = 2*v/9.81; t0 = .62; t1 = t0+fly; low = -.21
    up = _knots(s, ((0., 0.), (.40, low), (t0, .035))) if s < t0 else .035+v*(s-t0)-4.905*(s-t0)**2 if s < t1 else _knots(s, ((t1, .035), (t1+.17, -.15), (t1+.42, .012), (t1+.62, 0.), (T, 0.)))
    if t0-.10 < s < t0:                                             # the legs push: speed at take-off is the speed of the flight
        h = .10; q = (s-t0+h)/h; a = _knots(t0-h, ((0., 0.), (.40, low), (t0, .035))); up = a*(2*q**3-3*q**2+1)+.035*(-2*q**3+3*q**2)+(q**3-2*q**2+q)*h*.9+(q**3-q**2)*h*v
    if t1 <= s < t1+.17:
        h = .17; q = (s-t1)/h; up = .035*(2*q**3-3*q**2+1)-.15*(-2*q**3+3*q**2)-(q**3-2*q**2+q)*h*v*.75
    air = max(0., up-.035) if t0 <= s <= t1 else 0.; pitch = _knots(s, ((0., 0.), (t0-.12, 0.), (t0, 46), (t0+.5*fly, 40), (t1, 24), (t1+.07, 0.), (T, 0.))); feet = {q: dict(at=(0., 0.), turn=m*6, pitch=pitch, lift=air+(.0 if not air else 0.), toes=air == 0) for q, m in (('L', 1), ('R', -1))}
    lean = _knots(s, ((0., 0.), (.40, 26), (t0, -3), (t1, 4), (t1+.17, 20), (t1+.45, 0.), (T, 0.))); arm = _knots(s, ((0., 2), (.36, 48), (t0, -62), (t1, -34), (t1+.2, 16), (t1+.5, 2), (T, 2))); back = _knots(s, ((0., 0.), (.40, .085), (t0, 0.), (t1, 0.), (t1+.17, .06), (t1+.45, 0.), (T, 0.)))
    r = RELAX(); ang = {**r, **HAND, 'Spine': (.35*lean, 0, 0), 'Chest': (.25*lean, 0, 0), 'UpperChest': (.1*lean, 0, 0), 'Neck': (-.3*lean, 0, 0), 'Head': (-.4*lean, 0, 0)}
    for q, m in (('L', 1), ('R', -1)):
        ang[f'{q}.UpperArm'] = [(8, 0, 0), (0, m*(71-.12*max(-arm, 0)), 0), (arm, 0, 0)]; ang[f'{q}.LowerArm'] = (10, 0, -m*(13+.45*abs(arm-2)))
    return dict(angles=ang, hips=(.5*lean, 0, 0), shift=(0., back, up), feet=feet)


def turn(t):
    """Look to the left, to the right, back to the front, each with a stop. t from 0 to 1 is 2 seconds."""
    a = _knots(t, ((0., 0.), (.16, 34), (.40, 34), (.60, -34), (.82, -34), (.96, 0.), (1., 0.))); r = RELAX(66, 2, 22); ang = {**r, **HAND, 'Spine': (0, 0, .30*a), 'Chest': (0, 0, .36*a), 'UpperChest': (0, 0, .26*a), 'Neck': (0, 0, .15*a), 'Head': (0, 0, .25*a)}
    for q, m in (('L', 1), ('R', -1)):
        ang[f'{q}.UpperArm'] = [(8, 0, 0), (0, m*64, 0), (2-m*.35*a, 0, 0)]
    return dict(angles=ang, hips=(0, 0, .28*a), shift=(.010*a/34, 0., -.012), feet={'L': dict(at=(.03, 0.), turn=8, pitch=0, knee=8+.2*a), 'R': dict(at=(-.03, 0.), turn=-8, pitch=0, knee=-8+.2*a)})


def work(rig, rest, L):
    """How hard the muscles work, from the angles of the joints alone: {muscle: 0..1}. A rule of thumb, not a measurement."""
    J, E = rest; out = {}; up = lambda n: (lambda i: (E[i]-J[i])/np.linalg.norm(E[i]-J[i]))(rig.row[n]); ramp = lambda x, a, b: float(np.clip((x-a)/(b-a), 0, 1)); deg = lambda n: np.degrees(np.arccos(np.clip((L[rig.row[n]]@up(n))@up(n), -1, 1)))
    for s, q in (('Left', 'L'), ('Right', 'R')):
        e = deg(s+'LowerArm'); knee = deg(s+'LowerLeg'); h = L[rig.row[s+'UpperLeg']]@up(s+'UpperLeg'); hip = np.degrees(np.arctan2(-h[1], -h[2])); f = L[rig.row[s+'Foot']]@np.array([0, -1., 0]); toe = np.degrees(np.arctan2(-f[2], -f[1])); u = L[rig.row[s+'UpperArm']]@up(s+'UpperArm'); lift = np.degrees(np.arcsin(np.clip(u[2], -1, 1)))
        out['biceps_'+q] = ramp(e, 25, 110); out['triceps_'+q] = .5*(1-ramp(e, 0, 15))*ramp(lift, -40, 10); out['deltoid_'+q] = ramp(lift, -55, 20); out['calves_'+q] = ramp(toe, 6, 40); out['quads_'+q] = max(ramp(hip, 15, 45)*(1-ramp(knee, 20, 70)), .8*ramp(knee, 30, 80)*ramp(hip, 20, 60)*(1-ramp(knee, 95, 125))); out['hamstrings_'+q] = ramp(knee, 25, 80)*(1-ramp(hip, -5, 25)); out['glutes_'+q] = ramp(-hip, 4, 22)
    b = np.degrees(np.arctan2(-(L[rig.row['Spine']]@L[rig.row['Chest']])[1, 2], 1)); out['abs_L'] = out['abs_R'] = ramp(b, 8, 40); return out


MOVES = {'Run': run, 'Jump': jump, 'Turn': turn}
POSES = {                                                           # two more poses, in which gravity pulls another way
    'Leaning': dict(angles={**HAND, 'Spine': (12, 0, 0), 'Chest': (6, 0, 0), 'Neck': (-14, 0, 0), 'Head': (-20, 0, 0), **{f'{s}.UpperArm': [(8, 0, 0), (0, m*74, 0), (-54, 0, 0)] for s, m in (('L', 1), ('R', -1))}, 'L.LowerArm': (0, 0, -12), 'R.LowerArm': (0, 0, 12)}, hips=(38, 0, 0), shift=(0., .115, -.035), feet=FEET),
    'Lying': dict(angles={**HAND, **{f'{s}.UpperArm': (0, m*62, 0) for s, m in (('L', 1), ('R', -1))}, 'L.UpperLeg': (0, -5, 0), 'R.UpperLeg': (0, 5, 0), 'L.Foot': (24, 0, 0), 'R.Foot': (24, 0, 0), 'Head': (6, 0, 0)}, hips=(-90, 0, 0), floor=True)}
