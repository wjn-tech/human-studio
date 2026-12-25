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
    while len(out) < 2+2*len(B)+6+4+n:
        s = {str(k): round(float(r.uniform(-.8, .8)), 3) for k in r.choice(ids, r.integers(2, 9), replace=False)}
        try:
            m.body.sliders(s)
        except ValueError:
            continue
        out.append((s, {**{b: round(float(r.uniform(-1, m.data.controls[b]['hard'][1])), 3) for b in B}, 'definition': round(float(r.uniform(0, 1)), 3)}))
    return out


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); m = load(); rows = []
    with open(out/'positions.f64', 'wb') as f, open(out/'detail.f64', 'wb') as g:
        for s, t in states(m):
            v, h = m.deform(s, t); f.write(np.asarray(v, '<f8').tobytes()); w = m.data.detail_weight(t); g.write(np.asarray(np.zeros(len(v)) if w is None else w, '<f8').tobytes()); rows.append(dict(detail=w is not None, sliders=s, tissue=t, h=float(h), composition=m.composition(s, t)))
    (out/'states.json').write_text(json.dumps(rows)); print(len(rows), 'reference states')
