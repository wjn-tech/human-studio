"""Optional smooth broad-region variant: never overwrite material-provenance V2 NPZ."""
import numpy as np,json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
base=D/'Head_Region_Weights_V2.npz';src=np.load(base);W={k:src[k].copy() for k in src.files}
v=np.load(D/'Approved_Head_Geometry_Reference.npz');V=v['world']*1000;e=v['edges'];l=json.load(open(D/'Head_Landmarks_V2.json'))['landmarks']
spec=json.load(open(D/'Head_Region_Weights_Spec_V2.json'))
def smooth(a):a=np.clip(a,0,1);return a*a*(3-2*a)
def local(name,landmark,radii,side=None):
 c=np.asarray(l[landmark]['positionWorldM'])*1000
 q=np.sum(((V-c)/radii)**2,axis=1);field=(1-smooth(q))*W['face_front']
 if side is not None:field*=smooth((V[:,0]*side+4)/8)
 W[name]=field.astype(np.float32)
 spec['fields'][name].update(method='C1 ellipsoidal surface falloff around actual bounded proxy landmark, multiplied by existing face_front support; broad semantic variant only',parameterCenterWorldM=(c/1000).tolist(),supportRadiiMm=list(radii),nonzeroVertices=int(np.count_nonzero(field)),max=float(field.max()),seedVertices=None)
local('forehead','forehead_center_proxy',[51,35,35])
for s,sign in [('L',1),('R',-1)]:
 local('temple_'+s,'temple_'+s+'_proxy',[25,31,28],sign)
 local('cheek_'+s,'cheek_'+s+'_proxy',[25,28,23],sign)
 local('zygoma_'+s,'zygoma_'+s+'_proxy',[17,24,15],sign)
 local('jaw_'+s,'jaw_angle_'+s+'_proxy',[23,30,23],sign)
local('chin','chin_proxy',[24,29,15])
cheek=np.maximum(W['cheek_L'],W['cheek_R']);jaw=np.maximum(W['jaw_L'],W['jaw_R']);lip=np.maximum(W['lips_upper'],W['lips_lower']);eyelid=np.maximum.reduce([W[k] for k in W if k.startswith('eyelid_')])
activity=np.maximum.reduce([.8*cheek,.85*lip,.65*eyelid,.38*W['neck'],.35*jaw,.5*W['perioral']])*(1-W['neck_attachment'])
fat=np.maximum.reduce([.8*cheek,.4*jaw,.22*W['chin'],.2*W['temple_L'],.2*W['temple_R'],.3*W['neck']]);attachment=np.maximum(1-activity,W['neck_attachment'])
for k,a in {'tissue_mobility_art':activity,'tissue_fat_distribution_art':fat,'tissue_attachment_art':attachment,'tissue_stiffness_art':.2+.65*attachment,'tissue_damping_art':.22+.28*fat+.22*attachment,'tissue_volume_constraint_art':np.maximum(cheek,.6*lip),'tissue_collision_reference':np.maximum.reduce([W['nose'],W['ear_L'],W['ear_R'],eyelid,W['chin']])}.items():
 W[k]=a.astype('f4');spec['fields'][k]['nonzeroVertices']=int(np.count_nonzero(a));spec['fields'][k]['max']=float(a.max())
out=D/'Head_Region_Weights_V2_RefinedBroad.npz';np.savez_compressed(out,**W)
changed=[k for k in W if not np.array_equal(W[k],src[k])];assert not any(k.startswith(('lips_','eyelid_','eye_orbit_','nose','ear_','neck')) for k in changed)
stats={}
for k in changed:
 a0=np.abs(src[k][e[:,0]]-src[k][e[:,1]]);a1=np.abs(W[k][e[:,0]]-W[k][e[:,1]])
 stats[k]={'baseMaxEdgeDelta':float(a0.max()),'refinedMaxEdgeDelta':float(a1.max()),'baseEdgesAbove0p5':int(np.sum(a0>.5)),'refinedEdgesAbove0p5':int(np.sum(a1>.5))}
spec['variant']='RefinedBroad candidate, not material-bake input by default'
spec['originalSourceMaskSHA256']=hashlib.sha256(base.read_bytes()).hexdigest()
spec['note']+=' Original material provenance NPZ remains unchanged; this broad-region alternative is distinct and requires acceptance before use in morph or rebake.'
(D/'Head_Region_Weights_Spec_V2_RefinedBroad.json').write_text(json.dumps(spec,indent=2)+'\n')
(D/'Head_RefinedBroad_Comparison.json').write_text(json.dumps({'status':'provisional_refined_broad_candidate','baseSHA256':hashlib.sha256(base.read_bytes()).hexdigest(),'variantSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'changedFields':changed,'exactUnchangedLocalAndInterfaceMasks':True,'gradientComparison':stats},indent=2)+'\n')
print('REFINED',changed)
