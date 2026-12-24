import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=Path('spot');W=P/'work';O=P/'out'
old=Path('axilla/out/Female_Integrated_Axilla_Study.blend');new=O/'Female_Integrated_Axilla_Final.blend'
D=np.load(W/'input.npz'); V=D['V'];F=D['F'];P0=np.load(W/'patches.npz')
targets=[k[:-8] for k in P0.files if k.endswith('_removed')]
drop=np.unique(np.concatenate([P0[n+'_removed'] for n in targets])); keep=~np.isin(np.arange(len(F)),drop); kept=F[keep]
old_ids=np.unique(kept); patch_verts=[];patch_faces=[]
offset=0
for name in targets:
 cv=P0[name+'_new'];ff=P0[name+'_faces'];ff=np.where(ff>=len(V),ff+offset,ff)
 patch_verts.extend(cv.tolist());patch_faces.extend(ff.tolist());offset+=len(cv)
pool=np.r_[V,patch_verts];both=np.vstack((kept,patch_faces));new_indices=np.r_[old_ids,np.arange(len(V),len(pool))]
corners=np.sort(both[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1)
edges,counters=np.unique(corners,axis=0,return_counts=True)
eos,cs=np.unique(np.sort(F[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0,return_counts=True)
assert np.array_equal(edges[counters!=2],eos[cs!=2]) and np.array_equal(counters[counters!=2],cs[cs!=2])
remap=np.full(len(pool),-1,int);remap[new_indices]=np.arange(len(new_indices))
coords=pool[new_indices].astype(np.float32);geo=remap[both].astype(np.int32)
# Verify face sets retain winding and vertex identities; confirm zero new patch hits in combined mesh.
pp=np.array(patch_faces); center=pool[pp].mean(1)
mn=center.min(0)-.025;mx=center.max(0)+.025
inbox=((pool[kept].min(1)<=mx)&(pool[kept].max(1)>=mn)).all(1)
roi=np.r_[kept[inbox],pp]; nr=inbox.sum()
def collisions(q):
 bv=BVHTree.FromPolygons(q.tolist(),roi.tolist(),all_triangles=True)
 h=np.array(bv.overlap(bv),int).reshape(-1,2);h=h[(h[:,1]>h[:,0])&(h[:,1]>=nr)]
 return h[~np.any(roi[h[:,0],:,None]==roi[h[:,1],None,:],axis=(1,2))]
h=collisions(pool);rollback_rounds=0
assert not len(h),len(h)
coords=pool[new_indices].astype(np.float32)
bpy.ops.wm.open_mainfile(filepath=str(old.resolve()),load_ui=False);o=bpy.data.objects['Body Art Master | R8 axilla study'];s=bpy.context.scene; m0=o.data
p=bpy.data.meshes.new('R9 | left axilla micro-patch')
p.vertices.add(len(coords));p.vertices.foreach_set('co',coords.ravel())
p.loops.add(geo.size);p.loops.foreach_set('vertex_index',geo.ravel())
p.polygons.add(len(geo));p.polygons.foreach_set('loop_start',np.arange(0,geo.size,3,dtype=np.int32));p.polygons.foreach_set('loop_total',np.full(len(geo),3,np.int32));p.update(calc_edges=True)
p.polygons.foreach_set('use_smooth',np.ones(len(geo),bool))
for mat in m0.materials:p.materials.append(mat)
for name in ['SOURCE_WELDED_VERTEX_ID','PROVENANCE_0_KEEP_1_EDIT_2_INFERRED_4_CUT','R3_VERTEX_ID','R4_VERTEX_ID','R6_VERTEX_ID','R7_VERTEX_ID']:
 src=m0.attributes[name]; w=np.empty(len(V),np.int32);src.data.foreach_get('value',w)
 a=p.attributes.new(name,'INT','POINT');a.data.foreach_set('value',np.r_[w[old_ids],np.full(offset,2 if name.startswith('PROVENANCE') else -1,np.int32)])
a=p.attributes.new('R8_VERTEX_ID','INT','POINT');a.data.foreach_set('value',np.r_[old_ids,np.full(offset,-1,int)].astype(np.int32))
groups=[g.name for g in o.vertex_groups];io=[{} for _ in groups]
for v in m0.vertices:
 if remap[v.index]<0:continue
 for w in v.groups:io[w.group].setdefault(w.weight,[]).append(int(remap[v.index]))
# The only authored split normals in source are the exact neck-socket vertices.
nix=set(io[0][1.0]);nor=np.zeros_like(coords)
for f in m0.polygons:
 for i,v in zip(f.loop_indices,f.vertices):
  if remap[v] in nix:nor[remap[v]]=tuple(m0.corner_normals[i].vector)
assert len(nix)==294 and (np.linalg.norm(nor[list(nix)],axis=1)>.9).all()
p.normals_split_custom_set_from_vertices(nor.tolist())
o.data=p
for g in list(o.vertex_groups):o.vertex_groups.remove(g)
for n,G in zip(groups,io):
 g=o.vertex_groups.new(name=n)
 for weight,vs in G.items():g.add(vs,weight,'REPLACE')
for n in targets:
 ids=np.unique(P0[n+'_rim']);o.vertex_groups.new(name='R9 weld | '+n).add(remap[ids].tolist(),1,'REPLACE')
o.vertex_groups.new(name='R9 | repaired bump').add(list(range(len(old_ids),len(coords))),1,'REPLACE')
s.frame_set(1);s.name='R9 | left axilla closure';o.name='Body Art Master | R9 final axilla'
for sc in bpy.data.screens:
 for ar in sc.areas:
  if ar.type=='VIEW_3D':
   sp=ar.spaces.active;sp.region_3d.view_rotation=Vector((-1,-.4,.01)).to_track_quat('Z','Y');sp.region_3d.view_location=(0,.01,1.32);sp.region_3d.view_distance=.65
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(new.resolve()),compress=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
j={'source_sha256':sha(old),'output_sha256':sha(new),'replaced_regions':targets,'rejected_regions':json.loads((W/'patch_rejected.json').read_text()),'old_body_faces':len(F),'new_body_faces':len(geo),'old_faces_deleted':len(drop),'patch_faces':len(pp),'old_vertices_bit_identical':len(old_ids),'vertex_order_mapping':'R8_VERTEX_ID (-1 reconstructed)','new_overlap_candidates_involving_patch':len(h),'non_two_face_edges_unchanged_including_294_neck_interface_edges':True,'neck_socket_ring_points_retained':len(nix),'risk_local_depth_rollback_passes':rollback_rounds,'production_ready':False,'under_clothing_geometry_is_inference':True}
(O/'Bump_Report.json').write_text(json.dumps(j,indent=2));print(j,flush=True)
