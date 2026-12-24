"""Physical mesh measurement: intersection graph over indexed triangles, no section AABBs for girths."""
import numpy as np

def _loops(v,tri,axis,plane):
    """Plane strictly inside crossed edges; closed 2-regular graph components only.

    Key intersection nodes by original undirected edge (same interpolation on
    both adjacent triangles), not by approximate tolerance welds of 3D points.
    """
    z=v[:,axis]
    for sh in (0.,1e-10,-2e-10):
        q=plane+sh
        if not np.any(np.isclose(z,q,atol=1e-13,rtol=0.)):break
    sign=z>q
    sel=sign[tri]
    tr=tri[(sel.any(1))&(~sel.all(1))]
    if not len(tr):return []
    edge=np.stack([tr,np.roll(tr,-1,axis=1)],axis=2)
    cut=sign[edge[:,:,0]]!=sign[edge[:,:,1]]
    pairs=np.sort(edge[cut],axis=1).reshape(-1,2,2)
    uv,index=np.unique(pairs.reshape(-1,2),axis=0,return_inverse=True)
    aa,bb=v[uv[:,0]],v[uv[:,1]]
    t=(q-aa[:,axis])/(bb[:,axis]-aa[:,axis])
    p=aa+(bb-aa)*t[:,None]
    connections=np.unique(np.sort(index.reshape(-1,2),axis=1),axis=0)
    links=[[] for _ in p]
    for a,b in connections:
        if a!=b:links[a].append(b);links[b].append(a)
    loops=[]; seen=set()
    for i in range(len(links)):
        if i in seen:continue
        walk=[i];seen.add(i)
        for j in walk:
            for k in links[j]:
                if k not in seen:seen.add(k);walk.append(k)
        if len(walk)<3 or any(len(links[j])!=2 for j in walk):continue
        ring=[i];a=-1;b=i
        for _ in range(len(walk)+1):
            x,y=links[b];k=x if x!=a else y
            if k==i:break
            ring.append(k);a,b=b,k
        if len(ring)==len(walk):
            r=p[np.r_[ring,ring[0]]]
            pd=np.delete(r,axis,axis=1)
            area=.5*abs((pd[:-1,0]*pd[1:,1]-pd[1:,0]*pd[:-1,1]).sum())
            length=np.linalg.norm(np.diff(r,axis=0),axis=1).sum()
            if area>1e-8:loops.append((r,float(length),float(area)))
    return loops

def section(v,tri,axis,plane,component="torso"):
    if axis not in (0,1,2) or not np.isfinite(plane):raise ValueError("invalid section plane")
    q=_loops(v,tri,axis,plane)
    if axis!=0 and component in ("negative","positive"):
        s=-1 if component=="negative" else 1
        q=[a for a in q if np.mean(a[0][:-1,0])*s>0]
    if not q:return None
    return max(q,key=lambda a:a[2])

def measure(v,tri,landmarks,head_top,paths=False):
    """Returns SI scalars; missing closed loops return NaN instead of a fabricated fit.

    If paths=True: returns (dict, dict[str,np.ndarray]); paths are world-space
    polylines, closure duplicated for girths. Bilateral members have their own
    paths even when the scalar reported is the bilateral mean.
    """
    v=np.asarray(v,dtype=float);tri=np.asarray(tri,dtype=int)
    if v.ndim!=2 or v.shape[1]!=3 or tri.ndim!=2 or tri.shape[1]!=3 or not np.isfinite(v).all():
        raise ValueError("expected finite vertex (N,3) and triangle (M,3) arrays")
    P=landmarks["points"];G=landmarks["groups"];K=landmarks["planes"]
    rr={}; pol={}; cache={}
    ln=lambda a,b:float(np.linalg.norm(a-b))
    def group(k):return v[G[k]]
    def point(k):return v[P[k]]
    def record(k,data,value):
        rr[k]=float(value);pol[k]=np.asarray(data,dtype=float)
    for k,c in K.items():
        axis=c["axis"];q=float(v[c["donors"],axis].mean()+c["offset_m"])
        key=(axis,q,c["component"])
        if key not in cache:cache[key]=section(v,tri,*key)
        r=cache[key]
        if r is None:
            rr[k]=float("nan")
            continue
        trace,girth,_=r
        if k in ("rib_width","pelvis_width"):
            record(k,trace,np.ptp(trace[:,0]))
        elif k=="rib_depth":
            record(k,trace,np.ptp(trace[:,1]))
        else:record(k,trace,girth)
    for k in ("upper_arm_circ","forearm_circ","thigh_circ","calf_circ"):
        rr[k]=float((rr[k+"_right"]+rr[k+"_left"])*.5)
    ground=float(group("floor")[:,2].min())
    top=float(head_top)
    neck_top=float(np.mean(group("neck_upper")[:,2]))
    ht=top-ground
    record("height",[[0,0,ground],[0,0,top]],ht)
    record("head_ratio",[[0,0,neck_top],[0,0,top]],ht/max(top-neck_top,1e-8))
    left=group("hand_left");right=group("hand_right")
    xl=left[left[:,0].argmax()];xr=right[right[:,0].argmin()]
    record("armspan",[xr,xl],xl[0]-xr[0])
    a=point("shoulder_left");b=point("shoulder_right");record("shoulder_width",[b,a],a[0]-b[0])
    crotch=point("crotch");n=point("anterior_neck_base")
    record("torso_length",[crotch,n],n[2]-crotch[2])
    record("leg_length",[crotch,[crotch[0],crotch[1],ground]],crotch[2]-ground)
    accumulate={k:[] for k in ("arm_length","hand_length","foot_length","foot_width")}
    for k in ("left","right"):
        s=1 if k=="left" else -1
        a=group("acromion_axis_"+k).mean(0);b=group("elbow_axis_"+k).mean(0);w=group("wrist_axis_"+k).mean(0)
        h=xl if k=="left" else xr
        paths_data={
            "arm_length":([a,b,w],ln(a,b)+ln(b,w)),
            "hand_length":([w,h],ln(w,h))}
        f=group("foot_"+k);p=f[f[:,1].argmin()];q=f[f[:,1].argmax()]
        paths_data["foot_length"]=([p,q],q[1]-p[1])
        ff=group("forefoot_"+k);p=ff[ff[:,0].argmin()];q=ff[ff[:,0].argmax()]
        paths_data["foot_width"]=([p,q],q[0]-p[0])
        for name,(xyz,val) in paths_data.items():
            record(name+"_"+k,xyz,val);accumulate[name].append(val)
    for k,x in accumulate.items():rr[k]=float(np.mean(x))
    return (rr,pol) if paths else rr
