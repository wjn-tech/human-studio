"""Defined jawline: the jaw border is taken from the 45 and 90 degree pictures; the skin below it tucks in, the skin above it stays, lower cheeks slim slightly."""
from mv8 import *
def border(k,v,P):
    """3D jaw border on +x, ear lobe -> chin, as a smooth curve on the skin"""
    B=BVHTree.FromPolygons(v.tolist(),np.concatenate([Q4[mt==0][:,[0,1,2]],Q4[mt==0][:,[0,2,3]]]).tolist());pts=[]
    for a,S_ in((45,T8.S45[k]),(90,T8.S90[k])):
        if not S_['jaw']:continue
        p=P[a];R3=cam8(p);C=(tgt(T8.dense(S_['jaw'],25.))-p[4:6])/np.exp(p[3])
        for c in C:
            o=R3.T@np.array([c[0],-300,c[1]]);h=B.ray_cast(Vector(o),Vector(R3.T@np.array([0,1.,0])))
            if h[0] is not None and h[0][0]>4:pts.append([*h[0],a])
    pts=np.array(pts);lob=v[LB[1]];men=v[LMV['men']]*.5+v[LMV['pog']]*.5
    # parameter: angle around the jaw, from chin (0) to ear (1)
    return pts,lob,men
def cam8(p):return Ro.from_rotvec(p[:3]).as_matrix()

def curve8(k,v,P):
    """smooth border curve chin -> lobe, 80 points, with tangent, skin normal and the direction that points below the jaw"""
    pts,lob,men=border(k,v,P);q=pts[(pts[:,0]>18)&~((pts[:,3]==90)&(pts[:,1]<30))][:,:3];fr=v[LMV['men']]*np.array([0,1,1]);C0=np.array([0,fr[1]-6,v[LMV['men']][2]+.5])
    key=np.r_[0,np.hypot(q[:,0],q[:,1]-C0[1]),np.hypot(lob[0]-1,lob[1]-4-C0[1])];Q=np.vstack([C0,q,[lob[0]-1.5,lob[1]-5,lob[2]-3]]);w=np.r_[6.,np.ones(len(q)),3.];u=key/key.max();t=np.linspace(0,1,80);o=[]
    for c in range(3):
        A_=np.vander(u,5);co=np.linalg.lstsq(A_*w[:,None],Q[:,c]*w,rcond=None)[0];o.append(np.vander(t,5)@co)
    C=np.stack(o,1);C[:,0]=np.maximum(C[:,0],0);T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];B=BVHTree.FromPolygons(v.tolist(),L.ST.tolist());N_=[]
    for i,c in enumerate(C):h=B.find_nearest(Vector(c));C[i]=np.array(h[0]);N_.append(np.array(h[1]))
    N_=gaussian_filter1d(np.array(N_),5,axis=0,mode='nearest');N_/=np.linalg.norm(N_,axis=1)[:,None];C=gaussian_filter1d(C,2,axis=0,mode='nearest');D=np.cross(T,N_);D*=np.sign(-D[:,2:3]+.6*D[:,1:2]);D/=np.linalg.norm(D,axis=1)[:,None];return C,T,N_,D
def signed(v,C,D):
    """distance below (+) or above (-) the border for every vertex, both sides"""
    a=v*np.where(v[:,:1]<0,[-1,1,1],[1,1,1]);d,j=cKDTree(C).query(a);r=a-C[j];return np.sign((r*D[j]).sum(1))*d,j/(len(C)-1.),d
def define(k,v,P,amt=5.2,slim=1.3):
    C,T,N_,D=curve8(k,v,P);s,t,d=signed(v,C,D);sk_=np.isin(np.arange(NV),sk)&(v[:,1]<96);n_=np.zeros_like(v);n_[MV]=normals(v[MV]);n_[MV]=smoothn(n_[MV]);ax=np.abs(v[:,0]);ek=np.zeros(NV);ek[MV]=EARK
    off_=6.*(1-S(.12,.42,t));side=S(12,36,ax);w=S(-1.5+off_,9.5+1.4*off_,s)*(1-S(24,62,s))*side*(1-.75*S(.70,1.,t))*(1-ek)*S(-172,-140,v[:,2])*(1-S(70,95,v[:,1]))
    dv=-n_*np.array([1.,.55,1.])*(amt*w)[:,None]
    up=S(-46,-12,s)*(1-S(-9,3,s))*S(20,40,ax)*(1-S(40,72,v[:,1]))*(1-ek);dv-=n_*np.array([1.,.5,0.])*(slim*up)[:,None]
    o=v+np.where(sk_[:,None],dv,0);o=symm6(o);f_=fair(o,4.5);wf=(np.exp(-(s/14.)**2)*(1-S(30,44,ax))*S(4,12,s+14)*sk_)[:,None];o=o*(1-wf)+f_*wf;o=symm6(o);sh=np.exp(-((s-5.)/np.where(s<5,5.,36.))**2)*S(2,20,ax)*(1-ek)*(1-.8*S(30,88,v[:,1]))*(1-S(80,104,v[:,1]))*S(-175,-130,v[:,2]);sh=np.maximum(sh,.75*np.exp(-((s-8.)/np.where(s<8,6.,38.))**2)*(ax<24)*(v[:,1]>v[LMV['men']][1]-9));return o,np.where(np.isin(np.arange(NV),sk),sh,0),s
def smoothn(N_,it=12):
    K_,ar=lap(VA[MV]);A_=sp.diags(ar)+6.**2*K_;lu=sl.splu(A_.tocsc());o=np.stack([lu.solve(ar*N_[:,c]) for c in range(3)],1);return o/np.maximum(np.linalg.norm(o,axis=1)[:,None],1e-9)
if __name__=='__main__':
    import sys
    for k in names:
        z=dict(np.load(f's8_{k}.npz'));v=z['v0'].astype(float) if 'v0' in z else z['v'].astype(float);z['v0']=v;o,sh,s=define(k,v,{45:z['p45'],90:z['p90']});z['v']=o;z['js']=sh;z['jd']=s
        if 'g' not in z:z['g']=np.load('r8.npz')[k+'_g']
        np.savez(f's8_{k}.npz',**z);print(k,'moved max mm %.1f'%np.linalg.norm(o-v,axis=1).max())
