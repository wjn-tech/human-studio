"""the 8 approved views: crops, transforms"""
import cv2,numpy as np
D='/home/claude/hs/views8/'
FN={'Gold':'01_Gold/01_Gold','SilverShort':'02_SilverShort/02_SilverShort','SilverLong':'03_SilverLong/03_SilverLong','PurpleBlue':'04_PurpleBlue/04_PurpleBlue'}
names=['Gold','SilverShort','SilverLong','PurpleBlue']
# crop: x0,y0,size in picture pixels
CR={('Gold',45):(310,340,420),('Gold',90):(265,330,420),('SilverShort',45):(650,300,370),('SilverShort',90):(560,280,430),('SilverLong',45):(210,130,400),('SilverLong',90):(180,110,400),('PurpleBlue',45):(375,300,380),('PurpleBlue',90):(330,290,380)}
def img(k,a):return cv2.imread(D+FN[k]+f'_Left_{a}deg.png')
def crop(k,a,box=None,n=1200):
    x,y,w=box or CR[k,a];M=np.float32([[n/w,0,-x*n/w],[0,n/w,-y*n/w]]);return cv2.warpAffine(img(k,a),M,(n,n),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def orig(k,a,q,box=None,n=1200):
    x,y,w=box or CR[k,a];q=np.atleast_2d(np.array(q,float));return q*w/n+[x,y]
def grid(im,step=100,sub=50):
    o=im.copy();n=len(o)
    for i in range(0,n,sub):
        c=(0,0,0) if i%step==0 else (150,150,150);l=o.copy();cv2.line(l,(i,0),(i,n),c,1);cv2.line(l,(0,i),(n,i),c,1);o=cv2.addWeighted(l,.45 if i%step==0 else .3,o,.55 if i%step==0 else .7,0)
    for i in range(0,n,step):
        for p in((i+2,12),(2,i+14)):cv2.putText(o,str(i),p,0,.45,(255,255,255),3,cv2.LINE_AA);cv2.putText(o,str(i),p,0,.45,(0,0,200),1,cv2.LINE_AA)
    return o
if __name__=='__main__':
    for k,a in CR:cv2.imwrite(f'/home/claude/hs/renders/v8_{k}_{a}.jpg',grid(crop(k,a)),[1,93])
