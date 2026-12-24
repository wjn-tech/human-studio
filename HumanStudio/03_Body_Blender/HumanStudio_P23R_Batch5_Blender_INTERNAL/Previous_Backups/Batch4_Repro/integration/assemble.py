"""Final V2 Batch4 assembly, no shape writes. Run on final skin blend."""
import bpy,sys,runpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;B=R.parent;D=B/'delivery'
D.mkdir(exist_ok=True)
source=Path(bpy.data.filepath).resolve()
assert source.name.endswith('SkinProcedural_RefinedBroad.blend')
# New eye/oral shader materials and original authored iris textures, geometry untouched.
runpy.run_path(str(B/'optic/build_optics.py'),init_globals={'NO_SAVE':True})
sys.path.insert(0,str(B/'semantics'))
from attach_head_fields_blender import attach_fields
head=next(o for o in bpy.context.scene.objects if o.name.startswith('Head Canonical V2'))
result=attach_fields(head,npz_path=B/'semantics/Head_Region_Weights_V2_RefinedBroad.npz',spec_path=B/'semantics/Head_Region_Weights_Spec_V2_RefinedBroad.json')
(R/'Attached_Head_Fields_Report.json').write_text(json.dumps(result,indent=2))
# Material review camera/lights. Keep original data; hide legacy lights for consistent look.
s=bpy.context.scene
for o in s.objects:
 if o.type=='LIGHT':o.hide_render=True
world=bpy.data.worlds.new('HS V2 neutral studio');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.30,.30,.30,1);world.node_tree.nodes['Background'].inputs[1].default_value=.31;s.world=world
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,xyz,power,size):
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;o=bpy.data.objects.new(name,ld);s.collection.objects.link(o);o.location=xyz;aim(o,(0,-.01,1.565))
area('V2 Studio Key',(-.48,-.78,2.00),45,.88);area('V2 Studio Fill',(.58,-.70,1.79),22,.75);area('V2 Studio Rim',(.15,.45,2.05),31,.60)
cam=bpy.data.cameras.new('V2 Material Review');cam.type='ORTHO';cam.ortho_scale=.334;c=bpy.data.objects.new('V2 Material Review',cam);s.collection.objects.link(c);c.location=(0,-1.5,1.562);aim(c,(0,-.003,1.562));s.camera=c
s.render.engine='CYCLES';s.cycles.samples=64;s.cycles.use_denoising=False;s.render.resolution_x=1000;s.render.resolution_y=1100;s.render.resolution_percentage=100;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s['HS_head_status']='V2 P23R Batch4 material + semantic review candidate; approved Batch3 geometry frozen within this stage; final topology freeze pending'
s['HS_production_release_allowed']=False
# Keep all prior original data intact, no commercial-source-derived map activated by default.
s['HS_source_art_licensing']='Internal only until source and reference rights confirmed'
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Female_Integrated_Master_V2_Batch4.blend'),compress=True)
print('Batch4 assembly saved; geometry not edited.',flush=True)
