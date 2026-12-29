"""Outfits inside Blender. Works on HS_Character.blend.

An outfit is two objects. `HC <outfit> points` holds the carrier points: geometry nodes read the finished skin and put every carrier on its place, the points themselves only store how far cloth simulation has moved
them (metres), at rest directly, for a movement as absolute shape keys, one for every picture. `HC <outfit>` is the visible mesh: it goes along with the carriers and is kept outside the skin. So the clothes follow every
slider, pose, movement and touch at once, and files play and render without any script."""
import bpy
import numpy as np
from pathlib import Path

from soft.blend import BACK, Net, _attribute, get, hide

from .fit import DATA, Outfit

BODY_MOD, GROUP, HEEL = 'Under the clothes', 'CLOTHES', 'HS_Heel'
_kept = {}
TITLES = {'knit': 'Knit dress', 'casual': 'T-shirt and jeans', 'coat': 'Trench coat', 'qipao_armor': 'Armoured dress', 'qipao_flower': 'Embroidered dress', 'rogue': 'Hooded rogue', 'pilot': 'Pilot armour', 'gown': 'Evening gown', 'bow': 'Bow blouse and skirt'}


def outfit(name):
    if name not in _kept:
        _kept[name] = Outfit(name)
    return _kept[name]


def body(): return next((o for o in bpy.data.objects if o.type == 'MESH' and 'Press' in o.modifiers and o.name != 'HS_Face'), None)
def face(): return bpy.data.objects.get('HS_Face')
def mesh_of(name): return bpy.data.objects.get('HC '+name)
def points_of(name): return bpy.data.objects.get(f'HC {name} points')
def worn(): return [n for n in TITLES if mesh_of(n) is not None]


# ---- geometry nodes ------------------------------------------------------------------------------------------------------------------------------
class Tree(Net):
    def __init__(s, name):
        old = bpy.data.node_groups.get(name)
        if old:
            bpy.data.node_groups.remove(old)
        t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); t.is_modifier = True; super().__init__(t); s.inn, s.end = s.new('NodeGroupInput').outputs[0], s.new('NodeGroupOutput').inputs[0]

    def object(s, o, space='RELATIVE'):
        n = s.new('GeometryNodeObjectInfo', transform_space=space); n.inputs['Object'].default_value = o; return s.out(n, 'GEOMETRY')

    def parts(s, v):
        n = s.new('ShaderNodeSeparateXYZ'); s.put(n.inputs[0], v); return n.outputs

    def whole(s, v):
        n = s.new('FunctionNodeFloatToInt', rounding_mode='ROUND'); s.put(n.inputs[0], v); return n.outputs[0]

    def store(s, geometry, name, value, kind='FLOAT_VECTOR'):
        n = s.new('GeometryNodeStoreNamedAttribute', data_type=kind, domain='POINT'); s.put(n.inputs['Geometry'], geometry); n.inputs['Name'].default_value = name; s.put(next(i for i in n.inputs if i.name == 'Value' and i.enabled), value); return n.outputs[0]

    def clamp(s, x, a, b): return s.math('MINIMUM', s.math('MAXIMUM', x, a), b)

    def carried(s, sample):
        """The place of a point out of nine others. sample: function index -> place."""
        c = t1 = t2 = None
        for k in range(3):
            i, w, a, b = (s.parts(s.attr(f'HC_{n}{k}', 'FLOAT_VECTOR')) for n in ('Index', 'Share', 'A', 'B'))
            for j in range(3):
                p = sample(s.whole(i[j])); q, u, v = (s.vec('SCALE', p, x[j]) for x in (w, a, b)); c, t1, t2 = (q, u, v) if c is None else (s.vec('ADD', c, q), s.vec('ADD', t1, u), s.vec('ADD', t2, v))
        n = s.vec('CROSS_PRODUCT', t1, t2); l = s.vec('LENGTH', n); n = s.vec('NORMALIZE', n); x = s.vec('NORMALIZE', t1); y = s.vec('CROSS_PRODUCT', n, x); o = s.parts(s.attr('HC_Off', 'FLOAT_VECTOR')); size = s.clamp(s.math('DIVIDE', s.math('SQRT', l), s.attr('HC_Size', 'FLOAT')), .6, 1.8); k = s.math('ADD', 1., s.math('MULTIPLY', s.attr('HC_Grow', 'FLOAT'), s.math('SUBTRACT', size, 1.)))
        off = s.vec('ADD', s.vec('ADD', s.vec('SCALE', x, o[0]), s.vec('SCALE', y, o[1])), s.vec('SCALE', n, o[2])); return s.vec('ADD', c, s.vec('SCALE', off, k))


def _links(me, f):
    for k in range(3):
        for n, v in (('Index', f.index), ('Share', f.share), ('A', f.a), ('B', f.b)):
            _attribute(me, f'HC_{n}{k}', 'FLOAT_VECTOR', 'vector', v[:, 3*k:3*k+3].astype(np.float32))
    _attribute(me, 'HC_Off', 'FLOAT_VECTOR', 'vector', f.off.astype(np.float32)); _attribute(me, 'HC_Size', 'FLOAT', 'value', f.size.astype(np.float32)); _attribute(me, 'HC_Grow', 'FLOAT', 'value', f.grow.astype(np.float32))


def _mix(g, flag, a, b):
    """a where flag is 0, b where it is 1."""
    return g.vec('ADD', a, g.vec('SCALE', g.vec('SUBTRACT', b, a), flag))


def prepare(b):
    """The body remembers its skin for the clothes, gives way below tight bands, and covered skin steps back. Once per file. Files from before the stockings get the dent added."""
    old = b.modifiers.get(BODY_MOD)
    if old is not None and 'HC_Squeeze' in b.data.attributes:
        return
    for n, kind, v in (('HC_T', 'FLOAT', 0.), ('HC_ToA', 'INT', 0), ('HC_ToB', 'INT', 0), ('HC_Squeeze', 'FLOAT', 0.)):
        if n not in b.data.attributes:
            _attribute(b.data, n, kind, 'value', np.full(len(b.data.vertices), v, np.int32 if kind == 'INT' else np.float32))
    g = Tree('HC skin below clothes'); pos = g.new('GeometryNodeInputPosition').outputs[0]; dent = g.attr('HC_Squeeze', 'FLOAT'); s = g.move(g.inn, offset=g.vec('SCALE', g.new('GeometryNodeInputNormal').outputs[0], dent), where=g.math('GREATER_THAN', g.math('ABSOLUTE', dent), 1e-6)); q = g.store(g.store(s, 'HC_Skin', pos), 'HC_Normal', g.new('GeometryNodeInputNormal').outputs[0]); skin = g.attr('HC_Skin', 'FLOAT_VECTOR'); to = g.vec('SCALE', g.vec('ADD', g.at(q, skin, g.attr('HC_ToA', 'INT')), g.at(q, skin, g.attr('HC_ToB', 'INT'))), .5); g.put(g.end, g.move(q, position=_mix(g, g.attr('HC_T', 'FLOAT'), pos, to), where=g.math('GREATER_THAN', g.attr('HC_T', 'FLOAT'), 1e-4)))
    if old is not None:
        old.node_group = g.t; return
    m = b.modifiers.new(BODY_MOD, 'NODES'); m.node_group = g.t; b.modifiers.move(len(b.modifiers)-1, b.modifiers.find(BACK) if BACK in b.modifiers else b.modifiers.find('Press')+1)


def material(name):
    m = bpy.data.materials.get('HC '+name)
    if m:
        return m
    m = bpy.data.materials.new('HC '+name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; P = N['Principled BSDF']; im = {}
    for i, (k, space) in enumerate((('color', 'sRGB'), ('normal', 'Non-Color'), ('orm', 'Non-Color'))):
        p = bpy.data.images.load(str(DATA/f'textures/{name}_{k}.jpg'), check_existing=True); p.name = f'HC {name} {k}'; p.colorspace_settings.name = space; q = N.new('ShaderNodeTexImage'); q.image = p; q.location = (-900, 300-300*i); im[k] = q
    t = N.new('ShaderNodeMix'); t.data_type = 'RGBA'; t.blend_type = 'MULTIPLY'; t.inputs[0].default_value = 1.; t.name = 'Tint'; t.location = (-450, 300); t.inputs[7].default_value = (1, 1, 1, 1); L.new(im['color'].outputs[0], t.inputs[6]); L.new(t.outputs[2], P.inputs['Base Color'])
    s = N.new('ShaderNodeSeparateColor'); s.location = (-450, -300); L.new(im['orm'].outputs[0], s.inputs[0]); L.new(s.outputs[1], P.inputs['Roughness']); L.new(s.outputs[2], P.inputs['Metallic']); n = N.new('ShaderNodeNormalMap'); n.location = (-450, 0); L.new(im['normal'].outputs[0], n.inputs['Color']); L.new(n.outputs[0], P.inputs['Normal']); m.diffuse_color = (.35, .35, .37, 1); return m


def build(scene, name):
    """Both objects of an outfit. Nothing is worn yet: wear() puts it on."""
    q = outfit(name); b, f = body(), face(); prepare(b); NB = q.spec['body']; c = bpy.data.collections.get(GROUP) or bpy.data.collections.new(GROUP)
    if c.name not in scene.collection.children:
        scene.collection.children.link(c)
    # carriers
    me = bpy.data.meshes.new(f'HC {name} points'); me.from_pydata(np.zeros((q.n, 3)).tolist(), [], []); o = bpy.data.objects.new(f'HC {name} points', me); c.objects.link(o); s = q.on_skin; _links(me, s); head = s.index >= NB; _attribute(me, 'HC_Head', 'FLOAT', 'value', head[:, 0].astype(np.float32))
    if head.any():
        for k in range(3):
            _attribute(me, f'HC_Index{k}', 'FLOAT_VECTOR', 'vector', np.where(head, s.index-NB, s.index)[:, 3*k:3*k+3].astype(np.float32))
    g = Tree(f'HC {name}: carriers'); skin = g.object(b); place = g.attr('HC_Skin', 'FLOAT_VECTOR'); moved = g.new('GeometryNodeInputPosition').outputs[0]
    if head.any():
        fg = g.object(f); flag = g.attr('HC_Head', 'FLOAT'); p = g.carried(lambda i: _mix(g, flag, g.at(skin, place, i), g.at(fg, moved, i)))
    else:
        p = g.carried(lambda i: g.at(skin, place, i))
    g.put(g.end, g.move(g.inn, position=g.vec('ADD', p, moved))); o.modifiers.new('On the skin', 'NODES').node_group = g.t; o.hide_render = True; o.hide_select = True; o['for'] = ''
    # mesh
    me = bpy.data.meshes.new('HC '+name); me.from_pydata(q.on_nodes(q.z['at'].astype(float)).tolist(), [], q.tri.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.uv_layers.new(name='UVMap').data.foreach_set('uv', q.uv.astype(np.float32).ravel()); x = bpy.data.objects.new('HC '+name, me); c.objects.link(x); _links(me, q.on_nodes); pair = q.pair.astype(int); on = pair >= 0; h = pair >= NB
    for n, kind, v in (('HC_Pair', 'INT', np.where(h, pair-NB, np.maximum(pair, 0))), ('HC_PairHead', 'FLOAT', h), ('HC_Gap', 'FLOAT', np.where(on, q.gap, -9.)), ('HC_Piece', 'INT', q.piece), ('HC_Away', 'FLOAT', np.zeros(q.m)), ('HC_Hold', 'FLOAT', np.einsum('nk,nk->n', q.on_nodes.share, q.hold[q.on_nodes.index]))):
        _attribute(me, n, kind, 'value', np.asarray(v).astype(np.int32 if kind == 'INT' else np.float32))
    k = me.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); t = q.z['tone']/255.; t = np.where(t < .04045, t/12.92, ((t+.055)/1.055)**2.4); k.data.foreach_set('color', np.c_[t, np.ones(q.m)].astype(np.float32).ravel()); me.color_attributes.active_color = k          # colours of the cloth in the plain grey view
    g = Tree(f'HC {name}: mesh'); pts = g.object(o); pos = g.new('GeometryNodeInputPosition').outputs[0]; e = g.move(g.inn, position=g.carried(lambda i: g.at(pts, pos, i))); skin = g.object(b); i = g.attr('HC_Pair', 'INT'); sp, sn = g.at(skin, g.attr('HC_Skin', 'FLOAT_VECTOR'), i), g.at(skin, g.attr('HC_Normal', 'FLOAT_VECTOR'), i)
    if h.any():
        fg = g.object(f); flag = g.attr('HC_PairHead', 'FLOAT'); sp, sn = _mix(g, flag, sp, g.at(fg, pos, i)), _mix(g, flag, sn, g.at(fg, g.new('GeometryNodeInputNormal').outputs[0], i))
    d = g.clamp(g.math('SUBTRACT', g.attr('HC_Gap', 'FLOAT'), g.vec('DOT_PRODUCT', g.vec('SUBTRACT', pos, sp), sn)), 0., .03); e = g.move(e, offset=g.vec('SCALE', sn, d)); k = g.new('GeometryNodeDeleteGeometry', domain='FACE'); g.put(k.inputs['Geometry'], e); g.put(k.inputs['Selection'], g.math('GREATER_THAN', g.attr('HC_Away', 'FLOAT'), .5)); g.put(g.end, k.outputs[0]); x.modifiers.new('Follows the body', 'NODES').node_group = g.t; m = x.modifiers.new('Edge', 'SOLIDIFY'); m.thickness = .0022; m.offset = -1.; m.use_rim_only = True; me.materials.append(material(name)); x['hc'] = name; x['away'] = []; o.hide_set(True); return x


def _remove(name):
    for o in (mesh_of(name), points_of(name)):
        if o is not None:
            me = o.data; gs = [m.node_group for m in o.modifiers if m.type == 'NODES']; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
            for g in gs:
                if g and not g.users:
                    bpy.data.node_groups.remove(g)


def wear(scene, names):
    """Put on these outfits (usually one, or one with the trench coat over it), take off everything else."""
    from soft import blend as S
    names = list(names)
    for n in worn():
        if n not in names:
            _remove(n)
    for n in names:
        if mesh_of(n) is None:
            build(scene, n)
    if S.WEAR in bpy.data.objects:
        S.dressed(all(outfit(n).spec['below'] for n in names))
    refresh(); return [mesh_of(n) for n in names]


def pieces(name):
    x = mesh_of(name); away = set(x['away']) if x is not None else set(); return [(k, p['title'], k not in away) for k, p in enumerate(outfit(name).spec['pieces'])]


def piece(name, k, on):
    """One piece on or off."""
    x = mesh_of(name); a = set(int(i) for i in x['away']); (a.discard if on else a.add)(int(k)); x['away'] = sorted(a); refresh()


def hidden(q, on):
    """Points of a piece that lie well below another piece that is worn: a blouse in a cardigan, a suit under armour."""
    if 'behind' not in q.z:
        return np.zeros(q.m, bool)
    return (q.z['behind'] & sum(1 << k for k in range(len(q.spec['pieces'])) if on(k))) > 0


def refresh():
    """Everything that depends on which pieces are worn: covered skin, nails, hair, height of the heels."""
    from . import shoes
    b = body(); n = len(b.data.vertices); own = shoes.worn(); T, A, B = np.zeros(n, np.float32), np.zeros(n, np.int32), np.zeros(n, np.int32); feet, hands, hood, heel = False, set(), False, 0.
    for w in worn():
        q, x = outfit(w), mesh_of(w); away = [int(i) for i in x['away']]+[k for k, p in enumerate(q.spec['pieces']) if own and p['name'][:-2] in ('shoe', 'boot')]; on = lambda k: k not in away; below = (q.z['limb'][q.on_nodes.index] > 0)*q.on_nodes.share if w != 'coat' and 'coat' in worn() else np.zeros((q.m, 1)); _attribute(x.data, 'HC_Away', 'FLOAT', 'value', (np.isin(q.piece, away) | (below.sum(1) > .5) | hidden(q, on)).astype(np.float32));          # short sleeves are left out below the coat
        x.data.update(); t = np.where(np.isin(q.under_by, away) | (q.under_by < 0), 0, q.under)[:n]; m = t > T; T[m] = t[m]; A[m], B[m] = q.under_to[:n][m, 0], q.under_to[:n][m, 1]
        for k, p in enumerate(q.spec['pieces']):
            s = p['name']
            if on(k):
                feet |= s[:-2] in ('shoe', 'boot'); hood |= s == 'hood'
                if s[:-2] in ('shoe', 'boot'):
                    heel = max(heel, q.spec['heel'])
                if s[:-2] in ('glove', 'arm'):
                    hands.add(s[-1])
    if own:                                                          # own shoes take the place of the shoes of an outfit
        t, a, c = shoes.under(n); m = t > T; T[m], A[m], B[m] = t[m], a[m], c[m]; feet |= shoes.spec(own)['covers'] != 'open'
        from rig import blend as RB
        heel = shoes.lift(RB.rig())
    prepare(b)
    for k, v in (('HC_T', T), ('HC_ToA', A), ('HC_ToB', B)):
        b.data.attributes[k].data.foreach_set('value', v)
    b.data.update()
    for o in bpy.data.objects:
        if o.name.startswith('NailPlate_'):
            hide(o, feet)
        elif o.name.startswith('HandNailPlate_'):
            hide(o, o.name[14] in hands)
    c = bpy.data.collections.get('HAIR')
    if c:
        if hood and not c.get('hc'):
            c['hc'] = True; c.hide_viewport = c.hide_render = True
        elif not hood and c.get('hc'):
            del c['hc']; c.hide_viewport = c.hide_render = False
    lift(heel); return heel


def lift(h):
    """She stands higher in shoes: the hips, and with them everything, go up by the sole. Handles of hands and feet go along."""
    a = bpy.data.objects.get('HS_Rig'); e = bpy.data.objects.get(HEEL)
    if e is None:
        e = bpy.data.objects.new(HEEL, None); bpy.data.collections[GROUP].objects.link(e) if GROUP in bpy.data.collections else bpy.context.scene.collection.objects.link(e); e.empty_display_size = .02; e.hide_render = True; e.hide_set(True)
    e.location = (0, 0, h); p = a.pose.bones['Hips']; c = p.constraints.get(HEEL)
    if c is None and h:
        c = p.constraints.new('COPY_LOCATION'); c.name = HEEL; c.target = e; c.use_offset = True
    if c is not None:
        c.influence = 1. if h else 0.
    o = bpy.data.objects.get('HS_POSE')
    if o:
        o.location.z = h


def matrices(R):
    """The bones now, as if she stood without shoes."""
    from soft import blend as X
    M = X.matrices(bpy.data.objects['HS_Rig'], R).copy(); M[:, 2, 3] -= outfit_heel(); return M


# ---- from the file to the solver -----------------------------------------------------------------------------------------------------------------
def ground(scene, choice, R, S, M):
    """(outfit, skin, solver) of everything worn, for this figure. S: fitted soft tissue solver, M: bones now. choice: (soft, stiff, heavy)."""
    from rig import blend as RB
    from soft import blend as X
    from . import shoes
    from .cloth import Solver
    from .skin import Skin, thin
    fig = X.figure(scene); key = (fig, tuple(np.round(R.now[0], 4).ravel().tolist()), tuple(worn()), choice, getattr(R, 'shoe_text', ''))
    if _kept.get('solver key') == key:
        return _kept['solver']
    T, L, m = X.lab(scene); v = np.asarray(m.deform(L.slider_values(scene), T.values(scene))[0], float); b, f = body(), face(); tri = np.array([p for p in _tris(b)]); ft = _tris(f); e = f.evaluated_get(bpy.context.evaluated_depsgraph_get()); n = len(f.data.vertices); W = np.array(e.matrix_world); h = get(e.data.vertices, 'co', 3)[:n].astype(float)@W[:3, :3].T+W[:3, 3]-(0, 0, outfit_heel()); H = M[R.row['Head']]; h = (h-H[:, 3])@H[:, :3]          # the head in the T-pose, carried by its bone
    nb = len(v); a, c = thin(v, .017), thin(h, .020, nb); c = c[h[c-nb][:, 2] > v[:, 2].max()]; out = []
    from rig import motion
    from rig.core import key_weights
    for w in worn():
        q = outfit(w); need = np.unique(np.r_[q.on_skin.index.ravel(), a, c, shoes.base(shoes.worn())[1].ravel() if shoes.worn() else []]).astype(int); s = Skin(R, RB.flesh(), v, h, tri, ft, need, soft=S); s_ = Solver(q, np.flatnonzero(np.isin(need, np.r_[a, c])), need, s.limb, soft=choice[0], stiff=choice[1], heavy=choice[2]); s_.floor = -outfit_heel(); s_.shoes = shoes.Layer(shoes.worn(), need, low=q.spec.get('long', False)) if shoes.worn() else None; ang, root = motion.solve(R, R.now, fitting(q.spec['arm'])); s_.fit(s(R.pose(R.now, ang, root), key_weights(R, R.now, R.local))[0]); out.append((q, s, s_))
    R.now = R.now; _kept.update({'solver key': key, 'solver': out}); return out


def outfit_heel(): o = bpy.data.objects.get(HEEL); return float(o.location.z) if o else 0.


def _tris(o):
    k = ('tri', o.data.name, len(o.data.polygons))
    if k not in _kept:
        me = o.data; me.calc_loop_triangles(); _kept[k] = get(me.loop_triangles, 'vertices', 3, np.int32).astype(int)
    return _kept[k]


def fitting(a):
    """The pose in which an outfit was fitted: standing, arms at this angle."""
    from rig import motion as P
    d = {k: v for k, v in P.POSES['Standing']['angles'].items() if 'Arm' not in k}; d['L.UpperArm'] = [(0, 90-a-6, 0)]; d['R.UpperArm'] = [(0, -(90-a-6), 0)]; d['L.LowerArm'] = (0, 0, -4); d['R.LowerArm'] = (0, 0, 4); return {'angles': d, 'hips': (0, 0, 0)}


def swing(frame=None):
    """Movement of the soft tissue as it is stored in the file, at rest or at a picture of a loop."""
    o = bpy.data.objects['HS_Soft']; k = o.data.shape_keys
    if k is None:
        return get(o.data.vertices, 'co', 3).astype(float)
    b = k.key_blocks; n = max(1, len(b)-1); return get(b[int((frame or 0) % n)].data, 'co', 3).astype(float)


# ---- from the solver to the file -----------------------------------------------------------------------------------------------------------------
def rest(name, d, mark=''):
    o = points_of(name)
    if o.data.shape_keys:
        o.shape_key_clear()
    o.data.vertices.foreach_set('co', np.asarray(d, np.float32).ravel()); o.data.update(); o['for'] = mark


def film(name, D, first, loop, mark=''):
    """D has the movement of all carriers for every picture, from the picture `first`. loop: after the last one it starts again."""
    o = points_of(name); n = len(D)
    if o.data.shape_keys:
        o.shape_key_clear()
    for i, d in enumerate([*D, D[0]] if loop else D):
        k = o.shape_key_add(name=f'{i:04d}', from_mix=False); k.data.foreach_set('co', np.asarray(d, np.float32).ravel()); k.interpolation = 'KEY_LINEAR'
    q = o.data.shape_keys; q.use_relative = False; w = q.driver_add('eval_time').driver; w.type = 'SCRIPTED'; w.expression = f'(frame-{first})%{n}*10' if loop else f'min(max(frame-{first},0),{n-1})*10'; o.data.update(); o['for'] = mark


def breeze(strength, t):
    """Wind from the front that comes and goes, t: 0..1 once round. Metres a second."""
    a = 2*np.pi*t; return np.array([.35*np.sin(a+.6)+.2*np.sin(3*a), 1.+.35*np.sin(2*a)+.2*np.sin(5*a+1.), .08*np.sin(4*a)])*3.*strength


class Work:
    """Work out the clothes bit by bit, so that the window stays alive. poses: list of (bones, corrective shapes, soft tissue movement, wind) for every picture. closed: towards the end the cloth is led onto the way it took before the first picture, so the end goes over into the beginning and every picture is a real one."""
    def __init__(s, sets, poses, warm, closed, stay=False):
        s.sets, s.poses, s.warm, s.closed, s.stay = sets, poses, warm, closed, stay; s.i = -warm; s.D = [[] for _ in sets]; s.done = 0.; s.total = warm+len(poses); s.lead = min(len(poses)//2, warm-1, 20) if closed else 0; s.way = [{} for _ in sets]

    def step(s):
        from . import shoes
        i = s.i; n = len(s.poses); M, w, d, wind = s.poses[i % n if s.closed else max(i, 0)]; below = []
        for k, (q, skin, sol) in enumerate(s.sets):
            p, nn = skin(M, w, d); sol.wind = np.asarray(wind, float)
            if i == -s.warm and not s.stay:
                sol.begin(p, nn)
            old = sol.x.copy() if sol.x is not None else None; j = i-n; w_ = s.way[k]; x = sol.step(p, nn, extra=below+shoes.layer(sol, p), lead=(w_[j-1], w_[j], (j+s.lead)/(s.lead+1), (j+s.lead+1)/(s.lead+1)) if s.lead and j >= -s.lead else None)
            if s.lead and -s.lead-1 <= i < 0:
                w_[i] = x.copy()
            if i >= 0:
                s.D[k].append((x-sol.T).astype(np.float32))
            if len(s.sets) > 1 and k == 0:                           # what is worn below pushes the coat outwards
                j = np.flatnonzero(q.z['high'] > .004); below = [((old if old is not None else x)[j], x[j], sol.outwards()[j])]
            sol.v *= .9 if i < -s.warm/2 else 1.
        s.i += 1; s.done = (s.i+s.warm)/s.total

    def go(s, seconds=.1):
        import time
        end = time.perf_counter()+seconds
        while time.perf_counter() < end and s.done < 1.:
            s.step()
        return s.done

    def result(s): return s.D

