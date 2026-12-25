"""Render the R4.2 review sheets from the real model. python review/make_sheets_r42.py [sheet ...]   (bpy wheel, about 15 minutes for all)
Same stage, light and coverage as the R4.1 sheets. Nothing is retouched. Fine lines are the definition map shown as a bump, no vertex moves for them."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_sheets import S, M, OUT, FONT, BG, INK, SOFT, sheet, shot, size, two, kg, pick        # noqa: E402
MUS, FAT = list(M.data.bases('muscle')), list(M.data.bases('fat')); mix = lambda m, f, d=0.: {k: a for k, a in {**{b: m for b in MUS}, **{b: f for b in FAT}, 'definition': d}.items() if a}
cm = lambda t, **k: ['%s %.1f cm' % (n, M.measure({}, tissue=t)[v]*100) for n, v in k.items()]
WHOLE = [('front', 'front', (0, 0, .87), 1.80), ('left side', 'left', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80)]


def s01():
    c = [('Default', {}), ('Athletic', mix(.45, -.3, .25)), ('Strong', mix(.8, -.2, .5)), ('Muscular', mix(1., -.6, .9)), ('Soft', mix(0., .5)), ('Full', mix(.3, 1.))]
    sheet('R4_2_01_builds', 'Six builds from the same approved body', 'All muscle, fat and definition sliders. Height, bones, face, hands and feet stay the same. Added mass is an estimate.', [(n, two(t)+[kg(t) if t else 'approved master, unchanged', 'definition %.2f' % t.get('definition', 0)], ({}, t)) for n, t in c], WHOLE, (430, 700))


def s02():
    c = [('Default', {}), ('Chest 1', pick(['muscle_chest'], 1.)), ('Neck and trapezius 1', pick(['muscle_trapezius'], 1.)), ('Both 0.6', pick(['muscle_chest', 'muscle_trapezius'], .6)), ('Both -1', pick(['muscle_chest', 'muscle_trapezius'], -1.))]
    sheet('R4_2_02_chest_neck', 'Chest, neck and trapezius', 'The chest muscle lies under the breast. The breast itself is carried forward as one piece and keeps its form.', [(n, cm(t, chest='chest_circ', neck='neck_circ'), ({}, t)) for n, t in c], [('front', 'front', (0, 0, 1.34), .40), ('front left', 'front_left', (0, 0, 1.34), .40), ('back', 'back', (0, 0, 1.36), .40)], (520, 400))


def s03():
    b = ['muscle_upper_back', 'muscle_lats', 'muscle_lower_back']; c = [('Default', {}), ('Upper back 1', pick(b[:1], 1.)), ('Side of the back 1', pick(b[1:2], 1.)), ('Lower back 1', pick(b[2:], 1.)), ('All three 0.6', pick(b, .6)), ('All three -1', pick(b, -1.))]
    sheet('R4_2_03_back', 'Back', 'Shoulder blade muscles, latissimus and the long muscles beside the spine.', [(n, cm(t, underbust='underbust_circ', waist='waist_circ'), ({}, t)) for n, t in c], [('back', 'back', (0, 0, 1.20), .56), ('back left', 'back_left', (0, 0, 1.20), .56)], (470, 520))


def s04():
    c = [('Default', {}), ('Muscle 0.5', pick(['muscle_forearm'], .5)), ('Muscle 1', pick(['muscle_forearm'], 1.)), ('Muscle 1, definition 0.7', dict(muscle_forearm=1., definition=.7)), ('Muscle -1', pick(['muscle_forearm'], -1.))]
    sheet('R4_2_04_forearm', 'Forearm', 'Fullest just below the elbow, thin at the wrist.', [(n, cm(t, forearm='forearm_circ'), ({}, t)) for n, t in c], [('front', 'front', (.47, 0, 1.385), .20), ('back', 'back', (.47, 0, 1.385), .20), ('from above', 'above', (.47, .02, 1.385), .20)], (520, 280), cover=(.755, .15))


def s05():
    b = ['muscle_calf', 'muscle_shin']; c = [('Default', {}), ('Calf 0.5', pick(b[:1], .5)), ('Calf 1', pick(b[:1], 1.)), ('Shin 1', pick(b[1:], 1.)), ('Both 1, definition 0.7', dict(pick(b, 1.), definition=.7)), ('Both -1', pick(b, -1.))]
    sheet('R4_2_05_lower_leg', 'Calf and shin', 'Two calf heads with the higher outer and lower inner end, soleus below, shin and outside of the lower leg.', [(n, cm(t, calf='calf_circ'), ({}, t)) for n, t in c], [('back', 'back', (0, 0, .33), .52), ('left side', 'left', (0, 0, .33), .52), ('front', 'front', (0, 0, .33), .52)], (430, 480))


def s06():
    c = [('Definition 0', 0.), ('0.25', .25), ('0.5', .5), ('0.75', .75), ('1', 1.)]
    sheet('R4_2_06_definition', 'Fine definition on a strong body', 'Muscle 0.8, fat -0.2. Only the slider Definition changes. Lines are a height map, at most 1.5 mm deep. No vertex moves.', [(n, [], ({}, mix(.8, -.2, d))) for n, d in c], [('front', 'front', (0, 0, 1.15), .66), ('back', 'back', (0, 0, 1.15), .66), ('legs, front', 'front', (0, 0, .50), .92), ('legs, back', 'back', (0, 0, .50), .92)], (500, 560), cover=(.84, .275))


def s07():
    c = [('Muscle 0, fat 0', mix(0., 0., .6)), ('Muscle 0.8, fat 0', mix(.8, 0., .6)), ('Muscle 0.8, fat 0.4', mix(.8, .4, .6)), ('Muscle 0.8, fat 1', mix(.8, 1., .6)), ('Muscle 0.8, belly fat 0.8', dict(mix(.8, 0., .6), fat_abdomen=.8))]
    sheet('R4_2_07_definition_and_fat', 'Fat hides the lines', 'Definition stays at 0.6 in every picture. Muscle brings the lines out, fat covers them, also area by area.', [(n, two(t), ({}, t)) for n, t in c], [('front', 'front', (0, 0, 1.15), .66), ('back', 'back', (0, 0, 1.15), .66)], (500, 560))


def s08():
    n = sum(s['vertices'] for s in M.data.controls['repair_master']['spots']); mm = max(s['largest_move_mm'] for s in M.data.controls['repair_master']['spots'])
    spots = [('From the side', (-1, -.25, 0), (-.112, -.045, 1.285), .09), ('From the front', 'front', (-.10, -.045, 1.285), .13), ('From behind', 'back', (-.10, -.045, 1.285), .13)]; cell = (520, 440); im = Image.new('RGB', (len(spots)*528+8, 104+40+2*448), BG); d = ImageDraw.Draw(im)
    d.text((22, 18), 'Optional repair of the approved body', font=FONT(34, True), fill=INK); d.text((22, 64), f'Spike at the right side of the chest. Top: approved body as it is. Bottom: repair on, {n} vertices move, at most {mm:.0f} mm. Off by default.', font=FONT(20), fill=SOFT)
    for i, (n, view, c, h) in enumerate(spots):
        d.text((20+i*528, 108), n, font=FONT(22, True), fill=INK)
        for j, t in enumerate(({}, {'repair_master': 1.})):
            im.paste(shot(({}, t), view, c, h, cell), (8+i*528, 144+j*448))
    im.save(OUT/'R4_2_08_repair.jpg', quality=91); print('08', im.size, flush=True)


def s09():
    body = [('Tall, long legs', dict(height=.8, leg_length=.5)), ('Short', dict(height=-.9)), ('Broad frame', dict(body_width=.7, shoulder_width=.6, pelvis_width=.5, rib_width=.4)), ('Narrow frame', dict(body_width=-.7, shoulder_width=-.5, pelvis_width=-.5))]; cols = []
    for n, b in body:
        b = {k: v for k, v in b.items() if k in M.params}
        for tn, t in (('as is', {}), ('strong', mix(.8, -.2, .5)), ('muscular', mix(1., -.6, .9))):
            cols.append((n if tn == 'as is' else '', [tn]+two(t, b), (b, t)))
    sheet('R4_2_09_other_bodies', 'The same tissue on other body types', 'Body Lab sliders and tissue sliders together.', cols, [('front', 'front', (0, 0, .87), 1.92), ('back', 'back', (0, 0, .87), 1.92)], (300, 560))


def s10():
    c = [('All muscle 1, all fat 1, definition 1', mix(1., 1., 1.)), ('All muscle 1, all fat -1, definition 1', mix(1., -1., 1.)), ('Everything -1', mix(-1., -1.)), ('Left only: muscle 1, definition 1', {**{b+'_l': 1. for b in MUS}, 'definition': 1.})]
    sheet('R4_2_10_extremes', 'Slider ends', 'The far ends of the range. They pass the geometry check, but they are not meant as finished characters.', [(n, two(t), ({}, t)) for n, t in c], WHOLE, (520, 700))


if __name__ == '__main__':
    raise SystemExit('The approved sheets are kept as they are. To render them again, check out the Git tag r4.2-approved.')
    for k in (sys.argv[1:] or [f'{i:02d}' for i in range(1, 11)]):
        globals()['s'+k]()
