"""Numpy version of the living face: shapes + lids + contact. The Blender node group has to give the same."""
from lm import *
from scipy import sparse as sp
import sub,os
nh=15553;x_=np.load('expr.npz');En=list(x_['names']);ED={n:np.vstack([d,np.zeros((len(B)-nh,3),np.float32)]).astype(float) for n,d in zip(En,x_['D'])};mir=x_['mir']
if os.path.exists('S2.npz'):S2=sp.load_npz('S2.npz');z_=np.load('F2.npz');F2,src2=z_['F'],z_['s']
else:
    S2,F2,src2=sub.build(H['F'],len(B),2);sp.save_npz('S2.npz',S2);np.savez('F2.npz',F=F2,s=src2)
T2,fi2=tris(F2);M2=H['mat'][src2][fi2]
FM=H['F'];balls=[];bt=RT[np.isin(Rm,(1,2,3,4))]
for sg in (1,-1):
    t=bt[(B[bt][...,0].mean(1)*sg)>0];balls.append((np.unique(t),t))
corn=RT[np.isin(Rm,(1,4))]                      # outer skin of the eye: sclera and cornea
outer=[corn[(B[corn][...,0].mean(1)*sg)>0] for sg in (1,-1)];scl=[np.unique(RT[(Rm==1)&((B[RT][...,0].mean(1)*sg)>0)]) for sg in (1,-1)]
def ray(c,d,tv):
    """distance from c along unit d to the triangles, last hit"""
    a=tv[:,0]-c;e1=tv[:,1]-tv[:,0];e2=tv[:,2]-tv[:,0];out=np.zeros(len(d))
    for i in range(0,len(d),400):
        D_=d[i:i+400,None];h=np.cross(D_,e2[None]);det=(e1[None]*h).sum(-1);det=np.where(abs(det)<1e-18,1e-18,det);s=-a[None];u=(s*h).sum(-1)/det;q=np.cross(s,e1[None]);v=(D_*q).sum(-1)/det;t=(e2[None]*q).sum(-1)/det
        ok=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t>1e-5);out[i:i+400]=np.where(ok,t,0).max(1)
    return out
def rot(side,up):
    """turn of the eye for a look sideways (character left +) and up, degrees"""
    a,b=np.radians(side),np.radians(up);Rz=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);Rx=np.array([[1,0,0],[0,np.cos(-b),-np.sin(-b)],[0,np.sin(-b),np.cos(-b)]]);return Rz@Rx
def load_lid():
    l=np.load('lidL.npz');out=[]
    for s in range(2):
        q={k:l[k] for k in ('mA','mB','mT','pA','pB','pT','w','frac','kind')}
        if s:
            q={k:v[mir] for k,v in q.items()}
            for k in ('mA','mB','pA','pB'):q[k]=mir[q[k]]
        out.append(q)
    return out
LID=load_lid()
def lids(V,bl,gz=(np.eye(3),np.eye(3)),clear=None,contact=True):
    V=V.copy();h=V[:nh]
    for s in range(2):
        q=LID[s];c=h[scl[s]].mean(0);v=np.flatnonzero(q['w']>0);bv=balls[s][0];h[bv]=(h[bv]-c)@gz[s].T+c
        if bl[s]:
            P0=h.copy();ma=lambda i:P0[q['pA'][i]]*(1-q['pT'][i,None])+P0[q['pB'][i]]*q['pT'][i,None]-P0[i];g=ma(q['mA'][v])*(1-q['mT'][v,None])+ma(q['mB'][v])*q['mT'][v,None];h[v]+=g*(q['w'][v]*q['frac'][v]*bl[s])[:,None]
        if contact and clear is not None:
            z=np.flatnonzero(q['kind']>0);d=h[z]-c;r=np.linalg.norm(d,axis=1);d/=r[:,None];need=ray(c,d,h[outer[s]])+clear[z];h[z]=c+d*np.maximum(r,need)[:,None]
    return V
def clearance(states,cap_out=.0011,cap_in=.00005):
    m=np.full(nh,9.)
    for n in states:
        V=face(n)[:nh]
        for s in range(2):
            z=np.flatnonzero(LID[s]['kind']>0);c=V[scl[s]].mean(0);d=V[z]-c;r=np.linalg.norm(d,axis=1);m[z]=np.minimum(m[z],r-ray(c,d/r[:,None],V[outer[s]]))
    nor=np.load('lidL.npz')['nor'][:nh];inside=nor[:,1]>.1;m=np.minimum(m,np.where(inside,cap_in,cap_out));m=np.minimum(m,m[mir]);return m
def smooth(V):return S2@V
def pic(V,view='front',c=(0,0,-.045),h=.20,size=(330,390),**k):return show(S2@V,T2,M2,view,c,h,size,**k)
