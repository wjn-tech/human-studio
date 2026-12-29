"""How clothes go along with the body. NumPy only.

Every garment has a few hundred to three thousand carrier points ("nodes"). A node knows nine points of the skin, their shares, and two sets of numbers that tell from these points alone how the patch of skin
below has turned and stretched. So a node keeps its place over the skin on every figure and in every pose. The fine mesh goes along with nine nodes in exactly the same way. Cloth simulation moves the nodes only.
Hard pieces: all nodes of the piece share the same nine points of the skin, so the piece turns and grows as a whole and is never bent."""
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1]/'data'
K = 9


def unit(a):
    return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def gradients(p, w):
    """p: (n, K, 3) places, w: (n, K) shares -> the two sets of numbers. Their sums with the places give two directions along the patch."""
    w = .4*w+.6*w.sum(1, keepdims=True)/w.shape[1]*(w > 0); w = w/w.sum(1, keepdims=True); c = np.einsum('nk,nka->na', w, p); q = p-c[:, None]; C = np.einsum('nk,nka,nkb->nab', w, q, q); _, V = np.linalg.eigh(C); U1, U2 = V[:, :, 2], V[:, :, 1]; x = np.stack([np.einsum('nka,na->nk', q, U) for U in (U1, U2)], 2); S = np.einsum('nk,nki,nkj->nij', w, x, x); S += np.eye(2)*(np.trace(S, axis1=1, axis2=2)*2e-3+1e-12)[:, None, None]; g = np.linalg.solve(S, (x*w[:, :, None]).transpose(0, 2, 1)); return g[:, 0], g[:, 1]


def frames(p, w, a, b):
    """(middle, 3 x 3 directions as rows, size of the patch) of every point."""
    c, s, t = (np.einsum('nk,nka->na', k, p) for k in (w, a, b)); n = np.cross(s, t); l = np.linalg.norm(n, axis=1); n = n/np.maximum(l, 1e-12)[:, None]; x = unit(s); return c, np.stack([x, np.cross(n, x), n], 1), np.sqrt(l)


class Follow:
    """Points that go along with other points. index, share, a, b: (n, K); off: (n, 3) in the directions of the patch; size: size of the patch when it was made; grow: 1 where the offset grows with the patch (hard pieces)."""
    def __init__(s, index, share, a, b, off, size, grow):
        s.index, s.share, s.a, s.b, s.off, s.size, s.grow = index.astype(int), share.astype(float), a.astype(float), b.astype(float), off.astype(float), size.astype(float), grow.astype(float)

    @classmethod
    def bind(cls, x, points, index, share, grow=None):
        p = points[index]; a, b = gradients(p, share); c, F, l = frames(p, share, a, b); return cls(index, share, a, b, np.einsum('nij,nj->ni', F, x-c), l, np.zeros(len(x)) if grow is None else grow)

    def __call__(s, points, only=None):
        i = slice(None) if only is None else only; c, F, l = frames(points[s.index[i]], s.share[i], s.a[i], s.b[i]); g = s.grow[i]; k = 1+g*(np.clip(l/s.size[i], .6, 1.8)-1); return c+np.einsum('nij,ni->nj', F, s.off[i]*k[:, None])

    def pack(s, name):
        return {f'{name}.{k}': getattr(s, k).astype(np.int32 if k == 'index' else np.float32) for k in ('index', 'share', 'a', 'b', 'off', 'size', 'grow')}

    @classmethod
    def load(cls, z, name):
        return cls(*(z[f'{name}.{k}'] for k in ('index', 'share', 'a', 'b', 'off', 'size', 'grow')))


def normals(v, t):
    n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); return unit(np.stack([sum(np.bincount(t[:, k], n[:, a], len(v)) for k in range(3)) for a in range(3)], 1))


class Outfit:
    """One outfit from data/<name>.npz. nodes go along with the skin, the mesh goes along with the nodes."""
    def __init__(s, name, data=None):
        s.name = name
        with np.load((Path(data) if data else DATA)/f'{name}.npz', allow_pickle=False) as z:
            s.z = {k: z[k] for k in z.files}
        z = s.z; s.spec = json.loads(str(z['spec'])); s.on_skin, s.on_nodes = Follow.load(z, 'skin'), Follow.load(z, 'nodes'); s.tri, s.uv, s.piece, s.cluster, s.hold, s.kind, s.pair, s.gap, s.under, s.under_to, s.under_by = (z[k] for k in ('tri', 'uv', 'piece', 'cluster', 'hold', 'kind', 'pair', 'gap', 'under', 'under_to', 'under_by')); s.n, s.m = len(s.cluster), len(s.piece)

    def nodes(s, skin): return s.on_skin(skin)

    def mesh(s, nodes, skin=None, normal=None, turns=2):
        """The fine mesh. skin and normal: keep it outside the body."""
        x = s.on_nodes(nodes)
        if skin is not None:
            for _ in range(turns):
                x = x+s.push(x, skin, normal)
        return x

    def push(s, x, skin, normal):
        """What is missing to the least distance from the nearest place of the skin."""
        i = s.pair.astype(int); k = i >= 0; d = np.zeros(len(x)); n = normal[np.maximum(i, 0)]; d[k] = np.maximum(s.gap[k]-((x-skin[np.maximum(i, 0)])*n).sum(1)[k], 0); return n*np.minimum(d, .03)[:, None]


def names(data=None):
    return [p.stem for p in sorted((Path(data) if data else DATA).glob('*.npz'))]
