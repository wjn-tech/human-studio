"""Soft tissue and sportswear inside Blender. Works on HS_Character.blend.

The cage `HS_Soft` holds one point for every node of the solver. The place of a point is not where the node is but how far it has moved, in metres. Geometry nodes behind the
skeleton (modifier "Soft tissue") add these movements to the skin. A pose at rest is stored in the points themselves, a movement as absolute shape keys, one for each picture. So files
play and render without any script."""
import hashlib
import sys
import time

import bpy
import numpy as np

from .cover import BLUR, BRIDGE, OUT, SPAN, UNDER, Cover
from .flesh import Whole
from .solver import plane, solid

CAGE, MOD, BACK, WEAR, TOUCH, STOOL = 'HS_Soft', 'Soft tissue', 'Under the sportswear', 'HS_Sportswear', 'HS Touch', 'HS_Stool'
_kept = {}


def get(c, name, w, t=np.float32):
    a = np.empty(len(c)*w, t); c.foreach_get(name, a); return a.reshape(-1, w) if w > 1 else a


class Net:
    """Short way to write geometry nodes."""
    def __init__(self, tree):
        self.t = tree; self.x = 0

    def new(self, kind, **k):
        n = self.t.nodes.new(kind); self.x += 40; n.location = (self.x, -(self.x*7) % 900)
        for a, b in k.items():
            setattr(n, a, b)
        return n

    def put(self, s, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        else:
            s.default_value = v

    def out(self, n, kind=None):
        return next(o for o in n.outputs if o.enabled and (kind is None or o.type == kind))

    def vec(self, op, *a):
        n = self.new('ShaderNodeVectorMath', operation=op); i = 0
        for v in a:
            if op == 'SCALE' and i == 1:
                self.put(n.inputs['Scale'], v)
            else:
                self.put(n.inputs[i], v)
            i += 1
        return n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 'Vector']

    def math(self, op, a, b=0.):
        n = self.new('ShaderNodeMath', operation=op); self.put(n.inputs[0], a); self.put(n.inputs[1], b); return n.outputs[0]

    def attr(self, name, kind):
        n = self.new('GeometryNodeInputNamedAttribute', data_type=kind); n.inputs['Name'].default_value = name; return self.out(n)

    def at(self, geometry, value, index, kind='FLOAT_VECTOR'):
        n = self.new('GeometryNodeSampleIndex', data_type=kind, domain='POINT'); self.put(n.inputs['Geometry'], geometry); self.put(next(i for i in n.inputs if i.name == 'Value' and i.enabled), value); self.put(n.inputs['Index'], index); return self.out(n)

    def blur(self, value, turns, weight=None):
        n = self.new('GeometryNodeBlurAttribute', data_type='FLOAT_VECTOR')
        if weight is not None:
            self.put(n.inputs['Weight'], weight)
        self.put(next(i for i in n.inputs if i.name == 'Value' and i.enabled), value); n.inputs['Iterations'].default_value = turns; return self.out(n)

    def move(self, geometry, offset=None, position=None, where=None):
        n = self.new('GeometryNodeSetPosition'); self.put(n.inputs['Geometry'], geometry)
        for k, v in (('Offset', offset), ('Position', position), ('Selection', where)):
            if v is not None:
                self.put(n.inputs[k], v)
        return n.outputs[0]


def _tree(name):
    old = bpy.data.node_groups.get(name)
    if old:
        bpy.data.node_groups.remove(old)
    t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); t.is_modifier = True; n = Net(t); return n, n.new('NodeGroupInput').outputs[0], n.new('NodeGroupOutput').inputs[0]


def _attribute(me, name, kind, field, v):
    a = me.attributes.get(name) or me.attributes.new(name, kind, 'POINT'); a.data.foreach_set(field, np.ascontiguousarray(v).ravel())


def _follow(o, cage, node, share, after, name):
    """The skin of o goes along with the points of the cage: attributes and a modifier behind the modifier `after`."""
    N, K = node.shape; g, inn, out = _tree(name); info = g.new('GeometryNodeObjectInfo', transform_space='ORIGINAL'); info.inputs['Object'].default_value = cage; where = g.out(info, 'GEOMETRY'); pos = g.new('GeometryNodeInputPosition').outputs[0]; total = None
    for k in range(0, K, 3):
        _attribute(o.data, f'HS_SoftNode{k//3}', 'FLOAT_VECTOR', 'vector', node[:, k:k+3]); _attribute(o.data, f'HS_SoftShare{k//3}', 'FLOAT_VECTOR', 'vector', share[:, k:k+3]); a, b = (g.new('ShaderNodeSeparateXYZ') for _ in 'ab'); g.put(a.inputs[0], g.attr(f'HS_SoftNode{k//3}', 'FLOAT_VECTOR')); g.put(b.inputs[0], g.attr(f'HS_SoftShare{k//3}', 'FLOAT_VECTOR'))
        for j in range(3):
            q = g.vec('SCALE', g.at(where, pos, a.outputs[j]), b.outputs[j]); total = q if total is None else g.vec('ADD', total, q)
    _attribute(o.data, 'HS_SoftOn', 'FLOAT', 'value', (share.sum(1) > 1e-4).astype(np.float32)); g.put(out, g.move(inn, offset=total, where=g.math('GREATER_THAN', g.attr('HS_SoftOn', 'FLOAT'), .5))); m = o.modifiers.new(MOD, 'NODES'); m.node_group = g.t; o.modifiers.move(len(o.modifiers)-1, o.modifiers.find(after)+1)


def build(scene, body, collection=None, face=None):
    """Cage, modifiers and sportswear. Once per file."""
    S = Whole(); z, f = S.z, S.f; c = collection or bpy.data.collections.new('SOFT TISSUE')
    if c.name not in scene.collection.children:
        scene.collection.children.link(c)
    me = bpy.data.meshes.new(CAGE); me.from_pydata(np.zeros((S.all, 3)).tolist(), [], S.tri.tolist()); cage = bpy.data.objects.new(CAGE, me); c.objects.link(cage); cage.hide_render = True; cage['for'] = ''; K = z['spread_node'].shape[1]
    for o, after, table in ((body, 'Skeleton', (('skin_vertex', z['skin_vertex'], z['spread_node'], z['spread_weight']), ('rest', f['spread_vertex'], f['spread_node'], f['spread_weight']))), (face, 'Skeleton', (('head', np.arange(len(f['head_node'])), f['head_node'], f['head_weight']),))):
        if o is not None:
            k = K if o is body else 6; node, share = np.zeros((len(o.data.vertices), k), np.float32), np.zeros((len(o.data.vertices), k), np.float32)
            for _, i, a, b in table:
                node[i.astype(int), :a.shape[1]], share[i.astype(int), :a.shape[1]] = a, b
            _follow(o, cage, node, share, after, 'HS soft tissue' if o is body else 'HS soft tissue of the head')
    wear(scene, body, c)
    if TOUCH not in bpy.data.collections:
        c.children.link(bpy.data.collections.new(TOUCH))
    stool(bpy.data.collections[TOUCH]); return cage


def wear(scene, body, c):
    """Top and shorts. They read the finished skin, so they follow sliders, skeleton and soft tissue."""
    v = get(body.data.vertices, 'co', 3).astype(float); _attribute(body.data, 'HS_Under', 'FLOAT', 'value', Cover().under.astype(np.float32)); g, inn, out = _tree('HS under the sportswear'); n = g.new('GeometryNodeStoreNamedAttribute', data_type='FLOAT_VECTOR', domain='POINT'); g.put(n.inputs['Geometry'], inn); n.inputs['Name'].default_value = 'HS_SkinPlace'; g.put(next(i for i in n.inputs if i.name == 'Value' and i.enabled), g.new('GeometryNodeInputPosition').outputs[0]); d = g.math('MULTIPLY', g.attr('HS_Under', 'FLOAT'), -UNDER)
    g.put(out, g.move(n.outputs[0], offset=g.vec('SCALE', g.new('GeometryNodeInputNormal').outputs[0], d))); m = body.modifiers.new(BACK, 'NODES'); m.node_group = g.t; body.modifiers.move(len(body.modifiers)-1, body.modifiers.find(MOD)+1)
    C = Cover(); p = C.on(v); me = bpy.data.meshes.new(WEAR); me.from_pydata(p.tolist(), [], C.tri.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); o = bpy.data.objects.new(WEAR, me); c.objects.link(o)
    for n, v, kind in (('HS_A', C.a, 'INT'), ('HS_B', C.b, 'INT'), ('HS_T', C.t, 'FLOAT'), ('HS_Inner', C.inner, 'FLOAT'), ('HS_Gap', C.gap, 'FLOAT'), ('HS_Bridge', C.bridge, 'FLOAT'), ('HS_Span', C.span, 'FLOAT')):
        _attribute(me, n, kind, 'value', v.astype(np.int32 if kind == 'INT' else np.float32))
    k = me.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); k.data.foreach_set('color', np.tile((.030, .036, .052, 1.), (len(me.vertices), 1)).astype(np.float32).ravel()); me.color_attributes.active_color = k      # her dress in the plain grey view
    g, inn, out = _tree('HS sportswear'); info = g.new('GeometryNodeObjectInfo', transform_space='RELATIVE'); info.inputs['Object'].default_value = body; skin = g.out(info, 'GEOMETRY'); pos = g.new('GeometryNodeInputPosition').outputs[0]; nor = g.new('GeometryNodeInputNormal').outputs[0]; place = g.attr('HS_SkinPlace', 'FLOAT_VECTOR'); a, b = (g.at(skin, place, g.attr(n, 'INT')) for n in ('HS_A', 'HS_B'))
    inner, gap = g.attr('HS_Inner', 'FLOAT'), g.attr('HS_Gap', 'FLOAT')

    def keep(geometry, name, value):                                # remember a value of this moment
        n = g.new('GeometryNodeStoreNamedAttribute', data_type='FLOAT_VECTOR', domain='POINT'); g.put(n.inputs['Geometry'], geometry); n.inputs['Name'].default_value = name; g.put(next(i for i in n.inputs if i.name == 'Value' and i.enabled), value); return n.outputs[0]
    q = keep(keep(g.move(inn, position=g.vec('ADD', a, g.vec('SCALE', g.vec('SUBTRACT', b, a), g.attr('HS_T', 'FLOAT')))), 'skin', pos), 'own', nor); q = g.move(q, position=g.blur(pos, BLUR, inner)); skin, own = g.attr('skin', 'FLOAT_VECTOR'), g.attr('own', 'FLOAT_VECTOR')
    for place, way in SPAN:
        n = g.vec('NORMALIZE', g.blur(nor, way, inner)); q = g.move(q, offset=g.vec('SCALE', n, g.math('MULTIPLY', g.attr('HS_Span', 'FLOAT'), g.math('MAXIMUM', g.vec('DOT_PRODUCT', g.vec('SUBTRACT', g.blur(pos, place, inner), pos), n), 0.))))
    for _ in range(BRIDGE[0]):
        n = g.vec('NORMALIZE', g.blur(nor, 20, inner)); q = g.move(q, offset=g.vec('SCALE', n, g.math('MULTIPLY', g.attr('HS_Bridge', 'FLOAT'), g.math('MAXIMUM', g.vec('DOT_PRODUCT', g.vec('SUBTRACT', g.blur(pos, BRIDGE[1], inner), pos), n), 0.))))
    q = g.move(q, position=g.blur(pos, 2, inner))
    for _ in range(OUT):
        for n in (own, nor):
            q = g.move(q, offset=g.vec('SCALE', n, g.math('MAXIMUM', g.math('SUBTRACT', gap, g.vec('DOT_PRODUCT', g.vec('SUBTRACT', pos, skin), n)), 0.)))
    g.put(out, q); o.modifiers.new('On the skin', 'NODES').node_group = g.t; m = o.modifiers.new('Round', 'SUBSURF'); m.levels = m.render_levels = 1; m = o.modifiers.new('Hem', 'SOLIDIFY'); m.thickness = .0018; m.offset = -1.
    m = bpy.data.materials.new('HS_Fabric'); m.use_nodes = True; k = m.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.022, .027, .040, 1); k['Roughness'].default_value = .85; k['Specular IOR Level'].default_value = .25; k['Sheen Weight'].default_value = .12; m.diffuse_color = (.05, .06, .09, 1); me.materials.append(m); o.hide_select = True; return o


def dressed(x=None):
    """Sportswear on or off, together with the skin that steps back below it."""
    o = bpy.data.objects.get(WEAR); b = next((q for q in bpy.data.objects if q.type == 'MESH' and BACK in q.modifiers), None)
    if o is None or b is None:
        return False
    if x is not None:
        hide(o, not x); m = b.modifiers[BACK]; m.show_viewport = m.show_render = bool(x)
    return not o.hide_viewport


def stool(c):
    """A plain round stool for the pose Sitting. Its top is placed under this figure when she sits down."""
    n = 40; a = np.arange(n)*2*np.pi/n; ring = [(0., .0), (.150, .0), (.155, .02), (.130, .30), (.178, .955), (.182, .975), (.176, .992), (.160, 1.)]; p = [(r*np.cos(t), r*np.sin(t), h) for r, h in ring[1:] for t in a]; f = [tuple(range(n))[::-1]]+[(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for k in range(len(ring)-2) for i in range(n)]+[tuple((len(ring)-2)*n+i for i in range(n))]
    me = bpy.data.meshes.new(STOOL); me.from_pydata(p, [], f); me.polygons.foreach_set('use_smooth', [len(q.vertices) == 4 for q in me.polygons]); o = bpy.data.objects.new(STOOL, me); c.objects.link(o); m = bpy.data.materials.new('HS_Stool'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.32, .30, .28, 1); m.diffuse_color = (.55, .53, .50, 1); me.materials.append(m); hide(o, True); return o


def hide(o, x):
    o.hide_viewport = o.hide_render = bool(x)


# ---- from the file to the solver ----------------------------------------------------------------------------------------------------------
def lab(scene):
    """(Tissue Lab, Body Lab, model) when connected."""
    T = next((m for n, m in sys.modules.items() if n.rsplit('.', 1)[-1] == 'hs_tissue_lab' and hasattr(m, 'need')), None); q = T and hasattr(scene, 'hs_tissue_r4') and T.linked(scene)
    return (T, *q) if q else None


def figure(scene):
    """What the figure is, as numbers. Changes with every slider."""
    T, L, _ = lab(scene); return tuple(sorted(L.slider_values(scene).items())), tuple(sorted((k, v) for k, v in T.values(scene).items() if v))


def fitted(scene, choice):
    """The solver for this figure and these choices."""
    T, L, m = lab(scene); s = L.slider_values(scene); key = (figure(scene), choice)
    if _kept.get('key') != key:
        t = T.values(scene); lean = m.deform(s, {'model_figure': t.get('model_figure', 0.), 'breast_size': -1.})[0].copy(); S = _kept.get('S') or Whole(); c = dict(choice); base = S.spec['values']
        for k in S.parts:
            part = 'chest' if k.startswith('chest') else 'hips' if k in ('hips', 'belly') else 'limbs'; S.soft[k] = max(c[part], .04); S.values[k] = dict(base[k], gravity=base[k]['gravity']*c['gravity'])
        S.live_ = c['body']; S.calm = c['calm']; S.touch = c['touch']; S.tension = c['muscles']; S.fit(m.deform(s, t)[0], lean); _kept.update(S=S, key=key)
    return _kept['S']


def matrices(arm, R):
    """World matrices of the bones as Blender shows them, in the order of the rig."""
    B = arm.data.bones; k = (arm.data.session_uid, *(np.round(get(B, q, 3), 5).tobytes() for q in ('head_local', 'tail_local')))          # all bones: a longer foot moves only the toes
    if _kept.get('rest') != k:
        _kept.update(rest=k, back=np.array([np.linalg.inv(np.array(arm.data.bones[n].matrix_local)) for n in R.names]))
    return np.einsum('kij,kjl->kil', np.array([arm.pose.bones[n].matrix for n in R.names]), _kept['back'])[:, :3]


def turns(R, M):
    """Turn of every bone against its parent, from the world matrices."""
    return [M[i, :, :3] if p < 0 else M[p, :, :3].T@M[i, :, :3] for i, p in enumerate(R.parent)]


def things(low):
    """Everything in the collection HS Touch, and the floor when a soft part comes near to it."""
    out = [plane((0, 0, 0), (0, 0, 1))] if low < .06 else []; c = bpy.data.collections.get(TOUCH); dg = bpy.context.evaluated_depsgraph_get()
    for o in (c.all_objects if c else ()):
        if o.type == 'MESH' and not o.hide_viewport:
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); W = np.array(o.matrix_world); v = get(me.vertices, 'co', 3)@W[:3, :3].T+W[:3, 3]; t = get(me.loop_triangles, 'vertices', 3, np.int32); e.to_mesh_clear()
            if len(t):
                out.append(solid(v, t))
    return out


def sit(S, goal, show):
    """Bring the stool under her. She sinks in by 14 mm."""
    o = bpy.data.objects.get(STOOL)
    if o is None:
        return
    hide(o, not show)
    if show:
        i = np.flatnonzero((S.part == S.parts.index('hips')) & S.free); p = goal[i]; low = p[p[:, 2] < p[:, 2].min()+.03]; top = float(p[:, 2].min())+.014; o.location = (float((p[:, 0].min()+p[:, 0].max())/2), float(np.percentile(low[:, 1], 60)), 0.); o.scale = (1.05, 1.05, max(top, .05)); bpy.context.view_layer.update()


def ready(scene, choice, R, M, L=None):
    """(solver, goal of the cage, turns) for this moment."""
    from rig.core import key_weights
    from . import moves
    S = fitted(scene, choice); L = L if L is not None else turns(R, M); S.flex(moves.work(R, R.now, L) if S.tension else {}); return (S, *S.targets(M, key_weights(R, R.now, L)))


# ---- from the solver to the file -------------------------------------------------------------------------------------------------------------
def rest(d, mark=''):
    """Store a pose at rest."""
    o = bpy.data.objects[CAGE]
    if o.data.shape_keys:
        o.shape_key_clear()
    o.data.vertices.foreach_set('co', np.asarray(d, np.float32).ravel()); o.data.update(); o['for'] = mark


def film(D, first, loop, mark=''):
    """Store a movement: D has one state of the cage per picture, from the picture `first`. loop: after the last one it starts again."""
    o = bpy.data.objects[CAGE]; n = len(D)
    if o.data.shape_keys:
        o.shape_key_clear()
    for i, d in enumerate([*D, D[0]] if loop else D):
        k = o.shape_key_add(name=f'{i:04d}', from_mix=False); k.data.foreach_set('co', np.asarray(d, np.float32).ravel()); k.interpolation = 'KEY_LINEAR'
    q = o.data.shape_keys; q.use_relative = False; w = q.driver_add('eval_time').driver; w.type = 'SCRIPTED'; w.expression = f'(frame-{first})%{n}*10' if loop else f'min(max(frame-{first},0),{n-1})*10'; o.data.update(); o['for'] = mark


def mark(key):
    a = bpy.data.objects.get('HS_Rig'); return hashlib.md5((repr(key)+(a.get('hs_shoe', '') if a else '')).encode()).hexdigest()          # other shoes, another walk


class Loop:
    """Work out one of the ready movements bit by bit, so that the window stays alive. `go` works for so many seconds and says how much is done (0..1)."""
    def __init__(self, scene, choice, R, how, count):
        from . import clip
        S = fitted(scene, choice); S.colliders = []; self.out = []; self.clip = clip; self.work = clip.pictures(S, R, how, count, self.out); self.done = 0.

    def go(self, seconds=.1):
        end = time.perf_counter()+seconds
        while time.perf_counter() < end and self.done < 1.:
            self.done = next(self.work, 1.)
        return self.done

    def result(self):
        """One loop whose end fits its beginning."""
        return self.clip.closed([d for d, _ in self.out])
