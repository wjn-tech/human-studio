"""The outfits by numbers: python tests/test_clothes.py [number of figures] [only these outfits] (Python with bpy). Uses HS_Character.blend and writes nothing into it.
Random figures from the range people really use, all outfits, poses and movements: does skin come through, do hard parts stay hard, does cloth keep its size, do loops close, does Blender show what the solver says."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'review'))
from bench import *                                                                        # noqa: E402,F403
from mathutils.bvhtree import BVHTree                                                      # noqa: E402

from clothes.fit import normals                                                            # noqa: E402
from clothes.materials import CLOTH                                                        # noqa: E402
from soft.blend import get                                                                 # noqa: E402

COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 14; N = {}; ALL = sys.argv[2:] or list(C.TITLES); rng = np.random.default_rng(9); norm = lambda a: np.linalg.norm(a, axis=-1)


def ok(name, x, **info): N[name] = dict(passed=bool(x), **info); print('ok  ' if x else 'FAIL', name, info, flush=True)


def now(name):
    """(carriers, mesh, skin before it steps back, finished skin, outward directions) as Blender shows them."""
    x = C.mesh_of(name).data
    if 'behind' in C.outfit(name).z:                                 # layers below other layers are left out: here they are counted too
        x.attributes['HC_Away'].data.foreach_set('value', np.zeros(len(x.vertices), np.float32)); x.update()
    dg = bpy.context.evaluated_depsgraph_get(); q = C.outfit(name); b = C.body().evaluated_get(dg).data; f = lambda k: (lambda a: (b.attributes[k].data.foreach_get('vector', a), a.reshape(-1, 3).astype(float))[1])(np.empty(len(b.vertices)*3, np.float32)); return get(C.points_of(name).evaluated_get(dg).data.vertices, 'co', 3).astype(float), get(C.mesh_of(name).evaluated_get(dg).data.vertices, 'co', 3).astype(float)[:q.m], f('HC_Skin'), get(b.vertices, 'co', 3).astype(float), f('HC_Normal')


def through(name, m, skin, n, step=5):
    """Share of the covered skin that lies outside the cloth now, by rays: outwards nothing is met any more, but a short way inwards there is the cloth."""
    q = C.outfit(name); t = BVHTree.FromPolygons(m.tolist(), q.tri.tolist()); i = np.flatnonzero((q.under[:q.spec['body']] > .02) & (q.under_by[:q.spec['body']] >= 0) & (q.under_to[:q.spec['body'], 0] == q.under_to[:q.spec['body'], 1]))[::step]; bad = 0
    for k in i:
        p, d = Vector(skin[k]), Vector(n[k])
        if t.ray_cast(p-d*.0005, d, .08)[0] is None and t.ray_cast(p, -d, .012)[0] is not None:
            bad += 1
    return bad/max(len(i), 1)


def rigid(name, x, mm=False):
    """How much hard parts were bent: largest change of a distance inside a part, without growing as a whole. As a share of the part or in millimetres."""
    q = C.outfit(name); r0 = q.z['at'].astype(float); most = 0.
    for c in range(int(q.cluster.max())+1):
        i = np.flatnonzero(q.cluster == c)
        if len(i) > 3:
            a, b = (norm(p[i][:, None]-p[i][None]) for p in (r0, x)); k = (a*b).sum()/(a*a).sum(); most = max(most, float(np.abs(b/k-a).max()/(.001 if mm else a.max())))
    return most


# ---- figures: sliders of body and tissue
FIG = [({}, {})]+[(dict(bust=float(rng.uniform(-.1, .85)), bust_lift=float(rng.uniform(-.6, .2)), body_fat=float(rng.uniform(-.5, .75)), body_muscle=float(rng.uniform(-.2, .7)), body_fat_place=float(rng.uniform(-.7, .4))), dict(waist=float(rng.uniform(-.4, .4)), pelvis_width=float(rng.uniform(-.3, .3)), glute_volume=float(rng.uniform(-.2, .5)), thigh_circ=float(rng.uniform(-.3, .4)))) for _ in range(COUNT-1)]
keys = lab.slider_values(s); FIG = [(t, {k: v for k, v in b.items() if k in keys}) for t, b in FIG]; far, least, wide, same = {n: [] for n in ALL}, {n: [] for n in ALL}, {n: [] for n in ALL}, 0.
for j, (t, b) in enumerate(FIG):
    wear(); figure(t, b)
    for n in ALL:
        dress(n)
        for p in (('Standing',) if j % 3 else ('Standing', 'Sitting')):
            P.play(s, p); bpy.context.view_layer.update(); W.pose(s, B, X, 'x'); C.rest(n, np.zeros((C.outfit(n).n, 3))); bpy.context.view_layer.update(); x, m, sk, fin, nn = now(n); q = C.outfit(n); k = (q.pair >= 0) & (q.pair < q.spec['body']) & (np.einsum('nk,nk->n', q.on_nodes.share, q.hold[q.on_nodes.index]) > .9); i = q.pair[k]; least[n] += [float(((m[k]-sk[i])*nn[i]).sum(1).min())] if p == 'Standing' else []; far[n].append(through(n, m, fin, nn)); wide[n].append(rigid(n, x))
    print('  figure', j+1, 'of', len(FIG), {k: round(v, 2) for k, v in {**t, **b}.items()}, 'skin through %', {n: round(100*far[n][-1], 2) for n in ALL}, flush=True)
ok('every outfit fits every figure: what lies on the body lies outside the skin', all(min(v) > .0005 for v in least.values()), figures=len(FIG), least_mm={n: round(min(v)*1e3, 2) for n, v in least.items()})
ok('no skin comes through where clothes cover it', max(np.mean(v) for v in far.values()) < .003 and max(max(v) for v in far.values()) < .02, mean_percent={n: round(100*float(np.mean(v)), 3) for n, v in far.items()}, worst_percent={n: round(100*max(v), 2) for n, v in far.items()})
ok('hard armor is never bent, on no figure', max(max(v) for v in wide.values()) < .004, most_percent={n: round(100*max(v), 3) for n, v in wide.items()})
# ---- movements, with the soft tissue below
wear(); figure(dict(bust=.38), {}); loops = {}
for n in ALL:
    dress(n); q = C.outfit(n); r = {}
    for a in ('Walk', 'Run', 'Jump'):
        t0 = time.time(); move(a); r[a] = dict(seconds=round(time.time()-t0, 1)); k = C.points_of(n).data.shape_keys.key_blocks; D = np.array([get(b.data, 'co', 3) for b in k]).astype(float); g_ = norm(np.diff(D, axis=0)); g_ = np.quantile(g_, .98, axis=1); r[a].update(end_fits=float(np.abs(D[-1]-D[0]).max()), seam=round(float(g_[-1]/g_.max()), 2)); bad, bent, st = [], [], []
        for f in range(1, V.LENGTH[a]+1, 6):
            s.frame_set(f); x, m, sk, fin, nn = now(n); bad.append(through(n, m, fin, nn, 7)); bent.append(rigid(n, x, True)); sol = next(z for o, _, z in C._kept['solver'] if o is q); e = sol.e; k = (sol.what == 0) & (sol.hold[e] < .5).any(1); st += [np.quantile(norm(x[e[k, 0]]-x[e[k, 1]])/np.maximum(sol.len[k], .0005), .98)] if k.any() else [1.]
        st = st or [1.]; r[a].update(through=round(100*max(bad), 2), bent=round(max(bent), 3), stretch=round(float(np.median(st)), 3), worst=round(float(max(st)), 2), swing_mm=round(float(np.quantile(np.ptp(D, 0).max(1), .98))*1e3))
    loops[n] = r; print('  ', n, r, flush=True)
f = lambda k: {n: {a: v[k] for a, v in r.items()} for n, r in loops.items()}
ok('walk, run, jump: no skin comes through', max(v['through'] for r in loops.values() for v in r.values()) < 2.5, worst_percent=f('through')); ok('the end of every movement goes over into its beginning like any other picture into the next', max(v['end_fits'] for r in loops.values() for v in r.values()) < 1e-6 and max(v['seam'] for r in loops.values() for v in r.values()) <= 1., step_against_largest=f('seam'))
ok('hard armor stays hard while she runs and jumps', max(v['bent'] for r in loops.values() for v in r.values()) < .15, mm=f('bent')); ok('hanging cloth keeps its size, 98 of 100 threads', all(v['stretch'] < 1.25 for r in loops.values() for v in r.values()), longer=f('stretch'), worst_picture=f('worst')); ok('fast enough', max(v['seconds'] for r in loops.values() for v in r.values()) < 60, seconds=f('seconds'), swing_mm=f('swing_mm'))
dress(None)
if sys.argv[2:]:                                                     # only a part: movements and figures, nothing else
    g = sum(v['passed'] for v in N.values()); print(f'{g} of {len(N)}'); sys.exit(0)
# ---- every cloth behaves in its own way
wear('qipao_armor'); q = C.outfit('qipao_armor'); move('Run'); D = np.array([get(b.data, 'co', 3) for b in C.points_of('qipao_armor').data.shape_keys.key_blocks]); a = np.ptp(D, 0).max(1)*1e3; K_ = q.spec['kinds']; by = {K_[k]: round(float(np.quantile(a[q.kind == k], .9)), 1) for k in np.unique(q.kind)}; ok('silk flies, leather stays on the body, metal moves only as a whole', by['brocade'] > 60 and by['leather'] < 12 and by['brocade'] > 5*by['leather'], swing_mm=by, kinds={k: CLOTH[k].soft for k in by})
q_ = s.hs_clothes; res = {}


def folds():
    """Percent of the links to the second neighbours that are clearly shorter than in the cut, and how far the cloth is blown back."""
    sol = C._kept['solver'][0][2]; e = sol.e; k = (sol.what == 1) & (sol.hold[e] < .5).any(1); a, y = [], []
    for f in range(1, 33, 4):
        s.frame_set(f); x = now('coat')[0]; a.append(np.mean(norm(x[e[k, 0]]-x[e[k, 1]])/sol.len[k] < .9)); y.append(x[sol.hold < .1, 1].mean())
    return round(100*float(np.mean(a)), 1), round(1e3*float(np.mean(y)))


wear('coat')
for k, v in (('usual', (1., 1.)), ('stiff', (2.2, 1.)), ('limp', (.3, 1.)), ('light', (1., .3)), ('heavy', (1., 4.))):
    q_.stiff, q_.heavy = v; move('Walk') if k == 'usual' else clothes('Walk'); res[k] = folds()
q_.stiff = q_.heavy = 1.; ok('stiff cloth folds less than limp cloth, light cloth is blown back more than heavy cloth', res['stiff'][0] < res['usual'][0] < res['limp'][0] and res['light'][1] > res['heavy'][1], folded_percent_and_place_mm=res)
q_.wind = 1.2; wear('coat'); P.play(s, 'Standing'); W.pose(s, B, X, 'x'); clothes(); k = C.points_of('coat').data.shape_keys; D = np.array([get(b.data, 'co', 3) for b in k.key_blocks]); ok('a breeze moves the coat at rest, as a loop', len(D) == 97 and np.ptp(D, 0).max() > .02 and np.abs(D[0]-D[-1]).max() < 1e-6, mm=round(float(np.ptp(D, 0).max())*1e3)); q_.wind = 0.
# ---- Blender shows what the solver works with
wear('rogue'); pose('Standing'); x, m, sk, fin, nn = now('rogue'); q = C.outfit('rogue'); fo = C.face(); e = fo.evaluated_get(bpy.context.evaluated_depsgraph_get()); h = get(e.data.vertices, 'co', 3)[:len(fo.data.vertices)].astype(float); M = np.array(e.matrix_world); g = q.on_skin(np.r_[sk, h@M[:3, :3].T+M[:3, 3]])+get(C.points_of('rogue').data.vertices, 'co', 3); ok('geometry nodes and the solver agree', np.abs(g-x).max() < 1e-4, mm=round(float(np.abs(g-x).max()*1e3), 4))
b = C.body(); before = get(b.data.vertices, 'co', 3).copy(); ok('soles stand on the floor', abs(m[:, 2].min()) < .006, mm=round(float(m[:, 2].min()*1e3), 1)); hood = next(k for k, p in enumerate(q.spec['pieces']) if p['name'] == 'hood'); ok('the hood hides the hair', bpy.data.collections['HAIR'].hide_viewport); C.piece('rogue', hood, False); ok('without the hood it is back', not bpy.data.collections['HAIR'].hide_viewport)
wear('knit', 'coat'); pose('Standing'); a, c = now('knit')[1], now('coat')[1]; t = BVHTree.FromPolygons(c.tolist(), C.outfit('coat').tri.tolist()); n_ = normals(a, C.outfit('knit').tri); i = np.arange(0, len(a), 3); out = np.mean([t.ray_cast(Vector(a[k]), Vector(-n_[k]), .010)[0] is not None and t.ray_cast(Vector(a[k]+n_[k]*.0005), Vector(n_[k]), .08)[0] is None for k in i]); ok('the coat goes over the knit dress', out < .03, dress_through_the_coat_percent=round(100*float(out), 2))
wear(); X.dressed(True); bpy.context.view_layer.update(); ok('undressed again: the body is untouched, sportswear on', np.array_equal(before, get(b.data.vertices, 'co', 3)) and get(b.data.attributes['HC_T'].data, 'value', 1).max() == 0 and len(b.data.vertices) == 43642 and C.outfit_heel() == 0 and not O[X.WEAR].hide_viewport)
size = {n: len(C.outfit(n).tri) for n in ALL}; ok('light enough for a game', max(size.values()) < 45000, triangles=size); g = sum(v['passed'] for v in N.values()); print(f'{g} of {len(N)}'); (HERE/'reports').mkdir(exist_ok=True); (HERE/f'reports/test_clothes_{bpy.app.version[0]}{bpy.app.version[1]}.json').write_text(json.dumps(dict(blender=bpy.app.version_string, passed=g, of=len(N), results=N, movements=loops), indent=1, default=float))
