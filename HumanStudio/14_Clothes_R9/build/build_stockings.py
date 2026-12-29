"""python build/build_stockings.py : data/stockings.npz from the frozen body of HS_Character.blend. Run it only if the body mesh changes.

A stocking is the skin of the legs itself, lifted by less than a millimetre, so it is as tight as skin on every figure and in every pose. Two things are added: every point knows how far it is round the leg and along the leg
(for the pattern), and the toes get one smooth cap around all of them, because a stocking does not go in between. The length is cut when it is worn, by clothes/stockings.py."""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull, cKDTree

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent/'12_Soft_R6'))
import bpy                                                                                 # noqa: E402
from clothes.fit import Follow, normals, unit                                              # noqa: E402
from clothes.skin import thin                                                              # noqa: E402
from mathutils import Vector                                                               # noqa: E402
from mathutils.bvhtree import BVHTree                                                      # noqa: E402

TOP, TOES, RINGS = 1.09, -.071, 16                                                         # highest cut, line behind the toes, rings of the cap
AXIS = np.array([(.084, .004, 1.15), (.084, .004, .935), (.094, .012, .52), (.099, .016, .22), (.102, .010, .12), (.103, -.008, .065), (.105, -.042, .036), (.107, -.090, .019), (.108, -.170, .012)])


def curve():
    """The middle of leg and foot, smooth, from the waist to the toes: places, directions, length from the toes."""
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(AXIS, axis=0), axis=1))]; q = np.linspace(0, t[-1], 1600); p = np.stack([np.interp(q, t, AXIS[:, k]) for k in range(3)], 1)
    for _ in range(900):
        p[1:-1] = .25*p[:-2]+.5*p[1:-1]+.25*p[2:]
    d = unit(np.gradient(p, axis=0)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return p, d, s[-1]-s


def around(x, side):
    """u: once round the leg, 0 at the back and below the sole, a quarter outside, half in front. v: metres from the toes. r: distance from the middle."""
    p, d, s = curve(); p = p*(side, 1, 1); d = d*(side, 1, 1); i = cKDTree(p).query(x)[1]; q = x-p[i]; back = np.stack([np.zeros(len(i)), -d[i, 2], d[i, 1]], 1); back = unit(back); out = np.array([side, 0., 0.])-d[i]*(d[i][:, :1]*side); out = unit(out); a, b = (q*out).sum(1), (q*back).sum(1); return np.arctan2(a, b)/(2*np.pi) % 1, s[i], np.hypot(a, b)


def clip(V, F, f):
    """Keep the part of the polygons where f > 0. V: (n, 3) int, int, share of the two skin points of every point. Returns points, polygons and the old number of every point, -1 for new ones."""
    new, P, out = {}, list(map(tuple, V)), []

    def cross(i, j):
        k = (min(i, j), max(i, j))
        if k not in new:
            a, b = k; new[k] = len(P); assert V[a][0] == V[a][1] and V[b][0] == V[b][1]; P.append((V[a][0], V[b][0], f[a]/(f[a]-f[b])))
        return new[k]
    for p in F:
        s = [f[i] > 0 for i in p]
        if all(s):
            out.append(list(p))
        elif any(s):
            q = []
            for k in range(len(p)):
                i, j = p[k], p[(k+1) % len(p)]
                if s[k]:
                    q.append(i)
                if s[k] != s[(k+1) % len(p)]:
                    q.append(cross(i, j))
            if len(q) > 2:
                out.append(q)
    return P, out


def loop_of(F, on):
    """Border edges between points of `on`, as one ordered ring."""
    E = {}
    for p in F:
        for k in range(len(p)):
            E[(p[k], p[(k+1) % len(p)])] = 1
    nx = {a: b for a, b in E if (b, a) not in E and on[a] and on[b]}; a = next(iter(nx)); r = [a]
    while nx[r[-1]] != a:
        r.append(nx[r[-1]])
    assert len(r) == len(nx), (len(r), len(nx)); return r


class Closed:
    """Distance to the foot as a tight cloth sees it: the gaps between the toes are filled, everything a ball of 16 mm cannot reach. On a grid of 0.7 mm."""
    def __init__(s, v, tri, nails, lo, hi, h=.0007, ball=.016):
        import trimesh
        from scipy.ndimage import distance_transform_edt as far, gaussian_filter
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        s.lo, s.h = np.array(lo)-.024, h; n = np.ceil((np.array(hi)+.024-s.lo)/h).astype(int); X, Y = np.meshgrid(*(s.lo[k]+h*np.arange(n[k]) for k in (0, 1)), indexing='ij'); o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, -.02)]; m = trimesh.Trimesh(v, tri, process=False); at, ray, t = RayMeshIntersector(m).intersects_location(o, np.tile([0., 0, 1], (len(o), 1)), multiple_hits=True); up = m.face_normals[t][:, 2] > 0; step = np.zeros((len(o), n[2]+1), np.int32); k = np.clip(np.ceil((at[:, 2]-s.lo[2])/h).astype(int), 0, n[2]); np.add.at(step, (ray, k), np.where(up, -1, 1)); C = (np.cumsum(step, 1)[:, :n[2]] > 0).reshape(n); q = np.round((nails-s.lo)/h).astype(int); C[tuple(q.T)] = True
        D = far(~C) <= ball/h; C = far(D) > ball/h; s.d = gaussian_filter((far(~C)-far(C)).astype(np.float32), 1.3)*h

    def __call__(s, x):
        from scipy.ndimage import map_coordinates

        def f(k=None, e=0.):
            y = x if k is None else x+np.eye(3)[k]*e*s.h; a = map_coordinates(s.d, ((y-s.lo)/s.h).T, order=1, mode='nearest'); b = (y@s.hull[:, :3].T+s.hull[:, 3]).max(1)+.0011+.012*np.clip(1-(TOES-y[:, 1])/.034, 0, 1)**2; c = .0016; h = np.clip(.5+.5*(b-a)/c, 0, 1); return b+(a-b)*h-c*h*(1-h)          # tight cloth: between skin with filled gaps and a straight bridge 1 mm lower than the highest toes
        g = np.stack([f(k, 1.5)-f(k, -1.5) for k in range(3)], 1); return f(), unit(g)


def hit(hull, o, d):
    """Where rays leave a convex body."""
    n, c = hull.equations[:, :3], hull.equations[:, 3]; q = d@n.T; t = np.where(q > 1e-9, -(o@n.T+c)/np.where(q > 1e-9, q, 1), 9.); return t.min(1)


bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'11_Rig_R5/HS_Character.blend'), use_scripts=False)
b = next(o for o in bpy.data.objects if o.type == 'MESH' and 'Press' in o.modifiers and o.name != 'HS_Face'); me = b.data; v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float)
layer = np.empty(len(v)*3, np.float32); me.attributes['HS_Soft_Layer'].data.foreach_get('vector', layer); layer = layer.reshape(-1, 3)[:, 0]
F = [tuple(p.vertices) for p in me.polygons]; low = (v[:, 2] < TOP) & (np.abs(v[:, 0]) < .26); F = [p for p in F if low[list(p)].any()]; use = np.unique(np.concatenate([np.array(p) for p in F])); at = np.full(len(v), -1); at[use] = np.arange(len(use)); F = [tuple(at[list(p)]) for p in F]; V = [(i, i, 0.) for i in use]
x = v[use]; toes = (x[:, 2] < .075) & (x[:, 1] < -.05); f = np.where(toes, x[:, 1]-TOES, 1.); P, F = clip(V, F, f); P = np.array(P); x = v[P[:, 0].astype(int)]*(1-P[:, 2:])+v[P[:, 1].astype(int)]*P[:, 2:]
keep = np.zeros(len(P), bool); keep[np.unique(np.concatenate([np.array(p) for p in F]))] = True; at = np.cumsum(keep)-1; F = [[int(at[i]) for i in p] for p in F]; P, x = P[keep], x[keep]
tri = np.array([p for p in (tuple(q) for q in (lambda m: (m.calc_loop_triangles(), [tuple(t.vertices) for t in m.loop_triangles])[1])(me))]); vn = normals(v, tri); nails = {s: np.concatenate([np.array([w.co for w in o.data.vertices]) for o in bpy.data.objects if o.name.startswith(f'NailPlate_{s}_')]) for s in 'LR'}
cap_x, cap_ix, cap_sh, cap_u, cap_v, cap_f = [], [], [], [], [], []; n0 = len(P)
for side, S in ((1, 'L'), (-1, 'R')):
    edge = np.abs(x[:, 1]-TOES) < 1e-6; ring = loop_of(F, edge & (x[:, 0]*side > 0))[::-1]; r = x[ring]; u0, v0, _ = around(r, side)          # against the skin's own direction, so the new faces look outwards
    m = (v[:, 2] < .075) & (v[:, 1] < TOES+.012) & (v[:, 0]*side > 0); own = np.flatnonzero(m); hull = ConvexHull(np.r_[v[own], nails[S]]); c = r.mean(0); w = np.abs(r[:, 0]-c[0]).max(); xi = (r[:, 0]-c[0])/w; m_ = (v[own, 1] < -.105); foot = v[own][m_]; mid = np.array([foot[:, 0].min()+foot[:, 0].max(), 0, 0])[0]/2; half = (foot[:, 0].max()-foot[:, 0].min())/2
    o0 = np.c_[c[0]+.72*w*xi, np.full(len(r), TOES), np.full(len(r), c[2])]; d0 = unit((r-o0)*(1, 0, 1)); d1 = unit(np.c_[.55*xi, np.full(len(r), -1.), np.zeros(len(r))]); o1 = np.c_[mid+.66*half*xi, np.full(len(r), -.100), np.full(len(r), .0115)]; t1 = hit(hull, o1, d1); o1 = o1+d1*(t1-.0085)[:, None]; R = len(r); rows = []; near = np.linalg.norm(r-o0, axis=1)[:, None]
    for k in range(1, RINGS+1):
        t = k/RINGS; a = np.radians(84)*np.clip((t-.45)/.55, 0, 1)**1.25; o = o0+(o1-o0)*t**.9; d = unit(d0*np.cos(a)+d1*np.sin(a)); h = np.clip(t/.3, 0, 1); rows.append(o+d*(hit(hull, o, d)[:, None]*h+near*(1-h)))
    shape = Closed(v, tri[(v[tri, 2] < .12).all(1) & (v[tri, 0]*side > 0).all(1)], nails[S], v[own].min(0), v[own].max(0)); shape.hull = hull.equations; X = np.stack(rows); lift_ = .0006*np.clip(np.arange(1, RINGS+1)/4, 0, 1)[:, None]*np.ones((1, R))
    for turn in range(60):                                           # spread evenly, then back onto the cloth surface
        q = np.concatenate([r[None], X, X[-1:]]); Y = .25*(np.roll(X, 1, 1)+np.roll(X, -1, 1)+q[:-2]+q[2:]); Y[-1] = .5*X[-1]+.25*(np.roll(X, 1, 1)[-1]+np.roll(X, -1, 1)[-1]); X = X+(Y-X)*(.5 if turn < 50 else .15)
        for _ in range(3):
            e, g = shape(X.reshape(-1, 3)); X = X-((e-lift_.ravel())[:, None]*g).reshape(X.shape)
    skin_ = np.r_[v[own[v[own, 1] < TOES-.0015]], nails[S]]; grid = [[(k*R+j) if k else j, (k*R+(j+1) % R) if k else (j+1) % R, (k+1)*R+(j+1) % R, (k+1)*R+j] for k in range(RINGS) for j in range(R)]
    for turn in range(14):                                           # flat faces cut the round toes a little: lift the cloth there
        Y = np.r_[r, X.reshape(-1, 3)]; tr = BVHTree.FromPolygons([tuple(q) for q in Y], grid); N_ = normals(Y, np.array([(p[0], p[k], p[k+1]) for p in grid for k in (1, 2)])); add = np.zeros(len(Y)); n = 0
        for q in skin_:
            a_, _, i, l = tr.find_nearest(Vector(q)); w_ = 1/(np.linalg.norm(Y[grid[i]]-np.array(a_), axis=1)+1e-5)**2; e = (l if (q-np.array(a_))@(N_[grid[i]]*w_[:, None]).sum(0) > 0 else -l)+.0002
            if 0 < e < .003:
                add[grid[i]] = np.maximum(add[grid[i]], e); n += e > .00025
        add = add[R:].reshape(RINGS, R); add = np.maximum(add, .6*np.max([np.roll(add, 1, 1), np.roll(add, -1, 1), np.r_[add[:1], add[:-1]], np.r_[add[1:], add[-1:]]], 0)); lift_ = np.minimum(lift_+add, .0032)
        for _ in range(3):
            e, g = shape(X.reshape(-1, 3)); X = X-((e-lift_.ravel())[:, None]*g).reshape(X.shape)
        if not n:
            break
    print('Q lifted up to mm', round(float(lift_.max()*1e3), 2), 'points still outside', n)
    X = X.reshape(-1, 3); base = n0+sum(len(q) for q in cap_x); I = np.r_[np.array(ring)[None], base+np.arange(len(X)).reshape(-1, R)]
    mine = len(cap_f)
    for k in range(RINGS):
        for j in range(R):
            cap_f.append([int(I[k, j]), int(I[k, (j+1) % R]), int(I[k+1, (j+1) % R]), int(I[k+1, j])])
    last = I[-1]; lo, hi = int(np.argmin(xi)), int(np.argmax(xi)); A = [last[(lo+k) % R] for k in range((hi-lo) % R+1)]; B = [last[(lo-k) % R] for k in range((lo-hi) % R+1)]; pa, pb = (np.r_[r*0, X][[int(q-base)+R for q in Q]][:, 0] for Q in (A, B)); i = j = 0; way = np.sign(pa[-1]-pa[0])          # the toe seam: upper and lower edge are closed like a zip
    while i < len(A)-1 or j < len(B)-1:
        if j == len(B)-1 or (i < len(A)-1 and way*pa[i+1] <= way*pb[j+1]):
            t = [A[i], A[i+1], B[j]]; i += 1
        else:
            t = [A[i], B[j+1], B[j]]; j += 1
        if len(set(t)) == 3:
            cap_f.append([int(q) for q in t])
    pick = own[v[own, 1] < TOES+.010]; ctrl = pick[thin(v[pick], .0052)] if True else pick; d, j = cKDTree(v[ctrl]).query(X, k=9); sh = np.exp(-(d/(d[:, 4:5]+.004))**2); sh /= sh.sum(1, keepdims=True); cap_ix.append(ctrl[j]); cap_sh.append(sh); cap_x.append(X); turn_ = np.r_[0, np.cumsum((np.roll(u0, -1)-u0+.5) % 1-.5)]+u0[0]; way_ = lambda q: (lambda l: np.r_[0, np.cumsum(l)]/l.sum())(np.linalg.norm(np.roll(q, -1, 0)-q, axis=1)); cap_u.append(np.concatenate([np.interp(way_(q)[:-1], way_(r), turn_) % 1 for q in X.reshape(RINGS, R, 3)]));          # the pattern goes by the place on the row, not by the column
    s = np.linalg.norm(np.diff(np.concatenate([r[None], X.reshape(RINGS, R, 3)]), axis=0), axis=2).cumsum(0); cap_v.append((v0[None]-s).ravel()); print('Q cap', S, 'ring', R, 'points', len(X), 'box', X.min(0).round(3), X.max(0).round(3))
E_ = {(p[k], p[(k+1) % len(p)]) for p in F+cap_f for k in range(len(p))}; twice = sum(len(p) for p in F+cap_f)-len(E_)
for p in cap_f:                                                      # the zip follows the direction of its neighbours
    if len(p) == 3 and sum((p[(k+1) % 3], p[k]) in E_ for k in range(3)) < sum(sum(1 for q in cap_f if any((q[j], q[(j+1) % len(q)]) == (p[k], p[(k+1) % 3]) for j in range(len(q)))) > 1 for k in range(3)):
        p.reverse()
E_ = [(p[k], p[(k+1) % len(p)]) for p in F+cap_f for k in range(len(p))]; print('Q edges run twice the same way', twice, '->', len(E_)-len(set(E_)))
X = np.concatenate(cap_x); cap = Follow.bind(X, v, np.concatenate(cap_ix), np.concatenate(cap_sh)); F += cap_f
U, S_, R_ = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P))
for side in (1, -1):
    m = x[:, 0]*side >= 0 if side > 0 else x[:, 0] < 0; U[m], S_[m], R_[m] = around(x[m], side)
allx = np.r_[x, X]; U, S_ = np.r_[U, np.concatenate(cap_u)], np.r_[S_, np.concatenate(cap_v)]; R_ = np.r_[R_, np.zeros(len(X))]; bins = np.arange(0, 1.4, .02); leg = np.arange(len(P)); girth = np.array([2*np.pi*np.median(R_[leg][np.abs(S_[leg]-q) < .012]) if (np.abs(S_[leg]-q) < .012).sum() > 8 else np.nan for q in bins]); girth = np.interp(bins, bins[np.isfinite(girth)], girth[np.isfinite(girth)]); G = np.interp(S_, bins, girth)
def even(x, T, v, way):
    """v again, so that it grows by a metre on every metre of cloth as well as it can, also round the heel. way: wished direction on every triangle."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import splu
    a, b, c = (x[T[:, k]] for k in range(3)); N_ = np.cross(b-a, c-a); A = np.linalg.norm(N_, axis=1); ok = A > 1e-11; n = N_/np.maximum(A, 1e-15)[:, None]; D = unit(way-n*(way*n).sum(1, keepdims=True)); g = [np.cross(n, e)/np.maximum(A, 1e-15)[:, None]*ok[:, None] for e in (c-b, a-c, b-a)]; row = np.arange(3*len(T)); G = coo_matrix((np.concatenate([q.ravel() for q in g]), (np.tile(row, 3), np.concatenate([np.repeat(T[:, k], 3) for k in range(3)]))), shape=(3*len(T), len(x))).tocsr(); W = diags(np.repeat(A*ok, 3)); hold = diags(np.where((x[:, 2] > .2) & (x[:, 2] < .5), 1e-3, 1e-9)); return splu((G.T@W@G+hold).tocsc()).solve(G.T@W@D.ravel()+hold@v)


p_, d_, _ = curve(); mid = allx[T_ := np.array([(q[0], q[k], q[k+1]) for q in F for k in range(1, len(q)-1)])].mean(1); near = cKDTree(p_).query(np.abs(mid)*(1, 0, 0)+mid*(0, 1, 1))[1]; S_ = even(allx, T_, S_, -d_[near]*np.c_[np.where(mid[:, 0] < 0, -1, 1), np.ones((len(mid), 2))])
size = np.array([len(p) for p in F]); flat = np.concatenate([np.array(p) for p in F]); T = np.array([(p[0], p[k], p[k+1]) for p in F for k in range(1, len(p)-1)]); N = normals(allx, T); out = {'i': P[:, :2].astype(np.int32), 't': P[:, 2].astype(np.float32), 'x': allx.astype(np.float32), 'n': N.astype(np.float32), 'u': U.astype(np.float32), 'v': S_.astype(np.float32), 'girth': G.astype(np.float32), 'size': size.astype(np.int8), 'flat': flat.astype(np.int32), 'rest_z': v[:, 2].astype(np.float32), 'rest_x': v[:, 0].astype(np.float32), 'layer': layer.astype(np.float32), **cap.pack('cap')}
q_ = np.flatnonzero((v[:, 2] < .09) & (v[:, 1] < -.04) & (np.abs(v[:, 0]) < .2)); d_, j_ = cKDTree(v[q_]).query(X, k=6); c_ = np.einsum('nka,nka->nk', X[:, None]-v[q_[j_]], vn[q_[j_]])/np.maximum(d_, 1e-9)-d_*60; j_ = q_[j_[np.arange(len(X)), c_.argmax(1)]]; out['pair'] = j_.astype(np.int32); out['gap'] = np.minimum(((X-v[j_])*vn[j_]).sum(1), .0004).astype(np.float32)          # the place of the skin right below, the cap must not sink under it when the toes bend
np.savez_compressed(HERE/'data/stockings.npz', **out); print('Q points', len(allx), 'faces', len(F), 'triangles', len(T), 'skin points', len(P), 'girth', dict(zip(bins[::8].round(2).tolist(), girth[::8].round(3).tolist())))
