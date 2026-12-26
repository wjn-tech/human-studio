from lids import *
x_=np.load('expr.npz');En=list(x_['names']);ED=x_['D'].astype(float);mir=x_['mir'];nor=normals(R0,RT[np.isin(Rm,(0,7,8))])
def poly_dist(p,q):
    d=np.full(len(p),9.);s=np.zeros(len(p));l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    for i in range(len(q)-1):
        ab=q[i+1]-q[i];t=np.clip(((p-q[i])@ab)/max(ab@ab,1e-18),0,1);dd=np.linalg.norm(p-q[i]-t[:,None]*ab,axis=1);b=dd<d;d[b]=dd[b];s[b]=l[i]+t[b]*(l[i+1]-l[i])
    return d,s/l[-1]
up,lo=[at(R0,L['Rt'],L['er'][0][h]) for h in (0,1)]         # left eye, from the inner to the outer corner
if up[0,0]>up[-1,0]:up,lo=up[::-1],lo[::-1]
near=sv[np.linalg.norm(R0[sv]-L['eR'][0],axis=1)<.034]
def path(q,a,b):
    d,_=poly_dist(R0[near],q);m=np.full(nh,-1);m[near]=np.arange(len(near));ee=es[(m[es]>=0).all(1)];c=np.linalg.norm(R0[ee[:,0]]-R0[ee[:,1]],axis=1)*(1+((d[m[ee[:,0]]]+d[m[ee[:,1]]])/2/.00025)**2)
    G=sp.csr_matrix((np.r_[c,c],(np.r_[m[ee[:,0]],m[ee[:,1]]],np.r_[m[ee[:,1]],m[ee[:,0]]])),shape=(len(near),)*2);dd,pr=dijkstra(G,indices=m[a],return_predecessors=True);o=[m[b]]
    while o[-1]!=m[a]:o.append(pr[o[-1]])
    return near[np.array(o[::-1])]
nv_=lambda p:near[np.argmin(np.linalg.norm(R0[near]-p,axis=1)+np.where(nor[near,1]>.3,.01,0))]
ci,co_=nv_((up[0]+lo[0])/2),nv_((up[-1]+lo[-1])/2);U,Lw=path(up,ci,co_),path(lo,ci,co_);print('upper edge',len(U),'lower edge',len(Lw),'distance to the visible edge mm',poly_dist(R0[U],up)[0].max()*1e3,poly_dist(R0[Lw],lo)[0].max()*1e3)
ax=R0[co_]-R0[ci];ax/=np.linalg.norm(ax);X_=lambda v:(R0[v]-R0[ci])@ax/((R0[co_]-R0[ci])@ax)
def mono(x):
    x=np.maximum.accumulate(x);return x+np.arange(len(x))*1e-9
def lookup_(ids,s,s0):
    j=np.clip(np.searchsorted(s0,s,side='right')-1,0,len(s0)-2);t=np.clip((s-s0[j])/(s0[j+1]-s0[j]),0,1);return ids[j],ids[j+1],t
su,sl=mono(X_(U)),mono(X_(Lw))
A=dict(mA=np.zeros(nh,int),mB=np.zeros(nh,int),mT=np.zeros(nh),pA=np.zeros(nh,int),pB=np.zeros(nh,int),pT=np.zeros(nh),w=np.zeros(nh),k=np.zeros(nh),side=np.zeros(nh,int))
for ids,s,o,so in ((U,su,Lw,sl),(Lw,sl,U,su)):
    a,b,t=lookup_(o,s,so);A['pA'][ids],A['pB'][ids],A['pT'][ids]=a,b,t
# upper or lower lid: which edge is nearer along the mesh
el=np.linalg.norm(R0[es[:,0]]-R0[es[:,1]],axis=1);G=sp.csr_matrix((np.r_[el,el],(np.r_[es[:,0],es[:,1]],np.r_[es[:,1],es[:,0]])),shape=(nh,nh));inn=lambda q:q[1:-1]
dU=dijkstra(G,indices=inn(U),min_only=True);dL=dijkstra(G,indices=inn(Lw),min_only=True)
blink=ED[En.index('eyeBlink_L')];zone=np.zeros(nh,bool);zone[near]=1;isU=zone&(dU<=dL)&(dU<.03);isL=zone&(dL<dU)&(dL<.02)
for ids,s,sel,dd,reach in ((U,su,isU,dU,.016),(Lw,sl,isL,dL,.007)):
    v=np.flatnonzero(sel);sv_=np.clip(X_(v),0,1);a,b,t=lookup_(ids,sv_,s);A['mA'][v],A['mB'][v],A['mT'][v]=a,b,t
    geo=np.clip(1-dd[v]/reach,0,1);geo=geo*geo*(3-2*geo)
    if ids is U:
        dm=blink[a]*(1-t[:,None])+blink[b]*t[:,None];q=(blink[v]*dm).sum(1)/np.maximum((dm**2).sum(1),(1e-3)**2);w=np.clip(q,0,1)
        lining=nor[v]@np.array([0,-1,0])<-.1;w=np.where(lining,np.clip(1-dd[v]/.006,0,1),w)*np.clip((.03-dd[v])/.006,0,1)
    else:w=geo
    A['w'][v]=w
A['w'][U]=1;A['w'][Lw]=1
# smooth the weight a little over the mesh, edges stay 1
D_=np.asarray((G>0).sum(1)).ravel();pin=np.zeros(nh,bool);pin[U]=pin[Lw]=1
for _ in range(4):
    a=np.asarray((G>0)@A['w']).ravel()/np.maximum(D_,1);A['w']=np.where(pin|~zone,A['w'],.5*A['w']+.5*a)
A['w'][A['w']<.002]=0;A['frac']=np.where(isL,.1,.9)*(A['w']>0)
A['kind']=np.where(isU,1,np.where(isL,2,0));print('lid points',(A['w']>0).sum(),'upper',isU.sum(),'lower',isL.sum())
np.savez('lidL.npz',U=U,Lw=Lw,nor=nor,dU=dU,dL=dL,zone=zone,**A)
im=cv2.imread('lid.jpg')
for v in np.flatnonzero(A['w']>0):
    if nor[v,1]<.25:
        xx,yy=P2(R0[v]);g=A['w'][v];cv2.circle(im,(int(xx),int(yy)),3,(int(255*(1-g)),int(80+100*g),int(255*g)) if A['kind'][v]==1 else (60,int(255*g),60),-1)
cv2.imwrite('lid2.jpg',im)
