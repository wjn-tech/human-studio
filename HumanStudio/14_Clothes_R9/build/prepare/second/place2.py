"""Second package: the map of every piece onto our figure. Armour goes by its inner side, so that its thickness stays. Result <outfit>_fit0.npz (both walls). python place2.py outfit"""
from warp import *;import sys,trimesh
from pieces2 import O
from trimesh.ray.ray_pyembree import RayMeshIntersector
ISL=lambda s:'Left' if s>0 else 'Right'
def inner(v,t,z,c,fan=14,far=1.):
    """Distance from a middle line to the inner side of a ring-shaped piece: (x-, x+, y-, y+)."""
    r=RayMeshIntersector(trimesh.Trimesh(v,t,process=False));out=[]
    for a in(180,0,270,90):
        w=np.radians(a+np.linspace(-fan,fan,9));d=np.c_[np.cos(w),np.sin(w),0*w];o=np.tile((c[0],c[1],z),(9,1));l,i,_=r.intersects_location(o,d,multiple_hits=False);q=np.full(9,np.nan);q[i]=((l-o[i])*d[i]).sum(1)*np.cos(w[i]-np.radians(a));out.append(np.nanmedian(q) if np.isfinite(q).sum()>3 else np.nan)
    return np.array([c[0]-out[0],c[0]+out[1],c[1]-out[2],c[1]+out[3]])
def body_box(b,z,s=0,dz=.007):
    q=b[np.abs(b[:,2]-z)<dz];q=q[q[:,0]*s>.004] if s else q;return np.array([q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()])
def ring(g,rows):
    """rows: (height of the piece, height on her, inner box of the piece, box on her). Straight in between, runs on beyond the ends."""
    rows=sorted(rows,key=lambda r:r[0]);z=np.array([r[0] for r in rows]);A=[];Gb=np.array([np.asarray(r[2],float) for r in rows])
    for k in range(4):
        ok=np.isfinite(Gb[:,k])
        if not ok.all():print('   no inner side at',z[~ok],'side',k);Gb[:,k]=np.interp(z,z[ok],Gb[ok,k])
    rows=[(r[0],r[1],g_,r[3]) for r,g_ in zip(rows,Gb)]
    for _,hz,gb,hb in rows:ax=(hb[1]-hb[0])/(gb[1]-gb[0]);ay=(hb[3]-hb[2])/(gb[3]-gb[2]);A.append((hz,ax,hb[0]-ax*gb[0],ay,hb[2]-ay*gb[2]))
    A=np.array(A);f=[PC(z,A[:,k]) if len(z)>2 else (lambda q,k=k:np.interp(q,z,A[:,k])) for k in range(5)];c=np.clip(g[:,2],z[0],z[-1]);k0,k1=(A[1,0]-A[0,0])/(z[1]-z[0]),(A[-1,0]-A[-2,0])/(z[-1]-z[-2]);Z=f[0](c)+np.where(g[:,2]<z[0],(g[:,2]-z[0])*k0,0)+np.where(g[:,2]>z[-1],(g[:,2]-z[-1])*k1,0);return np.stack([f[1](c)*g[:,0]+f[2](c),f[3](c)*g[:,1]+f[4](c),Z],1)
def seat(q,t,skin,gap,scale=(1.,),dirs=None,tilt=(0,),keep=None,shift=.05,axis=0):
    """A stiff plate is moved and turned a little until it sits on her as closely as it can without going in."""
    from conform import Under
    from scipy.optimize import minimize
    U=Under([skin]);i=np.unique(t);rng=np.random.default_rng(0);i=rng.choice(i,min(3500,len(i)),replace=False);c=q[np.unique(t)].mean(0);best=(9e9,)
    if keep is not None:i=i[keep(q[i])]
    def go(p,x):
        a,b_,g=p[3:6];ca,sa,cb,sb,cg,sg=np.cos(a),np.sin(a),np.cos(b_),np.sin(b_),np.cos(g),np.sin(g);Rm=np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])@np.array([[cg,-sg,0],[sg,cg,0],[0,0,1]]);return ((x-c)*p[6])@Rm.T+c+p[:3]
    def cost(p):
        s,_,d=U(go(p,q[i]),k=3);n=np.minimum(s,.05);return 4e3*np.mean(np.maximum(gap-s,0)**2)*50+np.mean(np.sort(n)[:len(n)//3])*30+.02*np.sum((p[:3]/.02)**2)+.05*np.sum((p[3:6]/.15)**2)+.05*((p[6]-1)/.05)**2
    r=minimize(cost,np.r_[np.zeros(6),1.],method='Powell',options=dict(maxiter=12,xtol=1e-3,ftol=1e-4),bounds=[(-shift,shift)]*3+[(-.35,.35)]*3+[(.92,1.12)]);x=go(r.x,q);s,_,_=U(x[i],k=3);print('   seat',r.x.round(3).tolist(),'gap mm',np.quantile(s*1e3,[0,.05,.3,.5]).round(1).tolist());return x
def run(n):
    z=np.load(n+'.npz');v,c=z['v'],z['comp'];T=z['lv'].reshape(-1,3);o=O[n];arm=o['arm'];b,M,nb=her(arm);out={};trunk=b[~ISARM];S0=np.load('suit.npz')
    if n=='pilot':from conform import dense_points;skin=dense_points(S0['v'],S0['t']);sb=S0['v'];sarm=ISARM  # noqa
    for p,w in o['pieces'].items():
        s=1 if p.endswith('_L') else -1
        if w.get('own'):x,t=S0['v'],S0['t'];out.update({p+'.i':np.arange(len(x)),p+'.q':x,p+'.t':t});continue
        t=T[np.isin(c[T[:,0]],w['comp'])]
        if p[:-2]=='glove':from hand import outer;t=outer(v,t)
        i=np.unique(t);g=v[i];tt=np.searchsorted(i,t);e6=np.array([-1,1,-1,1.])
        if n=='bow':
            mid=dict(cardigan=-.3165,blouse=.0555,skirt=.3605)[p];g=g-(mid,0,0)
            if p=='skirt':
                bx=lambda hz,e:body_box(trunk,hz)+e*e6;q=ring(g,[(a,h,inner(g,tt,a,(0,0)) if in_ is None else np.array(in_),bx(h,e) if hb is None else np.array(hb)) for a,h,in_,e,hb in((.570,1.150,None,.006,None),(.540,1.106,None,.007,None))]+[(.45,.975,(-.0915,.0915,-.082,.080),(-.158*1.02,.158*1.02,-.098,.112)),(.33,.80,(-.1145,.1145,-.1005,.099),(-.176,.176,-.115,.118)),(.027,.375,(-.168,.168,-.142,.139),(-.243,.243,-.190,.200))])
            else:
                k=1.45 if p=='cardigan' else 1.475;top=(.600,1.492) if p=='cardigan' else (.600,1.502)
                if p=='blouse':q=ring(g,[(a,h,np.array(gb),np.array(hb)) for a,h,gb,hb in((.592,1.490,(-.029,.029,-.030,.030),(-.052,.052,-.040,.074)),(.560,1.442,(-.070,.070,-.040,.040),(-.098,.098,-.050,.084)),(.52,1.384,(-.084,.084,-.052,.045),(-.133,.133,-.072,.094)),(.45,1.285,(-.074,.074,-.074,.050),(-.132,.132,-.144,.080)),(.36,1.150,(-.066,.066,-.062,.048),(-.116,.116,-.112,.056)),(.28,1.030,(-.080,.080,-.064,.056),(-.150,.150,-.105,.095)))])
                else:q=ring(g,[(a,h,np.array(gb),np.array(hb)) for a,h,gb,hb in((.592,1.488,(-.040,.040,-.03,.052),(-.062,.062,-.030,.090)),(.550,1.425,(-.090,.090,-.052,.056),(-.146,.146,-.074,.114)),(.50,1.350,(-.105,.105,-.068,.056),(-.162,.162,-.124,.120)),(.45,1.280,(-.100,.100,-.072,.058),(-.158,.158,-.168,.106)),(.36,1.150,(-.098,.098,-.074,.058),(-.158,.158,-.150,.096)),(.215,.935,(-.108,.108,-.075,.060),(-.190,.190,-.122,.130)))])
                # sleeves go along the arm
                N=len(g);x=np.abs(g[:,0]);zz=g[:,2];L=(lambda a:np.interp(a,[.19,.25,.35,.45,.52,.57],[.145,.125,.110,.100,.092,.085])) if p=='cardigan' else (lambda a:np.interp(a,[.19,.25,.35,.45,.52,.57],[.112,.098,.089,.082,.079,.076]));sd=np.where(g[:,0]>0,-.005,.0)*(p=='cardigan');one=(zz<(.47 if p=='cardigan' else .48))&(x>L(zz)+sd+.004);zero=(x<L(zz)+sd-.012)|(zz<.18);e=np.r_[tt[:,[0,1]],tt[:,[1,2]],tt[:,[2,0]]]
                from scipy.sparse.linalg import cg
                from scipy.sparse import diags
                W=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(N,N)).tocsr();W.data[:]=1;D=np.asarray(W.sum(1)).ravel();free=~one&~zero;f=np.flatnonzero(free);Lp=diags(D)-W;A=Lp[f][:,f];rr=-Lp[f][:,np.flatnonzero(one)]@np.ones(one.sum());sw,_=cg(A,rr,x0=np.clip((x[f]-L(zz[f])-sd[f]+.012)/.03,0,1),rtol=1e-4,maxiter=1500,M=diags(1/D[f]));wt=one.astype(float);wt[f]=np.clip(sw,0,1);wt=wt*wt*(3-2*wt);a=np.zeros_like(g)
                for e_ in(1,-1):
                    m=g[:,0]*e_>0;d=joints(arm,[ISL(e_)+'UpperArm',ISL(e_)+'LowerArm',ISL(e_)+'Hand']);u=(d[2]-d[1])/np.linalg.norm(d[2]-d[1])
                    if p=='cardigan':src=[(x_,y_,z_) for x_,y_,z_ in zip((.098,.1235,.1585,.1705,.1825) if e_>0 else (-.090,-.1125,-.1525,-.1775,-.1835),(.006,.0075,.0075,-.001,-.003),(.555,.455,.355,.240,.198))];ks=[1.46,1.44,1.42,1.36,1.30]
                    else:src=[(.0955*e_,.0135,.555),(.109*e_,.008,.455),(.119*e_,.013,.355),(.128*e_,.010,.240),(.127*e_,.018,.200)];ks=[1.18,1.10,1.06,1.06,1.24]
                    a[m]=limb(g[m],src,[d[0]+(0,0,.012),d[0]*.5+d[1]*.5,d[1],d[2]-u*.045,d[2]+u*(.006 if p=='cardigan' else .010)],ks)
                q=q*(1-wt[:,None])+a*wt[:,None];out[p+'.w']=wt
        elif n=='gown':
            if p=='dress':
                g=g-(-.2055,0,0);q=ring(g,[(a,h,np.array(gb),np.array(hb)) for a,h,gb,hb in((.812,1.446,(-.094,.094,-.036,.041),(-.104,.104,-.024,.074)),(.765,1.355,(-.0885,.0885,-.098,.055),(-.137,.137,-.115,.098)),(.735,1.285,(-.0885,.0885,-.100,.051),(-.135,.135,-.148,.080)),(.69,1.215,(-.076,.076,-.079,.042),(-.126,.126,-.122,.064)),(.635,1.130,(-.0655,.0655,-.074,.032),(-.112,.112,-.109,.048)),(.585,1.045,(-.090,.090,-.078,.048),(-.143,.143,-.103,.086)),(.52,.935,(-.104,.104,-.080,.062),(-.172,.172,-.086,.109)),(.45,.83,(-.1015,.1015,-.084,.057),(-.176,.176,-.096,.098)),(.29,.50,(-.121,.121,-.091,.071),(-.200,.200,-.125,.125)),(.0,-.050,(-.258,.258,-.177,.223),(-.420,.420,-.262,.375)))])
            else:
                g=g-(.2405,0,0);x,y,zz=np.abs(g[:,0]),g[:,1],g[:,2];Yb=np.interp(x,[0,.075,.100,.115,.128,.140,.155,.175,.2],[.118,.108,.088,.060,.022,-.006,-.020,-.014,.008]);h=np.clip((zz-.54)/.08,0,1);h=h*h*(3-2*h)*np.clip((.150-x)/.02,0,1)+(1-np.clip((.150-x)/.02,0,1))*h;Y=Yb*h+(1-h)*-.004;q=np.stack([g[:,0]*1.50+np.sign(g[:,0])*.004,y*1.35+Y,1.175+(zz-.735)*1.42],1)
        else:
            trunk_=np.r_[sb[(np.abs(sb[:,0])<.150)|(sb[:,2]<.86)]]
            if p=='chest':rows=[(a,h,inner(g,tt,a,(0,0)),body_box(sb[np.abs(sb[:,0])<np.interp(sb[:,2],[1.1,1.25,1.36],[.150,.150,.140])],h)+e*e6) for a,h,e in((.935,1.168,.010),(.965,1.208,.010),(.995,1.262,.010),(1.03,1.312,.010))];g1=rows[-1][2];h1=rows[-1][3];rows=[(.885,1.105,rows[0][2],body_box(trunk_,1.105)+e6*.010)]+rows+[(1.095,1.408,np.array([-.0935,.0935,-.047,.085]),np.array([-.105,.105,-.050,.108])),(1.140,1.462,np.array([-.0935,.0935,-.020,.055]),np.array([-.100,.100,-.018,.078]))];q=ring(g,rows);print('   chest',[(np.round(r[2],3).tolist(),np.round(r[3],3).tolist()) for r in rows])
            elif p=='belt':q=ring(g,[(a,h,inner(g,tt,a,(0,-.01)),body_box(trunk_,h)+.010*e6) for a,h in((.793,1.016),(.835,1.070))])
            elif p[:-2]=='thigh':
                cx=.050*s;k=inner(g,tt,.647,(cx,0.));h=body_box(sb,.752,s);h=h+.009*e6;h2=body_box(sb,.66,s)+.012*e6;h3=body_box(sb,.835,s)+.014*e6;q=ring(g,[(.56,.640,k,np.array([h2[0],h2[1],h2[2],h2[3]]) if s>0 else h2),(.647,.752,k,h),(.72,.842,k,h3 if s<0 else h3)])
            elif p[:-2]=='shin':
                rows=[]
                for a,h,e in((.235,.232,.012),(.30,.312,.012),(.36,.386,.012),(.395,.430,.013)):rows.append((a,h,body_box(g,a,0,.004),body_box(sb,h,s)+np.array([-1,1,-1.35,.9])*(e+.003)))
                q=ring(g,rows)
            elif p[:-2]=='knee':q=(g-(.081*s,-.012,.478))*1.30+(.0935*s,-.036-.008,.524);q=seat(q,tt,skin,.006)
            elif p[:-2]=='fore':
                d=joints(arm,[ISL(s)+'LowerArm',ISL(s)+'Hand']);u=(d[1]-d[0])/np.linalg.norm(d[1]-d[0]);q=limb(g,[(.2435*s,.018,.95),(.243*s,.0145,.88),(.246*s,.001,.80),(.2495*s,-.004,.763)],[d[1]-u*.196,d[1]-u*.124,d[1]-u*.042,d[1]-u*.006],[1.30,1.30,1.32,1.42])
            elif p[:-2]=='glove':
                from hand import go
                d=joints(arm,[ISL(s)+'LowerArm',ISL(s)+'Hand',ISL(s)+'MiddleProximal']);u=(d[1]-d[0])/np.linalg.norm(d[1]-d[0]);q,out[p+'.finger']=go(g,tt,s,arm,1.24,([(.2555*s,-.006,.742),(.2555*s,-.009,.722),(.2535*s,-.019,.668)],[d[1]-u*.016,d[1]+u*.006,d[2]],[1.28,1.28,1.24]))
            elif p[:-2]=='shoulder':
                J=joints(arm,[ISL(s)+'UpperArm',ISL(s)+'LowerArm']);q=(g-(.205*s,.032,1.045))*1.22;q=q+J[0]+np.array([.034*s,.0,-.002]);out[p+'.pre']=q.copy();pad=np.isin(c[i],w['comp'][1:2]);q=seat(q,tt[pad[tt].all(1)],skin,.004)
        out[p+'.i'],out[p+'.q'],out[p+'.t']=i,q,tt;print('Q',n,p,len(i),len(tt),q.min(0).round(3).tolist(),q.max(0).round(3).tolist(),flush=True)
    np.savez(n+'_fit0.npz',**out)
if __name__=='__main__':
    for n in sys.argv[1:]:run(n)
