"""Make HS_Figure.blend: the approved body with its Tissue Lab and the R9 head, joined by the neck piece.
    blender --python build/build_join.py -- [OUT.blend]        (with a window, so that the file opens on its panel; also works with -b)
Opens HS_Tissue_Lab_R4_5b.blend and appends from HS_Face_Customizer_R9.blend. Neither file is saved."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent/'08_R4_Tissue')]; sys.dont_write_bytecode = True
from headbody import join as J                                                             # noqa: E402
from headbody import neck, skin                                                            # noqa: E402

BASE = HERE.parent/'08_R4_Tissue/HS_Tissue_Lab_R4_5b.blend'
OLD = 'OLD HEAD V2 (hidden, moved by Body Lab)'
README = """HUMAN STUDIO  FIGURE        the R9 face on the body, face and neck follow body fat, model figure

1. Put the mouse over the 3D view and press N.
2. Tab Figure: head size, neck length, head forward, body skin like the face, how much the face follows body fat, model figure, hair, views.
3. Tab Human Studio: the builds (the file starts as the model figure) and the body sliders. If it says so, press Connect first.
4. Tab Face Lab: the four faces, all face sliders, the 12 starter characters.
If Blender blocked the scripts, press Allow Execution when the file opens. The Figure sliders are on the object HS_FIGURE and also work without scripts.

The neck between head and body follows every face slider and every body slider by itself. Nothing has to be pressed or updated.
The head vertices above the neck ring are the ones of the R9 file. The body mesh is the frozen one. Neither was changed.
The old V2 head is still in the file, hidden, because Body Lab moves it. The new head hangs on it.
The hair of the R9 file was made for portraits and has no crown. It is hidden at the start.
Full notes: docs/HEAD_BODY_JOIN.md and docs/H2_FACE_FOLLOWS_FAT.md. Model figure: ../08_R4_Tissue/docs/M1_MODEL_FIGURE.md

CREDIT, required when the face is shipped. Base mesh, UV, morphs, bump and mouth texture: Antonia Polygon by Olaf Delgado-Friedrichs (odf),
with phantom3D, MikeJ, DieTrying (morphs), Fenrissa and others. CC BY 3.0. Changes: cropped to the head, reshaped, new neck, textures and controls.
NOT CLEARED for release: skin, make-up and hair colours were sampled from reference pictures.
"""


def lamps(scene):
    c = bpy.data.collections.new('FIGURE LAMPS'); scene.collection.children.link(c)
    for n, xyz, e, size in (('Key', (-2.4, -3.8, 3.4), 975, 3.), ('Fill', (2.6, -3.2, 2.), 520, 2.7), ('Rim', (.4, 2.4, 2.8), 650, 2.4)):
        d = bpy.data.lights.new(f'HS_Figure_{n}', 'AREA'); d.energy = e; d.shape = 'DISK'; d.size = size; o = bpy.data.objects.new(f'HS_Figure_{n}', d); c.objects.link(o); o.location = xyz; o.rotation_euler = (Vector((0, 0, .9))-o.location).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('HS_Figure_World'); w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.30, .30, .30, 1); b.inputs[1].default_value = .36; w.use_fake_user = True


def clean_corners(me, limit=1.5):
    """A few needle triangles at spine and armpit carry stored normals that point far away from the skin and show as specks. In this file they
    follow the skin again. Points, faces and UVs stay, and the Blender masters keep theirs."""
    if not me.has_custom_normals:
        return 0
    n = len(me.loops); c, v, i, z = np.empty(n*3, np.float32), np.empty(len(me.vertices)*3, np.float32), np.empty(n, np.int32), np.empty(len(me.vertices)*3, np.float32); me.corner_normals.foreach_get('vector', c); me.vertex_normals.foreach_get('vector', v); me.loops.foreach_get('vertex_index', i); me.vertices.foreach_get('co', z)
    c = c.reshape(-1, 3); far = np.degrees(np.arccos(np.clip((c*v.reshape(-1, 3)[i]).sum(1), -1, 1))) > limit; bad = np.unique(i[far & (z.reshape(-1, 3)[i, 2] > .1)])
    c[np.isin(i, bad)] = 0.; me.normals_split_custom_set(c.tolist()); me.update(); return len(bad)          # zero = the normal of the skin


def prepare(scene, base, tri, rim_ids, body, head_names, scale=J.HEAD_SIZE, refine=True, fat=True, **k):
    """Everything that does not depend on the panels. Used by this script, by the review stage and by the tests."""
    O, anchor, stand, col = J.append_face(scene); face = O['HS_Face']; O['FACE_PANEL']['Refine'] = float(refine); O['FACE_PANEL'].update_tag()
    clean_corners(body.data); n = np.empty(len(body.data.vertices)*3, np.float32); body.data.vertices.foreach_get('normal', n); A = J.attach(face, base, tri, rim_ids, n.reshape(-1, 3).astype(float), scale, **k)
    old = [scene.objects[x] for x in head_names]; follow = next(o for o in old if o.type == 'MESH' and len(o.data.vertices) > 15000); rig = O['HS_FaceRig (helper, keep)']
    if fat:
        with np.load(HERE/'data/Face_Fat_H2.npz', allow_pickle=False) as d:
            J.fat_keys(face, rig, A, {k: d[k].astype(float) for k in d.files})
    c = J.controls(scene, face, rig, anchor, stand, follow, A, col['HEAD'])
    N = A.neck; up = np.vstack([neck.periodic(N.ur, np.r_[N.ul, N.u], 'linear'), np.eye(len(N.rim))]); t = np.r_[np.zeros(40), N.t, np.ones(len(N.rim))]; gap = np.r_[np.full(40, N.gap.mean()), N.gap, np.zeros(len(N.rim))]
    skin.attributes(face.data, body.data, rim_ids, up, (1-t)*gap, A.ids); fm = next(m for m in face.data.materials if m.name.startswith('HS_Skin')); bm = body.data.materials[0]; skin.blend(fm, bm)
    skin.tint(fm.node_tree, bm.node_tree, c); g = next(x for x in fm.node_tree.nodes if x.type == 'GROUP'); skin.tint_same(fm.node_tree, g, c, bm)
    a = face.data.color_attributes.new('HS_Tissue_View', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile((.40, .39, .38, 1.), (len(face.data.vertices), 1)).astype(np.float32).ravel()); face.data.color_attributes.active_color = a
    h = bpy.data.collections.new(OLD); scene.collection.children.link(h)
    for o in old:
        for q in list(o.users_collection):
            q.objects.unlink(o)
        h.objects.link(o)
    for o in (anchor, stand, c, O['HS_FaceRig (helper, keep)'], *(x for x in O.values() if x.type == 'EMPTY')):
        o.hide_set(True)                                          # helpers: still at work, only out of sight
    h.hide_viewport = h.hide_render = True; col['HAIR'].hide_viewport = col['HAIR'].hide_render = True; bpy.context.view_layer.update(); return O, A, c, col


def build():
    bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=not bpy.app.background)
    sys.path.insert(0, str(HERE.parent/'08_R4_Tissue/blender')); import hs_tissue_lab as T
    if not hasattr(bpy.types.Scene, 'hs_tissue_r4'):
        T.register()
    s = bpy.context.scene; lab, m = T.connect(s); man = lab._runtime(s)[1]; body = T.body_of(s)
    for o in s.objects:
        if o.type == 'LIGHT':
            o.hide_render = o.hide_viewport = True
    prepare(s, np.asarray(m.base, float), m.tri, np.asarray(m.body_rim), body, man['head_objects']); lamps(s)
    old = bpy.data.texts.get('HS_TISSUE_LAB_START.py'); src = old.as_string().replace('folder = here/"blender"', 'folder = here.parent/"08_R4_Tissue/blender"'); old.clear(); old.write(src); old.use_module = True
    for name, text, reg in (('HS_FIGURE_PANEL.py', (HERE/'figure_panel.py').read_text(), True), ('START HERE | Figure', README, False)):
        t = bpy.data.texts.new(name); t.write(text); t.use_module = reg
    for t in list(bpy.data.texts):
        if t.name.startswith('START HERE | Tissue'):
            bpy.data.texts.remove(t)
        elif t.name == 'HS_FaceLab.py':
            t.use_module = True
    import importlib.util
    q = importlib.util.spec_from_file_location('hs_figure_panel', HERE/'figure_panel.py'); P = importlib.util.module_from_spec(q); q.loader.exec_module(P); P.register(); s.camera = bpy.data.objects['HS_Camera']; P.stage(s, 'FACE'); s.name = 'Figure'; s.hs_tissue_r4.head_follow = 1.; s.hs_tissue_r4.folder = ''
    s.hs_body_lab.core_path = '//../03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
    for w in bpy.context.window_manager.windows:
        a = max(w.screen.areas, key=lambda a: a.width*a.height); a.spaces.active.shading.show_object_outline = False; a.spaces.active.overlay.show_relationship_lines = False; r = a.spaces.active.region_3d; r.view_rotation = (.797, .597, .057, .076); r.view_location = (0., 0., .92); r.view_distance = 2.9
    bpy.context.view_layer.objects.active = body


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
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; target = Path(a[0]) if a else HERE/'HS_Figure.blend'; build()
    if bpy.app.background:
        finish(target)
    else:
        def later():
            finish(target); bpy.ops.wm.quit_blender()
        bpy.app.timers.register(later, first_interval=3.)
