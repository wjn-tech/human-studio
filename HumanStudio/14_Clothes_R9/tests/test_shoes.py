"""Shoes: python tests/test_shoes.py. Fit on figures and feet of other sizes, soles on the floor at rest and in movements, heels in every pose, with outfits and stockings, taking off. Result in reports/test_shoes_<version>.json"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'review'))
from bench import *                                                                        # noqa: E402,F403
from mathutils import Vector                                                               # noqa: E402
from mathutils.bvhtree import BVHTree                                                      # noqa: E402

from clothes import shoes as F                                                             # noqa: E402
from clothes import stockings as S                                                         # noqa: E402
from clothes.fit import normals, unit                                                      # noqa: E402
from soft.blend import get                                                                 # noqa: E402

R = {}; nb = len(C.body().data.vertices); T0 = time.time()


def ok(name, x, **info): R[name] = dict(ok=bool(x), **info); print('ok  ' if x else 'FAIL', name, info, flush=True)
def dg(): return bpy.context.evaluated_depsgraph_get()
def skin(): return get(C.body().evaluated_get(dg()).data.vertices, 'co', 3)[:nb].astype(float)
def shoe(): return get(F.on().evaluated_get(dg()).data.vertices, 'co', 3).astype(float)
def bones(): return C.matrices(B.rig())
def want(p): r = B.rig(); return r.pose(r.now, *motion.solve(r, r.now, p))
def turned(a, b): return max(float(np.degrees(np.arccos(np.clip((np.trace(a[i, :, :3].T@b[i, :, :3])-1)/2, -1, 1)))) for i in (B.rig().row[x+y] for x in ('Left', 'Right') for y in ('Foot', 'Toes', 'LowerLeg')))


def faces(only=None):
    q = F.load(F.worn()); f = q['f'].astype(int); n = len(q['v'])
    if only:
        f = f[np.isin(q['part'][f[:, 0]], [i for i, p in enumerate(q['spec']['parts']) if p in only])]
    return np.r_[f, f[:, ::-1]+n]


def out_of():
    """Percent of the covered skin that nothing lies over: neither straight above it nor away from the middle of the foot."""
    q = F.load(F.worn()); x = shoe(); T = BVHTree.FromPolygons(x.tolist(), [list(dict.fromkeys(f)) for f in faces().tolist() if len(set(f)) > 2]); p = skin(); N = normals(p, C._tris(C.body())); hc = C.body().evaluated_get(dg()).data.attributes['HC_Skin']; a = np.empty(len(hc.data)*3, np.float32); hc.data.foreach_get('vector', a); a = a.reshape(-1, 3).astype(float); bad = n = 0
    for i, t, u, v in ((q['under'], q['t'], q['to_a'], q['to_b']), (q['under_r'], q['t_r'], q['to_a_r'], q['to_b_r'])):
        k = np.flatnonzero(t > .099)[::6]; d = unit(a[i[k]]-.5*(a[u[k]]+a[v[k]])); n += len(k); bad += sum(T.ray_cast(Vector(p[j]), Vector(e), .09)[0] is None and T.ray_cast(Vector(p[j]), Vector(N[j]), .09)[0] is None for j, e in zip(i[k], d))
    return round(100*bad/n, 3)


def lining():
    """Percent of the lining that looks out of the upper: going outwards from it no part of the upper follows."""
    q = F.load(F.worn()); x = shoe(); n = len(q['v']); f = q['f'].astype(int); k = q['spec']['parts'].index('upper'); f = f[(q['part'][f] == k).all(1)]; u = f[~q['inner'][f].any(1)]; g = f[q['inner'][f].all(1)]; two = lambda a: np.r_[a, a[:, ::-1]+n]; T = BVHTree.FromPolygons(x.tolist(), two(u).tolist()); g = two(g); c = x[g].mean(1); d = -unit(np.cross(x[g[:, 2]]-x[g[:, 0]], x[g[:, 3]]-x[g[:, 1]])); e = [T.ray_cast(Vector(a), Vector(b), .03)[0] is None for a, b in zip(c, d)]; return round(100*float(np.mean(e)), 2)


def sunk():
    """Percent of the outer points of straps that lie in the skin, and how deep, mm."""
    q = F.load(F.worn()); x = shoe(); parts = q['spec']['parts']; on = np.isin(q['part'], [i for i, p in enumerate(parts) if 'strap' in p or p in ('heel cup',)]); i = np.flatnonzero(np.r_[on, on])[::3]; tri = C._tris(C.body()); p = skin(); low = (p[tri, 2] < .25).all(1); T = BVHTree.FromPolygons(p.tolist(), tri[low].tolist()); n = normals(p, tri); d = []
    for j in i:
        a, _, f, l = T.find_nearest(x[j]); d.append(l if (x[j]-np.array(a))@n[tri[low][f]].sum(0) > 0 else -l)
    d = np.array(d); return round(100*float((d < -.0045).mean()), 2), round(float(-d.min()*1e3), 2)


FIG = {'Model': ({}, {}), 'Slim': (dict(bust_lift=-.6, body_fat=-.6), dict(waist=-.15)), 'Heavier': (dict(bust=.3, body_fat=.8), {}), 'Long feet': ({}, dict(foot_length=1.)), 'Short feet': ({}, dict(foot_length=-1.)), 'Wide feet': ({}, dict(forefoot_width=1., calf_circ=.6)), 'Tall': ({}, dict(height=1., toe_length=.6))}
closed = [n for n in F.LOOKS if F.spec(n)['covers'] != 'open']; wear(); res, low, same, line = {}, {}, 0., {}
for f in FIG:
    figure(*FIG[f]); res[f], low[f] = {}, {}
    for n in F.LOOKS:
        F.change(s, n); F.follow(); P.play(s, 'Standing'); bpy.context.view_layer.update(); x = shoe(); h = len(x)//2; low[f][n] = [round(float(x[:h, 2].min()*1e3), 1), round(float(x[h:, 2].min()*1e3), 1)]; same = max(same, turned(bones(), want(motion.POSES['Standing'])))
        if n in closed:
            res[f][n] = out_of(); line[n] = max(line.get(n, 0.), lining()) if f in ('Model', 'Long feet', 'Tall') else line[n]
ok('seven figures, all shoes: no foot comes through', max(v for r in res.values() for v in r.values()) < .5, percent=res); ok('soles stand on the floor on every foot', all(-3.6 < v < 1.2 for r in low.values() for q in r.values() for v in q), lowest_mm=low); ok('feet stand in the heels as worked out', same < .1, degrees=round(same, 3)); st = {}
for f in ('Model', 'Long feet', 'Wide feet', 'Heavier'):
    figure(*FIG[f])
    for n in ('slides', 'sandals', 'evening'):
        F.change(s, n); F.follow(); P.play(s, 'Standing'); bpy.context.view_layer.update(); st[f'{n}, {f}'] = sunk()
ok('straps lie on the foot, not in it', all(a < 1.5 for a, _ in st.values()), percent_and_deepest_mm=st)
figure({}, {}); m, e = {}, 0.
for n in ('pumps', 'boots', 'skate', 'slides', 'runner'):
    F.change(s, n); b_, mk = F.base(n); hc = C.body().evaluated_get(dg()).data.attributes['HC_Skin']; a = np.empty(len(hc.data)*3, np.float32); hc.data.foreach_get('vector', a); f_ = F.frames(np.stack([a.reshape(-1, 3).astype(float)[mk[k]].mean(1) for k in (0, 1)]), b_); e = max(e, float(np.abs(np.r_[F.placed(F.load(n), f_, 0), F.placed(F.load(n), f_, 1)]-shoe()).max()*1e3))
    for act in ('Walk', 'Run'):
        P.play(s, act); r = B.rig(); how = V.MOVES.get(act, motion.walk); k = V.LENGTH[act]; under, away, thro = [], [], []
        for i in range(0, k, 2):
            s.frame_set(1+i); bpy.context.view_layer.update(); x = shoe(); h = len(x)//2; z = x[:h, 2].min(), x[h:, 2].min(); under.append(min(z)*1e3); away.append(min(z)*1e3)
            if n in closed and i % 8 == 0:
                thro.append(out_of()); line[n] = max(line[n], lining())
        m[f'{n}, {act}'] = dict(deepest=round(min(under), 1), highest_of_the_lower_foot=round(max(away), 1), foot_through=max(thro, default=0.))
ok('geometry nodes and NumPy agree', e < .01, mm=round(e, 4)); ok('walk: soles touch the floor and do not dip into it', all(v['deepest'] > -4.5 and v['highest_of_the_lower_foot'] < 9 for q, v in m.items() if 'Walk' in q), mm={q: v for q, v in m.items() if 'Walk' in q}); ok('run: shoes do not dip into the floor', all(v['deepest'] > -9 for q, v in m.items() if 'Run' in q), mm={q: v for q, v in m.items() if 'Run' in q}); ok('the lining stays inside the upper, also in walk and run', max(line.values()) < 4.5, percent=line, note='What is left are folds at the ball while the foot leaves the floor'); ok('walk and run: no foot comes through', all(v['foot_through'] < .5 for v in m.values()))
# other poses
q_ = {}
for n in ('pumps', 'skate'):
    F.change(s, n); q_[n] = {}
    for p in ('Model', 'Contrapposto', 'Crouching', 'Sitting', 'T-pose'):
        pose(p); q_[n][p] = [round(turned(bones(), want(motion.POSES[p])), 3), round(float(shoe()[:, 2].min()*1e3), 1), out_of()]
ok('heels in every pose, also sitting', all(a < .1 and b > -12 and c < .6 for r in q_.values() for a, b, c in r.values()), degrees_lowest_mm_through=q_)
# a pose made by hand
F.change(s, None); pose('Standing'); b = arm.pose.bones['LeftUpperArm']; b.rotation_quaternion = (.9, .1, .2, .3); keep = [tuple(x.rotation_quaternion) for x in arm.pose.bones]; F.change(s, 'pumps', play=lambda p: pose(p)); bpy.context.view_layer.update(); r = B.rig(); M = bones(); i = [r.row['LeftLowerLeg'], r.row['LeftFoot']]; t = M[i[0], :, :3].T@M[i[1], :, :3]; a = float(np.degrees(np.arccos(np.clip((np.trace(t)-1)/2, -1, 1)))); ok('a pose made by hand stays, the feet get the turn of the heel', keep == [tuple(x.rotation_quaternion) for x in arm.pose.bones] and abs(a-19) < 3.5, degrees=round(a, 1))
# off again
F.change(s, None); wear(); figure({}, {}); pose('Standing'); a, m0, h0 = skin(), bones(), C.outfit_heel(); F.change(s, 'pumps', play=lambda p: pose(p)); up = C.outfit_heel(); F.change(s, None, play=lambda p: pose(p)); ok('taken off: she stands as before', np.abs(skin()-a).max() < 1e-6 and np.abs(bones()-m0).max() < 1e-6 and C.outfit_heel() == h0 == 0 and F.on() is None, higher_in_heels_mm=round(up*1e3, 1), mm=round(float(np.abs(skin()-a).max()*1e3), 6))
# with outfits: their own shoes go, come back, hems lie on high shoes
w = {}
for o in ('casual', 'qipao_armor', 'rogue'):
    F.change(s, None); wear(o); d = C.mesh_of(o).data.attributes['HC_Away']; f = lambda: get(d.data, 'value', 1).sum(); d = C.mesh_of(o).data.attributes['HC_Away']; a = f(); h = C.outfit_heel(); F.change(s, 'loafers'); d = C.mesh_of(o).data.attributes['HC_Away']; b = f(); h2 = C.outfit_heel(); F.change(s, None); d = C.mesh_of(o).data.attributes['HC_Away']; w[o] = [int(a), int(b), int(f()), round(h*1e3, 1), round(h2*1e3, 1), round(C.outfit_heel()*1e3, 1)]
ok('own shoes take the place of the shoes of an outfit and give it back', all(v[1] > v[0] == v[2] and v[3] == v[5] for v in w.values()), points_away_and_height=w); hem = {}
for o, n in (('casual', 'high_top'), ('casual', 'boots'), ('casual', 'skate'), ('coat', 'boots')):
    F.change(s, None); wear(o); F.change(s, n); hem[f'{o}, {n}'] = []
    for p in ('Standing', 'Walk'):
        pose(p) if p == 'Standing' else move(p)
        for i in ((1,) if p == 'Standing' else (1, 9, 17, 25)):
            s.frame_set(i); bpy.context.view_layer.update(); x = shoe(); f = faces(('upper',)); f = [list(dict.fromkeys(q)) for q in f.tolist() if len(set(q)) > 2]; T = BVHTree.FromPolygons(x.tolist(), f); c = C.mesh_of(o); v = get(c.evaluated_get(dg()).data.vertices, 'co', 3).astype(float); k = np.flatnonzero(v[:, 2] < .30)[::2]; g = np.isin(np.zeros(1), [1]); bad = 0
            for j in k:
                a, nn, _, l = T.find_nearest(v[j]); bad += l < .02 and (v[j]-np.array(a))@np.array(nn) < -.0015 and l > .0015
            hem[f'{o}, {n}'].append(round(100*float(bad)/max(len(k), 1), 1))
    pose('Standing')
ok('hems lie over high shoes', all(max(v) < 8 for v in hem.values()), percent_of_the_lower_edge_inside_the_shoe=hem)
# stockings in shoes
F.change(s, None); wear(); S.put(s, S.look('Opaque tights')); v = {}
for n in closed:
    F.change(s, n); pose('Standing'); x = shoe(); T = BVHTree.FromPolygons(x.tolist(), [list(dict.fromkeys(q)) for q in faces().tolist() if len(set(q)) > 2]); o = S.on(); p = get(o.evaluated_get(dg()).data.vertices, 'co', 3)[:len(o.data.vertices)].astype(float); toe = np.flatnonzero((get(o.data.vertices, 'co', 3)[:, 1] < -.118))[::2]; mid = np.array([.1, 0, 0]); c = .5*(p[toe].min(0)+p[toe].max(0)); d = p[toe]-np.c_[np.sign(p[toe, 0])*.105, p[toe, 1]*0+p[toe, 1].mean()+.02, np.full(len(toe), .5*(p[toe, 2].min()+p[toe, 2].max()))]; N = get(o.evaluated_get(dg()).data.vertices, 'normal', 3)[:len(p)]; v[n] = round(100*sum(T.ray_cast(Vector(a), Vector(unit(b)), .09)[0] is None and T.ray_cast(Vector(a), Vector(c), .09)[0] is None for a, b, c in zip(p[toe], d, N[toe]))/len(toe), 2)
ok('stockings stay inside closed shoes', max(v.values()) < .5, percent=v); S.put(s, None); g = {n: F.spec(n)['triangles'] for n in F.LOOKS}; ok('light enough for a game', max(g.values()) < 37000, triangles_of_both_shoes=g)
bpy.utils.register_class(P.HSR_OT_pose); bpy.ops.hsc.shoes(name='runner'); a = F.worn(); s.hs_shoes.main = (.9, .1, .1); c = tuple(F.material('runner').node_tree.nodes['Colour 1'].inputs[7].default_value)[:3]; bpy.ops.hsc.shoes(name=''); ok('panel: button and colours work', a == 'runner' and abs(c[0]-.9) < 1e-5 and F.worn() is None)
f = HERE/f'reports/test_shoes_{bpy.app.version[0]}{bpy.app.version[1]}.json'; f.write_text(json.dumps(dict(blender=bpy.app.version_string, passed=sum(v['ok'] for v in R.values()), of=len(R), seconds=round(time.time()-T0), results=R), indent=1, default=float)); print(sum(v['ok'] for v in R.values()), 'of', len(R), flush=True)
