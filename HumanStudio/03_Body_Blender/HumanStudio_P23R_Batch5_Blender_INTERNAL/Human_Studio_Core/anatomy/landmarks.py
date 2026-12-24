"""Deterministic v14 T-pose landmarks. Calibrate once on the frozen source, not each morph."""
import numpy as np

# Hand placed guides in the v14 scene axes (metres, -Y front). These are mesh
# surface / section proxies, not palpated skeleton points.
POINTS = dict(waist_front=(0,-.10,1.146), underbust_front=(0,-.111,1.220),
    chest_front=(.063,-.132,1.280), hip_back=(0,.106,.922),
    pelvis_left=(.165,-.042,.955),pelvis_right=(-.165,-.042,.955),
    shoulder_left=(.182,.029,1.420),shoulder_right=(-.182,.029,1.420),
    elbow_left=(.401,.037,1.400),elbow_right=(-.401,.037,1.400),
    wrist_left=(.635,.021,1.400),wrist_right=(-.635,.021,1.400),
    anterior_neck_base=(0,-.038,1.420),crotch=(0,-.008,.875),
    knee_left=(.095,-.048,.514),knee_right=(-.095,-.048,.514),
    ankle_left=(.111,.012,.100),ankle_right=(-.111,.012,.100))
# axis, nominal coordinate, component-selection rule
PLANES = dict(chest_circ=(2,1.277,"torso"),underbust_circ=(2,1.223,"torso"),
    waist_circ=(2,1.150,"torso"),hip_circ=(2,.928,"torso"),rib_width=(2,1.223,"torso"),
    rib_depth=(2,1.223,"torso"),pelvis_width=(2,.955,"torso"),
    neck_circ=(2,1.464,"torso"),upper_arm_circ_left=(0,.283,"positive"),
    upper_arm_circ_right=(0,-.283,"negative"),forearm_circ_left=(0,.475,"positive"),
    forearm_circ_right=(0,-.475,"negative"),thigh_circ_left=(2,.767,"positive"),
    thigh_circ_right=(2,.767,"negative"),calf_circ_left=(2,.365,"positive"),
    calf_circ_right=(2,.365,"negative"))
def calibrate(v):
    v=np.asarray(v,dtype=float); n=len(v)
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or n<200:
        raise ValueError("Expected finite v14 canonical vertices (N,3), world-space metres")
    def point(xyz):
        return int(np.argmin(np.sum((v-xyz)**2,axis=1)))
    pp={k:point(a) for k,a in POINTS.items()}
    groups={"floor":np.flatnonzero(v[:,2]<.023).tolist(),
        "neck_upper":np.flatnonzero(v[:,2]>v[:,2].max()-.0015).tolist()}
    planes={}
    for key,(axis,q,which) in PLANES.items():
        ok=np.ones(n,dtype=bool)
        if axis==2:
            if which=="torso":ok &= abs(v[:,0]) < (.09 if key=="neck_circ" else .20)
            else:ok &= (v[:,0]>0) if which=="positive" else (v[:,0]<0)
        j=np.flatnonzero(ok)
        j=j[np.argsort(abs(v[j,axis]-q),kind="stable")[:24]]
        planes[key]={"axis":axis,"donors":j.tolist(),"offset_m":float(q-v[j,axis].mean()),
                    "base_plane_m":q,"component":which}
    for k,sign in [("left",1),("right",-1)]:
        side=v[:,0]*sign
        groups["hand_"+k]=np.flatnonzero(side>.635).tolist()
        groups["foot_"+k]=np.flatnonzero((side>.055)&(v[:,2]<.065)).tolist()
        groups["forefoot_"+k]=np.flatnonzero((side>.055)&(v[:,2]<.057)&
             (v[:,1]<-.045)&(v[:,1]>-.105)).tolist()
        # Longitudinal arm axes use cross-section centres, tracked by sampling
        # donor material points together so they remain stable through a morph.
        for label,x in [("acromion_axis",.184),("elbow_axis",.400),("wrist_axis",.635)]:
            j=np.flatnonzero((side>0)&(v[:,2]>1.30))
            j=j[np.argsort(abs(side[j]-x),kind="stable")[:36]]
            groups[f"{label}_{k}"]=j.tolist()
    assert all(groups.values()),"Input does not match v14 T-pose dimensions"
    return {"schema":1,"units":"m","space":"Z-up, front -Y; world meters",
        "source":"v14 T-pose; all locations are estimated surface proxies, not clinical landmarks",
        "points":pp,"guide_coordinates_m":{x:list(y) for x,y in POINTS.items()},
        "planes":planes,"groups":groups}
