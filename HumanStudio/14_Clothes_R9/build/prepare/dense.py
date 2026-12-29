"""The low-poly flower dress with fine triangles, so that it can go the same way as the others. Texture coordinates go along."""
import numpy as np
z=np.load('qipao_flower_src.npz');v=z['v'].astype(float);F=np.split(z['lv'],z['ls'][1:]);U=np.split(z['uv'],z['ls'][1:]);T=[];W=[]
for f,u in zip(F,U):
    for k in range(1,len(f)-1):T.append((f[0],f[k],f[k+1]));W.append((u[0],u[k],u[k+1]))
T=np.array(T);W=np.array(W,float);fn=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]);N=np.zeros_like(v);[np.add.at(N,T[:,k],fn) for k in range(3)];N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12;comp=z['comp'];L=.0062/.79
for _ in range(14):
    e=np.stack([np.sort(T[:,[k,(k+1)%3]],1) for k in range(3)],1);l=np.linalg.norm(v[e[:,:,0]]-v[e[:,:,1]],axis=2);key=e[:,:,0].astype(np.int64)*10**7+e[:,:,1];long=l>L
    if not long.any():break
    u,inv=np.unique(key[long],return_inverse=True);new=len(v)+np.arange(len(u));a,b=u//10**7,u%10**7;m=(v[a]+v[b])/2;q=lambda i:m-((m-v[i])*N[i]).sum(1,keepdims=True)*N[i];near=(N[a]*N[b]).sum(1,keepdims=True);m=np.where(near>.55,m+.70*((q(a)+q(b))/2-m),m);x=N[a]+N[b];N=np.r_[N,x/(np.linalg.norm(x,axis=1,keepdims=True)+1e-9)];v=np.r_[v,m];comp=np.r_[comp,comp[u//10**7]];M=np.full(key.shape,-1);M[long]=new[inv.ravel()];A=[];B=[]
    n=long.sum(1);k=n==0;A.append(T[k]);B.append(W[k]);mid=lambda w,i:(w[:,i]+w[:,(i+1)%3])/2
    k=n==3;t,w,m=T[k],W[k],M[k];a,b,c=(mid(w,i) for i in range(3))
    for x,y in(((t[:,0],m[:,0],m[:,2]),(w[:,0],a,c)),((m[:,0],t[:,1],m[:,1]),(a,w[:,1],b)),((m[:,2],m[:,1],t[:,2]),(c,b,w[:,2])),((m[:,0],m[:,1],m[:,2]),(a,b,c))):A.append(np.stack(x,1));B.append(np.stack(y,1))
    for i in range(3):
        k=(n==1)&long[:,i];t,w,m=np.roll(T[k],-i,1),np.roll(W[k],-i,1),M[k][:,i];a=mid(w,0);A+=[np.stack((t[:,0],m,t[:,2]),1),np.stack((m,t[:,1],t[:,2]),1)];B+=[np.stack((w[:,0],a,w[:,2]),1),np.stack((a,w[:,1],w[:,2]),1)]
        k=(n==2)&~long[:,i];t,w,m=np.roll(T[k],-i,1),np.roll(W[k],-i,1),np.roll(M[k],-i,1);b,c=mid(w,1),mid(w,2);A+=[np.stack((t[:,0],t[:,1],m[:,1]),1),np.stack((t[:,0],m[:,1],m[:,2]),1),np.stack((m[:,2],m[:,1],t[:,2]),1)];B+=[np.stack((w[:,0],w[:,1],b),1),np.stack((w[:,0],b,c),1),np.stack((c,b,w[:,2]),1)]
    T=np.concatenate(A);W=np.concatenate(B)
print('Q dense',len(v),len(T));np.savez('qipao_flower_dense.npz',v=v,ls=np.arange(len(T))*3,lt=np.full(len(T),3),lv=T.ravel(),uv=W.reshape(-1,2),comp=comp,n=N)
