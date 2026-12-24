from pathlib import Path
import numpy as np,json,hashlib
workspace=Path(__file__).resolve().parents[3]
core=workspace/'B6_baseline/R1_input/HumanStudio_R1/assets/bundle/body/core/Human_Studio_Core'
work=workspace/'B6_Work/R1_Batch3/runtime/extremities/data'
nails=np.load(core/'canonical/nails.npz')
records=[]
for n in nails['names'].tolist():
    original=nails[n+'_rest'].astype('<f8')
    x=np.fromfile(work/(n+'_rest.f64'),dtype='<f8').reshape(original.shape)
    indices=nails[n+'_tri'].astype('<u4')
    y=np.fromfile(work/(n+'_tri.u32'),dtype='<u4').reshape(indices.shape)
    bary=nails[n+'_bary'].astype('<f8')
    z=np.fromfile(work/(n+'_bary.f64'),dtype='<f8').reshape(bary.shape)
    records.append(dict(name=n,vertexCount=len(original),restSHA256=hashlib.sha256(original.tobytes()).hexdigest(),triSHA256=hashlib.sha256(indices.tobytes()).hexdigest(),barySHA256=hashlib.sha256(bary.tobytes()).hexdigest(),restExact=np.array_equal(x,original),indicesExact=np.array_equal(y,indices),barycentricExact=np.array_equal(z,bary)))
report=dict(sourceNPZSHA256=hashlib.sha256((core/'canonical/nails.npz').read_bytes()).hexdigest(),records=records,allAssetArraysExact=all(r['restExact'] and r['indicesExact'] and r['barycentricExact'] for r in records))
(Path(__file__).resolve().parent/'Source_Nail_Binding_Report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'nails':len(records),'vertices':sum(r['vertexCount'] for r in records),'allAssetArraysExact':report['allAssetArraysExact']}))
assert report['allAssetArraysExact']
