"""Review stage for the joined figure: the body stage of R4 (project lighting, opaque training cover) with the R9 head on it, put together
by the same functions as the .blend. All pictures are renders of the real models."""
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE/'build'), str(HERE.parent/'08_R4_Tissue/review')]; sys.dont_write_bytecode = True
from stage import Stage                                                                    # noqa: E402
import build_join                                                                          # noqa: E402

EXTRA = ('HS_Hair', 'HS_Brows', 'HS_Lash', 'HS_EyeM', 'HS_Face2')


class Figure(Stage):
    def __init__(self, clay=True, samples=24, scale=build_join.J.HEAD_SIZE, refine=True, **k):
        super().__init__(samples=samples, clay=clay); self.O, self.A, self.c, self.col = build_join.prepare(self.s, np.asarray(self.m.base, float), self.m.tri, np.asarray(self.m.body_rim), self.body, self.names, scale, refine, **k)
        self.face = self.O['HS_Face']; self.panel = self.O['FACE_PANEL']; self.is_clay = clay
        q = importlib.util.spec_from_file_location('hs_face_lab', HERE.parent/'01_Face_R9/hs_face_lab.py'); self.lab = importlib.util.module_from_spec(q); q.loader.exec_module(self.lab)
        self.start = {k: self.panel[k] for k in self.panel.keys() if isinstance(self.panel[k], (int, float))}
        for o in self.O.values():
            if o.type == 'LIGHT':
                o.hide_render = True
            if clay and o.name.startswith(EXTRA):
                o.driver_remove('hide_render'); o.driver_remove('hide_viewport'); o.hide_render = o.hide_viewport = True
        if clay:
            for i in range(len(self.face.data.materials)):
                self.face.data.materials[i] = self.clay

    def state(self, sliders=None, tissue=None, follow=1.):
        """Body sliders and tissue controls; the face and the neck follow body fat like in the .blend."""
        t = dict(tissue or {}); t = {**t, 'head_follow': follow} if follow and t else t; super().state(sliders, t); self.c['Fat_Soft'], self.c['Fat_Heavy'] = map(float, self.m.data.neck_weights(t)); self.c.update_tag(); bpy.context.view_layer.update(); return self

    def head(self, **k):
        """Head_Size, Neck_Length, Head_Forward, Skin_Match"""
        for n in ('Head_Size', 'Neck_Length', 'Head_Forward', 'Skin_Match'):
            self.c[n] = float(k.get(n, self.c.id_properties_ui(n).as_dict()['default']))
        self.c.update_tag(); bpy.context.view_layer.update(); return self

    def person(self, who=None, **sliders):
        """A face by number (1..4, 0 = base), a starter character by name, or a dictionary of values, plus single sliders."""
        for k, x in self.start.items():
            self.panel[k] = x
        if isinstance(who, int):
            for i, n in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4')):
                self.panel['Preset_'+n] = float(i == who)
        elif isinstance(who, str):
            self.lab.load_character(json.loads(next((HERE.parent/'01_Face_R9/characters').glob(f'*{who}*.json')).read_text()))
        elif who:
            for k, x in who.items():
                if k in self.panel:
                    self.panel[k] = type(self.panel[k])(x)
        for k, x in sliders.items():
            self.panel[k] = type(self.panel[k])(x)
        self.panel.update_tag(); bpy.context.view_layer.update(); return self

    def hair(self, on):
        c = self.col['HAIR']; c.hide_viewport = c.hide_render = not on; return self

    def surface(self, level=2):
        """The joined head as it is shown: places in body space, triangles, corner normals per vertex, neck weight."""
        md = self.face.modifiers[0]; keep = md.levels; md.levels = level; dg = bpy.context.evaluated_depsgraph_get(); ev = self.face.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
        v = np.empty(n*3, np.float32); me.vertices.foreach_get('co', v); w = np.array(self.face.evaluated_get(dg).matrix_world); p = v.reshape(-1, 3).astype(float)@w[:3, :3].T+w[:3, 3]
        me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('vertices', t); q = np.empty(n*3, np.float32); me.vertices.foreach_get('normal', q); nk = np.zeros(n, np.float32)
        if 'HS_Neck' in me.attributes:
            me.attributes['HS_Neck'].data.foreach_get('value', nk)
        ev.to_mesh_clear(); md.levels = keep; q = q.reshape(-1, 3).astype(float)@w[:3, :3].T; return p, t.reshape(-1, 3), q/np.linalg.norm(q, axis=1, keepdims=True), nk
