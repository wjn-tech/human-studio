"""Review sheets for H2: face and neck follow body fat, repair of the neck. Renders of the real models: python review/make_sheets_h2.py [names]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review')); sys.dont_write_bytecode = True
import make_sheets_h1 as M                                                                 # noqa: E402
from stage_join import Figure                                                              # noqa: E402
M.TMP = Path('/tmp/h2'); M.TMP.mkdir(exist_ok=True); shot, sheet = M.shot, M.sheet
FAT = (('leanest', -1.), ('default', 0.), ('soft, 0.5', .5), ('full, 1.0', 1.), ('heavy, 1.6', 1.6), ('fullest, 2.0', 2.))

if __name__ == '__main__':
    want = sys.argv[1:]; do = lambda k: not want or k in want
    if any(map(do, ('before', 'steps', 'builds', 'dents', 'amount'))):
        S = Figure(clay=True, samples=28)
    if do('before'):
        R, L = [], []
        for on, t in ((0., 'before'), (1., 'now')):
            S.state({}, dict(body_muscle=.3, body_fat=1.6), on); R.append([shot(S, 'front', (0, 0, .885), 1.84, (420, 640)), *(shot(S, v, (0, 0, 1.52), .46, (560, 640)) for v in ('front', 'front_right', 'right'))]); L.append([f'heavy, {t}', '', '', ''])
        S.state(); sheet('H2_1_Before_And_Now', 'Heavy build: face and neck before and now', ['Top: slim face and neck stayed on a heavy body. Bottom: cheeks, jaw, chin and neck follow the body fat.'], R, L)
    if do('steps'):
        r1, r2, l = [], [], []
        for t, f in FAT:
            S.state({}, dict(body_fat=f) if f else {}); r1.append(shot(S, 'front', (0, 0, 1.52), .46, (430, 480))); r2.append(shot(S, 'right', (0, 0, 1.52), .46, (430, 480))); l.append(t)
        S.state(); sheet('H2_2_Steps', 'From the leanest to the fullest body', ['Face 1. Only the slider Body fat changes.'], [r1, r2], [l, ['']*6])
    if do('builds'):
        sys.path.insert(0, str(HERE.parent/'08_R4_Tissue/blender')); import hs_tissue_lab as T; pre = {a: c for a, b, c in T.PRESETS}; r1, r2, l = [], [], []
        for a in ('SLIM', 'ATHLETIC', 'SOFT', 'PEAR', 'APPLE', 'HEAVY'):
            S.state({}, pre[a]); r1.append(shot(S, 'front', (0, 0, .885), 1.84, (430, 700))); r2.append(shot(S, 'front_right', (0, 0, 1.52), .46, (430, 480))); l.append(a.capitalize())
        S.state(); sheet('H2_3_Builds', 'The builds with their own face', ['The fat of chest, back and upper arms decides. A pear build keeps a slimmer face than an apple build.'], [r1, r2], [l, ['']*6])
    if do('amount'):
        r = []
        for a in (0., .5, 1.):
            S.state({}, dict(body_muscle=.3, body_fat=1.6), a); r += [shot(S, v, (0, 0, 1.52), .46, (430, 480)) for v in ('front', 'front_right')]
        S.state(); sheet('H2_5_Slider', 'The slider Face follows body fat', ['Heavy build with the slider at 0, 0.5 and 1.'], [r], [['0', '', '0.5', '', '1 (start value)', '']])
    if do('dents'):
        R, L = [], []
        for on, t in ((0., 'now, default body'), (1., 'with the repair switched on')):
            S.state({}, dict(neck_repair=1.) if on else {}, 0.); R.append([shot(S, v, (-.015, 0, 1.475), h, (520, 480), 'relief') for v, h in (('front', .10), ('front_left', .10), ('front_right', .10), ('back', .10))]); L.append([t, '', '', ''])
        S.state(); sheet('H2_6_Neck_Dents', 'Small faults in the neck of the default body', ['Hard side light. Top: the default body. Bottom: the points of the upper neck moved by up to 1 mm. The repair is off until the owner decides.'], R, L)
    if do('faces'):
        S = Figure(clay=False, samples=40); S.s.view_settings.exposure = -.75; r1, r2 = [], []
        for f in (1, 2, 3, 4):
            S.person(f)
            S.state(); r1.append(shot(S, 'front', (0, 0, 1.54), .42, (560, 580))); S.state({}, dict(body_muscle=.3, body_fat=1.6)); r2.append(shot(S, 'front', (0, 0, 1.54), .42, (560, 580)))
        S.person(); S.state(); sheet('H2_4_Four_Faces', 'The four faces: default body and heavy body', ['Same face sliders in both rows. Hair is off, the colour on the scalp belongs to the hair.'], [r1, r2], [[f'Face {i}, default' for i in (1, 2, 3, 4)], [f'Face {i}, heavy' for i in (1, 2, 3, 4)]])
