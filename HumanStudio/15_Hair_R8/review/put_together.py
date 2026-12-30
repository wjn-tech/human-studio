"""Puts the rendered pictures together: python review/put_together.py FOLDER (needs Pillow)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

F, O = Path(sys.argv[1]), Path(__file__).parent/'sheets'; font = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', n)


def sheet(name, title, rows, w=440, h=470, note=''):
    m = 14; n = max(len(r) for r in rows); W, Hh = n*(w+m)+m, 74+len(rows)*(h+44)+(34 if note else 8); im = Image.new('RGB', (W, Hh), (246, 246, 246)); d = ImageDraw.Draw(im); d.text((m, 18), title, (25, 25, 28), font(32))
    for j, r in enumerate(rows):
        for i, (f, t, *box) in enumerate(r):
            p = Image.open(F/f).convert('RGB'); b = box[0] if box else (0, 0, p.width, int(p.width*h/w)); x, y = m+i*(w+m), 74+j*(h+44); im.paste(p.crop(b).resize((w, h), Image.LANCZOS), (x, y)); d.text((x+2, y+h+8), t, (40, 40, 44), font(19))
    if note:
        d.text((m, Hh-32), note, (90, 90, 95), font(17))
    im.save(O/name, quality=91); print(name, im.size)


sheet('R8_1_Hairstyles.jpg', 'Thirteen hairstyles', [[('s_waves_24.png', 'Long soft waves, chestnut'), ('s_half_22.png', 'Half up, honey'), ('s_half_140.png', 'Half up from behind'), ('s_sleek_-22.png', 'Sleek and straight, black'), ('s_layers_16.png', 'Layers, curtain fringe, caramel')], [('s_fringe_20.png', 'Full fringe, dark brown'), ('s_beach_-24.png', 'Tousled, blonde'), ('s_bob_28.png', 'Bob, burgundy'), ('s_curls_18.png', 'Full curls, copper'), ('s_pixie_30.png', 'Short crop, platinum')], [('s_ponytail_60.png', 'High ponytail, brown'), ('s_twins_16.png', 'Twin tails, rose'), ('s_bun_125.png', 'Low bun, auburn'), ('s_braid_-28.png', 'Side braid, ash'), ('s_braid_150.png', 'Side braid from behind')]], note='Rendered in Blender Cycles from the project\'s own models, 75,000 strands each. No image generator, no retouching.')
sheet('R8_2_In_movement.jpg', 'Hair in movement and with clothes', [[('l_Run.png', 'Run'), ('l_Jump.png', 'Jump, in the air'), ('l_Turn.png', 'Turn'), ('l_sitting.png', 'Sitting')], [('l_coat.png', 'On the trench coat'), ('l_gown.png', 'With the evening gown'), ('l_pilot.png', 'With the pilot armour'), ('l_qipao_flower.png', 'With the embroidered dress')]], h=520)
g = lambda k: (330, 60, 810, 570)
sheet('R8_3_For_games.jpg', 'Light version for games: strips with one painted texture', [[('g_waves_0.png', 'Near: 19,414 triangles'), ('g_waves_1.png', 'Middle: 8,056 triangles'), ('g_waves_2.png', 'Far: 2,346 triangles'), ('g_bob_0.png', 'Bob, near: 19,090 triangles')], [('../gh_a/g0.png', 'In the game engine Godot, walking', g(0)), ('../gh_a/g2.png', 'From behind', g(0)), ('../gh_b/g0.png', 'Bob in Godot', g(0)), ('../gh_b/g1.png', 'From the side', g(0))]])
sheet('R8_4_Close.jpg', 'Close', [[('c_waves.png', 'Long soft waves, chestnut')]], w=1000, h=1000)
