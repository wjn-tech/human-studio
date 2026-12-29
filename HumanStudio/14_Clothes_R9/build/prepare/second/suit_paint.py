"""Cloth of the suit below the armour, by formulas over the places on her body in the fitting pose (arms 20 degrees). Own design: stretch cloth, ribbed panels at neck, elbows, waist and knees, flat seams with a thin orange line."""
import numpy as np
from warp import joints
S=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def paint(P):
    P=np.asarray(P,float);x,y,z=P[:,0],P[:,1],P[:,2];ax=np.abs(x);J=joints(20,['LeftUpperArm','LeftLowerArm','LeftHand']);Q=np.c_[ax,y,z];k=np.zeros(len(P));best=np.full(len(P),9.);ang=np.zeros(len(P))
    for i in(0,1):
        a,b=J[i],J[i+1];d=b-a;w=np.clip((Q-a)@d/(d@d),-.3 if i==0 else 0,1.3 if i else 1);q=a+w[:,None]*d;r=np.linalg.norm(Q-q,axis=1);m=r<best;best[m]=r[m];k[m]=(i+w)[m];u=d/np.linalg.norm(d);o=np.array([1.,0,0])-u*u[0];o/=np.linalg.norm(o);f=np.cross(u,o);ang[m]=np.arctan2((Q-q)@f,(Q-q)@o)[m]
    L=np.linalg.norm(J[1]-J[0]);arm=(best<.062)&(ax>np.interp(z,[.8,1.30,1.42],[.18,.150,.150]))&(k>.05);leg=(z<.86)&~arm;h=np.zeros(len(P));col=np.tile(np.array([52.,58.,72.]),(len(P),1));rough=np.full(len(P),158.)
    # soft weave
    h+=5e-5*np.sin(2*np.pi*z/.0042)*np.sin(2*np.pi*(ax*.8+y*.8)/.0042)
    # ribbed panels
    s=np.where(arm,k*L,z);elbow=arm*S(k,.74,.78)*S(-k,-1.26,-1.22);knee=leg*S(z,.415,.430)*S(-z,-.625,-.610);waist=(~arm)*S(z,1.045,1.055)*S(-z,-1.200,-1.190)*S(ax+.0*y,.0,.001);neck=(~arm)*S(z-.12*(y-.03),1.440,1.446);rib=np.clip(elbow+knee+waist+neck,0,1);wave=np.abs(np.sin(np.pi*s/.0085));h+=rib*.0011*(1-(1-wave)**2.2);col=col*(1-rib[:,None])+rib[:,None]*(np.array([40.,44.,54.])+18*wave[:,None]);rough=rough*(1-rib)+rib*(178-20*wave)
    # seams: distance to lines on the body, metres
    edge=[]
    for a in(.76,1.24):edge.append(np.where(arm,np.abs(k-a)*L,9))
    for a in(.4225,.6175):edge.append(np.where(leg,np.abs(z-a),9))
    for a in(1.05,1.195):edge.append(np.where(~arm&(z>.9),np.abs(z-a),9))
    edge.append(np.where(~arm,np.abs(z-.12*(y-.03)-1.443),9));accent=np.min(edge,0)
    side=np.where(leg,np.where(ax>.10,np.abs(y-np.interp(z,[.1,.3,.5,.7,.86],[.022,.033,.012,-.006,.004])),9),9);side=np.where((~leg)&(~arm)&(z<1.33)&(ax>.085),np.abs(y-np.interp(z,[.86,1.0,1.15,1.33],[.004,.0,-.030,-.010])),side);inner=np.where(leg&(ax<.095)&(z<.80),np.abs(y-np.interp(z,[.1,.3,.5,.7,.8],[.022,.033,.012,-.006,-.004])),9);out=np.where(arm,np.abs(ang)*best,9);front=np.where((~arm)&(y<-.02)&(z>.88),np.abs(x),9);yoke=np.where((~arm)&(z>1.2),np.abs(z-1.392+.30*np.maximum(ax-.05,0)),9);seams=np.min([side,inner,out,front,yoke],0)
    g=np.exp(-(seams/.0011)**2);h-=.0007*g;h+=.0005*np.exp(-((seams-.0032)/.0014)**2);col*=(1-.45*g)[:,None];st=(np.abs(seams-.0036)<.0005)&(np.mod(s if True else z,.0040)<.0026);col[st]=col[st]*.6+np.array([92.,98.,112.])*.4
    a=np.exp(-(accent/.0016)**2);line=(accent<.0014)[:,None];h+=.0007*a;col=np.where(line,np.array([222.,112.,30.])*(.86+.14*a[:,None]),col);rough=np.where(line[:,0],120,rough)
    big=.94+.06*np.sin(17*z+5*x)*np.sin(13*y+7*z);return np.clip(col*big[:,None],0,255)[:,::-1].astype(np.uint8),np.clip(rough,0,255).astype(np.uint8),h.astype(np.float32)
