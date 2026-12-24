"""R8 customizer core: base face, four fitted faces split into seamless parts, sliders"""
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from mv8 import *
    import panel5 as P5,jaw8 as J8
FN8=dict(Face1='Gold',Face2='SilverShort',Face3='SilverLong',Face4='PurpleBlue');FACES=list(FN8);Zs={f:np.load(f'/home/claude/hs/work/s8_{k}.npz') for f,k in FN8.items()};D5w=W5.deltas()
nat8=lambda m:A['D'][N.index(m)].astype(float)
BASE=symm6(VA+sum(a*nat8(m) for m,a in {'Mouth corner up':-.80,'Mouth corner wide':.42,'Eyebrows outer up':-.25}.items()))
DF={f:Zs[f]['v'].astype(float)-BASE for f in FACES}
_d=np.zeros_like(BASE)
# ---- parts: smooth, symmetric, always adding up to 1
def parts(v=BASE):
    ax=np.abs(v[:,0]);y,z=v[:,1],v[:,2];g=lambda d,s=7.:np.exp(-(np.maximum(d,0)/s)**2);el=lambda cx,cz,rx,rz,cy=None,ry=1e9:(np.sqrt(((ax-cx)/rx)**2+((z-cz)/rz)**2+(0 if cy is None else ((y-cy)/ry)**2))-1)*min(rx,rz)
    G={}
    G['Eyes']=g(el(31,7,25,19,-2,45),6.)*1.6;G['Nose']=g(np.maximum(el(0,-27,16.5,26),(y-6)*.8),5.5)*1.6;G['Mouth']=g(np.maximum(el(0,-70.5,29,14.5),(y-14)*.6),5.5)*1.6
    ek=np.zeros(NV);ek[MV]=EARK;dE=cKDTree(v[ek>.6]).query(v)[0];G['Ears']=g(dE,9.)*2.2
    low=np.interp(y,[-20,20,70,110],[-66,-58,-46,-60]);G['Jaw']=1/(1+np.exp((z-low)/6.5))*1.
    G['Face']=1-G['Jaw']+.02;S_=sum(G.values());P_={k:q/S_ for k,q in G.items()};o=lab!=main;eb=W5.eyeb
    # eyeballs belong to the eyes, teeth and tongue to the mouth
    for k in P_:P_[k]=np.where(o,(eb if k=='Eyes' else ~eb if k=='Mouth' else 0*eb).astype(float),P_[k])
    return P_
PM=parts();PARTS=['Face','Eyes','Nose','Mouth','Jaw','Ears'];_sx=np.sign(BASE[:,0])
def ring(D,p):
    m=PM[p];w=(m*(1-m))**1.5*(lab==main);w=w/w.sum();c=(D*w[:,None]).sum(0) if p!='Ears' else np.array([(D[:,0]*_sx*w).sum(),(D[:,1]*w).sum(),(D[:,2]*w).sum()]);
    if p!='Ears':c[0]=0
    return (c[None]*np.ones((NV,1)) if p!='Ears' else np.stack([_sx*c[0],np.full(NV,c[1]),np.full(NV,c[2])],1))*(~W5.eyeb)[:,None]
PK8={}
for f,D in DF.items():
    c={p:ring(D,p) for p in('Nose','Mouth','Ears')};M_=lambda p:PM[p][:,None]
    PK8['Eyes_'+f]=M_('Eyes')*D
    for p in('Nose','Mouth','Ears'):PK8[p+'_'+f]=M_(p)*(D-c[p])
    PK8['Jaw_'+f]=M_('Jaw')*D+M_('Mouth')*c['Mouth'];PK8['Face_'+f]=M_('Face')*D+M_('Nose')*c['Nose']+M_('Ears')*c['Ears']
for f,D in DF.items():assert np.abs(sum(PK8[p+'_'+f] for p in PARTS)-D).max()<1e-6
# ---- jaw edge slider, from the average border of the four faces
_sd=np.mean([Zs[f]['jd'] for f in FACES],0);JSH=np.mean([Zs[f]['js'] for f in FACES],0)
def jaw_edge(v):
    n_=np.zeros_like(v);n_[MV]=J8.smoothn(normals(v[MV]));ax=np.abs(v[:,0]);ek=np.zeros(NV);ek[MV]=EARK;w=S(-1.5,10.,_sd)*(1-S(24,62,_sd))*S(12,36,ax)*(1-ek)*S(-172,-140,v[:,2])*(1-S(66,96,v[:,1]))*np.isin(np.arange(NV),sk);return symm6(v-n_*np.array([1,.55,1.])*(4.2*w)[:,None])-v
KI=float(np.mean([Zs[f]['g'][0] for f in FACES]))
EX8={'EYE_Iris':(E5.iris_size(BASE,KI)-BASE)*.15/(KI-1),'EYE_GazeX':E5.gaze(BASE,12,0)-BASE,'EYE_GazeY':E5.gaze(BASE,0,12)-BASE,'HS_JawEdge':jaw_edge(BASE)}
IRISV={f:(float(Zs[f]['g'][0])-1)/.15 for f in FACES};IRISV['Base']=(.95-1)/.15
def delta(m):return EX8[m] if m in EX8 else D5w[m].astype(float) if m in D5w else nat8(m)
SL={k:(dict(p),dict(n)) for k,(p,n) in P5.SL.items()};SL['Jaw_Definition']=({'HS_JawEdge':1.},{'HS_JawEdge':-1.1})
for _n,_i,_f in(('Nose_Width',1,.6),('Neck_Width',0,.8)):SL[_n]=tuple({m:a*(_f if j==_i else 1.) for m,a in q.items()} for j,q in enumerate(SL[_n]))
SH={k:dict(q) for k,q in P5.SH.items()}
_c={}
def dl(m):
    if m not in _c:_c[m]=delta(m)
    return _c[m]
def verts8(pick,sl={},sh={}):
    """pick: part -> {face: weight}"""
    v=BASE.copy()
    for p in PARTS:
        for f,w in pick.get(p,{}).items():
            if f!='Base' and w:v=v+w*PK8[p+'_'+f]
    for f,w in pick.get('Eyes',{'Base':1.}).items():v=v+w*IRISV[f]*EX8['EYE_Iris']
    for k,x in sl.items():
        for m,a in SL[k][0 if x>0 else 1].items():v=v+a*abs(x)*dl(m)
    for k,x in sh.items():
        for m,a in SH[k].items():v=v+a*x*dl(m)
    return v
def whole(f):return {p:{f:1.} for p in PARTS}
