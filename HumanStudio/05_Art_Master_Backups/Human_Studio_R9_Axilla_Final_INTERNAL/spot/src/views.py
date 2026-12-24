import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path('spot'); R=P/'out'/'Views'
mode=sys.argv[-1]
file=Path('axilla/out/Female_Integrated_Axilla_Study.blend') if mode=='R8' else P/'out'/'Female_Integrated_Axilla_Final.blend'
bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False)
if mode=='R8':
 o=bpy.data.objects['Body Art Master | R8 axilla study']; m=o.data
 v=np.zeros(3*len(m.vertices),np.float32);m.vertices.foreach_get('co',v)
 f=np.zeros(3*len(m.polygons),np.int32);m.polygons.foreach_get('vertices',f)
 np.savez_compressed(P/'work'/'input.npz',V=v.reshape(-1,3),F=f.reshape(-1,3))
 print(o.matrix_world,flush=True)
s=bpy.context.scene;s.frame_set(1);s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='SINGLE';sh.single_color=(.57,.59,.63);sh.background_type='WORLD'
sh.show_cavity=False;sh.show_shadows=False;sh.show_specular_highlight=False
s.world=bpy.data.worlds.new('Matched gray studio');s.world.color=(.090,.110,.138);s.view_settings.view_transform='Standard';s.display.render_aa='8'
s.render.image_settings.color_mode='RGB';s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO'
def out(k,d,ctr,sz,w,h):
 c=Vector(ctr);cam.location=c+Vector(d)*3;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=sz;s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath=str((R/(mode+'_'+k+'.png')).resolve());bpy.ops.render.render(write_still=True)

shots=[
 ('Detail',(-1,-.66,0),(-.101,-.017,1.261),.064),
 ('Side',(-1,0,0),(-.101,-.017,1.261),.064),
 ('Context',(-1,-.66,0),(0,0,1.265),.40)]
import json
(P/'work'/'views.json').write_text(json.dumps(shots))
for k,d,c,w in shots: out(k,d,c,w,1000,1000)
