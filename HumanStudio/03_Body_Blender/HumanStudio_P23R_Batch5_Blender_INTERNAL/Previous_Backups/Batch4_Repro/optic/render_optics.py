import bpy,sys,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=False;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
# Use physically based broad studio lighting; not alter geometry/materials.
for o in list(s.objects):
 if o.type=='LIGHT':o.hide_render=True
s.world.color=(.18,.18,.18);s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.28,.28,.28,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.23
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,pos,power,size,color):
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;ld.color=color;o=bpy.data.objects.new(name,ld);s.collection.objects.link(o);o.location=pos;aim(o,(0,-.025,1.59))
area('Optics key',(-.38,-.55,1.95),32,.5,(1,.96,.92));area('Optics fill',(.45,-.40,1.75),18,.46,(.94,.97,1));area('Optics rim',(0,.35,1.82),18,.45,(1,.91,.83))
camd=bpy.data.cameras.new('Optics review');c=bpy.data.objects.new('Optics review',camd);s.collection.objects.link(c);s.camera=c;camd.type='ORTHO'
def render(name,direction,target,scale,res):
 s.render.resolution_x,s.render.resolution_y=res;camd.ortho_scale=scale;c.location=Vector(target)+Vector(direction).normalized()*1.5;aim(c,target);s.render.filepath=str(R/(name+'.png'));bpy.ops.render.render(write_still=True)
render('Eye_Material_Front',(0,-1,0),(0,-.054,1.602),.112,(1100,480))
render('Eye_Material_45',(1,-1,0),(0,-.054,1.602),.112,(1100,580))
