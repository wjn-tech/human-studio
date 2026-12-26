"""Corrective shapes for bent joints.   python build/build_psd.py [names]     needs SciPy, a few minutes. Writes data/Pose_Shapes_R5.npz and .json
Each shape: the plain skinning of the model figure in one key pose, the same pose with flesh (build/flesh.py), and the difference taken back to the T-pose."""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(HERE/'build'), str(ROOT/'08_R4_Tissue')]; sys.dont_write_bytecode = True
from flesh import Block                                                                    # noqa: E402
from rig.core import Rig, turn                                                             # noqa: E402
from tissue.layer import load                                                              # noqa: E402

smooth = lambda x: (lambda t: t*t*(3-2*t))(np.clip(x, 0, 1))
# name: moving bone, angles (left side), joint, half size of the box, cube, radius where the shape fades out
KEYS = {'hip_45': ('UpperLeg', (-45, 0, 0), (.13, .16, .17), .0085, .155), 'hip_95': ('UpperLeg', (-95, 0, 0), (.13, .16, .17), .0085, .155), 'hip_back': ('UpperLeg', (25, 0, 0), (.13, .16, .17), .0085, .155), 'hip_side': ('UpperLeg', (0, -40, 0), (.13, .16, .17), .0085, .155),
        'knee_65': ('LowerLeg', (65, 0, 0), (.085, .10, .15), .0065, .13), 'knee_130': ('LowerLeg', (130, 0, 0), (.085, .10, .15), .0065, .13), 'elbow_70': ('LowerArm', (0, 0, -70), (.12, .06, .06), .0048, .10), 'elbow_135': ('LowerArm', (0, 0, -135), (.12, .06, .06), .0048, .10),
        'arm_down': ('UpperArm', (0, 72, 0), (.16, .12, .14), .0075, .15), 'arm_up': ('UpperArm', (0, -60, 0), (.16, .12, .14), .0075, .15), 'arm_front': ('UpperArm', (0, 0, -80), (.16, .12, .14), .0075, .15)}


def segment(x, a, b):
    d = b-a; t = np.clip(((x-a)@d)/(d@d), 0, 1); return np.linalg.norm(x-a-t[:, None]*d, axis=1), t


def cores(kind, x, J, E, row, s, M, half):
    """[(nodes, target places)] for the bones of this joint; x: nodes at rest. half: the joint turned half way, for the knee cap."""
    P = lambda n: row[s+n] if s+n in row else row[n]; go = lambda i, k: x[k]@M[i][:, :3].T+M[i][:, 3]; out = []; m = 1 if s == 'Left' else -1
    if kind == 'UpperLeg':
        j, k = J[P('UpperLeg')], J[P('LowerLeg')]; d, t = segment(x, j+(k-j)*.10, k); out.append((P('UpperLeg'), d < .019)); d, _ = segment(x, j+(m*.004, -.002, .012), np.array([m*.045, .010, j[2]+.075])); out.append((P('Hips'), d < .030)); d, _ = segment(x, np.array([m*.030, .058, j[2]-.02]), np.array([m*.030, .060, j[2]+.08])); out.append((P('Hips'), d < .025))
    elif kind == 'LowerLeg':
        h, j, k = J[P('UpperLeg')], J[P('LowerLeg')], J[P('Foot')]; d, t = segment(x, h, j+(h-j)*.06); out.append((P('UpperLeg'), d < .016)); d = np.linalg.norm(x-j-(0, -.002, .010), axis=1); out.append((P('UpperLeg'), d < .026)); d, t = segment(x, j+(k-j)*.085, k); out.append((P('LowerLeg'), d < .020))
    elif kind == 'LowerArm':
        h, j, k = J[P('UpperArm')], J[P('LowerArm')], J[P('Hand')]; d, t = segment(x, h, j+(h-j)*.05); out.append((P('UpperArm'), d < .010)); d, t = segment(x, j+(k-j)*.06+(0, .006, 0), k); out.append((P('LowerArm'), d < .011)); d = np.linalg.norm(x-j-(m*-.004, .016, 0), axis=1); out.append((P('LowerArm'), d < .0095))
    else:
        h, j, k = J[P('Shoulder')], J[P('UpperArm')], J[P('LowerArm')]; d, t = segment(x, j+(k-j)*.02, k); out.append((P('UpperArm'), d < .015)); d = np.linalg.norm(x-j-(m*.004, 0, .004), axis=1); out.append((P('UpperArm'), d < .021)); d, t = segment(x, h, j+(m*-.022, .010, .022)); out.append((P('Shoulder'), d < .011)); d, _ = segment(x, np.array([m*.055, .02, j[2]]), np.array([m*.060, .02, j[2]-.16])); out.append((P('UpperChest'), d < .040))
    place = np.zeros_like(x); on = np.zeros(len(x), bool)
    for i, k in out:
        k = k & ~on; place[k] = go(i, k); on |= k
    if kind == 'LowerLeg':                                         # knee cap: slides in front of the joint, turned half way
        c = J[P('LowerLeg')]+(0, -.036, .012); k = (np.linalg.norm(x-c, axis=1) < .0125) & ~on; place[k] = x[k]@half[:, :3].T+half[:, 3]; on |= k
    return on, place


def flesh(rig, rest, v, t, key, s):
    kind, r, reach, h, fade = KEYS[key]; J, E = rest; m = 1 if s == 'Left' else -1; r = (r[0], m*r[1], m*r[2]); j = J[rig.row[s+kind]]; pose = {s+kind: r}
    if kind == 'UpperArm':
        pose[s+'Shoulder'] = tuple(.09*a if a > 0 or kind != 'UpperArm' else .30*a for a in (r[0], m*r[1], m*r[2])); pose[s+'Shoulder'] = (pose[s+'Shoulder'][0], m*pose[s+'Shoulder'][1], m*pose[s+'Shoulder'][2])
    M = rig.pose(rest, pose); W = np.zeros((len(v), len(rig.names))); np.add.at(W, (np.arange(len(v))[:, None], rig.bone), rig.weight); keep = lambda p: m*p[:, 0] > (.0005 if kind == 'UpperLeg' else .001)
    B = Block(v, t, j, np.array(reach), h, keep); d, i = cKDTree(v).query(B.x, k=6); w = 1/(d+.002)**2; w /= w.sum(1, keepdims=True); nw = np.einsum('nk,nkb->nb', w, W[i]); T = np.einsum('nb,bij->nij', nw, M); lbs = np.einsum('nij,nj->ni', T[:, :, :3], B.x)+T[:, :, 3]
    half = M[rig.parent[rig.row[s+kind]]]; Rh = turn(tuple(.5*a for a in r)); half = np.c_[half[:, :3]@Rh, half[:, :3]@(j-Rh@j)+half[:, 3]]; on, place = cores(kind, B.x, J, E, rig.row, s, M, half)
    edge = np.min(np.minimum(B.x-B.lo, B.hi-B.x), axis=1); far = np.linalg.norm(B.x-j, axis=1) > fade; bound = (edge < 1.6*h) | far
    if kind == 'UpperLeg':
        mid = m*B.x[:, 0] < .8*h; bound |= mid & (B.x[:, 2] > j[2]-.02)
    lbs_on = bound & ~on; hold = np.where(on, 60., np.where(lbs_on, 25., 0.))/h**2*1.; target = np.where(on[:, None], place, lbs)
    p = rig.parent[rig.row[s+kind]]; a0 = E[rig.row[s+kind]]-j; a0 /= np.linalg.norm(a0); child, par = M[rig.row[s+kind]][:, :3]@a0, M[p][:, :3]@a0 if kind != 'UpperLeg' else M[p][:, :3]@np.array([0., 0., -1.])
    c = M[rig.row[s+kind]]; c = c[:, :3]@j+c[:, 3]; n = child+par; n /= np.linalg.norm(n); along = (B.x-j)@a0; side = np.where(along > .6*h, 1., np.where(along < -.6*h, -1., 0.)); bend = np.degrees(np.arccos(np.clip(child@par, -1, 1)))
    x = B.solve(lbs, hold, target, (side, c, n) if bend > 30 else None); near = np.linalg.norm(v[B.skin]-j, axis=1); q = np.zeros_like(v); Tv = np.einsum('vk,vkij->vij', rig.weight, M[rig.bone]); plain = np.einsum('vij,vj->vi', Tv[:, :, :3], v)+Tv[:, :, 3]; new = B.to_skin(x); g = 1-smooth((near-.72*fade)/(.26*fade))
    D = np.zeros_like(v); D[B.skin] = np.einsum('vij,vj->vi', np.linalg.inv(Tv[B.skin][:, :, :3]), (new-plain[B.skin])*g[:, None]); return D, dict(nodes=len(B.x), held=int(on.sum()), move_mm=round(float(np.linalg.norm(D, axis=1).max()*1e3), 1))


def main():
    want = sys.argv[1:]; m = load(); rig = Rig(); v = m.deform({}, {'model_figure': 1.})[0]; t = np.asarray(m.tri); rest = rig.rest(v); f = HERE/'data/Pose_Shapes_R5.npz'; out = dict(np.load(f)) if want and f.exists() else {}; E = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]; import scipy.sparse as sp; n = len(v); A = sp.csr_matrix((np.ones(2*len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)); A = (A > 0).astype(float); A = sp.diags(1/np.asarray(A.sum(1)).ravel())@A
    for key in KEYS:
        if want and not any(key.startswith(w) for w in want):
            continue
        for s in ('Left', 'Right'):
            t0 = time.time(); D, info = flesh(rig, rest, v, t, key, s)
            for _ in range({'hip': 14, 'arm': 10}.get(key[:3], 5)):
                D = .5*D+.5*(A@D)
            D *= .7 if key == 'arm_down' else 1.                                              # the full shape made the shoulder a little square
            D[np.asarray(m.base)[:, 0]*(1 if s == 'Left' else -1) <= 0] = 0.                     # each side keeps to its own half
            i = np.flatnonzero(np.linalg.norm(D, axis=1) > 5e-5); out[f'{key}_{s}.i'], out[f'{key}_{s}.d'] = i.astype(np.uint16), D[i].astype(np.float32); print(key, s, info, f'{time.time()-t0:.0f} s', flush=True)
    np.savez_compressed(f, **out)


if __name__ == '__main__':
    main()
