import numpy as np,json,sys,pathlib
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
r=pathlib.Path(__file__).parent;out=r/'out';name=sys.argv[1]
a=np.load(out/f'{name}_native.npz');b=a['base'];P=a['positive'].astype(np.float64);N=a['negative'].astype(np.float64);names=list(a['names']);K=len(names);lo=a['low'];hi=a['high'];tri=a['fit_tri']
T=np.load(out/'Gold_target_observed.npz');tp=T['xyz'];tn=T['normals'];valid=np.where(T['valid'])[0]
rng=np.random.default_rng(1223);valid=rng.permutation(valid);train=valid[int(len(valid)*.2):];test=valid[:int(len(valid)*.2)]
lm=dict(zip(T['landmark_names'],T['landmarks']))
anchors=json.load(open(out/f'{name}_anchors.json'))
# native barycentric surface samples: no target-dependent free vertices.
def linear_samples(inds,weights):
 return (np.einsum('ij,ijd->id',weights,b[inds]),np.einsum('ij,kijd->ikd',weights,P[:,inds]),np.einsum('ij,kijd->ikd',weights,N[:,inds]))
ln=max(len(x['indices']) for x in anchors)
li=np.array([x['indices']+[x['indices'][0]]*(ln-len(x['indices'])) for x in anchors]);lw=np.array([x['weights']+[0.]*(ln-len(x['weights'])) for x in anchors])
LB,LP,LN=linear_samples(li,lw);LT=np.array([lm[x['key']] for x in anchors]);LW=np.array([x['loss_weight'] for x in anchors]);Lmat=np.array([np.diag(x) for x in LW])
# face samples with positive orientation toward camera; area-based triangle centroid + vertices.
# Native orientation is preserved. Exclude internal/eye sphere by original face subset.
cross=np.cross(b[tri[:,1]]-b[tri[:,0]],b[tri[:,2]]-b[tri[:,0]])
n=cross/np.maximum(np.linalg.norm(cross,axis=1)[:,None],1e-10)
cent=b[tri].mean(1)
# use negative Y front; flip? source faces oriented outwards, validate.
keep=(n[:,1]<-.12)&(cent[:,2]>-93)&(cent[:,2]<54)&(abs(cent[:,0])<76)&(cent[:,1]<31)
tri2=tri[keep]; normal=n[keep]
# sample triangle centers plus multiple barycentric points on coarse regions
si=np.repeat(tri2,3,axis=0); sw=np.tile(np.array([[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]]),(len(tri2),1))
sn=np.repeat(normal,3,axis=0); SB,SP,SN=linear_samples(si,sw)
print(name,'surface samples',len(SB),'anchors',len(LB),flush=True)
# p vector native parameters plus scale, translation (mm), rotvec radians
def evaluate(B,P,N,x):
 q=x[:K];return B+np.einsum('k,ikd->id',np.maximum(q,0),P)+np.einsum('k,ikd->id',np.maximum(-q,0),N)
def pose(v,x):
 R=Rotation.from_rotvec(x[K+4:K+7]).as_matrix()
 return v@R.T*x[K]+x[K+1:K+4]
def points(B,P,N,x):return pose(evaluate(B,P,N,x),x)
def make_problem(B,P,N,Targ,W,reg,prior=None):
 def res(x):
  diff=points(B,P,N,x)-Targ
  d=np.einsum('nij,nj->ni',W,diff).flatten()
  zp=x[:K] if prior is None else x[:K]-prior
  return np.r_[d,reg*zp, (x[K]-1)*2,x[K+1:K+4]*.015,x[K+4:]*4]
 def jac(x):
  q=x[:K]
  V=evaluate(B,P,N,x);rot=Rotation.from_rotvec(x[K+4:]).as_matrix()
  dd=np.where((q>=0)[None,:,None],P,-N)
  # at kinks, central secant direction gives reliable initial gradient. For one-sided use positive.
  zero=(abs(q)<1e-10)&(lo<0)
  if np.any(zero):dd[:,zero,:]=(P[:,zero,:]-N[:,zero,:])*.5
  J1=(dd@rot.T)*x[K]
  Jp=np.zeros((len(B),K+7,3));Jp[:,:K]=J1;Jp[:,K]=V@rot.T;Jp[:,K+1:K+4]=np.eye(3)[None]
  for i in range(3):
   p=x[K+4:].copy();p[i]+=1e-5;rr=Rotation.from_rotvec(p).as_matrix();Jp[:,K+4+i]=V@(rr-rot).T*x[K]/1e-5
  J=np.einsum('nid,nkd->nik',W,Jp).reshape(-1,K+7)
  rp=np.diag(np.r_[reg*np.ones(K) if np.isscalar(reg) else reg,2,.015,.015,.015,4,4,4])
  return np.r_[J,rp]
 return res,jac
x0=np.r_[np.zeros(K),1.,np.zeros(6)]
lower=np.r_[lo,.70,[-25,-30,-25],[-.18]*3];upper=np.r_[hi,1.35,[25,30,25],[.18]*3]
# Keep original shape for default; only rigid alignment from weighted source landmarks.
def pose_res(p):
 x=np.r_[np.zeros(K),p];return ((points(LB,LP,LN,x)-LT)*LW).ravel()
p0=least_squares(pose_res,x0[K:],bounds=(lower[K:],upper[K:]),loss='soft_l1',f_scale=3,max_nfev=70).x
x0[K:]=p0;x=x0.copy()
hist=[]
def stats(x,ids):
 q=points(SB,SP,SN,x)
 d=cKDTree(q).query(tp[ids],k=1)[0];l=np.linalg.norm(points(LB,LP,LN,x)-LT,axis=1)
 return {'median_sample_distance_mm':float(np.median(d)),'p95_sample_distance_mm':float(np.percentile(d,95)),'landmark_weighted_rms':float(np.sqrt(np.mean(((points(LB,LP,LN,x)-LT)*LW)**2))),'landmark_median_3d_mm':float(np.median(l))}
print('default',stats(x0,test),flush=True)
# solve coarse first (native gross controls, or first PCA modes), then all.
if name=='MH':
 coarse=np.array([k for k,n in enumerate(names) if n.startswith(('head-','chin-','cheek-','forehead-','nose-scale','mouth-scale','eye-scale','eye-trans','nose-trans','mouth-trans'))])
else:coarse=np.arange(20)
allowed=np.array([i for i,x in enumerate(names) if not (name=='MH' and (x.startswith(('head-age','head-angle','head-back-scale-depth','chin-cleft'))))])
coarse=np.intersect1d(coarse,allowed)
reg0=2.6 if name=='MH' else 1.7
res,jac=make_problem(LB,LP,LN,LT,Lmat,reg0)
def subsolve(x,ix,res,jac,nfev):
 ix=np.r_[ix,np.arange(K,K+7)]
 def pack(z):y=x.copy();y[ix]=z;return y
 z=least_squares(lambda z:res(pack(z)),x[ix],jac=lambda z:jac(pack(z))[:,ix],bounds=(lower[ix],upper[ix]),loss='soft_l1',f_scale=2.7,max_nfev=nfev,ftol=2e-4,xtol=2e-4,gtol=3e-4).x
 return pack(z)
x=subsolve(x,coarse,res,jac,25)
print('coarse lm',stats(x,test),flush=True)
# robust bidirectional ICP, using trusted observed points only. correspondence normal check + local XY gate.
treeT=cKDTree(tp[train]);treeXY=cKDTree(tp[train][:,[0,2]])
for it in range(10):
 Q=points(SB,SP,SN,x)
 R=Rotation.from_rotvec(x[K+4:]).as_matrix()
 NN=sn@R.T
 tree=cKDTree(Q)
 target_ids=train[::2] if it<3 else train
 if len(target_ids)>2000:target_ids=target_ids[np.linspace(0,len(target_ids)-1,2000).astype(int)]
 dd,idx=tree.query(tp[target_ids],k=8)
 alignment=np.einsum('ikd,id->ik',NN[idx],tn[target_ids])
 # avoid matching through wrong fold or face side
 score=dd+6*np.maximum(0,.35-alignment)
 jj=score.argmin(1);source=idx[np.arange(len(jj)),jj];dist=dd[np.arange(len(jj)),jj]
 keep=(dist<max(8,20-it*1.1))&(alignment[np.arange(len(jj)),jj]>-.05)
 source=source[keep]; target=target_ids[keep]; qd=dist[keep]
 # reverse in the observed coverage; native visible source samples only near target's facial XY.
 xy=treeXY.query(Q[:,[0,2]])[0];dd2,idx2=treeT.query(Q,k=1)
 keep2=(xy<3.0)&(dd2<max(8,18-it))&(np.einsum('ij,ij->i',NN,tn[train[idx2]])>.0)
 rev=np.where(keep2)[0]
 if len(rev)>1500:rev=rev[np.linspace(0,len(rev)-1,1500).astype(int)]
 source=np.r_[source,rev];target=np.r_[target,train[idx2[rev]]];qd=np.r_[qd,dd2[rev]]
 # central sagittal contour receives greater weight; jaw cross-section near visible lower outline separately
 normals=tn[target]
 areaW=np.sqrt(100/len(source))*np.ones(len(source));areaW*=np.where(abs(tp[target,0])<5,1.45,1.)
 WW=(np.eye(3)[None]*.32+.68*normals[:,:,None]*normals[:,None,:])*areaW[:,None,None]
 # improve local coordinate regions without using guessed jaw edges. regularized native shape weights only.
 B=np.r_[LB,SB[source]];PP=np.r_[LP,SP[source]];NNN=np.r_[LN,SN[source]]
 TT=np.r_[LT,tp[target]];W=np.r_[Lmat,WW]
 reg=(2.6 if name=='MH' else 1.7)
 res,jac=make_problem(B,PP,NNN,TT,W,reg)
 x=subsolve(x,coarse if it<2 else allowed,res,jac,11)
 h=stats(x,test);h.update(iteration=it,correspondences=len(source),median_training_corr_mm=float(np.median(qd)));hist.append(h);print(h,flush=True)
# output native parameters, default/fitted exact geometry. Explicit bounds. No shape displacement outside original basis.
def model(x):
 q=x[:K]
 v=b+np.einsum('k,kid->id',np.maximum(q,0),P)+np.einsum('k,kid->id',np.maximum(-q,0),N)
 return pose(v,x)
report={'candidate':name,'native_parameters':{str(n):float(z) for n,z in zip(names,x[:K])},'limits':{str(n):[float(l),float(h)] for n,l,h in zip(names,lo,hi)},'scale':float(x[K]),'translation_mm':x[K+1:K+4].tolist(),'rotation_vector_rad':x[K+4:].tolist(),'default':stats(x0,test),'fit':stats(x,test),'history':hist,'bound_hits':int(np.sum((abs(x[:K]-lo)<.005)|(abs(x[:K]-hi)<.005)&(lo<0))),'landmarks':{q['key']:{'target':t.tolist(),'default':p.tolist(),'fit':v.tolist()} for q,t,p,v in zip(anchors,LT,points(LB,LP,LN,x0),points(LB,LP,LN,x))},'training':len(train),'heldout':len(test),'disclaimer':'Visible trusted skin only; no occult scalp, eye/globe or oral cavity fitting. Dense nearest sampled distances not exact triangle surface distances.'}
json.dump(report,open(out/f'{name}_solve_report.json','w'),indent=2)
np.savez_compressed(out/f'{name}_fit.npz',x=x,x0=x0,default=model(x0),fit=model(x),test=test,train=train,sample_inds=si,sample_weights=sw)
print('FINAL',report['fit'],flush=True)
