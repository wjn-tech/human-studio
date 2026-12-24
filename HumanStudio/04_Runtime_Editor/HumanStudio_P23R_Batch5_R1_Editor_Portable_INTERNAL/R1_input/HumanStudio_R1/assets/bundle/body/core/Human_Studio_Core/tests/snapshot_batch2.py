"""Create byte-exact independent Batch2 R1 reference for Batch3 regression tests."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import json
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--core',type=Path,required=True)
p.add_argument('--combinations',type=Path)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.core.resolve()))
from deformation.engine import load
m=load(a.core.resolve())
if len(m.params)!=27: raise RuntimeError('Snapshot must come from accepted 27-parameter Batch2 R1 core')
rows={'neutral':{}}
for n,c in m.params.items():
    for i,s in enumerate(np.linspace(*m.range_for(n,{})['hard'],5)):
        rows[f'S_{n}_{i}']={n:float(s)}
if a.combinations:
    for k,s in json.loads(a.combinations.read_text()).items():
        if len(s)>=2: rows[k]=s
samples=[]
for n,p1 in rows.items():
    v,h=m.deform(p1)
    samples.append({'id':n,'sliders':p1,'vertices_sha256':sha256(np.ascontiguousarray(v).tobytes()).hexdigest(),'head_dz_m':float(h)})
output={'reference_core':a.core.name,'registry_sha256':sha256((a.core/'Body_Parameter_Registry_v02.json').read_bytes()).hexdigest(),
        'neutral_measurements':{k:float(x) for k,x in m.measure({}).items() if np.ndim(x)==0 and x is not None and np.isfinite(x)},
        'ranges':{k:m.range_for(k,{}) for k in m.params},'samples':samples}
a.output.write_text(json.dumps(output,indent=2))
print(f'Independent B1 reference: {len(samples)} states and 27 parameter ranges.')
