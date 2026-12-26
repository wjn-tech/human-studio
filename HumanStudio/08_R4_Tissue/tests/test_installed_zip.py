"""Install the zip into an empty Blender profile and use it on a file opened with scripts blocked.
    BLENDER_USER_RESOURCES=<empty folder> blender -b --python tests/test_installed_zip.py -- FILE.blend"""
import sys
from pathlib import Path
import bpy
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; F = sys.argv[sys.argv.index('--')+1]; bad = []


def ok(n, c, note=''):
    print(('ok   ' if c else 'FAIL ')+n, note); bad.extend([] if c else [n])


bpy.ops.preferences.addon_install(filepath=str(ROOT/'blender/hs_tissue_lab_r4_5b.zip'), overwrite=True); r = bpy.ops.preferences.addon_enable(module='hs_tissue_lab')
import hs_tissue_lab as T                                                                   # noqa: E402
ok('zip installs and enables', r == {'FINISHED'} and ROOT not in Path(T.__file__).resolve().parents, T.__file__)
bpy.context.preferences.filepaths.use_scripts_auto_execute = False; bpy.ops.wm.open_mainfile(filepath=F, use_scripts=False, load_ui=False); sc = bpy.context.scene; q = sc.hs_tissue_r4
ok('settings start as the model figure, all other sliders at zero', T.values(sc) == {'model_figure': 1.} and T.linked(sc) is None)
b = next(o for o in sc.objects if o.name.startswith('Body Canonical')); n = len(b.data.vertices)


def co():
    a = np.empty(n*3, np.float32); b.data.vertices.foreach_get('co', a); return a


rest = co(); bpy.ops.hs_tissue_r4.connect(); lab, m = T.linked(sc); ok('Connect finds the project next to the file', T.linked(sc) is not None and np.array_equal(co(), rest), str(T.project_folder(sc))[-28:])
q.fat_abdomen = .6; q.muscle_quadriceps = .5; v, _ = m.deform({}, T.values(sc)); ok('sliders move the body', np.array_equal(co(), v.astype(np.float32).ravel()) and not np.array_equal(co(), rest))
bpy.ops.hs_tissue_r4.show(which='ALL_MUSCLES'); bpy.ops.hs_tissue_r4.hide(); bpy.ops.hs_tissue_r4.reset(which='ALL'); ok('reset gives the start figure', np.array_equal(co(), rest))
bpy.ops.preferences.addon_disable(module='hs_tissue_lab'); ok('disabling leaves the file usable', not hasattr(bpy.types.Scene, 'hs_tissue_r4') and hasattr(bpy.types.Scene, 'hs_body_lab'))
print('installed zip:', 'passed' if not bad else bad, 'in Blender', bpy.app.version_string)
if bad:
    raise SystemExit(1)
