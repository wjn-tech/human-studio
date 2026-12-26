"""All movements on the points of the R9 head. Writes expr.npz: names, deltas (float32, metres), helper weights."""
import time
from dt import *
from scipy.sparse.csgraph import connected_components as ccomp,dijkstra
t0=time.time();R0=Rg['R0'];F=H['F'];mat=H['mat'];nr=len(R0);nh=15553;tt=Rg['tt']
FT=np.concatenate([IT[(IT<11248).all(1)]]);kindT=FT;tv=X[FT];fn=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-20
def closest(p,a,b,c):
    """closest point of triangles (vectorised), barycentric"""
    ab,ac,ap=b-a,c-a,p-a;d1=(ab*ap).sum(-1);d2=(ac*ap).sum(-1);d00=(ab*ab).sum(-1);d01=(ab*ac).sum(-1);d11=(ac*ac).sum(-1);den=np.maximum(d00*d11-d01*d01,1e-24)
    v=(d11*d1-d01*d2)/den;w=(d00*d2-d01*d1)/den;ins=(v>=0)&(w>=0)&(v+w<=1)
    def seg(q0,q1):
        e=q1-q0;t=np.clip(((p-q0)*e).sum(-1)/np.maximum((e*e).sum(-1),1e-24),0,1);return t,((q0+e*t[...,None]-p)**2).sum(-1)
    t1,e1=seg(a,b);t2,e2=seg(a,c);t3,e3=seg(b,c);B1=np.stack([1-t1,t1,0*t1],-1);B2=np.stack([1-t2,0*t2,t2],-1);B3=np.stack([0*t3,1-t3,t3],-1);e=np.stack([e1,e2,e3],-1);k=e.argmin(-1);BB=np.where((k==0)[...,None],B1,np.where((k==1)[...,None],B2,B3));BB=np.where(ins[...,None],np.stack([1-v-w,v,w],-1),BB)
    q=a*BB[...,:1]+b*BB[...,1:2]+c*BB[...,2:];return BB,np.linalg.norm(q-p,axis=-1)
skinv=np.unique(F[np.isin(mat,(0,7,8))]);skinv=skinv[(skinv>=0)&(skinv<nh)];rn=normals(R0,RT[np.isin(Rm,(0,7,8))])
cen=tv.mean(1);_,j=cKDTree(cen).query(R0[skinv],k=40);BB,dd=closest(R0[skinv][:,None],tv[j][:,:,0],tv[j][:,:,1],tv[j][:,:,2]);okn=(rn[skinv][:,None]*fn[j]).sum(-1)>.35;dd=np.where(okn,dd,9.);k=dd.argmin(1);r=np.arange(len(skinv));mt_=FT[j[r,k]];mb=BB[r,k];md=dd[r,k]
good=md<.0009;print('skin points',len(skinv),'mapped',good.sum(),'worst mapped mm',md[good].max()*1e3)
# drop islands of the mapping deep inside the lips, nose and ears: a mapped point needs mostly mapped neighbours
e=np.concatenate([np.c_[F[:,i],np.where(F[:,(i+1)%F.shape[1]]>=0,F[:,(i+1)%F.shape[1]],F[:,0])] for i in range(F.shape[1])]);e=e[(e>=0).all(1)&(e[:,0]!=e[:,1])];e=np.unique(np.sort(e,1),axis=0);e=e[(e<nh).all(1)]
Ad=sp.csr_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nh,nh));gv=np.zeros(nh);gv[skinv[good]]=1
for _ in range(2):gv=gv*(np.asarray(Ad@gv).ravel()/np.maximum(np.asarray(Ad.sum(1)).ravel(),1)>.55)
known=gv>0;lookup=np.full(nh,-1);lookup[skinv]=np.arange(len(skinv))
# ---- parts of the mouth
def comps(sel):
    f=F[sel];q=np.concatenate([np.c_[f[:,i],f[:,(i+1)%4]] for i in range(4)]);q=q[(q>=0).all(1)];u=np.unique(q);m=np.full(nr,-1);m[u]=np.arange(len(u));k,l=ccomp(sp.coo_matrix((np.ones(len(q)),(m[q[:,0]],m[q[:,1]])),shape=(len(u),)*2),directed=False);return [u[l==i] for i in range(k)]
teeth=comps(mat==5);low=np.zeros(nr,bool);upp=np.zeros(nr,bool)
for sgn in (1,-1):
    T_=sorted([q for q in teeth if R0[q,0].mean()*sgn>0],key=lambda q:R0[q,2].mean()+.42*0);Y=np.array([R0[q,1].mean() for q in T_]);z=np.array([R0[q,2].mean() for q in T_]);res=z-np.polyval(np.polyfit(Y,z,1),Y);o=np.argsort(res)
    for i in o[:8]:low[T_[i]]=1
    for i in o[8:]:upp[T_[i]]=1
inner=np.unique(F[mat==6]);inner=inner[inner>=0]
W=Ad.copy();el=np.linalg.norm(R0[e[:,0]]-R0[e[:,1]],axis=1);Ge=sp.csr_matrix((np.r_[el,el],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nh,nh))
dl=dijkstra(Ge,indices=np.flatnonzero(low[:nh]),min_only=True);du=dijkstra(Ge,indices=np.flatnonzero(upp[:nh]),min_only=True);isin=np.zeros(nh,bool);isin[inner]=1;gumL=isin&(dl<.0028)&(dl<du);gumU=isin&(du<.0028)&(du<=dl);lipv=np.zeros(nh,bool);lipv[np.unique(F[mat==7][:,:4])]=1;gumL&=~lipv;gumU&=~lipv
known[isin]=False
print('lower teeth',low.sum(),'upper',upp.sum(),'gums',gumL.sum(),gumU.sum(),'known skin',known.sum(),'free',(~known&~low[:nh]&~upp[:nh]&~gumL&~gumU).sum())
# ---- neck edge and eyeballs stay
ring=np.unique(np.concatenate([p[p>=0][p[p>=0]<nh] for p in F[(F>=nh).any(1)]]));dr=dijkstra(Ge,indices=ring,min_only=True);dr=np.where(np.isfinite(dr),dr,1.);fade=np.clip((dr-.004)/.03,0,1);fade=fade*fade*(3-2*fade)
ball=np.unique(F[np.isin(mat,(1,2,3,4))]);ball=ball[(ball>=0)&(ball<nh)];isb=np.zeros(nh,bool);isb[ball]=1
# ---- filling: bilaplacian on the edges, with inverse lengths
wl=1/np.maximum(el,2e-4);Wl=sp.csr_matrix((np.r_[wl,wl],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nh,nh));dg=np.asarray(Wl.sum(1)).ravel();Lr=sp.diags(1/np.maximum(dg,1e-9))@(sp.diags(dg)-Wl);K_=(Lr.T@Lr+Lr.T@sp.diags(np.full(nh,.02))@Lr*0+1e-3*(sp.diags(dg)-Wl)*1e-3).tocsr()
fixv=known|low[:nh]|upp[:nh]|gumL|gumU|isb;fr=np.flatnonzero(~fixv);fx=np.flatnonzero(fixv);LU=splu((K_[fr][:,fr]+sp.eye(len(fr))*1e-9).tocsc());Kfx=K_[fr][:,fx]
def fill(d):
    d=d.copy();d[fr]=LU.solve(-(Kfx@d[fx]));return d
# ---- rigid jaw from the scan teeth
def rigid(A,B_):
    a,b=A.mean(0),B_.mean(0);U,_,V=np.linalg.svd((B_-b).T@(A-a));d=np.diag([1,1,np.sign(np.linalg.det(U@V))]);R=U@d@V;return R,b-R@a
tl=np.arange(19247,21451);sm=lambda v:s*v@Q.T+tt
def jaw(nm):
    R,b=rigid(sm(IN[tl]),sm(IN[tl]+IE[nm][tl]));return R,b
# mirror
mir=cKDTree(R0[:nh]*[-1,1,1]).query(R0[:nh]);print('mirror error mm',mir[0].max()*1e3);mir=mir[1]
def sample(delta):
    d3=transfer(delta)-X[:nv];d=np.zeros((nh,3));g=np.flatnonzero(known);q=lookup[g];d[g]=(d3[mt_[q]]*mb[q][...,None]).sum(1)*fade[g,None];return d
if __name__=='__main__':
    names=[k for k in IE if not k.startswith('Pupil')];out={}
    for nm in names:
        d=sample(E[nm])
        if nm.startswith('jaw'):
            R,b=jaw(nm);q=low[:nh]|gumL;d[q]=R0[:nh][q]@R.T+b-R0[:nh][q]
        out[nm]=fill(d)
    # both sides the same: average of a shape and the mirrored twin
    flip=lambda d:d[mir]*[-1,1,1]
    pair={n:(n[:-2]+'_R' if n.endswith('_L') else n[:-2]+'_L' if n.endswith('_R') else {'jawLeft':'jawRight','jawRight':'jawLeft','mouthLeft':'mouthRight','mouthRight':'mouthLeft'}.get(n,n)) for n in names}
    sym={n:(out[n]+flip(out[pair[n]]))/2 for n in names};R,b=jaw('jawOpen');ang=np.degrees(np.arccos((np.trace(R)-1)/2));piv=np.linalg.lstsq(np.eye(3)-R+0*R,b,rcond=1e-3)[0];print('jaw turn',ang.round(1),'degrees, axis through',piv.round(4))
    np.savez_compressed('expr.npz',names=np.array(names),D=np.stack([sym[n] for n in names]).astype(np.float32),low=low[:nh],upp=upp[:nh],gumL=gumL,gumU=gumU,inner=isin,mir=mir,fade=fade,R0=R0,jawR=R,jawb=b,ball=isb,lips=lipv,known=known);print('done',round(time.time()-t0,1),'s')
