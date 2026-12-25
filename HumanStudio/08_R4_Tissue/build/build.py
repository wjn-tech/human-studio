"""Build all R4.1 data from the frozen body. About one minute.

    python build/build.py OUT_FOLDER                  with the bpy wheel, or with Blender's Python plus SciPy

The R4.1 shapes in data/ are approved, so this script refuses to write there. It builds a complete R4.1 data folder somewhere else,
for comparison or for trying painted fields. Only after a new approval: python build/build.py --replace-approved, then build_r42.py and detail.py.
The core folder is only read."""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import geo                                                                                  # noqa: E402
from atlas import MUSCLES, REGION_FROM_MUSCLES                                              # noqa: E402
from atlas_layers import FAT                                                     # noqa: E402
from fields import Build, BONE_IDS, SIDES, SKIN_MM, ABDOMINAL_WALL_MM                       # noqa: E402
from shapes import build_shapes, trim, MUSCLE, FAT_CONTROL, MIDLINE                                        # noqa: E402
from tissue.layer import SCHEMA, topology_id                                                # noqa: E402

LABEL = dict(muscle_deltoid='Shoulder (deltoid)', muscle_biceps='Front of upper arm', muscle_triceps='Back of upper arm', muscle_quadriceps='Front of thigh', muscle_hamstrings='Back of thigh',
             muscle_adductors='Inner thigh', muscle_gluteal='Glutes', muscle_abdominal='Abdominals', fat_abdomen='Belly and waist', fat_gluteal='Buttocks', fat_upper_arm='Upper arm', fat_thigh='Thigh')
COVER = dict(muscle_deltoid='fat_upper_arm', muscle_biceps='fat_upper_arm', muscle_triceps='fat_upper_arm', muscle_quadriceps='fat_thigh', muscle_hamstrings='fat_thigh', muscle_adductors='fat_thigh',
             muscle_gluteal='fat_gluteal', muscle_abdominal='fat_abdomen')
REQUESTED = {'muscle_deltoid', 'muscle_biceps', 'muscle_triceps', 'muscle_quadriceps', 'muscle_hamstrings', 'muscle_adductors', 'fat_abdomen', 'fat_gluteal'}
sha = lambda b: hashlib.sha256(b).hexdigest()


def main(out=None):
    t0 = time.time(); data = HERE.parent/'data'; out = Path(out) if out else data; out.mkdir(parents=True, exist_ok=True)
    q = Build(); b = q.b; use_edits(q, data/'edits/Tissue_Edits_R4.npz'); S = build_shapes(q); core = np.load(geo.CORE/'canonical/body.npz', allow_pickle=False)
    # -- fields
    F = dict(sorted(q.F.items())); F['id__volume_group'] = q.volume_id; F['id__nearest_bone'] = q.bone_id; F['id__muscle'] = q.muscle_id
    F['vector__fibre_direction'] = q.fibre.astype(np.float32); F['vector__soft_normal'] = b.n_soft.astype(np.float32)
    np.savez_compressed(out/'Tissue_Fields_R4.npz', **F)
    # -- shapes, sparse
    Z = {}
    for k, d in S.items():
        base = k[:-2]; use = [d['pos'], d['neg']]
        if base in COVER:
            w = b.diffuse(d['pos'], 24.); sx = q.x*(1 if k.endswith('_l') else -1); w *= geo.smooth((sx+.020)/.006 if base in MIDLINE else sx/.012)[:, None]
            use.append(trim(w))
        i = np.flatnonzero(np.max([np.abs(a).max(1) for a in use], axis=0) > 1e-6); i = i[~np.isin(i, b.rim)]
        Z[k+'.i'] = i.astype(np.uint16); Z[k+'.pos'] = d['pos'][i].astype(np.float32); Z[k+'.neg'] = d['neg'][i].astype(np.float32)
        if base in COVER:
            Z[k+'.soft'] = use[2][i].astype(np.float32)
    inner = np.flatnonzero((np.abs(b.v[:, 0]) < .075) & (b.v[:, 2] > .50) & (b.v[:, 2] < q.hip_line+.004) & (np.abs(b.v[:, 0]) > .001) & (b.n[:, 0]*np.sign(b.v[:, 0]) < .35))
    Z['guard_inner_thigh.i'] = inner.astype(np.uint16)
    np.savez_compressed(out/'Tissue_Shapes_R4.npz', **Z)
    # -- controls
    C = {}
    for k in [*MUSCLE, *FAT_CONTROL]:
        kind = k.split('_')[0]; pk = lambda e: round(float(max(np.linalg.norm(S[f'{k}_{s}'][e], axis=1).max() for s in 'lr')*1e3), 2)
        C[k] = dict(label=LABEL[k], tissue=kind, status='experimental', role='requested test region' if k in REQUESTED else 'counterpart, needed to compare muscle with fat in the same place',
                    hard=[-1., 1.], soft=[-.6, .8], default=0., peak_mm={'+1': pk('pos'), '-1': pk('neg')}, parts=MUSCLE[k]['parts'] if kind == 'muscle' else FAT_CONTROL[k]['areas'])
        if k in COVER:
            C[k].update(covered_by=COVER[k], cover_share=.85)
        for s, n in (('l', 'left'), ('r', 'right')):
            C[f'{k}_{s}'] = dict(label=f'{LABEL[k]}, {n} offset', tissue=kind, status='experimental', parent=k, side=s.upper(), hard=[-1., 1.], soft=[-.5, .5], default=0.)
    (out/'Tissue_Controls_R4.json').write_text(json.dumps(dict(schema=SCHEMA, rule='effective left value = shared value + left offset, same for right; each effective value stays within [-1, 1]', controls=C), indent=1)+'\n', encoding='utf8')
    # -- skeleton, muscle paths and collision capsules
    near = lambda p: int(b.kd.query(p)[1])
    M = {f'{k}_{s}': dict(path_vertices=[near(p.G[i, p.NV//2]) for i in np.linspace(0, p.NU-1, 9).astype(int)], length_m=round(float(np.linalg.norm(np.diff(p.G[:, p.NV//2], axis=0), axis=1).sum()), 4),
                          width_mm=round(float(np.median(p.width)*1e3), 1), origin_bone=BONE_IDS[q.bone_id[near(p.G[2, p.NV//2])]], insertion_bone=BONE_IDS[q.bone_id[near(p.G[-3, p.NV//2])]]) for (k, s), p in q.P.items()}
    caps = capsules(b)
    (out/'Tissue_Proxies_R4.json').write_text(json.dumps(dict(schema=SCHEMA, note='Engineering proxies on the default body, metres. Not a skeleton rig (R5) and not a solver mesh (R6). Bone names under a muscle path mean the bone proxy nearest to the skin there, not a medical attachment.',
                                                               bones=q.tubes, muscles=M, collision_capsules=caps, collision_pairs=[['upper_arm_L', 'trunk'], ['upper_arm_R', 'trunk'], ['forearm_L', 'trunk'], ['forearm_R', 'trunk'], ['thigh_L', 'thigh_R'], ['lower_leg_L', 'lower_leg_R']]), indent=1)+'\n', encoding='utf8')
    # -- specification
    spec = dict(schema=SCHEMA, stage='R4.1 anatomical semantics and tissue data, static only', solver_enabled=False, calibrated_biomechanics=False,
                body=dict(object_name='Body Canonical | P2.1 v14 Long Arc Toe Ends', vertices=len(b.v), polygons=int(len(core['counts'])), triangles=len(b.t), topology_sha256=topology_id(core['counts'], core['flat']),
                          points_sha256=sha(np.ascontiguousarray(core['v'], '<f4').tobytes()), uv_sha256=sha(np.ascontiguousarray(core['uv'], '<f4').tobytes()), space='metres, +Z up, -Y front, +X character left, T-pose'),
                ids=dict(volume_group=q.vnames, bone=BONE_IDS, muscle=q.mus_names), regions=q.region_list, fields=q.meta,
                constants=dict(skin_mm=SKIN_MM, abdominal_wall_mm=ABDOMINAL_WALL_MM), adherence_zones=q.zones, muscles={k: len(v) for k, v in MUSCLES.items()}, region_from_muscles=REGION_FROM_MUSCLES,
                fat_areas={k: {a: d[a] for a in ('base', 'gain', 'lean')} for k, d in FAT.items()},
                sources=dict(K='Kirwan 2023, PMC10448935, table 4: names and places of zones of adherence', R='Five lower-body zones of adherence as listed in PMC4186292 and Cleve Clin J Med 87(6):367',
                             U='J Transl Med 2025, PMC11869708: ultrasound thickness in women; proportions between areas only', A='General surface anatomy, placed by eye on this sculpt'),
                limits=['Artistic and engineering proxies. Not medically validated and not anatomically exact.', 'Thickness is the distance from this skin to simple bone tubes, not a scan.',
                        'Stiffness, damping and mobility are relative numbers without physical units.', 'The static fat shapes show a standing or T-pose body at rest under gravity. A later solver must start from them as its rest state and must not add gravity a second time.',
                        'Limb edges of this mesh are about 10 mm long, so forms narrower than about 30 mm cannot be shown by the mesh alone.'],
                shape_files=['Tissue_Shapes_R4.npz'], files={n: sha((out/n).read_bytes()) for n in ('Tissue_Fields_R4.npz', 'Tissue_Shapes_R4.npz', 'Tissue_Controls_R4.json', 'Tissue_Proxies_R4.json')})
    (out/'Tissue_Spec_R4.json').write_text(json.dumps(spec, indent=1)+'\n', encoding='utf8')
    print(f'built {len(q.F)} fields, {len(S)} side shapes in {time.time()-t0:.0f} s')
    for n in sorted(out.iterdir()):
        print(f'  {n.name}  {n.stat().st_size/1e6:.2f} MB')
    return q, S


def use_edits(q, path):
    """Fields painted in Blender flow into the rebuilt shapes: fat areas and skin attachment directly, muscles as a gain on their bulge."""
    if not path.is_file():
        return
    with np.load(path, allow_pickle=False) as d:
        for k in d.files:
            if k == 'topology' or k not in q.F:
                continue
            w, old = d[k].astype(float), q.F[k].astype(float); kind, name = k.split('__'); q.F[k] = d[k]; key = (name[:-2], name[-1])
            if kind == 'fat':
                q.FW[key] = w
            elif kind == 'muscle':
                q.belly[key] = np.clip(q.b.diffuse(q.belly[key]*np.clip((w+.02)/(old+.02), 0, 3), 3.), 0, None); q.MW[key] = w
            elif k == 'tissue__skin_attachment':
                q.A = w; q.Af = np.clip(q.Af+w-old, 0, 1)
            print('  using painted field', k)


def capsules(b):
    """Collision capsules fitted to this body's own cross-sections."""
    out = []; v = b.v
    for sg, s in SIDES:
        x = v[:, 0]*sg
        for n, a, c in (('upper_arm', .175, .425), ('forearm', .440, .625)):
            f = lambda q: (np.array([sg*q, *b.arm_axis(q)]), .5*np.ptp(v[(np.abs(x-q) < .008) & (v[:, 2] > 1.30)][:, 1:], axis=0).mean())
            (p, r), (p2, r2) = f(a), f(c); out.append(dict(body=f'{n}_{s}', a=p.round(4).tolist(), b=p2.round(4).tolist(), radius_a=round(float(r), 4), radius_b=round(float(r2), 4)))
        for n, a, c in (('thigh', .840, .560), ('lower_leg', .440, .110)):
            f = lambda q: (np.array([sg*b.leg_axis(q)[0], b.leg_axis(q)[1], q]), .5*np.ptp(v[(np.abs(v[:, 2]-q) < .008) & (x > .002) & (x < .3)][:, :2], axis=0).mean())
            (p, r), (p2, r2) = f(a), f(c); out.append(dict(body=f'{n}_{s}', a=p.round(4).tolist(), b=p2.round(4).tolist(), radius_a=round(float(r), 4), radius_b=round(float(r2), 4)))
    for i, (a, c) in enumerate(((1.360, 1.240), (1.240, 1.120), (1.120, .960))):
        f = lambda q: v[(np.abs(v[:, 2]-q) < .008) & (np.abs(v[:, 0]) < .19)]
        p, p2 = f(a), f(c); r = lambda k: .5*np.ptp(k[:, :2], axis=0).min(); m = lambda k, q: [0., round(float(.5*(k[:, 1].min()+k[:, 1].max())), 4), q]
        out.append(dict(body='trunk', part=i, a=m(p, a), b=m(p2, c), radius_a=round(float(r(p)), 4), radius_b=round(float(r(p2)), 4)))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--replace-approved']:
        main()
    elif len(a) == 1 and not a[0].startswith('-') and Path(a[0]).resolve() != (HERE.parent/'data').resolve():
        main(a[0])
    else:
        raise SystemExit(__doc__)
