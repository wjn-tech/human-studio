"""Add the R4.3 data to data/: four new fat controls, the heavier second stage of all fat controls, and the current status of every control.
The approved files Tissue_Shapes_R4.npz, Tissue_Shapes_R4_2.npz and Tissue_Detail_R4_2.npz are read and never rewritten. About one minute.

    python build/build_r43.py        needs NumPy, SciPy and Blender's mathutils (bpy wheel, or Blender with SciPy)"""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
from fields import Build                                                                    # noqa: E402
import shapes_r43 as S3                                                                     # noqa: E402
from tissue.layer import SCHEMA, TissueData, TissueModel                                    # noqa: E402
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
APPROVED = [dict(stage='R4.1', file='Tissue_Shapes_R4.npz', on='2026-12-25', by='project owner', sha256='4d7f7cd624807014bbe8bd4403da371739cc421750dd4ab3dce52b4d8c0aeccd'),
            dict(stage='R4.2', file='Tissue_Shapes_R4_2.npz', on='2026-12-25', by='project owner', sha256='7a0d5c7660a51c7885a39f09a7aa3ad0565c591fb9cf78cbcd616503476399b8'),
            dict(stage='R4.2', file='Tissue_Detail_R4_2.npz', on='2026-12-25', by='project owner', sha256='91604e2f6be6ed76547e71f3d90c09ce4d7a09fc2078c632df0028a4cfe533f7')]         # fixed values, never computed here
LABEL = dict(fat_back='Back', fat_chest='Chest and side of the chest', fat_forearm='Forearm', fat_lower_leg='Lower leg')
COVER = dict(muscle_chest='fat_chest', muscle_trapezius='fat_back', muscle_upper_back='fat_back', muscle_lats='fat_back', muscle_forearm='fat_forearm', muscle_calf='fat_lower_leg', muscle_shin='fat_lower_leg')
write = lambda p, J: p.write_text(json.dumps(J, indent=1)+'\n', encoding='utf8')


def refit(out, b):
    """The stored fields belong to the old body. At the eleven moved vertices they take the smooth value of the skin around them; every other value stays."""
    p = out/'Tissue_Fields_R4.npz'; v = np.load(geo.BEFORE)['vertex']; row = {int(k): i for i, k in enumerate(v)}; near = [[] for _ in v]
    for a, c in np.unique(np.sort(np.vstack([b.t[:, [0, 1]], b.t[:, [1, 2]], b.t[:, [2, 0]]]), axis=1), axis=0):
        for i, j in ((a, c), (c, a)):
            if i in row:
                near[row[i]].append((j, 1/max(np.linalg.norm(b.v[a]-b.v[c]), 1e-5)))
    A = np.eye(len(v)); other = np.zeros((len(v), len(b.v)))
    for i, q in enumerate(near):
        t = sum(w for _, w in q)
        for j, w in q:
            if j in row:
                A[i, row[j]] -= w/t
            else:
                other[i, j] += w/t
    M = np.linalg.solve(A, other)
    with np.load(p, allow_pickle=False) as d:
        F = {k: d[k] for k in d.files}
    for k, w in F.items():
        if w.dtype == np.float32 and w.ndim == 1:                    # directions and numbers of bones keep their value
            q = w.astype(float); q[v] = 0; w[v] = M@q
    np.savez_compressed(p, **F)


def border(k, b):
    """The seam at the neck, the hands and the feet stay exactly where they are. Deep between the legs, where four soft areas meet, the heavier stage is held back."""
    z = b.v[:, 2]
    if 'heavy' in k and ('abdomen' in k or 'gluteal' in k or 'thigh' in k):
        d = np.linalg.norm((b.v-[0, .012, .878])/[.022, .034, .020], axis=1); return (1-.55*np.exp(-d**2))[:, None]
    return (S3.smooth((z-.088)/.014) if 'lower_leg' in k else 1-S3.smooth((z-1.450)/.018) if k[:8] in ('fat_back', 'fat_ches') else np.ones(len(z)))[:, None]


def main(out=None, q=None):
    t0 = time.time(); out = Path(out) if out else HERE.parent/'data'; wrong = [a['file'] for a in APPROVED if sha(out/a['file']) != a['sha256']]
    if wrong:
        raise SystemExit(f'These files differ from the approved ones: {wrong}. Restore them first.')
    q = q or Build(log=lambda *a: None, current=True); b = q.b; core = np.load(geo.CORE/'canonical/body.npz', allow_pickle=False)
    # -- controls: status, wider range for fat, new fat
    p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8')); C = {k: c for k, c in J['controls'].items() if c.get('stage') != 'R4.3' and k != 'repair_master'}
    for k, c in C.items():
        c['status'] = 'approved by the owner on 2026-12-25'
        if c['tissue'] == 'fat' and not c.get('parent'):
            c.update(hard=[-1., 2.], soft=[-.6, 1.6], beyond=f'{k}_heavy', beyond_status='experimental, R4.3', range_note='up to 1 the approved shape, from 1 to 2 the heavier figure')
        if k in COVER:
            c.update(covered_by=COVER[k], cover_share=.85, cover_status='experimental, R4.3')
    for k in S3.LIGHT:
        C[k] = dict(label=LABEL[k], tissue='fat', stage='R4.3', status='experimental', role='fat distribution, R4.3', hard=[-1., 2.], soft=[-.6, 1.6], default=0., beyond=f'{k}_heavy', beyond_status='experimental, R4.3', range_note='from 1 to 2 the heavier figure')
        for s, n in (('l', 'left'), ('r', 'right')):
            C[f'{k}_{s}'] = dict(label=f'{LABEL[k]}, {n} offset', tissue='fat', stage='R4.3', status='experimental', parent=k, side=s.upper(), hard=[-1., 1.], soft=[-.5, .5], default=0.)
    J.update(schema=SCHEMA, controls=C)
    # -- shapes. The full figure (all fat at 1) comes from the same layer the runtime uses, guard included
    p2 = out/'Tissue_Spec_R4.json'; spec = json.loads(p2.read_text(encoding='utf8')); old = {}
    for f in ('Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz'):
        with np.load(out/f, allow_pickle=False) as d:
            for k in d.files:
                n, part = k.rsplit('.', 1); old.setdefault(n, {})[part] = d[k].astype(np.int64 if part == 'i' else np.float64)
    def full(new):
        D = np.zeros_like(b.v)
        for k in S3.CONTROLS:
            for s in 'lr':
                if f'{k}_{s}' in new:
                    D += new[f'{k}_{s}']['pos']
                else:
                    z = old[f'{k}_{s}']; D[z['i']] += z['pos']
        v = b.v+D; m = TissueModel.__new__(TissueModel); m.body = type('B', (), dict(base=b.v))(); m.data = type('D', (), dict(guard=old['guard_inner_thigh']['i']))(); TissueModel._guard(m, b.v, v); v[b.rim] = b.v[b.rim]; return v
    S, info = S3.build(q, full); S = {k: {n: a*border(k, b) for n, a in d.items()} for k, d in S.items()}; Z = {}; refit(out, b)
    for k, d in S.items():
        i = np.flatnonzero(np.max([np.abs(a).max(1) for a in d.values()], axis=0) > 1e-6); i = i[~np.isin(i, b.rim)]; Z[k+'.i'] = i.astype(np.uint16)
        for n, a in d.items():
            Z[f'{k}.{n}'] = a[i].astype(np.float32)
    for k, a in S3.covers(q, {f'{m}_{s}': old[f'{m}_{s}'] for m in COVER for s in 'lr'}).items():
        Z[f'{k}.soft'] = a.astype(np.float32)
    np.savez_compressed(out/'Tissue_Shapes_R4_3.npz', **Z)
    for k in S3.CONTROLS:
        pk = lambda n, e: round(float(max(np.linalg.norm(S[f'{n}_{s}'][e], axis=1).max() for s in 'lr')*1e3), 2)
        if k in S3.LIGHT:
            C[k]['peak_mm'] = {'+1': pk(k, 'pos'), '-1': pk(k, 'neg')}
        C[k].setdefault('peak_mm', {})['+1 to +2'] = pk(k+'_heavy', 'pos')
    write(p, J)
    # -- specification
    P = out/'Tissue_Proxies_R4.json'; spec['body'].update(points_sha256=hashlib.sha256(np.ascontiguousarray(core['v'], '<f4').tobytes()).hexdigest(), default_body='since 2026-12-25 without the chest spike, see docs/default_body_2026-12-25'); spec['detail']['status'] = 'approved by the owner on 2026-12-25'
    spec.update(schema=SCHEMA, stage='R4.3 fat distribution and heavier figures, static only', shape_files=['Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz', 'Tissue_Shapes_R4_3.npz'], approved=APPROVED)
    spec['files'] = {n: sha(out/n) for n in ('Tissue_Fields_R4.npz', 'Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz', 'Tissue_Shapes_R4_3.npz', 'Tissue_Detail_R4_2.npz', 'Tissue_Controls_R4.json', P.name)}
    write(p2, spec); print(f'R4.3: {len(S3.LIGHT)} new fat controls, {len(S3.CONTROLS)} heavy stages, {time.time()-t0:.0f} s'); return q, S, info


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
