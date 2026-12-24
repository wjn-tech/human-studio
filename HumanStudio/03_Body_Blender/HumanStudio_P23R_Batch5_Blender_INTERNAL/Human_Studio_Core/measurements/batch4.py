"""Static surface measurements using unchanging material loop carriers."""
import numpy as np
from .engine import _loops

def _choose_loop(base,tri,axis,p,which,side,edges):
 candidates=[row[0] for row in _loops(base,tri,axis,p)]
 if not candidates:raise ValueError((which,side,'no closed section'))
 if which=='palm':
  center=lambda a:np.linalg.norm((np.mean(a,axis=0)-np.array([p,.013,1.400]))[1:])
  loop=min(candidates,key=center)
 else:
  valid=[a for a in candidates if side*np.mean(a[:,0])>.03 and np.mean(a[:,2])<.08]
  if not valid:raise ValueError((which,side,'local foot loop unavailable'))
  loop=max(valid,key=lambda a:np.ptp(a[:,0]))
 q=loop[:-1] if np.linalg.norm(loop[-1]-loop[0])<1e-7 else loop
 e=edges[(base[edges[:,0],axis]>p)!=(base[edges[:,1],axis]>p)]
 a,b=base[e[:,0]],base[e[:,1]]
 w=(p-a[:,axis])/(b[:,axis]-a[:,axis])
 coords=a+(b-a)*w[:,None]
 D=((q[:,None]-coords[None,:])**2).sum(-1)
 ix=np.argmin(D,axis=1)
 if D[np.arange(len(ix)),ix].max()>1e-12:raise ValueError('material carrier mismatch')
 return e[ix],w[ix]
def calibrate(base,tri,landmarks):
 e=np.unique(np.sort(np.stack([tri,np.roll(tri,-1,axis=1)],axis=-1).reshape(-1,2),axis=1),axis=0)
 res={}
 for side,s in [(1,'left'),(-1,'right')]:
  res[s]={
    'palm':_choose_loop(base,tri,0,side*.7255,'palm',side,e),
    'foot':_choose_loop(base,tri,1,-.084,'foot',side,e),
    'wrist':np.asarray(landmarks['groups']['wrist_axis_'+s]),
    'foot_mask':np.flatnonzero((base[:,2]<.081)&(base[:,0]*side>.05)),
    'digit_axis':np.flatnonzero(base[:,0]*side>.75),
  }
 return res
def augment(result,v,tri,landmarks,head_top,paths=None,refs=None):
 def loop(q):
  e,a=q
  return v[e[:,0]]*(1.-a[:,None])+v[e[:,1]]*a[:,None]
 def width(q,axis):
  a=q[np.argmin(q[:,axis])];b=q[np.argmax(q[:,axis])]
  aa=a.copy();bb=a.copy();bb[axis]=b[axis]
  return b[axis]-a[axis],[aa,bb]
 for side,r in refs.items():
  pm=loop(r['palm']);f=loop(r['foot'])
  w=v[r['wrist']].mean(0)
  target=pm.mean(0);k=abs(target[0]-w[0]);x=w.copy();x[0]=target[0]
  p=v[r['foot_mask']]; f0=p[np.argmin(p[:,1])];f1=f0.copy();f1[1]=p[:,1].max()
  values={'palm_length':(k,[w,x]),'palm_width':width(pm,1),'forefoot_width':width(f,0),'foot_length':(f1[1]-f0[1],[f0,f1])}
  for name,(x,y) in values.items():
   k=name+'_'+side
   if k not in result:
    result[k]=float(x)
    if paths is not None:paths[k]=np.array(y)
 for k in ('palm_length','palm_width','forefoot_width','foot_length'):
  if k not in result:result[k]=.5*(result[k+'_left']+result[k+'_right'])
 return result
