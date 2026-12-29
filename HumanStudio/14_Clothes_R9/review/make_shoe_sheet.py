"""Pictures of the shoes: python review/make_shoe_sheet.py FOLDER. Cycles renders of the real models from HS_Character.blend, always dressed. Pictures that exist are not made again."""
from make_sheets import *                                                                  # noqa: F403
from clothes import shoes as F                                                             # noqa: E402
from clothes import stockings as S                                                         # noqa: E402

studio((420, 760), 32, True); O['HC floor'].hide_render = False; one, two, three, four = [], [], [], []; now = [None]


def dressed(outfit, fig='Model', p='Standing', shoe=None, colours=None, legs=None, frame=None):
    if now[0] != (outfit, fig):
        person(fig) if fig in FIG or fig in ('Model', 'Full curves') else figure({}, fig if isinstance(fig, dict) else {}); wear(*([outfit] if outfit else [])); now[0] = (outfit, fig)
    S.put(s, legs); F.change(s, shoe, colours); F.follow()
    if frame is None:
        pose(p)
    else:
        move(p); s.frame_set(frame)
    bpy.context.view_layer.update()


def close(name, make, turn, at, high, up, size=(520, 400), samples=40):
    f = OUT/f'{name}.jpg'
    if not f.exists():
        make(); s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = samples; near(turn, at, high, up); shot(f); print('PIC', name, flush=True)
    return f


VIEW = dict(skate=(38, .25), runner=(-62, .25), high_top=(32, .32), slipper=(40, .25), slides=(-50, .25), pumps=(-66, .27), sandals=(48, .29), flats=(-40, .25), loafers=(42, .25), boots=(-64, .36))
for n, (turn, high) in VIEW.items():
    one.append((close(f's_{n}', lambda: dressed(None, shoe=n), turn, (.03 if turn > 0 else -.03, -.045, high*.27), high, .10), F.TITLES[n]))
for k, (t, o, n, c, legs, p, fr, v) in enumerate((('Jeans, skate shoes', 'casual', 'skate', None, None, 'Standing', None, (28, .90, 1.96)), ('Sportswear, running shoes', None, 'runner', [(.03, .03, .035), (.62, .10, .05), (.86, .86, .84), (.80, .80, .78)], None, 'Run', 5, (62, .90, 2.0)), ('Knit dress, tights, high heels', 'knit', 'pumps', None, S.look('Opaque tights'), 'Standing', None, (28, .93, 2.02)), ('Walking in heels', 'knit', 'pumps', [(.012, .011, .012), (.012, .011, .012), (.012, .011, .012), (.45, .30, .20)], S.look('Sheer black'), 'Walk', 9, (70, .93, 2.02)), ('Trench coat, ankle boots', 'coat', 'boots', None, S.look('Opaque tights'), 'Standing', None, (32, .92, 2.0)), ('Embroidered dress, sandals', 'qipao_flower', 'sandals', None, None, 'Standing', None, (28, .93, 2.02)), ('Sitting in loafers', 'knit', 'loafers', None, S.look('White knee socks'), 'Sitting', None, (42, .70, 1.80)))):
    two.append((job(f'o_{k}', lambda: dressed(o, 'Model', p, n, c, legs, fr), v, (400, 760)), t))
RED = {'skate': [(.30, .035, .025), (.70, .66, .57), (.80, .77, .70), (.80, .77, .70)], 'pumps': [(.50, .30, .20), (.50, .30, .20), (.10, .06, .04), (.60, .45, .33)], 'slides': [(.10, .22, .34), (.10, .22, .34), (.70, .72, .72), (.7, .7, .7)]}
three += [(close('c_0', lambda: dressed(None, shoe='skate', colours=RED['skate']), -64, (-.03, -.045, .068), .25, .06), 'Four free colours for every shoe'), (close('c_1', lambda: dressed(None, shoe='pumps', colours=RED['pumps']), 150, (.03, .0, .075), .27, .10), 'The heel, 7.5 cm'), (close('c_2', lambda: dressed(None, 'Model', 'Walk', 'runner', None, None, 18), 84, (.0, .30, .09), .30, .04), 'The sole bends at the ball'), (close('c_3', lambda: dressed(None, shoe='high_top'), 14, (.10, -.06, .085), .20, .16), 'Laces, seams, leather'), (close('c_4', lambda: dressed(None, shoe='loafers'), 50, (.10, -.07, .035), .15, .10), 'Seams and saddle')]
f = OUT/'c_5.jpg'
if not f.exists():
    dressed(None, shoe='high_top'); o = F.on(); m = bpy.data.materials.new('HC net view'); m.use_nodes = True; t = m.node_tree; w = t.nodes.new('ShaderNodeWireframe'); w.inputs[0].default_value = .00045; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (.62, .60, .57, 1); x.inputs[7].default_value = (.01, .01, .02, 1); t.links.new(w.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); keep = o.data.materials[0]; o.data.materials[0] = m; s.render.resolution_x, s.render.resolution_y = 520, 400; near(-62, (-.03, -.045, .085), .30, .10); shot(f); o.data.materials[0] = keep; print('PIC c_5', flush=True)
three.append((f, 'The mesh, 13,000 to 36,000 triangles a pair'))
sheet('R9_7_Shoes', 'Shoes: ten own designs, they follow every foot, pose and movement', [(330, one[:5]), (330, one[5:]), (620, two), (300, three)])
