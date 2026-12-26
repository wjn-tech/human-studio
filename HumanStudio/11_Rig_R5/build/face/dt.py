"""Deformation transfer: movement of the scan head, triangle by triangle, onto the registered head."""
from lm import *
from scipy import sparse as sp
from scipy.sparse.linalg import splu
Rg=np.load('reg.npz');X=Rg['X'];Q=Rg['Q'];s=float(Rg['s']);nv=14062
T=IT[(IT<nv).all(1)]
def frame(v):
    a,b,c=v[T[:,0]],v[T[:,1]],v[T[:,2]];n=np.cross(b-a,c-a);l=np.linalg.norm(n,axis=1,keepdims=True);n=n/np.sqrt(np.maximum(l,1e-14));return np.stack([b-a,c-a,n],-1)
A0=frame(IN);Ai=np.linalg.inv(A0+1e-12*np.eye(3));Ax=frame(X);Axi=np.linalg.pinv(Ax[:,:,:2])           # 2x3: gradient operator in the plane of the target triangle
area=np.linalg.norm(np.cross(Ax[:,:,0],Ax[:,:,1]),axis=1);area=np.clip(area,1e-9,None);m=len(T);w=np.sqrt(area/area.mean())
# gradient of the unknown positions on triangle t: [x1-x0,x2-x0] @ Axi  -> 3x3 ; rows for column k
C=np.empty((m,3,3));C[:,1,:]=Axi[:,0,:];C[:,2,:]=Axi[:,1,:];C[:,0,:]=-Axi[:,0,:]-Axi[:,1,:]
rows=np.repeat(np.arange(3*m),3);cols=np.repeat(T[:,None,:],3,1).ravel();val=(C.transpose(0,2,1)*w[:,None,None]).ravel();Gx=sp.csr_matrix((val,(rows,cols)),shape=(3*m,nv))
# twin points at the borders of the parts stay together
from scipy.spatial import cKDTree
d,j=cKDTree(IN[:11248]).query(IN[11248:nv]);tw=np.flatnonzero(d<2e-4);Tw=sp.csr_matrix((np.r_[np.ones(len(tw)),-np.ones(len(tw))],(np.r_[np.arange(len(tw))]*1 if False else np.r_[np.arange(len(tw)),np.arange(len(tw))],np.r_[11248+tw,j[tw]])),shape=(len(tw),nv));tg=Tw@X[:nv]
E={k:v[:nv] for k,v in IE.items()}
wn=w[:,None,None]
def transfer(delta,extra=(),fix=1e-5):
    """delta on the scan head (metres, its own frame) -> positions on the registered head"""
    S=frame(IN+np.r_[delta,np.zeros((len(IN)-nv,3))])@Ai;S=Q@S@Q.T;rhs=((S@(Gx0))*1.).transpose(0,2,1)          # columns of the gradient
    r=(rhs*wn).reshape(-1,3);mv=np.linalg.norm(delta,axis=1);a=np.where(mv<fix,3.,1e-4);J=sp.diags(a)
    M=Gx.T@Gx+Tw.T@Tw*100+J;b=Gx.T@r+Tw.T@tg*100+J@X[:nv]
    for K,p,wt in extra:M=M+K.T@K*wt;b=b+K.T@p*wt
    return splu(M.tocsc()).solve(b)
Gx0=np.einsum('tij,tjk->tik',Ax[:,:,:2],Axi)    # projector onto the plane of the target triangle: only the in-plane part of S is used
if __name__=='__main__':
    import time;t0=time.time();chk=transfer(np.zeros((nv,3)));print('rest error mm',np.abs(chk-X[:nv]).max()*1e3,time.time()-t0)
    LR=lambda a,x=1.:E[a+'_L']*x+E[a+'_R']*x
    c=(0,0,-.035);mI=np.array([0,0,6,0,6,5,1,4])[Ig];ims=[]
    ex=[('smile',LR('mouthSmile')),('smile+cheek+squint',LR('mouthSmile')+LR('cheekSquint')+LR('eyeSquint',.5)),('jaw .5',E['jawOpen']*.5),('blink',LR('eyeBlink')),('pucker',E['mouthPucker']),('funnel+jaw',E['mouthFunnel']+.25*E['jawOpen']),('browUp',LR('browInnerUp')+LR('browOuterUp')),('browDown',LR('browDown')),('sneer',LR('noseSneer')),('frown',LR('mouthFrown'))]
    for n,dl in ex:
        Y=X.copy();Y[:nv]=transfer(dl);ims.append(text(show(Y,IT,mI,'front',c,.21,(420,420)),n))
    cv2.imwrite('dt.jpg',grid(ims,5));print(time.time()-t0)
