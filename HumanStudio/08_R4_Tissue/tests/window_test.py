"""Mouse and keyboard test in a real Blender window (Linux with xdotool). Start with:
    blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Tissue_Lab_R4_5b.blend --python tests/window_test.py
Painting, saving and reopening use a temporary copy, never the project files. Writes window_test.json and pictures to HS_WINDOW_OUT. Positions fit that window size and the default theme.
The pointer rests a moment before each press, because without a graphics card the window redraws slowly. The material preview runs with one sample, so that the test also works on a machine without a graphics card."""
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


click = lambda x, y: do('mousemove', x+3, y+2, 'sleep', .12, 'mousemove', x, y, 'sleep', .7, 'mousedown', 1, 'sleep', .08, 'mouseup', 1)
drag = lambda x, y, x2, y2=None: do('mousemove', x-4, y+2, 'sleep', .1, 'mousemove', x, y, 'sleep', .7, 'mousedown', 1, 'sleep', .08, *sum([['mousemove', int(x+(x2-x)*i/8), int(y+((y2 or y)-y)*i/8), 'sleep', .06] for i in range(1, 9)], []), 'sleep', .15, 'mouseup', 1)
enter = lambda x, y, t: do('mousemove', x-4, y+2, 'sleep', .1, 'mousemove', x, y, 'sleep', .7, 'keydown', 'ctrl', 'mousedown', 1, 'sleep', .08, 'mouseup', 1, 'keyup', 'ctrl', 'sleep', .5, 'key', 'ctrl+a', *sum([['key', {'.': 'period', '-': 'minus'}.get(c, c), 'sleep', .06] for c in t], []), 'key', 'Return')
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
    bpy.ops.hs_tissue_r4.hide(); q().fat_abdomen = .5; q().muscle_deltoid = .4; q().definition = .5; sc().hs_body_lab.height = .3; rest['s'] = co(); bpy.ops.wm.save_as_mainfile(filepath=str(TMP/'saved.blend')); q().folder = ''; bpy.ops.wm.save_mainfile(); bpy.ops.wm.open_mainfile(filepath=str(TMP/'saved.blend'))


def reopened():
    ok('a reopened file keeps the shape and asks to connect again', lab().linked(sc()) is None and np.array_equal(co(), rest['s']) and abs(q().fat_abdomen-.5) < 1e-6 and lines_on())


def again():
    ok('connecting the reopened file changes nothing', lab().linked(sc()) is not None and np.array_equal(co(), rest['s']) and lab().project_folder(sc()) == TMP.resolve() and lines_on() and Path(bpy.data.images[lab().LINES].filepath).parent.is_dir())


def zero():
    bpy.ops.hs_body_lab.reset(); ok('both panels back to zero give the master', np.array_equal(co(), rest['a']) and not lines_on())


def lines_on():
    b = next(o for o in sc().objects if o.name.startswith('Body Canonical')); return all(m.material.name == lab().LINES for m in b.material_slots)          # must not connect by itself


undo = lambda: do('mousemove', 700, 1100, 'sleep', .15, 'key', 'ctrl+z')
kg = lambda: lab().linked(sc())[1].composition(lab().linked(sc())[0].slider_values(sc()), lab().values(sc()))['weight_kg']
STEPS = [
 lambda: setattr(sc().eevee, 'taa_samples', 1), lambda: click(1174, 128), None, lambda: (ok('Connect button', lab().linked(sc()) is not None), rest.update(a=co())), None, None,
 lambda: drag(1165, 375, 1240), None, lambda: ok('drag Body fat', q().body_fat > .3 and np.array_equal(co(), want()) and 'Waist' in q().sizes, f'{q().body_fat:.2f}'), lambda: shot('w1_fat'),
 undo, None, lambda: ok('Ctrl+Z restores slider and body', q().body_fat == 0 and np.array_equal(co(), rest['a'])),
 lambda: click(1174, 674), None, lambda: ok('Single fat areas opens', q().open_fat), lambda: drag(1165, 786, 1252), None, lambda: ok('drag the belly slider', q().fat_abdomen > .3 and np.array_equal(co(), want()), f'{q().fat_abdomen:.2f}'),
 lambda: click(1054, 909), None, lambda: ok('left and right switch', q().split), lambda: shot('w2_split'), lambda: setattr(q(), 'split', False), lambda: click(1174, 674), None, lambda: ok('and closes again', not q().open_fat),
 lambda: click(1174, 638), None, lambda: ok('Single muscles opens', q().open_muscle), lambda: drag(1165, 688, 1250), None, lambda: ok('drag the shoulder slider', q().muscle_deltoid > .3 and np.array_equal(co(), want())), lambda: click(1174, 638), None,
 lambda: click(1164, 176), None, None, lambda: ok('Strong button shows the lines', abs(q().body_muscle-.8) < 1e-6 and q().muscle_deltoid == 0 and q().definition == .5 and lines_on() and np.array_equal(co(), want())), lambda: shot('w3_strong'),
 lambda: click(1267, 515), None, lambda: ok('the eye hides the lines', not q().lines and not lines_on()), lambda: click(1267, 515), None, lambda: ok('the eye shows them again', q().lines and lines_on()),
 None, None, lambda: click(1085, 222), None, lambda: ok('Heavy button goes past 1', abs(q().body_fat-1.6) < 1e-6 and not lines_on() and np.array_equal(co(), want())), lambda: shot('w4_heavy'),
 lambda: click(1164, 222), None, lambda: ok('Pear button', q().body_fat_place < -.5 and np.array_equal(co(), want())), lambda: shot('w5_pear'),
 lambda: click(1059, 544), None, lambda: (ok('Keep the weight switches on', q().keep and abs(q().target-kg()) < .05), rest.update(kg=q().target)), lambda: shot('w6_keep_on'), None, lambda: enter(1165, 330, '0.8'), None, None, lambda: ok('type a muscle value: same weight, less fat', abs(q().body_muscle-.8) < 1e-6 and q().body_fat < 1.05 and abs(kg()-rest['kg']) < .06 and np.array_equal(co(), want()), f'{kg():.2f} kg'), lambda: shot('w6_keep'),
 lambda: click(1085, 154), None, lambda: ok('button Model (start) gives the start back', not q().keep and np.array_equal(co(), rest['a'])),
 lambda: click(1059, 573), None, lambda: ok('switch Areas act on each other', not q().linked and np.array_equal(co(), rest['a'])), lambda: click(1059, 573), None, lambda: ok('and on again', q().linked),
 lambda: setattr(q(), 'body_fat', 1.), lambda: click(1200, 602), None, lambda: do('key', 'Up', 'sleep', .3, 'key', 'Return'), None, lambda: (ok('the list Smooth can be used with the keyboard', q().edges != 'USED' and np.array_equal(co(), want()), q().edges), setattr(q(), 'edges', 'USED')), lambda: shot('w6_smooth'), lambda: click(1085, 154), None,
 lambda: drag(1120, 420, 1190), None, lambda: ok('dragging the slider Breast size makes them fuller', q().breast_size > .2 and np.array_equal(co(), want()), round(q().breast_size, 2)), lambda: shot('w6_breast'), lambda: click(1085, 154), None,
 lambda: drag(1120, 444, 1190), None, lambda: ok('dragging Fuller bust makes them fuller still', q().bust > .2 and np.array_equal(co(), want()), round(q().bust, 2)), lambda: click(1085, 154), None, lambda: ok('and the start is back', q().bust == 0 and np.array_equal(co(), rest['a'])),
 lambda: drag(1120, 515, 1190), None, lambda: ok('drag Definition', q().definition > .3 and lines_on() and np.array_equal(co(), rest['a']), f'{q().definition:.2f}'), lambda: click(1085, 154), None,
 lambda: click(1174, 878), None, lambda: ok('data section opens', q().open_data), None,
 lambda: click(1108, 1007), None, lambda: ok('All muscles map', 'muscles' in q().legend), lambda: shot('w7_muscles'),
 lambda: click(1113, 978), None, lambda: ok('Show on body', 'Skeletal' in q().legend), lambda: shot('w8_field'),
 lambda: drag(1165, 330, 1250), None, lambda: ok('slider while a field is shown', q().body_muscle > .3 and np.array_equal(co(), want())), lambda: click(1268, 277), None, lambda: ok('small arrow resets the build', q().body_muscle == 0 and np.array_equal(co(), rest['a'])),
 lambda: click(1230, 978), None, lambda: ok('Hide', lab().VIEW not in lab().body_of(sc()).data.color_attributes and q().legend == ''), copy_project, choose, None,
 lambda: click(1174, 1095), None, None, lambda: ok('paint section opens', q().open_edit), lambda: click(1165, 1124), None, None, lambda: ok('Start painting', q().painting == 'fat__abdomen_lower_L' and lab().body_of(sc()).mode == 'WEIGHT_PAINT'), lambda: shot('w9_paint'),
 lambda: drag(672, 640, 684, 675), None, lambda: shot('w10_stroke'), lambda: click(1117, 1182), None, None, kept, lambda: shot('w11_kept'),
 save, None, reopened, lambda: click(1174, 128), None, None, again, lambda: click(1085, 154), None, zero, lambda: shot('w12_end'),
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
            st[0] += 1; tries[0] = 0; return 1.4
        (OUT/'window_test.json').write_text(json.dumps(dict(blender=bpy.app.version_string, passed=sum(R.values()), total=len(R), tests=R), indent=1)+'\n'); print(sum(R.values()), 'of', len(R), flush=True)
    except Exception:
        print(traceback.format_exc(), flush=True)
    shutil.rmtree(TMP.parent, ignore_errors=True); bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=2.5, persistent=True)
