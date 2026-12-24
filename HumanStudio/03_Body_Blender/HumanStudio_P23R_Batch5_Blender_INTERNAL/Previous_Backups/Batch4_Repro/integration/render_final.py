"""Actual Blender review rendering; no cosmetic geometry changes or saved test mutations."""
from pathlib import Path
from mathutils import Vector
import bpy,math,sys,os
R=Path(__file__).resolve().parent;D=R.parent/'delivery';out=D/'Renders';out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=False;s.cycles.max_bounces=7;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.threads_mode='FIXED';s.render.threads=min(12,os.cpu_count() or 8)
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
# Standard neutral lit studio, no facial retouch. Existing asset lights preserved in saved file.
for o in s.objects:
 if o.type=='LIGHT':o.hide_render=True
 if o.type=='MESH':
  ok=o.name.startswith(('Body Canonical','Head Canonical V2','HS_V2_Neck','HS_V2_Eye_','HS_V2_LidInner_','V2 |','Brow_')) or 'source lash relief' in o.name
  o.hide_render=not ok
world=bpy.data.worlds.new('V2 Material Review World');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.29,.29,.29,1);world.node_tree.nodes['Background'].inputs[1].default_value=.31;s.world=world
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,pos,power,size,color=(1,1,1)):
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;ld.color=color;o=bpy.data.objects.new(name,ld);s.collection.objects.link(o);o.location=pos;aim(o,(0,-.01,1.565))
area('Key | neutral',(-.48,-.78,2.00),45,.88);area('Fill | neutral',(.58,-.70,1.79),22,.75);area('Rim | neutral',(.15,.45,2.05),31,.60)
camd=bpy.data.cameras.new('V2 Material Review');c=bpy.data.objects.new('V2 Material Review',camd);s.collection.objects.link(c);s.camera=c;camd.type='ORTHO'
def render(name,direction,target,scale,size=(850,950),samples=28):
 s.cycles.samples=samples;s.render.resolution_x,s.render.resolution_y=size;camd.ortho_scale=scale;c.location=Vector(target)+Vector(direction).normalized()*1.5;aim(c,target);s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
# Same camera scale for primary full-head views.
center=(0,-.003,1.561)
for n,dr in [('Front',(0,-1,0)),('ThreeQuarter_L',(1,-1,0)),('ThreeQuarter_R',(-1,-1,0)),('Side',(1,0,0)),('Back',(0,1,0))]:
 render('V2_Skin_'+n,dr,center,.326,samples=24)
render('V2_Eyes_Front',(0,-1,0),(0,-.054,1.602),.112,(1100,520),36)
render('V2_Lips',(0,-1,0),(0,-.07,1.54),.085,(850,620),28)
render('V2_Neck_Front',(0,-1,0),(0,.008,1.495),.19,(900,900),24)
render('V2_Neck_Side',(1,0,0),(0,.008,1.495),.19,(900,900),24)
