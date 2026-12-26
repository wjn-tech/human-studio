from lm import *
from scipy import sparse as sp
from scipy.sparse.linalg import splu,factorized
from scipy.spatial import cKDTree
import time
L=np.load('lm.npy',allow_pickle=True).item();bt=np.load('attr.npz')['browtint'];T0=time.time()
R0=np.mean([face(f'face{k}') for k in (1,2,3,4)],0);R0=R0  # target: mean of the four approved faces
skin=np.isin(Rm,(0,7,8));Rs=RT[skin];rn=normals(R0,Rs)
# ---- landmarks on R9
lips=np.unique(H['F'][H['mat']==7][:,:4]);c=R0[lips].mean(0);vis=~np.isin(Rm,(4,));Rt=RT[vis];Rmm=Rm[vis];i,b=idmap(R0,Rt,c,.09);k=np.where(i>=0,Rmm[np.maximum(i,0)]==7,False);s=np.where(i>=0,Rmm[np.maximum(i,0)]==0,False);px,tr,bc=contour(k,i,b,s);q=(R0[Rt[tr]]*bc[...,None]).sum(1)
a,b_=np.argmin(q[:,0]),np.argmax(q[:,0]);up=q[q[:,2]>np.interp(q[:,0],[q[a,0],q[b_,0]],[q[a,2],q[b_,2]])];lo=q[q[:,2]<=np.interp(q[:,0],[q[a,0],q[b_,0]],[q[a,2],q[b_,2]])]
near=lambda pts,x:pts[np.argmin(abs(pts[:,0]-x))]
pk=up[up[:,0]>.002][np.argmax(up[up[:,0]>.002][:,2]),0];w=q[b_,0];lipR=np.array([q[a],near(up,-(pk+w)/2),near(up,-pk),near(up,0),near(up,pk),near(up,(pk+w)/2),q[b_],near(lo,.62*w),near(lo,.3*w),near(lo,0),near(lo,-.3*w),near(lo,-.62*w)])
lipI=[5708,5695,2081,0,4275,6200,6213,6346,6461,5518,5957,5841]
ob=[];oi=[]
for sgn,idxs in ((-1,[1719,1722,2199,1447,966]),(1,[3661,4390,3927,3924,2608][::1])):pass
mp=[1225,1888,1052,367,1719,1722,2199,1447,966,3661,4390,3927,3924,2608,3272,4088,3443,268,493,1914,2044,1401,3615,4240,4114,2734,2509,978,4527,4942,4857,1140,2075,1147,4269,3360]
br=[]
for sgn,idxs in ((-1,mp[17:22]),(1,mp[22:27])):
    k=(bt>.3)&(R0[:,0]*sgn>0)&(R0[:,1]<0.05);p=R0[k];ww=bt[k];x=np.abs(p[:,0]);lo_,hi_=np.quantile(x,[.03,.97]);xs=np.linspace(hi_,lo_,5) if sgn<0 else np.linspace(lo_,hi_,5)
    for xx,ii in zip(xs,idxs):
        g=np.exp(-((x-xx)/.004)**2)*ww;br.append((ii,(p*g[:,None]).sum(0)/g.sum()))
mid=R0[np.unique(Rs)];mid=mid[abs(mid[:,0])<.0025];nz=mid[(mid[:,2]<-.02)&(mid[:,2]>-.06)];tip=nz[np.argmin(nz[:,1])];print('tip',tip.round(4),'ICT tip',IN[4857].round(4),'mouth w',w,'brow',np.round([b[1] for b in br],3)[[0,4]].tolist())
lmI=[];lmR=[];lw=[]
def add(tri,bary,pos,wt):
    for t_,b__,p_ in zip(tri,bary,pos):lmI.append((t_,b__));lmR.append(p_);lw.append(wt)
for e in range(2):
    for h in range(2):
        a_=L['ei'][e][h];r_=L['er'][e][h];add(L['It'][a_[0]],a_[1],at(R0,L['Rt'],r_),6.)
for h in range(2):
    a_=L['li'][h];r_=L['lr'][h];add(L['It'][a_[0]],a_[1],at(R0,L['Rt'],r_),4.)
one=np.array([[1,0,0.]])
for ii,p in zip(lipI,lipR):add(np.array([[ii]*3]),one,[p],4.)
for ii,p in br:add(np.array([[ii]*3]),one,[p],1.2)
add(np.array([[4857]*3]),one,[tip],4.)
lt=np.array([a[0] for a in lmI]);lb=np.array([a[1] for a in lmI]);lR=np.array(lmR);lw=np.array(lw)
nv=13294+768;use=np.arange(nv)                    # face, head, mouth socket, eye sockets
fa=IT[(IT<11248).all(1)];Ld=sp.csr_matrix((lb.ravel(),(np.repeat(np.arange(len(lt)),3),lt.ravel())),shape=(len(lt),len(IN)))
def sim(A,Bb,w):
    w=w/w.sum();ca,cb=w@A,w@Bb;U,s_,V=np.linalg.svd(((Bb-cb)*w[:,None]).T@(A-ca));d=np.diag([1,1,np.sign(np.linalg.det(U@V))]);Q=U@d@V;s=(s_*np.diag(d)).sum()/(w@((A-ca)**2).sum(1));return s,Q,cb-s*Q@ca
tree=cKDTree(R0[np.unique(Rs)]);ru=np.unique(Rs)
# finer target sampling
tv=R0[Rs];cen=np.concatenate([tv.mean(1),R0[ru]]);cn=np.concatenate([np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]),rn[ru]]);cn/=np.linalg.norm(cn,axis=1,keepdims=True)+1e-20;tr2=cKDTree(cen)
front=np.arange(9409)
def corr(X,far=.012,ang=.5):
    n=normals(X,fa);d,j=tr2.query(X,k=12);ok=(n[:,None]*cn[j]).sum(-1)>ang;d=np.where(ok,d,9);k=d.argmin(1);j=j[np.arange(len(X)),k];d=d.min(1);off=((cen[j]-X)*cn[j]).sum(1);return j,cn[j],(d<far)&ok.any(1),off
x=np.zeros(100);V=IN.copy();s,Q,tt=sim(Ld@V,lR,lw)
for it in range(14):
    G=s*(IN+np.tensordot(x,II,(0,0)))@Q.T+tt;j,n,ok,off=corr(G[:11248],.02);ok[9409:]&=G[9409:11248,2]>-.09
    JI=s*II@Q.T;A1=(JI[:,:11248][:,ok]*n[ok]).sum(-1).T;b1=((cen[j]-G[:11248])*n)[ok].sum(1);A2=np.stack([(Ld@JI[k]) for k in range(100)],-1);b2=lR-Ld@G;w2=np.sqrt(lw)*6
    A=np.concatenate([A1,(A2*w2[:,None,None]).reshape(-1,100)]);bb=np.concatenate([b1,(b2*w2[:,None]).ravel()]);lam=2.5e-5*len(bb)*.02;dx=np.linalg.solve(A.T@A+lam*np.eye(100)*(.5 if it>6 else 3),A.T@bb-lam*(.5 if it>6 else 3)*x);x+=dx
    V=IN+np.tensordot(x,II,(0,0));cj=np.concatenate([V[:11248][ok],Ld@V]);co=np.concatenate([(s*V@Q.T+tt)[:11248][ok]+n[ok]*((cen[j]-(s*V@Q.T+tt)[:11248])*n)[ok].sum(1)[:,None],lR]);s,Q,tt=sim(cj,co,np.concatenate([np.ones(ok.sum()),lw*30]))
G=s*V@Q.T+tt;print('identity fit: scale',round(s,4),'|x| max',abs(x).max().round(2),'surface mm',(np.abs(corr(G[:11248])[3])[:9409].mean()*1e3).round(2),'landmarks mm',(np.linalg.norm(Ld@G-lR,axis=1).mean()*1e3).round(2),round(time.time()-T0,1),'s')
# ---- free registration with a smooth displacement
E=np.unique(np.sort(np.concatenate([IT[:,[0,1]],IT[:,[1,2]],IT[:,[2,0]]]),1),axis=0);E=E[(E<nv).all(1)]
# weld the sockets to the face through nearby twin points
tw=cKDTree(IN[:11248]);d,jj=tw.query(IN[11248:nv]);E=np.concatenate([E,np.c_[np.arange(11248,nv),jj][d<2e-4]])
le=np.maximum(np.linalg.norm(G[E[:,0]]-G[E[:,1]],axis=1),3e-4);we=np.minimum(.003/le,4)
W=sp.csr_matrix((np.r_[we,we],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv));Lp=sp.diags(np.asarray(W.sum(1)).ravel())-W;Lp=sp.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1e-9))@Lp;K2=Lp.T@Lp
X=G[:nv].copy();Ldn=Ld[:,:nv]
for it,(al,far) in enumerate([(60,.012),(60,.012),(20,.01),(20,.01),(6,.008),(6,.008),(2,.006),(2,.006),(1,.005),(1,.005),(.6,.004),(.6,.004)]):
    j,n,ok,off=corr(X[:11248],far);wd=np.zeros(11248);wd[ok]=1.;wd[9409:]*=.3
    # point to plane + a little point to point
    I3=[];rhs=[]
    M=sp.lil_matrix((1,1))
    rows=np.arange(11248);Dn=[sp.csr_matrix((np.sqrt(wd)*n[:,a],(rows,rows)),shape=(11248,nv)) for a in range(3)];Dn=sp.hstack(Dn);bn=np.sqrt(wd)*(cen[j]*n).sum(1);p2p=.05
    DD=sp.block_diag([sp.csr_matrix((np.sqrt(wd*p2p),(rows,rows)),shape=(11248,nv))]*3);bp_=(np.sqrt(wd*p2p)[:,None]*cen[j]).T.ravel()
    LL=sp.block_diag([sp.diags(np.sqrt(lw*3))@Ldn]*3);bl=(np.sqrt(lw*3)[:,None]*lR).T.ravel()
    A=Dn.T@Dn+DD.T@DD+LL.T@LL+sp.block_diag([K2*al]*3)+sp.eye(3*nv)*1e-6;r=Dn.T@bn+DD.T@bp_+LL.T@bl+np.concatenate([al*(K2@G[:nv,a]) for a in range(3)])+1e-6*G[:nv].T.ravel()
    X=splu(A.tocsc()).solve(r).reshape(3,-1).T
print('free fit: surface mm',(np.abs(corr(X[:11248])[3])[:9409].mean()*1e3).round(3),'landmarks mm',(np.linalg.norm(Ldn@X-lR,axis=1).mean()*1e3).round(2),round(time.time()-T0,1),'s')
G2=G.copy();G2[:nv]=X;np.savez('reg.npz',X=G2,s=s,Q=Q,tt=tt,x=x,R0=R0)
c=(0,0,-.035);mI=np.array([0,0,6,0,6,5,1,4])[Ig];sz=(520,520)
cv2.imwrite('reg.jpg',grid([show(R0,RT,Rm,v,c,.24,sz) for v in ('front','three','side')]+[show(G,IT,mI,v,c,.24,sz) for v in ('front','three','side')]+[show(G2,IT,mI,v,c,.24,sz) for v in ('front','three','side')],3))
