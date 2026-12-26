import os,ctypes,numpy as np,cv2
L=ctypes.CDLL(os.path.abspath('libras.so'));fp=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float));ip=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_int));bp=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte))
VIEW={'front':(0,0),'three':(38,4),'side':(90,0),'below':(0,-28),'left3':(-38,4),'top':(0,30)}
COL=np.array([[205,196,188],[236,236,238],[92,70,52],[60,44,34],[236,236,238],[226,220,205],[176,110,104],[196,150,142],[200,150,140]],np.float32)
def tris(F):
    T=[];I=[]
    for k in range(1,F.shape[1]-1):
        ok=(F[:,k+1]>=0);T.append(F[ok][:,[0,k,k+1]]);I.append(np.flatnonzero(ok))
    return np.concatenate(T).astype(np.int32),np.concatenate(I)
def normals(v,t):
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);N=np.zeros_like(v)
    for k in range(3):
        for a in range(3):N[:,a]+=np.bincount(t[:,k],n[:,a],len(v))
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20)
def show(v,t,mt,view='front',c=(0,0,0),h=.26,size=(420,520),skip=(4,),ss=2,light=(-.45,.55,.7),wire=None):
    """v in metres, Z up, front -Y. c = centre, h = height of the picture in metres"""
    az,el=np.radians(VIEW[view] if isinstance(view,str) else view);W,H=size[0]*ss,size[1]*ss;q=v-np.asarray(c)
    # camera right, up, toward viewer
    f=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]);r=np.array([np.cos(az),np.sin(az),0.]);u=np.cross(f,r)
    s=H/h;P=np.stack([W/2+q@r*s,H/2-q@u*s,q@f*s],1).astype(np.float32);n=normals(v,t);N=np.stack([n@r,n@u,n@f],1).astype(np.float32);ok=~np.isin(mt,skip)
    z=np.empty(W*H,np.float32);No=np.zeros((W*H,3),np.float32);M=np.empty(W*H,np.uint8);tt=np.ascontiguousarray(t[ok].astype(np.int32));mm=np.ascontiguousarray(mt[ok].astype(np.uint8))
    L.ras(fp(np.ascontiguousarray(P)),fp(np.ascontiguousarray(N)),ip(tt),bp(mm),len(tt),W,H,fp(z),fp(No),bp(M));No/=np.maximum(np.linalg.norm(No,axis=1,keepdims=True),1e-9);No*=np.where(No[:,2:]<0,-1,1)
    l=np.array(light);l=l/np.linalg.norm(l);k=np.clip(No@l,0,1);fl=np.clip(No@np.array([.75,.1,.6]),0,1);rim=np.clip(1-No[:,2],0,1)**3
    hv=l+np.array([0,0,1.]);hv/=np.linalg.norm(hv);sp=np.clip(No@hv,0,1)**30
    sh=(.10+.80*k+.22*fl+.10*rim)[:,None];im=COL[np.minimum(M,8)]*sh+sp[:,None]*np.where(np.isin(M,(1,2,3,5)),70,22)[:,None]
    # cheap ambient occlusion from depth
    Z=z.reshape(H,W);bgm=M.reshape(H,W)==255;Z2=np.where(bgm,Z[~bgm].min() if (~bgm).any() else 0,Z)/s;b=cv2.GaussianBlur(Z2.astype(np.float32),(0,0),H*.012);ao=np.clip(1-np.clip(b-Z2,0,.01)*70,.35,1);im*=ao.reshape(-1,1)
    im[M==255]=(70,70,72);return cv2.resize(np.clip(im,0,255).astype(np.uint8).reshape(H,W,3),size,interpolation=cv2.INTER_AREA)[...,::-1].copy()
def text(im,s,y=20):
    cv2.putText(im,s,(8,y),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,0,0),3,cv2.LINE_AA);cv2.putText(im,s,(8,y),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1,cv2.LINE_AA);return im
def grid(ims,cols):
    rows=[cv2.hconcat(ims[i:i+cols]+[np.zeros_like(ims[0])]*(cols-len(ims[i:i+cols]))) for i in range(0,len(ims),cols)];return cv2.vconcat(rows)
def matmap(v,t,mt,c,h,size=(900,700),view='front',skip=(4,)):
    """which material is seen, per pixel"""
    az,el=np.radians(VIEW[view] if isinstance(view,str) else view);W,H=size;q=v-np.asarray(c);f=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]);r=np.array([np.cos(az),np.sin(az),0.]);u=np.cross(f,r);s=H/h
    P=np.stack([W/2+q@r*s,H/2-q@u*s,q@f*s],1).astype(np.float32);ok=~np.isin(mt,skip);tt=np.ascontiguousarray(t[ok].astype(np.int32));mm=np.ascontiguousarray(mt[ok].astype(np.uint8));z=np.empty(W*H,np.float32);N=np.zeros((W*H,3),np.float32);M=np.empty(W*H,np.uint8);L.ras(fp(P),fp(np.zeros_like(P)),ip(tt),bp(mm),len(tt),W,H,fp(z),fp(N),bp(M));return M.reshape(H,W),z.reshape(H,W)/s
