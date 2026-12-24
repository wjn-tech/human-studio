"""P2.3R V2. Original optical surface materials; no mesh/UV modifications."""
import bpy,math,hashlib,json,sys,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parent
opt=R/'Textures'
def srgb(x):
 return (x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)
def col(a):return (*map(srgb,a),1)
def sig(o):
 m=o.data
 v=np.array([x.co[:] for x in m.vertices],np.float32)
 t=np.array([i for p in m.polygons for i in p.vertices],np.int32)
 u={l.name:hashlib.sha256(np.array([x.uv[:] for x in l.data],np.float32).tobytes()).hexdigest()for l in m.uv_layers}
 return [len(v),len(m.polygons),hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest(),u]
scene=bpy.context.scene
before={o.name:sig(o)for o in scene.objects if o.type=='MESH'}
body_mat=bpy.data.materials.get('HS_Skin_Body');assert body_mat
def new_mat(name):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m
def mat_simple(name,color,rough,sss=0.,coat=.0,noise=None):
 m=new_mat(name);m.diffuse_color=col(color);t=m.node_tree;n=t.nodes;l=t.links
 p=n.new('ShaderNodeBsdfPrincipled');p.name='V2 Surface';o=n.new('ShaderNodeOutputMaterial');o.location=(440,0);l.new(p.outputs['BSDF'],o.inputs['Surface'])
 p.inputs['Base Color'].default_value=col(color);p.inputs['Roughness'].default_value=rough;p.inputs['IOR'].default_value=1.43;p.inputs['Subsurface Weight'].default_value=sss;p.inputs['Subsurface Radius'].default_value=(1,.35,.2);p.inputs['Subsurface Scale'].default_value=.00055;p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.15
 if noise:
  tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=noise[0];tex.inputs['Detail'].default_value=2.2;tex.location=(-560,0)
  tc=n.new('ShaderNodeTexCoord');tc.location=(-780,0);l.new(tc.outputs['Generated'],tex.inputs['Vector'])
  ramp=n.new('ShaderNodeValToRGB');ramp.location=(-270,100);ramp.color_ramp.elements[0].position=.2;ramp.color_ramp.elements[0].color=col(noise[1]);ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=col(noise[2]);l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
  bump=n.new('ShaderNodeBump');bump.location=(-230,-120);bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=noise[3];l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
 return m
# Shader group shared across the three retained geometry material slots.
# Generated local coordinates rotate with the intact independent globe.
gn='HS V2 Optical Surface | independent globe'
if bpy.data.node_groups.get(gn):bpy.data.node_groups.remove(bpy.data.node_groups[gn],do_unlink=True)
g=bpy.data.node_groups.new(gn,'ShaderNodeTree');g.interface.new_socket(name='Generated',in_out='INPUT',socket_type='NodeSocketVector');v=g.interface.new_socket(name='Iris Variant',in_out='INPUT',socket_type='NodeSocketFloat');v.default_value=0;v.min_value=0;v.max_value=1
g.interface.new_socket(name='Shader',in_out='OUTPUT',socket_type='NodeSocketShader')
n=g.nodes;l=g.links
gi=n.new('NodeGroupInput');go=n.new('NodeGroupOutput')
def mathn(op,a,b=None):
 x=n.new('ShaderNodeMath');x.operation=op
 for k,y in enumerate([a,b]):
  if y is None:continue
  if isinstance(y,(int,float)):x.inputs[k].default_value=y
  else:l.new(y,x.inputs[k])
 return x.outputs[0]
def mix(f,a,b):
 q=n.new('ShaderNodeMixRGB');q.blend_type='MIX'
 if isinstance(f,(int,float)):q.inputs[0].default_value=f
 else:l.new(f,q.inputs[0])
 for j,c in [(1,a),(2,b)]:
  if isinstance(c,(tuple,list)):q.inputs[j].default_value=c
  else:l.new(c,q.inputs[j])
 return q.outputs[0]
def ramp(x,left,right,lo,hi):
 q=n.new('ShaderNodeMapRange');q.clamp=True;q.interpolation_type='SMOOTHERSTEP';l.new(x,q.inputs[0]);q.inputs[1].default_value=left;q.inputs[2].default_value=right;q.inputs[3].default_value=lo;q.inputs[4].default_value=hi
 return q.outputs[0]
sep=n.new('ShaderNodeSeparateXYZ');l.new(gi.outputs['Generated'],sep.inputs[0]);x=mathn('SUBTRACT',sep.outputs['X'],.5);z=mathn('SUBTRACT',sep.outputs['Z'],.5)
r=mathn('SQRT',mathn('ADD',mathn('MULTIPLY',x,x),mathn('MULTIPLY',z,z)))
front=ramp(sep.outputs['Y'],.22,.48,1,0);iris=mathn('MULTIPLY',ramp(r,.2255,.239,1,0),front);pupil=mathn('MULTIPLY',ramp(r,.086,.096,1,0),front)
coord=n.new('ShaderNodeCombineXYZ');l.new(mathn('ADD',mathn('MULTIPLY',x,2.16),.5),coord.inputs['X']);l.new(mathn('ADD',mathn('MULTIPLY',z,2.16),.5),coord.inputs['Y'])
maps=[]
for name in ['blue_gray','hazel_brown']:
 image=bpy.data.images.load(str(opt/f'Iris_V2_{name}.png'),check_existing=True);image.colorspace_settings.name='sRGB';image.pack()
 tex=n.new('ShaderNodeTexImage');tex.image=image;tex.extension='EXTEND';tex.interpolation='Linear';l.new(coord.outputs[0],tex.inputs['Vector']);maps.append(tex.outputs['Color'])
iriscol=mix(gi.outputs['Iris Variant'],*maps)
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=9;noise.inputs['Detail'].default_value=3;l.new(gi.outputs['Generated'],noise.inputs['Vector'])
scl=mix(noise.outputs['Fac'],col((.83,.78,.74)),col((.96,.93,.88)))
# Thin reddish peripheral tint, not decorative makeup or exaggerated vessels.
per=ramp(r,.31,.48,.0,.11);scl=mix(per,scl,col((.66,.39,.35)))
base=mix(iris,scl,iriscol);base=mix(pupil,base,col((.023,.019,.017)))
p=n.new('ShaderNodeBsdfPrincipled');p.name='Optical surface approximant';l.new(base,p.inputs['Base Color']);p.inputs['Roughness'].default_value=.19;p.inputs['IOR'].default_value=1.376;p.inputs['Coat Weight'].default_value=.46;p.inputs['Coat Roughness'].default_value=.075;p.inputs['Subsurface Weight'].default_value=.018;p.inputs['Subsurface Scale'].default_value=.00035;l.new(p.outputs['BSDF'],go.inputs['Shader'])
# Keep group legible: input, radius math, texture, blend, shader; generated node positions.
for i,o in enumerate(n):o.location=((i//9)*260-800,-(i%9)*130)
def globe_mat(name,variant):
 m=new_mat(name);m.diffuse_color=(.30,.40,.45,1);t=m.node_tree;n=t.nodes;l=t.links;tex=n.new('ShaderNodeTexCoord');tex.location=(-350,0);grp=n.new('ShaderNodeGroup');grp.node_tree=g;grp.name='HS_V2_OPTICS';grp.inputs['Iris Variant'].default_value=variant;l.new(tex.outputs['Generated'],grp.inputs['Generated']);out=n.new('ShaderNodeOutputMaterial');out.location=(340,0);l.new(grp.outputs['Shader'],out.inputs['Surface']);return m
# Blue-gray default from art direction; variant is editable; no claim of measured source color.
variant=float(sys.argv[sys.argv.index('--')+1])if '--' in sys.argv else 0.
oc=[globe_mat('HS V2 | Optical sclera',variant),globe_mat('HS V2 | Optical iris',variant),globe_mat('HS V2 | Optical pupil',variant)]
brow=mat_simple('HS V2 | Natural eyebrow fibers',(.39,.30,.25),.60,0,.02,(44,(.21,.15,.12),(.49,.39,.32),.000012))
lash=mat_simple('HS V2 | Natural eyelash fibers',(.23,.16,.13),.58,0,.025,(42,(.10,.065,.055),(.30,.22,.18),.000008))
inner=mat_simple('HS V2 | Lid margin transition',(.69,.47,.43),.41,.065,.12,(18,(.59,.37,.34),(.77,.57,.50),.00002))
conj=mat_simple('HS V2 | Wet conjunctiva',(.65,.36,.35),.28,.09,.28,(20,(.51,.26,.25),(.77,.48,.43),.000015))
tear=mat_simple('HS V2 | Lacrimal caruncle',(.64,.34,.34),.26,.075,.3)
oral=mat_simple('HS V2 | Oral lining',(.36,.14,.16),.32,.065,.24,(24,(.25,.08,.105),(.48,.22,.23),.000018))
gum=mat_simple('HS V2 | Gingiva',(.61,.29,.31),.34,.085,.16,(19,(.48,.19,.22),(.72,.40,.40),.00002))
nasal=mat_simple('HS V2 | Nasal inner tissue',(.35,.17,.16),.47,.045,.07)
# Existing source relief is a temporary mesh, not strand hair. Feather only
# its open boundaries and vary fine density to avoid opaque hard clay rims.
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
def density_attr(o,brow):
 m=o.data;v=np.array([q.co[:] for q in m.vertices]);e=np.array([q.vertices[:] for q in m.edges])
 p=np.array([tuple(sorted((q.vertices[i],q.vertices[(i+1)%len(q.vertices)]))) for q in m.polygons for i in range(len(q.vertices))])
 u,c=np.unique(p,axis=0,return_counts=True);boundary=np.unique(u[c==1]);ll=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
 graph=coo_matrix((np.r_[ll,ll],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(v),len(v))).tocsr()
 dist=dijkstra(graph,indices=boundary,min_only=True) if len(boundary) else np.full(len(v),.002)
 t=np.clip(dist/(.00052 if brow else .00019),0,1);t=t*t*(3-2*t)
 # Edge coverage is intentionally not zero: geometry remains visibly present.
 a=(.28+.64*t) if brow else (.30+.67*t)
 lyr=m.attributes.get('HS_V2_HairCoverage') or m.attributes.new('HS_V2_HairCoverage','FLOAT','POINT');lyr.data.foreach_set('value',a.astype(np.float32))
for mat in (brow,lash):
 t=mat.node_tree;n=t.nodes;l=t.links;attr=n.new('ShaderNodeAttribute');attr.attribute_name='HS_V2_HairCoverage';attr.location=(-450,-430)
 bs=n.get('V2 Surface');l.new(attr.outputs['Fac'],bs.inputs['Alpha'])
assignments={}
for o in scene.objects:
 if o.type!='MESH':continue
 name=o.name
 mats=None
 if name.startswith('HS_V2_Eye_'):mats=oc
 elif name.startswith('HS_V2_LidInner_'):mats=[inner,conj,tear]
 elif name.startswith('Brow_'):density_attr(o,True);mats=[brow]
 elif 'source lash relief' in name:density_attr(o,False);mats=[lash]
 elif 'Oral vestibule' in name or 'oral vestibule' in name:mats=[oral]
 elif name.startswith('V2 | Gingiva'):mats=[gum]
 elif name.startswith('V2 | Nasal'):mats=[nasal]
 if mats is not None:
  assert len(o.data.materials)==len(mats),(name,len(o.data.materials),len(mats))
  for i,m in enumerate(mats):o.data.materials[i]=m
  assignments[name]=[m.name for m in mats]
# Enamel/tongue proven P2.3M procedural shaders retained (not old geometric maps).
after={o.name:sig(o)for o in scene.objects if o.type=='MESH'}
assert before==after
report={'status':'static optical material prototype, art approval pending','new_original_images':['Iris_V2_blue_gray.png','Iris_V2_hazel_brown.png'],'iris_variant_default':variant,'iris_palette':'blue-gray' if variant==0 else 'hazel brown','source_iris_color_observed':'Original internal projection shows pale icy blue. Authored rather than copied map.','geometry_uv_exact':True,'assignments':assignments,'old_tooth_tongue_optics_retained':True,'limitations':'Single-surface globe approximation with coating. No separate optical cornea, tear film geometry or animation. Existing review eyebrow/lash source relief retained; materials only.'}
(R/'Eye_Oral_Material_Report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(report,flush=True)
# Root calls this script on final integrated skin blend; save only local intermediate for separate proof.
if not globals().get('NO_SAVE',False):bpy.ops.wm.save_as_mainfile(filepath=str(R/'optic.blend'),compress=True)
