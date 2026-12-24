"""everything the Blender file needs -> r8_scene.npz, r8_panel.json, textures"""
from r8core import *;import look as L,cv2,sty5 as sty,brow5 as B5,shot6 as S6,metal8,sheet8 as SH8,shutil
from skinmap8 import D5
L.EYES5=True;L.BEAUTY=True;out={}
TRI=np.concatenate([Q4[:,[0,1,2]],Q4[:,[0,2,3]]])
def frame(V,T):
    a=V[T[:,1]]-V[T[:,0]];n_=np.cross(a,V[T[:,2]]-V[T[:,0]]);a=a/np.maximum(np.linalg.norm(a,axis=1)[:,None],1e-9);n_/=np.maximum(np.linalg.norm(n_,axis=1)[:,None],1e-9);return a,np.cross(n_,a),n_
def follow(P,v,root=None,mats=None):
    """tie points to the face mesh: three vertices, their weights, and the offset in that triangle's own frame"""
    T_=TRI if mats is None else TRI[np.isin(np.r_[mt,mt],mats)];ar=np.linalg.norm(np.cross(v[T_[:,1]]-v[T_[:,0]],v[T_[:,2]]-v[T_[:,0]]),axis=1);T_=T_[ar>.02];B=BVHTree.FromPolygons(v.tolist(),T_.tolist());R_=P if root is None else root;T=[];W=[]
    for p in R_:
        h=B.find_nearest(Vector(p));t=T_[h[2]];a,b,c=v[t];uv=np.linalg.lstsq(np.stack([b-a,c-a],1),np.array(h[0])-a,rcond=None)[0];T.append(t);W.append([1-uv.sum(),*uv])
    T=np.array(T);W=np.array(W);
    if root is not None:n_=len(P)//len(root);T=np.repeat(T,n_,0);W=np.repeat(W,n_,0)
    a,b,n_=frame(v,T);d=P-np.einsum('ij,ijk->ik',W,v[T]);return T.astype(np.int32),W.astype(np.float32),np.stack([(d*a).sum(1),(d*b).sum(1),(d*n_).sum(1)],1).astype(np.float32)
def tube(Pt,r,q=3):
    n_,k,_=Pt.shape;t=np.gradient(Pt,axis=1);t/=np.maximum(np.linalg.norm(t,axis=2)[...,None],1e-9);a=np.cross(t,[.3,.9,.2]);a/=np.linalg.norm(a,axis=2)[...,None];b=np.cross(t,a);an=np.arange(q)*2*np.pi/q;V=np.stack([Pt+(a*np.cos(w)+b*np.sin(w))*r[...,None]*1.12 for w in an],2).reshape(-1,3);s=np.arange(n_)[:,None]*k*q;j=np.arange(k-1)[None]*q;return V,np.concatenate([np.stack([s+j+c,s+j+(c+1)%q,s+j+q+(c+1)%q,s+j+q+c],-1).reshape(-1,4) for c in range(q)]),k*q
def put(n_,V,F,v,root=None,mats=None,**a):
    T,W,O=follow(V,v,root,mats);out.update({n_+'_V':V.astype(np.float32),n_+'_F':F.astype(np.int32),n_+'_T':T,n_+'_W':W,n_+'_O':O});[out.__setitem__(n_+'_'+k,q.astype(np.float32)) for k,q in a.items()]
STY={}
for i,f in enumerate(FACES):
    k=FN8[f];v=Zs[f]['v'].astype(float);vi=verts8(whole(f));o=dict(sty.ST[k]);o.update(S6.OV.get(k,{}));e={**dict(liner=((.030,.010,.008),.96),smoke=((.20,.05,.03),.6),fold=((.20,.06,.045),.55),shimmer=((.95,.72,.62),.0),lower=((.25,.07,.05),.5),water=((.72,.36,.34),.9),occl=((.030,.018,.022),.75),lashcol=(.016,.007,.006)),**o.get('eye5',{})};R_,LU_,LL_=E5.build(vi,e.get('geo'))
    M_=lambda P:np.vstack([P,P*[-1,1,1]])
    # all soft make-up ribbons of one face in one mesh, colour and strength per point
    V=[];F=[];C=[];al=[];o_=0;wt=[]
    for nm in('smoke','lower','fold','occl','water','liner'):
        P_,Q_,A_=R_[nm];col,s=e[nm];s=s*dict(smoke=.45,lower=.55,fold=.55,liner=1.).get(nm,1.);V.append(M_(P_));q=np.vstack([Q_,Q_[:,::-1]+len(P_)])+o_;F.append(q);n_=2*len(P_);C.append(np.tile(col,(n_,1)));al.append(np.tile(A_,2)*s);wt.append(np.full(n_,0. if nm in('occl','water') else 1.));o_+=n_
    put(f'dress{i+1}',np.vstack(V),np.vstack(F),vi,col=np.vstack(C),a=np.concatenate(al),mk=np.concatenate(wt))
    LV=[];LF=[];LR=[];o_=0
    for (q,r) in(LU_,LL_):
        q=np.vstack([q,q*[-1,1,1]]);r=np.vstack([r,r])*1.45;V_,F_,m=tube(q,r);LV.append(V_);LF.append(F_+o_);LR.append(np.repeat(q[:,:1],1,1)[:,0]);o_+=len(V_)
    m=E5.HK*3;put(f'lash{i+1}',np.vstack(LV),np.vstack(LF),vi,root=np.vstack(LR),mats=[0,6,7])
    G=B5.grid(k,v,Zs[f]['p'],S1[k]['sc']);Q,r=B5.strands(G,v,**o.get('browk',{}));Q=np.vstack([Q,Q*[-1,1,1]]);r=np.vstack([r,r]);kk=[0,2,4,6];V_,F_,m=tube(Q[:,kk],r[:,kk]*1.05);put(f'brow{i+1}',V_,F_,v,root=Q[:,0],mats=[0])
    STY[f]=dict(iris=[float(c) for c in o['iris5']],brow=[float(c) for c in o['browcol']],lash=[float(c) for c in e['lashcol']],gloss=float(o.get('gloss',.35)),jaw=[float(SH8.JS[k][0]),[float(c) for c in SH8.JS[k][1]]],base=[float(c) for c in s2l_(cv2.imread(f'map8_{k}.png')[60:200:7,60:200:7].reshape(-1,3).mean(0)/255)[::-1]] if False else None)
    im=cv2.imread(f'map8_{k}.png');pc=np.median(im[40:200:4,40:200:4].reshape(-1,3),axis=0)[::-1]/255.;STY[f]['plain']=[float(c**2.2) for c in pc];cv2.imwrite(f'skin8_{f}.jpg',im,[1,93])
    print(f,{n_:out[n_].shape for n_ in out if n_.endswith(f'{i+1}_V')},flush=True)
    # hair: fewer, thicker strands for the editable file
    z=np.load(f'hair8_{k}.npz');sets=['']+[f'U{j}' for j in range(40) if f'U{j}X' in z.files];rng=np.random.default_rng(1);tot=[len(z[s+'X']) for s in sets];hal=len(sets)//2;KP=10;X=[];R=[];CC_=[]
    n0=sum(tot[:hal]);n1=sum(tot[hal:])
    for j,s in enumerate(sets):
        main_=j<hal;n_=tot[j];g=rng.random(n_)<(min(1,17000/n0) if main_ else min(1,6000/n1));x=z[s+'X'][g];ix=np.linspace(0,x.shape[1]-1,KP).round().astype(int);X.append(x[:,ix]);R.append(z[s+'r'][g][:,ix]*(1.75 if main_ else 2.3));CC_.append(z[s+'c'][g][:,ix])
    out[f'hair{i+1}_X']=np.concatenate(X).astype(np.float32);out[f'hair{i+1}_r']=np.concatenate(R).astype(np.float32);out[f'hair{i+1}_c']=np.concatenate(CC_).astype(np.float32);print('  hair',out[f'hair{i+1}_X'].shape)
V,F=metal8.build();v2=Zs['Face2']['v'].astype(float);put('metal',V,F,v2,mats=[0])
# keys of the face mesh
used=sorted({m for s in SL.values() for q in s for m in q}|{m for s in SH.values() for m in s}|{'EYE_Iris'});out['parts']=np.stack([PK8[p+'_'+f] for p in PARTS for f in FACES]).astype(np.float32);out['part_names']=np.array([p+'_'+f for p in PARTS for f in FACES]);out['used']=np.array(used);out['DU']=np.stack([dl(m) for m in used]).astype(np.float32);out['BASE']=BASE.astype(np.float32)
v=BASE;mw=L.makeup_weights(v);out['blush']=mw['blush'].astype(np.float32);out['jawsh']=JSH.astype(np.float32);from eyes5 import S as _S
out['plain']=np.maximum(_S(-128,-148,v[:,2]),_S(98,112,v[:,1])).astype(np.float32);lv=np.unique(L.F[L.M==7]);w=np.zeros(NV);w[lv]=1;out['lip']=w.astype(np.float32)
import tied;a=np.clip(tied.mask(v)/12-.05,0,1);a[np.abs(v[:,0])>76]=0;a[L.V0[:,2]<-70]=0;out['scalp']=a.astype(np.float32)
o=dict(sty.ST['SilverShort']);o.update(S6.OV['SilverShort']);o['brow5']=B5.grid('SilverShort',v2,Zs['Face2']['p'],S1['SilverShort']['sc']);bw=L._browmask(v2,o,None) if True else 0;out['browtint']=(bw*.5).astype(np.float32)
g,q_,dy=E5.iris_lum();ir=(1.22*g)[...,None]*np.ones(3,np.float32);e_=(1-E5.S(.95,1.045,q_));wt=np.array([.50,.49,.53],np.float32)*(1-.26*E5.S(1.2,2.4,q_))[...,None];im=np.where(e_[...,None]>.5,ir*.72,wt);cv2.imwrite('eye8.png',np.dstack([np.clip(ir*.72*e_[...,None]+wt*(1-e_[...,None]),0,1)**(1/2.2)*255,e_*255]).astype(np.uint8))
hc=[]
for i in range(4):hc.append([float(x) for x in np.median(out[f'hair{i+1}_c'].reshape(-1,3),axis=0)])
for f,c in zip(FACES,hc):STY[f]['hair']=c
np.savez('r8_scene.npz',**out);json.dump(dict(SL=SL,SH=SH,FACES=FACES,PARTS=PARTS,IRIS=IRISV,STY=STY),open('r8_panel.json','w'));print('keys',len(used)+24,'npz MB',round(__import__('os').path.getsize('r8_scene.npz')/1e6))
