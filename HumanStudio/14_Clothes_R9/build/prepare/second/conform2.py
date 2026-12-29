"""Second package: every light piece moves as evenly as possible until it lies outside the skin and what is worn below. python conform2.py outfit"""
from conform import *;from pieces2 import O as O2
C2={'bow':{'blouse':dict(near=.0045,limbs=1,snug=[(.95,1.165,.0040)]),'skirt':dict(near=.0085,snug=[(1.105,1.16,.0105)],hull=1,part='trunk'),'cardigan':dict(near=.011,wrap='skirt',limbs=1,sleeve=.007,deep=.03)},
'gown':{'dress':dict(near=.004,snug=[(1.03,1.20,.009),(1.33,1.60,.0045)],hull=1,part='trunk'),'shawl':dict(near=.007,over=['dress'])},
'pilot':{'suit':dict(near=.0028),'chest':dict(deep=0.03,near=.006,over=['suit'],part='trunk'),'belt':dict(near=.006,over=['suit'],part='trunk'),'thigh_L':dict(deep=0.02,near=.007,over=['suit']),'thigh_R':dict(deep=0.02,near=.007,over=['suit']),'shin_L':dict(keep=1),'shin_R':dict(keep=1),'knee_L':dict(deep=0.014,near=.006,over=['suit']),'knee_R':dict(deep=0.014,near=.006,over=['suit']),'fore_L':dict(keep=1),'fore_R':dict(keep=1),'glove_L':dict(near=.0020),'glove_R':dict(near=.0022),'shoulder_L':dict(deep=0.016,near=.006,over=['suit','chest']),'shoulder_R':dict(deep=0.016,near=.006,over=['suit','chest'])}}
def limbs(v,F,lab,c,parts,near):
    """Trunk first, without the arms. Then each sleeve for itself around its arm: at the shoulder it goes along with the trunk. parts: (points, directions, 0 trunk 1 left arm 2 right arm)."""
    P,N,W=parts;OWN=np.arange(len(P))<c['own'];TR=(W==0)|((P[:,2]>1.33)&OWN);print('   points',TR.sum());at=np.full(len(v),-1);x=v.copy();m=lab<=0;at[m]=np.arange(m.sum());f=F[m[F[:,:3]].all(1)][:,:3];x[m]=fit(v[m],np.c_[at[f],np.full(len(f),-1)],Under([(P[TR],N[TR])]),near,c.get('snug',()));d=x-v;top=np.flatnonzero(lab==-1);t=cKDTree(v[top])
    for s,k in((1,1),(-1,2)):
        m=lab==k;l,i=t.query(v[m],k=12);w=1/(l+.01)**2;w/=w.sum(1,keepdims=True);h=1-np.clip((1.30-v[m][:,2])/.16,0,1);h=h*h*(3-2*h);y=v[m]+np.einsum('ij,ija->ia',w,d[top[i]])*h[:,None];at[:]=-1;at[m]=np.arange(m.sum());f=F[m[F[:,:3]].all(1)][:,:3];u=(W==k)&OWN;x[m]=fit(y,np.c_[at[f],np.full(len(f),-1)],Under([(P[u],N[u])]),c.get('sleeve',near),turns=10,deep=.02)
    # the seam between both is drawn even
    L,_=lap(len(v),F);A=-L+diags(L.diagonal());A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A;edge=np.zeros(len(v),bool);q=F[:,:3];mix=(lab[q].max(1)!=lab[q].min(1));edge[q[mix].ravel()]=True
    for _ in range(3):edge|=(A@edge.astype(float))>0
    mv=x-v
    for _ in range(25):mv=np.where(edge[:,None],.4*mv+.6*(A@mv),mv)
    return v+mv
def tight(v,F,lab,parts,near,turns=16):
    """Gloves: every finger only looks at its own finger, the palm at the palm."""
    P,N,W=parts;L,_=lap(len(v),F);A=-L+diags(L.diagonal());A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A;x=v.copy();U={k:Under([(P[(W==k)|(W==0)] if k else P,N[(W==k)|(W==0)] if k else N)]) for k in np.unique(lab)}
    for r in range(turns):
        d=np.zeros_like(x)
        for k,u in U.items():m=lab==k;s,n,q=u(x[m]);d[m]=(np.maximum(near-s,0)*(q<.05))[:,None]*n
        for _ in range(3 if r<turns-3 else 0):e=A@d;l=np.linalg.norm(d,axis=1,keepdims=True);d=np.where(np.linalg.norm(e,axis=1,keepdims=True)>l,e,.5*d+.5*e)
        x+=d*(.7 if r<turns-3 else 1.)
        if r<turns-4:x+=.25*(A@(x-v)-(x-v))
    return x
def onto(v,V,T,out=.0005):
    import trimesh
    q,_,f=trimesh.proximity.closest_point(trimesh.Trimesh(V,T,process=False),v);n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])[f];return q+out*n/np.linalg.norm(n,axis=1,keepdims=True)
if __name__=='__main__':
    n=sys.argv[1];z=np.load(n+'_low.npz');arm=O2[n]['arm'];b,M,_=her(arm);P,N=dense_points(b,TRI);side=np.where(ISARM,np.where(V0[:,0]>0,1,2),0);W=np.concatenate([side]+[side[TRI].max(1)]*4);hp=dense_points(HEAD,HTRI[np.isin(HTRI,np.flatnonzero(HEAD[:,2]>0)).all(1)]);out={};done={}
    dm=np.array(R.names)[R.bone[np.arange(len(b)),R.weight.argmax(1)]];fing=np.array([next((i+1 for i,q in enumerate(('Thumb','Index','Middle','Ring','Little')) if q in d),0 if 'Hand' in d or 'LowerArm' in d else 9) for d in dm])
    for p,c in C2[n].items():
        F=z[p+'.f'];v=z[p+'.v'];U=[(P,N,W),(*hp,np.zeros(len(hp[0]),int))]+[done[q] for q in c.get('over',())]
        if c.get('hull'):h=hull(b[~ISARM]);U.append((*h,np.zeros(len(h[0]),int)))
        if c.get('wrap'):q=done[c['wrap']][0];h=hull(q,top=q[:,2].max(),step=.006);k=h[0][:,2]>.80;U.append((h[0][k],h[1][k],np.zeros(k.sum(),int)))
        a=[np.concatenate([u[k] for u in U]) for k in range(3)]
        if c.get('part')=='trunk':k=a[2]==0;a=[q[k] for q in a]
        if c.get('keep'):x=v.copy()
        elif p=='suit':S0=np.load('suit.npz');x=onto(v,S0['v'],S0['t'])
        elif p[:-2]=='glove':k=(np.isin(np.r_[fing,fing[TRI].max(1),fing[TRI].max(1),fing[TRI].max(1),fing[TRI].max(1)],range(6)))&(P[:,0]*(1 if p[-1]=='L' else -1)>.15);x=tight(v,F,z[p+'.finger'],(P[k],N[k],np.r_[fing,fing[TRI].max(1),fing[TRI].max(1),fing[TRI].max(1),fing[TRI].max(1)][k]),c['near'])
        elif c.get('limbs'):c['own']=len(U[0][0]);x=limbs(v,F,z[p+'.lab'],c,a,c['near'])
        else:x=fit(v,F,Under([(a[0],a[1])]),c['near'],c.get('snug',()),deep=c.get('deep',.045))
        s,_,d=Under([(a[0],a[1])])(x);print('Q',n,p,'moved mm',np.percentile(np.linalg.norm(x-v,axis=1)*1e3,[50,95,100]).round(1),'under %.2f%%'%(100*(s[d<.05]<0).mean() if (d<.05).any() else 0),'least mm',round(s[d<.05].min()*1e3,1),flush=True);out[p+'.x']=x;t=tris(F);k=dense_points(x,t);lb=z[p+'.lab'] if p+'.lab' in z.files else np.zeros(len(x),int);lb=np.where(lb<0,9,lb);done[p]=(*k,np.concatenate([lb]+[lb[t].max(1)]*4))
    np.savez(n+'_x.npz',**out)
