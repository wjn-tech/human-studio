"""Small pictures for the buttons of the tabs Skin and Face Lab, rendered from HS_Character.blend.   blender -b --python review/make_thumbs.py"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(HERE/'review')]; sys.dont_write_bytecode = True
import bpy
import studio as T
from mathutils import Vector
from skin import blend as K, values as V

T.load(); OUT = HERE/'data/thumbs'; OUT.mkdir(exist_ok=True); fp = bpy.data.objects['FACE_PANEL']; START = {k: fp[k] for k in fp.keys() if isinstance(fp[k], (int, float))}
if 'HS_SKIN' not in bpy.data.objects:
    K.build(bpy.context.scene, bpy.data.collections['SKELETON'])
s = T.setup((160, 160), 40, hair=True); s.render.image_settings.file_format = 'PNG'; T.person(1); t = T.head()+Vector((0, .02, -.030)); T.lights(t)


def shot(name):
    T.camera(t, 14, .62, 85); s.render.filepath = str(OUT/f'{name}.png'); bpy.ops.render.render(write_still=True)


def face(d):
    for k, x in {**START, **d}.items():
        if k in fp.keys():
            fp[k] = type(START.get(k, 0.))(x)
    fp.update_tag(); bpy.context.view_layer.update()


for n in V.LOOKS:
    K.put(V.look(n)); shot('HS_Look_'+n)
K.put(V.START)
for i, n in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4')):
    face({f'Preset_{m}': float(i == j) for j, m in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4'))}); shot('HS_Thumb_'+n)
for f in sorted((ROOT/'01_Face_R9/characters').glob('*.json')):
    d = json.loads(f.read_text()); face(d.get('values', d)); shot('HS_Char_'+d.get('name', f.stem))
