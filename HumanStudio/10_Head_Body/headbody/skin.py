"""Skin colour across the joint. The face file already holds one plain tone per face (mixed and lightened by its own sliders). The body
takes that tone as its tint, and the neck piece fades from the face's skin to the body's skin, so both sides are the same at the rim.
Only the copies of the materials in the joined file change."""
import bpy
import numpy as np

PLAIN, LIGHT = 'Vector Math.017', 'Vector Math.037'              # in HS_Skin: sum of the plain tones, and lightness/warmth
CONTROL = 'HS_FIGURE'
ATTR = ('HS_Skin_Rest', 'HS_Skin_Masks', 'HS_Skin_Optics')


def _drivers(src, dst, a, b):
    """The drivers of node a (tree src) again on node b (tree dst)."""
    for f in list(src.animation_data.drivers) if src.animation_data else []:
        if f.data_path.startswith(f'nodes["{a.name}"]'):
            i = int(f.data_path.split('inputs[')[1].split(']')[0]); s = b.inputs[i]; vec = hasattr(s.default_value, '__len__'); n = s.driver_add('default_value', f.array_index) if vec else s.driver_add('default_value')
            n.driver.type = f.driver.type
            for v in f.driver.variables:
                w = n.driver.variables.new(); w.name = v.name; w.type = v.type; t, u = v.targets[0], w.targets[0]
                if v.type == 'SINGLE_PROP':
                    u.id_type = t.id_type
                u.id = t.id; u.data_path = t.data_path
            n.driver.expression = f.driver.expression
            if n.modifiers:
                n.modifiers.remove(n.modifiers[0])


def tone(src, dst, at=(-1400, 900)):
    """Rebuild the plain tone of the face in another material. Returns the socket."""
    done = {}
    def copy(n):
        if n.name in done:
            return done[n.name]
        c = dst.nodes.new(n.bl_idname); c.operation = n.operation; c.location = at[0]+180*(len(done) % 6), at[1]-160*(len(done)//6); c.label = 'Tone of the face'; done[n.name] = c
        for i, s in enumerate(n.inputs):
            if s.is_linked:
                l = s.links[0]; dst.links.new(copy(l.from_node).outputs[l.from_socket.name], c.inputs[i])
            elif hasattr(s, 'default_value'):
                c.inputs[i].default_value = s.default_value
        _drivers(src, dst, n, c); return c
    p, l = src.nodes[PLAIN], src.nodes[LIGHT]; a = copy(p); b = dst.nodes.new(l.bl_idname); b.operation = l.operation; b.label = 'Tone of the face'; b.location = at[0]+1200, at[1]; dst.links.new(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = l.inputs[1].default_value; _drivers(src, dst, l, b); return b.outputs[0]


def master(nt):
    return next(n for n in nt.nodes if n.type == 'GROUP' and 'Skin Tint' in n.inputs)


def tint(src, dst, control):
    """Skin Tint of the body group = own colour ... tone of the face, by the control `Skin_Match`."""
    g = master(dst); own = tuple(g.inputs['Skin Tint'].default_value); m = dst.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.label = 'Body skin follows the face'; m.location = g.location.x-220, g.location.y+260
    m.inputs[6].default_value = own; dst.links.new(tone(src, dst), m.inputs[7]); f = m.inputs[0].driver_add('default_value'); v = f.driver.variables.new(); v.name = 'x'; v.targets[0].id = control; v.targets[0].data_path = '["Skin_Match"]'; f.driver.expression = 'x'; dst.links.new(m.outputs[2], g.inputs['Skin Tint'])


def attributes(face_mesh, body_mesh, rim_ids, columns, weight, ids):
    """The body's skin data for the neck: every neck vertex takes what the rim has below it."""
    for name in ATTR:
        a = body_mesh.attributes[name]; w = 3 if a.data_type == 'FLOAT_VECTOR' else 4; key = 'vector' if w == 3 else 'color'; x = np.empty(len(body_mesh.vertices)*w, np.float32)
        if a.domain != 'POINT':
            raise ValueError(name)
        a.data.foreach_get(key, x); y = columns@x.reshape(-1, w)[rim_ids]; out = np.tile(y.mean(0), (len(face_mesh.vertices), 1)); out[ids] = y
        if name == 'HS_Skin_Rest':
            out[ids, 2] += weight
        b = face_mesh.attributes.new(name, a.data_type, 'POINT'); b.data.foreach_set(key, out.astype(np.float32).ravel())


def blend(face_mat, body_mat):
    """HS_Skin: face skin above, body skin at the rim, by the attribute HS_Neck."""
    nt, bt = face_mat.node_tree, body_mat.node_tree; ns, ls = nt.nodes, nt.links; out = next(n for n in ns if n.type == 'OUTPUT_MATERIAL'); old = out.inputs['Surface'].links[0].from_socket; g0 = master(bt)
    g = ns.new('ShaderNodeGroup'); g.node_tree = g0.node_tree; g.label = 'Body skin'; g.location = out.location.x-500, out.location.y-500
    for i, s in enumerate(g0.inputs):
        if not s.is_linked and hasattr(s, 'default_value'):
            g.inputs[i].default_value = s.default_value
        elif s.is_linked and s.name != 'Skin Tint':
            l = s.links[0]; k = ns.new(l.from_node.bl_idname); k.location = g.location.x-260, g.location.y-120*i
            if l.from_node.type == 'ATTRIBUTE':
                k.attribute_name = l.from_node.attribute_name
            ls.new(k.outputs[l.from_socket.name], g.inputs[i])
    at = ns.new('ShaderNodeAttribute'); at.attribute_name = 'HS_Neck'; r = ns.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; ls.new(at.outputs['Fac'], r.inputs[0]); r.inputs[1].default_value = .1; r.inputs[2].default_value = 1.
    m = ns.new('ShaderNodeMixShader'); ls.new(r.outputs[0], m.inputs[0]); ls.new(old, m.inputs[1]); ls.new(g.outputs[0], m.inputs[2]); ls.new(m.outputs[0], out.inputs['Surface'])
    at.location, r.location, m.location = (out.location.x-700, out.location.y+300), (out.location.x-450, out.location.y+300), (out.location.x-180, out.location.y+100); return g


def tint_same(nt, group, control, body_mat):
    """The body skin on the neck piece gets the same tint as the body itself."""
    own = tuple(next(n for n in body_mat.node_tree.nodes if n.label == 'Body skin follows the face').inputs[6].default_value); m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.location = group.location.x-220, group.location.y+260; m.inputs[6].default_value = own
    b = nt.nodes.new('ShaderNodeVectorMath'); l = nt.nodes[LIGHT]; b.operation = l.operation; b.label = 'Tone of the face'; b.location = m.location.x-200, m.location.y; nt.links.new(nt.nodes[PLAIN].outputs[0], b.inputs[0]); b.inputs[1].default_value = l.inputs[1].default_value; _drivers(nt, nt, l, b)
    nt.links.new(b.outputs[0], m.inputs[7]); f = m.inputs[0].driver_add('default_value'); v = f.driver.variables.new(); v.name = 'x'; v.targets[0].id = control; v.targets[0].data_path = '["Skin_Match"]'; f.driver.expression = 'x'; nt.links.new(m.outputs[2], group.inputs['Skin Tint'])
