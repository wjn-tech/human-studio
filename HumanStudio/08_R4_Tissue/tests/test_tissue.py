"""Automated engineering tests of the R4.1 tissue data and static shapes. Reads the project, writes only the report.
    python tests/test_tissue.py [report.json] [random_states]        needs NumPy, SciPy and Blender's mathutils (bpy wheel)
These are engineering checks. They say nothing about whether the shapes look right: that is the owner's decision."""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path
import bpy                                                                                  # noqa: F401  mathutils for the strict check
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
from tissue import load, TissueData, TissueError                                            # noqa: E402
m = load(); D = m.data
from validation.quality import check                                                        # noqa: E402
R, NUM = {}, {}; base = np.asarray(m.base, float); tri = np.asarray(m.tri); N = len(base); B = D.bases(); MUS = [b for b in B if b.startswith('muscle')]; FAT = [b for b in B if b.startswith('fat')]
F, spec = D.fields, D.spec; t0 = time.time()


def ok(name, cond, **num):
    R[name] = bool(cond); NUM.update(num); print(('ok   ' if cond else 'FAIL ')+name, num or '', flush=True)


def refused(f):
    try:
        f(); return False
    except (TissueError, ValueError):
        return True


def strict(s, t):
    v, h = m.deform(s, t); return check(m.base, v, m.tri, m.body_rim, m.head_rim, h, strict=True)


D0 = lambda t: m.deform({}, t)[0]-base
norm = lambda a: np.linalg.norm(a, axis=1)
# ---- 1 identity, reversibility, version safety
v0, _ = m.body.deform({}); v1, _ = m.deform({}, {}); ok('zero tissue is the approved body bit for bit', np.array_equal(v0, v1) and np.array_equal(v1, m.base))
some = {'height': .4, 'hip_width': .3} if 'hip_width' in m.params else {'height': .4}
ok('zero tissue on a changed body is the engine result bit for bit', np.array_equal(m.body.deform(some)[0], m.deform(some, {b: 0. for b in B})[0]))
a = m.deform({}, {'fat_abdomen': 1., 'muscle_deltoid': .5})[0].copy(); m.deform({}, {'fat_abdomen': -1.}); ok('the same input always gives the same result', np.array_equal(a, m.deform({}, {'fat_abdomen': 1., 'muscle_deltoid': .5})[0]) and np.array_equal(m.deform({}, {})[0], m.base))
flat = np.array(m.flat).copy(); flat[[0, 1]] = flat[[1, 0]]; ok('another vertex order or topology is refused', refused(lambda: TissueData(None, m.counts, flat, m.base))); moved = base.copy(); moved[5] += 1e-3; ok('another default body is refused', refused(lambda: TissueData(None, m.counts, m.flat, moved)))
tmp = Path(tempfile.mkdtemp())/'data'; shutil.copytree(D.root, tmp, ignore=shutil.ignore_patterns('edits')); p = tmp/'Tissue_Shapes_R4.npz'; z = bytearray(p.read_bytes()); z[len(z)//2] ^= 1; p.write_bytes(z); ok('a damaged file is refused', refused(lambda: TissueData(tmp))); shutil.rmtree(tmp.parent)
ok('values out of range, not finite or unknown are refused', all(refused(lambda t=t: m.deform({}, t)) for t in ({'fat_abdomen': 1.2}, {'fat_abdomen': float('nan')}, {'nope': .1}, {'fat_thigh': .8, 'fat_thigh_l': .5})))
# ---- 2 the fields
want = ['neck', 'trapezius', 'deltoid', 'pectoralis_major', 'rib_cage', 'latissimus_dorsi', 'erector_spinae', 'rectus_abdominis', 'external_oblique', 'waist', 'pelvis', 'gluteus_maximus', 'gluteus_medius', 'upper_arm_anterior', 'upper_arm_posterior',
        'forearm', 'thigh_anterior', 'thigh_posterior', 'thigh_medial', 'lower_leg_anterior', 'lower_leg_posterior', 'joint_shoulder', 'joint_elbow', 'joint_wrist', 'joint_hip', 'joint_knee', 'joint_ankle', 'joint_neck_base']
ok('every requested region exists for left and right', all(f'region__{k}_{s}' in F and (F[f'region__{k}_{s}'] > .5).sum() > 25 for k in want for s in 'LR'), regions=len(want)*2)
props = ['skeletal_influence', 'muscle_influence', 'fat_influence', 'skin_attachment', 'mobility', 'thickness_mm', 'stiffness', 'damping']
ok('every requested tissue property exists', all('tissue__'+k in F for k in props) and all(any(k.startswith(g) for k in F) for g in ('volume__', 'collision__', 'compression__')) and len(spec['adherence_zones']) > 0)
ok('every field has a value per vertex, a unit and a written meaning', all(len(w) == N and np.isfinite(w).all() for w in F.values()) and all(q.get('meaning') and q.get('unit') for q in spec['fields'].values()), fields=len(spec['fields']))
ok('fields stay in their range', all(F[k].min() >= 0 and (q['unit'] != '0..1' or F[k].max() <= 1+1e-6) for k, q in spec['fields'].items()))
vol = sum(F[k].astype(float) for k in F if k.startswith('volume__')); ok('volume groups sum to one', abs(vol-1).max() < 1e-5)
ok('left and right are separate fields', all(F[k][base[:, 0] < -.022].max(initial=0) < .01 for k in F if k.startswith(('muscle__', 'region__', 'fat__')) and k.endswith('_L')) and all(F[k][base[:, 0] > .022].max(initial=0) < .01 for k in F if k.startswith(('muscle__', 'region__', 'fat__')) and k.endswith('_R')))
E = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0); L = norm(base[E[:, 0]]-base[E[:, 1]]); long = L > .004; E, L = E[long], L[long]
steep = {}
for k, q in spec['fields'].items():
    if q['unit'] == '0..1' and not k.startswith('compression__'):
        w = F[k].astype(float); steep[k] = float((np.abs(w[E[:, 0]]-w[E[:, 1]])/np.maximum(L*1e3, 10)).max()*10)
worst = max(steep, key=steep.get); med = float(np.median(list(steep.values()))); ok('no field jumps from 0 to 1 between neighbours', steep[worst] < .75, steepest_change_per_10mm=round(steep[worst], 3), steepest_field=worst, median_field_steepest=round(med, 3))
adj = sparse.coo_matrix((np.ones(len(tri)*3), (tri.ravel(), np.roll(tri, 1, 1).ravel())), (N, N)).tocsr(); adj = adj+adj.T; parts = {}
for k in F:
    if k.startswith(('muscle__', 'region__')):
        i = np.flatnonzero(F[k] > .5); n, lab = connected_components(adj[i][:, i]); parts[k] = int((np.bincount(lab) > 4).sum())
ok('muscles and regions are single areas without specks', all(n == 1 for n in parts.values()), muscles_in_one_piece=sum(n == 1 for k, n in parts.items() if k.startswith('muscle__')), regions_in_one_piece=sum(n == 1 for k, n in parts.items() if k.startswith('region__')))
kd = cKDTree(base); d, j = kd.query(base*[-1, 1, 1], k=4); w = 1/(d+1e-4); w /= w.sum(1, keepdims=True); par = {}
for k in F:
    if k.startswith(('muscle__', 'region__', 'fat__')) and k.endswith('_L'):
        g = (F[k[:-1]+'R'].astype(float)[j]*w).sum(1); a = F[k].astype(float); par[k] = float(np.abs(a-g).sum()/a.sum())
k = max(par, key=par.get); ok('left and right agree on this slightly asymmetric sculpt', par[k] < .30, side_difference_median=round(float(np.median(list(par.values()))), 3), side_difference_worst=round(par[k], 3), side_difference_field=k)
# ---- 3 the shapes
full = {b: {a: D0({b: a}) for a in (-1., 1.)} for b in B}; nrm = np.zeros_like(base); fn = np.cross(base[tri[:, 1]]-base[tri[:, 0]], base[tri[:, 2]]-base[tri[:, 0]])
for i in range(3):
    np.add.at(nrm, tri[:, i], fn)
nrm /= norm(nrm)[:, None]; shape = {}
for b in B:
    for a in (-1., 1.):
        d = full[b][a]; n = norm(d); i = n > .15*n.max(); shape[f'{b} {a:+.0f}'] = dict(peak_mm=round(float(n.max()*1e3), 1), outward_share=round(float((np.sign(a)*(d[i]*nrm[i]).sum(1)/n[i] > .5).mean()), 3), moved_vertices=int((n > 1e-6).sum()))
NUM['shapes'] = shape; ok('more tissue moves skin outward, less moves it inward', all(q['outward_share'] > .9 for q in shape.values()), lowest_outward_share=min(q['outward_share'] for q in shape.values()))
hand, foot, neck = np.abs(base[:, 0]) > .66, base[:, 2] < .085, base[:, 2] > 1.47; still = max(float(norm(full[b][a][hand | foot | neck]).max()) for b in B for a in (-1., 1.)); ok('hands, feet and neck never move', still < 1e-9 and all((full[b][1.][m.body_rim] == 0).all() for b in B))
arm, leg, trunk = np.abs(base[:, 0]) > .20, base[:, 2] < .72, (base[:, 2] > .98) & (base[:, 2] < 1.30) & (np.abs(base[:, 0]) < .16)
far = dict(muscle_deltoid=leg | trunk, muscle_biceps=leg | trunk, muscle_triceps=leg | trunk, fat_upper_arm=leg | trunk, muscle_quadriceps=arm | trunk & (base[:, 2] > 1.05), muscle_hamstrings=arm | trunk, muscle_adductors=arm | trunk, fat_thigh=arm | trunk & (base[:, 2] > 1.05), muscle_gluteal=arm | leg & (base[:, 2] < .66), fat_gluteal=arm | leg & (base[:, 2] < .66), muscle_abdominal=arm | leg, fat_abdomen=arm | leg)
leak = max(float(norm(full[b][a][q]).max(initial=0)) for b, q in far.items() for a in (-1., 1.)); ok('unrelated body parts do not move', leak < 5e-5, largest_move_elsewhere_mm=round(leak*1e3, 4))
limb = [b for b in B if b not in ('muscle_abdominal', 'fat_abdomen')]; ok('a one-sided limb control never moves the other side', all((D0({b+'_l': 1.})[base[:, 0] < 0] == 0).all() and (D0({b+'_r': 1.})[base[:, 0] > 0] == 0).all() for b in limb))
ok('left plus right equals the shared control', all(np.abs(D0({b+'_l': .7, b+'_r': .7})-D0({b: .7})).max() < 1e-12 for b in B))
asp = {}
for k in ('deltoid', 'biceps', 'triceps_lateral', 'rectus_femoris', 'vastus_lateralis', 'biceps_femoris', 'semitendinosus', 'gluteus_maximus'):
    w = F[f'muscle__{k}_L'].astype(float); i = w > .5; x = base[i]-base[i].mean(0); e = np.sqrt(np.sort(np.linalg.eigvalsh(np.cov(x.T, aweights=w[i])))[::-1]); fib = F['vector__fibre_direction'][i]; u = np.linalg.eigh(np.cov(x.T))[1][:, -1]; asp[k] = [round(float(e[0]/e[1]), 2), round(float(np.degrees(np.arccos(np.clip(np.abs(fib@u), 0, 1))).mean()), 1)]
NUM['muscle_length_to_width_and_fibre_angle'] = asp; ok('limb muscles are long forms along their fibres, not round spots', all(asp[k][0] > 1.8 and asp[k][1] < 25 for k in asp if k not in ('deltoid', 'gluteus_maximus')))
# ---- 4 measurements: bones stay, girths follow
q0 = m.measure({}, tissue={}); steps = np.linspace(-1, 1, 9); girth = dict(muscle_biceps='upper_arm_circ', muscle_triceps='upper_arm_circ', fat_upper_arm='upper_arm_circ', muscle_quadriceps='thigh_circ', muscle_hamstrings='thigh_circ', muscle_adductors='thigh_circ', fat_thigh='thigh_circ', muscle_gluteal='hip_circ', fat_gluteal='hip_circ', fat_abdomen='waist_circ', muscle_abdominal='waist_circ')
cur = {b: [m.measure({}, tissue={b: float(a)})[g]*100 for a in steps] for b, g in girth.items()}; NUM['girth_cm_from_minus1_to_1'] = {b: [round(x, 2) for x in c] for b, c in cur.items()}; ok('girths grow steadily along every slider', all((np.diff(c) > 0).all() for c in cur.values()))
length = [k for k in q0 if any(s in k for s in ('length', 'height', 'inseam')) and not any(s in k for s in ('circ', 'waist_height', 'hip_height', 'bust'))]; allon = m.measure({}, tissue={b: 1. for b in B}); drift = {k: abs(allon[k]-q0[k])*1e3 for k in length}; k = max(drift, key=drift.get)
NUM['length_drift_mm'] = {a: round(c, 2) for a, c in drift.items()}; ok('height and bone lengths stay', abs(allon['height']-q0['height']) < 1e-9 and drift[k] < 6, lengths_checked=len(length), largest_length_drift_mm=round(drift[k], 2), largest_length_drift=k)
# ---- 5 same girth, muscle or fat
def match(g, ks, cm):
    lo, hi = 0., 1.
    for _ in range(22):
        a = (lo+hi)/2; lo, hi = (a, hi) if m.measure({}, tissue={k: a for k in ks})[g]*100 < cm else (lo, a)
    return {k: a for k in ks}
pair = {}
for name, g, mk, fk, cm, zone in (('upper arm +3 cm', 'upper_arm_circ', ['muscle_biceps', 'muscle_triceps'], ['fat_upper_arm'], q0['upper_arm_circ']*100+3., (np.abs(base[:, 0]) > .17) & (np.abs(base[:, 0]) < .42)), ('thigh +3.5 cm', 'thigh_circ', ['muscle_quadriceps', 'muscle_hamstrings', 'muscle_adductors'], ['fat_thigh'], q0['thigh_circ']*100+3.5, (base[:, 2] > .52) & (base[:, 2] < .84)), ('hips +3 cm', 'hip_circ', ['muscle_gluteal'], ['fat_gluteal'], q0['hip_circ']*100+3., (base[:, 2] > .80) & (base[:, 2] < .98) & (base[:, 1] > .0) & (np.abs(base[:, 0]) < .2))):
    a, b = match(g, mk, cm), match(g, fk, cm); da, db = D0(a), D0(b); gm, gf = (m.measure({}, tissue=t)[g]*100 for t in (a, b)); i = zone & (np.maximum(norm(da), norm(db)) > .002)
    pair[name] = dict(muscle=a, fat=b, girth_cm=[round(gm, 2), round(gf, 2)], mean_skin_difference_mm=round(float(norm(da-db)[i].mean()*1e3), 2), largest_skin_difference_mm=round(float(norm(da-db)[i].max()*1e3), 2), correlation=round(float(np.corrcoef(norm(da)[i], norm(db)[i])[0, 1]), 3), added_kg=[round(m.composition({}, a)['added_kg'], 2), round(m.composition({}, b)['added_kg'], 2)])
NUM['same_girth_pairs'] = pair; ok('same girth from muscle and from fat are different shapes', all(abs(p['girth_cm'][0]-p['girth_cm'][1]) < .02 and p['largest_skin_difference_mm'] > 3 and p['correlation'] < .8 for p in pair.values())); print(json.dumps(pair, indent=1))
# ---- 6 strict geometry
bad = []; n = 0
for b in B:
    for a in (-1., 1.):
        r = strict({}, {b: a}); n += 1; bad += [] if r['pass'] else [(b, a, r['failures'])]
for x in range(len(B)):
    for y in range(x):
        r = strict({}, {B[x]: 1., B[y]: 1.}); n += 1; bad += [] if r['pass'] else [(B[x], B[y], r['failures'])]
for t in ({b: 1. for b in MUS}, {b: 1. for b in FAT}, {b: 1. for b in B}, {b: -1. for b in B}, {**{b: .6 for b in MUS}, **{b: -.3 for b in FAT}}, {**{b: .3 for b in MUS}, **{b: 1. for b in FAT}}, {b+'_l': 1. for b in B}, {b+'_r': -1. for b in B}):
    r = strict({}, t); n += 1; bad += [] if r['pass'] else [(t, r['failures'])]
ok('strict check: singles, all pairs, full mixes', not bad, strict_states=n, strict_failures=len(bad)); print(bad[:4])
rng = np.random.default_rng(2026); ids = [k for k, p in m.params.items() if not p.get('parent')]; count = int(sys.argv[2]) if len(sys.argv) > 2 else 120; caused = pre = 0
for i in range(count):
    while True:
        s = {k: round(float(rng.uniform(-.85, .85)), 3) for k in rng.choice(ids, rng.integers(2, 12), replace=False)}
        try:
            m.sliders(s); break
        except ValueError:
            pass
    t = {k: round(float(rng.uniform(-1, 1)), 3) for k in B}; t = {k: float(np.sign(a)) for k, a in t.items()} if i % 3 == 0 else t; r = strict(s, t)
    if not r['pass']:
        c = bool(set(r['failures'])-set(strict(s, {})['failures'])); caused += c; pre += not c
ok('random tissue on random legal bodies causes no new fault', caused == 0, random_states=count, random_failures_from_tissue=caused, random_failures_already_there=pre)
# ---- 7 speed
full_on = {b: .5 for b in B}; body, _ = m.body.deform({}); T = []
for _ in range(40):
    s = time.perf_counter(); m.apply(body, full_on); T.append(time.perf_counter()-s)
s = time.perf_counter()
for _ in range(20):
    m.body.deform({'height': .3, 'overall_torso_width': .2} if 'overall_torso_width' in m.params else {'height': .3})
eng = (time.perf_counter()-s)/20; ok('all sliders together stay interactive', np.median(T) < .03, tissue_ms=round(float(np.median(T)*1e3), 2), engine_ms=round(eng*1e3, 2))
rep = dict(passed=sum(R.values()), total=len(R), seconds=round(time.time()-t0), note='Engineering checks only. Artistic approval is separate.', tests=R, numbers=NUM)
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(rep, indent=1)+'\n')
print(rep['passed'], 'of', rep['total'], 'in', rep['seconds'], 's', flush=True)
if not all(R.values()):
    import os; os._exit(1)
