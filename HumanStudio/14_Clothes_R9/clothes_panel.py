"""Tab Clothes: outfits that follow every figure and every movement, cloth simulation. Lives as a text in HS_Character.blend and loads the package `clothes` from the folder of the project.
A timer watches outfit, figure, pose and choices. When soft tissue and pose rest, the clothes are worked out: a pose at once, a movement bit by bit while it already plays."""
import sys
import time
from pathlib import Path

import bpy
import bpy.utils.previews
import numpy as np

OUTFITS = (('knit', 'Knit dress'), ('casual', 'T-shirt and jeans'), ('coat', 'Trench coat'), ('qipao_armor', 'Armoured dress'), ('qipao_flower', 'Embroidered dress'), ('rogue', 'Hooded rogue'), ('pilot', 'Pilot armour'), ('gown', 'Evening gown'), ('bow', 'Bow blouse'))
TRAVEL = {'Walk': 1.14, 'Run': 2.6}                                  # wind of her own speed, metres a second
_job, _note, _seen, _live, _busy = [None, ''], [''], [None, 0.], [None, 0.], [False]
_pictures = [None]


def pack():
    here = Path(bpy.path.abspath('//'))
    for p in (here.parent, here, here.parent.parent):
        if (p/'14_Clothes_R9/clothes/blend.py').is_file():
            for q in ('11_Rig_R5', '12_Soft_R6', '14_Clothes_R9'):
                if str(p/q) not in sys.path:
                    sys.path.insert(0, str(p/q))
            sys.dont_write_bytecode = True; from rig import blend as B; from soft import blend as X, moves as V; from clothes import blend as C; return B, X, V, C
    raise ValueError('Folder 14_Clothes_R9 not found next to this file')


def worn(): return [k for k, _ in OUTFITS if 'HC '+k in bpy.data.objects]
def arm(): return bpy.data.objects.get('HS_Rig')
def cage(): return bpy.data.objects.get('HS_Soft')
def action(): a = arm(); return a.animation_data.action.name if a.animation_data and a.animation_data.action else ''


def picture(k):
    if _pictures[0] is None:
        _pictures[0] = bpy.utils.previews.new()
    q = _pictures[0]
    if k not in q:
        here = Path(bpy.path.abspath('//')); f = next((p/f'14_Clothes_R9/data/pictures/{k}.jpg' for p in (here.parent, here, here.parent.parent) if (p/f'14_Clothes_R9/data/pictures/{k}.jpg').is_file()), None)
        if f is None:
            return 0
        q.load(k, str(f), 'IMAGE')
    return q[k].icon_id


def choice(q): return round(q.soft, 3), round(q.stiff, 3), round(q.heavy, 3)


def key(s, B, X, C):
    a = arm(); q = s.hs_clothes; act = action(); what = act if act else tuple(np.round(C.matrices(B.rig()), 4).ravel().tolist()); return X.figure(s), tuple(np.round(B.rig().now[0], 4).ravel().tolist()), what, cage().get('for'), choice(q), round(q.wind, 3), q.travel, tuple(worn()), q.on, act


def work():
    s = bpy.context.scene; w = worn()
    if not w or cage() is None or arm() is None or bpy.context.screen is None:
        return .5
    B, X, V, C = pack(); q = s.hs_clothes
    if X.lab(s) is None or not hasattr(B.rig(), 'now'):
        return .5
    if not q.on:
        for n in w:
            if C.points_of(n).get('for') != 'off':
                C.rest(n, np.zeros((C.outfit(n).n, 3)), 'off')
        return .3
    if s.hs_soft.live or q.live:
        return live(s, B, X, C, w)
    k = key(s, B, X, C); m = X.mark(k); now = time.perf_counter(); act = k[-1]
    if all(C.points_of(n).get('for') == m for n in w):
        _job[:] = [None, '']; _seen[0] = m; return .15
    if m != _seen[0]:
        _seen[:] = [m, now]; _job[:] = [None, '']; return .1
    if _job[0] is None:
        kk = cage().data.shape_keys; ready = not s.hs_soft.on or (kk is not None and len(kk.key_blocks) == V.LENGTH[act]+1 if act in V.LENGTH else kk is None)
        if now-_seen[1] < .55 or not ready:                         # first the body, then the clothes
            return .1
        _job[:] = [plan(s, B, X, V, C, act), m]
        if _job[0] is None:
            return .4
    j = _job[0]; j.go(.25)
    if j.done >= 1.:
        for n, D in zip(w, j.result()):
            C.rest(n, D[-1], _job[1]) if j.stay_ else C.film(n, D, 1, True, _job[1])
        _job[:] = [None, '']
    redraw(); return .01


def way(s, B, X, V, C, act):
    """What happens to the body: every picture of a loop, or the way into a pose at rest. -> bones, shapes, soft tissue and wind of every picture, pictures before the first one, loop or not. Clothes and hair use the same."""
    from rig import motion
    from rig.core import key_weights
    q = s.hs_clothes; R = B.rig(); J = R.now; fly = np.array([0, TRAVEL.get(act, 0.) if q.travel else 0., 0]); P = []

    def at(pose, d, wind):
        ang, root = motion.solve(R, J, pose); M = R.pose(J, ang, root); return M, key_weights(R, J, R.local), d, wind
    if act in V.LENGTH:
        n = V.LENGTH[act]; how = V.MOVES.get(act, motion.walk)
        for i in range(n):
            P.append(at(how(i/n), C.swing(i) if s.hs_soft.on else None, fly+C.breeze(q.wind, i/n)))
        return P, 45 if n > 40 else 2*n, True
    if act:                                                          # a movement of the user: on demand
        return None
    M = C.matrices(R); w1 = key_weights(R, J, X.turns(R, M)); d = C.swing() if s.hs_soft.on else None; ang, root = motion.solve(R, J, motion.POSES['Standing']); M0 = R.pose(J, ang, root); w0 = key_weights(R, J, R.local)
    if q.wind > .001:                                                # a breeze needs time: a loop of 96 pictures, it shows when the timeline plays
        return [(M, w1, d, C.breeze(q.wind, i/96)) for i in range(96)], 60, True
    return [('mix', M0, w0, M, w1, d, k) for k in np.r_[np.zeros(6), np.arange(1, 25)/24, np.ones(26)]] if np.abs(M-M0).max() > .02 else [(M, w1, d, (0, 0, 0))]*26, 0, False


def plan(s, B, X, V, C, act):
    """The work for the clothes that are worn."""
    R = B.rig(); w = way(s, B, X, V, C, act)
    if w is None:
        return None
    P, warm, loop = w; M = P[0][0] if loop else C.matrices(R); sets = C.ground(s, choice(s.hs_clothes), R, X.fitted(s, soft_choice(s)), M)
    if loop:
        j = C.Work(sets, P, warm, True)
    else:
        j = C.Work([(a, Mix(b), c) for a, b, c in sets], [p if not isinstance(p[0], str) else (p, None, None, (0, 0, 0)) for p in P], 0, False)
    j.stay_ = not loop; return j


class Mix:
    """On the way into a pose the skin goes over evenly from standing, so that skirts are taken along and not run through."""
    def __init__(s, skin):
        s.skin = skin

    def __call__(s, M, w, d):
        if isinstance(M, tuple) and isinstance(M[0], str):
            from clothes.fit import unit
            _, M0, w0, M1, w1, d, u = M; u = u*u*(3-2*u); p, n = s.skin(M1, w1, d)
            if u < 1:
                a, b = s.skin(M0, w0, d); p, n = a+(p-a)*u, unit(b+(n-b)*u)
            return p, n
        return s.skin(M, w, d)


def soft_choice(s):
    m = next((t for t in sys.modules.values() if getattr(t, '__name__', '') == 'HS_SOFT_PANEL.py' or hasattr(t, 'HSS_OT_way')), None); q = s.hs_soft; return tuple(dict(chest=round(q.chest, 3), hips=round(q.hips, 3), limbs=round(q.limbs, 3), body=round(q.body, 3), calm=round(q.calm, 3), gravity=float(q.gravity), touch=float(q.touch), muscles=float(q.muscles)).items())


def live(s, B, X, C, w):
    """The clothes answer at once while somebody pulls her, turns a bone or a movement plays."""
    from clothes import shoes as F
    from rig.core import key_weights
    q = s.hs_clothes; R = B.rig(); now = time.perf_counter(); M = C.matrices(R); sets = C.ground(s, choice(q), R, X.fitted(s, soft_choice(s)), M); k = key_weights(R, R.now, X.turns(R, M)); c = cage(); d = None if not s.hs_soft.on else C.swing() if c.data.shape_keys is None else C.swing(s.frame_current-1); new = _live[0] is not sets or now-_live[1] > 3.
    for (o, skin, sol), n in zip(sets, w):
        p, nn = skin(M, k, d)
        if new:
            sol.begin(p, nn)
        sol.wind = C.breeze(q.wind, (now % 4)/4); x = sol.step(p, nn, dt=min(max(now-_live[1], 1/40), 1/15) if not new else 1/30, extra=F.layer(sol, p)); C.rest(n, x-sol.T, 'live')
    _live[:] = [sets, now]; redraw(); return .01


def tick():
    try:
        follow_shoes(); follow_stockings(); w = work(); _note[0] = ''; return w
    except Exception as e:                                          # a timer must not die, the panel shows the reason
        _job[:] = [None, '']; _note[0] = str(e)[:90]; redraw(); return 1.5


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


def follow_stockings():
    if 'HC stockings' in bpy.data.objects and cage() is not None:
        pack(); from clothes import stockings as K; K.follow(bpy.context.scene)


_quiet = [False]


def stock(self, ctx):
    """A value of the stockings was changed: show it at once."""
    if _quiet[0]:
        return
    try:
        pack(); from clothes import stockings as K; K.put(ctx.scene); _note[0] = ''
    except Exception as e:
        _note[0] = str(e)[:90]


class HSStockings(bpy.types.PropertyGroup):
    wear: bpy.props.BoolProperty(name='Stockings', default=False, update=stock, description='Stockings or tights, below every outfit. They follow figure, pose and movement by themselves')
    kind: bpy.props.EnumProperty(name='Length', default='THIGH', update=stock, items=(('KNEE', 'Knee', 'Up to just below the knee'), ('OVER', 'Over knee', 'A hand above the knee'), ('THIGH', 'Thigh', 'Up to the upper thigh'), ('TIGHTS', 'Tights', 'Up to the waist')))
    height: bpy.props.FloatProperty(name='Higher or lower', default=0., min=-.10, max=.09, unit='LENGTH', update=stock, description='Moves the upper edge')
    top: bpy.props.EnumProperty(name='Edge', default='BAND', update=stock, items=(('BAND', 'Band', 'Plain elastic band'), ('LACE', 'Lace', 'Lace band with a scalloped edge'), ('NONE', 'None', 'Only a fine edge')))
    pattern: bpy.props.EnumProperty(name='Pattern', default='PLAIN', update=stock, items=(('PLAIN', 'Plain', 'Fine smooth knit'), ('SEAM', 'Seam', 'A line at the back'), ('RIBS', 'Ribs', 'Fine ribs along the leg'), ('NET', 'Net', 'Fishnet'), ('DOTS', 'Dots', 'Small woven dots')))
    denier: bpy.props.FloatProperty(name='Thickness (den)', default=20., min=5., max=120., update=stock, description='Denier, as on the packet: 10 almost invisible, 20 sheer, 40 half, 80 and more opaque. Looks thinner where the leg stretches it')
    size: bpy.props.FloatProperty(name='Net size', default=1., min=.4, max=3., update=stock, description='Size of the meshes of the fishnet')
    shine: bpy.props.FloatProperty(name='Shine', default=.4, min=0., max=1., update=stock, description='0 matt cotton, 1 glossy')
    tight: bpy.props.FloatProperty(name='Tight band', default=.5, min=0., max=1., update=stock, description='How far the band presses into the leg. Softer legs give way more')
    reinforced: bpy.props.BoolProperty(name='Darker heel and toe', default=False, update=stock, description='Stronger knit at heel and toes')
    colour: bpy.props.FloatVectorProperty(name='Colour', subtype='COLOR', size=3, default=(.006, .006, .008), min=0., max=1., update=stock)


class HSC_OT_stockings(bpy.types.Operator):
    bl_idname = 'hsc.stockings'; bl_label = 'Stockings'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Put these on. Everything can be changed below'; name: bpy.props.StringProperty()

    def execute(self, ctx):
        pack(); from clothes import stockings as K; q = ctx.scene.hs_stockings; _quiet[0] = True
        try:
            if self.name:
                for k, v in K.look(self.name).items():
                    setattr(q, k, v)
            q.wear = bool(self.name)
        finally:
            _quiet[0] = False
        try:
            K.put(ctx.scene)
        except Exception as e:
            self.report({'WARNING'}, str(e)[:90]); return {'CANCELLED'}
        return {'FINISHED'}


class HSClothes(bpy.types.PropertyGroup):
    on: bpy.props.BoolProperty(name='Cloth simulation', default=True, description='Skirts, coats, sleeves and straps swing, fall and touch the body. Off: the clothes only follow the figure')
    live: bpy.props.BoolProperty(name='Live', default=False, description='The clothes answer at once while you pull her or turn a bone. Needs more computing')
    soft: bpy.props.FloatProperty(name='Stretch', default=1., min=.2, max=4., description='How much the cloth gives way when it is pulled. 1 = as chosen for each cloth')
    stiff: bpy.props.FloatProperty(name='Stiffness', default=1., min=.2, max=2.5, description='Small: limp, falls in small folds. Large: keeps its cut')
    heavy: bpy.props.FloatProperty(name='Weight', default=1., min=.3, max=4., description='Heavy cloth cares less about the air')
    wind: bpy.props.FloatProperty(name='Breeze', default=0., min=0., max=1.5, description='Wind from the front. In a pose at rest press play to see it')
    travel: bpy.props.BoolProperty(name='Air of her own speed', default=True, description='Walk and Run are on the spot. This adds the air that would meet her')


class HSC_OT_wear(bpy.types.Operator):
    bl_idname = 'hsc.wear'; bl_label = 'Put on'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Put on this outfit. It fits every figure by itself. Shift + click on the trench coat: over the knit dress or the T-shirt'; name: bpy.props.StringProperty(); add: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE'})

    def invoke(self, ctx, event):
        self.add = event.shift; return self.execute(ctx)

    def execute(self, ctx):
        try:
            C = pack()[3]; w = worn(); n = self.name
            if n == 'coat' and self.add and w and 'coat' in C.outfit(w[0]).spec['over']:
                new = [w[0]] if 'coat' in w else [w[0], 'coat']
            else:
                new = [n] if n else []
            C.wear(ctx.scene, new)
            from clothes import shoes as F
            if F.with_outfit(ctx.scene, new, play=lambda p: bpy.ops.hsr.pose(name=p)) and F.worn():
                show_colours(ctx.scene, F)
            _job[:] = [None, '']; _seen[0] = None
        except Exception as e:
            self.report({'WARNING'}, str(e)[:90]); return {'CANCELLED'}
        return {'FINISHED'}


class HSC_OT_piece(bpy.types.Operator):
    bl_idname = 'hsc.piece'; bl_label = 'Piece'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Put this piece on or off'; name: bpy.props.StringProperty(); piece: bpy.props.IntProperty(); on: bpy.props.BoolProperty()

    def execute(self, ctx):
        pack()[3].piece(self.name, self.piece, self.on); return {'FINISHED'}


class HSC_OT_reset(bpy.types.Operator):
    bl_idname = 'hsc.reset'; bl_label = 'As chosen for each cloth'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Stretch, stiffness and weight back to 1'

    def execute(self, ctx):
        q = ctx.scene.hs_clothes; q.soft = q.stiff = q.heavy = 1.; return {'FINISHED'}


class HSC_OT_mine(bpy.types.Operator):
    bl_idname = 'hsc.mine'; bl_label = 'Work out this animation'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'For an animation of your own: goes through all pictures of the timeline once and stores the movement of the clothes. Work out the soft tissue in the tab Body motion first'

    def execute(self, ctx):
        from rig.core import key_weights
        s = ctx.scene; B, X, V, C = pack(); R = B.rig(); w = worn(); q = s.hs_clothes
        if X.lab(s) is None or not hasattr(R, 'now'):
            self.report({'WARNING'}, 'Press Connect in the tab Human Studio first'); return {'CANCELLED'}
        if ctx.screen and ctx.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        was, lo, hi = s.frame_current, s.frame_start, s.frame_end; P = []; wm = ctx.window_manager; wm.progress_begin(0, 2)
        for f in range(lo, hi+1):
            s.frame_set(f); M = C.matrices(R); P.append((M, key_weights(R, R.now, X.turns(R, M)), C.swing(f-lo) if s.hs_soft.on else None, C.breeze(q.wind, ((f-lo) % 96)/96))); wm.progress_update((f-lo)/(hi-lo+1))
        j = C.Work(C.ground(s, choice(q), R, X.fitted(s, soft_choice(s)), P[0][0]), P, 25, False); j.poses = P
        while j.done < 1.:
            j.step(); wm.progress_update(1+j.done)
        wm.progress_end(); k = X.mark(key(s, B, X, C))
        for n, D in zip(w, j.result()):
            C.film(n, D, lo, False, k)
        s.frame_set(was); return {'FINISHED'}


class HSC_PT_main(bpy.types.Panel):
    bl_label = 'Clothes'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Clothes'

    @classmethod
    def poll(cls, ctx):
        return cage() is not None and arm() is not None

    def draw(self, ctx):
        l = self.layout; s = ctx.scene; q = s.hs_clothes; w = worn(); a = arm(); g = l.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        for k, t in OUTFITS:
            c = g.column(align=True); i = picture(k)
            if i:
                c.template_icon(icon_value=i, scale=5.2)
            c.operator('hsc.wear', text=t, depress=k in w).name = k
        r = l.row(align=True); r.operator('hsc.wear', text='No outfit', depress=not w).name = ''
        if w and w[0] in ('knit', 'casual'):
            o = r.operator('hsc.wear', text='Coat over it', depress='coat' in w); o.name = 'coat'; o.add = True
        r = l.row(align=True)
        for n in ('Standing', 'Sitting', 'Walk', 'Run', 'Jump', 'Turn'):
            r.operator('hsr.pose', text=n, depress=a.get('pose') == n).name = n
        if ctx.screen.is_animation_playing:
            l.operator('hsr.stop', icon='PAUSE')
        if _job[0] is not None:
            l.progress(factor=_job[0].done, text='Working out the clothes')
        if w:
            b = l.box(); r = b.row(align=True); r.prop(q, 'on'); r.prop(q, 'live'); c = b.column(align=True); c.enabled = q.on
            for k in ('soft', 'stiff', 'heavy', 'wind'):
                c.prop(q, k, slider=True)
            r = b.row(align=True); r.enabled = q.on; r.prop(q, 'travel'); r.operator('hsc.reset', text='', icon='LOOP_BACK')
            act = action()
            if q.on and act and act not in ('Walk', 'Run', 'Jump', 'Turn'):
                b.operator('hsc.mine', icon='FILE_REFRESH')
            C = pack()[3]
            for n in w:
                o = C.outfit(n); b = l.box(); r = b.row(); r.label(text=C.TITLES[n]); m = bpy.data.materials.get('HC '+n)
                if m and 'Tint' in m.node_tree.nodes:
                    r.prop(m.node_tree.nodes['Tint'].inputs[7], 'default_value', text='')
                for t in made_of(o):
                    b.label(text=t, icon='DOT')
                P = C.pieces(n)
                if len(P) > 1:
                    f = b.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
                    for k, t, on in P:
                        x = f.operator('hsc.piece', text=t, depress=on); x.name = n; x.piece = k; x.on = not on
        if _note[0]:
            l.label(text=_note[0], icon='ERROR')


class HSC_PT_stockings(bpy.types.Panel):
    bl_label = 'Stockings'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Clothes'; bl_order = 5
    LOOKS = ('Sheer black', 'Back seam', 'Nude tights', 'Opaque tights', 'Fishnet', 'Dots', 'Ribbed over-knee', 'White knee socks')

    @classmethod
    def poll(cls, ctx):
        return cage() is not None and arm() is not None

    def draw_header(self, ctx): self.layout.prop(ctx.scene.hs_stockings, 'wear', text='')

    def draw(self, ctx):
        l = self.layout; q = ctx.scene.hs_stockings; g = l.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for n in self.LOOKS:
            g.operator('hsc.stockings', text=n).name = n
        l.operator('hsc.stockings', text='No stockings', depress=not q.wear).name = ''; c = l.column(); c.enabled = q.wear; c.row(align=True).prop(q, 'kind', expand=True); f = c.column(align=True)
        if q.kind != 'TIGHTS':
            f.prop(q, 'height', slider=True); f.row(align=True).prop(q, 'top', expand=True)
        c.row(align=True).prop(q, 'pattern', expand=True); f = c.column(align=True); f.prop(q, 'size' if q.pattern == 'NET' else 'denier', slider=True); f.prop(q, 'shine', slider=True); f.prop(q, 'tight', slider=True); r = c.row(align=True); r.prop(q, 'colour', text=''); r.prop(q, 'reinforced')


SHOES = (('skate', 'Skate shoes'), ('runner', 'Running shoes'), ('high_top', 'High sneakers'), ('slipper', 'House slippers'), ('slides', 'Slides'), ('pumps', 'High heels'), ('sandals', 'Heel sandals'), ('flats', 'Ballet flats'), ('loafers', 'Loafers'), ('boots', 'Ankle boots'), ('evening', 'Evening sandals'), ('armor_boots', 'Armour boots'))


def shoe_on(): o = bpy.data.objects.get('HC shoes'); return o['shoe'] if o is not None else ''


def paint_shoes(self, ctx):
    """A colour of the shoes was changed."""
    if not _quiet[0] and shoe_on():
        pack(); from clothes import shoes as F; F.colour(shoe_on(), [self.main, self.second, self.sole, self.trim])


def show_colours(s, F):
    """The four colour fields show the colours the shoes have now."""
    was = _quiet[0]; _quiet[0] = True
    try:
        q = s.hs_shoes; N = F.material(F.worn()).node_tree.nodes; q.main, q.second, q.sole = (N[f'Colour {i}'].inputs[7].default_value[:3] for i in (1, 2, 3)); q.trim = N['Colour 4'].outputs[0].default_value[:3]
    finally:
        _quiet[0] = was


def follow_shoes():
    if shoe_on() and cage() is not None:
        pack(); from clothes import shoes as F; F.follow()


class HSShoes(bpy.types.PropertyGroup):
    main: bpy.props.FloatVectorProperty(name='Main', subtype='COLOR', size=3, default=(.5, .5, .5), min=0., max=1., update=paint_shoes)
    second: bpy.props.FloatVectorProperty(name='Second', subtype='COLOR', size=3, default=(.5, .5, .5), min=0., max=1., update=paint_shoes)
    sole: bpy.props.FloatVectorProperty(name='Sole', subtype='COLOR', size=3, default=(.5, .5, .5), min=0., max=1., update=paint_shoes)
    trim: bpy.props.FloatVectorProperty(name='Laces and lining', subtype='COLOR', size=3, default=(.5, .5, .5), min=0., max=1., update=paint_shoes)


class HSC_OT_shoes(bpy.types.Operator):
    bl_idname = 'hsc.shoes'; bl_label = 'Shoes'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Put these shoes on. They take the place of the shoes of an outfit. In heels she stands on the ball of the foot, in every pose'; name: bpy.props.StringProperty()

    def execute(self, ctx):
        pack(); from clothes import shoes as F; q = ctx.scene.hs_shoes
        try:
            F.change(ctx.scene, self.name or None, play=lambda p: bpy.ops.hsr.pose(name=p))
            ctx.scene.objects['HS_Rig']['hs_shoe_with'] = ''
            if self.name:
                show_colours(ctx.scene, F)
        except Exception as e:
            self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        finally:
            _quiet[0] = False
        return {'FINISHED'}


class HSC_PT_shoes(bpy.types.Panel):
    bl_label = 'Shoes'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Clothes'; bl_order = 4

    @classmethod
    def poll(cls, ctx):
        return cage() is not None and arm() is not None

    def draw(self, ctx):
        l = self.layout; q = ctx.scene.hs_shoes; w = shoe_on(); g = l.grid_flow(row_major=True, columns=5, even_columns=True, align=True)
        for k, t in SHOES:
            c = g.column(align=True); i = picture('shoe_'+k)
            if i:
                c.template_icon(icon_value=i, scale=3.2)
            c.operator('hsc.shoes', text=t.split()[0] if k not in ('high_top', 'pumps', 'sandals', 'boots', 'flats') else dict(high_top='High top', pumps='Heels', sandals='Sandals', boots='Boots', flats='Flats')[k], depress=k == w).name = k
        l.operator('hsc.shoes', text='No shoes', depress=not w).name = ''
        if w:
            b = l.box(); b.label(text=dict(SHOES)[w]); f = b.grid_flow(row_major=True, columns=2, even_columns=True, align=False)
            for k in ('main', 'second', 'sole', 'trim'):
                f.prop(q, k)
            b.operator('hsc.shoes', text='First colours again', icon='LOOP_BACK').name = w


def made_of(o):
    """Which cloth, which soft armor, which hard armor."""
    from clothes.materials import CLOTH
    K = [CLOTH[o.spec['kinds'][int(i)]] for i in np.unique(o.kind)]; out = [', '.join(c.title for c in K if c.soft == 'cloth'), ', '.join(c.title for c in K if c.soft == 'soft armor')]; h = o.spec['hard']
    if h:
        out.append(f'Hard armor: {len(h)} parts that never bend')
    return [t for t in out if t]


CLASSES = (HSClothes, HSStockings, HSShoes, HSC_OT_stockings, HSC_PT_stockings, HSC_OT_shoes, HSC_PT_shoes, HSC_OT_wear, HSC_OT_piece, HSC_OT_reset, HSC_OT_mine, HSC_PT_main)


def newest():
    """The text inside the file may be older than clothes_panel.py in the folder: then the folder wins, so an update of the project needs no new character file."""
    t = bpy.data.texts.get('HS_CLOTHES_PANEL.py'); here = Path(bpy.path.abspath('//')); f = next((p/'14_Clothes_R9/clothes_panel.py' for p in (here.parent, here, here.parent.parent) if (p/'14_Clothes_R9/clothes_panel.py').is_file()), None)
    if t is None or f is None or 'folder' in globals() or Path(globals().get('__file__') or 'x').is_file():          # this is not the text of the file
        return False
    s = f.read_text(encoding='utf-8')
    if s.strip() == t.as_string().strip():
        return False
    t.clear(); t.write(s); t.cursor_set(0); g = {'__name__': 'HS_CLOTHES_PANEL', '__file__': str(f), 'folder': True}; exec(compile(s, str(f), 'exec'), g); g['register'](); return True


def register():
    if newest():
        return
    for k in CLASSES:
        old = getattr(bpy.types, k.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(k)
    bpy.types.Scene.hs_clothes = bpy.props.PointerProperty(type=HSClothes); bpy.types.Scene.hs_stockings = bpy.props.PointerProperty(type=HSStockings); bpy.types.Scene.hs_shoes = bpy.props.PointerProperty(type=HSShoes)
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=2.4)


def unregister():
    for k in reversed(CLASSES):
        bpy.utils.unregister_class(k)


if __name__ == '__main__':
    register()
