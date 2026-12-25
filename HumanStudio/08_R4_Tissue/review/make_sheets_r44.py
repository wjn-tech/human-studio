"""Render the R4.4 review sheets from the real model. python review/make_sheets_r44.py [sheet ...]   (bpy wheel, about 20 minutes for all)
Same stage, light and coverage as before. Nothing is retouched. Standing pictures use the owner's example skeleton with plain skinning."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2]/'09_R5_Rig_Example')]
import numpy as np                                                                          # noqa: E402
import make_sheets as K                                                                     # noqa: E402
from make_sheets import M, S, sheet, two                                                    # noqa: E402
from mathutils import Matrix                                                                # noqa: E402
from example_rig import Rig                                                                 # noqa: E402
rig = Rig(); W = rig.dense(); FAT, MUS = list(M.data.bases('fat')), list(M.data.bases('muscle')); PLAIN = {'plain': 1.}; plain_state = S.state; POSE = ['rest']


def posed(sliders, tissue):
    """The ordinary stage state, then the pose. Joints stay those of the default body, so posed pictures use the default proportions."""
    r = plain_state(sliders, tissue); p = rig.POSES[POSE[0]]
    if p:
        G = rig.matrices(p); S.body.data.vertices.foreach_set('co', rig.skin(S.v.copy(), p).astype(np.float32).ravel()); S.body.data.update(); H = Matrix(G[rig.row['CC_Base_Head']].tolist())
        for n in S.names:
            o = S.s.objects[n]; o.matrix_world = H@o.matrix_world
        for n, (t, b, _) in S.nails.items():
            o = S.s.objects[n]; q = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', q); q = q.reshape(-1, 3).astype(float); w = np.einsum('nk,nkb->nb', b, W[t]); T_ = np.einsum('nb,bij->nij', w, G[:, :3]); o.data.vertices.foreach_set('co', np.einsum('nij,nj->ni', T_, np.c_[q, np.ones(len(q))]).astype(np.float32).ravel()); o.data.update()
    return r


S.state = posed
WHOLE = [('front', 'front', (0, 0, .87), 1.80), ('left side', 'left', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80)]
main = lambda m=0., f=0., mp=0., fp=0., d=0.: {k: a for k, a in dict(body_muscle=m, body_fat=f, body_muscle_place=mp, body_fat_place=fp, definition=d).items() if a}
BIG = dict(body_width=.7, body_depth=.6, rib_width=.6, shoulder_width=.7, pelvis_width=.5, waist=.6, thigh_circ=.6, calf_circ=.6); SMALL = {k: -x for k, x in BIG.items()}


def kg(t, s=None):
    c = M.composition(s or {}, t); return ['about %.0f kg' % c['weight_kg'], '%+.1f muscle, %+.1f fat' % (c['muscle_kg'], c['fat_kg'])]


def lines(t, s=None):
    return [*two(t, s), *kg(t, s)]


def s01():
    c = [('Default', {}), ('Slim', main(-.3, -.7)), ('Athletic', main(.45, -.3, d=.25)), ('Swimmer', main(.6, -.1, .7, d=.3)), ('Soft', main(0., .5)), ('Pear', main(.15, 1.1, fp=-.9)), ('Apple', main(.15, 1.2, fp=.9)), ('Heavy', main(.3, 1.6))]; POSE[0] = 'standing'
    sheet('R4_4_01_body_types', 'Body types, standing', 'Four main sliders make all of them. Same height, bones and face. Posed with the example skeleton, no corrective shapes. Weights are estimates.', [(n, lines(t), ({}, t)) for n, t in c], WHOLE, (330, 640)); POSE[0] = 'rest'


def s02():
    goal = M.composition({}, main(.1, .95))['weight_kg']; c = []
    for n, t, s in (('More muscle', main(1., 0.), {}), ('Fat all over', main(-.2, 0.), {}), ('Fat on hips and legs', main(-.2, 0., fp=-1.), {}), ('Fat on the belly', main(-.2, 0., fp=1.), {}), ('Large frame', main(.1, 0.), BIG), ('Small frame', main(.1, 0.), SMALL)):
        x, w = M.keep_weight(goal, s, t); t = {**t, 'body_fat': round(x, 3)}; c.append((n, [*two(t, s), *kg(t, s), f'body fat slider at {x:.2f}'], (s, t)))
    sheet('R4_4_02_same_height_same_weight', 'Same height, same weight, different people', 'All six are 1.70 m and weigh the same by the estimate. Keep the weight finds the body fat by itself.', c, WHOLE, (400, 660))


def s03():
    c = [(f'Fat 1.1, place {p:+g}' if p else 'Fat 1.1, even', main(0., 1.1, fp=p)) for p in (-1., -.5, 0., .5, 1.)]+[(f'Muscle 0.7, place {p:+g}' if p else 'Muscle 0.7, even', main(.7, 0., mp=p)) for p in (-1., 0., 1.)]
    sheet('R4_4_03_where_it_sits', 'Where fat and muscle sit', 'The same amount of tissue, moved between legs and trunk.', [(n, lines(t), ({}, t)) for n, t in c], WHOLE, (330, 600))


def s04():
    c = []
    for n, s in (('Small frame', SMALL), ('Large frame', BIG), ('Narrow waist', {'waist': -.85}), ('Narrow ribs', {'rib_width': -.8})):
        for w, t in (('before', PLAIN), ('now', {})):
            c.append((n if w == 'before' else '', [w, 'waist %.1f cm' % (M.measure(s, tissue={'body_fat': 1.6, **t})['waist_circ']*100)], (s, {'body_fat': 1.6, **t})))
    sheet('R4_4_04_frame_and_fat', 'Fat on other frames, before and now', 'Before: the edges of the body sliders cut into the flank. Now fat covers them, and its thickness follows the frame.', c, [('front', 'front', (0, 0, 1.06), .56), ('back', 'back', (0, 0, 1.06), .56)], (330, 420))


def s05():
    c = []
    for n, t in (('Hips and legs 1.2', main(0., 1.2, fp=-1.)), ('Hips and legs 1.8', main(0., 1.8, fp=-1.)), ('Belly 1.2', main(0., 1.2, fp=1.))):
        c += [(n, ['before'], ({}, {**t, **PLAIN})), ('', ['now'], ({}, t))]
    sheet('R4_4_05_hip_line', 'The line from hip to waist, before and now', 'A full hip next to a lean belly made a ledge. Now the slope is even.', c, [('front', 'front', (0, 0, .95), .46), ('back', 'back', (0, 0, .95), .46)], (430, 420))


def s06():
    c = []; low = {b: -1. for b in FAT}
    for n, t in (('Belly 2, all else -1', {**low, 'fat_abdomen': 2.}), ('Chest 2, trunk -1', dict(fat_chest=2., fat_abdomen=-1., fat_back=-1.)), ('Lower leg 2, thigh -1', dict(fat_lower_leg=2., fat_thigh=-1.))):
        c += [(n, ['before'], ({}, {**t, **PLAIN})), ('', ['now'], ({}, t))]
    sheet('R4_4_06_neighbours', 'Extreme single areas, before and now', 'Neighbours follow a little when the difference gets too large. The setting itself stays clearly visible.', c, WHOLE, (330, 600))


def s07():
    a, b, n = main(-.3, -.6), main(.1, 1.7, fp=-.7), 7; mid = lambda p, q, x: {k: p.get(k, 0.)*(1-x)+q.get(k, 0.)*x for k in {*p, *q}}; e = main(.9, -.4, .5, d=.6)
    c = [(f'{x*100:.0f} %', lines(mid(a, b, x)), ({}, mid(a, b, x))) for x in np.linspace(0, 1, n)]; sheet('R4_4_07_transition_slim_to_heavy', 'From slim to heavy hips and legs', 'Two sliders move evenly from one end to the other. Nothing is set by hand in between.', c, [WHOLE[0], WHOLE[2]], (360, 620))
    c = [(f'{x*100:.0f} %', lines(mid(e, main(.1, 1.5, fp=.8), x)), ({}, mid(e, main(.1, 1.5, fp=.8), x))) for x in np.linspace(0, 1, n)]; sheet('R4_4_08_transition_athletic_to_heavy', 'From athletic to a heavy belly', 'Muscle goes down while fat goes up.', c, [WHOLE[0], WHOLE[1]], (360, 620))


if __name__ == '__main__':
    raise SystemExit('The approved sheets are kept as they are. To render them again, check out the Git tag r4.4-approved.')
