"""The skin inside Blender: one group of controls, one group for the colour of skin, and the materials that use both. Works on a copy of the materials in the character file, the approved body file is not touched."""
from pathlib import Path

import bpy
import numpy as np

from . import optics, values as V

HERE = Path(__file__).resolve().parents[1]; DATA = HERE/'data'; CONTROL, GROUP, COLOUR, SURFACE = 'HS_SKIN', 'HS R7 | Controls', 'HS R7 | Colour of skin', 'HS R7 | Skin surface'
BODY = 'Body Canonical | P2.1 v14 Long Arc Toe Ends'; COOL, GOLD, REST = -1., 1., 'HS_Rest_Normal'; FOLD = 'HS_Fold'


class Net:
    """Short names for making nodes. A socket, a number or a colour can be put in everywhere."""
    def __init__(s, tree):
        s.t = tree; s.n = 0

    def new(s, kind, **kw):
        n = s.t.nodes.new(kind); n.location = 220*(s.n % 12)-1400, -190*(s.n//12); s.n += 1
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(s, sock, x):
        if x is None:
            return
        if hasattr(x, 'links') or isinstance(x, bpy.types.NodeSocket):
            s.t.links.new(x, sock)
        elif hasattr(sock.default_value, '__len__') and not hasattr(x, '__len__'):
            sock.default_value = [x]*len(sock.default_value)
        elif hasattr(x, '__len__') and len(sock.default_value) == 4 and len(x) == 3:
            sock.default_value = (*x, 1.)
        else:
            sock.default_value = x

    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            s.put(n.inputs[i], x)
        return n.outputs[0]

    add = lambda s, a, b, **k: s.math('ADD', a, b, **k)
    sub = lambda s, a, b, **k: s.math('SUBTRACT', a, b, **k)
    mul = lambda s, a, b, **k: s.math('MULTIPLY', a, b, **k)

    def mix(s, f, a, b, how='MIX', clamp=True):
        n = s.new('ShaderNodeMix', data_type='RGBA', blend_type=how, clamp_factor=clamp); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def lerp(s, f, a, b):
        n = s.new('ShaderNodeMix', data_type='FLOAT', clamp_factor=True); s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return n.outputs[0]

    def ramp(s, x, a, b, c=0., d=1., smooth=True):
        n = s.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR', clamp=True)
        for i, q in enumerate((x, a, b, c, d)):
            s.put(n.inputs[i], q)
        return n.outputs[0]

    def rgb(s, x):
        n = s.new('ShaderNodeSeparateColor'); s.put(n.inputs[0], x); return n.outputs

    def image(s, im, uv=None, interpolation='Linear'):
        n = s.new('ShaderNodeTexImage', image=im, interpolation=interpolation, extension='EXTEND'); s.put(n.inputs[0], uv); return n.outputs

    def attr(s, name):
        return s.new('ShaderNodeAttribute', attribute_name=name).outputs

    def use(s, group, **kw):
        n = s.new('ShaderNodeGroup', node_tree=bpy.data.node_groups[group])
        for k, x in kw.items():
            s.put(n.inputs[k.replace('_', ' ')], x)
        return n.outputs


def picture(name, colour=False, four=False):
    """Image from data/, packed into the file."""
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(str(DATA/name)); im.name = name
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    if four:
        im.alpha_mode = 'CHANNEL_PACKED'
    if not im.packed_file:
        im.pack()
    return im


def group(name, ins, outs):
    g = bpy.data.node_groups.get(name)
    if g:
        bpy.data.node_groups.remove(g)
    g = bpy.data.node_groups.new(name, 'ShaderNodeTree'); T = {'f': 'NodeSocketFloat', 'c': 'NodeSocketColor', 'v': 'NodeSocketVector', 's': 'NodeSocketShader'}
    for d, l in (('INPUT', ins), ('OUTPUT', outs)):
        for n, t, *x in l:
            q = g.interface.new_socket(n, in_out=d, socket_type=T[t])
            if x:
                q.default_value = x[0]
    N = Net(g); return g, N, N.new('NodeGroupInput').outputs, N.new('NodeGroupOutput').inputs


def control(scene, collection):
    """The object that holds every value. It can be animated, saved and copied like any object."""
    o = bpy.data.objects.get(CONTROL)
    if o is None:
        o = bpy.data.objects.new(CONTROL, None); collection.objects.link(o); o.empty_display_size = .02
    for k, (x, lo, hi, text, tip) in V.ALL.items():
        o[k] = [float(q) for q in x] if lo is None else float(x); u = o.id_properties_ui(k)
        if lo is None:
            u.update(subtype='COLOR', min=0., max=1., soft_min=0., soft_max=1., description=tip or text, default=[float(q) for q in x])
        else:
            u.update(min=lo, max=hi, soft_min=lo, soft_max=hi, description=tip or text, default=float(x))
        o.property_overridable_library_set(f'["{k}"]', True)
    return o


def controls(o):
    """All values as sockets, each driven by the control object."""
    g, N, _, out = group(GROUP, [], [(k, 'c' if v[1] is None else 'f') for k, v in V.ALL.items()])
    for k, v in V.ALL.items():
        n = N.new('ShaderNodeRGB' if v[1] is None else 'ShaderNodeValue', name=k, label=v[3]); s = n.outputs[0]
        for i in range(3 if v[1] is None else 1):
            f = s.driver_add('default_value', i) if v[1] is None else s.driver_add('default_value'); w = f.driver.variables.new(); w.name = 'x'; w.targets[0].id = o; w.targets[0].data_path = f'["{k}"][{i}]' if v[1] is None else f'["{k}"]'; f.driver.expression = 'x'
        if k == 'flush' and 'HS_FACE' in bpy.data.objects:          # laughing, anger and shyness bring blood to the face by themselves
            d = s.id_data.animation_data.drivers[-1].driver
            for a, id_, path in (('f', o, '["feel"]'), *((n, bpy.data.objects['HS_FACE'], f'["{q}"]') for n, q in FEEL)):
                w = d.variables.new(); w.name = a; w.targets[0].id = id_; w.targets[0].data_path = path
            d.expression = 'min(1,x+f*(.45*min(a,b)+.55*max(c,d)*(1-a)))'
        if v[1] is None:
            s.default_value = (*v[0], 1.)
        else:
            s.default_value = v[0]
        g.links.new(s, out[k])
    return g


def colour_group():
    """Melanin, blood and undertone to a colour, out of two tables. Read with Cubic: that way EEVEE takes the exact place in the table. Its usual filter mixes neighbours at a distance and gives white where nothing changes from pixel to pixel."""
    for name, w in (('HS_Skin_Table_cool.png', COOL), ('HS_Skin_Table_gold.png', GOLD)):
        if not (DATA/name).exists():
            write_table(DATA/name, w)
    g, N, i, o = group(COLOUR, [('Melanin', 'f', .16), ('Blood', 'f', .27), ('Warmth', 'f', .05)], [('Colour', 'c')])
    uv = N.new('ShaderNodeCombineXYZ'); N.put(uv.inputs[0], N.math('MINIMUM', N.math('MAXIMUM', i['Melanin'], 0.), 1.)); N.put(uv.inputs[1], N.math('MINIMUM', N.math('MAXIMUM', i['Blood'], 0.), 1.))
    a, b = (N.image(picture(n, True), uv.outputs[0], 'Cubic')[0] for n in ('HS_Skin_Table_cool.png', 'HS_Skin_Table_gold.png')); N.put(o['Colour'], N.mix(N.ramp(i['Warmth'], COOL, GOLD, smooth=False), a, b)); return g


def write_table(path, warm):
    """16 bit, so that the soft steps between two skins do not band."""
    x = optics.srgb(optics.table(warm)); im = bpy.data.images.new('t', optics.SIZE[0], optics.SIZE[1], float_buffer=True); im.colorspace_settings.name = 'Non-Color'; p = np.ones((optics.SIZE[1], optics.SIZE[0], 4), np.float32); p[..., :3] = x; im.pixels.foreach_set(p.ravel())
    s = bpy.data.scenes.new('t'); q = s.render.image_settings; q.file_format = 'PNG'; q.color_mode = 'RGB'; q.color_depth = '16'; s.view_settings.view_transform = 'Raw'; im.save_render(str(path), scene=s); bpy.data.scenes.remove(s); bpy.data.images.remove(im)


def surface_group():
    """How skin reflects: soft light from below, a broad sheen, a second thin sheen where it is oily."""
    g, N, i, o = group(SURFACE, [('Colour', 'c', (.6, .4, .3, 1.)), ('Roughness', 'f', .48), ('Oil', 'f', 0.), ('Normal', 'v'), ('Fine Normal', 'v'), ('Scatter', 'f', .75), ('Hollow', 'f', 0.), ('Fuzz', 'f', 0.)], [('Shader', 's')])
    p = N.new('ShaderNodeBsdfPrincipled'); p.subsurface_method = 'RANDOM_WALK'; q = p.inputs; N.put(q['Base Color'], i['Colour']); N.put(q['Roughness'], i['Roughness']); N.put(q['Normal'], i['Normal']); q['IOR'].default_value = 1.42; N.put(q['Specular IOR Level'], N.sub(.5, N.mul(i['Hollow'], .42))); N.put(q['Subsurface Weight'], i['Scatter']); q['Subsurface Radius'].default_value = (1., .36, .20); q['Subsurface Scale'].default_value = .0030
    N.put(q['Sheen Weight'], N.mul(i['Fuzz'], .16)); q['Sheen Roughness'].default_value = .34; q['Sheen Tint'].default_value = (1., .90, .80, 1.); N.put(q['Coat Weight'], N.mul(N.mul(i['Oil'], .42), N.sub(1., N.mul(i['Hollow'], .9)))); q['Coat Roughness'].default_value = .30; N.put(q['Coat Normal'], i['Fine Normal']); q['Coat IOR'].default_value = 1.4; g.links.new(p.outputs[0], o['Shader']); return g


def clear(m, keep=()):
    """Empty a material but for the nodes in keep and what feeds them."""
    nt = m.node_tree; stay = set(); stack = [nt.nodes[k] for k in keep if k in nt.nodes]
    while stack:
        n = stack.pop()
        if n.name in stay:
            continue
        stay.add(n.name)
        for s in n.inputs:
            stack += [l.from_node for l in s.links]
    if nt.animation_data:
        for f in list(nt.animation_data.drivers):
            if f.data_path.split('"')[1] not in stay:
                nt.animation_data.drivers.remove(f)
    for n in list(nt.nodes):
        if n.name not in stay:
            nt.nodes.remove(n)
    N = Net(nt); return N, N.new('ShaderNodeOutputMaterial').inputs['Surface']


def slope(N, colour):
    """Red and green of the relief are the slope. Blue holds something else, so it is replaced before the picture is read as a normal map."""
    c = N.rgb(colour); q = N.new('ShaderNodeCombineColor'); N.put(q.inputs[0], c[0]); N.put(q.inputs[1], c[1]); q.inputs[2].default_value = 1.; return q.outputs[0]


def grain(N, rest, strength, normal=None):
    """The fine net of lines that covers all skin, 40 mm of it, laid on from three sides in the place and direction the skin has at rest. So it bends and turns with every limb. Gives the bumped surface and the height, .5 in the middle."""
    p = N.new('ShaderNodeSeparateXYZ'); N.put(p.inputs[0], rest); q = N.new('ShaderNodeSeparateXYZ'); N.put(q.inputs[0], N.attr(REST)['Vector']); im = picture('Skin_Tile.png'); w = [N.math('POWER', N.math('ABSOLUTE', x), 5.) for x in q.outputs[:3]]; h, total = 0., N.add(N.add(w[0], w[1]), N.add(w[2], 1e-6))
    for k, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
        v = N.new('ShaderNodeCombineXYZ'); N.put(v.inputs[0], N.mul(p.outputs[i], 25.)); N.put(v.inputs[1], N.mul(p.outputs[j], 25.)); h = N.add(h, N.mul(w[k], N.new('ShaderNodeTexImage', image=im, extension='REPEAT').outputs[0])); N.t.links.new(v.outputs[0], h.node.inputs[1].links[0].from_node.inputs[1].links[0].from_node.inputs[0])
    h = N.math('DIVIDE', h, total); b = N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .00019; N.put(b.inputs['Strength'], strength); N.put(b.inputs['Height'], h); N.put(b.inputs['Normal'], normal); return b.outputs[0], h


def rest_normals(o):
    """The direction every point of the skin faces while she stands as she was modelled."""
    me = o.data; n = len(me.vertices); x = np.empty(n*3, np.float32); me.vertices.foreach_get('normal', x); a = me.attributes.get(REST) or me.attributes.new(REST, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', x)


def same_direction(face, body):
    """At the neck two meshes meet. Each works out its own directions there, so the grain would lie a little differently on both sides. The head takes over the directions of the body."""
    read = lambda o, k, w: (lambda a: (o.data.attributes[k].data.foreach_get('vector' if w == 3 else 'value', a), a.reshape(-1, w) if w > 1 else a)[1])(np.empty(len(o.data.vertices)*w, np.float32)); p, q, m, d, k = read(face, 'HS_Skin_Rest', 3), read(body, 'HS_Skin_Rest', 3), read(face, REST, 3).copy(), read(body, REST, 3), np.clip(read(face, 'HS_Neck', 1), 0, 1)
    for i in np.flatnonzero(k > 0):
        j = np.argmin(((q-p[i])**2).sum(1)); m[i] = (1-k[i])*m[i]+k[i]*d[j]; m[i] /= max(np.linalg.norm(m[i]), 1e-9)
    face.data.attributes[REST].data.foreach_set('vector', m.ravel())


JOINTS = [(f'{s}{f}{a}', w, wide) for s in ('Left', 'Right') for f in ('Index', 'Middle', 'Ring', 'Little') for a, w, wide in (('Proximal', .55, 6.), ('Intermediate', 1., 5.), ('Distal', .9, 3.6))]+[(f'{s}Thumb{a}', w, wide) for s in ('Left', 'Right') for a, w, wide in (('Proximal', .8, 6.), ('Distal', 1., 5.))]+[(f'{s}{a}', w, wide) for s in ('Left', 'Right') for a, w, wide in (('Hand', .8, 7.), ('LowerArm', .5, 15.), ('LowerLeg', .45, 20.))]


def joint_lines(o, rig):
    """Where the skin folds at a joint: how far a point lies from the joint along the bone in mm, and how much it folds there. The material draws the lines, so they stay sharp at every size."""
    me = o.data; n = len(me.vertices); v = np.empty(n*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)*1000.; s, w = np.zeros(n), np.zeros(n)
    for name, power, wide in JOINTS:
        b = rig.data.bones[name]; a = np.array(b.head_local)*1000.; d = np.array(b.tail_local)*1000.-a; long_ = np.linalg.norm(d); d /= long_; q = v-a; t = q@d; off = np.linalg.norm(q-t[:, None]*d, axis=1); k = np.exp(-(t/wide)**2)*power*(off < max(2.6*wide, 14.)); best = k > w; s[best], w[best] = t[best], k[best]
    x = np.zeros((n, 3), np.float32); x[:, 0], x[:, 1] = s, w; a = me.attributes.get(FOLD) or me.attributes.new(FOLD, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', x.ravel())


def marks(N, C, rest, scale, seed):
    """Small moles, scattered over the body. Every one has a rank, the slider lets them appear one after the other."""
    v = N.new('ShaderNodeVectorMath', operation='ADD'); N.put(v.inputs[0], rest); v.inputs[1].default_value = (seed, seed*.7, seed*1.3); o = N.new('ShaderNodeTexVoronoi'); o.inputs['Scale'].default_value = scale; N.put(o.inputs['Vector'], v.outputs[0]); c = N.rgb(o.outputs['Color']); size = N.lerp(N.mul(c[1], c[1]), .0006, .0019); d = N.math('DIVIDE', N.math('DIVIDE', o.outputs['Distance'], scale), size); return N.mul(N.ramp(d, 1.25, .55), N.mul(N.ramp(N.sub(N.mul(C['spots'], .75), c[0]), 0., .04), N.lerp(c[2], .35, 1.)))


def pressed(N, blood):
    """Pressed skin is pale, because the blood is pushed out. Afterwards it comes back and the place is red for a few seconds. The numbers come from soft/touch.py, without it they are 0."""
    q = N.new('ShaderNodeSeparateXYZ'); N.put(q.inputs[0], N.attr('HS_Press_Skin')['Vector']); return N.add(N.mul(blood, N.sub(1., N.mul(q.outputs[0], .58))), N.mul(q.outputs[1], .17))


def zones(N, C, face, region=None):
    """Melanin, blood and roughness of body skin from the approved masks of the body: R red places, G calm places, B palms and soles."""
    m = N.rgb(N.attr('HS_Skin_Masks')['Color']); rest = N.attr('HS_Skin_Rest')['Vector']; k = C['regions']
    a = N.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 95.; a.inputs['Detail'].default_value = 3.; b = N.new('ShaderNodeTexNoise'); b.inputs['Scale'].default_value = 420.; b.inputs['Detail'].default_value = 2.
    for n in (a, b):
        N.put(n.inputs['Vector'], rest)
    big, small = N.sub(a.outputs[0], .5), N.sub(b.outputs[0], .5); xyz = N.new('ShaderNodeSeparateXYZ'); N.put(xyz.inputs[0], rest)
    chest = N.mul(N.ramp(xyz.outputs[2], 1.27, 1.41), N.mul(N.ramp(xyz.outputs[1], .0, -.05), N.ramp(N.math('ABSOLUTE', xyz.outputs[0]), .16, .08)))          # where a flush shows below the neck
    blood = N.add(C['rosy'], N.add(N.mul(k, N.add(N.mul(m[0], .52), N.add(N.mul(m[2], .10), N.add(N.mul(big, .13), N.mul(small, .03))))), N.mul(C['flush'], N.add(N.mul(chest, .12), N.mul(N.ramp(xyz.outputs[2], 1.33, 1.46), .054))))); blood = pressed(N, blood); mel = N.add(C['tone'], N.mul(k, N.add(N.mul(m[1], .16), N.add(N.mul(m[2], N.add(-.02, N.mul(C['tone'], -.62))), N.add(N.mul(big, .04), N.mul(small, .018)))))); return mel, blood, rest


def body_skin(m, C_=None):
    """Body: colour from the shared controls. Fine structure stays the approved one, but it is now fixed to the skin and no longer to the room."""
    old = m.node_tree.nodes['HS_SKIN_MASTER'].node_tree if 'HS_SKIN_MASTER' in m.node_tree.nodes else bpy.data.node_groups['Human Studio Skin Master V1.0']; N, out = clear(m); C = N.use(GROUP); s = body_part(N, C, old); N.put(out, s)


def body_part(N, C, old):
    """Light inside the skin does not cross from one mesh to the next, so it fades out towards the ring where head and body meet."""
    mel, blood, rest = zones(N, C, False); q = N.new('ShaderNodeSeparateXYZ'); N.put(q.inputs[0], rest); z = q.outputs[2]
    opt = N.attr('HS_Skin_Optics')['Color']; m = N.rgb(N.attr('HS_Skin_Masks')['Color']); deep = N.new('ShaderNodeTexNoise'); deep.inputs['Scale'].default_value = 38.; N.put(deep.inputs['Vector'], rest); hill = N.new('ShaderNodeTexNoise'); hill.inputs['Scale'].default_value = 330.; hill.inputs['Detail'].default_value = 2.; N.put(hill.inputs['Vector'], rest)
    low = N.new('ShaderNodeBump'); low.inputs['Distance'].default_value = .00022; N.put(low.inputs['Strength'], N.mul(C['grain'], .55, clamp=True)); fold = N.new('ShaderNodeSeparateXYZ'); N.put(fold.inputs[0], N.attr(FOLD)['Vector']); wave = N.math('POWER', N.math('ABSOLUTE', N.math('COSINE', N.add(N.mul(fold.outputs[0], 1.45), N.mul(N.sub(deep.outputs[0], .5), 9.)))), 9.); crease = N.mul(wave, N.mul(fold.outputs[1], N.ramp(hill.outputs[0], .30, .62, .35, 1.)), clamp=True); N.put(low.inputs['Height'], N.sub(hill.outputs[0], N.mul(crease, .95))); fine, h = grain(N, rest, N.mul(C['grain'], N.add(N.lerp(deep.outputs[0], .30, 1.05), N.mul(m[0], .9)), clamp=True), low.outputs[0]); inside = N.mul(N.add(N.ramp(h, .42, .05), N.mul(crease, .9)), N.mul(C['grain'], .8), clamp=True)
    mel = N.add(mel, N.mul(marks(N, C, rest, 21., 3.1), .42)); blood = N.add(blood, N.mul(C['uneven'], N.add(N.mul(inside, .07), N.mul(N.sub(hill.outputs[0], .5), .16)))); col = N.use(COLOUR, Melanin=mel, Blood=blood, Warmth=C['warmth'])[0]; col = N.mix(N.mul(inside, .17), col, N.mix(1., col, (.62, .42, .36), 'MULTIPLY'))
    r = N.new('ShaderNodeGroup', node_tree=bpy.data.node_groups['HS 02 | Roughness Specular SSS']); N.put(r.inputs['Rest'], rest); N.put(r.inputs['Optics'], opt); N.put(r.inputs['Roughness Bias'], N.add(.075, N.mul(C['shine'], -.16)))
    return N.use(SURFACE, Colour=col, Roughness=r.outputs['Roughness'], Oil=N.mul(C['shine'], .28), Normal=fine, Fine_Normal=fine, Scatter=N.mul(N.ramp(z, 1.484, 1.440), .75), Hollow=inside, Fuzz=C['fuzz'])[0]


def face_skin(m, hair_nodes=('Hue/Saturation/Value', 'Math.003')):
    """Face: painted maps, makeup, expression lines (kept from R5), scalp under the hair (kept from R9), and at the rim of the neck exactly the skin of the body."""
    nt = m.node_tree; scalp = None if any(n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('Face_') for n in nt.nodes) else nt.nodes['Mix.004']; lines = nt.nodes['HS Lines bump']; keep = [scalp.inputs[7].links[0].from_node.name, scalp.inputs[0].links[0].from_node.name, 'HS Lines bump'] if scalp else [*hair_nodes, 'HS Lines bump']; nt.links.remove(lines.inputs['Normal'].links[0]); old = bpy.data.node_groups['Human Studio Skin Master V1.0']
    N, out = clear(m, keep); C = N.use(GROUP); lines = nt.nodes['HS Lines bump']; hair, fac = nt.nodes[keep[0]].outputs[0], nt.nodes[keep[1]].outputs[0]
    B = N.rgb(N.image(picture('Face_Blood.png'))[0]); K = N.rgb(N.image(picture('Face_Makeup.png'))[0]); G = N.rgb(N.image(picture('Face_Light.png'))[0]); dk = N.rgb(N.image(picture('Face_Dark.png'))[0]); dark = dk[0]; rel = N.image(picture('Face_Relief.png', False, True)); hollow = N.mul(N.rgb(rel[0])[2], N.mul(C['pores'], N.lerp(fac, 1., 0.)), clamp=True); k = C['regions']
    db, dm = N.sub(B[0], .5), N.sub(B[1], .5); neck = N.ramp(N.attr('HS_Neck')['Fac'], .1, 1.)
    uv = N.new('ShaderNodeUVMap'); spot = beauty(N, C, uv.outputs[0]); dot = N.mul(N.mul(N.ramp(B[2], N.sub(1.0, N.mul(C['freckles'], .80)), 1.05, smooth=False), N.ramp(C['freckles'], 0., .06)), N.sub(1., spot))          # the oldest ones are the darkest, all have soft edges
    blood = N.add(N.add(N.add(C['rosy'], N.mul(k, db)), N.mul(C['uneven'], N.mul(N.sub(rel[1], .5), .95))), N.mul(C['flush'], N.mul(dk[1], .34))); blood = pressed(N, blood); mel = N.add(N.add(C['tone'], N.mul(k, dm)), N.mul(dot, N.lerp(C['tone'], .46, .16))); mel = N.add(mel, N.mul(spot, .62)); mel = N.add(mel, N.mul(N.ramp(dk[2], N.sub(1.02, C['spots']), N.sub(1.22, C['spots']), smooth=False), .50)); col = N.use(COLOUR, Melanin=mel, Blood=blood, Warmth=C['warmth'])[0]
    col = N.mix(N.mul(C['contour'], N.mul(G[0], .62)), col, N.mix(1., col, (.60, .44, .36), 'MULTIPLY')); deep = N.ramp(C['tone'], .45, .95)
    col = N.mix(N.mul(C['blush'], N.mul(K[0], .52)), col, N.mix(.55, C['blush_colour'], N.mix(1., col, C['blush_colour'], 'MULTIPLY'))); col = N.mix(N.mul(C['shadow'], N.mul(N.math('POWER', K[1], .62), .95)), col, N.mix(deep, C['shadow_colour'], N.mix(.35, C['shadow_colour'], col))); col = N.mix(N.mul(C['liner'], N.mul(K[2], .62)), col, C['liner_colour'])
    col = N.mix(N.mul(under_brow(N), N.mul(N.sub(1., N.mul(C['tone'], .5)), .50)), col, N.mix(.5, C['brow'], N.mix(1., col, C['brow'], 'MULTIPLY')))
    col = N.mix(N.mul(C['glow'], N.mul(G[1], .22)), col, N.mix(.6, (1., .90, .80), col, 'SCREEN')); col = N.mix(dark, col, N.mix(1., col, (.16, .055, .045), 'MULTIPLY')); col = N.mix(N.mul(hollow, .13), col, N.mix(1., col, (.50, .29, .24), 'MULTIPLY')); col = N.mix(fac, col, hair)
    rough = N.add(N.add(.565, N.mul(C['shine'], -.17)), N.add(N.mul(G[2], N.mul(C['shine'], -.13)), N.add(N.mul(hollow, .10), N.mul(N.mul(C['glow'], G[1]), -.10)))); rough = N.lerp(fac, rough, .55)
    bump = N.new('ShaderNodeNormalMap', uv_map='UVMap'); N.put(bump.inputs['Strength'], N.mul(C['pores'], N.lerp(fac, 1.9, 0.))); N.put(bump.inputs['Color'], slope(N, rel[0])); fine, _ = grain(N, N.attr('HS_Skin_Rest')['Vector'], N.mul(C['grain'], N.lerp(fac, N.lerp(K[1], .34, .12), 0.)), bump.outputs[0]); nt.links.new(fine, lines.inputs['Normal']); steady(nt, C)
    oil = N.add(N.mul(C['shine'], N.add(.30, N.mul(G[2], .75))), N.mul(C['glow'], N.mul(G[1], .85))); face = N.use(SURFACE, Colour=col, Roughness=rough, Oil=N.lerp(fac, oil, 0.), Normal=lines.outputs[0], Fine_Normal=lines.outputs[0], Scatter=N.sub(.75, N.mul(N.ramp(K[1], .0, .45), .70)), Hollow=hollow, Fuzz=N.mul(C['fuzz'], N.sub(1., K[1])))[0]          # a lid is thin and the eyeball lies right behind it
    mx = N.new('ShaderNodeMixShader'); N.put(mx.inputs[0], neck); nt.links.new(face, mx.inputs[1]); nt.links.new(body_part(N, C, old), mx.inputs[2]); N.put(out, mx.outputs[0])


def under_brow(N):
    """The shade that belongs to the brow shape that is visible. The rule is the one R9 uses to show its brow pieces."""
    im = N.image(picture('Face_Brow.png', False, True)); ch = [*N.rgb(im[0])[:3], im[1]]; total = 0.
    for k, x in enumerate(ch, 1):
        v = N.new('ShaderNodeValue', label=f'Brow shape {k}'); f = v.outputs[0].driver_add('default_value').driver; others = ' and '.join(f'p{k}>=p{j}' for j in range(1, 5) if j != k)
        for n, p in [(f'p{j}', f'Preset_Face{j}') for j in range(1, 5)]+[('x', 'Part_Look')]:
            w = f.variables.new(); w.name = n; w.targets[0].id = bpy.data.objects['FACE_PANEL']; w.targets[0].data_path = f'["{p}"]'
        f.expression = f'({others} if x<.5 else abs(x-{k})<.5{" or x>4.5" if k == 1 else ""})*1.'; total = N.add(total, N.mul(x, v.outputs[0]))
    return total


def steady(nt, C):
    """Fine lines: the expression lines get a part that stays."""
    for n in [n for n in nt.nodes if n.type == 'VALUE' and n.name.startswith('HS Lines ') and not any(l.to_node.name.startswith('HS Stay') for l in n.outputs[0].links)]:
        a = nt.nodes.new('ShaderNodeMath'); a.name = 'HS Stay'; a.operation = 'MAXIMUM'; to = [l.to_socket for l in n.outputs[0].links]; q = nt.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = .42 if 'smile' in n.name else .30; nt.links.new(C['lines'], q.inputs[0]); nt.links.new(n.outputs[0], a.inputs[0]); nt.links.new(q.outputs[0], a.inputs[1])
        for s in to:
            nt.links.new(a.outputs[0], s)


def beauty(N, C, uv):
    """One round spot anywhere on the face. x, y: half widths of the face from the bridge of the nose."""
    s = N.new('ShaderNodeSeparateXYZ'); N.put(s.inputs[0], uv); dx = N.sub(s.outputs[0], N.add(.5, N.mul(C['mark_x'], .155))); dy = N.sub(s.outputs[1], N.add(.655, N.mul(C['mark_y'], .155))); d = N.math('SQRT', N.add(N.mul(dx, dx), N.mul(dy, dy))); return N.mul(N.ramp(d, .0046, .0024), C['mark'])


def lips(m):
    N, out = clear(m); C = N.use(GROUP); B = N.rgb(N.image(picture('Face_Blood.png'))[0]); K = N.rgb(N.image(picture('Face_Makeup.png'))[0]); rel = N.image(picture('Face_Relief.png', False, True)); hollow = N.rgb(rel[0])[2]; k = C['regions']; edge, inside = K[0], N.sub(1., K[1])
    blood = N.lerp(edge, N.add(C['rosy'], .13), N.add(C['lip_blood'], N.add(N.mul(k, N.sub(B[0], .5)), N.add(N.mul(inside, .10), N.mul(C['flush'], .10))))); mel = N.add(N.lerp(edge, C['tone'], N.add(N.mul(C['tone'], .80), .055)), N.sub(B[1], .5)); col = N.use(COLOUR, Melanin=mel, Blood=blood, Warmth=N.sub(N.mul(C['warmth'], .25), .75))[0]
    paint = N.mix(.18, C['lipstick_colour'], N.mix(1., C['lipstick_colour'], col, 'MULTIPLY')); col = N.mix(N.mul(C['lipstick'], N.lerp(C['lipstick'], N.mul(edge, .92), N.add(.35, N.mul(edge, .60)))), col, paint); col = N.mix(N.mul(inside, .35), col, N.mix(1., col, (.55, .38, .38), 'MULTIPLY'))
    col = N.mix(N.mul(hollow, .40), col, N.mix(1., col, (.52, .34, .34), 'MULTIPLY')); b, b2 = (N.new('ShaderNodeNormalMap', uv_map='UVMap') for _ in range(2)); b.inputs['Strength'].default_value = 1.5; N.put(b2.inputs['Strength'], N.lerp(C['gloss'], 1.2, .55)); sl = slope(N, rel[0]); N.put(b.inputs['Color'], sl); N.put(b2.inputs['Color'], sl)
    s = N.use(SURFACE, Colour=col, Roughness=N.add(.50, N.mul(C['gloss'], -.24)), Oil=N.add(.10, N.mul(C['gloss'], 2.0)), Normal=b.outputs[0], Fine_Normal=b2.outputs[0], Scatter=.55, Hollow=N.mul(hollow, .7)); N.put(out, s[0])


def eyes(iris, sclera, tear):
    N, out = clear(iris); C = N.use(GROUP); E = N.rgb(N.image(picture('Eye_Iris.png'))[0]); f = N.mul(E[0], N.add(.55, N.mul(C['iris_light'], 1.7))); col = N.mix(E[1], C['iris'], C['iris_inner']); v = N.new('ShaderNodeVectorMath', operation='SCALE'); N.put(v.inputs[0], col); N.put(v.inputs['Scale'], f); col = N.mix(N.mul(E[2], N.add(.35, N.mul(C['iris_ring'], .62))), v.outputs[0], (.010, .009, .012))
    p = N.new('ShaderNodeBsdfPrincipled'); N.put(p.inputs['Base Color'], col); p.inputs['Roughness'].default_value = .55; p.inputs['Specular IOR Level'].default_value = .0; N.put(out, p.outputs[0])
    N, out = clear(sclera); C = N.use(GROUP); im = N.image(picture('Eye_White.png', True, True)); r = N.mix(N.mul(im[1], N.mul(C['veins'], 1.1)), im[0], (.52, .10, .075)); p = N.new('ShaderNodeBsdfPrincipled'); q = p.inputs; N.put(q['Base Color'], r); q['Roughness'].default_value = .22; q['Specular IOR Level'].default_value = .5; q['Subsurface Weight'].default_value = .35; q['Subsurface Radius'].default_value = (1., .5, .35); q['Subsurface Scale'].default_value = .0018; q['Coat Weight'].default_value = .5; q['Coat Roughness'].default_value = .05; N.put(out, p.outputs[0])
    N, out = clear(tear); C = N.use(GROUP); col = N.use(COLOUR, Melanin=N.mul(C['tone'], .5), Blood=.60, Warmth=-1.)[0]; N.put(out, N.use(SURFACE, Colour=col, Roughness=.28, Oil=1.2, Scatter=.6)[0])


# pieces of the eye makeup mesh, in the order they were made: upper shadow, lower shadow, crease, shade of the lid on the eyeball, wet edge of the lower lid, line
PART = ('upper', 'lower', 'crease', 'shade', 'rim', 'line')


def eye_makeup(objects):
    """The painted pieces around the eye stay as they were shaped for every face. They get a number each, and the material chooses the colour."""
    for o in objects:
        me = o.data; n = len(me.vertices); e = np.empty(len(me.edges)*2, int); me.edges.foreach_get('vertices', e); p = np.arange(n)
        def top(i):
            while p[i] != i:
                p[i] = p[p[i]]; i = p[i]
            return i
        for a, b in e.reshape(-1, 2):
            a, b = top(a), top(b)
            if a != b:
                p[a] = b
        r = np.array([top(i) for i in range(n)]); v = np.empty(n*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); part = np.zeros(n, np.float32)
        for k in np.unique(r):
            q = r == k; size = q.sum(); part[q] = {342: 0, 336: 3, 164: 4, 400: 5}[size] if size != 238 else (1 if v[q, 2].mean() < -.0025 else 2)
        a = me.attributes.get('part') or me.attributes.new('part', 'FLOAT', 'POINT'); a.data.foreach_set('value', part)
        if 'col' in me.color_attributes:                              # the grey Shape view shows these: same grey as the head, only the line dark
            c = me.color_attributes['col']; k = part if c.domain == 'POINT' else part[np.array([l.vertex_index for l in me.loops])]; g = np.where(k == 5, .05, .353)[:, None]*[1, 1, 1, 0]+[0, 0, 0, 1]; c.data.foreach_set('color', g.astype(np.float32).ravel())
    m = objects[0].data.materials[0]; N, out = clear(m); C = N.use(GROUP); part = N.attr('part')['Fac']; a = N.attr('a')['Fac']; geo = N.use(COLOUR, Melanin=N.mul(C['tone'], .5), Blood=.56, Warmth=-1.)[0]
    is_ = lambda i: N.math('COMPARE', part, float(i), .4); shade = N.mix(N.mul(C['liner'], .30), C['shadow_colour'], C['liner_colour']); col = N.mix(is_(3), shade, (.055, .030, .026)); col = N.mix(is_(4), col, geo); col = N.mix(is_(5), col, C['liner_colour'])
    soft = N.add(is_(0), N.add(is_(1), is_(2))); f = N.add(N.mul(soft, N.mul(C['shadow'], N.lerp(is_(1), .95, .62))), N.add(is_(3), N.add(is_(4), N.mul(is_(5), C['liner'])))); d = N.new('ShaderNodeBsdfPrincipled'); N.put(d.inputs['Base Color'], col); N.put(d.inputs['Roughness'], N.lerp(is_(4), .5, .14)); t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); N.put(x.inputs[0], N.mul(a, f, clamp=True)); m.node_tree.links.new(t.outputs[0], x.inputs[1]); m.node_tree.links.new(d.outputs[0], x.inputs[2]); N.put(out, x.outputs[0])


def hairs(m, name):
    """Brows and lashes."""
    N, out = clear(m); C = N.use(GROUP); p = N.new('ShaderNodeBsdfPrincipled'); N.put(p.inputs['Base Color'], C[name]); p.inputs['Roughness'].default_value = .5 if name == 'brow' else .38; p.inputs['Specular IOR Level'].default_value = .35; N.put(out, p.outputs[0])


def nail(m, edge):
    N, out = clear(m); C = N.use(GROUP); bed = N.use(COLOUR, Melanin=N.mul(C['tone'], .28), Blood=.20 if edge else N.add(.36, N.mul(C['rosy'], .3)), Warmth=0.)[0]; bed = N.mix(.55 if edge else .22, bed, (.80, .72, .66)); p = N.new('ShaderNodeBsdfPrincipled'); N.put(p.inputs['Base Color'], N.mix(C['nails'], bed, C['nail_colour'])); N.put(p.inputs['Roughness'], N.lerp(C['nails'], .36, .20)); N.put(p.inputs['Coat Weight'], N.mul(C['nails'], .8)); p.inputs['Coat Roughness'].default_value = .06; p.inputs['Subsurface Weight'].default_value = .2; p.inputs['Subsurface Scale'].default_value = .001; N.put(out, p.outputs[0])


FEEL = (('a', 'mouthSmileLeft'), ('b', 'cheekSquintLeft'), ('c', 'noseSneerLeft'), ('d', 'browDownLeft'))
GONE = ('skin4_warm.jpg', 'skin8_Face', 'skin9_Face', 'Lids_Face', 'head_bump.png', 'eye8.png')


def build(scene, collection):
    """Put the skin on the character that is open. Returns the control object."""
    o = control(scene, collection); controls(o); colour_group(); surface_group(); M = bpy.data.materials; O = bpy.data.objects
    for n in ('HS_Face', BODY):
        rest_normals(O[n])
    same_direction(O['HS_Face'], O[BODY])
    joint_lines(O[BODY], O['HS_Rig'])
    face_skin(M['HS_Skin']); body_skin(M['HS_Skin_Body']); lips(M['HS_Lips']); eyes(M['HS_Iris'], M['HS_Sclera'], M['HS_TearDuct']); eye_makeup([O[f'HS_EyeMakeup_Face{k}'] for k in range(1, 5)])
    for k in range(1, 5):
        hairs(M[f'HS_Brows_Face{k}'], 'brow'); hairs(M[f'HS_Lashes_Face{k}'], 'lash')
    for m in list(M):
        if m.name.startswith('Nail |') and m.users:
            nail(m, 'free edge' in m.name)
    for im in list(bpy.data.images):                                # the maps with colours from the reference pictures leave the file
        if im.name.startswith(GONE) and im.users == 0:
            bpy.data.images.remove(im)
    return o


def thumbs():
    """Small pictures for the buttons: the looks, and the faces and characters of Face Lab with the new skin."""
    for f in sorted((DATA/'thumbs').glob('*.png')):
        old = bpy.data.images.get(f.stem)
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.load(str(f)); im.name = f.stem; im.pack(); im.use_fake_user = True


def put(d, o=None):
    """Set values. Colours are three numbers."""
    o = o or bpy.data.objects[CONTROL]
    for k, x in V.check(d).items():
        o[k] = [float(q) for q in x] if V.ALL[k][1] is None else float(x)
    o.update_tag()


def get(o=None):
    o = o or bpy.data.objects[CONTROL]; return {k: (tuple(o[k]) if v[1] is None else float(o[k])) for k, v in V.ALL.items()}
