"""Human Studio P2.3M deterministic procedural face materials, no imported imagery.

Source components retain topology, face-to-slot indices, shape keys and drivers.
The optional lip mask adds one FLOAT vertex attribute to the frozen source copy.
All color constants are linear scene RGB; authored look, not medical/scan data.
"""
import bpy
import numpy as np
PREFIX="HS P2.3M | "
EYES=("L | single-surface procedural globe","R | single-surface procedural globe")
ORAL=("Continuous oral lining","Upper dental arch | fixed","Lower dental arch | hinge","Tongue | hinge")

def _mat(name,color,rough,sss=0.0,coat=0.0):
 m=bpy.data.materials.get(PREFIX+name) or bpy.data.materials.new(PREFIX+name)
 m.use_nodes=True
 n=m.node_tree.nodes;n.clear();l=m.node_tree.links
 p=n.new('ShaderNodeBsdfPrincipled');p.name="Surface";p.location=(350,30)
 p.inputs['Base Color'].default_value=(*color,1.)
 p.inputs['Roughness'].default_value=rough
 p.inputs['Subsurface Weight'].default_value=sss
 p.inputs['Subsurface Radius'].default_value=(1.,.43,.22)
 p.inputs['Subsurface Scale'].default_value=.0018
 p.inputs['Coat Weight'].default_value=coat
 p.inputs['Coat Roughness'].default_value=max(.13,rough*.57)
 m.diffuse_color=(*color,1.)
 o=n.new('ShaderNodeOutputMaterial');o.location=(675,30);l.new(p.outputs['BSDF'],o.inputs['Surface'])
 m['HS_material_origin']='Original procedural nodes / no photo or scan / linear RGB'
 return m,p,n,l

def _input(l,target,s):
 if isinstance(s,(int,float,str,tuple,list)):target.default_value=s
 else:l.new(s,target)
def _math(n,l,op,a,b=None,c=None):
 k=n.new('ShaderNodeMath');k.operation=op
 _input(l,k.inputs[0],a)
 if b is not None:_input(l,k.inputs[1],b)
 if c is not None:_input(l,k.inputs[2],c)
 return k.outputs[0]
def _map(n,l,x,low,high,base=0.,gain=1.):
 k=n.new('ShaderNodeMapRange');k.clamp=True;k.interpolation_type='SMOOTHERSTEP'
 for key,a in zip(('Value','From Min','From Max','To Min','To Max'),(x,low,high,base,gain)):
  _input(l,k.inputs[key],a)
 return k.outputs[0]
def _mix(n,l,f,a,b):
 k=n.new('ShaderNodeMixRGB');k.blend_type='MIX';k.use_clamp=False
 for i,x in enumerate((f,a,b)):_input(l,k.inputs[i],x)
 return k.outputs[0]
def _ocular_coords(n,l):
 tc=n.new('ShaderNodeTexCoord')
 sp=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sp.inputs[0])
 math=lambda op,*a:_math(n,l,op,*a)
 x=math('SUBTRACT',sp.outputs['X'],.5);z=math('SUBTRACT',sp.outputs['Z'],.5)
 r=math('SQRT',math('ADD',math('MULTIPLY',x,x),math('MULTIPLY',z,z)))
 angle=math('ARCTAN2',z,x)
 return tc.outputs['Generated'],sp.outputs['Y'],r,angle

def _layout(m):
 """Arrange editable shader graph by upstream distance from output."""
 tree=m.node_tree; by_depth={}; depth={}
 frame=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
 def upstream(n,d):
  if depth.get(n,-1)>=d:return
  depth[n]=d
  for i in n.inputs:
   for link in i.links:upstream(link.from_node,d+1)
 upstream(frame,0)
 for n,d in depth.items():by_depth.setdefault(d,[]).append(n)
 for d,nodes in sorted(by_depth.items()):
  for j,n in enumerate(nodes):
   n.location=(550-240*d,320*(.5*(len(nodes)-1)-j))
   n.width=183.
 for n in list(tree.nodes):
  if n not in depth:tree.nodes.remove(n)
 return m

def iris():
 m,p,n,l=_mat("Eyes · procedural chestnut radial iris",(.077,.027,.010),.315,0.,.13)
 uv,y,r,angle=_ocular_coords(n,l)
 math=lambda op,*a:_math(n,l,op,*a)
 # Integer angular harmonics close exactly at 2π; varying phase splits fibres
 # and changes their profile through the radially distinct collarette.
 a=math('SINE',math('ADD',math('MULTIPLY',angle,47.),math('MULTIPLY',r,83.)))
 b=math('SINE',math('ADD',math('MULTIPLY',angle,89.),math('MULTIPLY',r,-121.)))
 c=math('SINE',math('ADD',math('MULTIPLY',angle,29.),math('MULTIPLY',r,131.)))
 fibers=math('ADD',.5,math('ADD',math('MULTIPLY',a,.213),math('ADD',math('MULTIPLY',b,.122),math('MULTIPLY',c,.076))))
 coll=_map(n,l,r,.064,.139,.38,.06)
 pale=math('ADD',math('MULTIPLY',fibers,.77),coll)
 tinted=_mix(n,l,pale,(.025,.009,.004,1),(.145,.047,.014,1))
 border=_map(n,l,r,.148,.177,.0,.90)
 l.new(_mix(n,l,border,tinted,(.013,.006,.004,1)),p.inputs['Base Color'])
 l.new(_map(n,l,fibers,.10,.91,.35,.29),p.inputs['Roughness'])
 p.inputs['Specular IOR Level'].default_value=.31
 m['HS_coordinate_note']='Existing Generated X/Z front cap center; iris material uses existing ring faces. No UV units or cornea layer.'
 return _layout(m)

def sclera():
 m,p,n,l=_mat("Eyes · warm neutral sclera",(.60,.55,.49),.32,.022,.12)
 uv,y,r,_=_ocular_coords(n,l)
 nse=n.new('ShaderNodeTexNoise');l.new(uv,nse.inputs['Vector'])
 nse.inputs['Scale'].default_value=11.;nse.inputs['Detail'].default_value=2.
 front=_map(n,l,y,.11,.54,0.,1.)
 pink=_mix(n,l,nse.outputs['Fac'],(.58,.44,.40,1.),(.67,.57,.50,1.))
 base=_mix(n,l,front,(.62,.580,.523,1.),pink)
 # Limbus transition is colour only; neither the geometry nor named iris slot changes.
 tint=_map(n,l,r,.171,.210,.22,0.)
 l.new(_mix(n,l,tint,base,(.34,.28,.235,1.)),p.inputs['Base Color'])
 return _layout(m)

def pupil():
 m,p,_,_=_mat("Eyes · dark pupil",(.004,.002,.0014),.315,0.,.13)
 p.inputs['Specular IOR Level'].default_value=.30
 return _layout(m)

def _oral_material(kind):
 if kind=="lining":
  m,p,n,l=_mat("Oral · soft wet lining",(.255,.052,.047),.345,.045,.19)
  tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sp.inputs[0])
  mix=_map(n,l,sp.outputs['Y'],.08,.86,.1,.88)
  l.new(_mix(n,l,mix,(.339,.077,.068,1),(.125,.022,.025,1)),p.inputs['Base Color'])
 elif kind=="tongue":
  m,p,n,l=_mat("Oral · warm tongue",(.36,.105,.092),.40,.063,.16)
  tc=n.new('ShaderNodeTexCoord');no=n.new('ShaderNodeTexNoise');l.new(tc.outputs['Generated'],no.inputs['Vector'])
  no.inputs['Scale'].default_value=11.;no.inputs['Detail'].default_value=2.
  l.new(_mix(n,l,no.outputs['Fac'],(.31,.069,.063,1),(.43,.124,.108,1)),p.inputs['Base Color'])
 else:
  upper=kind=="upper"
  m,p,n,l=_mat("Oral · enamel "+kind,(.687,.593,.47),.30,.065,.19)
  tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sp.inputs[0])
  fac=_map(n,l,sp.outputs['Z'],.14,.87,1. if upper else 0.,0. if upper else 1.)
  l.new(_mix(n,l,fac,(.59,.46,.34,1),(.77,.677,.554,1)),p.inputs['Base Color'])
 return _layout(m)

def _require(scene,name,numslots):
 o=scene.objects.get(name)
 if o is None or o.type!='MESH' or len(o.material_slots)!=numslots:
  raise ValueError(f"Expected {numslots} existing slots on {name}")
 return o

def apply_features(scene=None):
 """Assign new procedural look to existing slots; returns audit-ready dict."""
 s=scene or bpy.context.scene
 targets=[(_require(s,name,3),3) for name in EYES]+[(_require(s,name,1),1) for name in ORAL]
 eyes=(sclera(),iris(),pupil())
 oral=tuple(map(_oral_material,("lining","upper","lower","tongue")))
 report={"method":"Original procedural Blender shaders; authored look, not scan-derived",
         "slots_preserved":True,"faces_reassigned":False,"objects":{}}
 for j,(o,num) in enumerate(targets):
  old=[k.material.name if k.material else None for k in o.material_slots]
  for i,m in enumerate(eyes if num==3 else (oral[j-2],)):
   o.material_slots[i].material=m
  report["objects"][o.name]={"vertices":len(o.data.vertices),"faces":len(o.data.polygons),
      "before":old,"after":[k.material.name for k in o.material_slots],
      "uv_channels_unchanged":[k.name for k in o.data.uv_layers]}
 return report

# Trace authored on the accepted front orthographic neutral head, in rest
# mesh metre coordinates. Inner corners are biased inward to avoid a makeup edge.
_TRACE_X = np.array([111.,138.,175.,221.,265.,280.,303.,320.,336.,355.,375.,417.,458.,484.,503.])
_TRACE_TOP = np.array([257.,248.,236.,216.,194.,187.,196.,199.,191.,187.,196.,214.,238.,247.,254.])
_TRACE_BOT = np.array([257.,266.,269.,273.,284.,288.,290.,291.,290.,288.,283.,274.,266.,259.,254.])
def _smooth(x,lo,hi):
 t=np.clip((x-lo)/(hi-lo),0.,1.)
 return t*t*t*(10+t*(-15+6*t))
def make_lip_mask(head,attribute="HS_LipMask"):
 """Store soft lip pigment mask on neutral head point data (not topology or UV)."""
 from mathutils.bvhtree import BVHTree
 if head.type!='MESH' or not head.name.startswith('P1.8 head') or len(head.data.vertices)!=25453:
  raise ValueError('Lip trace requires accepted v02b5 P1.8 neutral head')
 mesh=head.data
 xyz=np.empty((len(mesh.vertices),3),dtype=np.float32)
 mesh.vertices.foreach_get('co',xyz.ravel())
 x,y,z=xyz.astype(float).T
 scale=.082/640.
 xx=(_TRACE_X-319.5)*scale
 zz_hi=1.534+(209.5-_TRACE_TOP)*scale
 zz_lo=1.534+(209.5-_TRACE_BOT)*scale
 top=np.interp(x,xx,zz_hi);bot=np.interp(x,xx,zz_lo)
 d=np.minimum.reduce((x-xx[0],xx[-1]-x,z-bot,top-z))
 mask=_smooth(d,-.00005,.00175)
 mask*=1.-_smooth(y,-.064,-.060)  # exclude hidden oral and posterior geometry
 ids=np.flatnonzero(mask>0)
 mesh.calc_loop_triangles()
 tri=np.empty((len(mesh.loop_triangles),3),dtype=np.int32)
 mesh.loop_triangles.foreach_get('vertices',tri.ravel())
 tree=BVHTree.FromPolygons(xyz.tolist(),tri.tolist(),all_triangles=True)
 for i in ids:
  p,*_=tree.ray_cast((float(x[i]),-.18,float(z[i])),(0.,1.,0.),.14)
  if p is None:mask[i]=0.
  else:mask[i]*=1.-_smooth(max(0.,y[i]-p.y),.0006,.0037)
 a=mesh.attributes.get(attribute)
 if a is None:a=mesh.attributes.new(name=attribute,type='FLOAT',domain='POINT')
 if a.data_type!='FLOAT' or a.domain!='POINT':raise ValueError(f'incompatible {attribute}')
 a.data.foreach_set('value',np.asarray(mask,dtype=np.float32))
 selected=mask>.01
 return {"attribute":attribute,"weighted_points":int(selected.sum()),
         "fully_pigmented_points":int((mask>.99).sum()),
         "local_extent_m":[xyz[selected].min(0).tolist(),xyz[selected].max(0).tolist()],
         "method":"Neutral front-mouth soft trace with camera-facing ray depth restriction; rest-vertex weights follow expressions"}

def attach_lip_tint(material,mask_socket,tint=(.40,.155,.142,1),strength=.30):
 """Optional generic fallback; main skin group can consume the same mask."""
 n=material.node_tree.nodes;l=material.node_tree.links
 p=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
 if p is None:raise ValueError("Expected Principled node for generic lip tint")
 fac=_math(n,l,'MULTIPLY',mask_socket,float(strength))
 color=p.inputs['Base Color'];prior=color.links[0].from_socket if color.is_linked else tuple(color.default_value)
 l.new(_mix(n,l,fac,prior,tint),color)
 rough=p.inputs['Roughness'];prior=rough.links[0].from_socket if rough.is_linked else float(rough.default_value)
 r=_math(n,l,'MULTIPLY_ADD',fac,-.13,prior);l.new(r,rough)
