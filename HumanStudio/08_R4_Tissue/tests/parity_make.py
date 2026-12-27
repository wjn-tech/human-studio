"""Write reference results of the Python engine for tests/parity_check.mjs.   python tests/parity_make.py OUT_FOLDER"""
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True
from tissue import load                                                                     # noqa: E402


def states(m, seed=4, n=24):
    """Neutral, every control at both ends, one-sided controls, and random mixes on random bodies."""
    B = m.data.bases('muscle', 'fat'); ids = [k for k, p in m.params.items() if not p.get('parent')]; r = np.random.default_rng(seed); out = [({}, {}), ({'height': .5, 'waist': -.4}, {})]
    out += [({}, {b: a}) for b in B for a in (-1., m.data.controls[b]['hard'][1])]+[({}, {b+'_l': 1.}) for b in B[:3]]+[({}, {b: .4, b+'_r': -.7}) for b in B[-3:]]
    out += [({}, {b: 2. for b in m.data.bases('fat')}), ({'height': -.3}, {'fat_lower_leg': 1.4, 'muscle_calf': .8, 'fat_back': 1.2, 'fat_back_l': .6}), ({}, {'definition': 1.}), ({}, {'definition': .6, 'muscle_abdominal': 1., 'fat_abdomen': .3, 'fat_thigh_l': .8})]
    big = dict(body_width=.7, body_depth=.6, rib_width=.6, pelvis_width=.5, waist=.6, thigh_circ=.6, calf_circ=.6); small = {k: -x for k, x in big.items()}
    out += [({}, dict(body_fat=1.2, body_fat_place=q)) for q in (-1., .4, 1.)]+[({}, dict(body_muscle=.6, body_muscle_place=q)) for q in (-1., 1.)]+[({}, dict(body_fat=-1., body_fat_place=.5)), ({}, dict(body_fat_place=-1.))]
    out += [(big, dict(body_fat=1.7, body_muscle=.5)), (small, dict(body_fat=1.7, body_fat_place=.7)), (small, dict(body_fat=1.7, plain=1.)), ({'rib_width': -.8}, dict(fat_abdomen=2., fat_back=-1., fat_chest_r=.7)), ({}, dict(fat_gluteal=2., fat_thigh_l=1., fat_abdomen=-1.)), ({}, dict(fat_abdomen=2., plain=.5))]
    edge = dict(rib_depth=.8, rib_length=.6, waist=-.5, thigh_circ=.7, glute_volume=-.6, calf_circ=.4); out += [(edge, dict(body_fat=1.6, edges=e)) for e in (-1., -.4, 0., 1.)]+[(edge, dict(edges=1.)), (edge, dict(muscle_quadriceps_l=.5)), ({}, dict(edges=1.)), (edge, dict(body_muscle=.3, fat_abdomen=.3, edges=.5))]
    bust = dict(bust_volume=.4, rib_width=-.5); out += [(s, t) for s in ({}, bust) for t in (dict(breast_size=1.), dict(breast_size=-1.), dict(breast_size=.4, breast_size_l=.3, breast_size_r=-.5), dict(body_fat=2., breast_size=.7), dict(body_fat=1.4, breast_size=-.6, breast_fixed=1.), dict(body_fat=-.7, breast_fixed=.4), dict(fat_chest_l=1., breast_size=.2, plain=1.))]; done = len(out)
    out += [(s, dict(t, head_follow=a)) for s, t, a in (({}, dict(body_fat=-1.), 1.), ({}, dict(body_fat=2.), 1.), ({'height': .6}, dict(body_fat=1.3, body_fat_place=-.6), .4), ({}, dict(fat_back=.8, fat_back_l=.7), 1.), ({}, dict(model_figure=1.), 1.), (bust, dict(body_fat=1.6, model_figure=.5), 0.))]; mf = dict(model_figure=1.); out += [({}, dict(mf, bust=a)) for a in (.1, .25, .6, 1.)]+[(s, dict(mf, **t)) for s, t in (({}, dict(bust_lift=1.)), ({}, dict(bust=.4, bust_lift=-.7, bust_close=.5)), ({'rib_width': .6}, dict(bust=.9, bust_close=1., body_fat=.8)), (bust, dict(bust=.7, breast_size=.8, breast_size_l=.2, bust_lift=.3)), ({}, dict(bust=.5, body_fat=-.6, plain=1.)))]; done = len(out)
    main = {'body_fat': (-1, 2), 'body_fat_place': (-1, 1), 'body_muscle': (-1, 1), 'body_muscle_place': (-1, 1)}
    while len(out) < done+n:
        s = {str(k): round(float(r.uniform(-.8, .8)), 3) for k in r.choice(ids, r.integers(2, 9), replace=False)}
        try:
            m.body.sliders(s)
        except ValueError:
            continue
        out.append((s, {**{b: round(float(r.uniform(-1, m.data.controls[b]['hard'][1])), 3) for b in B}, 'definition': round(float(r.uniform(0, 1)), 3), **({k: round(float(r.uniform(*x)), 3) for k, x in main.items()} if len(out) % 2 else {})}))
    return out


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); m = load(); rows = []
    with open(out/'positions.f64', 'wb') as f, open(out/'detail.f64', 'wb') as g:
        for s, t in states(m):
            v, h = m.deform(s, t); f.write(np.asarray(v, '<f8').tobytes()); w = m.data.detail_weight(t); g.write(np.asarray(np.zeros(len(v)) if w is None else w, '<f8').tobytes()); rows.append(dict(detail=w is not None, sliders=s, tissue=t, h=float(h), composition=m.composition(s, t)))
    (out/'states.json').write_text(json.dumps(rows)); print(len(rows), 'reference states')
