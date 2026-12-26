"""Review sheets and the walk film for R5. Everything is rendered from the real models with the real rig: python review/make_sheets_r5.py [names]"""
import subprocess
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE/'review'), str(HERE.parent/'10_Head_Body/review')]; sys.dont_write_bytecode = True
import cv2                                                                                 # noqa: E402
import make_sheets_h1 as M                                                                 # noqa: E402
from stage_rig import Posed                                                                # noqa: E402
from rig import blend, motion                                                              # noqa: E402
from rig.core import both                                                                  # noqa: E402
M.TMP = Path('/tmp/r5'); M.TMP.mkdir(exist_ok=True); M.OUT = HERE/'review/sheets'; shot, sheet = M.shot, M.sheet

if __name__ == '__main__':
    want = sys.argv[1:]; do = lambda k: not want or k in want; S = Posed(clay=True, samples=22)
    if do('poses'):
        S.state({'height': .7}); rows, lab = [], []
        for part in (('Standing', 'Model', 'Contrapposto', 'Hands on hips'), ('Hands up', 'Sitting', 'Crouching', 'Walk')):
            r, l = [], []
            for n in part:
                S.pose(motion.walk(0.) if n == 'Walk' else n); r += [shot(S, v, (0, 0, 1.13 if part[0] == 'Hands up' else 1.0), 2.46 if part[0] == 'Hands up' else 2.16, (330, 620)) for v in ('front', 'front_left')]; l += [n, '']
            rows.append(r); lab.append(l)
        sheet('R5_1_Poses', 'The model figure in natural poses', ['Skeleton, skin weights, live corrective shapes and the joined head. Every picture is one press of a button in the file.'], rows, lab)
    if do('joints'):
        S.state({}); R = blend.rig(); C = (('Elbow, 135 degrees', both({'L.UpperArm': (0, 60, 0), 'L.LowerArm': (0, 0, -135)}), 'LeftLowerArm', 'left', .28), ('Knee, 130 degrees', both({'L.UpperLeg': (-90, 0, 0), 'L.LowerLeg': (130, 0, 0)}), 'LeftLowerLeg', 'left', .34), ('Hip, sitting', both({'L.UpperLeg': (-95, 0, 0), 'L.LowerLeg': (90, 0, 0)}), 'LeftUpperLeg', 'front_left', .46), ('Arm up', both({'L.Shoulder': (0, -20, 0), 'L.UpperArm': (0, -58, 0)}), 'LeftUpperArm', 'front', .42)); md = S.body.modifiers[blend.SHAPES]; A, B_ = [], []
        for t, p, j, v, h in C:
            S.pose(dict(angles=p)); c = tuple(S.arm.pose.bones[j].head)
            for on, out in ((False, A), (True, B_)):
                md.show_render = md.show_viewport = on; out.append(shot(S, v, c, h, (560, 480), 'relief'))
        md.show_render = md.show_viewport = True; sheet('R5_2_Joints', 'Bent joints: plain skinning and with the corrective shapes', ['Top: plain skinning. Bottom: flesh gives way around the bones, the knee cap and the point of the elbow keep their form.'], [A, B_], [[c[0] for c in C], ['']*4])
    if do('bodies'):
        r, l = [], []
        for t, s, q, p in (('Petite', dict(height=-.9), {}, 'Contrapposto'), ('Tall, slim', dict(height=.95, leg_length=.4), dict(body_fat=-.35, breast_size=-.4), 'Model'), ('Curvy', dict(height=.4), dict(body_fat=.45, body_fat_place=-.4, breast_size=.6), 'Hands on hips'), ('Fitness', dict(height=.4), dict(body_muscle=.6, body_fat=-.3, definition=.5), 'Model'), ('First body', {}, dict(model_figure=0.), 'Contrapposto'), ('Full', dict(height=.2), dict(body_fat=1.1, body_muscle=.2), 'Standing')):
            S.state(s, q).pose(p); r += [shot(S, v, (0, 0, .97), 2.06, (330, 640)) for v in ('front', 'front_right')]; l += [t, '']
        sheet('R5_3_Bodies', 'The same poses on other bodies', ['The joints are computed from the skin, so skeleton, feet and hands follow every slider.'], [r[:6], r[6:]], [l[:6], l[6:]])
    if do('walk'):
        S.state({'height': .7}); S.s.cycles.samples = 12; n = 32; F = []
        for i in range(n):
            S.pose(motion.walk(i/n)); a, b = (cv2.imread(str(shot(S, v, (0, 0, .93), 2.02, (480, 720)))) for v in ('left', 'front_left')); c = cv2.imread(str(shot(S, 'front', (0, 0, .93), 2.02, (400, 720)))); F.append(cv2.hconcat([a, b, c]))
        h, w = F[0].shape[:2]; f = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(M.OUT/'R5_4_Walk.mp4')], stdin=subprocess.PIPE)
        for _ in range(6):
            for x in F:
                f.stdin.write(x.tobytes())
        f.stdin.close(); f.wait(); print('film', M.OUT/'R5_4_Walk.mp4')
