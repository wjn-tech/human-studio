"""Skeleton data of the body: joint rules and skin weights.   python build/build_rig.py     needs SciPy, about 20 seconds
Weights start from the owner's example skeleton (AccuRIG, cleared on 2026-12-25), are made symmetric and smooth, and are new at neck, foot and breast.
Joint rules: every joint is a fixed mix of about 60 skin points around it, so it moves with every proportion slider. Writes data/Rig_R5.npz and .json"""
import json
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'08_R4_Tissue')]; sys.dont_write_bytecode = True
from rig import skeleton as S                                                              # noqa: E402
from tissue.layer import load                                                              # noqa: E402


def smooth(x):
    x = np.clip(x, 0, 1); return x*x*(3-2*x)


def adjacency(t, n):
    a, b = np.r_[t[:, 0], t[:, 1], t[:, 2]], np.r_[t[:, 1], t[:, 2], t[:, 0]]; A = sp.csr_matrix((np.ones(len(a)), (a, b)), shape=(n, n)); A = ((A+A.T) > 0).astype(float); return sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A


def example():
    with np.load(ROOT/'09_R5_Rig_Example/Example_Skeleton_AccuRIG.npz', allow_pickle=False) as d:
        old = [str(x).replace('CC_Base_', '') for x in d['names']]; W = np.zeros((len(d['bone']), len(old))); np.add.at(W, (np.arange(len(W))[:, None], d['bone'].astype(int)), d['weight'].astype(float))
    out = np.zeros((len(W), len(S.NAMES)))
    for i, n in enumerate(old):
        s = {'L_': 'Left', 'R_': 'Right'}.get(n[:2], ''); r = n[2:] if s else n; k = next((q for q, v in S.OLD.items() if r in v), None)
        if k is None:
            f, j = next(((q, v[0]) for q, v in S.OLD.items() if q in S.FINGERS and r[:-1] == v[0]), (None, None))
            if f is None:
                if W[:, i].sum() > 0:
                    raise SystemExit(f'no target for {n}')
                continue
            k = f+S.FINGERS[f][int(r[-1])-1]
        out[:, S.NAMES.index(k if k in S.MIDDLE else s+k)] += W[:, i]
    return out/out.sum(1, keepdims=True)


def mirror(v, W):
    """Average with the mirror image of the other side."""
    flip = [S.NAMES.index(n.replace('Left', 'Right') if 'Left' in n else n.replace('Right', 'Left')) for n in S.NAMES]; d, i = cKDTree(v).query(v*(-1., 1., 1.), k=4); w = 1/(d+1e-5)**2; w /= w.sum(1, keepdims=True); return (W+np.einsum('vk,vkb->vb', w, W[i][:, :, flip]))/2


def weights(m, v, t):
    N = S.NAMES; at = N.index; W = mirror(v, example()); A = adjacency(t, len(v)); x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    # foot: one clean line across the ball, one round the ankle
    for s, g in (('Left', v[:, 0] > 0), ('Right', v[:, 0] < 0)):
        low = g & (z < .20); leg = W[:, at(s+'LowerLeg')]+W[:, at(s+'LowerLegTwist')]; foot = np.where(low, 1-smooth((z+.25*(y-.024)-.070)/.062), 0.); rest = W[low].copy(); W[low] = 0.; W[low, at(s+'LowerLegTwist')] = 1-foot[low]; toe = 1-smooth((y+.100)/.034); W[low, at(s+'Foot')] = foot[low]*(1-toe[low]); W[low, at(s+'Toes')] = foot[low]*toe[low]
        # shin: main bone above, twist bone below, one soft change
        shin = g & (z >= .20) & (leg > 0); k = smooth((.40-z)/.18); W[shin, at(s+'LowerLeg')] = (leg*(1-k))[shin]; W[shin, at(s+'LowerLegTwist')] = (leg*k)[shin]
    # neck: grows out of the chest, the head takes over above the rim
    neck = (np.hypot(x, y-.02) < .095) & (z > 1.40); up = smooth((z-1.405-.35*np.maximum(y-.03, 0)-.30*np.maximum(x-.035, 0))/.075)*(1-smooth((np.hypot(x, y-.02)-.050)/.040)); new = W.copy(); new[neck] *= (1-up[neck])[:, None]; new[neck, at('Neck')] = up[neck]; old_neck = W[neck][:, [at('Neck'), at('Head')]].sum(1)*(1-up[neck]); new[neck, at('Neck')] = up[neck]; new[neck, at('Head')] = 0.; new[neck, at('UpperChest')] += 0*old_neck; W = new/np.maximum(new.sum(1, keepdims=True), 1e-9)
    k = z < 1.40; W[k, at('UpperChest')] += W[k, at('Neck')]+W[k, at('Head')]; W[k, at('Neck')] = W[k, at('Head')] = 0.
    # a little diffusion takes the steps out, not on fingers
    calm = smooth((.60-x)/.05)*smooth((z-.10)/.05); Q = W.copy()
    for _ in range(12):
        Q = A@Q
    W = W*(1-calm[:, None])+Q*calm[:, None]; W = mirror(v, W)
    k = smooth((z-1.462)/.022); W *= (1-k)[:, None]; W[:, at('Neck')] += k                     # at the rim only the neck bone, like the neck piece of the head
    # breasts: a share of the ribs, by the approved breast shape
    for s, q in (('Left', 'l'), ('Right', 'r')):
        i, d = m.data.cover[f'breast_full_{q}']; h = np.zeros(len(v)); h[i] = np.linalg.norm(d, axis=1); h = smooth(h/h.max()*1.15)
        for _ in range(6):
            h = A@h
        g = .85*h; body = W[:, [at('UpperChest'), at('Chest')]]; W[:, at(s+'Breast')] = body.sum(1)*g; W[:, [at('UpperChest'), at('Chest')]] = body*(1-g)[:, None]
    # four bones per point, as game engines like it
    o = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, o, 1); w[w < .004] = 0.; w /= w.sum(1, keepdims=True); return o, w


def joint_rule(v, W, name, along, p, rim):
    """Fixed mix of skin points near a joint: weights sum to one, give the joint exactly, and are as even as possible."""
    if p[2] > 1.49:                                                # above the rim of the body: the middle of the rim plus a fixed step
        return rim, np.full(len(rim), 1/len(rim)), p-v[rim].mean(0)
    side = 1 if 'Left' in name else -1 if 'Right' in name else 0; r = np.linalg.norm(v-p, axis=1); ok = np.ones(len(v), bool)
    if side:
        ok &= side*v[:, 0] > .004
    if any(f in name for f in S.FINGERS):
        f = next(f for f in S.FINGERS if f in name); own = [i for i, n in enumerate(S.NAMES) if f in n and name[:4] in n]+[S.NAMES.index(name[:4 if side > 0 else 5]+'Hand')]; ok &= W[:, own].sum(1) > .8
    k = np.flatnonzero(ok); near = k[np.argsort(r[k])[:60]]
    if 'Shoulder' in name:
        near = np.flatnonzero(ok & (r < .10))
    if 'Breast' in name:                                          # a joint under the skin: points all round, front, side and back
        near = np.flatnonzero(ok & (np.abs(v[:, 2]-p[2]) < .025) & (np.abs(v[:, 0]) < .125))
    if not any(f in name for f in (*S.FINGERS, 'Shoulder', 'Breast')):                      # a full ring: the closest point in every direction, in a slab across the limb
        n = along/np.linalg.norm(along); u = np.cross(n, [0., 1., .1]); u /= np.linalg.norm(u); w = np.cross(n, u); d = v-p; slab = ok & (np.abs(d@n) < .020) & (r < .20); a = np.arctan2(d@w, d@u); ring = []
        for c in np.linspace(-np.pi, np.pi, 32, endpoint=False):
            j = np.flatnonzero(slab & (np.abs((a-c+np.pi) % (2*np.pi)-np.pi) < .12))
            if len(j):
                ring += j[np.argsort(r[j])[:2]].tolist()
        near = np.unique(ring).astype(int) if len(ring) > 8 else near
    c = v[near]; M = np.vstack([np.ones(len(near)), c.T]); b = np.r_[1., p]; q0 = np.full(len(near), 1/len(near)); q = q0+M.T@np.linalg.lstsq(M@M.T, b-M@q0, rcond=None)[0]; return near, q, np.zeros(3)


def main():
    m = load(); v, t = np.asarray(m.base, float), np.asarray(m.tri); b, w = weights(m, v, t); W = np.zeros((len(v), len(S.NAMES))); np.add.at(W, (np.arange(len(v))[:, None], b), w); I, Q, start, err = [], [], [0], 0.; R = S.bones(); where = {n: a for n, _, a, _ in R}
    rows, far, wide = [], [], []
    for n, p, a, e in R:
        for kind, q in (('joint', a), ('end', e)):
            if q is None:
                continue
            i, k, o = joint_rule(v, W, n, e-a, q, np.asarray(m.body_rim)); far.append(o); wide.append((round(float(np.abs(k).max()), 2), n, kind)); err = max(err, np.abs(k@v[i]+o-q).max()); I += i.tolist(); Q += k.tolist(); start.append(len(I)); rows.append([n, kind])
    out = HERE/'data'; np.savez_compressed(out/'Rig_R5.npz', bone=b.astype(np.uint8), weight=w.astype(np.float32), rule_vertex=np.array(I, np.uint16), rule_weight=np.array(Q, np.float64), rule_start=np.array(start, np.int32), rule_offset=np.array(far))
    (out/'Rig_R5.json').write_text(json.dumps(dict(schema='human-studio-rig/1', status='experimental, R5', up='Z', forward='-Y', unit='m', bones=[dict(name=n, parent=p) for n, p, _, _ in R], rules=rows, twist=S.TWIST, names=S.other_names(), note='joint = sum(rule_weight * vertex) on the body made from the proportion sliders and the model figure, without muscle and fat'), indent=1)+'\n')
    print('rig:', len(R), 'bones,', len(rows), 'rules, largest rule error', err, 'm, most uneven', sorted(wide)[-6:], '| used per point', np.bincount((w > 0).sum(1)))


if __name__ == '__main__':
    main()
