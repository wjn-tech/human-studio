"""Actual full character review, with temporary opaque neutral training coverage.
No clothing geometry or underlying anatomy changes. Saved asset untouched."""
import bpy, numpy as np,sys,math,os,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;D=R/'Renders';D.mkdir(exist_ok=True)
scene=bpy.context.scene
body=next(o for o in scene.objects if o.name.startswith('Body Canonical'))
# Use metrical canonical rest coordinates for temporary coverage. Shape/UV are untouched.
bm=body.data.materials[0].copy();bm.name='B5 review only | opaque gray training coverage'
body.data.materials[0]=bm;nt=bm.node_tree;ns=nt.nodes;ls=nt.links
output=next(n for n in ns if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
orig=output.inputs['Surface'].links[0].from_socket
attr=ns.new('ShaderNodeAttribute');attr.attribute_name='HS_Skin_Rest';sep=ns.new('ShaderNodeSeparateXYZ');ls.new(attr.outputs['Vector'],sep.inputs['Vector'])
def node_math(op,a,b=None):
 n=ns.new('ShaderNodeMath');n.operation=op
 for i,v in enumerate([a,b]):
  if v is None:continue
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:ls.new(v,n.inputs[i])
 return n.outputs[0]
def ramp(a,lo,hi,x,y):
 n=ns.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHERSTEP';ls.new(a,n.inputs[0]);n.inputs[1].default_value=lo;n.inputs[2].default_value=hi;n.inputs[3].default_value=x;n.inputs[4].default_value=y;return n.outputs[0]
# Opaque sports top + cycling shorts, surface-only review coverage. Wide sleeves,
# full upper body and pelvis coverage; not real fit garment or collision asset.
z=sep.outputs['Z'];x=node_math('ABSOLUTE',sep.outputs['X'])
low=ramp(z,.755,.766,0,1);top=ramp(z,1.433,1.441,1,0);arm=ramp(x,.275,.281,1,0);factor=node_math('MULTIPLY',node_math('MULTIPLY',low,top),arm)
cloth=ns.new('ShaderNodeBsdfPrincipled');cloth.inputs['Base Color'].default_value=(.105,.115,.13,1);cloth.inputs['Roughness'].default_value=.77
tex=ns.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=1100;tex.inputs['Detail'].default_value=2;ls.new(attr.outputs['Vector'],tex.inputs['Vector']);bump=ns.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00008;ls.new(tex.outputs['Fac'],bump.inputs['Height']);ls.new(bump.outputs['Normal'],cloth.inputs['Normal'])
mix=ns.new('ShaderNodeMixShader');ls.new(factor,mix.inputs[0]);ls.new(orig,mix.inputs[1]);ls.new(cloth.outputs[0],mix.inputs[2]);ls.new(mix.outputs[0],output.inputs['Surface'])
# Use exact V2 approved visible actors and all 20 nail plates.
names=json.load(open(R.parent.parent/'B5_input/B4/Human_Studio_Core/canonical/manifest.json'))['head_objects']
for o in scene.objects:
 if o.type=='MESH':
  active=o==body or o.name in names or o.name.startswith(('HandNailPlate_','NailPlate_'))
  o.hide_render=not active
 if o.type=='LIGHT':o.hide_render=True
world=bpy.data.worlds.new('Full Review World');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.30,.30,.30,1);world.node_tree.nodes['Background'].inputs[1].default_value=.36;scene.world=world
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,xyz,power,size):
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;o=bpy.data.objects.new(name,ld);scene.collection.objects.link(o);o.location=xyz;aim(o,(0,0,.9))
area('Review large key',(-2.4,-3.8,3.4),975,3.0);area('Review large fill',(2.6,-3.2,2.0),520,2.7);area('Review rim',(.4,2.4,2.8),650,2.4)
camd=bpy.data.cameras.new('Full body orthographic review');camd.type='ORTHO';camd.ortho_scale=1.90;c=bpy.data.objects.new('Full body review',camd);scene.collection.objects.link(c);scene.camera=c
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.cycles.max_bounces=6;scene.render.resolution_x=1450;scene.render.resolution_y=1450;scene.render.resolution_percentage=100;scene.render.threads_mode='FIXED';scene.render.threads=min(12,os.cpu_count() or 8)
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.render.image_settings.file_format='PNG'
def render(tag,dr):
 p=Vector((0,-.003,.850));c.location=p+Vector(dr).normalized()*5;aim(c,p);scene.render.filepath=str(D/(tag+'.png'));bpy.ops.render.render(write_still=True)
for tag,dr in [('Front',(0,-1,0)),('Left45',(1,-1,0)),('Right45',(-1,-1,0)),('Side',(1,0,0)),('Back',(0,1,0))]:render('Integrated_V2_'+tag,dr)
# Additional clay covered polygon model review. Material slots overrides are transient.
clay=bpy.data.materials.new('B5 review only | clay');clay.use_nodes=True;p=clay.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.48,.48,.48,1);p.inputs['Roughness'].default_value=.64
# Replace skin contribution to coverage with gray, preserving garment-only masking.
claynode=ns.new('ShaderNodeBsdfPrincipled');claynode.inputs['Base Color'].default_value=(.48,.48,.48,1);claynode.inputs['Roughness'].default_value=.64;ls.new(claynode.outputs[0],mix.inputs[1])
for o in scene.objects:
 if o.type=='MESH' and not o.hide_render and o!=body:
  for j in range(len(o.data.materials)):o.data.materials[j]=clay
scene.cycles.samples=16
for tag,dr in [('Front',(0,-1,0)),('Side',(1,0,0)),('Back',(0,1,0))]:render('Integrated_V2_Clay_'+tag,dr)
