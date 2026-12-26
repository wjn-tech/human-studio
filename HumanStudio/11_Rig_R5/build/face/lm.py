"""Matching material points on both heads: eye openings, inner lip edge, outer lip edge, brows, nose."""
import numpy as np,cv2,ctypes
import ras
from ras import *
Z=np.load('ict.npz');In=Z['n'];IE=dict(zip(Z['names'],Z['E'].astype(float)));IT,Ifi=tris(Z['F']);P=lambda v:np.stack([v[...,0],-v[...,2],v[...,1]],-1)*.01
IN=P(In);IE={k:P(v) for k,v in IE.items()};II=P(Z['I'].astype(float))
Ig=np.zeros(len(Z['F']),int)
for a,b,c in [(0,9230,0),(9230,11144,1),(11144,13226,2),(13226,14034,3),(14034,17006,4),(17006,21496,5),(21496,24692,6),(24692,26384,7)]:Ig[a:b]=c
Ig=Ig[Ifi]
H=np.load('head.npz');B=H['B'];D=H['D'].astype(float);N=list(H['names']);S=dict(zip(H['snames'],H['states'].astype(float)));RT,Rfi=tris(H['F']);Rm=H['mat'][Rfi]
face=lambda n,**k:B+np.tensordot(S[n][1:],D[1:],(0,0))+sum((D[N.index(a)]*b for a,b in k.items()),0.)
def idmap(v,t,view_c,h,W=1600,Hh=1200):
    """index of the visible triangle and barycentric weights per pixel, front view"""
    s=Hh/h;q=v-np.asarray(view_c);Pp=np.stack([W/2+q[:,0]*s,Hh/2-q[:,2]*s,-q[:,1]*s],1).astype(np.float32)
    # encode the triangle number in normals by drawing each triangle with its own constant vertices
    tv=Pp[t].reshape(-1,3).copy();tt=np.arange(len(tv),dtype=np.int32).reshape(-1,3);nr=np.zeros((len(tv),3),np.float32);nr[0::3,0]=1;nr[1::3,1]=1;nr[2::3,2]=1
    z=np.empty(W*Hh,np.float32);No=np.zeros((W*Hh,3),np.float32);M=np.empty(W*Hh,np.uint8);idx=np.full(W*Hh,-1)
    # two passes with 8 bit material each would limit ids: use depth only and find the id by drawing blocks
    lo=(np.arange(len(t))%251).astype(np.uint8);hi=(np.arange(len(t))//251).astype(np.uint8)
    ras.L.ras(fp(tv),fp(nr),ip(tt),bp(np.ascontiguousarray(lo)),len(tt),W,Hh,fp(z),fp(No),bp(M));a=M.copy();ras.L.ras(fp(tv),fp(nr),ip(tt),bp(np.ascontiguousarray(hi)),len(tt),W,Hh,fp(z),fp(No),bp(M))
    ok=M!=255;idx[ok]=M[ok].astype(int)*251+a[ok];return idx.reshape(Hh,W),No.reshape(Hh,W,3)
def contour(mask,idx,bc,want):
    """closed outline of the largest blob in mask; for every outline pixel the nearest pixel outside whose triangle is wanted. Returns (pixels, tri, bary)"""
    n,l,st,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8));k=1+np.argmax(st[1:,4]);m=cv2.morphologyEx((l==k).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5)));m=cv2.copyMakeBorder(m,0,0,0,0,cv2.BORDER_CONSTANT)
    c=max(cv2.findContours(cv2.dilate(m,np.ones((3,3))),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0];g=want&(m==0);d,lab=cv2.distanceTransformWithLabels((~g).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.nonzero(g);L2=np.zeros(lab.max()+1,int);L2[lab[ys,xs]]=np.arange(len(ys));j=L2[lab[c[:,1],c[:,0]]];return c,idx[ys[j],xs[j]],bc[ys[j],xs[j]]
def split(px,tri,bc,n=17):
    """sample the outline at n points on the upper and n on the lower half between both corners (image x)"""
    x=px[:,0];a,b=np.argmin(x),np.argmax(x);out=[]
    r1=np.arange(a,b+1) if a<b else np.r_[np.arange(a,len(x)),np.arange(0,b+1)];r2=np.arange(b,a+1) if b<a else np.r_[np.arange(b,len(x)),np.arange(0,a+1)];r2=r2[::-1]
    if px[r1,1].mean()>px[r2,1].mean():r1,r2=r2,r1
    for r in (r1,r2):
        q=px[r].astype(float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];j=r[np.searchsorted(s,np.linspace(0,s[-1],n)).clip(0,len(r)-1)];out.append((tri[j],bc[j]))
    return out
def at(v,T,p):return (v[T[p[0]]]*p[1][...,None]).sum(1)
