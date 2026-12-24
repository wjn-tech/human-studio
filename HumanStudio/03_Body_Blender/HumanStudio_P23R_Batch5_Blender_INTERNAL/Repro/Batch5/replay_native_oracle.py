"""Compare archived R1 golden cases to the B4-packaged Python Body Lab core."""
from pathlib import Path
import gzip,hashlib,json,math,sys,time,collections
import numpy as np
R=Path(__file__).resolve().parent; I=R.parent.parent/'B5_input'; CORE=I/'B4/Human_Studio_Core'; O=I/'oracle/R1_Batch3/reference'
sys.path.insert(0,str(CORE));sys.dont_write_bytecode=True
from deformation.engine import load
m=load(CORE);f=json.loads((O/'fixtures.json').read_text());h=lambda x:hashlib.sha256(x).hexdigest()
assert m.ids==f['parameter_order']
base=m.base.astype(float); assert h(base.astype('<f4').tobytes())==f['body_base_sha256']
n=np.load(CORE/'canonical/nails.npz'); names=[str(k) for k in n['names']]; assert names==f['nail_names']
nail=[(n[name+'_tri'],n[name+'_bary']) for name in names]
def fixture(row,key):
 z=(O/row[key]).read_bytes();assert h(z)==row[key+'_sha256']
 b=gzip.decompress(z); assert h(b)==row[key+'_uncompressed_sha256']
 return np.frombuffer(b,dtype='<f4').reshape(-1,3)
def err(x,y):return float(np.linalg.norm(x-y,axis=1).max())
res=[]; failures=[]; start=time.monotonic(); counter=collections.Counter()
for row in f['cases']:
 i=row['id'];r={'id':i,'kind':row['kind'],'expected_status':row['expected_status']};errx=0.
 p=row['sliders'];was_solved=False
 try:
  if 'targets' in row:p,reports=m.solve(row['targets'],row['initial']);was_solved=True
  coords,dz=m.deform(p);metrics=m.measure(p)
  r['status']='accepted'
 except (ValueError,TypeError,KeyError) as e:
  r.update(status='rejected',current_message=str(e),exception=type(e).__name__)
 if r['status']==r['expected_status']=='accepted':
  d=coords.astype(float)-base
  dn=np.concatenate([np.sum(d[tri]*bary[...,None],axis=1) for tri,bary in nail])
  r.update(mesh_m=err(d,fixture(row,'geometry')),nail_m=err(dn,fixture(row,'nails')),head_m=abs(dz-row['head_z_m']),floor_m=abs(coords[:,2].min()-row['floor_z_m']))
  keys=set(metrics)|set(row['measurements']); metricerrors=[]
  if set(metrics)!=set(row['measurements']):metricerrors.append('<keys>')
  for k in keys:
   a,b=metrics.get(k,math.nan),row['measurements'].get(k,None)
   if b is None:
    if np.isfinite(a):metricerrors.append(k)
   elif not np.isfinite(a) or abs(a-b)>1.e-8:metricerrors.append(k)
   else:errx=max(errx,abs(a-b))
  r['measurement_max_si']=float(errx);r['metric_errors']=metricerrors
  if was_solved:
   v=row['solved_sliders']
   r['coefficient_max']=max(abs(p.get(k,0.)-v.get(k,0.)) for k in (p.keys()|v.keys()))
  ok=max(r[k] for k in ('mesh_m','nail_m','head_m','floor_m'))<2.e-7 and not metricerrors and r.get('coefficient_max',0.)<1.e-7
 elif r['status']==r['expected_status']=='rejected':
  ok=True
  r['exact_message']=r['current_message']==row['error']
 else:ok=False
 r['pass']=bool(ok);counter[r['status']]+=1;res.append(r)
 if not ok:failures.append(r)
 if len(res)%50==0:print(len(res),'fail',len(failures),'seconds',round(time.monotonic()-start,2),flush=True)
summary={'cases':len(res),'controls':len(m.ids),'statuses':dict(counter),'failures':len(failures),'accepted_maxima':{k:max((r.get(k,0.) for r in res),default=0.) for k in ('mesh_m','nail_m','head_m','floor_m','measurement_max_si','coefficient_max')},'elapsed_s':time.monotonic()-start,'all_pass':not failures}
(R/'Body_Core_Native_Oracle_Replay.json').write_text(json.dumps({'summary':summary,'rows':res,'failures':failures},ensure_ascii=False,indent=2)+'\n')
print(summary,flush=True)
if failures:raise SystemExit(1)
