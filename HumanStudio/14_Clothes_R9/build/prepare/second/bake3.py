"""python bake2.py outfit [size] : colour, relief, roughness, metal of the originals onto the light pieces (own transfer, no holes)"""
import sys,bpy,numpy as np,time,ctypes,cv2;from lower2 import COUNT;from base import normals
n=sys.argv[1];S=int(sys.argv[2]) if len(sys.argv)>2 else 4096;src=np.load(n+'.npz');fit=np.load(n+'_fit1.npz');low=np.load(n+'_low.npz');t0=time.time();lib=ctypes.CDLL('./bake.so')
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
T=src['lv'].reshape(-1,3).astype(np.int64);UV=src['uv'].reshape(-1,3,2);B=10**6;key=T[:,0]*B*B%(2**62)+T[:,1]*B+T[:,2];od=np.argsort(key);ks=key[od];lo={};hp,hn,ht,hu,hT=[],[],[],[],[];hw,uw,Tw=[],[],[];off=0
for p in COUNT[n]:
    i=fit[p+'.i'].astype(np.int64);t=fit[p+'.t'];own=p=='suit'
    if own:                                                                 # the suit is drawn by formulas further down, here only its shape
        q=fit[p+'.q'];hp.append(q);hn.append(normals(q,t));ht.append(t+off);hu.append(np.full((len(t),3,2),-1.));hT.append(np.tile((1.,0,0,1.),(len(t),1)));hw.append(ht[-1]);uw.append(hu[-1]);Tw.append(hT[-1]);off+=len(q)
    g=i[t];k=g[:,0]*B*B%(2**62)+g[:,1]*B+g[:,2];r=od[np.minimum(np.searchsorted(ks,k),len(ks)-1)];assert own or (T[r]==g).all(),p;
    if not own:q=fit[p+'.q'];N=normals(q,t);u=UV[r];e1,e2=q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]];d1,d2=u[:,1]-u[:,0],u[:,2]-u[:,0];det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1];sg=np.where(det<0,-1.,1.)[:,None];tg=(e1*d2[:,1:]-e2*d1[:,1:])*sg;tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-20;hp.append(q);hn.append(N);ht.append(t+off);hu.append(u);hT.append(np.c_[tg,sg]);hw.append(t+off);uw.append(u);Tw.append(np.c_[tg,sg]);off+=len(q)
    if n=='coat':                                                       # dark shade painted under arms and pockets of a light coat: take the cloth next to it. Buttons, buckles and straps stay
        a=cv2.blur(cv2.imread(n+'_color.png'),(9,9)).astype(int);x=u.mean(1);c_=a[np.clip(((1-x[:,1])*a.shape[0]).astype(int),0,a.shape[0]-1),np.clip((x[:,0]*a.shape[1]).astype(int),0,a.shape[1]-1)].mean(1);g_=q[t].mean(1);r_=np.abs(g_[:,0]);w=(c_<128)&~((g_[:,1]<-.075)&(r_<.24))&~((r_>.25)&(g_[:,2]>.86)&(g_[:,2]<.96))&~((g_[:,2]>1.37)&(r_>.09));print('Q dark',round(w.mean()*100,1),'%');ht[-1]=ht[-1][~w];hu[-1]=hu[-1][~w];hT[-1]=hT[-1][~w]
    if n=='rogue':                                                      # places the painter of the original left white take the colour next to them
        a=cv2.blur(cv2.imread(n+'_color.png'),(5,5)).min(2);x=u.mean(1);w=a[np.clip(((1-x[:,1])*a.shape[0]).astype(int),0,a.shape[0]-1),np.clip((x[:,0]*a.shape[1]).astype(int),0,a.shape[1]-1)]>178;print('Q white',p,round(w.mean()*100,1),'%');ht[-1]=ht[-1][~w];hu[-1]=hu[-1][~w];hT[-1]=hT[-1][~w]
    m=bpy.data.meshes.new(p);m.from_pydata(low[p+'.v'].tolist(),[],[[a for a in f if a>=0] for f in low[p+'.f'].tolist()]);m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));o=bpy.data.objects.new(p,m);s.collection.objects.link(o);m.uv_layers.new(name='UVMap');lo[p]=o
HR=np.cumsum([0]+[len(a) for a in ht]);whole=[np.concatenate(a) for a in(hw,uw,Tw)];hp,hn,ht,hu,hT=(np.concatenate(a) for a in(hp,hn,ht,hu,hT))
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in lo.values()];bpy.context.view_layer.objects.active=next(iter(lo.values()));bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.0015,area_weight=.2,correct_aspect=False,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(rotate=True,margin=.0018);bpy.ops.object.mode_set(mode='OBJECT');uvs={};LP,LN,LT,LS,LU=[],[],[],[],[]
if True:
    import xatlas;A=xatlas.Atlas()
    for p in lo:A.add_mesh(low[p+'.v'].astype(np.float32),low[p+'.f'][:,:3].astype(np.uint32))
    co=xatlas.ChartOptions();co.max_iterations=4;co.max_cost=3.2;co.normal_deviation_weight=1.5;co.normal_seam_weight=1.;co.roundness_weight=.02;co.straightness_weight=6.;po=xatlas.PackOptions();po.resolution=2040;po.padding=3;po.bilinear=True;po.create_image=False;po.bruteForce=False if hasattr(po,'bruteForce') else None if False else False;A.generate(co,po,False);print('Q atlas',A.chart_count,A.width,A.height,'use',round(float(A.utilization),2),A.atlas_count)
    for k,p in enumerate(lo):vm,ix,uv_=A[k];lo[p].data.uv_layers[0].data.foreach_set('uv',uv_[ix].astype(np.float32).ravel())
for p,o in lo.items():
    m=o.data;a=np.empty(len(m.loops)*2,np.float32);m.uv_layers[0].data.foreach_get('uv',a);uvs[p]=a.reshape(-1,2);m.calc_tangents();m.calc_loop_triangles();L=np.empty(len(m.loop_triangles)*3,int);m.loop_triangles.foreach_get('loops',L);tn=np.empty(len(m.loops)*3,np.float32);m.loops.foreach_get('tangent',tn);sg=np.empty(len(m.loops),np.float32);m.loops.foreach_get('bitangent_sign',sg);nn=np.empty(len(m.loops)*3,np.float32);m.loops.foreach_get('normal',nn);vi=np.empty(len(m.loops),int);m.loops.foreach_get('vertex_index',vi)
    LP.append(low[p+'.v'][vi[L]]);LN.append(nn.reshape(-1,3)[L]);LT.append(tn.reshape(-1,3)[L]);LS.append(sg[L][::3]);LU.append(uvs[p][L])
np.savez(n+'_uv.npz',**uvs);f32=lambda a:np.ascontiguousarray(np.concatenate(a) if isinstance(a,list) else a,dtype=np.float32);LP,LN,LT,LS,LU=map(f32,(LP,LN,LT,LS,LU));P=lambda a:a.ctypes.data_as(ctypes.c_void_p)
oi=np.full(S*S,-1,np.int32);ob=np.zeros((S*S,2),np.float32);fn=np.zeros((S*S,3),np.float32);ft=np.zeros((S*S,3),np.float32);fs=np.zeros(S*S,np.float32);TP=np.zeros((S*S,3),np.float32);hpf,hnf=f32(hp),f32(hn);hti=np.ascontiguousarray(ht,dtype=np.int32)
LR=np.cumsum([0]+[len(low[p+'.f']) for p in lo]);A_=lambda a:np.ascontiguousarray(a)
def bring(k,rows,hp_,hn_,ht_):
    """One piece takes its pictures from these rows only."""
    a,b_=LR[k],LR[k+1];o1=np.full(S*S,-1,np.int32);q1=np.zeros((S*S,2),np.float32);l=[A_(x[a:b_]) if len(x)==len(LS) else A_(x[3*a:3*b_]) for x in(LP,LN,LT,LS,LU)] if LP.ndim==2 else [A_(x[a:b_]) for x in(LP,LN,LT,LS,LU)];h=A_(ht_[rows[0]:rows[1]]);lib.transfer(S,int(b_-a),P(l[0]),P(l[1]),P(l[2]),P(l[3]),P(l[4]),len(h),P(hp_),P(hn_),P(h),ctypes.c_float(.006),ctypes.c_float(.08),P(o1),P(q1),P(fn),P(ft),P(fs),P(TP));m=np.flatnonzero((o1>=0)&(oi<0));return m,o1[m]+rows[0],q1[m]
at=lambda i,q,hp_,ht_:np.einsum('kc,kca->ka',np.c_[1-q.sum(1),q],hp_[ht_[i]])
new_=np.zeros(S*S,np.uint8)                                                # 1: cloth of the back put into a closed hole, 2: plain cloth
def cloth_of_the_back(p,X,rows):
    """Closed holes of the cardigan: the same knit from a place that is whole. Trunk: its back. Sleeve: the back of the same sleeve. X -> (triangle, shares)."""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    from warp import joints
    h=ht[rows[0]:rows[1]];mesh=trimesh.Trimesh(hp,h,process=False);tri=np.full(len(X),-1);tr=np.abs(X[:,0])<np.interp(X[:,2],[.93,1.12,1.31],[.215,.190,.165]);o=np.zeros((len(X),3));dr=np.tile((0,-1.,0),(len(X),1))
    arc=X[:,1]-X[:,0]*np.sign(X[:,0])*.35;o[:,0]=np.where(tr,(arc+.60)%.13-.065,0);o[:,1]=.45;z_=X[:,2];z_=np.where(z_>1.27,2.54-z_,z_);z_=np.where(z_<.965,1.93-z_,z_);o[:,2]=np.where(tr,z_,X[:,2])
    J=joints(15,['LeftUpperArm','LeftLowerArm','LeftHand']);z=X[:,2];cx=np.interp(-z,-J[:,2],J[:,0]);o[~tr,0]=(np.sign(X[:,0])*(cx+np.clip((X[:,1]-.01)*.5,-.022,.022)))[~tr]
    from lower2 import mouth
    fr_=mouth(X)|(tr&(X[:,1]<-.04)&(X[:,2]>1.08)&(X[:,2]<1.15)&(np.abs(X[:,0])<.150)&((X[:,0]<0)|(X[:,0]>.104)));fr_&=np.abs(X[:,0])<np.where(X[:,0]>0,.137,.150);o[fr_]=np.c_[X[fr_,0],np.full(fr_.sum(),-.45),2.30-X[fr_,2]];dr[fr_]=(0,1.,0)          # pocket: the ribs above it run on down
    loc,ray,f=RayMeshIntersector(mesh).intersects_location(o,dr,multiple_hits=True);y=np.full(len(X),-9.);k=np.argsort(loc[:,1]*np.where(fr_[ray],-1,1));tri[ray[k]]=f[k];y[ray[k]]=loc[k,1];ok=tri>=0;P0=np.c_[o[:,0],y,o[:,2]];q=np.zeros((len(X),2));q[ok]=trimesh.triangles.points_to_barycentric(hp[h[tri[ok]]],P0[ok])[:,1:];return tri+rows[0],np.clip(q,0,1),ok
for k,p in enumerate(lo):
    m,i,q=bring(k,(HR[k],HR[k+1]),hpf,hnf,hti)
    if n=='bow' and p!='skirt':
        from scipy.spatial import cKDTree
        X=TP[m];far_=np.linalg.norm(at(i,q,hp,ht)-X,axis=1)>.0045
        if p=='cardigan':lim=np.interp(X[:,2],[.955,1.08,1.16,1.19,1.25,1.29,1.312,1.34,1.37],[-.090,-.099,-.101,-.119,-.139,-.147,-.116,-.082,-.063])-.004;far_|=(X[:,0]>.124)&(X[:,2]>.955)&(X[:,2]<1.36)&(X[:,1]>lim)&(X[:,1]<.050)&(X[:,0]<np.interp(X[:,2],[.93,1.12,1.31,1.36],[.215,.190,.168,.165]))          # from the last rib to the back the original was left without paint
        if p=='cardigan':from lower2 import mouth,rough;far_|=rough(X)
        far_|=cKDTree(X[far_][::7]).query(X,distance_upper_bound=.0045,workers=2)[0]<.0045;j=np.flatnonzero(far_)
        if p=='cardigan':i2,q2,ok=cloth_of_the_back(p,X[j],(HR[k],HR[k+1]));i[j[ok]]=i2[ok];q[j[ok]]=q2[ok];new_[m[j[ok]]]=1;new_[m[j[~ok]]]=2
        else:new_[m[j]]=2
        new_[m[~far_]]|=0;print('Q',p,'closed holes %.1f%%'%(100*far_.mean()))
    oi[m]=i;ob[m]=q
use=np.flatnonzero(oi>=0);print('Q',n,'texels %.0f%%'%(100*len(use)/S/S),'time',round(time.time()-t0),flush=True)
t=oi[use];b=ob[use];w=np.c_[1-b.sum(1),b];uv=np.einsum('kc,kca->ka',w,hu[t]).astype(np.float32);hN=np.einsum('kc,kca->ka',w,hn[hti[t]]);hN/=np.linalg.norm(hN,axis=1,keepdims=True)+1e-12
def look(k):
    a=cv2.imread(f'{n}_{k}.png',cv2.IMREAD_COLOR if k in('color','normal') else cv2.IMREAD_GRAYSCALE);H,W=a.shape[:2];x=(uv[:,0]*W-.5);y=((1-uv[:,1])*H-.5);R=len(use)//8192+1;pad=R*8192-len(use);mx=np.pad(x,(0,pad)).reshape(R,8192).astype(np.float32);my=np.pad(y,(0,pad)).reshape(R,8192).astype(np.float32);o=[cv2.remap(a,mx[i:i+8192],my[i:i+8192],cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP) for i in range(0,R,8192)];o=np.concatenate(o).reshape(R*8192,-1)[:len(use)];return o
def fill(im,mask,r=12):
    """Colour runs on beyond the islands."""
    k=np.ones((3,3),np.uint8);m=mask.astype(np.uint8)
    for _ in range(r):
        d=cv2.dilate(im,k) if im.ndim==2 else np.dstack([cv2.dilate(im[:,:,c],k) for c in range(im.shape[2])]);n_=cv2.dilate(m,k);q=(n_>0)&(m==0);im[q]=d[q];m=n_
    e=mask.astype(np.uint8);mean=im[m>0].mean(0);im[m==0]=mean;return im
def put(vals,ch,k,size=S):
    im=np.zeros((S*S,ch),np.uint8);im[use]=vals;im=im.reshape(S,S,ch)[::-1];msk=(oi.reshape(S,S)[::-1]>=0);im=fill(np.ascontiguousarray(im if ch>1 else im[:,:,0]),msk)
    if size!=S:im=cv2.resize(im,(size,size),interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'bake_{n}_{k}.png',im,[cv2.IMWRITE_PNG_COMPRESSION,1])
su=(uv[:,0]<-.5)
if su.any():from suit_paint import paint;sc,sr,sh=paint(TP[use][su]);uv[su]=.5
co=look('color')
if su.any():co[su]=sc
if n=='coat':                                                               # takes the painted light and shade out of the light cloth: evenly over the garment, not over the picture
    from scipy.spatial import cKDTree
    lu=co.astype(np.float32).mean(1);cl=lu>95;P_=TP[use];sub=np.flatnonzero(cl)[::97];tr=cKDTree(P_[sub]);knots=P_[np.random.default_rng(0).choice(len(P_),9000,replace=False)];nb=tr.query(knots,k=160)[1];mean=np.median(co[sub][nb].astype(np.float32),1);tk=cKDTree(knots)
    for _ in range(3):mean=mean[tk.query(knots,k=9)[1]].mean(1)
    goal=np.median(co[cl],0).astype(np.float32);g=np.clip((goal/np.maximum(mean,40))**.9,.8,1.9);d_,j_=tk.query(P_,k=4,workers=2);w_=1/(d_+4e-3)**2;w_/=w_.sum(1,keepdims=True);G_=np.einsum('kc,kca->ka',w_,g[j_]);co=np.where(cl[:,None],np.clip(co*G_,0,255),co).astype(np.uint8)
NW=new_[use]
if NW.any():                                                                # the tone runs on evenly from the cloth around the hole
    from scipy.spatial import cKDTree
    P_=TP[use];pc=np.searchsorted(LR,0);own_=np.zeros(S*S,np.int8)
    for k,p in enumerate(lo):
        if n!='bow' or p=='skirt':continue
        a_,b_=LR[k],LR[k+1];mk=np.zeros((S,S),np.uint8);cv2.fillPoly(mk,[np.round(x*S-.5).astype(np.int32) for x in LU[3*a_:3*b_].reshape(-1,3,2)],1);cv2.dilate(mk,np.ones((3,3),np.uint8),mk);mine=mk.ravel()[use]>0;good=np.flatnonzero(mine&(NW==0));good=good[::23];bad=np.flatnonzero(mine&(NW>0));tr=cKDTree(P_[good]);kn=bad[np.random.default_rng(0).choice(len(bad),min(5000,len(bad)),replace=False)];tone=np.median(co[good][tr.query(P_[kn],k=220)[1]].astype(np.float32),1);tk=cKDTree(P_[kn])
        for _ in range(4):tone=tone[tk.query(P_[kn],k=24)[1]].mean(1)
        d_,j_=tk.query(P_[bad],k=6,workers=2);w_=1/(d_+6e-3)**2;w_/=w_.sum(1,keepdims=True);T_=np.einsum('kc,kca->ka',w_,tone[j_]);one=NW[bad]==1;ref=np.median(co[bad[one]].astype(np.float32),0) if one.any() else 1.;co[bad]=np.where(one[:,None],np.clip(co[bad]*(T_/ref),0,255),T_).astype(np.uint8)
        kd=lambda q_:(lambda d_,j_:np.einsum('kc,kca->ka',(1/(d_+6e-3)**2)/(1/(d_+6e-3)**2).sum(1,keepdims=True),tone[j_]))(*tk.query(q_,k=6,workers=2));gd=np.flatnonzero(mine&(NW==0));dn=tk.query(P_[gd],workers=2)[0];gd=gd[dn<.05];T1=kd(P_[gd]);c1=co[gd].astype(np.float32);lum=c1.mean(1)/T1.mean(1);sat=(c1.max(1)-c1.min(1))/np.maximum(c1.max(1),1);dk=(lum<.74)&(sat<.22);co[gd[dk]]=T1[dk].astype(np.uint8);print('Q',p,'grey specks %.2f%%'%(100*dk.mean()))
        # soft edge, 7 mm wide
        tb=cKDTree(P_[bad][::5]);dn,_=tb.query(P_[gd],distance_upper_bound=.004,workers=2);tg=cKDTree(P_[gd][::5]);dm,_=tg.query(P_[bad],distance_upper_bound=.004,workers=2);ed=np.r_[gd[np.isfinite(dn)],bad[np.isfinite(dm)]];w9=np.r_[1-dn[np.isfinite(dn)]/.004,1-dm[np.isfinite(dm)]/.004];src=np.r_[gd[np.isfinite(dn)],bad[np.isfinite(dm)]][::3]
        mean=co[src][cKDTree(P_[src]).query(P_[ed],k=40,workers=2)[1]].astype(np.float32).mean(1);co[ed]=(co[ed]*(1-.8*w9[:,None])+mean*.8*w9[:,None]).clip(0,255).astype(np.uint8)
flat_=np.zeros(len(use),bool)
if n=='gown':                                                               # the deep seams of the original are painted almost black: a seam stays, a tear does not
    from scipy.spatial import cKDTree
    P_=TP[use];mk=np.zeros((S,S),np.uint8);[cv2.fillConvexPoly(mk,np.round(x*S-.5).astype(np.int32),1) for x in LU[:3*LR[1]].reshape(-1,3,2)];cv2.dilate(mk,np.ones((3,3),np.uint8),mk);on=np.flatnonzero(mk.ravel()[use]>0);P1=P_[on];c1=co[on].astype(np.float32);sub=np.arange(0,len(P1),31);tr=cKDTree(P1[sub]);kn=P1[np.random.default_rng(0).choice(len(P1),16000,replace=False)];tone=np.quantile(c1[sub][tr.query(kn,k=90)[1]],.5,axis=1).astype(np.float32);d_,j_=cKDTree(kn).query(P1,k=4,workers=2);w_=1/(d_+4e-3)**2;w_/=w_.sum(1,keepdims=True);T1=np.einsum('kc,kca->ka',w_,tone[j_]);l_=c1.mean(1)/T1.mean(1);k_=l_<.58;co[on]=np.where(k_[:,None],T1*.74,c1).clip(0,255).astype(np.uint8);flat_[on]=(l_<.45)&(P1[:,2]>1.0);print('Q dark seams lightened %.1f%%, laid flat %.1f%%'%(100*k_.mean(),100*flat_.mean()))
put(co,3,'color');ro,me_=look('roughness')[:,:1],look('metallic')[:,:1]
if su.any():ro[su,0]=sr;me_[su]=0
if n=='coat':ro=np.where(me_<70,np.maximum(ro,178),ro).astype(np.uint8)          # cloth does not shine
put(ro,1,'roughness',S//2);put(me_,1,'metallic',S//2)
if len(whole[0])!=len(hti):                                                 # colour may come from the next light place, the relief comes from here
    raise SystemExit('not here');lib.transfer(S,len(LS),P(LP),P(LN),P(LT),P(LS),P(LU),len(hti),P(hpf),P(hnf),P(hti),ctypes.c_float(.006),ctypes.c_float(.08),P(oi),P(ob),P(fn),P(ft),P(fs),P(TP));use=np.flatnonzero(oi>=0);t=oi[use];b=ob[use];w=np.c_[1-b.sum(1),b];uv=np.einsum('kc,kca->ka',w,hu[t]).astype(np.float32);hN=np.einsum('kc,kca->ka',w,hn[hti[t]]);hN/=np.linalg.norm(hN,axis=1,keepdims=True)+1e-12
c=look('normal')[:,::-1].astype(np.float32)/127.5-1;tg=hT[t].astype(np.float32);hN=hN.astype(np.float32);X=tg[:,:3]-hN*(tg[:,:3]*hN).sum(1,keepdims=True);X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-12;Y=np.cross(hN,X)*tg[:,3:];d=X*c[:,:1]+Y*c[:,1:2]+hN*np.maximum(c[:,2:],.05);del X,Y,c
nl,tl=fn[use],ft[use]
if (NW==1).any():                                                           # relief of the back turned to where it lies now: across, upwards, outwards
    j=NW==1;up=np.array([0,0,1.],np.float32);fr=lambda a:(lambda v_:(np.cross(v_,a),v_,a))((lambda v_:v_/np.maximum(np.linalg.norm(v_,axis=1,keepdims=True),1e-6))(up-a*a[:,2:]));from_=np.einsum('kc,kca->ka',w[j],hp[hti[t[j]]]);good=np.flatnonzero(NW==0)[::5];A0=nl[good[cKDTree(TP[use][good]).query(from_,k=8,workers=2)[1]]].mean(1);A0/=np.linalg.norm(A0,axis=1,keepdims=True)+1e-9;A1,B1=fr(A0),fr(nl[j]);d[j]=sum((d[j]*x_).sum(1,keepdims=True)*y_ for x_,y_ in zip(A1,B1))
X=tl-nl*(tl*nl).sum(1,keepdims=True);X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-12;Y=np.cross(nl,X)*fs[use][:,None];o=np.stack([(d*X).sum(1),(d*Y).sum(1),np.maximum((d*nl).sum(1),.12*np.linalg.norm(d,axis=1))],1);o/=np.linalg.norm(o,axis=1,keepdims=True)+1e-12
far=np.linalg.norm(np.einsum('kc,kca->ka',w,hp[hti[t]])-TP[use],axis=1)>.014;far&=NW!=1;o[far|(NW==2)|flat_]=(0,0,1);print('Q flat',round(float(far.mean()),3))
if su.any():
    H_=np.full(S*S,np.nan,np.float32);H_[use[su]]=sh;H_=H_.reshape(S,S);P_=TP.reshape(S,S,3);D=[]
    for ax in(1,0):a_,b_=np.roll(H_,-1,ax),np.roll(H_,1,ax);l_=np.linalg.norm(np.roll(P_,-1,ax)-np.roll(P_,1,ax),axis=2);D.append(np.where(np.isfinite(a_)&np.isfinite(b_)&(l_<.004),(a_-b_)/np.maximum(l_,2e-4),0).ravel()[use[su]])
    m_=np.stack([-np.nan_to_num(D[0]),-np.nan_to_num(D[1])*np.sign(fs[use[su]]),np.ones(su.sum())],1);o[su]=m_/np.linalg.norm(m_,axis=1,keepdims=True)
put(np.clip((o[:,::-1]+1)*127.5+.5,0,255).astype(np.uint8),3,'normal');print('Q done',round(time.time()-t0))
