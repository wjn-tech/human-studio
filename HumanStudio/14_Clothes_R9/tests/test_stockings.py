"""Stockings: python tests/test_stockings.py. Fit on figures, in poses and in the walk, below the outfits, the dent of the band, all looks, taking off. Result in reports/test_stockings_<version>.json"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'review'))
from bench import *                                                                        # noqa: E402,F403
from mathutils import Vector                                                               # noqa: E402
from mathutils.bvhtree import BVHTree                                                      # noqa: E402

from clothes import stockings as S                                                         # noqa: E402
from clothes.fit import normals                                                            # noqa: E402
from soft.blend import get                                                                 # noqa: E402

R = {}; nb = len(C.body().data.vertices); rest = get(C.body().data.vertices, 'co', 3); norm = lambda a: np.linalg.norm(a, axis=-1)


def ok(name, x, **info): R[name] = dict(ok=bool(x), **info); print('ok  ' if x else 'FAIL', name, info, flush=True)
def on(**q): o = S.put(s, q); bpy.context.view_layer.update(); return o
def dg(): return bpy.context.evaluated_depsgraph_get()
def skin(): return get(C.body().evaluated_get(dg()).data.vertices, 'co', 3)[:nb].astype(float)


def cloth():
    o = S.on(); n = len(o.data.vertices); L, a, c = get(o.data.loops, 'vertex_index', 1, np.int32), get(o.data.polygons, 'loop_start', 1, np.int32), get(o.data.polygons, 'loop_total', 1, np.int32); F = [L[i:i+k].tolist() for i, k in zip(a, c)]; return get(o.evaluated_get(dg()).data.vertices, 'co', 3)[:n].astype(float), F


def out_of(step=4):
    """Percent of the covered skin that looks out of the cloth, and how far at most, mm: it is outside and nothing lies over it."""
    x, F = cloth(); p = skin(); n_ = normals(p, C._tris(C.body())); T = BVHTree.FromPolygons(x.tolist(), F); N = normals(x, np.array([(q[0], q[k], q[k+1]) for q in F for k in range(1, len(q)-1)])); top = TOP[0]; use = np.flatnonzero((rest[:, 2] < top-.012) & (np.abs(rest[:, 0]) < .27)); low = rest[use, 2] < .04; use = np.r_[use[~low][::2], use[low][::step]]; far = []
    for i in use:
        a, _, f, l = T.find_nearest(p[i]); a = np.array(a); w = 1/(norm(x[F[f]]-a)+1e-5)**2; out = (p[i]-a)@(N[F[f]]*w[:, None]).sum(0) > 0; far.append(l if out and T.ray_cast(Vector(p[i]), Vector(n_[i]), .03)[0] is None else -l)
    far = np.array(far); return round(100*float((far > 1e-5).mean()), 3), round(max(0., float(far.max()*1e3)), 2)


TOP = [0.]; wear(); FIG = {'Model': ({}, {}), 'Slim': (dict(bust_lift=-.6, body_fat=-.6), dict(waist=-.15)), 'Heavier': (dict(bust=.3, body_fat=.8), {}), 'Strong': (dict(body_muscle=.8, body_fat=-.2), {})}; look_ = {'Full curves': None}; res = {}
for f in (*FIG, 'Full curves'):
    figure(*FIG[f]) if f in FIG else look(f); on(**S.look('Opaque tights')); TOP[0] = S.CUT['TIGHTS'][0]; res[f] = {}
    for q in ('Standing', 'Sitting', 'Crouching') if 'Crouching' in motion.POSES else ('Standing', 'Sitting'):
        pose(q); res[f][q] = out_of()
ok('five figures, standing, sitting, crouching: no skin comes through', all(v[0] < .4 for r in res.values() for v in r.values()), percent_and_mm=res)
figure({}, {}); move('Walk'); on(**S.look('Opaque tights')); r = []
for f in range(1, 33, 4):
    s.frame_set(f); r.append(out_of(8))
ok('walk with moving flesh: no skin comes through', max(a for a, _ in r) < .5, percent_and_mm=r)
move('Run'); r = []
for f in range(1, 22, 4):
    s.frame_set(f); r.append(out_of(8))
ok('run: no skin comes through', max(a for a, _ in r) < .5, percent_and_mm=r)
pose('Standing'); w = {}
for n, _ in S.LOOKS:
    q = S.look(n); t = time.time(); o = on(**q); w[n] = [len(o.data.vertices), int(sum(len(p.vertices)-2 for p in o.data.polygons)), round(time.time()-t, 2)]; TOP[0] = S.edge(q)[0]; x, F = cloth(); w[n].append(out_of(12)[0])
ok('all eight looks can be put on', all(v[3] < .1 for v in w.values()), points_triangles_seconds_through=w); ok('light enough for a game', max(v[1] for v in w.values()) < 30000)
# the dent
d = {}
for f in ('Slim', 'Model', 'Heavier'):
    figure(*FIG[f]); on(**{**S.look('Sheer black'), 'tight': 0.}); pose('Standing'); a = skin(); on(**{**S.look('Sheer black'), 'tight': 1.}); b = skin(); m = norm(a-b); top, band = S.edge(S.look('Sheer black')); q = m > 1e-5; d[f] = round(float(m.max()*1e3), 1); far = np.abs(rest[q, 2]-top).max()
ok('the band presses in, softer legs give way more', 2 < d['Slim'] < d['Model'] < d['Heavier'] < 12, most_mm=d); ok('the dent stays near the band', far < .15, metres=round(float(far), 3)); e = {t: float(np.abs(S.dent({**S.look('Sheer black'), 'tight': t})).max()*1e3) for t in (0., .5, 1.)}; ok('the slider goes from nothing to tight', e[0.] == 0 < e[.5] < e[1.], mm=e)
# below the outfits
figure({}, {}); c = {}
for n in C.TITLES:
    wear(n); on(**S.look('Opaque tights')); pose('Standing'); q = C.outfit(n); m = get(C.mesh_of(n).evaluated_get(dg()).data.vertices, 'co', 3)[:q.m].astype(float); T = BVHTree.FromPolygons(m.tolist(), q.tri.tolist()); x, F = cloth(); N = normals(x, np.array([(p[0], p[k], p[k+1]) for p in F for k in range(1, len(p)-1)])); bad = seen = 0
    for i in range(0, len(x), 5):
        p, h = Vector(x[i]), Vector(N[i]); outer = T.ray_cast(p, h, .05)[0]; seen += outer is not None; bad += T.ray_cast(p+h*.0002, h, .08)[0] is None and T.ray_cast(p, -h, .006)[0] is not None
    c[n] = [seen, bad]
ok('below every outfit: the stockings do not come through the cloth', all(b <= .012*max(a, 100) for a, b in c.values()), covered_points_and_through=c)
wear('qipao_armor'); on(**S.look('Sheer black')); ok('boots: she stands on her heels and the foot of the stocking is inside', abs(C.outfit_heel()-.078) < 1e-4); wear(); S.put(s, None); bpy.context.view_layer.update(); z = np.empty(nb, np.float32); C.body().data.attributes['HC_Squeeze'].data.foreach_get('value', z); figure({}, {}); pose('Standing'); a = skin(); C.body().modifiers[C.BODY_MOD].show_viewport = False; bpy.context.view_layer.update(); ok('taken off: nothing is left, her skin is as before', S.on() is None and np.abs(z).max() == 0 and np.abs(skin()-a).max() < 1e-7, mm=float(np.abs(skin()-a).max()*1e3)); C.body().modifiers[C.BODY_MOD].show_viewport = True
s.hs_stockings.wear = True; s.hs_stockings.kind = 'KNEE'; a = S.on() is not None and S.on()['for'].startswith("('KNEE'"); bpy.ops.hsc.stockings(name='Fishnet'); b = s.hs_stockings.pattern == 'NET' and S.on()['for'].startswith("('TIGHTS'"); bpy.ops.hsc.stockings(name=''); ok('panel: values and buttons work', a and b and S.on() is None and not K._note[0])
v = '.'.join(map(str, bpy.app.version[:2])).replace('.', ''); f = HERE/f'reports/test_stockings_{v}.json'; f.parent.mkdir(exist_ok=True); n = sum(r['ok'] for r in R.values()); f.write_text(json.dumps(dict(blender=bpy.app.version_string, passed=n, of=len(R), results=R), indent=1, default=float)); print(f'{n} of {len(R)}')
