"""Outer sheet of every high-poly piece. python sheet.py outfit"""
from base import *;from pieces import O
import trimesh,sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def segments(arm):
    v,J,h=figure();_,M=posed(v,J,apose(arm));out=[]
    for i,n in enumerate(R.names):
        if any(k in n for k in('Thumb','Index','Middle','Ring','Little','Eye','Twist','Toes','Jaw')):continue
        a,b=(M[i,:,:3]@p+M[i,:,3] for p in(J[0][i],J[1][i]));r=.10 if n in('Hips','Spine','Chest','UpperChest') else .05 if 'Leg' in n else .035
        out.append((a,b,r,n))
    return out
def toward(c,seg,arms=True):
    best=np.full(len(c),1e9);d=np.zeros_like(c);who=np.zeros(len(c),int)
    for k,(a,b,r,n) in enumerate(seg):
        if not arms and('Arm' in n or 'Hand' in n):continue
        t=np.clip(((c-a)@(b-a))/((b-a)@(b-a)),0,1)[:,None];q=a+t*(b-a);l=np.linalg.norm(q-c,axis=1);m=l/r<best;best[m]=(l/r)[m];d[m]=(q-c)[m];who[m]=k
    return d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9),who
if __name__=='__main__':
    for n in sys.argv[1:]:
        z=np.load(n+'.npz');o=O[n];v=z['v'].astype(float);v[:,2]-=v[:,2].min();v=v*o['scale']+(0,0,o['lift']);T=z['lv'].reshape(-1,3);seg=segments(o['arm']);out={}
        for p,q in o['pieces'].items():
            sel=np.isin(z['comp'][T[:,0]],q['comp']);t=T[sel];mesh=trimesh.Trimesh(v,t,process=False);c=v[t].mean(1);N=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);A=np.linalg.norm(N,axis=1);N/=np.maximum(A[:,None],1e-15)
            if p[:-2] in('glove','arm','sleeve','pauldron','shoulder','boot','shoe'):          # one limb: its own middle line
                e,V=np.linalg.eigh(np.cov(c.T,aweights=A));ax=V[:,2];m=np.average(c,axis=0,weights=A);s=(c-m)@ax;k=np.linspace(s.min(),s.max(),14);mid=np.array([np.average(c[np.abs(s-x)<=(k[1]-k[0])],axis=0,weights=A[np.abs(s-x)<=(k[1]-k[0])]) for x in k]);x=np.stack([np.interp(s,k,mid[:,i]) for i in range(3)],1);d=x-c;d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
            else:
                a=o['arm'];armseg=[q for q in seg if 'Arm' in q[3] or 'Hand' in q[3]];y=np.interp(c[:,2],[.6,.9,1.15,1.4],[.0,.01,-.03,.02]);ax=np.stack([np.clip(c[:,0],-.05,.05),y,c[:,2]-.05],1)
                if p=='trousers' or p=='jeans':ax=np.stack([np.where(c[:,2]<(.84 if p=='jeans' else .73),np.sign(c[:,0])*(.095 if p=='jeans' else .105),np.clip(c[:,0],-.05,.05)),np.where(c[:,2]<.6,.02,.005),c[:,2]],1)
                if p=='mask':ax=np.stack([np.clip(c[:,0],.195,.215),np.zeros(len(c)),np.minimum(c[:,2]-.01,1.345)],1)
                if p=='hood':k=np.clip((c[:,2]-1.24)/.05,0,1)[:,None];ax=ax*(1-k)+k*np.array([0,.01,1.36])
                d=ax-c;d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
                if p in('coat','shirt'):
                    e,who=toward(c,armseg);far=np.min([np.linalg.norm(c-(q[0]+np.clip(((c-q[0])@(q[1]-q[0]))/((q[1]-q[0])@(q[1]-q[0])),0,1)[:,None]*(q[1]-q[0])),axis=1) for q in armseg],0);k=((np.abs(c[:,0])>(.200 if p=='coat' else .143))&(c[:,2]>(.70 if p=='coat' else 1.2))&(far<(.09 if p=='coat' else .12)))[:,None];d=np.where(k,e,d)
            # sheet behind it?
            from trimesh.ray.ray_pyembree import RayMeshIntersector
            loc,ray,tri=RayMeshIntersector(mesh).intersects_location(c-N*2e-5,-N,multiple_hits=False);far=np.full(len(t),1e9);back=np.zeros(len(t));far[ray]=np.linalg.norm(loc-c[ray],axis=1);back[ray]=(N[ray]*N[tri]).sum(1)
            pair=(far<.030)&(back<-.3);own=(N*d).sum(1);mate=np.zeros(len(t),int);mate[ray]=tri;ev=np.where(pair,own-own[mate],0.);inner=np.where(pair,np.clip(ev*2.,-1,1),-.25)
            # calm the borders between both sheets
            e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);f=np.tile(np.arange(len(t)),3);u,inv=np.unique(e[:,0].astype(np.int64)*len(v)+e[:,1],return_inverse=True);g=np.argsort(inv.ravel(),kind='stable');i2=inv.ravel()[g];s=np.flatnonzero(i2[1:]==i2[:-1]);a,b=f[g][s],f[g][s+1];L=inner;x=L.copy();deg=np.bincount(a,minlength=len(t))+np.bincount(b,minlength=len(t))
            for _ in range(60):x=.18*L+.82*(np.bincount(a,x[b],len(t))+np.bincount(b,x[a],len(t)))/np.maximum(deg,1)
            inn=x>0
            if p=='coat':inn&=~((c[:,2]>1.425)&(np.abs(c[:,0])<.12))                    # the collar keeps both sides
            for want in(True,False,True):                                  # no small islands
                m=inn[a]==inn[b];nc,l=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(t),)*2));area=np.bincount(l,A);small=area[l]<(.004 if not want else .004);inn=np.where(small&(inn==want),~inn,inn)
            if p=='coat':Lu=np.load('/tmp/c1/coatL.npy')[sel];inn|=(Lu<.42)&(((c[:,2]<.66)&(c[:,1]>-.08)&(np.abs(c[:,0])<.25))|((c[:,2]<.90)&(np.abs(c[:,0])>.17)&(c[:,1]>-.075)&(Lu<.34)&(np.abs(c[:,0])<np.interp(c[:,2],[.70,1.075],[.31,.255])))|((np.abs(c[:,0])>.25)&(c[:,2]<.765)))      # loose bits of lining
            if p=='mask':inn|=c[:,1]>.018
            out[p+'.t']=t[~inn];out[p+'.in']=t[inn];print('Q',n,p,'tri',len(t),'inner %',round(inn.mean()*100,1),'area outer',round(A[~inn].sum()/2,3),'inner',round(A[inn].sum()/2,3),'thick mm p10/50/90',np.percentile(far[pair&inn],[10,50,90]).round(4)*1e3 if inn.any() else '')
        np.savez(n+'_sheet.npz',v=v,**out)
