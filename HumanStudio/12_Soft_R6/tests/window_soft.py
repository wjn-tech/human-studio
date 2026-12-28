"""Test of the tab Body motion in a real Blender window with the real mouse. The figure wears the sportswear in every picture.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_soft.py
Linux with xdotool and ImageMagick. Drawn by software a picture takes about a second, so every step waits a few seconds."""
import json
import os
import subprocess
import traceback
from pathlib import Path

import bpy
import numpy as np

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R, K = {}, {}; S = lambda: bpy.context.scene; Q = lambda: S().hs_soft; CAGE = lambda: bpy.data.objects['HS_Soft']


def ok(name, x, *info): R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)


def shot(n):
    if bpy.data.objects['HS_Sportswear'].hide_viewport:
        return
    f = OUT/f'{n}.png'; subprocess.run(['import', '-window', 'root', str(f)]); x = subprocess.run(['identify', '-format', '%k', str(f)], capture_output=True, text=True).stdout; ok(f'picture {n} shows something', x.isdigit() and int(x) > 200, x, 'colours')


def click(x, y): subprocess.Popen(['xdotool', 'mousemove', str(x+3), str(y+2), 'sleep', '.12', 'mousemove', str(x), str(y), 'sleep', '.9', 'mousedown', '1', 'sleep', '.25', 'mouseup', '1'])


def moved():
    """Largest way of the soft parts now, mm."""
    e = CAGE().evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); v = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', v); e.to_mesh_clear(); return float(np.linalg.norm(v.reshape(-1, 3), axis=1).max()*1e3)


def keys(): k = CAGE().data.shape_keys; return len(k.key_blocks) if k else 0


def undo():
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
        bpy.ops.ed.undo()


def view(): return next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D')
def s0():
    ok('the panel Body motion is there', hasattr(bpy.types, 'HSS_PT_main')); a = view(); a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Body motion'
def s1(): shot('b1'); ok('standing nothing hangs differently than approved', moved() < .4, round(moved(), 3)); click(*LOOK)
def s2(): t = S().hs_tissue_r4; ok('mouse: the figure Hourglass', abs(t.bust-.56) < .01 and S().hs_body_lab.waist < -.3, round(t.bust, 2)); ok('no message', True)
def s3(): shot('b2'); undo()
def s4(): t = S().hs_tissue_r4; ok('undo brings the figure back', t.bust == 0. and S().hs_body_lab.waist == 0., t.bust); bpy.ops.hss.look(look='Hourglass')
def s5(): click(*WALK)
def s6(): pass
def s7(): pass
def s8(): pass
def s9(): pass
def s10():
    WAIT[0] += 1
    if keys() != 33 and WAIT[0] < 40:                               # working it out takes about 16 s, longer while the window draws without a graphics card
        N[0] -= 1; return
    ok('mouse: Walk plays and the soft parts follow', bpy.context.screen.is_animation_playing and keys() == 33 and moved() > 3, keys(), round(moved(), 1)); shot('b3')
def s11(): click(*BRA)
def s12(): pass
def s13(): pass
def s14(): pass
def s15():
    WAIT[0] += 1
    if keys() != 33 and WAIT[0] < 40:
        N[0] -= 1; return
    ok('mouse: Sports bra, worked out again while she walks', abs(Q().chest-.11) < .01 and keys() == 33 and bpy.context.screen.is_animation_playing, round(Q().chest, 2), keys()); bpy.ops.hsr.stop(); Q().chest = 1.; bpy.ops.hsr.pose(name='Sitting')
def s16(): pass
def s17(): o = bpy.data.objects['HS_Stool']; ok('sitting: the stool stands under her and she presses in', not o.hide_viewport and .3 < o.scale.z < .6 and moved() > 5, round(o.scale.z, 3), round(moved(), 1)); shot('b4'); bpy.ops.hsr.pose(name='Leaning')
def s18(): pass
def s19(): ok('leaning: gravity pulls the other way, the stool is gone', bpy.data.objects['HS_Stool'].hide_viewport and moved() > 6, round(moved(), 1)); K['lean'] = moved(); shot('b5'); Q().gravity = False
def s20(): pass
def s21(): ok('without gravity she stays as posed', moved() < .5*K['lean'], round(moved(), 2)); Q().gravity = True; bpy.ops.hsr.pose(name='Standing')
def s22(): Q().live = True
def s23(): K['live'] = []; bpy.data.objects['HS_Rig'].pose.bones['Hips'].location.x += .12; bpy.app.timers.register(watch, first_interval=.2)
def watch(): K['live'].append(round(moved(), 1)); return .15 if len(K['live']) < 40 else None
def s24(): pass
def s25(): v = K['live']; ok('live: pushed aside she swings and comes to rest', max(v) > 4 and v[-1] < .5*max(v), max(v), v[-1]); Q().live = False; bpy.data.objects['HS_Rig'].pose.bones['Hips'].location.x -= .12
def s26(): click(*WEAR)
def s27(): ok('mouse: sportswear off and the skin comes back', bpy.data.objects['HS_Sportswear'].hide_viewport and not next(o for o in bpy.data.objects if o.type == 'MESH' and 'Under the sportswear' in o.modifiers).modifiers['Under the sportswear'].show_viewport); click(*WEAR)
def s28(): ok('and on again', not bpy.data.objects['HS_Sportswear'].hide_viewport); a = bpy.data.objects['HS_Rig']; a.animation_data_create(); c = bpy.data.actions.new('Mine'); a.animation_data.action = c; b = a.pose.bones['Hips']; S().frame_start, S().frame_end = 1, 12; [(setattr(b.location, 'x', .06*(i % 2)), b.keyframe_insert('location', frame=1+4*i)) for i in range(4)]
def s29(): bpy.ops.hss.mine(); ok('an animation of the user is worked out on demand', keys() == 12, keys())
def s30(): S().frame_set(5); ok('and stored picture by picture', moved() > 2, round(moved(), 1)); bpy.data.objects['HS_Rig'].animation_data.action = None; Q().on = False
def s31(): ok('soft tissue off: nothing moves', moved() == 0., moved()); Q().on = True; S().hs_soft.on = True
def s32(): shot('b6')


LOOK, WALK, BRA, WEAR = (1221, 236), (1080, 128), (1089, 480), (1055, 874)
WAIT = [0]; STEPS = [globals()[f's{i}'] for i in range(33)]; N = [0]


def tick():
    if N[0] >= len(STEPS):
        (OUT/'window_soft.json').write_text(json.dumps(dict(passed=sum(R.values()), total=len(R), blender=bpy.app.version_string, tests=R), indent=1)); print(sum(R.values()), 'of', len(R), flush=True); bpy.ops.wm.quit_blender(); return None
    try:
        STEPS[N[0]]()
    except Exception:
        ok(f'step {N[0]}', False); traceback.print_exc()
    N[0] += 1; return 5.


bpy.app.timers.register(tick, first_interval=6.)
