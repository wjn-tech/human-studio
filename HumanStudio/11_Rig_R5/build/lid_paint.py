"""Calm paint for closed lids. The four face paintings were made for open eyes: the lid is a strip of about 15 pixels, and a blink stretches its brush strokes to stripes.
For each painting a small picture of both upper lids, smoothed along the lid. The skin material shows it only while the lid closes (see `calm` in rig/face_blend.py); with open eyes the painting stays as it is."""
import bpy
import numpy as np

ALONG, ACROSS, PAD = 16., 1.2, 10                                   # smoothing in pixels of the painting


def _blur(a, s, axis):
    r = int(3*s)+1; w = np.exp(-.5*(np.arange(-r, r+1)/s)**2); w /= w.sum(); return np.apply_along_axis(lambda x: np.convolve(np.pad(x, r), w, 'valid'), axis, a)


def _raster(tri, box, size):
    """Mask of the pixels whose centre lies in one of the UV triangles."""
    x0, y0, x1, y1 = box; m = np.zeros((y1-y0, x1-x0), bool)
    for t in tri:
        q = np.c_[t[:, 0]*size-.5-x0, (1-t[:, 1])*size-.5-y0]; lo, hi = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int); A = np.array([q[1]-q[0], q[2]-q[0]]).T
        if abs(np.linalg.det(A)) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1)); s = np.linalg.solve(A, np.c_[gx.ravel(), gy.ravel()].T-q[0][:, None]); k = (s[0] >= -.05) & (s[1] >= -.05) & (s.sum(0) <= 1.05); i, j = gx.ravel()[k], gy.ravel()[k]; ok = (i >= 0) & (j >= 0) & (i < m.shape[1]) & (j < m.shape[0]); m[j[ok], i[ok]] = True
    return m


def pictures(face, F):
    """Makes the four small pictures 'Lids_Face1' ... with the strength in the alpha channel. Returns their box in UV: (left, bottom, width, height)."""
    me = face.data; keys = me.shape_keys.key_blocks; n = len(me.vertices); co = lambda k: np.array([x for d in keys[k].data for x in d.co]).reshape(n, 3); base = co('Basis'); me.calc_loop_triangles(); T = me.loop_triangles; tris = np.array([t.vertices for t in T]); loops = np.array([t.loops for t in T]); mat = np.array([t.material_index for t in T]); uv = np.empty(len(me.loops)*2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[loops].astype(float); L = F.data().lid
    v = (base+sum(co(b.name)-base for b in keys if b.name.startswith('PART_') and b.name.endswith('_Face1')))[:F.HEAD]; d = F.lids(v, (1., 1.))-v; plate = np.zeros(n, bool); plate[:F.HEAD] = (d[:, 2] < -.0012) & (L['side'] > 0); ok = (mat == 0) & plate[tris].all(1); p = np.where(tris[..., None] < F.HEAD, 0, 0)
    for s in (1, 2):                                                # not the inner side of the lid
        w = v[L['white'] == s]; c = (w.min(0)+w.max(0))/2; k = np.flatnonzero(ok & (L['side'][np.minimum(tris[:, 0], F.HEAD-1)] == s)); q = v[tris[k]]; nor = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]); ok[k[((q.mean(1)-c)*nor).sum(1) <= 0]] = False
    size = bpy.data.images['skin9_Face1.jpg'].size[0]; q = uv[ok].reshape(-1, 2); box = (int(q[:, 0].min()*size)-PAD, int((1-q[:, 1].max())*size)-PAD, int(q[:, 0].max()*size)+PAD, int((1-q[:, 1].min())*size)+PAD); m = _raster(uv[ok], box, size).astype(float); w = _blur(_blur(m, ALONG, 1), ACROSS, 0); soft = np.clip(_blur(_blur(m, 1.3, 1), 1.3, 0)*2-1, 0, 1)
    for k in ('Face1', 'Face2', 'Face3', 'Face4'):
        im = bpy.data.images[f'skin9_{k}.jpg']; px = np.empty(size*size*im.channels, np.float32); im.pixels.foreach_get(px); px = px.reshape(size, size, -1)[::-1][box[1]:box[3], box[0]:box[2], :3].astype(float); calm = np.stack([_blur(_blur(px[..., c]*m, ALONG, 1), ACROSS, 0)/np.maximum(w, 1e-4) for c in range(3)], -1); out = np.where(w[..., None] > 1e-3, calm, px); a = np.dstack([out, soft]).astype(np.float32)[::-1]
        old = bpy.data.images.get(f'Lids_{k}')
        if old:
            bpy.data.images.remove(old)
        new = bpy.data.images.new(f'Lids_{k}', a.shape[1], a.shape[0], alpha=True); new.colorspace_settings.name = im.colorspace_settings.name; new.alpha_mode = 'CHANNEL_PACKED'; new.pixels.foreach_set(np.ascontiguousarray(a).ravel()); new.pack()
    return box[0]/size, 1-box[3]/size, (box[2]-box[0])/size, (box[3]-box[1])/size
