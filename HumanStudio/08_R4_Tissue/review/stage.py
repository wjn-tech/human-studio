"""Review stage: opens the authoritative body master, applies body + tissue controls and renders with the project's own review
lighting and its opaque training coverage. The master file is never saved."""
import json

import os
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
from tissue import load                                                                     # noqa: E402
from tissue.layer import CORE                                                               # noqa: E402

MASTER = CORE.parent/'Female_Integrated_Master_V2.blend'


class Stage:
    def __init__(self, samples=24, clay=True):
        bpy.ops.wm.open_mainfile(filepath=str(MASTER), load_ui=False)
        self.m = load(); s = self.s = bpy.context.scene; man = json.loads((CORE/'canonical/manifest.json').read_text()); self.names = man['head_objects']
        self.body = s.objects[man['body_name']]; self.body.data = self.body.data.copy()
        with np.load(CORE/'canonical/nails.npz', allow_pickle=False) as d:
            self.nails = {str(n): tuple(d[f'{n}_{t}'] for t in ('tri', 'bary', 'rest')) for n in d['names']}
        self.rest = {n: s.objects[n].matrix_world.copy() for n in self.names}
        for o in s.objects:
            if o.type == 'MESH':
                o.hide_render = not (o == self.body or o.name in self.names or o.name in self.nails)
            if o.type == 'LIGHT':
                o.hide_render = True
        self._materials(clay); self._light(); self._camera(samples)

    # -- project coverage: opaque top and shorts, on rest coordinates -----------------------------------------------------
    def _materials(self, clay):
        self.skin = self.body.data.materials[0].copy(); nt = self.skin.node_tree; ns, ls = nt.nodes, nt.links; out = next(n for n in ns if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        orig = out.inputs['Surface'].links[0].from_socket; at = ns.new('ShaderNodeAttribute'); at.attribute_name = 'HS_Skin_Rest'; sep = ns.new('ShaderNodeSeparateXYZ'); ls.new(at.outputs['Vector'], sep.inputs[0])
        def ramp(a, lo, hi, x, y):
            n = ns.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHERSTEP'; ls.new(a, n.inputs[0])
            for i, v in enumerate((lo, hi, x, y)):
                n.inputs[i+1].default_value = v
            return n.outputs[0]
        def mul(a, c):
            n = ns.new('ShaderNodeMath'); n.operation = 'MULTIPLY'; ls.new(a, n.inputs[0]); ls.new(c, n.inputs[1]); return n.outputs[0]
        ab = ns.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; ls.new(sep.outputs['X'], ab.inputs[0])
        lo, hi, arm = ramp(sep.outputs['Z'], .755, .766, 0, 1), ramp(sep.outputs['Z'], 1.433, 1.441, 1, 0), ramp(ab.outputs[0], .275, .281, 1, 0)
        self._hem, self._sleeve = lo.node, arm.node; f = mul(mul(lo, hi), arm)
        def pbr(color, rough):
            p = ns.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough; return p.outputs[0]
        self.cloth = pbr((.150, .165, .190), .62); self.clay_out = pbr((.36, .355, .35), .55)
        mix = ns.new('ShaderNodeMixShader'); ls.new(f, mix.inputs[0]); ls.new(self.clay_out if clay else orig, mix.inputs[1]); ls.new(self.cloth, mix.inputs[2]); ls.new(mix.outputs[0], out.inputs['Surface'])
        self.body.data.materials[0] = self.skin
        self.clay = bpy.data.materials.new('Review clay'); self.clay.use_nodes = True; p = self.clay.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.36, .355, .35, 1); p.inputs['Roughness'].default_value = .55
        if clay:
            for o in self.s.objects:
                if o.type == 'MESH' and not o.hide_render and o != self.body:
                    o.data = o.data.copy()
                    for i in range(len(o.data.materials)):
                        o.data.materials[i] = self.clay
        h = self.heat = bpy.data.materials.new('Review field'); h.use_nodes = True; hn, hl = h.node_tree.nodes, h.node_tree.links; p = hn['Principled BSDF']; p.inputs['Roughness'].default_value = .75
        if 'Specular IOR Level' in p.inputs:
            p.inputs['Specular IOR Level'].default_value = .15
        c = hn.new('ShaderNodeVertexColor'); c.layer_name = 'HS_Field'; hl.new(c.outputs['Color'], p.inputs['Base Color']); hl.new(c.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .28

    def coverage(self, hem=.755, sleeve=.275):
        """Default: the project's coverage. Limb close-ups use shorter shorts and sleeves so that the edge does not cut the muscle."""
        for n, a in ((self._hem, hem), (self._sleeve, sleeve)):
            n.inputs[1].default_value = a; n.inputs[2].default_value = a+(.011 if n is self._hem else .006)
        return self

    def _light(self):
        w = bpy.data.worlds.new('Review world'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.30, .30, .30, 1); bg.inputs[1].default_value = .36; self.s.world = w; self.lights = {}
        for n, xyz, e, size in (('key', (-2.4, -3.8, 3.4), 975, 3.0), ('fill', (2.6, -3.2, 2.0), 520, 2.7), ('rim', (.4, 2.4, 2.8), 650, 2.4)):
            d = bpy.data.lights.new(n, 'AREA'); d.energy = e; d.shape = 'DISK'; d.size = size; o = bpy.data.objects.new(n, d); self.s.collection.objects.link(o); o.location = xyz; self._aim(o, (0, 0, .9)); self.lights[n] = o

    def light(self, mode, view=(0, -1, 0)):
        """'studio' = the project's review light. 'relief' = the same three lamps turned with the camera, key from high on one side, to show form."""
        L = self.lights; v = Vector(view).normalized()
        if mode == 'relief' and v.z > .5:                          # looking down on the arms: raking key across them
            q = dict(key=((-1.6, -2.2, 3.6), 520, .9), fill=((3., -1.5, 2.6), 90, 2.5), rim=((.8, 2.8, 2.4), 260, 1.4)); w = .22
        elif mode == 'studio':
            q = dict(key=((-2.4, -3.8, 3.4), 975, 3.), fill=((2.6, -3.2, 2.), 520, 2.7), rim=((.4, 2.4, 2.8), 650, 2.4)); w = .36
        else:
            r = Vector((0, 0, 1)).cross(v).normalized(); at = lambda a, b, c: tuple(r*a+v*b+Vector((0, 0, .9+c)))
            q = dict(key=(at(-3.3, 1.7, 1.9), 620, .9), fill=(at(3.4, 2.4, .2), 70, 2.5), rim=(at(2.4, -2.6, 1.6), 330, 1.4)); w = .22
        for n, (p, e, z) in q.items():
            L[n].location = p; L[n].data.energy = e; L[n].data.size = z; self._aim(L[n], (0, 0, .9 if mode == 'studio' else 1.0))
        self.s.world.node_tree.nodes['Background'].inputs[1].default_value = w

    @staticmethod
    def _aim(o, p):
        o.rotation_euler = (Vector(p)-o.location).to_track_quat('-Z', 'Y').to_euler()

    def _camera(self, samples):
        s = self.s; d = bpy.data.cameras.new('Review'); d.type = 'ORTHO'; self.cam = bpy.data.objects.new('Review', d); s.collection.objects.link(self.cam); s.camera = self.cam
        s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 4; s.render.threads_mode = 'FIXED'; s.render.threads = os.cpu_count() or 2; s.render.resolution_percentage = 100
        try:
            s.cycles.denoiser = 'OPENIMAGEDENOISE'
        except TypeError:
            s.cycles.use_denoising = False
        s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.render.image_settings.file_format = 'PNG'; s.render.use_persistent_data = True

    def state(self, sliders=None, tissue=None):
        """Body, nails and head parts exactly as Body Lab places them."""
        v, dz = self.m.deform(sliders or {}, tissue or {}); self.v = v; self.body.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); self.body.data.update(); d = v.astype(np.float32).astype(float)-self.m.base
        w = self.m.data.detail_weight(tissue or {})                 # fine definition, off unless the slider is up
        if w is not None and not hasattr(self, '_bump'):
            self._detail_nodes()
        if hasattr(self, '_bump'):
            a = self.body.data.attributes.get('HS_Definition') or self.body.data.attributes.new('HS_Definition', 'FLOAT', 'POINT'); a.data.foreach_set('value', (np.zeros(len(v)) if w is None else w).astype(np.float32))
        for n, (t, b, r) in self.nails.items():
            o = self.s.objects[n]; o.data.vertices.foreach_set('co', (r+np.sum(d[t]*b[..., None], axis=1)).astype(np.float32).ravel()); o.data.update()
        for n in self.names:
            o = self.s.objects[n]; q = self.rest[n].copy(); q[2][3] += dz; o.matrix_world = q
        return self

    def _detail_nodes(self):
        """The definition map as a bump on both review materials: height(mm) * weight per vertex. No vertex moves."""
        img = bpy.data.images.load(str(HERE/'data/detail/Definition_Height_R4_2.1001.png')); img.source = 'TILED'; img.colorspace_settings.name = 'Non-Color'
        for t in range(1002, 1012):
            img.tiles.new(t)
        img.filepath = str(HERE/'data/detail/Definition_Height_R4_2.<UDIM>.png'); nt = self.skin.node_tree; ns, ls = nt.nodes, nt.links; R = self.m.data.spec['detail']['range_mm']
        uv = ns.new('ShaderNodeUVMap'); uv.uv_map = 'Body_UV_v14'; tx = ns.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Cubic'; ls.new(uv.outputs[0], tx.inputs[0]); at = ns.new('ShaderNodeAttribute'); at.attribute_name = 'HS_Definition'
        def math(op, a, c):
            n = ns.new('ShaderNodeMath'); n.operation = op
            for i, q in enumerate((a, c)):
                if isinstance(q, (int, float)):
                    n.inputs[i].default_value = q
                else:
                    ls.new(q, n.inputs[i])
            return n.outputs[0]
        h = math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', tx.outputs[0], 32768/65535), 2*R*1e-3), at.outputs['Fac']); bp = ns.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = 1.; ls.new(h, bp.inputs['Height'])
        for n in ns:
            if n.type == 'BSDF_PRINCIPLED' and (n.outputs[0] in (self.cloth, self.clay_out)):
                ls.new(bp.outputs[0], n.inputs['Normal'])
        self._bump = bp

    def field(self, rgb=None):
        """Show per-vertex linear colours on the body, or None for the normal material."""
        me = self.body.data
        if rgb is None:
            me.materials[0] = self.skin; return self
        a = me.color_attributes.get('HS_Field') or me.color_attributes.new('HS_Field', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[rgb, np.ones(len(rgb))].astype(np.float32).ravel()); me.materials[0] = self.heat; return self

    def shot(self, path, view='front', center=(0, -.003, .85), height=1.90, size=(900, 900), light='studio'):
        D = dict(front=(0, -1, 0), back=(0, 1, 0), left=(1, 0, 0), right=(-1, 0, 0), front_left=(1, -1, 0), front_right=(-1, -1, 0), back_left=(1, 1, 0), above=(0, -.55, 1)); d = Vector(D.get(view, view) if isinstance(view, str) else view).normalized()
        self.light(light, d); s = self.s; s.render.resolution_x, s.render.resolution_y = size; self.cam.data.ortho_scale = height*max(size)/size[1]; c = Vector(center); self.cam.location = c+d*5; self._aim(self.cam, c)
        s.render.filepath = str(path); bpy.ops.render.render(write_still=True); return path
