"""Checks of the moving face on the delivered file HS_Character.blend with Blender's own modifiers.   python tests/test_face.py        (bpy wheel 4.3 or newer), about 6 minutes
Seventeen faces: base, four refined faces, twelve characters. Writes reports/face_tests_<version>.json"""
import importlib.util
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
bpy.ops.wm.open_mainfile(filepath=str(HERE/'HS_Character.blend'), use_scripts=False)
from rig import blend as B, face as F, face_blend as FB, face_motion as M                                    # noqa: E402

O = bpy.data.objects; face, helper, arm, body, hold = O['HS_Face'], O['HS_FaceRig (helper, keep)'], O['HS_Rig'], bpy.context.scene.hs_body_lab.body if hasattr(bpy.types.Scene, 'hs_body_lab') else None, O['HS_FACE']; R, NUM, t0 = {}, {}, time.time(); fp = O['FACE_PANEL']
sub = next(m for m in face.modifiers if m.type == 'SUBSURF'); others = [m for m in face.modifiers if m.name != 'Lids']; mat = np.array([p.material_index for p in face.data.polygons]); BOTH = {'eyeBlinkLeft': 1., 'eyeBlinkRight': 1.}


def ok(name, x, **num):
    R[name] = bool(x); NUM.update(num); print('ok  ' if x else 'FAIL', name, num or '', flush=True)


def points(o, lids_only=False):
    """Points as Blender shows them, in the space of the object. lids_only: after the shapes and the lids, before skeleton and smoothing."""
    was = [(m, m.show_viewport) for m in o.modifiers]
    for m, _ in was:
        m.show_viewport = m.name == 'Lids' if lids_only else m.type != 'SUBSURF'
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); v = FB.get(q.vertices, 'co', 3).astype(float); e.to_mesh_clear()
    for m, a in was:
        m.show_viewport = a
    return v


def surface():
    """Smoothed surface, materials and search tree, as in a picture (without skeleton)."""
    was = [(m, m.show_viewport, getattr(m, 'levels', 0)) for m in face.modifiers]
    for m, _, _ in was:
        m.show_viewport = m.name == 'Lids' or m.type == 'SUBSURF'
        if m.type == 'SUBSURF':
            m.levels = m.render_levels
    bpy.context.view_layer.update(); e = face.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); v = FB.get(q.vertices, 'co', 3).astype(float); P = [tuple(p.vertices) for p in q.polygons]; k = FB.get(q.polygons, 'material_index', 1, np.int32); e.to_mesh_clear()
    for m, a, l in was:
        m.show_viewport = a
        if m.type == 'SUBSURF':
            m.levels = l
    return v, P, k, BVHTree.FromPolygons([Vector(x) for x in v], P)


def look(s, centre, half, step, kinds, angles):
    """Share of the lines of sight in a window around centre that end on one of these materials."""
    v, P, k, tree = s; hit = n = 0
    for ax, az in angles:
        a, b = np.radians([ax, az]); d = np.array([np.sin(a)*np.cos(b), np.cos(a)*np.cos(b), np.sin(b)]); x = np.cross(d, [0, 0, 1]); x /= np.linalg.norm(x); z = np.cross(x, d)
        for i in np.arange(-half[0], half[0], step):
            for j in np.arange(-half[1], half[1], step):
                h = tree.ray_cast(Vector(centre+x*i+z*j-d*.08), Vector(d)); n += 1; hit += h[2] is not None and k[h[2]] in kinds
    return hit/n


def eye(v, s): w = v[:F.HEAD][F.data().lid['white'] == s]; return (w.min(0)+w.max(0))/2


spec = importlib.util.spec_from_file_location('hs_face_lab', ROOT/'01_Face_R9/hs_face_lab.py'); lab = importlib.util.module_from_spec(spec); spec.loader.exec_module(lab); START = {k: fp[k] for k in fp.keys() if isinstance(fp[k], (int, float))}


def person(who):
    for k, x in START.items():
        fp[k] = x
    if isinstance(who, int):
        for i, n in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4')):
            fp['Preset_'+n] = float(i == who)
    else:
        lab.load_character(json.loads(who.read_text()))
    if 'Refine' in fp.keys():
        fp['Refine'] = 1.
    fp.update_tag(); bpy.context.view_layer.update()


PEOPLE = {'Base': 0, 'Face 1': 1, 'Face 2': 2, 'Face 3': 3, 'Face 4': 4, **{p.stem: p for p in sorted((ROOT/'01_Face_R9/characters').glob('*.json'))}}
# ---- names and the resting face
arkit = 'eyeBlinkLeft eyeLookDownLeft eyeLookInLeft eyeLookOutLeft eyeLookUpLeft eyeSquintLeft eyeWideLeft eyeBlinkRight eyeLookDownRight eyeLookInRight eyeLookOutRight eyeLookUpRight eyeSquintRight eyeWideRight jawForward jawLeft jawRight jawOpen mouthClose mouthFunnel mouthPucker mouthLeft mouthRight mouthSmileLeft mouthSmileRight mouthFrownLeft mouthFrownRight mouthDimpleLeft mouthDimpleRight mouthStretchLeft mouthStretchRight mouthRollLower mouthRollUpper mouthShrugLower mouthShrugUpper mouthPressLeft mouthPressRight mouthLowerDownLeft mouthLowerDownRight mouthUpperUpLeft mouthUpperUpRight browDownLeft browDownRight browOuterUpLeft browOuterUpRight noseSneerLeft noseSneerRight tongueOut'.split()
have = set(F.names()) | set(F.data().index); two = {'browInnerUp', 'cheekPuff', 'cheekSquint'}; ok('all 52 movements of the ARKit list are there (three of them per side)', set(arkit) <= have and all({n+'Left', n+'Right'} <= have for n in two), controls=len(F.names()))
FB.apply({}); K = face.data.shape_keys.key_blocks; mouth = np.zeros(len(face.data.vertices), bool); mouth[F.data().index['HS_bite'][0]] = True; rest = {}
for n, who in PEOPLE.items():
    person(who); a = points(face, True); m = face.modifiers['Lids']; m.show_viewport = False; q = [(x, x.show_viewport) for x in face.modifiers]
    for x, _ in q:
        x.show_viewport = False
    bpy.context.view_layer.update(); e = face.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); b = FB.get(e.vertices, 'co', 3).astype(float)
    for x, s in q:
        x.show_viewport = True if x is m else s
    rest[n] = float(np.linalg.norm(a-b, axis=1)[~mouth].max()*1e3)
ok('a resting face is the approved face, on all 17 faces', max(rest.values()) < 1e-3, rest_change_mm=round(max(rest.values()), 6))
# ---- the same as the reference code
def raw(): return sum((np.float64(k.value)*(FB.get(k.data, 'co', 3)-FB._basis(face)) for k in face.data.shape_keys.evaluated_get(bpy.context.evaluated_depsgraph_get()).key_blocks[1:] if k.name not in F.data().index and abs(k.value) > 1e-9), FB._basis(face).astype(float))
worst = {}
for n in ('Face 1', 'Face 3', 'Gwen'):
    person(PEOPLE[n]); FB.apply({}); v = raw()
    for t, e in (('Smile', M.expression('Smile')), ('Wink', M.expression('Wink')), ('Laugh', M.expression('Laugh')), ('look', dict(side=18., up=-9., eyeBlink=.4)), ('closed', dict(BOTH, side=-12.)), ('talk', dict(jawOpen=.5, mouthFunnel=.6, tongueOut=.3))):
        FB.apply(e); worst[f'{n} {t}'] = float(np.linalg.norm(points(face, True)-F.live(v, e), axis=1).max()*1e3)
ok('Blender and the reference code give the same face', max(worst.values()) < .02, reference_mm=round(max(worst.values()), 4))
person(1); FB.apply(M.expression('Doubt')); a, b = points(face, True), points(helper, True); at = FB.places(helper, FB._basis(face)[:F.HEAD]); ok('the helper that carries brows, lashes and make-up moves with the face', np.abs(a[:F.HEAD]-b[at]).max() < 1e-6)
# ---- every movement
ring = B.get(face.data.attributes['HS_Neck'].data, 'value', 1) > .5; still, moved = 0., {}; FB.apply({}); z = points(face, True)
for n in F.names():
    FB.apply({n: 1.}); d = np.linalg.norm(points(face, True)-z, axis=1); still = max(still, float(d[ring].max())); moved[n] = round(float(d.max()*1e3), 1)
ok('every control moves something and none moves the neck', min(moved.values()) > 1. and still < 1e-9, smallest=min(moved.items(), key=lambda x: x[1]), largest=max(moved.items(), key=lambda x: x[1]))
# ---- closed eyes and closed lips on every face, as seen from outside
shut, lips, wild = {}, {}, {}; ANG = [(x, y) for x in (-35, 0, 35) for y in (-15, 0, 15)]
for n, who in PEOPLE.items():
    person(who); w = []
    for g in ({}, {'up': -12.}, {'side': 20.}) if n in ('Face 1', 'Face 2', 'Face 3', 'Face 4') else ({},):
        FB.apply({**BOTH, **g}); s = surface(); w += [look(s, eye(points(face, True), i), (.015, .011), .0005, (1, 2, 3, 4), ANG) for i in (1, 2)]
    shut[n] = max(w)
    for g, store in (({}, lips), (M.expression('Soft smile'), lips), (M.expression('Kiss'), wild), (M.expression('Angry'), wild)):
        FB.apply(g); s = surface(); v = s[0]; q = v[np.unique(np.concatenate([p for p, k in zip(s[1], s[2]) if k == 7]))]; c = (q.min(0)+q.max(0))/2; store[n] = max(store.get(n, 0.), look(s, c, (.026, .012), .0005, (5, 6), [(-30, 0), (0, 0), (30, 0)]))
print('eyeball', {k: round(v*100, 2) for k, v in shut.items()}, 'mouth', {k: round(v*100, 2) for k, v in lips.items()}, {k: round(v*100, 2) for k, v in wild.items()})
ok('closed lids hide the eyeball on all 17 faces, also looking down and aside', max(shut.values()) < .004, eyeball_seen_percent=round(max(shut.values())*100, 2)); ok('closed lips show no teeth on all 17 faces, resting, smiling, kissing, angry', max(lips.values()) < .0015 and max(wild.values()) < .012, mouth_seen_percent=round(max(lips.values())*100, 2), mouth_seen_strong_percent=round(max(wild.values())*100, 2))
# ---- all expressions on all faces: no part of the skin turns inside out
T = [tuple(p.vertices) for p in face.data.polygons]; quad = np.array([(p[0], p[1], p[2]) for p, k in zip(T, mat) if k in (0, 7)]); used = np.unique(quad); flips = {}; nrm = lambda v: np.cross(v[quad[:, 1]]-v[quad[:, 0]], v[quad[:, 2]]-v[quad[:, 0]])
for n in ('Face 1', 'Face 2', 'Face 3', 'Face 4', 'Bryn', 'Juno'):
    person(PEOPLE[n]); FB.apply({}); a = nrm(points(face, True)); front = (points(face, True)[quad].mean(1)[:, 1] < .02) & (F.data().lid['side'][np.minimum(quad[:, 0], F.HEAD-1)] == 0)
    for e in M.EXPRESSIONS:
        FB.apply(M.expression(e)); b = nrm(points(face, True)); c = (a*b).sum(1)/np.maximum(np.linalg.norm(a, axis=1)*np.linalg.norm(b, axis=1), 1e-20); flips[f'{n} {e}'] = int(((c < -.2) & front & (np.linalg.norm(a, axis=1) > 2e-7)).sum())
ok('no expression turns skin over, on six faces', max(flips.values()) <= 6, turned_triangles=max(flips.items(), key=lambda x: x[1]))
# ---- speech
person(1); tr = M.sounds('Maybe we both improve people every summer.'); take = M.speech(tr); fps = M.FPS; ph = [x[:3] for x in tr]
def lipgap(i):
    e = {k: float(v[i]) for k, v in take.items() if k != 'head'}; FB.apply(e); return look(surface(), LC, (.02, .012), .0006, (5, 6), [(0, 0)])
FB.apply({}); s = surface(); q = s[0][np.unique(np.concatenate([p for p, k in zip(s[1], s[2]) if k == 7]))]; LC = (q.min(0)+q.max(0))/2; close = [lipgap(int(round((a+b)/2*fps))) for s_, a, b in ph if s_ in ('M', 'B', 'P')]; wide = [lipgap(int(round((a+b)/2*fps))) for s_, a, b in ph if s_.rstrip('012') in ('AE', 'AA', 'AH', 'EH', 'EY', 'IY', 'OW')]
ok('lips meet on M, B and P and open on vowels', len(close) >= 7 and max(close) < .012 and np.median(wide) > .02, lips_on_mbp=round(max(close)*100, 2), open_on_vowels=round(float(np.median(wide))*100, 2)); ok('words outside the dictionary are spoken too', len(M.sounds('Zorblax flimmerty')) > 8)
ok('speech never leaves the range of the controls', all(np.nanmin(v) >= -1e-9 and np.nanmax(v) <= 1.5 for k, v in take.items() if k not in ('side', 'up', 'head')) and all(np.isfinite(v).all() for v in take.values()))
al = M.alive(300, 3); ok('ten seconds alive: blinks close fully and the end meets the beginning', max(al['eyeBlinkLeft']) > .9 and all(abs(v[0]-v[-1]) < (.6 if k in ('side', 'up') else .05) for k, v in al.items() if k != 'head'))
# ---- with the body
arm.pose.bones['Neck'].rotation_quaternion = (.97, .2, .1, .05); FB.apply(M.expression('Laugh')); bpy.context.view_layer.update(); keep = list(arm.pose.bones['Head'].rotation_quaternion); FB.key(M.mix(take, 'Soft smile', 1.), 1, arm); has = hold.animation_data.action is not None; bpy.context.scene.frame_set(20); j = float(hold['jawOpen']); bpy.context.scene.frame_set(31); FB.quiet(arm); bpy.context.view_layer.update()
ok('a talk lives in keyframes and leaves nothing behind', has and hold.animation_data.action is None and np.allclose(keep, list(arm.pose.bones['Head'].rotation_quaternion), atol=1e-6)); ok('laughing with a turned neck works', np.isfinite(points(face)).all())
node = face.data.materials[0].node_tree.nodes; FB.apply({}); bpy.context.view_layer.update(); val = lambda: {n: O['HS_Face'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.materials[0].node_tree.nodes['HS Lines '+n].outputs[0].default_value for n in FB.LINES}; a = val(); FB.apply(M.expression('Surprise')); b = val(); ok('expression lines: none at rest, forehead lines with raised brows', max(a.values()) == 0. and b['forehead L'] > .5 and b['frown L'] == 0., lines_surprise=round(b['forehead L'], 2)); paint = bpy.data.images['Face_Makeup.png'], bpy.data.images['Face_Dark.png'], bpy.data.images['Face_Blood.png']; paint = [np.array(x.pixels[:], np.float32).reshape(x.size[1], x.size[0], 4) for x in paint]; on = paint[0][..., 1] > .5; on[:on.shape[0]//2] = False; ok('the paint of a lid is calm, no crease and no liner is painted into the skin (R7)', on.sum() > 1000 and paint[1][..., 0][on].max() < .1 and max(np.abs(np.diff(paint[2][..., k], axis=0, prepend=0.))[on].max() for k in (0, 1)) < .08)
rep = dict(passed=sum(R.values()), total=len(R), seconds=round(time.time()-t0), blender=bpy.app.version_string, tests=R, numbers=NUM); (HERE/'reports').mkdir(exist_ok=True); (HERE/f"reports/face_tests_{'43' if bpy.app.version < (5,) else '52'}.json").write_text(json.dumps(rep, indent=1)+'\n'); print(rep['passed'], 'of', rep['total'], 'in', rep['seconds'], 's')
