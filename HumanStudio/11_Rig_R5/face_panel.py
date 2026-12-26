"""Tab Expression: ready expressions, strength, eyes that live or look at you, speech, every single movement of the face.
Lives as a text in HS_Character.blend and loads the package `rig` from the folder of the project."""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

_now = {'from': None, 'to': None, 't0': 0., 'eye': [0., 0.], 'idle': None, 'i0': 0., 'name': 'Neutral', 'last': None}; EASE = .32
PARTS = (('Brows', ('brow',)), ('Eyes', ('eyeBlink', 'eyeWide', 'eyeSquint')), ('Cheeks and nose', ('cheek', 'nose')), ('Mouth', ('mouth',)), ('Jaw and tongue', ('jaw', 'tongue', 'HS_tongue')))


def pack():
    """The code in 11_Rig_R5/rig, found from the place of this file."""
    here = Path(bpy.path.abspath('//'))
    for p in (here, here/'11_Rig_R5', here.parent/'11_Rig_R5'):
        if (p/'rig/face.py').is_file():
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
            sys.dont_write_bytecode = True; from rig import face, face_blend, face_motion; return face, face_blend, face_motion
    raise ValueError('Folder 11_Rig_R5 not found next to this file')


def hold(): return bpy.data.objects.get('HS_FACE')
def arm(): return bpy.data.objects.get('HS_Rig')
def nice(n): return ''.join(' '+c.lower() if c.isupper() else c for c in n.replace('HS_', '')).strip().capitalize()


def values(name, strength):
    F, B, M = pack(); return M.expression(name, strength)


def go(target, soft=True):
    """Move the face to these values. With a window it takes a third of a second."""
    F, B, M = pack(); target = F.both(target)
    if bpy.app.background or not soft:
        _now['to'] = None; B.apply(target); return
    hold()['target'] = json.dumps(target); _now.update({'from': B.current(), 'to': target, 't0': time.perf_counter()}); start()      # 'target' is for undo: the step is stored before the face has moved


def start():
    if not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=.01)


def viewer(ctx):
    """Place of the viewer: the camera when it is looked through, else the eye of the 3D view."""
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                r = a.spaces.active.region_3d
                if r.view_perspective == 'CAMERA' and w.scene.camera:
                    return w.scene.camera.matrix_world.translation.copy()
                m = r.view_matrix.inverted(); return m.translation.copy() if r.view_perspective == 'PERSP' else m.translation+m.to_3x3().col[2]*10.
    return None


def aim(p):
    """Gaze in degrees that looks at the point p from where the head is now."""
    a = arm(); b = a.pose.bones; mid = (b['LeftEye'].head+b['RightEye'].head)/2; turn = b['Head'].matrix.to_3x3()@a.data.bones['Head'].matrix_local.to_3x3().inverted(); d = turn.inverted()@(a.matrix_world.inverted()@p-mid); s, u = np.degrees(np.arctan2(d.x, -d.y)), np.degrees(np.arctan2(d.z, np.hypot(d.x, d.y)))
    return (0., 0.) if abs(s) > 75 else (float(np.clip(s, -26, 26)), float(np.clip(u, -18, 15)))


def tick():
    """Runs only while the face moves by itself or on its way to an expression."""
    try:
        h = hold(); sc = bpy.context.scene
        if h is None or bpy.context.screen is None:
            return None
        F, B, M = pack(); q = sc.hs_expression; t = time.perf_counter(); busy = False; v = None
        if bpy.context.screen.is_animation_playing:
            return .2
        if _now['to'] is not None:
            x = min((t-_now['t0'])/EASE, 1.); x = x*x*(3-2*x); a, b = _now['from'], _now['to']; v = {k: a.get(k, 0.)*(1-x)+b.get(k, 0.)*x for k in {*a, *b}}; busy = x < 1.
            if not busy:
                _now['to'] = None
                if 'target' in h:
                    del h['target']
        if q.eyes != 'STILL':
            busy = True; v = v if v is not None else dict(_now['last'] or B.current()); e = _now['eye']
            if _now['idle'] is None:
                _now['idle'] = M.alive(600, int(t) % 997); _now['i0'] = t
            i = int((t-_now['i0'])*M.FPS) % 600; base = v if _now['to'] is not None else values(_now['name'], q.strength); A = _now['idle']; c = (base.get('side', 0.), base.get('up', 0.))
            if q.eyes == 'ME':
                p = viewer(bpy.context); c = aim(p) if p else c
            e[0] += (c[0]-e[0])*.45; e[1] += (c[1]-e[1])*.45; m = 1. if q.eyes == 'ALIVE' else .35; v['side'], v['up'] = e[0]+m*float(A['side'][i]), e[1]+m*float(A['up'][i])
            for n in ('eyeBlinkLeft', 'eyeBlinkRight'):
                v[n] = max(base.get(n, 0.), float(A[n][i]))
        if v is None:
            return None
        if v != _now['last']:
            B.apply(v, update=False); _now['last'] = v
            for w in bpy.context.window_manager.windows:
                for r in w.screen.areas:
                    if r.type == 'VIEW_3D':
                        r.tag_redraw()
        return .033 if busy else None
    except Exception as e:                                        # a timer must not die silently
        bpy.context.scene.hs_expression.note = str(e)[:90]; return None


def _strength(self, ctx):
    if _now['name'] in pack()[2].EXPRESSIONS:
        _now['to'] = None; pack()[1].apply(values(_now['name'], self.strength), update=False); _now['last'] = None; start()


def _eyes(self, ctx):
    F, B, M = pack(); c = B.current(); _now.update({'eye': [c['side'], c['up']], 'idle': None, 'last': None})
    if self.eyes == 'STILL':
        go(values(_now['name'], self.strength))
    else:
        start()


def _fast(self, ctx):
    for m in bpy.data.objects['HS_Face'].modifiers:
        if m.type == 'SUBSURF':
            m.show_viewport = not self.fast


class HSEState(bpy.types.PropertyGroup):
    strength: bpy.props.FloatProperty(name='Strength', default=1., min=0., max=1.3, soft_max=1., update=_strength, description='Strength of the ready expression')
    eyes: bpy.props.EnumProperty(name='Eyes', items=[('STILL', 'Still', 'The eyes do what the sliders say'), ('ALIVE', 'Alive', 'Blinks and small eye movements by themselves'), ('ME', 'Look at me', 'The eyes follow you while you turn the view')], default='STILL', update=_eyes)
    sentence: bpy.props.StringProperty(name='Sentence', default='Hello! Nice to meet you.', description='English text for the mouth to speak, without sound')
    split: bpy.props.BoolProperty(name='Left and right', default=False, description='Show every movement for each side')
    fast: bpy.props.BoolProperty(name='Fast preview', default=False, update=_fast, description='No smoothing of the head in the 3D view. Helps on computers without a graphics card')
    note: bpy.props.StringProperty()
    show: bpy.props.IntProperty(default=-1)


class HSE_OT_set(bpy.types.Operator):
    bl_idname = 'hse.set'; bl_label = 'Expression'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Move the face to this expression'; name: bpy.props.StringProperty()

    def execute(self, ctx):
        stop(ctx); q = ctx.scene.hs_expression; q.note = ''; _now['name'] = self.name; hold()['expression'] = self.name; go(values(self.name, q.strength)); return {'FINISHED'}


class HSE_OT_talk(bpy.types.Operator):
    bl_idname = 'hse.talk'; bl_label = 'Say it'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Speak with the face. The ready expression stays underneath'; what: bpy.props.EnumProperty(items=[('TEXT', 'Say the sentence', ''), ('SAMPLE', 'Sample with voice', ''), ('ALIVE', 'Ten seconds alive', '')])

    def execute(self, ctx):
        stop(ctx); F, B, M = pack(); sc = ctx.scene; q = sc.hs_expression; voice = None
        if self.what == 'ALIVE':
            take = M.alive(300, int(time.time()) % 997)
        elif self.what == 'SAMPLE':
            d = Path(M.HERE)/'data/voice'; take = M.speech([tuple(x) for x in json.loads((d/'Sample_sentence.json').read_text())['sounds']]); voice = d/'Sample_sentence.wav'
        else:
            tr = M.sounds(q.sentence)
            if not tr:
                self.report({'WARNING'}, 'Write a sentence first'); return {'CANCELLED'}
            take = M.speech(tr)
        take = M.mix(take, _now['name'], q.strength); n = B.key(take, 1, arm()); hold()['range'] = [sc.frame_start, sc.frame_end]; sc.render.fps = M.FPS; sc.frame_start, sc.frame_end = 1, n; sound(sc, voice); sc.frame_set(1)
        if ctx.screen and not bpy.app.background:
            bpy.ops.screen.animation_play()
        return {'FINISHED'}


class HSE_OT_stop(bpy.types.Operator):
    bl_idname = 'hse.stop'; bl_label = 'Stop'; bl_description = 'Stop and go back to the expression'

    def execute(self, ctx):
        stop(ctx); go(values(_now['name'], ctx.scene.hs_expression.strength)); return {'FINISHED'}


class HSE_OT_blink(bpy.types.Operator):
    bl_idname = 'hse.part'; bl_label = 'Open or close this group'; bl_options = {'INTERNAL'}; i: bpy.props.IntProperty()

    def execute(self, ctx):
        q = ctx.scene.hs_expression; q.show = -1 if q.show == self.i else self.i; return {'FINISHED'}


def sound(sc, path):
    """One sound strip for the sample, or none."""
    e = sc.sequence_editor
    if e:
        c = getattr(e, 'strips', None) or e.sequences
        for x in [x for x in c if x.name == 'HS voice']:
            c.remove(x)
    if path is not None:
        e = sc.sequence_editor or sc.sequence_editor_create(); c = getattr(e, 'strips', None) or e.sequences; c.new_sound('HS voice', str(path), 1, 1); sc.use_audio = False; sc.sync_mode = 'AUDIO_SYNC'


def stop(ctx):
    F, B, M = pack(); h = hold()
    if ctx.screen and ctx.screen.is_animation_playing and h.animation_data and h.animation_data.action:
        bpy.ops.screen.animation_cancel(restore_frame=False)
    B.quiet(arm()); _now['last'] = None; _now['to'] = None
    if 'range' in h:
        ctx.scene.frame_start, ctx.scene.frame_end = (int(x) for x in h['range']); del h['range']; sound(ctx.scene, None)


def _both(name):
    """A slider that moves both sides."""
    def g(self):
        h = hold(); return float(h[name+'Left']) if h else 0.
    def s(self, v):
        h = hold(); h[name+'Left'] = h[name+'Right'] = v; h.update_tag()
    return bpy.props.FloatProperty(name=nice(name), min=0., max=1.5, soft_max=1., get=g, set=s, options={'SKIP_SAVE'})


class HSE_PT_main(bpy.types.Panel):
    bl_label = 'Expression'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Expression'

    @classmethod
    def poll(cls, ctx):
        return hold() is not None

    def draw(self, ctx):
        l = self.layout; h = hold(); q = ctx.scene.hs_expression; F, B, M = pack(); g = l.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        for n in M.EXPRESSIONS:
            g.operator('hse.set', text=n, depress=h.get('expression', 'Neutral') == n).name = n
        l.prop(q, 'strength', slider=True)
        if hasattr(bpy.types, 'HSF_OT_view'):
            l.operator('hsf.view', text='Look at the face', icon='VIEWZOOM').kind = 'HEAD'
        b = l.box(); b.row(align=True).prop(q, 'eyes', expand=True); c = b.column(align=True); c.prop(h, '["Look sideways"]', slider=True); c.prop(h, '["Look up"]', slider=True)
        b = l.box(); b.prop(q, 'sentence', text=''); r = b.row(align=True); r.operator('hse.talk', text='Say it', icon='PLAY').what = 'TEXT'; r.operator('hse.talk', text='Sample with voice').what = 'SAMPLE'; b.operator('hse.talk', text='Ten seconds alive').what = 'ALIVE'
        if h.animation_data and h.animation_data.action:
            b.operator('hse.stop', icon='PAUSE')
        r = l.row(); r.prop(q, 'fast'); r.prop(q, 'split'); names = F.names()
        for i, (t, w) in enumerate(PARTS):
            b = l.box(); b.operator('hse.part', text=t, icon='TRIA_DOWN' if q.show == i else 'TRIA_RIGHT', emboss=False).i = i
            if q.show == i:
                c = b.column(align=True)
                for n in [n for n in names if n.startswith(w)]:
                    if n.endswith(('Left', 'Right')) and n not in ('jawLeft', 'jawRight', 'mouthLeft', 'mouthRight') and not q.split:
                        if n.endswith('Left'):
                            c.prop(ctx.scene.hs_expression_pairs, n[:-4], slider=True)
                    else:
                        c.prop(h, f'["{n}"]', text=nice(n), slider=True)
        if q.note:
            l.label(text=q.note, icon='ERROR')


@bpy.app.handlers.persistent
def _undone(*_):
    _now.update({'to': None, 'last': None})
    h = hold()
    if h:
        _now['name'] = h.get('expression', 'Neutral')
        if 'target' in h:
            pack()[1].apply(json.loads(h['target']), update=False); del h['target']


CLASSES = (HSEState, HSE_OT_set, HSE_OT_talk, HSE_OT_stop, HSE_OT_blink, HSE_PT_main)


def register():
    F, B, M = pack(); pairs = [n[:-4] for n in F.names() if n.endswith('Left') and n not in ('jawLeft', 'mouthLeft')]; P = type('HSEPairs', (bpy.types.PropertyGroup,), {'__annotations__': {n: _both(n) for n in pairs}})
    for k in (*CLASSES, P):
        old = getattr(bpy.types, k.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(k)
    bpy.types.Scene.hs_expression = bpy.props.PointerProperty(type=HSEState); bpy.types.Scene.hs_expression_pairs = bpy.props.PointerProperty(type=P)
    for x in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        for f in [f for f in x if f.__name__ == '_undone' and f.__module__ == __name__]:
            x.remove(f)
        x.append(_undone)
    _undone()


if __name__ == '__main__':
    register()
