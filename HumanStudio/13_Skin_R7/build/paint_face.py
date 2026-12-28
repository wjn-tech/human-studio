"""Paint the skin of the face from nothing: no photograph, no picture of a person. Everything is placed on the surface in millimetres and then unrolled into the texture space of the face.
    blender -b --python build/paint_face.py          reads the shape from ../11_Rig_R5/HS_Character.blend or data/face_shape.npz
Writes data/Face_Blood.png (blood, melanin, freckles), Face_Makeup.png (blush, eye shadow, liner), Face_Light.png (contour, highlight, shine), Face_Detail.png (height of pores and lip creases), Face_Dark.png (nostrils and hollows, where a flush shows)."""
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]; OUT = HERE/'data'; SIZE, FINE = 2048, 4096; SKIN, LIPS = 0, 7
rng = np.random.default_rng(7)
Z = np.load(OUT/'face_shape.npz'); T, L, MAT, UV, V = Z['tri'], Z['loop'], Z['mat'], Z['uv'], Z['v1']*1000.                     # millimetres


def raster(size, cols, sel):
    """Values per vertex to a picture in texture space."""
    out = np.zeros((size, size, cols.shape[1]), np.float32); cov = np.zeros((size, size), bool)
    for t, l in zip(T[sel], L[sel]):
        p = UV[l]*[size, -size]+[0, size]-.5; x0, y0 = np.maximum(np.floor(p.min(0)).astype(int)-2, 0); x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int)+2, size-1)
        X, Y = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1)); a, b, c = p; d = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d) < 1e-9 or X.size == 0:
            continue
        u = ((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/d; w = ((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/d; q = 1-u-w; near = np.minimum(np.minimum(u, w), q); inside = near > -1e-4; k = inside | ((near > -.35) & ~cov[Y, X])
        y, x = Y[k], X[k]; out[y, x] = u[k][:, None]*cols[t[0]]+w[k][:, None]*cols[t[1]]+q[k][:, None]*cols[t[2]]; cov[Y[inside], X[inside]] = True
    return out, cov


def spread(im, cov, n=24):
    """Fill the gaps around the islands with the nearest colour, so that no seam shows."""
    from scipy.ndimage import distance_transform_edt
    d, i = distance_transform_edt(~cov, return_indices=True); out = im[i[0], i[1]]; far = np.clip((d-n)/n, 0, 1)[..., None] if im.ndim == 3 else np.clip((d-n)/n, 0, 1); mean = im[cov].mean(0); return out*(1-far)+mean*far


_lat = rng.random((64, 64, 64)).astype(np.float32)


def noise(p, mm, octaves=1, seed=0):
    """Soft noise in space, -1..1, with features of the given size."""
    o, a, w = np.zeros(len(p), np.float32), 1., 0.
    for i in range(octaves):
        o += a*(map_coordinates(_lat, ((p/mm+seed*17.3+i*7.1) % 64).T, order=2, mode='grid-wrap', prefilter=False)-.5); w += a; a *= .5; mm /= 2.
    return o*3.6/w


def blob(p, at, size, turn=0.):
    """Soft spot on both sides of the face. size: across, up, deep in mm; turn: outer end up, degrees."""
    q = np.c_[np.abs(p[:, 0])-at[0], p[:, 1]-at[1], p[:, 2]-at[2]]; c, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn)); x, z = c*q[:, 0]+s_*q[:, 2], -s_*q[:, 0]+c*q[:, 2]; return np.exp(-.5*((x/size[0])**2+(z/size[1])**2+(q[:, 1]/size[2])**2))


ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))


def curves():
    """Edge of the lids: the roots of the lashes, upper and lower, on one side, sorted from the nose outwards."""
    v = Z['lash_root']*1000.; v[:, 0] = np.abs(v[:, 0]); up = Z['lash_upper']; o = []
    for k in (up, ~up):
        q = v[k]; q = q[np.argsort(q[:, 0])]; t = np.linspace(q[0, 0], q[-1, 0], 60); o.append(np.c_[t, np.array([gaussian_filter(np.interp(t, q[:, 0], q[:, i]), 3, mode='nearest') for i in (1, 2)]).T])
    return o


def main():
    P, cov = raster(SIZE, V, MAT == SKIN); p = P[cov]; ax = np.abs(p[:, 0]); x, y, z = p.T
    # places on this face, mm: measured from the mesh itself
    mid = np.abs(V[:, 0]) < 2.; skinv = np.unique(T[MAT == SKIN]); lipv = np.unique(T[MAT == LIPS]); c = np.intersect1d(np.flatnonzero(mid), skinv)
    nose = V[c[(V[c, 2] < -15) & (V[c, 2] > -52)]]; tip = nose[nose[:, 1].argmin()]; low = V[c[(V[c, 2] < -90) & (V[c, 2] > -106)]]; chin = low[low[:, 1].argmin()]; lip = V[lipv]; wing = V[skinv][(V[skinv][:, 2] < tip[2]+8) & (V[skinv][:, 2] > tip[2]-10) & (np.abs(V[skinv][:, 0]) > 11) & (np.abs(V[skinv][:, 0]) < 18)]; wing = np.array([np.abs(wing[:, 0]).mean(), np.sort(wing[:, 1])[:20].mean(), tip[2]-2.])
    front = lambda X_, Z_: V[skinv][np.argmin((np.abs(V[skinv][:, 0])-X_)**2+(V[skinv][:, 2]-Z_)**2+(V[skinv][:, 1] > 60)*1e6), 1]
    at = lambda X_, Z_: np.array([X_, front(X_, Z_), Z_]); print('tip', tip.round(1), 'chin', chin.round(1), 'wing', wing.round(1), 'lips', lip.min(0).round(1), lip.max(0).round(1))
    up, dn = curves(); tu, td = cKDTree(up), cKDTree(dn); du, iu = tu.query(p*[0, 1, 1]+np.c_[ax, 0*ax, 0*ax]); dd, idn = td.query(p*[0, 1, 1]+np.c_[ax, 0*ax, 0*ax]); above = z > np.interp(ax, up[:, 0], up[:, 2]); eye = np.array([32., -10., 0.]); lidd = np.minimum(du, dd); inner, outer = up[0], up[-1]
    lipx = np.where(np.abs(x) < 24, 1., 0.); tl = cKDTree(lip); dl = tl.query(p)[0]; ear = (ax > 66) & (y > 48) & (y < 105) & (z < 28) & (z > -52); print('eye corners', inner.round(1), outer.round(1), 'ear pixels', ear.sum())
    ys, xs = np.nonzero(cov); eu, ev = np.abs((xs+.5)/SIZE-.5), 1-(ys+.5)/SIZE; earw = ease((1.12-np.hypot((eu-.282)/.043, (ev-.612)/.066))/.30)
    # ---------------------------------------------------------------- blood: where real faces are redder, in steps of the blood slider
    b = .115*blob(p, at(39, -31), (15, 11, 22), 18)+.05*blob(p, at(50, -24), (18, 14, 24), 25)+.03*blob(p, at(40, -58), (14, 14, 24))
    b += .085*np.exp(-.5*(np.linalg.norm(p-tip, axis=1)/8.5)**2)+.12*blob(p, wing, (4.5, 6, 9))+.04*blob(p, np.array([0, tip[1]+10, tip[2]+22]), (7, 14, 14))
    b += .11*np.exp(-.5*(np.linalg.norm((p-chin)*[.8, 1, 1.1], axis=1)/11.)**2)+.05*blob(p, np.array([0, lip[:, 1].min()+3, -64]), (17, 13, 14))+.10*np.exp(-(np.maximum(dl-.3, 0)/2.2)**2)+.20*earw
    b += .12*np.exp(-(lidd/2.6)**2)+.10*np.exp(-.5*(np.linalg.norm(p*[0, 1, 1]+np.c_[ax, 0*ax, 0*ax]-inner, axis=1)/4.5)**2)+.05*np.exp(-.5*(du/7.)**2)*above
    b += -.035*ease((z-18)/16)*ease((60-y)/30)-.045*ease((-z-96)/14)-.02*ease((y-60)/30)
    flush = np.clip(.16+3.4*np.maximum(b-.10*np.exp(-(np.maximum(dl-.3, 0)/2.2)**2)-.12*np.exp(-(lidd/2.6)**2), 0)+.35*blob(p, at(50, -34), (17, 17, 26), 20), 0, 1)*(.72+.28*ease((z+112)/26)); b += .030*noise(p, 9., 2, 1)+.022*noise(p, 3.2, 2, 2)+.016*noise(p, 1.1, 2, 3)
    # ---------------------------------------------------------------- melanin
    m = .035*np.exp(-.5*(np.linalg.norm((np.c_[ax, y, z]-np.array([inner[0]+7, inner[1]+1, -11]))*[.75, 1, 1.35], axis=1)/7.)**2)+.03*np.exp(-.5*((du-5)/4.)**2)*above+.02*ease((z-22)/20)+.03*ease((-z-98)/12)+.02*blob(p, np.array([0, lip[:, 1].min()+2, lip[:, 2].max()+6]), (13, 4, 12))+.05*np.exp(-(lidd/1.1)**2)+.03*earw
    m += .018*noise(p, 14., 2, 4)+.016*noise(p, 4.5, 2, 5)+.012*noise(p, 1.4, 2, 6)
    # ---------------------------------------------------------------- freckles: every dot has a rank, the slider lets them appear one after the other
    w = 1.*blob(p, at(29, -21), (17, 9, 24))+.9*np.exp(-.5*((x/9)**2+((z+20)/14)**2))*(y < 0)+.35*blob(p, at(48, -20), (16, 18, 24))+.07*ease((z-14)/14)*ease((48-y)/20)+.03*(y < 40); w *= ease((lidd-3)/3)*ease((dl-3)/3); w = np.clip(w, 0, 1)
    n = 3600; j = rng.choice(len(p), n, p=w**1.25/(w**1.25).sum()); r = np.exp(rng.normal(-.86, .30, n)); rank = rng.random(n)**.75; f = np.zeros(len(p), np.float32); tree = cKDTree(p)
    for q, rad, a in zip(p[j], r, rank):
        k = np.array(tree.query_ball_point(q, max(rad*2.4, .25)), int)
        if len(k) == 0:
            continue
        d = np.linalg.norm((p[k]-q)*(1+.45*noise(p[k], .8, 1, 9))[:, None], axis=1); f[k] = np.maximum(f[k], (.30+.70*a)*(1-ease((d/rad-.25)/1.5)))
    # ---------------------------------------------------------------- makeup zones
    blush = np.clip(1.0*blob(p, at(42, -29), (15, 9, 24), 28)+.85*blob(p, at(56, -17), (15, 9, 24), 38), 0, 1)**1.15*ease((lidd-4)/7)
    crease = np.interp(ax, up[:, 0], up[:, 0]*0+8.5); shadow = above*ease(1-(du-.5)/(crease+3))*ease((ax-inner[0]+3)/9)*ease((outer[0]+13-ax)/10)*ease((26-z)/10)*(y < 40)
    liner = np.maximum(above*np.exp(-(du/1.6)**2)*(.35+.65*ease((ax-inner[0])/16)), (~above)*np.exp(-(dd/1.5)**2)*.75*ease((ax-inner[0]-5)/14))
    contour = np.clip(.95*blob(p, at(58, -44), (17, 7, 26), 32)+.6*ease((-z-86)/12)*ease((ax-16)/16)*ease((62-y)/20)+.55*(ease((ax-5.5)/2.5)*ease((13-ax)/4)*ease((-z-2)/8)*ease((z-tip[2]-1)/8)*(y < 6))+.45*ease((z-34)/16)*ease((ax-30)/20), 0, 1)
    glow = np.clip(1.*blob(p, at(47, -15.5), (13, 4.5, 20), 26)+.9*np.exp(-.5*((x/2.4)**2+((z+18)/13)**2))*(y < 0)+.8*np.exp(-.5*(np.linalg.norm(p-tip, axis=1)/3.6)**2)+.55*np.exp(-.5*((x/3.4)**2+((z-lip[:, 2].max()-2)/1.6)**2))*(y < 0)+.45*np.exp(-.5*((x/15)**2+((z-26)/11)**2))*(y < 30)+.4*blob(p, np.array([32., front(32, 13), 13.]), (10, 2.2, 12), 8), 0, 1)*(1-np.exp(-(dd/8.)**2)*(~above))
    glow *= 1-ease(shadow*2.2); oil = np.clip(.95*np.exp(-.5*((x/9)**2+((z+22)/22)**2))*(y < 2)+.8*np.exp(-.5*((x/20)**2+((z-26)/14)**2))*(y < 30)+.55*np.exp(-.5*(np.linalg.norm(p-chin, axis=1)/9)**2)+.40*blob(p, at(46, -17), (14, 7, 22), 24)+.10*np.exp(-(lidd/4)**2)*above, 0, 1)*(1-.8*shadow)*(1-.9*np.exp(-(dd/9.)**2)*(~above))
    dark = np.clip(1-ease((np.linalg.norm((np.c_[ax, y, z]-_hole(tip))*[1, .8, 1], axis=1)-1.6)/3.2), 0, 1)*.9
    curl = np.clip(-_mean_curve()[cov]*3.2, 0, 1); dark = np.maximum(dark, curl*(ear | (np.linalg.norm(p-tip, axis=1) < 24))*.8)
    # ---------------------------------------------------------------- lips: their own island
    Q, lc = raster(SIZE, V, MAT == LIPS); q = Q[lc]; edge = _border(LIPS, SKIN); de = cKDTree(edge).query(q)[0]; inside = _border(LIPS, None, SKIN); di = cKDTree(inside).query(q)[0] if len(inside) else np.full(len(q), 9.)
    lb = .5+.030*noise(q, 2.6, 2, 11)+.02*noise(q, .9, 2, 12); lm = .5+.02*noise(q, 3., 2, 13); print('lip edge', len(edge), 'inner', len(inside), 'reach', de.max().round(1), di.max().round(1))
    full = np.exp(-.5*((q[:, 0]/9.)**2))*np.exp(-.5*((de-3.4)/2.)**2)
    pic = lambda a, b_, c_, la, lb_, lc_, fa=0.: _pack(cov, lc, (a, b_, c_), (la, lb_, lc_))
    save('Face_Blood', pic(.5+b, .5+m, f, lb, lm, 0*lb)); save('Face_Makeup', pic(blush, shadow, liner, ease(de/1.5), ease(1-di/3.2), full)); save('Face_Light', pic(contour, glow, oil, 0*lb, full, .7+0*lb))
    fine(up, dn, tip, dark, cov, flush); brows()


def brows():
    """Shade under the brow hairs, one channel for each of the four brow shapes, laid where the hairs of that face stand."""
    n = 1024; im = np.zeros((n, n, 4), np.float32)
    for k in range(4):
        P, cov = raster(n, Z[f'v{k+1}']*1000., MAT == SKIN); yx = np.argwhere(cov); d, i = cKDTree(P[cov]).query(Z[f'brow{k+1}']*1000.); a = np.zeros((n, n), np.float32); np.add.at(a, tuple(yx[i].T), 1.); a = gaussian_filter(a, 2.4); top = np.percentile(a[a > a.max()*.05], 80); im[..., k] = np.clip(a/top, 0, 1)**.8
    cv2.imwrite(str(OUT/'Face_Brow.png'), (gaussian_filter(im, (1.2, 1.2, 0))[..., [2, 1, 0, 3]]*255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])


def _put(cov, x):
    o = np.zeros(cov.shape, np.float32); o[cov] = x; return o


def _hole(tip):
    n = _normals(); k = np.unique(T[MAT == SKIN]); v = V[k]; q = (np.abs(v[:, 0]) > 2.5) & (np.abs(v[:, 0]) < 10) & (np.abs(v[:, 2]-tip[2]) < 14) & (v[:, 1] > tip[1]+5) & (v[:, 1] < tip[1]+22); w = v[q]; w = w[np.argsort(-w[:, 2])] if len(w) else v[:1]; deep = w[np.argsort(-w[:, 1])[:max(len(w)//8, 6)]]; h = np.array([np.abs(deep[:, 0]).mean(), deep[:, 1].mean()-3, deep[:, 2].mean()]); print('nostril', h.round(1)); return h


def _normals():
    n = np.zeros_like(V); f = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]])
    for i in range(3):
        np.add.at(n, T[:, i], f)
    return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def _mean_curve():
    """Hollows of the mesh (negative) and ridges, per mm, in texture space."""
    n = _normals(); e = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), axis=0); d = V[e[:, 1]]-V[e[:, 0]]; l = np.maximum((d*d).sum(1), 1e-6); k = ((n[e[:, 1]]-n[e[:, 0]])*d).sum(1)/l; a, c = np.zeros(len(V)), np.zeros(len(V))
    for i in range(2):
        np.add.at(a, e[:, i], k); np.add.at(c, e[:, i], 1)
    return gaussian_filter(raster(SIZE, (a/np.maximum(c, 1))[:, None].astype(np.float32), MAT == SKIN)[0][..., 0], 2)


def _border(m, other, not_=None):
    """Points along the edge between two materials; with other=None: edges where the material ends towards anything but not_."""
    from collections import defaultdict
    s = defaultdict(set); keep = []
    for t, k in zip(T, MAT):
        for i in range(3):
            s[tuple(sorted((t[i], t[(i+1) % 3])))].add(int(k))
    for (a, b), k in s.items():
        if m in k and ((other is not None and other in k) or (other is None and len(k) > 1 and not_ not in k)):
            keep.append((a, b))
    if not keep:
        return np.zeros((0, 3))
    keep = np.array(keep); w = np.linspace(0, 1, 12)[:, None, None]; return (V[keep[:, 0]]*(1-w)+V[keep[:, 1]]*w).reshape(-1, 3)


def _pack(cov, lc, a, l):
    im = np.zeros((SIZE, SIZE, 3), np.float32)
    for i in range(3):
        im[..., i][cov] = a[i]; im[..., i][lc] = l[i]
    c = cov | lc; return np.stack([spread(im[..., i], c) for i in range(3)], -1)


def save(name, im, bits=8):
    im = np.clip(im, 0, 1); im = im if im.ndim == 2 else im[..., ::-1]; d = rng.random(im.shape)-.5; cv2.imwrite(str(OUT/f'{name}.png'), np.clip(im*255+d*.9, 0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(name, (OUT/f'{name}.png').stat().st_size//1024, 'kB')


def _cells(p, mm, seed):
    """Distance to the nearest and second nearest of evenly scattered points on the surface, and the number of the nearest."""
    r = np.random.default_rng(seed); n = int(min(len(p), 45000/mm**2)); q = p[r.choice(len(p), n, replace=False)]; keep = np.ones(len(q), bool); pairs = cKDTree(q).query_pairs(mm*.62, output_type='ndarray')
    pairs = pairs[np.argsort(pairs.max(1))]
    for a, b in pairs:
        if keep[a] and keep[b]:
            keep[max(a, b)] = False
    q = q[keep]; d, i = cKDTree(q).query(p, k=2, workers=-1); return d[:, 0], d[:, 1], i[:, 0], len(q)


def fine(up, dn, tip, dark, cov2, flush):
    """Pores, the fine net of lines between them and the creases of the lips, as height: .5 is the skin, 1/255 is about 0.4 thousandths of a mm."""
    P, cov = raster(FINE, V, MAT == SKIN); full = P[cov]; ax = np.abs(full[:, 0]); near = (full[:, 1] < 70) & (full[:, 2] < 62) & (full[:, 2] > -118); p = full[near]; a = np.abs(p[:, 0]); h = np.zeros(len(full), np.float32)
    d1, d2, i, n = _cells(p, 1.15, 1); r = np.random.default_rng(3); size = np.exp(r.normal(-1.55, .28, n))[i]; deep = (.45+.9*r.random(n))[i]; print('pores', n)
    e1, e2, _, n2 = _cells(p, .55, 2); print('fine cells', n2)
    nose = np.exp(-.5*((p[:, 0]/13)**2+((p[:, 2]-tip[2]-6)/15)**2))*(p[:, 1] < 6); cheek = blob(p, np.array([27., -8., -32.]), (15, 13, 22)); brow = np.exp(-.5*((p[:, 0]/16)**2+((p[:, 2]-22)/12)**2)); chin = np.exp(-.5*((p[:, 0]/14)**2+((p[:, 2]+92)/9)**2))
    lid = np.minimum(cKDTree(up).query(np.c_[a, p[:, 1:]])[0], cKDTree(dn).query(np.c_[a, p[:, 1:]])[0]); calm = ease((lid-5)/7)
    pore = np.clip(.30+.75*nose+.70*cheek+.30*brow+.40*chin, 0, 1.25)*calm; net = (.35+.35*brow+.25*(1-calm))
    h[near] = -1.*pore*deep*np.exp(-(d1/size)**2)-.17*net*np.exp(-((e2-e1)/.10)**2)+.10*noise(p, 1.6, 3, 21)
    Q, lc = raster(FINE, V, MAT == LIPS); q = Q[lc]; edge = _border(LIPS, SKIN); de = cKDTree(edge).query(q)[0]; mid = np.median(edge[:, 2]); s = q[:, 0]*(1-.020*np.abs(q[:, 2]-mid))+.35*noise(q*[1, .35, .35], 2.4, 2, 31); g = lambda w, k: map_coordinates(np.random.default_rng(k).random(512).astype(np.float32), [(s/w+200) % 512], order=2, mode='grid-wrap', prefilter=False)
    lines = -np.clip(1-np.abs(g(1.05, 41)-.5)*7, 0, 1)*.9-np.clip(1-np.abs(g(.6, 42)-.5)*6, 0, 1)*.45; lh = lines*ease(de/1.4)*ease((9-de)/4)+.12*noise(q, .9, 2, 32)
    im = np.zeros((FINE, FINE), np.float32); im[cov] = h; im[lc] = lh; im = gaussian_filter(im, .6); im = spread(im, cov | lc, 40); save('Face_Detail', .62+im*.36)
    D_ = lambda x, s_: spread(gaussian_filter(_put(cov2, x), s_)/np.maximum(gaussian_filter(cov2.astype(np.float32), s_), 1e-3), cov2); save('Face_Dark', np.dstack([D_(dark, 1.5), D_(flush, 6.), np.zeros((SIZE, SIZE), np.float32)]))


if __name__ == '__main__':
    main()
