"""Second package: takes the inner walls away. Cloth: of two faces that lie back to back the one that is seen less from outside goes. Armour: whatever nobody can see while it is worn goes. <outfit>_fit0.npz -> <outfit>_fit1.npz"""
from warp import *;import sys,trimesh
from pieces2 import O
from trimesh.ray.ray_pyembree import RayMeshIntersector
ARMPIT=dict(blouse=1.285,cardigan=1.225)
def sphere(n):k=np.arange(n)+.5;p=np.arccos(1-2*k/n);a=np.pi*(1+5**.5)*k;return np.c_[np.cos(a)*np.sin(p),np.sin(a)*np.sin(p),np.cos(p)]
def seen(v,t,around=None,n=96,least=.0004,lim=None):
    """Share of the directions in which a face looks out into the open."""
    c=v[t].mean(1);N=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);A=np.linalg.norm(N,axis=1);N/=np.maximum(A[:,None],1e-15);V,F=(v,t) if around is None else (np.r_[v,around[0]],np.r_[t,around[1]+len(v)]);r=RayMeshIntersector(trimesh.Trimesh(V,F,process=False));out=np.zeros(len(t));w=np.zeros(len(t))
    for d in sphere(n):
        k=N@d;m=np.flatnonzero(k>.05);h=r.intersects_any(c[m]+N[m]*least,np.tile(d,(len(m),1)));out[m]+=k[m]*~h;w[m]+=k[m]
    return out/np.maximum(w,1e-9),c,N,A
def near_faces(t,n):
    e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);f=np.tile(np.arange(len(t)),3);_,inv=np.unique(e[:,0].astype(np.int64)*n+e[:,1],return_inverse=True);g=np.argsort(inv.ravel(),kind='stable');i2=inv.ravel()[g];s=np.flatnonzero(i2[1:]==i2[:-1]);return f[g][s],f[g][s+1]
def calm(x,a,b,n,turns=60,own=.18):
    L=x.copy();deg=np.bincount(a,minlength=n)+np.bincount(b,minlength=n)
    for _ in range(turns):x=own*L+(1-own)*(np.bincount(a,x[b],n)+np.bincount(b,x[a],n))/np.maximum(deg,1)
    return x
def islands(inn,a,b,A,small):
    for want in(True,False,True):
        m=inn[a]==inn[b];nc,l=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(inn),)*2));area=np.bincount(l,A);inn=np.where((area[l]<small)&(inn==want),~inn,inn)
    return inn
def cloth(v,t,grp=None,most=.03,turns=60,small=.004):
    if grp is not None:                                                     # sleeves and trunk for themselves: they must not hide each other
        inn=np.zeros(len(t),bool)
        for g in np.unique(grp):m=grp==g;inn[m]=cloth(v,t[m],None,most,turns,small)
        return inn
    s,c,N,A=seen(v,t);loc,ray,tri=RayMeshIntersector(trimesh.Trimesh(v,t,process=False)).intersects_location(c-N*2e-5,-N,multiple_hits=False);far=np.full(len(t),1e9);back=np.zeros(len(t));far[ray]=np.linalg.norm(loc-c[ray],axis=1);back[ray]=(N[ray]*N[tri]).sum(1);mate=np.zeros(len(t),int);mate[ray]=tri;pair=(far<most)&(back<-.3);ev=np.where(pair,np.clip((s[mate]-s)*6,-1,1),0.);a,b=near_faces(t,len(v));x=calm(ev,a,b,len(t),turns,.10);inn=islands(x>0,a,b,A,small);print('   doubled %.2f thick mm'%pair.mean(),np.quantile(far[pair]*1e3,[.1,.5,.9]).round(1),'inner %.2f'%inn.mean());return inn
def halves(v,t,most=.02,bend=-.6,crease=60):
    """A thin closed shell falls into two big sheets where it lies back to back. Everything in between goes to the side it is joined to with the least crease. True: inner side."""
    from scipy.sparse import diags
    from scipy.sparse.linalg import cg
    c=v[t].mean(1);N=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);A=np.linalg.norm(N,axis=1);N/=np.maximum(A[:,None],1e-15);loc,ray,tri=RayMeshIntersector(trimesh.Trimesh(v,t,process=False)).intersects_location(c-N*2e-5,-N,multiple_hits=False);far=np.full(len(t),1e9);back=np.zeros(len(t));far[ray]=np.linalg.norm(loc-c[ray],axis=1);back[ray]=(N[ray]*N[tri]).sum(1);a,b=near_faces(t,len(v));dot=np.clip((N[a]*N[b]).sum(1),-1,1);k=(far<most)&(back<bend);m=k[a]&k[b]&(dot>np.cos(np.radians(crease)));n=len(t);_,l=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(n,n)));ar=np.bincount(l,A/2);o=np.argsort(-ar)[:2];s,*_=seen(v,t);g=[np.average(s[l==q],weights=A[l==q]) for q in o];out,inn=(o[0],o[1]) if g[0]>g[1] else (o[1],o[0]);x=np.full(n,.5);x[l==out]=0;x[l==inn]=1;free=(l!=out)&(l!=inn);w=np.exp(-(np.degrees(np.arccos(dot))/28)**2)+1e-3;W=coo_matrix((np.r_[w,w],(np.r_[a,b],np.r_[b,a])),shape=(n,n)).tocsr();D=np.asarray(W.sum(1)).ravel();i=np.flatnonzero(free);L=diags(D)-W;q,_=cg(L[i][:,i],-L[i][:,np.flatnonzero(~free)]@x[~free],x0=x[i],rtol=1e-4,maxiter=3000,M=diags(1/np.maximum(D[i],1e-9)));x[i]=q;r=islands(x>.5,a,b,A,.0015);print('   two sheets',ar[o].round(3),'seen',np.round(g,2),'inner %.2f'%(A[r].sum()/A.sum()));return r
def armour(v,t,body,least=.012,grow=.007):
    s,c,N,A=seen(v,t,around=body,n=160);k=s>least;from scipy.spatial import cKDTree
    d,i=cKDTree(c[k]).query(c,k=6);near=((d<grow)&((N[k][i]*N[:,None]).sum(2)>.35)).any(1);k|=near;a,b=near_faces(t,len(v));inn=islands(~k,a,b,A,2.5e-5);print('   hidden %.2f'%inn.mean());return inn
if __name__=='__main__':
    n=sys.argv[1];z=np.load(n+'_fit0.npz');out={k:z[k] for k in z.files};S0=np.load('suit.npz')
    if n=='pilot':
        b,_,_=her(20);k=np.r_[np.ones(len(TRI),bool)];around=(np.r_[S0['v'],b,HEAD],np.r_[S0['t'],TRI+len(S0['v']),HTRI+len(S0['v'])+len(b)])
    for p in sys.argv[2:] or O[n]['pieces']:
        if p=='suit':continue
        v,t=z[p+'.q'],z[p+'.t'];print('Q',n,p,len(t));grp=None
        if p+'.w' in z.files:                                                # below the armpit nothing ties a sleeve to the trunk
            w=z[p+'.w'];side=np.where(v[:,0]>0,1,2);lab=np.where(w>.5,side,0);f=lab[t];z_=v[t].mean(1)[:,2];cut=(f.max(1)!=f.min(1))&(z_<ARMPIT[p]);print('   cut',cut.sum());t=t[~cut];grp=np.median(lab[t],1).astype(int)
        inn=np.zeros(len(t),bool) if p[:-2]=='glove' else armour(v,t,around) if n=='pilot' else halves(v,t) if p=='dress' else halves(v,t,.03,-.7) if p=='skirt' else np.zeros(len(t),bool) if p=='shawl' else cloth(v,t,grp);out[p+'.t']=t[~inn]
        if grp is not None:out[p+'.g']=grp[~inn]
    np.savez(n+'_fit1.npz',**out)
