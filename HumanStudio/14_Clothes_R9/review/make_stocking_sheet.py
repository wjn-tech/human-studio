"""Pictures of the stockings: python review/make_stocking_sheet.py FOLDER. Cycles renders of the real models from HS_Character.blend, always dressed. Pictures that exist are not made again."""
from make_sheets import *                                                                  # noqa: F403
from clothes import stockings as S                                                         # noqa: E402

studio((420, 760), 32, True); O['HC floor'].hide_render = False; one, two, three = [], [], []; now = [None]


def dressed(outfit, fig='Model', p='Standing', **q):
    if now[0] != (outfit, fig):
        person(fig); wear(*([outfit] if outfit else [])); now[0] = (outfit, fig)
    S.put(s, q); pose(p)


L = lambda n, **q: {**S.look(n), **q}
for k, (n, t, o, q, turn) in enumerate((('Sheer black', 'Sheer black, 15 den, lace', None, {}, 28), ('Back seam', 'Back seam, darker heel and toe', None, {}, 152), ('Nude tights', 'Nude tights, 10 den', 'knit', {}, 28), ('Opaque tights', 'Opaque tights, 90 den', 'knit', {}, 28), ('Fishnet', 'Fishnet', 'knit', {}, 28), ('Dots', 'Dots, 12 den', 'knit', {}, 28), ('Ribbed over-knee', 'Ribbed over-knee', 'knit', {}, 28), ('White knee socks', 'White knee socks', 'knit', {}, 28))):
    one.append((job(f'k_{k}', lambda: dressed(o, **L(n, **q)), (turn, .90, 1.96), (330, 760)), t))
for k, (t, o, fig, q, p, v) in enumerate((('Slim', None, 'Slim', L('Ribbed over-knee', kind='THIGH', colour=(.16, .02, .03)), 'Standing', (28, .90, 1.96)), ('Full curves', None, 'Full curves', L('Ribbed over-knee', kind='THIGH', colour=(.16, .02, .03)), 'Standing', (28, .90, 1.96)), ('Heavier: the band presses in more', None, 'Heavier', L('Ribbed over-knee', kind='THIGH', colour=(.16, .02, .03)), 'Standing', (28, .90, 1.96)), ('Sitting', 'knit', 'Model', L('Sheer black', kind='TIGHTS'), 'Sitting', (42, .70, 1.80)), ('Below the armoured dress, in boots', 'qipao_armor', 'Model', L('Sheer black', kind='TIGHTS', denier=25.), 'Standing', (30, .96, 2.02)), ('Below the trench coat', 'coat', 'Model', L('Back seam', kind='TIGHTS'), 'Standing', (150, .90, 1.96)))):
    two.append((job(f'f_{k}', lambda: dressed(o, fig, p, **q), v, (440, 760)), t))


def near(n, turn, at, height, up, name, **q):
    def make():
        dressed(None, 'Model', 'Standing', **L(n, **q))
    f = OUT/f'{name}.jpg'
    if not f.exists():
        s.render.resolution_x, s.render.resolution_y = 520, 400; s.cycles.samples = 40; make(); camera(turn, at[2], height); t = Vector(at); a = math.radians(turn); d = height*70/24; s.camera.location = t+Vector((math.sin(a)*d, -math.cos(a)*d, up)); s.camera.rotation_euler = (t-s.camera.location).to_track_quat('-Z', 'Y').to_euler(); shot(f); print('PIC', name, flush=True)
    return f


three += [(near('Fishnet', -22, (.10, -.05, .06), .20, .14, 'n_0'), 'One smooth foot over all toes'), (near('Back seam', 140, (.10, .0, .10), .30, .06, 'n_1'), 'Seam and heel'), (near('Dots', 35, (.09, .0, .42), .34, .02, 'n_2'), 'Dots, darker towards the edge like real knit'), (near('Sheer black', 62, (.06, 0, .60), .36, .02, 'n_3'), 'Lace band, own drawing')]
f = OUT/'n_4.jpg'
if not f.exists():
    dressed(None, 'Model', 'Standing', **L('Opaque tights')); o = S.on(); m = bpy.data.materials.new('HC net view'); m.use_nodes = True; t = m.node_tree; w = t.nodes.new('ShaderNodeWireframe'); w.inputs[0].default_value = .0006; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (.62, .60, .57, 1); x.inputs[7].default_value = (.01, .01, .02, 1); t.links.new(w.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); keep = o.data.materials[0]; o.data.materials[0] = m; s.render.resolution_x, s.render.resolution_y = 520, 400; camera(20, .24, .56); shot(f); o.data.materials[0] = keep; print('PIC n_4', flush=True)
three.append((f, 'The mesh, 18,000 to 29,000 triangles for both legs')); sheet('R9_6_Stockings', 'Stockings and tights: follow the skin on every figure, no simulation needed', [(620, one), (560, two), (330, three)])
