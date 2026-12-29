"""Bring every high-poly piece from the unknown body of the outfit onto our figure (arms down). Smooth maps only, so all details stay."""
from base import *;from pieces import O
from scipy.interpolate import PchipInterpolator as PC
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
V0,J0,_=figure();LIMB=np.array([any(k in n for k in('Arm','Hand','Thumb','Index','Middle','Ring','Little')) for n in R.names]);ISARM=LIMB[R.bone[np.arange(len(V0)),R.weight.argmax(1)]]
_c={}
def her(arm):
    if arm not in _c:
        b,M=posed(V0,J0,apose(arm));_c[arm]=b,M,np.r_[b[~ISARM],HEAD[HEAD[:,2]<1.52]]
    return _c[arm]
def ext(p,z,leg=False,dz=.006,q=.0):
    s=p[np.abs(p[:,2]-z)<dz];x=np.abs(s[:,0]);return np.array([np.quantile(x,q) if leg else 0.,np.quantile(x,1-q),np.quantile(s[:,1],q),np.quantile(s[:,1],1-q)])
def stations(g,b,L,legs=1.):
    """L: (height on the garment, height on her, ease, overrides). None for the ease: keep the scale of the station before."""
    rows=[];last=None
    for s in L:
        gz,bz,e=s[:3];o=s[3] if len(s)>3 else {}
        if e is None:rows.append((gz,bz,*last));continue
        G=np.array(o['g']) if 'g' in o else ext(g,gz,gz<o.get('legs',0),q=o.get('q',0.));B=np.array(o['b']) if 'b' in o else ext(b,bz,'legs' in o and gz<o['legs']);B=B+(-e if 'legs' in o and gz<o['legs'] else 0,e,-e,e)
        ax=(B[1]-B[0])/(G[1]-G[0]);bx=B[0]-ax*G[0];ay=(B[3]-B[2])/(G[3]-G[2]);by=B[2]-ay*G[2];last=(ax,bx,ay,by);rows.append((gz,bz,*last))
    r=np.array(sorted(rows));f=[PC(r[:,0],r[:,i],extrapolate=True) for i in range(1,6)];lo,hi=r[0,0],r[-1,0]
    def go(p):
        z=p[:,2];c=np.clip(z,lo,hi);ax,bx,ay,by=(k(c) for k in f[1:]);s=np.tanh(p[:,0]/.012);k0,k1=(r[1,1]-r[0,1])/(r[1,0]-r[0,0]),(r[-1,1]-r[-2,1])/(r[-1,0]-r[-2,0]);Z=f[0](c)+np.where(z<lo,(z-lo)*k0,0)+np.where(z>hi,(z-hi)*k1,0);return np.stack([ax*p[:,0]+bx*s,ay*p[:,1]+by,Z],1)
    return go
def line(p,n=12,w=None,ax=None):
    m=p.mean(0)
    if ax is None:ax=np.linalg.svd(p[::7]-m,full_matrices=False)[2][0]
    ax=ax*(-1 if ax[2]>0 else 1);s=(p-m)@ax;k=np.linspace(s.min(),s.max(),n);d=k[1]-k[0];c=np.array([(p[np.abs(s-x)<d].max(0)+p[np.abs(s-x)<d].min(0))/2 if (np.abs(s-x)<d).any() else m+ax*x for x in k]);c[1:-1]=.25*c[:-2]+.5*c[1:-1]+.25*c[2:];return m,ax,k,c
def frame(d,up=(0,1.,0)):
    d=d/np.linalg.norm(d);x=np.cross(up,d);x/=np.linalg.norm(x);return np.stack([x,np.cross(d,x),d],1)
def limb(g,src,dst,ks,twist=0.):
    """Move along a limb: src and dst are lists of points on the middle line, ks the sideways scales at these points."""
    src,dst,ks=np.array(src,float),np.array(dst,float),np.array(ks,float).reshape(len(src),-1);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(src,axis=0),axis=1))];D=np.gradient(src,l,axis=0);E=np.gradient(dst,l,axis=0);best=np.full(len(g),1e9);t=np.zeros(len(g))
    for i in range(len(src)-1):
        a,b=src[i],src[i+1];u=((g-a)@(b-a))/((b-a)@(b-a));u=np.clip(u,-9 if i==0 else 0,9 if i==len(src)-2 else 1);d=np.linalg.norm(a+u[:,None]*(b-a)-g,axis=1);m=d<best-1e-9;best[m]=d[m];t[m]=(l[i]+u*(l[i+1]-l[i]))[m]
    c=np.clip(t,0,l[-1]);I=lambda A:np.stack([np.interp(c,l,A[:,i]) for i in range(A.shape[1])],1);p0=I(src)+(t-c)[:,None]*I(D);q0=I(dst)+(t-c)[:,None]*I(E)
    F=np.array([frame(d) for d in D]);H=np.array([frame(d) for d in E]);ca,sa=np.cos(np.radians(twist)),np.sin(np.radians(twist));H=H@np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]]);Fi=np.stack([np.stack([np.interp(c,l,F[:,i,j]) for j in range(3)],1) for i in range(3)],1);Hi=np.stack([np.stack([np.interp(c,l,H[:,i,j]) for j in range(3)],1) for i in range(3)],1);k=I(ks);k=np.c_[k,k,np.ones(len(k))][:,[0,min(1,ks.shape[1]-1) if ks.shape[1]>1 else 0,-1]]
    r=np.einsum('vji,vj->vi',Fi,g-p0);r[:,:2]*=k[:,:2];r[:,2]*=np.interp(c,l,np.linalg.norm(E,axis=1));return q0+np.einsum('vij,vj->vi',Hi,r)
def joints(arm,names):
    b,M,_=her(arm);out=[]
    for n in names:
        n,e=(n[:-1],1) if n.endswith('+') else (n,0);i=R.row[n];out.append(M[i,:,:3]@J0[e][i]+M[i,:,3])
    return np.array(out)
