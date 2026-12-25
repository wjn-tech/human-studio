"""Build the R4.2 shapes again, for comparison. They were approved on 2026-12-25, so this script refuses to write into data/.

    python build/build.py OUT_FOLDER; python build/build_r42.py OUT_FOLDER; python build/detail.py OUT_FOLDER

The result is byte-identical to the approved files. It uses the default body from before the chest repair, as the approved build did."""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
from fields import Build                                                                    # noqa: E402
from shapes_r42 import build, MUSCLE2, LABEL2, COVER2                                       # noqa: E402
from shapes import trim                                                                     # noqa: E402
from repair import repair_shapes                                                            # noqa: E402
from tissue.layer import SCHEMA                                                             # noqa: E402
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
APPROVED = dict(file='Tissue_Shapes_R4.npz', on='2026-12-25', by='project owner', sha256='4d7f7cd624807014bbe8bd4403da371739cc421750dd4ab3dce52b4d8c0aeccd')          # the approved file itself, never computed here


def main(out=None):
    t0 = time.time(); out = Path(out) if out else HERE.parent/'data'; q = Build(log=lambda *a: None); b = q.b; S = build(q); Z = {}
    for k, d in S.items():
        use = [d['pos'], d['neg']]; base = k[:-2]
        if base in COVER2:
            sx = q.x*(1 if k.endswith('_l') else -1); use.append(trim(b.diffuse(d['pos'], 24.)*geo.smooth(sx/.012)[:, None]))
        i = np.flatnonzero(np.max([np.abs(a).max(1) for a in use], axis=0) > 1e-6); i = i[~np.isin(i, b.rim)]
        Z[k+'.i'] = i.astype(np.uint16)
        for n, a in zip(('pos', 'neg', 'soft'), use):
            Z[f'{k}.{n}'] = a[i].astype(np.float32)
    spots, rep = repair_shapes(b)
    for s, d in rep.items():
        Z[f'repair_master_{s}.i'] = d['i'].astype(np.uint16); Z[f'repair_master_{s}.pos'] = d['d'].astype(np.float32); Z[f'repair_master_{s}.neg'] = np.zeros_like(d['d'], np.float32)
    np.savez_compressed(out/'Tissue_Shapes_R4_2.npz', **Z)
    p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8')); C = J['controls']
    C = {k: c for k, c in C.items() if c.get('stage', 'R4.1') == 'R4.1'}
    same = sha(out/APPROVED['file']) == APPROVED['sha256']
    for c in C.values():
        c.update(stage='R4.1', status='approved by the owner on 2026-12-25' if same else 'experimental, changed after the approval of 2026-12-25')
    for k, d in MUSCLE2.items():
        pk = lambda e: round(float(max(np.linalg.norm(S[f'{k}_{s}'][e], axis=1).max() for s in 'lr')*1e3), 2)
        C[k] = dict(label=LABEL2[k], tissue='muscle', stage='R4.2', status='experimental', role='muscle distribution, R4.2', hard=[-1., 1.], soft=[-.6, .8], default=0., peak_mm={'+1': pk('pos'), '-1': pk('neg')}, parts=d['parts'])
        if k in COVER2:
            C[k].update(covered_by=COVER2[k], cover_share=.85)
        for s, n in (('l', 'left'), ('r', 'right')):
            C[f'{k}_{s}'] = dict(label=f'{LABEL2[k]}, {n} offset', tissue='muscle', stage='R4.2', status='experimental', parent=k, side=s.upper(), hard=[-1., 1.], soft=[-.5, .5], default=0.)
    C['repair_master'] = dict(label='Repair the spike at the right side of the chest', tissue='repair', stage='R4.2', status='proposal, off by default', role='moves a few vertices, topology unchanged', hard=[0., 1.], soft=[0., 1.], default=0., spots=spots)
    J.update(schema=SCHEMA, controls=C); p.write_text(json.dumps(J, indent=1)+'\n', encoding='utf8')
    p = out/'Tissue_Proxies_R4.json'; P = json.loads(p.read_text(encoding='utf8')); P['schema'] = SCHEMA; p.write_text(json.dumps(P, indent=1)+'\n', encoding='utf8')
    p = out/'Tissue_Spec_R4.json'; J = json.loads(p.read_text(encoding='utf8')); J.update(schema=SCHEMA, stage='R4.2 muscle distribution, static only', shape_files=['Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz'], approved=APPROVED)
    J['files'] = {n: sha(out/n) for n in ('Tissue_Fields_R4.npz', 'Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz', 'Tissue_Controls_R4.json', 'Tissue_Proxies_R4.json')}
    p.write_text(json.dumps(J, indent=1)+'\n', encoding='utf8'); print('' if same else 'WARNING: the R4.1 shapes differ from the approved file', end='' if same else '\n'); print(f'R4.2: {len(MUSCLE2)} muscle controls, {len(spots)} repair spots, {time.time()-t0:.0f} s'); return q, S


if __name__ == '__main__':
    geo.elsewhere(__doc__); main(sys.argv[1])
