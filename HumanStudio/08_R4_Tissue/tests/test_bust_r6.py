"""Checks of the fuller bust (R6).   python tests/test_bust_r6.py [report.json]      about 3 minutes"""
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE)]; sys.dont_write_bytecode = True
from tissue.layer import load                                                               # noqa: E402
m = load(); base = m.base; R, NUM, t0 = {}, {}, time.time(); norm = lambda a: np.linalg.norm(a, axis=1); MF = {'model_figure': 1.}; T = m.tri


def ok(name, x, **num):
    R[name] = bool(x); NUM.update(num); print('ok  ' if x else 'FAIL', name, num or '', flush=True)


def turned(v, w):
    """Triangles that look inwards on v but not on w. The direction is judged against the skin around them."""
    def f(q):
        c = np.cross(q[T[:, 1]]-q[T[:, 0]], q[T[:, 2]]-q[T[:, 0]]); n = np.zeros_like(q)
        for k in range(3):
            for a in range(3):
                n[:, a] += np.bincount(T[:, k], c[:, a], len(q))
        n /= np.maximum(norm(n), 1e-15)[:, None]; return (c*n[T].mean(1)).sum(1)/np.maximum(norm(c), 1e-15), norm(c)/2
    (a, s), (b, _) = f(v), f(w); return (a < 0) & (b > 0), s


D = lambda t, s=None: np.asarray(m.deform(s or {}, {**MF, **t})[0], float).copy(); v0 = D({})
ok('all three controls at zero change nothing', np.array_equal(v0, D(dict(bust=0., bust_lift=0., bust_close=0.))) and np.array_equal(m.deform({}, {})[0], base))
d = D(dict(bust=1., bust_lift=-1., bust_close=1.))-v0; k = norm(d) > 1e-6; ok('only the chest moves', v0[k, 2].min() > 1.14 and v0[k, 2].max() < 1.44 and np.abs(v0[k, 0]).max() < .20 and v0[k, 1].max() < .07, vertices=int(k.sum()), lowest=round(float(v0[k, 2].min()), 3), highest=round(float(v0[k, 2].max()), 3))
kg = [m.composition({}, {**MF, 'bust': a})['fat_kg'] for a in (0., .25, .5, .75, 1.)]; ok('every step is fuller than the one before, and counts as fat', all(b-a > .25 for a, b in zip(kg, kg[1:])), fat_kg=[round(x-kg[0], 2) for x in kg])
tip = lambda v, s=1: v[(v0[:, 0]*s > .03) & (v0[:, 0]*s < .16) & (v0[:, 2] > 1.2) & (v0[:, 2] < 1.36)]; low = lambda t: float(tip(D(t))[:, 1].argmin()); at = lambda t: tip(D(t))[tip(D(t))[:, 1].argmin()]
up, mid, down = (float(np.mean([tip(D(dict(bust=.6, bust_lift=a)), s)[:, 2][np.argsort(tip(D(dict(bust=.6, bust_lift=a)), s)[:, 1])[:12]].mean() for s in (1, -1)])) for a in (1., 0., -1.)); ok('Lift raises and lowers the tip', up > mid+.008 and mid > down+.008, tip_up_and_down_mm=[round((up-mid)*1e3, 1), round((down-mid)*1e3, 1)])
gap = lambda t: float((lambda v: (lambda a: a[a[:, 0] > 0][:, 0].min()+-a[a[:, 0] < 0][:, 0].max())(v[(norm(v-v0) > .004) & (v[:, 1] < np.percentile(v[(np.abs(v0[:, 0]) < .004) & (np.abs(v0[:, 2]-1.27) < .02) & (v0[:, 1] < 0), 1], 50)-.025)]))(D(t))); a, b = gap(dict(bust=.6)), gap(dict(bust=.6, bust_close=1.)); ok('Closer together narrows the gap', b < a-.008, gap_mm=[round(a*1e3, 1), round(b*1e3, 1)])
def outline(v, x0, tri=np.asarray(m.tri)):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); a, b = v[e[:, 0]], v[e[:, 1]]; k = (a[:, 0]-x0)*(b[:, 0]-x0) < 0; a, b = a[k], b[k]; q = a+((x0-a[:, 0])/(b[:, 0]-a[:, 0]))[:, None]*(b-a); z = np.arange(1.24, 1.385, .005); return z, np.array([-q[np.abs(q[:, 2]-h) < .005][:, 1].min() for h in z])


bow = []
for t in (0., .25, .5):
    z, y = outline(D(dict(bust=t)), .080); a, b = int(np.argmin(abs(z-1.295))), int(np.argmin(abs(z-1.375))); bow.append(float((y[a:b+1]-np.interp(z[a:b+1], [z[a], z[b]], [y[a], y[b]])).max()*100))
ok('the slope above the tip is nearly as straight as the ribs, no ball', max(bow[1:]) < bow[0]+.9, bulge_cm=[round(x, 1) for x in bow])


def front(v, tri=np.asarray(m.tri)):
    """How round the front is: radius of the circle within 4.5 cm of the tip, seen from the side and from above, cm."""
    c = np.flatnonzero((v[:, 0] > .02) & (v[:, 0] < .15) & (v[:, 2] > 1.20) & (v[:, 2] < 1.38) & (v[:, 1] < -.05)); top = v[c[v[c, 1].argmin()]]; e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); a, b = v[e[:, 0]], v[e[:, 1]]; out = []
    for x, y in ((0, 2), (2, 0)):
        k = (a[:, x]-top[x])*(b[:, x]-top[x]) < 0; q = (a[k]+((top[x]-a[k, x])/(b[k, x]-a[k, x]))[:, None]*(b[k]-a[k]))[:, [1, y]]; q = q[norm(q-top[[1, y]]) < .045]; s = np.linalg.lstsq(np.c_[2*q, np.ones(len(q))], (q*q).sum(1), rcond=None)[0]; out.append(float(np.sqrt(s[2]+s[0]**2+s[1]**2)*100))
    return out


F = [front(D(dict(bust=t))) for t in (0., .25, .5, .75, 1.)]; ok('the front is round and not pointed, at every size', min(min(x) for x in F) > 4.2, radius_side_and_above_cm=[[round(y, 1) for y in x] for x in F])
g = np.random.default_rng(6); bad, worst, n = 0, 0., 150; ids = [k for k, p in m.params.items() if not p.get('parent') and any(x in k for x in ('rib', 'torso', 'shoulder', 'height', 'body', 'waist'))]
for i in range(n):
    t = dict(bust=float(g.uniform()), bust_lift=float(g.uniform(-1, 1)), bust_close=float(g.uniform()), breast_size=float(g.uniform(-1, 1)), body_fat=float(g.uniform(-.9, 1.5)), body_muscle=float(g.uniform(-.6, 1))); s = {str(k): float(g.uniform(-.8, .8)) for k in g.choice(ids, 3, replace=False)} if i % 2 else {}
    try:
        m.body.sliders(s)
    except ValueError:
        s = {}
    f, area = turned(D(t, s), D({**t, 'bust': 0., 'bust_lift': 0., 'bust_close': 0.}, s)); bad += int(f.sum()); worst = max(worst, float(area[f].sum()*1e6))
ok(f'skin stays whole on {n} random bodies', worst < 25., turned_triangles_in_all=bad, largest_area_mm2=round(worst, 1))
rep = dict(passed=sum(R.values()), total=len(R), seconds=round(time.time()-t0), note='Engineering checks only. Artistic approval is separate.', tests=R, numbers=NUM); print(rep['passed'], 'of', rep['total'], 'in', rep['seconds'], 's')
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(rep, indent=1)+'\n')
sys.exit(not all(R.values()))
