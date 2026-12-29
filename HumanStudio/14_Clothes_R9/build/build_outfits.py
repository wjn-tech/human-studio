"""Make data/<outfit>.npz from the fitted light pieces: carrier points, links to the skin, hard and soft parts, what holds and what hangs, covered skin.
    python build/build_outfits.py WORK_FOLDER [outfit ...]        needs SciPy, OpenCV, trimesh with embree. WORK_FOLDER: results of build/prepare"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; W = Path(sys.argv[1]); sys.path[:0] = [str(HERE), str(HERE/'build'), str(W), str(ROOT/'08_R4_Tissue'), str(ROOT/'11_Rig_R5'), str(ROOT/'12_Soft_R6')]; sys.dont_write_bytecode = True
from clothes.fit import K, Follow, normals, unit
from base import B0, HEAD, HTRI, R, TRI, apose, figure, normals as nrm, posed
try:
    from pieces2 import O                                             # second package
except ImportError:
    from pieces import O
from plan import KINDS, PLAN

NB = 43642
ss = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))


def graph(n, e, v, extra=None):
    l = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1)+(0 if extra is None else extra); return coo_matrix((np.r_[l, l], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()


def edges_of(t):
    return np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)


def joined(v, t, piece, reach=.016):
    """Edges of the mesh, and bridges between bits that only touch (buttons, belts, seams that were cut), so that every bit hangs on its piece."""
    e = edges_of(t); extra = np.zeros(len(e)); out = [e]; x = [extra]
    for p in np.unique(piece):
        i = np.flatnonzero(piece == p); back = np.full(len(v), -1); back[i] = np.arange(len(i)); q = e[(piece[e] == p).all(1)]
        for r in range(12):
            a = back[np.concatenate([q]+[b for b in out[1:] if len(b) and piece[b[0, 0]] == p])]; nc, l = connected_components(coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(len(i),)*2))
            if nc == 1:
                break
            size = np.bincount(l); new = []
            for c in np.argsort(size)[:-1]:
                m, o = i[l == c], i[l != c]; d, j = cKDTree(v[o]).query(v[m]); k = np.flatnonzero(d < max(reach, d.min()*1.4))[:40]; new.append(np.c_[m[k], o[j[k]]])
            new = np.concatenate(new); out.append(new); x.append(np.full(len(new), .004))
    return np.concatenate(out), np.concatenate(x)


def pick(g, v, h, first=(), group=None):
    """Points about h apart, measured along the garment."""
    n = g.shape[0]; d = np.full(n, 1e9); out = []; todo = list(first)
    while True:
        if todo:
            i = todo.pop()
        else:
            i = int(np.argmax(np.minimum(d, 1e8)))
            if d[i] < h[i]:
                break
        out.append(i); d = np.minimum(d, dijkstra(g, indices=i, limit=float(h.max())*2.2)); d[i] = 0
    return np.array(out)


def nine(cand, dist, reach):
    """K of the candidates with shares that fade to nothing at the rim."""
    o = np.argsort(dist)[:K+1]; r = max(dist[o[-1]]*1.02, 1e-6) if len(o) == K+1 else reach; o = o[:K]; w = (1-np.clip(dist[o]/r, 0, .97))**2; return cand[o], w/w.sum()


def spread_nine(cand, p, k):
    """K candidates spread over the whole patch, each standing for its surroundings. k: weight of every candidate."""
    c = (k[:, None]*p).sum(0)/k.sum(); s = [int(np.argmin(((p-c)**2).sum(1)))]; d = ((p-p[s[0]])**2).sum(1)
    while len(s) < K:
        i = int(np.argmax(d*k)); s.append(i); d = np.minimum(d, ((p-p[i])**2).sum(1))
    j = cKDTree(p[s]).query(p)[1]; w = np.bincount(j, k, K)+1e-9; return cand[s], w/w.sum()


def main(name):
    P = PLAN[name]; low, fit, uvz = (np.load(W/f'{name}_{q}.npz') for q in ('low', 'x', 'uv')); names = list(P['pieces']); v, tri, uv, piece = [], [], [], []; off = 0
    for k, p in enumerate(names):
        F = low[p+'.f']; q = fit[p+'.x']; u = uvz[p]; L = np.cumsum(np.r_[0, (F >= 0).sum(1)]); four = F[:, 3] >= 0; Z = low[p+'.v']; f = lambda a, b, c: np.cross(Z[F[:, b]]-Z[F[:, a]], Z[F[:, c]]-Z[F[:, a]]); turn = four & (np.einsum('ij,ij->i', unit(f(0, 1, 2)), unit(f(0, 2, 3))) < np.einsum('ij,ij->i', unit(f(1, 2, 3)), unit(f(1, 3, 0))))          # the better one of both ways to halve a quad
        a, b = (np.where(turn[:, None], A, B) for A, B in (((0, 1, 3), (0, 1, 2)), ((1, 2, 3), (0, 2, 3)))); a[~four] = 0, 1, 2; i = np.arange(len(F))[:, None]; T = np.r_[F[i, a], F[i, b][four]]; C = np.r_[L[:-1, None]+a, (L[:-1, None]+b)[four]]; v.append(q); tri.append(T+off); uv.append(u[C]); piece.append(np.full(len(q), k)); off += len(q)
    known_ = np.concatenate([low[p+'.lab'] if p+'.lab' in low.files else np.full(len(low[p+'.v']), -2) for p in names]); v, tri, uv, piece = (np.concatenate(a) for a in (v, tri, uv, piece)); used = np.unique(tri); assert len(used) == len(v)
    # skin in the pose in which the outfit was fitted
    arm = O[name]['arm']; b0, J, _ = figure(); body, M = posed(b0, J, apose(arm)); skin = np.r_[body, HEAD]; sn = np.r_[nrm(body, TRI), nrm(HEAD, HTRI)]; out_ = np.ones(len(skin), bool); from conform import outside; hv, _ = outside(HEAD, HTRI); out_[NB:] = cKDTree(hv).query(HEAD)[0] < 1e-6; stri = np.r_[TRI, HTRI+NB]; names_ = np.array(R.names); dom = R.bone[np.arange(NB), R.weight.argmax(1)]; lab = np.array([1 if any(q in n for q in ('Arm', 'Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little')) else 0 for n in names_])[dom]*np.where(b0[:, 0] > 0, 1, 2); lab = np.where((lab > 0) & np.array([any(q in n for q in ('Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little')) for n in names_])[dom], lab+2, lab); lab = np.r_[lab, np.zeros(len(HEAD), int)]          # 0 trunk, legs, head  1, 2 arms  3, 4 hands
    finger = np.r_[np.array([next((i for i, q in enumerate(('Thumb', 'Index', 'Middle', 'Ring', 'Little')) if q in n and 'Metacarpal' not in n), -1) for n in names_])[dom], np.full(len(HEAD), -1)]; n = normals(v, tri); sg = graph(len(skin), edges_of(stri), skin)
    for k, p in enumerate(names):                                    # an ornament is moved until its upper end sits on the piece it belongs to
        if 'seat' in P['pieces'][p]:
            m = piece == k; q = v[m]; on = piece == names.index(P['pieces'][p]['seat']); o, on_ = np.r_[v[on], skin[out_]], np.r_[n[on], sn[out_]]; ot, dt = cKDTree(o), cKDTree(v[on]); knob = q[:, 2] > q[:, 2].max()-.045; side = np.sign(q[:, 0].mean()); best = (9e9, None)
            for x_ in np.arange(0, .071, .01):
                for y_ in np.arange(-.08, .031, .01):
                    for z_ in np.arange(-.06, .011, .01):
                        g = q+(-side*x_, y_, z_); i = ot.query(g)[1]; deep = ((g-o[i])*on_[i]).sum(1); c = np.maximum(.003-deep, 0).mean()*60+np.maximum(dt.query(g[knob])[0].min()-.003, 0)*8+np.linalg.norm((x_, y_, z_))*.5; best = min(best, (c, (-side*x_, y_, z_)))
            v[m] = q+best[1]; print('  ', p, 'moved by mm', np.round(np.array(best[1])*1e3).tolist(), 'cost', round(best[0], 3))
    # nearest skin that looks the same way
    kt = cKDTree(skin[out_]); ids = np.flatnonzero(out_); d, j = kt.query(v, k=60); j = ids[j]; glove = np.array([P['pieces'][names[k]].get('hand', False) for k in piece]); want = np.array([P['pieces'][names[k]].get('side', -1) for k in piece]); want = np.where(known_ > -2, known_, want)
    for w_, g_ in {(int(a), bool(b)) for a, b in zip(want, glove) if a >= 0}:          # a piece that belongs to a limb or to the trunk only looks there, even if a hand hangs beside it
        q = (want == w_) & (glove == g_); i_ = np.flatnonzero(out_ & ((lab == w_) | (g_ & (lab == w_+2)))); d[q], j[q] = (lambda a, b: (a, i_[b]))(*cKDTree(skin[i_]).query(v[q], k=60))
    same = (sn[j]*n[:, None]).sum(2); score = d+np.where(same < .1, .035, 0)+np.where((want[:, None] >= 0) & (lab[j] != want[:, None]) & ~(glove[:, None] & (lab[j] == want[:, None]+2)), .2, 0); b = score.argmin(1); near, far = j[np.arange(len(v)), b], d[np.arange(len(v)), b]; high = ((v-skin[near])*sn[near]).sum(1)
    e, extra = joined(v, tri, piece); a = known_[e]; ok_ = ~((a >= 0).all(1) & (a[:, 0] != a[:, 1])); e, extra = e[ok_], extra[ok_]; vs = plain(v, tri, piece, known_, names, P); g = graph(len(v), e, vs, extra); ns = np.where((vs != v).any(1)[:, None], normals(vs, tri), n)          # pleats and ribs are a relief on a plain sheet: the sheet moves, the relief goes along
    # what is what
    kind = np.zeros(len(v), int); hold = np.zeros(len(v)); step = np.full(len(v), .025); cluster = np.full(len(v), -1); info = []
    for k, p in enumerate(names):
        i = np.flatnonzero(piece == k); q = P['pieces'][p]; x = v[i]; kd, ho, st = q['what'](x, far[i], n[i]); kind[i] = [KINDS.index(a) for a in kd] if isinstance(kd, (list, np.ndarray)) else KINDS.index(kd); hold[i] = np.clip(ho, 0, 1); step[i] = st
        for h in q.get('hard', lambda *a: [])(x, far[i], dict(name=name, piece=p, folder=W, low=low, uv=uvz)):
            cluster[i[h['points']]] = len(info); info.append({k_: v_ for k_, v_ in h.items() if k_ != 'points'}|{'piece': p}); kind[i[h['points']]] = KINDS.index(h.get('kind', 'metal'))
    D = np.maximum(np.bincount(e.ravel(), minlength=len(v)), 1); sm = lambda a: .5*a+.5*(np.bincount(e[:, 0], a[e[:, 1]], len(v))+np.bincount(e[:, 1], a[e[:, 0]], len(v)))/D
    for _ in range(12):
        hold = sm(hold)
    hold = np.clip(hold*1.07, 0, 1)
    for c in range(len(info)):
        hold[cluster == c] = info[c].get('hold', hold[cluster == c].mean())
    first = []
    for c in range(len(info)):                                      # a hard piece needs carriers of its own, spread over it
        i = np.flatnonzero(cluster == c); s = [i[np.argmin(((v[i]-v[i].mean(0))**2).sum(1))]]; dd = np.linalg.norm(v[i]-v[s[0]], axis=1); most = max(4, min(14, int(len(i)/12)))
        while len(s) < most and dd.max() > .006:
            s.append(i[dd.argmax()]); dd = np.minimum(dd, np.linalg.norm(v[i]-v[s[-1]], axis=1))
        first += s
    N = pick(g, vs, step, first)
    for turn_ in range(6):                                           # thin ends get carriers of their own
        x = vs[N]; nc = cluster[N]; dg = dijkstra(g, indices=N, limit=.16).T; idx = np.zeros((len(v), K), int); w = np.zeros((len(v), K))
        for i in range(len(v)):
            c = cluster[i]; q = np.flatnonzero((nc == c) if c >= 0 else (dg[i] < .16) & (piece[N] == piece[i])); r = dg[i, q] if c < 0 else np.linalg.norm(x[q]-vs[i], axis=1)
            if len(q) < 4:
                q = np.flatnonzero(piece[N] == piece[i]) if c < 0 else q; r = np.linalg.norm(x[q]-vs[i], axis=1)
            a, b_ = nine(q, r, r.max()*1.3+1e-6); idx[i, :len(a)] = a; idx[i, len(a):] = a[0]; w[i, :len(a)] = b_
            if c >= 0:
                w[i, :len(a)] = 1/len(a)
        off = np.where(cluster < 0, np.linalg.norm(np.einsum('nk,nka->na', w, x[idx])-vs, axis=1), 0.)/step; more = []
        for i in np.argsort(-off):
            if off[i] < 1.05 or len(more) > 150:
                break
            if all(np.linalg.norm(vs[i]-vs[m]) > .4*step[i] for m in more) and dg[i].min() > .3*step[i]:
                more.append(int(i))
        if not more or turn_ == 5:
            break
        N = np.r_[N, more]
    tn = cKDTree(x); print('Q', name, len(v), 'points', len(tri), 'triangles', len(N), 'carriers', len(info), 'hard parts, most away from its carriers %.2f' % off.max()); lean = Follow.bind(v, x, idx, w, grow=(cluster >= 0).astype(float))
    # carriers go along with the skin
    A = np.zeros((len(N), K), int); aw = np.zeros((len(N), K)); grow = np.zeros(len(N)); ts = cKDTree(skin[out_]); wide = np.array([P['pieces'][names[k]].get('wide', False) for k in piece[N]]); front = near[N].copy(); u, back = np.unique(front, return_inverse=True); done = {}
    for c in range(-1, len(info)):
        rows = [[i] for i in np.flatnonzero(nc == -1)] if c < 0 else [np.flatnonzero(nc == c)]
        for r in rows:
            f = near[N[r]]; dist = far[N[r]].mean(); c0 = skin[f]; reach = .012+1.6*float(np.clip(dist, 0, .16))+(np.linalg.norm(c0-c0.mean(0), axis=1).max() if len(r) > 1 else 0)
            free = len(r) == 1 and wide[r[0]] and dist > .02
            cand = ids[ts.query_ball_point(c0.mean(0) if not free else skin[f[0]], reach*1.05)]; cand = cand[(cand >= NB) == (np.median(f) >= NB)]; cand = cand[np.isin(lab[cand], np.unique(np.r_[lab[f], lab[f]+2, lab[f]-2][np.r_[np.ones(len(f), bool), lab[f] > 0, lab[f] > 2]]) if glove[N[r[0]]] else np.unique(lab[f]))]
            if glove[N[r[0]]] and len(r) == 1 and finger[f[0]] >= 0:
                cand = cand[finger[cand] == finger[f[0]]]          # every finger for itself
            if len(cand) < K+4:
                cand = ids[ts.query(skin[f[0]], k=60)[1]]; cand = cand[(cand >= NB) == (f[0] >= NB)]; q = cand[finger[cand] == finger[f[0]]]; cand = q if len(q) >= K+2 else cand
            if not free:                                             # only skin that is connected with the place below, not the other leg
                gd = dijkstra(sg, indices=int(f[0]), limit=reach*2.4+.03)[cand]; ok = gd < reach*1.9+.02; cand = cand[ok] if ok.sum() >= K+2 else cand
            m = c0.mean(0) if len(r) > 1 else (skin[f[0]] if not free else x[r[0]]*.35+skin[f[0]]*.65); q = np.linalg.norm(skin[cand]-m, axis=1); kk = (1-np.clip(q/(q.max()*1.05), 0, 1)**2)**2+1e-4
            if dist < .011 and len(r) == 1:
                a, b_ = nine(cand, q, q.max()*1.2)
                if len(a) < K:
                    a, b_ = spread_nine(cand, skin[cand], kk)
            else:
                a, b_ = spread_nine(cand, skin[cand], kk)
            for z in r:
                A[z], aw[z] = a, b_; grow[z] = float(len(r) > 1)
    skinf = Follow.bind(x, skin, A, aw, grow); err = np.abs(skinf(skin)-x).max(), np.abs(lean(x)-v).max(); print('  back to the start', [f'{q*1e6:.1f} um' for q in err])
    # links for the solver: neighbours along the garment, second neighbours against folding, contact between layers
    dn = dijkstra(g, indices=N, limit=.09)[:, N]; st = step[N]; far_ = np.maximum.outer(st, st); a, b_ = np.where(np.triu(dn < 2.15*far_, 1)); ring = np.c_[a, b_]; a, b_ = np.where(np.triu((dn >= 2.15*far_) & (dn < 3.7*far_), 1)); fold = np.c_[a, b_]; pr = tn.query_pairs(.032, output_type='ndarray'); pr = pr[dn[pr[:, 0], pr[:, 1]] > .055]; nn = ns[N]; q = x[pr[:, 1]]-x[pr[:, 0]]; stack = pr[np.abs((q*nn[pr[:, 0]]).sum(1)) > .45*np.linalg.norm(q, axis=1)]
    # the solver works on the points that can move, group after group, so that no point is in one group twice
    move = hold[N] < .97; pinned = np.flatnonzero(~move); np_ = piece[N]; pinned = np.unique(np.r_[pinned, np.concatenate([np.flatnonzero((np_ == q) & (hold[N] >= .9*hold[N][np_ == q].max())) if not (~move[np_ == q]).any() else np.zeros(0, int) for q in np.unique(np_)])]); L = lambda q: np.linalg.norm(x[q[:, 0]]-x[q[:, 1]], axis=1); sewn = np.array([P['pieces'][names[k]].get('sewn', lambda z: False)(z) for k, z in zip(piece[N], x[:, 2])]); limb = np.where(lab[near[N]] > 2, lab[near[N]]-2, lab[near[N]]); two = (sewn[stack].all(1) | (np.linalg.norm(x[stack[:, 0]]-x[stack[:, 1]], axis=1) < .016)) & (limb[stack[:, 0]] == limb[stack[:, 1]]) if len(stack) else np.zeros(0, bool); rows = [np.c_[q, np.full(len(q), k)] for k, q in enumerate((ring, fold, stack[~two], stack[two])) if len(q)]; links = np.concatenate(rows); links = links[move[links[:, :2]].any(1)]; hard_ = np.isin(links[:, 2], (0, 3)); a = links[hard_]; order, start = groups(a, len(N)); links = np.r_[a[order], links[~hard_]];          # the strong links come first and in groups, the weak ones are worked out together
    dp = dijkstra(g, indices=N[pinned] if len(pinned) else [N[0]], limit=3.)[:, N]; q = dp.argmin(0); root = (pinned if len(pinned) else np.array([0]))[q]; reach_ = dp[q, np.arange(len(N))]; root = np.where(np.isfinite(reach_), root, -1); reach_ = np.where(np.isfinite(reach_), reach_, 0.); cut = np.array([P['pieces'][names[k]].get('cut', .85) for k in piece[N]])
    gap = np.where(high < .045, np.clip(high*.72, .0016, .0055), 0.); pair = np.where((high < .045) & (high > -.002), near, -1)
    hidden, to, by = cover(skin, sn, stri, v, tri, sg, P, piece); hidden = np.where(lab == 0, 0, hidden) if P.get('arms only') else hidden; spec = dict(name=name, title=P['title'], pieces=[dict(name=p, title=P['pieces'][p].get('title', p)) for p in names], kinds=list(KINDS), hard=info, heel=O[name].get('heel', 0.), below=P.get('below', False), arm=arm, body=NB, over=P.get('over', []), hair=P.get('hair', False), shoes=P.get('shoes'), long=P.get('long', False)); behind = layers(v, tri, n, piece, known_, names, P)
    im = cv2.blur(cv2.imread(str(W/f'bake_{name}_color.png')), (9, 9))[:, :, ::-1]/255.; im_ = im[np.clip(((1-uv[:, :, 1])*len(im)).astype(int), 0, len(im)-1), np.clip((uv[:, :, 0]*len(im)).astype(int), 0, len(im)-1)]; tone = np.stack([np.bincount(tri.ravel(), im_[:, :, k].ravel(), len(v)) for k in range(3)], 1)/np.maximum(np.bincount(tri.ravel(), minlength=len(v)), 1)[:, None]          # colour for the plain grey view
    np.savez_compressed(HERE/f'data/{name}.npz', tone=(tone*255).astype(np.uint8), tri=tri.astype(np.int32), uv=uv.astype(np.float32), piece=piece.astype(np.int8), cluster=nc.astype(np.int16), part=cluster.astype(np.int16), hold=hold[N].astype(np.float32), kind=kind[N].astype(np.int8), node_piece=piece[N].astype(np.int8), links=links.astype(np.int32), length=L(links).astype(np.float32), start=start.astype(np.int32), root=root.astype(np.int32), reach=reach_.astype(np.float32), cut=cut.astype(np.float32), most=np.array([P['pieces'][names[k]].get('most', lambda x, d: d+.018)(q, r) for k, q, r in zip(piece[N], x, far[N])], np.float32), limb=limb.astype(np.int8), facing=ns[N].astype(np.float32), pair=pair.astype(np.int32), gap=gap.astype(np.float32), skin_pair=near[N].astype(np.int32), high=high[N].astype(np.float32), under=hidden.astype(np.float32), under_to=to.astype(np.int32), under_by=by.astype(np.int8), behind=behind.astype(np.int32), lie=np.array([(lambda q: np.clip(h_, .006, .013) if q is None else q(x_))(P['pieces'][names[k]].get('lie')) for k, h_, x_ in zip(piece[N], high[N], x)], np.float32), at=x.astype(np.float32), spec=json.dumps(spec), **skinf.pack('skin'), **lean.pack('nodes'))
    print('  links', len(ring), len(fold), len(stack), 'groups', len(start)-1, 'that move', int(move.sum()), ' holds >.9: %.2f  free <.1: %.2f' % ((hold[N] > .9).mean(), (hold[N] < .1).mean()), ' covered skin %.2f' % (hidden > .01).mean(), round((HERE/f'data/{name}.npz').stat().st_size/1e6, 2), 'MB', flush=True)


def plain(v, tri, piece, lab, names, P):
    """The same mesh with pleats, ribs and small folds drawn flat, for the pieces that ask for it: every point goes to the middle of the cloth around it. relief: how far around, in metres."""
    out = v.copy(); r = np.random.default_rng(2)
    for k, p in enumerate(names):
        far = P['pieces'][p].get('relief')
        if not far:
            continue
        for w in np.unique(np.maximum(lab[piece == k], 0)):          # sleeves and trunk each for themselves
            on = (piece == k) & (np.maximum(lab, 0) == w); t = tri[on[tri].all(1)]; a = np.linalg.norm(np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]), axis=1); i = r.choice(len(t), 60000, p=a/a.sum()); q = r.random((60000, 2)); q = np.where(q.sum(1, keepdims=True) > 1, 1-q, q); c = np.c_[1-q.sum(1), q]; x = v[on]
            for _ in range(2):
                y = (v if _ == 0 else out); y = np.einsum('nk,nka->na', c, y[t[i]]); d, j = cKDTree(y).query(x, k=400); g = np.exp(-(d/far)**2/2); x = np.einsum('nk,nka->na', g/g.sum(1, keepdims=True), y[j]); out[on] = x
        i = piece == k; print('  ', p, 'relief mm', np.quantile(np.linalg.norm(out-v, axis=1)[i]*1e3, [.5, .9, 1]).round(1))
    return out


def layers(v, tri, n, piece, lab, names, P):
    """Which points of a piece lie hidden below other pieces of the same outfit, far enough from every edge: they are left out while that piece is worn. One bit for every covering piece."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    out = np.zeros(len(v), int)
    for k, p in enumerate(names):
        q = P['pieces'][p].get('behind')
        if not q:
            continue
        i = np.flatnonzero(piece == k); t = tri[(piece[tri] == k).all(1)]; back = np.full(len(v), -1); back[i] = np.arange(len(i)); g = graph(len(i), back[edges_of(t)], v[i]); s1 = unit(np.cross(n[i], (.3, .5, .8))); s2 = np.cross(n[i], s1)
        for j, w in enumerate(names):
            if j == k:
                continue
            r = RayMeshIntersector(trimesh.Trimesh(v, tri[(piece[tri] == j).all(1)], process=False)); hit = np.zeros(len(i))
            for a, b in ((0, 0), (.6, 0), (-.6, 0), (0, .6), (0, -.6)):
                l, m, _ = r.intersects_location(v[i]-n[i]*.020, unit(n[i]+a*s1+b*s2), multiple_hits=False); hit[m] += np.linalg.norm(l-v[i][m], axis=1) < (q['reach'](v[i][m]) if callable(q['reach']) else q['reach'])
            on = hit >= 4; far = np.minimum(dijkstra(g, indices=np.flatnonzero(~on), min_only=True, limit=.3), .3) if (~on).any() else np.full(len(i), .3); on &= far > (q['margin'](v[i]) if callable(q['margin']) else q['margin'])
            if q.get('sleeves') == w:
                on |= lab[i] > 0
            b_ = back[edges_of(t)]; bare = np.zeros(len(i), bool); bare[b_[~on[b_[:, 1]], 0]] = True; bare[b_[~on[b_[:, 0]], 1]] = True; on &= ~bare          # a triangle goes only when all of it is hidden
            if w in q.get('tucked', {}):                              # tucked into a waistband
                on |= (v[i, 2] < q['tucked'][w]) & (lab[i] <= 0)
            out[i[on]] |= 1 << j
        print('  ', p, 'hidden below other pieces %.2f' % (out[i] > 0).mean())
    return out


def groups(e, n):
    """Order of the links and the beginning of every group. Links of one group share no point."""
    used = [set() for _ in range(n)]; c = np.zeros(len(e), int)
    for i in np.random.default_rng(1).permutation(len(e)):
        a, b = int(e[i, 0]), int(e[i, 1]); k = 0; u = used[a] | used[b]
        while k in u:
            k += 1
        c[i] = k; used[a].add(k); used[b].add(k)
    o = np.argsort(c, kind='stable'); return o, np.r_[0, np.cumsum(np.bincount(c))]


def cover(skin, sn, stri, v, tri, sg, P, part):
    """Which skin lies closely below clothes, far enough from every opening: it steps back to the inside. Result per point: how far on the way to a point inside (0..1), two skin points whose middle is that point, and the piece that covers it."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    r = RayMeshIntersector(trimesh.Trimesh(v, tri, process=False)); hit = np.zeros(len(skin), bool); o = skin-sn*.002; cnt = np.zeros(len(skin)); by = np.full(len(skin), -1); s1 = unit(np.cross(sn, (.3, .5, .8))); s2 = np.cross(sn, s1); reach = P.get('cover', .030); reach = reach(skin) if callable(reach) else np.full(len(skin), reach)          # how far away cloth may be and still count as cover
    for k, w in enumerate(((0, 0), (.45, 0), (-.45, 0), (0, .45), (0, -.45))):
        d = unit(sn+w[0]*s1+w[1]*s2); l, i, _ = r.intersects_location(o, d, multiple_hits=False); far = np.full(len(skin), 1e9); far[i] = np.linalg.norm(l-o[i], axis=1); cnt += far < reach
        for_ = i[(far[i] < reach[i]) & (by[i] < 0)]; q = np.full(len(skin), -1); q[i] = part[tri[_, 0]]; by[for_] = q[for_]
    print('  rays that meet cloth', [round(float((cnt >= q).mean()), 2) for q in (1, 3, 5)]); hit = cnt >= 4; hit[NB:] &= P.get('face', False); e = edges_of(stri); m = ~hit[e].any(1); _, l = connected_components(coo_matrix((np.ones(m.sum()), (e[m, 0], e[m, 1])), shape=(len(skin),)*2)); area = np.linalg.norm(np.cross(skin[stri[:, 1]]-skin[stri[:, 0]], skin[stri[:, 2]]-skin[stri[:, 0]]), axis=1)/2; big = np.bincount(l[stri[:, 0]], area, l.max()+1); hit |= big[l] < 9e-4          # a pin hole is no opening
    bare = np.flatnonzero(~hit); dist = dijkstra(sg, indices=bare, min_only=True, limit=.12); dist = np.minimum(dist, .12); body = RayMeshIntersector(trimesh.Trimesh(skin, stri, process=False)); l, i, t = body.intersects_location(skin-sn*4e-4, -sn, multiple_hits=False); thick = np.full(len(skin), .05); thick[i] = np.linalg.norm(l-skin[i], axis=1); opp = np.arange(len(skin)); f = stri[t]; opp[i] = f[np.arange(len(f)), np.argmin(np.linalg.norm(skin[f]-l[:, None], axis=2), 1)]
    deep = np.minimum(.022, .33*thick)*ss((dist-.006)/.042); T = np.clip(deep/np.maximum(np.linalg.norm(skin[opp]-skin, axis=1), 1e-3), 0, .6); T[deep == 0] = 0; A = np.stack([opp, opp], 1)
    for f in P.get('gather', []):                                    # a foot in a shoe goes to a place inside it
        m, a, b, w = f(skin, sn); side = 'L' if skin[a, 0] > 0 else 'R'; shoe = next(k for k, q in enumerate(P['pieces']) if q in ('shoe_'+side, 'boot_'+side)); by[m] = shoe; m &= out_body(len(skin)); T[m] = w[m]; A[m] = (a, b)
    q = np.flatnonzero((by < 0) & (T > 0)); known = np.flatnonzero(by >= 0)
    if len(q) and len(known):
        by[q] = by[known[cKDTree(skin[known]).query(skin[q])[1]]]
    return T, A, by


def out_body(n):
    k = np.zeros(n, bool); k[:NB] = True; return k


def pictures(name):
    """Colour, relief and one picture with roughness (green) and metal (blue), as in glTF."""
    out = HERE/'data/textures'; out.mkdir(exist_ok=True); r = lambda k, f=1: cv2.imread(str(W/f'bake_{name}_{k}.png'), f); q = [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]; cv2.imwrite(str(out/f'{name}_color.jpg'), r('color'), q); cv2.imwrite(str(out/f'{name}_normal.jpg'), r('normal'), q); a, b = r('roughness', 0), r('metallic', 0); cv2.imwrite(str(out/f'{name}_orm.jpg'), np.dstack([b, a, np.full_like(a, 255)]), q)


if __name__ == '__main__':
    for q in sys.argv[2:] or PLAN:
        main(q); pictures(q)
