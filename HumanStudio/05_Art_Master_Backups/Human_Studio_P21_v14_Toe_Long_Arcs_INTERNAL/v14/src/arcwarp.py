"""Continuous plan-view toe-tip redraw with a side-to-nose arc, no cap seam."""
from pathlib import Path
import json,numpy as np
from scipy.ndimage import gaussian_filter1d
W=Path('v14/work');D=np.load('v14/in/000/v13/work/v13_final_state.npz');V=D['v'].astype(float)*1000;F=D['tri'];ll=D['labels']
def sm(t):
 x=np.clip(t,0,1);return x*x*(3.-2*x)
def sliced(seg,x):
 a=seg[:,[0,1,2],:];b=seg[:,[1,2,0],:];cx=((a[:,:,0]-x)*(b[:,:,0]-x)<0);g=a[cx];h=b[cx]
 if not len(g):return np.nan
 return np.min(g[:,1]+(h[:,1]-g[:,1])*(x-g[:,0])/(h[:,0]-g[:,0]))
R={};strong=V.copy()
for i in range(1,11):
 toe=(i-1)%5+1;sign=1 if i<=5 else -1;n=('L' if sign>0 else 'R')+str(toe)
 if toe==1:continue
 ix=np.flatnonzero(ll==i);P=V[ix].copy();P[:,0]*=sign
 end=np.min(P[:,1])
 a=F[(ll[F]==i).all(1)]
 seg=V[a].copy();seg[:,:,0]*=sign
 # Sidewalls are measured from the source and the apex is recentered by at most 1.2mm.
 use=(P[:,1]>end+4)&(P[:,1]<end+8)
 xlo,xhi=np.quantile(P[use,0],[.015,.985]);c=.5*(xlo+xhi);rad=.5*(xhi-xlo)
 sx=np.linspace(P[:,0].min()+.002,P[:,0].max()-.002,380)
 y0=np.array([sliced(seg,x) for x in sx])
 keep=np.isfinite(y0);sx=sx[keep];y0=y0[keep]
 c0=P[P[:,1]<=end+.045,0].mean()
 c=c0+np.clip(.78*(c-c0),-1.45,1.45)
 H={2:6.25,3:6.55,4:5.25,5:4.75}[toe]
 rr={2:.99,3:.97,4:.94,5:.94}[toe]*rad
 # Short elliptical front cap out to 88% radius, followed by a smooth lateral exit
 # into the original wall. The toe-middle width and proximal contour are unchanged.
 u=np.abs((sx-c)/rr); Ynew=end+H*(1-np.sqrt(1-np.minimum(u,.988)**2))
 w=sm((1.32-u)/.45)
 cmd=gaussian_filter1d(np.clip(Ynew-y0,-2.05,2.85)*w,2.2)
 xc=P[:,0];y=P[:,1]
 yd=np.interp(xc,sx,y0);corr=np.interp(xc,sx,cmd)
 along=sm(1-np.maximum(y-yd,0)/7.80)
 dy=corr*along
 # Keep a single forward tip on the centered arc. No point goes beyond the
 # original authored longitudinal endpoint.
 yp=np.maximum(end,y+dy)
 apexWeight=sm((1.55-(y-end))/1.55)
 dx=(c-c0)*apexWeight*.52
 xq=xc+dx
 # Complete the nose without creating an unchanged spike on the former apex.
 # The nearest central-band point restores length within <0.3 mm of the baseline.
 b=np.flatnonzero((np.abs(xq-c)<max(rr*.24,.42))&(y<end+2))
 if len(b):
  j=b[np.argmin(yp[b])]; need=yp[j]-end
  yp=np.maximum(end,yp-need*sm((1.55-abs(xq-c))/1.55)*sm((2.6-(y-end))/2.6))
  yp[j]=end
 strong[ix,0]=xq*sign;strong[ix,1]=yp
 R[n]={'source_tip_mm':float(end),'new_tip_mm':float(yp.min()),'base_halfwidth_mm':float(rad),'cap_arc_mm':H,'max_local_XY_change_mm':float(np.max(np.linalg.norm(strong[ix,:2]-V[ix,:2],axis=1)))}
 print(n,R[n],flush=True)
np.savez_compressed(W/'arcwarp_proposal.npz',v=(strong*.001).astype(np.float32))
(W/'ArcWarp_Parameters.json').write_text(json.dumps(R,indent=2))
