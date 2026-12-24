"""Hair from three pictures. The outlines of all views give one closed hair envelope; every strand follows the flow and colour of the picture that sees that part best and lies on the envelope."""
import sys,cv2,numpy as np;from skinmap8 import *;import sil
from scipy.ndimage import gaussian_filter1d as gf1,gaussian_filter,distance_transform_edt as edt
from hair6 import EXC,EARR
NH={('Gold',45):[[(380,345),(400,380),(440,400),(500,412),(560,430),(612,458),(625,490),(640,530),(662,535),(684,545),(682,590),(668,600),(640,604),(606,608),(620,628),(660,634),(664,650),(655,700),(662,738),(600,765),(512,800),(482,760),(482,738),(450,738),(420,725),(402,695),(388,655),(374,605),(361,550),(358,500),(350,470),(347,440),(354,395)],[(0,1333),(0,840),(255,815),(290,850),(345,822),(395,838),(440,838),(480,790),(484,745),(512,800),(670,735),(685,790),(700,812),(720,828),(790,832),(800,865),(850,862),(1180,860),(1180,1333)]],
('Gold',90):[[(326,365),(345,395),(375,418),(420,430),(470,445),(505,462),(520,490),(535,530),(545,580),(538,608),(492,614),(505,632),(545,628),(568,605),(574,560),(574,520),(590,492),(617,483),(632,500),(632,560),(612,597),(600,605),(592,655),(585,700),(597,730),(470,768),(430,735),(320,735),(270,560),(318,470)],[(0,1333),(0,830),(440,780),(465,768),(600,728),(598,790),(625,825),(650,838),(700,850),(750,870),(850,885),(1180,900),(1180,1333)]],
('SilverShort',45):[[(672,340),(700,352),(735,392),(760,395),(790,345),(830,330),(870,335),(900,365),(925,400),(940,440),(945,490),(950,540),(952,590),(940,640),(925,700),(930,770),(960,770),(990,700),(1020,690),(1050,730),(1180,800),(1260,879),(520,879),(560,840),(700,790),(800,740),(805,650),(780,645),(740,630),(715,590),(700,540),(685,480),(675,420),(668,380)]],
('SilverShort',90):[[(640,330),(655,285),(672,325),(700,345),(725,370),(745,400),(760,430),(755,480),(745,520),(748,590),(752,620),(700,630),(610,640),(560,480)],[(905,372),(935,358),(965,385),(962,440),(935,500),(940,560),(935,610),(950,650),(985,690),(1010,712),(1040,750),(1180,830),(1310,879),(480,879),(700,810),(790,770),(806,690),(840,640),(865,570),(885,500),(897,440)]],
('SilverLong',45):[[(262,152),(308,150),(335,190),(360,240),(383,290),(396,340),(415,390),(445,445),(480,462),(540,470),(360,515),(350,500),(310,498),(285,470),(275,430),(262,380),(250,320),(240,280),(236,240),(245,190)],[(510,305),(535,298),(572,320),(560,350),(545,385),(525,385),(512,355)],[(0,1681),(0,700),(200,640),(285,605),(345,600),(355,560),(355,525),(540,468),(555,500),(590,560),(650,600),(690,620),(740,690),(775,800),(790,900),(800,980),(830,1200),(936,1400),(936,1681)]],
('SilverLong',90):[[(235,135),(260,150),(285,220),(300,270),(310,310),(325,350),(350,385),(385,420),(420,430),(470,425),(490,440),(340,495),(330,470),(240,475),(180,340),(220,250),(220,180)],[(425,275),(460,272),(505,290),(495,315),(470,350),(440,345),(420,320)],[(0,1681),(0,700),(330,500),(490,445),(505,480),(530,540),(590,610),(620,640),(645,720),(655,850),(660,1000),(675,1080),(700,1300),(936,1400),(936,1681)]],
('PurpleBlue',45):[[(435,320),(480,315),(525,322),(545,360),(560,400),(580,440),(600,470),(640,505),(670,518),(716,518),(708,545),(700,570),(672,575),(666,640),(490,700),(478,665),(455,640),(430,590),(405,530),(396,470),(393,420),(395,370),(410,335)],[(683,565),(690,565),(690,626),(683,626)],[(426,590),(432,590),(432,626),(426,626)],[(0,1219),(0,900),(290,800),(370,772),(430,745),(465,720),(480,700),(560,690),(668,622),(690,700),(735,745),(775,780),(830,800),(900,860),(930,940),(960,1040),(1000,1150),(1030,1219)]],
('PurpleBlue',90):[[(403,300),(418,330),(430,370),(447,415),(475,455),(515,490),(560,508),(590,492),(605,462),(632,446),(655,465),(652,505),(640,530),(645,580),(648,640),(520,690),(500,650),(410,650),(330,520),(370,420),(385,340)],[(0,1219),(0,900),(480,700),(520,690),(650,632),(668,690),(700,740),(745,790),(770,860),(775,1000),(755,1120),(758,1219)]]}
BRAID={45:[(375,290),(390,250),(420,240),(470,250),(530,290),(590,340),(640,400),(672,470),(650,478),(610,440),(560,400),(500,360),(440,320),(390,305)],90:[(330,290),(345,250),(385,225),(430,235),(480,275),(540,330),(590,390),(625,465),(600,480),(560,440),(500,395),(440,350),(380,310),(340,300)]}
PXH=4.4;WH,HH=(440.,350.);RSH=(int(WH*PXH),int(HH*PXH));CH={0:(0.,-65.),45:(60.,-65.),90:(95.,-65.)};CEN_=np.array([0,42.,0]);ZLOW=dict(Gold=-150,SilverShort=-160,SilverLong=-212,PurpleBlue=-212)
def himg(k,a,p,p_old=None):
    """picture and hair mask in the camera frame of the model"""
    cx,cz=CH[a];A=1/PXH;X0=cx+(.5-RSH[0]/2)*A;Z0=cz-(.5-RSH[1]/2)*A
    if a==0:g=S1[k]['sc']*np.exp(p[3]);ox,oy=p[4]*S1[k]['sc'],-p[5]*S1[k]['sc'];im=cv2.imread(RV.R_+RV.IM[k]);sc=S1[k]['sc'];po=p_old;polys=[np.stack([(np.array(q,float)[:,0]*np.exp(po[3])+po[4])*sc,-(np.array(q,float)[:,1]*np.exp(po[3])+po[5])*sc],1) for q in EXC[k]]
    else:x0,y0,w=T8.CR[k,a];g=np.exp(p[3])*6.3*w/1200;ox,oy=p[4]*6.3*w/1200+x0,-p[5]*6.3*w/1200+y0;im=v8.img(k,a);polys=[np.array(q,float) for q in NH[k,a]]
    M=np.float32([[A*g,0,X0*g+ox-.5],[0,A*g,-Z0*g+oy-.5]]);b=cv2.warpAffine(im,M,RSH,flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255));f=lambda q:np.int32(np.stack([(q[:,0]-ox)/g-cx+WH/2,cz+HH/2+(q[:,1]-oy)/g*1.-0*cz],1)*0) if False else np.int32(np.stack([((q[:,0]-ox)/g-cx)*PXH+RSH[0]/2,(cz+(q[:,1]-oy)/g)*PXH+RSH[1]/2],1))
    ex=np.zeros((RSH[1],RSH[0]),np.uint8)
    for i_,q in enumerate(polys):
        if a==0 and i_ and k in EARR:im_=np.zeros((RSH[1],RSH[0]),np.uint8);cv2.fillPoly(im_,[f(q)],255);b=cv2.inpaint(b,cv2.dilate(im_,np.ones((9,9))),9,cv2.INPAINT_TELEA);continue
        cv2.fillPoly(ex,[f(q)],1)
    hsv=cv2.cvtColor(b,cv2.COLOR_BGR2HSV);bg=((hsv[...,2]>238)&(hsv[...,1]<14)).astype(np.uint8);bg=cv2.morphologyEx(bg,cv2.MORPH_OPEN,np.ones((7,7),np.uint8));nl,lb,st,_=cv2.connectedComponentsWithStats(bg);edge=set(np.r_[lb[0],lb[-1],lb[:,0],lb[:,-1]])-{0};bgm=np.isin(lb,[i for i in range(1,nl) if st[i,4]>(400 if i in edge else 900)]);h_,w_=im.shape[:2];ins=cv2.warpAffine(np.ones((h_,w_),np.uint8),M,RSH,flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP,borderValue=0)>0
    br=None
    if k=='Gold' and a:br=np.zeros_like(ex);cv2.fillPoly(br,[f(np.array(BRAID[a],float))],1)
    return b,(ex==0)&~bgm&ins,ex>0,bgm|~ins,br
def cam(p):return Ro.from_rotvec(p[:3]).as_matrix()
def envelope(k,PS,IM_,v,log=True):
    """closed hair surface r(azimuth,height) from the outlines (support function per height)"""
    zs=np.arange(-214.,112.,2.);rows=[]
    for a in(0,45,90):
        R3=cam(PS[a]);cx,cz=CH[a];b,m,ex,bg,_=IM_[a];mm=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(3.*PXH)+1,)*2))>0;dX=R3.T@np.array([1.,0,0]);dZ=R3.T@np.array([0,0,1.]);c2=R3@CEN_
        for r in range(0,RSH[1],4):
            j=np.where(mm[r])[0]
            if len(j)<6:continue
            Z=cz+HH/2-(r+.5)/PXH;
            for q,s in((j[0],-1),(j[-1],1)):
                # an outline only counts where the background begins, not where the hair meets skin or clothes
                o=q+s*int(2.5*PXH)
                if not(2<=o<RSH[0]-2) or not bg[r,o]:continue
                X=cx-WH/2+(q+.5)/PXH;P=R3.T@np.array([X,c2[1],Z]);n_=dX*s;az=np.degrees(np.arctan2(n_[0],-n_[1]));h=(P-CEN_*1.)@np.array([n_[0],n_[1],0])/np.hypot(n_[0],n_[1]);rows.append((P[2],az,h,1.));w2={0:.8 if k=='SilverLong' else .0,45:.8 if k!='Gold' else .35,90:1.}[a]
                if w2:rows.append((P[2],-az,h,w2))
    rows=np.array(rows);th=np.radians(rows[:,1]);K=3;B=lambda t:np.concatenate([np.ones((len(t),1))]+[f(j*t)[:,None] for j in range(1,K+1) for f in(np.cos,np.sin)],1);nb=2*K+1;nz=len(zs);zi=np.clip((rows[:,0]-zs[0])/2.,0,nz-1.001);i0=zi.astype(int);f=zi-i0;Bt=B(th);R_,C_,D_,b_=[],[],[],[]
    for i in range(len(rows)):
        w=rows[i,3]
        for q,wq in((i0[i],1-f[i]),(i0[i]+1,f[i])):R_+=[i]*nb;C_+=list(q*nb+np.arange(nb));D_+=list(w*wq*Bt[i])
        b_.append(w*rows[i,2])
    A_=sp.csr_matrix((D_,(R_,C_)),shape=(len(rows),nz*nb));D2=sp.diags([1,-2,1],[0,1,2],shape=(nz-2,nz));sm=sp.kron(D2,sp.eye(nb))*6.;harm=sp.kron(sp.eye(nz),sp.diags([.0,.05,.05]+[.35]*2+[1.0]*2));lo=sp.kron(sp.diags([1,-1],[0,1],shape=(nz-1,nz)),sp.eye(nb))*.15
    N=(A_.T@A_+sm.T@sm+harm.T@harm+lo.T@lo+1e-6*sp.eye(nz*nb)).tocsc();co=sl.spsolve(N,A_.T@np.array(b_)).reshape(nz,nb);res=A_@co.ravel()-np.array(b_);print(k,'envelope: outline points',len(rows),'rms mm %.1f'%np.sqrt((res**2).mean()),flush=True)
    t=np.radians(np.arange(-180,180,4.));Bv=B(t);dB=np.concatenate([np.zeros((len(t),1))]+[g for j in range(1,K+1) for g in((-j*np.sin(j*t))[:,None],(j*np.cos(j*t))[:,None])],1);H=co@Bv.T;dH=co@dB.T;n_=np.stack([np.sin(t),-np.cos(t)],1);tg=np.stack([np.cos(t),np.sin(t)],1);XY=H[...,None]*n_[None]+dH[...,None]*tg[None]
    # to a radial function on a regular azimuth grid, never inside the head
    ph=np.radians(np.arange(-180,180,3.));Rr=np.zeros((nz,len(ph)))
    for i in range(nz):
        a_=np.arctan2(XY[i,:,0],-XY[i,:,1]);r_=np.hypot(XY[i,:,0],XY[i,:,1]);o=np.argsort(a_);Rr[i]=np.interp(ph,np.r_[a_[o]-2*np.pi,a_[o],a_[o]+2*np.pi],np.r_[r_[o],r_[o],r_[o]])
    return zs,ph,np.maximum(Rr,8.)
# the same hair feature marked in the pictures (original pixels): gives its true depth
TIE={'Gold':[({45:[(410,275),(470,297),(530,337),(590,392),(640,447),(668,472)],90:[(368,262),(430,292),(490,328),(550,383),(600,443),(622,472)]})],
'SilverLong':[({45:[(345,110),(400,180),(450,290),(500,372)],90:[(285,90),(335,170),(392,285),(445,362)]})],'SilverShort':[],'PurpleBlue':[({45:[(520,205),(600,470),(660,505)],90:[(440,215),(475,455),(530,493)]})]}
def ties(k,PS,E_):
    o=[]
    for t in TIE[k]:
        C={}
        for a,q in t.items():
            x0,y0,w=T8.CR[k,a];p=PS[a];X=((np.array(q,float)-[x0,y0])*1200/w/6.3*[1,-1]-p[4:6])/np.exp(p[3]);C[a]=(X,cam(p))
        # same height along the feature in both pictures -> two lines of sight -> one point
        Xa,Ra=C[45];Xb,Rb=C[90];
        for x_,z_ in dens8(Xa,9):
            best=None
            for x2,z2 in dens8(Xb,60):
                A_=np.stack([Ra[0],Ra[2],Rb[0],Rb[2]]);b_=np.array([x_,z_,x2,z2]);P,res,_,_=np.linalg.lstsq(A_,b_,rcond=None);e=np.linalg.norm(A_@P-b_)
                if best is None or e<best[0]:best=(e,P)
            o.append(best)
    if o:print('   ties',k,'gap mm',[round(float(e),1) for e,_ in o],'at',[p.round(0).tolist() for _,p in o][::3],flush=True)
    return [p for e,p in o if e<4]
def dens8(P,n):
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,u[-1],n);return np.stack([np.interp(t,u,P[:,i]) for i in(0,1)],1)
class Env:
    def __init__(s,zs,ph,R,v,tie=None):
        s.zs,s.ph=zs,ph;B=BVHTree.FromPolygons(v.tolist(),L.ST.tolist());hd=np.zeros_like(R)
        for i,z in enumerate(zs):
            if z<-55:continue
            for j,a in enumerate(ph):
                d=np.array([np.sin(a),-np.cos(a),0]);h=B.ray_cast(Vector(CEN_+[0,0,z]+d*250),Vector(-d));hd[i,j]=np.linalg.norm(np.array(h[0])[:2]-CEN_[:2]) if h[0] is not None else 0
        ear=(np.abs(np.abs(np.degrees(ph))-115)<32)[None]&(zs[:,None]<14);hd=np.where(ear,np.minimum(hd,66),hd);s.R=gaussian_filter(np.maximum(R,hd+3.),(1.5,1.2),mode=('nearest','wrap'));s.hd=hd
        if tie:
            PT=ties(*tie,s)
            if PT:
                PT=np.array(PT);d=PT-CEN_;az=np.degrees(np.arctan2(d[:,0],-d[:,1]));r=np.hypot(d[:,0],d[:,1]);dl=np.clip(r-s.rad(np.radians(az),PT[:,2]),-12,14);print('   envelope corrected by mm',dl.round(1).tolist(),flush=True);AZ=np.degrees(ph)[None];ZZ=zs[:,None];W=np.stack([np.exp(-(((AZ-a+180)%360-180)/20)**2-((ZZ-z_)/17)**2) for a,z_ in zip(az,PT[:,2])]);s.R=s.R+(W*dl[:,None,None]).sum(0)/np.maximum(W.sum(0),.35);s.R=np.maximum(s.R,hd+1.5)
        nz,na=s.R.shape;P=np.stack([s.R*np.sin(ph),-s.R*np.cos(ph),np.repeat(zs[:,None],na,1)],2)+CEN_;top=np.array([[*(P[-1].mean(0)[:2]),zs[-1]+1]]);V=np.vstack([P.reshape(-1,3),top]);ix=np.arange(nz*na).reshape(nz,na);j2=np.roll(np.arange(na),-1);Q=np.stack([ix[:-1],ix[:-1][:,j2],ix[1:][:,j2],ix[1:]],2).reshape(-1,4);T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]],np.stack([ix[-1],ix[-1][j2],np.full(na,nz*na)],1)]);s.V,s.T=V,T
    def rad(s,phi,z,G=None):
        G=s.R if G is None else G;from scipy.ndimage import map_coordinates as mc
        A=np.concatenate([G[:,-4:],G,G[:,:4]],1);return mc(A,[np.clip((z-s.zs[0])/2.,0,len(s.zs)-1),(np.degrees(phi)+180)/3.+4],order=1,mode='nearest')
    def depth(s,R3,a):
        """depth map of the envelope in one view + facing"""
        cx,cz=CH[a];st=2.;xs=np.arange(cx-WH/2,cx+WH/2,st);zs=np.arange(cz+HH/2,cz-HH/2,-st);B=BVHTree.FromPolygons((s.V@R3.T).tolist(),s.T.tolist());D=np.full((len(zs),len(xs)),np.nan);F_=np.zeros_like(D)
        for i,z in enumerate(zs):
            for j,x in enumerate(xs):
                h=B.ray_cast(Vector((x,-400,z)),Vector((0,1,0)))
                if h[0] is not None:D[i,j]=h[0][1];F_[i,j]=abs(h[1][1])
        ok=np.isfinite(D);ii=edt(~ok,return_distances=False,return_indices=True);D=D[ii[0],ii[1]];F_=np.where(ok,F_,0.);return gaussian_filter(D,1.4),gaussian_filter(F_,1.2),(xs[0],zs[0],st)
def trace(b,mask,n,seed,minlen=9.):
    rng=np.random.default_rng(seed);lum=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY);g=cv2.GaussianBlur(lum.astype(np.float32),(0,0),1.1);gx=cv2.Sobel(g,cv2.CV_32F,1,0);gy=cv2.Sobel(g,cv2.CV_32F,0,1);J=[cv2.GaussianBlur(a*mask,(0,0),4.) for a in(gx*gx,gx*gy,gy*gy)];th=.5*np.arctan2(2*J[1],J[0]-J[2])+np.pi/2;co=np.sqrt((J[0]-J[2])**2+4*J[1]**2)/(J[0]+J[2]+1e-3);c2=cv2.GaussianBlur(np.cos(2*th)*co*mask,(0,0),3);s2=cv2.GaussianBlur(np.sin(2*th)*co*mask,(0,0),3);th=.5*np.arctan2(s2,c2)
    ys,xs=np.where(mask);i=rng.choice(len(xs),n);P0=np.stack([xs[i],ys[i]],1).astype(float);ht,wd=mask.shape
    def grow(sg):
        P=P0.copy();a=th[P0[:,1].astype(int),P0[:,0].astype(int)];D=np.stack([np.cos(a),np.sin(a)],1)*sg;al=np.ones(n,bool);O=[P.copy()]
        for t in range(140):
            q=P+D*3.;qi=np.clip(q.round().astype(int),0,[wd-1,ht-1]);inb=(q[:,0]>1)&(q[:,1]>1)&(q[:,0]<wd-2)&(q[:,1]<ht-2)&mask[qi[:,1],qi[:,0]];a=th[qi[:,1],qi[:,0]];N__=np.stack([np.cos(a),np.sin(a)],1);N__*=np.sign((N__*D).sum(1)+1e-9)[:,None];ok=inb&((N__*D).sum(1)>.80)&al;al=ok;P=np.where(al[:,None],q,P);D=np.where(al[:,None],D*.45+N__*.55,D);D/=np.linalg.norm(D,axis=1)[:,None];O.append(P.copy())
        return np.stack(O,1)
    A=grow(1.);B=grow(-1.);C=np.concatenate([B[:,::-1],A[:,1:]],1);cu=np.c_[np.zeros(n),np.cumsum(np.linalg.norm(np.diff(C,axis=1),axis=2),1)];ln=cu[:,-1];kp=ln>minlen*PXH;C,cu,ln=C[kp],cu[kp],ln[kp];K_=24;u=np.linspace(0,1,K_);U=np.stack([np.stack([np.interp(u*ln[j],cu[j]+np.arange(cu.shape[1])*1e-6,C[j,:,c]) for c in(0,1)],1) for j in range(len(C))]);fl=U[:,0,1]>U[:,-1,1];U[fl]=U[fl][:,::-1];return U,ln/PXH
def colour(b,mask,ex,bg,U):
    hsv=cv2.cvtColor(b,cv2.COLOR_BGR2HSV);w_=cv2.dilate(((hsv[...,2]>236)&(hsv[...,1]<16)).astype(np.uint8),np.ones((5,5)))>0;core=cv2.erode((mask&~w_&~(cv2.dilate(bg.astype(np.uint8),np.ones((11,11)))>0)&(cv2.dilate(ex.astype(np.uint8),np.ones((15,15)))==0)).astype(np.uint8),np.ones((3,3))).astype(np.float32);bf=b.astype(np.float32);fl_=np.zeros_like(bf);fw=np.zeros_like(core)
    for sg in(2,5,12,30):a_=cv2.GaussianBlur(bf*core[...,None],(0,0),sg);w2=cv2.GaussianBlur(core,(0,0),sg);r_=np.clip(w2*6,0,1)*(1-fw);fl_+=a_/np.maximum(w2,1e-5)[...,None]*r_[...,None];fw+=r_
    c=np.clip(np.where(core[...,None]>0,bf,fl_/np.maximum(fw,1e-3)[...,None]),0,255).astype(np.float32);lin=s2l(cv2.GaussianBlur(c,(0,0),.7)/255).astype(np.float32);return cv2.remap(lin,U[...,0].astype(np.float32),U[...,1].astype(np.float32),cv2.INTER_LINEAR)[...,::-1]
def skinlike(b,m,ex,U):
    """strands near a skin border whose colour is skin, not hair"""
    lab_=cv2.cvtColor(cv2.GaussianBlur(b,(0,0),1.2),cv2.COLOR_BGR2LAB).astype(np.float32);A=lab_[cv2.erode(m.astype(np.uint8),np.ones((41,41)))>0][::7];cx=ex.shape[1]//2;e2=cv2.erode(ex.astype(np.uint8),np.ones((31,31)))>0;hh=np.zeros_like(e2);hh[int(.28*len(e2)):int(.62*len(e2))]=1;B=lab_[e2&hh][::5];S_w=np.cov(A.T)+np.cov(B.T);w=np.linalg.solve(S_w,A.mean(0)-B.mean(0));t=(A.mean(0)*.35+B.mean(0)*.65)@w;c=cv2.remap(lab_,U[...,0].astype(np.float32),U[...,1].astype(np.float32),cv2.INTER_LINEAR)@w;dt=cv2.distanceTransform((~ex).astype(np.uint8),cv2.DIST_L2,5);dd=cv2.remap(dt,U[...,0].astype(np.float32),U[...,1].astype(np.float32),cv2.INTER_LINEAR);return ((c<t)&(dd<6*PXH)).mean(1)>.45
OWN={'Gold':((-400,15),(500,501),(15,200)),'SilverShort':((-400,400),(500,501),(34,200)),'SilverLong':((500,501),(-8,50),(50,200)),'PurpleBlue':((-400,400),(500,501),(24,200))}
def FACEP(k,a,p,po):
    cx,cz=CH[a]
    if a==0:q=np.array(EXC[k][0],float);im=np.stack([(q[:,0]*np.exp(po[3])+po[4]),(q[:,1]*np.exp(po[3])+po[5])],1);X=(im-p[4:6])/np.exp(p[3]);X=X[X[:,1]>-105]
    else:
        x0,y0,w=T8.CR[k,a];q=np.array(NH[k,a][0],float);X=((q-[x0,y0])*1200/w/6.3*[1,-1]-p[4:6])/np.exp(p[3]);X=X[X[:,1]>-108]
    return np.int32(np.stack([(X[:,0]-cx)*PXH+RSH[0]/2,(cz-X[:,1])*PXH+RSH[1]/2],1))
def palette(k,c,ref):
    """keep every strand inside the colours of clean hair: no white fringe, no skin, no rim light"""
    f=lambda x:cv2.cvtColor((np.clip(l2s(x),0,1)).astype(np.float32).reshape(1,-1,3)[...,::-1].copy(),cv2.COLOR_BGR2LAB)[0];R_=f(ref);L_=f(c.reshape(-1,3));lo=np.percentile(R_,4,axis=0);hi=np.percentile(R_,97,axis=0)
    if k=='SilverShort':hi[1]=min(hi[1],1.5);lo[0]=np.percentile(R_,14)*0+np.percentile(R_[:,0],16)
    if k=='SilverLong':hi[1:]=np.minimum(hi[1:],[2.5,-3.5]);lo[1:]=np.minimum(lo[1:],hi[1:]-.5);lo[0]=np.percentile(R_[:,0],14)
    L_=np.clip(L_,lo,hi).astype(np.float32);o=cv2.cvtColor(L_[None],cv2.COLOR_LAB2BGR)[0][:,::-1];return s2l(np.clip(o,0,1)).astype(np.float32).reshape(c.shape)
def build(k,nst=(20000,26000,15000),seed=5,log=True):
    z=np.load(f'/home/claude/hs/work/s8_{k}.npz');v=z['v'].astype(float);PS={0:z['p'],45:z['p45'],90:z['p90']};po=np.load('/home/claude/hs/work/r6a.npz')[k+'_p'];IM_={a:himg(k,a,PS[a],po) for a in(0,45,90)};zs,ph,R_=envelope(k,PS,IM_,v);E_=Env(zs,ph,R_,v);rng=np.random.default_rng(seed);out=[]
    for a,n_ in zip((0,45,90),nst):
        if OWN[k][(0,45,90).index(a)][0]>400:continue
        b,m,ex,bg,br=IM_[a];cx,cz=CH[a];zz=cz+HH/2-(np.arange(RSH[1])+.5)/PXH;m=m&(zz>ZLOW[k]-6)[:,None];R3=cam(PS[a]);U,ln=trace(b,m,n_,seed+a);col=colour(b,m,ex,bg,U);inn=cv2.erode(m.astype(np.uint8),np.ones((61,61)))>0;ref_=s2l(b[inn][::9].astype(np.float32)/255)[:,::-1];col=palette(k,col,ref_);X=cx-WH/2+U[...,0]/PXH;Zv=cz+HH/2-U[...,1]/PXH;D,F_,(x0,z0,st)=E_.depth(R3,a);fi=lambda I:cv2.remap(I.astype(np.float32),((X-x0)/st).astype(np.float32),((z0-Zv)/st).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        Zh,(hx,hz,hs)=sil.zmap(v@R3.T,x0=-150,x1=190,z0=-190,z1=120,s=1.);hy=cv2.remap(np.minimum(Zh,999).astype(np.float32),((X-hx)/hs-.5).astype(np.float32),((hz-Zv)/hs-.5).astype(np.float32),cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=999.)
        if a==0:
            hs2=.8;Z6,(hx2,hz2,_)=sil.zmap(v@R3.T,x0=-150,x1=150,z0=-190,z1=145,s=hs2);hd=Z6<1e8;zz6=np.repeat((hz2-(np.arange(Z6.shape[0])+.5)*hs2)[:,None],Z6.shape[1],1);face=hd&(zz6>-100);dt6=cv2.distanceTransform((~hd).astype(np.uint8),cv2.DIST_L2,5)*hs2;w6=cv2.GaussianBlur(face.astype(np.float32),(0,0),9);f6=cv2.GaussianBlur((np.minimum(Z6,60)*face).astype(np.float32),(0,0),9)/np.maximum(w6,1e-4);far=46.+.55*dt6;t6=np.clip(dt6/22,0,1);out6=np.where(w6>1e-3,f6,far);out6=out6*(1-t6)+far*t6;Y6=np.where(face,Z6-(9. if k=='SilverShort' else 6.),out6+2);Y6=np.where((zz6<-62)&~face,np.minimum(np.maximum(out6,40),75),Y6);Y6=cv2.GaussianBlur(Y6.astype(np.float32),(0,0),5);y=cv2.remap(Y6,((X-hx2)/hs2-.5).astype(np.float32),((hz2-Zv)/hs2-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);fc6=1.
        else:y=fi(D)
        if k=='PurpleBlue' and a==0:y=y+58.*Sm_(-28,-58,Zv)
        if k=='SilverLong':y=y+15.*Sm_(25,-35,Zv)*Sm_(6,-22,X+0*Zv-0.) if a==45 else y
        lay=rng.random((len(U),1))**1.4*5.;y=y+lay;y=np.where((hy<900)&(Zv>-120),np.minimum(y,hy-1.4-.25*lay),y);y=gf1(gf1(y,2.,axis=1,mode='nearest'),1.2,axis=1,mode='nearest');y=np.where((hy<900)&(Zv>-105),np.minimum(y,hy-.7),y);P=np.stack([X,y,Zv],2)@R3;fc=fi(F_)
        az=np.degrees(np.arctan2(P[...,0],-(P[...,1]-CEN_[1])));lo,hi=OWN[k][(0,45,90).index(a)];mg=7.;am=np.median(az,axis=1);am=np.where((a==90)&(am<-90),180.,am);j_=rng.normal(0,3.5,len(am));own=(am>lo-mg+j_)&(am<hi+mg+j_);keep=(fc>.10)&own[:,None];keep=keep if a==90 else own[:,None]&(fc>.03) if a==45 else np.repeat((np.median(P[...,0],axis=1)<np.where((k=='Gold')&(np.median(P[...,2],axis=1)<58),13.,40. if k=='Gold' else 999.)+j_*.6)[:,None],P.shape[1],1);sk_=skinlike(b,m,ex,U);keep&=~sk_[:,None];mz=np.median(Zv,axis=1);mx=np.median(X,axis=1);drop=((mz<-78)&(mx<34)) if (k=='SilverLong' and a==45) else ((mz<-92)&(np.abs(mx)<62)) if (k=='SilverShort' and a==0) else np.zeros(len(mz),bool);keep&=~drop[:,None];hx_=np.median(P[...,0],axis=1);hz_=np.median(P[...,2],axis=1);side_=((hx_>7)|(hz_>66)) if (k=='SilverLong' and a==45) else np.ones(len(hx_),bool);keep&=side_[:,None]
        out.append(dict(a=a,P=P,c=col,keep=keep,side=side_,fc=fc,ln=ln,br=None if br is None else cv2.remap(br,U[...,0].astype(np.float32),U[...,1].astype(np.float32),cv2.INTER_NEAREST)>0))
        if log:print(f'   {k} {a}: strands {len(U)} mean length {ln.mean():.0f} mm, kept {keep.mean():.2f}',flush=True)
    S_=[]
    CV_={}
    for a in(0,45,90):
        R3=cam(PS[a]);FM=np.zeros((RSH[1],RSH[0]),np.uint8);cv2.fillPoly(FM,[FACEP(k,a,PS[a],po)],1);r_=int({0:3.5,45:7.,90:4.}[a]*PXH);FM=cv2.erode(FM,np.ones((2*r_+1,)*2));Zh,(hx,hz,hs)=sil.zmap(v@R3.T,x0=-150,x1=190,z0=-230,z1=120,s=1.);CV_[a]=(R3,FM,np.minimum(Zh,999).astype(np.float32),hx,hz,hs)
    def carve(P,own):
        """False where a strand would hang over skin that another picture shows as bare face"""
        g=np.ones(P.shape[:2],bool)
        for a,(R3,FM,Zh,hx,hz,hs) in CV_.items():
            if a==own or (own==0 and a==45):continue
            q=P@R3.T;cx,cz=CH[a];i=((cz+HH/2-q[...,2])*PXH).astype(int);j=((q[...,0]-cx+WH/2)*PXH).astype(int);ok=(i>=0)&(i<RSH[1])&(j>=0)&(j<RSH[0]);i=np.clip(i,0,RSH[1]-1);j=np.clip(j,0,RSH[0]-1);h=Zh[np.clip(((hz-q[...,2])/hs).astype(int),0,Zh.shape[0]-1),np.clip(((q[...,0]-hx)/hs).astype(int),0,Zh.shape[1]-1)];g&=~(ok&(FM[i,j]>0)&(q[...,1]<h+1.5))
        return g
    def cut(P,c,keep,r0,minpt=6,own=-1):
        """keep the longest good stretch of each strand; trimmed ends are staggered so they end in points, not in a line"""
        o=[];md=np.median(P,axis=1);keep=(keep>0)&carve(P,own)&~((md[:,2]<-80)&(md[:,1]<(62 if k=='SilverLong' else 34))&(np.abs(md[:,0])<(95 if k=='SilverLong' else 58)))[:,None]&~((P[...,2]<-80)&(P[...,1]<48)&(np.abs(P[...,0])<60))
        n_,K_=keep.shape;st=np.zeros(n_,int);best=np.zeros(n_,int);bs=np.zeros(n_,int);cur=np.zeros(n_,int)
        for j in range(K_):
            cur=np.where(keep[:,j],cur+1,0);u_=cur>best;best=np.where(u_,cur,best);bs=np.where(u_,j-cur+1,bs)
        g=best>=minpt;P,c,bs,best=P[g],c[g],bs[g].astype(float),best[g].astype(float);e_=bs+best-1;tr_=rng.random(len(P))**1.2*np.minimum(best*.6,11.);e_=np.where(e_<K_-1,e_-tr_,e_);bs=np.where(bs>0,bs+rng.random(len(P))**1.5*np.minimum(best*.3,4.),bs);best=np.maximum(e_-bs+1,3);u=np.linspace(0,1,K_)[None]*(best[:,None]-1)+bs[:,None];i=np.minimum(np.floor(u).astype(int),K_-2);f=(u-i)[...,None];r=np.arange(len(P))[:,None];P=P[r,i]*(1-f)+P[r,i+1]*f;c=c[r,i]*(1-f)+c[r,i+1]*f;L_=np.linalg.norm(np.diff(P,axis=1),axis=2).sum(1);rr=np.interp(np.linspace(0,1,K_),[0,.08,.8,1],[.45,1,1,.25])[None]*r0*rng.uniform(.8,1.2,(len(P),1))*np.clip(L_/30,.55,1)[:,None];S_.append((P,rr,c))
    MX=np.array([-1,1,1.])
    for q in out:cut(q['P'],q['c'],q['keep'],.215,own=q['a'])
    q9=[q for q in out if q['a']==90][0];q4=[q for q in out if q['a']==45];q4=q4[0] if q4 else None;az=lambda P:np.degrees(np.arctan2(P[...,0],-(P[...,1]-CEN_[1])));lo0=-60. if OWN[k][0][0]<400 else -46.
    nb=np.ones_like(q9['keep']) if q9['br'] is None else ~q9['br'];am9=np.median(az(q9['P']),axis=1);cut(q9['P']*MX,q9['c'],((am9>-lo0-8+rng.normal(0,4,len(am9)))[:,None])&nb&q9['keep'],.215)
    if k=='SilverLong':am4=np.median(az(q4['P']),axis=1);cut(q4['P']*MX,q4['c'],((am4>-6)&(am4<70)&q4['side'])[:,None]&(q4['fc']>.10),.215)
    # back of the head: the side hair carried round on the envelope
    P=q9['P'];A_=az(P);src=(A_>70)&(A_<150)&nb&(P[...,2]<78)&(np.hypot(P[...,0],P[...,1]-CEN_[1])>42)
    for tw,sg in((62,1),(62,-1),(38,1),(38,-1)):
        ph_=np.radians(A_+tw);d=P-CEN_;rr=np.hypot(d[...,0],d[...,1]);de=E_.rad(np.radians(np.clip(A_,-180,180)),P[...,2])-rr;pw=(ph_+np.pi)%(2*np.pi)-np.pi;rn=np.maximum(E_.rad(pw,P[...,2])-np.clip(de,0,6)-rng.random((len(P),1))*2.,5);Q=np.stack([rn*np.sin(ph_)*sg,-rn*np.cos(ph_),P[...,2]],2)+[0,CEN_[1],0];half=rng.random(len(P))<.40;cut(Q[half],q9['c'][half]*.96,src[half],.23)
    n0=len(S_)
    # undercoat: the same strands pushed inwards, wider and darker, so no scalp shows through
    for P,r,c in list(S_):
        g=rng.random(len(P))<.55;P,r,c=P[g],r[g],c[g];d=(P-CEN_);h=np.linalg.norm(d*[1,1,.6],axis=2,keepdims=True);sh=2.5+rng.random((len(P),1,1))*3.5;Q=P-d/h*np.minimum(sh,h*.12)+rng.normal(0,1.4,(len(P),1,3));S_.append((Q,r*1.55,c*.80))
    dic={}
    # nothing inside the skin
    B=BVHTree.FromPolygons(v.tolist(),L.ST.tolist())
    for i,(P,r,c) in enumerate(S_):
        f_=P.reshape(-1,3).copy();nr=np.where((f_[:,2]>-118))[0]
        for j in nr:
            h=B.find_nearest(Vector(f_[j]))
            if h[0] is not None and h[3]<6:
                s_=(f_[j]-np.array(h[0]))@np.array(h[1]);
                if s_<.55 and s_>-6:f_[j]+=np.array(h[1])*(.55-s_)
        P=gf1(f_.reshape(P.shape),.7,axis=1,mode='nearest');n=('X','r','c') if i==0 else (f'U{i-1}X',f'U{i-1}r',f'U{i-1}c')
        for a_,b_ in zip(n,(P,r,c)):dic[a_]=b_.astype(np.float32)
    np.savez(f'/home/claude/hs/work/hair8_{k}.npz',envR=E_.R,envz=zs,envph=ph,**dic);print(k,'total strands',sum(len(s[0]) for s in S_),flush=True)
if __name__=='__main__':
    for k in(sys.argv[1:] or CROP):build(k)
