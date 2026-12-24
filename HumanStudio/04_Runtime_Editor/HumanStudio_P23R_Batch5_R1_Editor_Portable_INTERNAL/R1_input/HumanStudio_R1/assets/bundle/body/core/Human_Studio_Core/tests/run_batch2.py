"""Independent Blender background QA for P2.3 Body Parameters – Batch 2.

Run: OPENBLAS_NUM_THREADS=1 blender -b --python-exit-code 1 --python tests/run_batch2.py -- --blend /path/to/v02.blend --output /path/to/qa
Strict static geometry validation, not artistic sign-off. JSONL is flushed per sample.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import numpy as np

CORE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CORE))
sys.path.insert(0,str(CORE/"tests"))
from deformation.engine import load
from validation.quality import check
from run_suite import _head_shell_check, _REQUIRED_MEASURE

BATCH1=('body_width','body_depth','torso_length','neck_length','neck_width','neck_depth','shoulder_slope','rib_length','pelvis_depth')
NEW=('bust_upper_fill','bust_lower_fill','waist_width','abdomen_lower','glute_projection','glute_upper_fill')
SEED=225702
OLD=('height','shoulder_width','rib_width','rib_depth','bust_volume','waist','pelvis_width','glute_volume','leg_length','arm_length','thigh_circ','calf_circ')

def digest(a):
    return sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def _dump(x,p):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def _fetch(seq,attr,shape,dtype):
    x=np.empty(shape,dtype)
    seq.foreach_get(attr,x.ravel())
    return x

def blend_audit(path, mf, dat):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
    flags={}
    mods={}
    requested=(mf['body_name'],*mf['head_objects'],*(nm for nm in mf['scene_assets'] if nm.startswith('Body Art Master')))
    for nm in requested:
        o=bpy.data.objects.get(nm)
        if not o or o.type!='MESH':
            flags[nm]={'present':False,'pass':False}
            continue
        m=o.data; ref=mf['scene_assets'][nm]
        xyz=_fetch(m.vertices,'co',(len(m.vertices),3),'float32')
        geo={'present':True,'vertex_count':len(xyz),'vertices_sha256':digest(xyz),'vertex_count_match':len(xyz)==ref['vertex_count'],
             'vertices_frozen':digest(xyz)==ref['vertices_sha256'],'matrix_frozen':np.array_equal(np.asarray(o.matrix_world),ref['matrix'])}
        if nm==mf['body_name']:
            flat=_fetch(m.loops,'vertex_index',len(m.loops),'int32')
            counts=_fetch(m.polygons,'loop_total',len(m.polygons),'int32')
            edges=_fetch(m.edges,'vertices',(len(m.edges),2),'int32')
            m.calc_loop_triangles()
            tri=_fetch(m.loop_triangles,'vertices',(len(m.loop_triangles),3),'int32')
            u=m.uv_layers.active
            uv=_fetch(u.data,'uv',(len(u.data),2),'float32') if u else np.zeros((0,2))
            geo.update({key+'_bitwise_equal':np.array_equal(value,dat[key]) for key,value in [('v',xyz),('flat',flat),('counts',counts),('uv',uv),('ev',edges),('tri',tri)]})
            geo['geometry_array_hashes']={k:digest(v) for k,v in [('v',xyz),('flat',flat),('counts',counts),('uv',uv),('ev',edges),('tri',tri)]}
            mods[nm]=[m.name for m in o.modifiers if m.show_viewport]
        if nm==mf['head_name']:
            transformed=xyz@np.asarray(o.matrix_world)[:3,:3].T+np.asarray(o.matrix_world)[:3,3]
            geo['head_world_xyz_equal']=np.array_equal(transformed,dat['head_v'])
            geo['head_rim_world_xyz_equal']=np.array_equal(transformed[dat['head_vertex_rim']],dat['head_rim'])
        geo['pass']=all(x for x in geo.values() if isinstance(x,(bool,np.bool_)))
        flags[nm]=geo
    return {'source':path.name,'checks':flags,'active_body_modifiers_for_manual_review':mods,'pass':all(x['pass'] for x in flags.values())}

def bounds(info, default, context=False):
    if isinstance(info,dict):
        x=(info.get('conditional') if context else None) or info.get('hard',info.get('hard_range',default))
        return (float(x.get('min',x.get('minimum'))),float(x.get('max',x.get('maximum')))) if isinstance(x,dict) else tuple(map(float,x))
    if isinstance(info,(list,tuple)) and len(info)==3 and isinstance(info[0],(list,tuple,dict)):
        x=info[0]
        return (float(x.get('min',x.get('minimum'))),float(x.get('max',x.get('maximum')))) if isinstance(x,dict) else tuple(map(float,x))
    return default

def samples(m, ids):
    hard={k:(float(m.params[k]['minimum']),float(m.params[k]['maximum'])) for k in ids}
    rows=[]
    for k in ids:
        a,b=bounds(m.range_for(k,{}) if hasattr(m,'range_for') else {},hard[k])
        for i,u in enumerate(np.linspace(a,b,5)):
            rows.append((f'S_{k}_{i}','single',{k:float(u)}))
    rng=np.random.default_rng(SEED)
    n=120; d=len(ids)
    cube=np.array([(rng.permutation(n)+.5)/n for _ in range(d)]).T
    for i,vec in enumerate(cube):
        # Wide reproducible interior up to ±0.48. Multiple simultaneous bounds are covered separately.
        p={}
        for k,u in zip(ids,2*vec-1):
            p[k]=float(.48*u*(hard[k][1] if u>=0 else -hard[k][0]))
        rows.append((f'LHS_{i:03}','latin_hypercube',p))
    pairs=[
        ('bust_upper_volume',{'bust_upper_fill':1,'bust_volume':1}),
        ('bust_lower_volume',{'bust_lower_fill':1,'bust_volume':1}),
        ('bust_upper_lower',{'bust_upper_fill':1,'bust_lower_fill':1}),
        ('bust_upper_vs_lower',{'bust_upper_fill':1,'bust_lower_fill':-1}),
        ('bust_upper_rib',{'bust_upper_fill':1,'rib_depth':1,'rib_width':1}),
        ('bust_lower_rib',{'bust_lower_fill':1,'rib_depth':-1,'rib_width':-1}),
        ('bust_full_rib',{'bust_upper_fill':1,'bust_lower_fill':1,'bust_volume':1,'rib_depth':1}),
        ('bust_transition',{'bust_lower_fill':1,'body_depth':1,'rib_length':1}),
        ('abdomen_waist_width',{'abdomen_lower':1,'waist_width':1}),
        ('abdomen_waist_girth',{'abdomen_lower':1,'waist':1}),
        ('waist_girth_width',{'waist_width':1,'waist':1}),
        ('waist_girth_width_opposed',{'waist_width':1,'waist':-1}),
        ('abdomen_triple',{'abdomen_lower':1,'waist_width':1,'waist':1}),
        ('abdomen_triple_opposed',{'abdomen_lower':1,'waist_width':-1,'waist':-1}),
        ('abdomen_pelvis',{'abdomen_lower':1,'torso_length':-1,'pelvis_depth':1}),
        ('glute_projection_volume',{'glute_projection':1,'glute_volume':1}),
        ('glute_upper_volume',{'glute_upper_fill':1,'glute_volume':1}),
        ('glute_projection_upper',{'glute_projection':1,'glute_upper_fill':1}),
        ('glute_projection_upper_opposed',{'glute_projection':1,'glute_upper_fill':-1}),
        ('glute_depth_projection',{'glute_projection':1,'pelvis_depth':1}),
        ('glute_depth_upper',{'glute_upper_fill':1,'pelvis_depth':1}),
        ('glute_width_projection',{'glute_projection':1,'pelvis_width':1}),
        ('glute_width_upper',{'glute_upper_fill':1,'pelvis_width':1}),
        ('glute_thigh_projection',{'glute_projection':1,'thigh_circ':1}),
        ('glute_thigh_upper',{'glute_upper_fill':1,'thigh_circ':1}),
        ('glute_high_collision',{'glute_projection':1,'glute_upper_fill':1,'pelvis_width':1,'pelvis_depth':1,'thigh_circ':1}),
        ('multi_anatomy',{'bust_upper_fill':1,'waist_width':-1,'abdomen_lower':-1,'glute_projection':1,'glute_upper_fill':-1}),
    ]
    for k,p in pairs:
        for s in (1.,-1.):
            q={k:float(s*u*(hard[k][1] if s*u>=0 else -hard[k][0])) for k,u in p.items()}
            rows.append((f'EDGE_{k}_{"A" if s==1 else "B"}','boundary',q))
    return rows

def _metric_results(m):
    m0=m.measure({}); requirements=sorted(_REQUIRED_MEASURE)
    missing=[k for k in requirements if k not in m0 or not np.isfinite(m0[k]) or m0[k]<=0]
    target=[]
    for pid,p in m.params.items():
        metric=p.get('metric')
        if not metric:continue
        try:
            a,b=bounds(m.range_for(pid,{}) if hasattr(m,'range_for') else {},(p['minimum'],p['maximum']))
            vv=a+.68*(b-a)
            wanted=float(m.measure({pid:vv})[metric])
            q,reports=m.solve({metric:wanted},initial=None)
            actual=float(m.measure(q)[metric]); residual=1000*abs(actual-wanted)
            target.append({'parameter':pid,'metric':metric,'target':wanted,'actual':actual,'error_x1000':residual,'pass':residual<=.65})
        except Exception as e:
            target.append({'parameter':pid,'metric':metric,'error':f'{type(e).__name__}: {e}','pass':False})
    pairs=[('body_width','body_depth'),('torso_length','height'),('neck_length','neck_width','neck_depth'),('rib_length','pelvis_depth'),('waist_width','waist')]
    coupled=[]
    for ids in pairs:
        if any(not m.params[k].get('metric') for k in ids):
            continue
        try:
            metrics=[m.params[k]['metric'] for k in ids]
            ss=dict(zip(ids,[.21,-.14,.22]))
            measured=m.measure(ss); wanted={k:float(measured[k]) for k in metrics}
            q,reports=m.solve(wanted,initial=None)
            actual=m.measure(q); errs={k:1000*abs(actual[k]-goal) for k,goal in wanted.items()}
            coupled.append({'ids':ids,'targets':wanted,'errors_x1000':errs,'pass':max(errs.values())<=.65})
        except Exception as e:
            coupled.append({'ids':ids,'error':f'{type(e).__name__}: {e}','pass':False})
    return {'required_baseline_missing':missing,'neutral_measurements':{k:float(v) for k,v in m0.items() if np.ndim(v)==0 and v is not None and np.isfinite(v)},'individual':target,'coupled':coupled,
            'pass':not missing and len(target)>=10 and all(x['pass'] for x in target+coupled)}

def compare_to_baseline(m,p):
    if p is None or not p.is_file():
        return {'pass':False,'error':'Accepted Batch1 parity reference unavailable; use snapshot_batch1.py'}
    prior=json.loads(p.read_text())
    mismatches=[]
    refs=prior['samples']
    for row in refs:
        try:
            v,h=m.deform(row['sliders'])
            if digest(v)!=row['vertices_sha256'] or float(h)!=row['head_dz_m']:
                mismatches.append(row['id'])
        except Exception as e:
            mismatches.append(f"{row['id']}: {type(e).__name__}: {e}")
    range_mismatches=[k for k,r in prior['ranges'].items() if m.range_for(k,{})!=r]
    neutral=m.measure({})
    measure_mismatches=[k for k,v in prior.get('neutral_measurements',{}).items() if k not in neutral or float(neutral[k])!=v]
    return {'pass':len(refs)>=106 and not mismatches and not range_mismatches and not measure_mismatches,'reference':p.name,
            'neutral_measurement_mismatches':measure_mismatches,
            'num_states':len(refs),'baseline_state_mismatches':mismatches,'neutral_range_mismatches':range_mismatches,
            'note':'Byte-identical float64 from accepted Batch1 for neutral, inherited five samples and known validated inherited mixes; no tolerance slack.'}


def body_qa(a):
    t0=time.monotonic()
    d=np.load(CORE/'canonical/body.npz',allow_pickle=False)
    mf=json.loads((CORE/'canonical/manifest.json').read_text())
    if a.audit_only:
        return blend_audit(a.blend,mf,d)
    ids=OLD+BATCH1+NEW
    tracked=[*sorted((CORE/'deformation').glob('*.py')),*sorted((CORE/'measurements').glob('*.py')),
             CORE/'Body_Parameter_Registry_v02.json',CORE/'validation/quality.py',Path(__file__),a.blend]
    def code_fingerprint():
        return {str(p.relative_to(CORE)) if p.is_relative_to(CORE) else p.name:sha256(p.read_bytes()).hexdigest() for p in tracked}
    tested_hashes=code_fingerprint()
    m=load(CORE)
    if set(m.params)!=set(ids) or not hasattr(m,'range_for'):
        raise ValueError(f'Expected 27 active parameter IDs + range_for. Actual IDs: {list(m.params)}')
    initial={k:digest(getattr(m,k)) for k in ('base','tri','flat','counts','uv','body_rim','head_rim')}
    shell=_head_shell_check(a.blend,mf['head_name'],d,m.base,m.tri)
    flags=blend_audit(a.blend,mf,d)
    source_bindings={'body_v':np.array_equal(m.base,d['v']),'tri':np.array_equal(m.tri,d['tri']),'flat':np.array_equal(m.flat,d['flat']),'counts':np.array_equal(m.counts,d['counts']),'uv':np.array_equal(m.uv,d['uv']),
                     'body_rim':np.array_equal(m.body_rim,d['body_rim']),'head_rim':np.array_equal(m.head_rim,d['head_rim'])}
    ring=float(np.linalg.norm(d['v'][d['body_rim']]-d['head_rim'],axis=1).max())*1000
    neutral=check(m.base,m.base,m.tri,m.body_rim,m.head_rim,0.,strict=True)
    old=digest(m.base)
    state=samples(m,ids)
    progress=a.output/f'Batch2_Progress_{a.chunk_index}.jsonl'
    result=[]
    previous={}
    if a.resume and progress.exists():
        previous={x['id']:x for x in map(json.loads,progress.read_text().splitlines())}
    with progress.open('a' if previous else 'w') as f:
        for j,(label,category,p) in enumerate(state):
            if j%a.chunks!=a.chunk_index: continue
            if label in previous and previous[label]['status']!='rejected_conditionally':
                saved=previous[label]
                if saved['sliders']!=p:
                    raise RuntimeError(f'Cannot resume changed samples: {label}')
                result.append(saved)
                continue
            row={'id':label,'category':category,'sliders':p}
            try:
                val,h=m.deform(p)
                p2=dict(reversed(list(p.items())))
                v2,h2=m.deform(p2)
                if not np.array_equal(val,v2) or h!=h2: raise RuntimeError('order-dependent result')
            except ValueError as e:
                try:
                    m.deform(dict(reversed(list(p.items()))))
                except ValueError as ee:
                    # Viable-domain rejection is permitted for boundary mixes, not for single axes.
                    e2=str(ee)
                    rr={}
                    for k,z in p.items():
                        try:
                            rr[k]=bounds(m.range_for(k,{s:b for s,b in p.items() if s!=k}),(m.params[k]['minimum'],m.params[k]['maximum']),context=True)
                        except Exception: continue
                    outside=any(not low-1e-8<=p[k]<=high+1e-8 for k,(low,high) in rr.items())
                    row.update(status=('rejected_conditionally' if category!='single' and outside else 'error'),reason=str(e),order_independent_rejection=(sorted(str(e).split('; '))==sorted(e2.split('; '))), raw_rejection_order_matches=(str(e)==e2),context_hard_bounds=rr)
                else:
                    row.update(status='error',reason=f'order-dependent rejection: {e}')
            except Exception as e:
                row.update(status='error',reason=f'{type(e).__name__}: {e}')
            else:
                g=neutral if h==0 and np.array_equal(val,m.base) else check(m.base,val,m.tri,m.body_rim,m.head_rim,h,strict=True)
                sh=shell(val,h)
                fixed=all(digest(getattr(m,k))==x for k,x in initial.items()) and old==digest(m.base)
                reset,zz=m.deform({})
                reset_ok=zz==0. and np.array_equal(reset,d['v'])
                row.update(status=('validated' if g['pass'] and not sh['new_contacts'] and fixed and reset_ok else 'geometry_fail'),
                           geometry=g,head_dz_m=float(h),separate_head_body_BVH=sh,immutable_arrays=fixed,reset_exact=reset_ok)
            result.append(row); f.write(json.dumps(row,allow_nan=False)+'\n');f.flush()
            print(label,row['status'],row.get('reason',row.get('geometry',{}).get('failures',[])),flush=True)
    common={'utc':datetime.now(timezone.utc).isoformat(),'latin_hypercube_seed':SEED,'duration_s':time.monotonic()-t0,'asset_audit':flags,'source_bindings':source_bindings,'baseline_neck_gap_mm':ring,'source_hashes':initial,'baseline_geometry':neutral,'active_ids':list(ids),'caseload_assigned':len(state),
            'samples':result,'chunk_index':a.chunk_index,'chunks':a.chunks}
    if a.chunk_index==0:
        common['baseline_parity']=compare_to_baseline(m,a.baseline_reference)
        common['measurements']=_metric_results(m)
        guard={}
        for k,s in [('unknown',{'___absent':.1}),('non_finite',{'height':float('nan')}),('hard_overflow',{'height':999.})]:
            try:
                m.deform(s)
            except ValueError as e:
                guard[k]={'pass':True,'reason':str(e)}
            else:
                guard[k]={'pass':False,'reason':'invalid slider accepted'}
        common['input_guards']=guard
    common['tested_file_sha256']=tested_hashes
    common['test_inputs_unchanged_during_execution']=tested_hashes==code_fingerprint()
    return common

def merge(out,n_chunks):
    from collections import Counter
    dispatch=[json.loads((out/f'Batch2_Strict_Chunk{i}.json').read_text()) for i in range(n_chunks)]
    d={**dispatch[0]}; del d['chunk_index']
    allrows=sum((x['samples'] for x in dispatch),[])
    d['samples']=allrows
    singles=[x for x in allrows if x['category']=='single']
    mixes=[x for x in allrows if x['category']!='single']
    valid=[x for x in mixes if x['status']=='validated']
    rejected=[x for x in mixes if x['status']=='rejected_conditionally']
    bad=[x for x in allrows if x['status'] in ('geometry_fail','error')]
    d['single_status_counts']=dict(Counter(x['status'] for x in singles));d['mix_status_counts']=dict(Counter(x['status'] for x in mixes))
    d['test_suite_pass']=bool(len(singles)==135 and len(valid)>=100 and len(allrows)==d['caseload_assigned'] and not bad and all(x['order_independent_rejection'] for x in rejected)
                             and all(x.get('test_inputs_unchanged_during_execution',False) and x.get('tested_file_sha256')==d.get('tested_file_sha256') for x in dispatch) and d['asset_audit']['pass'] and d['baseline_parity']['pass'] and all(d['source_bindings'].values()) and d['measurements']['pass'] and all(x['pass'] for x in d['input_guards'].values()))
    d['manual_art_status']='requires_user_visual_review'
    d['failures_summary']=[{'id':x['id'],'status':x['status'],'reason':x.get('reason',x.get('geometry',{}).get('failures',[]))} for x in bad]
    _dump(d,out/'Batch2_Strict_QA_Report.json')
    _dump({x['id']:x['sliders'] for x in allrows if x['status']=='validated'},out/'Batch2_Validated_Presets.json')
    keep=('utc','tested_file_sha256','test_inputs_unchanged_during_execution','latin_hypercube_seed','baseline_parity','asset_audit','source_bindings','baseline_neck_gap_mm','source_hashes','active_ids','manual_art_status')
    header={k:d[k] for k in keep}
    _dump({**header,'technical_pass':bool(len(singles)==135 and all(x['status']=='validated' for x in singles) and d['measurements']['pass'] and all(x['pass'] for x in d['input_guards'].values()) and d['asset_audit']['pass']),
           'count':len(singles),'status_counts':d['single_status_counts'],'measurements':d['measurements'],'input_guards':d['input_guards'],'samples':singles},out/'Body_Parameter_Test_Report.json')
    _dump({**header,'technical_pass':bool(len(valid)>=100 and all(x['status'] in ('validated','rejected_conditionally') for x in mixes) and all(x['order_independent_rejection'] for x in rejected)),
           'count':len(mixes),'validated':len(valid),'masked_by_conditional_range':len(rejected),'status_counts':d['mix_status_counts'],'samples':mixes},out/'Body_Combination_Test_Report.json')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--blend',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--audit-only',action='store_true')
    p.add_argument('--baseline-reference',type=Path,help='Independent snapshot from tests/snapshot_batch1.py on accepted Batch1 core')
    p.add_argument('--chunk-index',type=int,default=0)
    p.add_argument('--chunks',type=int,default=1)
    p.add_argument('--merge',action='store_true')
    p.add_argument('--resume',action='store_true',help='Reuse the JSONL only for the identical engine, registry, canonical and blend')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    a.output.mkdir(exist_ok=True,parents=True)
    if a.merge:
        merge(a.output,a.chunks);return
    if a.blend is None:p.error('--blend required unless merging')
    report=body_qa(a)
    name='Blend_Immutable_Assets_Audit.json' if a.audit_only else f'Batch2_Strict_Chunk{a.chunk_index}.json'
    _dump(report,a.output/name)
    if a.chunks==1 and not a.audit_only: merge(a.output,a.chunks)

if __name__=='__main__':
    main()
