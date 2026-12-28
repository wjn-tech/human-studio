"""Test of HS_Character.blend in a real Blender window: panels, poses, sliders that move the joints, handles, walk.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_rig.py
Linux with xdotool and ImageMagick. The last steps press buttons with the real mouse. A picture is taken from the screen itself and fails when it is empty."""
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R = {}; S = lambda: bpy.context.scene


def ok(name, x, *info):
    R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)


def shot(n):
    f = OUT/f'{n}.png'; subprocess.run(['import', '-window', 'root', str(f)]); x = subprocess.run(['identify', '-format', '%k', str(f)], capture_output=True, text=True).stdout; ok(f'picture {n} shows something', x.isdigit() and int(x) > 200, x, 'colours')


def points(o):
    late = [m for m in o.modifiers if m.name in ('Soft tissue', 'Under the sportswear')]; was = [m.show_viewport for m in late]          # stage R6 has its own test
    for m in late:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', v); W = np.array(e.matrix_world); e.to_mesh_clear(); [setattr(m, 'show_viewport', x) for m, x in zip(late, was)]; return v.reshape(-1, 3).astype(float)@W[:3, :3].T+W[:3, 3]


def gap():
    """Largest distance between the rim of the body and the lower edge of the neck piece, micrometres."""
    f = bpy.data.objects['HS_Face']; sub = next(m for m in f.modifiers if m.type == 'SUBSURF'); was = sub.show_viewport; sub.show_viewport = False; bpy.context.view_layer.update(); a, b = points(f), points(body()); sub.show_viewport = was; t = np.empty(len(f.data.vertices), np.float32); f.data.attributes['HS_Neck'].data.foreach_get('value', t); e = a[t > .9999]
    return float(max(np.linalg.norm(b-p, axis=1).min() for p in e)*1e6)


def nails():
    """How far a nail point has moved away from its place on finger or toe, millimetres, worst of all 20 nails."""
    T = sys.modules['hs_tissue_lab']; L, m = T.need(S()); b = points(body()); w = 0.
    for n, (tri, mix, rest) in L._runtime(S())[3].items():
        far = lambda v, x: np.linalg.norm(x-(v[tri]*mix[..., None]).sum(1), axis=1); w = max(w, float(np.abs(far(b, points(S().objects[n]))-far(m.base, rest)).max()*1e3))
    return w


def body(): return next(o for o in bpy.data.objects if o.name.startswith('Body Canonical'))
def arm(): return bpy.data.objects['HS_Rig']
def joint(n): return np.array(arm().data.bones[n].head_local)
def foot(): return float(points(body())[:, 2].min())


def click(x, y): subprocess.Popen(['xdotool', 'mousemove', str(x+3), str(y+2), 'sleep', '.12', 'mousemove', str(x), str(y), 'sleep', '.7', 'mousedown', '1', 'sleep', '.08', 'mouseup', '1'])


K = {}
def note(): return bpy.types.HSR_PT_pose.draw.__globals__['_note'][0]


def s0():
    ok('pose panel is there', hasattr(bpy.types, 'HSR_PT_pose'))
    for a in bpy.context.window.screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Figure'


def s1():
    T = sys.modules['hs_tissue_lab']; ok('the lab connects by itself', T.linked(S())); ok('opens as the model figure in the pose Standing', S().hs_tissue_r4.model_figure == 1. and arm()['pose'] == 'Standing'); ok('no gap at the start', gap() < 1, round(gap(), 3)); ok('nails in place at the start', nails() < .5, round(nails(), 3)); shot('r1')
def s2(): bpy.ops.hsr.pose(name='Model'); ok('pose Model, no gap', gap() < 1, round(gap(), 3)); ok('feet on the floor', abs(foot()) < .006, round(foot()*1e3, 1)); K['knee'] = joint('LeftLowerLeg')[2]; K['hip'] = joint('LeftUpperLeg')[0]; S().hs_body_lab.height = .8
def s3(): shot('r2')
def s4(): ok('the knee rises with the slider Height', joint('LeftLowerLeg')[2] > K['knee']+.01, round((joint('LeftLowerLeg')[2]-K['knee'])*1e3, 1)); ok('still on the floor and closed after Height, nails in place', abs(foot()) < .006 and gap() < 1 and nails() < .5, round(foot()*1e3, 1), round(nails(), 3)); S().hs_tissue_r4.model_figure = 0.
def s5(): pass
def s6(): ok('joints and nails go to the first body', abs(joint('LeftFoot')[0]-.131) < .003 and nails() < .5, joint('LeftFoot').round(3), round(nails(), 3)); S().hs_tissue_r4.model_figure = 1.; S().hs_tissue_r4.body_fat = 1.
def s7(): pass
def s8(): ok('pose on a fuller body, closed, nails back with the model figure', gap() < 1 and abs(foot()) < .006 and nails() < .5, round(gap(), 3), round(nails(), 3)); shot('r3'); S().hs_tissue_r4.body_fat = 0.; bpy.data.objects['HS_FIGURE']['Head_Size'] = 1.02; bpy.data.objects['HS_FIGURE'].update_tag()
def s9(): pass
def s10():
    ok('closed with another head size', gap() < 1, round(gap(), 3)); bpy.ops.hsr.pose(name='Standing'); b = points(body()).copy(); bpy.ops.hsr.handle(side='Left', kind='Leg'); c = points(body()); d = np.linalg.norm(b-c, axis=1).max()*1e3; ok('nothing jumps when the handle takes over', d < 2., round(float(d), 2)); P = arm().pose.bones['LeftFootControl']; m = P.matrix.copy(); m.translation.z += .16; m.translation.y -= .16; P.matrix = m; bpy.context.view_layer.update(); f = np.array(arm().pose.bones['LeftFoot'].head); ok('the foot follows its handle', np.linalg.norm(f-np.array(m.translation)) < .002, f.round(3)); k = points(body()).copy(); bpy.ops.hsr.handle(side='Left', kind='Leg'); d = np.linalg.norm(points(body())-k, axis=1).max()*1e3; ok('the pose stays when the handle is let go', d < 2., round(float(d), 2))
def s11(): shot('r4'); bpy.ops.hsr.pose(name='Walk')
def s12(): ok('the walk plays', bpy.context.screen.is_animation_playing or S().frame_current != 1, S().frame_current); shot('r5'); bpy.ops.hsr.stop(); ok('closed in the walk', gap() < 1, round(gap(), 3))
def s13(): bpy.ops.hsr.pose(name='Sitting'); bpy.data.objects['HS_FACE']['Look sideways'] = 20.; bpy.data.objects['HS_FACE'].update_tag(); ok('sitting, closed, on the floor, nails in place', gap() < 1 and abs(foot()) < .006 and nails() < .5, round(gap(), 3), round(nails(), 3)); bpy.ops.hsr.bones()
def s14(): shot('r6'); ok('bones are shown for turning', bpy.context.mode == 'POSE' and not arm().hide_get()); bpy.ops.hsr.bones(); ok('and hidden again', bpy.context.mode == 'OBJECT' and arm().hide_get()); ok('no message in the panel after all this', note() == '', note())

def s15(): click(1223, 476)                                       # the button "Hands on hips"
def s16(): ok('mouse: the button Hands on hips works', arm()['pose'] == 'Hands on hips' and gap() < 1 and nails() < .5, arm()['pose']); shot('r7'); click(1080, 566)
def s17(): ok('mouse: the button Walk starts the walk', arm()['pose'] == 'Walk' and bpy.context.screen.is_animation_playing, arm()['pose']); bpy.ops.hsr.stop(); click(1105, 618)
def s18(): ok('mouse: the button Left hand takes the handle', bpy.data.objects['HS_POSE']['Left arm by handle'] == 1. and nails() < .5)
def undo(redo=False):
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
        (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()
def push(t):
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
        bpy.ops.ed.undo_push(message=t)
def s19(): bpy.ops.hsr.pose(name='Contrapposto'); push('before'); K['b'] = points(body()).copy(); S().hs_tissue_r4.model_figure = 0.; S().hs_tissue_r4.body_fat = 1.; push('after')
def s20(): K['c'] = points(body()).copy(); undo()
def s21():
    q = S().hs_tissue_r4; d = np.abs(points(body())-K['b']).max()*1e3; ok('undo brings back sliders, body, joints and nails', q.model_figure == 1. and q.body_fat == 0. and d < .05 and gap() < 1 and nails() < .5 and np.abs(K['c']-K['b']).max() > .02, round(float(d), 4)); shot('r8'); S().hs_body_lab.height = .5
def s22(): pass
def s23(): ok('a proportion slider after undo keeps the model figure', gap() < 1 and nails() < .5 and abs(foot()) < .006 and abs(joint('LeftFoot')[0]) < .12, joint('LeftFoot').round(3)); ok('still no message in the panel', note() == '', note())


STEPS = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19, s20, s21, s22, s23]; N = [0]


def tick():
    if N[0] >= len(STEPS):
        (OUT/'window_rig.json').write_text(json.dumps(dict(passed=sum(R.values()), total=len(R), blender=bpy.app.version_string, tests=R), indent=1)); print(sum(R.values()), 'of', len(R), flush=True); bpy.ops.wm.quit_blender(); return None
    try:
        STEPS[N[0]]()
    except Exception:
        ok(f'step {N[0]}', False); traceback.print_exc()
    N[0] += 1; return 5.0          # time for a window without a graphics card


bpy.app.timers.register(tick, first_interval=6.)
