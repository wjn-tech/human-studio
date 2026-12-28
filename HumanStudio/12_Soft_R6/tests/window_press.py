"""Test of pressing and squeezing in a real Blender window with the real mouse. The figure wears the sportswear in every picture.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_press.py
Linux with xdotool and ImageMagick. The places on the skin are worked out from the figure, the buttons of the panel are pressed by their name."""
import json
import os
import subprocess
import traceback
from pathlib import Path

import bpy
import numpy as np
from bpy_extras import view3d_utils as U
from mathutils import Quaternion, Vector

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R, K, LOG = {}, {}, []; S = lambda: bpy.context.scene; Q = lambda: S().hs_soft


def ok(name, x, *info): R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)


def shot(n):
    if any(o.name.startswith('HS_Live') for o in bpy.data.objects) or not bpy.data.objects['HS_Sportswear'].hide_viewport:
        subprocess.run(['import', '-window', 'root', str(OUT/f'{n}.png')])


def panel(): t = bpy.data.texts['HS_SOFT_PANEL.py']; return bpy.types.HSS_OT_press, t
def view(): return next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D')
def region(): return next(x for x in view().regions if x.type == 'WINDOW')


def look(at, dist, turn=0.):
    v = view().spaces.active; r = v.region_3d; r.view_perspective = 'PERSP'; r.view_location = Vector(at); r.view_distance = dist; r.view_rotation = Quaternion((0, 0, 1), np.radians(turn))@Quaternion((1, 0, 0), np.radians(88))


def pixel(p):
    a, r = view(), region(); q = U.location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector(p)); H = bpy.context.window_manager.windows[0].height; return int(r.x+q[0]), int(H-(r.y+q[1]))


def mouse(*a): subprocess.Popen(['xdotool', *map(str, a)])
def tool(): return _tool()[0]


def _tool():
    import gc
    if 'tool' not in K:
        K['tool'] = next(o['_tool'] for o in gc.get_objects() if isinstance(o, dict) and '_tool' in o and '_live_last' in o)
    return K['tool']


def spot(bone, share, out):
    """A place on the skin beside a bone."""
    a = bpy.data.objects['HS_Rig']; b = a.pose.bones[bone]; p = a.matrix_world@b.head.lerp(b.tail, share); return np.array(p)+np.array(out)


def body(): return next(o for o in bpy.data.objects if o.type == 'MESH' and 'Press' in o.modifiers and o.name != 'HS_Face')


def deep():
    t = tool(); d = max((float(np.linalg.norm(k.press.d, axis=1).max()) for k in t.skins if k.press is not None), default=0.) if t else 0.; return d*1000


def watch():
    t = tool()
    if t:
        import time
        LOG.append((time.perf_counter(), deep(), bool(t.down), len(t.stage), float(np.mean(t.speed[-5:])) if t.speed else 0., t.note))
    return .02


def start(way):
    a = view()
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=a, region=region()):
        bpy.ops.hss.press('INVOKE_DEFAULT', way=way)


def hold(p, seconds, *more): x, y = pixel(p); mouse('mousemove', x+4, y+3, 'sleep', '.3', 'mousemove', x, y, 'sleep', '.4', 'mousedown', 1, 'sleep', seconds, *more, 'mouseup', 1)


def s0():
    a = view(); a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Body motion'; bpy.ops.hsr.pose(name='Standing'); bpy.app.timers.register(watch)
def s1(): look((.12, 0, .72), .62, 12)
def s2(): shot('p0'); K['rest'] = _points(); start('FINGER')
def s3(): p = spot('LeftUpperLeg', .72, (.0, -.07, 0)); K['p'] = p; LOG.clear(); hold(p, 9)
def s4(): pass
def s5(): pass
def s5a(): shot('p1'); print('DRAWN', _ticks(), flush=True)
def s6(): d = [x[1] for x in LOG if x[2]]; ok('mouse: a finger presses into the thigh', d and 6 < max(d) < 30, round(max(d or [0]), 1), 'mm'); ok('a quick double is shown while pressing', any(x[3] for x in LOG)); ok('the note says how hard', any('newton' in x[5] for x in LOG), next((x[5] for x in LOG[::-1] if x[2]), ''))
def s7(): pass
def s8(): pass
def s9(): pass
def s10():
    t = [x for x in LOG if x[2]]; e = max(i for i, x in enumerate(LOG) if x[2]); after = [(x[0]-LOG[e][0], x[1]) for x in LOG[e+1:]]; dt = np.diff([x[0] for x in t]); K['speed'] = dict(solver_ms=round(1e3*float(np.median([x[4] for x in t if x[4]])), 1)); ok('let go: she springs back', after and min(b for a, b in after if a < 3.) < 1.5, [(round(a, 2), round(b, 1)) for a, b in after[:60:4]]); print('SPEED', K['speed'], flush=True); shot('p2')
def s11(): mouse('key', 'Escape')
def s12(): ok('Esc ends the tool, the real body is back', tool() is None and not body().hide_viewport and not any(o.name.startswith('HS_Live') for o in bpy.data.objects)); d = np.abs(_points()-K['rest']).max(); ok('nothing is left in her shape', d < 2e-5, d); look((.42, 0, 1.22), .42, 20)
def s13(): start('HAND')
def s14(): p = spot('LeftUpperArm', .62, (.03, -.03, 0)); LOG.clear(); hold(p, 24)
def s15(): pass
def s15a(): pass
def s15b(): pass
def s15c(): pass
def s15d(): pass
def s15e(): pass
def s16(): shot('p3'); h = tool().hand; ok('mouse: a hand takes hold of her arm', h.shown and max(x[1] for x in LOG) > 3, round(max(x[1] for x in LOG), 1), {k: round(v, 2) for k, v in h.flex.items()}, round(h.gap, 3))
def s17(): pass
def s18(): t = [x for x in LOG if x[2]]; K['speed']['hand_ms'] = round(1e3*float(np.median([x[4] for x in t if x[4]])), 1); print('SPEED', K['speed'], flush=True)
def s19(): pass
def s20(): pass
def s21(): shot('p4'); mouse('key', 'Escape')
def s22(): look((0, -.02, 1.545), .36, 10)
def s23(): start('FINGER')
def s24(): LOG.clear(); f = bpy.data.objects['HS_Face']; hold(np.array(f.matrix_world@Vector((.034, -.02, -.042))), 6)
def s25(): pass
def s26(): shot('p5')
def s27(): ok('mouse: a finger presses into the cheek', 2 < max(x[1] for x in LOG) < 15, round(max(x[1] for x in LOG), 1))
def s28(): pass
def s29(): pass
def s30(): Q().live = False; mouse('key', 'Escape')
def s31(): ok('the tool is closed again', tool() is None); ok('nothing hidden is left behind', not bpy.data.objects['HS_Face'].hide_viewport and not body().hide_viewport)


def _ticks():
    t = [x for x in LOG if x[2]]; return f'{len(set(x[1] for x in t))} steps in {t[-1][0]-t[0][0]:.1f} s' if t else ''


def _points():
    e = body().evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices)*3, np.float32); e.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


STEPS = [globals()[f's{i}{c}'] for i in range(99) for c in ('', *'abcde') if f's{i}{c}' in globals()]; N = [0]


def run():
    if N[0] >= len(STEPS):
        (OUT/'window_press.json').write_text(json.dumps(dict(passed=sum(R.values()), of=len(R), results=R, speed=K.get('speed')), indent=1)); print(f'{sum(R.values())} of {len(R)}', flush=True); bpy.ops.wm.quit_blender(); return None
    i = N[0]; N[0] += 1
    try:
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=view(), region=region()):
            STEPS[i]()
    except Exception:
        ok(f'step {i}', False); traceback.print_exc()
    return 2.6


bpy.app.timers.register(run, first_interval=10.)
