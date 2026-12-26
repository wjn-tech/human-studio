"""The teeth of R9 stand almost edge to edge behind the closed lips. Lower teeth 4 mm down, upper teeth 2 mm up, so that a smile looks right. Checked: not visible with a closed mouth on any face."""
from face import *
import fit
low,upp,gL,gU=x_['low'],x_['upp'],x_['gumL'],x_['gumU']
def bite(dl,du,fy=0.):
    d=np.zeros((nh,3));d[low|gL]=(0,fy,dl);d[upp|gU]=(0,fy,du);return np.vstack([fit.fill(d),np.zeros((len(B)-nh,3))])
ST=[f'face{i}' for i in range(5)]+[n for n in H['snames'] if n[0].isupper()];lipc=np.unique(H['F'][H['mat']==7][:,:4])
b=bite(-.004,-.002);r=[]
for n in ST:
    V=face(n);c=V[lipc].mean(0)
    for vw in ('front','below',(35,-10)):
        a0,_=matmap(S2@V,T2,M2,c,.06,view=vw);a1,_=matmap(S2@(V+b),T2,M2,c,.06,view=vw);r.append((n,vw,int(np.isin(a0,(5,6)).sum()),int(np.isin(a1,(5,6)).sum()),int((a0!=a1).sum())))
print('teeth or cavity visible with a closed mouth (pixels): before',max(x[2] for x in r),'after',max(x[3] for x in r),'other pixels changed',max(x[4] for x in r));np.save('bite.npy',b[:nh].astype(np.float32))
print('skin points moved',np.abs(b[np.unique(H['F'][np.isin(H['mat'],(0,7,8))][:,:4])]).max()*1e3,'mm')
