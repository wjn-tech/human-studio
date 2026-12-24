"""Render four actual head/neck montage inputs, no full-body frame."""
from pathlib import Path
import sys,bpy,json
from mathutils import Vector
R=Path(__file__).resolve().parent;CORE=R.parent.parent/'B5_input/B4/Human_Studio_Core'
sys.path.insert(0,str(CORE/'blender_addon'));import body_lab as lab
lab.register();s=bpy.context.scene;s.hs_body_lab.core_path=str(CORE);s.hs_body_lab.live_quality=False
for o in s.objects:
 if o.type in ('LIGHT','CAMERA'):o.hide_render=True
q=bpy.data.worlds.new('HS B5 crop QA ambient');q.use_nodes=True;s.world=q
q.node_tree.nodes['Background'].inputs[0].default_value=(.207,.25,.33,1)
q.node_tree.nodes['Background'].inputs[1].default_value=.32
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
t0=Vector((0.,.012,1.536))
for j,(pos,intensity,sz) in enumerate((((-.38,-.58,1.96),65,.59),((.34,-.22,1.72),21,.49),((.20,.33,1.83),32,.44))):
 d=bpy.data.lights.new('B5 neck QA %d'%j,'AREA');d.shape='DISK';d.size=sz;d.energy=intensity
 o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=pos;aim(o,t0)
d=bpy.data.cameras.new('B5 portrait crop');d.type='ORTHO';d.ortho_scale=.273
cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);s.camera=cam
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False;s.render.image_settings.file_format='PNG'
s.render.resolution_x=540;s.render.resolution_y=650;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
cases=[('Neutral',{},(0.,-1.,.04)),('Short_Wide',{'height':-.44,'neck_length':-.61,'neck_width':.55,'shoulder_width':.4},(1.,-1.,.02)),('Long_Narrow',{'height':.51,'neck_length':.65,'neck_width':-.55,'shoulder_width':-.39},(-1.,-1.,.03)),('Neck_Depth',{'torso_length':.42,'neck_depth':.58,'shoulder_width':.48},(-1.,0.,.025))]
records=[]
for name,p,vec in cases:
 model,*_=lab._runtime(s);_,hz=model.deform({k:float(v)for k,v in p.items()})
 lab.set_params(s,p,measure=True,symmetry_locked=False);bpy.context.view_layer.update()
 target=t0+Vector((0,0,hz*.75));cam.location=target+Vector(vec).normalized()*1.35;aim(cam,target)
 fn='Pose_'+name+'.png';s.render.filepath=str(R/fn)
 bpy.ops.render.render(write_still=True)
 records.append({'name':name,'sliders':p,'image':fn,'head_dz_m':hz,'neck_normal_error_deg':float(s['_hs_v2_neck_max_normal_error_deg']),'body_lab':'set_params'})
(R/'Blender_Pose_Crop_Manifest.json').write_text(json.dumps(records,indent=2)+'\n')
