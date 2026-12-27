"""Test of the tab Expression in a real Blender window: buttons with the real mouse, live eyes, speech, undo, sliders of body and face, sitting.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_face.py
Linux with xdotool and ImageMagick. Drawn by software the close view shows about one picture a second, so every step waits four seconds. A picture is taken from the screen itself and fails when it is empty."""
import json
import os
import subprocess
import time
import traceback
from pathlib import Path

import bpy
import numpy as np

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R, K = {}, {}; S = lambda: bpy.context.scene; H = lambda: bpy.data.objects['HS_FACE']; Q = lambda: S().hs_expression


def ok(name, x, *info): R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)


def shot(n):
    f = OUT/f'{n}.png'; subprocess.run(['import', '-window', 'root', str(f)]); x = subprocess.run(['identify', '-format', '%k', str(f)], capture_output=True, text=True).stdout; ok(f'picture {n} shows something', x.isdigit() and int(x) > 200, x, 'colours')


def click(x, y): subprocess.Popen(['xdotool', 'mousemove', str(x+3), str(y+2), 'sleep', '.12', 'mousemove', str(x), str(y), 'sleep', '.9', 'mousedown', '1', 'sleep', '.25', 'mouseup', '1'])


def points(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', v); W = np.array(e.matrix_world); e.to_mesh_clear(); return v.reshape(-1, 3).astype(float)@W[:3, :3].T+W[:3, 3]


def gap():
    f = bpy.data.objects['HS_Face']; sub = next(m for m in f.modifiers if m.type == 'SUBSURF'); was = sub.show_viewport; sub.show_viewport = False; bpy.context.view_layer.update(); a, b = points(f), points(next(o for o in bpy.data.objects if o.name.startswith('Body Canonical'))); sub.show_viewport = was; t = np.empty(len(f.data.vertices), np.float32); f.data.attributes['HS_Neck'].data.foreach_get('value', t)
    return float(max(np.linalg.norm(b-p, axis=1).min() for p in a[t > .9999])*1e6)


def undo():
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
        bpy.ops.ed.undo()


def s0():
    ok('the panel Expression is there', hasattr(bpy.types, 'HSE_PT_main'))
    for a in bpy.context.window.screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Expression'
def s1(): shot('e1'); click(*LAUGH)
def s2(): ok('mouse: the button Laugh laughs', H().get('expression') == 'Laugh' and H()['mouthSmileLeft'] > .8 and H()['jawOpen'] > .3, round(H()['jawOpen'], 2)); ok('the neck stays closed', gap() < 1, round(gap(), 3)); click(*VIEW)
def s3(): shot('e2'); ok('mouse: Look at the face brings the view to the head', next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D').spaces.active.region_3d.view_distance < 1.2); click(*WINK)
def s4(): pass
def s5(): ok('mouse: the button Wink closes one eye', H()['eyeBlinkLeft'] > .99 and H()['eyeBlinkRight'] < .01); shot('e3'); undo()
def s6(): ok('undo goes back to the laugh', H()['mouthSmileRight'] > .8 and H()['eyeBlinkLeft'] < .01, H().get('expression'))
def s7(): bpy.ops.hse.set(name='Neutral')
def s8(): click(*ALIVE); K['seen'] = []; bpy.app.timers.register(watch, first_interval=1.5)
def watch():
    K['seen'].append((round(H()['Look sideways'], 3), round(H()['eyeBlinkLeft'], 2))); return .05 if len(K['seen']) < 900 and Q().eyes == 'ALIVE' else None
def s9(): pass
def s10(): pass
def s11():
    WAIT[0] += 1
    if max(b for _, b in K['seen']) <= .2 and WAIT[0] < 15:         # a blink takes 0.3 s: without a graphics card the window draws too rarely to see every one
        N[0] -= 1; return
    ok('mouse: Alive moves the eyes and blinks by itself', Q().eyes == 'ALIVE' and len({a for a, _ in K['seen']}) > 4 and max(b for _, b in K['seen']) > .2, len(K['seen']), Q().eyes, len({a for a, _ in K['seen']}), max(b for _, b in K['seen']), Q().note); Q().eyes = 'ME'
def s12():
    r = next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D').spaces.active.region_3d; K['a'] = H()['Look sideways']; from mathutils import Quaternion; r.view_rotation = Quaternion((0, 0, 1), .35)@r.view_rotation
def s13(): ok('Look at me follows the viewer to her left', H()['Look sideways'] > K['a']+8, round(K['a'], 1), round(H()['Look sideways'], 1)); shot('e4'); Q().eyes = 'STILL'; from mathutils import Quaternion; r = next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D').spaces.active.region_3d; r.view_rotation = Quaternion((0, 0, 1), -.35)@r.view_rotation; Q().sentence = 'Hello! Nice to meet you.'
def s14(): click(*SAY)
def s15(): ok('mouse: Say it plays the sentence', bpy.context.screen.is_animation_playing and H().animation_data.action is not None, S().frame_current, S().frame_end); K['f'] = S().frame_end; shot('e5')
def s16(): bpy.ops.hse.stop()
def s17(): ok('Stop gives the timeline and the face back', H().animation_data.action is None and not bpy.context.screen.is_animation_playing and H()['jawOpen'] < .01 and S().frame_end != K['f'], S().frame_end); bpy.ops.hse.talk(what='SAMPLE')
def s18(): e = S().sequence_editor; c = getattr(e, 'strips', None) or e.sequences; ok('the sample plays with its voice', bpy.context.screen.is_animation_playing and any(x.type == 'SOUND' for x in c)); bpy.ops.hsr.pose(name='Walk')
def s19(): ok('the walk takes over from the talk', bpy.context.screen.is_animation_playing and gap() < 1, round(gap(), 3)); bpy.ops.hse.set(name='Smile')
def s20(): bpy.ops.hsr.stop(); bpy.ops.hsr.pose(name='Sitting')
def s21(): ok('sitting and smiling, neck closed', gap() < 1 and H()['mouthSmileLeft'] > .6, round(gap(), 3), round(H()['mouthSmileLeft'], 2)); S().hs_tissue_r4.body_fat = .6; p = bpy.data.objects['FACE_PANEL']; K['face'] = [p['Preset_Face1'], p['Preset_Face3']]; p['Preset_Face1'], p['Preset_Face3'] = 0., 1.; p.update_tag()
def s22(): pass
def s23(): ok('another face and a fuller body keep the smile and the closed neck', gap() < 1 and H()['mouthSmileLeft'] > .6, round(gap(), 3)); shot('e6'); Q().show = 3
def s24(): shot('e7'); t = time.perf_counter(); n = 12; [(H().__setitem__('jawOpen', .3*(i % 2)), H().update_tag(), bpy.context.view_layer.update(), bpy.context.evaluated_depsgraph_get()) for i in range(n)]; print('milliseconds for one change of the face, software drawing not counted:', round((time.perf_counter()-t)/n*1e3)); ok('no message in the panel after all this', Q().note == '', Q().note)


LAUGH, WINK, VIEW, ALIVE, SAY = (1085, 150), (1085, 196), (1165, 296), (1163, 326), (1117, 441)
WAIT = [0]; STEPS = [globals()[f's{i}'] for i in range(25)]; N = [0]


def tick():
    if N[0] >= len(STEPS):
        (OUT/'window_face.json').write_text(json.dumps(dict(passed=sum(R.values()), total=len(R), blender=bpy.app.version_string, tests=R), indent=1)); print(sum(R.values()), 'of', len(R), flush=True); bpy.ops.wm.quit_blender(); return None
    try:
        STEPS[N[0]]()
    except Exception:
        ok(f'step {N[0]}', False); traceback.print_exc()
    N[0] += 1; return 4.


bpy.app.timers.register(tick, first_interval=6.)
