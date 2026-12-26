"""Checks of the skeleton with Blender's own modifiers.   python tests/test_rig.py        (bpy wheel 4.3 or newer), about 3 minutes
Writes reports/rig_tests_<version>.json"""
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review')); sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
from stage_rig import Posed                                                                # noqa: E402
from rig import blend as B, motion as P                                                    # noqa: E402
from rig.core import KEY_ANGLES, Rig, both, key_weights, turn                              # noqa: E402

R, NUM, t0 = {}, {}, time.time()


def ok(name, x, **num):
    R[name] = bool(x); NUM.update(num); print('ok  ' if x else 'FAIL', name, num or '', flush=True)


def points(o, sub=False):
    m = next((m for m in o.modifiers if m.type == 'SUBSURF'), None)
    if m:
        m.show_viewport = sub
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); v = B.get(q.vertices, 'co', 3).astype(float); W = np.array(e.matrix_world); e.to_mesh_clear(); return v@W[:3, :3].T+W[:3, 3]


F = Posed(samples=1); F.state({}); rig = B.rig(); flesh = B.flesh(); face, body = F.O['HS_Face'], F.body; T = np.asarray(F.m.tri); rim = np.asarray(F.m.body_rim); t = B.get(face.data.attributes['HS_Neck'].data, 'value', 1); edge = np.flatnonzero(t > .9999)
gap = lambda: float(max(np.linalg.norm(b-p, axis=1).min() for b in (points(body)[rim],) for p in points(face)[edge])*1e6)
# ---- data
w = rig.weight; ok('weights: at most four bones per point, sum one', np.abs(w.sum(1)-1).max() < 1e-6 and w.min() >= 0 and w.shape[1] == 4); ok('the T-pose is the body of the sliders', np.abs(points(body)-F.v).max() < 2e-6, tpose_micrometres=round(float(np.abs(points(body)-F.v).max()*1e6), 2)); ok('neck closed in the T-pose', gap() < 1)
J, E = rig.now; m = [rig.row[n.replace('Left', 'Right')] for n in rig.names if n.startswith('Left')]; l = [i for i, n in enumerate(rig.names) if n.startswith('Left')]; d = np.abs(J[l]*(-1, 1, 1)-J[m]).max(1); print([(rig.names[l[i]], round(float(d[i]*1e3), 1)) for i in np.argsort(-d)[:5]]); ok('left and right joints mirror each other', d.max() < .004, mirror_mm=round(float(d.max()*1e3), 2)); ok('names for other systems exist and are unique', all(len(set(x.values())) == len(x) > 40 for x in rig.spec['names'].values()))
# ---- Blender against the reference code
worst = {}
for k, p in {**P.POSES, 'Walk 0': P.walk(0.), 'Walk .35': P.walk(.35)}.items():
    F.pose(p); a = points(body); ang, root = P.solve(rig, rig.now, p); M = rig.pose(rig.now, ang, root); b = rig.skin(flesh.add(F.v, key_weights(rig, rig.now, rig.local)), M); b[:, 2] += a[:, 2].mean()-b[:, 2].mean() if p.get('floor') else 0.; worst[k] = round(float(np.linalg.norm(a-b, axis=1).max()*1e3), 2); g = gap()
    ok(f'{k}: closed at the neck, on the floor, same as the reference', g < 1 and -.0075 < a[:, 2].min() < .0065 and worst[k] < 2., **{f'gap_um {k}': round(g, 2), f'floor_mm {k}': round(float(a[:, 2].min()*1e3), 1)}) if k not in ('T-pose', 'A-pose') else ok(f'{k}: closed at the neck, same as the reference', g < 1 and worst[k] < 2.)
NUM['blender_against_reference_mm'] = worst
# ---- the walk
F.state({}); rest = rig.now; C = [rig.pose(rest, *P.solve(rig, rest, P.walk(i/64))) for i in range(65)]; f = np.array([M[rig.row['LeftToes']][:, :3]@rest[0][rig.row['LeftToes']]+M[rig.row['LeftToes']][:, 3] for M in C]); v = np.diff(f[7:26, 1])*64; ok('the standing foot moves evenly with the floor', v.std()/abs(v.mean()) < .03, foot_speed_spread=round(float(v.std()/abs(v.mean())), 4), stride_m=round(float(abs(v.mean())), 3)); ok('the walk is a closed loop', np.abs(C[0]-C[64]).max() < 1e-9)
h = np.array([M[rig.row['Head']][:, :3]@rest[0][rig.row['Head']]+M[rig.row['Head']][:, 3] for M in C]); ok('the head stays calm', np.ptp(h[:, 2]) < .05 and np.ptp(h[:, 0]) < .07, head_up_down_mm=round(float(np.ptp(h[:, 2])*1e3), 1), head_side_mm=round(float(np.ptp(h[:, 0])*1e3), 1))
# ---- joints on other bodies
rg = random.Random(3); names = [k for k, q in F.m.params.items()] if isinstance(F.m.params, dict) else list(F.m.params); big = [n for n in ('height', 'leg_length', 'arm_length', 'torso_length', 'shoulder_width', 'pelvis_width', 'waist', 'neck_length', 'thigh_length', 'calf_length', 'body_width', 'rib_width', 'upper_arm_length', 'forearm_length') if n in names]; bad, g_, fl = [], [], []
def centre(v, n):
    """Distance of a joint from the middle of the limb there, and the size of the limb."""
    j = rig.now[0][rig.row[n]]; e = rig.now[1][rig.row[n]]-j; e /= np.linalg.norm(e); near = v[(np.abs((v-j)@e) < .008) & (np.linalg.norm(v-j, axis=1) < .13)]; r = np.linalg.norm(near-j, axis=1); return float(np.linalg.norm(near.mean(0)-j)), float(np.median(r))
for i in range(14):
    s = {n: round(rg.uniform(-.6, .6), 2) for n in rg.sample(big, 5)}; q = dict(model_figure=rg.choice([0., .5, 1.]), body_fat=round(rg.uniform(-.5, .9), 2), body_muscle=round(rg.uniform(-.3, .7), 2), breast_size=round(rg.uniform(-.6, .6), 2)); F.state(s, q); c = {n: centre(F.v, n) for n in ('LeftLowerLeg', 'RightLowerLeg', 'LeftLowerArm', 'RightLowerArm', 'LeftFoot')}
    bad += [(i, n, x) for n, x in c.items() if x[0] > .45*x[1]]; F.pose(rg.choice(['Model', 'Sitting', 'Contrapposto', 'Hands on hips', 'Standing'])); g_.append(gap()); fl.append(float(points(body)[:, 2].min()))
print(bad[:4]) if bad else None; ok('joints stay in the middle of the limbs on 14 random bodies', not bad); ok('random bodies in random poses: closed at the neck, feet on the floor', max(g_) < 1.5 and max(map(abs, fl)) < .010, random_gap_um=round(max(g_), 2), random_floor_mm=round(max(map(abs, fl))*1e3, 1))
# ---- what bending does to the skin
F.state({}); base = F.v; n = lambda v: np.cross(v[T[:, 1]]-v[T[:, 0]], v[T[:, 2]]-v[T[:, 0]]); area = np.linalg.norm(n(base), axis=1); vol = lambda v: float(np.einsum('ij,ij->i', v[T[:, 0]]-v[rim].mean(0), np.cross(v[T[:, 1]]-v[rim].mean(0), v[T[:, 2]]-v[rim].mean(0))).sum()/6); out = {}
for k, (bone, p) in {'elbows 135': ('LowerArm', both({'L.LowerArm': (0, 0, -135)})), 'knees 130': ('LowerLeg', both({'L.LowerLeg': (130, 0, 0)})), 'hips 95': ('UpperLeg', both({'L.UpperLeg': (-95, 0, 0)})), 'arms down': ('UpperArm', both({'L.UpperArm': (0, 72, 0)}))}.items():
    M = rig.pose(rig.now, p); a, b = rig.skin(base, M), rig.skin(flesh.add(base, key_weights(rig, rig.now, rig.local)), M); near = np.linalg.norm(base-rig.now[0][rig.row['Left'+bone]], axis=1) < .14; out[k] = [round(1e6*(vol(x)-vol(base))/2, 0) for x in (a, b)]
ok('corrective shapes win back lost volume at elbow, knee and hip, and change it by less than 5 percent at the shoulder', all(abs(b) < abs(a)*(1.05 if k == 'arms down' else .88) for k, (a, b) in out.items()), volume_lost_per_joint_cm3_without_and_with=out)
L = {**{f'{s}{b}': turn((r[0], m_*r[1], m_*r[2])) for b, r in (('UpperLeg', KEY_ANGLES['hip_95']), ('LowerLeg', KEY_ANGLES['knee_130'])) for s, m_ in (('Left', 1), ('Right', -1))}}; q = key_weights(rig, rig.now, [L.get(n_, np.eye(3)) for n_ in rig.names]); ok('each key pose calls its own shape fully and no neighbour', all(abs(q[k, s]-1) < .03 for k in ('hip_95', 'knee_130') for s in ('Left', 'Right')) and sum(q.values()) < 4.1, at_key_poses={f'{a} {b}': round(float(x), 3) for (a, b), x in q.items()})
# ---- handles
F.pose('Standing'); H = bpy.data.objects['HS_POSE']; jump = {}
for kind in B.IK:
    for s, _ in B.SIDES:
        a = points(body); B.take_over(F.arm, H, s, kind); jump[f'{s} {kind}'] = round(float(np.linalg.norm(points(body)-a, axis=1).max()*1e3), 2); H[f'{s} {kind.lower()} by handle'] = 0.; H.update_tag()
ok('nothing jumps when a handle takes over', max(jump.values()) < 1.5, handle_jump_mm=jump)
F.pose('Standing'); e0 = points(face); F.express({}, side=20.); e1 = points(face); d = np.linalg.norm(e1-e0, axis=1); k = d > 1e-5; own = np.zeros(len(k), bool); own[np.concatenate(B._eye_parts(face))] = True; n_ = np.min([np.linalg.norm(e0-c, axis=1) for c in e0[own][::20]], 0); ok('looking aside turns the eyeballs, the lids follow a little, the face farther than 2 cm rests (below 0.2 mm)', d[own].max() > .003 and d[~own].max() < .0035 and d[n_ > .02].max() < .0002, lid_follow_mm=round(float(d[~own].max()*1e3), 2), rest_of_face_mm=round(float(d[n_ > .02].max()*1e3), 2)); F.express({})
rep = dict(passed=sum(R.values()), total=len(R), seconds=round(time.time()-t0), blender=bpy.app.version_string, tests=R, numbers=NUM); (HERE/'reports').mkdir(exist_ok=True); (HERE/f"reports/rig_tests_{'43' if bpy.app.version < (5,) else '52'}.json").write_text(json.dumps(rep, indent=1)+'\n'); print(rep['passed'], 'of', rep['total'], 'in', rep['seconds'], 's')
