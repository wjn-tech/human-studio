"""The skin as the clothes need it: only the points they lie on, in every pose of a movement, without asking Blender. NumPy only.
Points 0 .. body-1 are the body mesh, after them come the points of the head mesh."""
import numpy as np

from .fit import normals, unit


class Skin:
    def __init__(s, rig, flesh, body, head, body_tri, head_tri, need, soft=None, head_bone=None, head_weight=None):
        """body, head: places in the T-pose for this figure. need: point numbers. soft: fitted soft tissue solver (soft.flesh.Whole) or None."""
        s.rig, s.flesh, s.soft = rig, flesh, soft; nb = len(body); s.need = np.asarray(need, int); s.b = s.need[s.need < nb]; h = s.need[s.need >= nb]-nb; n = np.r_[normals(body, body_tri), normals(head, head_tri)]; s.n = n[s.need]; s.v = np.r_[body, head][s.need].astype(float); s.k = len(s.b); i = rig.row['Head']
        s.bone = np.r_[rig.bone[s.b], np.full((len(h), rig.bone.shape[1]), i) if head_bone is None else head_bone[h]]; w = np.zeros((len(h), rig.weight.shape[1])); w[:, 0] = 1; s.weight = np.r_[rig.weight[s.b], w if head_weight is None else head_weight[h]]; back = np.full(nb, -1); back[s.b] = np.arange(s.k); s.shape = {}
        for k, (q, d) in flesh.shape.items():
            m = back[q] >= 0; s.shape[k] = back[q][m], d[m]
        kind = np.array([0 if not any(q in n for q in ('Arm', 'Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little')) else 1 if n.startswith('Left') else 2 for n in rig.names]); s.limb = kind[s.bone[np.arange(len(s.bone)), s.weight.argmax(1)]]          # 0 trunk, legs, head  1 left arm  2 right arm
        s.spread = None
        if soft is not None:
            z = soft.z; at = np.full(nb, -1); at[z['skin_vertex'].astype(int)] = np.arange(len(z['skin_vertex'])); r = at[s.b]; m = r >= 0; s.spread = np.flatnonzero(m), z['spread_node'][r[m]].astype(int), z['spread_weight'][r[m]].astype(float)

    def __call__(s, M, weights, swing=None):
        """(places, directions) of the needed points. M: bones, weights: corrective shapes, swing: movement of the soft tissue nodes."""
        v = s.v.copy()
        for k, w in weights.items():
            i, d = s.shape[k]; v[i] += w*d
        T = np.einsum('vk,vkij->vij', s.weight, M[s.bone]); p = np.einsum('vij,vj->vi', T[:, :, :3], v)+T[:, :, 3]; n = unit(np.einsum('vij,vj->vi', T[:, :, :3], s.n))
        if swing is not None and s.spread is not None:
            i, a, w = s.spread; p[i] += np.einsum('vk,vka->va', w, swing[a])
        return p, n


def thin(v, size=.014, first=0):
    """Numbers of points about `size` apart: one from every cell."""
    k = np.floor(v/size).astype(np.int64); _, i = np.unique(k[:, 0]*73856093 ^ k[:, 1]*19349663 ^ k[:, 2]*83492791, return_index=True); return np.sort(i)+first
