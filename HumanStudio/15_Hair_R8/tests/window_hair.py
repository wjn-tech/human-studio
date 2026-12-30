"""Test of the tab Hair in a real Blender window.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_hair.py
Linux with ImageMagick. She is dressed in every picture."""
import json
import os
import subprocess
import time
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R, K = {}, {}; S = lambda: bpy.context.scene; O = bpy.data.objects


def ok(name, x, *info): R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)
def shot(n): subprocess.run(['import', '-window', 'root', str(OUT/f'{n}.png')])
def view(): return next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D')
def look(at, dist, turn=0.): r = view().spaces.active.region_3d; r.view_perspective = 'PERSP'; r.view_location = Vector(at); r.view_distance = dist; r.view_rotation = Quaternion((0, 0, 1), np.radians(turn))@Quaternion((1, 0, 0), np.radians(86))
def on(): return O['HS_Hair view']['hair'] if 'HS_Hair view' in O else ''
def mark(): return O['HS_Hair guides'].get('for', '')
def film(): k = O['HS_Hair guides'].data.shape_keys; return len(k.key_blocks) if k else 0
def calm(): return bpy.ops.screen.animation_cancel(restore_frame=False) if bpy.context.screen.is_animation_playing else None
def moved(): d = O['HS_Hair guides'].data; a = np.empty(len(d.vertices)*3, np.float32); d.vertices.foreach_get('co', a); return a.reshape(3, -1, 3)[0]
def quick(): t = time.time(); [(O['HS_Hair view'].data.update_tag(), bpy.context.view_layer.update()) for _ in range(5)]; return round((time.time()-t)/5*1e3)


def s0(): a = view(); a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Hair'; look((0, 0, 1.45), 1.5, 25); calm()
def s1(): return on() == 'waves' and mark() not in ('', 'off') and 'HS_Hair' in O
def s2(): shot('h1'); ok('the file opens with hair, it is worked out by itself', film() == 0 and len(O['HS_Hair view'].data.vertices) == 13000*28); ok('all strands for pictures follow a moment later', len(O['HS_Hair'].data.curves) == 75000 and O['HS_Hair'].hide_viewport and not O['HS_Hair'].hide_render and O['HS_Hair view'].hide_render); ok('nothing is left of the first portrait hair', not any(o.name.startswith('HS_Hair_Face') for o in O)); K['ms'] = quick(); ok('one update of the strands in the window (ms)', K['ms'] < 2000, K['ms'])
def s3(): bpy.ops.hsh.wear(name='ponytail'); K['m'] = mark()
def s4(): return mark() not in ('', 'off', K['m'])
def s5(): shot('h2'); ok('another style by the button, with its band', on() == 'ponytail' and 'HS_Hair band' in O); bpy.ops.hsh.colour(name='Copper'); K['m'] = mark()
def s6(): c = bpy.data.materials['HS_Hair material'].node_tree.nodes['Root'].outputs[0].default_value[:3]; ok('colour by the button, brows go along', abs(c[0]-.16) < 1e-3 and O['HS_SKIN']['brow'][0] > .1 if 'brow' in O['HS_SKIN'] else True, tuple(round(x, 3) for x in c)); K['n'] = np.array([p.co[:] for p in O['HS_Hair view'].data.vertices[:280]]); S().hs_hair.length = .6; S().hs_hair.curls = .5
def s7(): return mark() not in ('', 'off', K['m'])
def s8(): n = np.array([p.co[:] for p in O['HS_Hair view'].data.vertices[:280]]); ok('shorter and with curls by the sliders', np.abs(n-K['n']).max() > .05); shot('h3'); bpy.ops.hsh.reset(); bpy.ops.hsh.wear(name='waves'); bpy.ops.hsh.colour(name='Honey'); K['m'] = mark()
def s9(): return mark() not in ('', 'off', K['m'])
def s10(): K['t'] = time.time(); bpy.ops.hsr.pose(name='Run'); look((0, 0, 1.3), 2.1, 70)
def s11(): return film() == 22
def s12(): ok('Run: the hair is worked out while she runs', film() == 22, round(time.time()-K['t'], 1), 's'); shot('h4'); K['f'] = S().frame_current, time.time()
def s13(): shot('h5'); calm(); bpy.ops.hsr.pose(name='Standing'); K['m'] = mark()
def s14(): return film() == 0 and mark() not in ('', 'off', K['m'])
def s15(): ok('standing again: the hair is at rest', np.linalg.norm(moved(), axis=1).max() < .12, round(float(np.linalg.norm(moved(), axis=1).max()), 3)); t = S().hs_tissue_r4; K['m'] = mark(); t.body_fat = .5; t.bust = .6
def s16(): return mark() not in ('', 'off', K['m'])
def s17(): shot('h6'); ok('another figure: the hair lies on her shoulders anew', np.linalg.norm(moved(), axis=1).max() > .001); t = S().hs_tissue_r4; t.body_fat = t.bust = 0.; bpy.ops.hsc.wear(name='coat'); K['m'] = mark()
def s18(): return mark() not in ('', 'off', K['m']) and O['HC coat points'].get('for') not in ('', 'off')
def s19(): look((0, 0, 1.4), 1.6, 160); K['wait'] = time.time()
def s20(): return time.time()-K['wait'] > 2
def s21(): shot('h7'); ok('the hair lies on the trench coat', np.linalg.norm(moved(), axis=1).max() > .01, round(float(np.linalg.norm(moved(), axis=1).max()), 3)); bpy.ops.hsc.wear(name='rogue')
def s22(): ok('a hood hides the hair', bpy.data.collections['HAIR'].hide_render); bpy.ops.hsc.wear(name=''); ok('without the hood it is back', not bpy.data.collections['HAIR'].hide_render)
def s23(): S().hs_clothes.live = True; look((0, 0, 1.45), 1.6, 20)
def s24(): return mark() == 'live'
def s25(): K['p'] = moved(); b = O['HS_Rig'].pose.bones['Head']; b.rotation_mode = 'XYZ'; b.rotation_euler = (.1, 0, .5)
def s26(): K['wait'] = time.time()
def s27(): return time.time()-K['wait'] > 2.5
def s28(): d = np.linalg.norm(moved()-K['p'], axis=1); ok('live: the hair answers when the head is turned', d.max() > .02, round(float(d.max()), 3)); shot('h8'); S().hs_clothes.live = False; O['HS_Rig'].pose.bones['Head'].rotation_euler = (0, 0, 0)
def s29(): bpy.ops.hsh.wear(name='')
def s30(): ok('no hair: everything is gone', not any(o.name.startswith('HS_Hair') for o in O)); shot('h9'); bpy.ops.ed.undo_push(message='x'); bpy.ops.hsh.wear(name='bob'); K['m'] = ''
def s31(): return mark() not in ('', 'off')
def s32(): shot('h10'); ok('a bob', on() == 'bob'); t = bpy.data.texts['HS_HAIR_PANEL.py'].as_string(); ok('the tab in the file is the one of the folder', t.strip() == (Path(bpy.path.abspath('//')).parent/'15_Hair_R8/hair_panel.py').read_text(encoding='utf-8').strip())


STEPS = [globals()[f's{i}'] for i in range(33)]; _at = [0, 0.]


def run():
    i = _at[0]
    if i >= len(STEPS):
        (OUT/'window_hair.json').write_text(json.dumps(dict(passed=sum(R.values()), of=len(R), tests=R, update_ms=K.get('ms')), indent=1)); print(sum(R.values()), 'of', len(R), flush=True); bpy.ops.wm.quit_blender(); return None
    try:
        x = STEPS[i]()
    except Exception:
        traceback.print_exc(); ok(f'step {i}', False); x = None
    if x is False or (isinstance(x, (bool, np.bool_)) and not x):
        if _at[1] == 0.:
            _at[1] = time.time()
        if time.time()-_at[1] < 75:
            return .2
        shot(f'late{i}'); ok(f'step {i} in time', False, on(), mark(), film())
    _at[:] = [i+1, 0.]; return .9


bpy.app.timers.register(run, first_interval=5.)
