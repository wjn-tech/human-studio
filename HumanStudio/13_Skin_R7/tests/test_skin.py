"""Tests of the skin. python tests/test_skin.py (Blender's Python module, 4.3 or 5.2). Reads the finished character file, changes nothing on disk but reports/test_skin_*.json."""
import hashlib
import json
import struct
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
from skin import bake as Q, blend as K, optics as P, values as V                           # noqa: E402

T0 = time.time(); R = {}


def test(f):
    try:
        x = f(); R[f.__doc__] = dict(ok=True, info=x); print('ok  ', f.__doc__, '' if x is None else x, flush=True)
    except Exception as e:
        R[f.__doc__] = dict(ok=False, info=f'{type(e).__name__}: {e}'[:300]); print('FAIL', f.__doc__, f'{type(e).__name__}: {e}'[:300], flush=True); traceback.print_exc()


def skin(t, b, w=0.): return P.lab(P.colour(P.melanin(t), P.blood(b), w))


@test
def _():
    """fair and deep skin lie where measured skin lies (CIE Lab)"""
    fair, deep = skin(.18, .27), skin(.80, .32); assert 58 < fair[0] < 78 and 6 < fair[1] < 18 and 8 < fair[2] < 24, fair; assert 22 < deep[0] < 48 and 4 < deep[1] < 18 and 4 < deep[2] < 26, deep; return dict(fair=fair.round(1).tolist(), deep=deep.round(1).tolist())


@test
def _():
    """more melanin is always darker, more blood is always redder on fair skin"""
    for w in (-1., 0., 1.):
        x = P.lab(P.table(w)); assert (np.diff(x[..., 0], axis=1) < 0).all(); assert (np.diff(x[:, :24, 1], axis=0) > 0).all(), w


@test
def _():
    """the redness of forehead, cheek, nose, chin and lip follows measured faces"""
    a = lambda b: skin(.18, b, -.2)[1]; lo, hi = a(.05), a(.62); assert lo < 11.3 < hi and lo < 16.9 < hi, (lo, hi); assert skin(.12, .62, -.8)[1] > 20; return [round(float(x), 1) for x in (lo, hi, skin(.12, .62, -.8)[1])]


@test
def _():
    """every ready look stays inside the limits, wrong values are dropped"""
    for n in V.LOOKS:
        d = V.look(n); assert V.check(d) == {k: (tuple(map(float, x)) if hasattr(x, '__len__') else float(x)) for k, x in d.items()}, n
    q = V.check(dict(tone=7, junk=3, blush=-1, iris=(2, -1, .5))); assert q == dict(tone=1., blush=0., iris=(1., 0., .5)); return len(V.LOOKS)


@test
def _():
    """500 random looks: valid, lips that can be seen, no blond brows on deep skin"""
    for s in range(500):
        d = V.chance(s); assert V.check(d) == V.check(V.check(d)) and set(d) == set(V.ALL); assert all(np.isclose(V.check(d)[k], d[k]).all() for k in d), s; assert d['tone'] < .4 or max(d['brow']) < .2, s
        assert V.chance(s) == d


F = ROOT/'11_Rig_R5/HS_Character.blend'; bpy.ops.wm.open_mainfile(filepath=str(F), use_scripts=False); O = bpy.data.objects; M = bpy.data.materials; S = bpy.context.scene


@test
def _():
    """no picture made from the reference photos is left in the character file"""
    bad = [i.name for i in bpy.data.images if i.name.startswith(K.GONE)]; assert not bad, bad; own = {hashlib.sha256(f.read_bytes()).hexdigest() for d in ('13_Skin_R7/data', '11_Rig_R5/data', '01_Face_R9', '11_Rig_R5') for f in (ROOT/d).rglob('*') if f.suffix in ('.png', '.jpg')}; used = {}
    def walk(t):
        for n in t.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                used[n.image.name] = n.image
            elif n.type == 'GROUP' and n.node_tree:
                walk(n.node_tree)
    for name in ('HS_Skin', 'HS_Skin_Body', 'HS_Lips', 'HS_Iris', 'HS_Sclera', 'HS_TearDuct', 'HS_EyeMakeup', *(f'HS_{a}_Face{k}' for a in ('Brows', 'Lashes') for k in range(1, 5))):
        walk(M[name].node_tree)
    for n, im in used.items():
        assert im.packed_file, n; assert hashlib.sha256(im.packed_file.data).hexdigest() in own, n
    return sorted(used)


def ev(name): return bpy.data.node_groups[K.GROUP].evaluated_get(bpy.context.evaluated_depsgraph_get()).nodes[name].outputs[0].default_value


@test
def _():
    """every value reaches the materials"""
    for k, v in V.ALL.items():
        x = (.31, .22, .13) if v[1] is None else v[1]+.37*(v[2]-v[1]); K.put({k: x}); bpy.context.view_layer.update(); y = ev(k); assert np.allclose(y[:3] if v[1] is None else y, x, atol=1e-5), (k, y)
    K.put(V.START); bpy.context.view_layer.update(); return len(V.ALL)


@test
def _():
    """laughing and anger bring blood to the cheeks, a calm face does not"""
    h = O['HS_FACE']; f = lambda **d: ([h.__setitem__(k, d.get(k, 0.)) for k in ('mouthSmileLeft', 'cheekSquintLeft', 'noseSneerLeft', 'browDownLeft')], h.update_tag(), bpy.context.view_layer.update(), float(ev('flush')))[-1]
    a, b, c = f(), f(mouthSmileLeft=.9, cheekSquintLeft=.8), f(noseSneerLeft=.6, browDownLeft=1.); assert a < 1e-6 and .1 < b < .6 and .2 < c < .6, (a, b, c); K.put(dict(feel=0.)); assert f(mouthSmileLeft=.9, cheekSquintLeft=.8) < 1e-6; K.put(V.START); f(); return [round(b, 2), round(c, 2)]


def flat(o, name):
    """A still copy as it is shown, without the display refinement."""
    for m in o.modifiers:
        if m.type == 'SUBSURF':
            m.show_viewport = False
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); me.transform(e.matrix_world); q = O.new(name, me); S.collection.objects.link(q); return q


face, body = flat(O['HS_Face'], 'TestHead'), flat(O[K.BODY], 'TestBody')


def per_point(o):
    c = Q.points(S, o); n = len(o.data.vertices); i = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', i); w = np.bincount(i, minlength=n); x = np.stack([np.bincount(i, c[:, k], minlength=n) for k in range(3)], 1)/np.maximum(w, 1)[:, None]; v = np.empty(n*3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3), x


@test
def _():
    """head and body have the same colour where they meet, on every skin"""
    t = np.empty(len(face.data.vertices), np.float32); face.data.attributes['HS_Neck'].data.foreach_get('value', t); ring = np.flatnonzero(t > .9999); out = {}
    for n in ('Porcelain', 'Soft glam', 'Sun kissed', 'Ebony', 'Sport'):
        K.put(V.look(n)); bpy.context.view_layer.update(); a, ca = per_point(face); b, cb = per_point(body); j = np.array([np.linalg.norm(b-p, axis=1).argmin() for p in a[ring]]); out[n] = round(float(np.linalg.norm(P.lab(ca[ring])-P.lab(cb[j]), axis=1).max()), 2)
    K.put(V.START); assert max(out.values()) < 2., out; return out


@test
def _():
    """every slider of the face changes the picture it should change"""
    size = 160; none = []; base = dict(V.look('Evening'), mark=.5, freckles=.4, flush=.3)
    def pics(slots, what): bpy.context.view_layer.update(); return {w: np.array(im.pixels[:]) for w, im in Q.pictures(S, face, slots, 'T', size, what, 1).items()}
    groups = {(0, 7): ('tone', 'warmth', 'rosy', 'regions', 'freckles', 'pores', 'shine', 'flush', 'blush', 'blush_colour', 'contour', 'glow', 'shadow', 'shadow_colour', 'liner', 'liner_colour', 'lipstick', 'lipstick_colour', 'gloss', 'mark', 'mark_x', 'mark_y', 'brow', 'lines'), (1,): ('veins',), (2, 3): ('iris', 'iris_inner', 'iris_ring', 'iris_light')}
    for slots, names in groups.items():
        what = ('Colour', 'Roughness', 'Normal') if 0 in slots else ('Colour',); K.put(base); a = pics(slots, what)
        for k in names:
            v = V.ALL[k]; now = base[k]; x = (.05, .3, .6) if v[1] is None else (v[1] if abs(now-v[1]) > abs(now-v[2]) else v[2]); K.put({**base, k: x}); w = ('Normal',) if k in ('pores', 'lines') else ('Roughness',) if k in ('shine', 'gloss') else ('Colour',); b = pics(slots, w); d = max(float(np.abs(a[q]-b[q]).max()) for q in w)
            if d < (.004 if w == ('Normal',) else .02):
                none.append((k, round(d, 4)))
    K.put(V.START); assert not none, none; return sum(len(x) for x in groups.values())


@test
def _():
    """a look goes to a file and comes back the same"""
    for s in range(40):
        d = V.check(V.chance(s)); assert V.check(json.loads(V.dumps(d))['values']) == d
    K.put(V.look('Evening')); a = K.get(); f = Path(tempfile.mkdtemp())/'a.json'; f.write_text(V.dumps(a)); K.put(V.START); K.put(json.loads(f.read_text())['values']); b = K.get(); assert all(np.allclose(a[k], b[k]) for k in a); K.put(V.START)


@test
def _():
    """fine structure is fixed to the skin: a raised arm keeps its pores"""
    t = M['HS_Skin_Body'].node_tree; bad = [n.name for n in t.nodes if n.type == 'NEW_GEOMETRY' and n.outputs['Position'].links]; assert not bad, bad; assert any(l.to_socket.name == 'Position M' and l.from_node.type == 'ATTRIBUTE' and l.from_node.attribute_name == 'HS_Skin_Rest' for l in t.links)


@test
def _():
    """light in the skin stops before the edge between the two meshes"""
    for n in ('HS_Skin', 'HS_Skin_Body'):
        x = [q for q in M[n].node_tree.nodes if q.type == 'GROUP' and q.node_tree.name == K.SURFACE]; assert x and all(q.inputs['Scatter'].links for q in x), n


@test
def _():
    """the colour tables are read the way that both render engines read right"""
    x = [n for n in bpy.data.node_groups[K.COLOUR].nodes if n.type == 'TEX_IMAGE']; assert len(x) == 2 and all(n.interpolation == 'Cubic' and n.extension == 'EXTEND' for n in x)


def glb(f):
    b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20+n])


@test
def _():
    """both exports carry pictures of the skin, brows, lashes and eye makeup"""
    out = {}
    for f in (ROOT/'11_Rig_R5/export/HS_Start_Figure_Walk.glb', ROOT/'12_Soft_R6/export/HS_Hourglass_Run.glb'):
        j = glb(f); im = {x['name'] for x in j['images']}; assert {'Face_Colour', 'Face_Normal', 'Face_Roughness', 'Body_Colour', 'EyeWhite_Colour', 'Iris_Colour'} <= im, im; m = {x['name']: x for x in j['meshes']}; assert {'Body', 'Head', 'Brows', 'Lashes', 'EyeMakeup'} <= set(m); t = m['Lashes'].get('extras', {}).get('targetNames', []); assert {'eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft'} <= set(t), t; assert not any('skin4' in x or 'skin8' in x for x in im); out[f.name] = round(f.stat().st_size/1e6, 1)
    return out


good = sum(x['ok'] for x in R.values()); v = '.'.join(map(str, bpy.app.version)); (HERE/'reports').mkdir(exist_ok=True); (HERE/f'reports/test_skin_{v}.json').write_text(json.dumps(dict(blender=v, passed=good, of=len(R), seconds=round(time.time()-T0), tests=R), indent=1, default=str)+'\n'); print(f'{good} of {len(R)} in {time.time()-T0:.0f} s, Blender {v}'); sys.stdout.flush()
if good < len(R):
    sys.exit(1)
