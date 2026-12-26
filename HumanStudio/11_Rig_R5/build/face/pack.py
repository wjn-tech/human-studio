"""expr/shapes/lid tables -> project data files"""
from live import *
import os,sys
D_=os.environ['HS_OUT']+'/';o={'names':np.array([str(n) for n in SH])}
for n,d in SH.items():
    d=d[:nh];i=np.flatnonzero(np.linalg.norm(d,axis=1)>1e-5);o[f'{n}.i']=i.astype(np.uint16);o[f'{n}.d']=(np.round(d[i]*2**20)/2**20).astype(np.float32)
np.savez_compressed(D_+'Face_Shapes_R5.npz',**o)
l=np.load('lidL.npz');side=np.zeros(nh,np.int8);T=dict(ma=np.zeros(nh,np.int32),mb=np.zeros(nh,np.int32),mt=np.zeros(nh,np.float32),pa=np.zeros(nh,np.int32),pb=np.zeros(nh,np.int32),pt=np.zeros(nh,np.float32),weight=np.zeros(nh,np.float32))
for s in range(2):
    q=LID[s];z=q['kind']>0;side[z]=s+1
    for a,b in (('ma','mA'),('mb','mB'),('mt','mT'),('pa','pA'),('pb','pB'),('pt','pT')):T[a][z]=q[b][z]
    T['weight'][z]=(q['w']*q['frac'])[z]
ball=np.zeros(nh,np.int8);white=np.zeros(nh,np.int8);ex={}
for s in range(2):
    ball[balls[s][0]]=s+1;white[scl[s]]=s+1;ex[f'outer{s+1}']=outer[s].astype(np.int32)
ST=[f'face{i}' for i in range(5)]+[n for n in H['snames'] if n[0].isupper()];cl=np.full(nh,9.)
sys.path.insert(0,os.environ['HS_ROOT']+'/11_Rig_R5');from rig import face as FM
nor=l['nor'][:nh];cap=np.where(np.where(side==2,nor[mir][:,1],nor[:,1])>.1,.00005,.0008)
for n in ST:
    V=face(n)[:nh]
    for s in range(2):
        z=np.flatnonzero(side==s+1);w=V[white==s+1];c=(w.min(0)+w.max(0))/2;d=V[z]-c;r=np.linalg.norm(d,axis=1);cl[z]=np.minimum(cl[z],r-FM.skin_radius(c,d/r[:,None],V[ex[f'outer{s+1}']]))
cl=np.minimum(cl,cl[mir]);cl=np.where(side>0,np.minimum(cl,cap),0)-1e-7
np.savez_compressed(D_+'Face_Lids_R5.npz',side=side,ball=ball,white=white,clear=cl.astype(np.float32),**T,**ex)
import os;print({f:os.path.getsize(D_+f) for f in ('Face_Shapes_R5.npz','Face_Lids_R5.npz')});FM._data[0]=None
