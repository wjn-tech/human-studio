import bpy,numpy as np,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=Path('r2');W=P/'work';O=P/'out'
q=np.load(W/'capture.npz');V,T,R=(q[k] for k in ('V','T','socket'))
p18=Path('viseme/out/Human_Studio_P18_Three_Visemes_INTERNAL.blend')
old=Path('f01/out/Human_Studio_F01_Route_A_REVIEW.blend')
base=np.load('f01/work/f01_vertices.npz')
ns=lambda v:np.ascontiguousarray(v,dtype=np.float32).reshape(-1)
def co(m):
 d=np.empty(3*len(m.vertices),np.float32);m.vertices.foreach_get('co',d);return d.reshape(-1,3)
def sk(m):
 d=np.empty(3*len(m.data),np.float32);m.data.foreach_get('co',d);return d.reshape(-1,3)
def mesh(name,v,f,coll):
 m=bpy.data.meshes.new(name)
 # Fast direct triangular construction, preserve source winding and indexed topology.
 if isinstance(f,np.ndarray) and f.shape[1]==3:
  m.vertices.add(len(v));m.vertices.foreach_set('co',ns(v))
  m.loops.add(f.size);m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype=np.int32).ravel())
  m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype=np.int32));m.polygons.foreach_set('loop_total',np.full(len(f),3,np.int32));m.update(calc_edges=True)
 else:m.from_pydata(v.tolist(),[],f);m.update()
 m.polygons.foreach_set('use_smooth',np.full(len(f),True))
 o=bpy.data.objects.new(name,m);coll.objects.link(o)
 return o
def mat(name,color):
 a=bpy.data.materials.get(name) or bpy.data.materials.new(name);a.diffuse_color=(*color,1)
 a.use_nodes=True;node=a.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(*color,1);node.inputs['Roughness'].default_value=.62
 return a
def intattr(o,key,x):
 a=o.data.attributes.new(key,'INT','POINT');a.data.foreach_set('value',np.asarray(x,dtype=np.int32))
def sc_setup(s,center=(0,0,.85),dist=2.36):
 s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.;s.render.engine='BLENDER_WORKBENCH'
 spaces=[]
 for sc in bpy.data.screens:
  for a in sc.areas:
   if a.type=='VIEW_3D':
    r=a.spaces.active;r.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y');r.region_3d.view_location=center;r.region_3d.view_perspective='ORTHO';r.region_3d.view_distance=dist;r.overlay.show_overlays=False
def add_note(title,tx):
 a=bpy.data.texts.new(title);a.write(tx)
def write_one(f):
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str((O/f).resolve()),compress=True)
def nativebody(s):
 o=mesh('Body Art Master | original source outer shell',V,T,s.collection)
 o.data.materials.append(mat('Neutral clay',(.56,.59,.63)))
 intattr(o,'SOURCE_WELDED_VERTEX_ID',q['original']);intattr(o,'PROVENANCE_0_KEEP_1_EDIT_2_INFERRED_4_CUT',q['provenance'])
 vg=o.vertex_groups.new(name='P1.8 anatomical upper socket | 294')
 vg.add(R.tolist(),1.,'REPLACE')
 for k,n in [(0,'Source preserved'),(1,'Local proportion or surface correction'),(2,'Under training wear | anatomical hypothesis')]:
  o.vertex_groups.new(name=n).add(np.flatnonzero(q['provenance']==k).tolist(),1.,'REPLACE')
 return o
mode=sys.argv[-1] if '--' in sys.argv else 'B'
if mode=='BODY':
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.name='Body Art Master | internal review';o=nativebody(s);sc_setup(s)
 add_note('Read me | Body', 'Source-based high-poly review. Not an accepted body, production anatomy, or retopology. The training garment area is uncertain, see Body_Anatomy_Report. Retained source index and per-vertex provenance in Attributes.')
 bpy.context.view_layer.objects.active=o;o.select_set(True);write_one('Female_Body_ArtMaster_HighPoly.blend');sys.exit(0)
bpy.ops.wm.open_mainfile(filepath=str(p18.resolve()),load_ui=False)
original=bpy.data.objects['P1.7 | perioral skin + prior eyes']
origscene=bpy.context.scene
ctrl=bpy.data.objects['Face Controls | Jaw and independent eyes']
oldact=ctrl.animation_data.action;oldact.use_fake_user=True;ctrl.animation_data.action=None
for k in ('Jaw Open','Blink R','Blink L','Viseme A','Viseme O','Viseme MBP'):ctrl[k]=0.
s=bpy.data.scenes.new('Integrated A/B | source neck and P1.8'); bpy.context.window.scene=s
if mode=='NECK':
 nv,nt=q['nv'],q['nt']; f=np.max(abs(nv[nt,0]),axis=1)<.213;nt=nt[f]; part=np.unique(nt);partinv=np.full(len(nv),-1,int);partinv[part]=np.arange(len(part))
 b=mesh('Neck Art Master | native upper thorax & full source neck',nv[part],partinv[nt],s.collection)
 b.data.materials.append(mat('Neutral clay',(.56,.59,.63)))
else: b=nativebody(s)
# Independently copy only the accepted P1.8 upper-neck/head polygons and their original vertex keys and UVs.
P18XYZ=co(original.data);valid=base['head'];ff=[(i,list(f.vertices)) for i,f in enumerate(original.data.polygons) if all(valid[j] for j in f.vertices)]
ind=np.unique(np.concatenate([a for i,a in ff]));lut=np.full(len(P18XYZ),-1,np.int32);lut[ind]=np.arange(len(ind));FI=[lut[f].tolist() for i,f in ff]
h=mesh('P1.8 head | frozen, no scaling',P18XYZ[ind],FI,s.collection)
h.data.materials.append(mat('Neutral clay',(.56,.59,.63)))
intattr(h,'P18_VERTEX_ID',ind)
for layer in original.data.uv_layers:
 xy=np.asarray([a.uv[:] for a in layer.data],np.float32);new=h.data.uv_layers.new(name=layer.name)
 src=np.concatenate([np.array(original.data.polygons[i].loop_indices) for i,f in ff]);new.data.foreach_set('uv',xy[src].reshape(-1))
s.collection.objects.link(ctrl)
for u in original.data.shape_keys.key_blocks:
 a=h.shape_key_add(name=u.name,from_mix=False);a.slider_min=u.slider_min;a.slider_max=u.slider_max;a.interpolation=u.interpolation
 a.data.foreach_set('co',ns(sk(u)[ind]))
for c in original.data.shape_keys.animation_data.drivers:
 dr=h.data.shape_keys.driver_add(c.data_path).driver;dr.type=c.driver.type
 for vo in c.driver.variables:
  va=dr.variables.new();va.name=vo.name;va.type=vo.type
  for f,g in zip(vo.targets,va.targets):
   g.id_type=f.id_type;g.id=f.id;g.data_path=f.data_path
 dr.expression=c.driver.expression
inner=['L | single-surface procedural globe','R | single-surface procedural globe','Continuous oral lining','Upper dental arch | fixed','Lower dental arch | hinge','Tongue | hinge']
for name in inner:s.collection.objects.link(bpy.data.objects[name])
# Normals are calculated from combined topology on homologous positions only.
# Other head vertex normals remain derived from the accepted face, including when changing its expression.
NH=co(h.data); rt=lut[base['top']]
assert np.max(abs(V[R]-NH[rt]))<1.e-7
m=b.data
bodypos=co(m);h.data.update()
if mode=='NECK':
 from mathutils.kdtree import KDTree
 D=KDTree(len(bodypos))
 for i,pos in enumerate(bodypos):D.insert(pos,i)
 D.balance();near=[D.find(v) for v in V[R]];assert max(t[2] for t in near)<1.e-7
 localring=np.asarray([t[1] for t in near])
else:localring=R
def area_normals(obj):
 m=obj.data;m.calc_loop_triangles();v=co(m);t=np.array([a.vertices[:] for a in m.loop_triangles],dtype=np.int32);raw=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
 N=np.zeros_like(v)
 for k in range(3):np.add.at(N,t[:,k],raw)
 return N,t
BN,BT=area_normals(b);HN,HT=area_normals(h);combined=BN[localring]+HN[rt]
bn=np.zeros_like(BN);hn=np.zeros_like(HN)
bn[localring]=combined/np.maximum(np.linalg.norm(combined,axis=1,keepdims=True),1e-15);hn[rt]=bn[localring]
# Set shared boundary normals only; zero vectors retain native normals elsewhere.
b.data.normals_split_custom_set_from_vertices(bn.tolist());h.data.normals_split_custom_set_from_vertices(hn.tolist())
assert np.array_equal(P18XYZ[ind],NH)
if mode=='B':
 C=bpy.data.collections.new('Optional | gray training suit silhouette, static review only');s.collection.children.link(C);C.hide_viewport=True;C.hide_render=True
 cloth=mesh('Training suit | static source cutout, not a fit system',q['cl'],q['clf'],C)
 cloth.data.materials.append(mat('Matte gray training fabric',(.23,.25,.28)))
 mo=cloth.modifiers.new('0.7 mm preview thickness','SOLIDIFY');mo.thickness=.0007;mo.offset=0
 for name in inner:
  o=bpy.data.objects[name]
  if 'globe' in name:
   for oldmat in o.data.materials:
    if oldmat:oldmat.diffuse_color=(.64,.64,.64,1)
 # Weld homologous upper loop just for numerical seam and geometry QA.
 ft=np.r_[BT,HT+len(bodypos)];Vall=np.r_[bodypos,NH]
 for a,c in zip(rt,localring):ft[ft==a+len(bodypos)]=c
 ed=np.sort(ft[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1);ee,ct=np.unique(ed,axis=0,return_counts=True)
 zmin=Vall[ee,2].min(1);zmax=Vall[ee,2].max(1);ne=(zmin>=1.390)&(zmax<=1.505)&(abs(Vall[ee,0]).max(1)<.145)
 tmask=(Vall[ft,2].min(1)>1.387)&(Vall[ft,2].max(1)<1.507)&(abs(Vall[ft,0]).max(1)<.145); tr=ft[tmask]
 tree=BVHTree.FromPolygons(Vall.tolist(),tr.tolist(),all_triangles=True)
 # Relative counts recorded. Some source intersections remain across original high density anatomy.
 oo=np.asarray(tree.overlap(tree),int).reshape(-1,2);oo=oo[oo[:,0]<oo[:,1]]
 oo=oo[~np.any(tr[oo[:,0],:,None]==tr[oo[:,1],None,:],axis=(1,2))]
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 rep=dict(integrated_height_m=float(np.ptp(Vall[:,2])),source_anatomical_neck_shared_vertex_count=len(rt),seam_position_delta_mm=float(np.max(np.linalg.norm(bodypos[localring]-NH[rt],axis=1))*1000.),non_two_face_edges_in_Neck_ROI=int(np.sum(ct[ne]!=2)),neck_nonadjacent_triangle_overlap_candidates=len(oo),base_face_and_head_vertices_upper_cut_exact=True,face_source_count=len(ind),upper_P18_head_faces=len(FI),copied_face_controls=len(h.data.shape_keys.key_blocks),P18_sha256=sha(p18),prior_F01_sha256=sha(old),upper_join_detection='Numerical neck-only region; no full-body mesh or dynamic certification.',eye_globes_and_oral_structures_geometry_retained=inner)
 (W/'integrated.json').write_text(json.dumps(rep,indent=2))
bpy.data.scenes.remove(origscene)
# Exclude prior domain artifacts from the new files, without writing their storage.
bpy.data.orphans_purge(do_recursive=True)
sc_setup(s,(0,.014,1.441) if mode=='NECK' else (0,0,.86),.64 if mode=='NECK' else 2.36)
s.frame_set(1);bpy.context.view_layer.objects.active=b;b.select_set(True)
add_note('Read me | P2.0R2', 'Prototype only. Head and P1.8 animation channels preserved. No head scale, no body Morphs or rig. Lower neck rebuilt from the actual high-poly source through collar and trapezius; earlier hm08 separator is not used. Under-suit region is a documented approximation. Hidden preview outfit is a static review cutout, not a commercial garment system.')
write_one('Neck_ArtMaster.blend' if mode=='NECK' else 'Female_Integrated_ArtMaster.blend')
