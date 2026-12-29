"""python bake2.py outfit [size] : colour, relief, roughness, metal of the originals onto the light pieces (own transfer, no holes)"""
import sys,bpy,numpy as np,time,ctypes,cv2;from retopo import COUNT;from base import normals
n=sys.argv[1];S=int(sys.argv[2]) if len(sys.argv)>2 else 4096;src=np.load(n+'.npz');fit=np.load(n+'_fit.npz');low=np.load(n+'_low.npz');t0=time.time();lib=ctypes.CDLL('./bake.so')
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
T=src['lv'].reshape(-1,3).astype(np.int64);UV=src['uv'].reshape(-1,3,2);B=10**6;key=T[:,0]*B*B%(2**62)+T[:,1]*B+T[:,2];od=np.argsort(key);ks=key[od];lo={};hp,hn,ht,hu,hT=[],[],[],[],[];hw,uw,Tw=[],[],[];off=0
for p in COUNT[n]:
    i=fit[p+'.i'].astype(np.int64);t=fit[p+'.t'];g=i[t];k=g[:,0]*B*B%(2**62)+g[:,1]*B+g[:,2];r=od[np.searchsorted(ks,k)];assert(T[r]==g).all(),p;q=fit[p+'.q'];N=normals(q,t);u=UV[r];e1,e2=q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]];d1,d2=u[:,1]-u[:,0],u[:,2]-u[:,0];det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1];sg=np.where(det<0,-1.,1.)[:,None];tg=(e1*d2[:,1:]-e2*d1[:,1:])*sg;tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-20;hp.append(q);hn.append(N);ht.append(t+off);hu.append(u);hT.append(np.c_[tg,sg]);hw.append(t+off);uw.append(u);Tw.append(np.c_[tg,sg]);off+=len(q)
    if n=='coat':                                                       # dark shade painted under arms and pockets of a light coat: take the cloth next to it. Buttons, buckles and straps stay
        a=cv2.blur(cv2.imread(n+'_color.png'),(9,9)).astype(int);x=u.mean(1);c_=a[np.clip(((1-x[:,1])*a.shape[0]).astype(int),0,a.shape[0]-1),np.clip((x[:,0]*a.shape[1]).astype(int),0,a.shape[1]-1)].mean(1);g_=q[t].mean(1);r_=np.abs(g_[:,0]);w=(c_<128)&~((g_[:,1]<-.075)&(r_<.24))&~((r_>.25)&(g_[:,2]>.86)&(g_[:,2]<.96))&~((g_[:,2]>1.37)&(r_>.09));print('Q dark',round(w.mean()*100,1),'%');ht[-1]=ht[-1][~w];hu[-1]=hu[-1][~w];hT[-1]=hT[-1][~w]
    if n=='rogue':                                                      # places the painter of the original left white take the colour next to them
        a=cv2.blur(cv2.imread(n+'_color.png'),(5,5)).min(2);x=u.mean(1);w=a[np.clip(((1-x[:,1])*a.shape[0]).astype(int),0,a.shape[0]-1),np.clip((x[:,0]*a.shape[1]).astype(int),0,a.shape[1]-1)]>178;print('Q white',p,round(w.mean()*100,1),'%');ht[-1]=ht[-1][~w];hu[-1]=hu[-1][~w];hT[-1]=hT[-1][~w]
    m=bpy.data.meshes.new(p);m.from_pydata(low[p+'.v'].tolist(),[],[[a for a in f if a>=0] for f in low[p+'.f'].tolist()]);m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));o=bpy.data.objects.new(p,m);s.collection.objects.link(o);m.uv_layers.new(name='UVMap');lo[p]=o
whole=[np.concatenate(a) for a in(hw,uw,Tw)];hp,hn,ht,hu,hT=(np.concatenate(a) for a in(hp,hn,ht,hu,hT))
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in lo.values()];bpy.context.view_layer.objects.active=next(iter(lo.values()));bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.0015,area_weight=.2,correct_aspect=False,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(rotate=True,margin=.0018);bpy.ops.object.mode_set(mode='OBJECT');uvs={};LP,LN,LT,LS,LU=[],[],[],[],[]
if n not in('knit','casual'):
    import xatlas;A=xatlas.Atlas()
    for p in lo:A.add_mesh(low[p+'.v'].astype(np.float32),low[p+'.f'][:,:3].astype(np.uint32))
    co=xatlas.ChartOptions();co.max_iterations=4;co.max_cost=3.2;co.normal_deviation_weight=1.5;co.normal_seam_weight=1.;co.roundness_weight=.02;co.straightness_weight=6.;po=xatlas.PackOptions();po.resolution=2040;po.padding=3;po.bilinear=True;po.create_image=False;po.bruteForce=False if hasattr(po,'bruteForce') else None if False else False;A.generate(co,po,False);print('Q atlas',A.chart_count,A.width,A.height,'use',round(float(A.utilization),2),A.atlas_count)
    for k,p in enumerate(lo):vm,ix,uv_=A[k];lo[p].data.uv_layers[0].data.foreach_set('uv',uv_[ix].astype(np.float32).ravel())
for p,o in lo.items():
    m=o.data;a=np.empty(len(m.loops)*2,np.float32);m.uv_layers[0].data.foreach_get('uv',a);uvs[p]=a.reshape(-1,2);m.calc_tangents();m.calc_loop_triangles();L=np.empty(len(m.loop_triangles)*3,int);m.loop_triangles.foreach_get('loops',L);tn=np.empty(len(m.loops)*3,np.float32);m.loops.foreach_get('tangent',tn);sg=np.empty(len(m.loops),np.float32);m.loops.foreach_get('bitangent_sign',sg);nn=np.empty(len(m.loops)*3,np.float32);m.loops.foreach_get('normal',nn);vi=np.empty(len(m.loops),int);m.loops.foreach_get('vertex_index',vi)
    LP.append(low[p+'.v'][vi[L]]);LN.append(nn.reshape(-1,3)[L]);LT.append(tn.reshape(-1,3)[L]);LS.append(sg[L][::3]);LU.append(uvs[p][L])
np.savez(n+'_uv.npz',**uvs);f32=lambda a:np.ascontiguousarray(np.concatenate(a) if isinstance(a,list) else a,dtype=np.float32);LP,LN,LT,LS,LU=map(f32,(LP,LN,LT,LS,LU));P=lambda a:a.ctypes.data_as(ctypes.c_void_p)
oi=np.full(S*S,-1,np.int32);ob=np.zeros((S*S,2),np.float32);fn=np.zeros((S*S,3),np.float32);ft=np.zeros((S*S,3),np.float32);fs=np.zeros(S*S,np.float32);TP=np.zeros((S*S,3),np.float32);hpf,hnf=f32(hp),f32(hn);hti=np.ascontiguousarray(ht,dtype=np.int32)
lib.transfer(S,len(LS),P(LP),P(LN),P(LT),P(LS),P(LU),len(hti),P(hpf),P(hnf),P(hti),ctypes.c_float(.006),ctypes.c_float(.08),P(oi),P(ob),P(fn),P(ft),P(fs),P(TP));use=np.flatnonzero(oi>=0);print('Q',n,'texels %.0f%%'%(100*len(use)/S/S),'time',round(time.time()-t0),flush=True)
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
co=look('color')
if n=='coat':                                                               # takes the painted light and shade out of the light cloth: evenly over the garment, not over the picture
    from scipy.spatial import cKDTree
    lu=co.astype(np.float32).mean(1);cl=lu>95;P_=TP[use];sub=np.flatnonzero(cl)[::97];tr=cKDTree(P_[sub]);knots=P_[np.random.default_rng(0).choice(len(P_),9000,replace=False)];nb=tr.query(knots,k=160)[1];mean=np.median(co[sub][nb].astype(np.float32),1);tk=cKDTree(knots)
    for _ in range(3):mean=mean[tk.query(knots,k=9)[1]].mean(1)
    goal=np.median(co[cl],0).astype(np.float32);g=np.clip((goal/np.maximum(mean,40))**.9,.8,1.9);d_,j_=tk.query(P_,k=4,workers=2);w_=1/(d_+4e-3)**2;w_/=w_.sum(1,keepdims=True);G_=np.einsum('kc,kca->ka',w_,g[j_]);co=np.where(cl[:,None],np.clip(co*G_,0,255),co).astype(np.uint8)
put(co,3,'color');ro,me_=look('roughness')[:,:1],look('metallic')[:,:1]
if n=='coat':ro=np.where(me_<70,np.maximum(ro,178),ro).astype(np.uint8)          # cloth does not shine
put(ro,1,'roughness',S//2);put(me_,1,'metallic',S//2)
if len(whole[0])!=len(hti):                                                 # colour may come from the next light place, the relief comes from here
    hti=np.ascontiguousarray(whole[0],dtype=np.int32);hu,hT=whole[1:];oi[:]=-1;lib.transfer(S,len(LS),P(LP),P(LN),P(LT),P(LS),P(LU),len(hti),P(hpf),P(hnf),P(hti),ctypes.c_float(.006),ctypes.c_float(.08),P(oi),P(ob),P(fn),P(ft),P(fs),P(TP));use=np.flatnonzero(oi>=0);t=oi[use];b=ob[use];w=np.c_[1-b.sum(1),b];uv=np.einsum('kc,kca->ka',w,hu[t]).astype(np.float32);hN=np.einsum('kc,kca->ka',w,hn[hti[t]]);hN/=np.linalg.norm(hN,axis=1,keepdims=True)+1e-12
c=look('normal')[:,::-1].astype(np.float32)/127.5-1;tg=hT[t].astype(np.float32);hN=hN.astype(np.float32);X=tg[:,:3]-hN*(tg[:,:3]*hN).sum(1,keepdims=True);X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-12;Y=np.cross(hN,X)*tg[:,3:];d=X*c[:,:1]+Y*c[:,1:2]+hN*np.maximum(c[:,2:],.05);del X,Y,c
nl,tl=fn[use],ft[use];X=tl-nl*(tl*nl).sum(1,keepdims=True);X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-12;Y=np.cross(nl,X)*fs[use][:,None];o=np.stack([(d*X).sum(1),(d*Y).sum(1),np.maximum((d*nl).sum(1),.12*np.linalg.norm(d,axis=1))],1);o/=np.linalg.norm(o,axis=1,keepdims=True)+1e-12
far=np.linalg.norm(np.einsum('kc,kca->ka',w,hp[hti[t]])-TP[use],axis=1)>.014;o[far]=(0,0,1);print('Q flat',round(float(far.mean()),3));put(np.clip((o[:,::-1]+1)*127.5+.5,0,255).astype(np.uint8),3,'normal');print('Q done',round(time.time()-t0))
