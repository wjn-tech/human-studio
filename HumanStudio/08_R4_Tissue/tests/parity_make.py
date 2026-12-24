"""Write reference results of the Python engine for tests/parity_check.mjs.   python tests/parity_make.py OUT_FOLDER"""
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True
from tissue import load                                                                     # noqa: E402


def states(m, seed=4, n=24):
    """Neutral, every control at both ends, one-sided controls, and random mixes on random bodies."""
    B = m.data.bases(); ids = [k for k, p in m.params.items() if not p.get('parent')]; r = np.random.default_rng(seed); out = [({}, {}), ({'height': .5, 'waist': -.4}, {})]
    out += [({}, {b: a}) for b in B for a in (-1., 1.)]+[({}, {b+'_l': 1.}) for b in B[:3]]+[({}, {b: .4, b+'_r': -.7}) for b in B[-3:]]
    while len(out) < 2+2*len(B)+6+n:
        s = {str(k): round(float(r.uniform(-.8, .8)), 3) for k in r.choice(ids, r.integers(2, 9), replace=False)}
        try:
            m.body.sliders(s)
        except ValueError:
            continue
        out.append((s, {b: round(float(r.uniform(-1, 1)), 3) for b in B}))
    return out


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); m = load(); rows = []
    with open(out/'positions.f64', 'wb') as f:
        for s, t in states(m):
            v, h = m.deform(s, t); f.write(np.asarray(v, '<f8').tobytes()); rows.append(dict(sliders=s, tissue=t, h=float(h), composition=m.composition(s, t)))
    (out/'states.json').write_text(json.dumps(rows)); print(len(rows), 'reference states')
