"""Pictures for the parts of a shoe, drawn by formulas: no photographs, no patterns of others. A picture has four colour areas (main, second, sole, trim) that get their colours in Blender, a shade, roughness, metal and relief."""
import cv2
import numpy as np
from scipy.ndimage import map_coordinates

from .last import smooth, unit

_box = np.random.default_rng(7).random((64, 64, 64)).astype(np.float32)
MAIN, SECOND, SOLE, TRIM = 0, 1, 2, 3


def noise(P, size, seed=0):
    """Soft noise in space, -1 .. 1, patches of `size` metres."""
    q = np.moveaxis(P, -1, 0)/size+seed*7.31; return map_coordinates(_box, q.reshape(3, -1), order=1, mode='grid-wrap').reshape(P.shape[:-1])*2-1


def layers(P, size, seed=0, n=3): return sum(noise(P, size/2**k, seed+k)*.6**k for k in range(n))/1.96


class Sheet:
    """The picture of one part while it is drawn. P: place of every pixel, U: metres along the columns, V: metres along the rows (0 at the first row), N: direction, px: metres of a pixel (rows, columns). at: number of the row in the net."""
    def __init__(s, P, U, V, N, at, px, ao=None):
        s.P, s.U, s.V, s.N, s.at, s.px = P, U, V, N, at, px; s.x, s.y, s.z = P[..., 0], P[..., 1], P[..., 2]; k = P.shape[:2]; s.mask = np.zeros((*k, 4), np.float32); s.mask[..., 0] = 1; s.shade, s.rough, s.metal, s.high = np.ones(k, np.float32), np.full(k, .7, np.float32), np.zeros(k, np.float32), np.zeros(k, np.float32); s.ao = np.ones(k, np.float32) if ao is None else ao; s.mm = float(np.mean(px)); s.uu = np.tile(np.linspace(0, float(U.max(1).mean()), k[1], dtype=np.float32), (k[0], 1))

    def far(s, on):
        """Signed distance to the border of an area, metres, positive inside."""
        on = on.astype(np.uint8); d = cv2.distanceTransform(on, cv2.DIST_L2, 5)-cv2.distanceTransform(1-on, cv2.DIST_L2, 5) if on.any() and not on.all() else np.full(on.shape, 1e3 if on.any() else -1e3); return d.astype(np.float32)*s.mm

    def away(s, curve):
        """Distance to a curve in space, metres."""
        from scipy.spatial import cKDTree
        return cKDTree(curve[::3]).query(s.P.reshape(-1, 3))[0].reshape(s.shade.shape).astype(np.float32)

    def area(s, on, colour=None, high=0., edge=.0006, rough=None, shade=1.):
        """Lay a piece of material on top. on: True/False picture or signed distance. Returns the distance."""
        d = on if on.dtype != bool else s.far(on); k = smooth(d, -edge/2, edge/2).astype(np.float32)
        if colour is not None:
            c = np.zeros(4, np.float32); c[colour] = 1; s.mask += (c-s.mask)*k[..., None]
        s.high += high*k
        if high:
            s.shade *= 1-.32*np.exp(-np.maximum(-d, 0)/.0010)*(d < 0)*min(1, abs(high)/.0006)            # dark line beside the edge
        if rough is not None:
            s.rough += (rough-s.rough)*k
        s.shade *= 1+(shade-1)*k; return d

    def shape(s, points, a=None, b=None, power=.7):
        """Signed distance to a smooth closed drawing, seen from the side (y, z) or in other coordinates a, b."""
        from .last import closed
        a, b = s.y if a is None else a, s.z if b is None else b; c = closed(np.array(points, float), 400); lo = c.min(0)-.03; h = .0005; n = np.ceil((c.max(0)+.03-lo)/h).astype(int); im = np.zeros((n[1], n[0]), np.uint8); cv2.fillPoly(im, [np.round((c-lo)/h).astype(np.int32)], 1); d = (cv2.distanceTransform(im, cv2.DIST_L2, 5)-cv2.distanceTransform(1-im, cv2.DIST_L2, 5))*h; return cv2.remap(d.astype(np.float32), ((a-lo[0])/h).astype(np.float32), ((b-lo[1])/h).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def stitch(s, d, inside=.0018, long=.0023, gap=.0009, wide=.0006, colour=TRIM, only=None, tint=.92):
        """A seam along the border of an area, `inside` metres from it."""
        on = (d > inside).astype(np.uint8); C, _ = cv2.findContours(on, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); T = np.zeros(d.shape, np.float32); G = np.zeros(d.shape, np.float32); h, w = d.shape
        for c in C:
            c = c[:, 0]; ok = (c[:, 0] > 1) & (c[:, 0] < w-2) & (c[:, 1] > 1) & (c[:, 1] < h-2)
            if only is not None:
                ok &= only[c[:, 1], c[:, 0]]
            if ok.sum() < 8:
                continue
            f = cv2.GaussianBlur(np.pad(c.astype(np.float32), ((8, 8), (0, 0)), mode='wrap')[None], (0, 0), 3.)[0][8:-8] if len(c) > 20 else c.astype(np.float32); p = s.P[c[:, 1], c[:, 0]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; k = (l % (long+gap)) < long; t = max(1, int(round(wide/s.mm)))
            for i in np.flatnonzero(ok[:-1] & ok[1:]):
                a, b = (tuple(int(round(q*16)) for q in f[j]) for j in (i, i+1)); cv2.line(G, a, b, 1., t+2, cv2.LINE_AA, 4)
                if k[i]:
                    cv2.line(T, a, b, 1., t, cv2.LINE_AA, 4)
        G = cv2.GaussianBlur(G, (0, 0), 1.2); T = cv2.GaussianBlur(T, (0, 0), .6); T = np.clip(T*1.15, 0, 1); s.high += -.00022*G+.00042*T; s.shade *= 1-.28*G*(1-T); c = np.zeros(4, np.float32); c[colour] = 1; s.mask += (c-s.mask)*T[..., None]; s.shade += (tint-s.shade)*T*.8; s.rough += (.6-s.rough)*T

    def hole(s, middle, radius, ring=0., colour=TRIM, metal=False):
        """A punched hole, with a flat ring round it if ring > 0."""
        d = np.linalg.norm(s.P-np.asarray(middle), axis=-1)
        if ring:
            k = smooth(radius+ring-d, -.0003, .0003).astype(np.float32); c = np.zeros(4, np.float32); c[colour] = 1; s.mask += (c-s.mask)*k[..., None]; s.high += .0005*k; s.rough += (.35-s.rough)*k; s.metal += (float(metal)-s.metal)*k
        k = smooth(radius-d, -.0003, .0003).astype(np.float32); s.shade *= 1-.93*k; s.high -= .0016*k; s.metal *= 1-k

    # ---- materials
    def suede(s, k=1.):
        a = layers(s.P, .0011, 1); b = layers(s.P, .018, 5); s.shade *= 1+k*(.10*a+.12*b); s.high += k*.00007*a; s.rough[:] = np.maximum(s.rough, .93)

    def grain(s, size=.0021, deep=.00009, rough=.46, k=1.):
        """Leather: small cushions with fine valleys."""
        from scipy.spatial import cKDTree
        lo = s.P.reshape(-1, 3); q = np.floor(lo/size).astype(np.int64); best = np.full((2, len(lo)), 9., np.float32)
        for i in range(27):
            c = q+(i % 3-1, i//3 % 3-1, i//9-1); r = (c*np.array([73856093, 19349663, 83492791])).sum(1); r = np.stack([((r*m+11) % 1009)/1009 for m in (15731, 789221, 41617)], 1); d = np.linalg.norm((c+.5+.42*(2*r-1))*size-lo, axis=1).astype(np.float32)/size; m = d < best[0]; best[1] = np.where(m, best[0], np.minimum(best[1], d)); best[0] = np.where(m, d, best[0])
        e = (best[1]-best[0]).reshape(s.shade.shape); v = smooth(e, .02, .22); s.high += (deep*k*v).astype(np.float32); s.shade *= (1-.10*k*(1-v)+.05*layers(s.P, .03, 3)).astype(np.float32); s.rough[:] = rough+.10*(1-v)

    def plain(s, rough=.4, k=1.): s.rough[:] = rough+.05*layers(s.P, .004, 2); s.high += k*.00002*layers(s.P, .0016, 4); s.shade *= 1+.04*layers(s.P, .03, 3)

    def weave(s, a, b, size=.0013, deep=.00016, rough=.86, only=1.):
        """Canvas: threads over and under. a, b: metres in both directions."""
        p, q = a/size, b/size; f = (np.floor(p)+np.floor(q)) % 2; h = np.where(f > 0, np.abs(np.sin(np.pi*p))*(.65+.35*np.abs(np.sin(np.pi*q))), np.abs(np.sin(np.pi*q))*(.65+.35*np.abs(np.sin(np.pi*p)))); s.high += (deep*h*only).astype(np.float32); s.shade *= (1+only*(.30*(h-.72)+.06*noise(s.P, .0016, 9))).astype(np.float32); s.rough += ((rough-s.rough)*only).astype(np.float32)

    def knit(s, a, b, size=.0024, deep=.0003, holes=None):
        """Loops of a knitted upper, with holes where holes (0..1) says so."""
        p, q = a/size, b/size*.8; q = q+.5*(np.floor(p) % 2); u, v = p % 1-.5, q % 1-.5; e = np.abs(np.abs(u)*1.6+np.abs(v)-.62); h = 1-smooth(e, .0, .34); s.high += (deep*h).astype(np.float32); s.shade *= (1+.22*(h-.55)).astype(np.float32)
        if holes is not None:
            o = 1-smooth(np.hypot(u, v), .16, .30); s.shade *= (1-.62*o*holes).astype(np.float32); s.high -= (.0004*o*holes).astype(np.float32)
        s.rough[:] = .9

    def plush(s, size=.0042, deep=.0016):
        """Curly teddy cloth."""
        w = s.P+.0018*np.stack([noise(s.P, .004, k) for k in (21, 22, 23)], -1); a = np.abs(noise(w, size, 11)); b = np.abs(noise(w, size*.55, 12)); c = np.abs(noise(w, size*.28, 13)); h = 1-(.5*a+.32*b+.18*c); s.high += (deep*h).astype(np.float32); s.shade *= (.70+.42*h).astype(np.float32); s.rough[:] = 1.

    def rubber(s, rough=.62): s.rough[:] = rough+.06*noise(s.P, .002, 6); s.shade *= 1+.03*layers(s.P, .02, 8); s.high += .00001*noise(s.P, .0009, 7)
    def groove(s, d, wide=.0008, deep=.0006, dark=.35): k = np.exp(-(d/wide)**2).astype(np.float32); s.high -= deep*k; s.shade *= 1-dark*k
    def tread(s, h, deep=.0022):
        """h: 0 in the grooves, 1 on the blocks."""
        h = h.astype(np.float32); s.high += deep*h; s.shade *= .62+.38*h

    def relief(s):
        """Directions of the surface for the normal picture."""
        gy, gx = np.gradient(s.high); n = unit(np.stack([-gx/s.px[..., 1], gy/s.px[..., 0], np.ones_like(gx)], -1)); return n


def lookup(part, h, w):
    """Every pixel of a picture h x w of a net: places, metres, directions, size of a pixel."""
    P = np.concatenate([part.P, part.P[:, :1]], 1) if part.wrap else part.P; N = part.normals(); N = np.concatenate([N, N[:, :1]], 1) if part.wrap else N; r, c = P.shape[:2]; su, sv = scale(part); gu = np.interp((np.arange(w)+.5)/w, su, np.arange(c)); gv = np.interp((np.arange(h)+.5)/h, sv, np.arange(r)); mx, my = np.meshgrid(gu.astype(np.float32), gv.astype(np.float32)); f = lambda a, how=cv2.INTER_LINEAR: cv2.remap(a.astype(np.float32), mx, my, how, borderMode=cv2.BORDER_REPLICATE)
    p = np.stack([f(P[..., k]) for k in range(3)], -1); n = unit(np.stack([f(N[..., k]) for k in range(3)], -1)); lu, lv = np.linalg.norm(np.diff(P, axis=1), axis=2), np.linalg.norm(np.diff(P, axis=0), axis=2); U = np.c_[np.zeros(r), np.cumsum(lu, 1)]; V = np.r_[np.zeros((1, c)), np.cumsum(lv, 0)]; U, V = f(U), f(V); px = np.stack([np.maximum(np.abs(np.gradient(V, axis=0)), 2e-5), np.maximum(np.abs(np.gradient(U, axis=1)), 2e-5)], -1); return p, U, V, n, my, px, (mx, my)


def scale(part):
    """Where the rows and columns lie in the picture, 0..1, by their mean distances."""
    P = np.concatenate([part.P, part.P[:, :1]], 1) if part.wrap else part.P; a = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)+1e-5; b = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)+1e-5; return np.r_[0, np.cumsum(a)]/a.sum(), np.r_[0, np.cumsum(b)]/b.sum()


def size(part):
    P = np.concatenate([part.P, part.P[:, :1]], 1) if part.wrap else part.P; return np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1).max(), np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).mean()
