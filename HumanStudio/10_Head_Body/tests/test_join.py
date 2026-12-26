"""Tests of the joined file HS_Figure.blend against the R9 face file and the R4.5 body file.
    python tests/test_join.py [FIGURE.blend]        writes reports/join_tests_<Blender version>.json, exit code 1 if anything fails"""
import hashlib
import importlib.util
import json
import random
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True
FACE, LAB = HERE.parent/'01_Face_R9/HS_Face_Customizer_R9.blend', HERE.parent/'08_R4_Tissue/HS_Tissue_Lab_R4_5b.blend'
FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE/'HS_Figure.blend'
FOLLOW = ['HS_Brows_Face1', 'HS_Lashes_Face1', 'HS_EyeMakeup_Face1', 'HS_Hair_Face1']
sys.path[:0] = [str(HERE), str(HERE.parent/'08_R4_Tissue/blender')]
q = importlib.util.spec_from_file_location('hs_face_lab', HERE.parent/'01_Face_R9/hs_face_lab.py'); lab = importlib.util.module_from_spec(q); q.loader.exec_module(lab)
R, bad = {}, []


def check(name, ok, **info):
    R[name] = dict(passed=bool(ok), **info); print('PASS' if ok else 'FAIL', name, info, flush=True)
    if not ok:
        bad.append(name)


sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
get = lambda c, k, w, t=np.float32: (lambda a: (c.foreach_get(k, a), a.reshape(-1, w) if w > 1 else a)[1])(np.empty(len(c)*w, t))
P = lambda: bpy.data.objects['FACE_PANEL']


def person(v):
    p = P()
    for k in p.keys():
        if isinstance(p[k], (int, float)):
            p[k] = type(p[k])(v.get(k, START[k]))
    p.update_tag(); bpy.context.view_layer.update()


def shown(o, level=None):
    if level is not None:
        o.modifiers[0].levels = level
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    if o.type == 'CURVES':
        return get(ev.data.points, 'position', 3).copy()
    me = ev.to_mesh(); v = get(me.vertices, 'co', 3).copy(); ev.to_mesh_clear(); return v


t0 = time.time(); before = {p.name: sha(p) for p in (FACE, LAB)}
# ---- the face file: what has to come out again ----
bpy.ops.wm.open_mainfile(filepath=str(FACE), use_scripts=False); START = {k: P()[k] for k in P().keys() if isinstance(P()[k], (int, float))}; START['Refine'] = 1.
f = bpy.data.objects['HS_Face']; me = f.data; from headbody.join import rows_of                    # noqa: E402
up, ring, down, bust = rows_of(me); keep = np.setdiff1d(np.arange(len(me.vertices)), bust); rk = np.searchsorted(keep, ring); K0 = {k.name: get(k.data, 'co', 3)[keep] for k in me.shape_keys.key_blocks}
D0 = sorted((d.data_path, d.driver.expression) for d in me.shape_keys.animation_data.drivers); ix = np.full(len(me.vertices), -1); ix[keep] = np.arange(len(keep))
def faces_uv(me, ix):
    uv = get(me.uv_layers['UVMap'].data, 'uv', 2); lv = get(me.loops, 'vertex_index', 1, np.int32); out = {}
    for p in me.polygons:
        a = ix[lv[p.loop_start:p.loop_start+p.loop_total]]
        if (a >= 0).all():
            out[tuple(a.tolist())] = (p.material_index, uv[p.loop_start:p.loop_start+p.loop_total].tobytes())
    return out
F0 = faces_uv(me, ix)
chars = {p.stem: json.loads(p.read_text())['values'] for p in sorted((HERE.parent/'01_Face_R9/characters').glob('*.json'))}; face_only = lambda i: {'Preset_'+n: float(i == j) for j, n in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4'))}
people = {f'face {i}': face_only(i) for i in range(5)}; people.update(chars); rg = random.Random(7); lab_rand = []
for i in range(40):
    v = {k: 0. for k in START}; w = [rg.random() for _ in range(4)]
    v.update({f'Preset_Face{j+1}': x/sum(w) for j, x in enumerate(w)}); s = {n: rg.uniform(-1, 1) for n in lab.NAMES}; s = lab.apply({p: {f'Face{j+1}': x/sum(w) for j, x in enumerate(w)} for p, _ in lab.PARTS[:6]}, s, None, lab.NAMES); v.update(s); v['Refine'] = 1.; people[f'random {i}'] = v
singles = {f'{n} {x:+.0f}': {n: x} for n in lab.NAMES if n.startswith(('Face_', 'Jaw_', 'Chin_', 'Neck_')) for x in (-1., 1.)}; people.update(singles); some = ['face 1', 'face 2', 'face 3', 'face 4', 'Aria', 'Hana', 'random 3']
W0 = {}
for n in some:
    person(people[n]); W0[n] = (shown(f, 2)[keep], shown(f, 1)[keep], {k: shown(bpy.data.objects[k]) for k in FOLLOW})
# ---- the body file ----
bpy.ops.wm.open_mainfile(filepath=str(LAB), use_scripts=False); b = next(o for o in bpy.context.scene.objects if o.type == 'MESH' and len(o.data.vertices) == 43642); name = b.name
mesh = lambda m: (get(m.vertices, 'co', 3).tobytes(), get(m.loops, 'vertex_index', 1, np.int32).tobytes(), get(m.polygons, 'loop_total', 1, np.int32).tobytes(), get(m.uv_layers['Body_UV_v14'].data, 'uv', 2).tobytes()); LAB0 = mesh(b.data)
bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Female_Integrated_Master_V2.blend'), use_scripts=False); B0 = mesh(bpy.context.scene.objects[name].data)      # the frozen body itself
# ---- the joined file ----
bpy.ops.wm.open_mainfile(filepath=str(FILE), use_scripts=False); s = bpy.context.scene; f = bpy.data.objects['HS_Face']; me = f.data; b = s.objects[name]; c = bpy.data.objects['HS_FIGURE']; bpy.data.collections['HAIR'].hide_viewport = False; K = me.shape_keys.key_blocks
check('faces and UVs are the frozen ones, the figure is the one of the Tissue Lab file', mesh(b.data) == LAB0 and LAB0[1:] == B0[1:] and LAB0[0] != B0[0], vertices=len(b.data.vertices))
check('head vertices of every shape key are the ones of R9', all(np.array_equal(get(K[k].data, 'co', 3)[:len(keep)], x) for k, x in K0.items()), keys=len(K0), vertices=len(keep))
a = np.arange(len(me.vertices)); a[len(keep):] = -1; F1 = faces_uv(me, a); check('head faces, materials and UVs are the ones of R9', F1 == F0, faces=len(F0))
own = ('HS_HeadSize', 'HS_NeckLength', 'HS_HeadForward'); D1 = sorted((d.data_path, d.driver.expression) for d in me.shape_keys.animation_data.drivers if not any(k in d.data_path for k in own+('HS_Fat',))); check('all R9 drivers are still there', D0 == D1, drivers=len(D1))
helper = bpy.data.objects['HS_FaceRig (helper, keep)']; check('rig helper keeps the complete R9 mesh', len(helper.data.vertices) == len(ix) and helper.data != me, vertices=len(helper.data.vertices))
check('new shape keys do not touch the head', all(np.array_equal(get(K[k].data, 'co', 3)[:len(keep)], K0['Basis']) for k in own))
inside = np.setdiff1d(np.arange(len(keep)), rk); near, d2, d1, dp = 0., 0., 0., 0.
for n in some:
    person(people[n]); x2, x1 = shown(f, 2), shown(f, 1); d2 = max(d2, np.abs(x2[inside]-W0[n][0][inside]).max()); d1 = max(d1, np.abs(x1[inside]-W0[n][1][inside]).max()); near = max(near, np.linalg.norm(x2[rk]-W0[n][0][rk], axis=1).max())
    dp = max(dp, max(np.abs(shown(bpy.data.objects[k])-W0[n][2][k]).max() for k in FOLLOW))
check('shown head surface equals R9 (above the ring)', max(d1, d2) < 1e-6, micrometres=round(float(max(d1, d2)*1e6), 3), people=len(some)); check('brows, lashes, make-up and hair sit as in R9', dp < 1e-6, micrometres=round(float(dp*1e6), 3))
check('scripts and characters are in the file', all(n in bpy.data.texts and bpy.data.texts[n].use_module for n in ('HS_FIGURE_PANEL.py', 'HS_TISSUE_LAB_START.py', 'HS_FaceLab.py')) and len(json.loads(bpy.data.texts['HS_Characters.json'].as_string())) == 12 and bpy.data.texts['HS_FIGURE_PANEL.py'].as_string().strip() == (HERE/'figure_panel.py').read_text().strip())
check('nothing is linked to another file', not bpy.data.libraries and all(i.packed_file or i.source in ('GENERATED', 'VIEWER', 'TILED') or not i.filepath for i in bpy.data.images), images=len(bpy.data.images))
# ---- seam, folds and contact ----
f.modifiers[0].levels = 2; person(people['face 1']); dg = bpy.context.evaluated_depsgraph_get(); ev = f.evaluated_get(dg); m2 = ev.to_mesh(); m2.calc_loop_triangles(); tri = get(m2.loop_triangles, 'vertices', 3, np.int32).astype(int).copy(); nk = get(m2.attributes['HS_Neck'].data, 'value', 1).copy(); ev.to_mesh_clear()
NT = tri[(nk[tri] > 0).any(1)]; import collections; own_ring = set(ring.tolist())
import hs_tissue_lab as T                                                                  # noqa: E402
if not hasattr(bpy.types.Scene, 'hs_tissue_r4'):
    T.register()
bl, model = T.connect(s); rim = np.asarray(model.body_rim); neighbours = np.zeros(len(nk), bool); neighbours[np.unique(tri[(nk[tri] > 0).any(1)])] = True; T1 = tri[neighbours[tri].any(1) & ~(nk[tri] > 0).any(1)]; tag = np.zeros(len(nk), bool); tag[np.unique(T1)] = True; FAR = tri[~tag[tri].any(1) & ~(nk[tri] > 0).any(1)]
BT = np.asarray(model.tri); rs = np.zeros(len(b.data.vertices), bool); rs[rim] = True; BF = BT[~rs[BT].any(1)]


def place():
    o = f.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = o.to_mesh(); v = get(m.vertices, 'co', 3).astype(float); n = get(m.vertices, 'normal', 3).astype(float); w = np.array(o.matrix_world); o.to_mesh_clear(); n = n@w[:3, :3].T; return v@w[:3, :3].T+w[:3, 3], n/np.linalg.norm(n, axis=1, keepdims=True)


def look():
    """gap at the seam, normals across it, turned triangles on the neck piece, neck cutting into head or body"""
    v, n = place(); B = get(b.data.vertices, 'co', 3).astype(float); N = get(b.data.vertices, 'normal', 3)[rim]; d, i = cKDTree(v).query(B[rim]); a = np.degrees(np.arccos(np.clip((N*n[i]).sum(1), -1, 1)))
    p = v[NT]; g = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]); size = np.linalg.norm(g, axis=1); g /= np.maximum(size, 1e-20)[:, None]; turned = int((((g*n[NT].mean(1)).sum(1) < .2) & (size > 2e-10)).sum())
    nb = BVHTree.FromPolygons(v.tolist(), NT.tolist()); cut = len(nb.overlap(BVHTree.FromPolygons(v.tolist(), FAR.tolist())))+len(nb.overlap(BVHTree.FromPolygons(B.tolist(), BF.tolist()))); return d.max()*1e6, np.percentile(a, 90), a.max(), turned, cut


def head(**k):
    for n in ('Head_Size', 'Neck_Length', 'Head_Forward'):
        c[n] = float(k.get(n, c.id_properties_ui(n).as_dict()['default']))
    c.update_tag(); bpy.context.view_layer.update()


def group(title, cases, limit=(1., 6., 12.)):
    rows = {n: fn() for n, fn in cases.items()}; x = np.array(list(rows.values()), float); w = {n: [round(float(q), 2) for q in r] for n, r in rows.items() if r[3] or r[4] or r[0] > limit[0] or r[1] > limit[1] or r[2] > limit[2]}
    check(title, not w, cases=len(rows), gap_micrometres=round(float(x[:, 0].max()), 3), normals_90_percent=round(float(x[:, 1].max()), 2), normals_worst=round(float(x[:, 2].max()), 2), turned_triangles=int(x[:, 3].sum()), contacts=int(x[:, 4].sum()), **({'failed': w} if w else {}))


def P1(v):
    return lambda: (person(v), look())[1]
def H1(v, **k):
    return lambda: (person(v), head(**k), look())[2]
def body(sl, ti=None):
    def go():
        lb = s.hs_body_lab; vals = {k: 0. for k in bl.slider_values(s)}; vals.update(sl); model.tissue = {**ti, 'head_follow': 1.} if ti else {}; bl._apply_geometry(s, vals); T.tell_head(model); bpy.context.view_layer.update(); return look()
    return go


head(); group('seam: 4 faces and base', {n: P1(v) for n, v in people.items() if n.startswith('face')}); group('seam: 12 starter characters', {n: P1(people[n]) for n in chars}); group('seam: 40 random characters', {n: P1(v) for n, v in people.items() if n.startswith('random')}); group('seam: every face, jaw, chin and neck slider at both ends', {n: P1(v) for n, v in singles.items()})
ends = [(z, n, w) for z in (.85, .95, 1.1) for n in (-6., 0., 20.) for w in (-8., 0., 8.)]; group('seam: head size, neck length and position, all ends', {f'{z} {n:+.0f} {w:+.0f}': H1(people['face 1'], Head_Size=z, Neck_Length=n, Head_Forward=w) for z, n, w in ends}, (1., 25., 30.))
group('seam: head controls on other people', {f'{p} {z} {n}': H1(people[p], Head_Size=z, Neck_Length=n) for p in ('face 2', 'face 3', 'face 4', 'Aria', 'random 5') for z, n in ((.85, 0.), (1.1, 0.), (.95, 15.))}, (1., 12., 16.)); head(); person(people['face 1'])
rng = {k: p for k, p in model.params.items() if not p.get('parent')}; model.tissue = {}
group('seam: body sliders at .8', {f'{k} {x:+.1f}': body({k: x}) for k in ('height', 'torso_length', 'neck_length', 'shoulder_width', 'thigh_length', 'calf_length', 'chest_width') if k in rng for x in (-.8, .8)})
group('seam: builds', {n: body({}, t) for n, t in (('heavy', dict(body_muscle=.3, body_fat=1.6)), ('muscular', dict(body_muscle=1., body_fat=-.6, definition=.9)), ('slim', dict(body_muscle=-.3, body_fat=-.7)))})
def fat(p, t, sl=None, **k):
    return lambda: (person(people[p]), head(**k), body(sl or {}, t)())[2]
full = dict(body_fat=2.); group('seam: body fat from the leanest to the fullest, 4 faces', {f'{p} {f}': fat(p, dict(body_fat=f)) for p in ('face 1', 'face 2', 'face 3', 'face 4') for f in (-1., -.5, .5, 1., 1.5, 2.)}, (1., 7., 13.)); head(); person(people['face 1'])
group('seam: fullest body with 12 characters and 20 random people', {p: fat(p, full) for p in [*chars, *(f'random {i}' for i in range(20))]}, (1., 10., 18.))
group('seam: fullest body with head size, neck length and body sliders', {**{f'{z} {n}': fat('face 1', full, Head_Size=z, Neck_Length=n) for z in (.85, 1.1) for n in (-6., 20.) if (z, n) != (.85, -6.)}, **{f'{k_} {x}': fat('face 1', full, {k_: x}) for k_ in ('height', 'neck_length', 'shoulder_width') for x in (-.8, .8)}, 'pear': fat('face 1', dict(body_fat=1.1, body_fat_place=-.9)), 'one side': fat('face 1', dict(fat_back=.8, fat_back_l=.7))}, (1., 25., 30.))
fat('face 1', full, Head_Size=.85, Neck_Length=-6.)(); v_, _ = place(); nb_ = BVHTree.FromPolygons(v_.tolist(), NT.tolist()); hit = nb_.overlap(BVHTree.FromPolygons(v_.tolist(), FAR.tolist())); deep = 0.
for i_ in np.unique(FAR[[x[1] for x in hit]]) if hit else ():
    co_, no_, _, _ = nb_.find_nearest(v_[i_].tolist()); deep = max(deep, -float(np.dot(v_[i_]-np.array(co_), np.array(no_))))
check('smallest head, shortest neck and fullest body: the chin only touches the neck', deep < .001, overlap_mm=round(deep*1e3, 2))
# ---- the face itself under body fat ----
def head_surface():
    v, _ = place(); return v
HT = tri[~(nk[tri] > 0).any(1)]; turned_, eye_, slack = {}, 0., []; eyes_ = None
for p in [*(f'face {i}' for i in range(5)), *chars, *(f'random {i}' for i in range(40))]:
    head(); person(people[p]); body({})(); a = head_surface(); body({}, full)(); q = head_surface(); na, nb_ = (np.cross(v[HT[:, 1]]-v[HT[:, 0]], v[HT[:, 2]]-v[HT[:, 0]]) for v in (a, q)); la, lb = np.linalg.norm(na, axis=1), np.linalg.norm(nb_, axis=1)
    n_ = int((((na*nb_).sum(1) < 0) & (la > 1e-7) & (lb > 1e-7)).sum()); turned_.update({p: n_} if n_ else {}); w_ = np.array(bpy.data.objects['HS_Head_Anchor'].matrix_world)[:3, 3]; near_ = (np.abs(np.abs(a[:, 0])-.030) < .016) & (np.abs(a[:, 2]-w_[2]) < .008) & (a[:, 1] < w_[1]-.004); eye_ = max(eye_, np.linalg.norm(q-a, axis=1)[near_].max()); slack.append(np.linalg.norm(q-a, axis=1).max())
check('no turned triangle over 0.05 square millimetres on the face at the fullest body', not turned_, people=len(slack), largest_move_mm=round(float(max(slack))*1e3, 1), **({'failed': turned_} if turned_ else {})); check('eyes and lids stay where they are', eye_ < .0008, largest_move_mm=round(float(eye_)*1e3, 2))
rk_ = bpy.data.objects['HS_FaceRig (helper, keep)'].data; in_ = np.unique([x for q in rk_.polygons if rk_.materials[q.material_index].name.split('.')[0] in ('HS_Mouth', 'HS_Sclera', 'HS_Iris', 'HS_Cornea') for x in q.vertices]); ref_ = rk_.shape_keys.reference_key
far_ = max(float(np.linalg.norm(np.array([rk_.shape_keys.key_blocks[f'HS_FatFace{s_}'].data[int(x)].co-ref_.data[int(x)].co for x in in_]), axis=1).max()) for s_ in ('Soft', 'Heavy'))
check('eyeballs, teeth and the hollow of the mouth do not move at all', far_ < 1e-5, points=len(in_), largest_move_mm=round(far_*1e3, 4))
person(people['face 1']); rigm = helper.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; hv = get(rigm.vertices, 'co', 3)[keep]; f.modifiers[0].show_viewport = False; bpy.context.view_layer.update(); o_ = f.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); fv = get(o_.vertices, 'co', 3)[:len(keep)].copy(); f.modifiers[0].show_viewport = True; check('brows, lashes and hair get the same fullness as the face', np.abs(hv-fv).max() < 2e-6, micrometres=round(float(np.abs(hv-fv).max()*1e6), 2))
# ---- the lab panel itself ----
q_ = s.hs_tissue_r4; start_follow = q_.head_follow; T.set_values(s, {'body_fat': 1.5}); w1 = (c['Fat_Soft'], c['Fat_Heavy']); g1 = look()[0]; q_.head_follow = 0.; w0 = (c['Fat_Soft'], c['Fat_Heavy']); g0 = look()[0]; q_.head_follow = 1.; q_.model_figure = 1.; g2 = look()[0]; T.set_values(s, {}); q_.model_figure = 0.; bpy.context.view_layer.update()
check('the lab hands body fat to the head, and the switch turns it off', start_follow == 1. and np.allclose(w1, (1., .5)) and w0 == (0., 0.) and max(g0, g1, g2) < 1. and mesh(b.data) == B0, weights=[round(x, 3) for x in w1])
z0 = body({})() and place()[0][:, 2].max(); body({'height': .8})(); z1 = place()[0][:, 2].max(); _, dz = model.deform({'height': .8}); check('head rises with the body', abs(z1-z0-dz) < 1e-6, millimetres=round(float(z1-z0)*1e3, 3), head_offset=round(float(dz)*1e3, 3)); body({})(); check('back to the start: body is the frozen one', mesh(b.data) == B0)
# ---- colour ----
def tone(mat, node):
    t = bpy.data.materials[mat].evaluated_get(bpy.context.evaluated_depsgraph_get()).node_tree; return node(t)
worst = 0.
def value(nt, so):
    n = so.node; i = n.inputs; g = lambda x: value(nt, x.links[0].from_socket) if x.is_linked else np.array(x.default_value[:3]) if hasattr(x.default_value, '__len__') else np.array([x.default_value]*3)
    if n.type == 'MIX':
        a = i[0].default_value; return g(i[6])*(1-a)+g(i[7])*a
    return dict(ADD=lambda: g(i[0])+g(i[1]), SCALE=lambda: g(i[0])*i[3].default_value, MULTIPLY=lambda: g(i[0])*g(i[1]))[n.operation]()
fm = next(m.name for m in me.materials if m.name.startswith('HS_Skin')); bm = b.data.materials[0].name; tones = {}
for n in list(chars)[:6]+['face 1', 'face 3']:
    person(people[n]); g = lambda t: (lambda k: value(t, k.inputs['Skin Tint'].links[0].from_socket))(next(q for q in t.nodes if q.type == 'GROUP' and 'Skin Tint' in q.inputs)); a, d = tone(fm, g), tone(bm, g); tones[n] = [round(float(x), 3) for x in d]; worst = max(worst, np.abs(a-d).max())
check('neck and body have the same skin tone at the seam', worst < 1e-6 and len({tuple(x) for x in tones.values()}) > 3, difference=float(worst), tones=tones)
check('both source files are untouched', before == {p.name: sha(p) for p in (FACE, LAB)})
R['summary'] = dict(passed=len(R)-len(bad), failed=bad, seconds=round(time.time()-t0, 1), blender=bpy.app.version_string); (HERE/'reports').mkdir(exist_ok=True); (HERE/f'reports/join_tests_{bpy.app.version[0]}{bpy.app.version[1]}.json').write_text(json.dumps(R, indent=1)); print(R['summary']); sys.exit(1 if bad else 0)
