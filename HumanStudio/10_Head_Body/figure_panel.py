# SPDX-License-Identifier: GPL-2.0-or-later
"""Human Studio Figure: head size, neck length and views of the joined figure. The sliders are properties of the object HS_FIGURE and work
without this panel too. The body is on the tab Human Studio, the face on the tab Face Lab."""
import math

import bpy

SETS = {'FACE': ('FACE CAMERA AND LAMPS', 'HS_World', 'Standard', 'None', .72), 'FIGURE': ('FIGURE LAMPS', 'HS_Figure_World', 'AgX', 'AgX - Medium High Contrast', 0.)}
VIEWS = {'WHOLE': ('Whole figure', .87, 2.9), 'BUST': ('Head and shoulders', 1.50, 1.05), 'HEAD': ('Head', 1.60, .62), 'NECK': ('Neck', 1.49, .38)}


def control():
    return bpy.data.objects.get('HS_FIGURE')


def stage(scene, kind):
    """Lamps, world and colour setting of the face file, or the ones for the whole figure. The camera stays the one of Face Lab."""
    for k, (col, world, vt, look, ev) in SETS.items():
        for o in bpy.data.collections[col].objects if col in bpy.data.collections else ():
            if o.type == 'LIGHT':
                o.hide_render = o.hide_viewport = k != kind
        if k == kind:
            if world in bpy.data.worlds:
                scene.world = bpy.data.worlds[world]
            scene.view_settings.view_transform = vt; scene.view_settings.look = look; scene.view_settings.exposure = ev


class HSF_OT_view(bpy.types.Operator):
    bl_idname = 'hsf.view'; bl_label = 'View'; bl_description = 'Look at this part of the figure from the front'
    kind: bpy.props.StringProperty()

    def execute(self, ctx):
        _, z, dist = VIEWS[self.kind]; dz = control().matrix_world.translation.z if control() else 0.
        for a in ctx.window.screen.areas if ctx.window else ():
            if a.type == 'VIEW_3D':
                r = a.spaces.active.region_3d; r.view_perspective = 'PERSP'; r.view_rotation = (math.sqrt(.5), math.sqrt(.5), 0., 0.); r.view_location = (0., 0., z+dz); r.view_distance = dist
        return {'FINISHED'}


class HSF_OT_light(bpy.types.Operator):
    bl_idname = 'hsf.light'; bl_label = 'Light'; bl_description = 'Lamps and background for rendered views: the ones of the face file, or even light for the whole figure'; bl_options = {'REGISTER', 'UNDO'}
    kind: bpy.props.StringProperty()

    def execute(self, ctx):
        stage(ctx.scene, self.kind); return {'FINISHED'}


class HSF_OT_hair(bpy.types.Operator):
    bl_idname = 'hsf.hair'; bl_label = 'Hair'; bl_description = 'Show or hide the hair'; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        c = bpy.data.collections['HAIR']; c.hide_viewport = c.hide_render = not c.hide_render; return {'FINISHED'}


class HSF_OT_reset(bpy.types.Operator):
    bl_idname = 'hsf.reset'; bl_label = 'Reset head and neck'; bl_description = 'Head size, neck length and position back to the start values'; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        c = control()
        for k in ('Head_Size', 'Neck_Length', 'Head_Forward', 'Skin_Match'):
            c[k] = c.id_properties_ui(k).as_dict()['default']
        c.update_tag(); return {'FINISHED'}


class HSF_PT_main(bpy.types.Panel):
    bl_label = 'Figure'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Figure'

    @classmethod
    def poll(cls, ctx):
        return control() is not None

    def draw(self, ctx):
        l = self.layout; c = control(); q = l.column(align=True)
        for k, t in (('Head_Size', 'Head size'), ('Neck_Length', 'Neck length (mm)'), ('Head_Forward', 'Head forward (mm)'), ('Skin_Match', 'Body skin like the face')):
            q.prop(c, f'["{k}"]', text=t, slider=True)
        r = l.row(align=True); h = bpy.data.collections.get('HAIR'); r.operator('hsf.hair', icon='STRANDS', depress=bool(h and not h.hide_render)); r.operator('hsf.reset', text='Reset', icon='LOOP_BACK')
        g = l.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for k, v in VIEWS.items():
            g.operator('hsf.view', text=v[0]).kind = k
        r = l.row(align=True); r.label(text='Light for'); on = ctx.scene.world and ctx.scene.world.name == SETS['FIGURE'][1]
        for k, t in (('FACE', 'Face'), ('FIGURE', 'Figure')):
            r.operator('hsf.light', text=t, depress=bool(on) == (k == 'FIGURE')).kind = k
        l.label(text='Body: tab Human Studio', icon='INFO'); l.label(text='Face: tab Face Lab')


CLASSES = (HSF_OT_view, HSF_OT_light, HSF_OT_hair, HSF_OT_reset, HSF_PT_main)


def register():
    for k in CLASSES:
        old = getattr(bpy.types, k.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(k)


def unregister():
    for k in reversed(CLASSES):
        bpy.utils.unregister_class(k)


if __name__ == '__main__':
    register()
