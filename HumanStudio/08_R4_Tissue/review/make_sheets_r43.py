"""Render the R4.3 review sheets from the real model. python review/make_sheets_r43.py [sheet ...]   (bpy wheel, about 15 minutes for all)
Same stage, light and coverage as the R4.1 and R4.2 sheets. Nothing is retouched."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_sheets import M, sheet, two, kg, pick                                             # noqa: E402
MUS, FAT = list(M.data.bases('muscle')), list(M.data.bases('fat')); mix = lambda m, f, d=0.: {k: a for k, a in {**{b: m for b in MUS}, **{b: f for b in FAT}, 'definition': d}.items() if a}
cm = lambda t, s=None, **k: ['%s %.1f cm' % (n, M.measure(s or {}, tissue=t)[v]*100) for n, v in k.items()]
WHOLE = [('front', 'front', (0, 0, .87), 1.80), ('left side', 'left', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80)]
BUILDS = [('Default', {}), ('Slim', mix(-.3, -.7)), ('Athletic', mix(.45, -.3, .25)), ('Muscular', mix(1., -.6, .9)), ('Powerful', mix(.9, 1.2)), ('Soft', mix(0., .5)), ('Full', mix(.3, 1.)), ('Heavy', mix(.3, 1.6))]
row = lambda c, **k: [(n, cm(t, **k), ({}, t)) for n, t in c]


def s01():
    sheet('R4_3_01_builds', 'Builds from the same body', 'Height, bones, face, hands and feet stay the same. Added mass is an estimate.', [(n, two(t)+[kg(t) if t else 'unchanged'], ({}, t)) for n, t in BUILDS], WHOLE, (400, 660))


def s02():
    c = [(f'Fat {a:g}' if a else 'Default', mix(0., a)) for a in (-1., 0., .5, 1., 1.5, 2.)]
    sheet('R4_3_02_fat_range', 'The whole fat range', 'All eight fat sliders together, muscle at zero. Up to 1 is the first stage, from 1 to 2 the heavier figure is added.', [(n, two(t)+[kg(t)], ({}, t)) for n, t in c], WHOLE, (430, 700))


def s03():
    c = [('Default', {}), ('Fat -1', dict(fat_back=-1.)), ('Fat 1', dict(fat_back=1.)), ('Fat 2', dict(fat_back=2.)), ('Fat 1.5, back muscles 0.8', dict(fat_back=1.5, **pick(['muscle_upper_back', 'muscle_lats', 'muscle_lower_back'], .8)))]
    sheet('R4_3_03_back', 'New: back', 'Fat beside the spine, over the shoulder blades and at the side. The groove of the spine stays.', row(c, underbust='underbust_circ'), [('back', 'back', (0, 0, 1.22), .54), ('back left', 'back_left', (0, 0, 1.22), .54)], (520, 480))


def s04():
    c = [('Default', {}), ('Fat -1', dict(fat_chest=-1.)), ('Fat 1', dict(fat_chest=1.)), ('Fat 2', dict(fat_chest=2.)), ('Chest and back 1.5', dict(fat_chest=1.5, fat_back=1.5))]
    sheet('R4_3_04_chest', 'New: chest and side of the chest', 'The breast grows fuller and rests a little lower. The side below the armpit fills with it.', row(c, chest='chest_circ', underbust='underbust_circ'), [('front', 'front', (0, 0, 1.28), .46), ('front left', 'front_left', (0, 0, 1.28), .46), ('left side', 'left', (0, 0, 1.28), .46)], (520, 440))


def s05():
    A = ['fat_upper_arm', 'fat_forearm']; c = [('Default', {}), ('Both -1', pick(A, -1.)), ('Both 1', pick(A, 1.)), ('Both 1.5', pick(A, 1.5)), ('Both 2', pick(A, 2.))]
    sheet('R4_3_05_arm', 'Upper arm and new: forearm', 'The upper arm gets fullest underneath. Elbow and wrist stay slimmer.', row(c, arm='upper_arm_circ', forearm='forearm_circ'), [('front', 'front', (.38, 0, 1.385), .27), ('back', 'back', (.38, 0, 1.385), .27), ('from above', 'above', (.38, .03, 1.385), .27)], (560, 270), cover=(.755, .15))


def s06():
    A = ['fat_thigh', 'fat_lower_leg']; c = [('Default', {}), ('Both -1', pick(A, -1.)), ('Both 1', pick(A, 1.)), ('Both 1.5', pick(A, 1.5)), ('Both 2', pick(A, 2.))]
    sheet('R4_3_06_leg', 'Thigh and new: lower leg', 'The thighs keep a small gap, they never cross. The ankle and foot stay.', row(c, thigh='thigh_circ', calf='calf_circ'), [('front', 'front', (0, 0, .44), .90), ('left side', 'left', (0, 0, .44), .90), ('back', 'back', (0, 0, .44), .90)], (400, 640))


def s07():
    B = ['fat_abdomen', 'fat_gluteal', 'fat_thigh']; c = [('Default', {}), ('Belly 2', dict(fat_abdomen=2.)), ('Buttocks 2', dict(fat_gluteal=2.)), ('Thighs 2', dict(fat_thigh=2.)), ('All three 1.5', pick(B, 1.5)), ('All three 2', pick(B, 2.))]
    sheet('R4_3_07_belly_hips', 'Belly, buttocks and thighs up to 2', 'Each area on its own and together.', row(c, waist='waist_circ', hips='hip_circ'), [('front', 'front', (0, 0, .95), .62), ('left side', 'left', (0, 0, .95), .62), ('back', 'back', (0, 0, .95), .62)], (460, 460))


def s08():
    c = [('Fat 1.5', mix(0., 1.5)), ('Fat 1.5, muscle 0.6', mix(.6, 1.5)), ('Fat 1.5, muscle 1', mix(1., 1.5)), ('Fat 0, muscle 1', mix(1., 0.)), ('Fat 1.5, muscle -1', mix(-1., 1.5))]
    sheet('R4_3_08_fat_and_muscle', 'Fat over muscle', 'Under a thick layer of fat, muscle still adds size but its edges disappear.', [(n, two(t)+[kg(t)], ({}, t)) for n, t in c], WHOLE, (430, 700))


def s09():
    body = [('Tall, long legs', dict(height=.8, leg_length=.5)), ('Short', dict(height=-.9)), ('Broad frame', dict(body_width=.7, shoulder_width=.6, pelvis_width=.5, rib_width=.4)), ('Narrow frame', dict(body_width=-.7, shoulder_width=-.5, pelvis_width=-.5))]; cols = []
    for n, b in body:
        b = {k: v for k, v in b.items() if k in M.params}
        for tn, t in (('as is', {}), ('fat 1', mix(0., 1.)), ('heavy', mix(.3, 1.6))):
            cols.append((n if tn == 'as is' else '', [tn]+two(t, b), (b, t)))
    sheet('R4_3_09_other_bodies', 'The same fat on other body types', 'Body Lab sliders and tissue sliders together.', cols, [('front', 'front', (0, 0, .87), 1.92), ('back', 'back', (0, 0, .87), 1.92)], (300, 560))


def s10():
    c = [('Default', {}), ('Fat 1', mix(0., 1.)), ('Fat 2', mix(0., 2.)), ('Fat 2, muscle 1', mix(1., 2.))]
    sheet('R4_3_10_limits', 'Known limits, close', 'The coarse navel and the fine marks beside the spine come from the original mesh. More fat makes them easier to see.', [(n, [], ({}, t)) for n, t in c], [('navel', 'front', (0, 0, 1.05), .20), ('spine', 'back', (0, 0, 1.23), .24), ('fold under the buttock', 'back', (.07, 0, .81), .24)], (560, 420))


if __name__ == '__main__':
    raise SystemExit('The approved sheets are kept as they are. To render them again, check out the Git tag r4.3-approved.')
    for k in (sys.argv[1:] or [f'{i:02d}' for i in range(1, 11)]):
        globals()['s'+k]()
