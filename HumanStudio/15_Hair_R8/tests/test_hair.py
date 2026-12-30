"""Tests of the hair: python tests/test_hair.py [short] [REPORT.json]   (bpy 4.3 or 5.2). Styles, how they lie on head, body and clothes, movement, sliders, light version, tab."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review'))
from hair_bench import *                                                                   # noqa: E402,F403
from hair_bench import C, H, K, O, V, W, bpy, clothes, comb, get, hair, look, move, np, pose, s, tab, wear, figure, lab      # noqa: E402
from mathutils.bvhtree import BVHTree                                                      # noqa: E402

short = 'short' in sys.argv; R, N, t0 = {}, {}, time.time()


def ok(name, x, **k): R[name] = dict(ok=bool(x), **k); print('ok  ' if x else 'FAIL', name, k, flush=True)


def world(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); W_ = np.array(e.matrix_world); return get(e.data.vertices, 'co', 3)@W_[:3, :3].T+W_[:3, 3], e.data


def strands(every=4): v, _ = world(O[H.VIEW]); return v[::2].reshape(-1, O[H.VIEW]['points'], 3)[::every]


def below(o, first=.2, deep=.002, reach=.05):
    """Share of the strand points that lie deeper than 2 mm below the surface of o, in percent."""
    q = strands(); q = q[:, int(first*q.shape[1]):].reshape(-1, 3); x, m = world(o); m.calc_loop_triangles(); t = get(m.loop_triangles, 'vertices', 3, np.int32); T_ = BVHTree.FromPolygons(x.tolist(), t.tolist()); q = q[::2]; n = 0
    for p in q.tolist():
        a, d, _, l = T_.find_nearest(p, reach)
        if a is not None and (np.array(p)-np.array(a))@np.array(d) < -deep:
            n += 1
    return round(100*n/len(q), 2)


def roots_off():
    """Distance of the first points of the strands from the place on the head where they belong, millimetres."""
    r = H.D.roots(); v, _ = world(H.face()); a = strands(1); i = np.arange(len(a)); p = np.einsum('nk,nka->na', r['share'][i], v[r['corner'][i].astype(int)]); return round(float(np.linalg.norm(a[:, 0]-p, axis=1).max()*1e3), 2)


def bounds(j): x = np.array(j.out)[:, :len(j.hair.rest)]; return np.linalg.norm(x, axis=3), np.linalg.norm(np.diff(np.concatenate([x, x[:1]]), axis=0), axis=3)*30


names = list(H.D.TITLES); ok('thirteen styles with pictures', len(names) == 13 and all((HERE/f'data/pictures/{n}.jpg').is_file() for n in names) and [k for k, _ in tab.STYLES] == names); ok('nothing of the first portrait hair is in the file', not any(o.name.startswith('HS_Hair_Face') for o in O) and 'HS_Hair' not in bpy.data.materials); pose('Standing')
for n in names if not short else names[::4]:
    hair(n); a = time.time(); j = comb(); d, _ = bounds(j); ok(f'{n}: standing it keeps its shape, on the skin, not in it', np.quantile(d, .9) < .006 and np.quantile(d, .99) < .025 and below(H.body()) < .5 and below(O['HS_Face'], .15) < 1.5 and roots_off() < 2.5, moved_90_mm=round(float(np.quantile(d, .9)*1e3), 1), moved_99_mm=round(float(np.quantile(d, .99)*1e3), 1), in_body=below(H.body()), in_head=below(O['HS_Face'], .15), roots_mm=roots_off(), seconds=round(time.time()-a, 1))
hair('waves')
for n in ('Model, fuller', 'Athletic curves', 'Hourglass', 'Full curves') if not short else ('Hourglass',):
    if n in [x[0] for x in W.LOOKS]:
        look(n); pose('Standing'); comb(); x = below(H.body()); ok(f'figure {n}: the hair lies on her', x < 1.5, in_body=x)
figure(); pose('Standing'); comb(); f = O['HS_FACE']; c = s.objects['HS_FIGURE']; k = next((k for k in c.keys() if 'ead' in k and isinstance(c[k], float)), None)
if k:
    z = c[k]; c[k] = z*1.06; c.update_tag(); bpy.context.view_layer.update(); x = roots_off(); ok('a bigger head: every strand goes along at once', x < 3, roots_mm=x); c[k] = z; c.update_tag(); bpy.context.view_layer.update()
for a in ('Walk', 'Run', 'Jump', 'Turn') if not short else ('Walk',):
    n = move(a); t = time.time(); j = comb(a); d, v = bounds(j); L = np.linalg.norm(np.diff(j.hair.x, axis=1), axis=2)/j.hair.L; ok(f'{a}: hair swings, stays whole, the loop closes', len(j.out) == n and .004 < np.quantile(d, .95) < .5 and v[-1].mean() < 2.2*v[:-1].mean() and np.quantile(L, .99) < 1.03 and d.max() < .75, far_95_cm=round(float(np.quantile(d, .95)*100), 1), farthest_cm=round(float(d.max()*100), 1), stretch_99=round(float(np.quantile(L, .99)), 3), seam=round(float(v[-1].mean()/v[:-1].mean()), 2), seconds=round(time.time()-t, 1))
    s.frame_set(n//2); ok(f'{a}: in the middle of it hair and body stay apart', below(H.body()) < 2.5, in_body=below(H.body())); s.frame_set(1)
pose('Standing'); comb()
for n in [k for k, _ in K.OUTFITS] if not short else ['coat']:
    wear(n); clothes()
    if n == 'rogue':
        ok('a hood hides the hair', bpy.data.collections['HAIR'].hide_render); continue
    a = time.time(); comb(); a = time.time()-a; x, y = below(O['HC '+n]), below(H.body()); ok(f'{n}: the hair lies on the clothes', x < 14 and y < 6, in_cloth=x, in_skin=y, seconds=round(a, 1))
wear(); ok('hood off: the hair is back', not bpy.data.collections['HAIR'].hide_render); pose('Standing')
q = s.hs_hair; tab.put(s, 'waves'); a = strands(); q.length = .5; tab.put(s, 'waves'); b = strands(); ok('length: half as long', a[..., 2].min()+.12 < b[..., 2].min(), lowest=[round(float(x[..., 2].min()), 3) for x in (a, b)]); q.length = 1.; q.volume = 1.; tab.put(s, 'waves'); b = strands(); ok('volume: more hair above the scalp', b[..., 2].max() > a[..., 2].max()+.008, top=[round(float(x[..., 2].max()), 3) for x in (a, b)]); q.volume = 0.; q.curls = 1.; tab.put(s, 'sleek'); b = strands(); f = lambda x: float(np.arccos(np.clip((H.unit(np.diff(x, axis=1))[:, 1:]*H.unit(np.diff(x, axis=1))[:, :-1]).sum(2), -1, 1)).sum(1).mean()); d = f(b); q.curls = 0.; tab.put(s, 'sleek'); e = f(strands()); ok('curls: straight hair curls', d > 3*e, turned=[round(x, 1) for x in (e, d)])
bpy.ops.hsh.colour(name='Copper'); N_ = H.material().node_tree.nodes; ok('colour: strands, ribbons, scalp and brows go along', all(abs(H.material(p).node_tree.nodes['Root'].outputs[0].default_value[0]-.16) < 1e-4 for p in (False, True)) and abs(q.root[0]-.16) < 1e-4 and O['HS_SKIN']['brow'][0] > .15 if 'brow' in O['HS_SKIN'] else True); bpy.ops.hsh.colour(name='Brown')
tab.put(s, 'ponytail', True); o = O[H.HAIR]; ok('all strands for pictures', len(o.data.curves) == H.FULL and o.hide_viewport and not o.hide_render and O[H.VIEW].hide_render and H.BAND in O, strands=len(o.data.curves), points=len(o.data.points))
for l, most in enumerate((32000, 11000, 4500)):
    o = H.light(s, l); v, m = world(o); ok(f'light version {l}', o['triangles'] < most and len(m.uv_layers) == 1 and np.isfinite(v).all() and O[H.HAIR].hide_render and O[H.VIEW].hide_viewport, triangles=o['triangles'])
H.show_light(False); ok('back to strands', H.LIGHT not in O and not O[H.HAIR].hide_render); bpy.ops.hsh.wear(name=''); ok('no hair: nothing is left', not any(o.name.startswith('HS_Hair') for o in O)); bpy.ops.hsh.wear(name='bob'); ok('and a bob', tab.on() == 'bob')
n = sum(r['ok'] for r in R.values()); print(f'{n} of {len(R)} in {time.time()-t0:.0f} s'); f = next((a for a in sys.argv[1:] if a.endswith('.json')), None)
if f:
    Path(f).write_text(json.dumps(dict(blender=bpy.app.version_string, passed=n, of=len(R), seconds=round(time.time()-t0), results=R), indent=1))
