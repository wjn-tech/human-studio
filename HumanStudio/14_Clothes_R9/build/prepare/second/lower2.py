"""Second package: light meshes. python lower2.py outfit : <outfit>_fit1.npz (or _mid) -> <outfit>_low.npz"""
import sys,bpy;from warp import *;from lower import decimate,split;from mend import clean,compact,fill,around,smooth;from loops import loops;from retopo import quads;from scipy.spatial import cKDTree
from pieces2 import O
COUNT={'boot':dict(boot=5200),'bow':dict(blouse=6800,skirt=8200,cardigan=10500),'gown':dict(dress=16000,shawl=7600),
'pilot':dict(suit=3700,chest=6400,belt=6000,thigh_L=2400,thigh_R=2400,shin_L=1800,shin_R=1800,knee_L=1000,knee_R=1000,fore_L=2300,fore_R=2300,glove_L=2900,glove_R=2900,shoulder_L=2000,shoulder_R=2000)}
SPOTS=np.array([(.154,-.060,1.332),(.173,-.028,1.348),(.157,-.055,1.319),(.146,-.098,1.161),(.291,.016,1.063),(.281,.041,1.064),(.291,.039,1.057),(-.021,-.142,1.138)])
def mouth(V):
    """The opening of the two pockets, where the original is torn."""
    z=V[:,2];return (V[:,1]<-.04)&(z>1.089)&(z<1.143)&(((V[:,0]>.112)&(V[:,0]<.150))|((V[:,0]<-.072)&(V[:,0]>-.172)))
def rough(V):return (cKDTree(SPOTS).query(V)[0]<.013)|mouth(V)
def cone(v,t,across=300,down=21,fine=1500):
    """The pleated skirt as one sheet: what is seen from outside, in columns along the pleats and rows around her. The deep folds inside the pleats, which nobody sees, are gone."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    from scipy.ndimage import median_filter,gaussian_filter1d
    r=RayMeshIntersector(trimesh.Trimesh(v,t,process=False));lo,hi=np.quantile(v[:,2],[.0005,.9999]);zs=np.linspace(lo-.01,hi+.004,160);rows=[]
    for z in np.linspace(lo+.02,hi-.01,24):q=v[np.abs(v[:,2]-z)<.008];rows.append((z,*(.5*(q[:,:2].min(0)+q[:,:2].max(0))),*(.5*(q[:,:2].max(0)-q[:,:2].min(0)))))
    R_=np.array(rows);el=lambda z:[np.interp(z,R_[:,0],gaussian_filter1d(R_[:,k],1.5)) for k in range(1,5)];a=np.linspace(0,2*np.pi,fine,endpoint=False);Rm=np.full((len(zs),fine),np.nan)
    for i,z in enumerate(zs):
        cx,cy,ax,ay=el(z);d=np.c_[np.cos(a)*ax,np.sin(a)*ay,0*a];d/=np.linalg.norm(d,axis=1,keepdims=True);o=np.array([cx,cy,z])+d*.8;l,k,_=r.intersects_location(o,-d,multiple_hits=False);q=.8-np.linalg.norm(l-o[k],axis=1);k,q=k[q>.4*min(ax,ay)],q[q>.4*min(ax,ay)];Rm[i,k]=q
    ok=np.isfinite(Rm);mid_=zs>lo+.10;low=np.array([zs[np.argmax(ok[:,j])] for j in range(fine)]);top=np.array([zs[len(zs)-1-np.argmax(ok[::-1,j])] for j in range(fine)]);wrap=lambda x,s:gaussian_filter1d(median_filter(x,size=31,mode='wrap'),s,mode='wrap');low,top=wrap(low,4),wrap(top,8)
    for j in range(fine):
        k=ok[:,j];Rm[:,j]=np.interp(zs,zs[k],Rm[k,j])
    Rm=np.stack([median_filter(Rm[:,j],size=5) for j in range(fine)],1)
    w=Rm[len(zs)//2]-gaussian_filter1d(Rm[len(zs)//2],25,mode='wrap');print('   pleats',int(((w>0)&(np.roll(w,1)<=0)).sum()),'depth mm',np.quantile(np.abs(w)*1e3,[.5,.95]).round(1),'missing %.1f%%'%(100*(~ok[(zs>lo+.03)&(zs<hi-.02)]).mean()),'hem',low.min().round(3),low.max().round(3))
    Rs=gaussian_filter1d(Rm,1.6,axis=1,mode='wrap');at=(np.arange(across)*fine/across).astype(int);band=(1.1055,) ;V=[]
    s=np.linspace(0,1,down+1)
    for j in at:
        z=top[j]+(low[j]-top[j])*s;z[1]=max(z[1],1.108) if z[1]<1.108 else z[1];rr=np.interp(z,zs,Rs[:,j])
        for z_,q in zip(z,rr):cx,cy,ax,ay=el(z_);d=np.array([np.cos(a[j])*ax,np.sin(a[j])*ay]);d/=np.linalg.norm(d);V.append((cx+d[0]*q,cy+d[1]*q,z_))
    V=np.array(V);m=down+1;F=[]
    for j in range(across):
        for i in range(down):p,q=j*m+i,((j+1)%across)*m+i;F+=[(p,p+1,q+1),(p,q+1,q)] if (i+j)%2 else [(p,p+1,q),(p+1,q+1,q)]
    return V,np.array(F)
def darts(v,t,z0=.985,z1=1.30,x0=.050,weld=.006,most=.03,only=None,edge=0.,least=400,open_=.70):
    """The seams of the bodice have cloth that turns inwards. It is cut away, both sides are joined, so that a plain seam is left."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    c=v[t].mean(1);a=np.c_[c[:,0],c[:,1],0*c[:,0]];a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9;fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12;m=(c[:,2]>z0)&(c[:,2]<z1)&(np.abs(c[:,0])>x0);m&=True if only is None else only;r=RayMeshIntersector(trimesh.Trimesh(v,t if only is None else t[only],process=False));h=np.zeros(len(t));i=np.flatnonzero(m)
    for q in((0,0),(.3,0),(-.3,0),(0,.3),(0,-.3)):
        d=a[i]+q[0]*np.cross(a[i],(0,0,1))+(0,0,q[1]);d/=np.linalg.norm(d,axis=1,keepdims=True);o=c[i]+d*2e-4;l,k,_=r.intersects_location(o,d,multiple_hits=False);h[i[k]]+=np.linalg.norm(l-o[k],axis=1)<most
    bad=m&((h>=2)|((fn*a).sum(1)<.12));t=t[~bad];from scipy.sparse.csgraph import connected_components
    e=np.concatenate([t[:,[0,1]],t[:,[1,2]]]);_,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2));s=np.bincount(l[t[:,0]]);t=t[s[l[t[:,0]]]>least];print('   cloth in the seams',bad.sum());V,F=sewn(v,t,z0-.01+edge,weld,z1+.02);n0=len(V)
    for r in range(3):
        L=[l for l in loops(V,F) if around(V,l)<open_ and z0-.03+edge<V[l].mean(0)[2]<z1 and len(set(l))==len(l) and len(l)>2];print('   holes along the seams',[round(float(around(V,l)),2) for l in L])
        if not L:break
        for l in L:V,F=fill(V,F,l)
        F=np.asarray(F)
    V=smooth(V,F,np.arange(len(V))>=n0);return V,F
def even(V,F,z_,top,bend=-.05,turns=8):
    """Single triangles that stand out of the cloth are laid flat."""
    e_=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0);W_=coo_matrix((np.ones(2*len(e_)),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(len(V),)*2).tocsr();D_=np.asarray(W_.sum(1)).ravel()[:,None];rim=np.zeros(len(V),bool)
    for l in loops(V,F):rim[l]=True
    for _ in range(3):rim|=(W_@rim.astype(float))>0
    for r in range(2):
        fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);A=np.zeros_like(V);[np.add.at(A,F[:,k],fn) for k in range(3)];A=W_@A+A;A/=np.linalg.norm(A,axis=1,keepdims=True)+1e-12;fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12;bad=((A[F]*fn[:,None]).sum(2).mean(1)<bend)&(V[F].mean(1)[:,2]>z_)&(V[F].mean(1)[:,2]<top);q=np.zeros(len(V),bool);q[F[bad].ravel()]=True;q=((W_@q.astype(float))>0)|q
        for _ in range(turns):V=np.where((q&~rim)[:,None],.4*V+.6*(W_@V)/D_,V)
        print('   triangles that stand out',bad.sum())
    return V
def sewn(V,F,z_,d=.0045,top=9.):
    """Seams that gape a little are closed: rims that lie next to each other become one, small holes are filled."""
    import bmesh
    m=bmesh.new();vs=[m.verts.new(a) for a in V.tolist()];m.verts.ensure_lookup_table()
    for f in F.tolist():
        try:m.faces.new([vs[a] for a in f])
        except ValueError:pass
    rim=[a for a in m.verts if a.is_boundary and z_<a.co.z<top];n0=len(m.verts);bmesh.ops.remove_doubles(m,verts=rim,dist=d);bmesh.ops.dissolve_degenerate(m,edges=m.edges,dist=1e-5);hs=[]
    for e in m.edges:e.tag=False
    r=bmesh.ops.holes_fill(m,edges=[e for e in m.edges if e.is_boundary and z_<e.verts[0].co.z<top],sides=40);bmesh.ops.triangulate(m,faces=m.faces[:]);m.verts.index_update();V=np.array([a.co[:] for a in m.verts]);F=np.array([[a.index for a in f.verts] for f in m.faces]);print('   seams closed',n0-len(V),'points, filled',len(r['faces']));m.free();return compact(V,F)
if __name__=='__main__':
    n=sys.argv[1];bpy.ops.wm.read_factory_settings(use_empty=True);z=np.load(n+'_fit1.npz');mid=np.load(n+'_mid.npz') if n=='bow' else None;out={};tot=0
    for p,c in COUNT[n].items():
        lab=None
        if p=='suit':
            V,F=quads(z[p+'.q'],z[p+'.t'],c);F=np.array([list(q) if len(set(q))==4 else [*dict.fromkeys(q),-1] for q in F.tolist() if len(set(q))>=3]);four=F[:,3]>=0;tot+=len(F)+four.sum();G=np.r_[F[:,:3],F[four][:,[0,2,3]]];out[p+'.v'],out[p+'.f']=V,np.c_[G,np.full(len(G),-1)];print('Q',n,p,len(V),'points',(F[:,3]>=0).sum(),'quads',(F[:,3]<0).sum(),'tris');continue
        if mid is not None and p+'.v' in mid.files:v,t,lab=mid[p+'.v'],mid[p+'.t'],mid[p+'.lab']
        else:v,t=z[p+'.q'],z[p+'.t']
        if p=='blouse':k=~((v[:,2]<1.035+.25*np.maximum(v[:,1],0))&(lab==0));t=t[k[t].all(1)]
        if n=='pilot':v,t=compact(v,t)
        elif lab is None:v,t=compact(v,clean(v,t,4e-3))
        else:v,t,lab=compact(v,clean(v,t,4e-3),lab)
        if n!='pilot':                                                       # pin holes
            k0=len(v);N0=len(v)
            for l in loops(v,t):
                if around(v,l)<(.16 if p!='shawl' else .10) and len(set(l))==len(l) and not (p=='blouse' and (v[l].mean(0)[2]>1.33 or (v[l].mean(0)[2]<.93))):v,t=fill(v,t,l)
            if len(v)>N0:v=smooth(v,t,np.arange(len(v))>=N0)
        if p=='dress':v,t=darts(v,t)
        V,F=(decimate(v,t,c) if p!='skirt' else cone(v,t));F=clean(V,F,6e-4 if n!='pilot' else 1e-6) if n!='pilot' else F;V,F=compact(V,F)
        if p=='dress':
            n0=len(V)
            for r in range(4):
                L=[l for l in loops(V,F) if around(V,l)<.80 and .88<V[l].mean(0)[2]<1.31 and abs(V[l].mean(0)[0])<.24];print('   filled after thinning',[round(float(around(V,l)),2) for l in L])
                for l in L:
                    k=len(set(l))==len(l)
                    if k:V,F=fill(V,F,l)
                F=np.asarray(F)
                if not L:break
            V=smooth(V,F,np.arange(len(V))>=n0)
            for l in loops(V,F):                                              # the neckline runs evenly
                if p=='dress' and V[l].mean(0)[2]>1.2:
                    for _ in range(9):a_=V[l];V[l]=.5*a_+.25*(np.roll(a_,1,0)+np.roll(a_,-1,0))
        if p=='dress':V=even(V,F,z_=1.0,top=1.31)
        if n!='pilot' and p!='skirt':V,F=split(V,F,.05)
        if lab is not None:                                                  # what was closed is drawn even, with two rings around it
            m_=mid[p+'.v'];nw=mid[p+'.new'];q_=np.zeros(len(V),bool);d_,i_=cKDTree(m_).query(V);q_=nw[i_]|(cKDTree(m_[nw]).query(V)[0]<.004);e_=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0);W_=coo_matrix((np.ones(2*len(e_)),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(len(V),)*2).tocsr();D_=np.asarray(W_.sum(1)).ravel()[:,None];rim=np.zeros(len(V),bool)
            for l in loops(V,F):rim[l]=True
            for _ in range(1):q_|=(W_@q_.astype(float))>0
            if p=='cardigan':q_|=rough(V)
            for _ in range(7):V=np.where((q_&~rim)[:,None],.4*V+.6*(W_@V)/np.maximum(D_,1),V)
            for l in loops(V,F):                                              # and every hem and front edge
                k_=q_[l]&(V[l][:,2]>.93)
                for r_ in range(16):a_=V[l];V[l]=np.where((k_|(r_<5))[:,None],.5*a_+.25*(np.roll(a_,1,0)+np.roll(a_,-1,0)),a_)
            print('   drawn even',q_.sum())
        out[p+'.v'],out[p+'.f']=V,np.c_[F,np.full(len(F),-1)];tot+=len(F)
        if lab is not None:
            v_,l_=(mid[p+'.v'],mid[p+'.lab']);d,i=cKDTree(v_).query(V,k=6);q=l_[i];o=np.where((q==q[:,:1]).all(1),q[:,0],-1);other=np.array([cKDTree(v_[l_==k]).query(V)[0] for k in(0,1,2)]).T;m=np.where(o==0,np.minimum(other[:,1],other[:,2]),other[:,0]);o=np.where((m<.030)&(V[:,2]>1.17),-1,o);o=np.where(o==-1,np.where(V[:,2]>1.17,-1,q[:,0]),o)
            from scipy.sparse.csgraph import connected_components
            f_=F[(V[F][:,:,2]<1.17).all(1)];_,cp=connected_components(coo_matrix((np.ones(2*len(f_)),(np.r_[f_[:,0],f_[:,1]],np.r_[f_[:,1],f_[:,2]])),shape=(len(V),)*2));wrong=0          # sleeves and trunk hang together nowhere below the armpit: one label for every part
            for k in np.unique(cp[np.unique(f_)]):
                m_i=np.flatnonzero(cp==k)
                if len(m_i)>30:g_=np.bincount(np.maximum(o[m_i],0)).argmax();wrong+=(o[m_i]!=g_).sum();o[m_i]=g_
            print('   labels put right',wrong);out[p+'.lab']=o;print('   labels',{k:int((o==k).sum()) for k in(-1,0,1,2)})
        if p+'.finger' in z.files:out[p+'.finger']=z[p+'.finger'][cKDTree(z[p+'.q']).query(V)[1]]
        L=[(round(float(around(V,l)),2),V[l].mean(0).round(2).tolist()) for l in loops(V,F)] if n!='pilot' else [];print('Q',n,p,len(V),'points',len(F),'triangles, open edges',sorted(L,reverse=True)[:9],flush=True)
    print('Q',n,'triangles',tot);np.savez(n+'_low.npz',**out)
