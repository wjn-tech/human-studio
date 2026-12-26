"""Render the review sheets of the breast shapes from the real model. python review/make_sheets_r45b.py [sheet ...]
Same stage, light and coverage as before. Nothing is retouched. Sheet 04 uses the same random people as R4_5_04, plus a random breast size."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import numpy as np                                                                          # noqa: E402
from make_sheets import M, sheet                                                            # noqa: E402
from make_sheets_r45 import WHOLE, lines, main                                              # noqa: E402
CHEST = [('front', 'front', (0, 0, 1.25), .46), ('left side', 'left', (0, 0, 1.25), .46)]


def girth(t, s=None):
    q = M.measure(s or {}, tissue=t); a, b = q['chest_circ']*100, q['underbust_circ']*100; return [f'chest {a:.1f} cm', f'under the bust {b:.1f} cm', f'difference {a-b:.1f} cm']


def s01():
    c = []
    for f in (-1., 1., 2.):
        for w, x in (('before', 1.), ('now', 0.)):
            t = {k: a for k, a in dict(body_fat=f, breast_fixed=x).items() if a}; c.append((f'Body fat {f:g}' if x else '', [w, *girth(t)], ({}, t)))
    sheet('R4_5b_01_body_fat', 'Breasts and body fat, before and now', 'Before, the ribs grew and the breasts stayed almost the same. Now they get fuller with body fat and smaller on lean figures.', c, CHEST, (420, 420))


def s02():
    c = []
    for f, n in ((0., 'Default body'), (1., 'Body fat 1')):
        for e in (-1., 0., 1.):
            t = {k: a for k, a in dict(body_fat=f, breast_size=e).items() if a}; c.append((n if e < 0 else '', [f'breast size {e:+g}' if e else 'breast size 0', *girth(t)], ({}, t)))
    sheet('R4_5b_02_size', 'New slider: breast size', 'Independent of body fat. Zero follows the body fat, left is the smallest and right the largest for this body.', c, CHEST, (420, 420))


def s03():
    b = lambda e, *a, **k: {**main(*a, **k), 'breast_size': e}
    c = [('Tall, athletic', dict(height=.7, leg_length=.3, shoulder_width=.4, waist=.15), b(-.2, .7, -.2, .4)), ('Small, soft', dict(height=-.7, leg_length=-.2, waist=.25), b(.35, -.2, .7)), ('Runner', dict(height=.2, leg_length=.4, rib_width=-.3, pelvis_width=-.3), b(-.8, .2, -.9, -.4)),
         ('Broad, strong', dict(shoulder_width=.6, rib_width=.5, body_width=.4, waist=.5, thigh_circ=.4), b(.1, 1., .5, .3)), ('Curvy', dict(waist=-.1, pelvis_width=.4, glute_projection=.3), b(.6, .1, 1.1, 0., -.7)), ('Round belly', dict(height=-.3, waist=.4, body_depth=.3, leg_length=-.2), b(-.3, 0., 1.5, 0., .8)),
         ('Large', dict(height=.4, body_width=.6, rib_width=.4, waist=.5, shoulder_width=.4), b(.3, .4, 1.8)), ('Narrow, long legs', dict(height=.5, leg_length=.6, body_width=-.5, pelvis_width=-.4, shoulder_width=-.4), b(-.4, -.4, .1))]
    sheet('R4_5b_03_women', 'The eight women again, now with different breasts', 'Breast size set for each one with the new slider. Weights are estimates.', [(n, [*lines(t, s)[:-1], f"breast size {t['breast_size']:+.1f}"], (s, t)) for n, s, t in c], WHOLE, (330, 620))


def s04():
    r = np.random.default_rng(2026); g = np.random.default_rng(2027); ids = [k for k, p in M.params.items() if not p.get('parent')]; c = []; u = lambda lo, hi: round(float(r.uniform(lo, hi)), 2)
    while len(c) < 8:
        s = {str(k): u(-.8, .8) for k in r.choice(ids, 10, replace=False)}
        try:
            M.body.sliders(s)
        except ValueError:
            continue
        t = dict(body_fat=u(-.8, 1.8), body_fat_place=u(-1, 1), body_muscle=u(-.6, 1), body_muscle_place=u(-1, 1)); t['breast_size'] = round(float(g.uniform(-1, 1)), 2)+0.; c.append((f'Random {len(c)+1}', [*lines(t, s)[:-1], f"breast size {t['breast_size']:+.2f}"], (s, t)))
    sheet('R4_5b_04_random', 'Eight random people, none picked', 'Ten body sliders, the four main sliders and the breast size drawn at random.', c, WHOLE, (330, 620))


if __name__ == '__main__':
    for k in (sys.argv[1:] or [f'{i:02d}' for i in range(1, 5)]):
        globals()['s'+k]()
