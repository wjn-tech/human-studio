"""Test of the tab Skin in a real Blender window: the look buttons with the real mouse, the live view in colours, undo, random look, save and load.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_skin.py
Linux with xdotool and ImageMagick. A picture is taken from the screen itself and fails when it is empty. The live view is also searched for white places: the preview engine once showed the wet edge of the eye pure white."""
import json
import os
import subprocess
import tempfile
import time
import traceback
from pathlib import Path

import bpy
import numpy as np

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R, X = {}, {}; H = lambda: bpy.data.objects['HS_SKIN']


def ok(name, x, *info): R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)


def shot(n):
    f = OUT/f'{n}.png'; subprocess.run(['import', '-window', 'root', str(f)]); x = subprocess.run(['identify', '-format', '%k', str(f)], capture_output=True, text=True).stdout; ok(f'picture {n} shows something', x.isdigit() and int(x) > 200, x, 'colours')


def pixels(n):
    im = bpy.data.images.load(str(OUT/f'{n}.png')); w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, :3]; bpy.data.images.remove(im); return a


def view(): return next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D')


def click(x, y): subprocess.Popen(['xdotool', 'mousemove', str(x+3), str(y+2), 'sleep', '.12', 'mousemove', str(x), str(y), 'sleep', '.9', 'mousedown', '1', 'sleep', '.25', 'mouseup', '1'])


def run(op, **k):
    a = view()
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=a, region=next(r for r in a.regions if r.type == 'WINDOW')):
        return op(**k)


def face(n):
    """The part of the picture with her head: not the side panel, not the lists on the right."""
    a = view(); ui = next(r for r in a.regions if r.type == 'UI'); H_ = pixels(n); top = H_.shape[0]-(a.y+a.height); return H_[top+90:top+a.height-40, a.x+90:ui.x-20]


def s0():
    ok('the panel Skin is there', hasattr(bpy.types, 'HSK_PT_main')); a = view(); a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Skin'; run(bpy.ops.hsf.view, kind='HEAD'); run(bpy.ops.hsk.view, kind='MATERIAL')
def s1():                                                              # drawn by software the shaders take a while the first time
    X['wait'] = X.get('wait', 0)+1
    if X['wait'] < 14:
        n[0] -= 1
def s2(): shot('k1'); X['a'] = face('k1'); click(*EVENING)
def s3(): pass
def s4():
    shot('k2'); X['b'] = face('k2'); ok('mouse: the button Evening paints the lips', H()['lipstick'] > .9 and H()['shadow'] > .8, round(H()['lipstick'], 2)); d = np.abs(X['a']-X['b']).max(-1); ok('the live view changes with it', (d > .10).sum() > 300, int((d > .10).sum()), 'pixels')
    for n in 'ab':
        w = (X[n].min(-1) > .97); ok(f'no white places in the live view ({n})', w.sum() < 120, int(w.sum()), 'pixels')
    skin = X['a'][(X['a'][..., 0] > X['a'][..., 2]+.05) & (X['a'][..., 0] > .45)]; ok('the live view shows skin colour', len(skin) > 20000, len(skin), skin.mean(0).round(2).tolist() if len(skin) else ''); bpy.ops.ed.undo_push(message='test')
def s5(): run(bpy.ops.hsk.look, look='Honey')
def s6():
    ok('the look Honey is dark skin', H()['tone'] > .5); bpy.context.scene.hs_skin.only = True; run(bpy.ops.hsk.look, look='Porcelain'); ok('Makeup only leaves the skin tone', H()['tone'] > .5 and abs(H()['lipstick']-.6) < 1e-6, round(H()['tone'], 2)); t = H()['tone']; run(bpy.ops.hsk.chance); ok('a random look with Makeup only leaves the person', H()['tone'] == t); bpy.context.scene.hs_skin.only = False
    was = [H()['lipstick'], H()['tone']]; run(bpy.ops.hsk.chance); f = Path(tempfile.mkdtemp())/'x.json'; v = {k: (tuple(H()[k]) if hasattr(H()[k], '__len__') else H()[k]) for k in ('tone', 'lipstick', 'lipstick_colour', 'iris')}; ok('a random look changes the person', v['tone'] != was[1], round(v['tone'], 2)); run(bpy.ops.hsk.save, filepath=str(f)); run(bpy.ops.hsk.look, look='Natural'); run(bpy.ops.hsk.load, filepath=str(f)); ok('save and load bring a look back', all(np.allclose(tuple(H()[k]) if hasattr(v[k], '__len__') else H()[k], v[k], atol=1e-6) for k in v))
    f.write_text('{"values": 3}')
    try:
        run(bpy.ops.hsk.load, filepath=str(f)); ok('a wrong file is refused', False)
    except RuntimeError as e:
        ok('a wrong file is refused', 'not a saved look' in str(e))
    run(bpy.ops.hsk.colour, what='freckles', name='A few'); run(bpy.ops.hsk.look, look='Sun kissed'); run(bpy.ops.hsk.chance); ok('freckles come and go only by their own button', abs(H()['freckles']-.3) < 1e-6); run(bpy.ops.hsk.colour, what='freckles', name='None'); ok('and None takes them away', H()['freckles'] == 0.)
    for w, n, k in (('tone', 'Deep', 'tone'), ('iris', 'Green', 'iris'), ('mark', 'Cheek', 'mark'), ('shadow_colour', 'Blue', 'shadow_colour')):
        run(bpy.ops.hsk.colour, what=w, name=n)
    ok('small colour buttons work', H()['tone'] == .8 and abs(H()['iris'][1]-.22) < 1e-6 and H()['mark'] >= .8 and abs(H()['shadow_colour'][2]-.2) < 1e-6)
def s7(): run(bpy.ops.hsk.look, look='Ebony')
def s8(): pass
def s9(): shot('k3'); w = face('k3').min(-1) > .97; ok('no white places on deep skin', w.sum() < 160, int(w.sum()), 'pixels'); run(bpy.ops.ed.undo_push, message='a'); run(bpy.ops.hsk.look, look='Rose'); run(bpy.ops.ed.undo_push, message='b'); run(bpy.ops.ed.undo)
def s10(): ok('undo brings the look before back', H()['tone'] > .8, round(H()['tone'], 2)); run(bpy.ops.hsk.look, look='Soft glam'); run(bpy.ops.hse.set, name='Laugh')
def s11(): pass
def s12(): shot('k4'); w = face('k4').min(-1) > .97; ok('laughing: no white places but the shine on teeth and eyes', w.sum() < 400, int(w.sum()), 'pixels'); run(bpy.ops.hse.set, name='Neutral'); run(bpy.ops.hsk.view, kind='SOLID')
def s13(): ok('back to the shape view', view().spaces.active.shading.type == 'SOLID')


EVENING = tuple(map(int, os.environ.get('HS_EVENING', '1154,224').split(','))); STEPS = [globals()[f's{i}'] for i in range(14)]; n = [0]


def tick():
    try:
        STEPS[n[0]]()
    except Exception as e:
        ok(f'step {n[0]}', False, repr(e)); traceback.print_exc()
    n[0] += 1
    if n[0] < len(STEPS):
        return 6.
    print(f'{sum(R.values())} of {len(R)}', flush=True); (OUT/'window_skin.json').write_text(json.dumps(dict(blender=bpy.app.version_string, passed=sum(R.values()), of=len(R), tests=R), indent=1)+'\n'); bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=6.)
