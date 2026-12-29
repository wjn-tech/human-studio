"""Elastic fit: every low-poly piece moves as evenly as possible until it lies outside the skin and outside the layers below. python conform.py outfit"""
from warp import *;import sys
from scipy.spatial import cKDTree
from scipy.sparse import diags,identity
from scipy.sparse.linalg import splu
# near: least distance to the skin, snug: (height from, to, largest distance) where the piece has to lie on, over: what lies below, soft: evenness of the movement
C={'knit':{'dress':dict(near=.004,snug=[(1.36,1.46,.010),(1.02,1.30,.012)])},
'casual':{'jeans':dict(near=.004,snug=[(.88,1.06,.010)]),'shirt':dict(near=.005,snug=[(1.36,1.46,.007)],over=['jeans']),'shoe_L':dict(keep=1),'shoe_R':dict(keep=1)},
'coat':{'coat':dict(near=.013,hull=1)},
'qipao_armor':{'dress':dict(near=.004,snug=[(1.05,1.40,.012)],hull=1),'glove_L':dict(near=.002),'glove_R':dict(near=.002),'boot_L':dict(near=.003,above=.095),'boot_R':dict(near=.003,above=.095),'shoulder_L':dict(near=.005,snug=[(1.1,1.5,.014)],arm=1),'shoulder_R':dict(near=.005,snug=[(1.1,1.5,.014)],arm=1),'pouch_L':dict(near=.012),'pouch_R':dict(near=.012)},
'qipao_flower':{'dress':dict(near=.004,snug=[(1.02,1.50,.010)],hull=1),'sleeve_L':dict(near=.004),'sleeve_R':dict(near=.004),'tassel_L':dict(near=.004,over=['dress']),'tassel_R':dict(near=.004,over=['dress']),'cord_a':dict(near=.003,over=['dress']),'cord_b':dict(near=.003,over=['dress']),'cord_c':dict(near=.003,over=['dress']),'cord_d':dict(near=.003,over=['dress'])},
'rogue':{'trousers':dict(near=.004,snug=[(.88,1.04,.012)]),'corset':dict(near=.005,snug=[(1.02,1.34,.010)],over=['trousers']),'boot_L':dict(near=.004,above=.088),'boot_R':dict(near=.004,above=.088),'arm_L':dict(near=.003),'arm_R':dict(near=.003),'pauldron_L':dict(near=.006),'pauldron_R':dict(near=.006),'hood':dict(near=.008,over=['pauldron_L','pauldron_R','corset']),'cape_side':dict(near=.012,over=['trousers']),'mask':dict(near=.003)}}
def tris(F):F=np.asarray(F);q=F[F[:,3]>=0] if F.shape[1]>3 else F[:0];return np.r_[F[:,:3],q[:,[0,2,3]]] if len(q) else F[:,:3]
def dense_points(v,t,step=.006):
    """The surface as points with directions, so that nothing slips between the corners."""
    n=normals(v,t);P=[v];N=[n]
    for w in((1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)):P.append(sum(k*v[t[:,i]] for i,k in enumerate(w)));N.append(sum(k*n[t[:,i]] for i,k in enumerate(w)))
    P,N=np.concatenate(P),np.concatenate(N);return P,N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
class Under:
    def __init__(s,parts):s.P=np.concatenate([p for p,_ in parts]);s.N=np.concatenate([n for _,n in parts]);s.t=cKDTree(s.P)
    def __call__(s,x,k=6):
        """Signed distance and direction, even over a few neighbours."""
        d,i=s.t.query(x,k=k);w=1/(d+2e-3)**2;w/=w.sum(1,keepdims=True);n=np.einsum('vk,vka->va',w,s.N[i]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);p=np.einsum('vk,vka->va',w,s.P[i]);return ((x-p)*n).sum(1),n,d[:,0]
def hull(b,top=.87,step=.007):
    """Both legs wrapped together, slice by slice: what a skirt or a coat lies on."""
    from scipy.spatial import ConvexHull
    P,N=[],[]
    for z in np.arange(.03,top,step):
        q=b[np.abs(b[:,2]-z)<step*.8][:,:2]
        if len(q)<8:continue
        h=q[ConvexHull(q).vertices];e=np.roll(h,-1,0)-h;l=np.linalg.norm(e,axis=1)
        for a,d,m in zip(h,e,l):
            k=np.arange(0,m,.007);P.append(np.c_[a+k[:,None]*d/m,np.full(len(k),z)]);N.append(np.tile((d[1]/m,-d[0]/m,0),(len(k),1)))
    return np.concatenate(P),np.concatenate(N)
def outside(v,t):
    """The skin of the head that can be seen, without the inside of the mouth."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    n=normals(v,t);k=np.zeros(len(v),bool);k[np.unique(t)]=True;hit=RayMeshIntersector(trimesh.Trimesh(v,t,process=False)).intersects_any(v+n*4e-4,n+1e-6);return v[k&~hit],n[k&~hit]
def rigid(v,near):
    """The mask is moved straight back until it touches the face; the place with the smallest gap wins."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    r=RayMeshIntersector(trimesh.Trimesh(HEAD,HTRI,process=False));c=v.mean(0);best=(9,)
    for k in(.96,1.,1.05,1.1,1.15,1.2):
        for z in np.arange(-.03,.021,.005):
            for a in(-12,-6,0,6):
                w=np.radians(a);R_=np.array([[1,0,0],[0,np.cos(w),-np.sin(w)],[0,np.sin(w),np.cos(w)]]);x=((v-c)*k)@R_.T+c+(-c[0],0,z);o=x.copy();o[:,1]=-.30;l,i,_=r.intersects_location(o,np.tile((0,1.,0),(len(o),1)),multiple_hits=False);g=l[:,1]-x[i,1];sh=np.quantile(g,.01)-near;gap=g-sh;e=np.mean(np.minimum(gap,.03))+(len(o)-len(i))*2e-5
                if e<best[0]:best=(e,x+(0,sh,0),(k,z,a),np.quantile(gap,[.1,.5,.9]))
    print('Q mask',best[2],best[3]);return best[1]
def lap(n,F):
    F=np.asarray(F);e=np.concatenate([np.stack([F[:,k],F[:,(k+1)%4]],1) for k in range(4)]) if F.shape[1]==4 else np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]])
    if (F<0).any():
        e=[];
        for q in F.tolist():
            q=[a for a in q if a>=0];e+=[(q[k-1],q[k]) for k in range(len(q))]
        e=np.array(e)
    e=np.unique(np.sort(e,1),axis=0);W=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr();return diags(np.asarray(W.sum(1)).ravel())-W,e
class Lattice:
    """Points of a 30 mm grid around the piece; the movement lives there, so layers that lie on each other move together."""
    def __init__(s,v,h=.030):
        lo=v.min(0)-h*1.5;q=(v-lo)/h;i=np.floor(q).astype(int);f=q-i;dim=i.max(0)+3;key=lambda a:(a[:,2]*dim[1]+a[:,1])*dim[0]+a[:,0];R_,C_,V_=[],[],[]
        for c in np.ndindex(2,2,2):R_.append(np.arange(len(v)));C_.append(key(i+c));V_.append(np.prod([np.where(c[k],f[:,k],1-f[:,k]) for k in range(3)],0))
        C_=np.concatenate(C_);u=np.unique(C_);pos=np.stack([u%dim[0],u//dim[0]%dim[1],u//dim[0]//dim[1]],1);s.n=len(u);s.B=coo_matrix((np.concatenate(V_),(np.concatenate(R_),np.searchsorted(u,C_))),shape=(len(v),s.n)).tocsr();E_=[]
        for d in((1,0,0),(0,1,0),(0,0,1)):k=key(pos+d);j=np.minimum(np.searchsorted(u,k),len(u)-1);m=(u[j]==k)&((pos+d)<dim).all(1);E_.append(np.stack([np.flatnonzero(m),j[m]],1))
        e=np.concatenate(E_);W=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(s.n,)*2).tocsr();s.L=diags(np.asarray(W.sum(1)).ravel())-W
def fit(v,F,under,near,snug=(),turns=16,above=-1.,deep=.045,last=6):
    """Displacement as even as possible (second differences), pushed where the piece is too near, pulled where it has to lie on."""
    G=Lattice(v);A=(G.L.T@G.L+G.L*.02).tocsc();x=v.copy()
    for r in range(turns):
        s,n,d=under(x);need=np.where((d<.07)&(s>-deep)&(x[:,2]>above),np.maximum(near-s,0),0.);c=need
        for lo,hi,most in snug:
            k=(v[:,2]>lo)&(v[:,2]<hi)&(d<.05);c=np.where(k&(s>most),most-s,c)
        w=np.where(need>0,1.,np.where(c<0,.05,.0015));a=1.6*.66**r+.003;D=diags(w);u=G.B@splu((a*A+G.B.T@D@G.B+identity(G.n)*1e-6).tocsc()).solve(G.B.T@((w*c)[:,None]*n*1.06));x+=u
    L,_=lap(len(v),F);W=-L+diags(L.diagonal());W=diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1))@W
    for _ in range(last):
        s,n,d=under(x);p=np.where((d<.07)&(s>-deep)&(x[:,2]>above),np.maximum(near*.8-s,0),0.)[:,None]*n;x+=np.where(np.abs(p).sum(1,keepdims=True)>0,p,.5*(W@p))
    return x
def coat(v,F,lab,skin,wrap):
    """The coat without its sleeves first, then each sleeve for itself: at the shoulder it goes along with the coat, further down it only keeps away from the arm."""
    from armpit import arm
    P,N=skin;far=np.zeros(len(P),bool)
    for s in(1,-1):q,r,k=arm(P,s);far|=(P[:,0]*s>0)&(k>.34)&(r<.058)
    m=lab<=0;at=np.full(len(v),-1);at[m]=np.arange(m.sum());f=F[m[F[:,:3]].all(1)];g=np.where(f<0,-1,at[f]);x=v.copy();x[m]=fit(v[m],g,Under([(P[~far],N[~far]),wrap]),.013);d=x-v;top=np.flatnonzero(lab==-1);t=cKDTree(v[top])
    for s,c in((1,1),(-1,2)):
        m=lab==c;q,r,k=arm(v[m],s);l,i=t.query(v[m],k=12);w=1/(l+.01)**2;w/=w.sum(1,keepdims=True);h=1-np.clip((k-.25)/.6,0,1);h=h*h*(3-2*h);y=v[m]+np.einsum('ij,ija->ia',w,d[top[i]])*h[:,None];at[:]=-1;at[m]=np.arange(m.sum());f=F[m[F[:,:3]].all(1)];u=(P[:,0]*s>0)&far;x[m]=fit(y,np.where(f<0,-1,at[f]),Under([(P[u],N[u])]),.006,turns=0,deep=.012,last=12)
    print('Q sleeves moved mm',np.quantile(np.linalg.norm((x-v)[lab>0],axis=1)*1e3,[.5,.95,1]).round(1));return x
if __name__=='__main__':
    n=sys.argv[1];z=np.load(n+'_low.npz');b,M,_=her(O[n]['arm']);skin=dense_points(b,TRI);m=B0['mat'];
    hq=np.load('/home/claude/w/body0.npz');hp=dense_points(HEAD,HTRI[np.isin(HTRI,np.flatnonzero(HEAD[:,2]>0)).all(1)]);out={};done={}
    for p,c in C[n].items():
        F=z[p+'.f'];v=z[p+'.v'];u=Under(([skin,hp] if not c.get('arm') else [tuple(a[np.abs(skin[0][:,0])>.150] for a in skin)])+[done[q] for q in c.get('over',())]+([hull(b[~ISARM])] if c.get('hull') else []))
        x=v.copy() if c.get('keep') else coat(v,F,z[p+'.lab'],skin,hull(b[~ISARM])) if p=='coat' else fit(v,F,u,c['near'],c.get('snug',()),above=c.get('above',-1.));s,_,d=u(x);print('Q',n,p,'moved mm',np.percentile(np.linalg.norm(x-v,axis=1)*1e3,[50,95,100]).round(1),'under %.2f%%'%(100*(s[d<.05]<0).mean() if (d<.05).any() else 0),'least mm',round(s[d<.05].min()*1e3,1) if (d<.05).any() else '');out[p+'.x']=x;t=tris(F);k=dense_points(x,t);done[p]=k
    np.savez(n+'_x.npz',**out)
