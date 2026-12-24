"""Localized eight-toe distal roll-top loft, retaining true skin attachment, other geometry, and UV loops."""
import numpy as np,json,math
from pathlib import Path
from collections import defaultdict,Counter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
W=Path('v14/work');O=Path('v14/out')
D=np.load('v14/in/000/v13/work/v13_final_state.npz'); V=D['v'].astype(float)*1000; F=D['tri']; C=D['counts']; FL=D['flat']; UV=D['uv'].astype(float)
shape_name=__import__('sys').argv[-1] if len(__import__('sys').argv)>1 else 'curve'
if shape_name in ('hybrid','bold'):
 i=(D['labels']>0)&np.isin((D['labels']-1)%5+1,[4,5])
 V[i]=np.load(W/'arcwarp.npz')['v'][i].astype(float)*1000
E=D['ev']; PF=np.split(FL,np.cumsum(C)[:-1]); UL=np.split(np.arange(len(FL)),np.cumsum(C)[:-1])
pts=V.tolist(); oldV=len(pts); params={}; bnd={}; labels={}; cutdict={}; side_map={}; vertexsrc=[i for i in range(len(pts))]
shape_name=__import__('sys').argv[-1] if len(__import__('sys').argv)>1 else 'curve'
labels13=D['labels']
for sign,n in [(-1,'R'),(1,'L')]:
 for toe in ((2,3) if shape_name in ('hybrid','bold') else (2,3,4,5)):
  label=toe if sign>0 else toe+5
  point=np.flatnonzero(labels13==label)
  tip_y=V[point,1].min()
  cap_len={2:8.0,3:7.8,4:6.7,5:6.3}[toe] + (.95 if shape_name in ('strong','smooth','smooth2','hybrid','bold') and toe in [2,3] else 0.)
  cut=tip_y+cap_len+.013
  i=point[V[point,1]<cut]
  key=f'{n}_{toe:02}'
  bnd[key]={};cutdict[key]={}
  params[key]=(sign,cut,tip_y, toe, i)
  assert not any(int(j) in labels for j in i)
  for j in i:labels[j]=key
  print('front',key,len(i),V[i].min(0),V[i].max(0),flush=True)
NF=[];NU=[]; FACE_SRC=[]; LOOP_SRC=[]; chart_labels=[]; delta_atlas={}
def add(f,u,fs,ls,ch=''):
 assert len(f)==len(u)==len(ls) and len(set(f))==len(f)
 NF.append(f); NU.extend(u); FACE_SRC.append(fs); LOOP_SRC.extend(ls); chart_labels.append(ch)
for k,(face,li) in enumerate(zip(PF,UL)):
 ll=[labels.get(j) for j in face]
 if all(x is None for x in ll):
  add(face.tolist(),UV[li].tolist(),k,li.tolist());continue
 keys=set(z for z in ll if z is not None)
 assert len(keys)==1,(k,keys)
 key=keys.pop();cut=params[key][1];mask=np.array([z==key for z in ll])
 if mask.all():continue
 # Classify any non-key point already anterior to this cut as an isolation error.
 assert np.all(V[face[~mask],1]>=cut),(key,k,V[face[~mask]])
 new=[];newuv=[];lo=[];cuts=[]
 for j,i in enumerate(face):
  p=face[(j+1)%len(face)];l0,l1=li[j],li[(j+1)%len(face)]
  if not mask[j]:new.append(int(i));newuv.append(UV[l0]);lo.append(int(l0))
  if mask[j]!=mask[(j+1)%len(face)]:
   edge=tuple(sorted((int(i),int(p))));t=(cut-V[i,1])/(V[p,1]-V[i,1])
   assert 0<t<1
   if edge not in cutdict[key]:
    cutdict[key][edge]=len(pts);g=V[i]*(1-t)+V[p]*t;g[1]=cut;pts.append(g.tolist());vertexsrc.append(-1)
   u=cutdict[key][edge];new.append(u);newuv.append(UV[l0]*(1-t)+UV[l1]*t);lo.append(-1);cuts.append(u)
 assert len(cuts)==2,(k,cuts)
 i,j=cuts
 if new[(new.index(i)+1)%len(new)]==j:bnd[key][j]=i
 elif new[(new.index(j)+1)%len(new)]==i:bnd[key][i]=j
 else:raise AssertionError((k,new,cuts))
 if len(new)<=4:add(new,np.asarray(newuv).tolist(),k,lo)
 else:
  # One clipped convex polygon; fan from the earliest preserved corner.
  pivot=next(i for i,s in enumerate(lo) if s>=0)
  a=np.roll(new,-pivot);uu=np.roll(np.asarray(newuv),-pivot,axis=0);ls=np.roll(lo,-pivot)
  for j in range(1,len(a)-1):jj=[0,j,j+1];add(a[jj].tolist(),uu[jj].tolist(),k,ls[jj].tolist())
ring_params={}
def ease(a):
 return np.clip(a,0,1)**2*(3-2*np.clip(a,0,1))
def intersect_xyz(v,f,plane):
 c=v[f];s=c[:,[0,1,2]];d=c[:,[1,2,0]]
 hit=((s[:,:,1]-plane)*(d[:,:,1]-plane)<0);a=s[hit];b=d[hit]
 ix=(plane-a[:,1])/(b[:,1]-a[:,1])
 return a+(b-a)*ix[:,None]
for idx,(key,g) in enumerate(bnd.items()):
 sign,cut,tip,toe,j0=params[key]
 cur=next(iter(g));ring=[cur]
 while g[cur]!=ring[0]:cur=g[cur];ring.append(cur);assert len(ring)<=len(g)
 assert len(ring)==len(g) and len(ring)>10
 P=np.asarray(pts)[ring];px=P[:,0]*sign;pz=P[:,2]
 bx=(px.min()+px.max())*.5;bz=(pz.min()+pz.max())*.5
 rx=np.ptp(px)*.5;rz=np.ptp(pz)*.5
 th=np.unwrap(np.arctan2((pz-bz)/rz,(px-bx)/rx))
 direction=np.sign(np.median(np.diff(th)));arc=np.r_[0,np.cumsum(np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=1))]
 u=arc[:-1]/arc[-1]; raw=(th-th[0])*direction;raw=(raw+np.pi/9)%(2*np.pi)-np.pi/9
 # Reconcile near-coincident rim vertices without introducing any crossing.
 raw=np.maximum.accumulate(np.clip(raw,0,2*np.pi-.008))
 theta=th[0]+direction*(.87*raw+.13*2*np.pi*u)
 C=V[F];trusted=F[((labels13[F]==(toe if sign>0 else toe+5)).any(1))&(abs(C[:,:,0]*sign-bx)<rx+1.9).all(1)&(C[:,:,2]<32).all(1)&(C[:,:,1]<cut+2.4).all(1)&(C[:,:,1]>tip-.5).any(1)]
 rear=intersect_xyz(V,trusted,cut+1.15)
 rad=np.column_stack([px-bx,pz-bz]);grad=np.zeros((len(P),2))
 if len(rear)>5:
  r=np.column_stack([rear[:,0]*sign,rear[:,2]])
  rt=np.arctan2((r[:,1]-bz)/rz,(r[:,0]-bx)/rx)
  a2=np.arctan2((pz-bz)/rz,(px-bx)/rx)
  for l,t0 in enumerate(a2):
   w=np.exp(-1*(np.angle(np.exp(1j*(t0-rt)))/.22)**2)
   grad[l]=(rad[l]+[bx,bz]-(w@r)/max(sum(w),1.e-8))/1.15
  grad=np.clip(grad,-.45,.45)
 # Average distal center rather than inheriting an outer pixel from the old cutoff.
 mid=intersect_xyz(V,trusted,tip+2.6)
 T0=V[j0[np.min(np.abs(V[j0,1,None]-(tip+np.array([.10,.45]))),axis=1)<.50]]
 tx=bx if len(mid)==0 else .5*(mid[:,0].min()+mid[:,0].max())*sign
 tx=bx+np.clip((tx-bx)*.62,-.72,.72)
 zp=bz if len(T0)==0 else float(np.median(T0[:,2]))
 zp=np.clip(zp,bz-.30*rz,bz+.29*rz)
 def plane_sections(y,faces):
  q=V[faces]
  r=[]
  for face in q[(q[:,:,1].min(1)<y)&(q[:,:,1].max(1)>y)]:
   xy=[]
   for g,h in zip(face,np.roll(face,-1,axis=0)):
    if (g[1]-y)*(h[1]-y)<0:
     t=(y-g[1])/(h[1]-g[1]);xy.append((g*(1-t)+h*t)[[0,2]]*[sign,1])
   if len(xy)==2:r.append(xy)
  return np.array(r)
 def guide(y,angle):
  seg=plane_sections(y,trusted)
  if len(seg)<8:return None
  box=seg.reshape(-1,2); ca=(box.min(0)+box.max(0))*.5; rr=np.ptp(box,axis=0)*.5
  p0=seg[:,0]-ca;ed=seg[:,1]-seg[:,0]
  u0=np.column_stack([np.cos(angle),np.sin(angle)])*rr
  cr=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
  denom=cr(u0[:,None,:],ed[None,:,:]);good=np.abs(denom)>1e-14
  Dn=np.where(good,denom,1.)
  L=cr(p0[None,:,:],ed[None,:,:])/Dn;K=cr(p0[None,:,:],u0[:,None,:])/Dn
  good=good&(L>0)&(K>=-1e-8)&(K<=1+1e-8);L=np.min(np.where(good,L,100.),axis=1)
  if any(L>5) or min(rr)<.16:return None
  return ca+L[:,None]*u0
 tnodes=[0,.084,.17,.247,.35,.45,.56,.67,.77,.855,.92,.963,.987]
 raw_xz=guide(cut,th)
 P0=np.column_stack([px,pz]);delta_rim=P0-raw_xz if raw_xz is not None else np.zeros_like(P0)
 old=ring;oldt=0.;cx=.121+(idx%4)*.242;cy=.23+(idx//4)*.49; rr=.086
 def uv(t):
  r=rr*(1-t)**.57
  a=2*np.pi*u*direction
  if sign<0:a=-a
  return np.column_stack([cx+r*np.cos(a),1+cy+r*np.sin(a)])
 for t in tnodes[1:]:
  yy=cut+(tip-cut)*t
  if shape_name in ('strong','smooth','smooth2','hybrid','bold'):ex={2:2.65,3:2.62,4:2.37,5:2.22}[toe]
  else:ex={2:2.38,3:2.42,4:2.25,5:2.15}[toe]
  S=np.sqrt(1-t**ex)
  # Long arc in plan view, with independently shaped pad thickness and exact inherited toe length.
  X=bx+(tx-bx)*ease(t)
  Z=bz+(zp-bz)*ease(t)
  dx=rx*(1-.075*t)*S
  dz=rz*(1-.17*t)*S
  target=np.column_stack([(X+dx*np.cos(theta))*sign,np.full(len(ring),yy),Z+dz*np.sin(theta)])
  inherit=P.copy();inherit[:,0]=(rad[:,0]+bx + grad[:,0]*(cut-yy))*sign;inherit[:,1]=yy;inherit[:,2]=rad[:,1]+bz+grad[:,1]*(cut-yy)
  if shape_name in ('smooth','smooth2','hybrid','bold'):
   blend=ease((t-.13)/.66)
   if t<.80:
    H=guide(yy,th)
    if H is not None:
     H+=delta_rim*(1-ease(t/.45))
     inherit[:,0]=H[:,0]*sign;inherit[:,2]=H[:,1]
   theta2=th[0]+direction*(.94*raw+.06*2*np.pi*u)
   target[:,0]=(X+dx*np.cos(theta2))*sign
   target[:,2]=Z+dz*np.sin(theta2)
  else:blend=ease(t/.46)
  p=inherit*(1-blend)+target*blend
  if shape_name in ('smooth2','hybrid','bold'):
   # Do not put a new raise/plateau on the dorsal nail bed: the section heights near
   # the toe keep descending exactly as v13 did, while its planform takes the new arc.
   XS=plane_sections(yy,trusted)
   if len(XS)>4:
    zmin,zmax=XS[:,:,1].min(),XS[:,:,1].max()
    if zmax-zmin>.24 and np.ptp(p[:,2])>.12:
     z2=zmin+(p[:,2]-p[:,2].min())/np.ptp(p[:,2])*(zmax-zmin)
     p[:,2]=p[:,2]*(1-.92*ease(t/.18))+z2*.92*ease(t/.18)
  if shape_name=="hybrid" and t>.91:
   p[:,2]+=(zp-p[:,2].mean())*ease((t-.91)/.09)
  if shape_name=='bold':
   # Excise the shoulders of the blunt cap, while the central nose stays
   # at the original foot length. Monotone displacement in longitudinal t.
   flank=np.clip(abs((p[:,0]*sign-X)/max(dx,.15)),0,1)
   wing=np.sin(np.pi*t)**2
   p[:,1]+=(cut-tip)*.218*wing*flank**2
   p[:,0]-=(p[:,0]-X*sign)*.071*wing*flank
  p[:,2]=np.maximum(p[:,2],.08)
  nxt=list(range(len(pts),len(pts)+len(p)));pts.extend(p.tolist());vertexsrc.extend([-1]*len(p))
  A=uv(oldt);B=uv(t)
  for i in range(len(ring)):
   j=(i+1)%len(ring)
   add([old[i],old[j],nxt[j],nxt[i]],[A[i].tolist(),A[j].tolist(),B[j].tolist(),B[i].tolist()],-1,[-1]*4,key)
  old=nxt;oldt=t
 pole=len(pts);pts.append([tx*sign,tip,zp]);vertexsrc.append(-1);A=uv(oldt)
 for i in range(len(ring)):
  j=(i+1)%len(ring);add([old[i],old[j],pole],[A[i].tolist(),A[j].tolist(),[cx,1+cy]],-1,[-1]*3,key)
 ring_params[key]={'cut_y_mm':float(cut),'tip_y_mm':float(tip),'base_xz_mm':[float(bx),float(bz)],'tip_xz_mm':[float(tx),float(zp)],'base_half_width_mm':float(rx),'base_half_height_mm':float(rz),'welded_attach_ring_vertices':len(ring),'distal_arc_power':ex}
 print(key,ring_params[key],flush=True)
used=np.unique(np.concatenate(NF));old_to_new=np.full(len(pts),-1,np.int32);old_to_new[used]=np.arange(len(used));Fnew=[old_to_new[f] for f in NF];N=np.asarray(pts)[used]/1000
assert np.array_equal(N[np.asarray(vertexsrc)[used]>=0]*1000,V[np.asarray(vertexsrc)[used][np.asarray(vertexsrc)[used]>=0]])
edges=Counter(tuple(sorted([int(a),int(b)])) for f in Fnew for a,b in zip(f,np.roll(f,-1)))
assert max(edges.values())==2 and sum(z==1 for z in edges.values())==294,(max(edges.values()),sum(z==1 for z in edges.values()))
np.savez_compressed(W/(shape_name+'_lofts.npz'),v=N.astype(np.float32),flat=np.concatenate(Fnew),counts=np.array(list(map(len,Fnew)),np.int32),uv=np.array(NU,np.float32),
                 face_src=np.array(FACE_SRC),loop_src=np.array(LOOP_SRC),vertex_src=np.array(vertexsrc)[used],old_to_new=old_to_new[:oldV],chart_labels=chart_labels)
(W/(shape_name+'_Loft_Parameters.json')).write_text(json.dumps(ring_params,indent=2))
