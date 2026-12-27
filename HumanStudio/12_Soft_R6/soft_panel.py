"""Tab Body motion: how soft she is, how it moves, gravity, touch, sportswear. Lives as a text in HS_Character.blend and loads the package `soft` from the folder of the project.
A timer watches figure, pose and choices. When they rest, the soft tissue is worked out again: a pose at once, a movement bit by bit while it already plays."""
import sys
import time
from pathlib import Path

import bpy
import numpy as np

WAY = (('BRA', 'Sports bra', .11), ('NATURAL', 'Natural', 1.), ('SOFT', 'Very soft', 2.2))
# ready figures: (name, tissue sliders, body sliders). Everything not named here goes to zero
LOOKS = (('Model', dict(bust_lift=-.6), {}), ('Model, fuller', dict(bust=.38), {}),          # Lift 0 = hangs by its own weight
         ('Athletic curves', dict(bust=.42, body_muscle=.42, body_muscle_place=-.35, body_fat=-.1), dict(waist=-.2, glute_volume=.4)),
         ('Hourglass', dict(bust=.56, bust_close=.1, body_fat=.2, body_fat_place=-.7), dict(waist=-.35, pelvis_width=.18, glute_volume=.35)),
         ('Full curves', dict(bust=.8, body_fat=.6, body_fat_place=-.65), dict(waist=-.4, pelvis_width=.28, glute_volume=.45, thigh_circ=.1)))
_job, _note, _seen, _live, _last = [None, 0., ''], [''], [None, 0.], [0., None], [0.]


def pack():
    here = Path(bpy.path.abspath('//'))
    for p in (here.parent, here, here.parent.parent):
        if (p/'12_Soft_R6/soft/blend.py').is_file():
            for q in ('11_Rig_R5', '12_Soft_R6'):
                if str(p/q) not in sys.path:
                    sys.path.insert(0, str(p/q))
            sys.dont_write_bytecode = True; from rig import blend; from soft import blend as soft, moves; return blend, soft, moves
    raise ValueError('Folder 12_Soft_R6 not found next to this file')


def arm(): return bpy.data.objects.get('HS_Rig')
def cage(): return bpy.data.objects.get('HS_Soft')


def choice(q):
    return tuple(dict(chest=round(q.chest, 3), hips=round(q.hips, 3), limbs=round(q.limbs, 3), calm=round(q.calm, 3), gravity=float(q.gravity), touch=float(q.touch), muscles=float(q.muscles)).items())


def key(scene, B, X):
    """Everything the result depends on: figure, choices, skeleton, and the movement or the pose."""
    a = arm(); act = a.animation_data.action.name if a.animation_data and a.animation_data.action else ''; what = act if act else tuple(np.round(X.matrices(a, B.rig()), 4).ravel().tolist()); J = B.rig().now[0]; t = [tuple(round(float(x), 4) for r in o.matrix_world for x in r) for o in bpy.data.collections[X.TOUCH].all_objects if not o.hide_viewport and o.name != X.STOOL]
    return X.figure(scene), choice(scene.hs_soft), tuple(np.round(J, 4).ravel().tolist()), what, tuple(t), scene.hs_soft.stool and a.get('pose') == 'Sitting', act


def work():
    s = bpy.context.scene; c = cage()
    if c is None or arm() is None or bpy.context.screen is None:
        return 1.
    B, X, V = pack(); q = s.hs_soft
    if not q.on:
        if c.get('for') != 'off':
            X.rest(np.zeros((len(c.data.vertices), 3)), 'off'); X.hide(bpy.data.objects[X.STOOL], True)
        return .3
    if X.lab(s) is None or not hasattr(B.rig(), 'now'):
        return .5
    if q.live:
        return live(s, B, X)
    k = key(s, B, X); m = X.mark(k); now = time.perf_counter()
    if c.get('for') == m:
        _job[:] = [None, 0., '']; _seen[0] = m; return .12
    if m != _seen[0]:
        _seen[:] = [m, now]; _job[:] = [None, 0., '']; return .1
    if _job[0] is None:
        if now-_seen[1] < .45:                                      # the skeleton follows a slider after a quarter of a second
            return .1
        act = k[-1]
        if act in V.LENGTH:
            from rig import motion
            X.hide(bpy.data.objects[X.STOOL], True); _job[:] = [X.Loop(s, choice(q), B.rig(), V.MOVES.get(act, motion.walk), V.LENGTH[act]), 0., m]; _last[0] = now
        elif act:                                                   # a movement of the user: it is worked out on demand
            return .3
        else:
            pose(s, B, X, m); return .1
    j = _job[0]; _job[1] = j.go(min(1.2, max(.08, 1.5*(now-_last[0])))); _last[0] = time.perf_counter()      # about as much time as the drawing takes
    if _job[1] >= 1.:
        X.film(j.result(), 1, True, _job[2]); _job[:] = [None, 0., '']
    redraw(); return .01


def pose(s, B, X, m):
    q = s.hs_soft; a = arm(); R = B.rig(); M = X.matrices(a, R); S, g, t = X.ready(s, choice(q), R, M); X.sit(S, g, q.stool and a.get('pose') == 'Sitting'); S.colliders = X.things(float(g[:S.n][S.free, 2].min())) if q.touch else []; X.rest(S.settle(g, t), m)


def live(s, B, X):
    """She reacts at once to everything that moves her: a handle, a bone, a movement that plays."""
    q = s.hs_soft; a = arm(); R = B.rig(); now = time.perf_counter(); S, g, t = X.ready(s, choice(q), R, X.matrices(a, R)); S.colliders = X.things(float(g[:S.n][S.free, 2].min())) if q.touch else []; new = _live[1] is not S or S.x is None or now-_live[0] > 3.
    if new:
        S.start(g, t)
    n = 1 if new else max(1, min(3, round((now-_live[0])*30)))
    for i in range(n):
        d = S.step(g, t) if n == 1 or i == n-1 else S.step(S.goal+(g-S.goal)/(n-i), t)
    _live[:] = [now, S]; c = cage(); old = _live_last.get('d')
    if old is None or np.abs(d-old).max() > 2e-5 or c.data.shape_keys:
        X.rest(d, 'live'); _live_last['d'] = d.copy(); redraw()
    return .015


_live_last = {}


def tick():
    try:
        w = work(); _note[0] = _note[0] if w is None else ''; return w
    except Exception as e:                                          # a timer must not die, the panel shows the reason
        _job[:] = [None, 0., '']; _note[0] = str(e)[:90]; redraw(); return 1.5


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


class HSSoft(bpy.types.PropertyGroup):
    on: bpy.props.BoolProperty(name='Soft tissue', default=True, description='Chest, belly, hips, thighs, upper arms and calves follow movement, gravity and touch')
    chest: bpy.props.FloatProperty(name='Chest', default=1., min=.1, max=2.5, description='How softly the chest moves. 1 = natural, as measured on people without a bra. Small = held firmly')
    hips: bpy.props.FloatProperty(name='Hips and belly', default=1., min=.1, max=2.5, description='How softly hips, thighs and belly move')
    limbs: bpy.props.FloatProperty(name='Arms and calves', default=1., min=.1, max=2.5, description='How softly upper arms and calves move')
    calm: bpy.props.FloatProperty(name='Calms down', default=1., min=.4, max=3., description='Small: swings longer. Large: comes to rest quickly')
    gravity: bpy.props.BoolProperty(name='Gravity follows the pose', default=True, description='Leaning or lying, the soft parts sink the other way. Standing stays as approved')
    touch: bpy.props.BoolProperty(name='Touch', default=True, description='Hands, arms, legs, the floor and everything in the collection HS Touch press into the soft parts')
    muscles: bpy.props.BoolProperty(name='Muscles work', default=True, description='Biceps, thighs, calves and others swell a little when they work')
    stool: bpy.props.BoolProperty(name='Stool when sitting', default=True)
    live: bpy.props.BoolProperty(name='Live: pull her and watch', default=False, description='Reacts at once while you pull a handle or turn a bone. Needs more computing')


def _wear_get(self): o = bpy.data.objects.get('HS_Sportswear'); return bool(o and not o.hide_viewport)
def _wear_set(self, x): pack()[1].dressed(x)


class HSS_OT_way(bpy.types.Operator):
    bl_idname = 'hss.way'; bl_label = 'Chest'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Set the slider Chest'; way: bpy.props.StringProperty()

    def execute(self, ctx):
        ctx.scene.hs_soft.chest = next(v for k, _, v in WAY if k == self.way); return {'FINISHED'}


class HSS_OT_look(bpy.types.Operator):
    bl_idname = 'hss.look'; bl_label = 'Figure'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Set the sliders of body and tissue to this figure. Face, head and pose stay'; look: bpy.props.StringProperty()

    def execute(self, ctx):
        s = ctx.scene; X = pack()[1]; q = X.lab(s)
        if q is None:
            self.report({'WARNING'}, 'Press Connect in the tab Human Studio first'); return {'CANCELLED'}
        T, L, _ = q; _, t, b = next(x for x in LOOKS if x[0] == self.look)
        for k, v in L.slider_values(s).items():
            if abs(v-b.get(k, 0.)) > 1e-6:
                L._write_control(s.hs_body_lab, k, b.get(k, 0.))
        T.set_values(s, dict(t)); return {'FINISHED'}


class HSS_OT_mine(bpy.types.Operator):
    bl_idname = 'hss.mine'; bl_label = 'Work out this animation'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'For an animation of your own on this skeleton: goes through all pictures of the timeline once and stores the movement of the soft parts'

    def execute(self, ctx):
        s = ctx.scene; B, X, _ = pack(); a = arm(); R = B.rig(); q = s.hs_soft
        if X.lab(s) is None or not hasattr(R, 'now'):
            self.report({'WARNING'}, 'Press Connect in the tab Human Studio first'); return {'CANCELLED'}
        if ctx.screen and ctx.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        was, lo, hi, D, S, fps = s.frame_current, s.frame_start, s.frame_end, [], None, s.render.fps/s.render.fps_base; w = ctx.window_manager; w.progress_begin(lo, hi)
        for f in range(lo, hi+1):
            s.frame_set(f); T, g, t = X.ready(s, choice(q), R, X.matrices(a, R)); T.colliders = X.things(float(g[:T.n][T.free, 2].min())) if q.touch else []
            if S is None:
                S = T; S.settle(g, t); S.h = 1/120; S._factor(); S.v[:] = 0
            D.append(S.step(g, t, 1/fps, max(1, round(120/fps))).copy()); w.progress_update(f)
        w.progress_end(); X.film(D, lo, False, X.mark(key(s, B, X))); s.frame_set(was); return {'FINISHED'}


class HSS_PT_main(bpy.types.Panel):
    bl_label = 'Body motion'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Body motion'

    @classmethod
    def poll(cls, ctx):
        return cage() is not None and arm() is not None

    def draw(self, ctx):
        l = self.layout; s = ctx.scene; q = s.hs_soft; a = arm(); t = getattr(s, 'hs_tissue_r4', None); g = l.row(align=True)
        for n in ('Walk', 'Run', 'Jump', 'Turn'):
            g.operator('hsr.pose', text=n, icon='PLAY', depress=a.get('pose') == n).name = n
        g = l.row(align=True)
        for n in ('Standing', 'Leaning', 'Sitting'):
            g.operator('hsr.pose', text=n, depress=a.get('pose') == n).name = n
        if ctx.screen.is_animation_playing:
            l.operator('hsr.stop', icon='PAUSE')
        if _job[0] is not None:
            l.progress(factor=_job[1], text='Working out the movement')
        if t is not None and hasattr(t, 'bust'):
            b = l.box(); b.label(text='Ready figures'); r = b.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
            for n, _, _ in LOOKS:
                r.operator('hss.look', text=n).look = n
            b = l.box(); b.label(text='Chest: shape'); c = b.column(align=True)
            for k in ('bust', 'bust_lift', 'bust_close', 'breast_size'):
                c.prop(t, k, slider=True)
        b = l.box(); b.prop(q, 'on'); c = b.column(align=True); c.enabled = q.on; r = c.row(align=True)
        for k, n, v in WAY:
            r.operator('hss.way', text=n, depress=abs(q.chest-v) < .01).way = k
        for k in ('chest', 'hips', 'limbs', 'calm'):
            c.prop(q, k, slider=True)
        c = b.column(align=True); c.enabled = q.on
        for k in ('gravity', 'touch', 'muscles', 'stool', 'live'):
            c.prop(q, k)
        act = a.animation_data and a.animation_data.action
        if q.on and act and act.name not in ('Walk', 'Run', 'Jump', 'Turn'):
            b.operator('hss.mine', icon='FILE_REFRESH')
        r = l.row(align=True); r.prop(s, 'hs_wear'); m = bpy.data.materials.get('HS_Fabric')
        if m and s.hs_wear:
            r.prop(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'], 'default_value', text='')
        if _note[0]:
            l.label(text=_note[0], icon='ERROR')


CLASSES = (HSSoft, HSS_OT_way, HSS_OT_look, HSS_OT_mine, HSS_PT_main)


def register():
    for k in CLASSES:
        old = getattr(bpy.types, k.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(k)
    bpy.types.Scene.hs_soft = bpy.props.PointerProperty(type=HSSoft); bpy.types.Scene.hs_wear = bpy.props.BoolProperty(name='Sportswear', get=_wear_get, set=_wear_set, description='Plain top and shorts for working and for pictures')
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=2.)


def unregister():
    for k in reversed(CLASSES):
        bpy.utils.unregister_class(k)


if __name__ == '__main__':
    register()
