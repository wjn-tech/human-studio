"""Skeleton, skinning and corrective shapes. NumPy only.

    from rig.core import Rig
    rig = Rig(); rest = rig.rest(frame_body, eyes)        # joints for this body. frame_body: made without muscle and fat
    M = rig.pose(rest, {'LeftUpperArm': (0, 60, 0)})        # degrees about the world axes in the T-pose, order x, y, z
    v = rig.skin(body, M)"""
import json
from pathlib import Path
import numpy as np

CHAIN = {('Hips', 'Spine'), ('Spine', 'Chest'), ('Chest', 'UpperChest'), ('UpperChest', 'Neck'), ('Neck', 'Head'), ('Shoulder', 'UpperArm'), ('UpperArm', 'LowerArm'), ('LowerArm', 'Hand'), ('UpperLeg', 'LowerLeg'), ('LowerLeg', 'Foot'), ('Foot', 'Toes')}
DATA = Path(__file__).resolve().parents[1]/'data'


def turn(r):
    """Rotation matrix from degrees (x, y, z about the fixed axes, applied in that order)."""
    a, b, c = np.radians(r); cx, sx, cy, sy, cz, sz = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])@np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def twist_of(R, axis):
    """The part of R that turns about this axis, as an angle in radians (swing-twist split)."""
    w = np.sqrt(max(0., 1+np.trace(R)))/2; v = np.array([R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]])/(4*w) if w > 1e-6 else axis; return 2*np.arctan2(float(v@axis), w)


def about(axis, a):
    x, y, z = axis; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K


class Rig:
    def __init__(self, data=None):
        d = Path(data) if data else DATA; self.spec = json.loads((d/'Rig_R5.json').read_text()); self.names = [b['name'] for b in self.spec['bones']]; self.row = {n: i for i, n in enumerate(self.names)}; self.parent = [self.row[b['parent']] if b['parent'] else -1 for b in self.spec['bones']]
        with np.load(d/'Rig_R5.npz', allow_pickle=False) as z:
            self.bone, self.weight, self.rv, self.rw, self.rs, self.ro = z['bone'].astype(int), z['weight'].astype(float), z['rule_vertex'].astype(int), z['rule_weight'], z['rule_start'], z['rule_offset']

    def rest(self, v, eyes=None):
        """(joints, ends) of this body. eyes: centres of the left and right eyeball, for the joined head."""
        J, E = np.zeros((len(self.names), 3)), np.zeros((len(self.names), 3))
        for k, (n, kind) in enumerate(self.spec['rules']):
            a, b = self.rs[k], self.rs[k+1]; (J if kind == 'joint' else E)[self.row[n]] = self.rw[a:b]@v[self.rv[a:b]]+self.ro[k]
        for s, e in zip(('Left', 'Right'), eyes if eyes is not None else (J[self.row['Head']]+(.03, -.07, .08), J[self.row['Head']]+(-.03, -.07, .08))):
            i = self.row[s+'Eye']; J[i] = e; E[i] = np.asarray(e)+(0, -.03, 0)
        for i, p in enumerate(self.parent):                         # a bone ends where the next one of its chain begins
            s = next((q for q in ('Left', 'Right') if self.names[i].startswith(q)), ''); a, b = self.names[p][len(s):] if s and p >= 0 and self.names[p].startswith(s) else self.names[p] if p >= 0 else '', self.names[i][len(s):]
            if (a, b) in CHAIN or (p >= 0 and any(f in a and f in b for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Little'))):
                E[p] = J[i]
        return J, E

    def pose(self, rest, angles, root=(0., 0., 0.)):
        """World matrices (3 x 4) that move the rest body into the pose. angles: degrees about the world axes of the T-pose, relative to the parent. A 3 x 4 matrix is a turn with a shift of the joint."""
        J, E = rest; L = [np.eye(3)]*len(J); S = {}
        for n, r in angles.items():
            r = turn(r) if not isinstance(r, np.ndarray) or r.ndim == 1 else r; L[self.row[n]] = r[:, :3]
            if r.shape[1] == 4:
                S[self.row[n]] = r[:, 3]
        for i, n in enumerate(self.names):
            s = next((q for q in ('Left', 'Right') if n.startswith(q)), ''); kind = self.spec['twist'].get(n[len(s):])
            if kind == 'cancel':                                    # upper arm, thigh: this part swings with the limb but does not turn about it
                p = self.parent[i]; a = E[p]-J[p]; a = a/np.linalg.norm(a); L[i] = about(a, -twist_of(L[p], a))
            elif kind:                                              # forearm: this part turns with the hand
                h = self.row[s+kind]; f = lambda k: (E[k]-J[k])/np.linalg.norm(E[k]-J[k]); L[i] = about(f(i), .75*twist_of(L[h], f(h)))
        self.local = L; G = []
        for i, p in enumerate(self.parent):
            R, o = L[i], J[i]; M = np.c_[R, o-R@o+S.get(i, 0.)]
            if p >= 0:
                M = np.c_[G[p][:, :3]@M[:, :3], G[p][:, :3]@M[:, 3]+G[p][:, 3]]
            else:
                M[:, 3] += root
            G.append(M)
        return np.array(G)

    def skin(self, v, M, bone=None, weight=None):
        b, w = (self.bone, self.weight) if bone is None else (bone, weight); T = np.einsum('vk,vkij->vij', w, M[b]); return np.einsum('vij,vj->vi', T[:, :, :3], v)+T[:, :, 3]


def both(d):
    """Mirror every 'L.' entry: 'L.UpperArm' gives LeftUpperArm and, with y and z turned round, RightUpperArm."""
    out = {}
    for k, (x, y, z) in d.items():
        if k.startswith('L.'):
            out['Left'+k[2:]] = (x, y, z); out['Right'+k[2:]] = (x, -y, -z)
        else:
            out[k] = (x, y, z)
    return out


def left(d):
    return {k.replace('L.', 'Left').replace('R.', 'Right'): v for k, v in d.items()}


# ---- corrective shapes: how far each key pose is reached -------------------------------------------------------------------
PATHS = {'UpperLeg': (('hip_45', 'hip_95'), ('hip_back',), ('hip_side',)), 'LowerLeg': (('knee_65', 'knee_130'),), 'LowerArm': (('elbow_70', 'elbow_135'),), 'UpperArm': (('arm_down',), ('arm_up',), ('arm_front',))}
KEY_ANGLES = {'hip_45': (-45, 0, 0), 'hip_95': (-95, 0, 0), 'hip_back': (25, 0, 0), 'hip_side': (0, -40, 0), 'knee_65': (65, 0, 0), 'knee_130': (130, 0, 0), 'elbow_70': (0, 0, -70), 'elbow_135': (0, 0, -135), 'arm_down': (0, 72, 0), 'arm_up': (0, -60, 0), 'arm_front': (0, 0, -80)}     # left side, degrees


def path_direction(axis, angles):
    """Direction (unit, across the bone) in which the bone tip leaves the T-pose on the way to this key pose, and the angle reached there."""
    d = turn(angles)@axis; c = float(np.clip(d@axis, -1, 1)); t = d-c*axis; return t/np.linalg.norm(t), np.arccos(c)


def hat(x, knots, k):
    """Straight up from the knot before to 1 at knot k, straight down to the next one. The last one stays at 1.15 at most."""
    a = [0., *knots]; i = k+1
    if x <= a[i]:
        return max(0., (x-a[i-1])/(a[i]-a[i-1]))
    return max(0., 1-(x-a[i])/(a[i+1]-a[i])) if i+1 < len(a) else min(1.15, x/a[i])


def key_weights(rig, rest, L):
    """{(key, side): weight} from the local turns L of the limbs."""
    J, E = rest; out = {}
    for bone, paths in PATHS.items():
        for s, m in (('Left', 1), ('Right', -1)):
            i = rig.row[s+bone]; a = E[i]-J[i]; a = a/np.linalg.norm(a); d = L[i]@a; c = float(np.clip(d@a, -1, 1)); t = d-c*a; n = np.linalg.norm(t); u = np.arccos(c)*t/n if n > 1e-9 else np.zeros(3)
            for keys in paths:
                f = [path_direction(a, (r[0], m*r[1], m*r[2])) for r in (KEY_ANGLES[k] for k in keys)]; x = float(u@f[0][0])
                for k, key in enumerate(keys):
                    w = hat(x, [q[1] for q in f], k)
                    if w > 1e-6:
                        out[key, s] = w
    if getattr(rig, 'arch', False):                                  # the foot bends in the middle when she stands in a heel, see motion.arch
        out['shoe', 'Left'] = out['shoe', 'Right'] = 1.
    return out


class Flesh:
    """The corrective shapes of data/Pose_Shapes_R5.npz."""
    def __init__(self, data=None):
        with np.load((Path(data) if data else DATA)/'Pose_Shapes_R5.npz', allow_pickle=False) as z:
            self.shape = {tuple(k[:-2].rsplit('_', 1)): (z[k].astype(int), z[k[:-2]+'.d'].astype(float)) for k in z.files if k.endswith('.i')}

    def add(self, v, weights):
        q = np.array(v, float)
        for k, w in weights.items():
            if k in self.shape:
                i, d = self.shape[k]; q[i] += w*d
        return q
