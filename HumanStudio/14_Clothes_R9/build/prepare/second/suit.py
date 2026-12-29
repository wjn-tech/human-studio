"""The suit below the armour: own work, taken from her body like the stockings. The skin of the model figure, drawn taut over every hollow like stretch cloth. python suit.py"""
from warp import *
from conform import Under,dense_points
def make(arm=20):
    b,M,_=her(arm);n=normals(b,TRI);names=np.array(R.names);dom=names[R.bone[np.arange(len(b)),R.weight.argmax(1)]];hand=np.array([any(q in d for q in('Hand','Thumb','Index','Middle','Ring','Little')) for d in dom]);keep=~hand&(b[:,2]>.092)
    for S,s in(('Left',1),('Right',-1)):
        d=joints(arm,[S+'LowerArm',S+'Hand']);u=(d[1]-d[0])/np.linalg.norm(d[1]-d[0]);k=ISARM&(b[:,0]*s>0);keep&=~(k&((b-d[1])@u>-.004))
    c=(b[:,1]-.02)*.35;keep&=b[:,2]<1.482+c                                 # the collar is higher at the back
    T=TRI[keep[TRI].all(1)];n_,l=connected_components(coo_matrix((np.ones(2*len(T)),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),shape=(len(b),)*2));big=np.bincount(l).argmax();T=T[l[T[:,0]]==big];i=np.unique(T);t=np.searchsorted(i,T);e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0);eb,cn=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0,return_counts=True);edge=np.zeros(len(i),bool);edge[eb[cn==1].ravel()]=True;D=np.maximum(np.bincount(e.ravel(),minlength=len(i)),1)[:,None];lap=lambda a,ee,dd:np.stack([np.bincount(ee[:,0],a[ee[:,1],k],len(a))+np.bincount(ee[:,1],a[ee[:,0],k],len(a)) for k in range(3)],1)/dd
    x=b[i]+n[i]*.0032;U=Under([dense_points(b,TRI)]);be=eb[cn==1];bd=np.maximum(np.bincount(be.ravel(),minlength=len(i)),1)[:,None]
    for r in range(90):
        y=lap(x,e,D);yb=lap(x,be,bd);x=np.where(edge[:,None],.5*x+.5*yb,.35*x+.65*y);s,m,_=U(x);x+=np.maximum(.0030-s,0)[:,None]*m
    for r in range(4):x=np.where(edge[:,None],x,.6*x+.4*lap(x,e,D))
    for r in range(6):s,m,_=U(x);p=np.maximum(.0026-s,0)[:,None]*m;x+=.5*p+.5*lap(p,e,D)
    s,_,_=U(x);print('Q suit',len(x),len(t),'above the skin mm',np.quantile(s*1e3,[0,.01,.5,.95,1]).round(1));return x,t,arm
if __name__=='__main__':x,t,arm=make();np.savez('suit.npz',v=x,t=t)
