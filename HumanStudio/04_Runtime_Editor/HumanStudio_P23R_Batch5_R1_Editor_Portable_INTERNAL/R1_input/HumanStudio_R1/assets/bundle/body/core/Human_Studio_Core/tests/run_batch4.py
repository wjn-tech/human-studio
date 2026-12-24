"""Independent Blender background QA for P2.3 Body Parameters – Batch 4.

Run: OPENBLAS_NUM_THREADS=1 blender -b --python-exit-code 1 --python tests/run_batch4.py -- --blend /path/to/v02.blend --output /path/to/qa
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
BATCH2=('bust_upper_fill','bust_lower_fill','waist_width','abdomen_lower','glute_projection','glute_upper_fill')
BATCH3=('upper_arm_length','forearm_length','thigh_length','calf_length','elbow_contour','knee_contour')
NEW=('palm_length','palm_width','finger_length','finger_fan','foot_length','forefoot_width','arch_height','toe_length')
SEED=225704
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
        ('palm_long_wide',{'palm_length':1,'palm_width':1}),
        ('palm_length_fingers',{'palm_length':1,'finger_length':1}),
        ('palm_width_fan',{'palm_width':1,'finger_fan':1}),
        ('palm_width_fan_opposed',{'palm_width':1,'finger_fan':-1}),
        ('finger_length_fan',{'finger_length':1,'finger_fan':1}),
        ('finger_length_fan_opposed',{'finger_length':1,'finger_fan':-1}),
        ('palm_forearm',{'palm_length':1,'forearm_length':1}),
        ('palm_legacy_arm',{'palm_length':1,'arm_length':1}),
        ('palm_elbow',{'palm_width':1,'elbow_contour':1}),
        ('arm_all',{'upper_arm_length':1,'forearm_length':1,'elbow_contour':1,'palm_length':1,'palm_width':1,'finger_length':1,'finger_fan':1}),
        ('arm_all_opposed',{'upper_arm_length':1,'forearm_length':-1,'elbow_contour':1,'palm_length':-1,'palm_width':1,'finger_length':-1,'finger_fan':1}),
        ('foot_long_wide',{'foot_length':1,'forefoot_width':1}),
        ('foot_length_toe',{'foot_length':1,'toe_length':1}),
        ('foot_length_toe_opposed',{'foot_length':1,'toe_length':-1}),
        ('foot_width_toe',{'forefoot_width':1,'toe_length':1}),
        ('foot_width_toe_opposed',{'forefoot_width':1,'toe_length':-1}),
        ('foot_width_arch',{'forefoot_width':1,'arch_height':1}),
        ('foot_width_arch_opposed',{'forefoot_width':1,'arch_height':-1}),
        ('foot_length_arch',{'foot_length':1,'arch_height':1}),
        ('arch_toe',{'arch_height':1,'toe_length':1}),
        ('arch_calf',{'arch_height':1,'calf_length':1}),
        ('long_feet_short_leg',{'foot_length':1,'leg_length':-1}),
        ('long_toes_wide_feet',{'toe_length':1,'foot_length':1,'forefoot_width':1}),
        ('all_foot_controls',{'toe_length':1,'foot_length':1,'forefoot_width':1,'arch_height':1}),
        ('all_foot_opposed',{'toe_length':1,'foot_length':-1,'forefoot_width':1,'arch_height':-1}),
        ('knee_toes',{'knee_contour':1,'calf_length':1,'toe_length':1,'forefoot_width':1}),
        ('hand_foot_same_polarity',{'palm_width':1,'finger_length':1,'finger_fan':1,'forefoot_width':1,'toe_length':1}),
        ('new_extreme_dual',{'palm_length':1,'palm_width':-1,'finger_length':1,'finger_fan':-1,'foot_length':1,'forefoot_width':-1,'arch_height':1,'toe_length':-1}),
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
    pairs=[('body_width','body_depth'),('torso_length','height'),('neck_length','neck_width','neck_depth'),('rib_length','pelvis_depth'),('waist_width','waist'),('upper_arm_length','forearm_length'),('thigh_length','calf_length'),('palm_length','palm_width'),('foot_length','forefoot_width')]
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
        return {'pass':False,'error':'Accepted Batch3 parity reference unavailable; use snapshot_batch3.py'}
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
    return {'pass':len(refs)>=306 and not mismatches and not range_mismatches and not measure_mismatches,'reference':p.name,
            'neutral_measurement_mismatches':measure_mismatches,
            'num_states':len(refs),'baseline_state_mismatches':mismatches,'neutral_range_mismatches':range_mismatches,
            'note':'Byte-identical float64 from accepted Batch3 for neutral, inherited five samples and known validated inherited mixes; no tolerance slack.'}


def check_limb_anchors(model, vv, h, p, group, d):
    """Additional Batch4 displacement only, with inherited controls held."""
    if not any(p.get(k,0) for k in NEW):
        return {'status':'not_needed_pure_inherited','pass':True}
    inherited,h0=model.deform({k:v for k,v in p.items() if k not in NEW})
    base=d['v']; x,y,z=base.T; diff=vv-inherited
    roots={}
    for side,s in (('left',1),('right',-1)):
        arm=(.49<s*x)&(s*x<.58)&(z>1.30)
        leg=(.04<s*x)&(z>.145)&(z<.22)
        sole=(.04<s*x)&(z<.07)
        roots[side]={'proximal_forearm_count':int(arm.sum()),'proximal_calf_count':int(leg.sum()),
                     'proximal_forearm_drift_mm':float(np.linalg.norm(diff[arm],axis=1).max())*1000,
                     'proximal_calf_drift_mm':float(np.linalg.norm(diff[leg],axis=1).max())*1000,
                     'per_foot_ground_z_drift_mm':float(abs(vv[sole,2].min()-inherited[sole,2].min()))*1000}
    floor=float(abs(vv[:,2].min()-inherited[:,2].min()))*1000
    gap=float(np.linalg.norm(vv[d['body_rim']]-(d['head_rim'].astype(float)+[0,0,h]),axis=1).max())*1000
    root_tol=.005; floor_tol=.030
    debug={'status':'checked','roots_and_per_foot_ground':roots,'global_floor_z_drift_mm':floor,'head_rim_gap_mm':gap,'previous_head_dz_m':float(h0),'head_dz_m':float(h),
           'root_tolerance_mm':root_tol,'foot_ground_tolerance_mm':floor_tol,'note':'Only vertical contact anchors are enforced; footprint can move laterally or lengthwise.'}
    debug['pass']=bool(floor<=floor_tol and gap<=root_tol and abs(h-h0)*1000<=root_tol and all(r['proximal_forearm_drift_mm']<=root_tol and r['proximal_calf_drift_mm']<=root_tol and r['per_foot_ground_z_drift_mm']<=floor_tol for r in roots.values()))
    return debug

def nail_check_factory(m):
    import bpy
    n=np.load(CORE/'canonical/nails.npz',allow_pickle=False)
    plates=[]
    for name in n['names']:
        name=str(name); o=bpy.data.objects.get(name)
        a,b,r=[n[name+'_'+k].astype(t) for k,t in [('tri','int64'),('bary','float64'),('rest','float64')]]
        if o is None or o.type!='MESH' or len(o.data.vertices)!=len(r) or a.min()<0 or a.max()>=len(m.base):
            raise RuntimeError(f'Missing or invalid frozen nail carrier {name}')
        o.data.calc_loop_triangles()
        f=_fetch(o.data.loop_triangles,'vertices',(len(o.data.loop_triangles),3),'int32')
        restnormal=np.cross(r[f[:,1]]-r[f[:,0]],r[f[:,2]]-r[f[:,0]])
        src=m.base[a]
        normal=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0])
        offset=r-(src*b[...,None]).sum(axis=1)
        base_signed=np.einsum('ij,ij->i',offset,normal)/np.maximum(np.linalg.norm(normal,axis=1),1e-15)
        co=_fetch(o.data.vertices,'co',(len(r),3),'float32')
        xf=np.asarray(o.matrix_world)
        diff=np.linalg.norm(co@xf[:3,:3].T+xf[:3,3]-r,axis=1).max()
        plates.append((name,a,b,r,f,restnormal,base_signed,float(diff)*1000))
    def test(v):
        delta=v-m.base
        lost_normal=0; max_gap_resid=0.; worst_use=[]
        for name,a,b,r,f,ref_n,g0,geo_delta in plates:
            x=r+(delta[a]*b[...,None]).sum(axis=1)
            nq=np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
            eligible=(np.linalg.norm(ref_n,axis=1)>1e-13)
            failed=int(np.sum(eligible&((ref_n*nq).sum(axis=1)<0.)))
            lost_normal+=failed
            src=v[a]; normal=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0])
            offset=x-(src*b[...,None]).sum(axis=1)
            g=np.einsum('ij,ij->i',offset,normal)/np.maximum(np.linalg.norm(normal,axis=1),1e-15)
            gap=float(np.max(abs(g-g0)))*1000
            max_gap_resid=max(max_gap_resid,gap)
            worst_use.append([name,gap,failed])
        return {'plate_count':len(plates),'bound_vertices':sum(len(p[1]) for p in plates),'normal_reversal_candidates':lost_normal,
                'max_change_in_signed_skin_carrier_gap_mm':max_gap_resid,'source_mesh_to_world_rest_max_mm':max(p[-1] for p in plates),
                'worst_carriers':sorted(worst_use,key=lambda a:a[1],reverse=True)[:3],
                'limitation':'Signed distance change is to assigned skin triangle normal, not an exact nearest skin collision test. Some underside contact is intentional.',
                'pass':len(plates)==20 and lost_normal==0 and max(p[-1] for p in plates)<.005 and bool(np.isfinite(max_gap_resid))}
    return test


def body_qa(a):
    t0=time.monotonic()
    d=np.load(CORE/'canonical/body.npz',allow_pickle=False)
    mf=json.loads((CORE/'canonical/manifest.json').read_text())
    if a.audit_only:
        return blend_audit(a.blend,mf,d)
    ids=OLD+BATCH1+BATCH2+BATCH3+NEW
    tracked=[*sorted((CORE/'deformation').glob('*.py')),*sorted((CORE/'measurements').glob('*.py')),
             CORE/'Body_Parameter_Registry_v02.json',CORE/'anatomy/Body_Landmarks.json',CORE/'canonical/nails.npz',CORE/'validation/quality.py',Path(__file__),a.blend]
    def code_fingerprint():
        return {str(p.relative_to(CORE)) if p.is_relative_to(CORE) else p.name:sha256(p.read_bytes()).hexdigest() for p in tracked}
    tested_hashes=code_fingerprint()
    m=load(CORE)
    if set(m.params)!=set(ids) or not hasattr(m,'range_for'):
        raise ValueError(f'Expected 41 active parameter IDs + range_for. Actual IDs: {list(m.params)}')
    groups=json.loads((CORE/'anatomy/Body_Landmarks.json').read_text())['groups']
    initial={k:digest(getattr(m,k)) for k in ('base','tri','flat','counts','uv','body_rim','head_rim')}
    shell=_head_shell_check(a.blend,mf['head_name'],d,m.base,m.tri)
    flags=blend_audit(a.blend,mf,d)
    nailcheck=nail_check_factory(m)
    source_bindings={'body_v':np.array_equal(m.base,d['v']),'tri':np.array_equal(m.tri,d['tri']),'flat':np.array_equal(m.flat,d['flat']),'counts':np.array_equal(m.counts,d['counts']),'uv':np.array_equal(m.uv,d['uv']),
                     'body_rim':np.array_equal(m.body_rim,d['body_rim']),'head_rim':np.array_equal(m.head_rim,d['head_rim'])}
    ring=float(np.linalg.norm(d['v'][d['body_rim']]-d['head_rim'],axis=1).max())*1000
    neutral=check(m.base,m.base,m.tri,m.body_rim,m.head_rim,0.,strict=True)
    old=digest(m.base)
    state=samples(m,ids)
    progress=a.output/f'Batch4_Progress_{a.chunk_index}.jsonl'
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
                limb=check_limb_anchors(m,val,h,p,groups,d)
                nails=nailcheck(val) if limb['status']=='checked' else {'status':'not_needed_pure_inherited','pass':True}
                reset,zz=m.deform({})
                reset_ok=zz==0. and np.array_equal(reset,d['v'])
                row.update(status=('validated' if g['pass'] and not sh['new_contacts'] and fixed and reset_ok and limb['pass'] and nails['pass'] else 'geometry_fail'),
                           geometry=g,head_dz_m=float(h),separate_head_body_BVH=sh,immutable_arrays=fixed,reset_exact=reset_ok,limb_anchor_validation=limb,nail_surface_carrier_validation=nails)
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
    dispatch=[json.loads((out/f'Batch4_Strict_Chunk{i}.json').read_text()) for i in range(n_chunks)]
    d={**dispatch[0]}; del d['chunk_index']
    allrows=sum((x['samples'] for x in dispatch),[])
    d['samples']=allrows
    singles=[x for x in allrows if x['category']=='single']
    mixes=[x for x in allrows if x['category']!='single']
    valid=[x for x in mixes if x['status']=='validated']
    rejected=[x for x in mixes if x['status']=='rejected_conditionally']
    bad=[x for x in allrows if x['status'] in ('geometry_fail','error')]
    d['single_status_counts']=dict(Counter(x['status'] for x in singles));d['mix_status_counts']=dict(Counter(x['status'] for x in mixes))
    d['test_suite_pass']=bool(len(singles)==205 and len(valid)>=100 and len(allrows)==d['caseload_assigned'] and not bad and all(x['order_independent_rejection'] for x in rejected)
                             and all(x.get('test_inputs_unchanged_during_execution',False) and x.get('tested_file_sha256')==d.get('tested_file_sha256') for x in dispatch) and d['asset_audit']['pass'] and d['baseline_parity']['pass'] and all(d['source_bindings'].values()) and d['measurements']['pass'] and all(x['pass'] for x in d['input_guards'].values()))
    d['manual_art_status']='requires_user_visual_review'
    d['failures_summary']=[{'id':x['id'],'status':x['status'],'reason':x.get('reason',x.get('geometry',{}).get('failures',[])), 'limb_anchors':x.get('limb_anchor_validation')} for x in bad]
    _dump(d,out/'Batch4_Strict_QA_Report.json')
    _dump({x['id']:x['sliders'] for x in allrows if x['status']=='validated'},out/'Batch4_Validated_Presets.json')
    keep=('utc','tested_file_sha256','test_inputs_unchanged_during_execution','latin_hypercube_seed','baseline_parity','asset_audit','source_bindings','baseline_neck_gap_mm','source_hashes','active_ids','manual_art_status')
    header={k:d[k] for k in keep}
    _dump({**header,'technical_pass':bool(len(singles)==205 and all(x['status']=='validated' for x in singles) and d['measurements']['pass'] and all(x['pass'] for x in d['input_guards'].values()) and d['asset_audit']['pass']),
           'count':len(singles),'status_counts':d['single_status_counts'],'measurements':d['measurements'],'input_guards':d['input_guards'],'samples':singles},out/'Body_Parameter_Test_Report.json')
    _dump({**header,'technical_pass':bool(len(valid)>=100 and all(x['status'] in ('validated','rejected_conditionally') for x in mixes) and all(x['order_independent_rejection'] for x in rejected)),
           'count':len(mixes),'validated':len(valid),'masked_by_conditional_range':len(rejected),'status_counts':d['mix_status_counts'],'samples':mixes},out/'Body_Combination_Test_Report.json')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--blend',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--audit-only',action='store_true')
    p.add_argument('--baseline-reference',type=Path,help='Independent snapshot from tests/snapshot_batch3.py on accepted Batch3 core')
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
    name='Blend_Immutable_Assets_Audit.json' if a.audit_only else f'Batch4_Strict_Chunk{a.chunk_index}.json'
    _dump(report,a.output/name)
    if a.chunks==1 and not a.audit_only: merge(a.output,a.chunks)

if __name__=='__main__':
    main()
