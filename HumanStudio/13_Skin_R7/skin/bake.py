"""The skin for a game engine: Blender's materials turned into pictures and colours per point. Head: colour, roughness and normal picture. Body: colour picture; its pores are computed from the place on the skin and finer than such a picture, an engine adds them with a repeating detail map. Eyes: two small pictures. Eye makeup: colours per point.
Everything is what the materials show, no light and no shadow is baked in."""
import bpy
import numpy as np

from . import blend as K


def _flat(m, what):
    """A copy of a material that glows with one of its own values ('Colour', 'Roughness') or keeps only its surface direction ('Normal')."""
    m = m.copy(); nt = m.node_tree
    for n in list(nt.nodes):
        skin = n.type == 'GROUP' and n.node_tree and n.node_tree.name == K.SURFACE
        if not skin and n.type != 'BSDF_PRINCIPLED':
            continue
        name = {'Colour': 'Colour' if skin else 'Base Color', 'Roughness': 'Roughness', 'Normal': 'Normal'}[what]; s = n.inputs[name]; e = nt.nodes.new('ShaderNodeBsdfDiffuse' if what == 'Normal' else 'ShaderNodeEmission'); t = e.inputs['Normal' if what == 'Normal' else 'Color']
        if s.links:
            nt.links.new(s.links[0].from_socket, t)
        elif what != 'Normal':
            v = s.default_value; t.default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1.)
        for l in list(n.outputs[0].links):
            nt.links.new(e.outputs[0], l.to_socket)
    return m


def _run(scene, o, how, samples, **kw):
    """One bake of one object in Cycles."""
    r = scene.render; old = r.engine, scene.cycles.samples; r.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = samples
    for q in scene.objects:
        q.select_set(False)
    o.hide_render = False; o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=how, use_clear=True, margin=kw.pop('margin', 32), **kw); r.engine, scene.cycles.samples = old


def pictures(scene, o, slots, name, size, what=('Colour', 'Roughness', 'Normal'), samples=4):
    """Bake the faces of o that use one of the slots into square pictures. o is a copy that may be spoiled."""
    old = list(o.data.materials); out = {}; mi = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', mi)
    if not np.isin(mi, slots).all():                                  # a second mesh with only these faces, so nothing else draws over the picture
        import bmesh
        b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index not in slots], context='FACES'); me = o.data.copy(); b.to_mesh(me); b.free(); c = bpy.data.objects.new(o.name+' part', me); scene.collection.objects.link(c); o = c
    dummy = bpy.data.materials.new('dummy'); dummy.use_nodes = True; n = dummy.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.new('dummy', 8, 8); dummy.node_tree.nodes.active = n
    for i in range(len(old)):                                         # Blender empties the active picture of every material on the mesh, used or not
        if i not in slots:
            o.data.materials[i] = dummy
    for w in what:
        im = bpy.data.images.new(f'{name}_{w}', size, size, alpha=False, float_buffer=False); im.colorspace_settings.name = 'sRGB' if w == 'Colour' else 'Non-Color'; made = []
        for i in slots:
            m = _flat(old[i], w); n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; o.data.materials[i] = m; made.append(m)
        _run(scene, o, 'NORMAL' if w == 'Normal' else 'EMIT', samples, target='IMAGE_TEXTURES'); out[w] = im
        for i, m in zip(slots, made):
            o.data.materials[i] = old[i]; bpy.data.materials.remove(m)
    return out


def points(scene, o, alpha=None):
    """Colour of every corner of o (linear, RGBA). alpha: name of the mix shader input that hides the piece, for the eye makeup."""
    me = o.data; old = list(me.materials); a = me.color_attributes.new('BakeOut', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = a; out = np.ones((len(me.loops), 4), np.float32)
    def go(ms, k):
        for i, m in enumerate(ms):
            me.materials[i] = m
        _run(scene, o, 'EMIT', 4, target='VERTEX_COLORS'); x = np.empty(len(me.loops)*4, np.float32); me.color_attributes['BakeOut'].data.foreach_get('color', x); out[:, k] = x.reshape(-1, 4)[:, :len(k)]
    if alpha:                                                         # transparent shader and coloured shader, mixed by one number
        def one(m, number):
            m = m.copy(); nt = m.node_tree; mx = next(n for n in nt.nodes if n.type == 'MIX_SHADER'); e = nt.nodes.new('ShaderNodeEmission'); src = mx.inputs[0] if number else mx.inputs[2].links[0].from_node.inputs['Base Color']; nt.links.new(src.links[0].from_socket, e.inputs[0]); nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); return m
        go([one(m, False) for m in old], [0, 1, 2]); go([one(m, True) for m in old], [3])
    else:
        go([_flat(m, 'Colour') for m in old], [0, 1, 2])
    for i, m in enumerate(old):
        me.materials[i] = m
    me.color_attributes.remove(me.color_attributes['BakeOut']); return out


def material(name, pictures=None, colour=None, roughness=.5, corners=False, blend=False, folder=None, quality=92):
    """A plain material that glTF understands."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF'].inputs; p['Roughness'].default_value = roughness; p['Metallic'].default_value = 0.; L = nt.links.new
    if colour is not None:
        p['Base Color'].default_value = (*colour[:3], 1.)
        if len(colour) > 3:
            p['Alpha'].default_value = colour[3]
    if corners:
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; L(a.outputs['Color'], p['Base Color'])
        if blend:
            L(a.outputs['Alpha'], p['Alpha'])
    for w, im in (pictures or {}).items():
        im = _store(im, folder, quality); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        if w == 'Colour':
            L(t.outputs[0], p['Base Color'])
        elif w == 'Roughness':
            s = nt.nodes.new('ShaderNodeSeparateColor'); L(t.outputs[0], s.inputs[0]); L(s.outputs['Green'], p['Roughness'])
        else:
            n = nt.nodes.new('ShaderNodeNormalMap'); L(t.outputs[0], n.inputs['Color']); L(n.outputs[0], p['Normal'])
    if blend:
        m.surface_render_method = 'BLENDED'
    return m


def _store(im, folder, quality):
    """As JPEG, that keeps a GLB small."""
    from pathlib import Path
    f = str(Path(folder)/(im.name+'.jpg')); s = bpy.context.scene; q = s.render.image_settings; old = q.file_format, q.quality; im.file_format = 'JPEG'; im.filepath_raw = f; im.save(quality=quality); q.file_format, q.quality = old; n = im.name; c = im.colorspace_settings.name; bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = n; im.colorspace_settings.name = c; return im
