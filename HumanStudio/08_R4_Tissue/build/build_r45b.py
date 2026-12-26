"""Add the breast shapes and their two controls to data/. Reads the approved files, never rewrites them. About 15 seconds.
Approved by the owner on 2026-12-26, so this script refuses to write into data/. Copy data/ to OUT_FOLDER first.

    python build/build_r45b.py OUT_FOLDER        needs NumPy, SciPy and Blender's mathutils (bpy wheel, or Blender with SciPy)"""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
import breast_r45 as K                                                                 # noqa: E402
import build_r45                                                                            # noqa: E402
from tissue.layer import SCHEMA                                           # noqa: E402
sha, write = build_r45.sha, build_r45.write
APPROVED = build_r45.APPROVED+[dict(stage='R4.5', file=f, on='2026-12-26', by='project owner', sha256=h) for f, h in (
    ('Tissue_Correctives_R4_5.json', '4f078191f46610c7fc36a204bf48c09c3e37893084c60d531b7bd704747b1bf1'), ('Tissue_Correctives_R4_5.npz', '8f32add45ff7ec923d75ded63e99f0cfa3922ddf7781dfae2a03045ef3c6c9ac'))]
NEW = dict(tissue='breast', stage='R4.5b', status='experimental')
CONTROLS = dict(breast_size=dict(NEW, label='Breast size', role='size at the same body fat', hard=[-1., 1.], soft=[-1., 1.], default=0., range_note='-1 smallest, 0 follows the body fat, 1 largest'),
                **{f'breast_size_{q}': dict(NEW, label=f'Breast size, {w} offset', parent='breast_size', side=q.upper(), hard=[-1., 1.], soft=[-.3, .3], default=0.) for q, w in (('l', 'left'), ('r', 'right'))},
                breast_fixed=dict(NEW, tissue='switch', label='Breasts do not follow body fat', role='switch, moves no vertex itself', hard=[0., 1.], soft=[0., 1.], default=0., range_note='1 gives R4.5'))


def main(out=None, b=None):
    t0 = time.time(); out = Path(out) if out else HERE.parent/'data'; wrong = [a['file'] for a in APPROVED if sha(out/a['file']) != a['sha256']]
    if wrong:
        raise SystemExit(f'These files differ from the approved ones: {wrong}. Restore them first.')
    b = b or geo.Body(); S = K.shapes(b); Z = {}; C = {}
    with np.load(out/'Tissue_Coupling_R4.npz', allow_pickle=False) as d:
        for k in json.loads((out/'Tissue_Coupling_R4.json').read_text(encoding='utf8'))['covered']['sliders']:
            C[k] = np.zeros_like(b.v); C[k][d[k+'.i'].astype(np.int64)] = d[k+'.d']
    T = K.knots(b, C); S |= T
    for k, c in S.items():
        i = np.flatnonzero(np.abs(c).max(1) > 0); Z[k+'.i'] = i.astype(np.uint16); Z[k+'.d'] = c[i].astype(np.float32)
    np.savez_compressed(out/'Tissue_Breast_R4.npz', **Z)
    write(out/'Tissue_Breast_R4.json', dict(schema='human-studio-tissue-breast/1', status='experimental, R4.5b', origin='computed from the project body', shapes=list(S), by='fat_chest', knots=[k[5:] for k in T], follow=K.FOLLOW, limits=list(K.LIMITS), room=K.ROOM, peak_mm={k: round(float(np.linalg.norm(c, axis=1).max()*1e3), 2) for k, c in S.items()}))
    p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8'))
    for k, c in J['controls'].items():
        c['status'] = 'approved by the owner on '+('2026-12-26' if k == 'edges' else '2026-12-25')
    J['controls'].update(CONTROLS); J['schema'] = SCHEMA; write(p, J); p = out/'Tissue_Spec_R4.json'; spec = json.loads(p.read_text(encoding='utf8'))
    spec.update(schema=SCHEMA, stage='R4.5b breasts, static only', approved=APPROVED)
    spec['files'] = {n: sha(out/n) for n in dict.fromkeys([*spec['files'], 'Tissue_Breast_R4.npz', 'Tissue_Breast_R4.json'])}; write(p, spec); print(f'R4.5b: {len(S)} shapes, {time.time()-t0:.0f} s'); return b


if __name__ == '__main__':
    geo.elsewhere(__doc__); main(sys.argv[1])
