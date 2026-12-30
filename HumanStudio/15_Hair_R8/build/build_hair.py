"""python build/build_hair.py HEAD.npz [styles] : makes data/roots.npz and data/<style>.npz. HEAD.npz: head and body of the start figure, written by build/read_head.py. Needs numpy, scipy, numba.
In a style file: leading strands, three partners for every strand of the full head, about 240 guides for the movement with four shares for every leading strand."""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
from hair import styles as S                                                               # noqa: E402
from hair.head import Head, smooth                                                                 # noqa: E402

STRANDS, GUIDES = 90000, 260


def partners(root, lead, zone, lead_zone, k=3):
    """Nearest leading strands of every root within its own zone."""
    d, i = cKDTree(np.c_[lead, lead_zone*.3]).query(np.c_[root, zone*.3], k=k, workers=-1); w = 1/(d+4e-4)**2; return i, w/w.sum(1, keepdims=True)


def guides(P, zone, count=GUIDES, seed=3):
    """Strands that stand for the others in the movement, and three of them with shares for every leading strand."""
    k = P.shape[1]; at = [int(q*(k-1)) for q in (0, .35, .7, 1.)]; f = np.concatenate([P[:, j]*w for j, w in zip(at, (1.2, 1., 1., .7))]+[zone[:, None]*.4], 1); c, l = kmeans2(f, count, minit='++', seed=seed, iter=15); g = np.unique(cKDTree(f).query(c)[1]); d, j = cKDTree(f[g]).query(f, k=3); d = np.where(zone[g][j] == zone[:, None], d, 9.); w = 1/(d+3e-3)**2; return g, j, w/w.sum(1, keepdims=True)


def calm(P, zone, tied):
    """A single strand that ran off on its own way takes the way of its neighbour."""
    d, i = cKDTree(np.c_[P[:, 0], zone*.3]).query(np.c_[P[:, 0], zone*.3], k=9); far = np.linalg.norm(P[:, -1]-np.median(P[i[:, 1:], -1], axis=1), axis=1); odd = far > np.maximum(.055, 3*np.median(np.linalg.norm(P[i[:, 1:], -1]-np.median(P[i[:, 1:], -1], axis=1)[:, None], axis=2), axis=1)); odd &= tied == 0; Q = P.copy()
    for a in np.flatnonzero(odd):
        b = next((x for x in i[a, 1:] if not odd[x]), None)
        if b is not None:
            Q[a] = P[b]-P[b, :1]+P[a, :1]
    return Q, int(odd.sum())


def main():
    z = np.load(sys.argv[1]); ok = np.isin(z['face_m'], (0, 7)); H = Head((z['face_v'], z['face_t'][ok]), (z['body_v'], z['body_t']), Path(sys.argv[1]).with_name('grid.npz')); out = HERE/'data'; names = sys.argv[2:] or list(S.STYLES); B = z['bone']; bone = lambda p: (p-B[:3, 3])@B[:3, :3]
    root, _, edge, tri, share = H.roots(STRANDS, seed=5, soft=.010); t = H.t[tri]; paint = smooth(H.edge_v, -.002, .012)*(H.v[:, 2] > 1.53); near = np.zeros(len(H.v)); np.maximum.at(near, H.t.ravel(), np.repeat(H._outside()*1., 3)); paint *= near          # ears stay free
    np.savez_compressed(out/'roots.npz', root=bone(root).astype(np.float32), corner=t.astype(np.uint16), share=(share*65535).round().astype(np.uint16), thin=(smooth(edge, -.002, .014)*255).round().astype(np.uint8), bone=B, paint=np.flatnonzero(paint > .003).astype(np.uint16), painted=(paint[paint > .003]*255).round().astype(np.uint8))
    for n in names:
        t0 = time.time(); q = S.STYLES[n](H); P = q.lead; a = P[:, 0]; lz, rz = q.zone(a), q.zone(root); tied = q.more.get('tied', 0)*(np.abs(lz) == 1); P, odd = calm(P, lz, tied); i, w = partners(root, a, rz, lz); w[tied[i[:, 0]] > 0] = 1, 0, 0; g, j, v = guides(P, lz); far = H.far(P[g].reshape(-1, 3))[0].reshape(len(g), -1); L = bone(P); lo, hi = L.min((0, 1)), L.max((0, 1))
        spec = dict(name=n, title=q.title, look=q.look, ties=[dict(at=bone(np.array(c, float)[None])[0].tolist(), axis=(np.array(x, float)/np.linalg.norm(x)@B[:3, :3]).tolist(), ring=float(r), thick=float(h)) for c, x, r, h in q.ties], **{k: float(x) for k, x in q.more.items()})
        np.savez_compressed(out/f'{n}.npz', spec=json.dumps(spec), low=lo, high=hi, lead=((L-lo)/(hi-lo)*65535).round().astype(np.uint16), lock=q.locks(P).astype(np.uint16), tied=tied.astype(np.float16), near=i.astype(np.uint16), share=(w[:, :2]*255).round().astype(np.uint8), guide=g.astype(np.uint16), far=far.astype(np.float16), by=j.astype(np.uint16), much=v.astype(np.float16)); print('HAIR', n, q.title, len(P), 'leading strands', odd, 'put right', len(g), 'guides', round((out/f'{n}.npz').stat().st_size/1e6, 2), 'MB', round(time.time()-t0, 1), 's', flush=True)


if __name__ == '__main__':
    main()
