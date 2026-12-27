"""Scripted test of the Tissue Lab add-on. Never saves the file.
    blender -b Female_Integrated_Master_V2.blend --python-exit-code 1 --python tests/test_tissue_lab_blender.py -- report.json"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path
import bpy
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT/'blender'))
import hs_tissue_lab as T                                                                   # noqa: E402
R = {}; sc = bpy.context.scene


def ok(name, cond, note=''):
    R[name] = bool(cond); print(('ok   ' if cond else 'FAIL ')+name, note)


tmp = Path(tempfile.mkdtemp())/'08_R4_Tissue'; shutil.copytree(ROOT/'data', tmp/'data', ignore=shutil.ignore_patterns('edits')); (tmp/'runtime').mkdir()
T.register(); q = sc.hs_tissue_r4; first = lambda t: T.set_values(sc, {'model_figure': 0., **t})      # this test starts from the first body, the master itself
ok('panel and state registered', hasattr(bpy.types, 'HSTL_PT_main') and q.fat_abdomen == 0)
q.fat_abdomen = .3; ok('slider before connecting gives a hint, not an error', 'Connect' in q.status); q.fat_abdomen = 0
body = next(o for o in sc.objects if o.name.startswith('Body Canonical')); co = lambda: np.array([v.co[:] for v in body.data.vertices], np.float32)
def coords(o):
    a = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
rest = coords(body).copy(); others = {o.name: coords(o).copy() for o in sc.objects if o.type == 'MESH' and o != body}; uv = np.empty(len(body.data.loops)*2, np.float32); body.data.uv_layers.active.data.foreach_get('uv', uv)
loops = np.array([l.vertex_index for l in body.data.loops]); attrs = [a.name for a in body.data.attributes]; groups = [g.name for g in body.vertex_groups]; ocol = {o.name: ([a.name for a in o.data.attributes], o.data.color_attributes.active_color_name) for o in sc.objects if o.type == 'MESH' and o != body}; mats = [m.name for m in body.data.materials]
core = ROOT.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
bpy.ops.hs_tissue_r4.connect(); lab, model = T.linked(sc); ok('connect starts Body Lab and matches the data', T.linked(sc) is not None and 'Connected' in q.status, q.status)
ok('connecting changes nothing, and the panel says that the master is the first body', np.array_equal(coords(body), rest) and q.model_figure == 0.)
worst = 0; t0 = time.time(); n = 0
for k in T.BASES:
    for a in (-1., .5, T.TOP[k]):
        setattr(q, k, a); v, _ = model.deform({}, {k: float(getattr(q, k))}); worst = max(worst, float(np.abs(coords(body)-v.astype(np.float32)).max())); n += 1
    setattr(q, k, 0.)
ms = (time.time()-t0)/(n*2)*1e3; ok('every slider writes exactly the engine result', worst == 0., f'{ms:.0f} ms per change incl. check'); ok('sliders back to zero restore the master bit for bit', np.array_equal(coords(body), rest))
q.split = True; q.fat_thigh_l = 1.; d = np.linalg.norm(coords(body)-rest, axis=1); ok('left offset moves only the left thigh', d[rest[:, 0] < 0].max() == 0 and d[rest[:, 0] > 0].max() > .008)
q.fat_thigh = 1.6; a = T.values(sc); q.muscle_calf = .6; q.muscle_calf_r = 1.; c = T.values(sc); ok('shared plus offset is held inside the range', abs(a['fat_thigh']+a['fat_thigh_l']-2) < 1e-4 and abs(c['muscle_calf']+c['muscle_calf_r']-1) < 1e-4); first({}); q.split = False
slots = lambda: {o.name: [(s.link, s.material.name if s.material else '') for s in o.material_slots] for o in sc.objects}; slot0 = slots(); on = lambda: all(s.material.name == T.LINES for s in body.material_slots); names0 = {m.name for m in bpy.data.materials}, {i.name for i in bpy.data.images}
q.muscle_abdominal = .8; q.definition = .6; at = body.data.attributes.get(T.WEIGHT); w = np.empty(len(rest), np.float32); at.data.foreach_get('value', w) if at else None; want = model.data.detail_weight({'muscle_abdominal': float(q.muscle_abdominal), 'definition': float(q.definition)}).astype(np.float32)
ok('Definition shows the lines in a view of its own', at is not None and np.array_equal(w, want) and on() and [m.name for m in body.data.materials] == mats and bpy.data.images[T.LINES].source == 'TILED')
q.muscle_abdominal = 0.; ok('Definition moves no vertex', np.array_equal(coords(body), rest)); T.show_map(sc, 'ALL_MUSCLES'); ok('data colours take over from the lines', slots() == slot0 and T.VIEW in body.data.color_attributes); bpy.ops.hs_tissue_r4.hide(); ok('Hide brings the lines back', on() and T.VIEW not in body.data.color_attributes)
q.lines = False; ok('the eye switches the lines off', slots() == slot0); q.lines = True; q.definition = 0.
ok('Definition at zero leaves nothing behind', slots() == slot0 and T.SLOTS not in body and [a.name for a in body.data.attributes] == attrs and ({m.name for m in bpy.data.materials}, {i.name for i in bpy.data.images}) == names0)
ok('the chest repair is part of the body now, its switch is gone', not hasattr(q, 'repair') and 'repair_master' not in model.data.controls)
for i, name, p in T.PRESETS:
    q.fat_thigh = .2; bpy.ops.hs_tissue_r4.preset(which=i); ok(f'preset {name}', all(abs(getattr(q, k)-p.get(k, 0)) < 1e-6 for k in [*T.BASES, *(k for k, _, _ in T.MAIN), 'definition']) and np.array_equal(coords(body), model.deform({}, T.values(sc))[0].astype(np.float32)))
bpy.ops.hs_tissue_r4.preset(which='FULL'); a = coords(body).copy(); T.set_values(sc, {**{k: .3 for k, _ in T.MUSCLES}, **{k: 1. for k, _ in T.FATS}}); ok('the main sliders give the same body as all single sliders', np.abs(coords(body)-a).max() < 1e-7)
first({}); worst = 0.
for k, _, _ in T.MAIN:
    for a in (-1., .5, 1.):
        q.body_fat = .4; q.body_muscle = .3; setattr(q, k, a); worst = max(worst, float(np.abs(coords(body)-model.deform({}, T.values(sc))[0].astype(np.float32)).max()))
    first({})
ok('main sliders write exactly the engine result', worst == 0 and np.array_equal(coords(body), rest))
q.fat_abdomen = 2.; a = coords(body).copy(); q.linked = False; b2 = coords(body).copy(); v = model.deform({}, {'fat_abdomen': 2., 'plain': 1.})[0].astype(np.float32); ok('the switch gives the plain addition of R4.3', np.array_equal(b2, v) and np.abs(a-b2).max() > 1e-4); q.linked = True; ok('switch back on restores', np.array_equal(coords(body), a)); first({}); q.linked = False; ok('the switch alone changes nothing', np.array_equal(coords(body), rest) and not T.values(sc)); q.linked = True
first({}); q.linked = True; sc.hs_body_lab.rib_depth = .8; S = lab.slider_values(sc); bare = model.body.deform(S)[0].astype(np.float32); q.edges = 'ALL'; every = coords(body).copy(); q.edges = 'OFF'; off = coords(body).copy(); q.body_fat = 1.; e = {}
for k in ('OFF', 'USED', 'ALL'):
    q.edges = k; e[k] = coords(body).copy()
ok('Smooth: off leaves the bare body alone, everywhere fairs it, and fat fairs it by itself', np.array_equal(off, bare) and .004 < np.linalg.norm(every-bare, axis=1).max() < .009 and np.array_equal(e['OFF'], model.deform(S, {'body_fat': 1., 'edges': -1.})[0].astype(np.float32)) and np.array_equal(e['USED'], e['ALL']) and np.abs(e['USED']-e['OFF']).max() > .003)
bpy.ops.hs_body_lab.reset(); first({}); q.edges = 'ALL'; a = np.array_equal(coords(body), rest); q.edges = 'USED'; ok('the default body stays the master with every setting of Smooth', a and np.array_equal(coords(body), rest))
first({}); q.body_fat = 1.4; a = coords(body).copy(); q.follow = False; b = coords(body).copy(); q.follow = True; q.breast_size = .7; c_ = coords(body).copy(); f32 = lambda t: model.deform({}, t)[0].astype(np.float32); F_ = {'body_fat': float(q.body_fat)}; Z_ = float(q.breast_size)
ok('breasts follow body fat, stay as in R4.5 when switched off, and have their own size', np.array_equal(a, f32(F_)) and np.array_equal(b, f32({**F_, 'breast_fixed': 1.})) and np.array_equal(c_, f32({**F_, 'breast_size': Z_})) and np.abs(a-b).max() > .01 and np.abs(c_-a).max() > .005)
bpy.ops.hs_tissue_r4.reset(which='MAIN'); ok('the reset under Build also resets the breast size', q.breast_size == 0 and np.array_equal(coords(body), rest))
kg = lambda: model.composition(lab.slider_values(sc), T.values(sc))['weight_kg']
q.body_fat = .8; w0 = kg(); q.keep = True; q.body_muscle = .8; f1 = q.body_fat; w1 = kg(); q.body_fat_place = -.7; w2 = kg(); ok('Keep the weight: fat gives way to muscle', f1 < .5 and max(abs(w1-w0), abs(w2-w0)) < .05, f'{w0:.2f} {w1:.2f} {w2:.2f} kg, fat {f1:.2f}')
bpy.ops.hs_tissue_r4.preset(which='APPLE'); ok('a build keeps the weight too', q.keep and abs(kg()-w0) < .05 and abs(q.body_fat_place-.9) < 1e-6); q.keep = False; first({'body_fat': -1.}); q.keep = True; q.body_muscle = 1.; ok('the end of the range is reported', 'End of the fat range' in q.status, q.status)
bpy.ops.hs_tissue_r4.preset(which='FIRST'); ok('First body also ends Keep the weight and restores the master', not q.keep and np.array_equal(coords(body), rest))
bpy.ops.hs_tissue_r4.preset(which='HEAVY'); m, c = T.readout(sc); ok('readout gives girths, mass and weight', c['fat_kg'] > 15 and 'Waist' in q.sizes and q.mass.split('|')[2] == f"{c['weight_kg']:.1f}", q.sizes+' '+q.mass)
q.fat_abdomen = .3; q.muscle_deltoid = .4; bpy.ops.hs_tissue_r4.reset(which='FAT'); a = q.fat_abdomen == 0 and abs(q.muscle_deltoid-.4) < 1e-6 and abs(q.body_fat-1.6) < 1e-6; bpy.ops.hs_tissue_r4.reset(which='MAIN'); ok('each small arrow resets only its own part', a and q.body_fat == 0 and q.body_muscle == 0 and abs(q.muscle_deltoid-.4) < 1e-6); bpy.ops.hs_tissue_r4.reset(which='ALL'); ok('reset all gives the model figure, the first body gives the master', q.model_figure == 1. and np.array_equal(coords(body), model.deform({}, {'model_figure': 1.})[0].astype(np.float32))); first({}); ok('first body is the master bit for bit', np.array_equal(coords(body), rest))
ok('the panel shows every control of the data', set(T.BASES) | {k for k, _, _, _ in T.BUST} == set(model.data.bases('muscle', 'fat', 'breast')) and {k for k, _, _ in T.MAIN} == set(model.data.bases('main_muscle', 'main_fat')))
q.fat_abdomen = .7; sc.hs_body_lab.height = .5; sc.hs_body_lab.waist = -.6; v, dz = model.deform(lab.slider_values(sc), {'fat_abdomen': float(q.fat_abdomen)}); ok('Body Lab slider keeps the tissue shape', np.abs(coords(body)-v.astype(np.float32)).max() == 0)
sc.hs_body_lab.waist = 0.; bpy.context.view_layer.update(); head = sc.objects[lab._runtime(sc)[1]['head_name']]; ok('head follows the body height', abs(head.matrix_world[2][3]-dz) < 1e-5)
sc.hs_body_lab.size_param = 'waist'; sc.hs_body_lab.target_cm = 64.; r = bpy.ops.hs_body_lab.solve(); got = model.measure(lab.slider_values(sc))['waist_circ']*100; ok('Body Lab waist target is solved on the body with fat', r == {'FINISHED'} and abs(got-64) < .05, f'{got:.2f} cm')
bpy.ops.hs_body_lab.reset(); q.fat_abdomen = 0.; ok('both back to zero restore the master', np.array_equal(coords(body), rest))
shown = 0
for g, _, _ in T.GROUPS:
    q.group = g
    for it in T.field_items(q, None):
        q.field = it[0]
        for s in ('BOTH', 'L', 'R'):
            q.side = s
            if T.field_names(sc):
                bpy.ops.hs_tissue_r4.show(which=''); shown += 1
for i, _ in T.MAPS:
    bpy.ops.hs_tissue_r4.show(which=i); shown += 1
ok('every field and map can be shown', shown > 250 and T.VIEW in body.data.color_attributes, f'{shown} views'); bpy.ops.hs_tissue_r4.hide(); ok('hide removes the colours', [a.name for a in body.data.attributes] == attrs and all(([a.name for a in sc.objects[n].data.attributes], sc.objects[n].data.color_attributes.active_color_name) == c for n, c in ocol.items()))
# painting works on a copy of the data so that the project files stay clean
q.folder = str(tmp); T._data.clear(); key = str(lab.core_root(sc)); lab._MODELS[key] = (model.body,)+tuple(lab._MODELS[key][1:]); bpy.ops.hs_tissue_r4.connect(); lab, model = T.linked(sc); D = model.data
q.group = 'fat'; q.field = 'abdomen_lower'; q.side = 'BOTH'
try:
    r = bpy.ops.hs_tissue_r4.paint()
except RuntimeError:
    r = {'CANCELLED'}
ok('painting asks for one side', r == {'CANCELLED'}); q.side = 'L'; bpy.ops.hs_tissue_r4.paint(); g = body.vertex_groups.get(T.PAINT+'fat__abdomen_lower_L'); ok('field opens as weight map', g is not None and q.painting)
old = D.fields['fat__abdomen_lower_L'].copy(); oldr = D.fields['fat__abdomen_lower_R'].copy(); s = np.flatnonzero((rest[:, 0] > .02) & (rest[:, 0] < .05) & (abs(rest[:, 2]-1.03) < .015) & (rest[:, 1] < -.03)); g.add(s.tolist(), .25, 'REPLACE'); bpy.ops.hs_tissue_r4.keep()
new, newr = D.fields['fat__abdomen_lower_L'], D.fields['fat__abdomen_lower_R']; keep = np.setdiff1d(np.arange(len(old)), s); ok('painted values are saved, the rest is untouched', np.allclose(new[s], .25, atol=1e-6) and np.array_equal(new[keep], old[keep]), f'{len(s)} vertices')
a = np.abs(newr-oldr) > 1e-4; ok('painting is copied to the other side', a.sum() > .4*len(s) and np.linalg.norm(rest[a].mean(0)*[-1, 1, 1]-rest[s].mean(0)) < .008 and [g.name for g in body.vertex_groups] == groups, f'{(np.abs(newr-oldr) > 1e-4).sum()} vertices'); fresh = T.layer.TissueData(tmp/'data'); ok('edit survives a reload', np.array_equal(fresh.fields['fat__abdomen_lower_L'], new) and set(fresh.edited) == {'fat__abdomen_lower_L', 'fat__abdomen_lower_R'})
D.save_edit('fat__abdomen_lower_L', None); D.save_edit('fat__abdomen_lower_R', None); ok('dropping the edit returns the built field', np.array_equal(D.fields['fat__abdomen_lower_L'], old))
bpy.ops.hs_tissue_r4.paint(); bpy.ops.hs_tissue_r4.discard(); ok('discard leaves nothing behind', [g.name for g in body.vertex_groups] == groups and not q.painting)
r = bpy.ops.hs_tissue_r4.export(); a = (tmp/'runtime/bundle/tissue-shapes.bin').read_bytes(); ok('export writes the same runtime files as the command line', r == {'FINISHED'} and a == (ROOT/'runtime/bundle/tissue-shapes.bin').read_bytes() and all((tmp/'runtime/bundle'/f).read_bytes() == (ROOT/'runtime/bundle'/f).read_bytes() for f in ('tissue-detail.bin', 'tissue-coupling.bin', 'tissue-correctives.bin', 'tissue-breast.bin', 'tissue-bundle.json', 'detail/Definition_Height_R4_2.1001.png')))
bpy.ops.hs_tissue_r4.hide(); first({}); bpy.context.view_layer.update(); u2 = np.empty_like(uv); body.data.uv_layers.active.data.foreach_get('uv', u2)
ok('UV, faces, materials and all other objects are unchanged', np.array_equal(uv, u2) and np.array_equal(loops, [l.vertex_index for l in body.data.loops]) and mats == [m.name for m in body.data.materials] and all(np.array_equal(coords(sc.objects[n]), a) for n, a in others.items()))
# the model figure moves hands and feet, so the nails have to come along, and the engine has to know the sliders before Body Lab writes
def off():
    b = coords(body).astype(float)-model.base; world = lambda o: coords(o).astype(float)@np.array(o.matrix_world)[:3, :3].T+np.array(o.matrix_world)[:3, 3]
    return max(np.linalg.norm(world(sc.objects[n])-(r0+(b[t0]*m0[..., None]).sum(1)), axis=1).max() for n, (t0, m0, r0) in lab._runtime(sc)[3].items())


first({}); w = []
for a in (.5, 1., 0., 1.):
    q.model_figure = a; w.append(off())
T.set_values(sc, {'body_fat': .5}); w.append(off()); first({}); w.append(off()); ok('nails follow the model figure', max(w) < 1e-6 and np.array_equal(coords(body), rest), f'{max(w)*1e3:.4f} mm')
bpy.ops.hs_tissue_r4.reset(which='MAIN'); a = q.model_figure == 0.; bpy.ops.hs_tissue_r4.reset(which='ALL'); ok('the small arrow keeps the first body, Reset all goes to the model figure, where characters start', a and q.model_figure == 1.)
q.body_fat = .8; T._data.clear(); model.tissue = {}; T.need(sc); sc.hs_body_lab.height = .4; ok('a proportion slider right after opening keeps tissue and model figure', np.array_equal(coords(body), model.deform(lab.slider_values(sc), T.values(sc))[0].astype(np.float32)) and off() < 1e-6)
sc.hs_body_lab.height = 0.; T._busy.add(sc.name_full); q.body_fat = 0.; T._busy.discard(sc.name_full); T._undone(); ok('undo tells the engine the sliders that came back', T._undone in bpy.app.handlers.undo_post and T._undone in bpy.app.handlers.redo_post and model.tissue == T.values(sc) == {'model_figure': 1.})
first({}); q.property_unset('model_figure'); T._data.clear(); T.need(sc); a = q.model_figure; T.set_values(sc, {}); q.property_unset('model_figure'); T._data.clear(); T.need(sc); ok('an older file keeps the figure it shows', a == 0. and q.model_figure == 1. and q.is_property_set('model_figure')); first({})
T.unregister(); ok('disabling returns Body Lab to its own engine', type(lab._runtime(sc)[0]).__name__ == 'Model' and not hasattr(bpy.types.Scene, 'hs_tissue_r4')); shutil.rmtree(tmp.parent)
rep = dict(blender=bpy.app.version_string, passed=sum(R.values()), total=len(R), ms_per_slider_change=round(ms, 1), tests=R)
if '--' in sys.argv and len(sys.argv) > sys.argv.index('--')+1:
    Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(rep, indent=1)+'\n')
print(rep['passed'], 'of', rep['total'], 'in Blender', rep['blender'])
if not all(R.values()):
    raise SystemExit(1)
