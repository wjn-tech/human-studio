"""R4.2: static muscle shapes for the rest of the body. Same method as shapes.py; the approved R4.1 shapes are not touched.

Every muscle swells on its own belly along its own fibres. On the chest the muscle lies under the breast, so there the skin is
carried forward as one piece and the breast keeps its own form."""
import numpy as np
from geo import smooth, unit
from fields import SIDES, bump, dome
from repair import folds
from scipy.spatial import cKDTree
from shapes import settle, short_edges, trim

# mm at the fullest point at +1; 'ring' and 'atrophy' as in shapes.py
MUSCLE2 = {
 'muscle_chest': dict(parts={'pectoralis_major': 9.0}, ring=0., atrophy=.30),
 'muscle_trapezius': dict(parts={'trapezius_upper': 11.0, 'sternocleidomastoid': 2.4}, ring=0., atrophy=.28),
 'muscle_upper_back': dict(parts={'trapezius_lower': 5.4, 'infraspinatus_teres': 8.5}, ring=0., atrophy=.30),
 'muscle_lats': dict(parts={'latissimus': 11.0, 'serratus': 3.5}, ring=0., atrophy=.30),
 'muscle_lower_back': dict(parts={'erector_spinae': 6.8}, ring=0., atrophy=.30),
 'muscle_forearm': dict(parts={'brachioradialis': 6.0, 'forearm_extensors': 5.5, 'forearm_flexors': 6.5}, ring=1.2, atrophy=.30),
 'muscle_calf': dict(parts={'gastrocnemius_lateral': 8.5, 'gastrocnemius_medial': 10.0, 'soleus': 5.5}, ring=1.0, atrophy=.34),
 'muscle_shin': dict(parts={'tibialis_anterior': 4.5, 'peroneals': 4.0}, ring=0., atrophy=.30),
}
LABEL2 = dict(muscle_chest='Chest', muscle_trapezius='Neck to shoulder (trapezius)', muscle_upper_back='Upper back', muscle_lats='Side of back (lats)', muscle_lower_back='Lower back',
              muscle_forearm='Forearm', muscle_calf='Calf', muscle_shin='Shin')
COVER2 = dict(muscle_lower_back='fat_abdomen')           # fat on the other new areas follows in R4.3
# (peak along the fibres, peak across, power along, softness mm)
BELLY2 = dict(pectoralis_major=(.42, .36, .9, 17), trapezius_upper=(.50, .55, 1.0, 17), sternocleidomastoid=(.5, .5, 1.0, 8), trapezius_lower=(.48, .42, .9, 14), infraspinatus_teres=(.45, .5, 1.0, 11),
              latissimus=(.60, .62, .9, 15), serratus=(.5, .5, .9, 10), erector_spinae=(.34, .60, .8, 10), brachioradialis=(.36, .5, 1.3, 9), forearm_extensors=(.33, .5, 1.3, 9), forearm_flexors=(.31, .5, 1.3, 9),
              gastrocnemius_lateral=(.44, .52, 1.35, 12), gastrocnemius_medial=(.46, .50, 1.35, 12), soleus=(.30, .5, 1.0, 14), tibialis_anterior=(.34, .55, 1.2, 9), peroneals=(.40, .5, 1.0, 9))


MID = dict(muscle_chest=.042, muscle_trapezius=.034, muscle_upper_back=.036, muscle_lower_back=.030, muscle_lats=.030)   # metres from the midline to full strength: a broad furrow, not a slit


def bellies(q):
    b = q.b; out = {}
    for k, (pu, pv, pw, soft) in BELLY2.items():
        for _, s in SIDES:
            p = q.P[k, s]; t = np.clip(b.diffuse(p.full(bump(p.u, pu, pw)*dome(p.vv, pv, .16)*smooth((p.dist*1e3+8.)/8.)), soft), 0, None); out[k, s] = t/t.max()
    return out


def carry_direction(q):
    """Growth direction. Skin normals everywhere, but over the breast one common direction per side taken from the chest wall."""
    b = q.b; n = b.n_soft; out = {}
    for sg, s in SIDES:
        w = np.clip(b.diffuse((q.JW['breast_'+s] > .30).astype(float), 13.), 0, 1); w = smooth(w/.85)[:, None]
        mid = (1-smooth((np.abs(q.x)-.032)/.030))*(b.v[:, 1] < 0); w = np.maximum(w, mid[:, None])       # beside the breastbone straight forward: normals turn inward there within millimetres
        d = unit(np.stack([.20*sg*smooth((np.abs(q.x)-.010)/.055), np.full(len(q.x), -1.), np.full(len(q.x), .06)], 1)); out[s] = unit(n*(1-w)+d*w)
    return out


def calm_zones(b, fold=38., reach_mm=20.):
    """Around the old mesh faults the skin is a knot of tiny triangles. There the growth is fitted in space, so the knot moves
    as one piece and does not open up. Returns the vertices, their neighbours with weights, and a soft mask."""
    e, a = folds(b.v, b.t); L = np.linalg.norm(b.v[e[:, 0]]-b.v[e[:, 1]], axis=1); x, z = np.abs(b.v[:, 0]), b.v[:, 2]
    ok = (x < .60) & (z > .10) & (z < 1.47) & ~((x < .06) & (z > .82) & (z < .97)) & ~((x < .02) & (np.abs(z-1.10) < .03) & (b.v[:, 1] < 0)); s = np.unique(e[(a > fold) & ok[e].all(1)])
    d = cKDTree(b.v[s]).query(b.v)[0]*1e3; i = np.flatnonzero(d < reach_mm); nb = b.kd.query_ball_point(b.v[i], .024); out = []
    for k, q in zip(i, nb):                            # local straight-line fit in the skin plane: exact on any even slope, however uneven the points
        q = np.array(q); r = b.v[q]-b.v[k]; a = unit(np.cross(b.n_soft[k], [0, 0, 1.] if abs(b.n_soft[k][2]) < .8 else [1., 0, 0])); c = np.cross(b.n_soft[k], a); X = np.stack([np.ones(len(q)), r@a*1e2, r@c*1e2], 1)
        w = np.exp(-.5*(X[:, 1]**2+X[:, 2]**2)/.65**2)*smooth(b.n_soft[q]@b.n_soft[k])*b.m[q]; w /= w.sum(); out.append((q, np.linalg.solve((X*w[:, None]).T@X+1e-6*np.eye(3), (X*w[:, None]).T)[0]))
    return i, out, 1-smooth((d[i]-8.)/(reach_mm-8.))


def calm(D, zones):
    i, nb, m = zones; A = np.array([w@D[q] for q, w in nb]); E = D.copy(); E[i] = D[i]*(1-m[:, None])+A*m[:, None]; return E


def edge_points(b, height_mm=.75, ratio=9.):
    """Points that lie almost on the long edge of a very flat triangle: (point, edge start, edge end, position on the edge)."""
    t, v = b.t, b.v; p = v[t]; e = np.linalg.norm(np.roll(p, -1, 1)-p, axis=2)*1e3; j = e.argmax(1); L = e.max(1); h = 2*b.tri_area*1e6/L; k = np.flatnonzero((h < height_mm) & (L/np.maximum(h, 1e-6) > ratio) & (L < 30.))
    a, c, m = t[k, j[k]], t[k, (j[k]+1) % 3], t[k, (j[k]+2) % 3]; d = v[c]-v[a]; s = np.clip(((v[m]-v[a])*d).sum(1)/(d*d).sum(1), 0, 1)
    out = (s > .04) & (s < .96); o = np.argsort(-h[k][out]); return m[out][o], a[out][o], c[out][o], s[out][o]


def hold_on_edges(D, pts, rounds=40):
    """Those points follow their edge. Otherwise a growth of a tenth of a millimetre tips the flat triangle over."""
    m, a, c, s = pts; n = len(D); D = D.copy(); cnt = np.maximum(np.bincount(m, minlength=n), 1); hit = np.bincount(m, minlength=n) > 0
    for _ in range(rounds):
        t = D[a]*(1-s)[:, None]+D[c]*s[:, None]; S = np.stack([np.bincount(m, t[:, j], n) for j in range(3)], 1)/cnt[:, None]; D[hit] = S[hit]
    return D


def build(q):
    b = q.b; T = bellies(q); J = q.JW; x, z = np.abs(q.x), q.z; carry = carry_direction(q); out = {}
    span = lambda t, a, c, d, e: smooth((t-a)/(c-a))*(1-smooth((t-d)/(e-d)))
    ring = dict(muscle_forearm=span(x, .425, .470, .500, .610)*(z > 1.30), muscle_calf=span(z, .200, .330, .420, .510))
    for name, d in MUSCLE2.items():
        # palm, ankle and joint creases hold the skin; the breastbone line and the breast fold must not cut into the moving chest wall
        gate = (1-.92*np.clip(q.A, 0, 1)**1.1)**.5
        for sg, s in SIDES:
            h = sum(a*T[m, s] for m, a in d['parts'].items()); hold = gate
            if name == 'muscle_trapezius':
                hold = hold*(1-.75*smooth((z-1.430)/.045))
            if name == 'muscle_chest':
                br = np.clip(b.diffuse((J['breast_'+s] > .15).astype(float), 12.), 0, 1); hold = gate*(1-br)+br
            if d['ring']:
                cover = np.clip(sum(q.MW[m, s] for m in d['parts']), 0, 1); h = h+d['ring']*ring[name]*np.clip(b.diffuse(cover, 12.), 0, 1)
            h = b.diffuse(h*hold, 6. if name in ('muscle_chest', 'muscle_lats') else 4.); n = carry[s] if name == 'muscle_chest' else b.n_soft
            out[f'{name}_{s.lower()}'] = dict(pos=h[:, None]*n*1e-3, neg=-d['atrophy']*h[:, None]*n*1e-3)
    ties = short_edges(b); zones = calm_zones(b); pts = edge_points(b); pin = np.clip(b.diffuse(np.isin(np.arange(len(b.v)), b.rim).astype(float), 10.)*6, 0, 1)
    for k in out:                                      # strictly one-sided; neck seam, hands and feet stay still
        sx = q.x*(1 if k.endswith('_l') else -1); m = smooth(sx/MID.get(k[:-2], .010))*(1-smooth(pin))*(1-np.clip(sum(J[g+'_'+t] for g in ('hand', 'foot') for _, t in SIDES), 0, 1))
        for e in ('pos', 'neg'):
            D = hold_on_edges(calm(trim(settle(out[k][e]*m[:, None], ties)), zones), pts); D[b.rim] = 0; D[sx <= 0] = 0; out[k][e] = D
    return out
