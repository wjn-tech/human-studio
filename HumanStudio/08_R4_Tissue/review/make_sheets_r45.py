"""Render the review sheets of R4.5 and of the female half of R4.8 from the real model. python review/make_sheets_r45.py [sheet ...]
Same stage, light and coverage as before. Nothing is retouched. Sheet 04 shows the first eight people of a random generator, none was picked."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import numpy as np                                                                          # noqa: E402
from make_sheets import M, sheet, two                                                       # noqa: E402
WHOLE = [('front', 'front', (0, 0, .87), 1.80), ('left side', 'left', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80)]
main = lambda m=0., f=0., mp=0., fp=0.: {k: a for k, a in dict(body_muscle=m, body_fat=f, body_muscle_place=mp, body_fat_place=fp).items() if a}


def pairs(name, title, sub, c, views, cell):
    cols = [(head if w == 'before' else '', [text, w], (s, {**t, 'edges': x})) for head, text, s, t in c for w, x in (('before', -1.), ('now', 0.))]; sheet(name, title, sub, cols, views, cell)


def lines(t, s):
    c = M.composition(s, t); return [f"{M.measure(s, tissue=t)['height']*100:.0f} cm" if 'height' in M.measure(s, tissue=t) else '', *two(t, s), 'about %.0f kg' % c['weight_kg'], '%+.1f muscle, %+.1f fat' % (c['muscle_kg'], c['fat_kg'])]


def s01():
    pairs('R4_5_01_slider_edges', 'Edges of the body sliders, before and now', 'Before, some Body Lab sliders ended in a ledge or a ring. Now the transition is smooth wherever muscle or fat is used.',
          [('Rib depth +0.8', 'body fat 1.4', dict(rib_depth=.8), main(0., 1.4)), ('Rib depth -0.8', 'muscle 1', dict(rib_depth=-.8), main(1.)), ('Rib length +0.8', 'body fat 1.4', dict(rib_length=.8), main(0., 1.4))],
          [('back', 'back', (0, 0, 1.2), .55), ('left side', 'left', (0, 0, 1.2), .55)], (420, 420))


def s02():
    pairs('R4_5_02_hips', 'Hips and thighs, before and now', 'The corner above very full hips is gone, the hollow behind the hip joint is filled, and thigh and buttock sliders blend in.',
          [('Hips and legs 1.8', 'fat sits low', {}, main(0., 1.8, fp=-1.)), ('Even fat 1.8', 'body fat 1.8', {}, main(0., 1.8)), ('Thigh +0.8, buttocks -0.8', 'body fat 1.2', dict(thigh_circ=.8, glute_volume=-.8), main(0., 1.2))],
          [('front', 'front', (0, 0, .90), .50), ('back', 'back', (0, 0, .90), .50), ('left side', 'left', (0, 0, .90), .50)], (420, 420))


def s03():
    c = [('Tall, athletic', dict(height=.7, leg_length=.3, shoulder_width=.4, waist=.15), main(.7, -.2, .4)), ('Small, soft', dict(height=-.7, leg_length=-.2, waist=.25, bust_volume=.3), main(-.2, .7)), ('Runner', dict(height=.2, leg_length=.4, rib_width=-.3, bust_volume=-.5, pelvis_width=-.3), main(.2, -.9, -.4)),
         ('Broad, strong', dict(shoulder_width=.6, rib_width=.5, body_width=.4, waist=.5, thigh_circ=.4), main(1., .5, .3)), ('Curvy', dict(waist=-.1, pelvis_width=.4, bust_volume=.5, glute_projection=.3), main(.1, 1.1, 0., -.7)), ('Round belly', dict(height=-.3, waist=.4, body_depth=.3, leg_length=-.2), main(0., 1.5, 0., .8)),
         ('Large', dict(height=.4, body_width=.6, rib_width=.4, waist=.5, shoulder_width=.4), main(.4, 1.8)), ('Narrow, long legs', dict(height=.5, leg_length=.6, body_width=-.5, pelvis_width=-.4, shoulder_width=-.4), main(-.4, .1))]
    sheet('R4_5_03_women', 'Eight women from all body sliders', 'Body proportions, muscle and fat together, same head. Weights are estimates.', [(n, lines(t, s), (s, t)) for n, s, t in c], WHOLE, (330, 620))


def s04():
    r = np.random.default_rng(2026); ids = [k for k, p in M.params.items() if not p.get('parent')]; c = []; u = lambda lo, hi: round(float(r.uniform(lo, hi)), 2)
    while len(c) < 8:
        s = {str(k): u(-.8, .8) for k in r.choice(ids, 10, replace=False)}
        try:
            M.body.sliders(s)
        except ValueError:
            continue
        t = dict(body_fat=u(-.8, 1.8), body_fat_place=u(-1, 1), body_muscle=u(-.6, 1), body_muscle_place=u(-1, 1)); c.append((f'Random {len(c)+1}', lines(t, s), (s, t)))
    sheet('R4_5_04_random', 'Eight random people, none picked', 'Ten body sliders and the four main sliders drawn at random.', c, WHOLE, (330, 620))


if __name__ == '__main__':
    raise SystemExit('The approved sheets are kept as they are. To render them again, check out the Git tag r4.5-approved.')
