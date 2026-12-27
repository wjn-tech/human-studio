# SPDX-License-Identifier: GPL-2.0-or-later
"""Human Studio Tissue Lab R4.5b: look at, paint and test the tissue data of the frozen body.

Works together with Body Lab: the body sliders and the tissue sliders act on the same mesh. Only vertex positions are written.
Vertex order, faces, UVs and materials stay as they are, and all sliders at zero give the approved master back exactly."""
bl_info = {"name": "Human Studio Tissue Lab R4", "author": "Human Studio", "version": (4, 8, 0), "blender": (4, 3, 0),
           "location": "3D View > Sidebar (N) > Human Studio > Tissue Lab R4", "description": "Muscle, fat and tissue data of the Human Studio body", "category": "3D View"}
import importlib.util
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty

HERE = Path(__file__).resolve().parent


def _part(name):
    """The numeric code: bundled in the installed zip, or taken from the project's tissue folder."""
    full = f'{__name__}.{name}'
    if full in sys.modules:
        return sys.modules[full]
    f = next(p for p in (HERE/f'{name}.py', HERE.parents[1]/'tissue'/f'{name}.py') if p.is_file())
    s = importlib.util.spec_from_file_location(full, f); m = importlib.util.module_from_spec(s); sys.modules[full] = m; s.loader.exec_module(m); return m


layer = _part('layer')
MUSCLES = [('muscle_trapezius', 'Neck and trapezius'), ('muscle_deltoid', 'Shoulder'), ('muscle_biceps', 'Upper arm, front'), ('muscle_triceps', 'Upper arm, back'), ('muscle_forearm', 'Forearm'),
           ('muscle_chest', 'Chest'), ('muscle_abdominal', 'Abdominals'), ('muscle_upper_back', 'Upper back'), ('muscle_lats', 'Side of the back'), ('muscle_lower_back', 'Lower back'),
           ('muscle_gluteal', 'Glutes'), ('muscle_quadriceps', 'Thigh, front'), ('muscle_hamstrings', 'Thigh, back'), ('muscle_adductors', 'Thigh, inside'), ('muscle_calf', 'Calf'), ('muscle_shin', 'Shin')]
FATS = [('fat_chest', 'Chest and breast'), ('fat_back', 'Back'), ('fat_upper_arm', 'Upper arm'), ('fat_forearm', 'Forearm'), ('fat_abdomen', 'Belly and waist'), ('fat_gluteal', 'Buttocks'), ('fat_thigh', 'Thigh'), ('fat_lower_leg', 'Lower leg')]
TOP = {k: 2. if k.startswith('fat') else 1. for k, _ in MUSCLES+FATS}            # fat goes on to the heavier figure
TOP['breast_size'] = 1.; BASES = [k for k, _ in MUSCLES+FATS]+['breast_size']
BUST = [('bust', 'Fuller bust', 0., 'Grows round, natural breasts, up to about 1000 cc on each side. Zero is the approved breast'), ('bust_lift', 'Lift', -1., 'Left: hangs softly. Right: lifted, as in a bra'), ('bust_close', 'Closer together', 0., 'Pushed to the middle, as in a push-up')]
MAIN = [('body_muscle', 'Muscle', 'All muscles together'), ('body_muscle_place', 'Legs  /  upper body', 'Where the muscle sits. Left: legs and glutes. Right: shoulders, arms, chest and back. The total stays about the same'),
        ('body_fat', 'Body fat', 'All fat areas together. Above 1 the figure gets heavy'), ('body_fat_place', 'Hips  /  belly', 'Where the fat sits. Left: hips and legs. Right: belly, back and chest. The total stays about the same')]
_mix = lambda m, f, d=0., mp=0., fp=0.: dict(body_muscle=m, body_fat=f, definition=d, body_muscle_place=mp, body_fat_place=fp)
PRESETS = [('MODEL', 'Model (start)', {}), ('FIRST', 'First body', dict(model_figure=0.)), ('SLIM', 'Slim', _mix(-.3, -.7)), ('ATHLETIC', 'Athletic', _mix(.45, -.3, .25)), ('STRONG', 'Strong', _mix(.8, -.2, .5)), ('MUSCULAR', 'Muscular', _mix(1., -.6, .9)),
           ('POWER', 'Powerful', _mix(.9, 1.2)), ('SOFT', 'Soft', _mix(0., .5)), ('FULL', 'Full', _mix(.3, 1.)), ('HEAVY', 'Heavy', _mix(.3, 1.6)),
           ('PEAR', 'Pear', _mix(.15, 1.1, 0., 0., -.9)), ('APPLE', 'Apple', _mix(.15, 1.2, 0., 0., .9)), ('SWIMMER', 'Swimmer', _mix(.6, -.1, .3, .7))]
GROUPS = [('tissue', 'Tissue properties', 'Bone, muscle and fat influence, attachment, mobility, thickness, stiffness, damping'), ('region', 'Body regions', 'The anatomical regions and joints'), ('muscle', 'Single muscles', 'Every muscle outline'),
          ('fat', 'Fat areas', 'Where fat builds up'), ('volume', 'Volume groups', 'Which vertices keep volume together'), ('collision', 'Contact', 'Where skin can touch skin'), ('compression', 'Pressure areas', 'Seat, straps, bands, sole, palm')]
MAPS = [('COVER', 'Neutral, covered'), ('ALL_MUSCLES', 'All muscles, coloured'), ('ALL_FAT', 'All fat areas, coloured'), ('ALL_VOLUMES', 'All volume groups, coloured'), ('ALL_BONES', 'Nearest bone, coloured')]
VIEW, PAINT, STORE, KEEP, BRUSH = 'HS_Tissue_View', 'HS paint: ', '_hs_r4_shading', '_hs_r4_color', '_hs_r4_brush'
LINES, WEIGHT, COVERED, SLOTS, LIGHT = 'HS Tissue Lab | definition view', 'HS_Definition', '_hs_r4_cover', '_hs_r4_slots', '_hs_r4_light'
STOPS = np.array([[.10, .16, .29], [.20, .30, .57], [.08, .62, .64], [.65, .78, .34], [.99, .89, .38]])
_data, _busy, _items, _rest, _timer = {}, set(), {}, {}, [False]


# ---- connection ---------------------------------------------------------------------------------------------------------
def body_lab():
    for n, m in tuple(sys.modules.items()):
        if n.rsplit('.', 1)[-1] == 'body_lab' and callable(getattr(m, '_apply_geometry', None)) and callable(getattr(m, '_runtime', None)):
            return m
    return None


def project_folder(scene):
    """The 08_R4_Tissue folder: chosen by hand, next to the .blend, or around this add-on."""
    s = scene.hs_tissue_r4.folder; base = Path(bpy.path.abspath('//')) if bpy.data.filepath else None; c = [Path(bpy.path.abspath(s))] if s else []
    if base:
        c += [base, base/'08_R4_Tissue', *(p/'08_R4_Tissue' for p in list(base.parents)[:3])]
    c += [HERE.parents[1]]
    for p in c:
        if (p/'data/Tissue_Spec_R4.json').is_file():
            return p.resolve()
    raise ValueError('Tissue data not found. Choose the folder 08_R4_Tissue.')


def connect(scene):
    """Attach the tissue layer to the running Body Lab, starting Body Lab from the project if needed. Returns (lab, model)."""
    folder = project_folder(scene); lab = body_lab()
    if lab is None or not hasattr(bpy.types.Scene, 'hs_body_lab'):
        core = folder.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
        if not (core/'canonical/manifest.json').is_file():
            raise ValueError('Body core not found next to 08_R4_Tissue. Enable Body Lab first.')
        if str(core/'blender_addon') not in sys.path:
            sys.path.insert(0, str(core/'blender_addon'))
        import body_lab as lab
        if not hasattr(bpy.types.Scene, 'hs_body_lab'):
            lab.register()
        if not scene.hs_body_lab.core_path:
            scene.hs_body_lab.core_path = str(core)
    try:
        root = lab.core_root(scene)
    except ValueError:
        core = folder.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'; scene.hs_body_lab.core_path = str(core); root = lab.core_root(scene)
    run = lab._runtime(scene); model = run[0]
    if type(model).__name__ != 'TissueModel':
        data = layer.TissueData(folder/'data', run[2]['counts'], run[2]['flat'], model.base); model = layer.TissueModel(model, data); lab._MODELS[str(root)] = (model,)+tuple(run[1:])
    b = scene.objects.get(run[1]['body_name'])
    if b is None:
        raise ValueError('This file has no Human Studio body.')
    lab._check_body(b, run[2], model.base, run[4]); _data[scene.name_full] = (lab, model, b.data.session_uid); q = scene.hs_tissue_r4
    if not q.is_property_set('model_figure'):                     # the master, or a file from before the model figure was the start: say what the file shows, change no shape
        v = np.empty(len(b.data.vertices)*3, np.float32); b.data.vertices.foreach_get('co', v); t = values(scene); far = [float(np.abs(lab._world_to_local(model.deform(lab.slider_values(scene), {**t, 'model_figure': a})[0], b).ravel()-v).max()) for a in (0., 1.)]; _busy.add(scene.name_full)
        try:
            q.model_figure = float(far[1] < far[0])
        finally:
            _busy.discard(scene.name_full)
    model.tissue = values(scene); return lab, model


def linked(scene):
    q = _data.get(scene.name_full); lab = body_lab()
    if not q or lab is not q[0] or not hasattr(scene, 'hs_body_lab'):
        return None
    try:                                                          # a reloaded file or another mesh has to pass the check in connect() again
        run = lab._runtime(scene); b = scene.objects.get(run[1]['body_name']); return q[:2] if run[0] is q[1] and b and b.data.session_uid == q[2] else None
    except (ValueError, KeyError, OSError, ImportError, RuntimeError):
        return None


def need(scene):
    return linked(scene) or connect(scene)


def body_of(scene):
    lab, _ = need(scene); return scene.objects[lab._runtime(scene)[1]['body_name']]


# ---- sliders ------------------------------------------------------------------------------------------------------------
def values(scene):
    q = scene.hs_tissue_r4; out = {}
    for k in BASES:
        out[k] = getattr(q, k)
        if q.split:
            for s in 'lr':
                e = out[k]+getattr(q, f'{k}_{s}'); out[f'{k}_{s}'] = min(TOP[k], max(-1., e))-out[k]
    out.update({k: getattr(q, k) for k, _, _, _ in BUST}); out.update({k: getattr(q, k) for k, _, _ in MAIN}, definition=q.definition, plain=float(not q.linked), edges={'OFF': -1., 'USED': 0., 'ALL': 1.}[q.edges], breast_fixed=float(not q.follow), head_follow=q.head_follow if figure() else 0., model_figure=q.model_figure); used = any(a for k, a in out.items() if k not in ('plain', 'edges', 'breast_fixed', 'head_follow', 'model_figure'))
    return {k: float(a) for k, a in out.items() if a and (used or (k == 'edges' and a > 0) or k == 'model_figure')}


def figure():
    """The control object of the joined figure (10_Head_Body), whose head can follow the neck. None in a file with the old head."""
    c = bpy.data.objects.get('HS_FIGURE'); return c if c is not None and 'Fat_Soft' in c else None


def tell_head(model):
    """Hand the fullness of the neck to the joined head. Its shape keys read these two numbers."""
    c = figure()
    if c is not None:
        c['Fat_Soft'], c['Fat_Heavy'] = map(float, model.data.neck_weights(model.tissue)); c.update_tag()


def settle(scene):
    """Keep the weight: after any change the main fat slider moves until the figure weighs the same again."""
    q = scene.hs_tissue_r4
    if not q.keep:
        return ''
    lab, model = need(scene); x, kg = model.keep_weight(q.target, lab.slider_values(scene), values(scene)); _busy.add(scene.name_full)
    try:
        q.body_fat = x
    finally:
        _busy.discard(scene.name_full)
    return '' if abs(kg-q.target) < .05 else f'End of the fat range: {kg:.1f} instead of {q.target:.1f} kg'


FIGURE = 'hs_model_figure_written'     # on the body object, so that undo takes it back together with the mesh


def nails(scene, lab, model, v):
    """Carry the nails along, by the rule of Body Lab."""
    d = np.asarray(v, np.float64)-model.base
    for name, (tri, mix, rest) in lab._runtime(scene)[3].items():
        o = scene.objects.get(name)
        if o is not None:
            if o.data.users > 1:
                o.data = o.data.copy()
            o.data.vertices.foreach_set('co', lab._world_to_local(rest+(d[tri]*mix[..., None]).sum(1), o).ravel()); o.data.update()


def apply(scene, full=False):
    """Write the body. Muscle and fat never touch head, neck seam, hands or feet, so those sliders only rewrite the body mesh. The model figure moves the feet, so a change of it also moves the nails."""
    lab, model = need(scene); model.tissue = values(scene); body = body_of(scene); fig = float(scene.hs_tissue_r4.model_figure)
    if full or body.get(lab._BOUND_CANONICAL) is None:
        lab._apply_geometry(scene, lab.slider_values(scene))
    else:
        v, _ = model.deform(lab.slider_values(scene)); body.data.vertices.foreach_set('co', lab._world_to_local(v, body).ravel()); body.data.update()
        if body.get(FIGURE) != fig:
            nails(scene, lab, model, v)
    body[FIGURE] = fig
    tell_head(model); scene.hs_tissue_r4.status = ''; lines(scene); later(scene)


def later(scene):
    if bpy.app.background:
        return
    if not _timer[0]:
        _timer[0] = True; bpy.app.timers.register(_tick, first_interval=.18)


def _tick():
    _timer[0] = False
    for sc in bpy.data.scenes:
        if linked(sc):
            try:
                readout(sc)
            except (ValueError, KeyError, RuntimeError) as e:
                sc.hs_tissue_r4.status = str(e)
    redraw(); return None


def readout(scene):
    """Girths in cm and added mass in kg, as short text for the panel."""
    lab, model = need(scene); p = lab.slider_values(scene); m = model.measure(p); lab._MEASUREMENTS[scene.as_pointer()] = m
    key = tuple(sorted(p.items())); base = _rest.get('m') if _rest.get('k') == key else None
    if base is None:
        base = model.body.measure(p); _rest.update(k=key, m=base)
    c = model.composition(p); q = scene.hs_tissue_r4
    q.sizes = '|'.join(f'{n}:{m[k]*100:.1f}:{(m[k]-base[k])*100:+.1f}' for n, k in (('Chest', 'chest_circ'), ('Waist', 'waist_circ'), ('Hips', 'hip_circ'), ('Upper arm', 'upper_arm_circ'), ('Thigh', 'thigh_circ'), ('Calf', 'calf_circ')))
    q.mass = f"{c['muscle_kg']:+.1f}|{c['fat_kg']:+.1f}|{c['weight_kg']:.1f}"; return m, c


def redraw():
    wm = bpy.context.window_manager
    for w in (wm.windows if wm else ()):
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


def _changed(self, ctx):
    sc = self.id_data
    if sc.name_full in _busy:
        return
    try:
        if linked(sc):
            note = settle(sc); apply(sc); self.status = note
        else:
            self.status = 'Press Connect first.'
    except (ValueError, KeyError, RuntimeError, OSError) as e:
        self.status = str(e)


def _keep_changed(self, ctx):
    sc = self.id_data
    if self.keep and sc.name_full not in _busy:
        if linked(sc):
            self.target = readout(sc)[1]['weight_kg']
        else:
            self.keep = False; self.status = 'Press Connect first.'


def set_values(scene, p):
    ptr = scene.name_full; q = scene.hs_tissue_r4; _busy.add(ptr)
    try:
        q.keep = q.keep and any(v for k, v in p.items() if k != 'model_figure')      # Model, First body and Reset all give a bare figure back
        for k, _, _ in MAIN:
            setattr(q, k, float(p.get(k, 0.)))
        for k in BASES:
            setattr(q, k, float(p.get(k, 0.)))
            for s in 'lr':
                setattr(q, f'{k}_{s}', float(p.get(f'{k}_{s}', 0.)))
        for k, _, _, _ in BUST:
            setattr(q, k, float(p.get(k, 0.)))
        q.definition = float(p.get('definition', 0.)); q.model_figure = float(p.get('model_figure', 1.))
    finally:
        _busy.discard(ptr)
    note = settle(scene); apply(scene); q.status = note; return note


# ---- looking at the data ------------------------------------------------------------------------------------------------
def nice(k):
    side = {'_L': ', left', '_R': ', right'}.get(k[-2:], ''); return (k[:-2] if side else k).replace('_mm', ' (mm)').replace('_', ' ').capitalize()+side


def field_items(self, ctx):
    sc = self.id_data; q = linked(sc); g = self.group
    if not q:
        return [('NONE', 'Connect first', '')]
    key = (g, len(q[1].data.spec['fields']))
    if key not in _items:
        names = [k.split('__', 1)[1] for k in q[1].data.spec['fields'] if k.startswith(g+'__')]; out = []; seen = set()
        for n in names:
            b = n[:-2] if n[-2:] in ('_L', '_R') else n
            if b not in seen:
                seen.add(b); out.append((b, nice(b), q[1].data.spec['fields'].get(f'{g}__{n}', {}).get('meaning', '')))
        _items[key] = out
    return _items[key]


def field_names(scene):
    """The stored fields behind the current choice, after the side switch."""
    q = scene.hs_tissue_r4; f = need(scene)[1].data.spec['fields']; k = f'{q.group}__{q.field}'
    if k in f:
        return [k]
    return [f'{k}_{s}' for s in ('LR' if q.side == 'BOTH' else q.side) if f'{k}_{s}' in f]


def heat(w):
    x = np.linspace(0, 1, len(STOPS)); c = np.stack([np.interp(np.clip(w, 0, 1), x, STOPS[:, i]) for i in range(3)], 1); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)


def hue(i, s=.62, v=.92):
    import colorsys
    return np.array(colorsys.hsv_to_rgb((i*.381966+.02) % 1, s, v))**2.2


def paint_colors(scene, rgb):
    drop_lines(scene); me = body_of(scene).data; a = me.color_attributes.get(VIEW)
    if a is None:
        a = me.color_attributes.new(VIEW, 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.c_[rgb, np.ones(len(rgb))].astype(np.float32).ravel()); me.color_attributes.active_color = a; me.update()
    for o in others(scene):                                       # their own mask colours would show up in this view mode
        cs = o.data.color_attributes
        if len(cs) and VIEW not in cs:
            o[KEEP] = cs.active_color_name; c = cs.new(VIEW, 'BYTE_COLOR', 'POINT'); c.data.foreach_set('color', np.tile(np.array([.40, .39, .38, 1.], np.float32), len(o.data.vertices))); cs.active_color = cs[VIEW]
    shade(scene, 'SOLID', 'VERTEX')


def shade(scene, kind, color=None):
    for sp in spaces():
        if STORE not in scene:
            scene[STORE] = [sp.shading.type, sp.shading.color_type]
        sp.shading.type = kind
        if color:
            sp.shading.color_type = color
        if kind == 'MATERIAL':                                    # side light, so that shallow lines can be seen
            if LIGHT not in scene:
                scene[LIGHT] = [sp.shading.studio_light, str(sp.shading.studiolight_rotate_z), str(sp.shading.studiolight_intensity)]
            sp.shading.studio_light = 'studio.exr'; sp.shading.studiolight_intensity = 1.
    if kind == 'MATERIAL' and not bpy.app.background and not bpy.app.timers.is_registered(follow):
        bpy.app.timers.register(follow, first_interval=.01)


def follow():
    """Keep the light of the definition view beside the camera, also when the view is turned."""
    from mathutils import Vector
    on = False
    for w in bpy.context.window_manager.windows:
        if LIGHT not in w.scene:
            continue
        on = True
        for a in w.screen.areas:
            if a.type == 'VIEW_3D' and a.spaces.active.shading.type == 'MATERIAL':
                sp = a.spaces.active; d = sp.region_3d.view_rotation@Vector((0, 0, 1)); z = float((1.2-np.arctan2(d.x, -d.y)+np.pi) % (2*np.pi)-np.pi)
                if abs(sp.shading.studiolight_rotate_z-z) > .02:
                    sp.shading.studiolight_rotate_z = z
    return .15 if on else None


def unshade(scene):
    if LIGHT in scene:
        n, r, i = scene[LIGHT]
        for sp in spaces():
            sp.shading.type = 'MATERIAL'; sp.shading.studio_light = n; sp.shading.studiolight_rotate_z = float(r); sp.shading.studiolight_intensity = float(i)
        del scene[LIGHT]
    if STORE in scene:
        t, c = scene[STORE]
        for sp in spaces():
            sp.shading.type = t; sp.shading.color_type = c
        del scene[STORE]


def others(scene):
    lab, _ = need(scene); return [o for o in (scene.objects.get(n) for n in lab._runtime(scene)[1]['head_objects']) if o and o.type == 'MESH']


def spaces():
    wm = bpy.context.window_manager; return [a.spaces.active for w in (wm.windows if wm else ()) for a in w.screen.areas if a.type == 'VIEW_3D']


# ---- the fine lines -----------------------------------------------------------------------------------------------------
def line_material(folder, spec):
    """Neutral clay with the project's opaque training cover and the height map as bump. A view of its own: no project material is changed."""
    m = bpy.data.materials.new(LINES); m.use_nodes = True; ns, ls = m.node_tree.nodes, m.node_tree.links; p = ns['Principled BSDF']; p.inputs['Roughness'].default_value = .48
    def node(kind, *links, out=0, **attrs):
        n = ns.new(kind)
        for k, a in attrs.items():
            setattr(n, k, a)
        for i, a in enumerate(links):
            if a is not None:
                ls.new(a, n.inputs[i]) if hasattr(a, 'links') else setattr(n.inputs[i], 'default_value', a)
        return n.outputs[out]
    math = lambda op, a, b=None: node('ShaderNodeMath', a, b, operation=op); step = lambda a, lo, hi, x, y: node('ShaderNodeMapRange', a, lo, hi, x, y, interpolation_type='SMOOTHERSTEP')
    r = ns.new('ShaderNodeSeparateXYZ'); ls.new(node('ShaderNodeAttribute', attribute_name='HS_Skin_Rest', out='Vector'), r.inputs[0])
    cover = math('MULTIPLY', math('MULTIPLY', step(r.outputs[2], .755, .766, 0., 1.), step(r.outputs[2], 1.433, 1.441, 1., 0.)), step(math('ABSOLUTE', r.outputs[0]), .275, .281, 1., 0.))
    mix = ns.new('ShaderNodeMix'); mix.data_type = 'RGBA'; ls.new(cover, mix.inputs[0]); mix.inputs[6].default_value = (.40, .39, .38, 1.); mix.inputs[7].default_value = (.155, .170, .200, 1.); ls.new(mix.outputs[2], p.inputs['Base Color'])
    f = folder/'data/detail'; tiles = sorted(int(k.split('.')[-2]) for k in spec['detail_files']); im = bpy.data.images.load(str(f/f'Definition_Height_R4_2.{tiles[0]}.png')); im.name = LINES; im.source = 'TILED'; im.colorspace_settings.name = 'Non-Color'
    for t in tiles[1:]:
        im.tiles.new(t)
    im.filepath = str(f/'Definition_Height_R4_2.<UDIM>.png'); d = spec['detail']
    tx = node('ShaderNodeTexImage', node('ShaderNodeUVMap', uv_map='Body_UV_v14'), image=im, interpolation='Cubic')
    h = math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', tx, d['zero']/65535), 65535/32767*d['range_mm']*1e-3), node('ShaderNodeAttribute', attribute_name=WEIGHT, out='Fac'))
    b = ns.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 1.; b.inputs['Distance'].default_value = 1.; ls.new(h, b.inputs['Height']); ls.new(b.outputs[0], p.inputs['Normal']); return m


def lines(scene):
    """Show or refresh the fine lines while the slider Definition is up. Data colours have priority."""
    q = scene.hs_tissue_r4; d = need(scene)[1].data; w = d.detail_weight(values(scene)) if q.lines and not q.painting else None; me = body_of(scene).data
    if w is None or (me.color_attributes.get(VIEW) is not None and q.legend):
        if lines_shown(scene):
            drop_lines(scene); unshade(scene)
            if scene.pop(COVERED, None):
                show_map(scene, 'COVER')
        return
    if me.color_attributes.get(VIEW) is not None:
        hide_view(scene); scene[COVERED] = True
    m = bpy.data.materials.get(LINES)
    if m is None:
        m = line_material(project_folder(scene), d.spec)
    a = me.attributes.get(WEIGHT)
    if a is None:
        a = me.attributes.new(WEIGHT, 'FLOAT', 'POINT')
    a.data.foreach_set('value', w.astype(np.float32)); me.update()
    if not lines_shown(scene):                                    # the object's own slots cover the mesh materials, which stay as they are
        for o in scene.objects:
            if o.type == 'MESH' and len(o.material_slots):
                o[SLOTS] = [f'{s.link}|{s.material.name if s.link == "OBJECT" and s.material else ""}' for s in o.material_slots]
                for s in o.material_slots:
                    s.link = 'OBJECT'; s.material = m
        shade(scene, 'MATERIAL')


def lines_shown(scene):
    return SLOTS in body_of(scene)


def drop_lines(scene):
    me = body_of(scene).data; a = me.attributes.get(WEIGHT)
    if a is not None:
        me.attributes.remove(a)
    for o in scene.objects:
        if SLOTS in o:
            for s, was in zip(o.material_slots, list(o[SLOTS])):
                link, name = was.split('|', 1); s.material = bpy.data.materials.get(name) if name else None; s.link = link
            del o[SLOTS]
    m, im = bpy.data.materials.get(LINES), bpy.data.images.get(LINES)
    if m:
        bpy.data.materials.remove(m)
    if im:
        bpy.data.images.remove(im)


def show_field(scene):
    d = need(scene)[1].data; ks = field_names(scene)
    if not ks:
        raise ValueError('This field has no such side.')
    w = np.max([d.fields[k] for k in ks], axis=0); unit = d.spec['fields'][ks[0]]['unit']; top = 1. if unit == '0..1' else float(np.ceil(w.max()/5)*5); paint_colors(scene, heat(w/top))
    scene.hs_tissue_r4.legend = f"{nice(scene.hs_tissue_r4.field)}: dark blue 0, yellow {top:g}{'' if unit == '0..1' else ' mm'}"; return w


def show_map(scene, kind):
    m = need(scene)[1]; d = m.data; f = d.fields; n = d.spec['body']['vertices']
    if kind == 'COVER':                                          # the project's opaque training cover, on rest coordinates
        x, _, z = np.asarray(m.base, float).T; r = layer.ramp; a = (r(z, .755, .766)*(1-r(z, 1.433, 1.441))*(1-r(np.abs(x), .275, .281)))[:, None]
        paint_colors(scene, np.array([.40, .39, .38])*(1-a)+np.array([.155, .170, .200])*a); scene.hs_tissue_r4.legend = ''; return
    if kind in ('ALL_VOLUMES', 'ALL_BONES'):
        i = f['id__volume_group' if kind == 'ALL_VOLUMES' else 'id__nearest_bone'].astype(int); c = np.array([hue(k) for k in range(int(i.max())+1)])[i]
    else:
        pre = 'muscle__' if kind == 'ALL_MUSCLES' else 'fat__'; names = sorted({k[:-2] for k in f if k.startswith(pre)}); num, den = np.zeros((n, 3)), np.zeros(n)
        for j, k in enumerate(names):
            w = np.maximum(f[k+'_L'], f[k+'_R']).astype(float)**2; num += w[:, None]*hue(j); den += w
        a = np.clip(den, 0, 1)[:, None]; c = num/np.maximum(den, 1e-6)[:, None]*a+.22*(1-a)
    paint_colors(scene, c); scene.hs_tissue_r4.legend = dict(MAPS)[kind]


def hide_view(scene):
    me = body_of(scene).data; a = me.color_attributes.get(VIEW)
    if a is not None:
        me.color_attributes.remove(a)
    for o in others(scene):
        if KEEP in o:
            cs = o.data.color_attributes
            if VIEW in cs:
                cs.remove(cs[VIEW])
            if o[KEEP] in cs:
                cs.active_color_name = o[KEEP]
            del o[KEEP]
    unshade(scene); scene.hs_tissue_r4.legend = ''


# ---- painting -----------------------------------------------------------------------------------------------------------
def start_paint(ctx):
    sc = ctx.scene; d = need(sc)[1].data; ks = field_names(sc)
    if len(ks) != 1:
        raise ValueError('Choose Left or Right first. One side is painted at a time.')
    if d.spec['fields'][ks[0]]['unit'] != '0..1':
        raise ValueError('Thickness in mm follows from the bones and fat areas. Paint a 0 to 1 field instead.')
    b = body_of(sc); stop_paint(b); g = b.vertex_groups.new(name=PAINT+ks[0]); w = d.fields[ks[0]]; q = np.rint(w*255).astype(int)
    for v in np.unique(q[q > 0]):
        g.add(np.flatnonzero(q == v).tolist(), float(v)/255., 'REPLACE')
    b.vertex_groups.active_index = g.index
    t = sc.tool_settings; sc[BRUSH] = [t.use_auto_normalize, t.use_multipaint, t.use_lock_relative]; t.use_auto_normalize = t.use_multipaint = t.use_lock_relative = False
    if not bpy.app.background:
        drop_lines(sc); hide_view(sc); ctx.view_layer.objects.active = b; b.select_set(True); bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    sc.hs_tissue_r4.painting = ks[0]


def stop_paint(b):
    if b.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for g in [g for g in b.vertex_groups if g.name.startswith(PAINT)]:
        b.vertex_groups.remove(g)
    for sc in bpy.data.scenes:
        if BRUSH in sc:
            t = sc.tool_settings; t.use_auto_normalize, t.use_multipaint, t.use_lock_relative = map(bool, sc[BRUSH]); del sc[BRUSH]


def read_group(b, g):
    w = np.zeros(len(b.data.vertices), np.float32); i = g.index
    for v in b.data.vertices:
        for e in v.groups:
            if e.group == i:
                w[v.index] = e.weight; break
    return w


def keep_paint(ctx):
    sc = ctx.scene; d = need(sc)[1].data; k = sc.hs_tissue_r4.painting; b = body_of(sc); g = b.vertex_groups.get(PAINT+k)
    if not k or g is None:
        raise ValueError('Nothing is being painted.')
    if b.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    new, old = read_group(b, g), d.fields[k]; moved = np.abs(new-np.rint(old*255)/255.) > 1/510.; out = np.where(moved, new, old).astype(np.float32); names = {k: out}
    if sc.hs_tissue_r4.mirror and k[-2:] in ('_L', '_R') and moved.any():
        o = k[:-1]+('R' if k.endswith('L') else 'L')
        if o in d.fields:
            names[o] = mirrored(need(sc)[1].base, out, moved, d.fields[o])
    if moved.any():
        for n, w in names.items():
            d.save_edit(n, w)
    stop_paint(b); sc.hs_tissue_r4.painting = ''; show_field(sc); return int(moved.sum())


def mirrored(base, w, moved, other):
    """Copy the painted part to the other side by position. The mesh itself is not mirrored vertex by vertex."""
    from mathutils.kdtree import KDTree
    base = np.asarray(base, float); t = KDTree(len(base))
    for i, p in enumerate(base):
        t.insert(p, i)
    t.balance(); out = np.array(other, np.float32)
    for i in np.flatnonzero(np.isin(np.arange(len(base)), [j for i in np.flatnonzero(moved) for _, j, r in t.find_n(base[i]*[-1, 1, 1], 6) if r < .012])):
        n = t.find_n(base[i]*[-1, 1, 1], 4); a = np.array([1./(r+1e-4) for _, _, r in n]); out[i] = float((a*w[[j for _, j, _ in n]]).sum()/a.sum())
    return np.clip(out, 0, 1)


# ---- Blender classes ----------------------------------------------------------------------------------------------------
class HSTissueState(bpy.types.PropertyGroup):
    folder: StringProperty(name='Tissue folder', subtype='DIR_PATH', description='The folder 08_R4_Tissue. Leave empty when this file lies inside the project')
    definition: FloatProperty(name='Definition', min=0., max=1., default=0., step=5, precision=2, update=_changed, description='How visible the fine lines between the muscles are. More muscle shows more, fat hides them. A map, no vertex moves')
    lines: BoolProperty(name='Show the fine lines', default=True, update=_changed, description='Switches the 3D view to a neutral material view while Definition is up. The project materials are not changed')
    linked: BoolProperty(name='Areas act on each other', default=True, update=_changed, description='Neighbouring fat areas pull each other along, tissue follows the size of the frame, and fat covers the edges of the body sliders. Off = plain addition')
    edges: EnumProperty(name='Smooth transitions', default='USED', update=_changed, description='Some Body Lab sliders end in a visible edge, for example rib depth at the shoulder blades. This smooths it', items=[
        ('USED', 'Where muscle or fat is', 'Smooth as soon as an area has more or less muscle or fat than the default body'), ('ALL', 'Everywhere', 'Smooth on the bare body too. The default body itself does not change'), ('OFF', 'Off', 'The edges stay, as in R4.4')])
    follow: BoolProperty(name='Breasts follow body fat', default=True, update=_changed, description='Breasts get fuller with body fat and smaller on lean figures. Off = as in R4.5')
    head_follow: FloatProperty(name='Face and neck follow body fat', min=0., max=1., default=0., step=5, precision=2, update=_changed, description='How much the face and the neck get fuller with body fat and slimmer on lean figures. Needs the joined figure')
    model_figure: FloatProperty(name='Model figure', min=0., max=1., default=1., step=5, precision=2, update=_changed, description='1 = the proportions of a fashion model, where every new character starts. 0 = the first default body. All other sliders work on top')
    keep: BoolProperty(name='Keep the weight', default=False, update=_keep_changed, description='Body fat follows by itself, so that the estimated weight stays the same while muscle and proportions change')
    target: FloatProperty()
    open_muscle: BoolProperty(name='Single muscles', default=False)
    open_fat: BoolProperty(name='Single fat areas', default=False)
    split: BoolProperty(name='Left and right separately', default=False, update=_changed, description='Adds an offset for each side on top of the shared slider')
    group: EnumProperty(name='Show', items=GROUPS)
    field: EnumProperty(name='Field', items=field_items)
    side: EnumProperty(name='Side', items=[('BOTH', 'Both', ''), ('L', 'Left', "The character's left"), ('R', 'Right', "The character's right")])
    mirror: BoolProperty(name='Copy to the other side', default=True)
    painting: StringProperty()
    status: StringProperty()
    legend: StringProperty()
    sizes: StringProperty()
    mass: StringProperty()
    open_data: BoolProperty(name='Look at the data', default=False)
    open_edit: BoolProperty(name='Paint and export', default=False)


for _k, _n, _d in MAIN:
    HSTissueState.__annotations__[_k] = FloatProperty(name=_n, min=-1., max=2. if _k == 'body_fat' else 1., default=0., step=5, precision=2, update=_changed, description=_d)
for _k, _n in MUSCLES+FATS:
    _w = 'muscle' if _k.startswith('muscle') else 'fat'
    HSTissueState.__annotations__[_k] = FloatProperty(name=_n, min=-1., max=TOP[_k], default=0., step=5, precision=2, update=_changed, description=f'{_n}: less {_w} to the left, more {_w} to the right. Zero is the approved body'+('. Above 1 the figure gets heavy' if _w == 'fat' else ''))
    for _s, _t in (('l', 'Left'), ('r', 'Right')):
        HSTissueState.__annotations__[f'{_k}_{_s}'] = FloatProperty(name=_t, min=-1., max=1., default=0., step=5, precision=2, update=_changed, description=f'{_n}, extra for the {_t.lower()} side')

HSTissueState.__annotations__['breast_size'] = FloatProperty(name='Breast size', min=-1., max=1., default=0., step=5, precision=2, update=_changed, description='Size at the same body fat. Left: the smallest, right: the largest for this body. At zero the size follows the body fat')
for _s, _t in (('l', 'Left'), ('r', 'Right')):
    HSTissueState.__annotations__[f'breast_size_{_s}'] = FloatProperty(name=f'Breast, {_t.lower()}', min=-1., max=1., default=0., step=5, precision=2, update=_changed, description=f'Extra size for the {_t.lower()} breast')

for _k, _n, _lo, _d in BUST:
    HSTissueState.__annotations__[_k] = FloatProperty(name=_n, min=_lo, max=1., default=0., step=5, precision=2, update=_changed, description=_d)


def _op(idname, label, text, run, undo=True, **props):
    def execute(self, ctx):
        try:
            msg = run(self, ctx)
        except (ValueError, KeyError, RuntimeError, OSError, StopIteration) as e:
            ctx.scene.hs_tissue_r4.status = str(e); self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        ctx.scene.hs_tissue_r4.status = msg or ''; redraw(); return {'FINISHED'}
    return type('HSTL_OT_'+idname.split('.')[1], (bpy.types.Operator,), dict(bl_idname=idname, bl_label=label, bl_description=text, bl_options={'REGISTER', 'UNDO'} if undo else {'REGISTER'}, __annotations__=props, execute=execute))


def _connect(self, ctx):
    connect(ctx.scene); drop_lines(ctx.scene); apply(ctx.scene, True); readout(ctx.scene); return 'Connected, data matches'


def _preset(self, ctx):
    return set_values(ctx.scene, next(p for i, _, p in PRESETS if i == self.which))


def _reset(self, ctx):
    q = ctx.scene.hs_tissue_r4; v = {k: getattr(q, k) for k in q.__annotations__ if k.startswith(('muscle_', 'fat_', 'body_', 'definition', 'breast_', 'bust', 'model_'))}; w = ('body_', 'definition', 'breast_', 'bust') if self.which == 'MAIN' else (self.which.lower()+'_',)
    v = {k: a for k, a in v.items() if self.which != 'ALL' and not k.startswith(w)}; return set_values(ctx.scene, v)


def _show(self, ctx):
    show_map(ctx.scene, self.which) if self.which else show_field(ctx.scene)


def _keep(self, ctx):
    n = keep_paint(ctx); return f'Saved {n} vertices, see README' if n else 'Nothing was changed.'


def _discard(self, ctx):
    stop_paint(body_of(ctx.scene)); ctx.scene.hs_tissue_r4.painting = ''; lines(ctx.scene)


def _export(self, ctx):
    m = _part('export_runtime').export(need(ctx.scene)[1].data, project_folder(ctx.scene)/'runtime/bundle'); return f"Runtime files written: {len(m['fields'])} fields."


OPS = [_op('hs_tissue_r4.connect', 'Connect', 'Load the tissue data and attach it to Body Lab', _connect),
       _op('hs_tissue_r4.preset', 'Build', 'Set all muscle and fat sliders at once', _preset, which=EnumProperty(items=[(i, n, '') for i, n, _ in PRESETS])),
       _op('hs_tissue_r4.reset', 'Reset', 'Back to zero', _reset, which=EnumProperty(items=[('ALL', 'All', ''), ('MAIN', 'Main sliders', ''), ('MUSCLE', 'Muscle', ''), ('FAT', 'Fat', '')])),
       _op('hs_tissue_r4.show', 'Show on body', 'Colour the body with this data. Geometry and materials are not changed', _show, which=StringProperty(default='')),
       _op('hs_tissue_r4.hide', 'Hide', 'Remove the colours', lambda s, c: (c.scene.pop(COVERED, None), hide_view(c.scene), lines(c.scene)) and None),
       _op('hs_tissue_r4.paint', 'Start painting', 'Open the chosen field as a weight map', lambda s, c: start_paint(c)),
       _op('hs_tissue_r4.keep', 'Keep', 'Save the painted field next to the built data', _keep),
       _op('hs_tissue_r4.discard', 'Discard', 'Leave painting without saving', _discard),
       _op('hs_tissue_r4.export', 'Export for the runtime', 'Write the files for the standalone editor and game runtime', _export, undo=False)]


class HSTL_PT_main(bpy.types.Panel):
    bl_label, bl_idname, bl_space_type, bl_region_type, bl_category, bl_order = 'Tissue Lab R4 (experimental)', 'HSTL_PT_main', 'VIEW_3D', 'UI', 'Human Studio', 0

    def draw(self, ctx):
        L = self.layout; sc = ctx.scene; q = sc.hs_tissue_r4; ok = linked(sc)
        if not ok:
            L.operator('hs_tissue_r4.connect', icon='LINKED'); L.prop(q, 'folder')
            if q.status:
                L.label(text=q.status, icon='INFO')
            return
        L.label(text=q.status or (('Model figure, unchanged' if q.model_figure == 1. else 'Changed. Model (start) = back') if set(values(sc)) == {'model_figure'} else 'Changed. Model (start) = back' if set(values(sc))-{'edges'} else 'First body, unchanged'), icon='INFO')          # always one line, so sliders never move under the mouse
        r = L.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        for i, n, _ in PRESETS:
            r.operator('hs_tissue_r4.preset', text=n).which = i
        b = L.box(); h = b.row(); h.label(text='Build'); h.operator('hs_tissue_r4.reset', text='', icon='LOOP_BACK', emboss=False).which = 'MAIN'; c = b.column(align=True)
        c.prop(q, 'model_figure', slider=True); c.separator(factor=.6)
        for k, _, _ in MAIN:
            s = c.row(align=True); s.enabled = not (q.keep and k == 'body_fat'); s.prop(q, k, slider=True)
            if k in ('body_muscle_place', 'body_fat_place'):
                c.separator(factor=.6)
        c.prop(q, 'breast_size', slider=True); c.separator(factor=.6)
        for k, _, _, _ in BUST:
            c.prop(q, k, slider=True)
        s = b.row(align=True); s.prop(q, 'definition', slider=True); s.prop(q, 'lines', text='', icon='HIDE_OFF' if q.lines else 'HIDE_ON')
        b.prop(q, 'keep', text=f'Keep {q.target:.1f} kg' if q.keep else 'Keep the weight'); b.prop(q, 'linked'); b.prop(q, 'edges', text='Smooth')
        for rows, which, key in ((MUSCLES, 'MUSCLE', 'open_muscle'), (FATS, 'FAT', 'open_fat')):
            b = L.box(); h = b.row(); is_open = getattr(q, key); h.prop(q, key, icon='TRIA_DOWN' if is_open else 'TRIA_RIGHT', emboss=False); h.operator('hs_tissue_r4.reset', text='', icon='LOOP_BACK', emboss=False).which = which
            if not is_open:
                continue
            c = b.column(align=True)
            for k, _ in rows:
                c.prop(q, k, slider=True)
                if q.split:
                    s = c.row(align=True); s.prop(q, k+'_l', slider=True); s.prop(q, k+'_r', slider=True); c.separator(factor=.6)
            if which == 'FAT':
                b.prop(q, 'follow')
                if q.split:
                    s = b.row(align=True); s.prop(q, 'breast_size_l', slider=True); s.prop(q, 'breast_size_r', slider=True)
        if q.open_muscle or q.open_fat:
            L.prop(q, 'split')
        if q.sizes:
            b = L.box(); g = b.column(align=True); g.scale_y = .82
            for t in q.sizes.split('|'):
                n, a, d = t.split(':'); w = g.split(factor=.42); w.label(text=n); w.label(text=f'{a} cm   {d}')
            m, f, kg = (q.mass+'||').split('|')[:3]; w = g.split(factor=.42); w.label(text='Weight, est.'); w.label(text=f'{kg} kg'); w = g.split(factor=.42); w.label(text='Added'); w.label(text=f'muscle {m} kg'); w = g.split(factor=.42); w.label(text=''); w.label(text=f'fat {f} kg')
        b = L.box(); b.prop(q, 'open_data', icon='TRIA_DOWN' if q.open_data else 'TRIA_RIGHT', emboss=False)
        if q.open_data:
            c = b.column(align=True); c.prop(q, 'group', text=''); c.prop(q, 'field', text=''); s = c.row(align=True); s.prop(q, 'side', expand=True)
            r = b.row(align=True); r.operator('hs_tissue_r4.show', icon='HIDE_OFF').which = ''; r.operator('hs_tissue_r4.hide', icon='HIDE_ON'); g = b.grid_flow(columns=2, align=True)
            for i, n in MAPS[1:]:
                g.operator('hs_tissue_r4.show', text=n.replace(', coloured', '')).which = i
            b.operator('hs_tissue_r4.show', text='Neutral, covered').which = 'COVER'
        if q.legend:
            b.label(text=q.legend)
        b = L.box(); b.prop(q, 'open_edit', icon='TRIA_DOWN' if q.open_edit else 'TRIA_RIGHT', emboss=False)
        if q.open_edit or q.painting:
            if q.painting:
                b.label(text='Painting: '+nice(q.painting.split('__')[1]), icon='BRUSH_DATA'); b.prop(q, 'mirror'); r = b.row(align=True); r.operator('hs_tissue_r4.keep', icon='CHECKMARK'); r.operator('hs_tissue_r4.discard', icon='X')
            else:
                b.operator('hs_tissue_r4.paint', icon='BRUSH_DATA')
            b.operator('hs_tissue_r4.export', icon='EXPORT')


CLASSES = [HSTissueState, *OPS, HSTL_PT_main]


@bpy.app.handlers.persistent
def _undone(*_):
    """Undo and redo bring back the sliders and the body. The engine has to know these sliders too, or the next Body Lab slider would use the old ones."""
    for sc in bpy.data.scenes:
        q = linked(sc) if hasattr(sc, 'hs_tissue_r4') else None
        if q:
            q[1].tissue = values(sc)


UNDO = (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.hs_tissue_r4 = PointerProperty(type=HSTissueState)
    for h in UNDO:
        h.append(_undone)


def unregister():
    for h in UNDO:
        if _undone in h:
            h.remove(_undone)
    if bpy.app.timers.is_registered(follow):
        bpy.app.timers.unregister(follow)
    for sc in bpy.data.scenes:
        if linked(sc):
            drop_lines(sc)
    for lab, model, _ in list(_data.values()):                    # give Body Lab its own model back
        for k, t in list(lab._MODELS.items()):
            if t[0] is model:
                lab._MODELS[k] = (model.body,)+tuple(t[1:])
    _data.clear(); del bpy.types.Scene.hs_tissue_r4
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
