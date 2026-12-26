"""Catmull-Clark as one sparse matrix, for the preview"""
import numpy as np
from scipy import sparse as sp
def step(F,n):
    k=F.shape[1];cnt=(F>=0).sum(1);m=len(F);r=np.repeat(np.arange(m),k);c=F.ravel();ok=c>=0;Fp=sp.csr_matrix((1/cnt[r[ok]],(r[ok],c[ok])),shape=(m,n))
    a=F;b=np.stack([np.where((np.arange(m)*0+i+1<cnt),F[np.arange(m),min(i+1,k-1)],F[:,0]) for i in range(k)],1);e=np.stack([a,b],-1).reshape(-1,2);fi=np.repeat(np.arange(m),k);ok=a.ravel()>=0;e,fi=np.sort(e[ok],1),fi[ok]
    E,inv,ec=np.unique(e,axis=0,return_inverse=True,return_counts=True);inv=inv.ravel();ne=len(E);bd=ec==1
    Ev=sp.csr_matrix((np.full(2*ne,.5),(np.r_[np.arange(ne)]*1 if False else np.tile(np.arange(ne),2),E.T.ravel())),shape=(ne,n));Ef=sp.csr_matrix((1/ec[inv],(inv,fi)),shape=(ne,m))@Fp
    Ep=sp.diags(np.where(bd,1.,.5))@Ev+sp.diags(np.where(bd,0.,.5))@Ef
    vf=np.bincount(c[c>=0],minlength=n).astype(float);VF=sp.csr_matrix((np.ones((c>=0).sum()),(c[c>=0],r[c>=0])),shape=(n,m));N=np.maximum(vf,1);Vf=sp.diags(1/N)@VF@Fp
    VE=sp.csr_matrix((np.ones(2*ne),(E.T.ravel(),np.tile(np.arange(ne),2))),shape=(n,ne));Ve=sp.diags(1/np.maximum(np.asarray(VE.sum(1)).ravel(),1))@VE@Ev
    bv=np.zeros(n,bool);bv[E[bd].ravel()]=1;BE=sp.csr_matrix((np.ones(2*bd.sum()),(E[bd].T.ravel(),np.tile(np.arange(bd.sum()),2))),shape=(n,bd.sum()));Vb=.5*sp.eye(n)+sp.diags(.5/np.maximum(np.asarray(BE.sum(1)).ravel(),1))@BE@Ev[np.flatnonzero(bd)]
    Vp=sp.diags(np.where(bv|(vf==0),0,1/N))@(Vf+2*Ve)+sp.diags(np.where(bv|(vf==0),0,(N-3)/N));Vp=Vp+sp.diags(np.where(bv&(vf>0),1.,0))@Vb+sp.diags((vf==0).astype(float))
    M=sp.vstack([Vp,Ep,Fp]).tocsr();ei=np.full(m*k,-1);ei[np.flatnonzero(ok)]=inv;ei=ei.reshape(m,k);Q=[]
    for i in range(k):
        g=np.flatnonzero(cnt>i);pv=np.where(i>0,ei[g,i-1],ei[g,cnt[g]-1]);Q.append(np.c_[F[g,i],n+ei[g,i],n+ne+g,n+pv]+0);
    return M,np.concatenate(Q),np.concatenate([np.flatnonzero(cnt>i) for i in range(k)])
def build(F,n,levels=2):
    M=sp.eye(n).tocsr();src=np.arange(len(F));G=F
    for _ in range(levels):S,G,s=step(G,M.shape[0]);M=S@M;src=src[s]
    return M,G,src
