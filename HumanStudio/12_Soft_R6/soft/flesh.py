"""Elastic flesh on the whole body. The solver of the eight soft parts (soft/solver.py) knows chest, belly, hips, thighs, upper arms and calves. Everything else, back, shoulders, neck, forearms, shins, hands,
feet and the cheeks, was rigid. Here every place gets a thin elastic layer over muscle and bone: it lags behind a movement, swings back, sinks a little when she leans or lies, and passes its swing on to its
neighbours. How much, follows the thickness of fat and muscle at that place (tissue data of R4), over a bone nearly nothing is left.

    from soft.flesh import Whole
    s = Whole(); s.fit(body, lean); s.start(*s.targets(M, shapes)); d = s.step(*s.targets(M, shapes))          # like Soft. d has rows for the cage, the rest of the body and the head
    skin = posed_body + s.spread(d); head = posed_head + s.spread_head(d)

Every place is a damped spring that is solved exactly from picture to picture, so it cannot run away. Frequencies of 4 to 9 Hz are the usual order for flesh over muscle. This is not a medical model."""
from pathlib import Path

import numpy as np

from .solver import DATA, G, Soft

CALM, PASS = .13, .14                                                # damping of the swing, share that goes over to the neighbours in one picture


class Whole(Soft):
    def __init__(s, data=None):
        super().__init__(data)
        with np.load((Path(data) if data else DATA)/'Flesh_R7.npz', allow_pickle=False) as z:
            s.f = {k: z[k] for k in z.files}
        f = s.f; s.count_ = len(f['thick']); s.body_ = int(f['body']); s.all = s.count_; s.live_ = 1.; s.share = 1.; T = f['thick'].astype(float); s.most = (.50*T+.0008)*f['free']; s.most[:s.n] *= f['free'][:s.n]; s.hz = np.clip(9.5-210*T, 4., 8.5); s.hz[int(f['body']):] += 1.8; e = f['edge'].astype(int); s.pair = e; s.deg = np.maximum(np.bincount(e.ravel(), minlength=s.count_), 1)[:, None]; s.e = np.zeros((s.count_, 3)); s.w = np.zeros((s.count_, 3)); s.M = None; s.P0 = None

    def fit(s, v, lean, rig=None):
        super().fit(v, lean, rig); f = s.f; s.Xf = np.r_[np.asarray(v, float)[f['node'].astype(int)], f['head'].astype(float)]; s.fresh = True; return s

    def targets(s, M, shapes=None):
        s.M = np.asarray(M, float); return super().targets(M, shapes)

    def _where(s):
        """Place, turn and direction out of every node in this pose."""
        f = s.f; T = np.einsum('vk,vkij->vij', f['skin_weight'], s.M[f['skin_bone'].astype(int)]); return np.einsum('vij,vj->vi', T[:, :, :3], s.Xf)+T[:, :, 3], T[:, :, :3]

    def _sag(s, turn):
        """Where the layer hangs in this pose. Nothing in the T-pose and in a relaxed stance, the shapes were made for them."""
        a1 = G-np.einsum('vij,j->vi', turn, G); g2 = np.einsum('vij,vj->vi', turn, s.f['stand'].astype(float)); a2 = G-9.81*g2/np.maximum(np.linalg.norm(g2, axis=1, keepdims=True), 1e-9); q1, q2 = (a1*a1).sum(1), (a2*a2).sum(1); w = (q2/(q1+q2+1e-9))[:, None]; return (w*a1+(1-w)*a2)/(2*np.pi*s.hz[:, None])**2*s.live_*min(s.values['hips']['gravity']/max(s.spec['values']['hips']['gravity'], 1e-9), 1.)

    def _soft(s, e):
        l = np.linalg.norm(e, axis=1); m = s.most*s.live_**.5; return e*(m*np.tanh(l/np.maximum(m, 1e-9))/np.maximum(l, 1e-12))[:, None]

    def _mix(s, d):
        """One table for the skin: the cage carries its own movement and, towards its rim, the movement of this layer."""
        o = s._soft(s.e); o[:s.n] += d; return o

    def start(s, x, turn):
        super().start(x, turn); s.P0, t = s._where(); s.v0 = np.zeros_like(s.P0); s.e = s._sag(t); s.w = np.zeros_like(s.e); return s

    def step(s, goal, turn, dt=1/30, *a, **k):
        d = super().step(goal, turn, dt, *a, **k)
        if dt > .1:                                                  # the pose at rest
            s.P0, t = s._where(); s.v0[:] = 0; s.e = s._sag(t); s.w[:] = 0; return s._mix(d)
        P, t = s._where(); P = s.P0+(P-s.P0)*s.share; v = (P-s.P0)/dt; s.w += np.clip(s.v0-v, -3., 3.); s.P0, s.v0 = P, v; o = 2*np.pi*s.hz/max(s.live_, .05)**.5; z = min(CALM*s.calm, .95); q = o*np.sqrt(1-z*z); r = np.exp(-z*o*dt)[:, None]; c, n = np.cos(q*dt)[:, None], np.sin(q*dt)[:, None]; g = s._sag(t); x = s.e-g; y = (s.w+(z*o)[:, None]*x)/q[:, None]; x1 = r*(c*x+n*y); s.w = -(z*o)[:, None]*x1+r*q[:, None]*(c*y-n*x); s.e = x1+g; e = s.pair
        for u in (s.e, s.w):
            m = np.stack([np.bincount(e[:, 0], u[e[:, 1], i], s.count_)+np.bincount(e[:, 1], u[e[:, 0], i], s.count_) for i in range(3)], 1)/s.deg; u += PASS*(m-u)
        big = np.linalg.norm(s.e, axis=1) > 3*s.most+1e-6; s.w[big] *= .5; s.e[big] = s._soft(s.e)[big]*2.5; return s._mix(d)

    def settle(s, goal, turn, turns=80):
        return super().settle(goal, turn, turns)

    def spread(s, d):
        f = s.f; o = super().spread(d[:s.n]); o[f['spread_vertex'].astype(int)] = np.einsum('vk,vka->va', f['spread_weight'], d[f['spread_node'].astype(int)]); return o

    def spread_head(s, d):
        f = s.f; return np.einsum('vk,vka->va', f['head_weight'], d[f['head_node'].astype(int)])
