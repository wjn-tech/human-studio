from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import linear_sum_assignment
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix,diags
sys.path.insert(0,'f01')
from geom import segs
p=Path('r2');w=p/'work'
def smooth(v):
 t=np.clip(v,0,1);return t*t*(3-2*t)
def g(x,m,r):return np.exp(-((x-m)/r)**2)
K=np.load(w/'welded.npz');V=K['V'].copy();F=K['T'];n=len(V)
A=np.load('f01/work/f01_vertices.npz');pat=A['V'][A['top']];hz=1.488
edges=np.unique(np.sort(F[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
a,b=V[edges[:,0]],V[edges[:,1]];mask=(a[:,2]<hz)!=(b[:,2]<hz);a=a[mask];b=b[mask];C=a+((hz-a[:,2])/(b[:,2]-a[:,2]))[:,None]*(b-a)
# Same source cut as P1.8 uses its original source registration; least-cost one-to-one match
# for exact existing calculated seam IDs only. Never fits the body to a template.
r,s=linear_sum_assignment(((pat[:,None,:]-C)**2).sum(2))
delta=np.median(pat[r]-C[s],axis=0);delta[2]=0
V+=delta;C+=delta
print('seam coarse residual',delta,np.quantile(np.linalg.norm(pat[r]-C[s],axis=1),[.1,.5,.9,1.]),flush=True); assert np.linalg.norm(pat[r]-C[s],axis=1).max()<0.00012
seam_edge=edges[mask]
seam_order={tuple(q):int(i) for i,q in zip(r,seam_edge[s])}
X=V.copy();x,y,z=X.T;b=np.abs(x);sx=np.sign(x)
E=np.r_[edges,edges[:,::-1]]
ws=np.minimum(1600,1./np.maximum(.00018,np.linalg.norm(X[E[:,0]]-X[E[:,1]],axis=1)))
S=coo_matrix((ws,(E[:,0],E[:,1])),shape=(n,n)).tocsr()
S=diags(1/np.maximum(1.,np.asarray(S.sum(1)).ravel()))@S
def avg(data,num=4):
 v=data.copy()
 for _ in range(num):v=.54*v+.46*(S@v)
 return v
# Color calibration is descriptive: predominantly gray garment over warm-colour skin.
col=np.load(w/'source_color.npy').astype(float)
cloth_score=avg(col[:,0]-col[:,2],5)
envelope=(z>.72)&(z<1.45)&(b<.21)
garment=(cloth_score<22)&envelope
contact=edges[(garment[edges[:,0]]!=garment[edges[:,1]]) & np.all(envelope[edges],axis=1)]
assert len(contact)>300
d=cKDTree(X[np.unique(contact)]).query(X,workers=3)[0]
strip=smooth((.027-d)/.023)*envelope*smooth((1.447-z)/.021)
# Body volume under garment is an artist hypothesis: below fabric surface by
# 1.5–3 mm, preserving most shape. Rebuild top/bottom cloth edges locally.
tang=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]])
no=np.zeros_like(X)
for i in range(3):np.add.at(no,F[:,i],tang)
lens=np.linalg.norm(no,axis=1,keepdims=True);N=no/np.maximum(lens,1e-14)
dvec=avg(X,85)-X
U=X+dvec*strip[:,None]
solft=avg(garment.astype(float),26)
u=solft*smooth((1.443-z)/.032)*(.0012+.0009*g(z,1.205,.115)+.0004*g(z,.90,.100))
normal_low=avg(N,55);normal_low/=np.maximum(np.linalg.norm(normal_low,axis=1,keepdims=True),1e-14)
U-=normal_low*u[:,None]
# Cloth-covered central torso and pelvis are deliberately not invented in
# detail. Small, broad inset beneath material; no global smoothing or target transfer.
# Arms: landmarks control actual segment lengths. Preserve measured shoulder
# envelope and hand topology; change upper-arm and forearm arcs independently.
Xs=np.array([.115,.151,.184,.231,.302,.388,.449,.505,.565,.64041])
Xt=np.array([.115,.151,.184,.267,.405,.492,.572,.660,.728,.825])
Sx=PchipInterpolator(Xs,Xt,extrapolate=True)
base_arm=smooth((b-.118)/.05)*smooth((z-1.267)/.073)
q=np.clip(b,Xs[0],Xs[-1]);U[:,0]+=base_arm*sx*(Sx(q)-q)
# Shape the strong AI bumps along the upper-arm and forearm independently.
# Local section axes anchored at deltoid, elbow, wrist, no anatomy from cloth.
axisx=np.array([.13,.17,.22,.29,.33,.39,.45,.50,.55,.64])
cy=PchipInterpolator(axisx,[.035,.038,.037,.035,.039,.032,.027,.019,.003,-.005])(np.clip(b,.13,.64))
cz=PchipInterpolator(axisx,[1.390,1.392,1.385,1.385,1.382,1.385,1.389,1.389,1.381,1.370])(np.clip(b,.13,.64))
gy=1-.055*g(b,.305,.077)-.083*g(b,.374,.048)
gz=1-.072*g(b,.31,.071)-.102*g(b,.373,.051)
limb=base_arm*(1-smooth((b-.501)/.035))
U[:,1]+=((y-cy)*(gy-1)-.006*g(b,.25,.17))*limb
U[:,2]+=((z-cz)*(gz-1)-.007*g(b,.248,.14))*limb
# Wrist/hand comes from already attached source; one body-scale correction and
# a short piecewise wrist transition, not procedural digit geometry.
hand=smooth((b-.482)/.078)*base_arm
U[:,1]+=.005*hand;U[:,2]+=.006*hand
# Preserve medial patella and calf mass; relax only local clear knee artifact bumps.
legs=(.72>z)&(z>.31)&(b>.050)
knee=legs*g(z,.492,.084)*g(np.abs(b),.11,.064)
U+=(avg(X,65)-X)*(.65*knee[:,None])
# Full native source neck from clavicle and trapezius to occiput. Keep upper
# P1.8 head data above cut. Very low-amplitude bilateral muscle transitions only
# in neck root around clavicle, never in locked source-side upper neck.
neckbase=(b<.123)&(z>1.40)&(z<1.463)
scm=.0013*g(b,.035,.018)*g(z,1.444,.020)*smooth((-y-.004)/.027)
back=-.0016*g(b,0,.057)*g(z,1.430,.018)*smooth((y-.040)/.032)
U+=normal_low*((scm+back)*neckbase)[:,None]
# Protect exact deck registration; existing row above joins the approved head.
freeze=smooth((hz-z)/.012)
U=X+(U-X)*freeze[:,None]
# Simple static suit proxy uses the texture's original field, not fabricated nude geometry as cloth.
clothmask=avg(garment.astype(float),5)>.54
Cof=X+N*.0012
Cof+=(U-X)*(1-solft[:,None])
# Weld/clip using exact edge interpolation. Keep every interior outer-shell source triangle.
def clip(z0,above=False,match_head=False,src=U,faces=F,base=X):
 new=[]; rows=[]; old_ids=[]; memo={}; known={}
 def vid(i):
  if i not in memo:
   memo[i]=len(new);new.append(src[i]);old_ids.append(i)
  return memo[i]
 def crossing(i,j):
  k=tuple(sorted((i,j)))
  if k not in memo:
   t=(z0-base[i,2])/(base[j,2]-base[i,2]);co=src[i]+t*(src[j]-src[i])
   if match_head: h=seam_order[k];co=pat[h];known[h]=len(new)
   memo[k]=len(new);new.append(co);old_ids.append(-1)
  return memo[k]
 for f in faces.tolist():
  inside=[(base[i,2]>=z0) if above else (base[i,2]<z0) for i in f]
  if not any(inside):continue
  if all(inside):rows.append([vid(j) for j in f]);continue
  line=[]
  for i,j,u,v in zip(f,f[1:]+f[:1],inside,inside[1:]+inside[:1]):
   if u:line.append(vid(i))
   if u!=v:line.append(crossing(i,j))
  for j in range(1,len(line)-1):rows.append([line[0],line[j],line[j+1]])
 return np.array(new),np.array(rows,np.int32),np.array(old_ids,np.int32),np.array([known[i] for i in sorted(known)],np.int32)
Y,T,ids,ring=clip(hz,match_head=True)
assert len(ring)==294
# Separate lower neck region asset (true occipital/head portion is inside P1.8).
splitcut=1.389
nv,nt,ni,_=clip(splitcut,above=True,src=Y,faces=T,base=Y)
cf=F[clothmask[F].sum(1)==3]
cl,clf,cli,_=clip(hz,src=Cof,faces=cf)
# Geometry/numeric verification over final surface on unchanged raw IDs.
j=ids>=0;disp=np.zeros(len(ids));disp[j]=np.linalg.norm(Y[j]-X[ids[j]],axis=1)
provenance=np.zeros(len(ids),np.int32);provenance[~j]=4
provenance[j]=np.where(garment[ids[j]],2,np.where(disp[j]>.00025,1,0))
provenance[j & (disp<.00020) & (provenance!=2)]=0
tree=cKDTree(X)
assert np.all(np.isfinite(Y))
# B used for anatomical comparison: waist vs hips width/depth and cross-sections,
# no B triangle transferred. This remains a clothed reconstruction ambiguity.
BB=np.load(w/'candidate_B.npz');BV=BB['V'].copy();BT=BB['T'];BV[:,2]-=BV[:,2].min();BV*=1.7/BV[:,2].max()
def section_stats(P,G,zz):
 from scipy.sparse.csgraph import connected_components
 ss=segs(P,G,zz); k=np.round(ss.reshape(-1,3),6);xyz,j=np.unique(k,axis=0,return_inverse=True);e=j.reshape(-1,2);m=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(xyz),len(xyz))).tocsr();_,L=connected_components(m,directed=False);tag=L[np.argmin(abs(xyz[:,0]))];S=xyz[L==tag];return np.round(np.ptp(S,axis=0)[:2]*1000,2).tolist()
ref=[(z,section_stats(X,F,z),section_stats(Y,T,z),section_stats(BV,BT,z)) for z in [.87,.95,1.04,1.13,1.20]]
D={'raw_GLTF_triangles':int(K['raw_triangle_count']),'removed_closed_islands_vertices':len(K['removed_component_ids']),'retained_original_outer_triangles_before_cut':len(F),'cut_z_m':hz,'neck_lower_region_z_m':splitcut,'source_body_vertices':len(Y),'source_body_triangles':len(T),'reconstructed_body_height_without_head_m':float(Y[:,2].max()),'source_armspan_m':float(np.ptp(X[:,0])),'artmaster_armspan_m':float(np.ptp(Y[:,0])),'vertex_counts_by_provenance':{str(i):int(np.sum(provenance==i)) for i in range(5)},'unchanged_source_vertices_exact_after_registration':int(np.sum(j&(disp==0))),'maximum_body_vertex_displacement_m':float(disp.max()),'source_registration_delta_to_preserve_P18_socket_m':delta.tolist(),'source_upper_cut_fit_verification_mm':float(np.max(np.linalg.norm(pat[r]-C[s],axis=1))*1000),'heads_tall_landmark_estimate':1.70/(1.70-1.493106),'head_uniform_scale_applied':1.0,'B_reference_sections_zm_source_artmaster_B_width_depth_mm':ref,'arm_original_station_abs_x_m':Xs.tolist(),'arm_new_station_abs_x_m':Xt.tolist(),'training_preview_triangles':len(clf)}
(w/'reconstruction.json').write_text(json.dumps(D,indent=2,allow_nan=False))
np.savez_compressed(w/'capture.npz',V=Y,T=T,socket=ring,original=ids,provenance=provenance,nv=nv,nt=nt,cl=cl,clf=clf,clothscore=cloth_score,torso=garment,raw=U,raw_source=X,raw_tri=F)
print(D)
