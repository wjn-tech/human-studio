import numpy as np,json,pathlib
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation
r=pathlib.Path(__file__).parent;o=r/'out'
for n in ['MH','ICT']:
 a=np.load(o/f'{n}_native.npz');f=np.load(o/f'{n}_fit.npz');x=f['x'];K=len(a['names']);names=list(a['names']);q=x[:K];lo=a['low'];hi=a['high'];P=a['positive'];N=a['negative'];states=[];labels=[];records=[]
 def add(label,params,desc):
  assert np.all(params>=lo-1e-8) and np.all(params<=hi+1e-8)
  states.append(params.copy());labels.append(label);records.append({'label':label,'description':desc,'weights':dict(zip(map(str,names),map(float,params)))})
 if n=='MH':
  def vec(cfg):
   z=np.zeros(K)
   for k,v in cfg.items():z[names.index(k)]=v
   return z
  add('Native_01_SoftOval',vec({'head-oval':.7,'cheek-volume:decr|incr':.35,'eye-scale:decr|incr':.25,'chin-width:decr|incr':-.3,'nose-width3:decr|incr':-.25,'mouth-upperlip-height:decr|incr':.22}),'Native adult female oval')
  add('Native_02_Angular',vec({'head-square':.6,'chin-bones:decr|incr':.55,'cheek-bones:decr|incr':.45,'eye-scale:decr|incr':-.25,'nose-scale-depth:decr|incr':.4,'mouth-lowerlip-height:decr|incr':-.25}),'Native adult female angular')
  add('Native_03_Round',vec({'head-round':.8,'head-scale-vert:decr|incr':-.35,'head-fat:decr|incr':.3,'eye-trans:in|out':.35,'nose-scale-vert:decr|incr':-.25,'cheek-volume:decr|incr':.5}),'Native adult female round')
  add('Native_04_Long',vec({'head-rectangular':.55,'head-scale-vert:decr|incr':.45,'eye-trans:in|out':-.3,'nose-scale-vert:decr|incr':.45,'chin-height:decr|incr':.25,'cheek-inner:decr|incr':-.3}),'Native adult female long')
  controls={'EyeSpacing':['eye-trans:in|out'],'EyeShape':['eye-height2:decr|incr'],'NasalWing':['nose-width3:decr|incr'],'LipThickness':['mouth-upperlip-height:decr|incr','mouth-lowerlip-height:decr|incr'],'JawWidth':['chin-bones:decr|incr']}
  for key,ks in controls.items():
   ids=[names.index(k) for k in ks];dlo=max(lo[ids]-q[ids]);dhi=min(hi[ids]-q[ids])
   for value in [-1,-.5,0,.5,1]:
    off=(-dlo if value<0 else dhi)*value;z=q.copy();z[ids]+=off
    add(f'{key}_{value:+.1f}',z,f'Original native slider(s) {ks}; shared shift {off:+.4f} from solved configuration, no new shape.')
 else:
  rng=np.random.default_rng(20261223)
  for j in range(4):
   z=np.clip(rng.normal(size=K),-3,3)
   add(f'Native_{j+1:02}_PCA',z,'Native identity PCA sampled from standard normal; gender not independently constrained')
  lm=a['lm'];base=a['base'];R=Rotation.from_rotvec(x[K+4:]).as_matrix()
  # Official PCA axes only; semantic measurement gradients as a coefficient constraint, no vertex edits.
  def metrics(v):
   z=v[...,lm,:]
   return np.stack([z[...,42,0]-z[...,39,0],((z[...,37,2]+z[...,38,2]-z[...,40,2]-z[...,41,2])+(z[...,43,2]+z[...,44,2]-z[...,46,2]-z[...,47,2]))/4,z[...,35,0]-z[...,31,0],z[...,51,2]-z[...,57,2]-(z[...,62,2]-z[...,66,2]),z[...,11,0]-z[...,5,0]],axis=-1)
  b=(base@R.T)*x[K];D=(P.astype(np.float64)@R.T)*x[K];A=metrics(D).T # linear function
  # Penalize changes in unrelated skin anatomy with a sample of actual face geometry.
  pts=np.arange(0,9409,11);geo=(D[:,pts].reshape(K,-1).T)*(0.22/np.sqrt(len(pts)))
  for i,(key,step) in enumerate(zip(['EyeSpacing','EyeShape','NasalWing','LipThickness','JawWidth'],[3,1.8,2.5,2.5,4])):
   W=np.ones(5)*2;W[i]=7
   M=np.r_[A*W[:,None],geo,np.eye(K)*.65]
   for value in [-1,-.5,0,.5,1]:
    desired=np.zeros(5);desired[i]=value*step
    if value==0:delta=np.zeros(K)
    else:delta=lsq_linear(M,np.r_[desired*W,np.zeros(len(geo)+K)],bounds=(lo-q,hi-q),tol=1e-8,lsmr_tol='auto',max_iter=100).x
    z=q+delta;add(f'{key}_{value:+.1f}',z,f'Requested native-measurement change {desired.tolist()} mm; actual {(A@delta).tolist()} mm; solved bounded native PCA weights only.')
 np.savez_compressed(o/f'{n}_post_params.npz',labels=labels,states=np.array(states))
 json.dump(records,open(o/f'{n}_post_params.json','w'),indent=2)
 print(n,len(states),'states',flush=True)
