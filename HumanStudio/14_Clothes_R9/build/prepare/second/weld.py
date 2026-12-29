"""Second package (2026-12-29): points that lie on each other become one, cardigan and blouse that touch are cut apart, low-poly cloth gets fine triangles. python weld.py ; reads *.npz of dump2.py, writes the same files"""
import numpy as np,cv2
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def weld(v,T,W,tol=2e-6):
    p=cKDTree(v).query_pairs(tol,output_type='ndarray');n,l=connected_components(coo_matrix((np.ones(len(p)),(p[:,0],p[:,1])),shape=(len(v),)*2));u,first=np.unique(l,return_index=True);T=l[T];ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]);return v[first],T[ok],W[ok],ok
def comps(n,T):
    c,l=connected_components(coo_matrix((np.ones(2*len(T)),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),shape=(n,)*2));s=np.bincount(l);r=np.empty(c,int);r[np.argsort(-s,kind='stable')]=np.arange(c);return r[l]
def finer(v,T,W,comp,L,rounds=14):
    fn=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]);N=np.zeros_like(v);[np.add.at(N,T[:,k],fn) for k in range(3)];N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    for _ in range(rounds):
        e=np.stack([np.sort(T[:,[k,(k+1)%3]],1) for k in range(3)],1);l=np.linalg.norm(v[e[:,:,0]]-v[e[:,:,1]],axis=2);key=e[:,:,0].astype(np.int64)*10**7+e[:,:,1];long=l>L
        if not long.any():break
        u,inv=np.unique(key[long],return_inverse=True);new=len(v)+np.arange(len(u));a,b=u//10**7,u%10**7;m=(v[a]+v[b])/2;q=lambda i:m-((m-v[i])*N[i]).sum(1,keepdims=True)*N[i];near=(N[a]*N[b]).sum(1,keepdims=True);m=np.where(near>.55,m+.70*((q(a)+q(b))/2-m),m);x=N[a]+N[b];N=np.r_[N,x/(np.linalg.norm(x,axis=1,keepdims=True)+1e-9)];v=np.r_[v,m];comp=np.r_[comp,comp[a]];M=np.full(key.shape,-1);M[long]=new[inv.ravel()];A=[];B=[]
        n=long.sum(1);k=n==0;A.append(T[k]);B.append(W[k]);mid=lambda w,i:(w[:,i]+w[:,(i+1)%3])/2
        k=n==3;t,w,m=T[k],W[k],M[k];a,b,c=(mid(w,i) for i in range(3))
        for x,y in(((t[:,0],m[:,0],m[:,2]),(w[:,0],a,c)),((m[:,0],t[:,1],m[:,1]),(a,w[:,1],b)),((m[:,2],m[:,1],t[:,2]),(c,b,w[:,2])),((m[:,0],m[:,1],m[:,2]),(a,b,c))):A.append(np.stack(x,1));B.append(np.stack(y,1))
        for i in range(3):
            k=(n==1)&long[:,i];t,w,m=np.roll(T[k],-i,1),np.roll(W[k],-i,1),M[k][:,i];a=mid(w,0);A+=[np.stack((t[:,0],m,t[:,2]),1),np.stack((m,t[:,1],t[:,2]),1)];B+=[np.stack((w[:,0],a,w[:,2]),1),np.stack((a,w[:,1],w[:,2]),1)]
            k=(n==2)&~long[:,i];t,w,m=np.roll(T[k],-i,1),np.roll(W[k],-i,1),np.roll(M[k],-i,1);b,c=mid(w,1),mid(w,2);A+=[np.stack((t[:,0],t[:,1],m[:,1]),1),np.stack((t[:,0],m[:,1],m[:,2]),1),np.stack((m[:,2],m[:,1],t[:,2]),1)];B+=[np.stack((w[:,0],w[:,1],b),1),np.stack((w[:,0],b,c),1),np.stack((c,b,w[:,2]),1)]
        T=np.concatenate(A);W=np.concatenate(B)
    return v,T,W,comp
if __name__=='__main__':
    for n in __import__('sys').argv[1:]:
        z=np.load(f'{n}.npz');v=z['v'].astype(float);T=z['lv'].reshape(-1,3);W=z['uv'].reshape(-1,3,2).astype(float);v,T,W,_=weld(v,T,W);comp=comps(len(v),T)
        if n=='gown':keep=comp[T[:,0]]<2;T,W=T[keep],W[keep];v,T,W,comp=finer(v,T,W,comp,.0052)
        if n=='bow':                                                        # one plane between the right cuff of the cardigan and the left cuff of the blouse
            c=v[T].mean(1)[:,0];side=c>-.1045;cross=(v[T][:,:,0].min(1)<-.1045)&(v[T][:,:,0].max(1)>-.1045)&(comp[T[:,0]]==0);T,W=T[~cross],W[~cross];comp=comps(len(v),T);print('Q cut faces',cross.sum())
        print('Q',n,len(v),len(T),[int((comp==k).sum()) for k in range(24)]);np.savez(f'{n}.npz',v=v.astype(np.float64),ls=np.arange(len(T))*3,lt=np.full(len(T),3),lv=T.ravel(),uv=W.reshape(-1,2),comp=comp)
        for k in('color','normal','metallic','roughness'):cv2.imwrite(f'{n}_{k}.png',cv2.imread(f'{n}_{k}.jpg',cv2.IMREAD_UNCHANGED),[cv2.IMWRITE_PNG_COMPRESSION,1])
        for k in range(5):q=v[comp==k];print('   ',k,q.min(0).round(3),q.max(0).round(3)) if len(q) else None
