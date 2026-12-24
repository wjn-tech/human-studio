"""joint fit of one face to the original picture and the approved 45 and 90 degree views"""
from mv8 import *
import sys,time
def ear_shift(k,v,p90,lim=(.9,1.12),tuck=0.):
    """move the whole ear (rigidly, with size) to where the side view shows it; the skin around follows smoothly"""
    S_=T8.S90[k];q=cls8(v,p90);e=np.exp(p90[3]);R3=Ro.from_rotvec(p90[:3]).as_matrix();E_=EARV[1];zt=q[E_['top'],1].mean()/e;zl=q[LB[1],1]/e;yb=q[E_['back'],0].mean()/e
    Tz,Lz=(tgt(S_['etop'])[0,1] if S_['etop'] else None),tgt(S_['lobe'])[0,1];By=tgt(S_['eback'])[0,0]
    if k=='SilverLong':Lz=tgt((835,705))[0,1]
    sc=np.clip((Tz-Lz)/(zt-zl)/e,lim[0],lim[1]) if Tz is not None else 1.;dz=((Tz+Lz)/2/e-(zt+zl)/2 if Tz is not None else Lz/e-zl);dy=np.clip(By/e-yb,-9,9)
    m=EARM;c=v[MV][m&(v[MV,0]>0)].mean(0);dy=dy-(v[E_['back'],1].mean()-c[1])*(sc-1);dz=dz
    # deep ear only: protruding part
    K_,ar=lap(v[MV]);V=v[MV];B=K_.T@sp.diags(1/ar)@K_;front=np.where((V[:,1]<14)&(V[:,2]>-120)|(np.abs(V[:,0])<38),1.,0)+(V[:,2]<-140)+(V[:,1]>125)+(V[:,2]>62);w=20.*m*ar+20.*np.clip(front,0,1)*ar;cz=c.copy();T=np.zeros((n,3));T[m]=(V[m]-c*np.array([0,1,1])-np.array([1,0,0])*V[m,:1])*(sc-1);ax_=np.abs(V[m,0]);T[m,0]=-np.sign(V[m,0])*tuck*np.maximum(ax_-71,0);T[m,1]+=dy;T[m,2]+=dz
    lu=sl.splu((sp.diags(w+1e-6)+8.*B).tocsc());d=np.stack([lu.solve(w*T[:,j]) for j in range(3)],1);o=v.copy();o[MV]+=d;print(f'   ear {k}: down {-dz:.1f} back {dy:.1f} size {sc:.2f}',flush=True);return symm6(o)
def cams(k,v,prev=None,verb=True):
    P={};X={};P[45],X[45]=fitpose(k,45,v,x0=prev and prev[45],verb=verb);r=np.log(T8.CR[k,45][2]/T8.CR[k,90][2]);P[90],X[90]=fitpose(k,90,v,x0=prev and prev[90],ls=P[45][3]+r,verb=verb);return P,X
def front_items(k,v,p):
    """original picture as generic items, in units of S1 scale"""
    s=S1[k]['sc'];o=[]
    for (t,b,Cc,gg,nn,w1,w2) in eye_targets(k)+mouth_targets(k,v,p,s):
        for j in range(len(t)):
            o.append((t[j],b[j],Cc[j]*fl8/s,nn[j]*fl8,w2))
            if w1>1:o.append((t[j],b[j],Cc[j]*fl8/s,gg[j]*fl8,w1))
    for j in NOSE:
        if ok0[j] and WT[k][j]>0:
            for a in(np.array([1.,0]),np.array([0,1.])):o.append((T0[j],B0_[j],(to2d(ref[k])+np.array(S1[k]['cor']))[j]/s,a,.3))
    return o
def fitfront(k,v,p,rounds=3):
    s=S1[k]['sc'];p0=np.array(p,float);p=p0.copy()
    for r in range(rounds):
        its=front_items(k,v,p);Q=np.stack([(np.asarray(i[1])[:,None]*v[np.asarray(i[0])]).sum(0) for i in its]);C=np.stack([i[2] for i in its]);D=np.stack([i[3] for i in its]);w=np.array([i[4] for i in its]);R3=Ro.from_rotvec(p[:3]).as_matrix();J_=JAW6[k]*fl8/s;Jp=(J_-p[4:6])/np.exp(p[3]);Cc=(np.array([0,-18.,-52.])@R3.T)[[0,2]];th=np.arctan2(Jp[:,1]-Cc[1],Jp[:,0]-Cc[0]);r1=jaw(v,R3,Cc,th);H=Cc+np.stack([np.cos(th),np.sin(th)],1)*np.nan_to_num(r1)[:,None];tg_=np.gradient(J_,axis=0);tg_/=np.linalg.norm(tg_,axis=1)[:,None]+1e-9;jn=np.stack([-tg_[:,1],tg_[:,0]],1);vm=v[MV]@R3.T;kt=cKDTree(vm[:,[0,2]]);ok=np.isfinite(r1)&(np.abs(r1-np.hypot(*(Jp-Cc).T))<14);iv=np.array([i[np.argmin(vm[i,1]+4*np.linalg.norm(vm[i][:,[0,2]]-h,axis=1))] for i,h in zip(kt.query(H,k=8)[1],H)]);Qj=v[MV[iv]]
        def res(z):
            q=p0+z*np.array([.05,.05,.05,.02,1,1]);d=((cls8(None,q,Q)-C)*D).sum(1);dj=((cls8(None,q,Qj)-J_)*jn).sum(1)[ok];f=lambda a:np.sign(a)*np.sqrt(4.5*(np.sqrt(1+(a/1.5)**2)-1));return np.r_[f(d)*w,f(dj)*.35,z*.4]
        p=p0+LSQ(res,(p-p0)/np.array([.05,.05,.05,.02,1,1])).x*np.array([.05,.05,.05,.02,1,1])
    dR=(Ro.from_rotvec(p[:3])*Ro.from_rotvec(p0[:3]).inv()).magnitude()*57.3;print(f'   front camera {k}: turned {dR:.1f} deg, scale x{np.exp(p[3]-p0[3]):.3f}',flush=True);return p
def solve_face(k,p0,v0=None,rounds=4,log=True):
    t0=time.time();v=fair(V5(base_x(np.array(S1[k]['x']))),4.5) if v0 is None else v0;P,X=cams(k,v,verb=False)
    v=ear_shift(k,v,P[90],tuck=dict(Gold=.0,SilverShort=.22,SilverLong=.2,PurpleBlue=.12)[k]);P,X=cams(k,v,X,verb=False)
    for r in range(rounds):
        ex=lambda u:[(IT[a](k,u,P[a]),P[a]) for a in(90,45)]
        v,d,I=solve6(k,v,p0,lb=[9.,12.,14.][min(r,2)],it=[7,5,5][min(r,2)],wj=[.8,.7,.7][min(r,2)],prof=False,extra=ex);v=fair(v,[6.,5.,4.2][min(r,2)]);v=ear_shift(k,v,P[90],(.97,1.04)) if r<rounds-1 else v;p0=fitfront(k,v,p0);P,X=cams(k,v,X,verb=r==rounds-1);print(f'  round {r}',{a:round(b,2) for a,b in I.items()},'crease',ridge(v),round(time.time()-t0,1),flush=True)
    return v,P,X,p0
if __name__=='__main__':
    OLD=np.load('r8.npz')
    for k in(sys.argv[1:] or names):
        v,P,X,p0=solve_face(k,OLD[k+'_p']);np.savez(f'/home/claude/hs/work/s8_{k}.npz',v=v,p=p0,p45=P[45],p90=P[90],x45=X[45],x90=X[90]);draw(k,v,P,'mv1');cv2.imwrite(f'/home/claude/hs/renders/mv1f_{k}.jpg',draw0(k,v,p0,''),[1,92])
