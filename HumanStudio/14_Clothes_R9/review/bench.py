"""The character file for tests and pictures without a window: figures, poses, movements and outfits as the panels make them."""
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'12_Soft_R6'), str(ROOT/'11_Rig_R5'), str(ROOT/'08_R4_Tissue'), str(ROOT/'08_R4_Tissue/blender'), str(ROOT/'13_Skin_R7'), str(ROOT/'13_Skin_R7/review')]; sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
import numpy as np                                                                         # noqa: E402
from mathutils import Vector                                                               # noqa: E402

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'11_Rig_R5/HS_Character.blend'), use_scripts=False)
import hs_tissue_lab as T                                                                  # noqa: E402
from clothes import blend as C                                                             # noqa: E402
from rig import blend as B, motion                                                         # noqa: E402
from soft import blend as X, moves as V                                                    # noqa: E402

s = bpy.context.scene; O = bpy.data.objects
if not hasattr(bpy.types.Scene, 'hs_tissue_r4'):
    T.register()
lab, model = T.connect(s); X.lab = lambda _: (T, lab, model)


def panel(name, path):
    q = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m


P, W, K = panel('hs_pose_panel', ROOT/'11_Rig_R5/rig_panel.py'), panel('hs_soft_panel', ROOT/'12_Soft_R6/soft_panel.py'), panel('hs_clothes_panel', HERE/'clothes_panel.py'); P.pack = lambda: (B, motion); P.lab = X.lab; P.more = lambda: V; W.pack = lambda: (B, X, V); W.register(); K.pack = lambda: (B, X, V, C); K.register(); arm = O['HS_Rig']; P.follow_first(s)


def figure(tissue=None, body=None):
    """Sliders of tissue and body. Everything not named goes to zero, the model figure stays."""
    for k in lab.slider_values(s):
        lab._write_control(s.hs_body_lab, k, (body or {}).get(k, 0.))
    T.set_values(s, dict(tissue or {})); P.follow(s, True); bpy.context.view_layer.update()


def look(name): _, t, b = next(x for x in W.LOOKS if x[0] == name); figure(t, b)


def clothes(act=''):
    """Work out what is worn, for the movement `act` or for the pose at rest."""
    if not K.worn():
        return None
    j = K.plan(s, B, X, V, C, act)
    while j.done < 1.:
        j.step()
    for n, D in zip(K.worn(), j.result()):
        C.rest(n, D[-1], 'x') if j.stay_ else C.film(n, D, 1, True, 'x')
    bpy.context.view_layer.update(); return j


def pose(name): P.play(s, name); bpy.context.view_layer.update(); W.pose(s, B, X, 'x'); bpy.context.view_layer.update(); return clothes()


def move(name):
    P.play(s, name); X.hide(O[X.STOOL], True); j = X.Loop(s, W.choice(s.hs_soft), B.rig(), V.MOVES.get(name, motion.walk), V.LENGTH[name])
    while j.go(5.) < 1.:
        pass
    X.film(j.result(), 1, True, 'x'); clothes(name); return V.LENGTH[name]


def wear(*names): C.wear(s, names); bpy.context.view_layer.update()


def shoes(name, colours=None):
    from clothes import shoes as F
    o = F.change(s, name, colours, play=lambda p: pose(p) if p not in V.LENGTH else move(p)); bpy.context.view_layer.update(); return o


def dress(name):
    """An outfit together with the shoes that belong to it, as the button does it."""
    from clothes import shoes as F
    C.wear(s, [name] if name else []); F.with_outfit(s, [name] if name else [], play=lambda p: pose(p) if p not in V.LENGTH else move(p)); bpy.context.view_layer.update()


def camera(turn, middle, height, lens=70., x=0.):
    """From the front (0) turned to her left side, looking level at `middle`, showing `height` metres."""
    c = O.get('HS review camera')
    if c is None:
        c = O.new('HS review camera', bpy.data.cameras.new('HS review camera')); s.collection.objects.link(c)
    c.data.lens = lens; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24.; d = height*lens/24.; a = math.radians(turn); t = Vector((x, 0, middle)); c.location = t+Vector((math.sin(a)*d, -math.cos(a)*d, .05)); c.rotation_euler = (t-c.location).to_track_quat('-Z', 'Y').to_euler(); s.camera = c


def studio(size, samples, hair=False):
    import studio as Q
    from skin import blend as K_, values as V_
    Q.setup(size, samples, hair); Q.lights(Vector((0, 0, 1.0)), 2.2); K_.put(V_.look('Soft glam')); f = O.get('HC floor')
    if f is None:
        bpy.ops.mesh.primitive_plane_add(size=14); f = bpy.context.object; f.name = 'HC floor'; m = bpy.data.materials.new('HC floor'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.30, .31, .325, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; f.data.materials.append(m)
    s.cycles.max_bounces = 5; s.cycles.transparent_max_bounces = 12


def near(turn, at, height, up=.1, lens=70.):
    """The review camera close to a place, `up` metres above it."""
    camera(turn, at[2], height, lens); c = s.camera; t = Vector(at); a = math.radians(turn); d = height*lens/24.; c.location = t+Vector((math.sin(a)*d, -math.cos(a)*d, up)); c.rotation_euler = (t-c.location).to_track_quat('-Z', 'Y').to_euler()


def shot(f): s.render.filepath = str(f); bpy.ops.render.render(write_still=True)
