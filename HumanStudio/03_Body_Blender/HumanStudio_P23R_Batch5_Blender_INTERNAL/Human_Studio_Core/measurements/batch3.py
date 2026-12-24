"""Material landmark length proxies for static proportion controls (not skeletal measurement)."""
import numpy as np
from .engine import section

LEVELS_M = {"upper_thigh":.855, "knee":.510, "ankle":.105}

def _section_carrier(base,tri,edges,level,side):
    z=base[:,2]
    crossed=edges[(z[edges[:,0]]>level)!=(z[edges[:,1]]>level)]
    a,b=base[crossed[:,0]],base[crossed[:,1]]
    alpha=(level-a[:,2])/(b[:,2]-a[:,2])
    xyz=a+(b-a)*alpha[:,None]
    r=section(base,tri,2,level,side)
    if r is None:
        raise ValueError(f"Missing leg section at Z={level}, {side}.")
    q=r[0][:-1]
    # Freeze edge coordinates of the identified section only. Shared crossing
    # positions match geometrically; exact alternate edge ties are harmless.
    dist=np.sum((q[:,None,:]-xyz[None,:,:])**2,axis=-1)
    idx=np.argmin(dist,axis=1)
    if dist[np.arange(len(q)),idx].max()>1e-15:
        raise ValueError(f"Section-to-edge calibration mismatch at Z={level}, {side}.")
    le=np.linalg.norm(q-np.roll(q,-1,axis=0),axis=1)
    wt=(le+np.roll(le,1))/(2*le.sum())
    carrier=np.zeros(len(base))
    np.add.at(carrier,crossed[idx,0],wt*(1-alpha[idx]))
    np.add.at(carrier,crossed[idx,1],wt*alpha[idx])
    nonzero=np.flatnonzero(carrier>0)
    return {"vertex_indices":nonzero.tolist(),"weights":carrier[nonzero].tolist(),
            "baseline_z_m":level}

def calibrate(base,tri,landmarks):
    """Serialize fixed arm groups and arc-length-weighted closed leg section carriers."""
    base=np.asarray(base,dtype=float)
    tri=np.asarray(tri,dtype=int)
    edges=np.unique(np.sort(np.stack([tri,np.roll(tri,-1,axis=1)],axis=-1).reshape(-1,2),axis=1),axis=0)
    r={"schema":1,"units":"m","space":"world; Z-up, -Y front","arm":{},"leg":{}}
    for s,c in (("left","positive"),("right","negative")):
        r["arm"][s]={k:list(landmarks["groups"][k+"_axis_"+s])
                     for k in ("acromion","elbow","wrist")}
        r["leg"][s]={k:_section_carrier(base,tri,edges,level,c)
                     for k,level in LEVELS_M.items()}
    return r

def augment(result,v,tri,landmarks,head_top,paths=None,refs=None):
    """Add current segment lengths from fixed material carriers and optional paths."""
    v=np.asarray(v,dtype=float)
    def emit(k,a,b):
        result[k]=float(np.linalg.norm(b-a))
        if paths is not None:
            paths[k]=np.asarray([a,b])
    for s in ("left","right"):
        arm=refs["arm"][s] if refs else {k:landmarks["groups"][k+"_axis_"+s]
                                        for k in ("acromion","elbow","wrist")}
        shoulder,elbow,wrist=[v[arm[n]].mean(0) for n in ("acromion","elbow","wrist")]
        emit("upper_arm_length_"+s,shoulder,elbow)
        emit("forearm_length_"+s,elbow,wrist)
        if refs is not None:
            def center(k):
                c=refs["leg"][s][k]
                return np.asarray(c["weights"]) @ v[c["vertex_indices"]]
            hip,knee,ankle=[center(n) for n in ("upper_thigh","knee","ankle")]
            emit("thigh_length_"+s,hip,knee)
            emit("calf_length_"+s,knee,ankle)
    for k in ("upper_arm_length","forearm_length","thigh_length","calf_length"):
        result[k]=.5*(result.get(k+"_left",np.nan)+result.get(k+"_right",np.nan))
    result["upper_forearm_ratio"]=result["upper_arm_length"]/max(result["forearm_length"],1e-15)
    result["thigh_calf_ratio"]=result["thigh_length"]/max(result["calf_length"],1e-15)
    return result
