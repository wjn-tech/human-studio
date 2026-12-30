"""Small pictures of the hairstyles for the buttons of the tab Hair: data/pictures/<style>.jpg.   python build/make_pictures.py [styles]  (bpy 4.3)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review'))
from hair_bench import H, O, bpy, hair, near, pose, s, studio                              # noqa: E402

VIEW = dict(waves=22, half=128, sleek=-20, layers=20, fringe=16, beach=-24, bob=28, curls=20, pixie=30, ponytail=105, twins=18, bun=122, braid=-28)
if __name__ == '__main__':
    pose('Standing'); studio((224, 256), 40, True)
    for n in sys.argv[1:] or H.D.TITLES:
        hair(n, '', amount=1.2, thick=.95); near(VIEW[n], (0, .02, 1.585 if n in ('pixie', 'bun', 'bob') else 1.55), .36 if n in ('pixie', 'bun', 'bob') else .47, .02); s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 88; s.render.filepath = str(HERE/f'data/pictures/{n}.jpg'); bpy.ops.render.render(write_still=True); print('PICTURE', n, flush=True)
