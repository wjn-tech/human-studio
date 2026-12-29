"""Second package: cardigan and blouse. Where sleeve and trunk were grown together both have holes after the cut. Every hole is closed for itself with the smoothest skin, sleeve and trunk meet only in the armpit. <outfit>_fit1 -> <outfit>_mid.npz"""
import sys,bpy;from warp import *;from lower import decimate,patch;from loops import loops;from scipy.spatial import cKDTree
def comp_of(v,t):n,l=connected_components(coo_matrix((np.ones(2*len(t)),(np.r_[t[:,0],t[:,1]],np.r_[t[:,1],t[:,2]])),shape=(len(v),)*2));return l
def area(v,t):return np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2
def compact(v,t,*a):k=np.unique(t);return (v[k],np.searchsorted(k,t),*[x[k] for x in a])
def clean(v,t,least=2e-3,erode=0):
    """No loose bits, no faces that hang on by a corner, edges without rags."""
    for r in range(6):
        l=comp_of(v,t);a=np.bincount(l[t[:,0]],area(v,t),l.max()+1);t=t[a[l[t[:,0]]]>least];E=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);u,i,c=np.unique(E,axis=0,return_inverse=True,return_counts=True);i=i.ravel();t=t[~(c[i].reshape(3,-1)>2).any(0)] if (c>2).any() else t
        E=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);u,i,c=np.unique(E,axis=0,return_inverse=True,return_counts=True);b=(c[i.ravel()]==1).reshape(3,-1).sum(0);onb=np.bincount(u[c==1].ravel(),minlength=len(v))
        bad=(b>=2)|(onb[t]>=3).any(1)
        if not bad.any():break
        t=t[~bad]
    return t
def fill(v,t,loop,size=.012,rounds=120):
    """Closes one loop (numbers of points in the direction of the mesh). New points are spread out and drawn smooth, the direction of the mesh around goes on."""
    import bmesh
    f=patch(v,np.asarray(loop));b=bmesh.new();ly=b.verts.layers.int.new('id');ids=list(dict.fromkeys(int(a) for a in loop));vs={i:b.verts.new(v[i]) for i in ids}
    for i,x in vs.items():x[ly]=i+1
    for q in f:
        try:b.faces.new([vs[int(a)] for a in q])
        except ValueError:pass
    for r in range(6):
        e=[e for e in b.edges if e.calc_length()>size*1.5 and not e.is_boundary]
        if not e:break
        bmesh.ops.subdivide_edges(b,edges=e,cuts=1);bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]);bmesh.ops.beautify_fill(b,faces=b.faces[:],edges=[e for e in b.edges if not e.is_boundary])
    b.verts.index_update();got=[x[ly] for x in b.verts];new=[];at=[]
    seen_=set()
    for x,k in zip(b.verts,got):
        if k and k not in seen_ and np.linalg.norm(np.array(x.co)-v[k-1])<1e-5:at.append(k-1);seen_.add(k)
        else:at.append(len(v)+len(new));new.append(x)
    V=np.r_[v,np.array([x.co[:] for x in new]).reshape(-1,3)];F=np.array([[at[x.index] for x in q.verts] for q in b.faces]);b.free();T=np.r_[t,F]
    return V,T
def smooth(V,T,free):
    """Second differences as small as possible: the skin over a hole goes on in the direction of the cloth around it."""
    from scipy.sparse import diags
    from scipy.sparse.linalg import spsolve
    n=len(V);e=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0);l=1/np.maximum(np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1),1e-3);W=coo_matrix((np.r_[l,l],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr();D=np.asarray(W.sum(1)).ravel();L=diags(1/np.maximum(D,1e-9))@W-diags((D>0).astype(float));Q=(L.T@L).tocsr();G=diags(D)-W;Q=Q+.02*diags(1/np.maximum(D,1e-9))@G;i=np.flatnonzero(free);A=Q[i][:,i].tocsc();r=-(Q[i][:,np.flatnonzero(~free)]@V[~free]);V=V.copy();V[i]=np.stack([spsolve(A,r[:,k]) for k in range(3)],1);return V
def runs(a):
    """Cyclic runs of equal labels, short ones join their neighbours. Returns (first index, labels)."""
    a=a.copy()
    while True:
        k=np.flatnonzero(a!=np.roll(a,1))
        if len(k)<=2:return k,a
        l=np.diff(np.r_[k,k[0]+len(a)]);m=l.argmin();a[(k[m]+np.arange(l[m]))%len(a)]=a[(k[m]-1)%len(a)]
def two(V,T,lab,l):
    """A hole between sleeve and trunk becomes two, which meet in a line below the armpit."""
    k,a=runs(np.where(lab[l]>0,1,0))
    if len(k)<2:V,T=fill(V,T,l);return V,T,np.r_[lab,np.full(len(V)-len(lab),lab[l].max())]
    s=k[0] if a[k[0]]==0 else k[1];l=np.roll(l,-s);a=np.roll(a,-s);nt=int((a==0).sum());t,sl=l[:nt],l[nt:];A,B=sl[0],t[0];m=max(int(np.linalg.norm(V[A]-V[B])/.012),2);u=np.linspace(0,1,m+1)[1:-1,None];c=len(V)+np.arange(m-1);V=np.r_[V,V[A]*(1-u)+V[B]*u];arm=int(np.bincount(lab[sl][lab[sl]>0]).argmax());lab=np.r_[lab,np.zeros(len(c),int)]
    n0=len(V);V,T=fill(V,T,np.r_[t,A,c]);lab=np.r_[lab,np.zeros(len(V)-n0,int)];n0=len(V);V,T=fill(V,T,np.r_[sl,B,c[::-1]]);lab=np.r_[lab,np.full(len(V)-n0,arm)];return V,T,lab
def notch(V,l,far=.022):
    """Where an edge jumps far away from its own line round the body the cloth is missing: the pieces of the edge that have to be closed."""
    q=V[l];c=q.mean(0);w=np.arctan2(q[:,1]-c[1],q[:,0]-c[0]);h=np.array([np.quantile(q[np.abs(np.angle(np.exp(1j*(w-a))))<.55][:,2],.2) for a in w]);bad=q[:,2]>h+far;k,b=runs(bad.astype(int));return None if len(k)<2 else (np.roll(l,-(k[0] if b[k[0]]==1 else k[1])),int(b.sum()))
def around(v,l):q=v[l];return np.linalg.norm(q-np.roll(q,-1,0),axis=1).sum()
if __name__=='__main__':
    n='bow';z=np.load(n+'_fit1.npz');out={};bpy.ops.wm.read_factory_settings(use_empty=True)
    src=np.load(n+'.npz')['v']
    for p in('blouse','cardigan'):
        v,t,g=z[p+'.q'],z[p+'.t'],z[p+'.g'];L=lambda a:np.max([np.linalg.norm(a[t[:,k]]-a[t[:,(k+1)%3]],axis=1) for k in range(3)],0);o=src[z[p+'.i']]*1.45;stretched=L(v)>np.maximum(2.6*L(o),.006);print('Q stretched',stretched.sum());t=t[~stretched];w=z[p+'.w'];lab=np.where(w>.5,np.where(v[:,0]>0,1,2),0);T=clean(v,t,4e-3);V,F,lab=compact(v,T,lab);print('Q',p,len(V),len(F))
        # ragged rims go first: what is left of the other side, and of the piece it was grown together with
        for r in range(2):
            bad=np.zeros(len(V),bool);T_=cKDTree(V)
            for l in loops(V,F):
                m=V[l].mean(0);L_=around(V,l);side=abs(m[0])>.10;cut_=abs(m[0])>.27 and m[2]>.93
                if side and m[2]>.93 and L_>.2 and L_<4:
                    for i in T_.query_ball_point(V[l],.011 if cut_ else .005):bad[i]=True
            F=clean(V,F[~bad[F].any(1)],4e-3) if r==0 else F;V,F,lab=compact(V,F,lab)
        n0=len(V)
        for l in sorted(loops(V,F),key=lambda l:-around(V,l)):
            q=V[l];m=q.mean(0);L_=around(V,l)
            if len(set(l))!=len(l):print('   crossed',len(l),m.round(2));continue
            if p=='blouse' and ((m[2]>1.32 and abs(m[0])<.09 and not (1.4<L_<2 and m[2]<1.385)) or (m[2]<.91 and abs(m[0])>.2)):continue            # collar, bow and cuffs
            if p=='cardigan' and (L_>2.5 and abs(m[0])<.05 or (m[2]<.91 and abs(m[0])>.2)):continue
            if p=='blouse' and L_>1.2 and abs(m[0])<.05 and m[2]<1.2:
                g=notch(V,l);print('   hem',g and g[1])
                if g:
                    ch=np.r_[g[0][-1:],g[0][:g[1]+1]];k0=len(V);d=np.linalg.norm(V[ch[0]]-V[ch[-1]]);u=np.linspace(0,1,max(int(d/.012),2)+1)[1:-1,None];V=np.r_[V,V[ch[-1]]*(1-u)+V[ch[0]]*u];V,F=fill(V,F,np.r_[ch,k0+np.arange(len(u))]);lab=np.r_[lab,np.zeros(len(V)-len(lab),int)]
                continue
            c=np.bincount(np.minimum(lab[l],1),minlength=2)
            if c.min()>12:V,F,lab=two(V,F,lab,l);print('   two holes',len(l),m.round(2))
            else:V,F=fill(V,F,l);lab=np.r_[lab,np.full(len(V)-len(lab),np.bincount(lab[l]).argmax())];L_>.2 and print('   closed',len(l),m.round(2),round(L_,2))
        free=np.zeros(len(V),bool);free[n0:]=True;hem=np.zeros(len(V),bool)
        for l in loops(V,F):hem[l]=True
        V=smooth(V,F,free&~hem);print('Q',p,'new points',free.sum(),'left open',[(len(l),V[l].mean(0).round(2).tolist()) for l in loops(V,F) if len(l)>9]);out.update({p+'.v':V,p+'.t':F,p+'.lab':lab,p+'.new':free})
    np.savez(n+'_mid.npz',**out)
