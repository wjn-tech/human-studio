"""Review sheets for M1: the model figure. Renders of the real models: python review/make_sheets_m1.py [names]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review')); sys.dont_write_bytecode = True
import make_sheets_h1 as M                                                                 # noqa: E402
from stage_join import Figure                                                              # noqa: E402
M.TMP = Path('/tmp/m1'); M.TMP.mkdir(exist_ok=True); shot, sheet = M.shot, M.sheet
# the closest that the sliders came to a model's measures without the new shape, found by a search over 21 sliders
OLD = (dict(waist=.5, waist_width=.03, rib_width=.5, rib_depth=.63, pelvis_width=-.31, pelvis_depth=-.49, glute_volume=-.3, glute_projection=.01, glute_upper_fill=.05, thigh_circ=.6, calf_circ=-.63, knee_contour=.6, height=.73, neck_width=.53, body_width=.03, body_depth=.38), dict(fat_abdomen=.43, fat_lower_leg=1., fat_upper_arm=.52, fat_thigh=.19, breast_size=-.23))
MODEL = dict(model_figure=1., definition=.15)
MIX = (('Runway', dict(height=.95, leg_length=.3), dict(MODEL, body_fat=-.35, breast_size=-.5)), ('Model', dict(height=.7), MODEL), ('Curvy model', dict(height=.5), dict(MODEL, body_fat=.35, body_fat_place=-.4, breast_size=.6)),
       ('Fitness model', dict(height=.4), dict(MODEL, body_muscle=.55, body_fat=-.3, definition=.45)), ('Petite', dict(height=-.9), MODEL), ('Slider at half', dict(height=.4), dict(model_figure=.5)))

if __name__ == '__main__':
    want = sys.argv[1:]; do = lambda k: not want or k in want; S = Figure(clay=True, samples=24)
    if do('figure'):
        R, L = [], []
        for t, (s, q) in (('Default body', (dict(height=.7), {})), ('Best result with the old sliders', OLD), ('New: model figure', (dict(height=.7), MODEL))):
            S.state(s, q); R.append([shot(S, v, (0, 0, .915), 1.90, (560, 800)) for v in ('front', 'front_right', 'right', 'back')]); L.append([t, '', '', ''])
        S.state(); sheet('M1_1_Model_Figure', 'Can we make a supermodel figure?', ['All three are about 177 cm tall. Top: default body. Middle: right measures, wrong shape. Bottom: the new slider Model figure.'], R, L)
    if do('mix'):
        r1, r2, l = [], [], []
        for t, s, q in MIX:
            S.state(s, q); r1.append(shot(S, 'front', (0, 0, .93), 1.94, (430, 760))); r2.append(shot(S, 'back_left', (0, 0, .93), 1.94, (430, 760))); l.append(t)
        S.state(); sheet('M1_2_Variations', 'Other sliders work on top of the model figure', ['Height, body fat, muscle and breast size changed. Same scale in all pictures.'], [r1, r2], [l, ['']*6])
    if do('skin'):
        R, L = [], []
        for t, q in (('Default body', {}), ('Model figure', dict(model_figure=1.))):
            S.state({}, q); R.append([shot(S, v, (0, 0, z), h, (520, 520), 'relief') for v, z, h in (('front', 1.33, .42), ('back', 1.24, .48), ('front_right', .50, .46), ('right', .16, .34))]); L.append([t, '', '', ''])
        S.state(); sheet('M1_3_Skin', 'Surface in hard side light', ['Shoulders, back, knees and right ankle. The dents, scratches and creases of the default body are gone on the model figure.'], R, L)
