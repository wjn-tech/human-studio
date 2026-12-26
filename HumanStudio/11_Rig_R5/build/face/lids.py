from lm import *
from scipy import sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
L=np.load('lm.npy',allow_pickle=True).item();R0=np.load('reg.npz')['R0'];F=H['F'];mat=H['mat'];nh=15553
e=np.concatenate([np.c_[F[:,i],np.where(F[:,(i+1)%F.shape[1]]>=0,F[:,(i+1)%F.shape[1]],F[:,0])] for i in range(F.shape[1])]);e=e[(e>=0).all(1)&(e[:,0]!=e[:,1])];e=np.unique(np.sort(e,1),axis=0);e=e[(e<nh).all(1)]
skinf=np.isin(mat,(0,8));sv=np.unique(F[skinf]);sv=sv[(sv>=0)&(sv<nh)];iss=np.zeros(nh,bool);iss[sv]=1
es=e[iss[e].all(1)]
eye=0;c=L['eR'][0];p=R0[sv];print('centre',c)
r=np.linalg.norm(p-c,axis=1);print('nearest skin',np.sort(r)[:10]*1e3)
ballv=np.unique(F[np.isin(mat,(1,))]);ballv=ballv[(ballv>=0)&(ballv<nh)];bl=ballv[R0[ballv,0]>0];rb=np.linalg.norm(R0[bl]-c,axis=1);print('sclera radius',rb.min(),rb.mean(),rb.max(),len(bl))
co=np.unique(F[np.isin(mat,(4,))]);co=co[(co>=0)&(co<nh)];co=co[R0[co,0]>0];print('cornea radius',np.linalg.norm(R0[co]-c,axis=1).min(),np.linalg.norm(R0[co]-c,axis=1).max())
# least squares sphere of the sclera
q=R0[bl];A=np.c_[2*q,np.ones(len(q))];s=np.linalg.lstsq(A,(q**2).sum(1),rcond=None)[0];print('sphere centre',s[:3],'R',np.sqrt(s[3]+s[:3]@s[:3]))
# wire picture around the left eye
import cv2
W=1000;hh=.05;im=np.full((700,W,3),40,np.uint8);cc=np.array([.033,0,-.0005]);sc=W/hh
def P2(v):return (W/2+(v[...,0]-cc[0])*sc,350-(v[...,2]-cc[2])*sc)
nor=normals(R0,RT[np.isin(Rm,(0,8))])
for a,b in es:
    if abs(R0[a,0]-cc[0])<.026 and abs(R0[a,2]-cc[2])<.018 and R0[a,1]<.012 and nor[a,1]<.25 and nor[b,1]<.25:
        x,y=P2(R0[[a,b]]);cv2.line(im,(int(x[0]),int(y[0])),(int(x[1]),int(y[1])),(170,170,170),1,cv2.LINE_AA)
for h,col in ((0,(0,255,255)),(1,(0,140,255))):
    for q in at(R0,L['Rt'],L['er'][0][h]):x,y=P2(q);cv2.circle(im,(int(x),int(y)),4,col,-1)
cv2.imwrite('lid.jpg',im)
