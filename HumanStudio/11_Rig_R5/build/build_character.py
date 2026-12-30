"""Make HS_Character.blend: the joined figure with skeleton, live corrective shapes, poses and walk.
    blender HS_Figure.blend --python build/build_character.py -- [OUT.blend]        (with a window, so that the file opens on its panel; also works with -b)
Opens 10_Head_Body/HS_Figure.blend. That file is not saved."""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; FIGURE = ROOT/'10_Head_Body/HS_Figure.blend'
sys.path[:0] = [str(HERE), str(ROOT/'08_R4_Tissue'), str(ROOT/'08_R4_Tissue/blender')]; sys.dont_write_bytecode = True
README = """HUMAN STUDIO  CHARACTER        body, R9 face, muscle, fat, skeleton, soft tissue, poses, movements, expressions, speech, skin and makeup in one file

1. Press Allow Execution when the file opens. Put the mouse over the 3D view and press N.
2. Tab Hair: thirteen hairstyles, colours, length, volume, curls. Tab Clothes: nine outfits that fit every figure, single pieces, shoes, stockings, cloth simulation. Tab Body motion: Walk, Run, Jump, Turn, the shape of the chest, how softly everything moves, sportswear.
3. Tab Expression: ready expressions, eyes that live or look at you, a sentence to speak, every single movement of the face.
4. Tab Skin: press Colours, then ready looks, skin tone, makeup, eye colour, freckles, nails.
5. Tab Figure, panel Pose: poses, movements, handles for hands and feet. Bones: show and turn lets you pose by hand (R turns a bone).
6. Tab Figure, panel Figure: head size, neck, model figure, hair on or off, views.
7. Tab Human Studio: builds and body sliders. Tab Face Lab: faces. Joints and pose follow every slider by themselves.

Every new character starts as the model figure. Build First body gives the first default body.
Bones have the names of the humanoid profile of Godot and Unity. The names for Unreal and Mixamo are in data/Rig_R5.json.
Full notes: docs/R5_SKELETON.md, docs/R5_FACE.md, ../12_Soft_R6/docs/R6_SOFT_TISSUE.md, ../13_Skin_R7/docs/R7_SKIN.md, ../14_Clothes_R9/docs/R9_CLOTHES.md, ../15_Hair_R8/docs/R8_HAIR.md. Credits and open clearances: text START HERE | Figure.
"""


def build():
    import hs_tissue_lab as T
    from tissue.layer import CORE  # noqa: F401
    s = bpy.context.scene
    if not hasattr(bpy.types.Scene, 'hs_tissue_r4'):
        T.register()
    s.hs_body_lab.core_path = str(ROOT/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'); lab, model = T.need(s); T.set_values(s, {'bust_lift': -.6}); body = T.body_of(s)          # the chest of the start figure hangs a little by its own weight. Lift 0 is the approved figure
    from rig import blend as B
    fr = model.deform(lab.slider_values(s), {'model_figure': s.hs_tissue_r4.model_figure})[0]; model.tissue = T.values(s); face = bpy.data.objects['HS_Face']; on_head = [o for c in ('HEAD', 'HAIR') for o in bpy.data.collections[c].objects if o.type in ('MESH', 'CURVES') and o.name != 'HS_Face' and not o.name.startswith('HS_FaceRig')]
    import numpy as np
    with np.load(CORE/'canonical/nails.npz', allow_pickle=False) as d:
        nails = {str(n): tuple(d[f'{n}_{t}'] for t in ('tri', 'bary', 'rest')) for n in d['names']}
    a = B.build(s, body, face, on_head, nails, fr); B.rig().body = model.deform(lab.slider_values(s), T.values(s))[0]
    from rig import face_blend as FB
    FB.build(s, face, bpy.data.objects['HS_FaceRig (helper, keep)'], FB._basis(face)[:15553].copy(), body.users_collection[0]); from build import lid_paint; from rig import face as FR; FB.calm(face.data.materials[0], bpy.data.objects['HS_FACE'], lid_paint.pictures(face, FR))
    for name, text, reg in (('HS_POSE_PANEL.py', (HERE/'rig_panel.py').read_text(), True), ('HS_FACE_PANEL.py', (HERE/'face_panel.py').read_text(), True), ('START HERE | Character', README, False)):
        t = bpy.data.texts.new(name); t.write(text); t.use_module = reg
    import importlib.util
    q = importlib.util.spec_from_file_location('hs_pose_panel', HERE/'rig_panel.py'); P = importlib.util.module_from_spec(q); q.loader.exec_module(P); P.pack = lambda: (B, __import__('rig.motion', fromlist=['motion'])); P.register(); P.play(s, 'Walk'); P.play(s, 'Standing'); s.name = 'Character'; s.frame_set(1)
    q = importlib.util.spec_from_file_location('hs_face_panel', HERE/'face_panel.py'); E = importlib.util.module_from_spec(q); q.loader.exec_module(E); E.pack = lambda: tuple(__import__('rig.'+n, fromlist=[n]) for n in ('face', 'face_blend', 'face_motion')); E.register(); FB.apply({}); bpy.data.objects['HS_FACE'].hide_set(True)
    soft = ROOT/'12_Soft_R6'; sys.path.insert(0, str(soft)); from soft import blend as X; real = X.lab; X.lab = lambda _: (T, lab, model)
    X.build(s, body, face=face)
    from soft import touch as TT                                      # pressing and squeezing, live
    with np.load(ROOT/'08_R4_Tissue/data/Tissue_Fields_R4.npz', allow_pickle=False) as d:
        TT.build(s, body, face, bpy.data.objects[X.CAGE].users_collection[0], {k: d[k] for k in ('tissue__fat_thickness_mm', 'tissue__muscle_thickness_mm', 'tissue__stiffness')})
    t = bpy.data.texts.new('HS_SOFT_PANEL.py'); t.write((soft/'soft_panel.py').read_text()); t.use_module = True
    q = importlib.util.spec_from_file_location('hs_soft_panel', soft/'soft_panel.py'); W = importlib.util.module_from_spec(q); q.loader.exec_module(W); W.pack = lambda: (B, X, __import__('soft.moves', fromlist=['moves'])); W.register(); W.pose(s, B, X, X.mark(W.key(s, B, X))); X.lab = real; bpy.data.objects[X.CAGE].hide_set(True)
    for k in TT.OUT.values():
        bpy.data.objects[k].hide_set(True)
    skin(s, a.users_collection[0]); clothes(s); hair(s); a.hide_set(True); a.hide_render = True; bpy.data.objects['HS_POSE'].hide_set(True); s.hs_body_lab.core_path = '//../03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'; bpy.context.view_layer.objects.active = body


def skin(s, collection):
    """R7: skin, eyes and makeup, the tab Skin, new small pictures on the buttons. Sliders of the older tabs that worked on the old skin leave their panels."""
    home = ROOT/'13_Skin_R7'; sys.path.insert(0, str(home)); from skin import blend as K; K.build(s, collection).hide_set(True); K.thumbs(); T = bpy.data.texts
    for name, a, b in (('HS_FaceLab.py', 'for k,_ in LOOK:q.prop(L,k,slider=True)', "q.label(text='Skin, lips, eyes: tab Skin. Hair: tab Hair')"), ('HS_FIGURE_PANEL.py', ", ('Skin_Match', 'Body skin like the face'))", ')')):
        x = T[name].as_string()
        if a not in x:
            raise ValueError(f'{name} has changed')
        T[name].clear(); T[name].write(x.replace(a, b))
    t = T.new('HS_SKIN_PANEL.py'); t.write((home/'skin_panel.py').read_text()); t.use_module = True; t.cursor_set(0)
    import importlib.util
    q = importlib.util.spec_from_file_location('hs_skin_panel', home/'skin_panel.py'); P = importlib.util.module_from_spec(q); q.loader.exec_module(P); P.pack = lambda: (K, __import__('skin.values', fromlist=['values'])); P.register()


def clothes(s):
    """R9: the body remembers its skin for the clothes, the tab Clothes. The outfits themselves stay in 14_Clothes_R9 until one is put on."""
    home = ROOT/'14_Clothes_R9'; sys.path.insert(0, str(home)); from clothes import blend as C; C.prepare(C.body()); t = bpy.data.texts.new('HS_CLOTHES_PANEL.py'); t.write((home/'clothes_panel.py').read_text()); t.use_module = True; t.cursor_set(0)
    import importlib.util
    q = importlib.util.spec_from_file_location('hs_clothes_panel', home/'clothes_panel.py'); P = importlib.util.module_from_spec(q); q.loader.exec_module(P); P.register()


def hair(s, name='waves'):
    """R8: hairstyles, the tab Hair. The four portrait hairs of the first faces, coloured after reference pictures, are not in this file any more."""
    home = ROOT/'15_Hair_R8'; sys.path[:0] = [str(home), str(ROOT/'14_Clothes_R9')]; from hair import blend as H; c = bpy.data.collections['HAIR']; c.hide_viewport = c.hide_render = False
    for o in [o for o in c.objects if o.name.startswith('HS_Hair_Face')]:
        d = o.data; m = [q.node_group for q in o.modifiers if q.type == 'NODES']; bpy.data.objects.remove(o); bpy.data.hair_curves.remove(d); [bpy.data.node_groups.remove(g) for g in m if g and not g.users]
    m = bpy.data.materials.get('HS_Hair')
    if m is not None and not m.users:
        bpy.data.materials.remove(m)
    t = bpy.data.texts.new('HS_HAIR_PANEL.py'); t.write((home/'hair_panel.py').read_text()); t.use_module = True; t.cursor_set(0); import importlib.util
    q = importlib.util.spec_from_file_location('hs_hair_panel', home/'hair_panel.py'); P = importlib.util.module_from_spec(q); q.loader.exec_module(P); P.register(); P.put(s, name); H.show_view(True)          # all strands for pictures are made when the file is opened, the file itself stays small


def finish(out):
    for w in bpy.context.window_manager.windows:
        for r in max(w.screen.areas, key=lambda a: a.width*a.height).regions:
            if r.type == 'UI':
                try:
                    r.active_panel_category = 'Figure'
                except (AttributeError, TypeError):
                    pass
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=True); print('SAVED', out, Path(out).stat().st_size)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; target = Path(a[0]) if a else HERE/'HS_Character.blend'
    if not bpy.data.filepath.endswith('HS_Figure.blend'):
        bpy.ops.wm.open_mainfile(filepath=str(FIGURE), use_scripts=True)
    build()
    if bpy.app.background:
        finish(target)
    else:
        def later():
            finish(target); bpy.ops.wm.quit_blender()
        bpy.app.timers.register(later, first_interval=3.)
