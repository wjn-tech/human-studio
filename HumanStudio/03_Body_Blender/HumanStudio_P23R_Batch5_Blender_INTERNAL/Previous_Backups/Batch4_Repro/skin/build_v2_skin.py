"""P2.3R Batch4 V2 skin: new point-domain skin data, unchanged licensed P2.3M shader architecture.
Run in Blender 4.3.2. Never saves over input; no geometry or UV writes.
"""
import argparse,hashlib,json,sys,math,os
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector

def sha_bytes(a):return hashlib.sha256(a).hexdigest()
def sha_file(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_arr(items,prop,width,dtype):
 a=np.empty((len(items),width),dtype=dtype)
 items.foreach_get(prop,a.ravel())
 return a
def geom_record(o):
 m=o.data
 v=read_arr(m.vertices,'co',3,'<f4')
 counts=read_arr(m.polygons,'loop_total',1,'<u4')
 flat=read_arr(m.loops,'vertex_index',1,'<u4')
 return {'v':sha_bytes(v.tobytes()),'topology':sha_bytes(counts.tobytes()+flat.tobytes()),'vertex_count':len(v),'face_count':len(counts),'corner_count':len(flat),'uv':{q.name:sha_bytes(read_arr(q.data,'uv',2,'<f4').tobytes()) for q in m.uv_layers},'active_uv':m.uv_layers.active.name if m.uv_layers.active else None,'matrix_world':[list(row) for row in o.matrix_world]}
def body_attr_digest(m):
 vals={}
 for n,p,w in [('HS_Skin_Rest','vector',3),('HS_Skin_Masks','color',4),('HS_Skin_Optics','color',4)]:
  vals[n]=sha_bytes(read_arr(m.attributes[n].data,p,w,'<f4').tobytes())
 return vals
def normal_value(v):
 if isinstance(v,(str,bool,int,float)):return v
 try:return [normal_value(x) for x in v]
 except TypeError:return str(v)
def graph_fingerprint(mat):
 visited={}
 def walk(tree):
  if tree.name_full in visited:return
  nodes=[]
  for n in sorted(tree.nodes,key=lambda x:x.name):
   d={'name':n.name,'type':n.bl_idname,'inputs':[(s.name,normal_value(s.default_value)) for s in n.inputs if hasattr(s,'default_value')],'props':{k:normal_value(getattr(n,k)) for k in ('operation','blend_type','data_type','space','uv_map','attribute_name','feature','distance','noise_dimensions','subsurface_method','distribution','interpolation','extension','image') if hasattr(n,k)}}
   if n.type=='GROUP' and n.node_tree:
    d['group']=n.node_tree.name;walk(n.node_tree)
   nodes.append(d)
  links=sorted((l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in tree.links)
  visited[tree.name_full]={'nodes':nodes,'links':links}
 walk(mat.node_tree)
 info={'name':mat.name,'diffuse':list(mat.diffuse_color),'properties':{k:normal_value(v) for k,v in mat.items()},'trees':visited}
 return sha_bytes(json.dumps(info,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
def world(o):
 return np.array([o.matrix_world @ v.co for v in o.data.vertices],dtype=np.float32)
def ramp(x,a,b):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def attr(mesh,name,a,typ):
 a=np.asarray(a,dtype=np.float32); assert np.isfinite(a).all() and len(a)==len(mesh.vertices)
 if name in mesh.attributes:
  old=mesh.attributes[name]
  if old.domain!='POINT' or old.data_type!=typ:raise ValueError('existing attribute with incorrect domain '+name)
 else:old=mesh.attributes.new(name,typ,'POINT')
 old.data.foreach_set({'FLOAT':'value','FLOAT_VECTOR':'vector','FLOAT_COLOR':'color'}[typ],a.ravel())
def get(mesh,name,kind):
 w={'vector':3,'color':4}[kind];return read_arr(mesh.attributes[name].data,kind,w,'<f4')
def interp_periodic(verts,ids,values,query,center):
 a=np.arctan2(verts[ids,1]-center[1],verts[ids,0]-center[0]);q=np.arctan2(query[:,1]-center[1],query[:,0]-center[0])
 order=np.argsort(a);ax=a[order];vv=values[order];return np.column_stack([np.interp(q,ax,vv[:,k],period=2*np.pi) for k in range(vv.shape[1])]).astype(np.float32)
def field(d,k,n):
 if k not in d:raise KeyError('Missing semantic field '+k)
 a=np.asarray(d[k],dtype=np.float32).reshape(-1)
 if len(a)!=n or not np.isfinite(a).all() or (a<0).any() or (a>1.000001).any():raise ValueError('Invalid semantic field '+k)
 return np.clip(a,0,1)
def meanmax(d,n,*keys):
 return np.maximum.reduce([field(d,k,n) for k in keys])
def assign_material(obj,mat):
 if len(obj.data.materials)>1:raise ValueError('Unexpected multiple skin slots on '+obj.name)
 if obj.data.materials:obj.data.materials[0]=mat
 else:obj.data.materials.append(mat)
 obj['HS_material_actor']=True

def bake_gate(report,normal_map,head_geom):
 # Independent explicit opt-in descriptor; no implicit trust inferred from a path.
 r=json.loads(Path(report).read_text())
 required={'map_sha256':sha_file(normal_map),'target_topology_sha256':head_geom['topology'],'target_position_sha256':head_geom['v'],'target_uv_sha256':head_geom['uv'][head_geom['active_uv']],'uv_layer':head_geom['active_uv'],'encoding':'tangent_space_normal_rgb','color_space':'Non-Color','gate':'approved_for_internal_material_review'}
 for k,v in required.items():
  if r.get(k)!=v:raise ValueError('normal-map gate mismatch '+k)
 return r

def build(args):
 src=Path(bpy.data.filepath).resolve();out=Path(args.output).resolve()
 if out==src:raise ValueError('Will not overwrite source blend')
 source_sha=sha_file(src)
 body=bpy.data.objects['Body Canonical | P2.1 v14 Long Arc Toe Ends']
 head=bpy.data.objects['Head Canonical V2 | candidate | source-first']
 neck=bpy.data.objects['HS_V2_Neck | collar bridge']
 bm=body.data.materials[0]
 if bm.name!='HS_Skin_Body':raise ValueError('Source body shader identity mismatch')
 master=bm.node_tree.nodes['HS_SKIN_MASTER'].node_tree
 if master.name!='Human Studio Skin Master V1.0':raise ValueError('Source skin master mismatch')
 if bm.node_tree.nodes['HS_SKIN_MASTER'].inputs['Macro Normal Strength'].default_value!=0:raise ValueError('Original source body expects no active macro normal')
 before={o.name:geom_record(o) for o in bpy.data.objects if o.type=='MESH'};bg=graph_fingerprint(bm);ba=body_attr_digest(body.data)
 # New material instance shares same exact master groups, no source shader edits.
 existing=bpy.data.materials.get('HS_Skin_Head')
 if existing:raise ValueError('HS_Skin_Head already exists. Use protected pre-material source to avoid overwriting previous head asset.')
 mat=bm.copy();mat.name='HS_Skin_Head';tree=mat.node_tree;node=tree.nodes['HS_SKIN_MASTER']
 assert node.node_tree==master
 mat['HS_material_origin']='P2.3R V2 procedural skin; original P2.3M optical architecture; no photo or old-face baked maps; internal-only'
 mat['HS_DETAIL_DEFAULT']=float(node.inputs['Detail Strength'].default_value)
 # No source P1.8 lip mask; use topology-specific exterior semantic masks.
 sem=np.load(args.semantic,allow_pickle=False);lip=np.load(args.lip,allow_pickle=False)
 bv,hv,nv=world(body),world(head),world(neck)
 N=len(hv)
 geo=np.load(args.reference,allow_pickle=False)
 if not np.array_equal(hv,geo['world']) or not np.array_equal(np.asarray(geo['counts'],dtype='<u4').ravel(),read_arr(head.data.polygons,'loop_total',1,'<u4').ravel()) or not np.array_equal(np.asarray(geo['flat'],dtype='<u4').ravel(),read_arr(head.data.loops,'vertex_index',1,'<u4').ravel()):
  raise ValueError('Semantic reference does not match current approved head topology/world positions')
 cheek=meanmax(sem,N,'cheek_L','cheek_R');ear=meanmax(sem,N,'ear_L','ear_R')
 lids=meanmax(sem,N,'eyelid_upper_L','eyelid_upper_R','eyelid_lower_L','eyelid_lower_R')
 orbit=meanmax(sem,N,'eye_orbit_L','eye_orbit_R')
 nose=field(sem,'nose',N);ala=meanmax(sem,N,'nose_ala_L','nose_ala_R')
 forehead=field(sem,'forehead',N);chin=field(sem,'chin',N)
 x,y,z=hv.T
 lipmask=np.maximum(field(lip,'lips_upper',N),field(lip,'lips_lower',N))*.74
 # Intrinsic hue changes are deliberately moderate; not an applied makeup layer.
 redness=np.clip(.24*cheek+.16*nose+.13*ala+.32*ear+.027*chin,0,1)
 muted=np.clip(.105*orbit+.12*lids,0,1)
 light=np.clip(.12*forehead+.075*chin,0,1)
 oil=np.clip(.23*forehead+.54*nose+.18*ala+.12*cheek,0,1)
 ridges=np.zeros(N,np.float32)
 scatter=np.clip(.42*ear+.19*cheek+.06*ala,0,1)
 m=np.column_stack([redness,muted,light,np.ones(N)]).astype(np.float32)
 op=np.column_stack([oil,ridges,scatter,np.ones(N)]).astype(np.float32)
 mapping=json.loads(Path(args.neck).read_text())['mapping']
 br=np.asarray(mapping['body']['source']);bn=np.asarray(mapping['body']['connector'])
 hr=np.asarray(mapping['head']['source']);hn=np.asarray(mapping['head']['connector'])
 if len(br)!=294 or len(hr)!=170 or len(set(br.tolist()))!=294 or len(set(hr.tolist()))!=170:raise ValueError('Invalid seam mapping')
 bodyCoord=float(np.max(np.linalg.norm(nv[bn]-bv[br],axis=1)));headCoord=float(np.max(np.linalg.norm(nv[hn]-hv[hr],axis=1)))
 if max(bodyCoord,headCoord)>1e-6:raise ValueError('Current neutral seam locations do not match validated mapping')
 body_m=get(body.data,'HS_Skin_Masks','color');body_op=get(body.data,'HS_Skin_Optics','color');body_rest=get(body.data,'HS_Skin_Rest','vector')
 center=(bv[br].min(0)+bv[br].max(0))*.5
 m0=interp_periodic(bv,br,body_m[br],hv,center);op0=interp_periodic(bv,br,body_op[br],hv,center)
 # Low neck gradually inherits exact body material attributes rather than introducing a separate chin band.
 # All face/lip region weights vanish in the transition collar.
 gate=ramp(z,1.514,1.558).astype(np.float32)
 # More permissive front fade near chin/lips so the true mouths remain entirely visible.
 # V2 lower jaw is above this support; facial regions remain controlled by their own masks.
 m=m0+(m-m0)*gate[:,None]
 op=op0+(op-op0)*gate[:,None]
 m[hr]=m0[hr];op[hr]=op0[hr]
 # Lip mask is authored on exterior vermilion only, far above seam.
 if float(np.max(lipmask[hr]))!=0:raise ValueError('Unexpected lip mask in neck rim')
 # Use canonical rest/world coordinates for same metrical noise bands, pore scales.
 attr(head.data,'HS_Skin_Rest',hv,'FLOAT_VECTOR')
 attr(head.data,'HS_Skin_Masks',m,'FLOAT_COLOR')
 attr(head.data,'HS_Skin_Optics',op,'FLOAT_COLOR')
 attr(head.data,'HS_LipMask',lipmask,'FLOAT')
 # Bridge fields evaluated continuously between boundary values. Distance ratio via graph-based
 # Dijkstra ensures a smooth blend even when collar's z profile is not strictly monotone.
 import heapq
 def multi_dist(seed):
  adj=[[] for _ in nv]
  for e in neck.data.edges:
   a,b=e.vertices;w=float(np.linalg.norm(nv[a]-nv[b]));adj[a].append((b,w));adj[b].append((a,w))
  d=np.full(len(nv),np.inf);d[seed]=0;heap=[(0.,int(i)) for i in seed];heapq.heapify(heap)
  while heap:
   dist,i=heapq.heappop(heap)
   if dist!=d[i]:continue
   for j,w in adj[i]:
    t=dist+w
    if t<d[j]:d[j]=t;heapq.heappush(heap,(t,j))
  return d
 db,dh=multi_dist(bn),multi_dist(hn)
 ratio=db/np.maximum(db+dh,1e-12)
 if not np.isfinite(ratio).all():raise ValueError('Bridge disconnected')
 ratio=ramp(ratio,0,1).astype(np.float32)
 bm0=interp_periodic(bv,br,body_m[br],nv,center);bm1=interp_periodic(hv,hr,m[hr],nv,center)
 bo0=interp_periodic(bv,br,body_op[br],nv,center);bo1=interp_periodic(hv,hr,op[hr],nv,center)
 nm=bm0+(bm1-bm0)*ratio[:,None];no=bo0+(bo1-bo0)*ratio[:,None]
 nr=nv.copy()
 # Preserve exact material attribute payload equality at both seams.
 nm[bn]=body_m[br];nm[hn]=m[hr];no[bn]=body_op[br];no[hn]=op[hr];nr[bn]=body_rest[br];nr[hn]=hv[hr]
 attr(neck.data,'HS_Skin_Rest',nr,'FLOAT_VECTOR');attr(neck.data,'HS_Skin_Masks',nm,'FLOAT_COLOR');attr(neck.data,'HS_Skin_Optics',no,'FLOAT_COLOR')
 attr(neck.data,'HS_LipMask',np.zeros(len(nv),np.float32),'FLOAT')
 ln=tree.nodes.new('ShaderNodeAttribute');ln.attribute_name='HS_LipMask';ln.name='V2_Vermilion';ln.label='V2 authored exterior vermilion – no cosmetic overlay';ln.location=(-455,-490)
 tree.links.new(ln.outputs['Fac'],node.inputs['Lip Mask'])
 # Normal branch disabled by default. Optional trusted baked map is only
 # applied through an external V2 UV tangent decode and interior gate; BODY
 # master original tangent decode and shared groups are not changed.
 active_bake=False;bake_info=None
 weight=ramp(z,1.497,1.530).astype(np.float32)
 attr(head.data,'HS_V2_MacroNormalWeight',weight,'FLOAT');attr(neck.data,'HS_V2_MacroNormalWeight',np.zeros(len(nv),np.float32),'FLOAT')
 if args.normal_map:
  if not 0<=args.normal_strength<=.35:raise ValueError('V2 macro normal art-review limit [0,.35]')
  if not args.normal_report:raise ValueError('Optional baked normal requires explicit trusted descriptor')
  bake_info=bake_gate(args.normal_report,args.normal_map,before[head.name])
  uvnode=tree.nodes.new('ShaderNodeUVMap');uvnode.uv_map=head.data.uv_layers.active.name;uvnode.location=(-1030,-720)
  tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(Path(args.normal_map).resolve()),check_existing=False);tex.image.colorspace_settings.name='Non-Color';tex.image.pack();tex.location=(-780,-720);tex.label='V2 verified tangent normal data / internal review only'
  tree.links.new(uvnode.outputs['UV'],tex.inputs['Vector'])
  norm=tree.nodes.new('ShaderNodeNormalMap');norm.space='TANGENT';norm.uv_map=head.data.uv_layers.active.name;norm.inputs['Strength'].default_value=1.;norm.location=(-500,-750);tree.links.new(tex.outputs['Color'],norm.inputs['Color'])
  gate_node=tree.nodes.new('ShaderNodeAttribute');gate_node.attribute_name='HS_V2_MacroNormalWeight';gate_node.location=(-800,-1000)
  gain=tree.nodes.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=float(args.normal_strength);tree.links.new(gate_node.outputs['Fac'],gain.inputs[0]);gain.location=(-500,-1050)
  mix=tree.nodes.new('ShaderNodeMix');mix.data_type='VECTOR';mix.location=(-200,-700)
  tree.links.new(gain.outputs[0],mix.inputs[0]);tree.links.new(tree.nodes['Geometry'].outputs['Normal'],mix.inputs[4]);tree.links.new(norm.outputs['Normal'],mix.inputs[5])
  tree.links.new(mix.outputs[1],node.inputs['Surface Normal']);active_bake=True
 assign_material(head,mat);assign_material(neck,mat)
 # Verify exact geometry and UV, source body shader+skin attrs unchanged.
 after={o.name:geom_record(o) for o in bpy.data.objects if o.type=='MESH'}
 if before!=after or bg!=graph_fingerprint(bm) or ba!=body_attr_digest(body.data):raise AssertionError('Unexpected protected geometry, UV or body shader edit')
 def seam_error(objA,idsA,objB,idsB):
  errors={}
  for name,kind in [('HS_Skin_Rest','vector'),('HS_Skin_Masks','color'),('HS_Skin_Optics','color')]:
   av=get(objA.data,name,kind)[idsA];bb=get(objB.data,name,kind)[idsB]
   errors[name]={'max_abs':float(np.max(np.abs(av-bb))),'bit_equal':bool(np.array_equal(av,bb))}
  return errors
 errors={'body_to_bridge':seam_error(body,br,neck,bn),'head_to_bridge':seam_error(head,hr,neck,hn)}
 params={}
 bn0=bm.node_tree.nodes['HS_SKIN_MASTER']
 for socket in ('Skin Tint','Roughness Bias','Scatter Strength','Detail Strength','Pore Scale','Pore Diameter','Pore Depth M','Macro Normal Strength'):
  a=normal_value(bn0.inputs[socket].default_value);b=normal_value(node.inputs[socket].default_value);params[socket]={'body':a,'head':b,'equal':a==b}
 if not all(v['equal'] for v in params.values()):raise AssertionError('Skin parameter mismatch')
 if not all(q['bit_equal'] for group in errors.values() for q in group.values()):raise AssertionError('Material field seam is not exact')
 report={'status':'procedural V2 head+bridge PBR master; internal review only, artistic acceptance pending','source':str(src),'sourceSHA256':source_sha,'sourceSHA256Unchanged':sha_file(src)==source_sha,'protected_all_mesh_geometry_uv_exact':before==after,'protected_mesh_count':len(before),'bodyShaderHashBefore':bg,'bodyShaderHashAfter':graph_fingerprint(bm),'bodySkinAttributesUnchanged':ba==body_attr_digest(body.data),'bodySkinAttributesBefore':ba,'bodySkinAttributesAfter':body_attr_digest(body.data),'headGeometry':before[head.name],'neckGeometry':before[neck.name],'bodyGeometry':before[body.name],
 'material':{'body':'HS_Skin_Body','head_and_bridge_shared':'HS_Skin_Head','actual_shared_node_group':master.name,'body_and_head_group_identical':node.node_tree==bn0.node_tree,'material_lab_named_master':node.name,'parameters':params,'node_architecture':'Original P2.3M metrical base-color, roughness, SSS, micro-normal, separate optional macro V2 normal decode; no old face map, photo or displacement data linked'},
 'V2_masks':{'head_vertices':N,'semantic_npz':str(args.semantic),'semantic_sha256':sha_file(args.semantic),'lip_npz':str(args.lip),'lip_sha256':sha_file(args.lip),'lip_nonzero_count':int(np.count_nonzero(lipmask)),'max_lip_weight':float(lipmask.max()),'max_redness':float(m[:,0].max()),'max_muted':float(m[:,1].max()),'max_light':float(m[:,2].max()),'max_oil':float(op[:,0].max()),'max_scatter':float(op[:,2].max())},
 'seam_material_input_exact':errors,'seam_geometry_error_m':{'body_bridge':bodyCoord,'head_bridge':headCoord},'seam_note':'Numerical equality of master group optical inputs and point attributes across both neutral seam pairs; this is not radiometric color/SSS equality under all geometry and motion, actual renders are visual evidence.',
 'normal_bake_applied':active_bake,'normal_bake_descriptor':bake_info,'displacement_applied':False,'license':'Original procedural shader architecture and new V2 authored masks; provided head geometry and any optional AI source-derived maps internal-only pending explicit commercial rights.'}
 if args.report:Path(args.report).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
 print('SKIN_BUILD_PASS',json.dumps({'seam':errors,'protected':before==after,'body_shader_same':report['bodyShaderHashBefore']==report['bodyShaderHashAfter']}))
 if args.renders:render_views(Path(args.renders),body,head,neck,args.resolution,args.samples)

def render_views(out,body,head,neck,res,samples,views=None):
 out.mkdir(parents=True,exist_ok=True);scene=bpy.context.scene
 # Render-only review setup. Saved blend remains the input scene's existing
 # camera/lights. Hide only old/diagnostic objects not current skin assembly.
 allow={body,head,neck}
 for o in scene.objects:
  if o.type=='MESH':
   is_v2=o.name.startswith(('HS_V2_Eye_','HS_V2_LidInner_','V2 |','Brow_','Eye_L lower | source','Eye_L upper | source','Eye_R lower | source','Eye_R upper | source'))
   o.hide_render=not (o in allow or is_v2)
  if o.type=='LIGHT':o.hide_render=True
 center=Vector((0,-.002,1.565));camD=bpy.data.cameras.new('V2_SkinReview');camD.type='ORTHO';camD.ortho_scale=.335
 cam=bpy.data.objects.new('V2_SkinReview',camD);scene.collection.objects.link(cam);scene.camera=cam
 world=bpy.data.worlds.new('V2Skin neutral review world');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.36,.36,.36,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35;scene.world=world
 for name,loc,power,size in [('Soft key',(-.48,-.78,2.00),45,.90),('Soft fill',(.58,-.70,1.79),22,.75),('Top rim',(.15,.45,2.05),31,.60)]:
  d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=(1,1,1)
  o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
 scene.render.engine='CYCLES';scene.cycles.samples=samples;scene.cycles.use_denoising=False;scene.cycles.max_bounces=7;scene.render.resolution_x=res;scene.render.resolution_y=res;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
 scene.render.threads_mode='FIXED';scene.render.threads=min(12,os.cpu_count() or 8)
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 scene.view_settings.exposure=0.;scene.view_settings.gamma=1.
 scene.cycles.seed=42;scene.cycles.use_animated_seed=False
 for tag,deg in (views or [('Front',0),('ThreeQuarter',45),('Side',90)]):
  a=math.radians(deg);cam.location=(math.sin(a)*1.4,-math.cos(a)*1.4,center.z);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(out/f'V2_Skin_{tag}.png');bpy.ops.render.render(write_still=True)
 print('SKIN_RENDER_PASS',str(out))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--neck',required=True);p.add_argument('--semantic',required=True);p.add_argument('--lip',required=True);p.add_argument('--reference',required=True);p.add_argument('--report');p.add_argument('--renders');p.add_argument('--normal-map');p.add_argument('--normal-report');p.add_argument('--normal-strength',type=float,default=.30);p.add_argument('--resolution',type=int,default=760);p.add_argument('--samples',type=int,default=32)
 args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);build(args)
