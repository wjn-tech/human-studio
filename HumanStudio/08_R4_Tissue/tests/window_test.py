"""Mouse and keyboard test in a real Blender window (Linux with xdotool). Start with:
    blender --enable-autoexec --window-geometry 0 0 1600 1300 HS_Tissue_Lab_R4_1.blend --python tests/window_test.py
Painting, saving and reopening use a temporary copy, never the project files. Writes window_test.json and pictures to HS_WINDOW_OUT. Positions fit that window size and the default theme."""
import json
import os
import shutil
import subprocess
import tempfile
import traceback
from pathlib import Path
import bpy
import numpy as np
OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp')); R = {}; st = [0]; tries = [0]
sc = lambda: bpy.context.scene
q = lambda: sc().hs_tissue_r4


def lab():
    import hs_tissue_lab
    return hs_tissue_lab


def co():
    m = lab().body_of(sc()).data; a = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', a); return a


def want():
    b, m = lab().linked(sc()); return m.deform(b.slider_values(sc()), lab().values(sc()))[0].astype(np.float32).ravel()


def do(*a):
    subprocess.Popen(['xdotool', *map(str, a)])


click = lambda x, y: do('mousemove', x, y, 'sleep', .12, 'click', 1)
drag = lambda x, y, x2, y2=None: do('mousemove', x, y, 'sleep', .1, 'mousedown', 1, 'sleep', .05, *sum([['mousemove', int(x+(x2-x)*i/8), int(y+((y2 or y)-y)*i/8), 'sleep', .03] for i in range(1, 9)], []), 'sleep', .05, 'mouseup', 1)
shot = lambda n: subprocess.run(['import', '-window', 'root', str(OUT/f'{n}.png')])


class Wait(Exception):
    pass


def ok(n, c, note=''):
    if not c and tries[0] < 15:                                   # the window may still be busy: look again for a few seconds
        raise Wait
    R[n] = bool(c); print(('ok   ' if c else 'FAIL ')+n, note, flush=True)


rest = {}
TMP = Path(tempfile.mkdtemp())/'08_R4_Tissue'


def copy_project():
    here = Path(bpy.path.abspath('//')); shutil.copytree(here/'data', TMP/'data', ignore=shutil.ignore_patterns('edits')); (TMP/'runtime').mkdir()
    (TMP.parent/'03_Body_Blender').symlink_to(here.parent/'03_Body_Blender'); shutil.copytree(here/'blender', TMP/'blender'); shutil.copytree(here/'tissue', TMP/'tissue')
    q().folder = str(TMP); b, m = lab().linked(sc()); k = str(b.core_root(sc())); b._MODELS[k] = (m.body,)+tuple(b._MODELS[k][1:]); lab().connect(sc())


def choose():
    q().group = 'fat'; q().field = 'abdomen_lower'; q().side = 'L'; rest['f'] = lab().linked(sc())[1].data.fields['fat__abdomen_lower_L'].copy(); rest['g'] = [g.name for g in bpy.data.objects[lab().body_of(sc()).name].vertex_groups]


def kept():
    d = lab().linked(sc())[1].data; b = lab().body_of(sc()); e = np.abs(d.fields['fat__abdomen_lower_L']-rest['f'])
    ok('Keep saves the brush stroke for both sides', set(d.edited) == {'fat__abdomen_lower_L', 'fat__abdomen_lower_R'} and (e > .01).sum() > 20 and b.mode == 'OBJECT' and [g.name for g in b.vertex_groups] == rest['g'], f'{(e > .01).sum()} vertices')


def save():
    q().fat_abdomen = .5; q().muscle_deltoid = .4; sc().hs_body_lab.height = .3; rest['s'] = co(); bpy.ops.wm.save_as_mainfile(filepath=str(TMP/'saved.blend')); q().folder = ''; bpy.ops.wm.save_mainfile(); bpy.ops.wm.open_mainfile(filepath=str(TMP/'saved.blend'))


def reopened():
    ok('a reopened file keeps the shape and asks to connect again', lab().linked(sc()) is None and np.array_equal(co(), rest['s']) and abs(q().fat_abdomen-.5) < 1e-6)


def again():
    ok('connecting the reopened file changes nothing', lab().linked(sc()) is not None and np.array_equal(co(), rest['s']) and lab().project_folder(sc()) == TMP.resolve())


def zero():
    bpy.ops.hs_body_lab.reset(); ok('both panels back to zero give the master', np.array_equal(co(), rest['a']))


undo = lambda: do('mousemove', 700, 700, 'sleep', .15, 'key', 'ctrl+z')
STEPS = [
 lambda: click(1174, 128), None, lambda: (ok('Connect button', lab().linked(sc()) is not None), rest.update(a=co())), None, None,
 lambda: drag(1165, 426, 1252), None, lambda: ok('drag the belly slider', q().fat_abdomen > .3 and np.array_equal(co(), want()) and 'Waist' in q().sizes, f'{q().fat_abdomen:.2f}'), lambda: shot('w1_belly'),
 undo, None, lambda: ok('Ctrl+Z restores slider and body', q().fat_abdomen == 0 and np.array_equal(co(), rest['a'])),
 lambda: click(1164, 154), None, lambda: ok('Strong button', q().muscle_deltoid == 1 and np.array_equal(co(), want())), lambda: shot('w2_strong'),
 lambda: click(1212, 154), None, lambda: ok('Soft button', abs(q().fat_thigh-.5) < 1e-6 and q().muscle_deltoid == 0 and np.array_equal(co(), want())),
 lambda: click(1070, 154), None, lambda: ok('Default button gives the master back', np.array_equal(co(), rest['a'])),
 lambda: click(1108, 797), None, lambda: ok('All muscles map', 'muscles' in q().legend), lambda: shot('w3_muscles'),
 lambda: click(1113, 768), None, lambda: ok('Show on body', 'Skeletal' in q().legend), lambda: shot('w4_field'),
 lambda: drag(1165, 214, 1250), None, lambda: ok('slider while a field is shown', q().muscle_deltoid > .3 and np.array_equal(co(), want())), lambda: click(1268, 185), None, lambda: ok('small arrow resets muscle', q().muscle_deltoid == 0 and np.array_equal(co(), rest['a'])),
 lambda: click(1230, 768), None, lambda: ok('Hide', lab().VIEW not in lab().body_of(sc()).data.color_attributes and q().legend == ''),
 lambda: click(1055, 520), None, lambda: ok('left and right switch', q().split), lambda: shot('w5_split'), lambda: setattr(q(), 'split', False), copy_project, choose, None,
 lambda: click(1174, 885), None, None, lambda: ok('paint section opens', q().open_edit), lambda: click(1165, 914), None, None, lambda: ok('Start painting', q().painting == 'fat__abdomen_lower_L' and lab().body_of(sc()).mode == 'WEIGHT_PAINT'), lambda: shot('w6_paint'),
 lambda: drag(672, 470, 684, 505), None, lambda: shot('w7_stroke'), lambda: click(1117, 972), None, None, kept, lambda: shot('w8_kept'),
 save, None, reopened, lambda: click(1174, 128), None, None, again, lambda: click(1070, 154), None, zero, lambda: shot('w9_end'),
]


def tick():
    try:
        i = st[0]
        if i < len(STEPS):
            try:
                if STEPS[i]:
                    STEPS[i]()
            except Wait:
                tries[0] += 1; return .4
            st[0] += 1; tries[0] = 0; return 1.1
        (OUT/'window_test.json').write_text(json.dumps(dict(blender=bpy.app.version_string, passed=sum(R.values()), total=len(R), tests=R), indent=1)+'\n'); print(sum(R.values()), 'of', len(R), flush=True)
    except Exception:
        print(traceback.format_exc(), flush=True)
    shutil.rmtree(TMP.parent, ignore_errors=True); bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=2.5, persistent=True)
