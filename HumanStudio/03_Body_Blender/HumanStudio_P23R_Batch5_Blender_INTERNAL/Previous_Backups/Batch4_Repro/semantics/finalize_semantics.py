"""Lock refined broad semantic variant while retaining exact initial shader-input history."""
from pathlib import Path
import numpy as np,json,hashlib,shutil
D=Path(__file__).resolve().parent;root=D.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(path,val):Path(path).write_text(json.dumps(val,indent=2)+'\n')
base=D/'Head_Region_Weights_V2.npz';archive=D/'Head_Region_Weights_V2_InitialBake.npz';refined=D/'Head_Region_Weights_V2_RefinedBroad.npz'
bs=D/'Head_Region_Weights_Spec_V2.json';ars=D/'Head_Region_Weights_Spec_V2_InitialBake.json';rs=D/'Head_Region_Weights_Spec_V2_RefinedBroad.json'
cmp=json.load(open(D/'Head_RefinedBroad_Comparison.json'))
if not archive.exists():
 assert sha(base)==cmp['baseSHA256'];shutil.copy2(base,archive);shutil.copy2(bs,ars)
assert sha(archive)==cmp['baseSHA256'] and sha(refined)==cmp['variantSHA256']
shutil.copy2(refined,base)
refspec=json.load(open(rs));refspec['variant']='RefinedBroad selected semantic engineering version; pending artist/morph acceptance';refspec['currentCanonicalNPZSHA256']=sha(base);refspec['initialArchiveNPZ']='Head_Region_Weights_V2_InitialBake.npz'
dump(bs,refspec)
d=np.load(D/'Approved_Head_Geometry_Reference.npz');v=d['world'];e=d['edges'];length=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)*1000
W=np.load(base);r=json.load(open(D/'Head_Semantic_Data_Report_V2.json'));src=root/'Neck_R4/revised/Female_Integrated_Master_V2_NeckSeamRefined.blend'
assert sha(src)==r['sourceSha256'];r['sourceSha256After']=sha(src)
qa={}
for k,w in [(k,W[k]) for k in W.files]:
 assert np.isfinite(w).all() and w.dtype==np.float32 and 0<=w.min()<=w.max()<=1 and w.max()>0
 de=np.abs(w[e[:,0]]-w[e[:,1]]);big=de>.5
 qa[k]={'min':float(w.min()),'max':float(w.max()),'mean':float(w.mean()),'nonzero':int(np.count_nonzero(w)),'edgeDeltaP95':float(np.quantile(de,.95)),'maxEdgeDelta':float(de.max()),'edgeCountDeltaAbove0p5':int(big.sum()),'edgeLengthMmForDeltaAbove0p5':None if not big.any() else {'min':float(length[big].min()),'median':float(np.median(length[big])),'max':float(length[big].max())}}
r['maskQA']=qa;r['maskFinalSHA256']=sha(base);r['initialMaskArchiveSHA256']=sha(archive);r['broadRegionRefinement']=cmp
r['continuityPolicy']='C1 geodesic fade or ellipsoidal surface supports; visual interpolation continuous, ten broad plateau masks now have zero >0.5 edge deltas. Fine semantic/material masks may transition steeply along existing nonuniform mesh edges (reported). Not certified as production morph displacement fields.'
dump(D/'Head_Semantic_Data_Report_V2.json',r)
l=json.load(open(D/'Head_Landmarks_V2.json'))
interface={'schema':'humanstudio.head.semantic-interface.v2','vertexCount':r['canonicalCount'],'topologySignature':r['sourceTopologySignature'],'status':'static_data_ready_review_required','coordinateSystem':{'up':'Z','forward':'-Y','handedness':'right','unit':'m'},'data':{'landmarks':'Head_Landmarks_V2.json','regions':'Head_Region_Weights_V2.npz','regionWeightsSHA256':sha(base),'regionSpec':'Head_Region_Weights_Spec_V2.json','symmetry':'Head_Symmetry_Map_V2.json','neckMapping':'Head_Neck_Mapping_V2.json','componentReferences':'Head_Landmarks_V2.json#componentReferences'},'interfaces':{
 'identityMorph':{'status':'reserved','requiredCanonicalTopologySignature':r['sourceTopologySignature'],'positions':'future Nx3 displacements in metres, baseline canonical indices stable','actualMorphsCreated':False},
 'localParameter':{'status':'reserved','regionWeights':'semantic vertex masks, not production displacement coefficients'},
 'expression':{'status':'reserved','landmarks':'actual traced loops plus explicitly uncertain surface proxies','eyeOralSync':'requires validated shape-specific contact and component transformations'},
 'symmetry':{'status':'provisional','map':'involutive source-index pairing with confidence; -1 unmatched; neutral asymmetry never overwritten','trustedPolicy':'high confidence only candidates; visual/topological review still required'},
 'neck':{'status':'existing_approved_static_interface','mapping':'exact 170 head / 294 body donor-to-connector indices, no new geometry'},
 'ocular':{'status':'existing_independent_static_components','references':l['componentReferences'],'note':'No new rig or blink; eye and jaw references remain as approved source engineering transforms'},
 'softTissue':{'status':'static_art_data_only','fields':[k for k in W.files if k.startswith('tissue_')],'units':'normalized artistic weights, no physics units','future':'separate low-resolution proxy/FEM/XPBD, bind to canonical stable indices; no solver, no true tissue thickness or medical properties claimed'},
},'commercialPolicy':'inherited internal-only project assets; no new third-party geometry or clinical database'}
dump(D/'Head_Semantic_Interfaces_V2.json',interface)
print('LOCKED',sha(base),'INITIAL ARCHIVED',sha(archive))
