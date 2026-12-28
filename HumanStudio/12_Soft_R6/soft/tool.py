"""The mouse tool of the tab Body motion: press with a finger, the palm or a ball, pinch and pull, or let a whole hand squeeze. It reads the figure as it stands, gives soft/press.py the things that touch her and
shows the result on a quick double of the skin (soft/stage.py) forty times a second. Nothing is stored in the approved shapes: when the tool is closed the skin is as before."""
import time

import bpy
import gpu
import numpy as np
from bpy_extras import view3d_utils as U
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from . import touch
from .press import Ball, Grab
from .stage import Stage, sweep

RADIUS = {'FINGER': .0088, 'PALM': .042, 'BALL': .050, 'PINCH': .0085, 'HAND': .030}
NEWTON = {'FINGER': 5., 'PALM': 38., 'BALL': 45., 'PINCH': 4., 'HAND': 9.}          # what strength 1 means


class Tool:
    def __init__(s, ctx, way, q):
        s.way, s.q = way, q; s.area = ctx.area; s.at = None; s.down = None; s.last = time.perf_counter(); s.deep = 0.; s.note = ''; s.speed = []; s.hand = None; s.dg = ctx.evaluated_depsgraph_get(); s.skins = touch.skins(ctx.scene); s.stage = {}; s.gone = False; s.watch = set(); s.old = False; sweep(); bpy.app.handlers.depsgraph_update_post.append(s.changed)
        for k in s.skins:
            k.read(s.dg); k.tree = None
        if way == 'HAND':
            from . import grip
            s.hand = grip.Hand(ctx.scene, s.skins[0])
        for k in s.skins:                                            # so the first touch does not have to wait
            s.double(k)
        s.draw = bpy.types.SpaceView3D.draw_handler_add(s.paint, (), 'WINDOW', 'POST_VIEW')

    # ---- the double ---------------------------------------------------------------------------------------------------------------------
    def changed(s, scene, dg=None):
        """A slider, a bone or a movement has changed the real figure: the double is out of date."""
        if s.stage and dg is not None and any(u.is_updated_geometry and u.id.name in s.watch for u in dg.updates):
            s.old = True

    def double(s, k):
        if s.old:
            s.single()
        if k.kind not in s.stage:
            s.stage[k.kind] = Stage(k); bpy.context.view_layer.update(); s.watch = {k.o.name for k in s.skins}; s.old = False

    def single(s):
        """Back to the real body."""
        for x in s.stage.values():
            x.close()
        s.stage = {}; s.old = False

    # ---- mouse -----------------------------------------------------------------------------------------------------------------------
    def ray(s, ctx, event):
        for a in ctx.window.screen.areas:
            if a.type == 'VIEW_3D' and a.x <= event.mouse_x < a.x+a.width and a.y <= event.mouse_y < a.y+a.height:
                r = next(x for x in a.regions if x.type == 'WINDOW'); ui = [x for x in a.regions if x.type in ('UI', 'TOOLS', 'HEADER', 'TOOL_HEADER') and x.width > 1 and x.x <= event.mouse_x < x.x+x.width and x.y <= event.mouse_y < x.y+x.height]
                if ui:
                    return None
                v = a.spaces.active.region_3d; p = (event.mouse_x-r.x, event.mouse_y-r.y); s.area = a; return U.region_2d_to_origin_3d(r, v, p), U.region_2d_to_vector_3d(r, v, p)
        return None

    def find(s, ray):
        """The nearest skin under the mouse."""
        best = None
        for k in s.skins:
            h = k.hit(*ray)
            if h and (best is None or h[0] < best[0]):
                best = (*h, k)
        return best

    def event(s, ctx, e):
        if e.type in ('ESC', 'RIGHTMOUSE') and e.value == 'PRESS':
            return 'END'
        if e.type == 'TIMER':
            s.tick(ctx); return True
        if e.type in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE') and e.value == 'PRESS' and (s.down or e.ctrl) and s.ray(ctx, e):
            s.q.size *= 1.1 if e.type == 'WHEELUPMOUSE' else 1/1.1; return True
        if e.type == 'MOUSEMOVE':
            r = s.ray(ctx, e); s.at = s.find(r) if r and not s.down else s.at
            if s.down and r:
                s.move(r)
            s.area.tag_redraw(); return bool(s.down)
        if e.type == 'LEFTMOUSE':
            if e.value == 'PRESS':
                r = s.ray(ctx, e)
                if r is None:
                    return False
                if ctx.screen.is_animation_playing:                  # she holds still while she is touched
                    bpy.ops.screen.animation_cancel(restore_frame=False)
                if s.old or not s.stage:                             # she may stand differently now
                    s.single(); ctx.view_layer.update()
                    for k in s.skins:
                        k.read(ctx.evaluated_depsgraph_get())
                h = s.find(r)
                if h is None:
                    return False
                s.double(h[3]); s.begin(h, r); return True
            if s.down:
                s.down = None; s.deep = 0.; return True
        return False

    def begin(s, h, r):
        d, p, n, k = h; v = np.array(r[1]); s.down = dict(p=p, n=n, skin=k, move=np.zeros(3), start=p.copy(), plane=v, axis=-n, across=np.cross(n, v if abs(n@v) < .95 else (0., 0., 1.))); a = s.down['across']; a = a/max(np.linalg.norm(a), 1e-9); s.down['across'] = a; s.deep = 0.; s.shut = 0.
        if s.hand:
            s.hand.begin(p, n, a, k)

    def move(s, r):
        """The finger goes along with the mouse. A finger that presses stays on the skin, a pinch follows into the air."""
        b = s.down; o, d = np.array(r[0]), np.array(r[1]); t = ((b['start']-o)@b['plane'])/max(d@b['plane'], 1e-6); q = o+t*d; b['move'] = q-b['start']
        if s.way in ('FINGER', 'PALM', 'BALL'):
            h = b['skin'].hit(*r)
            if h:
                b['p'] = h[1]; m = b['axis']*.8-h[2]*.2; b['axis'] = m/np.linalg.norm(m)

    # ---- forty times a second -----------------------------------------------------------------------------------------------------------
    def things(s, dt):
        if not s.down:
            return []
        b = s.down; R = RADIUS[s.way]*s.q.size; a = b['axis']; k = b['skin'].press; R = max(R, 1.35*b['skin'].gap(b['p'])); want = NEWTON[s.way]*s.q.strength
        if s.way in ('FINGER', 'PALM', 'BALL'):
            near = np.argmin(((k.P-b['p'])**2).sum(1)); most = min(.78*k.T[near]+.001, .055); f = k.force; s.deep = float(np.clip(s.deep+(want-f)/max(want, 1e-6)*most*dt*(7. if f < want else 4.), .0005, most)); return [Ball(b['p']+a*(s.deep-R), R, 1., a)]          # the finger sinks in until the flesh pushes back as hard
        if s.way == 'PINCH':
            s.shut = min(s.shut+dt*3.2, 1.); x = b['across']; w = (.0165*(1-s.shut)+.0068*s.shut)*s.q.size+.6*R; near = np.argmin(((k.P-b['p'])**2).sum(1)); T = k.T[near]; m = b['move']*min(1., (.9*T+.016)/max(np.linalg.norm(b['move']), 1e-9)); up = -a*min(.42*T, .008)*s.shut; deep = min(.55*T, .010)*min(1., s.q.strength**.5); c = b['start']+a*(deep*(1-.35*s.shut)-R)+m*.55
            return [Ball(c+x*w, R, .85, a), Ball(c-x*w, R, .85, a), Grab(b['start'], .013*s.q.size+.004, m+up)]
        return []

    def tick(s, ctx):
        now = time.perf_counter(); dt = min(now-s.last, .08); s.last = now
        if s.hand:
            things = s.hand.tick(s, dt)
        else:
            things = s.things(dt)
        busy = False; t = time.perf_counter()
        for k in s.skins:
            mine = things if (s.down and (s.down['skin'] is k)) else touch.around(k, things) if s.hand else []
            if mine or not k.press.calm():
                k.press.step(mine, max(dt, .01)); s.double(k); s.stage[k.kind].show(); busy = True
        if busy:
            s.speed = (s.speed+[time.perf_counter()-t])[-40:]; s.area.tag_redraw()
        p = s.down and s.down['skin'].press; s.note = f'{p.force:.1f} newton, {1000*np.linalg.norm(p.d[p.live], axis=1).max() if len(p.live) else 0:.0f} mm deep' if p else ''

    def paint(s):
        """A ring where the finger is or would be."""
        h = s.at; b = s.down
        if h is None and not b:
            return
        p, n = (b['p'], -b['axis']) if b else (h[1], h[2]); R = RADIUS[s.way]*s.q.size*(1.9 if s.way == 'PINCH' else 1.); x = np.cross(n, (0., 0., 1.) if abs(n[2]) < .9 else (1., 0., 0.)); x /= np.linalg.norm(x); y = np.cross(n, x); t = np.linspace(0, 2*np.pi, 49); c = p+n*.0015+R*(np.cos(t)[:, None]*x+np.sin(t)[:, None]*y); sh = gpu.shader.from_builtin('UNIFORM_COLOR'); gpu.state.line_width_set(2.); gpu.state.blend_set('ALPHA'); gpu.state.depth_test_set('NONE'); sh.bind(); sh.uniform_float('color', (1., .55, .20, .95) if b else (1., 1., 1., .75)); batch_for_shader(sh, 'LINE_STRIP', {'pos': [tuple(map(float, q)) for q in c]}).draw(sh); gpu.state.blend_set('NONE')

    def close(s, ctx):
        if s.gone:
            return
        s.gone = True
        bpy.types.SpaceView3D.draw_handler_remove(s.draw, 'WINDOW')
        bpy.app.handlers.depsgraph_update_post.remove(s.changed); s.single()
        for k in s.skins:
            k.press.clear(); k.write()
        if s.hand:
            s.hand.close()
        s.area.tag_redraw()
