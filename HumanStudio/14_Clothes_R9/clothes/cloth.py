"""Cloth, leather and metal in motion. NumPy only, no recorded animation, nothing from outside.

The carrier points of an outfit are masses. What lies on the skin stays there, what hangs moves: many small steps for every picture ("small steps in physics simulation", extended position based dynamics, both published
methods, written here from scratch). Links along the garment keep its size, links to the second neighbours resist folding, contact links keep layers apart, a thread to the nearest fixed place stops slow stretching.
Hard parts are put back into their own shape after every step: they turn and swing but never bend. The skin and the floor push everything out, with friction."""
import numpy as np
from mathutils.kdtree import KDTree

from .fit import unit
from .materials import CLOTH

G = np.array([0., 0., -9.81])


class Solver:
    def __init__(s, outfit, near, index, limb, steps=10, wind=(0., 0., 0.), soft=1., stiff=1., heavy=1.):
        """outfit: fit.Outfit. index: all skin numbers that Skin delivers, near: which of these rows touch the clothes (rows), limb: 0 trunk and legs, 1, 2 arms."""
        o = s.o = outfit; z = o.z; back = {int(k): i for i, k in enumerate(index)}; s.index = np.vectorize(back.get)(o.on_skin.index); s.near = np.asarray(near, int); K = o.spec['kinds']; k = o.kind.astype(int); f = lambda a: np.array([getattr(CLOTH[q], a) for q in K])[k]; s.kinds = K
        s.mass, s.stretch, s.fold, s.air, s.grip, s.shape = f('mass'), f('stretch')*soft, np.clip(f('fold')*stiff, 0, 1), f('air')/heavy**.5, f('grip'), f('shape')*stiff; s.hold = o.hold.astype(float); s.free = np.flatnonzero(s.hold < .97); s.steps = steps; s.wind = np.array(wind, float); s.w = np.where(s.hold < .97, 1/np.maximum(s.mass, .1)**.5, 0.); s.w = np.minimum(s.w, 2.5); s.cut = z['cut'].astype(float); s.up = None
        e = z['links'].astype(int); s.e = e[:, :2]; s.what = e[:, 2]; s.start = z['start'].astype(int); s.L = z['length'].astype(float); st, fo = (np.minimum(q[s.e[:, 0]], q[s.e[:, 1]]) for q in (s.stretch, s.fold)); s.give = np.where(s.what == 0, st, 0.); s.pull = np.select([s.what == 0, s.what == 1], [1., .10+.5*fo], .9); s.press = np.select([s.what == 0, s.what == 1], [.75/(1+4*st), .02+.48*fo**1.5], .9); w = s.w; s.wa = w[s.e[:, 0]]/np.maximum(w[s.e].sum(1), 1e-9); s.wb = w[s.e[:, 1]]/np.maximum(w[s.e].sum(1), 1e-9)
        s.root, s.reach = z['root'].astype(int), z['reach'].astype(float); s.tied = np.flatnonzero((s.root >= 0) & (s.hold < .97) & (s.reach > .03)); s.lie = np.clip(z['high'].astype(float), .006, .013) if 'lie' not in z else z['lie'].astype(float); c = o.cluster.astype(int); s.hard = [np.flatnonzero(c == q) for q in range(c.max()+1) if (s.hold[c == q] < .97).any() and (c == q).sum() >= 3]; s.at = z['at'].astype(float); s.gather = [(s.at[q]-s.at[q].mean(0)) for q in s.hard]; s.x = None; s.size = np.ones(len(s.hold)); s.floor = 0.
        s.F0 = None; s.limb = np.asarray(limb)[s.near]; s.arm = z['limb'].astype(int); s.most = z['most'].astype(float)[s.free]

    # ---- where the clothes want to be --------------------------------------------------------------------------------------------------
    def goal(s, p):
        """Places of all carrier points for skin places p (rows of Skin), how upright each patch of skin is, its size."""
        f = s.o.on_skin; q = p[s.index]; c = np.einsum('nk,nka->na', f.share, q); a, b = np.einsum('nk,nka->na', f.a, q), np.einsum('nk,nka->na', f.b, q); n = np.cross(a, b); l = np.linalg.norm(n, axis=1); n /= np.maximum(l, 1e-12)[:, None]; x = unit(a); F = np.stack([x, np.cross(n, x), n], 1); size = np.sqrt(l)/f.size; k = 1+f.grow*(np.clip(size, .6, 1.8)-1); return c+np.einsum('nij,ni->nj', F, f.off*k[:, None]), F, size

    def fit(s, p):
        """The size of the clothes for this figure, from the skin in the pose in which they were made."""
        _, s.F0, l = s.goal(p); s.size = np.clip(l, .85, 1.35); s.size = np.where(s.hold < .5, 1+(s.size-1)*.7, s.size); s.len = s.L*(s.size[s.e[:, 0]]+s.size[s.e[:, 1]])/2; s.far = s.reach*s.size*1.015+.002; s.groups = [(a, b, s.e[a:b, 0], s.e[a:b, 1], s.len[a:b], s.wa[a:b, None], s.wb[a:b, None], 1+s.give[a:b], s.press[a:b]) for a, b in zip(s.start[:-1], s.start[1:])]; q = slice(s.start[-1], None); i, j = s.e[q, 0], s.e[q, 1]; m = np.bincount(i, minlength=len(s.hold))+np.bincount(j, minlength=len(s.hold)); s.loose = i, j, s.len[q], s.what[q] == 2, s.pull[q], s.press[q], s.wa[q, None], s.wb[q, None], 2.2/np.maximum(m, 2.2)
        s.body = [g*np.clip(l[q].mean(), .85, 1.35) for g, q in zip(s.gather, s.hard)]; s.x = None; return s

    def begin(s, p, n):
        s.x, _, _ = s.goal(p); s.v = np.zeros_like(s.x); s.T = s.x.copy(); s.p, s.n = p[s.near], n[s.near]; return s

    # ---- one picture ---------------------------------------------------------------------------------------------------------------------
    def step(s, p, n, dt=1/30, extra=(), lead=None):
        """p, n: skin now. extra: other clothes below this one as (places, directions). lead: (places before, places now, share before, share now), the cloth is led there more and more, so that a loop closes."""
        T1, F, _ = s.goal(p)
        if s.x is None:
            s.begin(p, n)
        if not len(s.free):                                         # everything lies on her: nothing to work out
            s.F, s.T, s.p, s.n, s.x, s.v = F, T1, p[s.near], n[s.near], T1.copy(), np.zeros_like(T1); return s.x
        fr = s.free; P1, N1 = p[s.near], n[s.near]; P0 = s.p; N = N1; below = [(P0, P1, N1)]+[(a, b, c) for a, b, c in extra]; A, B, C = (np.concatenate([q[k] for q in below]) for k in range(3)); mid = (A+B)/2; L_ = np.r_[s.limb, np.zeros(len(mid)-len(s.limb), int)]; trunk = (s.limb == 0) & (P1[:, 2] > np.quantile(P1[:, 2], .4)); mean = P1[trunk].mean(0); t = KDTree(len(mid)); [t.insert(q, i) for i, q in enumerate(mid)]; t.balance(); T0 = s.T; steps = int(np.clip(np.quantile(np.linalg.norm(T1-T0, axis=1), .9)/.004, s.steps, 2*s.steps)); h = dt/steps          # quick movements get smaller steps
        s.F = F; turn = np.einsum('nij,nik->njk', s.F0, F); up = np.clip(turn[:, 2, 2], 0, 1)**2; keep = (s.cut*up)[fr]; hang = np.where(s.hold < .97, s.shape*(.35+.65*up)+4500*s.hold**3, 0.)[fr]; ah = hang*h*h/(1+hang*h*h); air = np.exp(-s.air*h)[fr, None]; W = s.wind*(1-air); a = b = None
        for k in range(steps):
            u = (k+1)/steps; T = T0+(T1-T0)*u; x0 = s.x; x = T.copy(); off = x0[fr]-T[fr]; v = s.v[fr]*air+W+G*(h*(1-keep*np.exp(-(off*off).sum(1)/.014)))[:, None];          # near its cut the garment carries itself, away from it its weight pulls
            sp = np.linalg.norm(v, axis=1, keepdims=True); v *= np.minimum(1, 7/np.maximum(sp, 1e-9)); x[fr] = x0[fr]+v*h
            if k % 4 == 0:                                          # who touches what
                ask = np.arange(len(fr)) if k == 0 else m; near = [t.find_n(q, 3) for q in x[fr[ask]]]; i = np.array([[r[1] for r in q] for q in near]); d = np.array([[r[2] for r in q] for q in near]); w = 1/(d+2e-3)**2; w /= w.sum(1, keepdims=True); q = d[:, 0] < (.11 if k == 0 else .09); m = ask[q]; i, w = i[q], w[q]; fm = fr[m]; nn = unit(np.einsum('nk,nka->na', w, C[i])); q0, q1 = np.einsum('nk,nka->na', w, A[i]), np.einsum('nk,nka->na', w, B[i]); lie = s.lie[fm]; grip = s.grip[fm]; far = L_[i[:, 0]]; arm = (far > 0) & (s.arm[fm] != far)          # an arm presses the skirt towards the body, it does not go through
                if arm.any():
                    c = x[fm[arm]]-mean; c[:, 2] = 0; nn_ = nn.copy(); nn_[arm] = -unit(c); lie = np.where(arm, -.004, lie)
                else:
                    nn_ = nn
            off = x[fr]-T[fr]; off -= off*ah[:, None]; off *= np.minimum(1, s.most/np.maximum(np.sqrt((off*off).sum(1)), 1e-9))[:, None]; x[fr] = T[fr]+off; s.weak(x); s.links(x); s.links(x)
            j = s.tied; q = x[j]-x[s.root[j]]; l = np.linalg.norm(q, axis=1); x[j] -= q*np.maximum(1-s.far[j]/np.maximum(l, 1e-9), 0)[:, None]
            if lead is not None:
                x += (lead[0]+(lead[1]-lead[0])*u-x)*(lead[2]+(lead[3]-lead[2])*u)**3
            s.harden(x)
            q = q0+(q1-q0)*u; e = ((x[fm]-q)*nn).sum(1); c = np.where(e > -.07, np.maximum(lie-e, 0), 0.); c = np.where(arm, c*np.clip((.15-np.linalg.norm(x[fm]-T[fm], axis=1))/.06, 0, 1), c); x[fm] += c[:, None]*nn_;          # a hand pushes the cloth aside, it does not take it along
            on = np.flatnonzero(c > 0)
            if len(on):
                o = fm[on]; r = x[o]-x0[o]-(q1-q0)[on]/steps; r -= (r*nn[on]).sum(1, keepdims=True)*nn[on]; x[o] -= r*np.where(arm, .1, grip)[on, None]
            low = fr[x[fr, 2] < s.floor+.004]
            if len(low):
                x[low, 2] = s.floor+.004; x[low, :2] -= (x[low, :2]-x0[low, :2])*.6
            s.harden(x)                                              # whatever pushed it, a hard part stays as it is
            s.v = (x-x0)/h; s.x = x
        s.T, s.p, s.n = T1, P1, N1; return s.x

    def links(s, x):
        """Strong links: neighbours and seams, group after group. Up to the stretch of this cloth they give way softly, beyond it not at all."""
        for a, b, i, j, L, wa, wb, most, down in s.groups:
            d = x[j]-x[i]; l = np.sqrt(np.einsum('ij,ij->i', d, d))+1e-12; r = L/l; k = np.where(r < 1, np.maximum(.08*(1-r), 1-most*r), (1-r)*down); d *= k[:, None]; x[i] += d*wa; x[j] -= d*wb

    def weak(s, x):
        """Links against folding and between layers, all at once, every point takes the middle of what its links want."""
        i, j, L, two, up, down, wa, wb, n = s.loose; d = x[j]-x[i]; l = np.sqrt(np.einsum('ij,ij->i', d, d))+1e-12; c = l-L; k = np.where(two, np.where(l < .75*L, down, 0.), np.where(c > 0, up, down)); d *= (c*k/l)[:, None]; a, b = d*wa, d*wb; m = len(x)
        for q in range(3):
            x[:, q] += (np.bincount(i, a[:, q], m)-np.bincount(j, b[:, q], m))*n

    def harden(s, x):
        for q, r in zip(s.hard, s.body):
            x[q] = s.rigid(x[q], r, 1.)

    def outwards(s):
        """Direction away from the body at every carrier, now."""
        return np.einsum('nij,ni->nj', s.F, np.einsum('nij,nj->ni', s.F0, s.o.z['facing'].astype(float)))

    @staticmethod
    def rigid(x, r, hold):
        c = x.mean(0); H = r.T@(x-c); U, _, V = np.linalg.svd(H); D = np.diag([1, 1, np.sign(np.linalg.det(V.T@U.T))]); return c+r@(V.T@D@U.T).T

    def settle(s, p, n, pictures=45, extra=()):
        for k in range(pictures):
            s.step(p, n, extra=extra)
            if k % 6 == 5:
                s.v *= .5
        return s.x
