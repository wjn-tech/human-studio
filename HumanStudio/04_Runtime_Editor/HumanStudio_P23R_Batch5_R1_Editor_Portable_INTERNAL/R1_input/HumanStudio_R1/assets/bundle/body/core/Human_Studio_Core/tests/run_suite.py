"""P2.2 static geometry / dimension suite.

Use Blender background Python for strict BVH:
  blender -b -t 4 --python-exit-code 1 --python Human_Studio_Core/tests/run_suite.py -- --core Human_Studio_Core --canonical work/canonical.npz

A quick run never claims intersection coverage. A failing engineering case is
written to reports, not silently filtered. API/import errors raise.
"""
from __future__ import annotations

import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
import numpy as np

_MODES = {-1.0:"minimum", -.5:"25pct", 0.0:"default", .5:"75pct", 1.0:"maximum"}

_METRIC_ALIASES = OrderedDict([
    ('height',('height','stature','bodyheight')),
    ('shoulder_width',('shoulder_width','shoulders','shoulderbreadth')),
    ('rib_width',('rib_width','ribcage_width','thorax_width','chest_width')),
    ('rib_depth',('rib_depth','ribcage_depth','thorax_depth','chest_depth','chest_thickness')),
    ('breast_volume',('breast_volume','bust_volume','chest_volume','breast_fullness')),
    ('waist_circ',('waist','waist_circ','waist_circumference','waist_girth')),
    ('pelvis_width',('pelvis_width','pelvic_width','hip_width')),
    ('glute_volume',('glute_volume','glutes_volume','hip_volume','buttock_volume','glute_fullness','butt_volume')),
    ('leg_length',('leg_length','leglength')),
    ('arm_length',('arm_length','armlength')),
    ('thigh_circ',('thigh_circ','thigh','thigh_girth','thigh_circumference')),
    ('calf_circ',('calf_circ','calf','calf_girth','calf_circumference')),
])
_REQUIRED_MEASURE = {
    'height','head_ratio','armspan','shoulder_width','chest_circ','underbust_circ',
    'waist_circ','hip_circ','pelvis_width','torso_length','arm_length','leg_length',
    'upper_arm_circ','forearm_circ','thigh_circ','calf_circ','neck_circ','hand_length',
    'foot_length','foot_width',
}


def _slug(k):
    return ''.join(c for c in str(k).lower() if c.isalnum())


def _ids(obj):
    if not isinstance(obj,(dict,list,tuple)):
        raise TypeError('Model.params must expose a parameter registry dictionary or sequence')
    if isinstance(obj,dict):
        for key in ('parameters','params','registry'):
            if key in obj and isinstance(obj[key],(dict,list,tuple)):
                return _ids(obj[key])
        return [k for k,x in obj.items() if isinstance(x,dict) and k not in ('metadata','schema')]
    return [x['id'] if isinstance(x,dict) else x for x in obj]


def _roles(ids):
    found={}
    by={_slug(x):x for x in ids}
    for role,aliases in _METRIC_ALIASES.items():
        for a in (role,*aliases):
            if _slug(a) in by:
                found[role]=by[_slug(a)]
                break
    return found


def _fallback_presets(roles):
    required=[
      ('tall_narrow_shoulders',{'height':.72,'shoulder_width':-.66}),
      ('short_broad_shoulders',{'height':-.68,'shoulder_width':.7}),
      ('long_legs_short_torso',{'leg_length':.78,'height':.05}),
      ('wide_pelvis_slim_waist',{'pelvis_width':.70,'waist_circ':-.72}),
      ('strong_thighs_change_leg_length',{'thigh_circ':.69,'leg_length':.57}),
      ('wide_rib_and_bust',{'rib_width':.62,'breast_volume':.62}),
      ('shoulder_arm_combination',{'shoulder_width':.61,'arm_length':.67}),
      ('narrow_and_deep_rib',{'rib_width':-.65,'rib_depth':.65}),
      ('compact_lower_body',{'leg_length':-.70,'calf_circ':-.56,'thigh_circ':-.43}),
      ('athletic_lower_body',{'glute_volume':.62,'thigh_circ':.52,'calf_circ':.60}),
      ('full_torso_neck_test',{'waist_circ':.56,'rib_depth':.57,'breast_volume':.49}),
      ('long_and_subtle',{'height':.52,'arm_length':.38,'pelvis_width':-.54,'calf_circ':-.49}),
    ]
    return {n:{roles[k]:u for k,u in vals.items() if k in roles} for n,vals in required}


def _preprocess_presets(value):
    if isinstance(value,dict) and 'presets' in value:
        value=value['presets']
    if isinstance(value,list):
        result={}
        for p in value:
            n=p.get('id',p.get('name'))
            result[n]=p.get('sliders',p.get('params',p.get('values')))
        return result
    result={}
    for k,x in value.items():
        if isinstance(x,dict):
            result[k]=x.get('sliders',x.get('params',x.get('values',x)))
    return result


def _freal(obj):
    return {k:float(v) for k,v in obj.items() if v is not None and np.asarray(v).ndim==0}


def _encode(value,path):
    def fallback(v):
        if isinstance(v,np.generic):
            return v.item()
        if isinstance(v,np.ndarray):
            return v.tolist()
        if isinstance(v,Path):
            return str(v)
        raise TypeError(f'Unsupported report type {type(v)}')
    def scrub(x):
        if isinstance(x,dict): return {k:scrub(v) for k,v in x.items()}
        if isinstance(x,(list,tuple)): return [scrub(v) for v in x]
        if isinstance(x,(float,np.floating)) and not np.isfinite(x): return None
        return x
    path.write_text(json.dumps(scrub(value),ensure_ascii=False,indent=2,default=fallback,allow_nan=False)+'\n',encoding='utf8')


def _exact_match(a,b):
    return np.array_equal(np.asarray(a),np.asarray(b))


def _head_shell_check(source, head_name, inp, v, tri):
    """Return a collision checker over separate body/head meshes; no interface welding."""
    import bpy
    from mathutils.bvhtree import BVHTree
    source = Path(source).resolve()
    with bpy.data.libraries.load(str(source), link=False) as (a,b):
        if head_name not in a.objects:
            raise RuntimeError(f'Missing head object {head_name!r} in {source.name}')
        b.objects=[head_name]
    obj=b.objects[0]
    m=obj.data
    h=inp['head_v'].astype('float64')
    hi=np.asarray(inp['head_vertex_rim'],dtype=int)
    br=np.asarray(inp['body_rim'],dtype=int)
    if len(m.vertices)!=len(h) or not np.array_equal(h[hi],inp['head_rim']):
        raise RuntimeError('Head data is incompatible with the fingerprinted canonical')
    m.calc_loop_triangles()
    ht=np.empty((len(m.loop_triangles),3),dtype='int32')
    m.loop_triangles.foreach_get('vertices',ht.ravel())
    blist=tri.tolist();hlist=ht.tolist()
    mapped=np.full(len(v),-1,dtype=int);mapped[br]=hi
    def contacts(x,dz):
        body=BVHTree.FromPolygons(x.tolist(),blist,all_triangles=True,epsilon=0.)
        head=BVHTree.FromPolygons((h+[0.,0.,dz]).tolist(),hlist,all_triangles=True,epsilon=0.)
        pair=np.asarray(body.overlap(head),dtype=int).reshape(-1,2)
        if len(pair):
            intentional=(mapped[tri[pair[:,0]]][:,:,None]==ht[pair[:,1]][:,None,:]).any(axis=(1,2))
            pair=pair[~intentional]
        return {tuple(x) for x in pair.tolist()}
    baseline=contacts(v,0.)
    def test(x,dz):
        found=baseline if dz==0. and np.array_equal(x,v) else contacts(x,dz)
        new=found-baseline
        return {'baseline_contacts':len(baseline),'contacts':len(found),'new_contacts':len(new),'new_contact_sample':sorted(new)[:24]}
    return test

def run(args):
    core=args.core.resolve()
    sys.path.insert(0,str(core))
    from validation.quality import check, topology_hash, uv_hash
    from deformation.engine import load
    t0=time.perf_counter()
    inp=np.load(args.canonical,allow_pickle=False)
    v=inp['v']; tri=inp['tri']; hr=inp['head_rim']; br=inp['body_rim']
    try:
        model=load(root=core)
    except TypeError as e:
        if 'root' not in str(e):raise
        model=load(core)
    ids=_ids(model.params)
    if len(ids)!=12:
        raise RuntimeError(f'Expected exactly 12 registered parameter IDs, got {ids}')
    roles=_roles(ids)
    print('P2.2 validation IDs',ids,'role map',roles, flush=True)
    if not _exact_match(v,model.base) or not _exact_match(tri,model.tri):
        raise RuntimeError('Engine neutral vertices or triangle indexing do not originate from fingerprinted canonical source')
    try:
        f0=inp['flat']; c0=inp['counts']; u0=inp['uv']
    except KeyError as exc:
        raise RuntimeError('Canonical source must carry full polygon ordering and per-corner UV, not just triangulation') from exc
    fingerprint={'canonical_ordered_polygon_connectivity_sha256':topology_hash(f0,c0),'canonical_per_corner_uv_sha256':uv_hash(u0)}
    if hasattr(model,'flat') and not _exact_match(f0,model.flat):
        raise RuntimeError('Engine polygon connectivity mismatch')
    if hasattr(model,'counts') and not _exact_match(c0,model.counts):
        raise RuntimeError('Engine face sizes mismatch')
    if hasattr(model,'uv') and not _exact_match(u0,model.uv):
        raise RuntimeError('Engine UV mismatch')
    vf,nd=model.deform({})
    neutral_equal=_exact_match(vf,v) and float(nd)==0.0
    neutral=model.measure({})
    meas0=_freal(neutral)
    bad_meas=[k for k in sorted(_REQUIRED_MEASURE) if k not in meas0 or not np.isfinite(meas0[k]) or meas0[k]<=0]
    neutral_geom=check(v,vf,tri,br,hr,nd,strict=not args.quick)
    shell_check=None
    manifest=json.loads((core/'canonical'/'manifest.json').read_text())
    source=args.head_blend
    if source is None:
        candidate=core.parent.parent/'v14'/'out'/manifest['input_blend']
        source=candidate if candidate.is_file() else None
    if source is not None and not args.quick:
        shell_check=_head_shell_check(source,manifest['head_name'],inp,v,tri)
    if args.output is None:args.output=core
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    def case(id, sliders):
        try:
            v1, h = model.deform(dict(sliders))
            met = _freal(model.measure(dict(sliders)))
            invalid=[k for k in sorted(_REQUIRED_MEASURE) if k not in met or not np.isfinite(met[k]) or met[k]<=0]
            if not any(float(x) for x in sliders.values()):
                diag=neutral_geom
            else:
                diag=check(v,v1,tri,br,hr,h,strict=not args.quick)
            shell=shell_check(v1,h) if shell_check is not None else None
            if shell is not None:
                diag={**diag,'head_body_shell':shell}
                if shell['new_contacts']:
                    diag['pass']=False
                    diag['failures']=[*diag['failures'],'neck_new_head_body_shell_contacts']
            fixed=_exact_match(model.tri,tri) and all(not hasattr(model,k) or _exact_match(ref,getattr(model,k)) for k,ref in (('flat',f0),('counts',c0),('uv',u0)))
            v2,h2=model.deform(dict(reversed(list(sliders.items()))))
            determ=_exact_match(v1,v2) and float(h)==float(h2)
            result={'id':id,'sliders':sliders,'head_translation_z_m':float(h),'deterministic_even_if_parameter_order_changes':determ,
                    'fixed_triangle_index_array':fixed,'geometry':diag,'measurements_SI':met,
                    'invalid_or_missing_measures':invalid,'pass':bool(diag['pass'] and determ and fixed and not invalid)}
        except Exception as e:
            # Log any case that returned a solver/geometry error. Import/config failures
            # remain hard errors at the start of the suite.
            result={'id':id,'sliders':sliders,'error':f'{type(e).__name__}: {e}','pass':False}
        print(id,'PASS' if result['pass'] else 'REVIEW',result.get('geometry',{}).get('failures',result.get('error','')),flush=True)
        return result
    single=[]
    for id in ids:
        states=[]
        for u,step in _MODES.items():
            rr=case(f'{id}.{step}',{id:u})
            rr['state']=step
            states.append(rr)
        role=next((k for k,x in roles.items() if x==id),None)
        metric=role if role is not None and role in meas0 and role not in ('breast_volume','glute_volume') else None
        vals=[x.get('measurements_SI',{}).get(metric) for x in states] if metric else []
        monotone=all(np.isfinite(x) for x in vals) and all(np.diff(vals)>1e-7) if vals and all(x is not None for x in vals) else None
        single.append({'id':id,'measurement_key':metric,'measured_states_SI':vals,
                       'measured_increase_monotone_on_5_grid':monotone,'states':states,
                       'pass':all(x['pass'] for x in states) and monotone is not False})
        # Durable partial report if lengthy full-BVH test is interrupted.
        _encode({**fingerprint,'complete':False,'strict':not args.quick,'singles':single},out/'Body_Parameter_Test_Report.partial.json')
    requested=_fallback_presets(roles)
    pth=core/'presets'/'Body_Presets.json'
    if not pth.exists() and (core/'Body_Presets.json').exists():
        pth=core/'Body_Presets.json'
    loaded=_preprocess_presets(json.loads(pth.read_text())) if pth.exists() else {}
    # Always run the seven named stress patterns; prefer packaged presets for the
    # remaining representative examples if they cover different combinations.
    chosen=dict(list(requested.items())[:7]);used={tuple(sorted(x.items())) for x in chosen.values()}
    for n,p in [*loaded.items(),*requested.items()]:
        if len(chosen)>=12:break
        if not isinstance(p,dict):continue
        p={k:float(v) for k,v in p.items() if k in ids and float(v)!=0}
        tag=tuple(sorted(p.items()))
        if n not in chosen and tag not in used and len(p)>=2:
            chosen[n]=p;used.add(tag)
    combos=[case(n,p) for n,p in chosen.items()]
    deterministic_reset,_=model.deform({})
    reset_error=float(np.max(np.abs(np.asarray(deterministic_reset,dtype=np.float64)-v)))*1000
    try:
        a_toggle=model.deform({ids[0]:.49})[0].copy()
        model.deform({ids[-1]:-.47})
        repeat=_exact_match(a_toggle,model.deform({ids[0]:.49})[0])
    except Exception:
        repeat=False
    targets=[]
    for metric, pid in roles.items():
        if metric not in meas0 or metric in ('breast_volume','glute_volume'):
            continue
        try:
            target=float(model.measure({pid:.55})[metric])
            sol,pred=model.solve({metric:target},initial=None)
            real=float(model.measure(sol)[metric])
            residual_mm=abs(real-target)*1000
            rr={'key':metric,'generating_slider':.55,'requested_m':target,'solver_reported_m':float(pred.get(metric,real)),
                'independently_remeasured_m':real,'error_mm':residual_mm,'solution':sol,'pass':residual_mm<=.65}
        except Exception as e:
            rr={'key':metric,'error':f'{type(e).__name__}: {e}','pass':False}
        targets.append(rr)
    multi=[k for k in ('height','waist_circ','shoulder_width') if k in roles and k in meas0]
    if len(multi)>=2:
        try:
            goal=_freal(model.measure({roles[k]:u for k,u in zip(multi,[.41,-.30,.25])}))
            targets0={k:goal[k] for k in multi}
            sol,pred=model.solve(targets0,initial=None)
            independent=_freal(model.measure(sol))
            res={k:1000*abs(independent[k]-x) for k,x in targets0.items()}
            multi_target={'targets_m':targets0,'solution':sol,'independently_remeasured_m':{k:independent[k] for k in multi},
                          'errors_mm':res,'pass':max(res.values())<=.65}
        except Exception as e:
            multi_target={'error':f'{type(e).__name__}: {e}','pass':False}
    else:
        multi_target={'error':'Required multi-target metrics unavailable','pass':False}
    def rejects(x):
        try:
            model.solve(x,initial=None)
        except ValueError as e:
            return {'pass':True,'detail':str(e)}
        except Exception as e:
            return {'pass':False,'detail':f'{type(e).__name__}: {e}'}
        return {'pass':False,'detail':'Unreachable/unknown request was returned as if successful'}
    guards={'unreachable_height':rejects({'height':2.40}),'unknown_dimension':rejects({'does_not_exist':1.})}
    src={'checked_at_utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),'suite_duration_s':time.perf_counter()-t0,
         'strict_BVH':not args.quick,'validation_scope':'static frozen-topology prototype; no art, rig, animation or production authorization',
         **fingerprint}
    art_status='requires_user_visual_review'
    s_pass=(all(x['pass'] for x in single) and neutral_equal and not bad_meas and repeat and reset_error==0
            and len(single)==12 and len(targets)==10 and all(x['pass'] for x in targets)
            and multi_target['pass'] and all(x['pass'] for x in guards.values()))
    _encode({**src,'technical_pass':s_pass,'manual_art_status':art_status,'parameter_count':len(ids), 'single_state_count':sum(len(x['states']) for x in single),
             'neutral_bitwise_equal':neutral_equal,'reset_max_absolute_error_mm':reset_error,
             'deterministic_after_intervening_evaluation':repeat,'baseline_measurements_SI':meas0,'baseline_missing_or_invalid_measurements':bad_meas,
             'neutral_geometry':neutral_geom,'target_solve_checks':targets,'mixed_target_solve':multi_target,'input_guards':guards,
             'singles':single},out/'Body_Parameter_Test_Report.json')
    _encode({**src,'technical_pass':len(combos)>=12 and all(x['pass'] for x in combos),'manual_art_status':art_status,
             'presets_source':('mandatory named patterns plus supplied preset bank' if loaded else 'built-in stress cases'),
             'combination_count':len(combos),'combinations':combos},out/'Body_Combination_Test_Report.json')
    rows=[]
    for z in [n for x in single for n in x['states']]+combos:
        g=z.get('geometry',{})
        rows.append({'id':z['id'],'head_translation_z_m':z.get('head_translation_z_m'),'max_correspondence_gap_mm':g.get('neck_gap_max_mm'),
                     'body_side_rim_normals_change_P50_P95_Max_deg':g.get('neck_body_surface_normal_change_P50_P95_Max_deg'),
                     'head_body_shell_triangles':g.get('head_body_shell'),
                     'measured_neck_circ_m':z.get('measurements_SI',{}).get('neck_circ'),
                     'neck_failures':[x for x in g.get('failures',[]) if x.startswith('neck')],
                     'error':z.get('error')})
    n_pass=all((x['max_correspondence_gap_mm'] is not None and not x['neck_failures'] and x['error'] is None) for x in rows) and len(br)>0
    _encode({**src,'technical_pass':n_pass,'manual_art_status':art_status,'paired_rim_vertices':len(br),'head_body_shell_check_executed':shell_check is not None,'cases':rows,
             'limitations':['Checks exact correspondence and body-side near-rim geometric normal swing. Head identity follows directly from rigid translation of head components. If executed, cross-shell Blender BVH reports new, non-rim contact candidates relative to neutral. This is not a substitute for visual neckline review.']},out/'Neck_Interface_Test_Report.json')
    (out/'Body_Parameter_Test_Report.partial.json').unlink(missing_ok=True)
    print(f'P2.2 static QA: singles={len(single)} ({sum(len(x["states"]) for x in single)} states); combos={len(combos)}; target checks={len(targets)} plus mixed; complete in {time.perf_counter()-t0:.2f}s',flush=True)


def main():
    default=Path(__file__).resolve().parent.parent
    parser=argparse.ArgumentParser()
    parser.add_argument('--core',type=Path,default=default)
    parser.add_argument('--canonical',type=Path,default=None)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--head-blend',type=Path,help='Neutral integrated source blend for cross-shell collision coverage')
    parser.add_argument('--quick',action='store_true',help='Skip BVH, no claim of self-intersection validation')
    x=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if x.canonical is None:
        candidates=[x.core/'canonical'/'body.npz',x.core/'canonical'/'canonical.npz',x.core/'canonical'/'Canonical_Body.npz',x.core.parent/'work'/'canonical.npz']
        x.canonical=next((p for p in candidates if p.exists()),candidates[0])
    run(x)


if __name__=='__main__':
    main()
