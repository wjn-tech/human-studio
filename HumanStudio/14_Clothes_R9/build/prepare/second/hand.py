"""Gloves: every finger of the glove goes onto the finger of her hand. The tips are the places farthest from the cuff, a finger is what lies closer to its own tip than to the place where the fingers meet."""
from warp import *
from scipy.sparse.csgraph import dijkstra
FING=('Thumb','Index','Middle','Ring','Little')
def middle(v,d,lo,hi,n):
    """Middle line of a finger: rings of equal distance to the tip."""
    k=np.linspace(lo,hi,n);h=(k[1]-k[0])*.75;out=[]
    for a in k:q=v[np.abs(d-a)<h];out.append((q.max(0)+q.min(0))/2 if len(q)>5 else np.full(3,np.nan))
    return k,np.array(out)
def glove(v,t,s,arm,wide=1.0,say=False):
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0);l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1);n=len(v);g=coo_matrix((np.r_[l,l],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr();top=v[:,2]>np.quantile(v[:,2],.985);d=dijkstra(g,indices=np.flatnonzero(top),min_only=True);d[~np.isfinite(d)]=0;L=v[:,2].max()-v[:,2].min();tips=[];m=d.copy()
    while len(tips)<4:                                                       # a new tip is far from the cuff and far from the other tips
        i=int(m.argmax());tips.append(i);q=dijkstra(g,indices=i,limit=.40*L);m[q<.30*L]=-1
    m=np.where((np.abs(v[:,0])<.232)&np.isfinite(d),d,-1);tips.append(int(m.argmax()));D=np.array([dijkstra(g,indices=i) for i in tips]);T=v[tips];S=ISL(s)
    J={f:joints(arm,[S+f+q for q in(('Metacarpal','Proximal','Distal','Distal+') if f=='Thumb' and S+f+'Metacarpal' in R.row else ('Proximal','Intermediate','Distal','Distal+') if S+f+'Intermediate' in R.row else ('Proximal','Distal','Distal+'))]) for f in FING}
    who=dict(zip(FING,[4]+sorted(range(4),key=lambda k:T[k,1])))
    if say:print('   tips',{f:T[k].round(3).tolist() for f,k in who.items()},'her',{f:J[f][3].round(3).tolist() for f in FING})
    return who,D,T,J,d,g
def ISL(s):return 'Left' if s>0 else 'Right'
def go(v,t,s,arm,scale,cuff):
    """v: glove in its file. Returns it on her hand. scale: how much bigger the fingers are than in the file. cuff: places (file, her, scale) for the part above the knuckles."""
    who,D,T,J,d,g=glove(v,t,s,arm,say=True);ang=lambda q:np.arctan2(q[1],q[0]);w=ang(J['Index'][0]-J['Little'][0])-ang(T[who['Index']]-T[who['Little']]);w=np.arctan2(np.sin(w),np.cos(w));print('   turned by',round(np.degrees(w)));m=np.array([np.interp(v[:,2],np.array(cuff[0])[::-1][:,2],np.array(cuff[0])[::-1][:,q]) for q in(0,1)]).T;R2=np.array([[np.cos(w),-np.sin(w)],[np.sin(w),np.cos(w)]]);v=np.c_[(v[:,:2]-m)@R2.T+m,v[:,2]];LF=.36*(v[:,2].max()-v[:,2].min());palm=limb(v,*cuff);out=palm.copy();W=np.zeros((5,len(v)));Q=np.zeros((5,len(v),3))
    for k,f in enumerate(FING):
        i=who[f];other=np.delete(np.arange(5),i);dd=D[i];lf=LF*(.92 if f=='Thumb' else .80 if f=='Little' else 1.);own=(dd<lf*1.35)&(dd<D[other].min(0));kk,c=middle(v[own],dd[own],.011,lf,6);ok=np.isfinite(c[:,0]);c=c[ok]
        for _ in range(3):c[1:-1]=.25*c[:-2]+.5*c[1:-1]+.25*c[2:]
        e0=c[0]-c[1];e0/=np.linalg.norm(e0);reach=((v[own]-c[0])@e0)[dd[own]<.012].max();src=np.r_[c[::-1],[c[0]+e0*max(reach,.004)]];j=J[f];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(src,axis=0),axis=1))];M=np.r_[0,np.cumsum(np.linalg.norm(np.diff(j,axis=0),axis=1))];tipher=M[-1]+.004;base=max(M[-1]-L[-1]*1.30,.0);u=base+L/L[-1]*(tipher-base);e=(j[-1]-j[-2])/np.linalg.norm(j[-1]-j[-2]);dst=np.stack([np.interp(u,M,j[:,q]) for q in range(3)],1)+np.maximum(u-M[-1],0)[:,None]*e;say_=(round(L[-1]*1e3),round((tipher-base)*1e3));print('   ',f,'length mm file, her',say_)
        Q[k]=limb(v,src,dst,[scale]*len(src));r=np.clip((lf*1.25-dd)/(lf*.70),0,1);W[k]=np.where(dd<D[other].min(0),r*r*(3-2*r),0)
    a=W.sum(0);out=palm*(1-np.clip(a,0,1))[:,None]+np.einsum('kv,kva->va',W/np.maximum(a,1),Q)
    # the web between the fingers is drawn even
    e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]];deg=np.maximum(np.bincount(e.ravel(),minlength=len(v)),1)[:,None];mv=out-palm;soft=((D.min(0)>LF*.55)&(D.min(0)<LF*1.9))[:,None]
    for _ in range(140):mv=np.where(soft,.5*mv+.5*np.stack([np.bincount(e[:,0],mv[e[:,1],q],len(v))+np.bincount(e[:,1],mv[e[:,0],q],len(v)) for q in range(3)],1)/deg,mv)
    return palm+mv,np.where(a>.45,W.argmax(0)+1,0)
def outer(v,t):
    """The outer wall of a glove: what can be seen from outside. The cuff keeps a little of its inside."""
    from sheet2 import seen,near_faces,islands
    s,c,N,A=seen(v,t);a,b=near_faces(t,len(v));k=~islands(~(s>.03),a,b,A,1e-4);l=connected_components(coo_matrix((np.ones(2*k.sum()),(np.r_[t[k][:,0],t[k][:,1]],np.r_[t[k][:,1],t[k][:,2]])),shape=(len(v),)*2))[1];big=np.bincount(l[t[k][:,0]]).argmax();k[k]=l[t[k][:,0]]==big;return t[k]
if __name__=='__main__':
    z=np.load('pilot.npz');v,c=z['v'],z['comp'];T=z['lv'].reshape(-1,3)
    for s,k in((1,11),(-1,10)):
        t=outer(v,T[c[T[:,0]]==k]);i=np.unique(t);print(s,len(i));glove(v[i],np.searchsorted(i,t),s,20,say=True)
