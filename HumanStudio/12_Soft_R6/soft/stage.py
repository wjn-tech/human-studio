"""A quick double for the time of a touch. The real body carries sliders, skeleton, soft tissue and sportswear, and Blender works through all of it again after every small change. While a finger presses, only the skin
under it moves. So the finished surface is copied once into plain meshes, they are shown instead and moved directly. When the skin has come to rest the real body gets the result and the double is taken away."""
import bpy
import numpy as np
from mathutils.kdtree import KDTree

from .blend import WEAR, get

NAME, OUT = 'HS_Live', {'body': 'HS_Press', 'face': 'HS_Press_Face'}
_maps = {}                                                          # the meshes never change, so neither do the links


def _links(fine, base, k=4):
    """For every point of the finished surface the nearest points of the simple one, with shares."""
    if (len(fine), len(base), k) in _maps:
        return _maps[len(fine), len(base), k]
    t = KDTree(len(base)); [t.insert(p, i) for i, p in enumerate(base)]; t.balance(); i, w = np.zeros((len(fine), k), int), np.zeros((len(fine), k))
    for n, p in enumerate(fine):
        for m, (_, j, d) in enumerate(t.find_n(p, k)):
            i[n, m], w[n, m] = j, 1/(d*d+1e-8)
    _maps[len(fine), len(base), k] = i, w/w.sum(1, keepdims=True); return _maps[len(fine), len(base), k]


class Stage:
    def __init__(s, skin):
        """skin: a touch.Skin that was just read."""
        s.skin = skin; s.old, s.new = [], []; dg = bpy.context.evaluated_depsgraph_get(); c = skin.o.users_collection[0]; s.wear = None; P = skin.press; s.o, s.p = s._copy(skin.o, dg, c, skin.kind); s.map = None; d = get(bpy.data.objects[OUT[skin.kind]].data.vertices, 'co', 3).astype(float); was = d                 # dents that are stored in the file
        if skin.kind == 'face':                                      # the finished, finer surface of the head
            s.o.matrix_world = skin.o.matrix_world.copy(); W = np.linalg.inv(skin.W); s.map = _links(s.p, P.P@W[:3, :3].T+W[:3, 3]); d = np.einsum('vk,vka->va', s.map[1], d[s.map[0]])
        s.at = s.o.data.attributes.get('HS_Press_Skin') or s.o.data.attributes.new('HS_Press_Skin', 'FLOAT_VECTOR', 'POINT'); s.p = s.p-d; w = bpy.data.objects.get(WEAR)
        if skin.kind == 'body' and w and not w.hide_viewport:
            q, p = s._copy(w, dg, c, 'wear'); A, B = (get(w.data.attributes[k].data, 'value', 1, np.int32).astype(int) for k in ('HS_A', 'HS_B')); t = get(w.data.attributes['HS_T'].data, 'value', 1).astype(float)[:, None]; e = get(w.data.edges, 'vertices', 2, np.int32).astype(int); s.wear = q, A, B, t, e, np.maximum(np.bincount(e.ravel(), minlength=len(A)), 1)[:, None]; s.cloth = _links(p, P.P[A]*(1-t)+P.P[B]*t, 3); s.wp = p-s._cloth(was); s.lies = np.unique(np.r_[A, B]); s.worn = False
        for x in s.old:
            x.hide_viewport = True

    def _own(s, d): return d if s.skin.kind == 'body' else d@np.linalg.inv(s.skin.W[:3, :3]).T

    def _copy(s, o, dg, c, name):
        m = [(x, x.levels) for x in o.modifiers if name == 'face' and x.type == 'SUBSURF' and x.show_viewport and x.levels > 1]
        for x, _ in m:                                               # one step of rounding is enough here
            x.levels = 1
        if m:
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); q = bpy.data.objects.new(f'{NAME} {name}', me); c.objects.link(q); q['of'] = o.name; q.hide_render = q.hide_select = True; s.old.append(o); s.new.append(q)
        for x, k in m:
            x.levels = k
        return q, get(me.vertices, 'co', 3).astype(float)

    def _cloth(s, d):
        _, A, B, t, e, n = s.wear; x = d[A]*(1-t)+d[B]*t
        for _ in range(3):
            x = .4*x+.6*np.stack([np.bincount(e[:, 0], x[e[:, 1], a], len(A))+np.bincount(e[:, 1], x[e[:, 0], a], len(A)) for a in range(3)], 1)/n
        return np.einsum('vk,vka->va', s.cloth[1], x[s.cloth[0]])

    def show(s):
        P = s.skin.press; d = s._own(P.d); a = np.zeros((s.skin.n, 3), np.float32); a[:, 0], a[:, 1] = P.pale, P.red
        if s.map:
            d, a = (np.einsum('vk,vka->va', s.map[1], x[s.map[0]]) for x in (d, a))
        me = s.o.data; me.vertices.foreach_set('co', (s.p+d).astype(np.float32).ravel()); s.at.data.foreach_set('vector', a.astype(np.float32).ravel()); me.update()
        if s.wear:
            on = bool(np.abs(P.d[s.lies]).max() > 1e-5)
            if on or s.worn:
                m = s.wear[0].data; m.vertices.foreach_set('co', (s.wp+s._cloth(P.d)).astype(np.float32).ravel()); m.update()
            s.worn = on

    def close(s):
        for x in s.old:
            try:
                x.hide_viewport = False
            except ReferenceError:
                pass
        for q in s.new:
            try:
                me = q.data; bpy.data.objects.remove(q); bpy.data.meshes.remove(me)
            except ReferenceError:
                pass
        s.old, s.new = [], []


def sweep():
    """Take away doubles that a crash left behind."""
    q = [o for o in bpy.data.objects if o.name.startswith(NAME)]
    for o in q:
        x = bpy.data.objects.get(o.get('of', ''))
        if x:
            x.hide_viewport = False
        bpy.data.objects.remove(o)
    return bool(q)
