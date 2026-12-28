"""A neutral studio for every picture of the skin: one large light from the left, a weak one from the right, one from behind. No filter, no retouching, plain sRGB view."""
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]


def load():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'11_Rig_R5/HS_Character.blend'), use_scripts=False)


def setup(size, samples, hair=False, grey=.30):
    s = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.hide_render = True
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 95; s.render.film_transparent = False
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0
    w = bpy.data.worlds.new('R7'); s.world = w; w.use_nodes = True; nt = w.node_tree; b = nt.nodes['Background']; b.inputs[0].default_value = (.55, .57, .60, 1); b.inputs[1].default_value = .32; lp = nt.nodes.new('ShaderNodeLightPath'); m = nt.nodes.new('ShaderNodeMixShader'); c = nt.nodes.new('ShaderNodeBackground'); c.inputs[0].default_value = (grey, grey, grey*1.03, 1)
    nt.links.new(lp.outputs['Is Camera Ray'], m.inputs[0]); nt.links.new(b.outputs[0], m.inputs[1]); nt.links.new(c.outputs[0], m.inputs[2]); nt.links.new(m.outputs[0], nt.nodes['World Output'].inputs[0]); bpy.data.collections['HAIR'].hide_render = not hair; return s


def lights(t, scale=1.):
    for n, p, e, size, col in (('K', (-.9, -1.15, .75), 16., .8, (1, .985, .965)), ('F', (1.2, -1., .15), 3.6, 1.4, (.93, .96, 1)), ('R', (.8, 1.1, .8), 14., .5, (1, 1, 1))):
        o = bpy.data.objects.new('R7_'+n, bpy.data.lights.new('R7_'+n, 'AREA')); bpy.context.scene.collection.objects.link(o); o.data.energy = e*scale**2; o.data.size = size*scale; o.data.color = col; o.location = t+Vector(p)*scale; o.rotation_euler = (t-o.location).to_track_quat('-Z', 'Y').to_euler()


def head():
    b = bpy.data.objects['HS_Rig'].pose.bones; return (b['LeftEye'].head+b['RightEye'].head)/2


def camera(t, turn, dist, lens, up=0.):
    s = bpy.context.scene; c = bpy.data.objects.get('R7_cam')
    if not c:
        c = bpy.data.objects.new('R7_cam', bpy.data.cameras.new('R7_cam')); s.collection.objects.link(c)
    a = math.radians(turn); c.data.lens = lens; c.data.clip_start = .01; c.location = t+Vector((math.sin(a)*dist, -math.cos(a)*dist, up)); c.rotation_euler = (t-c.location).to_track_quat('-Z', 'Y').to_euler(); s.camera = c


def person(i):
    fp = bpy.data.objects['FACE_PANEL']
    for j, k in enumerate(('Base', 'Face1', 'Face2', 'Face3', 'Face4')):
        fp['Preset_'+k] = float(i == j)
    fp.update_tag(); bpy.context.view_layer.update()


def shot(f):
    s = bpy.context.scene; s.render.filepath = str(f); bpy.ops.render.render(write_still=True)
