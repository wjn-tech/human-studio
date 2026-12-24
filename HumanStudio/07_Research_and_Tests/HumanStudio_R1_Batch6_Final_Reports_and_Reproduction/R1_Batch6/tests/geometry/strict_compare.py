"""Run original sampled-static quality.py directly in real Blender on JS and source Python deformations."""
import sys, json, hashlib, time, numpy as np
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
workspace=Path(__file__).resolve().parents[3]
core=workspace/'B6_baseline/R1_input/HumanStudio_R1/assets/bundle/body/core/Human_Studio_Core'
out=Path(__file__).resolve().parent
shard,shards=map(int,args)
sys.path.insert(0,str(core))
from deformation.engine import load
from validation.quality import check,_bvh_pairs
import bpy
from mathutils.bvhtree import BVHTree
m=load(core)
manifest=json.loads((out/'strict_inputs/cases.json').read_text());cases=manifest['cases']
rows=[]
t0=time.perf_counter()
for r in cases[shard::shards]:
    f=out/'strict_inputs'/(r['id']+'.f64')
    b=f.read_bytes()
    assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
    js=np.frombuffer(b,dtype='<f8').reshape((-1,3))
    v,h=m.deform(r['sliders'])
    e=float(np.max(np.linalg.norm(v-js,axis=1)))
    after=check(m.base,js,m.tri,m.body_rim,m.head_rim,r['h'],strict=True)
    exact=np.array_equal(v,js) and float(h)==r['h']
    before=after if exact else check(m.base,v,m.tri,m.body_rim,m.head_rim,h,strict=True)
    assert before['self_intersection']['status']==after['self_intersection']['status']=='checked_BVH_same_fixed_triangulation', 'strict BVH not executed'
    # Full new contact identities, not only truncated 18 sample returned by quality.py.
    neutral=_bvh_pairs(m.base,m.tri) if not rows else neutral
    if before['self_intersection']['new_nonadjacent_candidates'] or after['self_intersection']['new_nonadjacent_candidates']:
        python_pairs=sorted(_bvh_pairs(v,m.tri)-neutral)
        js_pairs=sorted(_bvh_pairs(js,m.tri)-neutral)
    else:
        python_pairs=js_pairs=[]
    rows.append({
        'id':r['id'],'kind':r['kind'],'vertexMaxDeltaM':e,'headOffsetDeltaM':abs(float(h)-r['h']),
        'coordinatesAndHeadBitExact':exact,'pythonPass':before['pass'],'nativePass':after['pass'],'pythonFailures':before['failures'],'nativeFailures':after['failures'],
        'pythonWarnings':before['warnings'],'nativeWarnings':after['warnings'],'pythonBVH':before['self_intersection'],'nativeBVH':after['self_intersection'],
        'allNewPairsEqual':python_pairs==js_pairs,'pythonNewPairs':python_pairs,'nativeNewPairs':js_pairs,
        'pythonReport':before,'nativeReport':after,
    })
    print(shard,r['id'],before['pass'],after['pass'],e,'elapsed_s',round(time.perf_counter()-t0,2),flush=True)
report={'shard':shard,'shards':shards,'blender':bpy.app.version_string,'strictBVH':True,'count':len(rows),'runtimeSourceSHA256':manifest['runtimeSourceSHA256'],'cases':rows}
(out/f'Strict_Quality_Shard_{shard}.json').write_text(json.dumps(report,indent=2)+'\n')
