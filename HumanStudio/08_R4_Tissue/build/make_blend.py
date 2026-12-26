"""Make HS_Tissue_Lab_R4_5b.blend from the authoritative master. The master is opened, never saved.
    blender Female_Integrated_Master_V2.blend --python build/make_blend.py -- [OUT.blend]
The copy leaves out two hidden, heavy reference objects (high-poly art master, old training suit). Both stay in the master."""
import sys
from pathlib import Path
import bpy
HERE = Path(__file__).resolve().parents[1]
CORE = '//../03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
START = '''"""Starts the Tissue Lab panel from the project folder. Runs only if you allow scripts in this file.
Other way: install blender/hs_tissue_lab_r4_5b.zip in Edit > Preferences > Add-ons > Install from Disk."""
import sys
from pathlib import Path
import bpy


def register():
    here = Path(bpy.path.abspath("//")); folder = here/"blender"
    if hasattr(bpy.types.Scene, "hs_tissue_r4") or not (folder/"hs_tissue_lab/__init__.py").is_file():
        return
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
    import hs_tissue_lab
    hs_tissue_lab.register()


def unregister():
    pass


if __name__ == "__main__":
    register()
'''
README = """HUMAN STUDIO  R4.5b  TISSUE LAB        R4.1 to R4.5b and the model figure approved

1. Put the mouse over the 3D view and press N. Open the tab Human Studio, then Tissue Lab R4.
2. Press Connect. If Blender blocked the start script, open the tab Scripting, choose the text HS_TISSUE_LAB_START.py and press Run.
3. Press one of the builds (the file starts as the model figure, First body is the body of the master) or move the four sliders under Build. They set muscle, body fat and where both sit.
   Breast size: at zero it follows the body fat. Left is the smallest, right the largest for this body.
   Fat goes from -1 to 2. From 1 to 2 the figure gets heavy. Definition shows the fine lines between the muscles.
4. Keep the weight: body fat follows by itself while you change muscle or the build. Compare people of the same weight.
5. Areas act on each other: switch it off to see the plain addition of R4.3.
6. Smooth: hides the edges that some Body Lab sliders leave. Where muscle or fat is, everywhere, or off.
7. Single muscles and Single fat areas open the 24 sliders for fine tuning on top.
8. The Body Lab sliders for height, waist and so on work at the same time.
9. Look at the data shows every stored field in colour on the body.

Neck, head, hands and feet are not moved by any tissue slider. The weight is an estimate from the volume of the figure.
Full notes: docs/R4_5b_BREASTS.md
"""


def prepare():
    for n in ('Body Art Master | R9 final axilla', 'Training suit | static source cutout, not a fit system'):
        o = bpy.data.objects.get(n)
        if o:
            d = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if d.users == 0:
                bpy.data.meshes.remove(d)
    for name, text, reg in (('HS_TISSUE_LAB_START.py', START, True), ('START HERE | Tissue Lab R4.5b', README, False)):
        t = bpy.data.texts.get(name) or bpy.data.texts.new(name); t.clear(); t.write(text); t.use_module = reg
    sys.path.insert(0, str(HERE/'blender')); sys.dont_write_bytecode = True
    import hs_tissue_lab as T
    if not hasattr(bpy.types.Scene, 'hs_tissue_r4'):
        T.register()
    s = bpy.context.scene; T.connect(s); T.set_values(s, {}); T.apply(s, True); T.readout(s); s.hs_body_lab.core_path = CORE; s.hs_tissue_r4.status = ''
    b = T.body_of(s); s.name = 'Tissue Lab R4.5b'
    for o in s.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = b
    for w in bpy.context.window_manager.windows:
        areas = sorted(w.screen.areas, key=lambda a: -a.width*a.height); big = areas[0]; big.type = 'VIEW_3D'; sp = big.spaces.active; sp.show_region_ui = True; sp.show_region_toolbar = False
        sh = sp.shading; sh.type = 'SOLID'; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (.62, .62, .62); sh.show_cavity = True; sh.cavity_type = 'WORLD'; sp.overlay.show_floor = False; sp.overlay.show_axis_x = sp.overlay.show_axis_y = False; sp.overlay.show_extras = False; sp.overlay.show_cursor = False; sp.clip_start = .01
        r = sp.region_3d; r.view_perspective = 'PERSP'; r.view_rotation = (.797, .597, .057, .076); r.view_location = (0., 0., .92); r.view_distance = 2.9; sp.lens = 60
    T.show_map(s, 'COVER')


def finish(out):
    """Second step, after the window has drawn the panel once: open on its tab, then save."""
    for w in bpy.context.window_manager.windows:
        for r in max(w.screen.areas, key=lambda a: a.width*a.height).regions:
            if r.type == 'UI':
                try:
                    r.active_panel_category = 'Human Studio'
                except (AttributeError, TypeError):
                    pass
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True); print('SAVED', out, Path(out).stat().st_size)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; target = Path(a[0]) if a else HERE/'HS_Tissue_Lab_R4_5b.blend'; prepare()
    if bpy.app.background:
        finish(target)
    else:
        def later():
            finish(target); bpy.ops.wm.quit_blender()
        bpy.app.timers.register(later, first_interval=3.)
