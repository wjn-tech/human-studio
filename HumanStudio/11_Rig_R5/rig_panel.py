"""Pose panel in the tab Figure: poses, walk, handles for hands and feet. The skeleton follows the sliders of Body Lab and Tissue Lab by itself.
Lives as a text in HS_Character.blend and loads the package `rig` from the folder of the project."""
import sys
from pathlib import Path

import bpy

ROWS = (('T-pose', 'A-pose'), ('Standing', 'Model'), ('Contrapposto', 'Hands on hips'), ('Hands up', 'Sitting'), ('Crouching', 'Leaning'), ('Lying', None))
MOVES = ('Walk', 'Run', 'Jump', 'Turn')
HANDLES = (('Left', 'Arm'), ('Right', 'Arm'), ('Left', 'Leg'), ('Right', 'Leg'))
_last, _seen, _note = [None], [None, 0], ['']


def pack():
    """The code in 11_Rig_R5/rig, found from the place of this file."""
    here = Path(bpy.path.abspath('//'))
    for p in (here, here/'11_Rig_R5', here.parent/'11_Rig_R5'):
        if (p/'rig/blend.py').is_file():
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
            sys.dont_write_bytecode = True; from rig import blend, motion; return blend, motion
    raise ValueError('Folder 11_Rig_R5 not found next to this file')


def more():
    """Movements and poses of stage R6, from the folder 12_Soft_R6 beside this one."""
    here = Path(bpy.path.abspath('//'))
    for p in (here.parent/'12_Soft_R6', here/'12_Soft_R6'):
        if (p/'soft/moves.py').is_file():
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
            from soft import moves; return moves
    return None


def arm():
    return bpy.data.objects.get('HS_Rig')


def lab(scene):
    """(Tissue Lab, Body Lab, model) when connected."""
    T = next((m for n, m in sys.modules.items() if n.rsplit('.', 1)[-1] == 'hs_tissue_lab' and hasattr(m, 'need')), None); q = T and hasattr(scene, 'hs_tissue_r4') and T.linked(scene)
    return (T, *q) if q else None


def state(scene):
    """Everything that moves joints."""
    q = lab(scene)
    if not q:
        return None
    T, L, _ = q; c = bpy.data.objects.get('HS_FIGURE'); f = bpy.data.objects.get('FACE_PANEL'); num = lambda o: tuple((k, round(float(o[k]), 5)) for k in o.keys() if isinstance(o[k], (int, float))) if o else (); t = {k: v for k, v in T.values(scene).items() if v}
    return tuple(sorted(L.slider_values(scene).items())), tuple(sorted(t.items())), num(c), num(f)


def follow(scene, force=False):
    """Fit the joints to the body of the sliders. A pose from the buttons is set again, a pose made by hand keeps its turns."""
    B, P = pack(); a = arm(); T, L, m = lab(scene); s = L.slider_values(scene); body = T.body_of(scene); v = m.deform(s, {'model_figure': scene.hs_tissue_r4.model_figure})[0]; R = B.rig(); R.body = m.deform(s, T.values(scene))[0]; same = _last[0] is not None and _last[0] == turns(a); B.fit(scene, body, bpy.data.objects['HS_Face'], v)
    if force or same:
        play(scene, a.get('pose', 'T-pose'))


def turns(a):
    return tuple(round(x, 4) for b in a.pose.bones if b.rotation_mode == 'QUATERNION' for x in b.rotation_quaternion)


def play(scene, name):
    B, P = pack(); a = arm()
    if not hasattr(B.rig(), 'now'):
        follow_first(scene)
    if 'head_base' in a:                                           # a talk still holds the head
        from rig import face_blend
        face_blend.quiet(a)
    X = more()
    if name in MOVES:
        n = X.LENGTH[name] if X else 32; B.key_walk(a, name, n, X.MOVES.get(name) if X else None); scene.frame_start, scene.frame_end = 1, n; scene.render.fps = 30; scene.frame_set(1)
    else:
        if a.animation_data:
            a.animation_data.action = None
        B.apply_pose(a, {**P.POSES, **(X.POSES if X else {})}[name])
    a['pose'] = name; bpy.context.view_layer.update(); _last[0] = turns(a)


def follow_first(scene):
    B, _ = pack(); T, L, m = lab(scene); s = L.slider_values(scene); B.rig().body = m.deform(s, T.values(scene))[0]; B.fit(scene, T.body_of(scene), bpy.data.objects['HS_Face'], m.deform(s, {'model_figure': scene.hs_tissue_r4.model_figure})[0])


def _watch():
    """Four times a second: when a slider has moved and rests again, the skeleton follows."""
    try:
        a = arm(); sc = bpy.context.scene
        if a is None or bpy.context.screen is None:
            return 1.
        s = state(sc)
        if s is None:
            return 1.
        if _seen[0] is None:
            _seen[:] = [s, 0]
            if not hasattr(pack()[0].rig(), 'now'):
                follow_first(sc); _last[0] = turns(a)
        elif s != _seen[0]:
            _seen[:] = [s, 1]
        elif _seen[1] == 1 and not bpy.context.screen.is_animation_playing:
            _seen[1] = 0; follow(sc); _note[0] = ''
    except Exception as e:                                        # a timer must not die, the panel shows the reason
        _note[0] = str(e)[:90]
    return .25


class HSR_OT_pose(bpy.types.Operator):
    bl_idname = 'hsr.pose'; bl_label = 'Pose'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Set this pose. Feet stay on the floor'; name: bpy.props.StringProperty()

    def execute(self, ctx):
        if not lab(ctx.scene):
            self.report({'WARNING'}, 'Press Connect in the tab Human Studio first'); return {'CANCELLED'}
        if ctx.screen and ctx.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        play(ctx.scene, self.name)
        if self.name in MOVES and ctx.screen and not bpy.app.background:
            bpy.ops.screen.animation_play()
        return {'FINISHED'}


class HSR_OT_stop(bpy.types.Operator):
    bl_idname = 'hsr.stop'; bl_label = 'Stop'; bl_description = 'Stop the movement at this moment'

    def execute(self, ctx):
        if ctx.screen and ctx.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        return {'FINISHED'}


class HSR_OT_handle(bpy.types.Operator):
    bl_idname = 'hsr.handle'; bl_label = 'Handle'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Pull hand or foot at a handle instead of turning the bones. The handle starts where hand or foot is now'; side: bpy.props.StringProperty(); kind: bpy.props.StringProperty()

    def execute(self, ctx):
        B, _ = pack(); h = bpy.data.objects['HS_POSE']; k = f'{self.side} {self.kind.lower()} by handle'; on = h[k] < .5; a = arm()
        if on:
            B.take_over(a, h, self.side, self.kind)
        else:
            P = a.pose.bones; keep = {n: P[self.side+n].matrix.copy() for n in B.IK[self.kind]}
        h[k] = float(on); h.update_tag(); a.data.collections['Controls'].is_visible = any(h[f'{s} {q.lower()} by handle'] > .5 for s, q in HANDLES); ctx.view_layer.update()
        if not on:                                                 # keep what the handle has done
            for n in B.IK[self.kind]:
                P[self.side+n].matrix = keep[n]; ctx.view_layer.update()
        return {'FINISHED'}


class HSR_OT_bones(bpy.types.Operator):
    bl_idname = 'hsr.bones'; bl_label = 'Bones'; bl_description = 'Show the skeleton and turn bones by hand (R), or go back'

    def execute(self, ctx):
        a = arm(); v = ctx.view_layer
        if a.hide_get() or ctx.mode != 'POSE':
            if ctx.mode != 'OBJECT':
                bpy.ops.object.mode_set(mode='OBJECT')
            a.hide_set(False); v.objects.active = a; bpy.ops.object.mode_set(mode='POSE')
        else:
            bpy.ops.object.mode_set(mode='OBJECT'); a.hide_set(True)
        return {'FINISHED'}


class HSR_PT_pose(bpy.types.Panel):
    bl_label = 'Pose'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Figure'; bl_order = 1

    @classmethod
    def poll(cls, ctx):
        return arm() is not None

    def draw(self, ctx):
        l = self.layout; a = arm(); h = bpy.data.objects.get('HS_POSE'); g = l.column(align=True)
        for r in ROWS:
            c = g.row(align=True)
            for n in r:
                if n:
                    c.operator('hsr.pose', text=n, depress=a.get('pose') == n).name = n
        g = l.row(align=True)
        for n in MOVES:
            g.operator('hsr.pose', text=n, icon='PLAY', depress=a.get('pose') == n).name = n
        if ctx.screen.is_animation_playing:
            l.operator('hsr.stop', icon='PAUSE')
        l.label(text='Pull at a handle'); g = l.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for s, k in HANDLES:
            o = g.operator('hsr.handle', text=f"{s} {'hand' if k == 'Arm' else 'foot'}", depress=h[f'{s} {k.lower()} by handle'] > .5); o.side, o.kind = s, k
        l.operator('hsr.bones', text='Bones: show and turn', icon='ARMATURE_DATA', depress=ctx.mode == 'POSE')
        if _note[0]:
            l.label(text=_note[0], icon='ERROR')


CLASSES = (HSR_OT_pose, HSR_OT_stop, HSR_OT_handle, HSR_OT_bones, HSR_PT_pose)


def register():
    for k in CLASSES:
        old = getattr(bpy.types, k.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(k)
    if not bpy.app.background and not bpy.app.timers.is_registered(_watch):
        bpy.app.timers.register(_watch, first_interval=1.5)


def unregister():
    for k in reversed(CLASSES):
        bpy.utils.unregister_class(k)


if __name__ == '__main__':
    register()
