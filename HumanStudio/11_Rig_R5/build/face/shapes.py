"""The final set. Names as in Apple's ARKit list, so that any capture tool fits. browInnerUp and cheekPuff are kept per side."""
from face import *
import fit
R=np.load('reg.npz')['R0'][:nh];low,upp,gL,gU,isin=x_['low'],x_['upp'],x_['gumL'],x_['gumU'],x_['inner'];el=fit.e;deg=np.asarray(fit.Ad.sum(1)).ravel()
def soften(d,w,n):
    for _ in range(n):d=d+(w[:,None]*.5)*(fit.Ad@d/np.maximum(deg,1)[:,None]-d)
    return d
S={}
long=lambda n:n[:-2]+{'_L':'Left','_R':'Right'}[n[-2:]] if n[-2:] in ('_L','_R') else n
skin=~(isin|low|upp);cor=lambda sg:np.exp(-(np.linalg.norm(R-R[np.argmax(np.where(x_['lips'],R[:,0]*sg,-9))],axis=1)/.009)**2)*skin
for n in En:
    d=x_['D'][En.index(n)].astype(float)
    if n.startswith(('cheekRaiser','eyeBlink')):continue
    if n.startswith('mouthDimple'):d=soften(d*.6,np.maximum(cor(1),cor(-1)),14)
    if n.startswith('mouthRoll'):d=soften(d,np.maximum(cor(1),cor(-1)),8)
    if n.startswith('cheekPuff'):d*=.75
    S[long(n)]=d
# tongue: forward and down, and tip up to the teeth
y=R[:,1];tn=normals(np.load('reg.npz')['R0'],RT[Rm==6])[:nh];tc=np.array([0,.010,-.0635]);ton=isin&~gL&~x_['lips']&(((R-tc)*tn).sum(1)>.0005)&(abs(R[:,0])<.0215)&(y>-.0175)&(y<.036)&(R[:,2]>-.0705)&(R[:,2]<-.0505)
from scipy.sparse.csgraph import connected_components
_q=np.flatnonzero(ton);_k,_l=connected_components(fit.Ad[_q][:,_q],directed=False);_b=np.bincount(_l);ton[:]=0;ton[_q[_l==_b.argmax()]]=1;print('tongue',ton.sum(),R[ton].min(0),R[ton].max(0))
s=np.clip((.036-y)/.05,0,1);s=s*s*(3-2*s);d=np.zeros((nh,3));d[ton]=np.stack([-R[:,0]*.35*s,-.026*s**1.3,-.004*s-.004*s**4],1)[ton];keep=~(isin&~ton&~gL&~gU)
def relax(d,free):
    fr=np.flatnonzero(free);fx=np.flatnonzero(~free);d=d.copy();K=fit.K_;d[fr]=fit.splu((K[fr][:,fr]+sp.eye(len(fr))*1e-9).tocsc()).solve(-(K[fr][:,fx]@d[fx]));return d
free=isin&~ton&~gL&~gU&~x_['lips'];S['tongueOut']=soften(relax(d,free),isin&~gL&~gU,3)
d=np.zeros((nh,3));tip=s**3;d[ton]=np.stack([0*s,-.002*tip,.0075*tip],1)[ton];S['HS_tongueUp']=soften(relax(d,free),isin&~gL&~gU,3)
S['HS_bite']=np.load('bite.npy').astype(float)
for k in S:
    S[k]=S[k]*np.where(np.linalg.norm(S[k],axis=1)<1e-6,0,1)[:,None]
np.savez_compressed('shapes.npz',names=np.array(list(S)),D=np.stack(list(S.values())).astype(np.float32));print(len(S),'shapes',{k:round(float(np.linalg.norm(v,axis=1).max()*1e3),1) for k,v in S.items()})
