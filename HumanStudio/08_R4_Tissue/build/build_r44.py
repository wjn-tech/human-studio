"""Add the R4.4 coupling to data/: main sliders, linked neighbours, frame size, covered waist edges and the weight estimate.
Approved by the owner on 2026-12-25, so this script refuses to write into data/. Copy data/ to OUT_FOLDER first. The coupling files come
out byte-identical, the controls and the specification in the state of R4.4.

    python build/build_r44.py OUT_FOLDER        needs NumPy, SciPy and Blender's mathutils (bpy wheel, or Blender with SciPy)"""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
import coupling_r44 as K                                                                    # noqa: E402
from tissue.layer import SCHEMA, CORE, MUSCLE_DENSITY, FAT_DENSITY                          # noqa: E402
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
APPROVED = [dict(stage=s, file=f, on='2026-12-25', by='project owner', sha256=h) for s, f, h in (       # fixed values, never computed here
    ('R4.1', 'Tissue_Shapes_R4.npz', '4d7f7cd624807014bbe8bd4403da371739cc421750dd4ab3dce52b4d8c0aeccd'), ('R4.2', 'Tissue_Shapes_R4_2.npz', '7a0d5c7660a51c7885a39f09a7aa3ad0565c591fb9cf78cbcd616503476399b8'),
    ('R4.2', 'Tissue_Detail_R4_2.npz', '91604e2f6be6ed76547e71f3d90c09ce4d7a09fc2078c632df0028a4cfe533f7'), ('R4.3', 'Tissue_Shapes_R4_3.npz', 'af8cd0791271da8e6ca08a2ec0f1179303c573e4582eb55732422f3d3461e21d'))]
MAIN = dict(body_fat=('Body fat', 'main_fat', [-1., 2.], 'all fat areas together'), body_fat_place=('Where fat sits', 'main_fat', [-1., 1.], '-1 hips and legs, +1 belly, back and chest'),
            body_muscle=('Muscle', 'main_muscle', [-1., 1.], 'all muscles together'), body_muscle_place=('Where muscle sits', 'main_muscle', [-1., 1.], '-1 legs, +1 upper body'),
            plain=('Areas do not act on each other', 'switch', [0., 1.], '1 = plain addition as in R4.3'))
HEAD_LITRES = 2.69                                          # volume of the V2 head and collar above the neck rim, measured on the meshes
write = lambda p, J: p.write_text(json.dumps(J, indent=1)+'\n', encoding='utf8')


def main(out=None, b=None):
    t0 = time.time(); out = Path(out) if out else HERE.parent/'data'; wrong = [a['file'] for a in APPROVED if sha(out/a['file']) != a['sha256']]
    if wrong:
        raise SystemExit(f'These files differ from the approved ones: {wrong}. Restore them first.')
    b = b or geo.Body(); sys.path.insert(0, str(CORE))
    from deformation.engine import load as load_body
    body = load_body(CORE); deform = lambda s: np.asarray(body.deform(s)[0], float)
    # -- controls
    p = out/'Tissue_Controls_R4.json'; J = json.loads(p.read_text(encoding='utf8')); C = {k: c for k, c in J['controls'].items() if k not in MAIN}
    for c in C.values():
        c['status'] = 'approved by the owner on 2026-12-25'
        for k in ('beyond_status', 'cover_status'):
            if k in c:
                c[k] = 'approved by the owner on 2026-12-25'
    for k, (label, kind, hard, note) in MAIN.items():
        C[k] = dict(label=label, tissue=kind, stage='R4.4', status='experimental', role='main control, moves no vertex itself', hard=hard, soft=[-.6, 1.6] if hard[1] > 1 else [max(hard[0], -.8), .8], default=0., range_note=note)
    J.update(schema=SCHEMA, rule='effective left value = main slider with its pattern + shared value + left offset, same for right, held inside the range of the control; then neighbouring fat areas pull each other along', controls=C)
    # -- mass of each area at +1, needed to move tissue around without changing the total
    V = {}; T = b.t; vol = lambda v: float(np.einsum('ij,ij->i', v[T[:, 0]]-o, np.cross(v[T[:, 1]]-o, v[T[:, 2]]-o)).sum()/6); o = b.v[b.rim].mean(0); v0 = vol(b.v)
    for f in ('Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz', 'Tissue_Shapes_R4_3.npz'):
        with np.load(out/f, allow_pickle=False) as d:
            for k in d.files:
                n, part = k.rsplit('.', 1); a = n[:-2].removesuffix('_heavy'); j = {'neg': 0, 'pos': 1}.get(part)
                if j is not None and a in K.RING_OF:
                    v = b.v.copy(); v[d[n+'.i'].astype(np.int64)] += d[k]; V.setdefault(a, [0., 0., 0.])[2 if a != n[:-2] else j] += (vol(v)-v0)*1e3*(FAT_DENSITY if a.startswith('fat') else MUSCLE_DENSITY)*(1 if j else -1)
    P = {}
    for f in ('Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_3.npz'):
        with np.load(out/f, allow_pickle=False) as d:
            for k in d.files:
                if k.endswith('.pos') and k.startswith('fat_'):
                    P[k[:-4]] = np.zeros_like(b.v); P[k[:-4]][d[k[:-4]+'.i'].astype(np.int64)] = d[k]
    S = K.covered(b, deform); B = K.bridges(b, lambda k, s: P[f'{k}_{s}']); Z = {}; peak = lambda q: {k: round(float(np.linalg.norm(c, axis=1).max()*1e3), 2) for k, c in q.items()}
    for k, c in {**S, **B}.items():
        i = np.flatnonzero(np.abs(c).max(1) > 0); Z[k+'.i'] = i.astype(np.uint16); Z[k+'.d'] = c[i].astype(np.float32)
    np.savez_compressed(out/'Tissue_Coupling_R4.npz', **Z)
    write(out/'Tissue_Coupling_R4.json', dict(schema='human-studio-tissue-coupling/1', status='experimental, R4.4', origin='artistic values by the project, not measured data',
        main={n: dict(amount=f'body_{n}', pattern=f'body_{n}_place', share_minus=lo, share_plus=hi, range=[-1., top], shift=K.SHIFT, kg={k: [round(x, 4) for x in V[k]] for k in lo}) for n, lo, hi, top in (('fat', K.FAT_LEGS, K.FAT_TRUNK, 2.), ('muscle', K.MUSCLE_LEGS, K.MUSCLE_UPPER, 1.))},
        link=dict(K.LINK, pairs=[list(x) for x in K.PAIRS]), frame=dict(limits=list(K.FRAME_LIMITS), of=K.RING_OF, rings=K.rings(b)), covered=dict(by='fat_abdomen', sliders=list(S), peak_mm=peak(S)), bridge=dict(K.BRIDGE, shapes={k: dict(full=list(f), lean=l) for k, (f, l, _) in K.BRIDGES.items()}, peak_mm=peak(B)),
        mass=dict(head_litres=HEAD_LITRES, note='weight = (body without tissue + head) x 1.0 kg per litre + added muscle and fat. An estimate, not a medical value')))
    write(p, J); p2 = out/'Tissue_Spec_R4.json'; spec = json.loads(p2.read_text(encoding='utf8'))
    spec.update(schema=SCHEMA, stage='R4.4 coupling of muscle, fat and body proportions, static only', approved=APPROVED)
    spec['files'] = {n: sha(out/n) for n in ('Tissue_Fields_R4.npz', 'Tissue_Shapes_R4.npz', 'Tissue_Shapes_R4_2.npz', 'Tissue_Shapes_R4_3.npz', 'Tissue_Detail_R4_2.npz', 'Tissue_Coupling_R4.npz', 'Tissue_Coupling_R4.json', 'Tissue_Controls_R4.json', 'Tissue_Proxies_R4.json')}
    write(p2, spec); print(f'R4.4 coupling written, {time.time()-t0:.0f} s'); return b


if __name__ == '__main__':
    geo.elsewhere(__doc__); main(sys.argv[1])
