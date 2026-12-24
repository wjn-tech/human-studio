import bpy,numpy as np,json,pathlib,math
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
root=pathlib.Path(__file__).parent;out=root/'out';T=np.load(out/'Gold_target_observed.npz');xyz=T['xyz'];valid=T['valid'];truth=T['tri'];tmesh=BVHTree.FromPolygons(np.nan_to_num(xyz).tolist(),truth.tolist(),all_triangles=True)
def native(x,a):
 K=len(a['names']);q=x[:K];v=a['base']+np.einsum('k,kid->id',np.maximum(q,0),a['positive'])+np.einsum('k,kid->id',np.maximum(-q,0),a['negative']);rot=x[-3:];ang=np.linalg.norm(rot);R=np.array(Matrix.Rotation(ang,3,Vector(rot/ang))) if ang>1e-12 else np.eye(3)
 return v@R.T*x[K]+x[K+1:K+4]
def summary(d):return {'n':len(d),'median':float(np.median(d)),'p95':float(np.percentile(d,95)),'max':float(np.max(d))} if len(d) else None
X=xyz[:,0];Z=xyz[:,2]
regions={'forehead':Z>15,'orbit_surface':(Z>=-11)&(Z<=15)&(abs(X)>10),'nose':(Z>-36)&(Z<12)&(abs(X)<17),'cheeks':(abs(X)>17)&(Z<-10)&(Z>-45),'mouth':(Z<=-36)&(Z>=-63)&(abs(X)<23),'chin_jaw':Z<-63,'center_profile':abs(X)<3}
for name in ['MH','ICT']:
 a=np.load(out/f'{name}_native.npz');f=np.load(out/f'{name}_fit.npz');post=np.load(out/f'{name}_post_params.npz');tri=a['fit_tri'];K=len(a['names']);samp=f['sample_inds'];sw=f['sample_weights'];x=f['x'];ids=f['test']
 # all triangles remain; target trusted patch exact. Distances to actual model triangles, not vertex-only.
 result={}
 for state,xx in [('default',f['x0']),('fit',f['x'])]:
  V=native(xx,a);tree=BVHTree.FromPolygons(V.tolist(),tri.tolist(),all_triangles=True)
  d=np.full(len(xyz),np.nan)
  for k in np.where(valid)[0]:
   q,n,j,dist=tree.find_nearest(Vector(xyz[k]));d[k]=dist
  # reverse: source skin sample only if covered by trusted target patch in image plane.
  # Each sample has nearest point on target trusted surface. Gate by x/z displacement <=2.5mm, honors visibility.
  src=np.einsum('ij,ijk->ik',sw,V[samp]);rr=[]
  for p in src[::3]:
   q,n,j,dist=tmesh.find_nearest(Vector(p));diff=np.array(q)-p
   if np.linalg.norm(diff[[0,2]])<2.5 and dist<12:rr.append(dist)
  result[state]={'heldout_target_to_native_mm':summary(d[ids]),'all_trusted_target_to_native_mm':summary(d[valid]),'native_to_trusted_target_mm_gate_xy_2p5':summary(np.array(rr)),'regions_heldout_mm':{k:summary(d[ids][mask[ids]]) for k,mask in regions.items()}}
  np.savez_compressed(out/f'{name}_{state}_surface_errors.npz',xyz=xyz,valid=valid,distance_mm=d,heldout=ids)
 # compare geometric issues to aligned default and reconstructed state. Native head triangles may already have intentional contact.
 def contact(V):
  tree=BVHTree.FromPolygons(V.tolist(),tri.tolist(),all_triangles=True)
  return {(i,j) for i,j in tree.overlap(tree) if i<j and not set(tri[i]).intersection(tri[j])}
 V0=native(f['x0'],a);n0=np.cross(V0[tri[:,1]]-V0[tri[:,0]],V0[tri[:,2]]-V0[tri[:,0]]);defaultC=contact(V0);fitv=native(x,a);fitC=contact(fitv);report=[]
 for label,z in [('Fit',x[:K]),*zip(post['labels'],post['states'])]:
  xx=(f['x0'] if str(label).startswith('Native') else x).copy();xx[:K]=z;V=native(xx,a);nn=np.cross(V[tri[:,1]]-V[tri[:,0]],V[tri[:,2]]-V[tri[:,0]]);cc=contact(V)
  row={'label':str(label),'native_bounds_ok':bool(np.all(z>=a['low']-1e-8) and np.all(z<=a['high']+1e-8)),'new_vs_default_nonadjacent_pairs':len(cc-defaultC),'new_vs_fit_nonadjacent_pairs':len(cc-fitC),'normal_over90_proxy_vs_default':int(np.sum(np.einsum('ij,ij->i',nn,n0)<0)),'tiny_triangles':int(np.sum(np.linalg.norm(nn,axis=1)<1e-6))}
  report.append(row);print(name,label,row['new_vs_default_nonadjacent_pairs'],row['normal_over90_proxy_vs_default'],flush=True)
 result['default_contacts']=len(defaultC);result['fit_contacts']=len(fitC);result['shape_quality']=report
 # eye/oral static contacts with actual components for ICT: baseline + fit + post (components share native PCA weights)
 if name=='ICT':
  F=np.split(a['flat'],np.cumsum(a['counts'])[:-1])
  groups={'skin':F[:11144],'left_globe':F[21496:23094],'right_globe':F[23094:24692],'teeth':F[17006:21496],'mouth_socket':F[11144:13226]}
  def trees(V):
   return {k:BVHTree.FromPolygons(V.tolist(),[p.tolist() for p in fs]) for k,fs in groups.items()}
  def cts(V):
   tt=trees(V);return {k:len(tt['skin'].overlap(t)) for k,t in tt.items() if k!='skin'}
  result['component_contact_triangle_pairs_native']={'default':cts(V0),'fit':cts(fitv)}
  for i,row in enumerate(report[1:]):
   xx=(f['x0'] if row['label'].startswith('Native') else x).copy();xx[:K]=post['states'][i];row['component_contact_triangle_pairs']=cts(native(xx,a))
 json.dump(result,open(out/f'{name}_exact_surface_and_quality.json','w'),indent=2)
 print(name,result['default'],result['fit'],flush=True)
