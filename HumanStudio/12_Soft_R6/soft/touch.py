"""Pressing and squeezing inside Blender. The solver is soft/press.py. Two small objects, HS_Press for the body and HS_Press_Face for the head, hold one point for every point of the skin: how far it is
pushed, how pale it is and how red. Geometry nodes (modifier "Press") add that to the skin behind skeleton and soft tissue, and hand the colour to the material as HS_Press_Skin.
So the sportswear follows, a pressed pose can be rendered and saved, and nothing of the approved shapes is changed."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .blend import BACK, MOD, TOUCH, STOOL, Net, _attribute, _tree, get
from .press import Ball, Bone, Grab, Press, Thing

OUT = {'body': 'HS_Press', 'face': 'HS_Press_Face'}; NAME, SKIN = 'Press', 'HS_Press_Skin'
_s = {}


def build(scene, body, face, collection, tissue):
    """Objects, modifiers and the thickness of the soft layer. tissue: fields of R4 (thickness in mm)."""
    f = np.clip(1.15*tissue['tissue__fat_thickness_mm']+.50*tissue['tissue__muscle_thickness_mm']+1.5, 1.5, 45.)*.001; v = get(body.data.vertices, 'co', 3); _attribute(body.data, 'HS_Soft_Layer', 'FLOAT_VECTOR', 'vector', np.stack([f, np.clip((tissue['tissue__stiffness']-.35)/.6, 0, 1), np.clip((v[:, 2]-1.415)/.035, 0, 1)], 1).astype(np.float32)); _attribute(face.data, 'HS_Soft_Layer', 'FLOAT_VECTOR', 'vector', face_layer(face))
    for k, o, after in (('body', body, MOD), ('face', face, MOD)):
        n = len(o.data.vertices); me = bpy.data.meshes.new(OUT[k]); me.vertices.add(n); me.vertices.foreach_set('co', np.zeros(n*3, np.float32)); me.attributes.new('skin', 'FLOAT_VECTOR', 'POINT'); q = bpy.data.objects.new(OUT[k], me); collection.objects.link(q); q.hide_render = q.hide_select = True
        g, inn, out = _tree('HS press '+k); info = g.new('GeometryNodeObjectInfo', transform_space='ORIGINAL'); info.inputs['Object'].default_value = q; where = g.out(info, 'GEOMETRY'); i = g.new('GeometryNodeInputIndex').outputs[0]; e = g.move(inn, offset=g.at(where, g.new('GeometryNodeInputPosition').outputs[0], i)); s = g.new('GeometryNodeStoreNamedAttribute', data_type='FLOAT_VECTOR', domain='POINT'); g.put(s.inputs['Geometry'], e); s.inputs['Name'].default_value = SKIN; g.put(next(x for x in s.inputs if x.name == 'Value' and x.enabled), g.at(where, g.attr('skin', 'FLOAT_VECTOR'), i)); g.put(out, s.outputs[0])
        m = o.modifiers.new(NAME, 'NODES'); m.node_group = g.t; o.modifiers.move(len(o.modifiers)-1, o.modifiers.find(after)+1)


def face_layer(o):
    """Soft layer of the head, by landmarks in mm around the middle between the eyes: full at the cheek, thin at forehead, nose and jaw. Lids, eyes and teeth do not move. Third number: 1 = fixed."""
    me = o.data; v = get(me.vertices, 'co', 3).astype(float)*1000.; x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; T = np.full(len(v), 5.5); g = lambda a, b, s, t, h: np.exp(-.5*(((x-a)/s)**2+((z-b)/t)**2))*h*(y < 60)
    T += g(30, -42, 15, 17, 8.)+g(0, -66, 17, 9, 5.)+g(48, -52, 14, 14, 4.)+g(0, -93, 10, 7, 4.)+g(47, -13, 12, 7, 1.5)-g(0, -18, 7, 14, 3.); T[(x > 66) & (y > 48)] = 2.5; T[z < -108] = 9.; e = np.hypot((x-32)/1.25, z+1.)*(y < 40)+99*(y >= 40); still = np.clip((17-e)/6, 0, 1); used = np.zeros(len(v), bool); mi = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', mi)
    for p, k in zip(me.polygons, mi):
        if k in (0, 7):
            used[list(p.vertices)] = True
    still[~used] = 1.; a = me.attributes.get('HS_Neck')
    if a:
        q = np.empty(len(v), np.float32); a.data.foreach_get('value', q); still = np.maximum(still, np.clip((q-.55)/.4, 0, 1))
    return np.stack([T*.001, np.clip(.75-T/28, .1, .9), still], 1).astype(np.float32)


# ---- the skin as it is posed now ------------------------------------------------------------------------------------------------------------------
class Skin:
    """Body or head: triangles once, the posed surface without any pressing every time it is asked for."""
    def __init__(s, kind, o):
        s.kind, s.o = kind, o; me = o.data; me.calc_loop_triangles(); s.tri = get(me.loop_triangles, 'vertices', 3, np.int32).astype(int); a = np.empty(len(me.vertices)*3, np.float32); me.attributes['HS_Soft_Layer'].data.foreach_get('vector', a); s.layer = a.reshape(-1, 3).astype(float); s.n = len(me.vertices); s.press = None; s.extra = None; s.tree = None
        if kind == 'face':                                           # only skin and lips can be touched
            m = get(me.loop_triangles, 'material_index', 1, np.int32); s.tri = s.tri[np.isin(m, (0, 7))]

    def read(s, dg):
        """Points and normals of the skin in the room, with the pressing taken away again. False when nothing has moved."""
        e = s.o.evaluated_get(dg); sub = [m for m in s.o.modifiers if m.type == 'SUBSURF' and m.show_viewport] if s.kind == 'face' else []
        me = e.data; p = np.empty(len(me.vertices)*3, np.float32); a = me.attributes.get('HS_SkinPlace') if s.kind == 'body' and s.o.modifiers[BACK].show_viewport else None
        (a.data.foreach_get('vector', p) if a else me.vertices.foreach_get('co', p)); p = p.reshape(-1, 3)[:s.n].astype(float); W = np.array(s.o.matrix_world); s.W = W; p = p@W[:3, :3].T+W[:3, 3]; d = s.press.d if s.press is not None else 0.; p -= d
        if s.press is not None and s.press.P is not None and np.abs(p[::97]-s.press.P[::97]).max() < 4e-5:
            return False
        t = s.tri; c = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]); n = np.stack([sum(np.bincount(t[:, k], c[:, i], s.n) for k in range(3)) for i in range(3)], 1); l = np.linalg.norm(n, axis=1, keepdims=True)
        if s.press is None:
            area = np.bincount(t.ravel(), np.repeat(np.linalg.norm(c, axis=1)/6, 3), s.n); s.press = Press(s.layer[:, 0]+(s.extra if s.extra is not None else 0.), s.layer[:, 1], s.layer[:, 2], area, np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0))
        s.press.surface(p, n/np.maximum(l, 1e-12)); s.tree = None; return True

    def hit(s, a, d):
        """Where a ray meets the skin without any dent: (distance, point, normal) or None."""
        if s.tree is None:
            s.tree = BVHTree.FromPolygons(s.press.P.tolist(), s.tri.tolist())
        q = s.tree.ray_cast(Vector(a), Vector(d)); return None if q[0] is None else (q[3], np.array(q[0]), s.press.N[s.tri[q[2]]].mean(0))

    def gap(s, p):
        """How far the points of the mesh are apart here. A finger smaller than that would only pull out single corners."""
        i = np.argpartition(((s.press.P-p)**2).sum(1), 7)[:7]; return float(np.median(np.sqrt(np.sort(((s.press.P[i]-p)**2).sum(1))[1:7])))

    def write(s):
        """Hand the result to the file."""
        P = s.press; o = bpy.data.objects[OUT[s.kind]]; d = P.d@np.linalg.inv(s.W[:3, :3]).T if s.kind == 'face' else P.d; o.data.vertices.foreach_set('co', d.astype(np.float32).ravel()); a = np.zeros((s.n, 3), np.float32); a[:, 0], a[:, 1] = P.pale, P.red; o.data.attributes['skin'].data.foreach_set('vector', a.ravel()); o.data.update()


def skins(scene, extra=None):
    """Body and head, kept as long as the figure stays the same."""
    from .blend import figure, lab
    body = next((o for o in bpy.data.objects if o.type == 'MESH' and NAME in o.modifiers and BACK in o.modifiers), None)
    if body is None:
        return []
    face = bpy.data.objects.get('HS_Face'); k = (body.data.session_uid, figure(scene) if lab(scene) else None)
    if _s.get('key') != k:
        old = _s.get('skins'); _s.update(key=k, skins=old if old and _s['key'][0] == k[0] else [Skin('body', body)]+([Skin('face', face)] if face and NAME in face.modifiers else [])); T = lab(scene)
        if T:                                                         # a fuller figure has more to press
            t, v, M = T[0].values(scene), T[1].slider_values(scene), T[2]; a = M.deform(v, t)[0].copy(); b = M.deform(v, {'model_figure': t.get('model_figure', 0.), 'breast_size': -1.})[0]; s = _s['skins'][0]; s.extra = np.clip(np.linalg.norm(a-b, axis=1), 0, .045)
        for s in _s['skins']:
            if s.press is not None:
                was = s.press; s.press = None; o = bpy.data.objects[OUT[s.kind]]; o.data.vertices.foreach_set('co', np.zeros(s.n*3, np.float32)); o.data.update()
        bpy.context.view_layer.update()
    for s in _s['skins']:                                             # an undo makes every object new
        s.o = body if s.kind == 'body' else face
    return _s['skins']


# ---- things that press ------------------------------------------------------------------------------------------------------------------------------
RODS = [('Thumb', 'Metacarpal', .0125, .0105), ('Thumb', 'Proximal', .0100, .0090), ('Thumb', 'Distal', .0088, .0068)]+[(f, a, *r) for f, k in (('Index', 1.), ('Middle', 1.03), ('Ring', .97), ('Little', .84)) for a, *r in (('Proximal', .0088*k, .0080*k), ('Intermediate', .0078*k, .0070*k), ('Distal', .0069*k, .0056*k))]


def hands(arm):
    """Her own hands as rods: fingers and the four bones of the palm."""
    P, W = arm.pose.bones, arm.matrix_world; out = []
    for s in ('Left', 'Right'):
        h = W@P[s+'Hand'].head
        for f, a, r0, r1 in RODS:
            b = P[f'{s}{f}{a}']; x, y = W@b.head, W@b.tail; out.append(Bone(x, y-(y-x).normalized()*(r1 if a == 'Distal' else 0), r0, r1, .5))
        out += [Bone(h.lerp(W@P[f'{s}{f}Proximal'].head, .12), W@P[f'{s}{f}Proximal'].head, .0125, .0100, .5) for f in ('Index', 'Middle', 'Ring', 'Little')]
    return out


def objects(dg):
    """Everything in the collection HS Touch, of any closed shape."""
    out = []; c = bpy.data.collections.get(TOUCH)
    for o in (c.all_objects if c else ()):
        if o.type == 'MESH' and not o.hide_viewport:
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); W = o.matrix_world; v = [W@x.co for x in me.vertices]; t = [tuple(q.vertices) for q in me.loop_triangles]; e.to_mesh_clear()
            if t:
                p = np.array(v); tree = BVHTree.FromPolygons(v, t); mid = (p.min(0)+p.max(0))/2
                def near(q, tree=tree):
                    d, m = np.full(len(q), -1.), np.zeros((len(q), 3))
                    for i, x in enumerate(q):
                        a, n, _, l = tree.find_nearest(Vector(x), .08)
                        if a is not None and (Vector(x)-a).dot(n) < 0:
                            d[i], m[i] = l, n
                    return d, m
                out.append(Thing(mid, float(np.linalg.norm(p-mid, axis=1).max()), near, .7))
    return out


def around(skin, probes):
    """Only what is near this skin."""
    P = skin.press.P; lo, hi = P.min(0), P.max(0); return [b for b in probes if ((b.c > lo-b.r) & (b.c < hi+b.r)).all()]


def own_hands(skin, rods):
    """The hands do not press into themselves."""
    if 'arms' not in _s:
        v = get(skin.o.data.vertices, 'co', 3); _s['arms'] = np.abs(v[:, 0]) > abs(bpy.data.objects['HS_Rig'].data.bones['LeftHand'].head_local.x)-.03
    return _s['arms']


def clear():
    """No dents."""
    for s in _s.get('skins', ()):
        if s.press is not None:
            s.press.clear()
    for k in OUT.values():
        o = bpy.data.objects.get(k)
        if o and any(np.abs(get(o.data.vertices, 'co', 3)).max(0) > 0):
            o.data.vertices.foreach_set('co', np.zeros(len(o.data.vertices)*3, np.float32)); o.data.attributes['skin'].data.foreach_set('vector', np.zeros(len(o.data.vertices)*3, np.float32)); o.data.update()


def settle(scene, dg, arm, things=True):
    """A pose at rest: hands and objects press at once. Returns whether anything changed."""
    changed = False; rods = hands(arm); more = objects(dg) if things else []
    for s in skins(scene):
        s.read(dg); q = around(s, more); r = [b for b in rods] if s.kind == 'face' else rods; was = np.abs(s.press.d).max(); s.press.clear(); far = s.press.free.copy()
        if s.kind == 'body':
            s.press.free = np.where(own_hands(s, rods), 0., far)
        s.press.step(near_rods(s, r)+q, quick=True); s.press.free = far; s.press.anchor = {}
        if max(was, np.abs(s.press.d).max()) > 1e-5:
            s.write(); changed = True
    return changed


def near_rods(skin, rods):
    """Rods that touch this skin at all."""
    P = skin.press.P if skin.kind == 'face' else skin.press.P[~own_hands(skin, rods)]; out = []; c = np.array([b.c for b in rods]); 
    if not len(c):
        return out
    d = ((P[::3, None]-c[None])**2).sum(2).min(0) if len(P) < 60000 else None
    return [b for b, x in zip(rods, d) if x < (b.r+.02)**2]
