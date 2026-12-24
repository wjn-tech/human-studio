"""multi-view: cameras for the 45 and 90 degree pictures, and point/curve targets in them"""
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from dense6 import *
    import eyes5 as E5
import tr8 as T8
from scipy.optimize import least_squares as LSQ
SC8=6.3;fl8=np.array([1,-1.]);SKs=set(sk.tolist());EB=W5.eyeb
# ---- midline chain on the base mesh, forehead -> throat, with named vertices
def _chain():
    ok=np.zeros(NV,bool);f=Q4[np.isin(mt,[0,7])];ok[np.unique(f)]=1;c=np.where(ok&(np.abs(VA[:,0])<1e-3)&(VA[:,1]<78)&(VA[:,2]>-175)&(VA[:,2]<95))[0];E_={i:set() for i in c};S_=set(c.tolist())
    for q in f:
        for a,b in zip(q,np.roll(q,-1)):
            if a in S_ and b in S_:E_[a].add(b);E_[b].add(a)
    def walk(s,first):
        o=[s];p=first
        while p is not None:
            o.append(p);n_=[i for i in E_[p] if i not in o];p=n_[0] if n_ else None
        return o
    top=max((i for i in c if VA[i,1]<0),key=lambda i:VA[i,2]);nx=min(E_[top],key=lambda i:VA[i,2]);up=walk(top,nx);bot=min((i for i in c if VA[i,2]<-120),key=lambda i:VA[i,1]) ;return E_,up
_E,UPc=_chain()
def cls8(v,p,Q=None):
    R3=Ro.from_rotvec(p[:3]).as_matrix();q=(v if Q is None else Q)@R3.T;return np.exp(p[3])*q[:,[0,2]]+p[4:6]
def tgt(q):return np.atleast_2d(np.array(q,float))*fl8/SC8

UP8=UPc[:UPc.index(580)+1]
LO8=[579,5312,586,9155,587,7583,627,9938,619,8324,1345,7690,583,7949,571,7013,590,9045,589,11504,1329,11509,568,5832,1328,10705,588,9678,625,4335,573,4266,609,7992,610]
LMV=dict(glab=5890,nas=561,tip=6622,sub=8557,ls=597,uf=11447,sto=580,lf=9155,li=619,sul=7949,pog=7013,men=568,thr=9678)
T8.P90['SilverShort']['c']=[(166,120),(170,160),(178,200),(187,235),(191,262)]+T8.P90['SilverShort']['c'];T8.P90['SilverShort']['lm'].update(glab=(169,150),nas=(191,262))
def _acc(P):return np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
LIPV=set(UP8[UP8.index(1344):])|set(LO8[:LO8.index(8324)+1])
def profile_items(k,v,p):
    """each centre-line vertex gets its own place on the traced profile (between the same named points)"""
    C=tgt(T8.prof(k));L=T8.P90[k]['lm'];q=cls8(v,p);u=_acc(C);at=lambda n:u[np.linalg.norm(C-tgt(L[n])[0],axis=1).argmin()];o=[]
    for chain,names_ in((UP8,['glab','nas','tip','sub','uf','sto']),(LO8,['sto','lf','sul','pog','men','thr'])):
        a=_acc(q[chain]);ix=[chain.index(LMV[n]) if not(chain is LO8 and n=='sto') else 0 for n in names_];kn=a[ix];ku=np.array([at(n) for n in names_]);
        # beyond the last named point continue at the same scale
        t=np.interp(a,kn,ku);t=np.where(a<kn[0],ku[0]-(kn[0]-a),t);t=np.where(a>kn[-1],ku[-1]+(a-kn[-1]),t);ok=(t>=0)&(t<=u[-1])
        for j in np.where(ok)[0]:
            c=np.array([np.interp(t[j],u,C[:,i]) for i in(0,1)]);g=np.array([np.interp(t[j]+1.,u,C[:,i])-np.interp(t[j]-1.,u,C[:,i]) for i in(0,1)]);g/=np.linalg.norm(g)+1e-9;hid=(k=='SilverShort' and chain is UP8 and t[j]<at('nas')+6);w=2.6*(.25 if hid else 1.)*(.55 if a[j]>kn[-1] else 1.)
            if chain[j] in LIPV:o.append(([chain[j]],[1.],c,np.array([1.,0]),2.2));continue
            o.append(([chain[j]],[1.],c,np.array([-g[1],g[0]]),w));o.append(([chain[j]],[1.],c,g,.55*(.4 if hid else 1)))
        for n,i in zip(names_,ix):
            if n in('tip','sub','sto','pog','men'):c=np.array([np.interp(at(n),u,C[:,i_]) for i_ in(0,1)]);o.append(([chain[i]],[1.],c,np.array([0,1.]),dict(tip=1.6,sub=.7,sto=.35,pog=.6,men=1.2)[n]))
    return o
def _poly(s,w,part=None):
    """lid margin from inner to outer corner as a dense line of surface points"""
    T,Bc=EA[s][w];Ti,Bi=EA[s][2];To,Bo=EA[s][3];T=np.vstack([Ti,T,To]);Bc=np.vstack([Bi,Bc,Bo]);t=[];b=[]
    for i in range(len(T)-1):
        for f in np.arange(6)/6:t.append(np.r_[T[i],T[i+1]]);b.append(np.r_[Bc[i]*(1-f),Bc[i+1]*f])
    return np.array(t),np.array(b)
LIDP={(s,w):_poly(s,w) for s in(1,-1) for w in(0,1)}
def curve_items(T,B,v,p,C,w,far_ok=2.5):
    """traced curve vs a line on the surface: only the distance across the line counts"""
    C=T8.dense(C,14.);C=tgt(C);q=cls8(None,p,np.einsum('ij,ijk->ik',B,v[T]));j=((C[:,None]-q[None])**2).sum(2).argmin(1);g=np.gradient(C,axis=0);g/=np.linalg.norm(g,axis=1)[:,None];o=[]
    for a in range(len(C)):
        if j[a] in(0,len(q)-1):continue
        o.append((T[j[a]],B[j[a]],C[a],np.array([-g[a,1],g[a,0]]),w))
    return o
def pt(i,c,wx,wz,b=None):
    i=np.atleast_1d(i);b=np.ones(len(i))/len(i) if b is None else b;c=tgt(c)[0];o=[]
    if wx:o.append((i,b,c,np.array([1.,0]),wx))
    if wz:o.append((i,b,c,np.array([0,1.]),wz))
    return o
EARV={}
for _s in(1,-1):
    _x=VA[:,0]*_s;_m=np.where(np.isin(np.arange(NV),sk)&(_x>78)&(VA[:,1]>84)&(VA[:,1]<108)&(VA[:,2]<12)&(VA[:,2]>-45))[0];EARV[_s]=dict(top=_m[np.argsort(-VA[_m,2])[:3]],back=_m[np.argsort(-VA[_m,1])[:4]])
EARM=np.isin(MV,sk)&(np.abs(VA[MV,0])>65)&(VA[MV,1]>54)&(VA[MV,1]<113)&(VA[MV,2]>-57)&(VA[MV,2]<8)
def outline_items(v,p,C,w,span=4.5,far=True,gap=16.,rmax=13.):
    """silhouette or depth edge of the model vs a traced outline; the pull is spread over an area"""
    R3=Ro.from_rotvec(p[:3]).as_matrix();e=np.exp(p[3]);X=(tgt(C)-p[4:6])/e;g=np.gradient(X,axis=0);g/=np.linalg.norm(g,axis=1)[:,None];N2=np.stack([g[:,1],-g[:,0]],1);N2=-N2 if N2[len(N2)//2,0]>0 else N2
    off=edge_find(v,R3,X,N2,rmax);vm=v[MV];q3=vm@R3.T;N_=normals(vm)@R3.T;gr=np.where((np.abs(N_[:,1])<.62)&np.isin(MV,sk))[0];kt=cKDTree(q3[gr][:,[0,2]]);o=[]
    for a in range(len(X)):
        if not np.isfinite(off[a]):continue
        H=X[a]+N2[a]*off[a];b=[i for i in kt.query_ball_point(H,span) if N_[gr[i]][[0,2]]@N2[a]>.35]
        if not b:continue
        i=gr[np.array(b)];i=i[q3[i,1]<q3[i,1].min()+gap];ww=np.exp(-((q3[i][:,[0,2]]-H)**2).sum(1)/(span*.6)**2);ww/=ww.sum();qm=e*(q3[i][:,[0,2]]*ww[:,None]).sum(0)+p[4:6];o.append((MV[i],ww,qm-N2[a]*np.clip(off[a],-6,6)*e,N2[a],w))
    return o,off
def jaw_items(v,p,C,w,nz=-.62):
    """soft jaw border: where the skin turns under"""
    R3=Ro.from_rotvec(p[:3]).as_matrix();C=T8.dense(C,30.);Y=tgt(C);g=np.gradient(Y,axis=0);g/=np.linalg.norm(g,axis=1)[:,None];nn=np.stack([-g[:,1],g[:,0]],1);nn*=np.sign(nn[:,1:2]);vm=v[MV];N_=normals(vm);q=cls8(None,p,vm);vis=(N_@R3.T)[:,1]<-.05;c=np.where(np.isin(MV,sk)&vis&(np.abs(N_[:,2]-nz)<.16)&(vm[:,2]<-45)&(vm[:,2]>-118)&(vm[:,1]<62))[0];o=[]
    if not len(c):return o
    for a in range(len(Y)):
        d=q[c]-Y[a];al=np.abs(d@g[a]);dn=d@nn[a];b=np.where((al<4.5)&(np.abs(dn)<12))[0]
        if len(b)<2:continue
        i=c[b];ww=np.exp(-(al[b]/3)**2);ww/=ww.sum();o.append((MV[i],ww,Y[a],nn[a],w))
    return o
def items90(k,v,p,pose=False):
    S_=T8.S90[k];o=profile_items(k,v,p);
    if S_['up']:o+=curve_items(*LIDP[1,0],v,p,S_['up'],2.)+curve_items(*LIDP[1,1],v,p,S_['lo'],2.)
    T,B=EA[1][3];o+=[(T[0],B[0],tgt(S_['out'])[0],np.array(d),w) for d,w in(((1.,0.),2.2),((0.,1.),2.))]
    q=cls8(v,p);W_=WINGV[1];o+=pt(W_[np.argsort(-q[W_,0])[:4]],S_['wb'],1.6,0);o+=pt(W_[np.argsort(q[W_,1])[:4]],S_['wl'],0,1.8);o+=pt(LCR,S_['mc'],2.4,1.6)
    if pose and S_['lobe']:o+=pt(LB[1],S_['lobe'],0,.8 if k in('Gold','SilverShort') else .4)
    if pose and S_['etop']:o+=pt(EARV[1]['top'],S_['etop'],0,.7)
    if pose and S_['eback']:o+=pt(EARV[1]['back'],S_['eback'],.8,0)
    if S_['jaw'] and not pose:o+=jaw_items(v,p,S_['jaw'],.5)
    return o
def items45(k,v,p,pose=False):
    S_=T8.S45[k];o=[];q=cls8(v,p)
    for e,s in(('R',1),('L',-1)):
        E_=S_[e];w=2.6 if s>0 else 1.6;o+=curve_items(*LIDP[s,0],v,p,E_['up'],w)+curve_items(*LIDP[s,1],v,p,E_['lo'],w*.9)
        for n,i in(('inn',2),('out',3)):
            if E_[n]:T,B=EA[s][i];o+=[(T[0],B[0],tgt(E_[n])[0],np.array(d),w) for d in((1.,0.),(0.,1.))]
        if E_.get('fold'):o+=curve_items(E5.AFOLD[0][8:-3],E5.AFOLD[1][8:-3],v,p,E_['fold'],1.)
    W_=WINGV[1];o+=pt(W_[np.argsort(-q[W_,0])[:4]],S_['wr'],2.,0);o+=pt(W_[np.argsort(q[W_,1])[:4]],S_['wl'],0,1.6);o+=pt(LMV['sub'],S_['sub'],.8,1.6);o+=pt(LCR,S_['mcn'],2.6,2.);o+=pt(LCL,S_['mcf'],1.4,1.4)
    for (T,B),n in((SU,'mup'),(SL_,'mlo')):o+=curve_items(T,B,v,p,S_[n],1.5)
    off=[]
    for C in split(S_['far']):a,b=outline_items(v,p,T8.dense(C,12.),.45);o+=a;off+=list(b)
    a,b=outline_items(v,p,T8.dense(S_['nose'],10.),.6,span=3.,gap=6.);o+=a
    if S_['jaw'] and not pose:o+=jaw_items(v,p,S_['jaw'],.5)
    if pose and S_['lobe']:o+=pt(LB[1],S_['lobe'],0,.4)
    return o
def split(L):
    o=[[]]
    for c in L:
        if c is None:o.append([])
        else:o[-1].append(c)
    return o
IT={90:items90,45:items45}
PR0={90:(np.array([0,0,-90.]),np.array([6.,1.2,1.5])),45:(np.array([0,0,-40.]),np.array([6.,2.,8.]))}
def eul(p):return Ro.from_rotvec(p[:3]).as_euler('ZYX',degrees=True)
def mk(yaw,tilt,pitch,s=0.,tx=0.,tz=0.):
    # first turn the head (yaw), then nod in the head's own side axis, then tilt
    R_=Ro.from_euler('z',yaw,degrees=True)*Ro.from_euler('x',pitch,degrees=True)*Ro.from_euler('y',tilt,degrees=True);return np.r_[R_.as_rotvec(),s,tx,tz]
def fitpose(k,a,v,x0=None,rounds=4,verb=True,soft=1.5,ls=None):
    """camera of one new view: yaw, pitch, tilt, scale, shift. Eyeball front anchors depth."""
    S_=T8.S90[k] if a==90 else T8.S45[k];y0,sd=(-89.,(.25,.6,5.)) if a==90 else (-38.,(8.,2.,5.));x=np.array([y0,0,0,0,0,0.]) if x0 is None else np.array(x0,float)
    if x0 is None:
        f=[(LCR,S_['mc'] if a==90 else S_['mcn'])];T,B=EA[1][3];A_=np.stack([v[LCR],np.einsum('j,jk->k',B[0],v[T[0]]),v[LMV['sub']]]);C=np.stack([tgt(S_['mc'] if a==90 else S_['mcn'])[0],tgt(S_['out'] if a==90 else S_['R']['out'])[0],tgt(T8.P90[k]['lm']['sub'] if a==90 else S_['sub'])[0]])
        def r0(z):p=mk(z[0],z[1],z[2],*z[3:]);return np.r_[(cls8(None,p,A_)-C).ravel(),(z[0]-y0)/sd[0],z[1]/sd[1],z[2]/sd[2]]
        x=LSQ(r0,x).x
    for r in range(rounds):
        p=mk(*x);its=IT[a](k,v,p,pose=True);eb=v[EB&(v[:,0]>0)]
        T_=[np.asarray(i[0]) for i in its];Q=np.stack([(np.asarray(i[1])[:,None]*v[t]).sum(0) for i,t in zip(its,T_)]);C=np.stack([i[2] for i in its]);D=np.stack([i[3] for i in its]);w=np.array([i[4] for i in its])
        def res(z):
            p=mk(*z);d=((cls8(None,p,Q)-C)*D).sum(1);o=[np.sign(d)*np.sqrt(2*soft*soft*(np.sqrt(1+(d/soft)**2)-1))*w]
            if a==90:o.append(np.array([(cls8(None,p,eb)[:,0].min()-tgt(S_['front'])[0,0])*7.]))
            return np.concatenate(o+[np.array([(z[0]-y0)/sd[0],z[1]/sd[1],z[2]/sd[2]])*2]+([np.array([(z[3]-ls)/.012*2])] if ls is not None else []))
        x=LSQ(res,x,x_scale=[2,2,2,.02,1,1]).x
    p=mk(*x);d=((cls8(None,p,Q)-C)*D).sum(1)
    if verb:print(f'  {k} {a}: turn {x[0]:.1f} tilt {x[1]:.1f} nod {x[2]:.1f} scale {np.exp(x[3]):.3f}  misfit rms {np.sqrt((d*d).mean()):.2f} max {np.abs(d).max():.1f} mm',flush=True)
    return p,x
def draw(k,v,P,tag):
    """model outline and features over the pictures"""
    o=[]
    for a in(90,45):
        im=crop8(k,a);p=P[a];R3=Ro.from_rotvec(p[:3]).as_matrix();e=np.exp(p[3]);s=.25;Z,(x0,z1,_)=sil.zmap(v@R3.T,x0=-130,x1=130,z0=-150,z1=110,s=s);Z=np.minimum(Z,150).astype(np.float32);ed=(np.abs(cv2.Sobel(Z,cv2.CV_32F,1,0))+np.abs(cv2.Sobel(Z,cv2.CV_32F,0,1)))>12;zz,xx=np.where(ed);Q=np.stack([x0+(xx+.5)*s,z1-(zz+.5)*s],1)*e+p[4:6];Q=Q*fl8*SC8
        q=Q.round().astype(int);m=(q>=0).all(1)&(q<1200).all(1);im[q[m,1],q[m,0]]=(255,0,0)
        for key in LIDP:
            T,B=LIDP[key];c=cls8(None,p,np.einsum('ij,ijk->ik',B,v[T]))*fl8*SC8;cv2.polylines(im,[np.int32(c*8)],False,(0,255,0),1,cv2.LINE_AA,3)
        for T,B in(SU,SL_):c=cls8(None,p,np.einsum('ij,ijk->ik',B,v[T]))*fl8*SC8;cv2.polylines(im,[np.int32(c*8)],False,(0,255,255),1,cv2.LINE_AA,3)
        o.append(im)
    cv2.imwrite(f'/home/claude/hs/renders/{tag}_{k}.jpg',np.hstack(o),[1,92])
def draw0(k,v,p,tag):
    s=S1[k]['sc'];b=RV.refcrop(k,p,s,res=(1000,1000),h=165.,cen=(0,-30));R3=Ro.from_rotvec(p[:3]).as_matrix();q=1000/165.;f=lambda Q:np.stack([((Q@R3.T)[:,0])*q+500,500-((Q@R3.T)[:,2]+30)*q],1);Z,(x0,z1,_)=sil.zmap(v@R3.T,x0=-90,x1=90,z0=-120,z1=60,s=.25);Z=np.minimum(Z,150).astype(np.float32);ed=(np.abs(cv2.Sobel(Z,cv2.CV_32F,1,0))+np.abs(cv2.Sobel(Z,cv2.CV_32F,0,1)))>12;zz,xx=np.where(ed);X=np.stack([(x0+(xx+.5)*.25)*q+500,500-(z1-(zz+.5)*.25+30)*q],1).round().astype(int);m=(X>=0).all(1)&(X<1000).all(1);b=b.copy();b[X[m,1],X[m,0]]=(255,0,0)
    for key in LIDP:T,B=LIDP[key];cv2.polylines(b,[np.int32(f(np.einsum('ij,ijk->ik',B,v[T]))*8)],False,(0,255,0),1,cv2.LINE_AA,3)
    for T,B in(SU,SL_):cv2.polylines(b,[np.int32(f(np.einsum('ij,ijk->ik',B,v[T]))*8)],False,(0,255,255),1,cv2.LINE_AA,3)
    return b
import r4view as RV
from v8 import crop as crop8
if __name__=='__main__':
    d=np.load('r8.npz')
    for k in names:
        v=d[k].astype(float);P={}
        P[45],x=fitpose(k,45,v);P[90],x=fitpose(k,90,v,ls=P[45][3]+np.log(T8.CR[k,45][2]/T8.CR[k,90][2]))
        draw(k,v,P,'mv0')
