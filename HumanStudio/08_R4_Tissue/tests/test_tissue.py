"""Automated engineering tests of the R4 tissue data, the static shapes and the definition map. Reads the project, writes only the report.
    python tests/test_tissue.py [report.json] [random_states]        needs NumPy, SciPy and Blender's mathutils (bpy wheel)
These are engineering checks. They say nothing about whether the shapes look right: that is the owner's decision."""
import hashlib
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
R, NUM = {}, {}; base = np.asarray(m.base, float); tri = np.asarray(m.tri); N = len(base); MUS = list(D.bases('muscle')); FAT = list(D.bases('fat')); B = MUS+FAT; NEW = [b for b in MUS if D.controls[b]['stage'] == 'R4.2']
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


D0 = lambda t: m.deform({}, {**t, 'plain': 1.})[0]-base                                      # the approved shapes themselves; section 10 tests how they act on each other
norm = lambda a: np.linalg.norm(a, axis=1)
# ---- 1 identity, reversibility, version safety
v0, _ = m.body.deform({}); v1, _ = m.deform({}, {}); ok('zero tissue is the approved body bit for bit', np.array_equal(v0, v1) and np.array_equal(v1, m.base))
some = {'height': .4, 'hip_width': .3} if 'hip_width' in m.params else {'height': .4}
ok('zero tissue on a changed body is the engine result bit for bit', np.array_equal(m.body.deform(some)[0], m.deform(some, {b: 0. for b in B})[0]))
a = m.deform({}, {'fat_abdomen': 1., 'muscle_deltoid': .5})[0].copy(); m.deform({}, {'fat_abdomen': -1.}); ok('the same input always gives the same result', np.array_equal(a, m.deform({}, {'fat_abdomen': 1., 'muscle_deltoid': .5})[0]) and np.array_equal(m.deform({}, {})[0], m.base))
flat = np.array(m.flat).copy(); flat[[0, 1]] = flat[[1, 0]]; ok('another vertex order or topology is refused', refused(lambda: TissueData(None, m.counts, flat, m.base))); moved = base.copy(); moved[5] += 1e-3; ok('another default body is refused', refused(lambda: TissueData(None, m.counts, m.flat, moved)))
tmp = Path(tempfile.mkdtemp())/'data'; shutil.copytree(D.root, tmp, ignore=shutil.ignore_patterns('edits')); p = tmp/'Tissue_Shapes_R4.npz'; z = bytearray(p.read_bytes()); z[len(z)//2] ^= 1; p.write_bytes(z); ok('a damaged file is refused', refused(lambda: TissueData(tmp))); shutil.rmtree(tmp.parent)
ok('values out of range, not finite or unknown are refused', all(refused(lambda t=t: m.deform({}, t)) for t in ({'definition': -.1}, {'repair_master': 1.}, {'fat_abdomen': 2.1}, {'muscle_biceps': 1.1}, {'fat_abdomen': float('nan')}, {'nope': .1}, {'muscle_biceps': .8, 'muscle_biceps_l': .5}, {'fat_thigh': 1.8, 'fat_thigh_l': .5})))
APPROVED = {'Tissue_Neck_R4.json': 'f7eda39b9b0e8deb5c779b8be862561923d481e051561349dc072a80324ab136', 'Tissue_Neck_R4.npz': '6f956cab2a9eaa38896460ea1847b6a0e755c1fca4f829f1a244c5fbea922a12', 'Tissue_Shapes_R4.npz': '4d7f7cd624807014bbe8bd4403da371739cc421750dd4ab3dce52b4d8c0aeccd', 'Tissue_Shapes_R4_2.npz': '7a0d5c7660a51c7885a39f09a7aa3ad0565c591fb9cf78cbcd616503476399b8', 'Tissue_Detail_R4_2.npz': '91604e2f6be6ed76547e71f3d90c09ce4d7a09fc2078c632df0028a4cfe533f7', 'Tissue_Correctives_R4_5.json': '4f078191f46610c7fc36a204bf48c09c3e37893084c60d531b7bd704747b1bf1', 'Tissue_Correctives_R4_5.npz': '8f32add45ff7ec923d75ded63e99f0cfa3922ddf7781dfae2a03045ef3c6c9ac', 'Tissue_Coupling_R4.json': 'c3cb9c92ce1d0e2d7276cb47a0a23de02f8dcbf0910a91d5c84d78faeec80f48', 'Tissue_Coupling_R4.npz': '03a769481d3a5db24e446aa948c2dbb75bce6c70bcc24da86be6eb2a1eef0b45', 'Tissue_Shapes_R4_3.npz': 'af8cd0791271da8e6ca08a2ec0f1179303c573e4582eb55732422f3d3461e21d', 'Tissue_Breast_R4.json': 'b44522f1fd6859b85a8a0a2338b344410502b746684f051d27675f393db1b357', 'Tissue_Breast_R4.npz': '4891dca895d4771cf682d997696aa0c1640aafbc560e9004d4bf5c1e45402882'}
names = [set(np.load(D.root/f).files) for f in spec['shape_files']]; ok('the approved files of R4.1 to R4.5b and of the neck are unchanged, byte for byte', all(hashlib.sha256((D.root/f).read_bytes()).hexdigest() == h for f, h in APPROVED.items()) and {a['file']: a['sha256'] for a in spec['approved']} == APPROVED and sum(map(len, names)) == len(set().union(*names)))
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
hand, foot, neck = np.abs(base[:, 0]) > .66, base[:, 2] < .085, base[:, 2] > 1.47; up = [b for b in B if b != 'muscle_trapezius']; still = max(float(norm(full[b][a][hand | foot | neck]).max()) for b in up for a in (-1., 1.)); rimd = cKDTree(base[m.body_rim]).query(base)[0]
q = max(float((norm(full['muscle_trapezius'][a])[neck]/np.maximum(rimd[neck], 1e-4)).max()) for a in (-1., 1.)); ok('hands, feet and the neck seam never move, neck muscles fade out before the seam', still < 1e-9 and q < .25 and all((full[b][a][m.body_rim] == 0).all() for b in B for a in (-1., 1.)) and all(norm(full['muscle_trapezius'][a][hand | foot]).max() < 1e-9 for a in (-1., 1.)), neck_move_per_mm_from_seam=round(q, 3))
arm, leg, trunk = np.abs(base[:, 0]) > .20, base[:, 2] < .72, (base[:, 2] > .98) & (base[:, 2] < 1.30) & (np.abs(base[:, 0]) < .16)
far = dict(muscle_deltoid=leg | trunk, muscle_biceps=leg | trunk, muscle_triceps=leg | trunk, fat_upper_arm=leg | trunk, muscle_quadriceps=arm | trunk & (base[:, 2] > 1.05), muscle_hamstrings=arm | trunk, muscle_adductors=arm | trunk, fat_thigh=arm | trunk & (base[:, 2] > 1.05), muscle_gluteal=arm | leg & (base[:, 2] < .66), fat_gluteal=arm | leg & (base[:, 2] < .66), muscle_abdominal=arm | leg, fat_abdomen=arm | leg, muscle_chest=arm | (base[:, 2] < 1.15), muscle_trapezius=arm | (base[:, 2] < 1.30), muscle_upper_back=arm | (base[:, 2] < 1.15),
           muscle_lats=arm | leg, muscle_lower_back=arm | leg, muscle_forearm=np.abs(base[:, 0]) < .35, muscle_calf=base[:, 2] > .60, muscle_shin=base[:, 2] > .60, fat_back=leg | (np.abs(base[:, 0]) > .25), fat_chest=leg | (np.abs(base[:, 0]) > .25) | (base[:, 2] < 1.02), fat_forearm=np.abs(base[:, 0]) < .30, fat_lower_leg=base[:, 2] > .66)
leak = max(float(norm(full[b][a][q]).max(initial=0)) for b, q in far.items() for a in (-1., 1.)); ok('unrelated body parts do not move', leak < 5e-5, largest_move_elsewhere_mm=round(leak*1e3, 4))
limb = [b for b in B if b not in ('muscle_abdominal', 'fat_abdomen', 'fat_back', 'fat_chest')]; ok('a one-sided limb control never moves the other side', all((D0({b+'_l': 1.})[base[:, 0] < 0] == 0).all() and (D0({b+'_r': 1.})[base[:, 0] > 0] == 0).all() for b in limb))
ok('left plus right equals the shared control', all(np.abs(D0({b+'_l': .7, b+'_r': .7})-D0({b: .7})).max() < 1e-12 for b in B))
asp = {}
for k in ('deltoid', 'biceps', 'triceps_lateral', 'rectus_femoris', 'vastus_lateralis', 'biceps_femoris', 'semitendinosus', 'gluteus_maximus'):
    w = F[f'muscle__{k}_L'].astype(float); i = w > .5; x = base[i]-base[i].mean(0); e = np.sqrt(np.sort(np.linalg.eigvalsh(np.cov(x.T, aweights=w[i])))[::-1]); fib = F['vector__fibre_direction'][i]; u = np.linalg.eigh(np.cov(x.T))[1][:, -1]; asp[k] = [round(float(e[0]/e[1]), 2), round(float(np.degrees(np.arccos(np.clip(np.abs(fib@u), 0, 1))).mean()), 1)]
NUM['muscle_length_to_width_and_fibre_angle'] = asp; ok('limb muscles are long forms along their fibres, not round spots', all(asp[k][0] > 1.8 and asp[k][1] < 25 for k in asp if k not in ('deltoid', 'gluteus_maximus')))
# ---- 4 measurements: bones stay, girths follow
q0 = m.measure({}, tissue={}); steps = lambda b: np.linspace(-1, D.controls[b]['hard'][1], 9 if b in MUS else 13); girth = dict(muscle_biceps='upper_arm_circ', muscle_triceps='upper_arm_circ', fat_upper_arm='upper_arm_circ', muscle_quadriceps='thigh_circ', muscle_hamstrings='thigh_circ', muscle_adductors='thigh_circ', fat_thigh='thigh_circ', muscle_gluteal='hip_circ', fat_gluteal='hip_circ', fat_abdomen='waist_circ', muscle_abdominal='waist_circ', muscle_chest='chest_circ', muscle_trapezius='neck_circ', muscle_upper_back='chest_circ', muscle_lats='underbust_circ', muscle_lower_back='waist_circ', muscle_forearm='forearm_circ', muscle_calf='calf_circ', muscle_shin='calf_circ', fat_back='underbust_circ', fat_chest='chest_circ', fat_forearm='forearm_circ', fat_lower_leg='calf_circ')
cur = {b: [m.measure({}, tissue={b: float(a)})[g]*100 for a in steps(b)] for b, g in girth.items()}; assert set(girth) == set(B)-{'muscle_deltoid'}; NUM['girth_cm_from_minus1_to_the_end'] = {b: [round(x, 2) for x in c] for b, c in cur.items()}; ok('girths grow steadily along every slider', all((np.diff(c) > 0).all() for c in cur.values()))
# rib_length is a tape over the skin, not a bone, so it is left out
length = [k for k in q0 if any(s in k for s in ('length', 'height', 'inseam')) and not any(s in k for s in ('circ', 'waist_height', 'hip_height', 'bust', 'rib_length', 'ratio'))]; allon = m.measure({}, tissue={b: 1. for b in B}); drift = {k: abs(allon[k]-q0[k])*1e3 for k in length}; k = max(drift, key=drift.get)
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
# ---- 7 the definition map: fine lines that move no vertex
from PIL import Image                                                                       # noqa: E402
ok('definition moves no vertex and is off by default', all(m.deform({}, {'definition': a})[0] is m.body.deform({})[0] or np.array_equal(m.deform({}, {'definition': a})[0], m.base) for a in (0., .5, 1.)) and D.detail_weight({}) is None and D.detail_weight({b: 1. for b in B}) is None)
wt = lambda **t: D.detail_weight({'definition': 1., **t}); w0, w1, w2, w3 = wt(), wt(**{b: 1. for b in MUS}), wt(**{b: 1. for b in MUS+FAT}), wt(**{b: -1. for b in MUS}); core_ = np.abs(base[:, 0]) < .05
ok('definition weight stays in 0..1, grows with muscle, fades under fat', all(w.min() >= 0 and w.max() <= 1+1e-9 for w in (w0, w1, w2, w3)) and (w1 >= w0-1e-9).all() and w1.max() > .99 and w2.max() < .05 and w3.max() < 1e-9 and abs(wt(definition=.5)-.5*w0).max() < 1e-12)
gone = wt(muscle_abdominal=1., fat_abdomen=1.); belly = (F['muscle__rectus_abdominis_L']+F['muscle__rectus_abdominis_R']) > .9; ok('belly fat alone hides the abdominal lines and leaves the calf lines', gone[belly].max() < .05 and np.allclose(gone[(base[:, 2] < .45)], (1-.8/len(FAT))**2*w0[base[:, 2] < .45]), abdomen_weight_under_fat=round(float(gone[belly].max()), 3))
g = np.abs(w1[E[:, 0]]-w1[E[:, 1]])/np.maximum(L*1e3, 10)*10; ok('definition weight has no jumps', g.max() < .75, steepest_weight_change_per_10mm=round(float(g.max()), 3))
S = spec['detail']; body_ob = None; img = {}
for f, h in spec['detail_files'].items():
    a = np.array(Image.open(D.root/f)); img[int(f.split('.')[-2])] = (a.astype(float)-S['zero'])/32767*S['range_mm']; assert a.dtype in (np.uint16, np.int32) and hashlib.sha256((D.root/f).read_bytes()).hexdigest() == h, f
with bpy.data.libraries.load(str(Path(__file__).resolve().parents[2]/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Female_Integrated_Master_V2.blend')) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith('Body Canonical')][:1]
me = dst.objects[0].data; uv = np.empty(len(me.loops)*2); me.uv_layers['Body_UV_v14'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); hv = np.zeros(len(uv)); T0 = np.floor(uv-1e-9*0).astype(int)
for t in np.unique(T0, axis=0):
    k = (T0 == t).all(1); a = img[1001+t[0]+10*t[1]]; H, W = a.shape; x = np.clip((uv[k, 0]-t[0])*W-.5, 0, W-1.001); y = np.clip((1-(uv[k, 1]-t[1]))*H-.5, 0, H-1.001); i, j = y.astype(int), x.astype(int); fy, fx = y-i, x-j
    hv[k] = (a[i, j]*(1-fx)+a[i, j+1]*fx)*(1-fy)+(a[i+1, j]*(1-fx)+a[i+1, j+1]*fx)*fy
hi, lo = np.full(N, -9.), np.full(N, 9.); np.maximum.at(hi, lv, hv); np.minimum.at(lo, lv, hv); gap = (hi-lo)[hi > -9]; ok('height map has no step across UV seams', gap.max() < .12, largest_seam_step_mm=round(float(gap.max()), 3), seam_step_p99_mm=round(float(np.quantile(gap[gap > 0], .99)), 4))
quiet = hand | foot | (base[:, 2] > 1.48); ok('height map is flat on hands, feet and neck and stays shallow', np.abs(np.r_[hi[quiet], lo[quiet]]).max() < 1e-3 and all(a.min() >= -1.6 and a.max() <= .6 for a in img.values()), deepest_line_mm=round(min(a.min() for a in img.values()), 2), highest_line_mm=round(max(a.max() for a in img.values()), 2))
# ---- 8 the default body without the chest spike (owner, 2026-12-25)
DOC = ROOT.parent/'docs/default_body_2026-12-25'; z = np.load(DOC/'points.npz'); z2 = np.load(ROOT.parent/'docs/default_body_2026-12-26/points.npz'); now_ = np.asarray(m.base, np.float32); core = now_.copy(); core[z2['vertex']] = z2['old']; before = core.copy(); before[z['vertex']] = z['old']; other = np.setdiff1d(np.arange(N), z['vertex'])
def facing(v):
    n = np.cross(v[tri[:, 1]]-v[tri[:, 0]], v[tri[:, 2]]-v[tri[:, 0]]); u = n/np.maximum(norm(n), 1e-14)[:, None]; s = np.zeros_like(base)
    for i in range(3):
        np.add.at(s, tri[:, i], n)
    for _ in range(12):
        s = adj@s; s /= np.maximum(norm(s), 1e-14)[:, None]
    q = s[tri].mean(1); return (u*q).sum(1)/np.maximum(norm(q), 1e-14)
sha_ = lambda v: hashlib.sha256(np.ascontiguousarray(v, '<f4').tobytes()).hexdigest(); f0, f1 = facing(before.astype(float)), facing(core.astype(float)); near = np.isin(tri, z['vertex']).any(1)
ok('the default body is the repaired one: eleven vertices differ, all others are the old body', len(z['vertex']) == 11 and np.array_equal(core[z['vertex']], z['new'].astype(np.float32)) and sha_(before).startswith('93b72862dc98') and sha_(core).startswith('7cbd2f0e0fe3'), default_body_largest_move_mm=round(float(norm((core-before)[z['vertex']]).max()*1e3), 2))
ok('the spike is gone and no other triangle turned', f0[near].min() < .45 and f1[near].min() > .85 and not set(np.flatnonzero(f1 < 0))-set(np.flatnonzero(f0 < 0)), sharpest_facing_at_the_spike_before_after=[round(float(f0[near].min()), 2), round(float(f1[near].min()), 2)])
ok('since 2026-12-26 the dents in the neck are gone too: 443 points moved by less than a millimetre, the rim did not', len(z2['vertex']) == 443 and np.array_equal(now_[z2['vertex']], z2['new']) and sha_(now_).startswith('2d6a06160228') and spec['body']['points_sha256'] == sha_(now_) and norm(z2['new'].astype(float)-z2['old']).max() < .001 and not np.isin(z2['vertex'], np.asarray(m.body_rim)).any())
# ---- 9 the heavier figure: fat from 1 to 2
heavy = lambda f, a=0.: {**{b: f for b in FAT}, **({b: a for b in MUS} if a else {})}; edge = lambda r: r['edge_length_ratio_P01_P50_P95_P99']
# legs and belly: the guard at the middle answers in between, so those are not exactly linear
ok('the step from 1 to the heavier figure has no jump', max(float(norm(D0({b: 1.+1e-6})-D0({b: 1.})).max()) for b in FAT) < 1e-6 and all(np.abs(D0({b: 1.4})-D0({b: 1.})-.4*(D0({b: 2.})-D0({b: 1.}))).max() < (1e-9 if b.endswith(('arm', 'back', 'chest')) else 2.5e-3) for b in FAT))
grow = {b: float(norm(D0({b: 2.})-D0({b: 1.})).max()*1e3) for b in FAT}; ok('every fat control goes on growing outward above 1', all(g > 4 for g in grow.values()) and all((np.sign((d := D0({b: 2.})-D0({b: 1.}))[(n := norm(d)) > .15*n.max()]*nrm[n > .15*n.max()]).sum(1) > 0).mean() > .9 for b in FAT), growth_1_to_2_mm={b: round(g, 1) for b, g in grow.items()})
side = np.abs(base[:, 0]) > .03; allf = D0(heavy(2.))+base; crossed = max(float((-allf[(base[:, 0] > .004) & (base[:, 2] < .80), 0]).max()), float(allf[(base[:, 0] < -.004) & (base[:, 2] < .80), 0].max())); ok('the thighs never cross the middle, also at 2', crossed <= 0, closest_to_the_middle_mm=round(-crossed*1e3, 2))
hard, worst2, hs = [], 0., 0; LIMIT = 2.00                                                     # own limit for the heavy half: skin that grows this much is stretched, so the project's 1.35 cannot hold
for t in [{b: a} for b in FAT for a in (1.5, 2.)]+[heavy(a) for a in (1.25, 1.5, 1.75, 2.)]+[heavy(a, c) for a in (1.5, 2.) for c in (-1., .6, 1.)]+[{FAT[x]: 2., FAT[y]: 2.} for x in range(len(FAT)) for y in range(x)]+[{FAT[x]: 2., FAT[y]: -1.} for x in range(len(FAT)) for y in range(len(FAT)) if x != y]+[{b: 1., b+'_l': 1.} for b in FAT]+[{b: 1., b+'_r': 1.} for b in FAT]:
    r = strict({}, t); hs += 1; worst2 = max(worst2, edge(r)[-1]); f = [x for x in r['failures'] if not x.startswith('edge_strain')]; hard += [(t, f, edge(r)[-1])] if f or edge(r)[-1] > LIMIT else []
ok('heavier figures: no reversed triangle, no new contact, stretch inside its own limit', not hard, heavy_states=hs, heavy_failures=len(hard), heavy_edge_stretch_p99=round(worst2, 2), heavy_edge_stretch_limit=LIMIT); print(hard[:4])
rng = np.random.default_rng(43); hc = hp = 0; hn = max(20, count//3); hst = 0.
for i in range(hn):
    while True:
        s = {k: round(float(rng.uniform(-.85, .85)), 3) for k in rng.choice(ids, rng.integers(2, 10), replace=False)}
        try:
            m.sliders(s); break
        except ValueError:
            pass
    t = {**{k: round(float(rng.uniform(-1, 1)), 3) for k in MUS}, **{k: round(float(rng.uniform(-.5, 2)), 3) for k in FAT}}; r = strict(s, t); f = {x for x in r['failures'] if not x.startswith('edge_strain')}; hst = max(hst, edge(r)[-1])
    if f:
        c = bool(f-set(strict(s, {})['failures'])); hc += c; hp += not c
        if c:
            print('heavy random', i, f)
ok('heavier figures on random legal bodies cause no new fault', hc == 0, heavy_random_states=hn, heavy_random_failures=hc, heavy_random_failures_already_there=hp, heavy_random_stretch_p99=round(hst, 2))
# ---- 10 areas, muscle, fat and proportions act on each other
G = json.loads((Path(__file__).parent/'golden_r43.json').read_text()); ok('the switch plain gives the approved R4.3 result bit for bit', all(hashlib.sha256(np.ascontiguousarray(m.deform(q['sliders'], {**q['tissue'], 'plain': 1.})[0], '<f8').tobytes()).hexdigest() == q['sha256'] for q in G['states']), golden_states=len(G['states']))
DC = lambda t, s=None: m.deform(s or {}, {'edges': -1., 'breast_fixed': 1., **t})[0]-m.body.deform(s or {})[0]; C = D.coupling; kg = lambda t, k='fat_kg': m.composition({}, t)[k]
ok('on the default body even states are the approved shapes, with or without coupling', all(np.array_equal(DC(t), D0(t)) for t in ({b: 1. for b in B}, {b: 1.6 for b in FAT}, {b: -1. for b in FAT}, {b: .7 for b in MUS})))
d = {b: norm(DC({b: 1.})-D0({b: 1.})) for b in B}; ok('single sliders up to 1 keep their approved shape, except for the soft transition at the hip', max(float(e.max()) for e in d.values()) < .0045 and all(not e.any() or (k in ('fat_abdomen', 'fat_gluteal', 'fat_thigh') and not e[(base[:, 2] < .86) | (base[:, 2] > 1.07)].any()) for k, e in d.items()), softer_hip_line_largest_change_mm=round(max(float(e.max()) for e in d.values())*1e3, 2))
ok('a main slider equals all its single sliders', all(np.abs(DC({f'body_{k}': a})-DC({b: a for b in D.bases(k)})).max() < 1e-12 for k, v in (('fat', (-1., .4, 1., 1.7)), ('muscle', (-1., .5, 1.))) for a in v))
even = {(k, a): kg({f'body_{k}': a}, k+'_kg') for k, v in (('fat', (.5, .8, 1.2)), ('muscle', (.3, .6))) for a in v}; shift = {f'{k} {a:g} {p:+.1f}': kg({f'body_{k}': a, f'body_{k}_place': p}, k+'_kg')/e-1 for (k, a), e in even.items() for p in (-1., -.5, .5, 1.)}
ok('moving tissue around keeps its mass', max(map(abs, shift.values())) < .06, largest_mass_change_percent=round(max(map(abs, shift.values()))*100, 1))
res = lambda t: {k: D.resolve(t).get((k, 'l'), 0.) for k in FAT}; a, b_ = res(dict(fat_abdomen=2., fat_back=-1.)), res(dict(fat_abdomen=1., fat_back=0.)); ok('a full area lifts its lean neighbour, small differences stay as set', -1 < a['fat_back'] < 0 and 1.6 < a['fat_abdomen'] < 2 and b_['fat_back'] == 0 and b_['fat_abdomen'] == 1 and a['fat_forearm'] == 0, lean_back_next_to_full_belly=round(a['fat_back'], 2))
ok('coupling never carries a one-sided setting to the other side', all((DC({b+'_l': 1., b: 1.})[base[:, 0] < -.046] == DC({b: 1.})[base[:, 0] < -.046]).all() for b in ('fat_thigh', 'fat_lower_leg', 'fat_upper_arm', 'fat_forearm')) and (DC({'fat_thigh': 1., 'fat_thigh_l': 1., 'fat_abdomen': -1.})[(base[:, 0] < 0) & (base[:, 2] < .84)] == DC({'fat_thigh': 1., 'fat_abdomen': -1.})[(base[:, 0] < 0) & (base[:, 2] < .84)]).all())
big = {k: x for k, x in dict(body_width=.7, body_depth=.6, rib_width=.6, shoulder_width=.7, pelvis_width=.5, waist=.6, thigh_circ=.6, calf_circ=.6).items()}; small = {k: -x for k, x in big.items()}; fr = {n: D.frame(np.asarray(m.body.deform(s)[0], float)) for n, s in (('default', {}), ('large', big), ('small', small), ('tall', {'height': .8}))}
ok('thickness follows the size of the frame, not the height', all(abs(x-1) < 1e-9 for x in fr['default'].values()) and all(fr['small'][k] < 1 < fr['large'][k] for k in ('ribs', 'waist', 'pelvis', 'thigh_l', 'calf_r')) and max(abs(x-1) for x in fr['tall'].values()) < .02, frame_small={k: round(x, 2) for k, x in fr['small'].items() if not k.endswith('_r')}, frame_large={k: round(x, 2) for k, x in fr['large'].items() if not k.endswith('_r')})
def outline(v, zs):                                                    # half width of the trunk at each height, mm
    e = E; out = []
    for z in zs:
        a, b = v[e[:, 0]], v[e[:, 1]]; k = (a[:, 2]-z)*(b[:, 2]-z) < 0; a, b = a[k], b[k]; w = ((z-a[:, 2])/(b[:, 2]-a[:, 2]))[:, None]; p = a+w*(b-a); out.append(p[np.abs(p[:, 0]) < .27, 0].max()*1e3)
    return np.array(out)
bend = lambda s, t, lo, hi: float(np.abs(np.diff(outline(m.deform(s, t)[0], np.arange(lo, hi, .012)), 2)).max()); f16 = {b: 1.6 for b in FAT}; edge_ = {n: [round(bend(s, {**f16, 'plain': p}, 1.0, 1.21), 2) for p in (1., 0.)] for n, s in (('small frame', small), ('large frame', big), ('waist -0.85', {'waist': -.85}), ('ribs -0.8', {'rib_width': -.8}), ('waist +0.8', {'waist': .8}))}
ok('fat covers the edges of the body sliders at the waist', all(b < .72*a for a, b in edge_.values()), sharpest_bend_at_the_waist_before_after=edge_)
pear = {n: [round(bend({}, {**t, 'plain': p}, .88, 1.03), 2) for p in (1., 0.)] for n, t in (('hips and legs 1.2', dict(body_fat=1.2, body_fat_place=-1.)), ('hips and legs 1.8', dict(body_fat=1.8, body_fat_place=-1.)), ('belly 1.2', dict(body_fat=1.2, body_fat_place=1.)))}
ok('no ledge between full hips and a lean belly, or the other way round', all(b < .85*a for a, b in pear.values()), sharpest_bend_at_the_hip_before_after=pear)
way = []
for path in (lambda x: dict(body_fat=-1+3*x, body_fat_place=-.8), lambda x: dict(body_fat=1.3, body_fat_place=-1+2*x), lambda x: dict(body_muscle=-1+2*x, body_muscle_place=.8, body_fat=.5), lambda x: dict(body_muscle=.5, body_muscle_place=-1+2*x), lambda x: dict(fat_abdomen=2., fat_back=-1+3*x), lambda x: dict(body_fat=1.2, plain=x)):
    big_ = []
    for steps_ in (60, 120):
        q = [DC(path(float(x)), {'waist': -.5, 'rib_width': .4}) for x in np.linspace(0, 1, steps_+1)]; big_.append(max(float(norm(b-a).max()) for a, b in zip(q, q[1:])))
    way.append(big_)
ok('main sliders move the skin without jumps: half the step, half the move', all(b < .52*a for a, b in way), largest_move_per_60th_of_the_way_mm=round(max(a for a, _ in way)*1e3, 2))
curve = {(g, p): [m.measure({}, tissue={'body_fat': float(a), 'body_fat_place': p})[g]*100 for a in np.linspace(-1, 2, 9)] for g in ('waist_circ', 'hip_circ', 'thigh_circ', 'upper_arm_circ') for p in (-1., 0., 1.)}; ok('girths grow steadily with body fat, wherever it sits, until an area is full', all((np.diff(c)[:6] > .1).all() and (np.diff(c) > -1e-9).all() for c in curve.values()))
wt = []
for a in (-.6, .2, .9):
    for p in (-1., .6):
        t = dict(body_fat=.9, body_muscle=0.); goal = m.composition(big, t)['weight_kg']; x, w = m.keep_weight(goal, big, dict(body_muscle=a, body_fat_place=p, body_fat=.9)); wt.append(abs(m.composition(big, dict(body_muscle=a, body_fat_place=p, body_fat=x))['weight_kg']-goal)+abs(w-goal))
x, w = m.keep_weight(500., {}, {}); ok('the kept weight is met, and the end of the range is reported', max(wt) < .012 and x == 2. and w < 80, largest_weight_error_kg=round(max(wt), 4), weight_estimate_default_kg=round(m.composition()['weight_kg'], 1))
rest_ = (np.abs(base[:, 0]) > .66) | (base[:, 2] < .085); ok('hands, feet and neck seam stay still with coupling too', all((DC(t, s)[rest_] == 0).all() and (DC(t, s)[m.body_rim] == 0).all() for s in ({}, big, small) for t in (dict(body_fat=2., body_fat_place=-1.), dict(body_fat=1.5, body_fat_place=1., body_muscle=1.))))
bad, cs, cw = [], 0, 0.
for n, s in (('default', {}), ('large', big), ('small', small)):
    have = set(strict(s, {})['failures'])
    for f in (-1., 1., 1.6, 2.):
        for p in (-1., 0., 1.):
            for mu, mp in ((0., 0.), (1., -1.), (1., 1.), (-1., 0.)):
                r = strict(s, dict(body_fat=f, body_fat_place=p, body_muscle=mu, body_muscle_place=mp)); cs += 1; cw = max(cw, edge(r)[-1]); x = {q for q in r['failures'] if not q.startswith('edge_strain')}-have; bad += [(n, f, p, mu, mp, x, edge(r)[-1])] if x or edge(r)[-1] > LIMIT else []
ok('body types on small, default and large frames: no reversed triangle, no new contact', not bad, body_type_states=cs, body_type_failures=len(bad), body_type_stretch_p99=round(cw, 2)); print(bad[:4])
rng = np.random.default_rng(44); cc = cp = 0; cn = max(20, count//2)
for i in range(cn):
    while True:
        s = {k: round(float(rng.uniform(-.85, .85)), 3) for k in rng.choice(ids, rng.integers(2, 10), replace=False)}
        try:
            m.sliders(s); break
        except ValueError:
            pass
    t = dict(body_fat=round(float(rng.uniform(-1, 2)), 3), body_fat_place=round(float(rng.uniform(-1, 1)), 3), body_muscle=round(float(rng.uniform(-1, 1)), 3), body_muscle_place=round(float(rng.uniform(-1, 1)), 3)); t |= {k: round(float(rng.uniform(-.5, .5)), 3) for k in rng.choice(B, 6, replace=False)} if i % 2 else {}
    r = strict(s, t); f = {x for x in r['failures'] if not x.startswith('edge_strain')}
    if f:
        c = bool(f-set(strict(s, {})['failures'])); cc += c; cp += not c
ok('random body types on random legal bodies cause no new fault', cc == 0, body_type_random_states=cn, body_type_random_failures=cc, body_type_random_failures_already_there=cp)
# ---- 11 correctives for combinations (R4.5)
G = json.loads((Path(__file__).parent/'golden_r44.json').read_text()); ok('Smooth switched off gives the approved R4.4 result bit for bit', all(hashlib.sha256(np.ascontiguousarray(m.deform(q['sliders'], {**q['tissue'], 'edges': -1., 'breast_fixed': 1.})[0], '<f8').tobytes()).hexdigest() == q['sha256'] for q in G['states']), golden_states_r44=len(G['states']))
some = dict(rib_depth=.8, thigh_circ=.6, waist=-.5); ok('the default body and the bare body library stay exact', np.array_equal(m.deform({}, {'edges': 1.})[0], m.base) and np.array_equal(m.deform(some, {})[0], m.body.deform(some)[0]) and np.array_equal(m.deform(some, {'edges': -1.})[0], m.body.deform(some)[0]))
deg = np.asarray(adj.sum(1)).ravel(); mean = lambda d: (adj@d)/deg[:, None]
def sharp(s, t, zone):                                                 # sharpest bend the body sliders add to the figure with this tissue, mm per edge ring
    d = m.deform(s, t)[0]-m.deform({}, t)[0]; d = mean(d); q = norm(d-mean(d)); q = mean(q[:, None])[:, 0]*1e3; return float(q[zone].max())
back, x_, y_, z_ = base[:, 1] > .02, np.abs(base[:, 0]), base[:, 1], base[:, 2]; full_ = {'body_fat': 1.}
ZONE = dict(ribs=(z_ > 1.24) & (z_ < 1.42) & back & (x_ > .03) & (x_ < .17), waist=(z_ > 1.03) & (z_ < 1.15) & (x_ > .03) & (x_ < .2), seat=(z_ > .90) & (z_ < 1.02) & (x_ > .06) & (x_ < .2) & (y_ > -.02), thigh=(z_ > .70) & (z_ < .84) & (x_ > .11))
CASE = {'rib depth +0.8, fat': (dict(rib_depth=.8), full_, 'ribs'), 'rib depth -0.8, muscle': (dict(rib_depth=-.8), {'body_muscle': .8}, 'ribs'), 'rib length +0.8, fat': (dict(rib_length=.8), full_, 'waist'), 'buttocks -0.8, fat': (dict(glute_volume=-.8), full_, 'seat'), 'thigh +0.8, fat': (dict(thigh_circ=.8), full_, 'thigh'), 'thigh +0.8, muscle': (dict(thigh_circ=.8), {'body_muscle': .8}, 'thigh')}
sb = {n: [round(sharp(s, {**t, 'edges': e}, ZONE[z]), 2) for e in (-1., 0.)] for n, (s, t, z) in CASE.items()}
ok('the edges of the body sliders disappear under muscle and fat', all(b < .66*a for a, b in sb.values()), sharpest_bend_of_the_slider_before_after=sb)
hb = {n: [round(bend({}, {**t, 'edges': e}, .88, 1.05), 2) for e in (-1., 0.)] for n, t in (('hips and legs 1.5', dict(body_fat=1.5, body_fat_place=-1.)), ('hips and legs 1.8', dict(body_fat=1.8, body_fat_place=-1.)), ('hips and legs 2', dict(body_fat=2., body_fat_place=-1.)), ('even 2', dict(body_fat=2.)), ('belly 2', dict(body_fat=2., body_fat_place=1.)))}
ok('the corner above very full hips is gone', all(b < 2.2 and b < .7*a for a, b in hb.values()), sharpest_bend_at_full_hips_before_after=hb)
gk = ('chest_circ', 'waist_circ', 'hip_circ', 'thigh_circ', 'calf_circ'); shift = {}
for k in sorted({q[1] for q in D._edges}):
    for a in (-.8, .8):
        try:
            e = [m.measure({k: a}, tissue={**full_, 'edges': x}) for x in (-1., 0.)]
        except ValueError:
            continue
        shift[f'{k} {a:+}'] = max(abs(e[1][g]-e[0][g])*100 for g in gk)
ok('smoothing hardly changes the measured girths', max(shift.values()) < 1.6, largest_girth_change_by_smoothing_cm=round(max(shift.values()), 2), largest_girth_change_at=max(shift, key=shift.get))
S1 = dict(thigh_circ=.8, calf_circ=.7, glute_volume=-.6); one = m.deform(S1, {'fat_thigh': .5, 'fat_thigh_l': .5, 'fat_lower_leg': .4, 'fat_lower_leg_l': .6})[0]; two = m.deform(S1, {'fat_thigh': .5, 'fat_lower_leg': .4})[0]; k = (base[:, 0] < -.01) & (base[:, 2] < .80); ok('smoothing on one leg follows that leg alone', np.array_equal(one[k], two[k]) and np.abs(one-two).max() > .003)
way = []
for path in (lambda x: dict(body_fat=x), lambda x: dict(body_muscle=-1+2*x), lambda x: dict(body_fat=2*x, body_fat_place=-1.), lambda x: dict(body_fat=1., edges=-1+2*x)):
    big_ = []
    for steps_ in (60, 120):
        q = [m.deform(dict(rib_depth=.8, thigh_circ=.7), path(float(x)))[0] for x in np.linspace(0, 1, steps_+1)]; big_.append(max(float(norm(b-a).max()) for a, b in zip(q, q[1:])))
    way.append(big_)
ok('smoothing comes in without a jump', all(b < .56*a for a, b in way), largest_move_with_smoothing_mm=round(max(a for a, _ in way)*1e3, 2))
a, b_ = (m.composition(some, {**full_, 'body_muscle': .4, 'edges': e}) for e in (0., 1.)); ok('smoothing the body does not count as muscle or fat', all(abs(a[q]-b_[q]) < 1e-9 for q in a) and m.composition(some, {'edges': 1.})['added_kg'] == 0)
# ---- 12 breasts
G = json.loads((Path(__file__).parent/'golden_r45.json').read_text()); ok('with fixed breasts the result is the approved R4.5 bit for bit', all(hashlib.sha256(np.ascontiguousarray(m.deform(q['sliders'], {**q['tissue'], 'breast_fixed': 1.})[0], '<f8').tobytes()).hexdigest() == q['sha256'] for q in G['states']), golden_states_r45=len(G['states']))
def bust(t, s=None):
    q = m.measure(s or {}, tissue=t); v = m.deform(s or {}, t)[0]; f = (base[:, 1] < -.02) & (z_ > 1.19) & (z_ < 1.37) & (x_ > .02) & (x_ < .155); mid = (x_ < .01) & (np.abs(z_-1.27) < .02) & (base[:, 1] < 0)
    return round(q['chest_circ']*100, 1), round(q['underbust_circ']*100, 1), round((q['chest_circ']-q['underbust_circ'])*100, 1), round(float(v[mid, 1].mean()-v[f, 1].min())*1e3, 1)
bf = {str(f): dict(before=bust({'body_fat': f, 'breast_fixed': 1.}), now=bust({'body_fat': f})) for f in (-1., 0., 1., 2.)}; bs = {f'{f:g}, size {e:+g}': bust({k: a for k, a in (('body_fat', f), ('breast_size', e)) if a}) for f in (0., 1., 2.) for e in (-1., 1.)}
ok('breasts grow with body fat, also compared with the ribs', all(bf[a]['now'][2] < bf[b]['now'][2]-.8 and bf[a]['now'][3] < bf[b]['now'][3]-2 for a, b in (('-1.0', '0.0'), ('0.0', '1.0'), ('1.0', '2.0'))) and bf['0.0']['now'] == bf['0.0']['before'], breasts_by_fat_chest_under_difference_projection=bf)
ok('breast size works on every body', all(bs[f'{f}, size -1'][2]+8 < bs[f'{f}, size +1'][2] for f in '012') and all(abs(bust({'body_fat': 1., 'breast_size': e})[1]-bf['1.0']['now'][1]) < .3 for e in (-1., 1.)), breasts_by_size_chest_under_difference_projection=bs)
d = m.deform({}, {'breast_size': 1.})[0]-base; k = norm(d) > 1e-6; ok('only the front of the chest moves', base[k, 1].max() < .035 and z_[k].min() > 1.20 and z_[k].max() < 1.45 and x_[k].max() < .19, breast_vertices=int(k.sum()))
one = m.deform({}, {'breast_size': .4, 'breast_size_l': .5})[0]; two = m.deform({}, {'breast_size': .4})[0]; ok('each breast has its own size', np.array_equal(one[base[:, 0] < 0], two[base[:, 0] < 0]) and norm(one-two).max() > .008)
q_ = [m.composition({}, {'body_fat': 1., 'breast_size': e}) for e in (-1., 0., 1.)]; ok('breast tissue counts as fat and never as muscle', q_[0]['fat_kg'] < q_[1]['fat_kg'] < q_[2]['fat_kg'] and all(q['muscle_kg'] == 0 for q in q_), breast_mass_smallest_to_largest_kg=round(q_[2]['fat_kg']-q_[0]['fat_kg'], 2))
f_, n_, w_ = [], 0, 0.
for s in ({}, dict(bust_volume=1.), dict(bust_volume=-1.), dict(rib_width=-1.), dict(rib_width=1., rib_depth=.8), dict(shoulder_width=-1.), dict(rib_length=-1.), dict(torso_length=1.), dict(body_width=-1.), dict(bust_lower_fill=-1.), dict(bust_upper_fill=1.)):
    own = strict(s, {}); own = {x for x in own['failures'] if not x.startswith('edge_strain')}
    for f in (-1., 0., 1., 2.):
        for e in (-1., 0., .5, 1.):
            for a in (0., 1.):
                r = strict(s, {k: x for k, x in dict(body_fat=f, breast_size=e, body_muscle=a).items() if x}); n_ += 1; w_ = max(w_, r['edge_length_ratio_P01_P50_P95_P99'][-1]); g_ = {x for x in r['failures'] if not x.startswith('edge_strain')}-own
                if g_ or r['edge_length_ratio_P01_P50_P95_P99'][-1] > 2.:
                    f_.append((s, f, e, a, sorted(g_)))
print(f_[:4]) if f_ else None; ok('no fault from the smallest to the largest breast', not f_, breast_states=n_, breast_failures=len(f_), breast_stretch_p99=round(w_, 2))
# ---- 12b neck and face with body fat (H2)
G = json.loads((Path(__file__).parent/'golden_r45b.json').read_text()); ok('without the neck switches the result is the approved R4.5b bit for bit', all(hashlib.sha256(np.ascontiguousarray(m.deform(q['sliders'], q['tissue'])[0], '<f8').tobytes()).hexdigest() == q['sha256'] for q in G['states']), golden_states_r45b=len(G['states']))
rim_ = np.asarray(m.body_rim); nk = lambda t, s=None: m.deform(s or {}, {**t, 'head_follow': 1.})[0]; low = base[:, 2] < 1.38
ok('the neck switch alone changes nothing', np.array_equal(m.deform({}, {'head_follow': 1.})[0], base) and m.data.neck_weights({'head_follow': 1.}) == (0., 0.) and m.data.neck_weights({'body_fat': 2.}) == (0., 0.))
wide = lambda v: float(np.ptp(v[rim_][:, 0]))*1e3; ws = {str(f): round(wide(nk({'body_fat': f}) if f else base), 1) for f in (-1., -.5, 0., .5, 1., 1.5, 2.)}; x_w = list(ws.values()); ok('the neck gets fuller step by step with body fat', all(b > a+.5 for a, b in zip(x_w, x_w[1:])), neck_width_at_rim_mm_by_body_fat=ws)
a, b_ = nk({'body_fat': 2.}), m.deform({}, {'body_fat': 2.})[0]; ok('only the neck moves', np.array_equal(a[low], b_[low]) and np.abs(a-b_)[base[:, 2] > 1.48].max() > .008)
for f, t in (('soft', {'body_fat': 1.}), ('heavy', {'body_fat': 2.})):
    i, d_ = m.data.cover['neck_soft']; j, e_ = m.data.cover['neck_heavy']; want = np.zeros_like(base); want[i] += m.data.neck_weights({**t, 'head_follow': 1.})[0]*d_; want[j] += m.data.neck_weights({**t, 'head_follow': 1.})[1]*e_
    ok(f'the rim moves exactly by the stored shape, {f}', np.abs(nk(t)[rim_]-base[rim_]-want[rim_]).max() < 1e-12)
ok('a bottom-heavy figure keeps the slimmer face', m.data.neck_weights(dict(body_fat=1.1, body_fat_place=-.9, head_follow=1.))[0] < .8*m.data.neck_weights(dict(body_fat=1.1, body_fat_place=.9, head_follow=1.))[0])
f_, n_ = [], 0
for s in ({}, dict(neck_length=1.), dict(neck_length=-1.), dict(shoulder_width=1.), dict(shoulder_width=-1.), dict(height=1.), dict(height=-1.), dict(torso_length=-1.), dict(body_width=1.), dict(body_width=-1.)):
    own = {x for x in strict(s, {})['failures'] if not x.startswith('edge_strain')}
    for t in (dict(body_fat=-1.), dict(body_fat=1.), dict(body_fat=2.), dict(body_fat=2., body_muscle=1.), dict(body_fat=1.5, body_fat_place=1.)):
        for r_ in (0.,):
            r = strict(s, {**t, 'head_follow': 1.}); n_ += 1; g_ = {x for x in r['failures'] if not x.startswith(('edge_strain', 'neck_seam'))}-own               # the seam moves on purpose, the joined head goes along
            if g_:
                f_.append((s, t, r_, sorted(g_)))
print(f_[:4]) if f_ else None; ok('no fault with a fuller neck', not f_, neck_states=n_, neck_failures=len(f_))
# ---- 12c the model figure (M1)
MF = {'model_figure': 1.}; v1 = m.deform({}, MF)[0]; half = m.deform({}, {'model_figure': .5})[0]; ok('the model figure is one plain shape: half the slider gives half the way, the rim stays', np.abs(half-(base+v1)/2).max() < 1e-12 and np.array_equal(v1[rim_], base[rim_]))
ok('other sliders work on top of it unchanged', all(np.abs((m.deform(s_, {**t_, **MF})[0]-m.deform(s_, t_)[0])-(v1-base)).max() < 1e-12 for s_, t_ in (({}, {'body_fat': .4}), ({'height': .7}, {'body_muscle': .3, 'breast_size': .5}), ({'waist': -.4}, {}))))
def girth(v, z, half_width):
    a = v[tri]; s_ = a[:, :, 2] > z; a = a[s_.any(1) & ~s_.all(1)]; d = a[:, :, 2]-z; P = []
    for x, y in ((0, 1), (1, 2), (2, 0)):
        k_ = (d[:, x] > 0) != (d[:, y] > 0); f_ = (d[k_, x]/(d[k_, x]-d[k_, y]))[:, None]; P.append(a[k_, x]*(1-f_)+a[k_, y]*f_)
    P = np.concatenate(P)[:, :2]; P = P[np.abs(P[:, 0]) < half_width]; P = P[np.lexsort(P.T[::-1])].tolist()
    def hull(p):
        o = []
        for q_ in p:
            while len(o) > 1 and (o[-1][0]-o[-2][0])*(q_[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(q_[0]-o[-2][0]) <= 0:
                o.pop()
            o.append(q_)
        return o[:-1]
    h_ = np.array(hull(P)+hull(P[::-1])); return float(norm(h_-np.roll(h_, 1, 0)).sum()*100)
def tape(v):
    zs = lambda lo, hi: np.arange(lo, hi, .005); r_ = {'waist': min(girth(v, z, .3) for z in zs(1.05, 1.20)), 'hips': max(girth(v, z, .3) for z in zs(.88, 1.05)), 'bust': max(girth(v, z, .155) for z in zs(1.25, 1.32))}; return {k_: round(a_*177/171.5, 1) for k_, a_ in r_.items()}
tp = [tape(base), tape(v1)]; ok('its measures at 177 cm are those of a fashion model', 80 <= tp[1]['bust'] <= 94 and 55 <= tp[1]['waist'] <= 65 and 85 <= tp[1]['hips'] <= 93, default_body_cm_at_177=tp[0], model_figure_cm_at_177=tp[1])
import importlib.util as iu; sp_ = iu.spec_from_file_location('mf', ROOT/'build/model_figure.py'); mf = iu.module_from_spec(sp_); sp_.loader.exec_module(mf); pe = mf.edges(tri); in_ = (mf.fixed(base)[pe[0]] < .5).all(1); fo = [int((mf.fold(v, tri, pe[2])[in_] > 25).sum()) for v in (base, v1)]; ok('its skin is clean', fo[1] < 25 < fo[0], sharp_folds_default_and_model=fo)
f_, n_ = [], 0
turned_ = np.flatnonzero((np.cross(base[tri[:, 1]]-base[tri[:, 0]], base[tri[:, 2]]-base[tri[:, 0]])*np.cross(v1[tri[:, 1]]-v1[tri[:, 0]], v1[tri[:, 2]]-v1[tri[:, 0]])).sum(1) < 0); at_ = base[tri[turned_]].mean(1)
ok('the only triangles that turn are the folded ones at the right ankle of the default body, they lie flat now', len(turned_) < 10 and (norm(at_-(-.142, .03, .12)) < .045).all(), unfolded_triangles=len(turned_))
for s in ({}, dict(height=.7), dict(waist=-.6), dict(pelvis_width=.6), dict(shoulder_width=.7, leg_length=.7), dict(thigh_circ=-.7, rib_width=-.6)):
    own = {x for x in strict(s, {})['failures']}
    for t in ({}, dict(body_fat=-.6), dict(body_fat=.6), dict(body_muscle=.7, definition=.4), dict(breast_size=.8)):
        r = strict(s, {**t, **MF}); n_ += 1; j_ = np.array(r['possible_reversed_triangle_indices'], int); w_ = m.deform(s, {**t, **MF})[0]; e_ = mf.fold(w_, tri, pe[2][np.isin(pe[2], j_).any(1)]); c_ = base[tri[j_]].mean(1); known = (norm(c_-(-.142, .03, .12)) < .045) | (norm(c_-(-.026, .068, 1.277)) < .012)
        flat = r['possible_reversed_triangles'] == len(j_) and known.all() and (not len(e_) or e_.max() < 35); g_ = {x for x in r['failures'] if not x.startswith(('edge_strain', 'possible_reversed' if flat else '-'))}-own               # turned against the default body only where that is folded itself, and flat between their neighbours now
        if g_:
            f_.append((s, t, sorted(g_)))
print('model faults', f_[:6]) if f_ else None; ok('no fault with other sliders on the model figure', not f_, model_states=n_, model_failures=len(f_))
# ---- 13 speed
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
