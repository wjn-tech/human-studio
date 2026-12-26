"""The model figure: one shape that leads the default body to the proportions of a fashion model and gives it a clean skin.

    python build/model_figure.py         needs NumPy and SciPy, about 10 seconds. Writes data/Tissue_Model_R4.npz and .json, one control, the spec

1. Section curves. At every height the outer, inner, front and back line of the default body are measured and led onto designed lines, the
   whole section goes along. The designed lines are the tables below, in cm at the default height. Feet and hands move as a whole.
2. Shoulders 18 mm broader on each side, the dent between neck and shoulder filled, arms with even sections.
3. Clean skin. Folded and needle-shaped triangles are relaxed, then points near sharp folds move to where the skin bends least.
4. Soft collar bones.
Widths and depths were compared with the MakeHuman base mesh and its slim young woman (CC0). No vertex, shape or file of it is used."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

T4 = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(T4)); H, DZ, SHOULDER = 1.715, .004, .018
F = (.04, .07, .10, .13, .16, .19, .22, .25, .28, .31, .34, .37, .40, .43, .46, .49)                    # heights as a share of the figure, floor to crotch
WIDTH = dict(zip(F, (5.3, 5.2, 5.4, 6.2, 7.5, 8.8, 9.3, 8.9, 8.6, 9.0, 9.8, 10.8, 12.0, 13.3, 14.6, 15.6)))
DEPTH = dict(zip(F, (9.8, 6.4, 6.2, 6.9, 8.0, 9.2, 10.0, 9.7, 9.5, 9.6, 10.2, 11.3, 12.6, 13.8, 14.6, 15.4)))
AXIS_X = {f: 9.0+(.49-f)/.42*1.2 for f in F}                                                              # a straight leg from hip to ankle
AXIS_Y = dict(zip(F, (1.0, 2.0, 2.4, 2.8, 3.05, 3.2, 3.1, 2.6, 1.8, 1.0, .4, -.1, -.5, -.8, -1.0, -.65)))
leg = lambda axis, size, k: [(f, axis[f]+k*size[f]/2) for f in F]
OUTER = leg(AXIS_X, WIDTH, 1)+[(.515, 16.55), (.54, 16.45), (.565, 15.75), (.59, 14.35), (.615, 12.55), (.64, 11.1), (.66, 10.6), (.69, 11.05), (.72, 12.0), (.75, 13.05), (.775, 14.4)]
INNER = leg(AXIS_X, WIDTH, -1)+[(.51, .6)]
FRONT = leg(AXIS_Y, DEPTH, -1)+[(.52, -7.85), (.55, -7.1), (.58, -8.3), (.61, -9.45), (.64, -9.85), (.67, -10.5), (.70, -11.35)]
BACK = leg(AXIS_Y, DEPTH, 1)+[(.52, 9.6), (.55, 10.1), (.58, 9.0), (.61, 6.8), (.64, 4.8), (.67, 4.1), (.70, 5.0), (.73, 6.1), (.76, 7.7)]
TOP = [(.06, 144.9), (.08, 144.15), (.10, 143.7), (.12, 143.4), (.14, 143.1), (.16, 142.65), (.18, 142.05), (.20, 141.6), (.23, 141.15)]   # shoulder line by |x|
ARM_HEIGHT = [(.20, 6.9), (.25, 6.5), (.31, 6.1), (.37, 5.6), (.43, 5.15), (.49, 5.2), (.55, 4.7), (.61, 4.0), (.655, 3.55), (.68, 3.4)]
ARM_WIDTH = [(.20, 6.5), (.25, 6.45), (.31, 6.25), (.37, 5.8), (.43, 5.35), (.49, 5.2), (.55, 4.85), (.61, 4.5), (.655, 4.4), (.68, 4.7)]
COLLAR = [(.0, 1.4165), (.02, 1.418), (.05, 1.4245), (.085, 1.4325), (.115, 1.4335), (.15, 1.4275)]
CONTROL = dict(tissue='switch', stage='M1', status='experimental', hard=[0., 1.], soft=[0., 1.], default=0., label='Model figure', role='leads the default body to the proportions and the clean skin of a fashion model', range_note='0 = default body, 1 = model figure. All other sliders work on top')


def smooth(x):
    x = np.clip(x, 0, 1); return x*x*x*(10+x*(-15+6*x))


def soft(x):
    x = np.clip(x, 0, 1); return x*x*(3-2*x)


def blur(y, step, s):
    n = int(4*s/step)+1; k = np.exp(-.5*(np.arange(-n, n+1)*step/s)**2); return np.convolve(np.pad(y, n, mode='edge'), k/k.sum(), 'valid')


def spline(f, table):
    """Natural cubic through the table, constant outside."""
    x, y = np.array(table, float).T; n = len(x); h = np.diff(x); A = np.eye(n); r = np.zeros(n)
    for i in range(1, n-1):
        A[i, i-1:i+2] = h[i-1], 2*(h[i-1]+h[i]), h[i]; r[i] = 6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])
    m = np.linalg.solve(A, r); k = np.clip(np.searchsorted(x, f)-1, 0, n-2); t = np.clip(f, x[0], x[-1]); a, b = (x[k+1]-t)/h[k], (t-x[k])/h[k]
    return a*y[k]+b*y[k+1]+((a**3-a)*m[k]+(b**3-b)*m[k+1])*h[k]**2/6


def cut(v, t, z):
    """Points where the skin crosses the plane z."""
    s = v[t][:, :, 2] > z; T = t[s.any(1) & ~s.all(1)]; d = v[T][:, :, 2]-z; P = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        k = (d[:, a] > 0) != (d[:, b] > 0); f = (d[k, a]/(d[k, a]-d[k, b]))[:, None]; P.append(v[T[k, a]]*(1-f)+v[T[k, b]]*f)
    return np.concatenate(P)


def normals(v, t):
    f = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); n = np.zeros_like(v); a = np.zeros(len(v))
    for k in range(3):
        np.add.at(n, t[:, k], f); np.add.at(a, t[:, k], np.linalg.norm(f, axis=1)/6)
    return n, a


# ---- 1 and 2: sections ------------------------------------------------------------------------------------------------------
def _section(v, t, z):
    P = cut(v, t, z); f = z/H; legs = f < .505; P = P[P[:, 0] > 0] if legs else P[np.abs(P[:, 0]) < (.30 if f < .70 else .145)]
    return P[:, 0].max(), P[:, 0].min() if legs else 0., P[:, 1].min(), P[:, 1].max()


def sections(v, t, keep=.3):
    z = np.arange(.012, .80*H, DZ); M = np.array([_section(v, t, x) for x in z]).T; f = z/H; S = np.array([blur(m, DZ, .006) for m in M]); D = S-np.array([blur(m, DZ, .035) for m in M]); G = []
    for m, d, table, hi in ((S[0], D[0], OUTER, .74), (S[1], D[1], INNER, None), (S[2], D[2], FRONT, .66), (S[3], D[3], BACK, .74)):
        g = spline(f, table)/100+keep*d*(1-smooth((f-.45)/.05))                                            # some of the natural relief of the legs stays
        if hi:
            q = smooth((f-hi)/(.79-hi) if hi > .7 else (f-hi)/.05); g = g*(1-q)+m*q
        if table is FRONT or table is BACK:                                                               # between thigh and belly only the slow part of the change, so that no new crease appears
            w = smooth((f-.46)/.04)*(1-smooth((f-.60)/.05)); g = m+(g-m)*(1-w)+blur(g-m, DZ, .035)*w
        G.append(g)
    f = v[:, 2]/H; q = v.copy(); at = lambda c: np.interp(v[:, 2], z, c); s, a = np.sign(v[:, 0]), np.abs(v[:, 0]); xo, xi, yf, yb = map(at, S); Xo, Xi, Yf, Yb = map(at, G); up = smooth((f-.485)/.02); xi, Xi = xi*(1-up), Xi*(1-up)
    x = np.where(a < xi, a*np.where(xi > 1e-4, Xi/np.maximum(xi, 1e-4), 1), Xi+(a-xi)*(Xo-Xi)/np.maximum(xo-xi, 1e-4)); y = Yf+(v[:, 1]-yf)*(Yb-Yf)/np.maximum(yb-yf, 1e-4)
    foot = 1-smooth((v[:, 2]-.055)/.075); dx, dy = (float(np.interp(.115, z, (G[i]+G[i+1]-S[i]-S[i+1])/2)) for i in (0, 2)); x = x*(1-foot)+(a+dx)*foot; y = y*(1-foot)+(v[:, 1]+dy)*foot
    arm = np.maximum(smooth((f-.755)/.04), smooth((a-.15)/.04)*(f > .74)); q[:, 0] = s*(x*(1-arm)+(a+SHOULDER*smooth((a-.045)/.10))*arm); q[:, 1] = y*(1-arm)+v[:, 1]*arm; return q


def arms(q, t):
    x = np.arange(.05, .70, .004); M = []
    for u in x:
        P = cut(q[:, [1, 2, 0]], t, u); P = P[P[:, 1] > (1.33 if u > .15 else 1.36)]; M.append((P[:, 1].min(), P[:, 1].max(), P[:, 0].min(), P[:, 0].max()))
    M = np.array(M).T; S = np.array([blur(m, .004, .006) for m in M]); w = smooth((x-.20)/.06)*(1-smooth((x-.605)/.045)); cz, cy = blur((S[0]+S[1])/2, .004, .05), blur((S[2]+S[3])/2, .004, .03); h, d = spline(x, ARM_HEIGHT)/100, spline(x, ARM_WIDTH)/100
    G = [a*w+b*(1-w) for a, b in zip((cz-h/2, cz+h/2, cy-d/2, cy+d/2), S)]; o = q.copy(); a = np.abs(q[:, 0]); on = (a > .18) & (a < .695) & (q[:, 2] > 1.28); at = lambda c: np.interp(a[on], x, c)
    for ax, lo, hi in ((2, 0, 1), (1, 2, 3)):
        l, u, L, U = at(S[lo]), at(S[hi]), at(G[lo]), at(G[hi]); o[on, ax] = L+(q[on, ax]-l)*(U-L)/(u-l)
    e = (spline(x, TOP)/100-blur(M[1], .004, .004))*smooth((x-.055)/.02)*(1-smooth((x-.18)/.04)); near = (a > .05) & (a < .23) & (q[:, 2] > 1.30); o[near, 2] += np.interp(a[near], x, e)*smooth(1-(np.interp(a[near], x, S[1])-q[near, 2])/.05); return o


# ---- 3: clean skin ----------------------------------------------------------------------------------------------------------
def edges(t):
    E = np.sort(np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1); o = np.r_[t[:, 2], t[:, 0], t[:, 1]]; f = np.tile(np.arange(len(t)), 3); k = np.lexsort(E.T[::-1]); E, o, f = E[k], o[k], f[k]; i = np.flatnonzero((E[1:] == E[:-1]).all(1)); return E[i], np.c_[o[i], o[i+1]], np.c_[f[i], f[i+1]]


def fold(v, t, f):
    n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20); return np.degrees(np.arccos(np.clip((n[f[:, 0]]*n[f[:, 1]]).sum(1), -1, 1)))


def fixed(v):
    """1 where nothing is cleaned: hands, toes, the crease between the legs, the rim of the neck, most of the navel."""
    c = np.linalg.norm((np.c_[np.abs(v[:, 0]), v[:, 1], v[:, 2]]-[.012, .03, .905])/[.045, .085, .065], axis=1); navel = .75*(1-soft((np.linalg.norm(v-[-.002, -.095, 1.089], axis=1)-.016)/.012))
    return np.maximum.reduce([navel, soft((np.abs(v[:, 0])-.62)/.02), 1-soft((v[:, 2]-.045)/.025), 1-soft((c-.8)/.3), soft((v[:, 2]-1.452)/.02)])


MORE = (((.0, .03, 1.135), (.16, .10, .045), .45), ((.125, .02, 1.42), (.05, .06, .03), .5), ((.135, -.005, 1.36), (.035, .04, .03), .6), ((.145, .05, 1.34), (.035, .03, .03), .6), ((.0, .045, 1.28), (.05, .05, .09), .5), ((.088, .045, .54), (.05, .03, .05), .35))   # waist crease, shoulder, armpit, spine, back of the knee


def _heat(v, t, E, O, P, lo, hi):
    g = soft((fold(v, t, P)-lo)/(hi-lo)); s = np.zeros(len(v))
    for c in (E[:, 0], E[:, 1], O[:, 0], O[:, 1]):
        np.maximum.at(s, c, g)
    return s


def relax(v, t, keep, parts, lo=22., hi=45., hold=.02):
    """Small patches round folded triangles: least change of the uniform Laplacian, in all directions."""
    E, O, P = parts; s = _heat(v, t, E, O, P, lo, hi)*(keep < .5); hot = np.flatnonzero(s > .05); d, i = cKDTree(v[hot]).query(v); W = s[hot][i]*(1-soft((d-.002)/.012))*(1-keep); n = len(v); a, b = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]
    L = sp.csr_matrix((1/np.maximum(np.bincount(a, minlength=n)[a], 1.), (a, b)), shape=(n, n))-sp.eye(n); free = np.flatnonzero(W > .02); Lf = L[:, free]; M = (Lf.T@Lf+sp.diags(hold*(1/W[free]**3-1)+1e-5)).tocsc(); R = -Lf.T@(L@v); q = v.copy()
    for k in range(3):
        q[free, k] += spsolve(M, R[:, k])
    return q


def fair(v, t, keep, parts, more=MORE, lo=11., hi=24., hold=1e8):
    """Points move along the normal to where the skin bends least (quadratic bending energy), freely only near folds and in the areas above."""
    E, O, P = parts; n, area = normals(v, t); s = _heat(v, t, E, O, P, lo, hi); hot = np.flatnonzero(s > .02); d, i = cKDTree(v[hot]).query(v); W = s[hot][i]*(1-soft((d-.004)/.012)); M = v.copy(); M[:, 0] = np.abs(M[:, 0])
    for c, r, a in more:
        W = np.maximum(W, a*(1-soft((np.linalg.norm((M-c)/r, axis=1)-.55)/.45)))
    W *= 1-keep; free = np.flatnonzero(W > .03); m = np.zeros((len(free), 3))
    for k, (p, q) in enumerate(zip(free, cKDTree(v).query_ball_point(v[free], .018))):
        m[k] = (np.exp(-.5*(np.linalg.norm(v[q]-v[p], axis=1)/.007)**2)[:, None]*n[q]).sum(0)
    m /= np.linalg.norm(m, axis=1, keepdims=True); is_free = np.zeros(len(v), bool); is_free[free] = True; use = is_free[E].any(1) | is_free[O].any(1); e, o = E[use], O[use]; x0, x1, x2, x3 = v[e[:, 0]], v[e[:, 1]], v[o[:, 0]], v[o[:, 1]]
    cross = lambda a, b: np.linalg.norm(np.cross(a, b), axis=1); cot = lambda a, b: np.clip((a*b).sum(1)/np.maximum(cross(a, b), 1e-12), -4, 4); c1, c2, c3, c4 = cot(x1-x0, x2-x0), cot(x1-x0, x3-x0), cot(x0-x1, x2-x1), cot(x0-x1, x3-x1); S = np.sqrt(6/np.maximum(cross(x1-x0, x2-x0)+cross(x1-x0, x3-x0), 2e-6)); k = len(e)
    K = sp.csr_matrix((np.concatenate([(c3+c4)*S, (c1+c2)*S, -(c1+c3)*S, -(c2+c4)*S]), (np.tile(np.arange(k), 4), np.concatenate([e[:, 0], e[:, 1], o[:, 0], o[:, 1]]))), shape=(k, len(v))); Kf = K[:, free]; G = sp.diags(hold*np.maximum(area[free], 2e-7)/W[free]**4).tocsr(); y = np.zeros(len(free))
    for a in range(3):
        Q = Kf@sp.diags(m[:, a]); G = G+Q.T@Q; y -= Q.T@(K@v[:, a])
    q = v.copy(); q[free] += np.clip(spsolve(G.tocsc(), y), -.006, .006)[:, None]*m; return q


# ---- 4 ----------------------------------------------------------------------------------------------------------------------
def collar(q, t):
    """Soft collar bones: a low ridge, the shallow hollow above it and the notch between them."""
    n = normals(q, t)[0]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20); x = np.abs(q[:, 0]); d = q[:, 2]-spline(x, COLLAR); front = smooth((-n[:, 1]-.05)/.35)*(q[:, 2] > 1.36); along = smooth((x-.012)/.03)*(1-smooth((x-.115)/.05)); g = lambda c, s: np.exp(-.5*((d-c)/s)**2)
    h = .0034*g(0., .0062)-.0030*g(.0165, .0085)-.0010*g(-.018, .010); notch = -.002*np.exp(-.5*((x/.010)**2+((q[:, 2]-1.424)/.010)**2)); return q+((h*along+notch)*front)[:, None]*n


def build(v, t, rim):
    q = arms(sections(v, t), t); keep = fixed(v); parts = edges(t); inside = (keep[parts[0]] < .5).all(1); count = lambda x: int((fold(x, t, parts[2])[inside] > 25).sum()); log = [count(v)]
    for a in ((22., 45.), (22., 45.), (16., 28.)):
        q = relax(q, t, keep, parts, *a)
    for _ in range(2):
        q = fair(q, t, keep, parts)
    q = fair(collar(q, t), t, keep, parts, (((.0, -.02, 1.430), (.075, .05, .028), .45),)); q[rim] = v[rim]; return q-v, dict(sharp_folds_default=log[0], sharp_folds_model=count(q))


def main():
    from tissue.layer import CORE, _sha
    with np.load(CORE/'canonical/body.npz', allow_pickle=False) as d:
        v = np.asarray(d['v'], '<f4'); points = hashlib.sha256(v.tobytes()).hexdigest()
    sys.path.insert(0, str(CORE)); from deformation.engine import load
    m = load(CORE); D, info = build(np.asarray(m.base, float), np.asarray(m.tri), np.asarray(m.body_rim)); i = np.flatnonzero(np.abs(D).max(1) > 1e-6); out = T4/'data'; np.savez_compressed(out/'Tissue_Model_R4.npz', **{'model_figure.i': i.astype(np.uint16), 'model_figure.d': D[i].astype(np.float32)})
    write = lambda p, d: Path(p).write_text(json.dumps(d, indent=1)+'\n', encoding='utf8')
    write(out/'Tissue_Model_R4.json', dict(schema='human-studio-tissue-model/1', status='experimental, M1', origin='computed from the project body and the curves in build/model_figure.py', shapes=['model_figure'], largest_move_mm=round(float(np.linalg.norm(D, axis=1).max()*1e3), 1), **info))
    p = out/'Tissue_Controls_R4.json'; q = json.loads(p.read_text(encoding='utf8')); q['controls'].pop('neck_repair', None); q['controls']['model_figure'] = CONTROL; q['schema'] = 'human-studio-tissue-r4/7'
    q['controls']['head_follow']['status'] = 'approved by the owner on 2026-12-26'; write(p, q); p = out/'Tissue_Spec_R4.json'; q = json.loads(p.read_text(encoding='utf8')); q.update(schema='human-studio-tissue-r4/7', stage='M1 model figure, static only'); q['body'].update(points_sha256=points, default_body='2026-12-26, dents in the upper neck removed')
    q['files'] = {x: _sha(out/x) for x in dict.fromkeys([*q['files'], 'Tissue_Model_R4.npz', 'Tissue_Model_R4.json'])}; bad = [x['file'] for x in q['approved'] if q['files'].get(x['file'], x['sha256']) != x['sha256']]
    if bad:
        raise SystemExit(f'Approved files changed: {bad}')
    write(p, q); print('model figure:', len(i), 'vertices,', info, 'largest move', round(float(np.linalg.norm(D, axis=1).max()*1e3), 1), 'mm')


if __name__ == '__main__':
    main()
