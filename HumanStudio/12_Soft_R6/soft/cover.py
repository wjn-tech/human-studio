"""Plain sportswear, top and shorts, for working and for pictures. Cut from the skin of the project's own body, so it fits every figure, pose and movement. NumPy only.
Every point knows two points of the skin and its share between them. This is no clothing simulation (stage R9): the fabric lies on the skin, bridges small detail and has a hem."""
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1]/'data'
BLUR, OUT, GAP, UNDER, SPAN = 3, 2, (.0022, .0044), .011, ((90, 50), (90, 50), (20, 12))          # smoothing turns, distance to the skin at the hem and further in, metres, how far the skin below steps back,
# rounds of stretching over hollows (turns for place and direction)

BRIDGE = (3, 160)                                                   # rounds and turns of the stretch between the breasts


def between(p):
    """0..1: the part of the top between the breasts, on the start figure."""
    s = lambda a: np.clip(a, 0, 1)**2*(3-2*np.clip(a, 0, 1)); return s((.088-np.abs(p[:, 0]))/.045)*s((p[:, 2]-1.205)/.035)*s((1.385-p[:, 2])/.045)*(p[:, 1] < 0)


def spans(p):
    """How much the fabric spans hollows. Below the chest an elastic band pulls it to the ribs, so it does not hang there like a tent."""
    s = lambda a: np.clip(a, 0, 1)**2*(3-2*np.clip(a, 0, 1)); return 1-.78*s((1.262-p[:, 2])/.022)*(p[:, 2] > 1.10)*s((.02-p[:, 1])/.04)


def fields(v):
    """How far inside the top and the shorts each point of the start figure in the T-pose is, metres. Below zero = outside."""
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; f = lambda q, a: np.interp(q, *zip(*a)); arm = f(z, ((1.24, .30), (1.285, .185), (1.315, .158), (1.35, .136), (1.40, .122), (1.50, .118))); neck = f(x, ((0., 1.352), (.03, 1.357), (.055, 1.374), (.068, 1.41), (.074, 1.50))); back = f(x, ((0., 1.372), (.04, 1.380), (.06, 1.402), (.070, 1.45), (.074, 1.50))); s = np.clip((y+.01)/.05, 0, 1); neck = neck*(1-s)+back*s
    top = np.minimum.reduce([z-1.150, (neck-z)*.6, arm-x]); shorts = np.minimum(1.045+.012*np.clip((y+.02)/.1, -1, 1)-z, z-(.735+.10*np.clip(x-.08, -.05, .08))); shorts = np.where(x > .30, -1., shorts); return top, shorts


def distances(v, size=.011):
    """The same as real distances, with calm lines: every point takes the value of a plane laid through its neighbours. So a hem has no corners and no steps. For the build, needs SciPy."""
    from scipy.spatial import cKDTree
    h = .001; out = []; tree = cKDTree(v)
    slope = [np.sqrt(sum(((a-b)/(2*h))**2 for a, b in ((fields(v+h*x)[k], fields(v-h*x)[k]) for x in np.eye(3)))) for k in (0, 1)]
    for f, g in zip(fields(v), slope):
        f = np.clip(f/np.maximum(g, .3), -.05, .05); s = f.copy(); near = np.flatnonzero(np.abs(f) < .049)
        for i, j in zip(near, tree.query_ball_point(v[near], 2.6*size)):
            j = np.array(j); d = v[j]-v[i]; w = np.exp(-.5*(d*d).sum(1)/size**2); A = np.c_[np.ones(len(j)), d]; M = (A*w[:, None]).T@A; M[1:, 1:] += np.eye(3)*w.sum()*1e-6; s[i] = np.linalg.solve(M, (A*w[:, None]).T@f[j])[0]
        out.append(s)
    return out


def under(d):
    """0..1 for every skin point: how far it steps back below the fabric. It cannot shine through then, and only then. d: distances."""
    f = np.clip((np.maximum(*d)-.006)/.026, 0, 1); return f*f*(3-2*f)


def cut(v, tri, d):
    """The part of the skin inside the fields: (first skin point, second, share of the second, triangles, piece, distance to the skin). Edges are cut exactly on the line."""
    A, B, T, Q, look = [], [], [], [], {}; piece, deep = [], []
    def at(k, i, j, t, w=0.):
        key = (k, i, j) if i <= j else (k, j, i)
        if key not in look:
            look[key] = len(A); A.append(key[1]); B.append(key[2]); T.append(t if i <= j else 1-t); piece.append(k); deep.append(w)
        return look[key]
    for k, f in enumerate(d):
        f = np.where(np.abs(f) < 4e-4, 4e-4, f); on = f > 0
        for t in tri[on[tri].any(1)]:
            p = []
            for a, b in zip(t, np.roll(t, -1)):
                if on[a]:
                    p.append(at(k, a, a, 0., f[a]))
                if on[a] != on[b]:
                    p.append(at(k, a, b, f[a]/(f[a]-f[b])))
            Q += [(p[0], p[i], p[i+1]) for i in range(1, len(p)-1)]
    s = np.clip(np.array(deep)/.014, 0, 1); return np.array(A), np.array(B), np.array(T), np.array(Q), np.array(piece), GAP[0]+(GAP[1]-GAP[0])*s*s*(3-2*s)


class Cover:
    def __init__(self, data=None):
        with np.load((Path(data) if data else DATA)/'Cover_R6.npz', allow_pickle=False) as z:
            self.a, self.b, self.t, self.tri, self.piece, self.gap = z['a'].astype(int), z['b'].astype(int), z['t'].astype(float), z['tri'].astype(int), z['piece'], z['gap'].astype(float); self.under = z['under'].astype(float); self.bridge = z['bridge'].astype(float); self.span = z['span'].astype(float)
        e = np.unique(np.sort(np.concatenate([self.tri[:, [0, 1]], self.tri[:, [1, 2]], self.tri[:, [2, 0]]]), 1), axis=0); self.edge = e; self.n = np.bincount(e.ravel(), minlength=len(self.a)); q, c = np.unique(np.sort(np.concatenate([self.tri[:, [0, 1]], self.tri[:, [1, 2]], self.tri[:, [2, 0]]]), 1), axis=0, return_counts=True); self.inner = np.ones(len(self.a)); self.inner[q[c == 1]] = 0.      # the hem stays on its line

    def normals(self, p):
        t = self.tri; c = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]); n = np.stack([sum(np.bincount(t[:, k], c[:, a], len(p)) for k in range(3)) for a in range(3)], 1); return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    def calm(self, p, turns):
        e, w = self.edge, self.inner[:, None]
        for _ in range(turns):
            p = (p+w*np.stack([np.bincount(e[:, 0], p[e[:, 1], k], len(p))+np.bincount(e[:, 1], p[e[:, 0], k], len(p)) for k in range(3)], 1))/(1+w*self.n[:, None])
        return p

    def on(self, v):
        """Points of the fabric on this body, posed or not. It lies on what stands out and spans what lies deeper."""
        skin = v[self.a]*(1-self.t[:, None])+v[self.b]*self.t[:, None]; p = self.calm(skin, BLUR)
        for a, b in SPAN:
            n = self.calm(self.normals(p), b); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); p = p+n*(self.span*np.maximum(((self.calm(p, a)-p)*n).sum(1), 0))[:, None]
        for _ in range(BRIDGE[0]):                                  # stretched fabric goes straight from one breast to the other
            n = self.calm(self.normals(p), 20); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); p = p+n*(self.bridge*np.maximum(((self.calm(p, BRIDGE[1])-p)*n).sum(1), 0))[:, None]
        p = self.calm(p, 2); own = self.normals(skin)
        for _ in range(OUT):                                        # never closer to the skin than its distance, measured along the direction of the skin and of the fabric
            for n in (own, self.normals(p)):
                p = p+n*np.maximum(self.gap-((p-skin)*n).sum(1), 0)[:, None]
        return p
