"""The original coat has its sleeves grown together with its sides. This makes both whole again: a sleeve is a tube, the side of the coat a wall. Both are measured by rays from the middle outwards, where the original is good its surface is taken, folds included,
where it is grown together or torn the measure runs on evenly, but never into her skin."""
from warp import *
import trimesh
from scipy.sparse import diags,identity
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree as cKDTree_
K0,K1=.06,1.62                                                               # the tube, 0 shoulder 1 elbow 2 wrist. It is made wide enough for her arm, folds stay, both ends slip below the shoulder and the cuff
def axis(s,n=400):
    S='Left' if s>0 else 'Right';J=joints(13,[S+'UpperArm',S+'LowerArm',S+'Hand']);k=np.linspace(-.1,2.1,n);p=np.where((k<1)[:,None],J[0]+k[:,None]*(J[1]-J[0]),J[1]+(k-1)[:,None]*(J[2]-J[1]))
    for _ in range(1200):p[1:-1]=.25*p[:-2]+.5*p[1:-1]+.25*p[2:]
    d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);o=np.array([s,0,0.])-d*(d[:,:1]*s);o/=np.linalg.norm(o,axis=1,keepdims=True);return k,p,o,np.cross(d,o)*s
def rays(mesh,o,d,ok,pick='far'):
    """Outermost (or first) hit of every ray among the faces that count."""
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    loc,ray,tri=RayMeshIntersector(mesh).intersects_location(o,d,multiple_hits=True);r=((loc-o[ray])*d[ray]).sum(1);g=ok(loc,tri,r,ray);r,ray=r[g],ray[g];out=np.full(len(o),np.nan);i=np.argsort(r if pick=='far' else -r,kind='stable');out[ray[i]]=r[i];return out
def even(R,W,low,ring,keep=60.):
    """R measured with weight W on a grid, everything else as smooth as possible, not below `low`. ring: the second direction is a circle."""
    a,b=R.shape;n=a*b;I=np.arange(n).reshape(a,b);E=[np.stack([I[:-1].ravel(),I[1:].ravel()],1),np.stack([(I if ring else I[:,:-1]).ravel(),(np.roll(I,-1,1) if ring else I[:,1:]).ravel()],1)];e=np.concatenate(E);A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr();L=diags(np.asarray(A.sum(1)).ravel())-A;Q=(L.T@L+.02*L).tocsc();w=W.ravel()*keep;r=np.nan_to_num(R).ravel();lo=low.ravel();p=np.zeros(n)
    for _ in range(12):
        x=splu((Q+diags(w+p)+identity(n)*1e-9).tocsc()).solve(w*r+p*lo);new=np.where(x<lo-1e-5,keep*3,0.)
        if ((new>0)&(p==0)).sum()==0:break
        p=np.maximum(p,new)
    return np.maximum(x,lo).reshape(a,b)
def calm(ok,n,ring):
    """Trust fades towards the border of the good places."""
    from scipy.ndimage import binary_erosion,uniform_filter
    m=np.pad(ok,((0,0),(n+2,n+2)),mode='wrap' if ring else 'edge');m=np.pad(m,((n+2,n+2),(0,0)),mode='edge');e=binary_erosion(m,iterations=n);f=uniform_filter(e.astype(float),3)*e;return f[n+2:-n-2,n+2:-n-2]
def grid_faces(a,b,ring,flip):
    I=np.arange(a*b).reshape(a,b);J=np.roll(I,-1,1) if ring else I[:,1:];I_=I if ring else I[:,:-1];p,q,r,s=I_[:-1].ravel(),J[:-1].ravel(),J[1:].ravel(),I_[1:].ravel();f=np.r_[np.c_[p,q,r],np.c_[p,r,s]];return f[:,::-1] if flip else f
def make():
    z=np.load('coat_fit.npz');v,t,w=z['coat.q'],z['coat.t'],z['coat.w'];N=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-15;fw=w[t].mean(1);mesh=trimesh.Trimesh(v,t,process=False);b,_,_=her(13);arm_f=ISARM[TRI].all(1);skin_a=trimesh.Trimesh(b,TRI[arm_f],process=False);skin_t=trimesh.Trimesh(b,TRI[~ISARM[TRI].any(1)],process=False);from armpit import grown,arm;bad=grown(v[t].mean(1));out={}
    for s,S in((1,'L'),(-1,'R')):
        k,p,o,c=axis(s);use=(k>=K0-.03)&(k<=K1+.03);ks=np.arange(K0,K1+1e-9,.022);th=np.linspace(0,2*np.pi,72,endpoint=False);I=lambda A:np.stack([np.interp(ks,k,A[:,i]) for i in range(3)],1);P0,O_,C_=I(p),I(o),I(c);D=np.cos(th)[None,:,None]*O_[:,None]+np.sin(th)[None,:,None]*C_[:,None];a,m=D.shape[:2];o_=np.repeat(P0,m,0);d_=D.reshape(-1,3)
        R=rays(mesh,o_,d_,lambda loc,tri,r,ray:(fw[tri]>np.where(ray//m<16,.05,.35))&(r<.088)&((N[tri]*d_[ray]).sum(1)>.05)).reshape(a,m);Rs=np.nan_to_num(rays(skin_a,o_,d_,lambda loc,tri,r,ray:r<.075,'near'),nan=.035).reshape(a,m);z_=(o_+d_*np.nan_to_num(R).reshape(-1,1))[:,2].reshape(a,m);inner=np.cos(th)[None]*np.ones((a,1));good=np.isfinite(R)&(R<.076)&~((inner<.12)&(ks[:,None]<1.50))
        lim=np.nanmedian(np.where(good,R,np.nan),1);good&=np.abs(R-lim[:,None])<.022;from_=np.where(good,Rs+.011-R,np.nan);g=np.array([np.quantile(q[np.isfinite(q)],.8) if np.isfinite(q).sum()>5 else 0. for q in from_]);g=np.clip(g,0,.035);[g.__setitem__(slice(1,-1),.25*g[:-2]+.5*g[1:-1]+.25*g[2:]) for _ in range(6)];end=np.clip((ks-K0-.02)/.12,0,1)*np.clip((K1-.02-ks)/.10,0,1);g*=end;print('Q wider mm',(g*1e3).round(1)[::6].tolist());W=calm(good,1,True);low=Rs+.004+.0045*end[:,None];X=even(R+g[:,None],W,low,True)-.0015*(1-end[:,None]);V=(o_+d_*X.reshape(-1,1));f=grid_faces(a,m,True,s<0);n_=np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]);f=f if (n_*d_[f[:,0]]).sum()>0 else f[:,::-1];out['tube_'+S]=V;out['tube_f_'+S]=f;out['tube_l_'+S]=np.full(len(V),1 if s>0 else 2);print('Q tube',S,'good %.0f%%'%(100*good.mean()),'radius mm',np.quantile(X,[0,.5,1]).round(3)*1e3,'above skin mm',np.quantile(X-Rs,[0,.5,1]).round(3)*1e3)
        zs=np.arange(1.00,1.345,.006);ph=np.radians(np.arange(-46,57,2.));y0=np.interp(zs,[1.0,1.13,1.30,1.36],[-.03,-.035,-.03,-.02]);o_=np.stack([np.full((len(zs),len(ph)),.03*s),np.repeat(y0[:,None],len(ph),1),np.repeat(zs[:,None],len(ph),1)],2).reshape(-1,3);d_=np.stack([np.repeat(np.cos(ph)[None]*s,len(zs),0),np.repeat(np.sin(ph)[None],len(zs),0),np.zeros((len(zs),len(ph)))],2).reshape(-1,3)
        R=rays(mesh,o_,d_,lambda loc,tri,r,ray:(fw[tri]<.25)&~bad[tri]&(r<.19)&((N[tri]*d_[ray]).sum(1)>.05),'near').reshape(len(zs),-1);Rs=np.nan_to_num(rays(skin_t,o_,d_,lambda loc,tri,r,ray:r<.17,'near'),nan=.10).reshape(R.shape);hit=o_+d_*np.nan_to_num(R).reshape(-1,1);u,r,kk=arm(hit,s);free=((r>.062)|(kk<.02)).reshape(R.shape);good=np.isfinite(R)&free&(R-Rs<.055)&(R-Rs>.004);W=calm(good,1,False);X=even(R,W,Rs+.0105,False)-.0015;V=o_+d_*X.reshape(-1,1);f=grid_faces(*R.shape,False,s<0);n_=np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]);f=f if (n_*d_[f[:,0]]).sum()>0 else f[:,::-1];out['side_'+S]=V;out['side_f_'+S]=f;out['side_l_'+S]=np.zeros(len(V),int);print('Q side',S,'good %.0f%%'%(100*good.mean()),'above skin mm',np.quantile(X-Rs,[0,.5,1]).round(3)*1e3)
    np.savez('coat_sides.npz',**out)
def ease(at=.0125):
    """The sleeves of the original are too narrow for her arms and not quite in the middle of them. Every ring of a sleeve is moved and widened evenly, cuffs and buckles go along."""
    z=dict(np.load('coat_fit.npz'));z.setdefault('coat.q0',z['coat.q'].copy());v,t,w=z['coat.q0'],z['coat.t'],z['coat.w'];N=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-15;fw=w[t].mean(1);mesh=trimesh.Trimesh(v,t,process=False);b,_,_=her(13);skin=trimesh.Trimesh(b,TRI[ISARM[TRI].all(1)],process=False);x=v.copy()
    for s in(1,-1):
        k,p,o,c=axis(s);ks=np.arange(.22,2.14,.03);th=np.linspace(0,2*np.pi,48,endpoint=False);I=lambda A:np.stack([np.interp(ks,k,A[:,i]) for i in range(3)],1);P0,O_,C_=I(p),I(o),I(c);D=(np.cos(th)[None,:,None]*O_[:,None]+np.sin(th)[None,:,None]*C_[:,None]);o_=np.repeat(P0,48,0);d_=D.reshape(-1,3);R=rays(mesh,o_,d_,lambda loc,tri,r,ray:(fw[tri]>.35)&(r<.088)&((N[tri]*d_[ray]).sum(1)>.05),'near').reshape(-1,48);Rs=rays(skin,o_,d_,lambda loc,tri,r,ray:r<.075,'near').reshape(-1,48);A=np.c_[np.cos(th),np.sin(th),np.ones(48)];Q=np.zeros((len(ks),3))
        for i in range(len(ks)):
            g=np.isfinite(R[i])&np.isfinite(Rs[i])&(R[i]<.078)&((np.cos(th)>.05)|(ks[i]>1.54))
            if g.sum()<8:Q[i]=np.nan;continue
            r=Rs[i][g]+at-R[i][g];B=A[g];q=np.linalg.solve(B.T@B+np.diag([6,6,.5]),B.T@r)
            q[2]+=max(np.quantile(r-B@q,.7),0);Q[i]=q
        for j in range(3):h=np.isfinite(Q[:,j]);Q[:,j]=np.interp(ks,ks[h],Q[h,j])
        for _ in range(10):Q[1:-1]=.25*Q[:-2]+.5*Q[1:-1]+.25*Q[2:]
        Q[:,2]=np.clip(Q[:,2],0,.035);m=(v[:,0]*s>0)&(w>.01);g=v[m];kd=cKDTree_(p).query(g)[1];f=k[kd];rel=g-p[kd];rel-=(rel*np.gradient(p,axis=0)[kd]).sum(1,keepdims=True)*np.gradient(p,axis=0)[kd]/(np.gradient(p,axis=0)[kd]**2).sum(1,keepdims=True);l=np.linalg.norm(rel,axis=1,keepdims=True);q=np.stack([np.interp(f,ks,Q[:,j]) for j in range(3)],1)*(w[m]*np.clip((f-.10)/.25,0,1))[:,None];x[m]+=q[:,:1]*o[kd]+q[:,1:2]*c[kd]+q[:,2:]*rel/np.maximum(l,.012);print('Q ease',s,'out/back/wider mm',(Q[::9]*1e3).round(0).tolist())
    z['coat.q']=x;np.savez('coat_fit.npz',**z)
def old(v,t,w):
    """Faces of the original that are replaced: the sleeves between shoulder and cuff, and what is grown together."""
    from armpit import grown,arm
    c=v[t].mean(1);f=w[t].mean(1);out=grown(c)
    for s in(1,-1):
        m=c[:,0]*s>0;u,r,k=arm(c[m],s);out[m]|=(k>.30)&(k<1.57)&(r<.095)&((f[m]>.35)|((r<.062)&(u>-.02)))|(f[m]>.35)&(k>1.2)&(r<.024)
    return out
if __name__=='__main__':ease();make()
