"""Face 2 metal: nose plate and cheek strips as real, thin geometry lying on the skin (+ mirrored)"""
from r8core import *;from skinmap8 import PLATE,STRIP
from scipy.spatial import Delaunay
def build():
    k='SilverShort';Z=Zs['Face2'];v=Z['v'].astype(float);B=BVHTree.FromPolygons(v.tolist(),L.ST.tolist());p=Z['p90'];R9=Ro.from_rotvec(p[:3]).as_matrix()
    # heights read off the side view
    def zz(y,x_=150):
        q=(tgt((x_,y))[0]-p[4:6])/np.exp(p[3]);h=B.ray_cast(Vector(R9.T@np.array([-120,-0.,q[1]])+np.array([0,0,0])),Vector(R9.T@np.array([1.,0,0])));return (R9.T@np.array([q[0],0,q[1]]))[2]
    H=[(0,322),(3.5,322),(4.1,358),(6.2,398),(9.4,424),(8.6,436),(5.6,414),(2.6,397),(0,391)];P=np.array([[x,zz(y,{322:180,358:170,398:190,424:216,436:205,414:180,397:140,391:125}[y])] for x,y in H]);P=T8.dens8(P,60) if hasattr(T8,'dens8') else P
    out=np.vstack([P,(P*[-1,1])[::-1][1:-1]]);
    import cv2
    s=40;off=out.min(0)-2;im=np.zeros((int((np.ptp(out[:,1])+4)*s),int((np.ptp(out[:,0])+4)*s)),np.uint8);cv2.fillPoly(im,[np.int32((out-off)*s)],1);dt=cv2.distanceTransform(im,cv2.DIST_L2,5)/s
    # dense outline + inner grid
    ed=np.vstack([np.linspace(a,b,max(2,int(np.linalg.norm(b-a)/.45)),endpoint=False) for a,b in zip(out,np.roll(out,-1,0))]);g=np.stack(np.meshgrid(np.arange(-11,11.01,.55),np.arange(out[:,1].min(),out[:,1].max(),.55)),-1).reshape(-1,2);gi=((g-off)*s).astype(int);gd=np.array([dt[j,i] if 0<=j<dt.shape[0] and 0<=i<dt.shape[1] else 0 for i,j in gi]);Q=np.vstack([ed,g[gd>.3]]);d=np.r_[np.zeros(len(ed)),gd[gd>.3]];T=Delaunay(Q).simplices;c=Q[T].mean(1);ci=((c-off)*s).astype(int);T=T[[im[j,i]>0 if 0<=j<im.shape[0] and 0<=i<im.shape[1] else False for i,j in ci]]
    X=[]
    for (x,z),e in zip(Q,d):
        h=B.ray_cast(Vector((x,-150,z)),Vector((0,1,0)));n_=np.array(h[1]);n_*=np.sign(-n_[1]+1e-9);X.append(np.array(h[0])+n_*(.05+.95*np.clip(e/.55,0,1)**.6))
    X=np.array(X);u,w=X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]];fl=np.cross(u,w)[:,1]>0;T[fl]=T[fl][:,::-1];V=[X];F=[T];o=len(X)
    p=Z['p45'];R4_=Ro.from_rotvec(p[:3]).as_matrix()
    for S_ in STRIP[45]:
        C=(tgt(T8.dense(np.array(S_,float) if len(S_)>2 else np.linspace(S_[0],S_[1],3),6.) if len(S_)<3 else np.vstack([np.linspace(a,b,max(2,int(np.linalg.norm(np.subtract(b,a))/6)),endpoint=False) for a,b in zip(S_[:-1],S_[1:])]+[np.array(S_[-1])[None]]))-p[4:6])/np.exp(p[3]);X=[];N_=[]
        for c in C:
            h=B.ray_cast(Vector(R4_.T@np.array([c[0],-300,c[1]])),Vector(R4_.T@np.array([0,1.,0])));X.append(np.array(h[0]));N_.append(np.array(h[1]))
        X=np.array(X);N_=np.array(N_);N_*=np.sign((N_@(R4_.T@np.array([0,-1.,0]))))[:,None];tg_=np.gradient(X,axis=0);tg_/=np.linalg.norm(tg_,axis=1)[:,None];sd=np.cross(tg_,N_);sd/=np.linalg.norm(sd,axis=1)[:,None];pr=[(-.62,-.15),(-.55,.30),(-.25,.52),(.25,.52),(.55,.30),(.62,-.15)]
        for m in(1,-1):
            W_=np.stack([X+sd*a+N_*b for a,b in pr],1).reshape(-1,3)*[m,1,1];n_=len(X);q=[];nn=len(pr)
            for i in range(n_-1):
                for j in range(nn-1):a=i*nn+j;q+=[[a,a+1,a+nn],[a+1,a+nn+1,a+nn]]
            for e in(0,(n_-1)*nn):q+=[[e,e+j,e+j+1] for j in range(1,nn-1)]
            V.append(W_);F.append(np.array(q)+o);o+=len(W_)
    return np.vstack(V),np.vstack(F)
if __name__=='__main__':
    V,F=build();print(V.shape,F.shape,V.min(0).round(1),V.max(0).round(1))
