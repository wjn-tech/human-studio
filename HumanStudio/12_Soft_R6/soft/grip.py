"""A hand that takes hold. It is the left hand of the project's own body with its own skeleton, in a grey glove, so that nobody takes it for a part of her. The palm comes down on the skin, every finger closes until it
meets enough resistance, and the rods inside palm and fingers press into the flesh through soft/press.py."""
import bpy
import numpy as np

from .blend import get
from .press import Bone
from .touch import RODS

FLEX = {'Proximal': (4., 68.), 'Intermediate': (6., 88.), 'Distal': (4., 52.)}          # finger open, finger closed, degrees
THUMB = {'Metacarpal': ((16., 25., -24.), (39., 30., -13.)), 'Proximal': ((12., 17., -20.), (12., 13., 3.)), 'Distal': ((-2., -1., 32.), (2., 1., 26.))}          # from beside the palm to the other side of an arm
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')


class Hand:
    def __init__(s, scene, skin):
        from rig.core import Rig
        s.rig = R = Rig(); body = skin.o; v = get(body.data.vertices, 'co', 3).astype(float); s.rest = R.rest(v); J, E = s.rest[:2]; s.J, s.E = J, E; cut = J[R.names.index('LeftHand')][0]-.035; k = np.flatnonzero(v[:, 0] > cut); used = np.zeros(len(v), bool); used[k] = True; t = skin.tri[used[skin.tri].all(1)]; q = np.full(len(v), -1); k = np.unique(t); q[k] = np.arange(len(k)); s.v = v[k]; s.t = q[t]; s.bone, s.weight = R.bone[k], R.weight[k]; low = s.v[:, 0] < cut+.058; s.bone[low] = R.names.index('LeftHand'); s._smooth(cut); s._cuff(cut)
        me = bpy.data.meshes.new('HS_Live hand'); me.from_pydata(s.v.tolist(), [], s.t.tolist()); me.polygons.foreach_set('use_smooth', [i < len(s.t)-s.cap for i in range(len(s.t))]); s.o = bpy.data.objects.new('HS_Live hand', me); body.users_collection[0].objects.link(s.o); s.o.hide_select = True; m = bpy.data.materials.get('HS_Glove') or bpy.data.materials.new('HS_Glove'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (.30, .33, .37, 1.); p['Roughness'].default_value = .62; m.diffuse_color = (.45, .50, .56, 1.); me.materials.append(m)
        c = me.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.tile((.16, .20, .26, 1.), (len(s.v), 1)).astype(np.float32).ravel()); me.color_attributes.active_color = c; s.o.hide_viewport = True; n = R.names; s.mid = np.mean([.42*J[n.index('LeftHand')]+.58*J[n.index(f'Left{f}Proximal')] for f in FINGERS[1:]], axis=0); s.mid = s.mid+[0, 0, -.0125]; s.flex = dict.fromkeys(FINGERS, 0.); s.gap = .06; s.R = np.eye(3); s.at = np.zeros(3); s.hold = False; s.shown = False

    def _smooth(s, cut):
        """The body has a few dented points at the wrist. The glove does not need them."""
        e = np.unique(np.sort(np.r_[s.t[:, [0, 1]], s.t[:, [1, 2]], s.t[:, [2, 0]]], 1), axis=0); n = len(s.v); c = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]; w = np.clip((cut+.075-s.v[:, 0])/.02, 0, 1)[:, None]*(s.v[:, :1] > cut+.006)
        for _ in range(60):
            m = np.stack([np.bincount(e[:, 0], s.v[e[:, 1], a], n)+np.bincount(e[:, 1], s.v[e[:, 0], a], n) for a in range(3)], 1)/c; s.v = s.v+.6*w*(m-s.v)

    def _cuff(s, cut):
        """The open end of the wrist gets a short cuff."""
        e = np.sort(np.r_[s.t[:, [0, 1]], s.t[:, [1, 2]], s.t[:, [2, 0]]], 1); e, c = np.unique(e, axis=0, return_counts=True); e = e[c == 1]; e = e[(s.v[e][:, :, 0] < cut+.02).all(1)]; r = np.unique(e)
        if len(r) < 8:
            return
        mid = s.v[r].mean(0); n = len(s.v); rings = []
        for i, (x, k) in enumerate(((.001, 1.10), (-.001, 1.16), (-.004, 1.20), (-.030, 1.22), (-.034, 1.19), (-.035, 1.14), (-.0351, 1.12), (-.0351, .01))):
            p = mid+(s.v[r]-mid)*k; p[:, 0] = mid[0]+x; rings.append(p)
        q = np.full(n, -1); q[r] = np.arange(len(r)); m = len(r); s.v = np.r_[s.v, np.concatenate(rings)]; t = []
        for i in range(len(rings)):
            a = (lambda j: r[j]) if i == 0 else (lambda j, i=i: n+(i-1)*m+j); b = lambda j, i=i: n+i*m+j
            for x, y in q[e]:
                t += [(a(x), a(y), b(y)), (a(x), b(y), b(x))]
        s.cap = 2*len(e); s.t = np.r_[s.t, np.array(t)]; k = len(s.v)-n; s.bone = np.r_[s.bone, np.tile(s.bone[r], (len(rings), 1))]; s.weight = np.r_[s.weight, np.tile(s.weight[r], (len(rings), 1))]

    # ---- place and shape ---------------------------------------------------------------------------------------------------------------
    def _pose(s):
        a = {}
        for f in FINGERS[1:]:
            for k, (lo, hi) in FLEX.items():
                a[f'Left{f}{k}'] = (0., lo+(hi-lo)*s.flex[f], 0.)
        for k, (lo, hi) in THUMB.items():
            a[f'LeftThumb{k}'] = tuple(x+(y-x)*s.flex['Thumb'] for x, y in zip(lo, hi))
        M = np.asarray(s.rig.pose(s.rest, a)[0] if isinstance(s.rig.pose(s.rest, a), tuple) else s.rig.pose(s.rest, a)); return M

    def _world(s, p): return (p-s.mid)@s.R.T+s.at

    def rods(s, M):
        """(finger, rod) in the room."""
        n = s.rig.names; q = lambda i, p: M[i, :, :3]@p+M[i, :, 3]; out = []
        for f, a, r0, r1 in RODS:
            i = n.index(f'Left{f}{a}'); x, y = s._world(q(i, s.J[i])), s._world(q(i, s.E[i])); d = (y-x)/max(np.linalg.norm(y-x), 1e-9); out.append(('Ball of the thumb' if a == 'Metacarpal' else f, Bone(x, y-d*(r1 if a == 'Distal' else 0.), r0, r1, 1.)))
        h = n.index('LeftHand')
        for f in FINGERS[1:]:
            i = n.index(f'Left{f}Proximal'); x, y = s.J[h], q(i, s.J[i]); out.append(('Palm', Bone(s._world(x+.15*(y-x)), s._world(y), .0125, .0100, 1.)))
        return out

    def begin(s, p, n, across, skin):
        """Lay the hand across the limb, the wrist on the side where there is room."""
        P = skin.press; k = np.flatnonzero(((P.P-p)**2).sum(1) < .05**2); m = P.N[k]-n*(P.N[k]@n)[:, None]; w, e = np.linalg.eigh(m.T@m); f = e[:, 2]-n*(e[:, 2]@n); f /= np.linalg.norm(f); far = P.P[::5]; room = [np.sqrt(((far-(p-g*.13+n*.03))**2).sum(1).min()) for g in (f, -f)]; f = f if room[0] >= room[1] else -f; Z = n; Y = np.cross(Z, f); s.R = np.stack([f, Y, Z], 1); s.p, s.n = p.copy(), n.copy(); s.gap = .05; s.flex = dict.fromkeys(FINGERS, .10); s.flex['Thumb'] = -1.; s.hold = True; s.skin = skin; s.near = np.flatnonzero(((P.P-p)**2).sum(1) < .20**2); s.shift = np.zeros(3); s.o.hide_viewport = False; s.shown = True

    def _in(s, rods):
        """How deep each finger is in the resting skin."""
        P = s.skin.press; q = s.near; X, N, T = P.P[q], P.N[q], P.T[q]; deep = dict.fromkeys((*FINGERS, 'Palm', 'Ball of the thumb'), 0.); w = np.linspace(0, 1, 5)[:, None]; x = np.concatenate([b.a+w*(b.b-b.a) for _, b in rods]); r = np.concatenate([b.ra+w[:, 0]*(b.rb-b.ra) for _, b in rods]); A, B = x.astype(np.float32), X.astype(np.float32); d2 = (A*A).sum(1)[:, None]+(B*B).sum(1)[None]-2*A@B.T; j = d2.argmin(1); near = d2[np.arange(len(x)), j] < .03**2; g = np.where(near, (r-((x-X[j])*N[j]).sum(1))/np.maximum(T[j], .004), 0.)
        for k, (f, _) in enumerate(rods):
            deep[f] = max(deep[f], float(g[5*k:5*k+5].max()))
        return deep

    def tick(s, tool, dt):
        """One picture: come closer, close, press; or open and leave. Returns the rods that press."""
        if not s.shown:
            return []
        s.hold = tool.down is not None; want = float(np.clip(.62*tool.q.strength**.6, .15, .80))
        if s.hold:
            m = tool.down['move']; m = m*min(1., .05/max(np.linalg.norm(m), 1e-9)); s.shift += (m-s.shift)*min(1., 9*dt)
        s.at = s.p+s.n*s.gap+s.shift; M = s._pose(); r = s.rods(M); deep = s._in(r)
        if s.hold:
            s.gap += (-.16 if deep['Palm'] < .55*want else .05 if deep['Palm'] > .75*want else 0.)*dt*(1. if s.gap > .012 else .35)
            if s.gap < .022:
                for f in FINGERS:
                    s.flex[f] = float(np.clip(s.flex[f]+(1.9 if deep[f] < .6*want else .5 if deep[f] < want else -.7 if deep[f] > 1.15*want else 0.)*dt, -1.2 if f == 'Thumb' else 0., 1.))
        else:
            s.gap += .22*dt; s.flex = {f: max(x-2.4*dt, -1. if f == 'Thumb' else .05) for f, x in s.flex.items()}; s.shift *= .9
            if s.gap > .075:
                s.o.hide_viewport = True; s.shown = False; return []
        s.at = s.p+s.n*s.gap+s.shift; M = s._pose(); v = np.einsum('vk,vkij->vij', s.weight, M[s.bone.astype(int)]); v = np.einsum('vij,vj->vi', v[:, :, :3], s.v)+v[:, :, 3]; s.o.data.vertices.foreach_set('co', s._world(v).astype(np.float32).ravel()); s.o.data.update(); return [b for _, b in s.rods(M)]

    def close(s):
        me = s.o.data; bpy.data.objects.remove(s.o); bpy.data.meshes.remove(me)
