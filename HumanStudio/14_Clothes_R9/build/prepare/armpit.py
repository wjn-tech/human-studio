"""The coat of the original has its sleeves grown together with its sides below the armpit. Where that is, and what takes its place."""
from warp import *
def arm(p,s):
    """(outwards from the middle line of the arm, distance from it, place along it: 0 shoulder, 1 elbow, 2 wrist)"""
    S='Left' if s>0 else 'Right';J=joints(13,[S+'UpperArm',S+'LowerArm',S+'Hand']);best=np.full(len(p),9.);u=np.zeros(len(p));k=np.zeros(len(p))
    for i in(0,1):
        a,b=J[i],J[i+1];d=b-a;w=np.clip(((p-a)@d)/(d@d),0,1);q=a+w[:,None]*d;r=np.linalg.norm(p-q,axis=1);o=np.array([s,0,0])-d*(d[0]*s)/(d@d);o/=np.linalg.norm(o);m=r<best;best[m]=r[m];u[m]=((p-q)@o)[m];k[m]=(i+w)[m]
    return u,best,k
def grown(c):
    out=np.zeros(len(c),bool)
    for s in(1,-1):
        m=c[:,0]*s>0;u,r,k=arm(c[m],s);z=c[m,2];up=(z>1.115)&(z<1.29)&(u<-.012)&(r<.084)&(k>.05);low=(z<=1.13)&(z>.98)&(u<-.01)&(r>.053)&(r<.088);out[m]=up|low
    return out
def patch_skin(s):
    """A gusset below the arm from her own skin: it closes the gap between sleeve and side wall when the arm goes up, otherwise it is hidden."""
    b,M,_=her(13);n=normals(b,TRI);e=np.unique(np.sort(np.concatenate([TRI[:,[0,1]],TRI[:,[1,2]],TRI[:,[2,0]]]),1),axis=0);D=np.bincount(e.ravel(),minlength=len(b))[:,None]
    sm=lambda a:.4*a+.6*np.stack([np.bincount(e[:,0],a[e[:,1],i],len(a))+np.bincount(e[:,1],a[e[:,0],i],len(a)) for i in range(3)],1)/D
    for _ in range(25):n=sm(n)
    n/=np.linalg.norm(n,axis=1,keepdims=True);u,r,k=arm(b,s);x=b[:,0]*s;A=ISARM;inner=A&(k>.02)&(k<.52)&(u<np.where(k<.25,.020,.004));side=~A&(b[:,2]>1.19)&(b[:,2]<1.355)&(x>.060)&(b[:,1]>np.where(x>.125,-.150,-.105))&(b[:,1]<.125)&(r<.19);pick=(inner|side)&(x>0);f=TRI[pick[TRI].all(1)];p=b+n*.0072
    for _ in range(3):p=sm(p)
    i=np.unique(f);return p[i],np.searchsorted(i,f),A[i]
