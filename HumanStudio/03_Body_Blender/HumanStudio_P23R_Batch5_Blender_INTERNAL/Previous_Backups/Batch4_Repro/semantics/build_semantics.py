"""Build reusable V2 semantic data from exact latest approved canonical topology.
All landmark locations are actual vertex coordinates or explicitly named component transforms;
uncertain interpretation is labeled surface proxy / manual review, not medical annotation.
"""
import numpy as np,json,hashlib
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra,min_weight_full_bipartite_matching
D=Path(__file__).resolve().parent;root=D.parents[1]
data=np.load(D/'Approved_Head_Geometry_Reference.npz');v=data['world'];V=v*1000;N=len(v);edges=data['edges'].astype(np.int32)
m=json.load(open(D/'Approved_Head_Geometry_Metadata.json'));head_key=next(k for k in m['objects'] if k.startswith('Head Canonical'));head=m['objects'][head_key]
src=json.load(open(D/'source_reference/Head_Semantic_Loops_V2_v10.json'));old=np.load(D/'source_reference/Head_Canonical_V2_v10_Data.npz')
assert np.array_equal(old['flat'],data['flat']) and np.array_equal(old['counts'],data['counts']) and len(old['vertices_m'])==N
loops={k:np.asarray(a,dtype=int) for k,a in src['loop_indices'].items()};regions={k:np.asarray(a,dtype=int) for k,a in src['regions'].items()}
for a in list(loops.values())+list(regions.values()):assert len(a)>0 and a.min()>=0 and a.max()<N
x,y,z=V.T;ax=np.abs(x)
edge_len=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
G=csr_matrix((np.r_[edge_len,edge_len],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(N,N))
kdt=cKDTree(v)
def dump(filename,value):(D/filename).write_text(json.dumps(value,indent=2)+'\n')
def dist(ids):return dijkstra(G,directed=False,indices=np.unique(ids),min_only=True)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def support(ids,r):return 1-smooth(dist(ids)/r)
def mask(q):return np.where(q)[0]
def front_guide(px,pz,xr=8,zr=8,group=None):
 ids=np.arange(N) if group is None else np.asarray(group)
 cand=ids[(abs(x[ids]-px)<=xr)&(abs(z[ids]-pz)<=zr)]
 assert len(cand)>0,(px,pz)
 # Choose surface-most among vertices near the guide's XY-face projection.
 cost=((x[cand]-px)/xr)**2+((z[cand]-pz)/zr)**2+.35*(y[cand]-y[cand].min())/max(np.ptp(y[cand]),.1)
 return int(cand[np.argmin(cost)])
def extrema(ids,axis,sign=1):
 p=np.asarray(ids);return int(p[np.argmax(V[p,axis]*sign)])
landmarks={};curves={}
def point(name,i,method,confidence='high_authored_topology',**extra):
 landmarks[name]={'vertexId':int(i),'positionWorldM':v[i].tolist(),'method':method,'confidence':confidence,'manualReviewRequired':confidence!='high_authored_topology',**extra}
def curve(name,ids,source='V10 authored semantic loop'):
 curves[name]={'vertexIds':list(map(int,ids)),'positionsWorldM':v[ids].tolist(),'source':source,'confidence':'high_authored_topology','manualReviewRequired':False}
# All original loop correspondences retained with current approved coordinates.
for k,a in loops.items():curve(k,a)
for s in 'LR':
 pre='Eye_'+s;rim=loops[pre+'_rim'];margin=loops[pre+'_lid_margin'];outer=loops[pre+'_outer'];half=len(rim)//2
 inner=int(margin[np.argmin(ax[margin])]);outer_id=int(margin[np.argmax(ax[margin])])
 point('eye_'+s+'_medial_canthus',inner,'medial extremum of authored outer eyelid aperture margin (exclude inferred tear gland)')
 point('eye_'+s+'_lateral_canthus',outer_id,'lateral extremum of authored outer eyelid aperture margin')
 low=margin[:half+1];upp=np.r_[margin[half:],margin[0]]
 curve('eyelid_'+s+'_lower_margin',low);curve('eyelid_'+s+'_upper_margin',upp)
 curve('eyelid_'+s+'_lower_inner_return',rim[:half+1]);curve('eyelid_'+s+'_upper_inner_return',np.r_[rim[half:],rim[0]])
 point('eye_'+s+'_upper_lid_apex',extrema(upp,2,1),'upper margin highest point')
 point('eye_'+s+'_lower_lid_apex',extrema(low,2,-1),'lower margin lowest point')
 # Eyebrows are separate source relief meshes; canonical landmarks are nearest donors, not new brow geometry.
 bw=np.load(D/('Brow_'+s+'_world.npy'));a=bw*1000
 for label,q in [('medial',np.argmin(abs(a[:,0]))),('lateral',np.argmax(abs(a[:,0]))),('apex',np.argmax(a[:,2]))]:
  distance,i=kdt.query(bw[q]);point('brow_'+s+'_'+label,int(i),'nearest canonical surface donor from actual separate source eyebrow relief','surface_proxy_review',reliefPositionWorldM=bw[q].tolist(),nearestDonorDistanceMm=float(distance*1000))
 nost=loops['Nostril_'+s+'_outer'];nr=loops['Nostril_'+s+'_rim']
 point('nostril_'+s+'_lateral',int(nost[np.argmax(ax[nost])]),'outer authored nostril margin lateral extremum')
 point('nostril_'+s+'_medial',int(nost[np.argmin(ax[nost])]),'outer authored nostril margin medial extremum')
 point('nose_ala_'+s+'_proxy',int(nost[np.argmax(ax[nost])]),'alar base proxy using lateral nostril trace; actual alar crest not separately annotated','surface_proxy_review')
 point('nostril_'+s+'_lower',extrema(nr,2,-1),'authored inner nostril margin lowest point')
 helix=loops['Ear_'+s+'_helix'];concha=loops['Ear_'+s+'_concha']
 for label,axis,sign in [('superior',2,1),('inferior',2,-1),('anterior',1,-1),('posterior',1,1)]:
  point('ear_'+s+'_helix_'+label,extrema(helix,axis,sign),'authored helix loop '+label+' extremum')
 point('ear_'+s+'_concha_anterior_proxy',extrema(concha,1,-1),'concha anterior reference, not medical tragus identification','surface_proxy_review')
 # Surface proxies selected by anatomically plausible bounded guide regions.
 sg=1 if s=='L' else -1
 for label,px,pz,xr,zr in [('cheek',sg*38,1569,12,10),('zygoma',sg*45,1581,10,10),('temple',sg*48,1620,10,13),('jaw_angle',sg*36,1530,12,10),('mandible_body',sg*24,1521,10,6)]:
  ids=regions['facial_skin'] if label!='temple' else np.union1d(regions['facial_skin'],regions['scalp_back'])
  point(label+'_'+s+'_proxy',front_guide(px,pz,xr,zr,ids),'bounded surface guide; no skeletal inference','surface_proxy_review',guideXZMm=[px,pz])
mouth=loops['Mouth_rim'];outer=loops['Mouth_outer'];half=len(mouth)//2
lower=mouth[:half+1];upper=np.r_[mouth[half:],mouth[0]]
curve('mouth_lower_inner_lipline',lower);curve('mouth_upper_inner_lipline',upper)
curve('mouth_lower_outer_vermilion',outer[:half+1]);curve('mouth_upper_outer_vermilion',np.r_[outer[half:],outer[0]])
point('mouth_corner_L',extrema(mouth,0,1),'authored lip rim left corner')
point('mouth_corner_R',extrema(mouth,0,-1),'authored lip rim right corner')
point('upper_lip_center',int(upper[np.argmin(ax[upper])]),'authored upper lip rim nearest midline')
point('lower_lip_center',int(lower[np.argmin(ax[lower])]),'authored lower lip rim nearest midline')
for s,sign in [('L',1),('R',-1)]:
 ou=np.r_[outer[half:],outer[0]];c=ou[(x[ou]*sign>=2)&(x[ou]*sign<=12)]
 point('cupids_bow_'+s+'_proxy',extrema(c,2,1),'highest outer vermilion trace sample in central lateral arc','surface_proxy_review')
point('head_crown',extrema(np.arange(N),2,1),'actual highest canonical vertex')
point('forehead_center_proxy',front_guide(0,1642,8,10),'bounded frontal guide','surface_proxy_review')
for n,pz,zr in [('nasion',1595,5),('nasal_bridge',1583,6),('nose_tip',1568,7),('philtrum',1548,4),('chin',1520,5)]:
 ids=mask((ax<8)&(abs(z-pz)<zr)&(y<-.04*1000))
 if n=='nose_tip' and len(ids):i=extrema(ids,1,-1)
 else:i=front_guide(0,pz,8,zr)
 point(n+'_proxy',i,'bounded frontal geometry reference; not medically identified landmark','surface_proxy_review')
neckrim=loops['Neck_rim']
for name,axis,sign in [('front',1,-1),('back',1,1),('left',0,1),('right',0,-1)]:
 point('neck_interface_'+name,extrema(neckrim,axis,sign),'authored neck rim extremum')
# Component centers and axes are actual approved scene transforms.
components={}
for name,o in m['objects'].items():
 if name.startswith('HS_V2_Eye_'):
  s=name.split('_')[3][0];M=np.asarray(o['matrixWorld']);axes={'right':M[:3,0].tolist(),'forward':(-M[:3,1]).tolist(),'up':M[:3,2].tolist()}
  components['eye_'+s]={'sourceObject':name,'positionWorldM':o['locationWorld'],'radiusM':o['customProps']['HS_GlobeRadius_m'],'localToWorld':o['matrixWorld'],'axes':axes,'topologySignature':o['topologySignature'],'confidence':'actual component transform; no new rig'}
 elif name.startswith('V2 | jaw reference'):
  components['jaw']={'sourceObject':name,'positionWorldM':o['locationWorld'],'localToWorld':o['matrixWorld'],'confidence':'existing authored jaw reference EMPTY, approximate; no skeleton or hinge validated'}
axes={'up':[0,0,1],'forward':[0,-1,0],'right':[1,0,0],'handedness':'right','originWorldM':((np.asarray(components['eye_L']['positionWorldM'])+np.asarray(components['eye_R']['positionWorldM']))/2).tolist(),'originMethod':'midpoint of actual independent eye centers, not a skull center'}
dump('Head_Landmarks_V2.json',{'schema':'humanstudio.head.landmarks.v2','unit':'m','source':m['sourceFile'],'sourceSha256':m['sourceSha256'],'topologySignature':head['topologySignature'],'vertexCount':N,'localAxes':axes,'landmarks':landmarks,'curves':curves,'componentReferences':components,'confidencePolicy':'high_authored_topology identifies prior V10 traced loop or exact geometric extremum, not verified medical anatomy. Surface proxies require artist review. Actual component transforms are engineering references.'})
print('LANDMARKS',len(landmarks),'curves',len(curves),flush=True)
# Continuous fields: geodesic compact smoothstep supports from actual source regions, optional spatial restriction.
W={};spec={}
def add(name,w,method,seeds=None):
 w=np.asarray(w,float);assert w.shape==(N,) and np.isfinite(w).all()
 W[name]=np.clip(w,0,1).astype(np.float32);spec[name]={'domain':'head_vertex','units':'normalized 0..1','method':method,'nonzeroVertices':int(np.count_nonzero(W[name])),'max':float(W[name].max()),'seedVertices':None if seeds is None else len(np.unique(seeds))}
def addSupport(name,ids,r,method=None):
 ids=np.unique(ids);add(name,support(ids,r),method or 'C1 compact geodesic support of authored seed surface; radius '+str(r*1000)+' mm',ids)
face_ids=np.unique(np.concatenate([regions[k] for k in regions if k=='facial_skin' or k.startswith(('Eye_','Mouth_','Nostril_'))]))
addSupport('face_front',face_ids,.018)
addSupport('forehead',mask((z>1618)&(z<1650)&(ax<44)&(y<-35)),.014)
addSupport('scalp',np.union1d(regions['scalp_back'],regions['crown_cap']),.008)
for s,sign in [('L',1),('R',-1)]:
 side=x*sign>=0
 addSupport('temple_'+s,mask(side&(ax>41)&(z>1603)&(z<1648)&(y<-8)),.013)
 addSupport('cheek_'+s,mask(side&(ax>25)&(ax<54)&(z>1548)&(z<1585)&(y<-38)),.014)
 addSupport('zygoma_'+s,mask(side&(ax>29)&(ax<57)&(z>1576)&(z<1590)&(y<-30)),.010)
 addSupport('eye_orbit_'+s,np.union1d(regions['Eye_'+s+'_anatomical_loop'],regions['Eye_'+s+'_transition']),.010)
 margin=loops['Eye_'+s+'_lid_margin'];rim=loops['Eye_'+s+'_rim'];outer=loops['Eye_'+s+'_outer'];h=len(margin)//2
 lo=np.unique(np.concatenate([a[:h+1] for a in [margin,rim,outer]]));up=np.unique(np.concatenate([np.r_[a[h:],a[0]] for a in [margin,rim,outer]]))
 dU=dist(up);dL=dist(lo)
 add('eyelid_upper_'+s,(1-smooth(dU/.0075))*smooth((dL-dU+.0015)/.003),'C1 upper arc geodesic + lower arc competition, fades to adjacent skin',up)
 add('eyelid_lower_'+s,(1-smooth(dL/.0075))*smooth((dU-dL+.0015)/.003),'C1 lower arc geodesic + upper arc competition, fades to adjacent skin',lo)
 bw=np.load(D/('Brow_'+s+'_world.npy'));b_dist,b_idx=kdt.query(bw);ids=np.unique(b_idx[b_dist<.0045])
 addSupport('brow_'+s,ids,.006,'C1 geodesic fade from canonical closest donors of independent source eyebrow relief')
 addSupport('nose_ala_'+s,regions['Nostril_'+s+'_anatomical_loop'],.006)
 addSupport('jaw_'+s,mask(side&(ax>19)&(ax<53)&(z>1516)&(z<1547)&(y<-11)),.011)
 ear=np.unique(np.concatenate([a for k,a in regions.items() if k.startswith('Ear_'+s)]))
 addSupport('ear_'+s,ear,.005)
addSupport('nose',np.union1d(mask((ax<14)&(z>1554)&(z<1591)&(y<-40)),np.union1d(regions['Nostril_L_anatomical_loop'],regions['Nostril_R_anatomical_loop'])),.009)
lips=np.load(D/'Lip_Semantic_Masks_V2.npz')
for k in lips.files:add(k,lips[k],'Authored outer vermilion ring bounded mask; see Lip_Semantic_Masks_V2.json')
lip=np.maximum(W['lips_upper'],W['lips_lower'])
add('perioral',support(loops['Mouth_outer'],.014)*(1-lip),'C1 exterior geodesic support; excludes vermilion weighted interior',loops['Mouth_outer'])
addSupport('chin',mask((ax<18)&(z>1516)&(z<1531)&(y<-44)),.009)
addSupport('neck',regions['neck'],.007)
addSupport('neck_attachment',neckrim,.024)
# Surface-estimated tissue maps are normalized visual art parameters, not physical values.
cheek=np.maximum(W['cheek_L'],W['cheek_R']);jaw=np.maximum(W['jaw_L'],W['jaw_R'])
eyelid=np.maximum.reduce([W[k] for k in W if k.startswith('eyelid_')])
activity=np.maximum.reduce([.8*cheek,.85*lip,.65*eyelid,.38*W['neck'],.35*jaw,.5*W['perioral']])*(1-W['neck_attachment'])
fat=np.maximum.reduce([.8*cheek,.4*jaw,.22*W['chin'],.2*W['temple_L'],.2*W['temple_R'],.3*W['neck']])
attachment=np.maximum(1-activity,W['neck_attachment'])
add('tissue_mobility_art',activity,'Normalized authored motion potential, no dynamics')
add('tissue_fat_distribution_art',fat,'Normalized surface-only soft-tissue reference field; no anatomical thickness assertion')
add('tissue_attachment_art',attachment,'Normalized complement of mobility with neck attachment preserved')
add('tissue_stiffness_art',.2+.65*attachment,'Normalized adjustable art parameter, no stiffness units')
add('tissue_damping_art',.22+.28*fat+.22*attachment,'Normalized adjustable art parameter, no time or damping units')
add('tissue_volume_constraint_art',np.maximum(cheek,.6*lip),'Normalized future volume-constraint priority only; no solve')
add('tissue_collision_reference',np.maximum.reduce([W['nose'],W['ear_L'],W['ear_R'],eyelid,W['chin']]),'Surface semantic reference only; not a collision volume')
np.savez_compressed(D/'Head_Region_Weights_V2.npz',**W)
dump('Head_Region_Weights_Spec_V2.json',{'schema':'humanstudio.head.region_weights.v2','source':m['sourceFile'],'topologySignature':head['topologySignature'],'vertexCount':N,'arrays':'f32[N], source canonical index order, overlapping weights (not a partition of unity), linearly interpolated on source mesh; no geometry changes','fields':spec,'authoredRegionMembership':{k:a.tolist() for k,a in regions.items()},'note':'Source V10 topology verified against approved exact latest head. Clinical or automated identity semantics not claimed. Art parameter estimates intentionally unitless.'})
print('WEIGHTS',len(W),'arrays',flush=True)
# Symmetry: authored loops first via cyclic mirrored distances; remaining sparse minimum-cost
# one-to-one matching across actual mirrored coordinates. Uncertain pairs report residual,
# never overwrite neutral asymmetry or assert arbitrary perfect mapping.
pair=np.full(N,-1,int);method=np.full(N,'unmatched',dtype='<U28')
def setPair(a,b,how):
 if pair[a] not in (-1,b) or pair[b] not in (-1,a):return False
 pair[a]=b;pair[b]=a;method[a]=method[b]=how;return True
def mirrored(p):q=p.copy();q[:,0]*=-1;return q
locked=[]
for base in ['Eye','Nostril','Ear']:
 for suffix in ({'Eye':['outer','rim','lid_margin'],'Nostril':['outer','rim'],'Ear':['helix','concha']}[base]):
  l=loops[base+'_L_'+suffix];r=loops[base+'_R_'+suffix];assert len(l)==len(r)
  candidates=[(float(np.mean(np.sum((mirrored(v[l])-v[np.roll(r[::direction],offset)])**2,axis=1))),direction,offset) for direction in [1,-1] for offset in range(len(r))]
  _,di,of=min(candidates);rr=np.roll(r[::di],of)
  for a,b in zip(l,rr):
   if np.linalg.norm(mirrored(v[[a]])[0]-v[b])<.008 and x[a]*x[b]<0:
    if setPair(a,b,'authored_paired_loop'):locked.append(int(a))
# Closed bilateral loops: choose involutive reflection j -> offset-j on loop ordering.
for name in ['Mouth_outer','Mouth_rim','Neck_rim']:
 a=loops[name];h=len(a);cand=[]
 for offset in range(h):
  rr=a[(offset-np.arange(h))%h];cand.append((float(np.mean(np.sum((mirrored(v[a])-v[rr])**2,axis=1))),offset))
 _,offset=min(cand);rr=a[(offset-np.arange(h))%h]
 for i,b in zip(a,rr):
  if np.linalg.norm(mirrored(v[[i]])[0]-v[b])<.008 and (i==b or x[i]*x[b]<=0):setPair(i,b,'authored_bilateral_loop')
# Midline self pairs use narrow tolerance on actual geometry.
for i in np.where((ax<=.5)&(pair<0))[0]:setPair(i,i,'midline_tolerance')
L=np.where((x<-.5)&(pair<0))[0];R=np.where((x>.5)&(pair<0))[0]
# Tags from authored membership to avoid cross-feature assignments.
tag=np.full(N,'unclassified',dtype='<U35')
priorities=['scalp_back','facial_skin','neck','crown_cap']+[k for k in regions if 'transition' in k]+[k for k in regions if 'anatomical' in k or 'helix_concha' in k or 'concha_cap' in k]+[k for k in regions if 'lid_return' in k]
for k in priorities:tag[regions[k]]=k.replace('_L_','_').replace('_R_','_')
kt=cKDTree(v[R]);d,idx=kt.query(mirrored(v[L]),k=min(35,len(R)))
rows=[];cols=[];cost=[]
for i in range(len(L)):
 for distv,jj in zip(d[i],idx[i]):
  if distv>.007:continue
  # Encourage semantic agreement, but retain explicit mismatch flag for later review.
  penalty=.002 if tag[L[i]]!=tag[R[jj]] else 0
  rows.append(i);cols.append(int(jj));cost.append(float(distv+penalty+1e-9))
 # Unique dummy makes unpaired explicit instead of forcing a distant cross-feature match.
 rows.append(i);cols.append(len(R)+i);cost.append(.0065)
A=csr_matrix((cost,(rows,cols)),shape=(len(L),len(R)+len(L)))
ri,ci=min_weight_full_bipartite_matching(A)
for a,b in zip(ri,ci):
 if b<len(R):setPair(L[a],R[b],'sparse_mirrored_assignment')
mapped=pair>=0;err=np.full(N,np.nan);err[mapped]=np.linalg.norm(mirrored(v[mapped])-v[pair[mapped]],axis=1)
sameTag=np.zeros(N,bool);sameTag[mapped]=tag[mapped]==tag[pair[mapped]]
conf=np.full(N,'unmatched',dtype='<U24');conf[mapped]='review'
conf[mapped&(err<=.0015)&sameTag]='high_surface_match'
conf[mapped&(err<=.003)&sameTag&(conf!='high_surface_match')]='medium_surface_match'
conf[(method=='midline_tolerance')&(err<=.001)]='midline_self'
# Direct loop mapping retains provenance; large geometric residual remains explicitly review.
conf[(method=='authored_paired_loop')&(err<=.002)]='high_authored_loop'
conf[(method=='authored_bilateral_loop')&(err<=.002)]='high_authored_loop'
assert np.all(pair[pair[mapped]]==np.where(mapped)[0]) and len(np.unique(pair[mapped]))==int(mapped.sum())
edge_set={tuple(sorted(e)) for e in edges.tolist()};mapped_edges=[e for e in edges.tolist() if all(pair[a]>=0 for a in e)]
edge_agree=sum(tuple(sorted([int(pair[a]) for a in e])) in edge_set for e in mapped_edges)
stats={'mappedVertices':int(mapped.sum()),'unmatchedVertices':int((~mapped).sum()),'selfPairs':int(np.sum(pair==np.arange(N))),'pairedNonselfVertices':int(np.sum(mapped&(pair!=np.arange(N)))),'errorMm':{k:float(val) for k,val in zip(['median','p95','max'],np.quantile(err[mapped]*1000,[.5,.95,1]))},'confidenceCounts':{str(k):int(np.sum(conf==k)) for k in np.unique(conf)},'mappedEdgeTopologyAgreement':float(edge_agree/max(len(mapped_edges),1))}
dump('Head_Symmetry_Map_V2.json',{'schema':'humanstudio.head.symmetry.v2','topologySignature':head['topologySignature'],'vertexCount':N,'plane':'X=0 world meters','map':pair.tolist(),'confidence':conf.tolist(),'method':method.tolist(),'reflectionErrorMm':[None if not np.isfinite(a) else float(a*1000) for a in err],'stats':stats,'note':'Involutive one-to-one surface correspondence, not topology automorphism. Neutral asymmetry preserved. Medium/review/unmatched should not drive production morphs without artist review.'})
print('SYMMETRY',stats,flush=True)
# Neck mapping is exact approved connector correspondence, not another nearest fit.
ni_path=root/'Neck_R4/revised/Neck_Interface_V2.json';ni=json.load(open(ni_path));nm={}
for k,source_world in [('head',v),('body',data['body_world'])]:
 ms=ni['mapping'][k];srcidx=np.asarray(ms['source']);collidx=np.asarray(ms['connector']);assert len(np.unique(srcidx))==len(srcidx)==len(np.unique(collidx))
 error=np.linalg.norm(source_world[srcidx]-data['neck_world'][collidx],axis=1)
 nm[k]={'sourceVertexIds':srcidx.tolist(),'connectorVertexIds':collidx.tolist(),'sourcePositionsWorldM':source_world[srcidx].tolist(),'connectorPositionsWorldM':data['neck_world'][collidx].tolist(),'maxGapMm':float(error.max()*1000)}
assert set(nm['head']['sourceVertexIds'])==set(neckrim.tolist())
dump('Head_Neck_Mapping_V2.json',{'schema':'humanstudio.head.neck.mapping.v2','sourceInterfaceSHA256':hashlib.sha256(ni_path.read_bytes()).hexdigest(),'topologySignatures':{k:m['objects'][n]['topologySignature'] for k,n in [('head',head_key),('body',next(k for k in m['objects'] if k.startswith('Body Canonical'))),('connector',next(k for k in m['objects'] if k.startswith('HS_V2_Neck')))]},'mapping':nm,'unit':'m','policy':'Original exact boundary correspondence retained; no new geometry, no re-fit.'})
# Data QA: zero shape changes, finite normalized all arrays, smooth on graph. Report maximum
# and percentile edge delta per field (sharp small local anatomical masks are reviewed).
qa={}
for k,w in W.items():
 de=np.abs(w[edges[:,0]]-w[edges[:,1]])
 qa[k]={'min':float(w.min()),'max':float(w.max()),'mean':float(w.mean()),'nonzero':int(np.count_nonzero(w)),'edgeDeltaP95':float(np.quantile(de,.95)),'maxEdgeDelta':float(de.max()),'edgeCountDeltaAbove0p5':int(np.sum(de>.5))}
 assert np.isfinite(w).all() and 0<=w.min()<=w.max()<=1 and w.max()>0
# Mouth masks must be contained in prior authored loops and not overlap each other.
assert not np.any((W['lips_upper']>0)&(W['lips_lower']>0))
assert set(np.where(lip>0)[0])<=set(regions['Mouth_anatomical_loop'])
report={'status':'SEMANTIC_DATA_PASS_PROVISIONAL_ART_REVIEW','sourceSha256':m['sourceSha256'],'sourceTopologySignature':head['topologySignature'],'canonicalCount':N,'sourceTopologyVerifiedAgainstV10':True,'sourceUVPreserved':True,'sourceGeometryUntouched':True,'landmarkCount':len(landmarks),'curveCount':len(curves),'maskCount':len(W),'maskQA':qa,'symmetry':stats,'neckMappingGapsMm':{k:a['maxGapMm'] for k,a in nm.items()},'limitations':['Low-confidence landmarks and symmetry pairs need artist confirmation; no automatic forced anatomy.','Surface semantic tissue fields are unitless visual estimates, not medical biomechanics or physics simulation.','No new morph, rig, expression weights or head deformation created.']}
dump('Head_Semantic_Data_Report_V2.json',report)
print('DONE',report['neckMappingGapsMm'],flush=True)
