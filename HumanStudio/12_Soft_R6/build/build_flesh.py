"""Nodes of the elastic layer on the rest of the body and on the head: python build/build_flesh.py (Blender's Python module). Reads the character file, the tissue data of R4 and the skeleton, writes data/Flesh_R7.npz."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'11_Rig_R5')]; sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
from mathutils.kdtree import KDTree                                                       # noqa: E402
from rig import motion as P                                                                # noqa: E402
from rig.core import Rig                                                                   # noqa: E402
from soft.solver import G, Soft                                                            # noqa: E402

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'11_Rig_R5/HS_Character.blend'), use_scripts=False); body = next(o for o in bpy.data.objects if o.type == 'MESH' and 'Under the sportswear' in o.modifiers); face = bpy.data.objects['HS_Face']; S = Soft(); z = S.z; R = Rig()


def get(c, name, w):
    a = np.empty(len(c)*w, np.float32); c.foreach_get(name, a); return a.reshape(-1, w).astype(float) if w > 1 else a.astype(float)


def pick(p, n, sel, gap):
    """Evenly spread points among sel, gap: distance per point."""
    left = np.zeros(len(p), bool); left[sel] = True; order = np.random.default_rng(5).permutation(sel); out = []; t = KDTree(len(sel)); [t.insert(p[i], i) for i in sel]; t.balance()
    for i in order:
        if left[i]:
            out.append(i)
            for _, j, _ in t.find_range(p[i], gap[i]):
                left[j] = left[j] and n[i]@n[j] < .1
    return np.array(out)


def table(p, n, q, m, k, size):
    """Weights of the k nearest nodes q for the points p, only from the same side of a limb."""
    t = KDTree(len(q)); [t.insert(x, i) for i, x in enumerate(q)]; t.balance(); node, w = np.zeros((len(p), k), np.int32), np.zeros((len(p), k))
    for i, x in enumerate(p):
        near = [(d, j) for _, j, d in t.find_n(x, 3*k) if m[j]@n[i] > -.1][:k]
        if near:
            r = max(size, .75*near[min(3, len(near)-1)][0]); a = np.exp(-.5*(np.array([d for d, _ in near])/r)**2)*(1-.98*(np.array([d for d, _ in near])/(near[-1][0]+1e-9))**4); node[i, :len(a)] = [j for _, j in near]; w[i, :len(a)] = a/a.sum()
    return node, w.astype(np.float32)


v, n = get(body.data.vertices, 'co', 3), get(body.data.vertices, 'normal', 3)
with np.load(ROOT/'08_R4_Tissue/data/Tissue_Fields_R4.npz', allow_pickle=False) as d:
    T = np.clip(d['tissue__fat_thickness_mm']+.22*d['tissue__muscle_thickness_mm']+.5, .5, 26.)*.001; hand = d['volume__hand_L']+d['volume__hand_R']+d['volume__foot_L']+d['volume__foot_R']
cage = z['node'].astype(int); inside = np.zeros(len(v), bool); inside[z['skin_vertex'].astype(int)] = True; rest = np.flatnonzero(~inside); more = pick(v, n, rest, np.where(hand > .5, .014, np.where(T < .007, .022, .027))); node = np.r_[cage, more]; ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1)); stay = ease((1.452-v[:, 2])/.030); free = np.r_[1-S.a, np.ones(len(more))]*stay[node]
c = get(face.data.vertices, 'co', 3); W = np.array(face.matrix_world); h, hn = c@W[:3, :3].T+W[:3, 3], get(face.data.vertices, 'normal', 3); L = get(face.data.attributes['HS_Soft_Layer'].data, 'vector', 3); skin = np.zeros(len(c), bool)
for q in face.data.polygons:
    if q.material_index in (0, 7):
        skin[list(q.vertices)] = True
ok = skin & (L[:, 2] < .5); hs = pick(h, hn, np.flatnonzero(ok), np.full(len(h), .012)); mm = c*1000; cheek = np.exp(-.5*(((np.abs(mm[:, 0])-33)/17)**2+((mm[:, 2]+40)/20)**2))*(mm[:, 1] < 55); chin = np.exp(-.5*((mm[:, 0]/16)**2+((mm[:, 2]+104)/9)**2)); hT = np.clip(.4+9.5*cheek+6*chin, .3, 11.)*.001; hfree = (1-L[:, 2])[hs]*np.clip(hT[hs]/.003, .15, 1)
thick = np.r_[T[node], hT[hs]]; free = np.r_[free, hfree]; p = np.r_[v[node], h[hs]]; m = np.r_[n[node], hn[hs]]; B = np.zeros((len(p), 4), np.int16); Q = np.zeros((len(p), 4), np.float32); B[:len(node)], Q[:len(node)] = R.bone[node], R.weight[node]; B[len(node):, 0], Q[len(node):, 0] = R.names.index('Head'), 1.
J = R.rest(v); M = np.asarray(R.pose(J, *P.solve(R, J, P.POSES['Standing']))); t = np.einsum('vk,vkij->vij', Q, M[B.astype(int)])[:, :, :3]; stand = np.linalg.solve(t, np.tile(G/9.81, (len(p), 1))[:, :, None])[:, :, 0]
body_n = len(node); tn, tw = table(v[rest], n[rest], v[node], n[node], 8, .013); hn_, hw = table(h, hn, h[hs], hn[hs], 6, .007); hw *= np.where(L[:, 2] > .99, 0, 1-L[:, 2])[:, None]*skin[:, None]; tw *= ease((1.478-v[rest, 2])/.025)[:, None]; hn_ += body_n
e = []
for a, b, k in ((0, body_n, 6), (body_n, len(p), 6)):
    tr = KDTree(b-a); [tr.insert(p[i], i) for i in range(a, b)]; tr.balance(); e += [(min(i, j), max(i, j)) for i in range(a, b) for _, j, d_ in tr.find_n(p[i], k+1) if j != i and m[i]@m[j] > 0 and d_ < .06]
e = np.unique(np.array(e), axis=0); np.savez_compressed(HERE/'data/Flesh_R7.npz', node=node.astype(np.int32), head=h[hs].astype(np.float32), body=body_n, thick=thick.astype(np.float32), free=free.astype(np.float32), skin_bone=B, skin_weight=Q, stand=stand.astype(np.float32), edge=e.astype(np.int32), spread_vertex=rest.astype(np.int32), spread_node=tn, spread_weight=tw, head_node=hn_, head_weight=hw.astype(np.float32))
print('FLESH nodes: cage', len(cage), 'more', len(more), 'head', len(hs), 'pairs', len(e), 'kB', (HERE/'data/Flesh_R7.npz').stat().st_size//1024)
