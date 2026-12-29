"""Stockings and tights. Works on HS_Character.blend, without simulation: they are as tight as skin.

data/stockings.npz has the skin of the legs up to the waist as one mesh, with one smooth cap around the toes (build/build_stockings.py). cut() trims it at the wished height, geometry nodes put every point on the finished skin of the
picture, less than a millimetre above it. So stockings follow sliders, poses, movement, soft tissue and touch, go into shoes with the feet, and lie below every outfit. The upper band presses into the soft flesh: the body gets
a dent where the band is and a small bulge above it (attribute HC_Squeeze).
How dark the knit looks: tau = yarn on the way of the eye. It grows with the thickness (denier) and with a flat view, and gets less where the knit is stretched. opacity = 1 - exp(-tau / cos)."""
import bpy
import numpy as np

from soft.blend import _attribute, get

from .fit import DATA, Follow

NAME, LACE = 'HC stockings', 'HC stockings lace'
CUT = {'KNEE': (.452, .028), 'OVER': (.600, .034), 'THIGH': (.706, .055), 'TIGHTS': (1.000, .030)}          # height of the upper edge and of the band, metres, on the model figure in the T-pose
PATTERN, TOPS = ('PLAIN', 'SEAM', 'RIBS', 'NET', 'DOTS'), ('BAND', 'LACE', 'NONE')
LOOKS = (                                                            # name, values. Everything not named is as in BASE
    ('Sheer black', dict(kind='THIGH', top='LACE', denier=15., colour=(.006, .006, .008))),
    ('Back seam', dict(kind='THIGH', top='BAND', denier=15., pattern='SEAM', reinforced=True, colour=(.006, .006, .008))),
    ('Nude tights', dict(kind='TIGHTS', denier=10., shine=.55, colour=(.42, .235, .135))),
    ('Opaque tights', dict(kind='TIGHTS', denier=90., shine=.2, colour=(.010, .010, .013))),
    ('Fishnet', dict(kind='TIGHTS', pattern='NET', size=1., denier=40., colour=(.006, .006, .007))),
    ('Dots', dict(kind='TIGHTS', pattern='DOTS', denier=12., colour=(.007, .007, .009))),
    ('Ribbed over-knee', dict(kind='OVER', pattern='RIBS', denier=95., shine=.1, tight=.6, colour=(.105, .105, .115))),
    ('White knee socks', dict(kind='KNEE', denier=110., shine=.1, tight=.5, colour=(.72, .72, .70))))
BASE = dict(kind='THIGH', height=0., top='BAND', pattern='PLAIN', denier=20., size=1., shine=.4, tight=.5, reinforced=False, colour=(.006, .006, .008))
_kept = {}


def data():
    if 'z' not in _kept:
        with np.load(DATA/'stockings.npz', allow_pickle=False) as f:
            z = {k: f[k] for k in f.files}
        s = np.r_[0, np.cumsum(z['size'].astype(int))]; z['start'] = s[:-1]; z['caps'] = Follow.load(z, 'cap'); z['x'] = z['x'].astype(float); z['lean'] = lean(z['x'], z['flat'].astype(int), z['size'].astype(int), z['u'].astype(float), z['v'].astype(float)); _kept['z'] = z
    return _kept['z']


def lean(x, flat, size, u, v):
    """How fast the two directions of the net run across the skin, per metre, at every point. Threads get the same thickness everywhere with it, also where the knit is stretched round the heel."""
    s = np.r_[0, np.cumsum(size)[:-1]]; nx = np.arange(len(flat))+1; nx[s+size-1] = s; a, b = flat, flat[nx]; a, b = np.r_[a, b], np.r_[b, a]; d = x[b]-x[a]; w = 1/np.maximum((d*d).sum(1), 1e-10); du = (u[b]-u[a]+.5) % 1-.5; dv = (v[b]-v[a])/.42; n = len(x)
    M = np.stack([np.bincount(a, w*d[:, i]*d[:, j], n) for i in range(3) for j in range(3)], 1).reshape(n, 3, 3)+1e-2*np.eye(3); q = np.stack([[np.bincount(a, w*d[:, i]*k, n) for i in range(3)] for k in (du+dv, du-dv)], 0).transpose(2, 1, 0); return np.linalg.norm(np.linalg.solve(M, q), axis=1)


def cut(top):
    """The mesh below the height `top`. Points: two skin points and a share, or a point of the toe cap. Returns a dict of arrays."""
    z = data(); n, m = len(z['i']), len(z['x']); f = top-z['x'][:, 2]; f[n:] = 1.; f[np.abs(f) < 1e-7] = 1e-7; i, t = z['i'].astype(int), z['t'].astype(float); u, v, g, x = z['u'].astype(float), z['v'].astype(float), z['girth'].astype(float), z['x']
    new, A, B, T, F = {}, [], [], [], []; keep = f > 0; full, some = np.logical_and.reduceat(keep[z['flat']], z['start']), np.logical_or.reduceat(keep[z['flat']], z['start']); size = z['size'].astype(int)

    def cross(a, b):
        k = (min(a, b), max(a, b))
        if k not in new:
            new[k] = m+len(A); A.append(k[0]); B.append(k[1]); T.append(f[k[0]]/(f[k[0]]-f[k[1]]))
        return new[k]
    for i_ in np.flatnonzero(some & ~full):                          # only the faces on the edge one by one
        p = z['flat'][z['start'][i_]:z['start'][i_]+size[i_]].tolist(); q = []
        for k in range(len(p)):
            a, b = p[k], p[(k+1) % len(p)]
            if keep[a]:
                q.append(a)
            if keep[a] != keep[b]:
                q.append(cross(a, b))
        if len(q) > 2:
            F.append(q)
    flat = np.r_[z['flat'][np.repeat(full, size)], np.array([q for p in F for q in p], int)].astype(int); size = np.r_[size[full], np.array([len(p) for p in F], int)]
    A, B, T = np.array(A, int), np.array(B, int), np.array(T); mix = lambda q: np.r_[q, q[A]*(1-T)+q[B]*T]; turn = lambda q: np.r_[q, (q[A]+T*((q[B]-q[A]+.5) % 1-.5)) % 1]
    ia, ib, it = np.r_[i[:, 0], np.zeros(m-n, int), i[A, 0]], np.r_[i[:, 1], np.zeros(m-n, int), i[B, 0]], np.r_[t, np.zeros(m-n), T]; X = np.r_[x, x[A]*(1-T[:, None])+x[B]*T[:, None]]; cap = np.zeros(len(X), bool); cap[n:m] = True
    use = np.zeros(len(X), bool); use[flat] = True; at = np.cumsum(use)-1; flat = at[flat]; row = np.full(len(X), -1); row[n:m] = np.arange(m-n)
    return dict(a=ia[use], b=ib[use], t=it[use], x=X[use], cap=cap[use], row=row[use], u=turn(u)[use], v=mix(v)[use], girth=mix(g)[use], lean=np.stack([mix(z['lean'][:, k]) for k in (0, 1)], 1)[use], flat=flat, size=size)


def areas(x, flat, size):
    """Area of every face."""
    s = np.r_[0, np.cumsum(size)[:-1]]; nx = np.arange(len(flat))+1; nx[s+size-1] = s; o = np.repeat(x[flat[s]], size, 0); return .5*np.linalg.norm(np.add.reduceat(np.cross(x[flat]-o, x[flat[nx]]-o), s), axis=1)


def edge(q): c, b = CUT[q['kind']]; return c+(0. if q['kind'] == 'TIGHTS' else q['height']), (b*1.36 if q['top'] == 'LACE' and q['kind'] != 'TIGHTS' else b if q['top'] == 'BAND' or q['kind'] == 'TIGHTS' else .006)


# ---- the flesh gives way -------------------------------------------------------------------------------------------------------------------------
def dent(q, fat=0.):
    """How far the skin moves along its direction, metres. q: values, None = nothing worn. fat: slider of the body fat."""
    z = data(); d = np.zeros(len(z['rest_z']))
    if q is None or q['tight'] <= 0:
        return d
    top, band = edge(q); h = z['rest_z'].astype(float)-top; on = (np.abs(z['rest_x']) < .27) & (h > -.14) & (h < .07) & (z['rest_z'] < 1.12); deep = np.clip(q['tight']*(.0012+.17*z['layer']*(1+.7*np.clip(fat, -.5, 1.5))), 0, .0115)*(.45 if q['kind'] == 'TIGHTS' else 1.)
    s = lambda a, b, y: (lambda t: t*t*(3-2*t))(np.clip((y-a)/(b-a), 0, 1)); hold = max(band, .022); into = s(-hold-.016, -hold+.010, h)*(1-s(-.006, .009, h)); over = .42*np.exp(-((h-.019)/.012)**2)*s(.0, .012, h)+.12*np.exp(-((h+hold+.022)/.013)**2)
    d[on] = (deep*(over-into))[on]; return d


def follow(scene):
    """After a change of the figure: more fat gives way more. True if something was changed."""
    if on() is None:
        return False
    f = fat_now(scene)
    if f == _kept.get('fat'):
        return False
    squeeze(scene, values(scene) if hasattr(scene, 'hs_stockings') else None); return True


def fat_now(scene):
    try:
        from soft import blend as X
        T, L, m = X.lab(scene); return round(float(T.values(scene).get('body_fat', 0.)), 3)
    except Exception:
        return 0.


def squeeze(scene, q):
    from .blend import body, prepare
    b = body(); prepare(b); _kept['fat'] = fat = fat_now(scene)
    b.data.attributes['HC_Squeeze'].data.foreach_set('value', dent(q, fat).astype(np.float32)); b.data.update()


# ---- look ----------------------------------------------------------------------------------------------------------------------------------------
class Shade:
    def __init__(s, m):
        from soft.blend import Net
        s.n = Net(m.node_tree); s.m = m

    def value(s, name, v): n = s.n.new('ShaderNodeValue'); n.name = n.label = name; n.outputs[0].default_value = v; return n.outputs[0]
    def attr(s, name): n = s.n.new('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name=name); return n.outputs['Fac']

    def step(s, x, a, b):
        n = s.n.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.n.put(n.inputs['Value'], x); s.n.put(n.inputs['From Min'], a); s.n.put(n.inputs['From Max'], b); return n.outputs[0]

    def m1(s, op, a, b=0.): return s.n.math(op, a, b)
    def add(s, a, b): return s.n.math('ADD', a, b)
    def mul(s, a, b): return s.n.math('MULTIPLY', a, b)
    def sub(s, a, b): return s.n.math('SUBTRACT', a, b)
    def mix(s, f, a, b): return s.add(s.mul(a, s.sub(1., f)), s.mul(b, f))


def material():
    m = bpy.data.materials.get(NAME)
    if m:
        return m
    m = bpy.data.materials.new(NAME); m.use_nodes = True; g = Shade(m); N = g.n; P = m.node_tree.nodes['Principled BSDF']; P.location = (2600, 200); m.node_tree.nodes['Material Output'].location = (2900, 200)
    den, shine, count = g.value('Denier', 20.), g.value('Shine', .4), g.value('Count', 34.); on = {k: g.value(k, 0.) for k in ('Seam', 'Ribs', 'Net', 'Dots', 'Reinforced', 'Band', 'Lace', 'Tights')}; band = g.value('Band height', .055)
    uv = N.new('ShaderNodeUVMap', uv_map='UVMap'); q = N.new('ShaderNodeSeparateXYZ'); N.put(q.inputs[0], uv.outputs[0]); u, v = q.outputs[0], q.outputs[1]; girth, top, thin = g.attr('HC_Girth'), g.attr('HC_Top'), g.attr('HC_Thin'); face = N.new('ShaderNodeLayerWeight'); face.inputs[0].default_value = .5; cos = N.math('MAXIMUM', g.sub(1., face.outputs['Facing']), .13)
    fr = N.math('FRACT', u); back = g.mul(N.math('MINIMUM', fr, g.sub(1., fr)), girth)                                            # metres from the line at the back
    tau = g.mul(g.mul(N.math('POWER', den, 1.25), .0085), thin); rib = N.math('SINE', g.mul(u, 2*np.pi*66)); tau = g.mul(tau, g.add(1., g.mul(on['Ribs'], g.mul(rib, .55))))
    heel, toe = g.attr('HC_Heel'), g.attr('HC_Toe'); strong = N.math('MAXIMUM', g.step(heel, -.0006, .0006), g.step(toe, -.0006, .0006)); tau = g.add(tau, g.mul(g.mul(on['Reinforced'], strong), 1.15)); tau = g.add(tau, g.mul(on['Seam'], g.sub(3.2, g.mul(3.2, g.step(back, .0007, .0013)))))
    # net: threads both ways round the leg
    c = N.math('ROUND', count); w = g.mul(v, N.math('DIVIDE', c, .42)); a, b = g.add(g.mul(u, c), w), g.sub(g.mul(u, c), w); off = lambda x: N.math('ABSOLUTE', g.sub(N.math('FRACT', x), .5)); da, db = (g.mul(g.sub(.5, off(k)), N.math('MAXIMUM', .88, N.math('DIVIDE', 3.6, N.math('MAXIMUM', g.attr(f'HC_Lean_{n}'), 1.2)))) for k, n in ((a, 'A'), (b, 'B'))); near, far = N.math('MINIMUM', da, db), N.math('MAXIMUM', da, db); wide = g.add(.050, g.mul(.045, g.sub(1., g.step(far, .02, .13)))); thread = g.sub(1., g.step(near, g.sub(wide, .018), g.add(wide, .012)))
    foot = g.step(toe, -.0006, .0006); net = g.mix(foot, g.mul(thread, 7.), .95); tau = g.mix(on['Net'], tau, net)
    # dots, every second row moved by half
    r = N.math('MULTIPLY', v, 1/.021); row = N.math('FLOOR', r); shift = g.mul(.5, N.math('ABSOLUTE', N.math('MODULO', row, 2.))); x = g.mul(g.sub(N.math('FRACT', g.add(g.mul(u, 18.), shift)), .5), N.math('DIVIDE', girth, 18.)); y = g.mul(g.sub(N.math('FRACT', r), .5), .021); dot = g.sub(1., g.step(N.math('SQRT', g.add(g.mul(x, x), g.mul(y, y))), .0021, .0027)); tau = g.add(tau, g.mul(on['Dots'], g.mul(dot, 3.4)))
    # upper edge: plain band, lace, or the darker brief of tights
    plain = g.mul(on['Band'], g.sub(1., g.step(top, g.sub(band, .0006), g.add(band, .0006)))); fold = g.sub(1., g.mul(.3, g.sub(1., g.step(N.math('ABSOLUTE', g.sub(N.math('MODULO', top, .0135), .0068)), .0004, .0016)))); tau = g.mix(plain, tau, g.mul(5., fold)); brief = g.mul(on['Tights'], g.step(g.attr('HC_Brief'), -.0007, .0007)); tau = g.add(tau, g.mul(brief, .9))
    im = N.new('ShaderNodeTexImage', extension='REPEAT', interpolation='Cubic'); p = bpy.data.images.load(str(DATA/'textures/stockings_lace.png'), check_existing=True); p.name = LACE; p.colorspace_settings.name = 'Non-Color'; im.image = p; xy = N.new('ShaderNodeCombineXYZ'); low = N.math('DIVIDE', top, band); N.put(xy.inputs[0], g.mul(u, 6.)); N.put(xy.inputs[1], g.sub(1., N.math('MINIMUM', N.math('MAXIMUM', low, .002), .998))); N.put(im.inputs[0], xy.outputs[0]); sp = N.new('ShaderNodeSeparateColor'); N.put(sp.inputs[0], im.outputs[0]); inside = g.mul(on['Lace'], g.sub(1., g.step(low, .996, 1.004))); tau = g.mix(inside, tau, g.add(g.mul(sp.outputs[0], 4.2), .02)); whole = g.mix(inside, 1., g.step(sp.outputs[1], .35, .65))
    alpha = g.mul(g.sub(1., N.math('POWER', float(np.exp(-1)), N.math('DIVIDE', tau, cos))), whole); N.put(P.inputs['Alpha'], alpha); P.inputs['Base Color'].default_value = (.006, .006, .008, 1); N.put(P.inputs['Roughness'], g.sub(.66, g.mul(shine, .40))); P.inputs['Specular IOR Level'].default_value = .5; P.inputs['Sheen Roughness'].default_value = .4; N.put(P.inputs['Sheen Weight'], g.mul(.25, g.sub(1., shine)))
    relief = N.new('ShaderNodeBump'); relief.inputs['Strength'].default_value = .5; relief.inputs['Distance'].default_value = .0006; N.put(relief.inputs['Height'], g.add(g.add(g.mul(on['Ribs'], g.mul(rib, .7)), g.mul(g.mul(on['Net'], thread), g.sub(1., foot))), g.add(g.mul(inside, sp.outputs[0]), g.mul(plain, fold)))); N.put(P.inputs['Normal'], relief.outputs[0])
    m.use_backface_culling = True; m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = False
    return m


def rgb(c): c = np.asarray(c, float)[:3]; return tuple(c)


# ---- in the file ---------------------------------------------------------------------------------------------------------------------------------
def on(): return bpy.data.objects.get(NAME)


def values(scene):
    """Values of the panel as a dict, None if she wears none."""
    p = scene.hs_stockings; return None if not p.wear else {k: (tuple(getattr(p, k)) if k == 'colour' else getattr(p, k)) for k in BASE}


def nodes(b):
    from .blend import Tree, _mix
    old = bpy.data.node_groups.get(NAME)
    if old is not None and old.users:
        return old
    g = Tree(NAME); skin = g.object(b); pos, nor = g.new('GeometryNodeInputPosition').outputs[0], g.new('GeometryNodeInputNormal').outputs[0]; i, j, t = g.attr('HC_I', 'INT'), g.attr('HC_J', 'INT'), g.attr('HC_Mix', 'FLOAT'); p = _mix(g, g.attr('HC_Cap', 'FLOAT'), _mix(g, t, g.at(skin, pos, i), g.at(skin, pos, j)), g.carried(lambda k: g.at(skin, pos, k))); e = g.move(g.inn, position=p); below = g.attr('HC_Pair', 'INT'); sn = g.at(skin, nor, below); e = g.move(e, offset=g.vec('SCALE', sn, g.clamp(g.math('SUBTRACT', g.attr('HC_Gap', 'FLOAT'), g.vec('DOT_PRODUCT', g.vec('SUBTRACT', pos, g.at(skin, pos, below)), sn)), 0., .012))); area = g.new('GeometryNodeInputMeshFaceArea').outputs[0]; thin = g.clamp(g.math('MULTIPLY', g.attr('HC_Knit', 'FLOAT'), g.math('DIVIDE', g.attr('HC_Area', 'FLOAT'), g.math('MAXIMUM', area, 1e-9))), .35, 2.2); e = g.store(e, 'HC_Thin', thin, 'FLOAT'); g.put(g.end, g.move(e, offset=g.vec('SCALE', nor, g.attr('HC_Lift', 'FLOAT')))); return g.t


def mesh(q):
    """The cut mesh with everything the nodes and the material read."""
    top, band = edge(q); c = cut(top); n = len(c['x']); z = data(); me = bpy.data.meshes.new(NAME); me.vertices.add(n); me.vertices.foreach_set('co', c['x'].astype(np.float32).ravel()); me.loops.add(len(c['flat'])); me.loops.foreach_set('vertex_index', c['flat'].astype(np.int32)); me.polygons.add(len(c['size'])); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(c['size'])[:-1]].astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); L = get(me.loops, 'vertex_index', 1, np.int32); u = c['u'][L].copy(); s = get(me.polygons, 'loop_start', 1, np.int32); hi = np.maximum.reduceat(u, s)-np.minimum.reduceat(u, s) > .5; far = np.repeat(hi, np.diff(np.r_[s, len(L)])); u[far & (u < .5)] += 1.; me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.c_[u, c['v'][L]].astype(np.float32).ravel())
    f, r = z['caps'], np.maximum(c['row'], 0); from .blend import _links; _links(me, Follow(f.index[r], f.share[r], f.a[r], f.b[r], f.off[r], f.size[r], f.grow[r])); d = top-c['x'][:, 2]; k = np.clip((band+.002-d)/.004, 0, 1) if q['top'] != 'NONE' or q['kind'] == 'TIGHTS' else np.zeros(n); du = np.minimum(c['u'], 1-c['u'])*c['girth']; x = np.abs(c['x'][:, 0]); far = np.full(n, 9., np.float32)
    for name, kind, v in (('HC_I', 'INT', c['a']), ('HC_J', 'INT', c['b']), ('HC_Mix', 'FLOAT', c['t']), ('HC_Cap', 'FLOAT', c['cap']), ('HC_Pair', 'INT', z['pair'][r]), ('HC_Gap', 'FLOAT', np.where(c['cap'], z['gap'][r], -9.)), ('HC_Lift', 'FLOAT', .0006+.0007*k), ('HC_Top', 'FLOAT', np.where(c['cap'], 9., d)), ('HC_Girth', 'FLOAT', c['girth']), ('HC_Lean_A', 'FLOAT', c['lean'][:, 0]), ('HC_Lean_B', 'FLOAT', c['lean'][:, 1]), ('HC_Knit', 'FLOAT', np.clip((.34/np.maximum(c['girth'], .1))**.45, .8, 1.35)),
                          ('HC_Heel', 'FLOAT', np.minimum(np.minimum(.021-du, .104-c['x'][:, 2]), c['x'][:, 1]+.012)), ('HC_Toe', 'FLOAT', -.118+.44*(x-.07)-c['x'][:, 1]), ('HC_Brief', 'FLOAT', c['x'][:, 2]-.845-.10*x if q['kind'] == 'TIGHTS' else -far)):
        _attribute(me, name, kind, 'value', np.asarray(v).astype(np.int32 if kind == 'INT' else np.float32))
    a = me.attributes.new('HC_Area', 'FLOAT', 'FACE'); a.data.foreach_set('value', areas(c['x'], c['flat'], c['size']).astype(np.float32)); me.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = me.color_attributes['HS_Tissue_View']; me.materials.append(material()); return me


def shade(q):
    """Everything that needs no new mesh."""
    m = material(); N = m.node_tree.nodes; _, band = edge(q); tights = q['kind'] == 'TIGHTS'; lace = q['top'] == 'LACE' and not tights
    for k, v in (('Denier', q['denier']), ('Shine', q['shine']), ('Count', np.clip(30/q['size'], 8, 90)), ('Seam', q['pattern'] == 'SEAM'), ('Ribs', q['pattern'] == 'RIBS'), ('Net', q['pattern'] == 'NET'), ('Dots', q['pattern'] == 'DOTS'), ('Reinforced', q['reinforced']), ('Band', q['top'] == 'BAND' or tights), ('Lace', lace), ('Tights', tights), ('Band height', band)):
        N[k].outputs[0].default_value = float(v)
    c = rgb(q['colour']); N['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1.); o = on()
    if o is not None:                                                # colour in the plain grey view
        k = 1-np.exp(-.0085*q['denier']**1.25); k = .35 if q['pattern'] == 'NET' else k; me = o.data; d = np.empty(len(me.vertices), np.float32); me.attributes['HC_Top'].data.foreach_get('value', d); k = np.where((d < band) & (q['top'] != 'NONE' or tights), .92, k)[:, None]; me.color_attributes['HS_Tissue_View'].data.foreach_set('color', np.c_[np.array([.42, .30, .25])*(1-k)+np.array(c)*k, np.ones(len(k))].astype(np.float32).ravel()); me.update()


def put(scene, q='panel'):
    """Put stockings on, change them or take them off (None)."""
    from .blend import GROUP, body, prepare
    q = values(scene) if isinstance(q, str) else None if q is None else {**BASE, **q}; o = on(); b = body()
    if q is None:
        if o is not None:
            me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        if 'HC_Squeeze' in b.data.attributes:
            squeeze(scene, None)
        return None
    prepare(b); mark = repr((q['kind'], round(q['height'], 4), q['top']))
    if o is None or o.get('for') != mark:
        me = mesh(q)
        if o is None:
            c = bpy.data.collections.get(GROUP) or bpy.data.collections.new(GROUP)
            if c.name not in scene.collection.children:
                scene.collection.children.link(c)
            o = bpy.data.objects.new(NAME, me); c.objects.link(o); o.modifiers.new('On the skin', 'NODES').node_group = nodes(b); e = o.modifiers.new('Edge', 'SOLIDIFY'); e.offset = -1.; e.use_rim_only = True
        else:
            old = o.data; o.data = me; bpy.data.meshes.remove(old)
        o['for'] = mark
    o.modifiers['Edge'].thickness = .0004 if q['top'] == 'NONE' and q['kind'] != 'TIGHTS' else .0012; o.modifiers['Edge'].show_viewport = o.modifiers['Edge'].show_render = q['top'] != 'LACE' or q['kind'] == 'TIGHTS'; shade(q); squeeze(scene, q); return o


def look(name): return {**BASE, **dict(LOOKS)[name]}
