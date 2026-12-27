"""Soft tissue of the body: a volume of tetrahedra in chest, belly, hips and thighs, upper arms and calves. NumPy only.

    from soft.solver import Soft
    s = Soft(); s.fit(body, lean)                           # this figure. lean: the same figure with the smallest breasts and no muscle or fat added
    s.start(*s.targets(M, shapes))                          # M: matrices of the bones, shapes: weights of the corrective shapes of the pose
    d = s.step(*s.targets(M, shapes), dt)                   # how far each cage node has left the posed body, metres
    skin = posed_body + s.spread(d)

Projective dynamics (Bouaziz and others 2014, own code). Every cell of the volume wants to keep the shape it has in the approved pose, so without forces nothing changes: the solver
only adds what the pose alone cannot know, that is inertia, a change of the direction of gravity, muscle tension and contact. Gravity of the resting body is already in the
approved shapes and is not counted twice. The unknowns are the skin nodes and one layer below them. The deepest layer hangs on the bones."""
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1]/'data'
G = np.array([0., 0., -9.81])
RHO = 1000.                                                         # kg per cubic metre
EVEN = 8
REACH = .95
LOSS = .15                                                          # share of the force that stretched skin still has on the way back
SUB, TURNS = 4, 3                                                   # steps per picture at 30 pictures a second, solver turns per step


def _inv3(m):
    a, b, c = m[:, :, 0], m[:, :, 1], m[:, :, 2]; r0, r1, r2 = np.cross(b, c), np.cross(c, a), np.cross(a, b); d = (a*r0).sum(1); return np.stack([r0, r1, r2], 1)/d[:, None, None], d


def _det(m):
    a, b, c, d, e, f, g, h, i = (m[:, r, s] for r in range(3) for s in range(3)); return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)


def _rot(R, A):
    """One step from R towards the rotation nearest to A (Mueller and others 2016)."""
    B = A@R.transpose(0, 2, 1); s = B[:, 0, 0]+B[:, 1, 1]+B[:, 2, 2]; w = np.stack([B[:, 2, 1]-B[:, 1, 2], B[:, 0, 2]-B[:, 2, 0], B[:, 1, 0]-B[:, 0, 1]], 1)/(np.abs(s)+1e-12)[:, None]; n2 = (w*w).sum(1)
    q = 1/(1+.25*n2); x, y, z = (.5*w).T; K = np.empty_like(R); xx, yy, zz = x*x, y*y, z*z; K[:, 0, 0], K[:, 1, 1], K[:, 2, 2] = 1-2*q*(yy+zz), 1-2*q*(xx+zz), 1-2*q*(xx+yy); xy, xz, yz = x*y, x*z, y*z
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = 2*q*(xy-z), 2*q*(xz+y), 2*q*(xy+z), 2*q*(yz-x), 2*q*(xz-y), 2*q*(yz+x); return K@R


class Soft:
    def __init__(self, data=None):
        d = Path(data) if data else DATA; self.spec = json.loads((d/'Soft_R6.json').read_text())
        with np.load(d/'Soft_R6.npz', allow_pickle=False) as z:
            self.z = {k: z[k] for k in z.files}
        self.node = self.z['node'].astype(int); self.n = n = len(self.node); self.tri = self.z['tri'].astype(int); self.free = self.z['free']; self.part = self.z['part'].astype(int); self.parts = self.spec['parts']; self.a = self.z['amount'].astype(float); self.layer = np.repeat(np.arange(3), n)
        self.values = {k: dict(p) for k, p in self.spec['values'].items()}; self.on = {k: 1. for k in self.parts}; self.soft = {k: 1. for k in self.parts}; self.calm = 1.; self.tet = self.z['tet'].astype(np.intp); self.muscle = np.zeros(n)
        e = np.concatenate([self.tri[:, [0, 1]], self.tri[:, [1, 2]], self.tri[:, [2, 0]]]); self.near_ = np.unique(np.sort(e, 1), axis=0); self.count = np.maximum(np.bincount(self.near_.ravel(), minlength=n), 1)
        self.colliders = []; self.x = None; self.touch = 1.; self.tension = 1.; z = self.z; self.may = np.unpackbits(z['touch_may'], axis=1)[:, :len(z['touch_vertex'])].astype(bool); self.may[~self.free] = False; self.contact = np.zeros(n); self.push = np.zeros((n, 3), np.float32)

    # ---- one figure -----------------------------------------------------------------------------------------------------------
    def rest(self, v, lean):
        """Cage in the T-pose: skin, middle, deep layer."""
        z = self.z; nb = z['normal_vertex'].astype(int); f = z['normal_tri'].astype(int); n_ = np.zeros((len(v), 3)); c = np.cross(lean[f[:, 1]]-lean[f[:, 0]], lean[f[:, 2]]-lean[f[:, 0]])
        for k in range(3):
            for a in range(3):
                n_[:, a] += np.bincount(f[:, k], c[:, a], len(v))
        q = z['touch_vertex'].astype(int); self.TX, self.TN = np.asarray(v)[q], n_[q]/np.linalg.norm(n_[q], axis=1, keepdims=True); n_ = np.einsum('ij,ijk->ik', z['normal_weight'], n_[nb]); n_ /= np.linalg.norm(n_, axis=1, keepdims=True); top = v[self.node]; deep = lean[self.node]-n_*z['depth'][:, None]; thin = .6*z['depth']-((top-deep)*n_).sum(1); deep -= n_*np.maximum(thin, 0)[:, None]; self.normal = n_      # a very lean figure keeps a thin layer
        return np.concatenate([top, .5*(top+deep), deep])

    def fit(self, v, lean, rig=None):
        X = self.X = self.rest(np.asarray(v, float), np.asarray(lean, float)); t = self.tet; D = np.stack([X[t[:, k]]-X[t[:, 0]] for k in (1, 2, 3)], 2); Di, det = _inv3(D); vol = np.abs(det)/6; flat = vol < 1e-9; self.bad = int(flat.sum()); Di[flat] = 0.; vol = np.where(flat, 1e-12, vol);      # needles at the rim of a soft area take no part
        self.vol = vol; self.flat = t.ravel()
        g = np.concatenate([-Di.sum(1)[:, None], Di], 1); self.grad = g.astype(np.float32)                    # (tets, 4 corners, 3)
        N = 3*self.n; self.mass = np.bincount(t.ravel(), np.repeat(vol*RHO/4, 4), N); P = np.tile(self.part, 3)[t[:, 0]]; a = np.tile(self.a, 3)[t].mean(1); V = [self.values[k] for k in self.parts]
        kg = [self.mass[np.tile(self.part, 3) == i].sum() for i in range(len(V))]; shear = np.array([q['shear']*(np.interp(w, *q['by_weight']) if 'by_weight' in q else 1.) for q, w in zip(V, kg)])[P]*np.tile(self.z['firm'], 3)[t].mean(1)/np.array([max(self.soft[k], .05) for k in self.parts])[P]; bulk = shear*np.array([q['bulk'] for q in V])[P]; skin = np.where(t.min(1) < self.n, *np.array([q.get('layers', (1., 1.)) for q in V])[P].T); hold = skin*(1+self._rim(X, V)[t].mean(1)*(1-np.clip(a, 0, 1))**2); hold = hold*self._slip(X, V, P); press = np.where(t.min(1) >= self.n, np.array([q.get('press', 0.) for q in V])[P], 0.); self.w1, self.w2 = (2*shear*hold*vol).astype(np.float32), (2*bulk*np.maximum(hold, press)*vol).astype(np.float32)          # it slides easily, but it does not squeeze
        self.damp = np.array([q['damping'] for q in V])[self.part]; self.limit = self._way(X, V)
        sl = np.array([q.get('sling', (0., 1., 0., 1., 0.)) for q in V]); sl = sl[self.part]; soft = np.array([max(self.soft[k], .05) for k in self.parts])[self.part]; self.sling = np.tile(sl, (3, 1)).astype(np.float32); self.sling[:, [0, 2]] /= np.tile(np.minimum(soft, 1), 3)[:, None]; stay = np.array([np.interp(w, *q['stay']) if 'stay' in q else 0. for q, w in zip(V, kg)])[self.part]; self.stay = np.tile(stay, 3).astype(np.float32); self.hang = (self.sling[:, 0]+self.sling[:, 2]+self.sling[:, 4]+self.stay)*self.mass; self.heavy = self.mass.astype(np.float32)[:, None]; self.h = 1/30/SUB; self.kept = {}; self._factor(); return self

    def _rim(self, X, V):
        """How much firmer than the middle the rim of a soft area is, for every node. Under and beside a breast it is not firm: there the mass rolls over the skin, above it hangs on the skin, and at the breastbone the skin is tied down."""
        n = self.n; out = np.array([q.get('edge', self.spec['edge']) for q in V], float)[self.part]
        for i, q in enumerate(V):
            if 'under' in q:
                k = np.flatnonzero(self.part == i); tip = X[k[X[k, 1].argmin()]]; ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1)); out[k] += ease((tip[2]+.045-X[k, 2])/.05)*ease((np.abs(X[k, 0])-.02)/.04)*(q['under']-out[k])
        return np.tile(out, 3)

    def _slip(self, X, V, P):
        """The breast lies on the chest wall in a loose layer in which it slides. So its thin edge must not hold on to the ribs more than the thick middle does: the lower layer is as loose
        for sliding everywhere, whatever its thickness. Else the tip runs ahead and the edges stay, and the breast moves like a rubber cone."""
        n = self.n; th = np.tile(np.linalg.norm(X[:n]-X[2*n:], axis=1), 3)[self.tet].mean(1); ref, least = np.array([q.get('slip', (0., 1.)) for q in V])[P].T; low = self.tet.min(1) >= n; out = np.where(low & (ref > 0), np.clip(th/np.maximum(ref, 1e-6), least, 1.), 1.)
        for i, q in enumerate(V):                                    # the thick middle keeps together as one mass, the thin skin around it stretches
            if 'mound' in q:
                k = (P == i) & ~low; far = np.sort(th[k])[-max(k.sum()//20, 1):].mean(); w = np.clip((th[k]/far-q['mound'][0])/(q['mound'][1]-q['mound'][0]), 0, 1); w = w*w*(3-2*w); f = q['layers'][0]; out[k] = (1+(f-1)*w)/f
        return out

    def _way(self, X, V):
        """How far a node may go. Chest: a share of the whole thickness of the breast, the same for all of it, less only at the rim. A bra shortens the way. Else a share of the thickness at the place."""
        n = self.n; th = np.linalg.norm(X[:n]-X[2*n:], axis=1); out = np.array([q['limit'] for q in V])[self.part]*th
        for i, q in enumerate(V):
            if 'whole' in q:
                k = self.part == i; far = np.sort(th[k])[-max(k.sum()//20, 1):].mean(); w = np.clip(self.a[k]/q['whole'], 0, 1); out[k] = np.maximum(out[k], q['limit']*far*w*w*(3-2*w))*min(max(self.soft[self.parts[i]], .05), 1.)**.4
        return out

    def _pace(self):
        """Weight of inertia: second order in time (BDF2), so that small waves in the tissue do not die at once. First order for the rest solution."""
        return (2.25 if self.h < .1 else 1.)/self.h**2

    def _factor(self):
        """One dense inverse per part. The matrix does not change while the figure moves."""
        key = round(self.h, 9)
        if key in self.kept:
            self.block, self.give = self.kept[key]; return
        t, n = self.tet, self.n; w = self.w1+self.w2; K = np.einsum('t,tia,tja->tij', w, self.grad, self.grad); two = np.isin(self.part, [i for i, k in enumerate(self.parts) if k.startswith('chest')]); fr = np.r_[self.free, self.free & two, np.zeros(n, bool)]; self.fr = fr; P = np.tile(self.part, 3); self.block = []
        for p in range(len(self.parts)):
            i = np.flatnonzero(fr & (P == p)); q = np.full(3*n, -1); q[i] = np.arange(len(i)); s = np.flatnonzero(P[t[:, 0]] == p); T = q[t[s]]; m = len(i); A = np.zeros(m*m); r, c = np.repeat(T, 4, 1), np.tile(T, (1, 4)); ok = (r >= 0) & (c >= 0); A += np.bincount((r*m+c)[ok], K[s].reshape(len(s), 16)[ok], m*m); A = A.reshape(m, m); self.stiff = getattr(self, 'stiff', {}); self.stiff[p] = (i, A.copy()); A[np.arange(m), np.arange(m)] += self.mass[i]*self._pace()+self.hang[i]
            if p == 0:
                self.give = np.zeros(n)
            Ai = np.linalg.inv(A); k = i < n; self.give[i[k]] = 1/np.diag(Ai)[k]; f = np.flatnonzero(~fr & (P == p)); qf = np.full(3*n, -1); qf[f] = np.arange(len(f)); T2 = qf[t[s]]; c = np.tile(T2, (1, 4)); ok = (r >= 0) & (c >= 0); B = np.bincount((r*len(f)+c)[ok], K[s].reshape(len(s), 16)[ok], m*len(f)).reshape(m, len(f)); self.block.append((i, Ai.astype(np.float32), f, B.astype(np.float32), s, (self.mass[i]*self._pace()).astype(np.float32)[:, None]))
        self.kept[key] = (self.block, self.give)

    def frequencies(self, count=3):
        """Lowest free vibrations of each part in Hz."""
        out = {}
        for p, (i, A) in self.stiff.items():
            m = 1/np.sqrt(self.mass[i]); out[self.parts[p]] = np.sqrt(np.maximum(np.linalg.eigvalsh(A*m[:, None]*m[None]), 0)[:count])/(2*np.pi)
        return out

    # ---- where the pose wants the cage ------------------------------------------------------------------------------------------
    def targets(self, M, shapes=None):
        """(cage, turns): the cage carried by the skeleton. M: bone matrices (3 x 4) in the order of Rig_R5. shapes: {(shape, side): weight}."""
        T = np.einsum('vk,vkij->vij', self.z['skin_weight'], np.asarray(M)[self.z['skin_bone'].astype(int)]); X = self.X.copy(); n = self.n
        for (k, s), w in (shapes or {}).items():
            q = f'{k}_{s}'
            if q+'.i' in self.z and w:
                X[self.z[q+'.i']] += w*self.z[q+'.d']; X[n+self.z[q+'.i']] += .5*w*self.z[q+'.d']
        self.near = self._near(np.asarray(M), T, X) if self.touch else None; T3 = np.tile(T, (3, 1, 1)); self.out = np.einsum('vij,vj->vi', T[:, :, :3], self.normal); return np.einsum('vij,vj->vi', T3[:, :, :3], X)+T3[:, :, 3], T[:, :, :3]

    def flex(self, work):
        """work: {muscle: 0..1}. The belly of a working muscle swells. This is a goal for the tissue, the tissue follows it softly."""
        m = np.zeros(self.n); s = self.spec['swell']
        for k, w in work.items():
            m += w*s[k[:-2]]*self.z['muscle'][self.spec['muscles'].index(k)]
        self.muscle = m*self.tension

    # ---- touch -----------------------------------------------------------------------------------------------------------------------
    def _near(self, M, T, X):
        """For every free skin node the nearest point of another part of the body that it may touch: (nodes, place, normal, share)."""
        z = self.z; T2 = np.einsum('vk,vkij->vij', z['touch_weight'], M[z['touch_bone'].astype(int)]); p = np.einsum('vij,vj->vi', T2[:, :, :3], self.TX)+T2[:, :, 3]; nn = np.einsum('vij,vj->vi', T2[:, :, :3], self.TN); x = np.einsum('vij,vj->vi', T[:, :, :3], X[:self.n])+T[:, :, 3]; i = np.flatnonzero(self.may.any(1)); a, b = x[i].astype(np.float32), p.astype(np.float32)
        d = (a*a).sum(1)[:, None]+(b*b).sum(1)[None]-2*a@b.T; d[~self.may[i]] = 9.; j = np.argpartition(d, 3, axis=1)[:, :3]; e = np.sqrt(np.maximum(np.take_along_axis(d, j, 1), 0)); k = e.min(1) < .05
        if not k.any():
            return None
        i, j, e = i[k], j[k], e[k]; w = np.clip(1-e/.06, .001, 1)**2*(np.take_along_axis(self.may[i], j, 1)); w /= w.sum(1, keepdims=True); q = (w[:, :, None]*p[j]).sum(1); m = (w[:, :, None]*nn[j]).sum(1); m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6); share = np.where((w*z['touch_solid'][j]).sum(1) > .5, 1., .5); k = (m*(np.einsum('vij,vj->vi', T[i, :, :3], self.normal[i]))).sum(1) < .35; return i[k], q[k], m[k], share[k]

    def depth(self, p, tar):
        """(how deep each skin node is inside something, direction out). Colliders are functions p -> (depth, normal)."""
        n = self.n; d = np.full(n, -1.); m = np.zeros((n, 3))
        for c in self.colliders:
            a, b = c(p); k = a > d; d[k], m[k] = a[k], b[k]
        if self.near is not None and self.touch:
            i, q, nn, share = self.near; deep = -((p[i]-q)*nn).sum(1); pen0 = -((tar[i]-q)*nn).sum(1); a = np.where(share < .9, deep-.5*np.maximum(pen0, 0), deep); k = (deep < .06) & (a > d[i]); d[i[k]], m[i[k]] = a[k], nn[k]
        return d, m

    # ---- time ---------------------------------------------------------------------------------------------------------------------
    def start(self, x, turn):
        self.x = x.copy(); self.x1 = x.copy(); self.v = np.zeros_like(x); self.v1 = np.zeros_like(x); self.goal = x.copy(); self.vg = np.zeros_like(x); self.turn = turn; self.R = np.tile(np.eye(3, dtype=np.float32), (len(self.tet), 1, 1)); self.push[:] = 0; self.contact[:] = 0; self.mus = self.muscle.copy(); return self

    def lean_force(self, turn):
        """Acceleration by a changed direction of gravity in the tissue. Zero in the T-pose and in a relaxed stance, for whose gravity the shapes were made."""
        a1 = G-np.einsum('vij,j->vi', turn, G); g2 = np.einsum('vij,vj->vi', turn, self.z['stand_gravity']); self.down = (g2/np.maximum(np.linalg.norm(g2, axis=1, keepdims=True), 1e-9)).astype(np.float32); a2 = G-9.81*self.down; q1, q2 = (a1*a1).sum(1), (a2*a2).sum(1); w = (q2/(q1+q2+1e-9))[:, None]; return w*a1+(1-w)*a2

    def step(self, goal, turn, dt=1/30, sub=SUB, turns=TURNS):
        n = self.n; h = dt/sub; x, v = self.x, self.v; old, t = self.goal, self.tet; quick = h < .1
        if abs(h-self.h) > 1e-9:
            self.h = h; self._factor(); self.x1, self.v1 = x-h*v, v.copy()
        vg = (goal-old)/dt; acc = np.zeros_like(x); g = self.lean_force(turn)*np.array([self.values[k]['gravity'] for k in self.parts])[self.part][:, None]; acc[:n] = g; acc[n:2*n] = g; keep = np.exp(-np.tile(self.damp, 3)*self.calm*h)[:, None]; fr = self.fr; before = old; self.axis = np.tile(self.down, (3, 1)), np.tile(self.out, (3, 1)).astype(np.float32), np.tile(turn[:, :, 0]/np.linalg.norm(turn[:, :, 0], axis=1, keepdims=True), (3, 1)).astype(np.float32)
        for i in range(sub):
            s = (i+1)/sub; tar = old+s*s*(3-2*s)*(goal-old)+dt*((s**3-2*s*s+s)*self.vg+(s**3-s*s)*vg) if quick else goal.copy(); tar[:n] += self.out*(self.mus+(self.muscle-self.mus)*s)[:, None]; tar = tar.astype(np.float32); vt = (tar-before)/h if i else self.vg; v = vt+(v-vt)*keep          # the body moves without corners between two pictures
            self.back = tuple(LOSS+(1-LOSS)/(1+np.exp(np.clip(-(((v-vt)*w).sum(1)+.12)/.04, -30, 30))) for w in self.axis[:2]) if quick else (1., 1.)          # skin gives back less than it took: it catches the weight and does not throw it up again
            y = ((4*x-self.x1)/3+(2*h/9)*(4*v-self.v1)+(4*h*h/9)*acc if quick else x+h*h*acc).astype(np.float32); y[~fr] = tar[~fr]; p = y if quick else np.where(fr[:, None], x, y).astype(np.float32); Fh = self._F(tar); self.det = _det(Fh); self.Jn = np.maximum(np.bincount(self.flat, np.repeat(self.det*self.vol, 4), 3*n), 1e-12)
            w, last = 1., p
            for j in range(turns):
                q = self._turn(p, y, Fh, tar)
                if not quick and j > 8 and not self.colliders:                              # the rest solution takes longer steps (Chebyshev, Wang 2015)
                    w = 4/(4-REACH**2*w); q = w*(q-last)+last
                p, last = q, p
            p[~fr] = tar[~fr]; p = self._guard(p, tar)
            if self.colliders or self.near is not None:                 # what is still inside goes out, and does not slide
                d, m = self.depth(p[:n], tar); k = (d > 0) & self.free; p[:n][k] += (d[k, None]*m[k]).astype(np.float32); k = (self.contact > 0) & self.free
                if k.any():
                    e = p[:n][k]-x[:n][k]-(tar[:n][k]-before[:n][k]); e -= (e*m[k]).sum(1)[:, None]*m[k]; p[:n][k] -= (.5*e).astype(np.float32)
            v0 = v; v = (3*p-4*x+self.x1)/(2*h) if quick else (p-x)/h; self.x1, self.v1, x, before = x, v0, p, tar
        self.x, self.v, self.goal, self.turn, self.mus, self.vg = x, v, goal, turn, self.muscle.copy(), vg; self.d = self._even((x-goal)[:n]); return self.d

    def _even(self, d, turns=EVEN):
        """The chest moves as one body: a node does not run ahead of its neighbours, or the tip would become a point. Nodes that touch something stay."""
        e, k = self.near_, self.free & (self.part < 2) & (self.contact <= 0)
        for _ in range(turns):
            m = np.stack([np.bincount(e[:, 0], d[e[:, 1], a], self.n)+np.bincount(e[:, 1], d[e[:, 0], a], self.n) for a in range(3)], 1)/self.count[:, None]; d = np.where(k[:, None], .5*d+.5*m, d)
        return d

    def settle(self, goal, turn, turns=80):
        """Where everything comes to rest in this pose: gravity, touch and muscles, no swing."""
        self.start(goal, turn); self.mus = self.muscle.copy(); d = self.step(goal, turn, 1., 1, turns); self.v[:] = self.v1[:] = self.vg[:] = 0; self.x1 = self.x.copy(); return d

    def _F(self, x):
        q = np.take(x, self.tet, 0); return q.transpose(0, 2, 1)@self.grad

    def _turn(self, p, y, Fh, tar):
        """One turn: best rotation and volume of every cell, then all nodes at once."""
        F = self._F(p); self.R = _rot(self.R, F@Fh.transpose(0, 2, 1)); flat, N = self.flat, 3*self.n; J0 = _det(F); J = J0*self.vol; q = np.bincount(flat, np.repeat(J, 4), N)/self.Jn; s = np.clip(np.take(q, self.tet).mean(1), .5, 2.).astype(np.float32)**np.float32(-1/3)
        RF = self.R@Fh; bad = J0 < .12*self.det; P = self.w1[:, None, None]*RF+self.w2[:, None, None]*np.where(bad[:, None, None], RF, s[:, None, None]*F);          # a cell that is crushed flat springs back to its shape
        f = (self.grad@P.transpose(0, 2, 1)).reshape(-1, 3); r = np.stack([np.bincount(flat, f[:, a], N) for a in range(3)], 1).astype(np.float32); r[:self.n] += self.push; out = p.copy()
        kd, ad, ko, ao, ks = self.sling.T; e = p-tar; down, away, across = self.axis; a = (e*down).sum(1); b = (e*away).sum(1); hold = lambda a, ramp: np.maximum(a, 0)*np.minimum(np.maximum(a, 0)/ramp, 1)          # skin and ligaments hold what sinks or leaves the chest, and let go what floats up
        q = self.heavy*((kd+ko+ks)[:, None]*p-(ks*(e*across).sum(1))[:, None]*across-(kd*self.back[0]*hold(a, ad))[:, None]*down-(ko*self.back[1]*hold(b, ao))[:, None]*away)
        q += self.heavy*self.stay[:, None]*tar                      # small breasts are held to the chest in every direction
        for i, A, fx, B, _, m in self.block:
            out[i] = A@(r[i]+m*y[i]+q[i]-B@tar[fx])
        if self.colliders or self.near is not None:                     # contact pressure grows until nothing is inside any more
            d, m = self.depth(out[:self.n], tar); self.contact = np.where(self.free, np.maximum(self.contact+.7*np.where(d > -1, d, -1)*self.give, 0), 0); self.push = (self.contact[:, None]*m).astype(np.float32)
        return out

    def _guard(self, p, tar):
        """Skin and ligaments: the last part of the way becomes harder and harder."""
        d = p-tar; l = np.tile(self.limit, 3); l[self.n:2*self.n] *= np.array([self.values[k].get('middle', .6) for k in self.parts])[self.part]; e = np.linalg.norm(d, axis=1); k = e > .5*l; s = np.ones(len(e), np.float32); q = (e[k]-.5*l[k])/(.5*l[k]); s[k] = (.5*l[k]+.5*l[k]*np.tanh(q))/e[k]; return tar+d*s[:, None]

    # ---- result -------------------------------------------------------------------------------------------------------------------
    def spread(self, d):
        """Movement of the cage nodes -> movement of the body vertices."""
        z = self.z; o = np.zeros((int(z['vertices']), 3)); o[z['skin_vertex'].astype(int)] = np.einsum('vk,vka->va', z['spread_weight'], d[z['spread_node'].astype(int)]); return o


def plane(point, normal, reach=.06, inside=None):
    """A flat surface: floor, seat, wall. It only holds what is at most `reach` behind it. inside: function p -> which points lie over the surface, for a seat with an edge."""
    q, m = np.asarray(point, float), np.asarray(normal, float); m = m/np.linalg.norm(m)
    def f(p):
        d = -(p-q)@m; d = np.where((d < reach) & (inside(p) if inside else True), d, -1.); return d, np.broadcast_to(m, p.shape)
    return f


def solid(points, triangles, reach=.08):
    """Any convex thing, a seat or a box, as (points, triangles) in metres. The triangles look outwards. A thing with hollows has to be given in convex pieces."""
    p, t = np.asarray(points, float), np.asarray(triangles, int); a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]; n = np.cross(b-a, c-a); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15); lo, hi = p.min(0), p.max(0)
    def f(x):
        d, m = np.full(len(x), -1.), np.zeros((len(x), 3)); k = np.flatnonzero(((x > lo) & (x < hi)).all(1))
        if len(k):
            q = x[k]; e = np.einsum('ij,kij->ki', n, q[:, None]-a[None]); j = e.argmax(1); d[k] = -e[np.arange(len(k)), j]; m[k] = n[j]; d[k[d[k] > reach]] = -1.      # convex: the nearest face is the way out
        return d, m
    return f


def ball(centre, radius):
    c = np.asarray(centre, float)
    def f(p):
        e = p-c; l = np.linalg.norm(e, axis=1); return radius-l, e/np.maximum(l, 1e-9)[:, None]
    return f


def strap(a, b, radius, press):
    """A band around a limb or the trunk, in the middle of the line a - b: everything within its width is pressed to the radius `radius`. press: half the width."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = (b-a)/np.linalg.norm(b-a)
    def f(p):
        e = p-(a+b)/2; t = e@u; q = e-t[:, None]*u; l = np.linalg.norm(q, axis=1); d = np.where((np.abs(t) < press) & (l < 1.3*radius), l-radius*(1+.35*(t/press)**4), -1.); return d, -q/np.maximum(l, 1e-9)[:, None]
    return f
