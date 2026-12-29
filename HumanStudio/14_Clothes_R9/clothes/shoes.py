"""Shoes. Works on HS_Character.blend. Own designs, made by build/build_shoes.py.

A shoe is held by three frames read from the finished skin of the picture: back of the foot, toes and lower leg. Every point keeps its place in the frames and takes the same share of each as the skin has there. So a shoe follows
figure, pose and movement at once, its sole bends at the ball, and it grows with length and width of the foot. In shoes with a heel the foot itself stands on the ball: the turn is added to foot and toes of the skeleton
(rig/motion.py), so it is there in every pose. Covered skin steps back inside the shoe."""
import json

import numpy as np

from .fit import DATA, unit

NAME = 'HC shoes'
LOOKS = ('skate', 'runner', 'high_top', 'slipper', 'slides', 'pumps', 'sandals', 'flats', 'loafers', 'boots', 'evening', 'armor_boots')
TITLES = dict(skate='Skate shoes', runner='Running shoes', high_top='High sneakers', slipper='House slippers', slides='Slides', pumps='High heels', sandals='Heel sandals', flats='Ballet flats', loafers='Loafers', boots='Ankle boots', evening='Evening sandals', armor_boots='Armour boots')
ORDER = ('heel', 'inner', 'outer', 'toe_in', 'toe_out', 'tip', 'shin', 'calf', 'leg_in', 'leg_out')
SIDES = np.array([1., -1.])
_kept = {}


# ---- the frames ----------------------------------------------------------------------------------------------------------------------------------
def frames(p, base=None, hinge=(.1076, -.0838, .018), ankle=(.1022, .0225, .0981)):
    """p: (2, 10, 3) places of the marks, left and right foot. Returns middle, directions and measures of the three frames. Without base the foot of the model figure with a flat heel is described, hinge, ankle: where ball and ankle bend."""
    h, i, o, ti, to, tip, sh, ca, li, lo = (p[:, k] for k in range(10)); dot = lambda a, b: (a*b).sum(-1, keepdims=True); l = np.linalg.norm; s = SIDES[:, None]; O = .5*(i+o); Y = unit(h-O); X = (o-i)-dot(o-i, Y)*Y; w = l(X, axis=1); X = unit(X); Z = np.cross(X, Y)*s; far = l(h-O, axis=1); m = .25*(sh+ca+li+lo); ringed = .5*(l(sh-ca, axis=1)+l(li-lo, axis=1))
    if base is None:
        H, K = (np.array(q)*np.c_[SIDES, [1, 1], [1, 1]] for q in (hinge, ankle)); into = lambda q: np.stack([dot(q-O, a)[:, 0] for a in (X, Y, Z)], 1); base = dict(hinge=into(H), ankle=into(K), w=w, far=far, ring=ringed)
    a, b = w/base['w'], far/base['far']; at = lambda q: O+X*(q[:, :1]*a[:, None])+Y*(q[:, 1:2]*b[:, None])+Z*q[:, 2:]; H, K = at(base['hinge']), at(base['ankle']); y = unit(H-tip); x = (to-ti)-dot(to-ti, y)*y; x = unit(x); z = np.cross(x, y)*s; toe = l(H-tip, axis=1); Xc = unit(lo-li); Yc = unit((ca-sh)-dot(ca-sh, Xc)*Xc); Zc = np.cross(Xc, Yc)*s; high = l(m-K, axis=1)
    if 'toe' not in base:
        base = dict(base, toe=toe, high=high, O=np.stack([O, H, m], 1), R=np.stack([np.stack([X, Y, Z], 1), np.stack([x, y, z], 1), np.stack([Xc, Yc, Zc], 1)], 1)); return base
    r = 1+.6*(ringed/base['ring']-1); one = np.ones(2); return dict(O=np.stack([O, H, m], 1), R=np.stack([np.stack([X, Y, Z], 1), np.stack([x, y, z], 1), np.stack([Xc, Yc, Zc], 1)], 1), size=np.stack([np.stack([a, b, one], 1), np.stack([a, toe/base['toe'], one], 1), np.stack([r, r, high/base['high']], 1)], 1))


def offsets(v, base):
    """Places of the points of the left shoe in its three frames: (n, 3 frames, 3). v: the same shape, where every point lies if only this frame holds it."""
    return np.stack([(v[:, k]-base['O'][0, k])@base['R'][0, k].T for k in range(3)], 1)


def mirrored(q):
    """The same three places for the right shoe. The marks of both feet are not exact mirror images, so the right shoe has its own numbers: it is the mirror image of the left one on the foot it was built on."""
    O, R = q['base_O'], q['base_R']; return np.stack([((O[0, k]+q['off'][:, k]@R[0, k])*(-1, 1, 1)-O[1, k])@R[1, k].T for k in range(3)], 1)


def placed(q, f, side):
    """The shoe of one side in NumPy: what the geometry nodes do. f: frames of now."""
    off, wb, wc = q['off_r' if side else 'off'].astype(float), q['wb'][:, None], q['wc'][:, None]; P = [f['O'][side, k]+(off[:, k]*f['size'][side, k])@f['R'][side, k] for k in range(3)]; return P[0]*(1-wb-wc)+P[1]*wb+P[2]*wc


def base(name):
    """(the frames of the foot this shoe was built on, numbers of the skin points they are read from)."""
    if 'marks' not in _kept:
        with np.load(DATA/'shoes/_frames.npz', allow_pickle=False) as z:
            _kept['marks'] = z['marks'].astype(int)
    q = load(name); return {k[5:]: q[k] for k in q if k.startswith('base_')}, _kept['marks']


def load(name):
    if name not in _kept:
        with np.load(DATA/f'shoes/{name}.npz', allow_pickle=False) as z:
            _kept[name] = {k: z[k] for k in z.files}
        _kept[name]['off_r'] = mirrored(_kept[name]); _kept[name]['spec'] = json.loads(str(_kept[name]['spec']))
    return _kept[name]


def spec(name): return load(name)['spec']


# ---- in the file ---------------------------------------------------------------------------------------------------------------------------------
def on():
    import bpy
    return bpy.data.objects.get(NAME)


def worn(): o = on(); return o['shoe'] if o is not None else None


def nodes(b, name):
    import bpy

    from .blend import Tree, _mix
    key = f'{NAME} on the feet: {name}'; old = bpy.data.node_groups.get(key)
    if old is not None and old.users:
        return old
    g = Tree(key); skin = g.object(b); place = g.attr('HC_Skin', 'FLOAT_VECTOR'); B, M = base(name); sub = lambda a, c: g.vec('SUBTRACT', a, c); dot = lambda a, c: g.vec('DOT_PRODUCT', a, c); sc = lambda a, k: g.vec('SCALE', a, k); add = lambda a, c: g.vec('ADD', a, c); norm = lambda a: g.vec('NORMALIZE', a); wide = lambda a: g.vec('LENGTH', a); cross = lambda a, c: g.vec('CROSS_PRODUCT', a, c); flat = lambda a, y: sub(a, sc(y, dot(a, y))); div = lambda a, c: g.math('DIVIDE', a, float(c)); parts = [g.parts(g.attr(f'HC_Off{k}', 'FLOAT_VECTOR')) for k in range(3)]; wb, wc = g.attr('HC_WB', 'FLOAT'), g.attr('HC_WC', 'FLOAT'); wa = g.math('SUBTRACT', g.math('SUBTRACT', 1., wb), wc); both = []

    def mean(ids):
        ids = list(dict.fromkeys(int(i) for i in ids)); s = None
        for i in ids:
            p = g.at(skin, place, i); s = p if s is None else add(s, p)
        return sc(s, 1/len(ids))
    for k, sd in enumerate(SIDES):
        h, i, o, ti, to, tip, sh, ca, li, lo = (mean(M[k, j]) for j in range(10)); O = sc(add(i, o), .5); Y = norm(sub(h, O)); X_ = flat(sub(o, i), Y); X = norm(X_); Z = sc(cross(X, Y), float(sd)); a, c = div(wide(X_), B['w'][k]), div(wide(sub(h, O)), B['far'][k])
        at = lambda q: add(add(add(O, sc(X, g.math('MULTIPLY', a, float(q[0])))), sc(Y, g.math('MULTIPLY', c, float(q[1])))), sc(Z, float(q[2])))
        H, K = at(B['hinge'][k]), at(B['ankle'][k]); y = norm(sub(H, tip)); x = norm(flat(sub(to, ti), y)); z = sc(cross(x, y), float(sd)); t = div(wide(sub(H, tip)), B['toe'][k]); m = sc(add(add(sh, ca), add(li, lo)), .25); Xc = norm(sub(lo, li)); Yc = norm(flat(sub(ca, sh), Xc)); Zc = sc(cross(Xc, Yc), float(sd)); tall = div(wide(sub(m, K)), B['high'][k]); r = g.math('ADD', .4, g.math('MULTIPLY', .6, div(g.math('MULTIPLY', .5, g.math('ADD', wide(sub(sh, ca)), wide(sub(li, lo)))), B['ring'][k]))); P = None
        for (O_, x_, y_, z_, sx, sy, sz), q, w in (((O, X, Y, Z, a, c, 1.), parts[0], wa), ((H, x, y, z, a, t, 1.), parts[1], wb), ((m, Xc, Yc, Zc, r, r, tall), parts[2], wc)):
            p = sc(add(add(add(O_, sc(x_, g.math('MULTIPLY', q[0], sx))), sc(y_, g.math('MULTIPLY', q[1], sy))), sc(z_, g.math('MULTIPLY', q[2], sz))), w); P = p if P is None else add(P, p)
        both.append(P)
    g.put(g.end, g.move(g.inn, position=_mix(g, g.attr('HC_Right', 'FLOAT'), *both))); return g.t


def material(name):
    """Four colour areas, shade, roughness, metal and relief from the pictures of this shoe."""
    import bpy
    key = f'{NAME} {name}'; m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; P = N['Principled BSDF']; im = {}
    for i, (k, e) in enumerate((('areas', 'png'), ('detail', 'jpg'), ('normal', 'jpg'))):
        p = bpy.data.images.load(str(DATA/f'textures/shoes_{name}_{k}.{e}'), check_existing=True); p.name = f'{NAME} {name} {k}'; p.colorspace_settings.name = 'Non-Color'; q = N.new('ShaderNodeTexImage'); q.image = p; q.location = (-1500, 300-320*i); im[k] = q
    def split(k): n = N.new('ShaderNodeSeparateColor'); n.location = (-1180, im[k].location.y); L.new(im[k].outputs[0], n.inputs[0]); return n.outputs
    a, d = split('areas'), split('detail'); c = N.new('ShaderNodeRGB'); c.name = 'Colour 4'; c.location = (-1180, 560); c = c.outputs[0]
    for i in range(3):
        q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.name = f'Colour {i+1}'; q.location = (-900+180*i, 380); L.new(a[i], q.inputs[0]); L.new(c, q.inputs[6]); c = q.outputs[2]
    q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.name = 'Metal'; q.location = (-360, 380); L.new(d[2], q.inputs[0]); L.new(c, q.inputs[6]); q.inputs[7].default_value = (.83, .62, .34, 1) if spec(name)['gold'] else (.74, .73, .71, 1); s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; s.location = (-180, 380); L.new(q.outputs[2], s.inputs[0]); k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 2.; k.location = (-360, 160); L.new(d[0], k.inputs[0]); L.new(k.outputs[0], s.inputs['Scale']); L.new(s.outputs[0], P.inputs['Base Color']); L.new(d[1], P.inputs['Roughness']); L.new(d[2], P.inputs['Metallic']); n = N.new('ShaderNodeNormalMap'); n.location = (-360, -60); L.new(im['normal'].outputs[0], n.inputs['Color']); L.new(n.outputs[0], P.inputs['Normal'])
    if name == 'slipper':
        P.inputs['Sheen Weight'].default_value = .6; P.inputs['Sheen Roughness'].default_value = .5
    m.diffuse_color = (*spec(name)['colours'][0], 1); return m


def mesh(name):
    import bpy

    from soft.blend import _attribute
    q = load(name); n = len(q['v']); f = q['f'].astype(int); F = np.r_[f, f[:, ::-1]+n]; uv = np.r_[q['uv'], q['uv'][:, ::-1]]; size = np.array([len(set(p)) for p in F.tolist()]); ok = size > 2; F, uv = F[ok], uv[ok]; loops, uvs, start, k = [], [], [], 0
    for p, u in zip(F.tolist(), uv.tolist()):                        # a few faces at the tips are triangles
        keep = [i for i in range(4) if p[i] != p[i-1]]; loops += [p[i] for i in keep]; uvs += [u[i] for i in keep]; start.append(k); k += len(keep)
    me = bpy.data.meshes.new(NAME); me.vertices.add(2*n); me.vertices.foreach_set('co', np.r_[q['v'], q['v']*(-1, 1, 1)].astype(np.float32).ravel()); me.loops.add(k); me.loops.foreach_set('vertex_index', np.array(loops, np.int32)); me.polygons.add(len(start)); me.polygons.foreach_set('loop_start', np.array(start, np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', [True]*len(start)); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(uvs, np.float32).ravel()); two = lambda a: np.concatenate([a, a])
    for j in range(3):
        _attribute(me, f'HC_Off{j}', 'FLOAT_VECTOR', 'vector', np.r_[q['off'][:, j], q['off_r'][:, j]].astype(np.float32))
    for a, v in (('HC_WB', two(q['wb'])), ('HC_WC', two(q['wc'])), ('HC_Right', np.repeat([0., 1.], n))):
        _attribute(me, a, 'FLOAT', 'value', v.astype(np.float32))
    c = me.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = c; me.materials.append(material(name)); return me


def colour(name, colours):
    """The four colours: main, second, sole, laces and lining."""
    m = material(name); N = m.node_tree.nodes; c = [tuple(float(x) for x in q[:3]) for q in colours]
    for i in range(3):
        N[f'Colour {i+1}'].inputs[7].default_value = (*c[i], 1)
    N['Colour 4'].outputs[0].default_value = (*c[3], 1); o = on()
    if o is not None:
        t = load(name)['tone']; C = np.array(c); v = (t[:, :4]@C)*(1-t[:, 5:])+t[:, 5:]*.6; v = np.clip(v*np.clip(t[:, 4:5], .3, 1.1), 0, 1); o.data.color_attributes['HS_Tissue_View'].data.foreach_set('color', np.c_[np.r_[v, v], np.ones(2*len(v))].astype(np.float32).ravel()); o.data.update()


def put(scene, name, colours=None):
    """Put shoes on, change them or take them off (None). The pose has to be set again afterwards when the height of the heel changes: again()."""
    import bpy

    from .blend import GROUP, body, prepare, refresh
    o = on(); a = bpy.data.objects['HS_Rig']
    if name is None:
        if o is not None:
            me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        a['hs_shoe'] = ''; refresh(); return None
    b = body(); prepare(b); q = spec(name)
    if o is None or o['shoe'] != name:
        me = mesh(name)
        if o is None:
            c = bpy.data.collections.get(GROUP) or bpy.data.collections.new(GROUP)
            if c.name not in scene.collection.children:
                scene.collection.children.link(c)
            o = bpy.data.objects.new(NAME, me); c.objects.link(o); o.modifiers.new('On the feet', 'NODES').node_group = nodes(b, name)
        else:
            old = o.data; o.data = me; bpy.data.meshes.remove(old); g = o.modifiers['On the feet'].node_group; o.modifiers['On the feet'].node_group = nodes(b, name)
            if g is not None and not g.users:
                bpy.data.node_groups.remove(g)
        o['shoe'] = name
    colour(name, colours or q['colours']); a['hs_shoe'] = json.dumps({k: q[k] for k in ('name', 'pitch', 'arch', 'toes', 'sole', 'tip')}); refresh(); return o


def change(scene, name, colours=None, play=None):
    """put() and then the pose once more, if she stands in one of the ready poses or movements: the feet are solved anew for this heel. play: function name -> sets a pose. A pose made by hand stays and only gets the turn of the shoe."""
    import bpy
    from rig import blend as B
    from rig import motion
    a = bpy.data.objects['HS_Rig']; was = a.get('hs_shoe', ''); p = a.get('pose', ''); act = a.animation_data.action.name if a.animation_data and a.animation_data.action else ''; more = _poses(); again = p and (act == p if act or p in ('Walk', 'Run', 'Jump', 'Turn') else p in more and hasattr(B.rig(), 'now') and B.holds(a, more[p])); o = put(scene, name, colours); B.rig(); text = lambda t: {k: v for k, v in (json.loads(t) if t else {}).items() if k != 'name'}
    if text(was) != text(a.get('hs_shoe', '')):
        B.shoe_turns(a)
        if again and play:
            play(p)
    return o


def with_outfit(scene, names, play=None):
    """Shoes that belong to an outfit are put on together with it and go when it goes. Shoes she chose herself stay. True if something was changed."""
    import bpy

    from .blend import outfit
    a = bpy.data.objects['HS_Rig']; q = next((outfit(n).spec['shoes'] for n in names if outfit(n).spec.get('shoes')), None); mine = worn() is not None and a.get('hs_shoe_with', '') == worn()
    if worn() is not None and not mine:
        return False
    if q is None:
        a['hs_shoe_with'] = ''
        if mine:
            change(scene, None, play=play)
        return mine
    change(scene, q['name'], q.get('colours'), play=play); a['hs_shoe_with'] = q['name']; return True


def _poses():
    from rig import motion
    try:
        from soft import moves
        return {**motion.POSES, **moves.POSES}
    except ImportError:
        return dict(motion.POSES)


def follow():
    """After a change of the figure: the heel has another height on longer feet. True if something was done."""
    from .blend import refresh
    from rig import blend as B
    R = B.rig()
    if worn() is None or not hasattr(R, 'now'):
        return False
    k = tuple(R.now[0][[R.row['LeftFoot'], R.row['LeftToes']]].round(5).ravel())
    if _kept.get('figure') == k:
        return False
    _kept['figure'] = k; refresh(); return True


def under(n):
    """What the shoes do to the skin: shares and goals for n skin points, None if she wears none."""
    w = worn()
    if w is None:
        return None
    q = load(w); T, A, B = np.zeros(n, np.float32), np.zeros(n, np.int32), np.zeros(n, np.int32)
    for i, t, a, b in ((q['under'], q['t'], q['to_a'], q['to_b']), (q['under_r'], q['t_r'], q['to_a_r'], q['to_b_r'])):
        T[i], A[i], B[i] = t, a, b
    return T, A, B


def lift(R):
    """How much higher she stands in the shoes she wears, on this figure."""
    from rig import motion
    q = motion.shod(R, R.now) if hasattr(R, 'now') else None; return q['lift'] if q else spec(worn())['lift'] if worn() else 0.


# ---- for the cloth simulation --------------------------------------------------------------------------------------------------------------------
class Layer:
    """The upper part of the shoes as something the clothes lie on: hems hang over a high shoe, not through it. need: numbers of the skin points the solver knows."""
    def __init__(s, name, need, size=.009, low=False):
        from .fit import normals
        from .skin import thin
        q = load(name); s.base, m = base(name); s.at = np.searchsorted(need, m); v = s.base['O'][0, 0]+q['off'][:, 0].astype(float)@s.base['R'][0, 0]; parts = q['spec']['parts']; out = np.isin(q['part'], [i for i, p in enumerate(parts) if p in ('upper', 'tongue', 'strap', 'ankle strap', 'heel cup', 'back strap', 'pull tab')]) & (v[:, 2] > .035); out |= low & np.isin(q['part'], [i for i, p in enumerate(parts) if p in ('heel', 'heel cup', 'sole edge')]); f = q['f'].astype(int); n = normals(v, np.r_[f[:, :3], f[:, [0, 2, 3]]]); mid = np.c_[np.full(len(v), .105), np.clip(v[:, 1], -.05, .03), np.minimum(v[:, 2], .16)]; out &= ((v-mid)*n).sum(1) > 0; i = np.flatnonzero(out); i = i[thin(v[i], size)]; s.q = {k: q[k][i] for k in ('off', 'off_r', 'wb', 'wc')}; s.n = [np.stack([(n[i]*(m, 1, 1))@s.base['R'][j, k].T for k in range(3)], 1) for j, m in enumerate((1, -1))]; s.last = None

    def __call__(s, p):
        """(places before, places now, directions) for the skin points p."""
        f = frames(p[s.at].mean(2), s.base); w = np.stack([1-s.q['wb']-s.q['wc'], s.q['wb'], s.q['wc']], 1); x = np.concatenate([placed(s.q, f, k) for k in (0, 1)]); n = np.concatenate([unit(sum(w[:, j:j+1]*(s.n[k][:, j]@f['R'][k, j]) for j in range(3))) for k in (0, 1)]); old = x if s.last is None or len(s.last) != len(x) else s.last; s.last = x; return old, x, n


def layer(sol, p):
    """What the shoes add for this solver, as a list for step(extra=...)."""
    return [sol.shoes(p)] if getattr(sol, 'shoes', None) is not None else []
