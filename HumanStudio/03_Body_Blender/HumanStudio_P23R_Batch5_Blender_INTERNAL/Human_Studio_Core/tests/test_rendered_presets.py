"""Strict static validation of exactly the shipped rendered preset bank."""
from pathlib import Path
import sys,json,numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));sys.path.insert(0,str(Path(__file__).parent))
from deformation.engine import load
from validation.quality import check
from run_suite import _head_shell_check
m=load(root); inp=np.load(root/'canonical/body.npz')
M=json.loads((root/'canonical/manifest.json').read_text());f=Path(sys.argv[-2]);out=Path(sys.argv[-1])
sh=_head_shell_check(f,M['head_name'],inp,m.base,m.tri)
res={}
for n,ps in json.loads((root/'presets/Body_Presets.json').read_text()).items():
 v,h=m.deform(ps);g=check(m.base,v,m.tri,m.body_rim,m.head_rim,h,strict=True);s=sh(v,h)
 res[n]={'sliders':ps,'quality':g,'head_shell':s,'pass':bool(g['pass'] and not s['new_contacts'])}
 print(n,res[n]['pass'],g.get('failures'),s['new_contacts'],flush=True)
out.write_text(json.dumps({'scope':'12 exact presets shown in the review images', 'cases':res,'all_pass':all(d['pass'] for d in res.values())},ensure_ascii=False,indent=2))
assert all(d['pass'] for d in res.values())
