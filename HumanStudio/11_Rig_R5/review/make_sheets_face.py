"""Review sheets and the talking film for the moving face. Everything is rendered from HS_Character.blend:  python review/make_sheets_face.py [expressions faces clay film [FROM TO]]"""
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(HERE/'review'), str(ROOT/'10_Head_Body/review')]; sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
import make_sheets_h1 as L                                                                 # noqa: E402
from mathutils import Vector                                                               # noqa: E402

bpy.ops.wm.open_mainfile(filepath=str(HERE/'HS_Character.blend'), use_scripts=False)
from rig import face_blend as FB, face_motion as M                                     # noqa: E402
O = bpy.data.objects; s = bpy.context.scene; TMP = Path('/tmp/r5face'); TMP.mkdir(exist_ok=True); L.OUT = HERE/'review/sheets'; arm = O['HS_Rig']; fp = O['FACE_PANEL']; START = {k: fp[k] for k in fp.keys() if isinstance(fp[k], (int, float))}


def stage(size, samples, hair):
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 95; bpy.data.collections['HAIR'].hide_render = not hair


def camera(turn=8., dist=.62, lens=85., down=.030):
    c = O.get('HS review camera')
    if c is None:
        c = bpy.data.objects.new('HS review camera', bpy.data.cameras.new('HS review camera')); s.collection.objects.link(c)
    b = arm.pose.bones; t = (b['LeftEye'].head+b['RightEye'].head)/2+Vector((0, .03, -down)); a = math.radians(turn); c.data.lens = lens; c.location = t+Vector((math.sin(a)*dist, -math.cos(a)*dist, .01)); c.rotation_euler = (t-c.location).to_track_quat('-Z', 'Y').to_euler(); s.camera = c


def person(i):
    for k, x in START.items():
        fp[k] = x
    for j, n in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4')):
        fp['Preset_'+n] = float(i == j)
    if 'Refine' in fp.keys():
        fp['Refine'] = 1.
    fp.update_tag(); bpy.context.view_layer.update()


def shot(name):
    f = TMP/f'{name}.jpg'; s.render.filepath = str(f); bpy.ops.render.render(write_still=True); return f


def clay():
    for n in ('HS_Skin', 'HS_Lips'):
        m = bpy.data.materials[n].node_tree; p = m.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.42, .40, .38, 1.); p.inputs['Roughness'].default_value = .5; out = next(x for x in m.nodes if x.type == 'OUTPUT_MATERIAL' and x.is_active_output)
        if 'HS Lines bump' in m.nodes:
            m.links.new(m.nodes['HS Lines bump'].outputs[0], p.inputs['Normal']); m.nodes['Bump'].inputs['Strength'].default_value = 0.
        m.links.new(p.outputs[0], out.inputs['Surface'])
    for o in O:
        if o.name.startswith(('HS_EyeMakeup', 'HS_Lashes', 'HS_Brows')):
            o.driver_remove('hide_render'); o.hide_render = True
    bpy.data.collections['HAIR'].hide_render = True


def take():
    """Eight seconds of the voice sample, then five expressions with soft changes and live eyes."""
    import numpy as np
    d = HERE/'data/voice'; tr = [tuple(x) for x in json.loads((d/'Sample_sentence.json').read_text())['sounds']]; a = M.mix(M.speech(tr), 'Soft smile', .6); n = 226; seq = ('Soft smile', 'Laugh', 'Surprise', 'Doubt', 'Wink', 'Soft smile'); hold = 27; total = n+hold*len(seq); live = M.alive(total, 11, loop=False); out = []
    for i in range(total):
        if i < n:
            e = {k: float(v[min(i, len(v)-1)]) for k, v in a.items() if k != 'head'}; h = np.asarray(a['head'][min(i, len(a['side'])-1)])*1.; last = e
        else:
            j, q = divmod(i-n, hold); x = min(q/9., 1.); x = x*x*(3-2*x); new = M.expression(seq[j]); old = M.expression(seq[j-1]) if j else last; e = {k: old.get(k, 0.)*(1-x)+new.get(k, 0.)*x for k in {*old, *new}}; h = np.zeros(3)
            for k in ('eyeBlinkLeft', 'eyeBlinkRight'):
                e[k] = max(e.get(k, 0.), float(live[k][i]))
            for k in ('side', 'up'):
                e[k] = e.get(k, 0.)+.5*float(live[k][i])
        out.append((e, h))
    k = 30/24; film = []                                            # the film runs at 24 pictures a second
    for i in range(int((total-1)/k)):
        j, x = divmod(i*k, 1.); (a_, h0), (b_, h1) = out[int(j)], out[int(j)+1]; film.append(({n_: a_.get(n_, 0.)*(1-x)+b_.get(n_, 0.)*x for n_ in {*a_, *b_}}, h0*(1-x)+h1*x))
    return film


if __name__ == '__main__':
    want = sys.argv[1:]; do = lambda k: not want or k in want; person(1); sheets = []
    if do('expressions'):
        stage((430, 500), 28, False); camera(8., .70); names = ('Neutral', 'Soft smile', 'Laugh', 'Surprise', 'Sad', 'Angry', 'Disgust', 'Wink', 'Kiss', 'Doubt', 'Thinking', 'Dreamy'); r = []
        for n in names:
            FB.apply(M.expression(n)); r.append(shot('e_'+n.replace(' ', '_')))
        L.sheet('R5_5_Expressions', 'Expressions, one press of a button each', ['Real render of the character file, without hair. The paint of the face is still the first one, its repainting comes with the materials.'], [r[i:i+4] for i in (0, 4, 8)], [list(names[i:i+4]) for i in (0, 4, 8)])
    if do('faces'):
        stage((430, 500), 28, False); rows, lab = [], []
        for i in (2, 3, 4):
            person(i); camera(-10., .62); r = []
            for n in ('Neutral', 'Smile', 'Surprise', 'Eyes closed'):
                FB.apply(M.expression(n)); r.append(shot(f'f{i}_'+n.replace(' ', '_')))
            rows.append(r); lab.append([f'Face {i}, neutral', 'Smile', 'Surprise', 'Eyes closed'])
        L.sheet('R5_6_Other_faces', 'The same movements on the other three faces', ['Lids close the opening that each face has. Nothing is adjusted by hand per face.'], rows, lab); person(1)
    if do('clay'):
        stage((430, 500), 28, False); clay(); r, names = [], ('Neutral', 'Laugh', 'Disgust', 'Surprise', 'Eyes closed', 'Kiss', 'Sad', 'Angry')
        for i, n in enumerate(names):
            camera(32. if i < 4 else 6., .60); FB.apply(M.expression(n)); r.append(shot('c_'+n.replace(' ', '_')))
        L.sheet('R5_7_Clay', 'Plain grey: the shape itself', ['No paint, no brows, no lashes. Fine lines on forehead and between the brows are part of the skin material.'], [r[:4], r[4:]], [list(names[:4]), list(names[4:])])
    if do('film') and 'film' in want:
        k = want.index('film'); T = take(); a, b = (int(want[k+1]), int(want[k+2])) if len(want) > k+2 else (0, len(T)); stage((544, 640), 6, False); s.cycles.max_bounces = 4; camera(10., .74); base = arm.pose.bones['Head'].rotation_quaternion.copy()
        import mathutils
        for i in range(a, min(b, len(T))):
            f = TMP/f'film_{i:04d}.jpg'
            if f.exists():
                continue
            e, h = T[i]; FB.apply(e, update=False); r = [math.radians(float(x)) for x in h]; q = mathutils.Euler((r[0], r[2], r[1])).to_quaternion(); arm.pose.bones['Head'].rotation_quaternion = base@q; bpy.context.view_layer.update(); shot(f'film_{i:04d}')
        if all((TMP/f'film_{i:04d}.jpg').exists() for i in range(len(T))):
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', str(TMP/'film_%04d.jpg'), '-i', str(HERE/'data/voice/Sample_sentence.wav'), '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(L.OUT/'R5_8_Talking.mp4')], check=True)
        print('FRAMES', len(T))
