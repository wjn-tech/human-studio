"""Canonical V2 vermilion coverage derived from authored 6 x 112 lip rings, zero outside."""
import numpy as np,json
from pathlib import Path
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
D=Path(__file__).resolve().parent
d=np.load(D/'Approved_Head_Geometry_Reference.npz');v=d['world'];edges=d['edges'].astype(int)
j=json.load(open(D/'source_reference/Head_Semantic_Loops_V2_v10.json'))
outer=np.asarray(j['loop_indices']['Mouth_outer']);rim=np.asarray(j['loop_indices']['Mouth_rim']);rings=np.asarray(j['regions']['Mouth_anatomical_loop']).reshape(6,112)
assert np.array_equal(rings[0],outer) and np.array_equal(rings[-1],rim)
es=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
g=csr_matrix((np.r_[es,es],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(v),len(v)))
dist=dijkstra(g,directed=False,indices=outer,min_only=True)
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
# Outer authored trace follows vermilion border; avoid extending pigment
# beyond source anatomical rings. Fade over ~1.8mm and at the two mouth corners.
masks={}
for name,pos in [('lips_lower',np.arange(1,56)),('lips_upper',np.arange(57,112))]:
 idx=rings[:,pos].ravel()
 mask=np.zeros(len(v));corner=smooth(np.minimum(pos%56,56-pos%56)/4)
 mask[idx]=smooth(dist[idx]/.0018)*np.tile(corner,len(rings));masks[name]=mask.astype(np.float32)
np.savez_compressed(D/'Lip_Semantic_Masks_V2.npz',**masks)
meta={'source':'V10 Mouth_anatomical_loop consists 6 x 112 authored rings. Actual approved geometry; index order verified. Outer trace intended as vermilion boundary, not medical annotation.','upper_outer_ids':outer[np.r_[56:112,0]].tolist(),'lower_outer_ids':outer[:57].tolist(),'upper_inner_ids':rim[np.r_[56:112,0]].tolist(),'lower_inner_ids':rim[:57].tolist(),'mask_method':'Zero outside authored anatomical rings and on outer trace; smooth geodesic interior fade over 1.8 mm plus four samples corner taper. Upper/lower disjoint excluding shared corner vertices, which are zero.','counts':{k:int(np.count_nonzero(a)) for k,a in masks.items()}}
(D/'Lip_Semantic_Masks_V2.json').write_text(json.dumps(meta,indent=2)+'\n')
print(meta['counts'])
