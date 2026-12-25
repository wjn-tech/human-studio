"""A small optional repair of a fault that was already in the approved body: a spike at the right side of the chest.
Only positions move, inside one small patch. The approved body stays the default until the owner decides."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
FOLD_DEG = 45.                  # an edge folded more than this between two skin triangles counts as a fault


def folds(v, t):
    fn = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); A = np.linalg.norm(fn, axis=1); fn /= np.maximum(A, 1e-14)[:, None]
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); f = np.tile(np.arange(len(t)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]
    k = np.flatnonzero((e[1:] == e[:-1]).all(1)); a = np.degrees(np.arccos(np.clip((fn[f[k]]*fn[f[k+1]]).sum(1), -1, 1))); return e[k], a


def skip(v):
    """Places where sharp folds are part of the form: hands, feet, navel, groin, gluteal fold, breast fold, neck rim."""
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    return (x > .60) | (z < .098) | ((x < .02) & (np.abs(z-1.10) < .03) & (y < 0)) | ((x < .06) & (z > .82) & (z < .97)) | (z > 1.47)


def place(v):
    """Right side of the chest only. Tried and not offered: armpits and spine (surface looked worse) and the right ankle (folds gone, but a corner
    in the outline, with patches from 13 to 36 mm; the fault goes on into the foot and needs sculpting by hand)."""
    x, y, z = v.T; return (x < -.09) & (y < 0) & (z > 1.24) & (z < 1.31)


def repair_shapes(b, reach_mm=13.):
    v, t, n = b.v, b.t, len(b.v); e, a = folds(v, t); s = skip(v); L = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); k = (a > FOLD_DEG) & ~s[e].any(1) & place(v)[e].all(1) & (L > .0008); seed = np.unique(e[k])
    d, j = cKDTree(v[seed]).query(v); free = (d < reach_mm*1e-3) & ~s & ((b.n_soft*b.n_soft[seed][j]).sum(1) > .2)
    adj = sparse.coo_matrix((np.ones(3*len(t)), (t.ravel(), np.roll(t, 1, 1).ravel())), (n, n)).tocsr(); adj = ((adj+adj.T) > 0).astype(float); U = sparse.diags(np.asarray(adj.sum(1)).ravel())-adj
    D = sparse.diags(1/np.asarray(adj.sum(1)).ravel())@U; Q = (D.T@D).tocsr(); i = np.flatnonzero(free); o = np.flatnonzero(~free)
    x = np.stack([spsolve(Q[i][:, i].tocsc(), -(Q[i][:, o]@v[o, j])) for j in range(3)], 1)         # smoothest patch that joins the untouched skin around it
    mv = np.zeros((n, 3)); mv[i] = x-v[i]
    c, lab = connected_components(adj[i][:, i], directed=False); spots = []
    for j in range(c):
        m = i[lab == j]; m0 = m[np.isin(m, seed)]; g = np.linalg.norm(mv[m], axis=1)
        if len(m0) == 0:
            mv[m] = 0; continue
        spots.append(dict(at=[round(float(q), 3) for q in v[m0].mean(0)], vertices=int(len(m)), largest_move_mm=round(float(g.max()*1e3), 2)))
    out = {}
    for sg, s_ in ((1, 'l'), (-1, 'r')):
        k = np.flatnonzero((np.linalg.norm(mv, axis=1) > 1e-6) & (v[:, 0]*sg >= (0 if sg > 0 else 1e-12))); k = k[~np.isin(k, b.rim)]; out[s_] = dict(i=k, d=mv[k])
    return spots, out
