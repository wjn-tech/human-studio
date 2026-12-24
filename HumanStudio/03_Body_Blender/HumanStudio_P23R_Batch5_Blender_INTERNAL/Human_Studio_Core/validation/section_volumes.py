"""Independent, static volume estimate from 7 true closed sections per anatomical slab."""
from pathlib import Path
import sys,json
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from deformation.engine import load
from measurements.engine import section
M=load(R);t=M.tri;b=M.base;z=b[:,2]
zones={
 'waist_and_abdomen':(1.086,1.208,('torso',)),
 'pelvis_and_glute':(.884,.984,('torso',)),
 'paired_thighs':(.615,.801,('negative','positive')),
 'paired_calves':(.244,.408,('negative','positive'))}
donors={}
for k,(l,h,_) in zones.items():
 pp=np.linspace(l,h,7)
 ii=[np.argsort(abs(z-y))[:25] for y in pp]
 donors[k]=(np.array(ii),pp-np.asarray([z[i].mean() for i in ii]))
def volumes(v):
 res={}
 for name,(_,_,comps) in zones.items():
  d,off=donors[name]
  levels=v[d,2].mean(axis=1)+off; areas=[]
  for y in levels:
   rs=[section(v,t,2,float(y),c) for c in comps]
   if not all(q is not None for q in rs):break
   areas.append(sum(q[2] for q in rs))
  res[name]=float(np.trapezoid(areas,levels)*1000) if len(areas)==len(levels) else None
 return res
def main():
 rest=volumes(b)
 cases={k+('_low' if a<0 else '_high'):{k:a} for k in M.ids for a in (-1.,1.)}
 cases.update(json.loads((R/'presets/Body_Presets.json').read_text()))
 data={}
 for k,p in cases.items():
  v,d=M.deform(p);u=volumes(v)
  data[k]={'slabs_liters':u,'reference_ratio':{x:(u[x]/rest[x] if u[x] is not None and rest[x] else None) for x in rest}}
 ratios=[x for a in data.values() for x in a['reference_ratio'].values() if x is not None]
 lohi=(min(ratios),max(ratios));miss=sum(x is None for a in data.values() for x in a['reference_ratio'].values())
 ret={'method':'Trapezoid integral of 7 measured closed mesh slice areas through material-referenced slabs; aggregate volume estimate, not a tissue model. Supports are anatomical guide proxies; volume deliberately changes for certain parameters.',
 'neutral_liters':rest,'zones_m_at_neutral':zones,'cases':data,'ratio_min_max':lohi,'missing_slabs':miss}
 (R/'validation'/'Regional_Volume_Test_Report.json').write_text(json.dumps(ret,indent=2,ensure_ascii=False))
 print('Regional volume cases/min-max/missing',len(cases),lohi,miss)
if __name__=='__main__':main()
