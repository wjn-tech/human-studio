from lm import *
def eyes(v,t,isball,isskin,cs):
    out=[]
    for c in cs:
        i,b=idmap(v,t,c,.06);k=np.where(i>=0,isball[np.maximum(i,0)],False);s=np.where(i>=0,isskin[np.maximum(i,0)],False);out.append(split(*contour(k,i,b,s)))
    return out
R0=np.mean([face(f'face{k}') for k in (1,2,3,4)],0)
ball=lambda s:R0[np.unique(H['F'][(np.isin(H['mat'],(1,)))])][lambda q:q[:,0]*s>0].mean(0) if False else (lambda q:q[q[:,0]*s>0].mean(0))(R0[np.unique(H['F'][H['mat']==1][:,:4])])
eR=[ball(1),ball(-1)];iv=np.unique(IT[Ig==6]);eI=[(lambda q:q[q[:,0]*s>0].mean(0))(IN[iv]) for s in (1,-1)];print('eye centres',np.round(eR,4),np.round(eI,4))
vis=~np.isin(Rm,(4,));Rt=RT[vis];Rmm=Rm[vis]
vi=Ig!=7;It=IT[vi];Igg=Ig[vi]
er=eyes(R0,Rt,np.isin(Rmm,(1,2,3,8)),Rmm==0,eR);ei=eyes(IN,It,Igg==6,Igg==0,eI)
# inner lip edge: open both mouths a little, outline of the inside
mo=face('face1',EXPR_LwrLipDnLeft=.8,EXPR_LwrLipDnRight=.8,EXPR_UprLipUpLeft=.8,EXPR_UprLipUpRight=.8);c=mo[np.unique(H['F'][H['mat']==7][:,:4])].mean(0);i,b=idmap(mo,Rt,c,.09);k=np.where(i>=0,np.isin(Rmm[np.maximum(i,0)],(5,6)),False);s=np.where(i>=0,Rmm[np.maximum(i,0)]==7,False);lr=split(*contour(k,i,b,s),n=21)
io=IN+IE['jawOpen']*.3;c=io[[5708,5695,2081,4275,0]].mean(0);i,b=idmap(io,It,c,.09);k=np.where(i>=0,np.isin(Igg[np.maximum(i,0)],(2,4,5)),False);s=np.where(i>=0,Igg[np.maximum(i,0)]==0,False);li=split(*contour(k,i,b,s),n=21)
np.save('lm.npy',dict(er=er,ei=ei,lr=lr,li=li,Rt=Rt,It=It,eR=eR,eI=eI),allow_pickle=True)
# picture: points on both neutral heads
def dots(im,p,c,h,size,col):
    s=size[1]/h
    for q in p:cv2.circle(im,(int(size[0]/2+(q[0]-c[0])*s),int(size[1]/2-(q[2]-c[2])*s)),2,col,-1,cv2.LINE_AA)
sz=(760,520);ims=[]
mI=np.array([0,0,6,0,6,5,1,4])[Igg]
for v,t,m,e,l,cc in ((R0,Rt,Rmm,er,lr,(0,0,-.035)),(IN,It,mI,ei,li,(0,0,IN[1225][2]*0+np.mean(eI,0)[2]-.035))):
    im=show(v,t,m,'front',cc,.12,sz)
    for q in e:
        dots(im,at(v,t,q[0]),cc,.12,sz,(0,255,255));dots(im,at(v,t,q[1]),cc,.12,sz,(0,140,255))
    dots(im,at(v,t,l[0]),cc,.12,sz,(0,255,0));dots(im,at(v,t,l[1]),cc,.12,sz,(255,80,80));ims.append(im)
cv2.imwrite('lm.jpg',cv2.hconcat(ims))
