"""High-poly outer sheet -> clean quads. python retopo.py outfit [piece ...]"""
from warp import *;import sys,trimesh,pynanoinstantmeshes as NIM
from scipy.spatial import cKDTree
COUNT={'knit':dict(dress=2600),'casual':dict(jeans=2700,shirt=1900,shoe_L=900,shoe_R=900),'coat':dict(coat=8000),
'qipao_armor':dict(dress=8200,boot_R=1000,boot_L=1000,glove_R=1100,glove_L=1100,pouch_L=800,pouch_R=600,shoulder_L=380,shoulder_R=380),
'qipao_flower':dict(dress=5200,sleeve_L=1100,sleeve_R=1100,tassel_L=260,tassel_R=260,cord_a=120,cord_b=120,cord_c=110,cord_d=110),
'rogue':dict(trousers=5600,hood=2300,cape_side=1300,corset=1500,arm_L=1100,arm_R=1100,boot_L=1100,boot_R=1100,pauldron_R=700,pauldron_L=700,mask=240)}
def edges(t):
    e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);u,i,c=np.unique(e,axis=0,return_inverse=True,return_counts=True);return u,i.ravel(),c
def tidy(v,t,least=.0008):
    """Drop loose crumbs, fill pin holes, make the open edges smooth."""
    for _ in range(3):
        n,l=connected_components(coo_matrix((np.ones(3*len(t)),(np.r_[t[:,0],t[:,1],t[:,2]],np.r_[t[:,1],t[:,2],t[:,0]])),shape=(len(v),)*2));A=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2;a=np.bincount(l[t[:,0]],A,n);t=t[a[l[t[:,0]]]>max(least,.004*a.max())]
        u,i,c=edges(t);b=np.bincount(u[c==1].ravel(),minlength=len(v));bad=(b[t]>=2).sum(1)==3                         # faces that hang on by a corner
        t=t[~bad]
    u,i,c=edges(t);h=np.zeros(len(t)*3,bool);he=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);B=he[c[i]==1];nxt={};[nxt.setdefault(a,[]).append(b) for a,b in B.tolist()];seen=set();loops=[]
    for a in list(nxt):
        if a in seen:continue
        p=[a];seen.add(a);x=nxt[a][0]
        while x!=a and x not in seen and x in nxt:p.append(x);seen.add(x);x=nxt[x][0]
        if x==a:loops.append(p)
    v=v.copy();add=[]
    for p in loops:
        L=np.linalg.norm(v[p]-v[np.roll(p,-1)],axis=1).sum()
        if L<.13:c=len(v);v=np.r_[v,v[p].mean(0)[None]];add+=[(p[(k+1)%len(p)],p[k],c) for k in range(len(p))]
    if add:t=np.r_[t,np.array(add)]
    big=[np.array(p) for p in loops if np.linalg.norm(v[p]-v[np.roll(p,-1)],axis=1).sum()>=.13];x=v.copy()
    for p in big:
        for r in range(120):x[p]=x[p]+(.5 if r%2==0 else -.52)*(.5*(x[np.roll(p,1)]+x[np.roll(p,-1)])-x[p])          # evens out, does not shrink
    d=x-v;e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]];fix=np.zeros(len(v),bool)
    for p in big:fix[p]=True
    y=d.copy();deg=np.maximum(np.bincount(e.ravel(),minlength=len(v)),1)[:,None]
    for _ in range(40):
        s=np.stack([np.bincount(e[:,0],y[e[:,1],k],len(v))+np.bincount(e[:,1],y[e[:,0],k],len(v)) for k in range(3)],1)/deg;y=np.where(fix[:,None],d,s)
    v=v+y;k=np.unique(t);return v[k],np.searchsorted(k,t),[round(float(np.linalg.norm(v[p]-v[np.roll(p,-1)],axis=1).sum()),2) for p in big]
def caps(v,t,n,p):
    """Closed ends in places where a limb goes through."""
    b,M,_=her(O[n]['arm']);tr=cKDTree(b);N=normals(b,TRI);c=v[t].mean(1);d,i=tr.query(c);s=((c-b[i])*N[i]).sum(1);f=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);f/=np.linalg.norm(f,axis=1,keepdims=True)+1e-15
    if p=='jeans':cut=(s<-.012)&(np.abs(f[:,2])>.45)
    elif p[:-2] in('shoe','boot'):cut=((s<-.014)|((s<-.004)&(f[:,2]>.5)))&(c[:,2]>(.045 if p[:-2]=='shoe' else .12))
    elif p[:-2] in('glove','arm'):S='Left' if p.endswith('L') else 'Right';a=joints(O[n]['arm'],[S+'LowerArm',S+'Hand']);u=a[1]-a[0];u/=np.linalg.norm(u);cut=(s<-.006)&((f@u)<-.45)&(((c-a[0])@u)<.12)
    else:cut=np.zeros(len(t),bool)
    return cut
def quads(v,t,count):
    V,F=NIM.remesh(v.astype(np.float32),t.astype(np.uint32),max(count//4,40),rosy=4,posy=4,align_to_boundaries=True,smooth_iter=2,creaseAngle=0.,deterministic=True);return np.array(V,float),np.array(F,int)
def clean(V,F):
    """List of faces without doubles, no loose bits, one direction."""
    f=[]
    for q in F.tolist():
        q=[a for k,a in enumerate(q) if a!=q[k-1]]
        if len(set(q))==len(q)>=3:f.append(q)
    return f
if __name__=='__main__':
    n=sys.argv[1];z=np.load(n+'_fit.npz');out={}
    for p in sys.argv[2:] or COUNT[n]:
        v,t=z[p+'.q'],z[p+'.t'];cut=caps(v,t,n,p) if p!='coat' else __import__('sides').old(v,t,z[p+'.w']);A=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2;hv,ht,nb=tidy(v,t[~cut]);V,F=quads(hv,ht,COUNT[n][p]) if p in('dress','jeans','shirt') and n in('knit','casual') else (hv[:4],np.array([[0,1,2,3]]));f=clean(V,F);k=np.array([len(x) for x in f]);print('Q',n,p,'high',len(ht),'cap area',round(A[cut].sum(),4),'open edges',nb,'->',len(V),'points',(k==4).sum(),'quads',(k==3).sum(),'tris',(k>4).sum(),'more');out[p+'.v']=V;out[p+'.f']=np.array([x+[-1]*(4-len(x)) for x in f if len(x)<=4]);out[p+'.hv']=hv;out[p+'.ht']=ht
    np.savez(n+'_quad.npz' if len(sys.argv)==2 else '/tmp/c1/part.npz',**out)
