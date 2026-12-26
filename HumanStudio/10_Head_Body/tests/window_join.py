"""Mouse test of the joined file in a real Blender window (Linux with xdotool), like 08_R4_Tissue/tests/window_test.py:
    blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Figure.blend --python tests/window_join.py
Writes window_join.json and pictures to HS_WINDOW_OUT. Nothing is saved to the project."""
import json
import os
import subprocess
import traceback
from pathlib import Path

import bpy
import numpy as np

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp')); R, st, tries = {}, [0], [0]
shot = lambda n: subprocess.run(['import', '-window', 'root', str(OUT/f'{n}.png')])
do = lambda *a: subprocess.Popen(['xdotool', *map(str, a)])
click = lambda x, y: do('mousemove', x+3, y+2, 'sleep', .12, 'mousemove', x, y, 'sleep', .7, 'mousedown', 1, 'sleep', .08, 'mouseup', 1)
drag = lambda x, y, x2: do('mousemove', x-4, y+2, 'sleep', .5, 'mousemove', x, y, 'sleep', .7, 'mousedown', 1, 'sleep', .3, *sum([['mousemove', int(x+(x2-x)*i/3), y, 'sleep', .3] for i in (1, 2, 3)], []), 'sleep', .9, 'mouseup', 1)
enter = lambda x, y, t: do('mousemove', x-6, y+2, 'sleep', .5, 'mousemove', x, y, 'sleep', .7, 'keydown', 'ctrl', 'mousedown', 1, 'sleep', .1, 'mouseup', 1, 'keyup', 'ctrl', 'sleep', .6, 'key', 'ctrl+a', *sum([['key', k] for k in t], []), 'key', 'Return')
C = lambda: bpy.data.objects['HS_FIGURE']
S = lambda: bpy.context.scene


class Wait(Exception):
    pass


def ok(n, c, note=''):
    if not c and tries[0] < 15:
        raise Wait
    R[n] = bool(c); print(('ok   ' if c else 'FAIL ')+n, note, flush=True)


def gap():
    """Largest distance between the rim of the body and the shown neck, in micrometres."""
    f = bpy.data.objects['HS_Face']; ev = f.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); n = len(m.vertices); v = np.empty(n*3, np.float32); m.vertices.foreach_get('co', v); k = np.zeros(n, np.float32); m.attributes['HS_Neck'].data.foreach_get('value', k); w = np.array(ev.matrix_world); ev.to_mesh_clear()
    v = (v.reshape(-1, 3).astype(float)@w[:3, :3].T+w[:3, 3])[k > .999]; import hs_tissue_lab as T; lab, model = T.need(S()); b = T.body_of(S()).data; q = np.empty(len(b.vertices)*3, np.float32); b.vertices.foreach_get('co', q); r = q.reshape(-1, 3)[np.asarray(model.body_rim)]
    return max(np.linalg.norm(v-p, axis=1).min() for p in r)*1e6


def fit():
    a = max(bpy.context.window_manager.windows[0].screen.areas, key=lambda a: a.width*a.height); return next(r for r in a.regions if r.type == 'UI')


A = {}                                                             # places of the controls in this window: Figure tab, body tab, face tab
def s0():
    ok('three panels are there', all(hasattr(bpy.types, k) for k in ('HSF_PT_main', 'HSL_PT_main', 'HSTL_PT_main')))
def s1(): pass
def s2():
    import hs_tissue_lab as T
    ok('the lab connects by itself', T.linked(S())); ok('no gap at the start', gap() < 1, round(gap(), 3)); tab('Figure')
def s3(): shot('w1'); drag(1134, 128, 1160)
def s4(): pass
def s5(): ok('Head size slider', C()['Head_Size'] > .97, C()['Head_Size']); ok('no gap after head size', gap() < 1, round(gap(), 3)); enter(1140, 148, '12')
def s6(): ok('Neck length slider', C()['Neck_Length'] == 12, C()['Neck_Length']); ok('no gap after neck length', gap() < 1, round(gap(), 3)); shot('w2'); click(1234, 264)
def s7(): ok('Reset', abs(C()['Head_Size']-.95) < 1e-6 and C()['Neck_Length'] == 0); click(1114, 264)
def s8(): ok('Hair shown', not bpy.data.collections['HAIR'].hide_viewport); shot('w3'); click(1114, 264)
def s9(): ok('Hair hidden', bpy.data.collections['HAIR'].hide_viewport); click(1104, 290)
def s10(): ok('Whole figure view', view().view_distance > 2); click(1224, 312)
def s10b(): ok('Neck view', abs(view().view_distance-.38) < 1e-3, view().view_distance); shot('w3b'); bpy.ops.hsf.view(kind='WHOLE'); tab('Face Lab')
def s11(): shot('w4'); click(1014+100, 323)
def s12():
    ok('a face button of Face Lab', bpy.data.objects['FACE_PANEL']['Preset_Face2'] > .5); ok('no gap with that face', gap() < 1, round(gap(), 3)); S().hs_tissue_r4.body_fat = 1.2; S().hs_body_lab.height = .6 if hasattr(S().hs_body_lab, 'height') else 0; bpy.context.view_layer.update()
def s13(): ok('no gap after body fat and height', gap() < 1, round(gap(), 3)); ok('face got fuller', C()['Fat_Soft'] == 1. and abs(C()['Fat_Heavy']-.2) < 1e-6, C()['Fat_Heavy']); shot('w5'); tab('Figure')
def s14(): enter(1150, 217, '0')
def s15(): ok('slider Face follows body fat', S().hs_tissue_r4.head_follow == 0. and C()['Fat_Soft'] == 0.); ok('no gap without following', gap() < 1, round(gap(), 3)); enter(1150, 238, '1')
def s16(): ok('slider Model figure', S().hs_tissue_r4.model_figure == 1.); ok('no gap with the model figure', gap() < 1, round(gap(), 3)); shot('w6')


def view():
    return max(bpy.context.window_manager.windows[0].screen.areas, key=lambda a: a.width*a.height).spaces.active.region_3d


def tab(n):
    fit().active_panel_category = n; fit().tag_redraw()


STEPS = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s10b, s11, s12, s13, s14, s15, s16]


def tick():
    if st[0] >= len(STEPS):
        (OUT/'window_join.json').write_text(json.dumps(R, indent=1)); print(sum(R.values()), 'of', len(R), flush=True); bpy.ops.wm.quit_blender(); return None
    try:
        STEPS[st[0]](); st[0] += 1; tries[0] = 0; return 2.2
    except Wait:
        tries[0] += 1; return .7
    except Exception:
        traceback.print_exc(); R[f'step {st[0]}'] = False; shot('error'); st[0] = len(STEPS); return .5


bpy.app.timers.register(tick, first_interval=5.)
