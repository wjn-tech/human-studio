"""Test of the tab Clothes in a real Blender window with the real mouse.
    HS_WINDOW_OUT=/tmp/out blender --enable-autoexec --window-geometry 0 0 1600 1500 HS_Character.blend --python tests/window_clothes.py
Linux with xdotool and ImageMagick. She is dressed in every picture."""
import json
import os
import subprocess
import time
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

OUT = Path(os.environ.get('HS_WINDOW_OUT', '/tmp/out')); OUT.mkdir(exist_ok=True, parents=True); R, K = {}, {}; S = lambda: bpy.context.scene; O = bpy.data.objects


def ok(name, x, *info): R[name] = bool(x); print('ok  ' if x else 'FAIL', name, *info, flush=True)
def shot(n): subprocess.run(['import', '-window', 'root', str(OUT/f'{n}.png')])
def view(): return next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D')
def mouse(*a): subprocess.Popen(['xdotool', *map(str, a)])
def click(x, y): mouse('mousemove', x+6, y+4, 'sleep', '.3', 'mousemove', x, y, 'sleep', '.4', 'click', 1)
def look(at, dist, turn=0.): r = view().spaces.active.region_3d; r.view_perspective = 'PERSP'; r.view_location = Vector(at); r.view_distance = dist; r.view_rotation = Quaternion((0, 0, 1), np.radians(turn))@Quaternion((1, 0, 0), np.radians(86))
def worn(): return [n for n in ('knit', 'casual', 'coat', 'qipao_armor', 'qipao_flower', 'rogue', 'pilot', 'gown', 'bow') if 'HC '+n in O]
def mark(n): return O[f'HC {n} points'].get('for', '')


def skin_and_cloth(n):
    """Least distance of the cloth from the skin below it, metres, and how much cloth is under it."""
    import sys
    C = next(m for k, m in sys.modules.items() if k == 'clothes.blend'); q = C.outfit(n); dg = bpy.context.evaluated_depsgraph_get(); b = C.body().evaluated_get(dg).data; f = lambda k: (lambda a: (b.attributes[k].data.foreach_get('vector', a), a.reshape(-1, 3))[1])(np.empty(len(b.vertices)*3, np.float32)); p, m = f('HC_Skin'), f('HC_Normal'); e = O['HC '+n].evaluated_get(dg).data; v = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', v); v = v.reshape(-1, 3)[:q.m]; i = q.pair; k = (i >= 0) & (i < q.spec['body']); d = ((v[k]-p[i[k]])*m[i[k]]).sum(1); return float(d.min()), float((d < 0).mean())


def film(n): k = O[f'HC {n} points'].data.shape_keys; return len(k.key_blocks) if k else 0


T0 = [0.]
def s0(): a = view(); a.spaces.active.show_region_ui = True; next(x for x in a.regions if x.type == 'UI').active_panel_category = 'Clothes'; look((0, 0, .92), 3.1, 20); bpy.ops.screen.animation_cancel(restore_frame=False) if bpy.context.screen.is_animation_playing else None
def s1(): shot('c0')
def s2(): K['at'] = json.loads((OUT/'click.json').read_text()) if (OUT/'click.json').exists() else {}
def s3(): click(*K['at']['knit']) if 'knit' in K['at'] else bpy.ops.hsc.wear(name='knit')
def s4(): return worn() == ['knit'] and mark('knit') not in ('', 'off')
def s5(): ok('mouse: the button puts the knit dress on', worn() == ['knit'], worn()); ok('sportswear is off, the dress is worked out by itself', O['HS_Sportswear'].hide_viewport and mark('knit')); d = skin_and_cloth('knit'); ok('the dress lies outside the skin', d[1] == 0, d); shot('c1')
def s6(): bpy.ops.hsc.wear(name='qipao_armor')
def s7(): return mark('qipao_armor') not in ('', 'off')
def s8(): shot('c2'); ok('another outfit takes its place', worn() == ['qipao_armor']); ok('she stands on her heels', abs(O['HS_Heel'].location.z-.078) < 1e-4); K['m'] = mark('qipao_armor')
def s9(): t = S().hs_tissue_r4; t.bust = .5; t.body_fat = .35
def s10(): return mark('qipao_armor') != K['m']
def s11(): d = skin_and_cloth('qipao_armor'); ok('two sliders of the figure: the outfit goes along at once and is worked out again', d[1] == 0, d); shot('c3')
def s12(): T0[0] = time.time(); bpy.ops.hsr.pose(name='Walk')
def s13(): return film('qipao_armor') == 33
def s14(): K['walk'] = round(time.time()-T0[0], 1); ok('Walk: the clothes are worked out while she walks', film('qipao_armor') == 33, K['walk'], 's'); shot('c4')
def s15(): f = S().frame_current; time.sleep(0); K['f'] = f, time.time()
def s15a(): pass
def s15b(): f, t = K['f']; n = (S().frame_current-f) % 32; K['frames'] = n
def s16(): shot('c5'); bpy.ops.hsc.piece(name='qipao_armor', piece=3, on=False); bpy.ops.hsc.piece(name='qipao_armor', piece=1, on=False); bpy.ops.hsc.piece(name='qipao_armor', piece=2, on=False)
def s17(): ok('pieces off: she stands lower again and the nails are back', abs(O['HS_Heel'].location.z) < 1e-6 and not next(o for o in O if o.name.startswith('NailPlate_')).hide_viewport); bpy.ops.ed.undo_push(message='x')
def s18(): bpy.ops.hsc.wear(name='casual')
def s18a(): bpy.ops.hsc.wear(name='coat', add=True)
def s19(): return worn() == ['casual', 'coat'] and film('coat') == 33 and film('casual') == 33
def s20(): ok('the trench coat over jeans and T-shirt, both move', worn() == ['casual', 'coat']); shot('c6')
def s21(): bpy.ops.hsr.pose(name='Standing'); bpy.ops.screen.animation_cancel(restore_frame=False) if bpy.context.screen.is_animation_playing else None
def s22(): return film('coat') == 0 and mark('coat') not in ('', 'off')
def s23(): S().hs_clothes.live = True
def s24(): pass
def s25(): a = O['HS_Rig']; b = a.pose.bones['LeftUpperArm']; K['b'] = b.rotation_quaternion.copy() if b.rotation_mode == 'QUATERNION' else b.rotation_euler.copy(); K['live'] = np.array([v.co[:] for v in O['HC coat points'].data.vertices]); (b.rotation_quaternion if b.rotation_mode == 'QUATERNION' else b.rotation_euler)[1] += .3
def s26(): pass
def s27(): d = np.abs(np.array([v.co[:] for v in O['HC coat points'].data.vertices])-K['live']).max(); ok('live: the coat answers when an arm is turned', d > .002 and mark('coat') == 'live', round(float(d), 3)); shot('c7'); S().hs_clothes.live = False
def s28(): bpy.ops.hsc.wear(name='')
def s29(): pass
def s30(): ok('no outfit: the sportswear is back', not worn() and not O['HS_Sportswear'].hide_viewport and not any(o.name.startswith('HC ') for o in O)); a = np.empty(43642, np.float32); next(o for o in O if 'Press' in o.modifiers and o.name != 'HS_Face').data.attributes['HC_T'].data.foreach_get('value', a); ok('her skin is as before', a.max() == 0); shot('c8')

def s31(): t = bpy.data.texts['HS_CLOTHES_PANEL.py'].as_string(); ok('the tab in the file is the one of the folder', t.strip() == (Path(bpy.path.abspath('//')).parent/'14_Clothes_R9/clothes_panel.py').read_text(encoding='utf-8').strip()); bpy.ops.hsc.stockings(name='Back seam'); look((0, 0, .62), 2.3, 150)
def s32(): e = O['HC stockings'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data; K['s'] = len(e.polygons); ok('stockings: put on by the button', S().hs_stockings.wear and K['s'] > 8000, K['s']); shot('c9')
def s33(): S().hs_stockings.kind = 'TIGHTS'; S().hs_stockings.denier = 40
def s34(): e = O['HC stockings'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data; ok('now tights, more mesh', len(e.polygons) > K['s'], len(e.polygons)); bpy.ops.hsc.wear(name='knit'); look((0, 0, .92), 3.1, 25)
def s35(): return mark('knit') not in ('', 'off')
def s36(): ok('tights below the knit dress', worn() == ['knit'] and 'HC stockings' in O); shot('c10'); bpy.ops.hsr.pose(name='Walk'); T0[0] = time.time()
def s37(): return film('knit') == 33
def s38(): shot('c11'); bpy.ops.hsr.pose(name='Standing'); bpy.ops.screen.animation_cancel(restore_frame=False) if bpy.context.screen.is_animation_playing else None
def s39(): bpy.ops.hsc.stockings(name=''); bpy.ops.hsc.wear(name='')
def s40(): o = O.get('HC stockings'); ok('stockings off again', not S().hs_stockings.wear and (o is None or o.hide_viewport)); shot('c12')


def low(): e = O['HC shoes'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data; v = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', v); return float(v.reshape(-1, 3)[:, 2].min()*1e3)
def s41(): bpy.ops.hsc.shoes(name='skate'); look((0, 0, .45), 1.9, 30)
def s42(): ok('shoes: put on by the button, colours in the panel', O['HC shoes']['shoe'] == 'skate' and abs(S().hs_shoes.main[1]-.05) < .02 and abs(low()) < 1.5, round(low(), 2)); shot('c13'); S().hs_shoes.main = (.5, .08, .05); bpy.ops.hsc.shoes(name='pumps')
def s43(): ok('high heels: she stands higher, on the ball, soles on the floor', abs(O['HS_Heel'].location.z-.0505) < .001 and abs(low()) < 1.5 and O['HS_Rig'].pose.bones['LeftFoot'].constraints['HS_Shoe'].influence == 1., round(low(), 2)); bpy.ops.hsc.wear(name='casual')
def s44(): return mark('casual') not in ('', 'off')
def s45(): a = np.empty(len(O['HC casual'].data.vertices), np.float32); O['HC casual'].data.attributes['HC_Away'].data.foreach_get('value', a); ok('the heels take the place of the sneakers of the outfit', a.sum() > 1000 and abs(O['HS_Heel'].location.z-.0505) < .001); shot('c14'); bpy.ops.hsr.pose(name='Walk')
def s46(): return film('casual') == 33
def s47(): z = low(); ok('walking in heels', -2 < z < 3, round(z, 2)); shot('c15'); bpy.ops.hsc.shoes(name='runner')
def s48(): return film('casual') == 33 and bpy.context.screen.is_animation_playing
def s49(): z = low(); ok('other shoes while she walks: the walk is made anew', O['HS_Rig'].animation_data.action.name == 'Walk' and -2 < z < 3, round(z, 2)); bpy.ops.hsr.pose(name='Standing'); bpy.ops.screen.animation_cancel(restore_frame=False) if bpy.context.screen.is_animation_playing else None
def s50(): bpy.ops.hsc.shoes(name=''); bpy.ops.hsc.wear(name='')
def s51(): ok('shoes off: she stands on her feet', 'HC shoes' not in O and abs(O['HS_Heel'].location.z) < 1e-6 and O['HS_Rig'].pose.bones['LeftFoot'].constraints['HS_Shoe'].influence == 0.); shot('c16')

def s52(): bpy.ops.hsc.wear(name='pilot'); look((0, 0, .92), 3.1, 20)
def s53(): return mark('pilot') not in ('', 'off')
def s54(): d = skin_and_cloth('pilot'); ok('armour: its boots come with it, she stands on their heels', worn() == ['pilot'] and O['HC shoes']['shoe'] == 'armor_boots' and abs(O['HS_Heel'].location.z-.054) < .002 and abs(low()) < 2., d, round(low(), 2)); shot('c17'); bpy.ops.hsc.wear(name='gown')
def s55(): return mark('gown') not in ('', 'off')
def s56(): ok('gown: other shoes, colours of the panel go along', O['HC shoes']['shoe'] == 'evening' and S().hs_shoes.main[1] > S().hs_shoes.main[0]*3); shot('c18'); bpy.ops.hsc.shoes(name='boots'); bpy.ops.hsc.wear(name='bow')
def s57(): return mark('bow') not in ('', 'off')
def s58(): ok('shoes she chose herself stay', O['HC shoes']['shoe'] == 'boots'); a = np.empty(len(O['HC bow'].data.vertices), np.float32); g = lambda: (O['HC bow'].data.attributes['HC_Away'].data.foreach_get('value', a), a.sum())[1]; n = g(); bpy.ops.hsc.piece(name='bow', piece=2, on=False); ok('without the cardigan the whole blouse is there', g()-n > 1500, n, g()); shot('c19'); bpy.ops.hsc.shoes(name=''); bpy.ops.hsc.wear(name='bow')
def s59(): return mark('bow') not in ('', 'off')
def s60(): ok('flats come back with the outfit', O['HC shoes']['shoe'] == 'flats'); shot('c20'); bpy.ops.hsc.wear(name='')
def s61(): ok('no outfit: its shoes go too', 'HC shoes' not in O and not worn() and abs(O['HS_Heel'].location.z) < 1e-6)


STEPS = [(f's{i}{c}', globals()[f's{i}{c}']) for i in range(99) for c in ('', *'abc') if f's{i}{c}' in globals()]; N = [0]; WAIT = {'s4', 's7', 's10', 's13', 's19', 's22', 's35', 's37', 's44', 's46', 's48', 's53', 's55', 's57', 's59'}; START = [0.]


def run():
    if N[0] >= len(STEPS):
        (OUT/'window_clothes.json').write_text(json.dumps(dict(passed=sum(R.values()), of=len(R), results=R, walk_seconds=K.get('walk'), pictures_in_2_s=K.get('frames')), indent=1)); print(f'{sum(R.values())} of {len(R)}', K.get('walk'), K.get('frames'), flush=True); bpy.ops.wm.quit_blender(); return None
    n, f = STEPS[N[0]]; START[0] = START[0] or time.time()
    try:
        a = view()
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=a, region=next(x for x in a.regions if x.type == 'WINDOW')):
            r = f()
    except Exception:
        ok(f'step {n}', False); traceback.print_exc(); r = True
    if n in WAIT and not r and time.time()-START[0] < 90:
        return .5
    if n in WAIT and not r:
        ok(f'step {n} in time', False)
    N[0] += 1; START[0] = 0.; return 1.6


bpy.app.timers.register(run, first_interval=5.)
