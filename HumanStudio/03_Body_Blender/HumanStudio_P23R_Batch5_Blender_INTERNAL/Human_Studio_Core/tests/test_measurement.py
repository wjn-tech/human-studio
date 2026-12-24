import argparse
from pathlib import Path
import json, numpy as np
from anatomy.landmarks import calibrate
from measurements.engine import measure, section

def run(source, head_top=1.7):
    # Rectangular prism of size (2,1,3), a true closed perimeter is 6.
    V=np.asarray([[0,0,0],[2,0,0],[2,1,0],[0,1,0],[0,0,3],[2,0,3],[2,1,3],[0,1,3]],float)
    F=np.asarray([[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7],
        [0,2,1],[0,3,2],[4,5,6],[4,6,7]])
    pol,line,area=section(V,F,2,1.)
    assert abs(line-6)<1e-10 and abs(area-2)<1e-10 and np.array_equal(pol[0],pol[-1])
    assert section(V,F[[0,1,2,3,4,5]],2,1.) is None
    d=np.load(source);v,tri=d['v'],d['tri']
    land=calibrate(v);m,qty=measure(v,tri,land,head_top,paths=True)
    assert np.isfinite(list(m.values())).all()
    assert .3<m["waist_circ"]<1.2 and .3<m["shoulder_width"]<.6 and 1.5<m["height"]<1.9
    keys=list(json.loads((Path(__file__).resolve().parent.parent/"Body_Measurement_Spec.json").read_text())["keys"])
    assert set(keys)<=set(m)
    for k in ("chest_circ","underbust_circ","waist_circ","hip_circ","neck_circ","thigh_circ_left"):
        assert np.array_equal(qty[k][0],qty[k][-1])
        assert abs(np.linalg.norm(np.diff(qty[k],axis=0),axis=1).sum()-m[k])<1e-10
    for s in [.93,1.07]:
        moved=np.asarray(v,dtype=float)*s+[.013,-.022,.046]
        aft=measure(moved,tri,land,head_top*s+.046)
        assert np.isfinite(list(aft.values())).all()
        err=max(abs(aft[k]-m[k]*(1. if k=="head_ratio" else s)) for k in keys)
        assert err < .0005,err
    print(json.dumps({"measurements":len(keys),"closed_paths":len(qty),"synthetic_closed_and_open_sections":True,
        "translation_scale_stress_passed":True,"baseline_si":m},indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("source");ap.add_argument("--head-top",type=float,default=1.7)
    a=ap.parse_args();run(a.source,a.head_top)
