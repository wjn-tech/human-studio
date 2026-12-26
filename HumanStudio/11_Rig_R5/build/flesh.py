"""How flesh gives way at a joint: a quasi-static solver on small cubes, used only to compute corrective shapes. NumPy and SciPy.
The body around the joint is filled with cubes. Cubes near a bone follow that bone, cubes at the border follow the plain skinning, all others keep their
shape and their volume as well as they can (projective dynamics: as-rigid-as-possible plus volume). Flesh of the two sides does not pass
through the plane that halves the joint."""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

TETS = np.array([[0, 1, 3, 7], [0, 3, 2, 7], [0, 2, 6, 7], [0, 6, 4, 7], [0, 4, 5, 7], [0, 5, 1, 7]])                     # corners numbered x + 2y + 4z


def inside(v, t, org, h, n):
    """Which cube centres lie in the closed part of the skin: count crossings along x."""
    out = np.zeros(n, bool); c = v[t]; ys = org[1]+(np.arange(n[1])+.5)*h; zs = org[2]+(np.arange(n[2])+.5)*h
    for k, z in enumerate(zs+1e-7):
        s = c[(c[:, :, 2].min(1) < z) & (c[:, :, 2].max(1) >= z)]
        if not len(s):
            continue
        P = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            za, zb = s[:, a, 2], s[:, b, 2]; f = np.where(zb != za, (z-za)/np.where(zb == za, 1, zb-za), -1); hit = (za > z) != (zb > z); P.append(np.where(hit[:, None], s[:, a]+(s[:, b]-s[:, a])*f[:, None], np.nan))
        P = np.array(P); ok = ~np.isnan(P[:, :, 0]); i = np.argsort(~ok, axis=0, kind='stable')[:2]; A, B = np.take_along_axis(P, i[0][None, :, None], 0)[0], np.take_along_axis(P, i[1][None, :, None], 0)[0]
        for j, y in enumerate(ys+1e-7):
            m = (A[:, 1] > y) != (B[:, 1] > y)
            if m.any():
                x = np.sort(A[m, 0]+(B[m, 0]-A[m, 0])*(y-A[m, 1])/(B[m, 1]-A[m, 1])); out[:, j, k] = np.searchsorted(x, org[0]+(np.arange(n[0])+.5)*h) % 2 == 1
    return out


class Block:
    def __init__(self, v, t, centre, reach, h, keep=None):
        """reach: half size of the box in metres. keep(points) -> bool limits it, for example to one leg."""
        lo = np.asarray(centre)-reach; n = tuple(np.ceil(2*np.asarray(reach)/h).astype(int)); C = inside(v, t, lo, h, n); near = np.all((v > lo+h) & (v < lo+np.array(n)*h-h), axis=1)
        if keep is not None:
            near &= keep(v); g = np.stack(np.meshgrid(*[lo[i]+(np.arange(n[i])+.5)*h for i in range(3)], indexing='ij'), -1); C &= keep(g.reshape(-1, 3)).reshape(n)
        ij = np.floor((v[near]-lo)/h).astype(int); C[ij[:, 0], ij[:, 1], ij[:, 2]] = True; cells = np.argwhere(C); off = np.array([[a, b, c] for c in (0, 1) for b in (0, 1) for a in (0, 1)]); q = (cells[:, None]+off).reshape(-1, 3); key = q[:, 0]*100003+q[:, 1]*317+q[:, 2]; u, first, inv = np.unique(key, return_index=True, return_inverse=True)
        self.x = lo+q[first]*h; self.cells = inv.reshape(-1, 8); self.skin = np.flatnonzero(near); look = {tuple(c): i for i, c in enumerate(cells.tolist())}; self.at = np.array([look[tuple(c)] for c in ij.tolist()]); f = (v[near]-lo)/h-ij; self.mix = np.prod(np.where(off[None] == 1, f[:, None], 1-f[:, None]), axis=2)
        self.lo, self.hi, self.h = lo, lo+np.array(n)*h, h; self.tet = self.cells[:, TETS].reshape(-1, 4); D = self.x[self.tet[:, 1:]]-self.x[self.tet[:, :1]]; self.inv = np.linalg.inv(np.swapaxes(D, 1, 2)); G = np.zeros((len(self.tet), 4, 3)); G[:, 1:] = self.inv; G[:, 0] = -self.inv.sum(1); self.G = G
        k = len(self.tet); r = np.repeat(np.arange(3*k), 4); c = np.repeat(self.tet, 3, axis=0).ravel(); self.S = sp.csr_matrix((np.swapaxes(G, 1, 2).reshape(-1, 4).ravel(), (r, c)), shape=(3*k, len(self.x))); self.vol = h**3/6

    def solve(self, start, hold, target, sides=None, rounds=70, bulk=4.):
        """hold: weight per node (0 = free) towards target. sides: (sign per node, point, normal) for the halving plane. Returns the nodes."""
        n = len(self.x); s = self.S; w = 1.+bulk; con = np.where(sides[0] != 0, .35, 0.) if sides else np.zeros(n); A = (s.T@s)*w+sp.diags(hold*1.+con*w/self.h**2+1e-9); lu = splu(A.tocsc()); x = start.copy(); old = x
        for it in range(rounds):
            F = (s@x).reshape(-1, 3, 3).swapaxes(1, 2); U, S_, Vt = np.linalg.svd(F); neg = np.linalg.det(U@Vt) < 0; S1 = S_.copy(); S1[neg, 2] *= -1; U1 = U.copy(); U1[neg, :, 2] *= -1; R = U1@Vt; d = np.maximum(S1, .15)
            for _ in range(4):                                       # closest stretches with product 1
                e = np.prod(d, 1)-1; g = np.stack([d[:, 1]*d[:, 2], d[:, 0]*d[:, 2], d[:, 0]*d[:, 1]], 1); d = np.maximum(d-(e/np.maximum((g*g).sum(1), 1e-6))[:, None]*g, .1)
            V = (U1*d[:, None])@Vt; B = ((R+bulk*V)/w).swapaxes(1, 2).reshape(-1, 3); y = x
            if sides:
                q = ((x-sides[1])@sides[2])*sides[0]; y = x+np.where(q < 0, -q, 0.)[:, None]*sides[0][:, None]*sides[2]
            new = lu.solve(np.asarray(s.T@(B*w))+hold[:, None]*target+(con*w/self.h**2)[:, None]*y); step = new-x; x, old = new+(.55*(x-old) if it > 3 and it < rounds-12 else 0), x
            if np.abs(step).max() < 2e-5:
                break
        return x

    def to_skin(self, x):
        return (self.mix[:, :, None]*x[self.cells[self.at]]).sum(1)
