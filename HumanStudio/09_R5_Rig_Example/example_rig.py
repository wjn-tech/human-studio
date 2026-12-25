"""The owner's example skeleton on the project body: plain linear skinning, no corrective shapes. NumPy only.
For looking at static shapes in a natural pose. It is a reference for R5, not the project's final skeleton.

    from example_rig import Rig
    rig = Rig(); posed = rig.skin(vertices, rig.POSES['standing'])

Angles are degrees about the world axes in the rest pose (T-pose, Z up, facing -Y). Data: Example_Skeleton_AccuRIG.npz, made by the owner
with AccuRIG 1.10 on the default body of 2026-12-25; bones and weights belong to vertex numbers, so they fit every tissue setting."""
from pathlib import Path
import numpy as np


def turn(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]; R = np.eye(3); R[i, i] = R[j, j] = c; R[i, j], R[j, i] = -s, s; return R


def both(d):
    """Mirror every L_ entry to the right side."""
    out = {}
    for k, r in d.items():
        out[k] = r
        if k.startswith('L_'):
            out['R_'+k[2:]] = [(a, x if a == 'x' else -x) for a, x in r]
    return out


class Rig:
    POSES = {'rest': {}, 'standing': both({'L_Clavicle': [('y', 7)], 'L_Upperarm': [('y', 63), ('x', 4)], 'L_Forearm': [('x', -10), ('y', 6)], 'L_Thigh': [('y', 1.5)]}),
             'arms half down': both({'L_Clavicle': [('y', 4)], 'L_Upperarm': [('y', 38)]}), 'one knee up': {'L_Thigh': [('x', -100)], 'L_Calf': [('x', 120)], 'R_Upperarm': [('y', -60)], 'L_Upperarm': [('y', 60)]},
             'sitting': both({'L_Thigh': [('x', -90)], 'L_Calf': [('x', 90)], 'L_Upperarm': [('y', 55)]}), 'turn': both({'Waist': [('z', 15)], 'Spine01': [('z', 15)], 'Spine02': [('z', 12)], 'L_Upperarm': [('y', 55)]})}

    def __init__(self, path=None):
        with np.load(path or Path(__file__).with_name('Example_Skeleton_AccuRIG.npz'), allow_pickle=False) as d:
            self.names = [str(n) for n in d['names']]; self.parent, self.head, self.tail = d['parent'], d['head'], d['tail']; self.bone, self.weight = d['bone'].astype(int), d['weight'].astype(float)
        self.row = {n: i for i, n in enumerate(self.names)}; self.prefix = 'CC_Base_'

    def matrices(self, pose):
        L = np.tile(np.eye(4), (len(self.names), 1, 1)); G = [None]*len(L)
        for k, moves in pose.items():
            i = self.row[self.prefix+k]; R = np.eye(3)
            for axis, deg in moves:
                R = turn(axis, deg)@R
            L[i, :3, :3] = R; L[i, :3, 3] = self.head[i]-R@self.head[i]
        def world(i):
            if G[i] is None:
                G[i] = L[i] if self.parent[i] < 0 else world(self.parent[i])@L[i]
            return G[i]
        return np.array([world(i) for i in range(len(L))])

    def skin(self, v, pose, bone=None, weight=None):
        """v in the rest pose -> posed. bone, weight: other bindings, default the body's own."""
        M = self.matrices(pose)[:, :3]; b, w = (self.bone, self.weight) if bone is None else (bone, weight); T = np.einsum('vk,vkij->vij', w, M[b]); return np.einsum('vij,vj->vi', T, np.c_[v, np.ones(len(v))])

    def dense(self):
        W = np.zeros((len(self.bone), len(self.names))); np.add.at(W, (np.arange(len(W))[:, None], self.bone), self.weight); return W
