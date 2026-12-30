"""Tab Hair: hairstyles that follow every face, figure and movement, colours, length, volume, curls. Lives as a text in HS_Character.blend and loads the package `hair` from the folder of the project.
A timer watches style, figure, face, pose and clothes. When body and clothes rest, the hair is worked out: a pose at once, a movement bit by bit while it already plays."""
import hashlib
import sys
import time
from pathlib import Path

import bpy
import bpy.utils.previews
import numpy as np

STYLES = (('waves', 'Waves'), ('half', 'Half up'), ('sleek', 'Sleek'), ('layers', 'Layers'), ('fringe', 'Fringe'), ('beach', 'Tousled'), ('bob', 'Bob'), ('curls', 'Curls'), ('pixie', 'Crop'), ('ponytail', 'Ponytail'), ('twins', 'Twin tails'), ('bun', 'Low bun'), ('braid', 'Braid'))
# root, tip, lighter locks, share of lighter locks
COLOURS = {'Black': ((.0065, .0055, .0060), (.010, .0085, .009), (.030, .022, .020), 0.), 'Dark brown': ((.022, .012, .008), (.036, .019, .012), (.090, .046, .025), 0.), 'Brown': ((.030, .016, .010), (.052, .028, .017), (.160, .085, .045), .0), 'Chestnut': ((.050, .020, .010), (.095, .038, .018), (.210, .095, .045), .10), 'Auburn': ((.070, .018, .008), (.150, .040, .014), (.300, .100, .035), .10), 'Copper': ((.160, .042, .011), (.370, .088, .022), (.560, .180, .055), .12), 'Caramel': ((.045, .021, .010), (.320, .112, .038), (.500, .210, .085), .25), 'Honey': ((.190, .072, .025), (.560, .205, .065), (.720, .340, .150), .25), 'Blonde': ((.360, .180, .080), (.760, .380, .200), (.860, .540, .340), .30), 'Platinum': ((.580, .420, .290), (.880, .700, .550), (.930, .810, .700), .25), 'Ash': ((.085, .064, .048), (.290, .235, .180), (.450, .390, .320), .20), 'Silver': ((.230, .235, .250), (.560, .570, .600), (.780, .790, .820), .25), 'Burgundy': ((.028, .0050, .0080), (.120, .010, .022), (.260, .030, .055), .10), 'Rose': ((.300, .100, .090), (.860, .300, .300), (.930, .480, .460), .20), 'Blue': ((.0060, .0085, .020), (.020, .060, .200), (.060, .180, .420), .15), 'Lavender': ((.150, .105, .230), (.500, .340, .740), (.700, .580, .880), .20)}
_job, _note, _seen, _live, _busy, _dirty, _full, _pictures, _face = [None, ''], [''], [None, 0.], [None, 0., None], [False], [0.], [0.], [None], [None]


def pack():
    here = Path(bpy.path.abspath('//'))
    for p in (here.parent, here, here.parent.parent):
        if (p/'15_Hair_R8/hair/blend.py').is_file():
            for q in ('11_Rig_R5', '12_Soft_R6', '14_Clothes_R9', '15_Hair_R8'):
                if str(p/q) not in sys.path:
                    sys.path.insert(0, str(p/q))
            sys.dont_write_bytecode = True; import clothes_panel as K; from hair import blend as H; from rig import blend as B; from soft import blend as X, moves as V; from clothes import blend as C; return B, X, V, C, K, H
    raise ValueError('Folder 15_Hair_R8 not found next to this file')


def on(): o = bpy.data.objects.get('HS_Hair view'); return o['hair'] if o is not None else ''
def store(): return bpy.data.objects.get('HS_Hair guides')


def picture(k, colour=None):
    if _pictures[0] is None:
        _pictures[0] = bpy.utils.previews.new()
    q = _pictures[0]
    if k not in q:
        if colour is not None:
            f = lambda x: 12.92*x if x <= .0031308 else 1.055*x**(1/2.4)-.055; n = 32; p = q.new(k); p.icon_size = (n, n); a, b = colour[:2]; px = []
            for y in range(n):
                c = [f(min(1.6*(a[i]+(b[i]-a[i])*(1-y/(n-1))), 1.)) for i in range(3)]; px += [v for x in range(n) for v in ([*c, 1.] if max(abs(x-15.5), abs(y-15.5)) < 13.5 else [0.]*4)]
            p.icon_pixels_float = px
        else:
            here = Path(bpy.path.abspath('//')); f = next((p/f'15_Hair_R8/data/pictures/{k}.jpg' for p in (here.parent, here, here.parent.parent) if (p/f'15_Hair_R8/data/pictures/{k}.jpg').is_file()), None)
            if f is None:
                return 0
            q.load(k, str(f), 'IMAGE')
    return q[k].icon_id


# ---- from the sliders to the hair ----------------------------------------------------------------------------------------------------------------
def wish(q): return dict(length=round(q.length, 3), volume=round(q.volume, 3), curls=round(q.curls*.014, 5), curl_size=round(q.size, 4))


def shaped(self, ctx):
    if not _busy[0]:
        _dirty[0] = time.perf_counter()


def coloured(self, ctx):
    if not _busy[0] and on():
        H = pack()[-1]; q = ctx.scene.hs_hair; H.colours(root=tuple(q.root), tip=tuple(q.tip), streak=tuple(q.streak), streaks=q.streaks, fade=q.fade, shine=q.shine, vary=q.vary, band=tuple(q.band)); brows(ctx.scene)


def brows(s):
    """Brows a little lighter than the roots."""
    if s.hs_hair.brows and 'HS_SKIN' in bpy.data.objects:
        here = Path(bpy.path.abspath('//')); p = next((p for p in (here.parent, here, here.parent.parent) if (p/'13_Skin_R7/skin/blend.py').is_file()), None)
        if p:
            sys.path.insert(0, str(p/'13_Skin_R7')) if str(p/'13_Skin_R7') not in sys.path else None; from skin import blend as SK
            c = np.array(s.hs_hair.root)*.7+np.array(s.hs_hair.tip)*.3; g = c.mean(); SK.put({'brow': tuple(float(min(x, .34)) for x in (c*.8+g*.2)*1.7)})


def put(s, name, full=False):
    """The style with all choices of the panel."""
    H = pack()[-1]; q = s.hs_hair; o = bpy.data.objects.get('HS_Hair light version'); level = o['level'] if o else None; H.show_light(False) if o else None; H.wear(s, name, wish(q) if name else None, q.thick, full, q.amount); _dirty[0] = 0.; _full[0] = 0. if full or not name else time.perf_counter(); _live[0] = None
    if name:
        coloured(q, bpy.context); c = bpy.data.collections.get('HAIR')
        if c and not c.get('hc'):
            c.hide_viewport = c.hide_render = False
        old_portraits(True)
        if level is not None:
            H.light(s, level, wish(q))


def old_portraits(off):
    for i in range(1, 5):
        o = bpy.data.objects.get(f'HS_Hair_Face{i}')
        if o is not None:
            o.hide_viewport = o.hide_render = off


# ---- timer ---------------------------------------------------------------------------------------------------------------------------------------
def scalp(H):
    """The head as a few numbers: changes with the face and the size of the head, not with the pose."""
    f = H.face().evaluated_get(bpy.context.evaluated_depsgraph_get()); r = H.D.roots(); i = r['corner'][::450, 0].astype(int); W = np.array(f.matrix_world); B = np.array(H.rig().pose.bones['Head'].matrix); v = f.data.vertices; p = np.array([v[int(k)].co for k in i])@W[:3, :3].T+W[:3, 3]; p = (p-B[:3, 3])@B[:3, :3]
    if _face[0] is None or np.abs(p-_face[0]).max() > .0025:         # small movements of an expression do not count
        _face[0] = p
    return _face[0].round(4).tobytes().hex()


def key(s, B, X, C, K, H):
    k = K.key(s, B, X, C); q = s.hs_hair; w = K.worn(); return k, on(), tuple(sorted(wish(q).items())), round(q.loose, 3), q.on, scalp(H), tuple((n, str(list(C.mesh_of(n)['away'])), C.points_of(n).get('for')) for n in w)


def ready(s, B, X, V, C, K, act):
    """First the body, then the clothes, then the hair."""
    kk = K.cage().data.shape_keys
    if s.hs_soft.on and not (len(kk.key_blocks) == V.LENGTH[act]+1 if kk is not None and act in V.LENGTH else kk is None and act not in V.LENGTH):
        return False
    w = K.worn()
    if w and s.hs_clothes.on:
        m = X.mark(K.key(s, B, X, C)); return all(C.points_of(n).get('for') == m for n in w)
    return True


def begin(s, B, X, V, C, K, H, act):
    w = K.way(s, B, X, V, C, act)
    if w is None:
        return None
    P, warm, loop = w; R = B.rig(); S = X.fitted(s, K.soft_choice(s)); n = K.worn(); sets = C.ground(s, K.choice(s.hs_clothes), R, S, P[0][0] if loop else C.matrices(R)) if n else []; return H.Work(s, R, S, P, warm, loop, n, sets, [H.cloth_film(k) for k in n], loose=s.hs_hair.loose)


def work():
    s = bpy.context.scene
    if not on() or bpy.context.screen is None:
        return .5
    B, X, V, C, K, H = pack(); q = s.hs_hair; now = time.perf_counter()
    if K.cage() is None or K.arm() is None or X.lab(s) is None or not hasattr(B.rig(), 'now'):
        return .5
    if 'HS_Hair' not in bpy.data.objects and not _full[0]:
        _full[0] = now
    if 'guides' not in H._kept or H._kept['guides'][0] != on():      # the file was just opened
        S = H.D.style(on()); H._kept['guides'] = (on(), tuple(sorted(wish(q).items())), S.guides(S.leading(**wish(q))), S.spec)
    if _dirty[0]:
        put(s, on()); redraw(); return .02
    if not q.on:
        if store().get('for') != 'off':
            H.rest(np.zeros((len(store().data.vertices), 3)), 'off')
        return .3
    if s.hs_soft.live or s.hs_clothes.live:
        return live(s, B, X, V, C, K, H)
    act = K.action(); k = key(s, B, X, C, K, H); m = hashlib.md5(repr(k).encode()).hexdigest()
    if store().get('for') == m:
        _job[:] = [None, '']; _seen[0] = m
        if _full[0] and now-_full[0] > 1.2:                          # the full head for pictures, when nobody is waiting
            _full[0] = 0.; H.all_(s, on(), wish(q), q.thick, q.amount); redraw()
        return .15
    if m != _seen[0]:
        _seen[:] = [m, now]; _job[:] = [None, '']; return .1
    if _job[0] is None:
        if now-_seen[1] < .35 or not ready(s, B, X, V, C, K, act):
            return .1
        _job[:] = [begin(s, B, X, V, C, K, H, act), m]
        if _job[0] is None:                                          # an animation of the user: on demand, until then the hair keeps its shape
            if store().get('for') not in ('mine', 'user'):
                H.rest(np.zeros((len(store().data.vertices), 3)), 'user')
            return .4
    j = _job[0]; j.go(.25)
    if j.done >= 1.:
        H.film(j.out, 1, m) if j.closed else H.rest(j.out[-1], m); _job[:] = [None, '']
    redraw(); return .01


def live(s, B, X, V, C, K, H):
    """The hair answers at once while somebody pulls her or turns a bone."""
    from rig.core import key_weights
    R = B.rig(); now = time.perf_counter(); M = C.matrices(R); k = key_weights(R, R.now, X.turns(R, M)); c = K.cage(); d = None if not s.hs_soft.on else C.swing() if c.data.shape_keys is None else C.swing(s.frame_current-1); w = K.worn(); sig = (X.figure(s), on(), tuple(sorted(wish(s.hs_hair).items())), tuple(w)); wind = C.breeze(s.hs_clothes.wind, (now % 4)/4)
    if _live[0] is None or _live[2] != sig or now-_live[1] > 3.:
        S = X.fitted(s, K.soft_choice(s)); sets = C.ground(s, K.choice(s.hs_clothes), R, S, M) if w else []; j = H.Work(s, R, S, [(M, k, d, wind)], 1, False, w, sets, [H.cloth_film(n) for n in w], loose=s.hs_hair.loose); _live[0], _live[2] = j, sig; m, p, n, _ = j.frame(0); j.hair.begin(m, p, n); dt = 1/30
    else:
        j = _live[0]; j.poses = [(M, k, d, wind)]; j.films = [H.cloth_film(n) for n in w]; dt = min(max(now-_live[1], 1/40), 1/15)
    m, p, n, j.hair.wind = j.frame(0); j.hair.step(m, p, n, dt=dt); H.rest(np.concatenate([j.hair.moved(m), *j.hair.ground(m)]), 'live'); _live[1] = now; redraw(); return .01


def tick():
    try:
        w = work(); _note[0] = ''; return w
    except Exception as e:                                          # a timer must not die, the panel shows the reason
        _job[:] = [None, '']; _dirty[0] = 0.; _note[0] = str(e)[:90]; redraw(); return 1.5


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


# ---- panel ---------------------------------------------------------------------------------------------------------------------------------------
def _colour(name, v, note=''): return bpy.props.FloatVectorProperty(name=name, subtype='COLOR', size=3, min=0., max=1., default=v, update=coloured, description=note)
def _slide(name, v, a, b, f, note=''): return bpy.props.FloatProperty(name=name, default=v, min=a, max=b, update=f, description=note)


class HSHair(bpy.types.PropertyGroup):
    on: bpy.props.BoolProperty(name='Hair moves', default=True, description='Work out how the hair hangs, swings and lies on shoulders and clothes. Off: it keeps the shape of the style')
    length: _slide('Length', 1., .3, 1.3, shaped, '1: as designed. Less cuts it, more lets the loose part grow')
    volume: _slide('Volume', 0., 0., 1., shaped, 'More body above the scalp')
    curls: _slide('Extra curls', 0., 0., 1., shaped, 'Curls every lock on top of the style')
    size: _slide('Curl size', .06, .045, .120, shaped, 'Length of one turn in metres')
    thick: _slide('Strand thickness', 1., .6, 1.6, shaped)
    amount: _slide('Density', 1., .5, 1.2, shaped, 'How many strands')
    loose: _slide('Looseness', 1., .3, 2., lambda s, c: None, 'How freely the hair swings')
    root: _colour('Roots', COLOURS['Brown'][0]); tip: _colour('Tips', COLOURS['Brown'][1]); streak: _colour('Lighter locks', COLOURS['Brown'][2]); band: _colour('Hair band', (.012, .012, .014))
    streaks: _slide('Share', 0., 0., 1., coloured, 'How many locks are lighter'); fade: _slide('Tip colour starts', .45, 0., 1., coloured, 'Small: near the roots, large: only at the ends'); shine: _slide('Shine', .6, 0., 1., coloured); vary: _slide('Uneven colour', .35, 0., 1., coloured, 'Strands differ a little in brightness')
    brows: bpy.props.BoolProperty(name='Brows to match', default=True, update=coloured, description='The brows take a softer shade of the hair colour')


class HSH_OT_wear(bpy.types.Operator):
    bl_idname = 'hsh.wear'; bl_label = 'Hairstyle'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Give her this hairstyle. Colour and choices stay'; name: bpy.props.StringProperty()

    def execute(self, ctx): put(ctx.scene, self.name); return {'FINISHED'}


class HSH_OT_colour(bpy.types.Operator):
    bl_idname = 'hsh.colour'; bl_label = 'Hair colour'; bl_options = {'REGISTER', 'UNDO'}; name: bpy.props.StringProperty()

    @classmethod
    def description(cls, ctx, p): return p.name

    def execute(self, ctx):
        q = ctx.scene.hs_hair; a, b, c, d = COLOURS[self.name]; _busy[0] = True
        try:
            q.root, q.tip, q.streak, q.streaks = a, b, c, d; q.fade = .30 if self.name in ('Caramel', 'Ash', 'Rose', 'Lavender', 'Blue') else .45
        finally:
            _busy[0] = False
        coloured(q, ctx); return {'FINISHED'}


class HSH_OT_reset(bpy.types.Operator):
    bl_idname = 'hsh.reset'; bl_label = 'As designed'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Length, volume, curls and strands as the style was made'

    def execute(self, ctx):
        for k in ('length', 'volume', 'curls', 'size', 'thick', 'amount', 'loose'):
            ctx.scene.hs_hair.property_unset(k)
        shaped(None, ctx); return {'FINISHED'}


class HSH_OT_mine(bpy.types.Operator):
    bl_idname = 'hsh.mine'; bl_label = 'Work out this animation'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'For an animation of your own: goes through all pictures of the timeline once and stores the movement of the hair. Work out soft tissue and clothes first'

    @classmethod
    def poll(cls, ctx): return bool(on())

    def execute(self, ctx):
        from rig.core import key_weights
        s = ctx.scene; B, X, V, C, K, H = pack(); R = B.rig(); w = K.worn(); q = s.hs_clothes
        if X.lab(s) is None or not hasattr(R, 'now'):
            self.report({'WARNING'}, 'Press Connect in the tab Human Studio first'); return {'CANCELLED'}
        if ctx.screen and ctx.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        was, lo, hi = s.frame_current, s.frame_start, s.frame_end; P = []; wm = ctx.window_manager; wm.progress_begin(0, 2)
        for f in range(lo, hi+1):
            s.frame_set(f); ctx.view_layer.update(); M = C.matrices(R); P.append((M, key_weights(R, R.now, X.turns(R, M)), C.swing(f-1) if s.hs_soft.on else None, C.breeze(q.wind, (f-lo)/max(hi-lo, 1)))); wm.progress_update((f-lo)/(hi-lo+1))
        s.frame_set(lo); S = X.fitted(s, K.soft_choice(s)); sets = C.ground(s, K.choice(q), R, S, P[0][0]) if w else []; j = H.Work(s, R, S, P, 25, False, w, sets, [H.cloth_film(n) for n in w], loose=s.hs_hair.loose)
        while j.done < 1.:
            j.step(); wm.progress_update(1+j.done)
        wm.progress_end(); H.film(j.out, lo, 'mine', False); s.frame_set(was); return {'FINISHED'}


class HSH_PT_main(bpy.types.Panel):
    bl_label = 'Hair'; bl_idname = 'HSH_PT_main'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Hair'

    @classmethod
    def poll(cls, ctx): return 'HS_Rig' in bpy.data.objects

    def draw(self, ctx):
        l = self.layout; q = ctx.scene.hs_hair; w = on(); g = l.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        for k, t in STYLES:
            c = g.column(align=True); i = picture(k)
            if i:
                c.template_icon(icon_value=i, scale=5.2)
            c.operator('hsh.wear', text=t, depress=k == w).name = k
        l.operator('hsh.wear', text='No hair', depress=not w).name = ''
        if _job[0] is not None:
            l.progress(factor=_job[0].done, text='Hair is being worked out')
        if _note[0]:
            l.label(text=_note[0], icon='ERROR')
        if bpy.data.collections.get('HAIR') and bpy.data.collections['HAIR'].get('hc'):
            l.label(text='Under the hood. Take the hood off in tab Clothes', icon='INFO')


class HSH_PT_colour(bpy.types.Panel):
    bl_label = 'Colour'; bl_parent_id = 'HSH_PT_main'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Hair'

    def draw(self, ctx):
        l = self.layout; q = ctx.scene.hs_hair; g = l.grid_flow(row_major=True, columns=8, even_columns=True, align=True)
        for k, c in COLOURS.items():
            g.operator('hsh.colour', text='', icon_value=picture('c '+k, c)).name = k
        f = l.grid_flow(row_major=True, columns=2, even_columns=True); f.prop(q, 'root'); f.prop(q, 'tip'); f.prop(q, 'streak'); f.prop(q, 'streaks', slider=True); c = l.column(align=True); c.prop(q, 'fade', slider=True); c.prop(q, 'shine', slider=True); c.prop(q, 'vary', slider=True); r = l.row(); r.prop(q, 'brows')
        if on() in ('half', 'ponytail', 'twins', 'bun', 'braid'):
            r.prop(q, 'band')


class HSH_PT_shape(bpy.types.Panel):
    bl_label = 'Cut and shape'; bl_parent_id = 'HSH_PT_main'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Hair'

    def draw(self, ctx):
        l = self.layout; q = ctx.scene.hs_hair; c = l.column(align=True)
        for k in ('length', 'volume', 'curls', 'size', 'thick', 'amount'):
            c.prop(q, k, slider=True)
        l.operator('hsh.reset', icon='LOOP_BACK')


class HSH_PT_move(bpy.types.Panel):
    bl_label = 'Movement'; bl_parent_id = 'HSH_PT_main'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Hair'

    def draw(self, ctx):
        l = self.layout; q = ctx.scene.hs_hair; l.prop(q, 'on'); c = l.column(align=True); c.active = q.on; c.prop(q, 'loose', slider=True); c.prop(ctx.scene.hs_clothes, 'wind', slider=True); l.operator('hsh.mine', icon='FILE_REFRESH'); l.label(text='The window shows fewer strands, pictures show all')


class HSH_OT_light(bpy.types.Operator):
    bl_idname = 'hsh.light'; bl_label = 'Light version'; bl_options = {'REGISTER', 'UNDO'}; bl_description = 'Shows the version for games: strips with a painted texture instead of strands'; level: bpy.props.IntProperty(default=0)

    def execute(self, ctx):
        H = pack()[-1]; H.light(ctx.scene, self.level, wish(ctx.scene.hs_hair)) if self.level >= 0 else H.show_light(False); return {'FINISHED'}


class HSH_PT_light(bpy.types.Panel):
    bl_label = 'Version for games'; bl_parent_id = 'HSH_PT_main'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Hair'; bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, ctx): return bool(on())

    def draw(self, ctx):
        l = self.layout; o = bpy.data.objects.get('HS_Hair light version'); r = l.row(align=True)
        for k, t in ((-1, 'Strands'), (0, 'Near'), (1, 'Middle'), (2, 'Far')):
            r.operator('hsh.light', text=t, depress=(o['level'] if o else -1) == k).level = k
        if o:
            l.label(text=f"{o['triangles']:,} triangles, one texture. Colours: press again after a change")


CLASSES = (HSHair, HSH_OT_wear, HSH_OT_colour, HSH_OT_reset, HSH_OT_mine, HSH_OT_light, HSH_PT_main, HSH_PT_colour, HSH_PT_shape, HSH_PT_move, HSH_PT_light)


def newest():
    """The text inside the file may be older than hair_panel.py in the folder: then the folder wins, so an update of the project needs no new character file."""
    t = bpy.data.texts.get('HS_HAIR_PANEL.py'); here = Path(bpy.path.abspath('//')); f = next((p/'15_Hair_R8/hair_panel.py' for p in (here.parent, here, here.parent.parent) if (p/'15_Hair_R8/hair_panel.py').is_file()), None)
    if t is None or f is None or 'folder' in globals() or Path(globals().get('__file__') or 'x').is_file():
        return False
    s = f.read_text(encoding='utf-8')
    if s.strip() == t.as_string().strip():
        return False
    t.clear(); t.write(s); t.cursor_set(0); g = {'__name__': 'HS_HAIR_PANEL', '__file__': str(f), 'folder': True}; exec(compile(s, str(f), 'exec'), g); g['register'](); return True


def register():
    if newest():
        return
    for k in CLASSES:
        old = getattr(bpy.types, k.__name__, None)
        if old is not None:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(k)
    bpy.types.Scene.hs_hair = bpy.props.PointerProperty(type=HSHair)
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=2.8)


def unregister():
    for k in reversed(CLASSES):
        bpy.utils.unregister_class(k)


if __name__ == '__main__':
    register()
