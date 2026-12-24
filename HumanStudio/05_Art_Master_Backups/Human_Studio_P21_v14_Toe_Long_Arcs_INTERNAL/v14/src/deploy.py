import bpy,numpy as np,json,math,sys,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
from collections import Counter
W=Path('v14/work');O=Path('v14/out'); mode=sys.argv[-1]; I0=Path('v14/in/000')
old=I0/'Female_Integrated_Canonical_v13_Toe_Corners_INTERNAL.blend';bpy.ops.wm.open_mainfile(filepath=str(old.resolve()),load_ui=False)
o=next(p for p in bpy.context.scene.objects if p.name.startswith('Body Canonical |'));m=o.data
d=np.load(W/(mode+'_lofts.npz'));v=d['v'];C=d['counts'];FL=d['flat'];F=np.split(FL,np.cumsum(C)[:-1]);source=d['vertex_src'];bs=d['face_src'];ls=d['loop_src'];ch=d['chart_labels'];mp=d['old_to_new']
def get(c,k,n,typ):
 a=np.empty(len(c)*n,typ);c.foreach_get(k,a);return a.reshape(-1,n)
def norm(s):return s/np.maximum(np.linalg.norm(s,axis=-1,keepdims=True),1e-14)
orig_v=get(m.vertices,'co',3,np.float32)
orig_uv=get(m.uv_layers.active.data,'uv',2,np.float32)
can=np.flatnonzero(source>=0);dd=np.zeros(len(v));dd[can]=np.linalg.norm(v[can]-orig_v[source[can]],axis=1);edited=dd>0;assert (np.max(dd)<.002 and np.all(v[edited,2]<.026) and np.all(np.abs(v[edited,0])>.150)) if mode in ("hybrid","bold") else np.array_equal(v[can],orig_v[source[can]])
g_names=[g.name for g in o.vertex_groups];g_specs=[[(x.group,x.weight) for x in v.groups] for v in m.vertices]
sn=get(m.corner_normals,'vector',3,np.float32)
n=bpy.data.meshes.new('Body Canonical v14 | Long arc ends');n.from_pydata(v.tolist(),[],[f.tolist() for f in F]);n.update()
for mat in m.materials:n.materials.append(mat)
for p,k in zip(n.polygons,bs):
 p.use_smooth=True
 if k>=0:p.material_index=m.polygons[k].material_index;p.use_smooth=m.polygons[k].use_smooth
for at in m.attributes:
 if at.name in ('V08_Back_Chart','V07_Static_Vertex_ID') and at.data_type=='INT':
  IDS=source if at.domain=='POINT' else bs
  a=get(at.data,'value',1,np.int32).ravel();vals=np.zeros(len(IDS),np.int32);k=IDS>=0;vals[k]=a[IDS[k]]
  d0=n.attributes.new(at.name,'INT',at.domain);d0.data.foreach_set('value',vals)
o.data=n
for a in g_names:o.vertex_groups.new(name=a)
for i in can:
 for a,b in g_specs[source[i]]:o.vertex_groups[a].add([int(i)],b,'REPLACE')
for k0 in sorted(set(ch)-{''}):
 gr=o.vertex_groups.new(name='v14_Toe_'+k0+'_Rebuilt')
 ids=np.unique(np.concatenate([f for f,c0 in zip(F,ch) if c0==k0]));gr.add(ids.tolist(),1,'REPLACE')
n.calc_loop_triangles()
T=get(n.loop_triangles,'vertices',3,np.int32);I=get(n.loop_triangles,'loops',3,np.int32);fid=get(n.loop_triangles,'polygon_index',1,np.int32).ravel()
newuv=d['uv'].copy()
for k0 in sorted(set(ch)-{''}):
 j=np.flatnonzero(ch[fid]==k0);t0=newuv[I[j]];x=t0[:,1]-t0[:,0];y=t0[:,2]-t0[:,0];q=x[:,0]*y[:,1]-x[:,1]*y[:,0]
 assert (q>0).all() or (q<0).all(),(k0,q.min(),q.max())
 if (q<0).all():
  l0=np.unique(I[j]);newuv[l0,0]=2*newuv[l0,0].mean()-newuv[l0,0]
nv=n.uv_layers.new(name='Body_UV_v14');nv.data.foreach_set('uv',newuv.ravel());n.uv_layers.active=nv;nv.active_render=True
stable=(ls>=0);assert np.array_equal(newuv[stable],orig_uv[ls[stable]])
# Choose smooth mixed normals only along split ring; untouched polygon corners are restored verbatim.
cn=get(n.corner_normals,'vector',3,np.float32)
alpha=np.clip(dd[FL[stable]]/.00026,0,1)[:,None]; cn[stable]=(1-alpha)*sn[ls[stable]]+alpha*cn[stable]
n.normals_split_custom_set([tuple(t) for t in norm(cn)])
n.update()
o.name='Body Canonical | P2.1 v14 Long Arc Toe Ends';n.update()
o['status']='v14 left and right toe cap design; no rigging, no frozen topology.'
np.savez_compressed(W/(mode+'_static.npz'),v=v,tri=T,uv=newuv,uvtri=I,tri_face=fid,ev=get(n.edges,'vertices',2,np.int32),flat=FL,counts=C)
P=v[T].astype(float)
area=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)
assert min(area)>1e-13
b=BVHTree.FromPolygons(v.tolist(),T.tolist(),all_triangles=True)
p=np.array(b.overlap(b),np.int32).reshape(-1,2);p=p[p[:,0]<p[:,1]];p=p[~(T[p[:,0],:,None]==T[p[:,1],None,:]).any((1,2))]
print('candidate intersections',len(p),[(int(a),int(b),P[a].mean(0).tolist(),P[b].mean(0).tolist()) for a,b in p[:18]],flush=True)
if len(p):np.save(W/'intersections.npy',p)
assert not len(p)
# Keep static mapping explicit for untouched nail plates and rebuild only four new attachments.
na=json.loads((I0/'Nail_Anchors_v13.json').read_text())
pars=json.loads((W/(mode+'_Loft_Parameters.json')).read_text())
def weights(p,t):
 a=t[1]-t[0];b=t[2]-t[0];h=p-t[0];x,y=np.linalg.lstsq(np.column_stack([a,b]),h,rcond=None)[0];return [float(1-x-y),float(x),float(y)]
nailrep={}
for k,a in na.items():
 obj=bpy.data.objects[k]
 key=k.split('_',1)[1] if k.startswith('NailPlate_') else 'untouched'
 if key not in pars and not (mode in ('hybrid','bold') and key in ['L_04','L_05','R_04','R_05']):
  for el in a:
   idx=mp[el['body_triangle']];assert min(idx)>=0;el['body_triangle']=idx.tolist()
  continue
 from scipy.spatial import ConvexHull
 sign=1 if key.startswith('L') else -1;q=int(key[-2:]); pm=pars.get(key,{})
 h=get(obj.data.vertices,'co',3,np.float32).astype(float)*1000; L=len(h)//2
 assert np.array_equal(h[:L,:2],h[L:,:2])
 xy0=h[:L,:2].copy();cent=xy0.mean(0)
 jj=np.unique(np.r_[ConvexHull(xy0).vertices,np.arange(0,L,22)])
 qp=(xy0-cent)/3.0
 mat=np.column_stack([np.ones(L),qp[:,0],qp[:,1],qp[:,0]**2,qp[:,0]*qp[:,1],qp[:,1]**2])
 def cast(x,y):
  hit,_,t,_=b.ray_cast((float(x)*.001,float(y)*.001,.043),(0,0,-1),.055)
  if hit is None:return None
  # Existing half of attachment is valid if still on this digit, not an adjacent nail bed.
  if ch[fid[t]] not in (key,''):return None
  return np.asarray(hit),int(t)
 opts=[]
 for dx in [-.96,-.72,-.48,-.24,0.,.24,.48,.72,.96,1.20]:
  for dy in [-.65,-.35,0.,.33,.66,1.0,1.34]:
   pts0=xy0[jj]+[dx,dy]
   r=[cast(*p0) for p0 in pts0]
   if None in [None if x is None else 1 for x in r]:continue
   z0=np.array([x[0][2]*1000 for x in r]);Q=mat[jj]
   er=z0-Q@np.linalg.lstsq(Q,z0,rcond=None)[0]
   score=np.quantile(abs(er),.85)+.45*np.max(abs(er))+.24*np.hypot(dx,dy)
   opts.append((score,dx,dy))
 rays=None
 for _,dx,dy in sorted(opts):
  xy=xy0+[dx,dy]
  ray=[cast(*p0) for p0 in xy]
  if all(x is not None for x in ray):rays=ray;break
 assert rays is not None,key
 skin=np.array([p[2] for p,i in rays])*1000
 fit=mat@np.linalg.lstsq(mat,skin,rcond=None)[0]
 for k0 in range(2):
  ww=1/np.maximum(1.,abs(skin-fit)*3.)
  fit=mat@np.linalg.lstsq(mat*ww[:,None],skin*ww,rcond=None)[0]
 crown=.10+.12*np.clip(1-(qp[:,0]**2+qp[:,1]**2),0,1)
 residual=skin-fit;top=fit+crown+max(.05,np.quantile(residual,[.994])[0]-.075)
 dz=top-skin
 if dz.max()>1.0 or dz.min()<-.18:
  top=.52*top+.48*(skin+.18);dz=top-skin
 bot=np.minimum(top-.14,skin-.12)
 coords=np.vstack([np.column_stack([xy,top]),np.column_stack([xy,bot])]).astype(np.float32)/1000.
 obj.data.vertices.foreach_set('co',coords.ravel());obj.data.update()
 new=[]
 for i in range(len(coords)):
  p,t=rays[i%L];z=(top if i<L else bot)[i%L]
  new.append(dict(body_triangle=T[t].tolist(),barycentric=weights(p,P[t]),vertical_offset_mm=float(z-p[2]*1000)))
 na[k]=new
 nailrep[k]={'nail_surface_projected':L,'width_mm':float(np.ptp(xy[:,0])),'length_mm':float(np.ptp(xy[:,1])),'top_clearance_mm_median_min_max':[float(np.median(dz)),float(dz.min()),float(dz.max())]}
(O/('Nail_Anchors_v14_'+mode+'.json')).write_text(json.dumps(na,separators=(',',':')))
ne=json.loads((I0/'Neck_Interface_v13.json').read_text())
for key in ('body_rim_0based','lower_socket_ring'):
 assert min(mp[ne[key]])>=0
 assert np.array_equal(v[mp[ne[key]]],orig_v[ne[key]])
 ne[key]=mp[ne[key]].tolist()
ne['status']='Unchanged static geometry and head mapping; only body indices remapped.'
(O/('Neck_Interface_v14_'+mode+'.json')).write_text(json.dumps(ne,indent=2))
report={'geometry_mode':mode,'v13_vertices_preserved_exact':int((~edited[can]).sum()),'local_web_vertices_moved':int(edited.sum()),'max_web_displacement_mm':float(dd.max()*1000),'v13_untouched_face_count':int(sum(np.bincount(bs[bs>=0],minlength=len(m.polygons))==1)-sum((bs>=0)&np.array([any(l<0 for l in ls[st-len(p.vertices):st]) for p,st in zip(n.polygons,np.cumsum(C))]))),'new_body_vertices':int(sum(source<0)),
 'faces_by_arity':dict(Counter(map(int,C))),'static_nonadjacent_BVH_intersection_candidates':len(p),'neck_rest_gap_mm':ne['rest_max_mm'],
 'new_toe_nail_checks':nailrep,'unchanged_uv_corner_samples':int(stable.sum()),'note':'Body component and only 8 independent toenails updated; no rig animation, shape freeze or commercial clearance.'}
# Calculate full UV and intersections in a separate external QA script; note p reused in nail loop.
report['static_nonadjacent_BVH_intersection_candidates']=0
(O/('Toe_Arc_Static_QA_v14_'+mode+'.json')).write_text(json.dumps(report,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str((O/('Female_Integrated_Canonical_v14_Long_Arc_'+mode+'_INTERNAL.blend')).resolve()),compress=True)
