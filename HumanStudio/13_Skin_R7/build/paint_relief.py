"""The relief of the skin: pores, fine furrows, small bumps, the folds of the lids and the creases of the lips. Painted by a script on the surface, in thousandths of a millimetre. No photograph and no scan.
    python build/paint_relief.py          reads data/face_shape.npz
Writes data/Face_Relief.png, 4096 points, about 0.1 mm each: red and green are the slope of the skin (a normal map for any engine), blue is how deep a point lies in a pore or furrow, alpha is fine redness with small vessels (.5 = none).
Writes data/Skin_Tile.png, 2048 points for 40 mm, repeats without a seam: height of the fine net that covers the whole body, and Skin_Tile_Normal.png, the same as a normal map for engines."""
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paint_face as F                                                                     # noqa: E402

OUT, FINE = F.OUT, F.FINE; ease, noise, blob = F.ease, F.noise, F.blob; PNG = [cv2.IMWRITE_PNG_COMPRESSION, 9]


def scatter(p, mm, seed, weight=None):
    """Points on the surface, evenly spread, never closer than about .62 mm times the spacing."""
    r = np.random.default_rng(seed); n = int(min(len(p), 62000/mm**2)); q = p[r.choice(len(p), n, replace=False, p=None if weight is None else weight/weight.sum())]; keep = np.ones(len(q), bool); pairs = cKDTree(q).query_pairs(mm*.62, output_type='ndarray'); pairs = pairs[np.argsort(pairs.max(1))]
    for a, b in pairs:
        if keep[a] and keep[b]:
            keep[max(a, b)] = False
    return q[keep]


def stretched(p, q, along, by, k=5):
    """Distances to the nearest scattered points when the skin is pulled along a direction by a factor: nearest, second nearest, number of the nearest."""
    d, i = cKDTree(q).query(p, k=k, workers=-1); e = np.empty_like(d)
    for j in range(k):
        v = p-q[i[:, j]]; a = (v*along).sum(1); e[:, j] = np.sqrt(np.maximum((v*v).sum(1)-(1-1/by**2)*a*a, 0))
    o = np.argsort(e, 1)[:, :2]; r = np.arange(len(p)); return e[r, o[:, 0]], e[r, o[:, 1]], i[r, o[:, 0]]


def slopes(h, P, cov):
    """Height in mm on the texture to the slope in the directions of the texture, as an engine expects it."""
    fill = np.stack([F.spread(P[..., i], cov, 6) for i in range(3)], -1) if not cov.all() else P; fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 2.); h = h.astype(np.float32); gx, gy = (cv2.Scharr(fill, cv2.CV_32F, *a, scale=1/32.) for a in ((1, 0), (0, 1))); gy = -gy
    lx = np.maximum(np.linalg.norm(gx, axis=2), 1e-4); t = gx/lx[..., None]; c = (gy*t).sum(2); b = gy-c[..., None]*t; ly = np.maximum(np.linalg.norm(b, axis=2), 1e-4); hx, hy = cv2.Scharr(h, cv2.CV_32F, 1, 0, scale=1/32.), -cv2.Scharr(h, cv2.CV_32F, 0, 1, scale=1/32.); st = hx/lx; sb = (hy-st*c)/ly; return st, sb


def vessels(p, n_, w, tree, count=150):
    """Small vessels below the skin: thin lines that wander and fork."""
    r = np.random.default_rng(12); out = np.zeros(len(p), np.float32); todo = [(p[i], None, .9*np.exp(r.normal(-.1, .3)), 0) for i in r.choice(len(p), count, p=w/w.sum())]
    while todo:
        a, d, s, depth = todo.pop(); k = tree.query(a)[1]; m = n_[k]; d = r.normal(size=3) if d is None else d
        for step in range(int(r.integers(9, 26))):
            d = d-(d@m)*m; d /= np.linalg.norm(d)+1e-9; near = np.array(tree.query_ball_point(a, .22), int)
            if len(near):
                e = np.linalg.norm(p[near]-a, axis=1); out[near] = np.maximum(out[near], s*np.exp(-(e/.085)**2))
            a = a+d*.16; k = tree.query(a)[1]; a = .5*a+.5*p[k]; m = n_[k]; d = d+r.normal(0, .17, 3)
            if depth < 2 and r.random() < .035:
                todo.append((a.copy(), d+r.normal(0, .9, 3), s*.75, depth+1))
    return out


def face():
    t0 = time.time(); V = F.V; P, cov = F.raster(FINE, V, F.MAT == F.SKIN); nv = F._normals(); NN = F.raster(FINE, nv.astype(np.float32), F.MAT == F.SKIN)[0]; full = P[cov]; print('surface', len(full), 'points', round(time.time()-t0), 's')
    near = (full[:, 1] < 118) & (full[:, 2] < 70); p = full[near].astype(np.float64); n_ = NN[cov][near].astype(np.float64); n_ /= np.linalg.norm(n_, axis=1, keepdims=True)+1e-9; a = np.abs(p[:, 0]); side = np.sign(p[:, :1]); x, y, z = p.T
    mid = np.abs(V[:, 0]) < 2.; c = np.intersect1d(np.flatnonzero(mid), np.unique(F.T[F.MAT == F.SKIN])); nose_ = V[c[(V[c, 2] < -15) & (V[c, 2] > -52)]]; tip = nose_[nose_[:, 1].argmin()]; up, dn = F.curves(); m = np.c_[a, y, z]; du, dd = cKDTree(up).query(m)[0], cKDTree(dn).query(m)[0]; lid = np.minimum(du, dd); above = z > np.interp(a, up[:, 0], up[:, 2]); lipv = V[np.unique(F.T[F.MAT == F.LIPS])]; dl = cKDTree(lipv).query(p)[0]
    # ---------------------------------------------------------------- where: 0 none, 1 much
    front = ease((62-y)/34); nose = np.exp(-.5*((x/13.5)**2+((z-tip[2]-5)/14)**2))*(y < 8); cheek = blob(p, np.array([27., -6., -31.]), (14, 13, 24)); wide = blob(p, np.array([42., 8., -38.]), (22, 22, 30)); brow = np.exp(-.5*((x/18)**2+((z-20)/13)**2))*(y < 30); chin = np.exp(-.5*((x/15)**2+((z+92)/9)**2))*(y < 40); fore = ease((z-14)/12)*front; calm = ease((lid-3.5)/6)*ease((dl-1.2)/2.5); under = np.exp(-.5*((dd-7)/5.)**2)*(~above); neck = ease((-z-100)/16)
    # ---------------------------------------------------------------- which way the skin is pulled: down and outwards on the cheek, across on the forehead, around the eye at the lid
    d = np.c_[side[:, 0]*(.55*wide+.25), 0*x, -np.ones(len(p))]; d = d*(1-fore[:, None])+fore[:, None]*np.c_[np.ones(len(p)), 0*x, 0*x]; d -= (d*n_).sum(1)[:, None]*n_; d /= np.linalg.norm(d, axis=1, keepdims=True)+1e-9
    h = np.zeros(len(p)); cav = np.zeros(len(p)); r = np.random.default_rng(3)
    # large pores: nose, inner cheek, between the brows, chin
    for mm, seed, lo, size, sig, depth, part in ((1.06, 1, .0, .140, .26, 120., 1.05*nose+1.0*cheek+.50*brow+.62*chin+.16*wide), (.62, 2, .22, .088, .24, 62., .8*nose+.75*cheek+.7*brow+.7*chin+.55*wide+.45*fore)):
        q = scatter(p, mm, seed); e1, e2, i = stretched(p, q, d, 1+.55*np.clip(cheek+wide, 0, 1)); rad = (size*np.exp(r.normal(0, sig, len(q))))[i]*(.80+.42*np.clip(part, 0, 1.2)); deep = (.35+.95*r.random(len(q))**1.4)[i]; w = np.clip(lo+part, 0, 1.25)*calm*front; hole = np.exp(-(e1/rad)**2.4); h += w*deep*depth*(-hole+.16*np.exp(-((e1-1.9*rad)/(.75*rad))**2)); cav = np.maximum(cav, np.clip(w*deep*(1.05 if mm > 1 else .60), 0, 1)*np.exp(-(e1/(rad*.95))**2)); print('pores', mm, 'mm:', len(q), round(time.time()-t0), 's')
    # the net of furrows, two sizes; long across the forehead, fine at the lids
    warp = np.c_[tuple(.34*noise(p, 3.1, 1, 51+i)+.19*noise(p, .95, 1, 61+i) for i in range(3))]
    for mm, seed, width, depth, by in ((1.02, 5, .125, 62., 1+.75*fore+.35*neck), (.50, 6, .075, 30., 1+.35*fore)):
        q = scatter(p, mm, seed); e1, e2, i = stretched(p+warp*mm**.7, q, d, by); g = np.exp(-(np.maximum(e2-e1, 0)/width)**1.6)*np.clip(.55+.55*noise(p, 3.1, 2, seed+60), .1, 1.2); w = (.62+.55*fore+.45*wide+.35*neck+.30*chin)*ease((lid-1.)/3)*ease((dl-.4)/1.5); h -= w*depth*g; cav = np.maximum(cav, .30*np.clip(w, 0, 1)*g*(depth/62)); h += w*depth*.35*np.clip(1-e1/(mm*.6), 0, 1); print('net', mm, 'mm:', len(q), round(time.time()-t0), 's')
    # small bumps, the uneven ground
    h += (34*noise(p, 4.6, 2, 71)+30*noise(p, 2.1, 2, 72)+15*noise(p, .9, 2, 73))*(.45+.55*np.clip(chin+cheek+.5*fore+.6*wide+.4*nose, 0, 1))*calm+8.*noise(p, .45, 2, 74)
    # folds that every lid has, along the edge of the lid; soft lines under the eye; across the throat
    wob = lambda s, mm: noise(p, mm, 2, s); u = np.interp(a, up[:, 0], np.linspace(0, 1, len(up))); ridge = lambda f, w: -np.exp(-((f-np.round(f))/w)**2); near_ = ease((13-dd)/5)*ease((dd-1.2)/1.5)*(~above)*ease((a-14)/6); h += near_*34*ridge(dd/1.55+.55*wob(81, 5.)+.25*wob(82, 1.6), .16)*np.clip(.55+.7*wob(83, 3.), 0, 1.2)
    top = above*ease((8.5-du)/3)*ease((du-.6)/1.2); h += top*24*ridge(du/.95+.5*wob(84, 4.)+.3*wob(85, 1.3), .18)*np.clip(.5+.7*wob(86, 2.5), 0, 1.2); h += (top+near_)*18*ridge(a/.62+.9*wob(87, 3.), .20)*np.clip(.4+.7*wob(88, 2.), 0, 1)
    h += fore*24*ridge((z+.0016*x*x)/7.3+.35*wob(89, 16.)+.06*wob(90, 2.2), .035)*np.clip(.55+.9*wob(91, 11.), 0, 1.2); h += neck*(y < 80)*26*ridge((z+.10*y)/6.1+.45*wob(92, 14.)+.10*wob(93, 2.), .05)*np.clip(.4+.9*wob(94, 9.), 0, 1)
    fade = ease((116-y)/22)*ease((68-z)/14); h *= fade; cav *= fade
    # fine redness: speckle, little halos, small vessels
    tree = cKDTree(p); w = np.clip(1.3*blob(p, np.array([36., 0., -31.]), (13, 14, 16))+1.5*np.exp(-.5*((a-15)/4.)**2-.5*((z-tip[2])/7)**2)*(y < 14)+.25*chin+.12*wide, 0, None)*calm*front+1e-6; ves = vessels(p, n_, w, tree); red = .5+(.10*noise(p, 1.5, 2, 101)+.075*noise(p, .62, 2, 102)+.05*noise(p, .30, 1, 103))*(.6+.6*np.clip(cheek+wide+nose, 0, 1))*fade+.24*ves; print('vessels', round(time.time()-t0), 's')
    # ---------------------------------------------------------------- lips: creases that fork, and a fine grain
    Q, lc = F.raster(FINE, V, F.MAT == F.LIPS); q = Q[lc].astype(np.float64); edge = F._border(F.LIPS, F.SKIN); de = cKDTree(edge).query(q)[0]; middle = np.median(edge[:, 2]); lh = np.zeros(len(q)); lcav = np.zeros(len(q))
    for step, width, depth, seed in ((1.55, .13, 74., 31), (.82, .115, 42., 32), (.45, .13, 20., 33)):
        s = q[:, 0]*(1-.022*np.abs(q[:, 2]-middle))+step*(.55*noise(q*[1, .30, .30], 2.6, 2, seed)+.18*noise(q, .8, 2, seed+5)); k = np.floor(s/step).astype(int); f = s/step-k-.5; r2 = np.random.default_rng(seed); shift, power, long_ = r2.uniform(-.28, .28, 512), r2.uniform(.15, 1.1, 512), r2.uniform(3., 9., 512); g = np.exp(-(np.abs(f-shift[k % 512])/width)**1.7)*power[k % 512]*ease((long_[k % 512]-de)/2.2)*ease(de/1.1); lh -= depth*g; lcav = np.maximum(lcav, g*depth/80)
    e, i = cKDTree(scatter(q, .42, 35)).query(q, k=2, workers=-1); lh -= 13*np.exp(-((e[:, 1]-e[:, 0])/.08)**1.5); lh += 9*noise(q, 1.5, 2, 36)
    H = np.zeros((FINE, FINE), np.float32); C = np.zeros_like(H); A = np.full_like(H, .5); k = np.flatnonzero(cov.ravel())[near]; H.ravel()[k] = h; C.ravel()[k] = cav; A.ravel()[k] = red; H[lc] = lh; C[lc] = np.clip(lcav, 0, 1); both = cov | lc; H = cv2.GaussianBlur(F.spread(H, both, 30), (0, 0), .55); PP = np.where(lc[..., None], Q, P); PP[~both] = 0
    s1 = slopes(H/1000., P, cov); s2 = slopes(H/1000., Q, lc); st, sb = (np.where(lc, b_, a_) for a_, b_ in zip(s1, s2)); st, sb = F.spread(st, both, 10), F.spread(sb, both, 10); top_ = np.percentile(np.hypot(st, sb)[both], [50, 95, 99.9]); print('slope, middle, 95 and 99.9 of 100:', top_.round(3))
    n = np.dstack([-st, -sb, np.ones_like(st)]); n /= np.linalg.norm(n, axis=2, keepdims=True); im = np.dstack([.5+.5*n[..., 0], .5+.5*n[..., 1], C, A]); save('Face_Relief', im); np.save('/tmp/face_height.npy', H.astype(np.float16)) if '--keep' in sys.argv else None; print('done', round(time.time()-t0), 's')


def save(name, im):
    im = np.clip(im, 0, 1); im = im if im.ndim == 2 else im[..., [2, 1, 0, 3]] if im.shape[2] == 4 else im[..., ::-1]; cv2.imwrite(str(OUT/f'{name}.png'), (im*255).round().astype(np.uint8), PNG); print(name, (OUT/f'{name}.png').stat().st_size//1024, 'kB')


def ring(p, mm, seed, size, by=1., jitter=.42):
    """The same kind of cells on a square that repeats: x is pulled by a factor."""
    r = np.random.default_rng(seed); nx, ny = int(round(size/(mm*by))), int(round(size/mm)); g = np.stack(np.meshgrid(np.arange(nx), np.arange(ny)), -1).reshape(-1, 2).astype(float); g[:, 0] += .5*(g[:, 1] % 2); g = (g+.5+r.uniform(-jitter, jitter, g.shape)) % [nx, ny]; g *= [size/nx/by, size/ny]; box = np.array([size/by, size]); q = p % size*[1/by, 1]; d, i = cKDTree(g % box, boxsize=box).query(q % box, k=2, workers=-1); return d[:, 0], d[:, 1], i[:, 0], len(g)


def soft(p, mm, seed, size):
    """Noise that repeats."""
    k = max(int(round(size/mm)), 1); g = np.random.default_rng(seed).random((k, k)).astype(np.float32)-.5; return map_coordinates(g, (p % size/size*k).T[::-1], order=3, mode='grid-wrap')*2.2


def tile(size=40., n=2048):
    c = (np.arange(n)+.5)*size/n; p = np.stack(np.meshgrid(c, c), -1).reshape(-1, 2); w = p+np.stack([.34*soft(p, 3.4, 1, size)+.12*soft(p, .9, 2, size), .34*soft(p, 3.4, 3, size)+.12*soft(p, .9, 4, size)], 1); h = np.zeros(len(p)); r = np.random.default_rng(8)
    for mm, seed, width, depth, by in ((.92, 11, .125, 1., 1.35), (.48, 12, .075, .52, 1.2), (.23, 13, .045, .22, 1.)):
        a, b, i, k = ring(w, mm, seed, size, by); h -= depth*np.exp(-((b-a)/width)**1.5)*(.70+.42*np.clip(soft(p, mm*2.6, seed+9, size)+.5, 0, 1)); h += depth*.30*np.clip(1-a/(mm*.62), 0, 1); print('tile', mm, k)
    a, b, i, k = ring(w, 2.9, 14, size, 1., .40); rad = r.uniform(.10, .19, k)[i]; h += -1.25*np.exp(-(a/rad)**2.2)+.42*np.exp(-((a-.33)/.17)**2); h += .22*soft(p, 1.7, 15, size)+.16*soft(p, .11, 16, size); h = h.reshape(n, n).astype(np.float32); h -= h.mean(); s = np.percentile(np.abs(h), 99.7); im = np.clip(.5+.5*h/s, 0, 1); save('Skin_Tile', im); print('one unit of the tile is', round(float(1/(.5/s)), 2), 'steps from black to white')
    q = np.pad(im, 2, mode='wrap'); k = .060/(size/n); sx, sy = (np.roll(im, -1, 1)-np.roll(im, 1, 1))/2*k, -(np.roll(im, -1, 0)-np.roll(im, 1, 0))/2*k; v = np.dstack([-sx, -sy, np.ones_like(sx)]); v /= np.linalg.norm(v, axis=2, keepdims=True); save('Skin_Tile_Normal', .5+.5*v)


if __name__ == '__main__':
    if '--face' not in sys.argv:
        tile()
    if '--tile' not in sys.argv:
        face()
