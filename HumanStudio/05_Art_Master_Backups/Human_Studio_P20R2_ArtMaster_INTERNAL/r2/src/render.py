import bpy, sys,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path('r2');W=P/'work';O=P/'out';R=O/'High_Resolution_Views' if sys.argv[-1] in ['F01','Source'] else O/'Final_Review_Views';R.mkdir(exist_ok=True)
Q=np.load(W/'capture.npz')
mode=sys.argv[-1] if '--' in sys.argv else 'New'
def op(path):bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()),load_ui=False)
if mode in ['New','Suit','Local']:
 op(O/'Female_Integrated_ArtMaster.blend')
 C=bpy.data.collections.get('Optional | gray training suit silhouette, static review only')
 C.hide_render=mode!='Suit';C.hide_viewport=mode!='Suit'
elif mode=='F01':
 op('f01/out/Human_Studio_F01_Route_A_REVIEW.blend')
 o=bpy.data.objects['F01 A | review assembly']
 keep=[o.name,'R | single-surface procedural globe','L | single-surface procedural globe','Lower dental arch | hinge','Upper dental arch | fixed','Tongue | hinge','Continuous oral lining']
 for a in bpy.context.scene.objects:
  if a.type=='MESH':a.hide_render=a.name not in keep
else:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 # Same source geometry to the same X/Y/Z artmaster frame; remove no source islands
 # for outer render (previous source analysis keeps their separate original record).
 a=np.load('f01/work/source_geometry.npz');v=a['V'];f=a['T'];lo=v.min(0);hi=v.max(0)
 v=v-np.r_[(lo[:2]+hi[:2])/2,lo[2]];v*=1.7/(hi[2]-lo[2]);v[:,1]-=.0149225
 m=bpy.data.meshes.new('50 Original Quote');m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,np.float32).ravel())
 m.loops.add(f.size);m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype=np.int32).ravel())
 m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype=np.int32));m.polygons.foreach_set('loop_total',np.full(len(f),3,np.int32));m.update(calc_edges=True);m.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
 o=bpy.data.objects.new('Original source GLB geometry',m);bpy.context.scene.collection.objects.link(o)
s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL' if mode=='Suit' else 'SINGLE';sh.single_color=(.57,.59,.63);sh.background_type='WORLD'
sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=.33;sh.curvature_valley_factor=.27;sh.cavity_ridge_factor=.43;sh.cavity_valley_factor=.33
sh.show_shadows=False;sh.show_specular_highlight=False
s.world=bpy.data.worlds.new('Matte gray studio');s.world.color=(.085,.102,.128);s.view_settings.view_transform='Standard'
s.display.render_aa='8';s.render.image_settings.color_mode='RGB';s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100
bpy.ops.object.camera_add();c=bpy.context.object;s.camera=c;c.data.type='ORTHO'
def render(key,d,ctr,scale,w,h):
 ctr=Vector(ctr);c.location=ctr+Vector(d)*3;c.rotation_euler=(ctr-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=scale;s.render.resolution_x=w;s.render.resolution_y=h
 s.render.filepath=str((R/f'{mode}_{key}.png').resolve());bpy.ops.render.render(write_still=True)
angles=[('Front',(0,-1,0)),('Left',(-1,0,0)),('Back',(0,1,0)),('Left45',(-1,-1,0)),('Right45',(1,-1,0))]
if mode!='Local':
 for k,d in angles:
  if mode=='Suit' and k=='Right45':continue
  render('Full_'+k,d,(0,0,.85),1.94,1600,1800)
if mode not in ['Suit','Local']:
 for k,d in [('Front',(0,-1,0)),('Left',(-1,0,0)),('Back',(0,1,0)),('Left45',(-1,-1,0))]:
  render('Neck_'+k,d,(0,.012,1.464),.415,1600,1460)
if mode=='Local':
 for k,d,ctr,scale in [
 ('Shoulder_Clavicle',(-.5,-1,.09),(0,0,1.363),.58),
 ('Abdomen',(0,-1,.018),(0,-.02,1.105),.454),
 ('Pelvis',(0,1,.04),(0,.012,.875),.462),
 ('Knee_Calf',(-.32,-1,0),(0,-.008,.405),.661),
 ('Arm_Elbow',(-.13,-1,.18),(.423,.034,1.376),.642),
 ('Hand',(0,-.036,1),(.735,-.005,1.375),.23),
 ('Ankle_Foot',(-.38,-1,.08),(0,-.04,.100),.395)]:
  render(k,d,ctr,scale,1600,1430)
