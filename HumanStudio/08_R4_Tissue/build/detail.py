"""R4.2 fine definition: the grooves between muscles that the frozen mesh is too coarse to show, as a height map on Body_UV_v14.

One map for the whole body, in millimetres, plus one soft area per muscle control. At run time each vertex gets one number
W = how visible the definition is there (muscle up, fat down, slider 'definition'); the surface detail is map * W.
Lines are the outlines of the muscle sheets, so they follow this body. Depth and width are artistic values.

    python build/detail.py OUT_FOLDER        after build_r42.py. About two minutes. Approved on 2026-12-25, so it does not write into data/"""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
from geo import smooth, unit                                                                # noqa: E402
from fields import Build, SIDES                                                             # noqa: E402
from shapes import MUSCLE                                                                   # noqa: E402
from shapes_r42 import MUSCLE2                                                              # noqa: E402
RANGE_MM = 2.0                                                                              # 16-bit value 0..65535 = -2..+2 mm
SIZE = {1001: 1024, 1002: 1024, 1003: 1024, 1004: 768, 1005: 512, 1006: 512, 1007: 512, 1008: 512, 1009: 64, 1010: 64, 1011: 64}
# muscle: (relative depth at the v=0 edge, at the v=1 edge, start and end of the visible part along the fibres).
# The half width of a groove follows the width of its muscle (big muscles have broad valleys) and the depth follows the half width.
EDGE = {
 'deltoid': (.85, .85, .02, .97), 'biceps': (.80, .95, .10, .92), 'triceps_lateral': (.70, .75, .12, .95), 'triceps_long': (0., .45, .15, .90), 'triceps_tendon': (.55, .55, .0, .85),
 'brachioradialis': (.55, .60, .12, .80), 'forearm_extensors': (.70, .0, .10, .85), 'forearm_flexors': (.35, .60, .12, .85),
 'trapezius_upper': (.35, .0, .10, .90), 'trapezius_lower': (.0, .60, .05, .92), 'infraspinatus_teres': (.55, .60, .06, .90), 'latissimus': (.32, .60, .12, .92), 'erector_spinae': (.0, .46, .02, .85),
 'pectoralis_major': (.40, .0, .06, .85), 'rectus_abdominis': (.0, .85, .16, .98), 'external_oblique': (.0, .40, .10, .85),
 'gluteus_maximus': (.32, .0, .05, .80), 'gluteus_medius': (.26, .0, .05, .75), 'tensor_fasciae_latae': (.26, .26, .15, .90),
 'rectus_femoris': (.65, .65, .12, .92), 'vastus_lateralis': (.35, .85, .10, .95), 'vastus_medialis': (.55, .75, .10, .95), 'sartorius': (.45, .45, .05, .80), 'adductors': (.0, .35, .10, .85),
 'biceps_femoris': (.80, .70, .12, .96), 'semitendinosus': (.0, .60, .12, .96),
 'gastrocnemius_lateral': (.60, .75, .12, 1.0), 'gastrocnemius_medial': (.0, .65, .12, 1.0), 'soleus': (.50, .50, .05, .70), 'tibialis_anterior': (.45, .55, .08, .75), 'peroneals': (.0, .45, .10, .75),
}
END = {'gastrocnemius_lateral': .62, 'gastrocnemius_medial': .70, 'deltoid': .60, 'vastus_medialis': .50, 'triceps_lateral': .45}       # visible rounded lower border
INNER = {'deltoid': ((.34, .40), (.67, .40))}                                               # division into parts: (v, depth mm)


def groove(width_mm, depth):
    w = float(np.clip(.105*width_mm, 3.8, 8.2)); return w, depth*(w/4.4)**.85


def curves(q):
    """All lines: points, normals, depth along the line in mm, half width in mm, owner muscle and side."""
    out = []
    def add(P, N, d, w, own, s, fair=2.2):
        P = gaussian_filter1d(np.asarray(P, float), fair, axis=0, mode='nearest'); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        if L[-1] < .008:
            return
        t = np.linspace(0, L[-1], int(L[-1]/.0005)+2); f = lambda a: np.stack([np.interp(t, L, a[:, j]) for j in range(a.shape[1])], 1)
        out.append(dict(p=f(P), n=unit(f(np.asarray(N, float))), d=np.interp(t, L, d), w=w, own=own, s=s))
    u = np.linspace(0, 1, geo.Patch.NU); taper = lambda a, c, k=.30: smooth((u-a)/k)*(1-smooth((u-(c-k))/k)) if c < 1 else smooth((u-a)/k)
    v = np.linspace(0, 1, geo.Patch.NV)
    for (k, s), p in q.P.items():
        if k not in EDGE:
            continue
        d0, d1, a, c = EDGE[k]; w, f = groove(np.median(p.width)*1e3, 1.); d0, d1 = d0*f, d1*f
        for d, j in ((d0, 0), (d1, -1)):
            if d:
                add(p.G[:, j], p.N[:, j], d*taper(a, c), w, k, s)
        if k in END:                                      # down one side, round the end, up the other side, with rounded corners
            i = np.arange(int(.66*p.NU), p.NU); m = np.arange(0, p.NV, 3); P = np.concatenate([p.G[i, 0], p.G[-1, m[1:-1]], p.G[i[::-1], -1]]); N = np.concatenate([p.N[i, 0], p.N[-1, m[1:-1]], p.N[i[::-1], -1]])
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], 90); P, N = (np.stack([np.interp(t, L, a[:, j]) for j in range(3)], 1) for a in (P, N)); e = np.linspace(0, 1, 90)
            add(P, N, END[k]*f*smooth(e/.34)*(1-smooth((e-.66)/.34)), w, k, s, 6.)
        for vv, d in INNER.get(k, ()):
            j = int(vv*(p.NV-1)); add(p.G[:, j], p.N[:, j], d*f*taper(.02, .80), .8*w, k, s)
    b = q.b
    def line(spec, d, w, own, s, sg=1, n=40):
        c = np.array([b.point(x, sg)[0] for x in spec]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); g = np.stack([np.interp(t, L, c[:, j]) for j in range(3)], 1)
        h = [b.closest(x) for x in g]; e = smooth(np.minimum(np.linspace(0, 1, n), np.linspace(1, 0, n))/.34); add([x[0] for x in h], [x[1] for x in h], d*e, w, own, s)
    line([('fr', 0., z) for z in (1.235, 1.19, 1.15, 1.118)], 1.0, 5.4, 'rectus_abdominis', 'M'); line([('fr', 0., z) for z in (1.082, 1.05, 1.01, .97)], .50, 6.0, 'rectus_abdominis', 'M')
    line([('bk', 0., z) for z in (1.42, 1.36, 1.29, 1.22, 1.15, 1.08, 1.02)], 1.0, 7.0, 'erector_spinae', 'M')
    for sg, s in SIDES:
        for j, z in enumerate(q.SEGMENTS):                # tendon bands: gently curved, never level on both sides
            z += (.0022, -.0016, .0012)[j]*sg; line([('fr', .003, z-.0025), ('fr', .016, z+.0012), ('fr', .034, z+.0030), ('fr', .053, z-.0005)], (.40, .46, .36)[j], 5.6, 'rectus_abdominis', s, sg)
        for y0, z0, y1, z1 in ((-.052, 1.236, .004, 1.262), (-.054, 1.205, -.006, 1.232), (-.052, 1.176, -.014, 1.202)):          # finger-like slips of the serratus
            line([('sd', y0, z0), ('sd', .5*(y0+y1), .5*(z0+z1)+.004), ('sd', y1, z1)], .60, 5.0, 'serratus', s, sg)
    return out


def loops_of(core):
    """Corner indices into the UV list for every triangle, whichever way its polygon was split."""
    tri, flat, cnt = core['tri'].astype(int), core['flat'].astype(int), core['counts'].astype(int); o = np.r_[0, np.cumsum(cnt)]; poly = np.repeat(np.arange(len(cnt)), cnt-2)
    assert len(poly) == len(tri); L = np.empty_like(tri)
    for j in range(3):
        hit = np.zeros(len(tri), bool)
        for c in range(cnt.max()):
            k = o[poly]+c; ok = (c < cnt[poly]) & ~hit; ok[ok] = flat[k[ok]] == tri[ok, j]; L[ok, j] = k[ok]; hit |= ok
        assert hit.all()
    return L


def raster(uvt, size, tile, grow=4):
    """Triangle and barycentric weights for every pixel, continued a few pixels past each island so that no seam shows."""
    u = (uvt-np.array([(tile-1001) % 10, (tile-1001)//10]))*size-.5; T = np.full((size, size), -1, np.int32); mid = uvt.mean(1); keep = np.flatnonzero((np.floor(mid[:, 0]) == (tile-1001) % 10) & (np.floor(mid[:, 1]) == (tile-1001)//10))
    e0, e1 = u[:, 1]-u[:, 0], u[:, 2]-u[:, 0]; det = e0[:, 0]*e1[:, 1]-e0[:, 1]*e1[:, 0]
    def bary(k, x, y):
        dx, dy = x-u[k, 0, 0], y-u[k, 0, 1]; b1 = (dx*e1[k, 1]-dy*e1[k, 0])/det[k]; b2 = (e0[k, 0]*dy-e0[k, 1]*dx)/det[k]; return 1-b1-b2, b1, b2
    for k in keep[np.abs(det[keep]) > 1e-9]:
        lo, hi = np.ceil(u[k].min(0)-1e-6).astype(int), np.floor(u[k].max(0)+1e-6).astype(int); lo = np.maximum(lo, 0); hi = np.minimum(hi, size-1)
        if (hi < lo).any():
            continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1)); b = bary(k, X, Y); m = (np.minimum(np.minimum(b[0], b[1]), b[2]) >= -1e-6); T[Y[m], X[m]] = k
    for _ in range(grow):
        e = T < 0; N = T.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            r = np.roll(T, (dy, dx), (0, 1)); m = e & (N < 0) & (r >= 0); N[m] = r[m]
        T = N
    y, x = np.nonzero(T >= 0); k = T[y, x]; return y, x, k, np.stack(bary(k, x.astype(float), y.astype(float)), 1)


def height(P, N, C, damp):
    """Height in mm at surface points. Overlapping lines merge instead of adding up, small swells follow both sides of a groove."""
    G = np.zeros(len(P)); S = np.zeros(len(P))
    for c in C:
        r = 4.2*c['w']*1e-3; lo, hi = c['p'].min(0)-r, c['p'].max(0)+r; i = np.flatnonzero(((P > lo) & (P < hi)).all(1))
        if not len(i):
            continue
        d, j = cKDTree(c['p']).query(P[i], distance_upper_bound=r); m = np.isfinite(d); i, d, j = i[m], d[m]*1e3, j[m]; face = smooth(((N[i]*c['n'][j]).sum(1)-.15)/.35); a = c['d'][j]*face; w = c['w']
        G[i] += (a*np.exp(-.5*(d/w)**2))**4; S[i] += (a*np.exp(-.5*((d-2.3*w)/(1.15*w))**2))**4
    G, S = G**.25, S**.25; return (-G+.34*S*np.exp(-(G/.22)**2))*damp


def areas(q):
    """One soft area per control and side; lines on the outline of a muscle lie inside it."""
    b = q.b; out = {}
    for g, d in {**MUSCLE, **MUSCLE2}.items():
        for _, s in SIDES:
            w = np.zeros(len(b.v))
            for k in d['parts']:
                w = np.maximum(w, q.P[k, s].member(17., -5.))
            out[f'{g}_{s.lower()}'] = np.clip(b.diffuse(w, 9.), 0, 1)
    return out


def main(out=None):
    t0 = time.time(); out = Path(out) if out else HERE.parent/'data'; (out/'detail').mkdir(parents=True, exist_ok=True); q = Build(log=lambda *a: None); b = q.b; core = np.load(geo.CORE/'canonical/body.npz', allow_pickle=False)
    from PIL import Image
    C = curves(q); L = loops_of(core); uvt = core['uv'].astype(float)[L]; tri = b.t
    joint = np.clip(q.JW['hand_L']+q.JW['hand_R']+q.JW['foot_L']+q.JW['foot_R']+1.15*b.diffuse(q.JW['breast_L']+q.JW['breast_R'], 6.), 0, 1); neck = smooth((q.z-1.440)/.030); damp_v = (1-smooth(joint/.75))*(1-neck)
    files = {}; peak = []
    for tile, size in SIZE.items():
        y, x, k, w = raster(uvt, size, tile); P = (b.v[tri[k]]*w[..., None]).sum(1); N = unit((b.n[tri[k]]*w[..., None]).sum(1)); dv = np.clip((damp_v[tri[k]]*w).sum(1), 0, 1)
        h = height(P, N, C, dv); peak.append([h.min(), h.max()] if len(h) else [0, 0]); img = np.full((size, size), 32768, np.uint16); img[y, x] = np.clip(np.round(32768+h/RANGE_MM*32767), 0, 65535).astype(np.uint16)
        f = out/f'detail/Definition_Height_R4_2.{tile}.png'; Image.fromarray(img[::-1]).save(f); files[f'detail/{f.name}'] = hashlib.sha256(f.read_bytes()).hexdigest()
    A = areas(q); Z = {}
    for k, w in A.items():
        i = np.flatnonzero(w > 4e-3); Z[k+'.i'] = i.astype(np.uint16); Z[k+'.w'] = w[i].astype(np.float32)
    H = height(b.v, b.n, C, damp_v); Z['height_at_vertices_mm'] = H.astype(np.float32); np.savez_compressed(out/'Tissue_Detail_R4_2.npz', **Z)
    meta = dict(stage='R4.2', status='experimental', kind='height map on Body_UV_v14, UDIM, 16-bit grey, colour space Non-Color', unit='mm', zero=32768, range_mm=RANGE_MM, tiles=SIZE, lines=len(C), depth_mm=[round(float(np.min(peak)), 2), round(float(np.max(peak)), 2)],
                weight=dict(rule='w = definition * (base + (1-base)*max(m,0)^power if m>=0 else base*(1+m)) * (1-cover)^2; W = sum(area*w)/max(sum(area),1e-6)*min(sum(area),1)', base=.35, power=.8, cover='max(own fat control, 0.8 * mean of the positive fat controls on that side)'))
    p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8')); J['controls']['definition'] = dict(label='Definition', tissue='detail', stage='R4.2', status='experimental', role='visibility of the fine muscle lines, map only, no vertex moves', hard=[0., 1.], soft=[0., .7], default=0.); p.write_text(json.dumps(J, indent=1)+'\n', encoding='utf8')
    p = out/'Tissue_Spec_R4.json'; J = json.loads(p.read_text(encoding='utf8')); J['detail'] = meta; sha = lambda n: hashlib.sha256((out/n).read_bytes()).hexdigest(); J['files'] = {**{k: v for k, v in J['files'].items() if not k.startswith('detail/')}, 'Tissue_Controls_R4.json': sha('Tissue_Controls_R4.json'), 'Tissue_Detail_R4_2.npz': sha('Tissue_Detail_R4_2.npz')}; J['detail_files'] = files
    p.write_text(json.dumps(J, indent=1)+'\n', encoding='utf8'); print(f"detail: {len(C)} lines, {meta['depth_mm']} mm, {sum((out/k).stat().st_size for k in files)/1e6:.1f} MB, {time.time()-t0:.0f} s"); return q, C


if __name__ == '__main__':
    geo.elsewhere(__doc__); main(sys.argv[1])
