"""Make data/Soft_R6.npz and .json: the cage of the soft tissue.
    python build/build_cage.py [OUT_FOLDER]          NumPy and SciPy, about 3 minutes

1. Where is she soft: from the approved tissue data of R4 (mobility, thickness, volume groups) and the reach of all chest shapes.
2. Nodes on the skin, evenly spread along the surface (1.45 cm apart on the chest, 2.4 to 2.9 cm elsewhere), triangles between them, two layers below, cut into tetrahedra.
3. How every skin point follows the nodes, what can touch what, which muscle swells where."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

HERE = Path(__file__).resolve().parents[1]; R = str(HERE.parent); sys.path[:0] = [str(HERE), R+'/08_R4_Tissue', R+'/11_Rig_R5']; sys.dont_write_bytecode = True
from rig import motion as MO                                                               # noqa: E402
from rig.core import Flesh, Rig                                                             # noqa: E402
from tissue.layer import load                                                               # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else str(HERE/'data'); m, rig, flesh = load(), Rig(), Flesh(); TRI = np.asarray(m.tri)


def body(**t):
    t = {'model_figure': 1., **t}; return np.asarray(m.deform({}, t)[0], float).copy(), np.asarray(m.deform({}, {'model_figure': 1.})[0], float).copy()


z=np.load(R+'/08_R4_Tissue/data/Tissue_Fields_R4.npz');v,frame=body();N=len(v)
E=np.unique(np.sort(np.concatenate([TRI[:,[0,1]],TRI[:,[1,2]],TRI[:,[2,0]]]),1),axis=0);L=np.linalg.norm(v[E[:,0]]-v[E[:,1]],axis=1);G=coo_matrix((np.r_[L,L],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(N,N)).tocsr()
mob=z['tissue__mobility'];vol={k[8:]:z[k] for k in z.files if k.startswith('volume__')}
# smooth the mobility a little along the skin
deg=np.asarray((G>0).sum(1)).ravel();P=csr_matrix(((G>0).multiply(1/deg[:,None])));ms=mob.copy()
for _ in range(6):ms=.5*ms+.5*(P@ms)
thk=z['tissue__thickness_mm'].copy()/1000
for _ in range(20):thk=.5*thk+.5*(P@thk)
s=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
_lo=body(breast_size=-1.)[0];_d=np.maximum(np.linalg.norm(body(bust=1.)[0]-_lo,axis=1)*.7,np.linalg.norm(body(breast_size=1.)[0]-_lo,axis=1));breast={q:_d*((v[:,0]>0)==(q=='L')) for q in 'LR'}
print({q:(int((b>.003).sum()),b.max().round(4)) for q,b in breast.items()})
br=np.maximum(breast['L'],breast['R'])
for _ in range(3):br=.5*br+.5*(P@br)
core=s((br-.0025)/.012)
# the breast does not end at its edge: skin and fat around it are drawn along, up to the collarbone, the armpit and the breastbone
ringd=np.full(N,9.)
for q_ in (1,-1):
    ringd=np.minimum(ringd,dijkstra(G,directed=False,indices=np.flatnonzero((core>.5)&(v[:,0]*q_>0)),min_only=True,limit=.13))
_low=s((1.215-v[:,2])/.04);_far=s(1-ringd/.075)*(1-_low)+1.45*s(1-ringd/.115)*_low          # under the breast the skin of the ribs goes with it, further down than above
ring=.62*_far*s((.168-abs(v[:,0]))/.02)*s((1.425-v[:,2])/.03)*s((v[:,2]-1.085)/.05)*s((.035-v[:,1])/.04)
inb=np.maximum(core,ring)
SIDE=np.where(v[:,0]>0,1,2)
ab=vol['abdomen'];hip=np.maximum.reduce([vol['gluteal_L']+vol['thigh_L'],vol['gluteal_R']+vol['thigh_R']]);arm=np.maximum(vol['upper_arm_L'],vol['upper_arm_R']);calf=np.maximum(vol['lower_leg_L'],vol['lower_leg_R'])
soft=s((ms-.10)/.45)
_half=lambda q:s((v[:,0]*q+.012)/.024)                             # the two sides pass into each other over the breastbone, or the skin there would fold between two moving breasts
_sd=lambda q:inb*_half(q)
A={'chest':(_sd(1),.0165),'chest2':(_sd(-1),.0165),'belly':(soft*s(ab*2)*(1-inb),.027),'hips':(soft*s(hip*2),.029),'arms':(soft*s(arm*2)*(abs(v[:,0])>.17)*s((.36-abs(v[:,0]))/.03),.024),'calves':(soft*s(calf*2)*s((v[:,2]-.17)/.05),.026)}
area=np.zeros(N);n_=np.cross(v[TRI[:,1]]-v[TRI[:,0]],v[TRI[:,2]]-v[TRI[:,0]]);ta=np.linalg.norm(n_,axis=1)/2
for k in range(3):area+=np.bincount(TRI[:,k],ta/3,N)
def nearest(src,lim=np.inf,sub=None):
    d,_,lab=dijkstra(G if sub is None else sub,directed=False,indices=src,return_predecessors=True,min_only=True,limit=lim);return d,lab
nodes=[];free=[];reg=[];tris=[]
def build(name,a,h):
    dom=np.flatnonzero(a>.06);Gs=G[dom][:,dom];nc,lab=connected_components(Gs,directed=False);out=[]
    for c in range(nc):
        i=dom[lab==c]
        if len(i)<60 or a[i].max()<.5:continue
        # one extra ring wide enough to hold the boundary nodes
        d,_=nearest(i[:],h*1.3);i=np.flatnonzero(d<h*1.05);S=G[i][:,i];n=max(8,int(round(area[i].sum()/(.866*h*h))));src=[int(np.argmin(np.linalg.norm(v[i]-v[i].mean(0),axis=1)))];dist=dijkstra(S,directed=False,indices=src[0])
        while len(src)<n:
            j=int(np.argmax(dist));src.append(j);dist=np.minimum(dist,dijkstra(S,directed=False,indices=j,limit=dist[j]*1.01))
        src=np.array(src)
        for _ in range(14):                                         # Lloyd: every node moves to the middle of its cell
            d,_,l=dijkstra(S,directed=False,indices=src,return_predecessors=True,min_only=True);w=area[i];q=np.stack([np.bincount(np.searchsorted(np.sort(src),l),w*v[i,k],len(src)) for k in range(3)],1)/np.bincount(np.searchsorted(np.sort(src),l),w,len(src))[:,None];ss=np.sort(src);new=[]
            for k,g in enumerate(ss):
                m_=np.flatnonzero(l==g);new.append(m_[np.argmin(np.linalg.norm(v[i[m_]]-q[k],axis=1))])
            new=np.unique(new)
            if len(new)==len(src) and (np.sort(new)==ss).all():break
            src=new
        d,_,l=dijkstra(S,directed=False,indices=src,return_predecessors=True,min_only=True);full=np.full(N,-1);full[i]=i[l];T=full[TRI];ok=(T>=0).all(1)&(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]);T=T[ok];r=T.argmin(1);T=np.stack([T[np.arange(len(T)),(r+k)%3] for k in range(3)],1);T=np.unique(T,axis=0)
        out.append((i[src],T))
    return out
if True:
    C=[]
    for k,(a,h) in A.items():
        for t,(n,T) in enumerate(build(k,a,h)):
            k=k[:5] if k.startswith('chest') else k
            e=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1);u,c=np.unique(e,axis=0,return_counts=True);print(k,t,'nodes',len(n),'tris',len(T),'edges shared by 1/2/3+',[(c==1).sum(),(c==2).sum(),(c>2).sum()],'free',(a[n]>.25).sum(),'x',v[n,0].mean().round(2),'edge mm',np.percentile(np.linalg.norm(v[u[:,0]]-v[u[:,1]],axis=1)*1000,[5,50,95]).round(1));C.append((k,a,n,T))


parts=['chest_L','chest_R','belly','hips','arm_L','arm_R','calf_L','calf_R']
def nm(k,n):
    s='L' if v[n,0].mean()>0 else 'R';return {'chest':'chest_'+s,'belly':'belly','hips':'hips','arms':'arm_'+s,'calves':'calf_'+s}[k]
node=[];tri=[];part=[];amount=[];free=[];o=0;spr=[]
for k,a,n,T in C:
    q=np.full(N,-1);q[n]=np.arange(len(n));t=q[T];e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);u,c=np.unique(e,axis=0,return_counts=True);rim=np.zeros(len(n),bool);rim[u[c==1]]=True;used=np.zeros(len(n),bool);used[t]=True
    node.append(n);tri.append(t+o);part.append(np.full(len(n),parts.index(nm(k,n))));amount.append(a[n]);free.append((a[n]>.12)&~rim&used)
    # spread weights: smooth bumps around every node, along the skin
    h={'chest':.0165,'belly':.027,'hips':.029,'arms':.024,'calves':.026}[k];r=2.1*h;D=dijkstra(G,directed=False,indices=n,limit=r);D[~np.isfinite(D)]=9;w=np.clip(1-D/r,0,1)**4*(1+4*np.clip(D/r,0,1));w=w.T;on=np.flatnonzero(w.sum(1)>1e-3);spr.append((on,w[on],o));o+=len(n)
node=np.concatenate(node);tri=np.concatenate(tri);part=np.concatenate(part);amount=np.concatenate(amount);free=np.concatenate(free);n=len(node)
# the bumps blur: solve for weights that hit the node values. W = K (K_nodes)^-1, then keep the 12 largest
K=8+4;allv=np.unique(np.concatenate([s[0] for s in spr]));SV=[];SN=[];SW=[]
for (on,w,o0),(k,a,ns,T) in zip(spr,C):
    w=w/w.sum(1,keepdims=True);pos=np.searchsorted(on,ns);Kn=w[pos];W=w@np.linalg.inv(.35*np.eye(len(ns))+.65*Kn)
    j=np.argsort(-abs(W),1)[:,:K];ww=np.take_along_axis(W,j,1);ww*=(W.sum(1)/ww.sum(1))[:,None]*1.
    # fade out where the soft area ends
    SV.append(on);SN.append(j+o0);SW.append(ww*np.clip(a[on]/.12,0,1)[:,None] if k!='chest' else ww*(np.clip(inb[on]/.10,0,1)*_half(1 if v[ns,0].mean()>0 else -1)[on])[:,None])
# body vertices that belong to two parts get the sum: join to one table of 16
tab={}
for on,j,w in zip(SV,SN,SW):
    for i,a_,b_ in zip(on,j,w):tab.setdefault(int(i),[]).append((a_,b_))
sv=np.array(sorted(tab));sn=np.zeros((len(sv),K),int);sw=np.zeros((len(sv),K))
for r_,i in enumerate(sv):
    a_=np.concatenate([x[0] for x in tab[i]]);b_=np.concatenate([x[1] for x in tab[i]]);j=np.argsort(-abs(b_))[:K];sn[r_,:len(j)]=a_[j];sw[r_,:len(j)]=b_[j]
print('nodes',n,'free',free.sum(),'body vertices',len(sv),'two parts',sum(len(x)>1 for x in tab.values()))
# normals averaged over the neighbourhood of each node
D=dijkstra(G,directed=False,indices=node,limit=.03);nv=np.zeros((n,24),int);nw=np.zeros((n,24))
for i in range(n):
    j=np.argsort(D[i])[:240];j=j[np.isfinite(D[i][j])];j=j[::max(1,len(j)//24)][:24];nv[i,:len(j)]=j;nw[i,:len(j)]=1
br_=np.isin(part,[0,1]);depth=np.where(br_,.010+.014*(1-core[node]),np.clip(.72*thk[node],.008,.052))
# layers -> prisms -> tetrahedra, cut by node order so that neighbours fit
tet=[]
for l in (0,1):
    t=np.sort(tri,1);fl=np.array([np.linalg.det(np.eye(3)[np.argsort(np.argsort(x))]) for x in tri])
    A_,B_=t+l*n,t+(l+1)*n
    tet+=[np.c_[A_[:,0],A_[:,1],A_[:,2],B_[:,2]],np.c_[A_[:,0],A_[:,1],B_[:,2],B_[:,1]],np.c_[A_[:,0],B_[:,1],B_[:,2],B_[:,0]]]
tet=np.concatenate(tet)
# below the skin of the other parts one layer is enough: their cells reach from the skin to the deep layer
one=~np.isin(part[tri[:,0]],[0,1]);k6=np.tile(one,6);first=np.repeat(np.arange(6)<3,len(tri));tet=np.concatenate([tet[~k6],np.where(tet[k6&first]>=n,tet[k6&first]+n,tet[k6&first])])
J=rig.rest(frame);ang,root=MO.solve(rig,J,MO.POSES['Standing']);M=rig.pose(J,ang,root);bn,wn=rig.bone[node],rig.weight[node];TT=np.einsum('vk,vkij->vij',wn,M[bn])[:,:,:3];sg=np.einsum('vji,j->vi',np.array([np.linalg.svd(q)[0]@np.linalg.svd(q)[2] for q in TT]),np.array([0,0,-9.81]))
firm=1+1.6*np.clip(np.maximum(vol['thigh_L'],vol['thigh_R'])[node]*1.3-.15,0,1)*(part==3)
# points all over the body that can touch the soft parts, and which nodes they may touch: not their own neighbourhood
allG=G;src=[int(node[0])];dist=np.linalg.norm(v-v[src[0]],axis=1)
while len(src)<1500:
    j_=int(dist.argmax());src.append(j_);dist=np.minimum(dist,np.linalg.norm(v-v[j_],axis=1))
tv=np.array(src);pn=np.array([vol[k][tv] for k in vol]).argmax(0);names=list(vol);near=dijkstra(G,directed=False,indices=tv,limit=.30)[:,node].T
kind=lambda s:np.array([s in names[q] for q in pn]);tL=v[tv,0]>0;nL=v[node,0]>0;may=np.zeros((n,len(tv)),bool);chest_=np.isin(part,[0,1]);belly_=part==2;hips_=part==3;arms_=np.isin(part,[4,5]);calf_=part>=6;hand=kind('hand')|kind('forearm');uarm=kind('upper_arm');leg=kind('thigh');low=kind('lower_leg');trunk=kind('thorax')|kind('abdomen')|kind('pelvis')|kind('gluteal');bre=kind('breast')
may|=chest_[:,None]&(hand|uarm|(bre&(tL!=nL[:,None])));may|=belly_[:,None]&(hand|uarm|leg);may|=hips_[:,None]&(hand|((leg|low)&(tL!=nL[:,None]))|low);may|=arms_[:,None]&(trunk|bre);may|=calf_[:,None]&(leg|(low&(tL!=nL[:,None])))
may&=~np.isfinite(near);solid=(kind('hand')|kind('forearm')|kind('foot')).astype(np.float32);print('touch points',len(tv),'pairs',may.sum())
# muscles that swell when they work: share of each muscle at each node, strongest in the middle of the muscle
MU={'biceps':('biceps','brachialis'),'triceps':('triceps_lateral','triceps_long'),'deltoid':('deltoid',),'quads':('rectus_femoris','vastus_lateralis','vastus_medialis'),'hamstrings':('biceps_femoris','semitendinosus'),'glutes':('gluteus_maximus',),'calves':('gastrocnemius_medial','gastrocnemius_lateral'),'abs':('rectus_abdominis',)}
mus=[]
for k,ms_ in MU.items():
    for q_ in 'LR':
        f_=np.clip(sum(z[f'muscle__{x}_{q_}'] for x in ms_),0,1)
        for _ in range(12):f_=.5*f_+.5*(P@f_)
        mus.append(s((f_[node]-.25)/.6))
mus=np.array(mus)
d=dict(touch_vertex=tv.astype(np.int32),touch_bone=rig.bone[tv].astype(np.int16),touch_weight=rig.weight[tv].astype(np.float32),touch_may=np.packbits(may,axis=1),touch_solid=solid,muscle=mus.astype(np.float32),firm=firm.astype(np.float32),node=node.astype(np.int32),tri=tri.astype(np.int16),part=part.astype(np.int8),amount=amount.astype(np.float32),free=free,tet=tet.astype(np.int16),depth=depth.astype(np.float32),normal_vertex=nv.astype(np.int32),normal_weight=nw.astype(np.float32),normal_tri=TRI.astype(np.int32),skin_bone=bn.astype(np.int16),skin_weight=wn.astype(np.float32),stand_gravity=sg.astype(np.float32),vertices=np.int64(N),skin_vertex=sv.astype(np.int32),spread_node=sn.astype(np.int16),spread_weight=sw.astype(np.float32))
at=np.full(N,-1);at[node]=0
for (k,s_),(i,dd) in flesh.shape.items():
    look=np.full(N,-1);look[i]=np.arange(len(i));q=look[node];on=np.flatnonzero(q>=0)
    if len(on):d[f'{k}_{s_}.i']=on.astype(np.int16);d[f'{k}_{s_}.d']=dd[q[on]].astype(np.float32)
# turn tets so that their volume is positive on the start figure
np.savez_compressed(OUT+'/Soft_R6.npz',**d)
V={'chest':dict(shear=100.,bulk=32.,press=1.,layers=[9.,.12],mound=[.15,.6],slip=[.05,.1],damping=6.,limit=1.2,whole=.4,middle=1.,gravity=1.,edge=4.,under=-.8,sling=[1500.,.006,250.,.020,120.],by_weight=[[1.3,1.55,1.85,2.7],[2.3,1.3,.9,1.]],stay=[[1.3,1.65],[1500.,0.]]),'belly':dict(shear=440.,bulk=2.,damping=12.,limit=.5,gravity=1.),'hips':dict(shear=2600.,bulk=2.,damping=9.,limit=.45,gravity=1.),'arm':dict(shear=380.,bulk=2.,damping=9.,limit=.5,gravity=1.),'calf':dict(shear=5000.,bulk=2.,damping=11.,limit=.4,gravity=1.)}
json.dump(dict(schema='human-studio-soft-r6/1',parts=parts,values={p:V[p.split('_')[0]] for p in parts},edge=6.,muscles=[k+'_'+q_ for k in MU for q_ in 'LR'],swell=dict(biceps=.0045,triceps=.002,deltoid=.002,quads=.0035,hamstrings=.003,glutes=.003,calves=.0045,abs=.0015)),open(OUT+'/Soft_R6.json','w'),indent=1)
from soft.solver import Soft
S=Soft(OUT);lean=body(breast_size=-1.)[0];X=S.rest(v,lean);t=tet;D_=np.stack([X[t[:,k]]-X[t[:,0]] for k in(1,2,3)],2);neg=np.linalg.det(D_)<0;t[neg]=t[neg][:,[0,2,1,3]];d['tet']=t.astype(np.int16);np.savez_compressed(OUT+'/Soft_R6.npz',**d)
S=Soft(OUT);S.fit(v,lean);print('tets',len(t),'turned',neg.sum(),'flat',S.bad);print({k:x.round(2) for k,x in S.frequencies().items()});
print({p:(round(S.mass[np.tile(S.part,3)==i].sum(),2)) for i,p in enumerate(parts)})
