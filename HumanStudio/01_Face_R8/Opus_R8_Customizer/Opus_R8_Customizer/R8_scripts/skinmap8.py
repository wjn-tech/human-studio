"""R8 colour from three pictures. One smooth, symmetric tone field on the 3D surface fed by all views; fine detail from the view that sees each spot best."""
import skinmap7 as M7,sys
from skinmap7 import *
import tr8 as T8,v8
PV={('Gold',45):[(200,60),(240,110),(320,160),(420,190),(540,215),(640,250),(740,300),(820,350),(880,400),(905,460),(930,540),(960,600),(985,660),(1000,700),(990,740),(940,765),(880,765),(850,745),(850,780),(900,820),(960,845),(950,870),(900,915),(840,960),(780,1000),(700,1042),(620,1080),(500,1120),(400,1135),(330,1125),(290,1080),(250,1000),(210,900),(175,790),(150,680),(142,590),(152,500),(130,440),(110,380),(110,320),(130,270),(160,190),(180,110)],
('Gold',90):[(190,110),(215,165),(260,215),(340,250),(420,280),(500,320),(560,355),(600,385),(625,440),(650,500),(680,580),(695,680),(680,760),(600,790),(620,830),(680,865),(760,870),(830,840),(830,880),(760,950),(690,1000),(600,1045),(500,1085),(400,1120),(300,1133),(225,1118),(190,1070),(185,1020),(190,960),(165,930),(150,900),(165,870),(125,830),(130,800),(148,750),(140,736),(90,700),(72,665),(80,625),(140,550),(185,470),(195,400),(182,330),(180,220)],
('SilverShort',45):[(440,340),(470,250),(490,180),(560,160),(650,165),(740,190),(800,260),(850,330),(900,400),(935,470),(940,560),(960,640),(985,720),(980,810),(950,870),(880,910),(800,955),(700,1015),(600,1065),(500,1098),(400,1110),(340,1095),(310,1040),(280,980),(250,920),(205,860),(215,780),(260,740),(270,690),(230,650),(200,600),(210,560),(230,500),(250,440),(310,350)],
('SilverShort',90):[(195,305),(240,300),(245,180),(290,130),(360,140),(400,230),(450,290),(500,330),(550,380),(560,450),(540,540),(510,620),(520,760),(515,870),(480,900),(400,930),(300,960),(225,955),(185,915),(172,860),(175,830),(160,800),(140,770),(160,727),(120,690),(130,640),(125,600),(80,565),(55,530),(55,500),(90,450),(130,400),(160,340)],
('SilverLong',45):[(230,75),(300,65),(340,110),(380,180),(420,250),(455,320),(490,380),(510,440),(525,520),(545,600),(570,680),(600,760),(640,840),(690,920),(700,965),(640,1000),(560,1045),(480,1085),(400,1108),(320,1110),(270,1080),(240,1020),(215,950),(205,900),(200,850),(225,790),(210,770),(170,750),(140,725),(135,690),(170,640),(200,570),(215,500),(205,440),(170,400),(110,380),(85,350),(90,280),(110,180),(140,110)],
('SilverLong',90):[(205,80),(235,120),(265,210),(290,290),(310,370),(330,430),(350,500),(365,570),(400,650),(430,720),(470,800),(510,870),(560,920),(580,935),(520,965),(460,1010),(400,1050),(300,1080),(235,1075),(205,1040),(198,980),(185,940),(160,905),(165,865),(135,830),(140,790),(138,750),(90,722),(65,690),(75,645),(120,585),(155,510),(165,470),(150,410),(138,360),(140,290),(155,200),(180,130)],
('PurpleBlue',45):[(200,90),(300,65),(420,75),(490,90),(520,150),(545,230),(560,310),(590,380),(620,430),(660,500),(700,570),(760,630),(830,680),(900,715),(915,750),(880,800),(830,880),(770,945),(680,1002),(600,1045),(500,1098),(420,1122),(350,1128),(300,1105),(260,1055),(210,970),(165,890),(125,800),(100,730),(85,650),(85,560),(60,500),(62,400),(65,300),(80,200),(110,120)],
('PurpleBlue',90):[(225,60),(245,130),(265,210),(290,290),(320,360),(345,430),(390,510),(450,590),(520,655),(600,695),(700,705),(780,700),(795,760),(780,800),(740,870),(680,930),(600,980),(520,1030),(460,1065),(350,1090),(270,1105),(215,1085),(200,1040),(200,980),(175,945),(155,910),(165,880),(130,845),(140,790),(125,765),(75,735),(60,700),(75,655),(130,590),(170,510),(182,440),(168,370),(165,300),(175,210),(200,120)]}
# metal parts of Face 2 (crop coordinates), kept out of the skin; built as real geometry instead
PLATE={45:[(255,357),(308,357),(312,398),(345,430),(375,470),(362,490),(330,475),(280,447),(245,438),(212,455),(215,425),(245,395)],90:[(165,322),(198,322),(200,360),(215,400),(218,428),(205,437),(170,410),(125,392),(140,362)]}
STRIP={45:[[(588,509),(625,503)],[(625,503),(616,600),(613,665),(690,700),(762,732),(785,708)],[(702,493),(770,481),(830,466)],[(822,682),(870,642),(914,606)]],90:[[(328,453),(345,446)],[(345,446),(341,530),(341,593),(400,625),(452,650),(462,628)],[(396,437),(450,424),(505,411)]]}
BRW={('Gold',45):[[(360,335),(430,302),(520,282),(600,282),(680,305),(745,332)],[(100,322),(170,325),(245,358)]],('Gold',90):[[(205,330),(250,298),(310,286),(370,292),(430,316),(495,352)]],
('SilverShort',45):[[(495,168),(560,148),(640,140),(700,145),(760,162)]],('SilverShort',90):[[(245,165),(290,135),(340,128),(380,145)]],
('SilverLong',45):[[(250,397),(300,387),(360,372),(430,360),(490,366)],[(72,372),(120,387),(168,408)]],('SilverLong',90):[[(170,380),(220,362),(280,348),(330,352)]],
('PurpleBlue',45):[[(338,405),(400,387),(470,374),(540,370),(615,382)],[(45,385),(120,380),(215,408)]],('PurpleBlue',90):[[(172,368),(220,346),(280,342),(345,352)]]}
CV={0:CC,45:((14,-32),190.),90:((34,-32),190.)};PXM=RS[1]/190.
def vimg(k,a,p):
    """picture resampled into the camera frame of the model, mm"""
    if a==0:return RV.refcrop(k,p,S1[k]['sc'],res=RS,h=CC[1],cen=CC[0]).astype(np.uint8)
    x0,y0,w=T8.CR[k,a];e=np.exp(p[3]);g=6.3*e*w/1200;(cx,cz),h=CV[a];A=1/PXM
    # output pixel (i,j) -> mm -> picture pixel
    M=np.float32([[A*g,0,(cx+(.5-RS[0]/2)*A)*g+p[4]*6.3*w/1200+x0-.5],[0,A*g,-(cz-(.5-RS[1]/2)*A)*g-p[5]*6.3*w/1200+y0-.5]]);return cv2.warpAffine(v8.img(k,a),M,RS,flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255))
def topx(a,p,C):
    """crop coordinates -> resampled image pixels"""
    q=np.array(C,float)/6.3*[1,-1];X=(q-p[4:6])/np.exp(p[3]);(cx,cz),h=CV[a];return np.stack([(X[:,0]-cx)*PXM+RS[0]/2,(cz-X[:,1])*PXM+RS[1]/2],1)
def vmask(k,a,p):
    if a==0:return pmask(k,PXM)
    m=np.zeros((RS[1],RS[0]),np.uint8);cv2.fillPoly(m,[np.int32(topx(a,p,PV[k,a]))],1)
    if k=='SilverShort':
        z=np.zeros_like(m);cv2.fillPoly(z,[np.int32(topx(a,p,PLATE[a]))],1);[cv2.polylines(z,[np.int32(topx(a,p,s))],False,1,int(2.6*PXM/1.)) for s in STRIP[a]];z=cv2.dilate(z,np.ones((9,9)));m[z>0]=0
    z=np.zeros_like(m);[cv2.polylines(z,[np.int32(topx(a,p,b))],False,1,int(8.*PXM)) for b in BRW[k,a]];m[z>0]=0
    dt=cv2.distanceTransform(m,cv2.DIST_L2,5)/PXM;t=np.clip((dt-.4)/3.2,0,1);return (t*t*(3-2*t)).astype(np.float32)
def samp(I,q,a):
    (cx,cz),h=CV[a];x=(q[:,0]-cx)*PXM+RS[0]/2-.5;y=(cz-q[:,2])*PXM+RS[1]/2-.5;n=len(x);w=4096;hh=-(-n//w);X=np.zeros(hh*w,np.float32);Y=X.copy();X[:n]=x;Y[:n]=y;r=cv2.remap(I,X.reshape(hh,w),Y.reshape(hh,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);return r.reshape(hh*w,-1)[:n] if r.ndim==3 else r.ravel()[:n]
def vshot(k,v,p,gz,mp,bare,a,tag='sv',spp=8,extra=None):
    (cx,cz),h=CV[a];vv=E5.gaze(E5.iris_size(v,gz[0]),gz[1],gz[2]);o=dict(sty.ST[k],pose=posem(p),skinmap=mp,bare=bare);o['brow5']=GRID[k];o.pop('hair',None);o.update(extra or {});VS_[0]=o;pp=L.render([(k,vv,o)],f'/home/claude/hs/renders/{tag}',views=((0,dict(center=(cx,0,cz),height=h)),),res=RS,spp=spp);return cv2.imread(pp[(k,'full',0,'')])
GRID={};VS_=[0]
import os
TG={k_:np.array(q) for k_,q in (json.load(open('tg8.json')) if os.path.exists('tg8.json') else {}).items()}
import dense6 as D6;D5E=D6.EARK
def SO0(v,c):
    s=Smooth(v);return s(c[:,None],np.ones(NVv),1.1)[:,0]
MR=np.array([-1,1,1])
def solve8(k,d,iters=3,out='/home/claude/hs/work/map8_{}.png'):
    v=d['v'].astype(float);PS={0:d['p'],45:d['p45'],90:d['p90']};gz=d['g'];GRID[k]=B5.grid(k,v,PS[0],S1[k]['sc']);P=at(v);vn=np.zeros_like(v);f=TV_;n_=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3):np.add.at(vn,f[:,i],n_)
    vn/=np.maximum(np.linalg.norm(vn,axis=1)[:,None],1e-9);Nr=at(vn);Nr/=np.maximum(np.linalg.norm(Nr,axis=1)[:,None],1e-9);ax=np.abs(P[:,0]);x,y,z=P.T;m_=W5E&(v[:,0]>0);ec=(v[m_].min(0)+v[m_].max(0))/2;dz_=z-ec[2]
    P=P.astype(np.float32);Nr=Nr.astype(np.float32);x,y,z=P.T;ax=np.abs(P[:,0]);dz_=z-np.float32(ec[2])
    G=GRID[k].reshape(-1,3);dbr=cKDTree(G).query(P*np.where(P[:,:1]<0,MR,[1,1,1]))[0].astype(np.float32);lipv=np.unique(L.F[L.M==7]);dl=cKDTree(v[lipv]).query(P)[0].astype(np.float32);de=np.hypot((ax-ec[0])/1.12,np.where(dz_<0,dz_*1.55,dz_));nose=np.maximum(np.hypot(ax/1.05,(z+42)*1.0)-15,0)
    feat=np.maximum.reduce([1-Sm_(13,27,de),(1-Sm_(1.,9,dbr)) if BROWMAP[k] else 0*ax,1-Sm_(1.5,12,dl),.9*(1-Sm_(0,12,nose))])*Sm_(50,26,y);feat=np.where(ISL,1,feat).astype(np.float32);feat=np.where((nose<14)&~ISL&(dl>2.5)&(de>17),feat*(.12 if k=='SilverShort' else .75),feat).astype(np.float32);fe=1-Sm_(13,20,de);reach=Sm_(92,60,y)*Sm_(-122,-92,z)*Sm_(76,50,z)*Sm_(-.98,-.45,Nr[:,2]);reach=reach.astype(np.float32);fe=fe.astype(np.float32)
    K_,ar_=D5.lap(v[MV]);nv=D5.normals(v[MV]);cu=np.zeros(NVv);cu[MV]=np.clip((-(K_@v[MV])/ar_[:,None]*nv).sum(1)/.28,0,1)*D5E;cu=SO0(v,cu);EAR=tex_(cu[:,None])[:,0].astype(np.float32)
    VW=[];SO=Smooth(v)
    for a in(0,45,90):
        p=PS[a];b=vimg(k,a,p);B=s2l(b.astype(np.float32)/255).astype(np.float32);R3=Ro.from_rotvec(p[:3]).as_matrix();Z,(x0,z1,s)=sil.zmap(v@R3.T,s=.3,z0=-150,z1=75);mk=vmask(k,a,p);S=vshot(k,v,p,gz,grey(),True,a,'sg');Sl=cv2.GaussianBlur((s2l(S.astype(np.float32)/255)/2**L.EXPO/.5030).astype(np.float32),(0,0),1.6*PXM);bl=cv2.GaussianBlur(B,(0,0),.30*PXM);bw=cv2.GaussianBlur(B,(0,0),1.8*PXM)
        for side in(0,1):
            Q=P*(MR.astype(np.float32) if side else np.float32(1));N3=Nr*(MR.astype(np.float32) if side else np.float32(1));R3=R3.astype(np.float32);q=(Q@R3.T).astype(np.float32);nn=N3@R3.T;i=np.clip(((z1-q[:,2])/s-.5).round().astype(int),0,Z.shape[0]-1);j=np.clip(((q[:,0]-x0)/s-.5).round().astype(int),0,Z.shape[1]-1);w=(q[:,1]<Z[i,j]+1.4)*Sm_(.18,.62,-nn[:,1])*samp(mk,q,a);X_=Q[:,0]
            if a==0:
                if k=='SilverLong':w=w*Sm_(-3,4,X_)
                if k in('Gold','PurpleBlue'):w=w*Sm_(-8,8,X_)
                if k=='SilverShort':
                    w=w*np.maximum(np.where(z>-28,Sm_(9,15,X_),np.where(z>-50,Sm_(1.,9.,X_),Sm_(-5,10,X_))),ISL*Sm_(-9,-2,X_));w=w*(1-(Sm_(28,33,X_)*Sm_(57,52,X_)*Sm_(-18,-23,z)*Sm_(-62,-57,z)))
                    f_=lambda C:np.int32([[((c-CC[0][0])*PXM+RS[0]/2),((CC[0][1]-e_)*PXM+RS[1]/2)] for c,e_ in C]);w=w*(1-Sm_(17,12,np.hypot(X_*.9,(z+17)*1.1)))
            else:w=w*Sm_(-7,5,X_)*(1-(1. if k in('PurpleBlue','SilverLong') else .85 if a==90 else .6)*fe)*(1-.9*(1-Sm_(1.,6,dbr)))
            if not BROWMAP[k]:w=w*np.clip((dbr-1.2)/1.8,0,1)
            VW.append(dict(a=a,q=q,w=w.astype(np.float32),x0=(samp(bl,q,a)/2**L.EXPO/np.maximum(samp(Sl,q,a),.22)).astype(np.float32),bw=bw,g=np.float32(1),side=side))
    sel0=SKT&(ax>12)&(ax<42)&(z<-22)&(z>-66);lipm=timg(ISL.astype(np.float32))>0;f_out=out.format(k)
    for it in range(iters):
        # one common tone: every picture is matched to the original one on the cheek they share
        gi=lambda V,m_:V['x0'][m_]*(V['g'][m_] if np.ndim(V['g']) else V['g'])
        md_=lambda V:np.median(gi(V,(V['w']>.5)&sel0),axis=0) if ((V['w']>.5)&sel0).sum()>500 else None
        bs={(V['a'],V['side']):md_(V) for V in VW};base=bs[0,0] if bs[0,0] is not None else bs[0,1]
        tb=np.array([.655,.690,.728]) if k=='SilverShort' else base*(np.array([.955,1.0,1.05])*1.03 if k=='SilverLong' else 1.)
        for V in VW:
            m=bs[V['a'],V['side']];m=m if m is not None else bs[V['a'],1-V['side']];m=base if m is None else m;V['m']=(tb*TG.get(k,1.)/m).astype(np.float32)
        base=tb*TG.get(k,1.)
        XX=lambda V:np.maximum(V['x0']*V['g']*V['m'],np.float32(2e-3))
        def ease(l):
            lu=(l@LV)[:,None];ch=l-lu;a=.30+2.5*feat[:,None];c=.10+1.6*feat[:,None];up=.13+.14*fe[:,None];return np.where(lu>0,up*np.tanh(lu/up),a*np.tanh(lu/a))+(c*np.tanh(ch/c)).astype(np.float32)
        LVf=0;num=0;den=0;own={};Dn=Wn=Ln=np.float32(0);wm=np.zeros(len(P),np.float32);lead={0:1.6 if k!='SilverShort' else 1.1,45:1.,90:.55}
        for V in VW:
            l_=ease(np.log(XX(V)/base.astype(np.float32))).astype(np.float32);fw={0:1.,45:.8,90:.8}[V['a']];val,cv_=scatter((V['w']*fw)[SKT],l_[SKT]);num=num+val*cv_[:,None];den=den+cv_;own[V['a'],V['side']]=SO(val,cv_,5.);l_-=tex_(own[V['a'],V['side']]).astype(np.float32);W_=((V['w']*lead[V['a']])**5)[:,None];Dn=Dn+W_*l_;Wn=Wn+W_;Ln=Ln+W_*np.where(ISL[:,None],XX(V),0);wm=np.maximum(wm,V['w'])
        vs=(num+num[MIRV])/np.maximum(den+den[MIRV],1e-6)[:,None];U_=SO(vs,np.clip(den+den[MIRV],0,1),9. if k=='SilverShort' else 6.5);U_=(U_+U_[MIRV])/2;U=tex_(U_)
        # detail: the clearest view wins; the original leads on eyes and lips
        Wn=np.maximum(Wn,1e-9);D=Dn/Wn;conf=np.clip(wm*1.2,0,1)
        lf=reach[:,None]*(U*((.72+.28*feat)*(1-.55*Sm_(24,40,z)))[:,None]+D*(conf*(.16+.84*feat))[:,None]);alb=np.clip(base*np.exp(lf),.003,.95)
        lp=np.clip(Ln/Wn,.004,.95);gd=ISL&(conf>.5);md=np.median(lp[gd],axis=0);lp[:,2]=np.minimum(lp[:,2],1.22*md[2])
        for c in(0,1):lp[:,c]=np.minimum(lp[:,c],1.28*md[c]/md[2]*lp[:,2])
        if k=='SilverShort':lp=lp*np.array([.84,.84,.98])
        lp=lp*np.array([.93,.93,1.0]);alb=alb*np.exp(-EAR[:,None]*np.array([.62,.55,.26]));alb=np.where(ISL[:,None],lp,alb);A=timg(alb);occ=OKT.reshape(N_,N_);C=timg(conf.astype(np.float32))*lipm;C=cv2.GaussianBlur(cv2.erode(np.where(lipm,C,1.).astype(np.float32),np.ones((9,9))),(0,0),5)*lipm;fl_=blurfill(A,C,md);t=np.clip(C*1.3,0,1)[...,None];LP=A*t+fl_*(1-t);ok_=(occ&~lipm).astype(np.float32);SK=blurfill(A,ok_,base,(1.,3,9,30),(9,9,9,9));SK=np.where(ok_[...,None]>0,A,SK);o=np.where(cv2.dilate(lipm.astype(np.uint8),np.ones((13,13)))[...,None]>0,LP,SK)
        a_=cv2.cvtColor(cv2.resize(cv2.imread(L.TX+'head_albedo.png')[:,:,:3],(N_,N_),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY).astype(np.float32)+1;dt=np.clip(a_/cv2.GaussianBlur(a_,(0,0),7),.94,1.06);o=o*(1+(dt-1)*.35)[...,None];cv2.imwrite(f_out,(np.clip(l2s(o),0,1)*255+np.random.default_rng(0).random(o.shape)*.9).astype(np.uint8))
        if it==iters-1:break
        for a in(0,45,90):
            R_=vshot(k,v,PS[a],gz,f_out,True,a,'si');Al=cv2.GaussianBlur(s2l(R_.astype(np.float32)/255).astype(np.float32),(0,0),2.2*PXM)
            for V in VW:
                if V['a']==a:m=samp(V['bw'],V['q'],a);V['g']=(V['g']*np.clip(m/np.maximum(samp(Al,V['q'],a),.01),.7,1.45)**.8).astype(np.float32)
    print(k,'base',np.round(base,3),flush=True)
if __name__=='__main__':
    for k in(sys.argv[1:] or CROP):
        z=np.load(f'/home/claude/hs/work/s8_{k}.npz');d={n:z[n] for n in z.files}
        if 'g' not in d:d['g']=np.load('r8.npz')[k+'_g']
        solve8(k,d,iters=3)
