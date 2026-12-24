"""Human Studio authored optical skin. Adds material data only; never writes mesh coordinates or UV."""
import os,sys,json
from pathlib import Path
from mathutils import Vector
import bpy,numpy as np

def linear(r):return ((r+.055)/1.055)**2.4 if r>.04045 else r/12.92
def rgb(hex):
 return tuple(linear(int(hex[i:i+2],16)/255) for i in (0,2,4))+(1.,)
def ramp(a,l,h):
 t=np.clip((a-l)/(h-l),0,1)
 return t*t*(3-2*t)
def gaussian(x,c,s):return np.exp(-.5*((x-c)/s)**2)
def attr(mesh,name,arr,vector=False):
 a=mesh.attributes.get(name) or mesh.attributes.new(name,'FLOAT_VECTOR' if vector else 'FLOAT_COLOR','POINT')
 a.data.foreach_set('vector' if vector else 'color',np.asarray(arr,dtype=np.float32).ravel())
 return a

def author_masks(obj):
 m=obj.data
 v=np.array([obj.matrix_world@p.co for p in m.vertices],dtype=np.float64)
 x,y,z=v.T;ax=np.abs(x);front=1-ramp(y,-.043,-.007)
 g=lambda x,c,w: gaussian(x,c,w)
 headGate=ramp(z,1.488,1.516)
 cheeks=g(ax,.043,.016)*g(z,1.574,.018)*front*headGate
 ears=ramp(ax,.058,.070)*g(z,1.575,.024)*headGate
 nasal=g(ax,.006,.014)*g(z,1.565,.012)*front*headGate
 lids=g(ax,.031,.023)*g(z,1.592,.009)*front*headGate
 fore=g(z,1.651,.021)*front*headGate
 elbow=g(ax,.399,.049)*g(z,1.391,.038)
 knee=g(z,.511,.056)*ramp(ax,.031,.059)
 shoulder=g(ax,.150,.065)*g(z,1.421,.039)
 torso=g(z,1.257,.222)*(1-ramp(ax,.117,.236))
 back=ramp(y,.006,.076)*torso
 abdomen=g(z,1.089,.084)*(1-ramp(ax,.095,.181))
 distal_h=ramp(ax,.655,.716)*ramp(z,1.27,1.335)
 palm=distal_h*(1-ramp(z,1.366,1.387))*(1-.4*ramp(ax,.752,.789))
 fingers=distal_h*ramp(ax,.728,.780)
 plantar=(1-ramp(z,.011,.035))*(1-ramp(y,.016,.081))
 foot=(1-ramp(z,.045,.123))*ramp(ax,.032,.082)
 redness=np.clip(.58*cheeks+.53*nasal+.51*ears+.26*elbow+.28*knee+.32*fingers+.29*foot+.11*shoulder,0,1)
 muted=np.clip(.61*lids+.17*back+.10*abdomen+.13*knee,0,1)
 light=np.clip(.52*palm+.65*plantar+.18*fore+.17*abdomen,0,1)
 oil=np.clip(.24*fore+.66*nasal+.25*cheeks+.17*torso,0,1)
 ridges=np.clip(.88*palm+.84*plantar+.25*fingers,0,1)
 scatter=np.clip(.74*ears+.37*cheeks+.08*torso+.10*foot,0,1)
 collar=(1-ramp(abs(z-1.488),.002,.029))*(1-ramp(ax,.074,.090))
 attr(m,'HS_Skin_Rest',v,True)
 attr(m,'HS_Skin_Masks',np.column_stack([redness,muted,light,np.ones(len(v))]))
 attr(m,'HS_Skin_Optics',np.column_stack([oil,ridges,scatter,np.ones(len(v))]))
 return dict(vertices=len(v),max_red=float(redness.max()),max_ridges=float(ridges.max()),neck_carriers=int(np.sum(collar>.98)))

def group(name,ins,outs):
 g=bpy.data.node_groups.get(name) or bpy.data.node_groups.new(name,'ShaderNodeTree')
 g.nodes.clear()
 for v in list(g.interface.items_tree):g.interface.remove(v)
 for way,rows in [('INPUT',ins),('OUTPUT',outs)]:
  for n,t,value in rows:
   s=g.interface.new_socket(name=n,in_out=way,socket_type=t)
   if value is not None:s.default_value=value
 new(g,'NodeGroupInput',-980,50).name='Inputs'
 new(g,'NodeGroupOutput',910,40).name='Outputs'
 return g
def new(g,typ,x=0,y=0,label=None):
 n=g.nodes.new(typ);n.location=(x,y)
 if label:n.label=label
 return n
def link(g,v,d):
 if isinstance(v,bpy.types.NodeSocket):g.links.new(v,d)
 else:d.default_value=v
def fn(g,op,a,b=None,x=0,y=0,c=None):
 n=new(g,'ShaderNodeMath',x,y);n.operation=op;link(g,a,n.inputs[0])
 if b is not None:link(g,b,n.inputs[1])
 if c is not None:link(g,c,n.inputs[2])
 return n.outputs[0]
def vec(g,op,a,b,x=0,y=0):
 n=new(g,'ShaderNodeVectorMath',x,y);n.operation=op
 link(g,a,n.inputs[0]);link(g,b,n.inputs['Scale'] if op=='SCALE' else n.inputs[1]);return n.outputs['Vector']
def separate(g,z,x,y):
 n=new(g,'ShaderNodeSeparateXYZ',x,y);link(g,z,n.inputs[0]);return n.outputs
def rgbsep(g,z,x,y):
 n=new(g,'ShaderNodeSeparateColor',x,y);n.mode='RGB';link(g,z,n.inputs[0]);return n.outputs
def mix(g,a,b,f,x,y):
 n=new(g,'ShaderNodeMixRGB',x,y);link(g,f,n.inputs[0]);link(g,a,n.inputs[1]);link(g,b,n.inputs[2]);return n.outputs[0]
def noise(g,p,scale,detail,x,y):
 n=new(g,'ShaderNodeTexNoise',x,y);link(g,p,n.inputs['Vector']);link(g,scale,n.inputs['Scale']);link(g,detail,n.inputs['Detail'])
 n.inputs['Roughness'].default_value=.62
 return n.outputs[0]
def sub(g,child,data,x,y):
 n=new(g,'ShaderNodeGroup',x,y);n.node_tree=child;n.label=child.name
 for k,v in data.items():link(g,v,n.inputs[k])
 return n.outputs

V='NodeSocketVector';F='NodeSocketFloat';C='NodeSocketColor';S='NodeSocketShader'
def make_color():
 g=group('HS 01 | Base Color and Regional Variation',[('Rest',V,None),('Masks',C,None),('Lip',F,0.),('Tint',C,rgb('C3927E'))],[('Color',C,None),('Regional Color',C,None)])
 i=g.nodes['Inputs'].outputs;o=g.nodes['Outputs'].inputs
 r=rgbsep(g,i['Masks'],-770,115)
 t=mix(g,i['Tint'],rgb('BE7969'),fn(g,'MULTIPLY',r[0],.78,-620,80),-440,280)
 t=mix(g,t,rgb('AF8980'),fn(g,'MULTIPLY',r[1],.67,-420,0),-210,280)
 t=mix(g,t,rgb('D8B29B'),fn(g,'MULTIPLY',r[2],.74,-210,-55),25,280)
 # Several independent frequency bands. Use actual authored spatial variation, never bake shadows into albedo.
 meso=noise(g,i['Rest'],570.,2.,-680,-500)
 mottle=noise(g,i['Rest'],128.,3.,-450,-470)
 f=fn(g,'MULTIPLY_ADD',meso,.058,-190,-320,c=-.029)
 h=fn(g,'MULTIPLY_ADD',mottle,.050,15,-320,c=.95)
 gain=fn(g,'ADD',f,h,190,-300)
 t=vec(g,'SCALE',t,gain,255,280)
 lip=mix(g,rgb('9B5F58'),rgb('AE7469'),meso,0,-555)
 t=mix(g,t,lip,fn(g,'MULTIPLY',i['Lip'],.93,210,-105),475,280)
 link(g,t,o['Color']);link(g,i['Masks'],o['Regional Color'])
 return g

def make_optical():
 g=group('HS 02 | Roughness Specular SSS',[('Rest',V,None),('Optics',C,None),('Lip',F,0.),('Roughness Bias',F,0.),('Scatter Strength',F,.115)],[(s,F,None) for s in ('Roughness','Specular','SSS')])
 i=g.nodes['Inputs'].outputs;o=g.nodes['Outputs'].inputs
 c=rgbsep(g,i['Optics'],-770,0)
 n=noise(g,i['Rest'],401,2,-780,-420)
 a=fn(g,'MULTIPLY_ADD',c[0],-.097,-530,200,c=.49)
 r=fn(g,'ADD',a,fn(g,'MULTIPLY',c[1],.045,-520,-65),-335,190)
 r=fn(g,'ADD',r,fn(g,'MULTIPLY_ADD',n,.098,-530,-295,c=-.049),-140,190)
 r=fn(g,'ADD',r,i['Roughness Bias'],50,190)
 r=fn(g,'SUBTRACT',r,fn(g,'MULTIPLY',i['Lip'],.08,-85,-55),240,190)
 r=fn(g,'MINIMUM',fn(g,'MAXIMUM',r,.31,390,150),.67,560,145)
 spec=fn(g,'MULTIPLY_ADD',c[0],.065,-250,-265,c=.32)
 ss=fn(g,'ADD',i['Scatter Strength'],fn(g,'MULTIPLY',c[2],.074,-500,-540),-270,-550)
 link(g,r,o['Roughness']);link(g,spec,o['Specular']);link(g,ss,o['SSS'])
 return g

def make_micro():
 g=group('HS 03 | Pores and Micro Normal',[('Position M',V,None),('Optics',C,None),('Strength',F,1.),('Pore Scale',F,1.),('Pore Diameter',F,.115),('Pore Depth M',F,.000055),('Base Normal',V,None)],[('Normal',V,None),('Pore Height',F,None)])
 i=g.nodes['Inputs'].outputs;o=g.nodes['Outputs'].inputs
 q=rgbsep(g,i['Optics'],-910,-360)
 scale=fn(g,'MULTIPLY',i['Pore Scale'],2060.,-780,240)
 n=new(g,'ShaderNodeTexVoronoi',-570,260,'Irregular pore cells in metres')
 n.feature='F1';n.distance='EUCLIDEAN'
 link(g,i['Position M'],n.inputs['Vector']);link(g,scale,n.inputs['Scale']);n.inputs['Randomness'].default_value=.93
 d=fn(g,'DIVIDE',n.outputs['Distance'],i['Pore Diameter'],-340,285)
 pore=fn(g,'POWER',fn(g,'MINIMUM',d,1.,-175,270),.73,5,245)
 n2=noise(g,i['Position M'],840,2,-580,-195)
 fine=noise(g,vec(g,'MULTIPLY',i['Position M'],(1.10,.54,2.5),-760,-620),1320,2,-560,-650)
 p=fn(g,'MULTIPLY_ADD',n2,.27,-50,-100,c=0.)
 h=fn(g,'ADD',fn(g,'MULTIPLY',pore,.59,135,255),p,300,225)
 ridge=fn(g,'MULTIPLY',fine,fn(g,'MULTIPLY',q[1],.26,-245,-505),-50,-475)
 h=fn(g,'ADD',h,ridge,460,206)
 b=new(g,'ShaderNodeBump',680,245)
 link(g,fn(g,'MULTIPLY',i['Strength'],.50,470,-110),b.inputs['Strength'])
 link(g,i['Pore Depth M'],b.inputs['Distance'])
 link(g,h,b.inputs['Height']);link(g,i['Base Normal'],b.inputs['Normal'])
 link(g,b.outputs['Normal'],o['Normal']);link(g,h,o['Pore Height'])
 return g

def make_master():
 ins=[('Rest Position M',V,None),('Detail Position M',V,None),('Surface Normal',V,None),('Skin Masks',C,(0,0,0,1)),('Optics Masks',C,(0,0,0,1)),('Lip Mask',F,0.),
      ('Skin Tint',C,rgb('C3927E')),('Roughness Bias',F,0.),('Scatter Strength',F,.115),('Detail Strength',F,1.),('Pore Scale',F,1.),('Pore Diameter',F,.115),('Pore Depth M',F,.000055),
      ('UV Tangent Normal',C,(.5,.5,1,1)),('Macro Normal Strength',F,0.),('Displacement Data M',F,0.)]
 outs=[('Shader',S,None),('Base Color',C,None),('Normal Preview',C,None),('Roughness',F,None),('SSS Factor',F,None),('Region Preview',C,None),('Pore Height',F,None),('Displacement Data M',F,None)]
 g=group('Human Studio Skin Master V1.0',ins,outs)
 i=g.nodes['Inputs'].outputs;o=g.nodes['Outputs'].inputs
 c=sub(g,make_color(),{'Rest':i['Rest Position M'],'Masks':i['Skin Masks'],'Lip':i['Lip Mask'],'Tint':i['Skin Tint']},-510,520)
 p=sub(g,make_optical(),{'Rest':i['Rest Position M'],'Optics':i['Optics Masks'],'Lip':i['Lip Mask'],'Roughness Bias':i['Roughness Bias'],'Scatter Strength':i['Scatter Strength']},-500,160)
 n=group('HS 04 | Tangent Normal Decode',[('Texel',C,(.5,.5,1.,1.)),('Weight',F,0.)],[('Normal',V,None)])
 no=new(n,'ShaderNodeNormalMap',0,0);no.space='TANGENT';no.uv_map='Body_UV_v14'
 l=n.nodes['Inputs'].outputs
 link(n,l['Texel'],no.inputs['Color']);link(n,l['Weight'],no.inputs['Strength']);link(n,no.outputs['Normal'],n.nodes['Outputs'].inputs['Normal'])
 nb=sub(g,n,{'Texel':i['UV Tangent Normal'],'Weight':i['Macro Normal Strength']},-505,-80)
 # Mix fallback to geometric shading normal for UV-less head (no tangent layer).
 vm=new(g,'ShaderNodeMix',-290,-145);vm.data_type='VECTOR'
 fa=fn(g,'GREATER_THAN',i['Macro Normal Strength'],1.e-8,-510,-355)
 link(g,fa,vm.inputs[0]);link(g,i['Surface Normal'],vm.inputs[4]);link(g,nb[0],vm.inputs[5])
 b=sub(g,make_micro(),{'Position M':i['Detail Position M'],'Optics':i['Optics Masks'],'Strength':i['Detail Strength'],'Pore Scale':i['Pore Scale'],'Pore Diameter':i['Pore Diameter'],'Pore Depth M':i['Pore Depth M'],'Base Normal':vm.outputs[1]},-15,-120)
 ps=new(g,'ShaderNodeBsdfPrincipled',340,550,'Skin surface response in project metres')
 for k,v in {'Base Color':c[0],'Roughness':p['Roughness'],'Normal':b[0],'IOR':1.43,'Specular IOR Level':p['Specular'],'Subsurface Weight':p['SSS'],'Subsurface Radius':(1.,.48,.26),'Subsurface Scale':.0031,'Coat Weight':.024,'Coat Roughness':.47}.items():link(g,v,ps.inputs[k])
 normal=vec(g,'ADD',vec(g,'SCALE',b[0],.5,380,-330),(.5,.5,.5),590,-330)
 for k,v in {'Shader':ps.outputs[0],'Base Color':c[0],'Normal Preview':normal,'Roughness':p[0],'SSS Factor':p['SSS'],'Region Preview':c[1],'Pore Height':b[1],'Displacement Data M':i['Displacement Data M']}.items():link(g,v,o[k])
 return g
def attach_skin(obj,tree,name,mapfile=None,dispfile=None,bake_weight=0.,lip=False):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 m.use_nodes=True; m.diffuse_color=rgb('C3927E');m['HS_DETAIL_DEFAULT']=1.0
 g=m.node_tree;g.nodes.clear()
 out=new(g,'ShaderNodeOutputMaterial',440,160);node=new(g,'ShaderNodeGroup',140,160);node.name='HS_SKIN_MASTER';node.node_tree=tree
 if lip:
  al=new(g,'ShaderNodeAttribute',-440,-460,'Vermilion mask from approved geometry');al.attribute_name='HS_LipMask'
  link(g,al.outputs['Fac'],node.inputs['Lip Mask'])
 geom=new(g,'ShaderNodeNewGeometry',-440,360,'Physical detail space')
 link(g,geom.outputs['Position'],node.inputs['Detail Position M']);link(g,geom.outputs['Normal'],node.inputs['Surface Normal'])
 for a,s,t,y in [('HS_Skin_Rest','Rest Position M','Vector',90),('HS_Skin_Masks','Skin Masks','Color',-95),('HS_Skin_Optics','Optics Masks','Color',-290)]:
  attrn=new(g,'ShaderNodeAttribute',-440,y);attrn.attribute_name=a;link(g,attrn.outputs[t],node.inputs[s])
 if (mapfile and mapfile.exists()) or (dispfile and dispfile.exists()):
  uv=new(g,'ShaderNodeUVMap',-1000,-605);uv.uv_map='Body_UV_v14'
  def image(p,label,y):
   n=new(g,'ShaderNodeTexImage',-715,y,label);im=bpy.data.images.load(str(p),check_existing=True);im.colorspace_settings.name='Non-Color';im.pack();n.image=im
   link(g,uv.outputs['UV'],n.inputs['Vector'])
   return n.outputs['Color']
  if mapfile and mapfile.exists():
   link(g,image(mapfile,'Body high-to-low normal',-605),node.inputs['UV Tangent Normal'])
   node.inputs['Macro Normal Strength'].default_value=bake_weight
  if dispfile and dispfile.exists():
   # Signed data interface only. No displacement hook into Material Output:
   # the immutable canonical silhouette must remain exactly the same.
   link(g,image(dispfile,'Signed displacement data (encoding in registry)',-920),node.inputs['Displacement Data M'])
 link(g,node.outputs['Shader'],out.inputs['Surface'])
 if obj.data.materials: obj.data.materials[0]=m
 else:obj.data.materials.append(m)
 obj['HS_material_actor']=True
 return m

def review_rig(scene):
 # Native saved neutral light / camera; source scene and all mesh objects stay intact.
 coll=bpy.data.collections.new('HS | Material Review Studio')
 scene.collection.children.link(coll)
 for a in scene.objects:
  if a.type=='LIGHT':a.hide_render=True
 v=Vector((0,0,.87))
 for name,loc,w,size,c in [
  ('Key',(-1.6,-2.8,3.0),350,2.7,(1.,.97,.94)),
  ('Fill',(1.9,-1.5,2.15),106,2.1,(.88,.94,1.)),
  ('Rim',(.3,1.75,2.8),180,1.65,(.89,.94,1.)),
 ]:
  d=bpy.data.lights.new('HS '+name,'AREA'); d.energy=w;d.shape='DISK';d.size=size;d.color=c
  o=bpy.data.objects.new('HS '+name,d);coll.objects.link(o);o.location=loc
  o.rotation_euler=(v-o.location).to_track_quat('-Z','Y').to_euler()
 d=bpy.data.cameras.new('HS Material Review Camera');d.type='ORTHO';d.ortho_scale=1.96
 o=bpy.data.objects.new(d.name,d);coll.objects.link(o);o.location=(.76,-4.,.98)
 o.rotation_euler=(v-o.location).to_track_quat('-Z','Y').to_euler();scene.camera=o
 w=bpy.data.worlds.new('HS neutral studio');w.use_nodes=True;scene.world=w
 b=w.node_tree.nodes.get('Background');b.inputs[0].default_value=(.19,.22,.28,1.);b.inputs[1].default_value=.44
 scene.render.resolution_x=scene.render.resolution_y=1200;scene.render.resolution_percentage=100
 scene.cycles.use_denoising=False;scene.cycles.samples=96
 scene.view_settings.look='AgX - Medium High Contrast'
def build():
 P=Path(__file__).resolve().parents[1];stage=P/'staging';O=P/'out';O.mkdir(exist_ok=True,parents=True)
 core=Path(os.environ.get('HS_B5_CORE',P.parent/'p235/Human_Studio_Core'))
 if not core.exists():core=P/'Human_Studio_Core'
 man=json.loads((core/'canonical/manifest.json').read_text())
 body,head=(bpy.data.objects[man[k]] for k in ('body_name','head_name'))
 info={obj.name:author_masks(obj) for obj in (head,body)}
 for k in man['head_objects']:bpy.data.objects[k]['HS_material_actor']=True
 for q in bpy.context.scene.objects:
  if q.type=='MESH' and 'NailPlate_' in q.name: q['HS_material_actor']=True
 lip=False;features={}
 if (stage/'features/face_features.py').exists() and os.environ.get('HS_FEATURES','1')!='0':
  sys.path.insert(0,str(stage/'features'))
  from face_features import apply_features,make_lip_mask
  mask=make_lip_mask(head)
  lip=bool(head.data.attributes.get('HS_LipMask'))
  features=apply_features()
 g=make_master()
 normal=Path(os.environ['HS_BODY_NORMAL']) if 'HS_BODY_NORMAL' in os.environ else None
 disp=Path(os.environ['HS_BODY_DISP']) if 'HS_BODY_DISP' in os.environ else None
 attach_skin(head,g,'HS_Skin_Head',lip=lip)
 attach_skin(body,g,'HS_Skin_Body',normal,disp,float(os.environ.get('HS_BODY_NORMAL_WEIGHT','0.0')))
 bpy.context.scene['HS_Material_Stage']='P2.3M v0.1 | authored neutral skin | B5 geometry preserved'
 bpy.context.scene['HS_Default_View']='Skin'
 bpy.context.scene.render.engine='CYCLES';bpy.context.scene.cycles.samples=24
 bpy.context.scene.view_settings.view_transform='AgX'
 review_rig(bpy.context.scene)
 for screen in bpy.data.screens:
  for a in screen.areas:
   if a.type=='VIEW_3D':
    a.spaces.active.shading.type='MATERIAL'
 (P/'qa'/'Skin_Material_Build.json').write_text(json.dumps({'regions':info,'head_lip_mask':lip,'body_normal_input':normal.name if normal else None,'displacement_hooked_to_output':False,'skin_group_inputs':[x.name for x in g.interface.items_tree if x.in_out=='INPUT'],'features':features},ensure_ascii=False,indent=2,default=str))
 bpy.ops.wm.save_as_mainfile(filepath=str(O/'Female_Parametric_Master_P23M.blend'),compress=True)
 bpy.data.libraries.write(str(O/'Human_Studio_Skin_Master.blend'), {m for q in bpy.context.scene.objects if q.get('HS_material_actor') for m in q.data.materials if m}, fake_user=True,compress=True)
if __name__=='__main__':build()
