"""Tab Skin: skin tone, makeup, eyes. Lives as a text in HS_Character.blend and loads the package `skin` from the folder of the project.
Every value sits on the object HS_SKIN and drives the materials of face and body, so it can be animated and undone like anything else."""
import json
import sys
from pathlib import Path

import bpy
import bpy.utils.previews
from bpy_extras.io_utils import ExportHelper, ImportHelper

_pictures = [None]
SHORT = {'Soft glam': 'Glam', 'Sun kissed': 'Sunny', 'Porcelain': 'Pale', 'Bare skin': 'Bare'}          # the panel is narrow


def pack():
    here = Path(bpy.path.abspath('//'))
    for p in (here.parent, here, here.parent.parent):
        if (p/'13_Skin_R7/skin/blend.py').is_file():
            if str(p/'13_Skin_R7') not in sys.path:
                sys.path.insert(0, str(p/'13_Skin_R7'))
            sys.dont_write_bytecode = True; from skin import blend, values; return blend, values
    raise ValueError('Folder 13_Skin_R7 not found next to this file')


def box(): return bpy.data.objects.get('HS_SKIN')


def icon(name, colour=None):
    """A picture out of the file, or a small field of one colour."""
    if _pictures[0] is None:
        _pictures[0] = bpy.utils.previews.new()
    q = _pictures[0]
    if name not in q:
        if colour is not None:
            f = lambda x: 12.92*x if x <= .0031308 else 1.055*x**(1/2.4)-.055; n = 32; p = q.new(name); p.icon_size = (n, n); c = [f(min(max(x, 0.), 1.)) for x in colour]; px = []
            for y in range(n):
                for x in range(n):
                    d = max(abs(x-15.5), abs(y-15.5)); px += [*c, 1.] if d < 13.5 else [0., 0., 0., 0.]
            p.icon_pixels_float = px
        else:
            im = bpy.data.images.get(name)
            if im is None:
                return 0
            p = q.new(name); p.image_size = im.size[:]; p.image_pixels_float = im.pixels[:]
    return q[name].icon_id


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


class HSK_OT_look(bpy.types.Operator):
    bl_idname = 'hsk.look'; bl_label = 'Look'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Put on this look. With Makeup only, skin tone and eye colour stay. Freckles, moles and the beauty mark always stay as they are'; look: bpy.props.StringProperty()

    def execute(self, ctx):
        K, V = pack(); d = V.look(self.look)
        if ctx.scene.hs_skin.only:
            d = {k: x for k, x in d.items() if k not in V.KEEP}
        K.put(d); redraw(); return {'FINISHED'}


class HSK_OT_colour(bpy.types.Operator):
    bl_idname = 'hsk.colour'; bl_label = 'Colour'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Use this colour'; what: bpy.props.StringProperty(); name: bpy.props.StringProperty()

    def execute(self, ctx):
        K, V = pack(); w, n = self.what, self.name
        if w == 'tone':
            d = dict(zip(('tone', 'warmth', 'rosy'), V.TONES[n]))
        elif w == 'iris':
            d = dict(zip(('iris', 'iris_inner'), V.IRIS[n]))
        elif w == 'mark':
            now = K.get(); d = dict(mark=0.) if n == 'None' else dict(mark=max(now['mark'], .8), mark_x=V.MARKS[n][0]*(-1. if now['mark_x'] < 0 else 1.), mark_y=V.MARKS[n][1])
        elif w in ('freckles', 'spots'):
            d = {w: V.AMOUNT[n]}
        else:
            d = {w: dict(lipstick_colour=V.LIPS, nail_colour=V.LIPS, shadow_colour=V.SHADOWS, brow=V.HAIRS)[w][n]}; s = dict(lipstick_colour=('lipstick', .7), nail_colour=('nails', 1.), shadow_colour=('shadow', .5)).get(w)
            if s and K.get()[s[0]] < .1:                            # a colour that nobody would see
                d[s[0]] = s[1]
        K.put(d); redraw(); return {'FINISHED'}


class HSK_OT_chance(bpy.types.Operator):
    bl_idname = 'hsk.chance'; bl_label = 'Random look'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'A new look whose colours fit together. With Makeup only, the person stays'

    def execute(self, ctx):
        K, V = pack(); q = ctx.scene.hs_skin; d = V.chance(q.seed, not q.only); q.seed += 1; K.put({k: x for k, x in d.items() if not q.only or k not in V.KEEP}); redraw(); return {'FINISHED'}


class HSK_OT_save(bpy.types.Operator, ExportHelper):
    bl_idname = 'hsk.save'; bl_label = 'Save look'; bl_description = 'Write all values to a small text file'; filename_ext = '.json'; filter_glob: bpy.props.StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, ctx):
        K, V = pack(); Path(self.filepath).write_text(V.dumps(K.get())); self.report({'INFO'}, 'Look saved'); return {'FINISHED'}


class HSK_OT_load(bpy.types.Operator, ImportHelper):
    bl_idname = 'hsk.load'; bl_label = 'Load look'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Read a saved look'; filter_glob: bpy.props.StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, ctx):
        K, V = pack()
        try:
            d = V.check(json.loads(Path(self.filepath).read_text())['values'])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            self.report({'ERROR'}, f'This is not a saved look: {str(e)[:60]}'); return {'CANCELLED'}
        K.put(d); redraw(); return {'FINISHED'}


class HSK_OT_view(bpy.types.Operator):
    bl_idname = 'hsk.view'; bl_label = 'Show'; bl_description = 'How the view draws her. Colours are only visible in the preview and in the picture'; kind: bpy.props.StringProperty()

    def execute(self, ctx):
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == 'VIEW_3D':
                    s = a.spaces.active.shading; s.type = self.kind
                    if self.kind == 'MATERIAL':
                        s.studio_light = 'forest.exr'; s.studiolight_intensity = 1.15; s.studiolight_background_alpha = 0.; s.use_scene_lights = False; s.use_scene_world = False
        return {'FINISHED'}


class HSSkin(bpy.types.PropertyGroup):
    only: bpy.props.BoolProperty(name='Makeup only', default=False, description='Looks and random looks leave skin tone, eyes and brows alone')
    seed: bpy.props.IntProperty(name='Number', default=1, min=1, description='The same number gives the same random look')


class Side:
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Skin'

    @classmethod
    def poll(cls, ctx): return box() is not None


def rows(l, names, V):
    c = l.column(align=True)
    for k in names:
        c.prop(box(), f'["{k}"]', text=V.ALL[k][3], slider=V.ALL[k][1] is not None)


def chips(l, what, table, shade, columns=8):
    g = l.grid_flow(row_major=True, columns=columns, even_columns=True, align=True)
    for n, x in table.items():
        q = g.operator('hsk.colour', text='', icon_value=icon(f'{what} {n}', shade(x))); q.what = what; q.name = n


class HSK_PT_main(Side, bpy.types.Panel):
    bl_label = 'Skin and makeup'

    def draw(self, ctx):
        l = self.layout; K, V = pack(); r = l.row(align=True); now = next((a.spaces.active.shading.type for a in ctx.screen.areas if a.type == 'VIEW_3D'), '')
        for k, t in (('SOLID', 'Shape'), ('MATERIAL', 'Colours'), ('RENDERED', 'Picture')):
            r.operator('hsk.view', text=t, depress=now == k).kind = k
        if hasattr(bpy.types, 'HSF_OT_view'):
            r.separator(); r.operator('hsf.view', text='', icon='VIEWZOOM').kind = 'HEAD'
        g = l.grid_flow(row_major=True, columns=5, even_columns=True, align=True)
        for n in V.LOOKS:
            c = g.column(align=True); i = icon('HS_Look_'+n)
            if i:
                c.template_icon(icon_value=i, scale=3.4)
            c.operator('hsk.look', text=SHORT.get(n, n)).look = n
        q = ctx.scene.hs_skin; r = l.row(align=True); r.prop(q, 'only', toggle=True, icon='BRUSH_DATA'); r.operator('hsk.chance', icon='FILE_REFRESH'); r.prop(q, 'seed', text=''); r = l.row(align=True); r.operator('hsk.save', icon='EXPORT'); r.operator('hsk.load', icon='IMPORT')


class HSK_PT_skin(Side, bpy.types.Panel):
    bl_label = 'Skin'; bl_parent_id = 'HSK_PT_main'

    def draw(self, ctx):
        l = self.layout; K, V = pack(); from skin import optics as P; chips(l, 'tone', V.TONES, lambda x: tuple(float(q) for q in P.colour(P.melanin(x[0]), P.blood(x[2]), x[1]))); rows(l, [k for k in V.SKIN if k not in V.OWN], V)


class HSK_PT_eyes(Side, bpy.types.Panel):
    bl_label = 'Eyes and brows'; bl_parent_id = 'HSK_PT_main'

    def draw(self, ctx):
        l = self.layout; K, V = pack(); chips(l, 'iris', V.IRIS, lambda x: tuple(min(1.6*q, 1.) for q in x[0])); rows(l, ('iris', 'iris_inner', 'iris_light', 'iris_ring', 'veins'), V); chips(l, 'brow', V.HAIRS, lambda x: x, 6); rows(l, ('brow', 'lash'), V)


class HSK_PT_makeup(Side, bpy.types.Panel):
    bl_label = 'Makeup'; bl_parent_id = 'HSK_PT_main'

    def draw(self, ctx):
        l = self.layout; K, V = pack(); b = l.box(); b.label(text='Lips'); chips(b, 'lipstick_colour', V.LIPS, lambda x: x); rows(b, ('lipstick', 'lipstick_colour', 'gloss', 'lip_blood'), V)
        b = l.box(); b.label(text='Eyes'); chips(b, 'shadow_colour', V.SHADOWS, lambda x: x); rows(b, ('shadow', 'shadow_colour', 'liner', 'liner_colour'), V); b.label(text='Brow and line shapes: tab Face Lab, Look')
        b = l.box(); b.label(text='Face'); rows(b, ('blush', 'blush_colour', 'contour', 'glow'), V)


class HSK_PT_more(Side, bpy.types.Panel):
    bl_label = 'Freckles, moles, beauty mark'; bl_parent_id = 'HSK_PT_main'; bl_options = {'DEFAULT_CLOSED'}

    def draw(self, ctx):
        l = self.layout; K, V = pack()
        for k in ('freckles', 'spots'):
            l.label(text=V.ALL[k][3]); g = l.row(align=True)
            for n in V.AMOUNT:
                q = g.operator('hsk.colour', text=n, depress=abs(box()[k]-V.AMOUNT[n]) < 1e-3); q.what = k; q.name = n
            rows(l, (k,), V)
        l.label(text='Beauty mark'); g = l.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        for n in ('None', *V.MARKS):
            q = g.operator('hsk.colour', text=n); q.what = 'mark'; q.name = n
        rows(l, ('mark', 'mark_x', 'mark_y'), V)


class HSK_PT_nails(Side, bpy.types.Panel):
    bl_label = 'Nails'; bl_parent_id = 'HSK_PT_main'; bl_options = {'DEFAULT_CLOSED'}

    def draw(self, ctx):
        l = self.layout; K, V = pack(); chips(l, 'nail_colour', V.LIPS, lambda x: x); rows(l, ('nails', 'nail_colour'), V)


CLASSES = (HSSkin, HSK_OT_look, HSK_OT_colour, HSK_OT_chance, HSK_OT_save, HSK_OT_load, HSK_OT_view, HSK_PT_main, HSK_PT_skin, HSK_PT_eyes, HSK_PT_makeup, HSK_PT_more, HSK_PT_nails)


def register():
    for c in CLASSES:
        old = getattr(bpy.types, c.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(c)
    bpy.types.Scene.hs_skin = bpy.props.PointerProperty(type=HSSkin)


def unregister():
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    del bpy.types.Scene.hs_skin
    if _pictures[0] is not None:
        bpy.utils.previews.remove(_pictures[0]); _pictures[0] = None


if __name__ == '__main__':
    register()
