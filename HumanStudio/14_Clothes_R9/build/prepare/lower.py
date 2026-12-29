"""Adaptive low-poly meshes for pieces with layers, folds and buckles (the tight plain ones keep their quads). python lower.py outfit"""
import sys,bpy,bmesh,numpy as np;from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components;from loops import loops
from retopo import COUNT
TRI_={'casual':dict(shoe_L=2400,shoe_R=2400),'coat':dict(coat=18000),'knit':{},
'qipao_armor':dict(dress=17000,boot_R=2400,boot_L=2400,glove_R=2800,glove_L=2800,pouch_L=1300,pouch_R=1100,shoulder_L=1000,shoulder_R=1000),
'qipao_flower':dict(dress=11000,sleeve_L=2600,sleeve_R=2600,tassel_L=800,tassel_R=800,cord_a=300,cord_b=300,cord_c=220,cord_d=220),
'rogue':dict(trousers=11000,hood=4600,cape_side=2800,corset=4200,arm_L=2800,arm_R=2800,boot_L=2400,boot_R=2400,pauldron_R=1500,pauldron_L=1500,mask=500)}
LONG={'coat':.050,'boot':.05,'shoe':.05};HOLES={'coat':lambda m,L:(L<.62 and m[2]<1.0) or L<.17,'boot':lambda m,L:m[2]<.1}
def decimate(v,t,count):
    m=bpy.data.meshes.new('a');m.from_pydata(v.tolist(),[],t.tolist());o=bpy.data.objects.new('a',m);bpy.context.scene.collection.objects.link(o);d=o.modifiers.new('d','DECIMATE');d.ratio=count/len(t);bpy.context.view_layer.update();e=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));V=np.empty(len(e.vertices)*3);e.vertices.foreach_get('co',V);e.calc_loop_triangles();T=np.empty(len(e.loop_triangles)*3,int);e.loop_triangles.foreach_get('vertices',T);bpy.data.objects.remove(o);return V.reshape(-1,3),T.reshape(-1,3)
def patch(v,l):
    """Smallest skin over an open loop."""
    p=v[l][::-1];ids=l[::-1];n=len(p);W=np.zeros((n,n));K=np.zeros((n,n),int)
    for g in range(2,n):
        for i in range(n-g):
            j=i+g;k=np.arange(i+1,j);a=np.linalg.norm(np.cross(p[k]-p[i],p[j]-p[i]),axis=1)/2+W[i,k]+W[k,j]+1e-4*np.linalg.norm(p[i]-p[j]);b=a.argmin();W[i,j]=a[b];K[i,j]=k[b]
    out=[];S=[(0,n-1)]
    while S:
        i,j=S.pop()
        if j-i<2:continue
        k=K[i,j];out.append((ids[i],ids[k],ids[j]));S+=[(i,k),(k,j)]
    return np.array(out)
def split(v,t,most,new=(),arm=()):
    b=bmesh.new();vs=[b.verts.new(p) for p in v];lay=b.faces.layers.int.new('n');tube=b.faces.layers.int.new('a');arm=set(arm)
    for k,f in enumerate(t):
        try:q=b.faces.new([vs[a] for a in f]);q[lay]=int(k in new);q[tube]=int(k in arm)
        except ValueError:pass
    for r in range(4):
        e=[e for e in b.edges if e.calc_length()>(most if not(e.link_faces and all(f[lay] for f in e.link_faces)) else .03)]
        if not e:break
        bmesh.ops.subdivide_edges(b,edges=e,cuts=1);bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
    inner=[x for x in b.verts if x.link_faces and all(f[lay] for f in x.link_faces)]
    for _ in range(40):
        q=[sum((e.other_vert(x).co for e in x.link_edges),x.co*0)/len(x.link_edges) for x in inner]
        for x,c in zip(inner,q):x.co=c
    b.verts.index_update();V=np.array([x.co[:] for x in b.verts]);T=np.array([[x.index for x in f.verts] for f in b.faces]);b.free();k=np.unique(T);return V[k],np.searchsorted(k,T)
def tails(v,t):
    """Threads that stick out at the pockets: places from which few others can be reached in five steps along the mesh."""
    e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]];A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(v),)*2).tocsr();A.data[:]=1;R=A.copy()
    for _ in range(4):R=R@A+R;R.data[:]=1
    few=np.asarray(R.sum(1)).ravel()<46;c=v[t].mean(1);thin=few[t].any(1)&(np.abs(c[:,0])>.15)&(c[:,2]>.5)&(c[:,2]<.98);print('Q threads',thin.sum());return thin
def label(v,fit):
    """0 coat, 1 left sleeve, 2 right sleeve, -1 not sure (shoulder)"""
    from scipy.spatial import cKDTree
    from armpit import arm
    d,i=cKDTree(fit['coat.q']).query(v);w=fit['coat.w'][i];out=np.full(len(v),-1);z=v[:,2]
    for s,k_ in((1,1),(-1,2)):
        m=v[:,0]*s>0;u,r,k=arm(v,s);tube=(r<.080)&(u>-.050)&(k>.03);free=z<1.13;is_=np.where(free&(d<.006),w>.5,tube&(r<np.where(free,.056,.080)));g=m&(z<1.29)&~((r<.105)&(k<.42)&(k>.02));out[g]=np.where(is_,k_,0)[g]
    return out
def gusset(v,t):
    """The whole sleeves and the side walls from sides.py join the rest of the coat. Cut edges are made straight. Also returns the points and labels of what was added."""
    from armpit import arm,patch_skin
    E=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);q,cn=np.unique(E,axis=0,return_counts=True);b=q[cn==1];deg=np.bincount(b.ravel(),minlength=len(v));near=np.zeros(len(v),bool)
    for s in(1,-1):u,r,k=arm(v,s);near|=(v[:,0]*s>0)&(r<.11)&(k>.03)&(k<1.8)&(v[:,2]<1.34)
    m=near&(deg==2);v=v.copy()
    for _ in range(40):
        z=np.stack([np.bincount(b[:,0],v[b[:,1],i],len(v))+np.bincount(b[:,1],v[b[:,0],i],len(v)) for i in range(3)],1);v[m]=.4*v[m]+.6*z[m]/2
    S=np.load('coat_sides.npz');P=[];Q=[]
    for k in 'LR':
        for p,n in(('tube',1900),('side',900)):a,f=decimate(S[f'{p}_{k}'],S[f'{p}_f_{k}'],n);t=np.r_[t,np.asarray(f)+len(v)];v=np.r_[v,a];P.append(S[f'{p}_{k}']);Q.append(S[f'{p}_l_{k}']);print('Q',p,k,len(f))
    for s in(1,-1):a,f,_=patch_skin(s);P.append(a);Q.append(np.full(len(a),-1));a,f=decimate(a,f,520);t=np.r_[t,np.asarray(f)+len(v)];v=np.r_[v,a]
    return v,t,P,Q
if __name__=='__main__':
    n=sys.argv[1];bpy.ops.wm.read_factory_settings(use_empty=True);z=dict(np.load(n+'_quad.npz'));out={}
    for p in COUNT[n]:
        out[p+'.hv'],out[p+'.ht']=z[p+'.hv'],z[p+'.ht'];out[p+'.sv'],out[p+'.sf']=z[p+'.v'],z[p+'.f']
        if p not in TRI_[n]:out[p+'.v'],out[p+'.f']=z[p+'.v'],z[p+'.f'];continue
        v,t=decimate(z[p+'.hv'],z[p+'.ht'],TRI_[n][p]);new=set()
        ring={}
        H=HOLES.get(p,HOLES.get(p[:-2]))
        if H:
            for l in loops(v,t):
                q=v[l];L=np.linalg.norm(q-np.roll(q,-1,0),axis=1).sum()
                if H(q.mean(0),L) and len(set(l))==len(l):a=patch(v,l);new|=set(range(len(t),len(t)+len(a)));t=np.r_[t,a];print('Q filled',q.mean(0).round(2),round(L,2),len(l))
        if p=='coat':                                                       # strips of lining that lie inside, below the belt
            e=np.r_[t[:,[0,1]],t[:,[1,2]]];_,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2));keep=np.ones(l.max()+1,bool)
            for k in range(l.max()+1):q=v[l==k];keep[k]=not(len(q)>2 and q[:,2].max()<1.07 and np.abs(q[:,0]).max()<.21)
            print('Q lining off',(~keep).sum());m=keep[l[t[:,0]]];at=np.cumsum(m)-1;new={int(at[k]) for k in new if m[k]};ring={int(at[k]):w for k,w in ring.items() if m[k]};t=t[m]
        if p=='coat':v,t,extra,exlab=gusset(v,t)
        v,t=split(v,t,LONG.get(p,LONG.get(p[:-2],.040)),new,[k for k,w in ring.items() if w]);lab=None
        if p=='coat':                                                       # nothing ties a sleeve to the coat below the armpit
            lab=label(v,np.load(n+'_fit.npz'))
            from scipy.spatial import cKDTree
            e=np.r_[t[:,[0,1]],t[:,[1,2]]];_,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2));q=[cKDTree(a).query(v) for a in extra];near=np.stack([np.bincount(l,d<.0045)/np.bincount(l) for d,_ in q],1);which=np.where(near.max(1)>.85,near.argmax(1),-1)[l]
            for k_ in range(len(extra)):g_=which==k_;lab[g_]=exlab[k_][q[k_][1][g_]];print('Q added',g_.sum())
            a=lab[t];t=t[~((a>=0).all(1)&(a.max(1)!=a.min(1)))];k=np.unique(t);t=np.searchsorted(k,t);v,lab=v[k],lab[k];e=np.r_[t[:,[0,1]],t[:,[1,2]]];_,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2));A=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2;big=np.bincount(l[t[:,0]],A,l.max()+1)>.0035;t=t[big[l[t[:,0]]]];k=np.unique(t);t=np.searchsorted(k,t);v,lab=v[k],lab[k]
            for _ in range(3):t=t[~tails(v,t)];k=np.unique(t);t=np.searchsorted(k,t);v,lab=v[k],lab[k]
            out[p+'.lab']=lab
        out[p+'.v']=v;out[p+'.f']=np.c_[t,np.full(len(t),-1)]
        print('Q',n,p,len(v),'points',len(t),'triangles')
    np.savez(n+'_low.npz',**out)
