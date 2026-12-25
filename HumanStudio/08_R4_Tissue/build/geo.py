"""Geometry helpers for the R4 tissue build. Needs NumPy, SciPy and Blender's mathutils (any Blender 4.3+ or the bpy wheel).

Frame of the frozen body: metres, Z up, front is -Y, the character's left is +X, T-pose.
"""
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parents[2]
BEFORE = ROOT/'docs/default_body_2026-12-25/points.npz'
CORE = ROOT/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'


def elsewhere(doc):
    """Guard for the scripts behind approved data: they only run with a folder other than data/."""
    import sys
    a = sys.argv[1:]
    if len(a) != 1 or a[0].startswith('-') or Path(a[0]).resolve() == (Path(__file__).resolve().parents[1]/'data').resolve():
        raise SystemExit(doc)


def smooth(t):
    """Quintic step: value, slope and curvature are continuous at both ends."""
    t = np.clip(t, 0., 1.)
    return t*t*t*(10.+t*(-15.+6.*t))


def unit(a):
    return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


class Body:
    """The frozen canonical surface with the operators the build needs. Never written to."""
    def __init__(self, core=CORE, current=True):
        """current=False: the default body as it was before 2026-12-25. The approved R4.1 and R4.2 data were built on it."""
        try:
            from mathutils.bvhtree import BVHTree
        except ImportError:                 # the bpy wheel exposes mathutils only after bpy itself is loaded
            import bpy                      # noqa: F401
            from mathutils.bvhtree import BVHTree
        d = np.load(Path(core)/'canonical/body.npz', allow_pickle=False)
        self.v = d['v'].astype(np.float64)
        if not current:
            with np.load(BEFORE, allow_pickle=False) as p:
                self.v[p['vertex']] = p['old'].astype(np.float64)
        self.t = d['tri'].astype(np.int64); self.rim = d['body_rim'].astype(np.int64)
        self.v.setflags(write=False)
        v, t = self.v, self.t
        q = v[t]; fn = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]); self.tri_area = .5*np.linalg.norm(fn, axis=1); self.fn = unit(fn)
        n = np.zeros_like(v)
        for k in range(3):
            np.add.at(n, t[:, k], fn)
        self.n = unit(n)
        # Cotangent Laplacian and lumped mass. Cotangents are clamped: the mesh holds a few sliver repair triangles.
        W = []
        for k in range(3):
            a, b, c = t[:, k], t[:, (k+1) % 3], t[:, (k+2) % 3]
            e, f = v[b]-v[a], v[c]-v[a]
            cot = np.einsum('ij,ij->i', e, f)/np.maximum(np.linalg.norm(np.cross(e, f), axis=1), 1e-14)
            W.append((b, c, .5*np.clip(cot, .02, 8.)))
        i = np.concatenate([x[0] for x in W]); j = np.concatenate([x[1] for x in W]); w = np.concatenate([x[2] for x in W])
        A = sparse.coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), shape=(len(v),)*2).tocsr()
        self.L = sparse.diags(np.asarray(A.sum(1)).ravel())-A
        m = np.zeros(len(v))
        for k in range(3):
            np.add.at(m, t[:, k], self.tri_area/3)
        self.m = np.maximum(m, 1e-9); self.M = sparse.diags(self.m)
        self._lu = {}
        self.bvh = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)
        self.kd = cKDTree(v)
        self.n_soft = unit(self.diffuse(self.n, 14.))
        self._axes()

    def diffuse(self, f, sigma_mm, steps=2):
        """Heat flow over the skin with a Gaussian-like radius. Cannot cross a gap, because it follows the mesh."""
        if sigma_mm <= 0:
            return np.array(f, float)
        key = round(float(sigma_mm), 3), steps
        if key not in self._lu:
            tm = (sigma_mm*1e-3)**2/2./steps
            self._lu[key] = splu((self.M+tm*self.L).tocsc())
        x = np.array(f, float)
        for _ in range(steps):
            b = self.m*x if x.ndim == 1 else self.m[:, None]*x
            x = self._lu[key].solve(b)
        return x

    def _axes(self):
        """Limb centre lines measured from this body's own cross-sections (left side, used mirrored on the right)."""
        v = self.v
        def sec(axis, q, mask, w=.007):
            p = v[mask & (np.abs(v[:, axis]-q) < w)]
            return (p.min(0)+p.max(0))/2
        xs = np.arange(.15, .66, .015); c = np.array([sec(0, x, v[:, 2] > 1.30)[1:] for x in xs])
        zs = np.arange(.06, .871, .02); l = np.array([sec(2, z, (v[:, 0] > 0) & (np.abs(v[:, 0]) < .3))[:2] for z in zs])
        def fair(a):
            for _ in range(3):
                a = np.vstack([a[:1], .25*a[:-2]+.5*a[1:-1]+.25*a[2:], a[-1:]])
            return a
        c, l = fair(c), fair(l)
        self.arm_axis = lambda x: np.stack([np.interp(x, xs, c[:, 0]), np.interp(x, xs, c[:, 1])], -1)
        self.leg_axis = lambda z: np.stack([np.interp(z, zs, l[:, 0]), np.interp(z, zs, l[:, 1])], -1)

    def ray(self, o, d, dist=1.):
        h = self.bvh.ray_cast(o, d, dist)
        return None if h[0] is None else (np.array(h[0]), np.array(h[1]))

    def closest(self, p):
        h = self.bvh.find_nearest(p)
        return np.array(h[0]), np.array(h[1])

    def point(self, spec, side=1):
        """Control point on the skin. side=+1 left, -1 right (mirrored request, solved on the real right surface).
        arm x a   ray from the arm centre line: a=0 lateral (up in T-pose), 90 front, 180 medial, -90 back
        leg z a   ray from the leg centre line: a=0 front, 90 outer, 180 back, -90 inner
        fr/bk x z   straight onto the front / back;  sd y z  onto the outer side;  tp x y  from above;  pt x y z  nearest skin"""
        k, a, b, *r = spec
        S = np.array([side, 1., 1.])
        if k in ('arm', 'leg'):
            ang = np.radians(b); c = (self.arm_axis if k == 'arm' else self.leg_axis)(a)
            if k == 'arm':
                o = np.array([a, c[0], c[1]]); d = np.array([0., -np.sin(ang), np.cos(ang)])
            else:
                o = np.array([c[0], c[1], a]); d = np.array([np.sin(ang), -np.cos(ang), 0.])
            h = self.ray(o*S, d*S, .3)
        elif k in ('fr', 'bk'):
            s = -1. if k == 'fr' else 1.
            h = self.ray(np.array([a*side, s*.6, b]), np.array([0., -s, 0.]), 1.2)
        elif k == 'sd':
            h = self.ray(np.array([side*.33, a, b]), np.array([-side, 0., 0.]), .6)
        elif k == 'tp':
            h = self.ray(np.array([a*side, b, 1.7]), np.array([0., 0., -1.]), 1.)
        else:
            h = self.closest(np.array([a*side, b, r[0]]))
        if h is None:
            raise ValueError(f'control point misses the skin: {spec} side {side}')
        p, n = h
        return p, (n if k != 'pt' else n)


class Patch:
    """A muscle or fat area as a surface sheet lofted across the skin.

    u runs along the fibres from origin (0) to insertion (1). v runs across them (0..1). Every curve lists control
    points of equal v spacing; curves sit at the given u values. The sheet is laid on the real skin by ray casting."""
    NU, NV = 97, 49

    def __init__(self, body, name, curves, side=1):
        self.name, self.side = name, side
        us = np.array([c[0] for c in curves], float); V = np.linspace(0, 1, self.NV); P = []; N = []
        for _, pts in curves:
            q = [body.point(s, side) for s in pts]; p = np.array([a for a, _ in q]); n = np.array([b for _, b in q])
            if len(p) == 1:
                p = np.repeat(p, 2, 0); n = np.repeat(n, 2, 0)
            x = np.linspace(0, 1, len(p))
            P.append(PchipInterpolator(x, p)(V) if len(p) > 2 else p[0]+(p[1]-p[0])*V[:, None])
            N.append(unit(PchipInterpolator(x, n)(V) if len(p) > 2 else n[0]+(n[1]-n[0])*V[:, None]))
        U = np.linspace(0, 1, self.NU)
        G = PchipInterpolator(us, np.array(P))(U) if len(us) > 2 else np.array(P)[0]+(np.array(P)[1]-np.array(P)[0])*U[:, None, None]
        D = unit(PchipInterpolator(us, np.array(N))(U) if len(us) > 2 else np.array(N)[0]+(np.array(N)[1]-np.array(N)[0])*U[:, None, None])
        H = np.empty_like(G); HN = np.empty_like(G)
        for i in range(self.NU):
            for j in range(self.NV):
                g, d = G[i, j], D[i, j]; best = None
                for o, dd in ((g-d*.030, d), (g+d*.045, -d)):       # from inside outwards, then from outside inwards
                    h = body.ray(o, dd, .075)
                    if h is not None and np.dot(h[1], d) > .05 and (best is None or np.linalg.norm(h[0]-g) < np.linalg.norm(best[0]-g)):
                        best = h
                H[i, j], HN[i, j] = best if best is not None else body.closest(g)
        # Fair the sheet along the skin so that an outline crossing the armpit or a crease stays a clean curve.
        for _ in range(4):
            S = H.copy()
            S[1:-1, 1:-1] = .5*H[1:-1, 1:-1]+.125*(H[2:, 1:-1]+H[:-2, 1:-1]+H[1:-1, 2:]+H[1:-1, :-2])
            for e in ((slice(1, -1), 0), (slice(1, -1), -1)):
                S[e] = .5*H[e]+.25*(H[2:, e[1]]+H[:-2, e[1]])
            for e in (0, -1):
                S[e, 1:-1] = .5*H[e, 1:-1]+.25*(H[e, 2:]+H[e, :-2])
            for i in range(self.NU):
                for j in range(self.NV):
                    H[i, j], HN[i, j] = body.closest(S[i, j])
        self.G, self.N = H, HN
        self._fields(body)

    def _fields(self, b):
        """For every vertex: (u, v), distance to the outline (positive inside) and the fibre direction."""
        n = len(b.v); G = self.G; NU, NV = self.NU, self.NV
        flat = G.reshape(-1, 3); kd = cKDTree(flat)
        near, _ = kd.query(b.v, distance_upper_bound=.075); cand = np.flatnonzero(np.isfinite(near))
        d, j = kd.query(b.v[cand], k=6)
        ok = np.einsum('ijk,ik->ij', self.N.reshape(-1, 3)[j], b.n[cand]) > .12
        d2 = np.where(ok, d, 9.); jj = j[np.arange(len(cand)), d2.argmin(1)]; keep = d2.min(1) < 9.
        cand, jj, gap = cand[keep], jj[keep], d2.min(1)[keep]
        i, k = np.divmod(jj, NV)
        Gu = np.gradient(G, axis=0); Gv = np.gradient(G, axis=1)     # per grid step
        r = b.v[cand]-G[i, k]; a, c = Gu[i, k], Gv[i, k]
        aa, cc, ac = (a*a).sum(1)+1e-12, (c*c).sum(1)+1e-12, (a*c).sum(1); ra, rc = (r*a).sum(1), (r*c).sum(1)
        det = np.maximum(aa*cc-ac*ac, 1e-3*aa*cc)
        du = np.clip((ra*cc-rc*ac)/det, -60, 60); dv = np.clip((rc*aa-ra*ac)/det, -60, 60)
        ue, ve = i+du, k+dv
        inside = (ue >= 0) & (ue <= NU-1) & (ve >= 0) & (ve <= NV-1)
        inside &= gap < .0045+np.maximum(np.linalg.norm(a, axis=1), np.linalg.norm(c, axis=1))      # at a narrow tip the local axes say little about far points
        def poly(P, x):
            s0, s1 = P[:-1], P[1:]; e = s1-s0; L = np.maximum((e*e).sum(1), 1e-14); out = np.full(len(x), 9.)
            for s in range(0, len(x), 4000):
                y = x[s:s+4000, None]-s0[None]; w = np.clip((y*e).sum(2)/L, 0, 1); out[s:s+4000] = np.linalg.norm(y-w[..., None]*e, axis=2).min(1)
            return out
        x = b.v[cand]
        self.idx = cand; self.u = np.clip(ue/(NU-1), 0, 1); self.vv = np.clip(ve/(NV-1), 0, 1)
        side = np.minimum(poly(G[:, 0], x), poly(G[:, -1], x)); ends = np.minimum(poly(G[0], x), poly(G[-1], x))
        sg = np.where(inside, 1., -1.)
        self.d_side, self.d_end = side*sg, ends*sg
        self.dist = np.minimum(side, ends)*sg
        self.width = np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1)
        self.fibre = unit(Gu[i, k]-(Gu[i, k]*b.n[cand]).sum(1, keepdims=True)*b.n[cand])
        self.nv = n

    def member(self, out_mm=9., in_mm=9.):
        """Soft membership: 0 outside, 1 inside, 0.5 near the outline when both widths match."""
        w = np.zeros(self.nv); w[self.idx] = smooth((self.dist*1e3+out_mm)/(out_mm+in_mm)); return w

    def full(self, a, fill=0.):
        w = np.full(self.nv, fill, float); w[self.idx] = a; return w

    def outline(self):
        G = self.G
        return np.concatenate([G[0], G[:, -1], G[-1, ::-1], G[::-1, 0]])

    def fibres(self, k=7):
        return [self.G[:, j] for j in np.linspace(2, self.NV-3, k).astype(int)]
