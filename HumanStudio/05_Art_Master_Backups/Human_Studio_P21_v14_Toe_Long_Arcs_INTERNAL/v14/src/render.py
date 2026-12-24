import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path('v14');O=P/'out';R=O/'Views';R.mkdir(exist_ok=True)
ver=sys.argv[-1]
p=Path('v14/in/000/Female_Integrated_Canonical_v13_Toe_Corners_INTERNAL.blend') if ver=='V13' else O/('Female_Integrated_Canonical_v14_Long_Arc_'+ver+'_INTERNAL.blend')

bpy.ops.wm.open_mainfile(filepath=str(p.resolve()),load_ui=False);s=bpy.context.scene
s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='SINGLE';sh.single_color=(.58,.61,.65);sh.background_type='WORLD';sh.show_object_outline=False
sh.show_cavity=False;sh.show_shadows=False;sh.show_specular_highlight=False
s.world=bpy.data.worlds.new('Neutral gray');s.world.color=(.08,.103,.135);s.view_settings.view_transform='Standard';s.display.render_aa='8'
s.render.image_settings.color_mode='RGB';s.render.image_settings.file_format='PNG';s.render.image_settings.compression=30;s.render.resolution_percentage=100
for o in s.objects:
 if o.type=='MESH':
  vis=o.name.startswith(('Body Canonical |','NailPlate_'))
  o.hide_render=not vis;o.hide_viewport=not vis
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO'
def out(n,d,c,scale):
 t=Vector(c);cam.location=t+Vector(d)*.8;cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=scale;s.render.resolution_x=s.render.resolution_y=1320;s.render.filepath=str((R/f'{ver}_{n}.png').resolve());bpy.ops.render.render(write_still=True)
body=next(o for o in s.objects if o.name.startswith('Body Canonical |'));full=body.data
V=np.array([tuple(v.co) for v in full.vertices])
CN=np.array([tuple(n.vector) for n in full.corner_normals])
nails=[p for p in s.objects if p.name.startswith('NailPlate_')]
for l,sign in [('L',1),('R',-1)]:
 ps=[p for p in full.polygons if all(V[i,0]*sign>.050 and V[i,2]<.156 for i in p.vertices)]
 pts=np.unique(np.concatenate([np.array(p.vertices) for p in ps]));idx=np.full(len(V),-1,np.int32);idx[pts]=np.arange(len(pts))
 new=bpy.data.meshes.new('Display only foot crop');new.from_pydata(V[pts].tolist(),[],[idx[list(p.vertices)].tolist() for p in ps]);new.update()
 for q in new.polygons:q.use_smooth=True
 L=np.concatenate([np.array(p.loop_indices) for p in ps]);new.normals_split_custom_set([tuple(n) for n in CN[L]])
 body.data=new
 for o in nails:o.hide_render=not o.name.startswith('NailPlate_'+l+'_')
 x=sign*.145
 out(l+'_Top',(0,-.003,1),(sign*.137,-.113,.019),.112)
 out(l+'_Angle',(.57*sign,-1,.55),(sign*.136,-.113,.022),.123)
 out(l+'_Sole',(0,-.001,-1),(sign*.136,-.113,.020),.112)
