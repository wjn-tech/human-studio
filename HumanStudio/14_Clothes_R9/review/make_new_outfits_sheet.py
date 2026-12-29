"""Pictures of the second package of outfits: python review/make_new_outfits_sheet.py FOLDER. Cycles renders of the real models from HS_Character.blend. Pictures that exist are not made again."""
from make_sheets import *                                                                  # noqa: F403

studio((420, 760), 32, True); O['HC floor'].hide_render = False; one, two, three, four = [], [], [], []; now = [None]


def scene(outfit, fig='Model', p='Standing', frame=None):
    if now[0] != (outfit, fig):
        person(fig); dress(outfit); now[0] = (outfit, fig)
    if frame is None:
        s.frame_set(1); pose(p)
    else:
        move(p); s.frame_set(frame)
    bpy.context.view_layer.update()


def close(name, make, turn, at, high, up, size=(520, 400), samples=36):
    f = OUT/f'{name}.jpg'
    if not f.exists():
        make(); s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = samples; near(turn, at, high, up); shot(f); print('PIC', name, flush=True)
    return f


for n, a in (('pilot', 24), ('gown', 338), ('bow', 24)):
    for t in (a, 160 if n != 'gown' else 200):
        one.append((job(f'a_{n}_{t}', lambda: scene(n), (t, .90, 1.95), (440, 760)), C.TITLES[n]+(', back' if t > 100 and t < 300 else '')))
for n, g in (('pilot', ('Slim', 'Heavier')), ('gown', ('Athletic curves', 'Full curves')), ('bow', ('Slim', 'Heavier'))):
    for f in g:
        two.append((job(f'b_{n}_{f.split()[0]}', lambda: scene(n, f), (338 if n == 'gown' else 24, .90, 1.95), (440, 760)), f))
for n, p, fr, v, t, w in (('gown', 'Walk', 11, (118, .85, 1.95), 'Walking: the train follows', 560), ('bow', 'Run', 11, (62, .90, 1.95), 'Running', 480), ('bow', 'Sitting', None, (40, .72, 1.6), 'Sitting', 480), ('pilot', 'Run', 5, (52, .90, 1.95), 'Running: plates stay stiff', 480), ('pilot', 'Sitting', None, (40, .72, 1.6), 'Sitting', 480)):
    three.append((job(f'c_{n}_{p}', lambda: scene(n, 'Model', p, fr), v, (w, 700)), t))
four += [(close('d_0', lambda: scene('pilot'), 62, (.16, .0, 1.36), .34, .06), 'Plates, straps, undersuit'), (close('d_1', lambda: scene('pilot'), 48, (.06, -.02, .11), .34, .10), 'The boots of the original, on her feet'), (close('d_2', lambda: scene('bow'), 30, (.08, -.05, 1.02), .40, .05), 'Knit, buttons, pocket'), (close('d_3', lambda: scene('bow'), 205, (.0, .1, .86), .62, .05), 'Pleats')]
f = OUT/'d_4.jpg'
if not f.exists():
    scene('pilot'); now[0] = None; x = C.mesh_of('pilot'); keep = list(x.data.materials); wire('pilot'); m = bpy.data.materials['HC wire']; x.data.materials[0] = m; s.render.resolution_x, s.render.resolution_y = 520, 400; near(30, (.0, .0, 1.0), .95, .05); shot(f); x.data.materials[0] = keep[0]; print('PIC d_4', flush=True)
four.append((f, 'The mesh, 44,900 triangles'))
sheet('R9_9_New_outfits', 'Three new outfits, rebuilt as light models: they follow every figure, pose and movement', [(620, one), (520, two), (560, three), (300, four)])
