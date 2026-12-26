"""The moving face inside Blender: shape keys with the names of Apple's ARKit list, lids as geometry nodes, one control object (HS_FACE).
Works on the head of the open character file and on its rig helper, which carries brows, lashes and make-up."""
import bpy
import numpy as np

from . import face as F
from . import face_motion as M

HOLD, NODES = 'HS_FACE', 'Lids'
GAZE = (('Look sideways', 28., 'Degrees, + to her left'), ('Look up', 16., 'Degrees'))
INPUTS = ('Blink left', 'Blink right', 'Look sideways', 'Look up')


def get(c, name, k=1, t=np.float32):
    a = np.empty(len(c)*k, t); c.foreach_get(name, a); return a.reshape(-1, k) if k > 1 else a


def _basis(ob):
    return get(ob.data.shape_keys.reference_key.data, 'co', 3)


def places(ob, base):
    """Vertex numbers of the head points in this object. The helper keeps the order of the R9 file, which still has the bust in between."""
    b = _basis(ob); n = F.HEAD
    if len(b) >= n and np.array_equal(b[:n], base):
        return np.arange(n)
    at, i = {}, np.empty(n, int)
    for j, x in enumerate(b):
        at.setdefault(x.tobytes(), []).append(j)
    for k, x in enumerate(base):                                   # points that share one place keep their order
        q = at.get(x.tobytes())
        if not q:
            raise ValueError(f'{ob.name} does not hold the R9 head')
        i[k] = q.pop(0)
    return i


def control(scene=None, collection=None):
    h = bpy.data.objects.get(HOLD)
    if h is None:
        h = bpy.data.objects.new(HOLD, None); h.empty_display_size = .02; h.hide_render = True; (collection or (scene or bpy.context.scene).collection).objects.link(h)
    for n in F.names():
        if n not in h:
            h[n] = 0.
        h.id_properties_ui(n).update(min=0., max=1.5 if n not in F.CONTROLS else 1., soft_min=0., soft_max=1., description='Strength of this movement')
    for n, a, text in GAZE:
        if n not in h:
            h[n] = 0.
        h.id_properties_ui(n).update(min=-a-(n == 'Look up')*9, max=a, soft_min=-a, soft_max=a, description=text)
    return h


def _driver(owner, path, expression, *variables):
    owner.driver_remove(path); d = owner.driver_add(path).driver; d.type = 'SCRIPTED'
    for name, ob, prop in variables:
        v = d.variables.new(); v.name = name; v.type = 'SINGLE_PROP'; v.targets[0].id = ob; v.targets[0].data_path = f'["{prop}"]'
    d.expression = expression


def _attributes(ob, at):
    """Lid tables as attributes of the points. Partners are vertex numbers of this very object."""
    me, L, n = ob.data, F.data().lid, len(ob.data.vertices)
    def put(name, kind, x, fill=0):
        a = me.attributes.get(name) or me.attributes.new(name, kind, 'POINT'); v = np.full(n, fill, np.int32 if kind == 'INT' else np.float32); v[at] = x; a.data.foreach_set('value', v)
    put('HS_LidSide', 'INT', L['side']); put('HS_EyeBall', 'INT', L['ball']); put('HS_EyeWhite', 'INT', L['white'])
    for k in ('ma', 'mb', 'pa', 'pb'):
        put('HS_Lid_'+k, 'INT', at[L[k]])
    for k in ('mt', 'pt', 'weight', 'clear'):
        put('HS_Lid_'+k, 'FLOAT', L[k])
    out = np.zeros(n, bool); side = np.zeros(len(me.polygons), np.int32); names = [m.name if m else '' for m in bpy.data.objects['HS_FaceRig (helper, keep)'].data.materials]; mat = get(me.polygons, 'material_index', 1, np.int32); first = np.array([p.vertices[0] for p in me.polygons]); out[at[L['ball'] > 0]] = True
    skin = np.array([x.startswith(('HS_Sclera', 'HS_Cornea')) for x in names]); x = _basis(ob)[:, 0]; k = skin[np.minimum(mat, len(names)-1)] & out[first]; side[k] = np.where(x[first[k]] > 0, 1, 2)
    a = me.attributes.get('HS_EyeSkin') or me.attributes.new('HS_EyeSkin', 'INT', 'FACE'); a.data.foreach_set('value', side)


class _Net:
    """Small helper to write a node tree as lines of text."""

    def __init__(self, tree):
        self.t = tree; self.x = 0

    def new(self, kind, **k):
        n = self.t.nodes.new(kind); self.x += 1; n.location = ((self.x % 24)*190, -(self.x//24)*260)
        for a, v in k.items():
            setattr(n, a, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b); return b

    def put(self, sock, v):
        if hasattr(v, 'is_output'):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, *v):
        n = self.new('ShaderNodeMath', operation=op)
        for i, x in enumerate(v):
            self.put(n.inputs[i], x)
        return n.outputs[0]

    def vec(self, op, a, b=None, scale=None):
        n = self.new('ShaderNodeVectorMath', operation=op); self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs['Scale'], scale)
        return n.outputs['Value' if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else 'Vector']

    def attr(self, name, kind='FLOAT'):
        n = self.new('GeometryNodeInputNamedAttribute', data_type=kind); n.inputs['Name'].default_value = name; return next(s for s in n.outputs if s.name == 'Attribute' and s.enabled)

    def at(self, value, index, kind='FLOAT_VECTOR'):
        n = self.new('GeometryNodeFieldAtIndex', data_type=kind, domain='POINT'); self.put(next(s for s in n.inputs if s.name == 'Value' and s.enabled), value); self.put(n.inputs['Index'], index); return next(s for s in n.outputs if s.enabled)

    def equal(self, a, value):
        n = self.new('FunctionNodeCompare', data_type='INT', operation='EQUAL'); i = [s for s in n.inputs if s.enabled]; self.put(i[0], a); self.put(i[1], value); return n.outputs['Result']

    def lerp(self, a, b, t):
        return self.vec('ADD', a, self.vec('SCALE', self.vec('SUBTRACT', b, a), scale=t))

    def move(self, geo, sel, pos=None, offset=None):
        n = self.new('GeometryNodeSetPosition'); self.put(n.inputs['Geometry'], geo); self.put(n.inputs['Selection'], sel)
        if pos is not None:
            self.put(n.inputs['Position'], pos)
        if offset is not None:
            self.put(n.inputs['Offset'], offset)
        return n.outputs['Geometry']


def _group():
    """Node group: a blink closes the gap between both lid edges, whatever it is; the lids rest on the turned eyeball."""
    old = bpy.data.node_groups.get('HS Lids')
    if old:
        return old
    t = bpy.data.node_groups.new('HS Lids', 'GeometryNodeTree'); I = t.interface; I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    for n in INPUTS:
        I.new_socket(n, in_out='INPUT', socket_type='NodeSocketFloat')
    t.is_modifier = True; g = _Net(t); i = g.new('NodeGroupInput'); geo = i.outputs['Geometry']; P = g.new('GeometryNodeInputPosition').outputs[0]; T = {k: g.attr('HS_Lid_'+k, 'INT') for k in ('ma', 'mb', 'pa', 'pb')}; T.update({k: g.attr('HS_Lid_'+k) for k in ('mt', 'pt', 'weight', 'clear')})
    gap = g.vec('SUBTRACT', g.lerp(g.at(P, T['pa']), g.at(P, T['pb']), T['pt']), P); way = g.lerp(g.at(gap, T['ma']), g.at(gap, T['mb']), T['mt']); side = g.attr('HS_LidSide', 'INT'); white = g.attr('HS_EyeWhite', 'INT'); skin = g.attr('HS_EyeSkin', 'INT'); whole = g.attr('HS_EyeBall', 'INT')
    turn = g.new('ShaderNodeCombineXYZ'); g.put(turn.inputs[0], g.math('MULTIPLY', i.outputs['Look up'], float(-np.pi/180))); g.put(turn.inputs[2], g.math('MULTIPLY', i.outputs['Look sideways'], float(np.pi/180)))
    for s, name in ((1, 'Blink left'), (2, 'Blink right')):
        sel = g.equal(side, s); geo = g.move(geo, sel, offset=g.vec('SCALE', way, scale=g.math('MULTIPLY', g.math('MULTIPLY', T['weight'], i.outputs[name]), F.SHUT)))
        st = g.new('GeometryNodeAttributeStatistic', data_type='FLOAT_VECTOR', domain='POINT'); g.put(st.inputs['Geometry'], geo); g.put(st.inputs['Selection'], g.equal(white, s)); g.put(next(x for x in st.inputs if x.name == 'Attribute' and x.enabled), P); lo, hi = (next(x for x in st.outputs if x.name == k and x.enabled) for k in ('Min', 'Max')); c = g.vec('SCALE', g.vec('ADD', lo, hi), scale=.5)
        part = g.new('GeometryNodeSeparateGeometry', domain='FACE'); g.put(part.inputs['Geometry'], geo); g.put(part.inputs['Selection'], g.equal(skin, s)); r = g.new('ShaderNodeVectorRotate', rotation_type='EULER_XYZ'); g.put(r.inputs['Vector'], P); g.put(r.inputs['Center'], c); g.put(r.inputs['Rotation'], turn.outputs[0]); ball = g.move(part.outputs['Selection'], True, pos=r.outputs[0])
        d = g.vec('SUBTRACT', P, c); far = g.vec('LENGTH', d); u = g.vec('NORMALIZE', d); ray = g.new('GeometryNodeRaycast'); g.put(ray.inputs['Target Geometry'], ball); g.put(ray.inputs['Source Position'], g.vec('ADD', c, g.vec('SCALE', u, scale=.05))); g.put(ray.inputs['Ray Direction'], g.vec('SCALE', u, scale=-1.)); ray.inputs['Ray Length'].default_value = .05
        out = g.math('ADD', g.math('SUBTRACT', .05, ray.outputs['Hit Distance']), g.math('ADD', T['clear'], g.math('MULTIPLY', g.math('MULTIPLY', T['weight'], i.outputs[name]), F.ROOM))); hit = g.new('FunctionNodeBooleanMath', operation='AND'); g.put(hit.inputs[0], sel); g.put(hit.inputs[1], ray.outputs['Is Hit'])
        geo = g.move(geo, hit.outputs[0], pos=g.vec('ADD', c, g.vec('SCALE', u, scale=g.math('MAXIMUM', far, out)))); geo = g.move(geo, g.equal(whole, s), pos=r.outputs[0])
    o = g.new('NodeGroupOutput'); g.link(geo, o.inputs['Geometry']); return t


def build(scene, face, helper, base, collection=None):
    """Add keys, drivers and lids to both meshes. base: head points of the reference key, 32 bit, as the shapes were made for."""
    D = F.data(); hold = control(scene, collection); tree = _group(); sock = {i.name: i.identifier for i in tree.interface.items_tree if i.item_type == 'SOCKET' and i.in_out == 'INPUT'}
    for ob in (face, helper):
        at = places(ob, base); K = ob.data.shape_keys; ref = _basis(ob)
        for n, (i, d) in D.index.items():
            k = K.key_blocks.get(n) or ob.shape_key_add(name=n, from_mix=False); v = ref.copy(); v[at[i]] += d.astype(np.float32); k.data.foreach_set('co', v.ravel()); k.slider_min, k.slider_max = 0., 2.; p = f'key_blocks["{n}"].value'
            if n in F.HIDDEN:
                k.value = 1.
            elif n.startswith('eyeLook'):
                s = 1 if n.endswith('Left') else -1; kind = n[7:-4 if s > 0 else -5]; prop, e = {'Out': ('Look sideways', f'max({s}*v,0)/{F.LOOK_SIDE}'), 'In': ('Look sideways', f'max({-s}*v,0)/{F.LOOK_SIDE}'), 'Up': ('Look up', f'max(v,0)/{F.LOOK_UP}'), 'Down': ('Look up', f'max(-v,0)/{F.LOOK_DOWN}')}[kind]; _driver(K, p, e, ('v', hold, prop))
            else:
                _driver(K, p, 'v', ('v', hold, n))
        _attributes(ob, at); m = ob.modifiers.get(NODES) or ob.modifiers.new(NODES, 'NODES'); m.node_group = tree; ob.modifiers.move(len(ob.modifiers)-1, 0)
        for x, (o, prop) in {'Blink left': (hold, 'eyeBlinkLeft'), 'Blink right': (hold, 'eyeBlinkRight'), 'Look sideways': (hold, 'Look sideways'), 'Look up': (hold, 'Look up')}.items():
            q = f'modifiers["{NODES}"]'; _driver(ob, f'{q}.properties.inputs.{sock[x]}.value' if hasattr(getattr(m, 'properties', None), 'inputs') else f'{q}["{sock[x]}"]', 'v', ('v', o, prop))
    for ob in bpy.data.objects:
        if ob.name.startswith('HS_EyeMakeup_'):
            shadow(ob, hold)
    m = face.data.materials
    if m and m[0].node_tree and 'Bump' in m[0].node_tree.nodes and 'HS Lines bump' not in m[0].node_tree.nodes:      # a grey review stage has other materials
        lines(m[0], hold)
    for x in m:
        if x.name.startswith('HS_Mouth') and any(q.type == 'TEX_IMAGE' for q in x.node_tree.nodes):
            teeth(x)
    return hold


LINES = {                                                           # expression lines: (channel, side or None, how strong)
    'forehead L': (0, 1, 'max(max(browInnerUpLeft, browOuterUpLeft)-.12, 0)*1.1'), 'forehead R': (0, -1, 'max(max(browInnerUpRight, browOuterUpRight)-.12, 0)*1.1'),
    'frown L': (1, 1, 'max(max(browDownLeft, noseSneerLeft*.7)-.1, 0)*1.1'), 'frown R': (1, -1, 'max(max(browDownRight, noseSneerRight*.7)-.1, 0)*1.1'),
    'smile L': (2, 1, 'max(max(mouthSmileLeft*.8, max(cheekSquintLeft, noseSneerLeft*.8))-.1, 0)'), 'smile R': (2, -1, 'max(max(mouthSmileRight*.8, max(cheekSquintRight, noseSneerRight*.8))-.1, 0)')}
LINE_DEPTH, LOW, SPAN = .00022, -1., 1.5


def lines(mat, hold, picture=None):
    """Fine lines on forehead, between the brows, beside the nose: a height picture whose three parts follow the movements. All values zero = the skin of R9 unchanged."""
    t = mat.node_tree; bump = t.nodes['Bump']; goal = [l.to_socket for l in bump.outputs[0].links]; g = _Net(t); a = g.new('ShaderNodeTexImage', label='Expression lines'); im = bpy.data.images.load(str(picture or F.HERE/'data/Face_Lines_R5.png')); im.name = 'Face_Lines_R5.png'; im.colorspace_settings.name = 'Non-Color'; im.pack(); a.image = im
    rgb = g.new('ShaderNodeSeparateColor'); g.put(rgb.inputs[0], a.outputs['Color']); uv = g.new('ShaderNodeUVMap'); g.put(a.inputs[0], uv.outputs[0]); x = g.new('ShaderNodeSeparateXYZ'); g.put(x.inputs[0], uv.outputs[0]); r = g.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); g.put(r.inputs[0], x.outputs[0]); r.inputs[1].default_value, r.inputs[2].default_value = .488, .512; left = r.outputs[0]; right = g.math('SUBTRACT', 1., left); total = None; most = None
    for name, (c, side, e) in LINES.items():
        v = g.new('ShaderNodeValue', name='HS Lines '+name, label=name); short = {n: f'v{i}' for i, n in enumerate(sorted({w for w in F.names() if w in e}, key=len, reverse=True))}
        for n, s in short.items():
            e = e.replace(n, s)
        d = t.driver_add(f'nodes["{v.name}"].outputs[0].default_value').driver; d.type = 'SCRIPTED'
        for n, s in short.items():
            q = d.variables.new(); q.name = s; q.type = 'SINGLE_PROP'; q.targets[0].id = hold; q.targets[0].data_path = f'["{n}"]'
        d.expression = e; w = g.math('MULTIPLY', v.outputs[0], left if side > 0 else right); h = g.math('MULTIPLY', w, g.math('ADD', g.math('MULTIPLY', rgb.outputs[c], SPAN), LOW)); total = h if total is None else g.math('ADD', total, h); most = v.outputs[0] if most is None else g.math('MAXIMUM', most, v.outputs[0])
    b = g.new('ShaderNodeBump', name='HS Lines bump'); b.inputs['Distance'].default_value = LINE_DEPTH; g.put(b.inputs['Strength'], g.math('MINIMUM', g.math('MULTIPLY', most, 20.), 1.)); g.put(b.inputs['Height'], total); g.put(b.inputs['Normal'], bump.outputs[0])
    for s in goal:
        t.links.new(b.outputs[0], s)


def calm(mat, hold, box):
    """While a lid closes, its paint changes to the smoothed one (build/lid_paint.py). Open eyes: nothing."""
    t = mat.node_tree; g = _Net(t); uv = g.new('ShaderNodeUVMap'); s = g.new('ShaderNodeSeparateXYZ'); g.put(s.inputs[0], uv.outputs[0]); c = g.new('ShaderNodeCombineXYZ')
    for i in (0, 1):
        g.put(c.inputs[i], g.math('DIVIDE', g.math('SUBTRACT', s.outputs[i], box[i]), box[2+i]))
    v = []
    for side in F.SIDES:
        x = g.new('ShaderNodeValue', name='HS Blink '+side, label='Blink '+side); d = t.driver_add(f'nodes["{x.name}"].outputs[0].default_value').driver; d.type = 'SCRIPTED'; q = d.variables.new(); q.name = 'v'; q.type = 'SINGLE_PROP'; q.targets[0].id = hold; q.targets[0].data_path = f'["eyeBlink{side}"]'; d.expression = 'min(max(v*1.5-.1,0),1)'; v.append(x.outputs[0])
    left = g.math('GREATER_THAN', s.outputs[0], .5); shut = g.math('ADD', g.math('MULTIPLY', left, v[0]), g.math('MULTIPLY', g.math('SUBTRACT', 1., left), v[1]))
    for k in range(1, 5):
        n = next(x for x in t.nodes if x.type == 'TEX_IMAGE' and x.image and x.image.name == f'skin9_Face{k}.jpg'); goal = [l.to_socket for l in n.outputs['Color'].links]; a = g.new('ShaderNodeTexImage', label=f'Closed lids {k}', extension='CLIP'); a.image = bpy.data.images[f'Lids_Face{k}']; g.put(a.inputs[0], c.outputs[0]); m = g.new('ShaderNodeMix', data_type='RGBA'); g.put(m.inputs['Factor'], g.math('MULTIPLY', a.outputs['Alpha'], shut)); A, B = (next(q for q in m.inputs if q.name == z and q.type == 'RGBA') for z in 'AB'); g.put(A, n.outputs['Color']); g.put(B, a.outputs['Color'])
        for q in goal:
            t.links.new(next(z for z in m.outputs if z.type == 'RGBA'), q)


def teeth(mat):
    """The mouth picture has deep yellow teeth. Nobody saw them with closed lips. Only the pixels of the teeth become ivory, gums and tongue stay."""
    n = next(x for x in mat.node_tree.nodes if x.type == 'TEX_IMAGE'); im = n.image
    if im.name.startswith('Mouth_R5'):
        return
    w, h = im.size; p = np.empty(w*h*im.channels, np.float32); im.pixels.foreach_get(p); p = p.reshape(-1, im.channels); r, gr, b = p[:, 0], p[:, 1], p[:, 2]; k = np.clip((gr/np.maximum(r, 1e-3)-.70)/.14, 0, 1); k = (k*k*(3-2*k)*(r > .55))[:, None]; lum = p[:, :3]@np.float32([.3, .59, .11]); c = np.float32([.925, .895, .835])*(1+(lum/.84-1)*.6)[:, None]; p[:, :3] = p[:, :3]*(1-k)+np.clip(c, 0, 1)*k
    new = bpy.data.images.new('Mouth_R5.png', w, h); new.colorspace_settings.name = im.colorspace_settings.name; new.pixels.foreach_set(p.ravel()); new.pack(); n.image = new


def shadow(ob, hold, depth=.0015, start=.5):
    """The painted shadow of the upper lid lies on the eyeball. It sinks into the eyeball while the lid closes, otherwise it would show on the closed lid."""
    me = ob.data; col, mk = get(me.attributes['col'].data, 'color', 4), get(me.attributes['mk'].data, 'value'); under = (mk < .5) & (col[:, :3].max(1) < .06); a = me.attributes.get('HS_LidShadow') or me.attributes.new('HS_LidShadow', 'FLOAT', 'POINT'); a.data.foreach_set('value', under.astype(np.float32)); t = bpy.data.node_groups.get('HS Lid shadow')
    if t is None:
        t = bpy.data.node_groups.new('HS Lid shadow', 'GeometryNodeTree'); I = t.interface; I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        for n in INPUTS[:2]:
            I.new_socket(n, in_out='INPUT', socket_type='NodeSocketFloat')
        t.is_modifier = True; g = _Net(t); i = g.new('NodeGroupInput'); sep = g.new('ShaderNodeSeparateXYZ'); g.put(sep.inputs[0], g.new('GeometryNodeInputPosition').outputs[0]); left = g.math('GREATER_THAN', sep.outputs[0], 0.); shut = g.math('ADD', g.math('MULTIPLY', left, i.outputs[INPUTS[0]]), g.math('MULTIPLY', g.math('SUBTRACT', 1., left), i.outputs[INPUTS[1]]))
        deep = g.math('MULTIPLY', g.math('MAXIMUM', g.math('SUBTRACT', shut, start), 0.), depth/(1-start)); v = g.new('ShaderNodeCombineXYZ'); g.put(v.inputs[1], g.math('MULTIPLY', deep, g.attr('HS_LidShadow'))); geo = g.move(i.outputs['Geometry'], True, offset=v.outputs[0]); o = g.new('NodeGroupOutput'); g.link(geo, o.inputs['Geometry'])
    m = ob.modifiers.get('Lid shadow') or ob.modifiers.new('Lid shadow', 'NODES'); m.node_group = t; sock = {i.name: i.identifier for i in t.interface.items_tree if i.item_type == 'SOCKET' and i.in_out == 'INPUT'}
    for x, prop in (('Blink left', 'eyeBlinkLeft'), ('Blink right', 'eyeBlinkRight')):
        q = f'modifiers["{m.name}"]'; _driver(ob, f'{q}.properties.inputs.{sock[x]}.value' if hasattr(getattr(m, 'properties', None), 'inputs') else f'{q}["{sock[x]}"]', 'v', ('v', hold, prop))
    return int(under.sum())


def apply(values, update=True):
    """Set the face to these values, everything else to zero. 'side' and 'up' turn the eyes."""
    h = bpy.data.objects[HOLD]; v = F.both(values)
    for n in F.names():
        h[n] = float(v.get(n, 0.))
    h['Look sideways'], h['Look up'] = float(v.get('side', 0.)), float(v.get('up', 0.)); h.update_tag()
    if update:
        bpy.context.view_layer.update()


def current():
    h = bpy.data.objects[HOLD]; o = {n: float(h[n]) for n in F.names()}; o['side'], o['up'] = float(h['Look sideways']), float(h['Look up']); return o


def quiet(arm=None, head='Head'):
    """Take the keyframes of the face away. The head goes back to where the pose had it."""
    a = bpy.data.objects[HOLD].animation_data
    if a:
        a.action = None
    if arm is not None and 'head_base' in arm:
        if arm.animation_data and arm.animation_data.action and arm.animation_data.action.name.startswith('Face, head'):
            arm.animation_data.action = None
        b = arm.pose.bones[head]; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = list(arm['head_base']); del arm['head_base']


def _new_action(ob, name):
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    ob.animation_data_create(); a = bpy.data.actions.new(name); ob.animation_data.action = a; return a


def key(take, start=1, arm=None, head='Head'):
    """Write a take as keyframes on HS_FACE, and the small movement of the head on its bone (not while a body animation runs)."""
    quiet(arm); h = bpy.data.objects[HOLD]; n = len(take['side']); _new_action(h, 'Face'); jobs = [(k, take.get(k)) for k in F.names()]+[('Look sideways', take['side']), ('Look up', take['up'])]
    for name, v in jobs:
        v = np.zeros(1) if v is None else np.asarray(v, float); step = np.abs(np.diff(v)) > 1e-4; path = f'["{name}"]'
        for i in np.flatnonzero(np.r_[True, step] | np.r_[step, True]):
            h[name] = float(v[i]); h.keyframe_insert(path, frame=start+int(i))
    if arm is not None and 'head' in take and not (arm.animation_data and arm.animation_data.action):
        from mathutils import Euler
        b = arm.pose.bones[head]; b.rotation_mode = 'QUATERNION'; base = b.rotation_quaternion.copy(); arm['head_base'] = list(base); _new_action(arm, 'Face, head'); r = np.radians(take['head'])
        for i in range(0, n, 2):
            b.rotation_quaternion = base@Euler((r[i, 0], r[i, 2], r[i, 1])).to_quaternion(); b.keyframe_insert('rotation_quaternion', frame=start+i)
    return n
