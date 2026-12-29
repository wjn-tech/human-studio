import sys,numpy as np
from collections import defaultdict
def loops(v,t):
    t=np.asarray(t);he=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);s=np.sort(he,1);u,i,c=np.unique(s,axis=0,return_inverse=True,return_counts=True);B=he[c[i.ravel()]==1];nx=defaultdict(list);[nx[a].append(b) for a,b in B.tolist()];out=[]
    while nx:
        a=next(iter(nx));p=[a];x=a
        while nx.get(x):
            y=nx[x].pop();
            if not nx[x]:del nx[x]
            x=y
            if x==a:break
            p.append(x)
        if len(p)>2:out.append(np.array(p))
        elif a in nx and not nx[a]:del nx[a]
    return out
if __name__=='__main__':
    for n in sys.argv[1:]:
        z=np.load(n+'_low.npz')
        for p in [a[:-3] for a in z.files if a.endswith('.hv')]:
            v,t=z[p+'.hv'],z[p+'.ht'];print('==',n,p,len(t))
            for l in sorted(loops(v,t),key=len,reverse=True)[:14]:q=v[l];L=np.linalg.norm(q-np.roll(q,-1,0),axis=1).sum();print('  %5d pts %.2f m  middle %s  size %s'%(len(l),L,q.mean(0).round(2),np.ptp(q,axis=0).round(2)))
