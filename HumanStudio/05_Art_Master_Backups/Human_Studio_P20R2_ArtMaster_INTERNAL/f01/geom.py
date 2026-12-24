import numpy as np
def segs(V,T,z):
 q=V[T[(V[T,2].min(1)<z)&(V[T,2].max(1)>=z)]]
 c=[];m=[]
 for i,j in [(0,1),(1,2),(2,0)]:
  a,b=q[:,i],q[:,j]; d=b[:,2]-a[:,2]; c.append(a+((z-a[:,2])/np.where(d==0,1,d))[:,None]*(b-a));m.append((a[:,2]<z)!=(b[:,2]<z))
 M=np.asarray(m).T
 return np.transpose(c,(1,0,2))[M.sum(1)==2][M[M.sum(1)==2]].reshape(-1,2,3)
def radial(S,ph,ctr):
 q=(np.asarray(S)[:,:,:2]-np.asarray(ctr)[None,None,:]); a=q[:,0,:];d=q[:,1,:]-a
 c=np.cos(ph)[:,None];s=np.sin(ph)[:,None]
 den=d[None,:,0]*s-d[None,:,1]*c
 o=np.where(abs(den)>1e-12,den,np.nan)
 t=(a[None,:,1]*c-a[None,:,0]*s)/o
 r=(a[None,:,0]+t*d[None,:,0])*c+(a[None,:,1]+t*d[None,:,1])*s
 r=np.where((t>=-1e-6)&(t<=1+1e-6)&(r>0),r,np.inf)
 return np.min(r,axis=1)
def taper(x): 
 t=np.clip(x,0,1);return t*t*(3-2*t)
def ga(x,m,s):return np.exp(-((x-m)/s)**2)
