"""Fine expression lines as a height picture on the UV map of the head: red = forehead, green = between the brows and nose root, blue = beside nose and mouth and outside the eyes.
    python lines.py HEAD.npz OUT.png         HEAD.npz: v (mean of the four faces, points of HS_Face), uv, vi (loop to point), ls (loops per face), mat
The mesh of the head is too coarse for them (points 4 to 6 mm apart on the forehead). Drawn by formula, no picture source."""
import sys

import cv2
import numpy as np
from scipy.interpolate import LinearNDInterpolator

SIZE, LOW, SPAN = 1024, -1., 1.5                                    # stored value 0..1 stands for LOW..LOW+SPAN


def seg(p, q):
    """Distance to a polyline, and how far along it (0..1), for points p (n,2)."""
    q = np.array(q, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; best = np.full(len(p), 9.); at = np.zeros(len(p))
    for i in range(len(q)-1):
        d = q[i+1]-q[i]; t = np.clip(((p-q[i])@d)/(d@d), 0, 1); r = np.linalg.norm(p-q[i]-t[:, None]*d, axis=1); k = r < best; best[k] = r[k]; at[k] = (L[i]+t[k]*np.linalg.norm(d))/L[-1]
    return best, at


def curve(points, n=24):
    p = np.array(points, float); t = np.linspace(0, len(p)-1, n); from_ = np.arange(len(p)); from scipy.interpolate import CubicSpline
    return CubicSpline(from_, p)(t)


def crease(p, line, width, ends=(.25, .25), depth=1.):
    """A soft furrow with a low bank on both sides, running out at its ends."""
    r, t = seg(p, line); s = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1)); f = s(t/ends[0])*s((1-t)/ends[1]); return depth*f*(-np.exp(-(r/width)**2)+.3*np.exp(-((r-2.2*width)/(1.1*width))**2))


def heights(x, z):
    p = np.c_[np.abs(x), z]; full = np.c_[x, z]; R = sum(crease(full, curve([(-.041, h-.0045), (-.024, h+.0012), (-.010, h+.0002), (0, h-.0010), (.011, h+.0004), (.024, h+.0010), (.041, h-.0048)], 40), .00125, (.22, .22), d) for h, d in ((.0345, .8), (.0425, 1.), (.0510, .75)))
    G = crease(p, curve([(.0062, .0120), (.0052, .0180), (.0060, .0250), (.0078, .0310)]), .0017, (.4, .55), .85)+crease(full, curve([(-.0085, .0062), (0, .0048), (.0085, .0062)]), .0011, (.4, .4), .7)
    B = crease(p, curve([(.0150, -.0400), (.0205, -.0465), (.0252, -.0545), (.0280, -.0640), (.0282, -.0710)]), .0017, (.25, .55), 1.)+sum(crease(p, curve([(.0505, a), (.0545, b), (.0590, c)]), .0008, (.45, .6), .6) for a, b, c in ((.0030, .0050, .0085), (-.0010, -.0010, .0000), (-.0050, -.0072, -.0090)))
    return np.stack([R, G, B], -1)


def main(head, out):
    d = np.load(head, allow_pickle=True); v, uv, vi, mat, ls = d['v'], d['uv'], d['vi'], d['mat'], d['ls']; k = np.concatenate([list(l) for l, m in zip(ls, mat) if m == 0 and (v[vi[list(l)], 1] < .035).all() and vi[list(l)].max() < 15553]); c = (np.arange(SIZE)+.5)/SIZE; U, V = np.meshgrid(c, 1-c); f = LinearNDInterpolator(uv[k], v[vi[k]][:, [0, 2]]); lo, hi = uv[k].min(0), uv[k].max(0); m = (U > lo[0]) & (U < hi[0]) & (V > lo[1]) & (V < hi[1]); q = np.full((SIZE, SIZE, 2), np.nan); q[m] = f(np.c_[U[m], V[m]]); ok = np.isfinite(q[..., 0]); h = np.zeros((SIZE, SIZE, 3)); h[ok] = heights(q[ok][:, 0], q[ok][:, 1])
    cv2.imwrite(out, np.round((h[..., ::-1]-LOW)/SPAN*65535).clip(0, 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print('LINES', h.min((0, 1)).round(2), h.max((0, 1)).round(2), 'left half', round(float((U[ok] > .5).mean()), 3))


if __name__ == '__main__':
    main(*sys.argv[1:3])
