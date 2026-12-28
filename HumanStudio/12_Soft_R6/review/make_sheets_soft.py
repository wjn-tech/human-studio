"""Review sheets and film of the soft tissue. Everything is rendered from HS_Character.blend by Blender, always with the sportswear:
    python review/make_sheets_soft.py [figures movement film]        about 10 minutes, the film about 40"""
import importlib.util
import math
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'11_Rig_R5'), str(ROOT/'08_R4_Tissue'), str(ROOT/'08_R4_Tissue/blender'), str(ROOT/'10_Head_Body/review')]; sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
import make_sheets_h1 as L                                                                 # noqa: E402
import numpy as np                                                                         # noqa: E402
from mathutils import Vector                                                               # noqa: E402

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'11_Rig_R5/HS_Character.blend'), use_scripts=False)
import hs_tissue_lab as T                                                                  # noqa: E402
from rig import blend as B, face_blend as FB, face_motion as FM, motion                    # noqa: E402
from soft import blend as X, moves as V                                                    # noqa: E402

s = bpy.context.scene; O = bpy.data.objects; TMP = Path('/tmp/r6soft'); TMP.mkdir(exist_ok=True); (HERE/'review/sheets').mkdir(exist_ok=True); L.OUT = HERE/'review/sheets'
if not hasattr(bpy.types.Scene, 'hs_tissue_r4'):
    T.register()
lab, model = T.connect(s); X.lab = lambda _: (T, lab, model)


def panel(name, path):
    q = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m


P, W = panel('hs_pose_panel', ROOT/'11_Rig_R5/rig_panel.py'), panel('hs_soft_panel', HERE/'soft_panel.py'); P.pack = lambda: (B, motion); P.lab = X.lab; P.more = lambda: V; W.pack = lambda: (B, X, V); W.register(); arm = O['HS_Rig']; X.dressed(True); P.follow_first(s)


def look(name, **soft):
    _, t, b = next(x for x in W.LOOKS if x[0] == name)
    for k in lab.slider_values(s):
        lab._write_control(s.hs_body_lab, k, b.get(k, 0.))
    T.set_values(s, dict(t)); P.follow(s, True)
    for k in ('chest', 'hips', 'limbs', 'body', 'calm'):
        setattr(s.hs_soft, k, soft.get(k, 1.))


def pose(name, on=True):
    P.play(s, name); R = B.rig(); M = X.matrices(arm, R)
    if on:
        W.pose(s, B, X, 'x')
    else:
        S, g, _ = X.ready(s, W.choice(s.hs_soft), R, M); X.sit(S, g, name == 'Sitting'); X.rest(np.zeros((S.all, 3)))


def move(name):
    P.play(s, name); X.hide(O[X.STOOL], True); j = X.Loop(s, W.choice(s.hs_soft), B.rig(), V.MOVES.get(name, motion.walk), V.LENGTH[name])
    while j.go(5.) < 1.:
        pass
    X.film(j.result(), 1, True, 'x'); return V.LENGTH[name]


def stage(size, samples):
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 4; s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 95; bpy.data.collections['HAIR'].hide_render = not HAIR


def camera(turn, middle, height, lens=70.):
    """From the front (0) turned to her left side, looking level at `middle`, showing `height` metres."""
    c = O.get('HS review camera')
    if c is None:
        c = bpy.data.objects.new('HS review camera', bpy.data.cameras.new('HS review camera')); s.collection.objects.link(c)
    c.data.lens = lens; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24.; d = height*lens/24.; a = math.radians(turn); t = Vector((0, 0, middle)); c.location = t+Vector((math.sin(a)*d, -math.cos(a)*d, .05)); c.rotation_euler = (t-c.location).to_track_quat('-Z', 'Y').to_euler(); s.camera = c


def shot(name):
    f = TMP/f'{name}.jpg'; s.render.filepath = str(f); bpy.ops.render.render(write_still=True); return f


HAIR = True
if __name__ == '__main__':
    want = sys.argv[1:]; do = lambda k: not want or k in want; FB.apply(FM.expression('Soft smile'))
    if 'try' in want:
        look('Hourglass'); move('Run'); s.frame_set(9); stage((420, 640), 8); camera(38, .98, 1.75)
        for HAIR in (True, False):
            stage((420, 640), 8); t = time.time(); shot(f'try{int(HAIR)}'); s.frame_set(10); t1 = time.time(); shot(f'try{int(HAIR)}b'); print('TRY', HAIR, round(t1-t, 1), round(time.time()-t1, 1), flush=True)
    if do('figures'):
        rows = []; names = [n for n, _, _ in W.LOOKS]
        for turn in (18, 86):
            r = []
            for n in names:
                look(n); pose('Contrapposto' if turn < 40 else 'Standing'); stage((330, 700), 24); camera(turn, .90, 1.92); r.append(shot(f'f_{turn}_{n}'.replace(' ', '_').replace(',', '')))
            rows.append(r)
        L.sheet('R6_1_Ready_figures', 'Ready figures, one click each', ['Fuller bust, lift and closer together are new sliders. The sportswear is part of the file and fits every figure.'], rows, [names, ['']*len(names)])
    if do('movement'):
        look('Hourglass'); rows = []
        for what, turn, mid, high, at in (('Run', 80, .92, 1.98, (2, 7, 12, 17)), ('Jump', 62, 1.02, 2.16, (13, 25, 32, 36))):
            move(what); stage((400, 640), 24); camera(turn, mid, high); r = []
            for f in at:
                s.frame_set(f); r.append(shot(f't_{what}{f}'))
            rows.append(r)
        L.sheet('R6_2_Run_and_jump', 'Run and jump', ['The soft parts follow every movement. The film shows it better than still pictures.'], rows, [['Run, landing', 'Pushing off', 'Landing on the other foot', 'Pushing off'], ['Jump, bending', 'In the air', 'Landing', 'Catching the weight']])
    if 'film' in want:
        shots = [('Hourglass', 'Run', 1., 38, .92, 2.00, 4), ('Hourglass', 'Walk', 1., 28, .92, 2.00, 3), ('Hourglass', 'Run', .11, 38, .92, 2.00, 3), ('Hourglass', 'Turn', 1., 12, .92, 2.00, 1), ('Hourglass', 'Jump', 1., 38, 1.00, 2.24, 2), ('Model, fuller', 'Run', 1., 38, .92, 2.00, 4)]; text = ['Hourglass, run', 'Walk', 'Run, sports bra', 'Turn and stop', 'Jump', 'Model fuller, run']; films = []
        for i, (who, what, chest, turn, mid, high, times) in enumerate(shots):
            n = V.LENGTH[what]
            if not all((TMP/f'm{i}_{f:03d}.jpg').exists() for f in range(1, n+1)):
                look(who, chest=chest); move(what); stage((432, 720), 6); camera(turn, mid, high)
                for f in range(1, n+1):
                    if not (TMP/f'm{i}_{f:03d}.jpg').exists():
                        s.frame_set(f); shot(f'm{i}_{f:03d}')
            print('FILM', i, flush=True); films.append((i, n, times, text[i]))
        lst = TMP/'list.txt'; k = 0; import cv2
        for i, n, times, t in films:
            for _ in range(times):
                for f in range(1, n+1):
                    im = cv2.imread(str(TMP/f'm{i}_{f:03d}.jpg')); cv2.putText(im, t, (18, 700), cv2.FONT_HERSHEY_DUPLEX, .62, (60, 60, 60), 1, cv2.LINE_AA); cv2.imwrite(str(TMP/f'o_{k:04d}.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 96]); k += 1
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', str(TMP/'o_%04d.jpg'), '-frames:v', str(k), '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(L.OUT/'R6_3_Movement.mp4')], check=True); print('PICTURES', k)
