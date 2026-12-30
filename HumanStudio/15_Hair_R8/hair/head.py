"""The head the hair grows on: hairline, density, direction of the skin and the distance to head, neck and shoulders. Metres, she looks towards -y, her left is +x."""
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

AXIS = np.array([0., -.003])                                                                 # upright axis through the skull
# The hairline on her left side as she looks: y and z from the middle of the forehead round the ear to the nape. The right side is the mirror image
LINE = np.array([(-.200, 1.6815), (-.092, 1.6810), (-.080, 1.6795), (-.066, 1.6725), (-.0565, 1.6590), (-.0525, 1.6430), (-.0470, 1.6300), (-.0330, 1.6150), (-.0235, 1.6000), (-.0170, 1.5890), (-.0095, 1.5900), (-.0070, 1.6030), (-.0010, 1.6160), (.0090, 1.6235), (.0220, 1.6235), (.0330, 1.6150), (.0400, 1.6010), (.0430, 1.5850), (.0465, 1.5680), (.0530, 1.5560), (.0640, 1.5500), (.200, 1.5480)])


def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def unit(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


class Head:
    """skin: (points, triangles) of the face with ears and neck. body: the same of the body. Everything is worked out for this one head."""
    LOW, STEP = np.array([-.30, -.26, .93]), .0035

    def __init__(s, skin, body, cache=None):
        s.v, s.t = skin; n = np.cross(s.v[s.t[:, 1]]-s.v[s.t[:, 0]], s.v[s.t[:, 2]]-s.v[s.t[:, 0]]); s.area = np.linalg.norm(n, axis=1)/2; s.fn = unit(n); s.vn = np.zeros_like(s.v)
        for k in range(3):
            np.add.at(s.vn, s.t[:, k], n)
        s.vn = unit(s.vn); s.line = s._line(); s.edge_v = s.edge(s.v)
        if cache is not None and cache.exists():
            s.grid = np.load(cache)['grid'].astype(np.float32)
        else:
            s.grid = np.minimum(s._distance(s.v, s.t, low=1.474), s._distance(*body, high=1.480)).astype(np.float32)
            if cache is not None:
                np.savez(cache, grid=s.grid.astype(np.float16))
        s.slope = np.stack(np.gradient(s.grid, s.STEP), 0).astype(np.float32)

    # ---- hairline
    def _flat(s, p):
        """Round the head and up, both in metres."""
        a = np.arctan2(np.abs(p[:, 0]), -(p[:, 1]-AXIS[1])); return np.c_[a*.078, p[:, 2]]

    def _line(s):
        """The line on the skin, unrolled. Points between y and z are looked up on her left side."""
        side = s.v[(s.v[:, 0] > .001) & (s.v[:, 2] > 1.53)]; k = cKDTree(side[:, 1:]); out = []
        for y, z in LINE[1:-1]:
            d, i = k.query((y, z), k=12); q = side[i]; x = q[:, 0].max() if abs(y) < .06 else np.median(q[:, 0]); out.append((max(x, .001), y, z))
        f = s._flat(np.array(out)); f[0, 0] = 0.; f[-1, 0] = np.pi*.078; from scipy.interpolate import PchipInterpolator as I_; u = np.linspace(0, 1, 400); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(f, axis=0), axis=1))]; d /= d[-1]; return np.c_[I_(d, f[:, 0])(u), I_(d, f[:, 1])(u)]

    def edge(s, p):
        """Metres from the hairline, inside the hair positive."""
        q = s._flat(np.asarray(p)); d = cKDTree(s.line).query(q)[0]; ring = np.r_[s.line, [(np.pi*.078+.01, s.line[-1, 1]), (np.pi*.078+.01, 2.), (-.01, 2.), (-.01, s.line[0, 1])]]; a, b = ring, np.roll(ring, -1, 0); on = np.zeros(len(q), bool)
        for (x0, y0), (x1, y1) in zip(a, b):
            if y0 != y1:
                on ^= ((y0 > q[:, 1]) != (y1 > q[:, 1])) & (q[:, 0] < (x1-x0)*(q[:, 1]-y0)/(y1-y0)+x0)
        return np.where(on, d, -d)

    def roots(s, count, seed=1, soft=.007, inner=0.):
        """Places on the skin, evenly spread, thinner towards the hairline. -> points, normals, metres from the hairline, triangle, shares"""
        r = np.random.default_rng(seed); e = s.edge_v[s.t].mean(1); ok = (e > -.004) & (s.v[s.t].mean(1)[:, 2] > 1.53) & s._outside(); a = np.where(ok, s.area, 0); m = int(count*1.5); i = r.choice(len(s.t), m, p=a/a.sum()); q = r.random((m, 2)); q = np.where(q.sum(1, keepdims=True) > 1, 1-q, q); w = np.c_[1-q.sum(1), q]; p = np.einsum('nk,nka->na', w, s.v[s.t[i]]); n = unit(np.einsum('nk,nka->na', w, s.vn[s.t[i]])); d = s.edge(p)-inner; wob = .0022*np.sin(p[:, 0]*410+1.3)+.0016*np.sin(p[:, 0]*930+p[:, 2]*700)+.0016*np.sin(p[:, 2]*620+p[:, 1]*300); keep = r.random(m) < smooth(d+wob, -.0015, soft)**1.3; j = np.flatnonzero(keep)[:count]; return p[j], n[j], d[j], i[j], w[j]

    def _outside(s):
        """Leaves out ears, eyes and everything inside the head."""
        c = s.v[s.t].mean(1); out = c-np.array([0, AXIS[1], 1.62]); return (s.fn*unit(out)).sum(1) > .2

    # ---- distance
    def _distance(s, v, t, low=-9., high=9.):
        """Distance on a grid. Only heights between low and high count, elsewhere the surface has an open end. First coarse, then fine near the skin."""
        n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); c = v[t].mean(1); hi = s.LOW*(-1, -1, 0)+(0, 0, 1.80); on = ((c > s.LOW-.03) & (c < hi+.03)).all(1); t, n = t[on], n[on]; a = np.linalg.norm(n, axis=1); r = np.random.default_rng(0); m = 200000; i = r.choice(len(t), m, p=a/a.sum()); q = r.random((m, 2)); q = np.where(q.sum(1, keepdims=True) > 1, 1-q, q); p = v[t[i, 0]]*(1-q.sum(1))[:, None]+v[t[i, 1]]*q[:, :1]+v[t[i, 2]]*q[:, 1:]; n = unit(n)[i]; k = cKDTree(p); g = [np.arange(l, h, s.STEP) for l, h in zip(s.LOW, hi)]; x = np.stack(np.meshgrid(*g, indexing='ij'), -1)

        def ask(x):
            d, w = k.query(x, k=3, workers=-1); u = x[:, None]-p[w]; return d[:, 0]*np.where((u*n[w]).sum(2).sum(1) < 0, -1, 1)
        few = x[::3, ::3, ::3]; f = ask(few.reshape(-1, 3)).reshape(few.shape[:3]); at = np.stack(np.meshgrid(*[np.arange(q)/3 for q in x.shape[:3]], indexing='ij')); out = map_coordinates(f, at, order=1, mode='nearest'); near = (np.abs(out) < .028) & (x[..., 2] > low-.01) & (x[..., 2] < high+.01); out[near] = ask(x[near]); out[(x[..., 2] < low) | (x[..., 2] > high)] = 1.; return out

    def far(s, p):
        """Metres to the skin (inside negative) and the direction away from it."""
        u = ((p-s.LOW)/s.STEP).T; d = map_coordinates(s.grid, u, order=1, mode='nearest'); g = np.stack([map_coordinates(q, u, order=1, mode='nearest') for q in s.slope], 1); return d, unit(g)
