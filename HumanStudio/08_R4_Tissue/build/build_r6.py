"""Add the fuller breasts of stage R6 and their three controls to data/. Reads the approved files, never rewrites their shapes. About a minute.

    python build/build_r6.py OUT_FOLDER [final]        needs NumPy, SciPy and Blender's mathutils (bpy wheel, or Blender with SciPy)"""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import bust_r6 as Q                                                                        # noqa: E402
import build_r45                                                                            # noqa: E402
import geo                                                                                  # noqa: E402
from tissue.layer import TissueData, TissueModel, load                                      # noqa: E402
NEW = dict(tissue='breast', stage='R6', status='experimental')
CONTROLS = dict(bust=dict(NEW, label='Fuller bust', role='grown breast, round and natural', hard=[0., 1.], soft=[0., 1.], default=0., range_note='0 the approved breast, 1 about 1000 cc on each side'),
                bust_lift=dict(NEW, label='Lift', role='how high the breast sits', hard=[-1., 1.], soft=[-1., 1.], default=0., range_note='-1 hangs softly, 0 natural, 1 lifted as in a bra'),
                bust_close=dict(NEW, label='Closer together', role='pushed to the middle', hard=[0., 1.], soft=[0., 1.], default=0., range_note='0 natural, 1 as in a push-up'))


def main(out):
    t0 = time.time(); out = Path(out); sha = build_r45.sha; p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8')); J['controls'] = {k: c for k, c in J['controls'].items() if k not in CONTROLS}; m = load(); b = geo.Body(); v = np.asarray(m.deform({}, {'model_figure': 1.})[0], float).copy(); S, cc = Q.shapes(b, v, m.tri); Z = {}
    for k, d in S.items():
        i = np.flatnonzero(np.abs(d).max(1) > 0); Z[k+'.i'] = i.astype(np.uint16); Z[k+'.d'] = d[i].astype(np.float32)
    np.savez_compressed(out/'Tissue_Bust_R6.npz', **Z)
    build_r45.write(out/'Tissue_Bust_R6.json', dict(schema='human-studio-tissue-bust/1', status='experimental, R6', origin='computed from the project body', shapes=list(S), levels=len(Q.LEVELS)-1, forms=list(Q.FORMS), by='fat_chest', old_size_left=.3, volume_cc=cc, note='Weight of size i: straight lines between the sizes 0, 1/4, 1/2, 3/4, 1. The older positive breast size fades to old_size_left while the bust grows.'))
    J['controls'].update(CONTROLS); build_r45.write(p, J); p = out/'Tissue_Spec_R4.json'; spec = json.loads(p.read_text(encoding='utf8')); spec['files'] = {n: sha(out/n) for n in dict.fromkeys([*spec['files'], 'Tissue_Bust_R6.npz', 'Tissue_Bust_R6.json'])}; build_r45.write(p, spec); print(f'R6 bust: {len(S)} shapes, volumes {cc}, {time.time()-t0:.0f} s')


if __name__ == '__main__':
    geo.elsewhere(__doc__) if 'here' not in sys.argv else None; main(sys.argv[1])
