"""Add the R4.5 corrective shapes for combinations to data/. Reads the approved files, never rewrites them. About 15 seconds.
Approved by the owner on 2026-12-26, so this script refuses to write into data/. Copy data/ to OUT_FOLDER first. The corrective files come
out byte-identical, the controls and the specification in the state of R4.5.

    python build/build_r45.py OUT_FOLDER        needs NumPy, SciPy and Blender's mathutils (bpy wheel, or Blender with SciPy)"""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
import correctives_r45 as K                                                                 # noqa: E402
import build_r44                                                                            # noqa: E402
from tissue.layer import SCHEMA, CORE                                           # noqa: E402
sha, write = build_r44.sha, build_r44.write
APPROVED = build_r44.APPROVED+[dict(stage='R4.4', file=f, on='2026-12-25', by='project owner', sha256=h) for f, h in (
    ('Tissue_Coupling_R4.json', 'c3cb9c92ce1d0e2d7276cb47a0a23de02f8dcbf0910a91d5c84d78faeec80f48'), ('Tissue_Coupling_R4.npz', '03a769481d3a5db24e446aa948c2dbb75bce6c70bcc24da86be6eb2a1eef0b45'))]
EDGES = dict(label='Smooth transitions', tissue='switch', stage='R4.5', status='experimental', role='switch, moves no vertex itself', hard=[-1., 1.], soft=[-1., 1.], default=0., range_note='-1 off, as in R4.4. 0 where muscle or fat is used. 1 on the bare body too')
FULL = {'fat_gluteal': 2., 'fat_thigh': 2., 'fat_lower_leg': 1.95, 'fat_abdomen': 1.38, 'fat_back': 1.38}         # full hips and legs over a fuller belly, where the corner is sharpest


def main(out=None, b=None):
    t0 = time.time(); out = Path(out) if out else HERE.parent/'data'; wrong = [a['file'] for a in APPROVED if sha(out/a['file']) != a['sha256']]
    if wrong:
        raise SystemExit(f'These files differ from the approved ones: {wrong}. Restore them first.')
    b = b or geo.Body(); sys.path.insert(0, str(CORE))
    from deformation.engine import load as load_body
    body = load_body(CORE); deform = lambda s: np.asarray(body.deform(s)[0], float); E = K.edges(b, deform)
    # -- the full figure behind hip_line: approved shapes and approved bridges, added up without the layer
    D = np.zeros_like(b.v); Q = {}
    for f in ('Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_3.npz', 'Tissue_Coupling_R4.npz'):
        with np.load(out/f, allow_pickle=False) as d:
            Q |= {k: d[k] for k in d.files}
    add = lambda n, part, w: D.__setitem__(Q[n+'.i'].astype(np.int64), D[Q[n+'.i'].astype(np.int64)]+w*Q[f'{n}.{part}']); soft = json.loads((out/'Tissue_Coupling_R4.json').read_text(encoding='utf8'))['bridge']['soft']
    for s in 'lr':
        for k, a in FULL.items():
            add(f'{k}_{s}', 'pos', min(a, 1.)); add(f'{k}_heavy_{s}', 'pos', a-1)
        d = 2.-FULL['fat_abdomen']; add(f'hip_to_flank_heavy_{s}', 'd', d*d/(d+soft))
    S = {**E, **K.hip_line(b, b.v+D)}; Z = {}
    for k, c in S.items():
        i = np.flatnonzero(np.abs(c).max(1) > 0); Z[k+'.i'] = i.astype(np.uint16); Z[k+'.d'] = c[i].astype(np.float32)
    np.savez_compressed(out/'Tissue_Correctives_R4_5.npz', **Z)
    write(out/'Tissue_Correctives_R4_5.json', dict(schema='human-studio-tissue-correctives/1', status='experimental, R4.5', origin='computed from the project body and the approved shapes', edges=list(E), areas=K.AREAS, split=list(K.SPLIT), full_at=K.FULL_AT, fair_mm=K.FAIR, hip=K.HIP,
        peak_mm={k: round(float(np.linalg.norm(c, axis=1).max()*1e3), 2) for k, c in S.items()}))
    p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8'))
    for c in J['controls'].values():
        c['status'] = 'approved by the owner on 2026-12-25'
    J['controls']['edges'] = EDGES; J['schema'] = SCHEMA; write(p, J); p = out/'Tissue_Spec_R4.json'; spec = json.loads(p.read_text(encoding='utf8'))
    spec.update(schema=SCHEMA, stage='R4.5 correctives for combinations, static only', approved=APPROVED)
    spec['files'] = {n: sha(out/n) for n in dict.fromkeys([*spec['files'], 'Tissue_Correctives_R4_5.npz', 'Tissue_Correctives_R4_5.json'])}; write(p, spec); print(f'R4.5: {len(S)} corrective shapes, {time.time()-t0:.0f} s'); return b


if __name__ == '__main__':
    geo.elsewhere(__doc__); main(sys.argv[1])
