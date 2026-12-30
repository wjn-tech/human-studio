"""Hair inside Blender. Works on HS_Character.blend.

`HS_Hair` has all strands for pictures, `HS_Hair view` the same style as fine ribbons for the window (a mesh, because the plain grey view shows colours on meshes only). Both ride on the head bone. Geometry nodes move every strand with its place on the skin of the head,
so hair follows each face and head size at once, and add what the guides have moved: `HS_Hair guides` holds the movement of about 260 guide strands in metres, at rest directly, for a movement as absolute shape keys, one
for every picture. So files play and render without any script."""
import bpy
import numpy as np

from clothes.blend import Tree
from soft.blend import get

from . import data as D
from .solve import Hair, Surface, unit

HAIR, VIEW, GUIDES, BAND, SCALP, LIGHT = 'HS_Hair', 'HS_Hair view', 'HS_Hair guides', 'HS_Hair band', 'HS_Hair scalp', 'HS_Hair light version'
FULL, QUICK = 75000, 220000                                   # strands of a picture, ribbon points of the window
LOOK = dict(root=(.030, .016, .010), tip=(.052, .028, .017), streak=(.16, .085, .045), streaks=0., fade=.45, shine=.6, vary=.35, band=(.012, .012, .014))
_kept = {}


def rig(): return bpy.data.objects.get('HS_Rig')
def face(): return bpy.data.objects.get('HS_Face')
def body(): return next((o for o in bpy.data.objects if o.type == 'MESH' and 'Press' in o.modifiers and o.name != 'HS_Face'), None)
def worn(): o = bpy.data.objects.get(VIEW); return o['hair'] if o is not None else ''
def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


# ---- nodes ---------------------------------------------------------------------------------------------------------------------------------------
def nodes(name, curves):
    """Strand or band: along with the skin of the head and with the guides."""
    g = Tree(name); f = g.object(face()); q = g.object(bpy.data.objects[GUIDES], 'ORIGINAL'); pos = g.new('GeometryNodeInputPosition').outputs[0]; add = g.vec

    def once(v):                                                     # one value for the whole strand
        if not curves:
            return v
        n = g.new('GeometryNodeFieldOnDomain', domain='CURVE', data_type='FLOAT_VECTOR'); g.put(next(i for i in n.inputs if i.enabled), v); return g.out(n)
    I, W = g.parts(g.attr('HH_I', 'FLOAT_VECTOR')), g.parts(g.attr('HH_W', 'FLOAT_VECTOR')); s = None
    for k in range(3):
        p = add('SCALE', g.at(f, pos, g.whole(I[k])), W[k]); s = p if s is None else add('ADD', s, p)
    move = once(add('SUBTRACT', s, g.attr('HH_Rest', 'FLOAT_VECTOR'))); G, S = g.parts(g.attr('HH_G', 'FLOAT_VECTOR')), g.parts(g.attr('HH_S', 'FLOAT_VECTOR')); t = g.attr('HH_T', 'FLOAT'); low = g.math('MINIMUM', g.math('FLOOR', t), D.NODES-2.); r = g.math('SUBTRACT', t, low); at = []

    def whole(i, block):
        n = g.new('ShaderNodeMath', operation='ADD'); g.put(n.inputs[0], i); g.put(n.inputs[1], block); return g.whole(n.outputs[0])
    for k in range(3):
        a = g.math('ADD', G[k], low); at.append((g.whole(a), g.whole(g.math('ADD', a, 1.)), S[k]))

    def guide(block):                                                # what the three guides say here
        v = None
        for a, b, w in at:
            if block is not None:
                a, b = (whole(i, block) for i in (a, b))
            x, y = g.at(q, pos, a), g.at(q, pos, b); p = add('SCALE', add('ADD', x, add('SCALE', add('SUBTRACT', y, x), r)), w); v = p if v is None else add('ADD', v, p)
        return v
    n = g.new('GeometryNodeAttributeDomainSize', component='MESH'); g.put(n.inputs[0], q); size = g.math('DIVIDE', n.outputs['Point Count'], 3.); move = add('ADD', move, guide(None)); e = g.move(g.inn, offset=move)
    # waves and loose hair do not go into what they lie on: the guide knows place and direction of the ground, which falls away to all sides like a ball of 12 cm
    c, d = guide(size), guide(g.math('MULTIPLY', size, 2.)); much = add('LENGTH', d); d = add('NORMALIZE', d); o = add('SUBTRACT', pos, c); h = add('DOT_PRODUCT', o, d); side = g.math('SUBTRACT', add('DOT_PRODUCT', o, o), g.math('MULTIPLY', h, h)); drop = g.math('MINIMUM', g.math('MULTIPLY', side, 4.2), .016); push = g.clamp(g.math('SUBTRACT', g.math('SUBTRACT', g.math('ADD', .0012, g.math('MULTIPLY', g.attr('HH_Rise', 'FLOAT'), .006)), h), drop), 0., .035); k = g.clamp(g.math('MULTIPLY', g.math('SUBTRACT', much, .35), 2.5), 0., 1.); k = g.math('MULTIPLY', k, g.clamp(g.math('SUBTRACT', t, 1.), 0., 1.)); k = g.math('MULTIPLY', k, g.clamp(g.math('MULTIPLY', g.math('SUBTRACT', .0042, side), 500.), 0., 1.)); g.put(g.end, g.move(e, offset=add('SCALE', d, g.math('MULTIPLY', push, k)))); return g.t


def material(plain=False):
    """Hair for both renderers: real light scattering in Cycles, a quick one with a long highlight in EEVEE. plain: only the quick one, for the ribbons of the window. Colours are free."""
    name = HAIR+(' ribbons' if plain else ' material'); m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; N.clear()

    def new(kind, name='', **k):
        n = N.new(kind); n.name = n.label = name or n.name; n.location = (len(N)*60-900, -(len(N)*97) % 700); [setattr(n, a, b) for a, b in k.items()]; return n

    def math(op, a, b, clamp=False):
        n = new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in zip(n.inputs, (a, b)):
            L.new(v, i) if isinstance(v, bpy.types.NodeSocket) else setattr(i, 'default_value', v)
        return n.outputs[0]

    def attr(name): return new('ShaderNodeAttribute', attribute_name=name).outputs['Fac']

    def value(name, v): n = new('ShaderNodeValue', name); n.outputs[0].default_value = v; return n.outputs[0]

    def colour(name, v): n = new('ShaderNodeRGB', name); n.outputs[0].default_value = (*v, 1); return n.outputs[0]

    def mix(f, a, b, how='MIX'):
        n = new('ShaderNodeMix', data_type='RGBA', blend_type=how); L.new(f, n.inputs[0]) if isinstance(f, bpy.types.NodeSocket) else setattr(n.inputs[0], 'default_value', f); L.new(a, n.inputs[6]); L.new(b, n.inputs[7]); return n.outputs[2]
    own, lock, u = attr('HH_Own'), attr('HH_Lock'), attr('HH_U'); fade = value('Fade', LOOK['fade']); f = math('DIVIDE', math('SUBTRACT', u, math('MULTIPLY', fade, .75)), .45, True); f = math('MULTIPLY', math('MULTIPLY', f, f), math('SUBTRACT', 3., math('MULTIPLY', f, 2.))); c = mix(f, colour('Root', LOOK['root']), colour('Tip', LOOK['tip']))
    k = math('MULTIPLY', math('LESS_THAN', math('ADD', math('MULTIPLY', lock, .8), math('MULTIPLY', own, .2)), value('Streaks', LOOK['streaks'])), math('MULTIPLY', math('MULTIPLY', u, 7.), 1., True)); c = mix(math('MULTIPLY', k, .8), c, colour('Streak', LOOK['streak'])); v = new('ShaderNodeVectorMath', operation='SCALE'); L.new(c, v.inputs[0]); L.new(math('ADD', math('MULTIPLY', math('SUBTRACT', own, .5), math('MULTIPLY', value('Vary', LOOK['vary']), 2.)), 1.), v.inputs['Scale']); c = v.outputs[0]; shine = value('Shine', LOOK['shine']); rough = math('SUBTRACT', .42, math('MULTIPLY', shine, .24))
    if not plain:
        h = new('ShaderNodeBsdfHairPrincipled', 'Strand'); h.model = 'CHIANG'; h.parametrization = 'COLOR'; L.new(c, h.inputs['Color']); L.new(rough, h.inputs['Roughness']); h.inputs['Radial Roughness'].default_value = .38; h.inputs['Random Roughness'].default_value = .25; L.new(own, h.inputs['Random']); o = new('ShaderNodeOutputMaterial', 'Cycles', target='CYCLES'); L.new(h.outputs[0], o.inputs[0])
    p = new('ShaderNodeBsdfPrincipled', 'Quick'); w = new('ShaderNodeVectorMath', operation='SCALE'); w.inputs['Scale'].default_value = 1.7; L.new(c, w.inputs[0]); L.new(w.outputs[0], p.inputs['Base Color']); L.new(math('ADD', rough, .16), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = .45; o = new('ShaderNodeOutputMaterial', 'Eevee', target='ALL' if plain else 'EEVEE'); L.new(p.outputs[0], o.inputs[0]); m.diffuse_color = (*[x**.45 for x in LOOK['root']], 1); m.roughness = .45; return m


def band_material():
    m = bpy.data.materials.get(BAND)
    if m is None:
        m = bpy.data.materials.new(BAND); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*LOOK['band'], 1); p.inputs['Roughness'].default_value = .62; m.diffuse_color = (.05, .05, .055, 1)
    return m


def colours(**k):
    """root, tip, streak: linear colours, streaks: share of lighter locks, fade: where the tip colour begins, shine, vary, band."""
    for m in (material(), material(True)):
        N = m.node_tree.nodes
        for a, v in k.items():
            if a != 'band':
                N[a.capitalize()].outputs[0].default_value = (*v, 1) if a in ('root', 'tip', 'streak') else v
        m.diffuse_color = (*[x**.45 for x in N['Root'].outputs[0].default_value[:3]], 1)
    if 'band' in k:
        b = band_material(); b.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*k['band'], 1); b.diffuse_color = (*[x**.45 for x in k['band']], 1)
    scalp(); paint()


def paint():
    """The same colours on the ribbons, for the plain grey view."""
    o = bpy.data.objects.get(VIEW)
    if o is None:
        return
    N = material().node_tree.nodes; c = lambda n: np.array(N[n].outputs[0].default_value[:3]); w = lambda n: N[n].outputs[0].default_value; d = o.data; f = lambda n: get(d.attributes[n].data, 'value', 1); u, own, lock = f('HH_U'), f('HH_Own'), f('HH_Lock'); t = np.clip((u-w('Fade')*.75)/.45, 0, 1); t = (t*t*(3-2*t))[:, None]; q = c('Root')*(1-t)+c('Tip')*t; k = ((lock*.8+own*.2 < w('Streaks'))*np.clip(u*7, 0, 1)*.8)[:, None]; q = (q*(1-k)+c('Streak')*k)*(1+(own-.5)*2*w('Vary'))[:, None]; a = d.color_attributes.get('HS_Tissue_View') or d.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.clip(q*1.5, 0, 1), np.ones(len(q))].astype(np.float32).ravel()); d.color_attributes.active_color = a; d.update()


# ---- scalp ---------------------------------------------------------------------------------------------------------------------------------------
def scalp(on=True):
    """The skin below the hair takes a soft shade of the hair colour, along the own hairline. It takes the place of the painted scalp that came with the first portraits."""
    o = face(); r = D.roots(); v = np.zeros(len(o.data.vertices), np.float32); v[r['paint'].astype(int)] = r['painted']/255.*float(on); a = o.data.attributes.get('scalp') or o.data.attributes.new('scalp', 'FLOAT', 'POINT'); a.data.foreach_set('value', v); k = o.data.attributes.get('HS_Tissue_View')
    if k is not None:                                                # and in the plain grey view
        c = get(k.data, 'color', 4); w = (v[:, None]*.9); i = r['paint'].astype(int); c[i, :3] = (np.array([.4, .39, .38])*(1-w)+np.clip(np.array(material().node_tree.nodes['Root'].outputs[0].default_value[:3])*1.3, 0, 1)*w)[i]; k.data.foreach_set('color', c.ravel())
    o.data.update(); t = next((m.node_tree for m in o.data.materials if m and m.node_tree and 'Math.003' in m.node_tree.nodes and 'Mix.020' in m.node_tree.nodes), None)
    if t is None:
        return
    N = t.nodes; c = N.get(SCALP)
    if c is None:
        c = N.new('ShaderNodeRGB'); c.name = c.label = SCALP; c.location = N['Mix.020'].location[0]-250, N['Mix.020'].location[1]-250; t.links.new(c.outputs[0], N['Mix.020'].inputs[7])
    N['Math.003'].inputs[1].default_value = .55; q = np.array(material().node_tree.nodes['Root'].outputs[0].default_value[:3]); c.outputs[0].default_value = (*((q*.5+q.mean()*.5)*1.1), 1)


# ---- objects -------------------------------------------------------------------------------------------------------------------------------------
def _on_head(o):
    c = o.constraints.new('COPY_TRANSFORMS'); c.name = 'On the head bone'; c.target = rig(); c.subtarget = 'Head'


def _attributes(d, values, domain):
    for n, (kind, v) in values.items():
        a = d.attributes.get(n)
        if a is not None and (a.data_type != kind or len(a.data) != len(v)):
            d.attributes.remove(a); a = None
        a = a or d.attributes.new(n, kind, domain); a.data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', np.ascontiguousarray(v, np.float32).ravel())


def _collection(scene):
    c = bpy.data.collections.get('HAIR') or bpy.data.collections.new('HAIR')
    if not any(c.name in q.children for q in (scene.collection, *scene.collection.children_recursive)):
        scene.collection.children.link(c)
    return c


def curves(scene, name, S, F, i, thick):
    """The object with these strands. Same number of strands as before: only the numbers change."""
    n, k = F.shape[:2]; o = bpy.data.objects.get(name); r = D.roots(); q = S.near[i, 0]; g = np.random.default_rng(2)
    if o is not None and (len(o.data.curves), len(o.data.points)) != (n, n*k):
        d = o.data; o.data = bpy.data.hair_curves.new(name); bpy.data.hair_curves.remove(d); o.data.name = name; o.data.add_curves([k]*n)
    if o is None:
        d = bpy.data.hair_curves.new(name); d.add_curves([k]*n); o = bpy.data.objects.new(name, d); _collection(scene).objects.link(o); _on_head(o); o.modifiers.new('With head and guides', 'NODES').node_group = bpy.data.node_groups.get('HH strands') or nodes('HH strands', True)
    d = o.data; d.position_data.foreach_set('vector', F.ravel()); u = np.linspace(0, 1, k)[None]; a = (.45+.55*r['thin'][i]/255.)[:, None]*(.72+.56*g.random((n, 1))); w = (.0000640*thick*(FULL/n)**.80*a*(1-.62*u**2.2)).astype(np.float32); l = np.random.default_rng(5).random(S.lock.max()+1)[S.lock[q]]
    _attributes(d, {'HH_G': ('FLOAT_VECTOR', S.by[q]*D.NODES), 'HH_S': ('FLOAT_VECTOR', S.much[q]), 'HH_I': ('FLOAT_VECTOR', r['corner'][i]), 'HH_W': ('FLOAT_VECTOR', r['share'][i]), 'HH_Rest': ('FLOAT_VECTOR', r['root'][i]), 'HH_Own': ('FLOAT', g.random(n)), 'HH_Lock': ('FLOAT', l), 'HH_Rise': ('FLOAT', g.random(n))}, 'CURVE'); _attributes(d, {'radius': ('FLOAT', w), 'HH_U': ('FLOAT', np.broadcast_to(u, (n, k))), 'HH_T': ('FLOAT', np.broadcast_to(u*(D.NODES-1), (n, k)))}, 'POINT')
    if not d.materials:
        d.materials.append(material())
    d.update_tag(); o.hide_select = True; return o


def ribbons(scene, S, F, i, thick):
    """The hair of the window: a flat ribbon for every strand, turned outwards."""
    n, k = F.shape[:2]; o = bpy.data.objects.get(VIEW); r = D.roots(); q = S.near[i, 0]; g = np.random.default_rng(2); u = np.linspace(0, 1, k)
    if o is not None and len(o.data.vertices) != 2*n*k:
        d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d); o = None
    if o is None:
        d = bpy.data.meshes.new(VIEW); a = (np.arange(n)[:, None]*2*k+np.arange(k-1)[None]*2)[..., None]+np.array([0, 1, 3, 2]); m = n*(k-1); d.vertices.add(2*n*k); d.loops.add(4*m); d.polygons.add(m); d.loops.foreach_set('vertex_index', a.astype(np.int32).ravel()); d.polygons.foreach_set('loop_start', np.arange(m, dtype=np.int32)*4); d.polygons.foreach_set('loop_total', np.full(m, 4, np.int32)); d.polygons.foreach_set('use_smooth', np.ones(m, bool)); d.update(calc_edges=True); o = bpy.data.objects.new(VIEW, d); _collection(scene).objects.link(o); _on_head(o); o.modifiers.new('With head and guides', 'NODES').node_group = bpy.data.node_groups.get('HH band') or nodes('HH band', False); d.materials.append(material(True))
    t = unit(np.gradient(F, axis=1)); c = np.array([0, .06, .012], np.float32); v = F-c; v[..., 1] *= .35; side = unit(np.cross(t, unit(v-(v*t).sum(2, keepdims=True)*t))); own = g.random(n); w = (.00044*thick*(13000/n)**.8*(.5+.5*r['thin'][i]/255.)*(.72+.56*own))[:, None]*(1-.62*u[None]**2.2); x = np.stack([F-side*w[..., None], F+side*w[..., None]], 2); l = np.random.default_rng(5).random(S.lock.max()+1)[S.lock[q]]; d = o.data; f = lambda a: np.repeat(a, 2*k, 0)
    d.vertices.foreach_set('co', x.astype(np.float32).ravel()); _attributes(d, {'HH_G': ('FLOAT_VECTOR', f(S.by[q]*D.NODES)), 'HH_S': ('FLOAT_VECTOR', f(S.much[q])), 'HH_I': ('FLOAT_VECTOR', f(r['corner'][i])), 'HH_W': ('FLOAT_VECTOR', f(r['share'][i])), 'HH_Rest': ('FLOAT_VECTOR', f(r['root'][i])), 'HH_Own': ('FLOAT', f(own)), 'HH_Lock': ('FLOAT', f(l)), 'HH_Rise': ('FLOAT', f(g.random(n))), 'HH_U': ('FLOAT', np.tile(np.repeat(u, 2), n)), 'HH_T': ('FLOAT', np.tile(np.repeat(u*(D.NODES-1), 2), n))}, 'POINT'); d.update(); o['points'] = k; o.hide_select = True; return o


def bands(scene, S, P):
    """Hair bands of a style as one mesh."""
    old = bpy.data.objects.get(BAND); ties = S.spec['ties']
    if old is not None:
        me = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(me)
    if not ties:
        return None
    V, T, U, at = [], [], [], []; m, n = 40, 12; r = D.roots()
    for t in ties:
        c, x = np.array(t['at']), unit(np.array(t['axis'])); a = unit(np.cross(x, [0, 1, 0] if abs(x[1]) < .9 else [1, 0, 0])); b = np.cross(x, a); p, q = np.meshgrid(np.arange(m)*2*np.pi/m, np.arange(n)*2*np.pi/n, indexing='ij'); d = np.cos(p)[..., None]*a+np.sin(p)[..., None]*b; e = t['thick']*(1+.10*np.sin(p*9+q*2)); v = c+d*(t['ring']+t['thick']*.35+e*np.cos(q))[..., None]+x*(e*np.sin(q))[..., None]; k = len(V)*m*n; i, j = np.meshgrid(np.arange(m), np.arange(n), indexing='ij'); f = np.stack([i*n+j, ((i+1) % m)*n+j, ((i+1) % m)*n+(j+1) % n, i*n+(j+1) % n], -1).reshape(-1, 4); T.append(f+k); V.append(v.reshape(-1, 3))
        w = np.linalg.norm(P-c, axis=2); z = w.min(1).argmin(); U.append((z, w[z].argmin()/(P.shape[1]-1))); at.append(np.linalg.norm(r['root']-c, axis=1).argmin())
    v, f = np.concatenate(V), np.concatenate(T); me = bpy.data.meshes.new(BAND); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(f)); o = bpy.data.objects.new(BAND, me); _collection(scene).objects.link(o); _on_head(o); z = np.repeat([a for a, _ in U], m*n); i = np.repeat(at, m*n); _attributes(me, {'HH_G': ('FLOAT_VECTOR', S.by[z]*D.NODES), 'HH_S': ('FLOAT_VECTOR', S.much[z]), 'HH_I': ('FLOAT_VECTOR', r['corner'][i]), 'HH_W': ('FLOAT_VECTOR', r['share'][i]), 'HH_Rest': ('FLOAT_VECTOR', r['root'][i]), 'HH_T': ('FLOAT', np.repeat([b for _, b in U], m*n)*(D.NODES-1)), 'HH_Rise': ('FLOAT', np.zeros(len(v)))}, 'POINT'); o.modifiers.new('With head and guides', 'NODES').node_group = bpy.data.node_groups.get('HH band') or nodes('HH band', False); me.materials.append(band_material()); o.hide_select = True; return o


def light(scene, level=0, wish=None):
    """The light version for games: strips with a painted texture and a thin cap. It follows head, face and guides like the strands. level: 0 near, 1 middle, 2 far."""
    from . import cards as K
    from clothes.blend import _tris
    S = D.style(worn()); P = S.leading(**(wish or {})); v, q, uv, s_, u, out = K.strips(S, P, level); r = D.roots(); f = face(); e = np.zeros(len(f.data.vertices)); e[r['paint'].astype(int)] = r['painted']/255.; B = np.array(rig().pose.bones['Head'].matrix); x = f.evaluated_get(bpy.context.evaluated_depsgraph_get()); W = np.array(x.matrix_world); h = (get(x.data.vertices, 'co', 3)[:len(e)].astype(float)@W[:3, :3].T+W[:3, 3]-B[:3, 3])@B[:3, :3]; tri = _tris(f); c, t, cn, cuv, i = K.cap(h, tri, e); n = len(v); old = bpy.data.objects.get(LIGHT)
    if old is not None:
        d = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(d)
    me = bpy.data.meshes.new(LIGHT); me.from_pydata(np.concatenate([v, c]).tolist(), [], [*q.tolist(), *(t+n).tolist()]); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate([uv, cuv])[L].astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(np.concatenate([out, cn]).tolist()); o = bpy.data.objects.new(LIGHT, me); _collection(scene).objects.link(o); _on_head(o); w_, b_ = np.unique(s_, return_inverse=True); near = np.concatenate([Surface.between(P[w_[k:k+100], 0], r['root']).argmin(1) for k in range(0, len(w_), 100)])[b_]; m = len(c); o3 = np.zeros((m, 3))
    _attributes(me, {'HH_G': ('FLOAT_VECTOR', np.r_[S.by[s_]*D.NODES, o3]), 'HH_S': ('FLOAT_VECTOR', np.r_[S.much[s_], o3]), 'HH_I': ('FLOAT_VECTOR', np.r_[r['corner'][near], np.repeat(i[:, None], 3, 1)]), 'HH_W': ('FLOAT_VECTOR', np.r_[r['share'][near], np.tile([1., 0, 0], (m, 1))]), 'HH_Rest': ('FLOAT_VECTOR', np.r_[r['root'][near], h[i]]), 'HH_T': ('FLOAT', np.r_[u*(D.NODES-1), np.zeros(m)]), 'HH_Rise': ('FLOAT', np.r_[np.random.default_rng(1).random(n), np.zeros(m)])}, 'POINT'); o.modifiers.new('With head and guides', 'NODES').node_group = bpy.data.node_groups.get('HH band') or nodes('HH band', False); me.materials.append(light_material()); o['level'] = level; o['cap'] = n; o['triangles'] = int(2*len(q)+len(t)); o.hide_select = True; show_light(True); return o


def light_material():
    from . import cards as K
    m = bpy.data.materials.get(LIGHT) or bpy.data.materials.new(LIGHT); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); q = material().node_tree.nodes; w = lambda n: q[n].outputs[0].default_value; c, n, r = K.texture(w('Root')[:3], w('Tip')[:3], w('Streak')[:3], w('Streaks'), w('Fade')); size = len(c); f = lambda x: np.where(x < .0031308, 12.92*x, 1.055*np.maximum(x, 1e-9)**(1/2.4)-.055); one = np.ones((size, size, 1), np.float32); r = np.clip(r+.12-.25*w('Shine'), .2, .9); T = {}
    for k, a, space in (('colour', np.concatenate([f(c[..., :3]), c[..., 3:]], -1), 'sRGB'), ('relief', np.concatenate([n, one], -1), 'Non-Color'), ('rough', np.concatenate([one, r[..., None], one*0, one], -1), 'Non-Color')):
        im = bpy.data.images.get(f'{LIGHT} {k}')
        if im is not None:                                           # a new picture: renderers keep the old one otherwise
            bpy.data.images.remove(im)
        im = bpy.data.images.new(f'{LIGHT} {k}', size, size, alpha=k == 'colour'); im.colorspace_settings.name = space; im.alpha_mode = 'CHANNEL_PACKED' if k == 'colour' else im.alpha_mode; im.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); im.update(); im.pack(); T[k] = N.new('ShaderNodeTexImage'); T[k].image = im
    p = N.new('ShaderNodeBsdfPrincipled'); o = N.new('ShaderNodeOutputMaterial'); L.new(p.outputs[0], o.inputs[0]); L.new(T['colour'].outputs[0], p.inputs['Base Color']); g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .38; L.new(T['colour'].outputs[1], g.inputs[0]); L.new(g.outputs[0], p.inputs['Alpha']); s_ = N.new('ShaderNodeSeparateColor'); L.new(T['rough'].outputs[0], s_.inputs[0]); L.new(s_.outputs[1], p.inputs['Roughness']); L.new(s_.outputs[2], p.inputs['Metallic']); a = N.new('ShaderNodeNormalMap'); L.new(T['relief'].outputs[0], a.inputs['Color']); L.new(a.outputs[0], p.inputs['Normal']); m.use_backface_culling = False; m.diffuse_color = (*[x**.45 for x in w('Root')[:3]], 1); return m


def show_light(on):
    """The light version instead of the strands, in the window and in pictures."""
    o, v, h = (bpy.data.objects.get(n) for n in (LIGHT, VIEW, HAIR))
    if not on and o is not None:
        d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d); o = None
    if v is not None:
        v.hide_viewport = o is not None
    show_view(h is None)
    if o is not None:
        for x in (v, h):
            if x is not None:
                x.hide_render = True


def guides(scene, count):
    o = bpy.data.objects.get(GUIDES)
    if o is None or len(o.data.vertices) != 3*count*D.NODES:
        me = bpy.data.meshes.new(GUIDES); me.from_pydata(np.zeros((3*count*D.NODES, 3)).tolist(), [], [])          # movement, ground below, its direction
        if o is None:
            o = bpy.data.objects.new(GUIDES, me); _collection(scene).objects.link(o); o.hide_render = True; o.hide_select = True; o['for'] = ''; o.hide_set(True)
        else:
            q = o.data; o.shape_key_clear() if q.shape_keys else None; o.data = me; bpy.data.meshes.remove(q); me.name = GUIDES
    return o


def wear(scene, name, wish=None, thick=1., full=True, amount=1.):
    """Put on a hairstyle, or change it. wish: length, volume, curls, curl_size for data.Style.leading, full: also all strands for pictures (about a second), amount: share of the strands."""
    if not name:
        for n in (HAIR, VIEW, BAND, LIGHT, GUIDES):
            o = bpy.data.objects.get(n)
            if o is not None:
                d = o.data; bpy.data.objects.remove(o); (bpy.data.hair_curves if n == HAIR else bpy.data.meshes).remove(d)
        for g in ('HH strands', 'HH band'):
            if g in bpy.data.node_groups:
                bpy.data.node_groups.remove(bpy.data.node_groups[g])
        scalp(False); return None
    S = D.style(name); P = S.leading(**(wish or {})); q = guides(scene, len(S.guide))
    if q.get('hair') != name:                                        # another style: no movement until it is worked out
        rest(np.zeros((len(q.data.vertices), 3))); q['hair'] = name
    m = 40 if (wish or {}).get('curls') else D.FINE.get(name, 14); F, i = S.strands(P, int(QUICK/(m+3)*amount), m); v = ribbons(scene, S, F, i, thick); v['hair'] = name; bands(scene, S, P); _kept['guides'] = (name, tuple(sorted((wish or {}).items())), S.guides(P), S.spec); all_(scene, name, wish, thick, amount) if full else show_view(True); scalp(); paint(); return v


def all_(scene, name, wish=None, thick=1., amount=1.):
    """All strands for pictures."""
    S = D.style(name); P = S.leading(**(wish or {})); F, i = S.strands(P, int(FULL*amount*min(1, 48/P.shape[1]))); o = curves(scene, HAIR, S, F, i, thick); o.hide_viewport = True; show_view(False); return o


def show_view(alone):
    """alone: the strands of the window are also those of the picture, as long as the full head is not made."""
    v, o = bpy.data.objects.get(VIEW), bpy.data.objects.get(HAIR)
    if LIGHT in bpy.data.objects:
        return
    if v is not None:
        v.hide_render = not alone
    if o is not None:
        o.hide_render = alone


# ---- movement ------------------------------------------------------------------------------------------------------------------------------------
def rest(d, mark=''):
    o = bpy.data.objects[GUIDES]
    if o.data.shape_keys:
        o.shape_key_clear()
    o.data.vertices.foreach_set('co', np.asarray(d, np.float32).ravel()); o.data.update(); o['for'] = mark


def film(X, first, mark='', loop=True):
    """X: what Work gives for every picture, from the picture `first`. loop: after the last one it starts again."""
    o = bpy.data.objects[GUIDES]; n = len(X)
    if o.data.shape_keys:
        o.shape_key_clear()
    for i, d in enumerate([*X, X[0]] if loop else X):
        k = o.shape_key_add(name=f'{i:04d}', from_mix=False); k.data.foreach_set('co', np.asarray(d, np.float32).ravel()); k.interpolation = 'KEY_LINEAR'
    q = o.data.shape_keys; q.use_relative = False; w = q.driver_add('eval_time').driver; w.type = 'SCRIPTED'; w.expression = f'(frame-{first})%{n}*10' if loop else f'min(max(frame-{first},0),{n-1})*10'; o.data.update(); o['for'] = mark


def surface(name, low):
    """Points of the visible mesh of an outfit for the hair to lie on, about 14 mm apart: numbers, the direction away from her when it was made. Pieces that are off or lie below others do not count."""
    from clothes import blend as C
    from clothes.skin import thin
    q = C.outfit(name); o = C.mesh_of(name); off = {int(i) for i in o['away']}; key = ('surface', name, tuple(sorted(off)), round(low, 3))
    if key not in _kept:
        x = q.on_nodes(q.z['at'].astype(float)); node = q.on_nodes.index[np.arange(q.m), q.on_nodes.share.argmax(1)]; n = unit(q.z['facing'].astype(float)[node]); i = thin(x, .014); ok = (x[:, 2] > low) & ~np.isin(q.piece, list(off)) & ~C.hidden(q, lambda k: k not in off); i = i[ok[i]]; _kept[key] = i, n[i], node[i]
    return _kept[key]


def cloth(sol, p, d, on):
    """An outfit now: places and directions of these points of its mesh."""
    T, F, _ = sol.goal(p); i, n, node = on; return sol.o.on_nodes(T+d, only=i), np.einsum('nij,ni->nj', F[node], np.einsum('nij,nj->ni', sol.F0[node], n))


def cloth_film(name):
    """What the clothes have stored: movement of the carriers for every picture, or one at rest."""
    from clothes.blend import points_of
    o = points_of(name); k = o.data.shape_keys
    if k is None:
        return [get(o.data.vertices, 'co', 3).astype(float)]
    loop = '%' in k.animation_data.drivers[0].driver.expression; return [get(b.data, 'co', 3).astype(float) for b in list(k.key_blocks)[:-1 if loop else None]]


def top_layer(p, n, wide=.012):
    """Hair lies on what is on top: points that have others above them, within 5 cm, are left out: skin below cloth, a coat below its collar."""
    q = p-p.mean(0); q, n = q.astype(np.float32), n.astype(np.float32); keep = np.ones(len(q), bool); l = (q*q).sum(1)
    for a in range(0, len(q), 1500):
        i = slice(a, a+1500); h = n[i]@q.T-(n[i]*q[i]).sum(1)[:, None]; d = l[i][:, None]+l[None]-2*(q[i]@q.T); keep[i] = ~((h > .003) & (h < .05) & (d-h*h < wide*wide) & (n[i]@n.T > .25)).any(1)
    return np.flatnonzero(keep)


def between(A, B, u):
    """A bone on its way from A to B."""
    M = A+(B-A)*u; U, _, V = np.linalg.svd(M[:, :3]); return np.c_[U@V, M[:, 3]]


CALM = 24                                                            # pictures in which hair comes to rest in a pose
def calmer(left): return .86 if left > -26 else 1.


def still(loose=1., heavy=1.):
    """Where the guides come to rest on the figure and face the styles were made on. The difference to the style itself is taken off every result."""
    name, wish, (g, far, tied), spec = _kept['guides']; key = ('still', name, wish, loose, heavy)
    if key not in _kept:
        for k in [k for k in _kept if isinstance(k, tuple) and k[0] == 'still'][:-4]:
            del _kept[k]
        with np.load(D.DATA/'start.npz') as z:
            p, n = z['p'].astype(float), z['n'].astype(float)
        M = D.roots()['bone'][:3]; h = Hair(g, far, tied, spec['spring'], M, loose=loose, heavy=heavy); h.floor = -9.; h.begin(M, p, n)
        for k in range(26+CALM):                                     # exactly what Work does for a pose at rest
            h.step(M, p, n); h.v *= calmer(k-26-CALM)
        _kept[key] = h.moved(M)
    return _kept[key]


class Work:
    """Work out the hair bit by bit, so that the window stays alive. poses: as in clothes.blend.Work, also ('mix', bones and shapes before, bones and shapes after, soft tissue, share). closed: a loop."""
    def __init__(s, scene, R, S, poses, warm, closed, worn=(), sets=(), films=(), loose=1., heavy=1.):
        """R: rig, S: fitted soft tissue, worn: names of what she wears, sets: the same as clothes.blend.ground gives it, films: its stored movement."""
        from clothes import blend as C
        from clothes.skin import Skin, thin
        from rig import blend as RB
        from soft import blend as X
        s.poses, s.warm, s.closed, s.sets, s.films = poses, warm, closed, list(sets), films; s.rest = not closed and not warm; s.i = -warm; s.out = []; s.done = 0.; s.poses = s.poses if not s.rest or len(s.poses) < 20 else [*s.poses, *[s.poses[-1]]*CALM]; s.total = warm+len(s.poses); s.lead = min(len(poses)//2, warm-1, 20) if closed else 0; s.way = {}; M = C.matrices(R); i = s.head = R.row['Head']; name, wish, (g, far, tied), spec = _kept['guides']; r = D.roots()
        a = rig(); lift = C.outfit_heel(); B = np.array(a.pose.bones['Head'].matrix); B[2, 3] -= lift; s.bone = np.linalg.inv(np.r_[M[i], [[0, 0, 0, 1]]])@B; T, L, m = X.lab(scene); v = np.asarray(m.deform(L.slider_values(scene), T.values(scene))[0], float); b, f = body(), face(); e = f.evaluated_get(bpy.context.evaluated_depsgraph_get()); n = len(f.data.vertices); W = np.array(e.matrix_world); h = get(e.data.vertices, 'co', 3)[:n].astype(float)@W[:3, :3].T+W[:3, 3]-(0, 0, lift); q = (h-B[:3, 3])@B[:3, :3]; h = (h-M[i][:, 3])@M[i][:, :3]
        move = np.einsum('nk,nka->na', r['share'], q[r['corner'].astype(int)])-r['root']; key = ('near', name)
        if key not in _kept:
            _kept[key] = Surface.between(g[:, 0], r['root']).argmin(1)
        rest_ = g+move[_kept[key]][:, None]; low = (np.r_[M[i], [[0, 0, 0, 1]]]@s.bone)[2, 3]+rest_[..., 1].min()-.06; tri, ft = C._tris(b), C._tris(f); nb = len(v); a = thin(v, .016); a = a[v[a][:, 2] > low]; c = thin(h, .014, nb); used = np.zeros(n, bool); used[ft.ravel()] = True; c = c[(h[c-nb][:, 2] > v[:, 2].max()) & used[c-nb]]; s.skin = Skin(R, RB.flesh(), v, h, tri, ft, np.unique(np.r_[a, c]), soft=S); s.hair = Hair(rest_, far, tied, spec['spring'], r['bone'], loose=loose, heavy=heavy); s.hair.floor = -lift; s.hair.still = still(loose, heavy); s.on = [surface(w, low) for w in worn]; s.keep = None

    def frame(s, i):
        """Head bone, everything hair can touch, wind."""
        k = i % len(s.poses) if s.closed else max(i, 0); q = s.poses[k]
        if isinstance(q[0], str):
            _, M0, w0, M1, w1, d, u = q; u = u*u*(3-2*u); wind = (0., 0., 0.); M = between(M0[s.head], M1[s.head], u)

            def skin(f):
                p, n = f(M1, w1, d)
                if u < 1:
                    a, b = f(M0, w0, d); p, n = a+(p-a)*u, unit(b+(n-b)*u)
                return p, n
        else:
            M_, w, d, wind = q; M = M_[s.head]; u = 1.
            def skin(f): return f(M_, w, d)
        p, n = skin(s.skin); more = [cloth(sol, skin(f)[0], F[k % len(F)]*u, on) for (_, f, sol), F, on in zip(s.sets, s.films, s.on)]; p, n = np.concatenate([p, *[x for x, _ in more]]), np.concatenate([n, *[x for _, x in more]])
        if s.keep is None:
            s.keep = top_layer(p, n) if more else np.arange(len(p))
        return M@s.bone, p[s.keep], n[s.keep], np.asarray(wind, float)

    def step(s):
        i = s.i; n = len(s.poses); M, p, nn, s.hair.wind = s.frame(i); j = i-n
        if i == -s.warm:
            s.hair.begin(M, p, nn)
        x = s.hair.step(M, p, nn, lead=(s.way[j-1], s.way[j], (j+s.lead)/(s.lead+1), (j+s.lead+1)/(s.lead+1)) if s.lead and j >= -s.lead else None)
        if s.lead and -s.lead-1 <= i < 0:
            s.way[i] = x.copy()
        if i >= 0:
            s.out.append(np.concatenate([s.hair.moved(M), *s.hair.ground(M)]).astype(np.float32))
        if i < -s.warm/2:
            s.hair.v *= .9
        if not s.closed and s.rest:
            s.hair.v *= calmer(i-n)
        s.i += 1; s.done = (s.i+s.warm)/s.total

    def go(s, seconds=.1):
        import time
        end = time.perf_counter()+seconds
        while time.perf_counter() < end and s.done < 1.:
            s.step()
        return s.done

    def result(s): return s.out
