"""Pictures of the finished character file for the review: python review/make_sheets.py FOLDER. Every picture is a Cycles render of the real models in the neutral studio, she always wears the sportswear. Pictures that exist are not made again.
sheet_faces: before and now. sheet_looks: ready looks and faces. sheet_details: close views, feelings, whole figure, game engine."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(HERE/'review'), str(ROOT/'11_Rig_R5')]; sys.dont_write_bytecode = True
import studio as T                                                                         # noqa: E402
from mathutils import Vector                                                               # noqa: E402
from skin import blend as K, values as V                                                   # noqa: E402
import bpy                                                                                 # noqa: E402

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SMILE = {**{f'mouthSmile{s}': .8 for s in ('Left', 'Right')}, **{f'cheekSquint{s}': .7 for s in ('Left', 'Right')}, 'jawOpen': .22, **{f'mouthUpperUp{s}': .3 for s in ('Left', 'Right')}}
SHUT = dict(eyeBlinkLeft=1., eyeBlinkRight=1.)
# name: (size, samples, face, look, changes, expression, view)          view: turn, distance, height below the eyes, sideways, lens
HEAD, EYE, LIPS = (25, .75, -.035, 0., 85), (15, .30, -.005, .02, 85), (12, .30, -.060, 0., 85)
S = {
    'now1': ((620, 760), 48, 1, 'Soft glam', {}, None, HEAD), 'now4': ((620, 760), 48, 4, 'Soft glam', {}, None, HEAD), 'now_eye': ((620, 760), 48, 1, 'Soft glam', {}, None, EYE), 'now_bare': ((620, 760), 48, 1, 'Bare skin', {}, None, HEAD),
    **{f'look_{n}': ((520, 640), 40, f, n, {}, None, (18 if i % 2 else -18, .70, -.035, 0., 85)) for i, (n, f) in enumerate((('Natural', 1), ('Evening', 2), ('Porcelain', 4), ('Rose', 3), ('Sport', 1), ('Sun kissed', 2), ('Honey', 3), ('Ebony', 1), ('Bare skin', 4), ('Soft glam', 3)))},
    'd_eye': ((760, 560), 56, 1, 'Evening', {}, None, (8, .19, .004, .031, 85)), 'd_shut': ((760, 560), 56, 1, 'Evening', {}, SHUT, (8, .19, .004, .031, 85)), 'd_lips': ((760, 560), 56, 1, 'Rose', {}, None, (12, .19, -.066, 0., 85)), 'd_freckles': ((760, 560), 56, 1, 'Bare skin', dict(freckles=.75, mark=.9, mark_x=.52, mark_y=-.14), None, (14, .32, -.036, 0., 85)),
    'd_calm': ((520, 640), 40, 1, 'Natural', {}, None, (12, .66, -.035, 0., 85)), 'd_laugh': ((520, 640), 40, 1, 'Natural', dict(feel=1.), SMILE, (12, .66, -.035, 0., 85)), 'd_sport': ((520, 640), 40, 1, 'Sport', dict(flush=.9), None, (12, .66, -.035, 0., 85)), 'd_old': ((520, 640), 40, 1, 'Natural', dict(lines=1., pores=1.1, regions=1.5, lip_blood=.5), None, (12, .66, -.035, 0., 85)),
    'b_fair': ((420, 900), 40, 1, 'Soft glam', {}, None, 28), 'b_sun': ((420, 900), 40, 2, 'Sun kissed', {}, None, 28), 'b_ebony': ((420, 900), 40, 1, 'Ebony', {}, None, 28), 'b_back': ((420, 900), 40, 1, 'Soft glam', {}, None, 152),
}


def renders():
    from rig import face_blend as FB
    T.load(); T.setup((620, 760), 40); T.lights(T.head()+Vector((0, .03, -.035))); L = [bpy.data.objects['R7_'+n] for n in 'KFR']; near = [(o.location.copy(), o.rotation_euler.copy(), o.data.energy, o.data.size) for o in L]; s = bpy.context.scene
    for n, (size, samples, who, look, more, feel, view) in S.items():
        f = OUT/f'{n}.jpg'
        if f.exists():
            continue
        body = isinstance(view, int); s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = samples; K.put({**V.look(look), **more}); T.person(who); FB.apply(feel or {}); bpy.data.collections['HAIR'].hide_render = not body
        for o, (p, r, e, q) in zip(L, near):
            t = T.head()+Vector((0, .03, -.035)); k = 2.2 if body else 1.; o.location = (Vector((0, 0, .85)) if body else t)+(p-t)*k; o.rotation_euler = r; o.data.energy = e*k*k; o.data.size = q*k
        if body:
            T.camera(Vector((0, 0, .85)), view, 4.2, 85)
        else:
            turn, dist, down, side, lens = view; T.camera(T.head()+Vector((side, .03 if dist > .5 else 0., down)), turn, dist, lens)
        T.shot(f); print('PIC', n, flush=True)


def sheet(name, title, rows, gap=14):
    """rows: [(height, [(file, words), ...]), ...]"""
    from PIL import Image, ImageDraw, ImageFont
    font = lambda s, b=False: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf', s); parts = []
    for h, cells in rows:
        x = []
        for f, words in cells:
            im = Image.open(f).convert('RGB'); im = im.resize((round(im.width*h/im.height), h), Image.LANCZOS); x.append((im, words))
        parts.append((h, x))
    w = max(sum(i.width for i, _ in x)+gap*(len(x)+1) for _, x in parts); H = 74+sum(h+44 for h, _ in parts)+gap; page = Image.new('RGB', (w, H), (34, 35, 37)); d = ImageDraw.Draw(page); d.text((gap, 20), title, font=font(30, True), fill=(235, 235, 235)); y = 74
    for h, x in parts:
        px = (w-sum(i.width for i, _ in x)-gap*(len(x)-1))//2
        for im, words in x:
            page.paste(im, (px, y)); d.text((px+2, y+h+8), words, font=font(19), fill=(205, 205, 205)); px += im.width+gap
        y += h+44
    page.save(OUT/f'{name}.jpg', quality=92); print('SHEET', name, page.size, flush=True)


def sheets(old=None, engine=None):
    p = lambda n: OUT/f'{n}.jpg'
    if old:
        sheet('sheet_faces', 'Skin and face colours: before and now, same light, same camera', [(620, [(old/'b1_25.jpg', 'Before: face 1'), (p('now1'), 'Now: face 1, look Soft glam'), (old/'b4_25.jpg', 'Before: face 4'), (p('now4'), 'Now: face 4, look Soft glam')]), (620, [(old/'b1_eye.jpg', 'Before: eye'), (p('now_eye'), 'Now: eye'), (p('now_bare'), 'Now: no makeup, nothing hidden')])])
    L = [n for n in S if n.startswith('look_')]; sheet('sheet_looks', 'Ready looks: one click each, here on the four faces', [(520, [(p(n), n[5:]+f'  (face {S[n][2]})') for n in L[:5]]), (520, [(p(n), n[5:]+f'  (face {S[n][2]})') for n in L[5:]])])
    last = [(p(n), t) for n, t in (('b_fair', 'One skin from head to toe'), ('b_back', 'From behind'), ('b_sun', 'Sun kissed'), ('b_ebony', 'Ebony'))]
    if engine:
        last += [(engine, 'The exported file in the game engine Godot')]
    sheet('sheet_details', 'Close views, feelings, whole figure', [(430, [(p('d_eye'), 'Evening: eye'), (p('d_shut'), 'Evening: lid closed'), (p('d_lips'), 'Rose: lips'), (p('d_freckles'), 'No makeup: freckles, beauty mark, pores')]), (560, [(p('d_calm'), 'Natural, calm'), (p('d_laugh'), 'Laughing brings blood to the cheeks'), (p('d_sport'), 'After sport: flushed and shiny'), (p('d_old'), 'Fine lines and stronger pores')]), (760, last)])


if __name__ == '__main__':
    renders(); sheets(Path(sys.argv[2]) if len(sys.argv) > 2 else None, Path(sys.argv[3]) if len(sys.argv) > 3 else None)
