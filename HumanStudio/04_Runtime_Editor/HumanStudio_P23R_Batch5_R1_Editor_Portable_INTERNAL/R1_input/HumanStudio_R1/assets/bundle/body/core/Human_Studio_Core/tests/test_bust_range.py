"""Regression for P2.2 v01.1; run in Blender with neutral master and old calibration."""
import itertools, sys, time, json, hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(Path(__file__).parent)]
from deformation.engine import load
from validation.quality import check
from run_suite import _head_shell_check
import bpy
m=load(root)
arg=sys.argv[sys.argv.index('--')+1:]
old=np.load(arg[0])
old_girth=json.loads(Path(arg[1]).read_text())['bust_volume']['low_high_girth_m']
out=Path(arg[2]); o=np.load(root/'canonical/body.npz');n=json.loads((root/'canonical/manifest.json').read_text())
sh=_head_shell_check(Path(arg[3]),n['head_name'],o,m.base,m.tri)
solo=[dict(bust_volume=float(b)) for b in np.linspace(-1,1,21)]
stress=[dict(bust_volume=b,rib_width=w,rib_depth=d) for b,w,d in itertools.product([-1.,-.5,.5,1.],[-1.,0.,1.],[-1.,0.,1.]) if w or d]
extra=[dict(bust_volume=b,height=h,shoulder_width=s,waist=w) for b,h,s,w in itertools.product((-1.,1.),repeat=4)]
presets=list(json.loads((root/'presets/Body_Presets.json').read_text()).values())
def case(p):
 v,h=m.deform(p);q=check(m.base,v,m.tri,m.body_rim,m.head_rim,h,strict=True);head=sh(v,h)
 u=m.measure(p)
 return dict(sliders=p,quality=q,head_shell=head,measurements_cm={k:u[k]*100 for k in ('chest_circ','underbust_circ','waist_circ','neck_circ')},max_displacement_mm=float(np.max(np.linalg.norm(v-m.base,axis=1))*1000),pass_=bool(q['pass'] and not head['new_contacts']))
r={}
for k,ps in [('single',solo),('rib_grid',stress),('posture_corner',extra),('builtins',presets)]:
 r[k]=[]
 for i,p in enumerate(ps):
  rr=case(p);r[k].append(rr)
  if not rr['pass_']:print('FAIL',k,i,p,rr['quality']['failures'],flush=True)
 print(k,len(ps),sum(a['pass_'] for a in r[k]),flush=True)
new=np.load(root/'Body_Morph_Library.npz')
same_endpoints=all(np.array_equal(old[k],new[k]) for k in old.files if not k.startswith('bust_volume'))
a=m.deform({})[0];m.deform({'bust_volume':1});b=m.deform({'bust_volume':0})[0]
unchanged=all(np.array_equal(u,m.base) for u in [a,b])
g=[c['measurements_cm']['chest_circ'] for c in r['single']]
under=[c['measurements_cm']['underbust_circ'] for c in r['single']]
monotone=all(a<b for a,b in zip(g,g[1:]))
p=all(c['pass_'] for v in r.values() for c in v) and same_endpoints and unchanged and monotone
out.write_text(json.dumps(dict(technical_pass=p,old_girth_cm=(100*np.array(old_girth)).tolist(),new_girth_cm=[g[0],g[-1]],neutral_girth_cm=g[10],underbust_range_cm=[min(under),max(under)],bust_girth_monotone=monotone,exact_neutral_and_reset=unchanged,unchanged_other_endpoint_arrays=same_endpoints,case_count=sum(map(len,r.values())),cases=r),indent=2))
assert p
