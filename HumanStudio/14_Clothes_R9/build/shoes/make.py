"""Puts the parts of a shoe together: one mesh, one picture sheet, how it is held by foot, toes and leg."""
import cv2
import numpy as np

from .last import smooth, unit
from .paint import Sheet, lookup, scale, size

W = 2048


def pack(parts):
    """A place for every part on the sheet: shelves from high to low. Returns pixels per metre and the boxes (x, y, w, h)."""
    want = [(np.array(size(p))*p.info.get('dense', 1.)) for p in parts]; turned = [False]*len(parts); order = sorted(range(len(parts)), key=lambda i: -want[i][1]); lo, hi = 200., 40000.
    def lay(k):
        x = y = 0; tall = 0; box = {}; gap = 6
        for i in order:
            w, h = (max(8, int(np.ceil(q*k))) for q in want[i])
            if w+gap > W:
                return None
            if x+w+gap > W:
                x, y, tall = 0, y+tall+gap, 0
            box[i] = (x+gap//2, y+gap//2, w, h); x += w+gap; tall = max(tall, h)
        return box if y+tall+gap <= W else None
    for _ in range(30):
        k = (lo*hi)**.5; lo, hi = (k, hi) if lay(k) else (lo, k)
    return lo, lay(lo)


def shadow(V, F, parts_of, rays=72, reach=.05):
    """How open the surface is to the light, 0..1, at every point."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; m = trimesh.Trimesh(V, T, process=False); n = np.zeros_like(V); f = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; n = unit(n); R = RayMeshIntersector(m); g = np.random.default_rng(3); s = np.zeros(len(V))
    for _ in range(rays):
        d = unit(unit(g.normal(size=V.shape))+n*1.02); at, ray, _t = R.intersects_location(V+n*.0006, d, multiple_hits=False); l = np.full(len(V), 9.); l[ray] = np.linalg.norm(at-V[ray], axis=1); s += np.clip(l/reach, 0, 1)
    return s/rays, n


def orient(p):
    """Faces look outwards: treads down, insoles up, everything else away from its own middle."""
    g = p.grid(); v = p.P.reshape(-1, 3)[g]; n = np.cross(v[:, 2]-v[:, 0], v[:, 3]-v[:, 1]); c = v.mean(1); up = {'tread': -1, 'sole': -1, 'heel tip': -1, 'insole': 1, 'footbed': 1}.get(p.name); s = n[:, 2].sum()*up if up else ((c-p.P.reshape(-1, 3).mean(0))*n).sum(); p.flip = p.flip != (s < 0)


def assemble(parts):
    """dict with the mesh (left shoe, flat) and the pictures."""
    V, F, UV, K, S_ = [], [], [], [], []; n = 0; [orient(p) for p in parts]; k, box = pack(parts)
    for i, p in enumerate(parts):
        r, c = p.P.shape[:2]; g = p.grid(); x, y, w, h = box[i]; su, sv = scale(p); V.append(p.P.reshape(-1, 3)); F.append(g+n); a = np.arange(r).repeat(1); cc = c if p.wrap else c-1; I, J = np.meshgrid(np.arange(r-1), np.arange(cc), indexing='ij'); uv = np.stack([np.stack([x+su[J+dj]*w, y+sv[I+di]*h], -1) for di, dj in ((0, 0), (0, 1), (1, 1), (1, 0))], 2).reshape(-1, 4, 2); UV.append(uv[:, ::-1] if p.flip else uv); K.append(np.full(r*c, i)); n += r*c
    V, F, UV, K = np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(K); ao, N = shadow(V, F, K); mask, extra, normal = np.zeros((W, W, 4), np.float32), np.zeros((W, W, 3), np.float32), np.zeros((W, W, 3), np.float32); mask[..., 0] = 1; extra[..., 0], extra[..., 1] = .5, .7; normal[:] = (0, 0, 1); q = 0
    for i, p in enumerate(parts):
        r, c = p.P.shape[:2]; x, y, w, h = box[i]; P, U, V_, N_, at, px, (mx, my) = lookup(p, h, w); o = ao[q:q+r*c].reshape(r, c); o = np.c_[o, o[:, :1]] if p.wrap else o; o = cv2.remap(o.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); q += r*c; sh = Sheet(P, U, V_, N_, at, px, o); sh.part = p
        if p.look:
            p.look(sh)
        nn = sh.relief(); pad = 3; ys, xs = np.clip(np.arange(y-pad, y+h+pad), 0, W-1), np.clip(np.arange(x-pad, x+w+pad), 0, W-1); e = lambda a: cv2.copyMakeBorder(a.astype(np.float32), pad, pad, pad, pad, cv2.BORDER_REPLICATE); ix = np.ix_(ys, xs); mask[ix] = e(sh.mask); extra[ix] = e(np.stack([np.clip(sh.shade*(.45+.55*sh.ao)*.5, 0, 1), np.clip(sh.rough, 0, 1), np.clip(sh.metal, 0, 1)], -1)); normal[ix] = e(nn)
    uv = UV/W; uv[..., 1] = 1-uv[..., 1]; return dict(v=V, f=F, uv=uv, part=K, mask=mask, extra=extra, normal=normal, dense=k)
